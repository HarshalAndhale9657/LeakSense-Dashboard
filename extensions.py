"""
Shared Flask extension instances.

Defining these in a standalone module (instead of inside the app factory)
avoids circular imports: services and routes can ``from extensions import db,
socketio`` without importing the application itself.
"""

from __future__ import annotations

from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

# ``threading`` async mode keeps the stack dependency-free (no eventlet/gevent)
# and works identically on Windows and Raspberry Pi.
socketio = SocketIO(cors_allowed_origins="*", async_mode="threading")

db = SQLAlchemy()
