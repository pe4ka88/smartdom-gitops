"""Простые тесты для CI: проверяют логику тревоги и константы сервиса."""
import unittest

import app


class TestAlert(unittest.TestCase):
    def test_alert_above_threshold(self):
        self.assertTrue(app.is_alert(31.0, 28.0))

    def test_no_alert_below_threshold(self):
        self.assertFalse(app.is_alert(25.0, 28.0))

    def test_no_alert_on_equal_threshold(self):
        self.assertFalse(app.is_alert(28.0, 28.0))

    def test_service_name(self):
        self.assertEqual(app.APP_NAME, "rules")


if __name__ == "__main__":
    unittest.main()
