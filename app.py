"""
LeakSense application entry point.

Uses the application-factory pattern so the app is testable and importable
without side effects. Running this module directly starts the Socket.IO
server *and* the background serial ingestion thread.

    python app.py

Cross-platform: identical on Windows and Raspberry Pi -- only the serial port
(SERIAL_PORT in .env) changes.
"""

from __future__ import annotations

from pathlib import Path

from flask import Flask

from config import Config, get_config
from extensions import db, socketio
from routes.api import bp as api_bp
from routes.dashboard import bp as dashboard_bp
from serial_io.serial_reader import SerialReader
from services.alert_service import AlertService
from services.storage_service import StorageService
from utils.logger import get_logger, setup_logging


def create_app(config: Config | None = None) -> Flask:
    """Build and configure the Flask application."""
    cfg = config or get_config()

    setup_logging(
        cfg.LOG_DIR,
        level=cfg.LOG_LEVEL,
        max_bytes=cfg.LOG_MAX_BYTES,
        backup_count=cfg.LOG_BACKUP_COUNT,
    )
    log = get_logger()
    log.info("Initialising LeakSense (env=%s)", type(cfg).__name__)

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(cfg)
    app.config["SECRET_KEY"] = cfg.SECRET_KEY
    app.config["SQLALCHEMY_DATABASE_URI"] = cfg.SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Ensure the database directory exists before SQLite tries to open it.
    Path(cfg.DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    socketio.init_app(app)

    with app.app_context():
        # Import models so their tables are registered before create_all().
        from database import models  # noqa: F401

        db.create_all()

    # --- Wire up services ------------------------------------------------
    storage = StorageService(app)
    alerts = AlertService(storage, cfg.thresholds())
    reader = SerialReader(
        port=cfg.SERIAL_PORT,
        baud_rate=cfg.BAUD_RATE,
        timeout=cfg.SERIAL_TIMEOUT,
        reconnect_interval=cfg.RECONNECT_INTERVAL,
        offline_timeout=cfg.OFFLINE_TIMEOUT,
        simulate=cfg.SIMULATE,
        storage=storage,
        alerts=alerts,
    )

    # Expose services to blueprints via app.extensions.
    app.extensions["leaksense"] = {
        "config": cfg,
        "storage": storage,
        "alerts": alerts,
        "reader": reader,
    }

    # --- Blueprints ------------------------------------------------------
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(api_bp)

    _register_socket_handlers(reader)

    return app


def _register_socket_handlers(reader: SerialReader) -> None:
    @socketio.on("connect")
    def _on_connect():  # pragma: no cover - side-effectful
        get_logger("socket").info("Client connected")
        socketio.emit(
            "status",
            {
                "connected": reader.state.connected,
                "simulated": reader.state.simulated,
                "port": reader.state.port,
            },
        )


def main() -> None:
    cfg = get_config()
    app = create_app(cfg)
    reader: SerialReader = app.extensions["leaksense"]["reader"]

    # Start ingestion once (guard against Flask's reloader double-start).
    reader.start()

    log = get_logger()
    log.info("Serving on http://%s:%s", cfg.HOST, cfg.PORT)
    socketio.run(
        app,
        host=cfg.HOST,
        port=cfg.PORT,
        debug=cfg.DEBUG,
        use_reloader=False,  # reloader would spawn a second serial thread
        allow_unsafe_werkzeug=True,
    )


if __name__ == "__main__":
    main()
