"""
JSON packet validation.

Guards the ingestion pipeline: only well-formed packets with the required
fields and correct types are accepted. Invalid packets are rejected (and
logged by the caller) rather than crashing the reader.
"""

from __future__ import annotations

import json
from typing import Any

# Required keys and their coercion function. Missing/renamed keys -> reject.
_NUMERIC_FIELDS = ("mq2", "mq5", "mq135", "temperature", "humidity")
_BOOL_FIELDS = ("flame", "relay", "fan", "buzzer", "gasDetected")


class PacketError(ValueError):
    """Raised when a serial line cannot be parsed into a valid packet."""


def parse_packet(raw_line: str) -> dict[str, Any]:
    """Parse and validate one raw serial line into a normalised packet dict.

    Raises :class:`PacketError` on any structural or type problem.
    """
    raw_line = raw_line.strip()
    if not raw_line:
        raise PacketError("empty line")

    try:
        data = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        raise PacketError(f"invalid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise PacketError("packet is not a JSON object")

    packet: dict[str, Any] = {}

    for field in _NUMERIC_FIELDS:
        if field not in data:
            raise PacketError(f"missing field: {field}")
        packet[field] = _coerce_number(data[field], field)

    for field in _BOOL_FIELDS:
        # gasDetected can be derived; treat missing booleans as False.
        packet[field] = bool(data.get(field, False))

    packet["gsm"] = str(data.get("gsm", "UNKNOWN"))
    packet["timestamp"] = data.get("timestamp")  # optional; storage fills in

    return packet


def _coerce_number(value: Any, field: str) -> float | int:
    try:
        if isinstance(value, bool):  # bool is a subclass of int -- reject
            raise ValueError
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise PacketError(f"field {field!r} is not numeric: {value!r}") from exc
    # Keep gas sensors integer-typed; temperature/humidity stay float.
    if field in ("mq2", "mq5", "mq135"):
        return int(num)
    return num
