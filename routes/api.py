"""
REST API blueprint.

Endpoints (all JSON):
    GET /api/latest    -- most recent sensor reading
    GET /api/history   -- recent readings (chronological); ?limit=N
    GET /api/alerts    -- alert history; ?limit=N
    GET /api/logs      -- raw sensor log rows; ?limit=N&search=TEXT
    GET /api/logs.csv  -- CSV export of sensor logs
    GET /api/system    -- system / connection health + thresholds
    POST /api/settings -- update runtime thresholds (in-memory)
"""

from __future__ import annotations

import csv
import io

from flask import Blueprint, Response, current_app, jsonify, request

bp = Blueprint("api", __name__, url_prefix="/api")


def _svc():
    return current_app.extensions["leaksense"]


@bp.get("/latest")
def latest():
    reading = _svc()["storage"].latest_reading()
    return jsonify(reading or {})


@bp.get("/history")
def history():
    limit = request.args.get("limit", type=int) or _svc()["config"].HISTORY_LIMIT
    return jsonify(_svc()["storage"].history(limit=limit))


@bp.get("/alerts")
def alerts():
    limit = request.args.get("limit", default=100, type=int)
    return jsonify(_svc()["storage"].alerts(limit=limit))


@bp.get("/logs")
def logs():
    limit = request.args.get("limit", default=500, type=int)
    search = request.args.get("search", default=None, type=str)
    return jsonify(_svc()["storage"].logs(limit=limit, search=search))


@bp.get("/logs.csv")
def logs_csv():
    limit = request.args.get("limit", default=5000, type=int)
    rows = _svc()["storage"].logs(limit=limit)

    buffer = io.StringIO()
    fieldnames = [
        "id", "timestamp", "mq2", "mq5", "mq135", "temperature", "humidity",
        "flame", "relay", "fan", "buzzer", "gasDetected", "gsm",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in reversed(rows):  # chronological in the export
        writer.writerow(row)

    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=leaksense_logs.csv"},
    )


@bp.get("/system")
def system():
    svc = _svc()
    reader = svc["reader"]
    storage = svc["storage"]
    state = reader.state.snapshot()
    state["total_records"] = storage.count_readings()
    state["thresholds"] = svc["config"].thresholds()
    return jsonify(state)


@bp.post("/settings")
def update_settings():
    """Update in-memory gas thresholds from the settings page.

    Persisting to .env is intentionally out of scope; this updates the live
    alert evaluation immediately. Restarting reloads .env defaults.
    """
    svc = _svc()
    data = request.get_json(silent=True) or {}
    thresholds = {}
    for key in ("mq2", "mq5", "mq135", "temperature"):
        if key in data:
            try:
                thresholds[key] = float(data[key])
            except (TypeError, ValueError):
                return jsonify({"error": f"invalid value for {key}"}), 400

    if thresholds:
        svc["alerts"].update_thresholds(thresholds)
        # Reflect in config so /api/system and the UI show the new values.
        cfg = svc["config"]
        if "mq2" in thresholds:
            cfg.THRESHOLD_MQ2 = int(thresholds["mq2"])
        if "mq5" in thresholds:
            cfg.THRESHOLD_MQ5 = int(thresholds["mq5"])
        if "mq135" in thresholds:
            cfg.THRESHOLD_MQ135 = int(thresholds["mq135"])
        if "temperature" in thresholds:
            cfg.THRESHOLD_TEMPERATURE = float(thresholds["temperature"])

    return jsonify({"ok": True, "thresholds": svc["config"].thresholds()})
