"""
Persistence service.

Wraps all database reads/writes so the rest of the app never touches the ORM
session directly. Every method that touches the DB does so inside a Flask
application context, because writes originate from a background serial thread.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from flask import Flask

from database.models import Alert, SensorData
from extensions import db
from utils.logger import get_logger

log = get_logger("storage")


class StorageService:
    """Data-access layer for sensor readings and alerts."""

    def __init__(self, app: Flask):
        # Keep a reference so background threads can push an app context.
        self._app = app

    # ------------------------------------------------------------------ #
    # Writes
    # ------------------------------------------------------------------ #
    def save_reading(self, packet: dict[str, Any]) -> SensorData:
        """Persist a validated sensor packet and return the stored row."""
        with self._app.app_context():
            reading = SensorData(
                timestamp=_parse_timestamp(packet.get("timestamp")),
                mq2=int(packet.get("mq2", 0)),
                mq5=int(packet.get("mq5", 0)),
                mq135=int(packet.get("mq135", 0)),
                temperature=float(packet.get("temperature", 0.0)),
                humidity=float(packet.get("humidity", 0.0)),
                flame=bool(packet.get("flame", False)),
                relay=bool(packet.get("relay", False)),
                fan=bool(packet.get("fan", False)),
                buzzer=bool(packet.get("buzzer", False)),
                gas_detected=bool(packet.get("gasDetected", False)),
                gsm=str(packet.get("gsm", "UNKNOWN")),
            )
            db.session.add(reading)
            db.session.commit()
            db.session.refresh(reading)
            db.session.expunge(reading)
            return reading

    def save_alert(
        self,
        *,
        type: str,
        sensor: str,
        value: float | None,
        message: str,
        action: str | None = None,
    ) -> Alert:
        """Persist an alert event and return the stored row."""
        with self._app.app_context():
            alert = Alert(
                type=type,
                sensor=sensor,
                value=value,
                message=message,
                action=action,
            )
            db.session.add(alert)
            db.session.commit()
            db.session.refresh(alert)
            db.session.expunge(alert)
            return alert

    # ------------------------------------------------------------------ #
    # Reads
    # ------------------------------------------------------------------ #
    def latest_reading(self) -> dict | None:
        with self._app.app_context():
            row = (
                db.session.query(SensorData)
                .order_by(SensorData.id.desc())
                .first()
            )
            return row.to_dict() if row else None

    def history(self, limit: int = 300) -> list[dict]:
        """Return the most recent ``limit`` readings in chronological order."""
        with self._app.app_context():
            rows = (
                db.session.query(SensorData)
                .order_by(SensorData.id.desc())
                .limit(limit)
                .all()
            )
            return [r.to_dict() for r in reversed(rows)]

    def alerts(self, limit: int = 100) -> list[dict]:
        with self._app.app_context():
            rows = (
                db.session.query(Alert)
                .order_by(Alert.id.desc())
                .limit(limit)
                .all()
            )
            return [r.to_dict() for r in rows]

    def logs(
        self, limit: int = 500, search: str | None = None
    ) -> list[dict]:
        """Return sensor rows for the logs page, optionally filtered by GSM state."""
        with self._app.app_context():
            query = db.session.query(SensorData).order_by(SensorData.id.desc())
            if search:
                like = f"%{search}%"
                query = query.filter(SensorData.gsm.ilike(like))
            rows = query.limit(limit).all()
            return [r.to_dict() for r in rows]

    def count_readings(self) -> int:
        with self._app.app_context():
            return db.session.query(SensorData).count()


def _parse_timestamp(raw: Any) -> datetime:
    """Best-effort parse of an ISO timestamp; fall back to server time."""
    if isinstance(raw, str):
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            log.debug("Unparseable timestamp %r; using server time", raw)
    return datetime.now(timezone.utc)
