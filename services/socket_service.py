"""
Real-time broadcasting service.

Thin wrapper over Flask-SocketIO so the serial thread and alert service can
push updates to every connected browser without importing the app or knowing
Socket.IO details. Emitted events:

    * ``sensor_update`` -- a freshly stored sensor packet.
    * ``alert``         -- a newly raised alert.
    * ``status``        -- connection/health changes (e.g. ESP32 offline).
"""

from __future__ import annotations

from typing import Any

from extensions import socketio
from utils.logger import get_logger

log = get_logger("socket")


class SocketService:
    """Broadcasts domain events to connected dashboard clients."""

    @staticmethod
    def emit_sensor_update(payload: dict[str, Any]) -> None:
        socketio.emit("sensor_update", payload)

    @staticmethod
    def emit_alert(payload: dict[str, Any]) -> None:
        log.debug("Broadcasting alert: %s", payload.get("message"))
        socketio.emit("alert", payload)

    @staticmethod
    def emit_status(payload: dict[str, Any]) -> None:
        socketio.emit("status", payload)
