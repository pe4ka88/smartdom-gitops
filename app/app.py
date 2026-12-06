"""Сервис «СмартДом» (ЛР №5, вариант №35): контроль температуры помещения.

Stateless HTTP-сервис на стандартной библиотеке Python.
  GET /              - информация о сервисе и поде
  GET /alert?temp=N  - тревога, если N больше порога ALERT_THRESHOLD_C
  GET /health/live   - liveness: жив ли сам процесс (БД и зависимости НЕ проверяем)
  GET /health/ready  - readiness: прогрелся и не останавливается ли
Конфигурация - только из ENV (ConfigMap/Secret пробрасываются Kubernetes'ом).
"""
import json
import logging
import os
import signal
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = int(os.getenv("PORT", "8115"))
APP_NAME = os.getenv("APP_NAME", "rules")
APP_VERSION = os.getenv("APP_VERSION", "0.0.0")
STU_ID = os.getenv("STU_ID", "unknown")
STU_VARIANT = os.getenv("STU_VARIANT", "unknown")
WARMUP_SECONDS = float(os.getenv("WARMUP_SECONDS", "3"))
THRESHOLD_RAW = os.getenv("ALERT_THRESHOLD_C", "30")
HAS_SECRET = bool(os.getenv("DB_PASSWORD"))  # сам пароль нигде не логируем
POD = socket.gethostname()

START = time.monotonic()
shutting_down = threading.Event()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("app35")

try:
    THRESHOLD = float(THRESHOLD_RAW)
except ValueError:
    THRESHOLD = 30.0
    log.warning("ALERT_THRESHOLD_C=%r не число, берём 30", THRESHOLD_RAW)


def is_alert(temp: float, threshold: float) -> bool:
    """Чистая функция: тревога, если температура выше порога."""
    return temp > threshold


class Handler(BaseHTTPRequestHandler):
    server_version = "SmartHome/" + APP_VERSION

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/health/live":
            self._send(200, {"status": "alive"})
        elif url.path == "/health/ready":
            warm = time.monotonic() - START >= WARMUP_SECONDS
            if warm and not shutting_down.is_set():
                self._send(200, {"status": "ready"})
            else:
                self._send(503, {"status": "not ready"})
        elif url.path == "/alert":
            raw = parse_qs(url.query).get("temp", [None])[0]
            try:
                temp = float(raw)
            except (TypeError, ValueError):
                self._send(400, {"error": "нужен параметр temp=<число>"})
                return
            self._send(200, {"temp_c": temp, "threshold_c": THRESHOLD,
                             "alert": is_alert(temp, THRESHOLD), "pod": POD})
        elif url.path == "/":
            self._send(200, {"service": APP_NAME, "version": APP_VERSION, "pod": POD,
                             "student_id": STU_ID, "variant": STU_VARIANT, "release": "v2"})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, fmt, *args) -> None:
        # пробы дёргают /health/* каждые несколько секунд - не засоряем лог
        if not self.path.startswith("/health/"):
            log.info("%s %s", self.address_string(), fmt % args)


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)

    def on_signal(signum, _frame) -> None:
        log.info("получен сигнал %s, останавливаемся (graceful shutdown)",
                 signal.Signals(signum).name)
        shutting_down.set()  # readiness сразу станет 503
        # shutdown() нельзя вызывать из потока, который крутит serve_forever()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)

    log.info("старт сервиса %s версии %s, pod=%s, порт=%d", APP_NAME, APP_VERSION, POD, PORT)
    log.info("STU_ID=%s STU_VARIANT=%s", STU_ID, STU_VARIANT)
    log.info("ALERT_THRESHOLD_C=%s (из ConfigMap)", THRESHOLD)
    log.info("DB_PASSWORD из Secret: %s", "задан" if HAS_SECRET else "НЕ задан")

    server.serve_forever()
    server.server_close()
    log.info("сервис остановлен корректно")


if __name__ == "__main__":
    main()

