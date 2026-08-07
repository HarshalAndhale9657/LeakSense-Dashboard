"""
SQLAlchemy ORM models for LeakSense.

Two tables:
    * ``sensor_data`` -- one row per validated packet (1 Hz).
    * ``alerts``      -- one row per raised alert event.
"""

from __future__ import annotations

from datetime import datetime, timezone

from extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SensorData(db.Model):
    """A single sensor reading received from the ESP32."""

    __tablename__ = "sensor_data"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    # Packet timestamp (from ESP32 if provided, else server receive time).
    timestamp = db.Column(db.DateTime, nullable=False, index=True, default=_utcnow)

    mq2 = db.Column(db.Integer, nullable=False, default=0)
    mq5 = db.Column(db.Integer, nullable=False, default=0)
    mq135 = db.Column(db.Integer, nullable=False, default=0)
    temperature = db.Column(db.Float, nullable=False, default=0.0)
    humidity = db.Column(db.Float, nullable=False, default=0.0)

    flame = db.Column(db.Boolean, nullable=False, default=False)
    relay = db.Column(db.Boolean, nullable=False, default=False)
    fan = db.Column(db.Boolean, nullable=False, default=False)
    buzzer = db.Column(db.Boolean, nullable=False, default=False)
    gas_detected = db.Column(db.Boolean, nullable=False, default=False)
    gsm = db.Column(db.String(32), nullable=False, default="UNKNOWN")

    def to_dict(self) -> dict:
        """Serialise to the JSON shape the frontend consumes."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "mq2": self.mq2,
            "mq5": self.mq5,
            "mq135": self.mq135,
            "temperature": self.temperature,
            "humidity": self.humidity,
            "flame": self.flame,
            "relay": self.relay,
            "fan": self.fan,
            "buzzer": self.buzzer,
            "gasDetected": self.gas_detected,
            "gsm": self.gsm,
        }


class Alert(db.Model):
    """A logged alert event (threshold breach, flame, etc.)."""

    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    timestamp = db.Column(db.DateTime, nullable=False, index=True, default=_utcnow)
    type = db.Column(db.String(32), nullable=False)  # GAS | FLAME | TEMPERATURE ...
    sensor = db.Column(db.String(32), nullable=False)
    value = db.Column(db.Float, nullable=True)
    message = db.Column(db.String(255), nullable=False)
    action = db.Column(db.String(255), nullable=True)  # action taken by hardware

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "type": self.type,
            "sensor": self.sensor,
            "value": self.value,
            "message": self.message,
            "action": self.action,
        }
