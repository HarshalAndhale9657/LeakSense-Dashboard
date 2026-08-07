"""
Dashboard page routes (server-rendered shells; data arrives via Socket.IO/REST).
"""

from __future__ import annotations

from flask import Blueprint, current_app, render_template

bp = Blueprint("dashboard", __name__)


def _services():
    return current_app.extensions["leaksense"]


@bp.route("/")
def index():
    return render_template("dashboard.html", active_page="dashboard")


@bp.route("/alerts")
def alerts():
    return render_template("alerts.html", active_page="alerts")


@bp.route("/logs")
def logs():
    return render_template("logs.html", active_page="logs")


@bp.route("/settings")
def settings():
    svc = _services()
    reader = svc["reader"]
    thresholds = svc["config"].thresholds()
    return render_template(
        "settings.html",
        active_page="settings",
        config=svc["config"],
        state=reader.state.snapshot(),
        thresholds=thresholds,
    )
