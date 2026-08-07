"""
Alert service.

Evaluates each incoming packet against configured thresholds and hardware
state, then logs/persists/broadcasts any alerts. Uses edge-triggering: an
alert is raised when a condition *transitions* into the alarm state, not
repeatedly for every packet while the condition persists. This keeps the
alert history readable during a sustained leak.

Future extension point: ``_dispatch_sms`` (SIM7670C GSM) is stubbed so SMS
delivery can be added without touching the detection logic.
"""

from __future__ import annotations

from typing import Any

from services.socket_service import SocketService
from services.storage_service import StorageService
from utils.logger import get_logger

log = get_logger("alerts")


class AlertService:
    """Threshold + hardware-state alert evaluation."""

    def __init__(self, storage: StorageService, thresholds: dict[str, float]):
        self._storage = storage
        self._thresholds = dict(thresholds)
        # Track which conditions are currently active for edge-triggering.
        self._active: set[str] = set()

    def update_thresholds(self, thresholds: dict[str, float]) -> None:
        self._thresholds.update(thresholds)
        log.info("Thresholds updated: %s", self._thresholds)

    def evaluate(self, packet: dict[str, Any]) -> list[dict]:
        """Check a packet, raise/clear alerts, and return newly raised ones."""
        raised: list[dict] = []

        # --- Gas sensors --------------------------------------------------
        for sensor in ("mq2", "mq5", "mq135"):
            value = _num(packet.get(sensor))
            limit = self._thresholds.get(sensor)
            if limit is None:
                continue
            if value >= limit:
                if sensor not in self._active:
                    self._active.add(sensor)
                    raised.append(
                        self._raise(
                            type="GAS",
                            sensor=sensor.upper(),
                            value=value,
                            message=f"{sensor.upper()} exceeded threshold "
                            f"({value} >= {limit})",
                            action=self._describe_action(packet),
                        )
                    )
            else:
                self._clear(sensor)

        # --- Temperature --------------------------------------------------
        temp = _num(packet.get("temperature"))
        temp_limit = self._thresholds.get("temperature")
        if temp_limit is not None:
            if temp >= temp_limit:
                if "temperature" not in self._active:
                    self._active.add("temperature")
                    raised.append(
                        self._raise(
                            type="TEMPERATURE",
                            sensor="DHT22",
                            value=temp,
                            message=f"Temperature high ({temp}C >= {temp_limit}C)",
                            action=self._describe_action(packet),
                        )
                    )
            else:
                self._clear("temperature")

        # --- Flame (digital) ---------------------------------------------
        if bool(packet.get("flame")):
            if "flame" not in self._active:
                self._active.add("flame")
                raised.append(
                    self._raise(
                        type="FLAME",
                        sensor="FLAME",
                        value=None,
                        message="Flame detected!",
                        action=self._describe_action(packet),
                    )
                )
        else:
            self._clear("flame")

        return raised

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    def _raise(self, **kwargs) -> dict:
        alert = self._storage.save_alert(**kwargs)
        payload = alert.to_dict()
        log.warning("ALERT %s | %s", payload["type"], payload["message"])
        SocketService.emit_alert(payload)
        self._dispatch_sms(payload)
        return payload

    def _clear(self, key: str) -> None:
        if key in self._active:
            self._active.discard(key)
            log.info("Condition cleared: %s", key)

    @staticmethod
    def _describe_action(packet: dict[str, Any]) -> str:
        """Summarise the hardware response reported in the packet."""
        actions = []
        if packet.get("relay"):
            actions.append("relay ON")
        if packet.get("fan"):
            actions.append("exhaust fan ON")
        if packet.get("buzzer"):
            actions.append("buzzer ON")
        return ", ".join(actions) if actions else "no action"

    def _dispatch_sms(self, payload: dict) -> None:
        """Placeholder for SIM7670C SMS dispatch (future feature)."""
        # Intentionally a no-op today; wiring point for GSM SMS + delivery logs.
        return None


def _num(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
