# ---- Стадия 1: сборка/проверка ----
FROM python:3.12-alpine AS builder
WORKDIR /build
COPY app.py .
# Сборка падает, если в коде синтаксическая ошибка
RUN python -m py_compile app.py

# ---- Стадия 2: финальный образ ----
FROM python:3.12-alpine
ARG APP_VERSION=0.1.0
LABEL org.bstu.course="RSIOT" \
      org.bstu.student.id="230254" \
      org.bstu.variant="35" \
      org.bstu.student.slug="230254-v35"
ENV PYTHONUNBUFFERED=1 \
    PORT=8115 \
    APP_NAME=rules \
    APP_VERSION=${APP_VERSION}
# non-root: числовой UID, чтобы Kubernetes мог проверить runAsNonRoot
RUN addgroup -S -g 10001 app && adduser -S -u 10001 -G app app
WORKDIR /app
COPY --from=builder --chown=app:app /build/app.py .
USER 10001:10001
EXPOSE 8115
STOPSIGNAL SIGTERM
# exec-форма: python = PID 1 и получает SIGTERM напрямую
CMD ["python", "app.py"]
