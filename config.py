"""
LeakSense central configuration.

All tunable values live here and are overridable via environment variables
(loaded from a local ``.env`` file when present). This keeps the codebase
portable: the *only* thing that differs between a Windows dev laptop and a
Raspberry Pi 4 deployment is the configured serial port -- no code changes.

Environment resolution order (highest priority first):
    1. Real OS environment variables
    2. Values in the project ``.env`` file
    3. The defaults defined in this module
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Absolute project root -- never hardcode platform-specific paths anywhere else.
BASE_DIR = Path(__file__).resolve().parent

# Load .env if it exists (silently ignored otherwise).
load_dotenv(BASE_DIR / ".env")


def _get_bool(name: str, default: bool) -> bool:
    """Parse a truthy/falsy environment variable."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


class Config:
    """Base configuration shared by every environment."""

    # --- Flask / security -------------------------------------------------
    SECRET_KEY: str = os.getenv("SECRET_KEY", "leaksense-dev-secret-change-me")
    DEBUG: bool = _get_bool("FLASK_DEBUG", False)

    # --- Web server -------------------------------------------------------
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = _get_int("PORT", 5000)

    # --- Serial link ------------------------------------------------------
    # Windows dev default: COM3.  On the Pi set SERIAL_PORT=/dev/ttyUSB0
    # (or /dev/ttyACM0) in the .env file -- no code change required.
    SERIAL_PORT: str = os.getenv("SERIAL_PORT", "COM3")
    BAUD_RATE: int = _get_int("BAUD_RATE", 115200)
    SERIAL_TIMEOUT: float = _get_float("SERIAL_TIMEOUT", 2.0)
    RECONNECT_INTERVAL: float = _get_float("RECONNECT_INTERVAL", 5.0)

    # Run without any hardware: generates realistic synthetic packets so the
    # dashboard is fully demonstrable on a machine with no ESP32 attached.
    SIMULATE: bool = _get_bool("SIMULATE", True)

    # --- Database ---------------------------------------------------------
    DATABASE_PATH: str = os.getenv(
        "DATABASE_PATH", str(BASE_DIR / "database" / "sensor.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:  # noqa: N802 (Flask convention)
        # Normalise to a forward-slash URI so it is valid on Windows and Linux.
        return "sqlite:///" + str(Path(self.DATABASE_PATH)).replace("\\", "/")

    # --- Logging ----------------------------------------------------------
    LOG_DIR: Path = BASE_DIR / "logs"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_MAX_BYTES: int = _get_int("LOG_MAX_BYTES", 5 * 1024 * 1024)
    LOG_BACKUP_COUNT: int = _get_int("LOG_BACKUP_COUNT", 5)

    # --- Dashboard behaviour ---------------------------------------------
    # Rolling window (seconds) kept in the live charts.
    CHART_WINDOW_SECONDS: int = _get_int("CHART_WINDOW_SECONDS", 300)
    # How many historical rows /api/history returns by default.
    HISTORY_LIMIT: int = _get_int("HISTORY_LIMIT", 300)
    # Consider the ESP32 offline if no packet arrives within this many seconds.
    OFFLINE_TIMEOUT: float = _get_float("OFFLINE_TIMEOUT", 5.0)

    # --- Gas thresholds (analog 0-4095 from ESP32 ADC) --------------------
    # A reading at/above the threshold raises an alert for that sensor.
    THRESHOLD_MQ2: int = _get_int("THRESHOLD_MQ2", 600)
    THRESHOLD_MQ5: int = _get_int("THRESHOLD_MQ5", 600)
    THRESHOLD_MQ135: int = _get_int("THRESHOLD_MQ135", 700)
    THRESHOLD_TEMPERATURE: float = _get_float("THRESHOLD_TEMPERATURE", 50.0)

    def thresholds(self) -> dict[str, float]:
        """Return the current gas/temperature thresholds as a plain dict.

        An *instance* method (not classmethod) so runtime edits made via the
        settings API -- which mutate instance attributes -- are reflected here.
        """
        return {
            "mq2": self.THRESHOLD_MQ2,
            "mq5": self.THRESHOLD_MQ5,
            "mq135": self.THRESHOLD_MQ135,
            "temperature": self.THRESHOLD_TEMPERATURE,
        }


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


_CONFIGS = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}


def get_config() -> Config:
    """Return a config *instance* selected by the APP_ENV env variable."""
    env = os.getenv("APP_ENV", "development").lower()
    return _CONFIGS.get(env, DevelopmentConfig)()
