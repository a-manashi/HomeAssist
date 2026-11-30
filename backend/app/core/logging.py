"""Structured logging configuration."""

from __future__ import annotations

import logging
import sys
from typing import Any

SENSITIVE_KEYS = {
    "password",
    "secret",
    "token",
    "authorization",
    "mysql_password",
    "mysql_root_password",
    "jwt_secret_key",
}


class RedactingFilter(logging.Filter):
    """Prevent accidental logging of secret-like values."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, dict):
            record.args = {
                key: ("***" if key.lower() in SENSITIVE_KEYS else value)
                for key, value in record.args.items()
            }
        return True


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    if root.handlers:
        for handler in list(root.handlers):
            root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
    )
    handler.addFilter(RedactingFilter())

    root.addHandler(handler)
    root.setLevel(level.upper())


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def safe_extra(**kwargs: Any) -> dict[str, Any]:
    return {
        key: ("***" if key.lower() in SENSITIVE_KEYS else value)
        for key, value in kwargs.items()
    }
