"""
Centralised logging setup.

Creates a ``logs/`` directory and wires up rotating file handlers plus a
console handler. Three named loggers are exposed so concerns stay separated:

    * ``leaksense``         -> logs/application.log
    * ``leaksense.serial``  -> logs/serial.log
    * ``leaksense.alerts``  -> logs/alerts.log

Rotation keeps disk usage bounded during 24/7 operation.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_CONFIGURED = False

_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATEFMT = "%Y-%m-%d %H:%M:%S"


def _make_file_handler(
    path: Path, level: int, max_bytes: int, backup_count: int
) -> RotatingFileHandler:
    handler = RotatingFileHandler(
        path, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_FORMAT, _DATEFMT))
    return handler


def setup_logging(
    log_dir: Path,
    level: str = "INFO",
    max_bytes: int = 5 * 1024 * 1024,
    backup_count: int = 5,
) -> None:
    """Configure application-wide logging. Safe to call once at startup."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Console handler shared by all loggers via the root "leaksense" logger.
    console = logging.StreamHandler()
    console.setLevel(log_level)
    console.setFormatter(logging.Formatter(_FORMAT, _DATEFMT))

    root = logging.getLogger("leaksense")
    root.setLevel(log_level)
    root.propagate = False
    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(
        _make_file_handler(
            log_dir / "application.log", log_level, max_bytes, backup_count
        )
    )

    # Dedicated serial log (child logger, also bubbles to console/application).
    serial_logger = logging.getLogger("leaksense.serial")
    serial_logger.addHandler(
        _make_file_handler(
            log_dir / "serial.log", log_level, max_bytes, backup_count
        )
    )

    # Dedicated alerts log.
    alerts_logger = logging.getLogger("leaksense.alerts")
    alerts_logger.addHandler(
        _make_file_handler(
            log_dir / "alerts.log", log_level, max_bytes, backup_count
        )
    )

    _CONFIGURED = True


def get_logger(name: str = "leaksense") -> logging.Logger:
    """Return a namespaced logger under the ``leaksense`` hierarchy."""
    if name == "leaksense" or name.startswith("leaksense."):
        return logging.getLogger(name)
    return logging.getLogger(f"leaksense.{name}")
