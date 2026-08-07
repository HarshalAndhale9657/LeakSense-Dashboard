"""
Hardware simulator.

Produces realistic JSON packets identical in shape to what the ESP32 emits,
so the entire stack (reader -> validator -> storage -> alerts -> dashboard)
can be developed and demonstrated with no hardware attached. Occasionally
injects a gas/flame event so alerting is observable.

The generator yields raw JSON strings -- exactly what ``readline()`` would
return from a real port -- so the reader treats real and simulated sources
identically.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Iterator


def _wave(base: float, amplitude: float, t: float, period: float) -> float:
    return base + amplitude * math.sin(2 * math.pi * t / period)


def packet_stream() -> Iterator[str]:
    """Infinite generator of simulated JSON packet strings (one per call)."""
    t = 0
    while True:
        # Base ambient readings with gentle oscillation + a slow drift.
        mq2 = int(_wave(220, 40, t, 37))
        mq5 = int(_wave(180, 30, t, 43))
        mq135 = int(_wave(300, 50, t, 53))
        temperature = round(_wave(29.5, 1.5, t, 61), 1)
        humidity = round(_wave(57.0, 4.0, t, 71), 1)

        # Periodic simulated leak: spike gas sensors for a short burst.
        leak = (t % 90) in range(60, 70)
        if leak:
            mq2 += 500
            mq5 += 450
            mq135 += 500

        # Rare simulated flame event.
        flame = (t % 150) in range(120, 123)

        gas_detected = leak or flame
        relay = gas_detected
        fan = gas_detected
        buzzer = gas_detected

        packet = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "mq2": mq2,
            "mq5": mq5,
            "mq135": mq135,
            "temperature": temperature,
            "humidity": humidity,
            "flame": flame,
            "relay": relay,
            "fan": fan,
            "buzzer": buzzer,
            "gasDetected": gas_detected,
            "gsm": "READY",
        }
        yield json.dumps(packet)
        t += 1
