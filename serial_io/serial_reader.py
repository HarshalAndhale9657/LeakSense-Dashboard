"""
Serial reader background service.

Runs in its own daemon thread and never blocks Flask. Responsibilities:

    * Connect to the configured serial port (or the simulator).
    * Read line-delimited JSON packets.
    * Validate each packet; ignore & log invalid ones (never crash).
    * Persist valid packets and evaluate alerts.
    * Broadcast ``sensor_update`` / ``status`` events via Socket.IO.
    * Auto-reconnect on disconnect, retrying every ``reconnect_interval`` s.
    * Track liveness so the dashboard can show "ESP32 Offline".

Both the real hardware path and the simulator path funnel through the same
``_handle_line`` method, so behaviour is identical either way.
"""

from __future__ import annotations

import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Optional

import serial  # PySerial

from serial_io.simulator import packet_stream
from serial_io.validator import PacketError, parse_packet
from services.alert_service import AlertService
from services.socket_service import SocketService
from services.storage_service import StorageService
from utils.logger import get_logger

log = get_logger("serial")


@dataclass
class SystemState:
    """Live health snapshot shared with the API/dashboard."""

    connected: bool = False
    simulated: bool = False
    port: str = ""
    baud_rate: int = 0
    last_packet_at: Optional[str] = None
    packets_received: int = 0
    invalid_packets: int = 0
    started_at: Optional[str] = None

    def snapshot(self) -> dict:
        return asdict(self)


class SerialReader:
    """Background serial/simulator ingestion thread."""

    def __init__(
        self,
        *,
        port: str,
        baud_rate: int,
        timeout: float,
        reconnect_interval: float,
        offline_timeout: float,
        simulate: bool,
        storage: StorageService,
        alerts: AlertService,
    ):
        self.port = port
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.reconnect_interval = reconnect_interval
        self.offline_timeout = offline_timeout
        self.simulate = simulate

        self._storage = storage
        self._alerts = alerts

        self.state = SystemState(
            simulated=simulate, port=port, baud_rate=baud_rate
        )

        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._serial: Optional[serial.Serial] = None
        self._last_packet_monotonic: float = 0.0

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.state.started_at = _iso_now()
        self._thread = threading.Thread(
            target=self._run, name="serial-reader", daemon=True
        )
        self._thread.start()
        # Separate watchdog thread flags the ESP32 offline if packets stop.
        threading.Thread(
            target=self._watchdog, name="serial-watchdog", daemon=True
        ).start()
        log.info(
            "SerialReader started (simulate=%s, port=%s, baud=%s)",
            self.simulate,
            self.port,
            self.baud_rate,
        )

    def stop(self) -> None:
        self._stop.set()
        if self._serial and self._serial.is_open:
            try:
                self._serial.close()
            except Exception:  # pragma: no cover - best effort
                pass
        log.info("SerialReader stopping")

    # ------------------------------------------------------------------ #
    # Main loops
    # ------------------------------------------------------------------ #
    def _run(self) -> None:
        if self.simulate:
            self._run_simulator()
        else:
            self._run_serial()

    def _run_simulator(self) -> None:
        """Emit one simulated packet per second until stopped."""
        self._set_connected(True)
        stream = packet_stream()
        while not self._stop.is_set():
            self._handle_line(next(stream))
            time.sleep(1.0)

    def _run_serial(self) -> None:
        """Connect, read, and auto-reconnect against real hardware."""
        while not self._stop.is_set():
            try:
                self._open_port()
                self._set_connected(True)
                log.info("Connected to %s @ %s", self.port, self.baud_rate)
                self._read_loop()
            except serial.SerialException as exc:
                self._set_connected(False)
                log.error("Serial error on %s: %s", self.port, exc)
            except Exception as exc:  # never let the thread die
                self._set_connected(False)
                log.exception("Unexpected serial error: %s", exc)
            finally:
                self._close_port()

            if self._stop.is_set():
                break
            log.info("Reconnecting in %.1fs...", self.reconnect_interval)
            self._interruptible_sleep(self.reconnect_interval)

    def _read_loop(self) -> None:
        assert self._serial is not None
        while not self._stop.is_set():
            raw = self._serial.readline()
            if not raw:
                continue  # timeout tick; loop again
            try:
                line = raw.decode("utf-8", errors="replace")
            except Exception:
                continue
            self._handle_line(line)

    def _watchdog(self) -> None:
        """Mark the link offline if no packet arrives within the timeout."""
        while not self._stop.is_set():
            time.sleep(1.0)
            if not self.state.connected:
                continue
            if self._last_packet_monotonic == 0.0:
                continue
            silence = time.monotonic() - self._last_packet_monotonic
            if silence > self.offline_timeout:
                self._set_connected(False)
                log.warning("No packets for %.1fs -- ESP32 marked offline", silence)

    # ------------------------------------------------------------------ #
    # Packet handling
    # ------------------------------------------------------------------ #
    def _handle_line(self, line: str) -> None:
        try:
            packet = parse_packet(line)
        except PacketError as exc:
            self.state.invalid_packets += 1
            log.warning("Ignoring invalid packet: %s | raw=%r", exc, line[:120])
            return

        # Ensure the "connected" flag reflects fresh data (real hardware).
        if not self.state.connected:
            self._set_connected(True)

        self._last_packet_monotonic = time.monotonic()
        self.state.last_packet_at = _iso_now()
        self.state.packets_received += 1

        try:
            reading = self._storage.save_reading(packet)
            payload = reading.to_dict()
        except Exception as exc:
            log.exception("Failed to store reading: %s", exc)
            return

        SocketService.emit_sensor_update(payload)

        try:
            self._alerts.evaluate(packet)
        except Exception as exc:
            log.exception("Alert evaluation failed: %s", exc)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _open_port(self) -> None:
        self._serial = serial.Serial(
            port=self.port,
            baudrate=self.baud_rate,
            timeout=self.timeout,
        )

    def _close_port(self) -> None:
        if self._serial and self._serial.is_open:
            try:
                self._serial.close()
            except Exception:
                pass
        self._serial = None

    def _set_connected(self, value: bool) -> None:
        if self.state.connected != value:
            self.state.connected = value
            SocketService.emit_status(
                {"connected": value, "simulated": self.simulate, "port": self.port}
            )

    def _interruptible_sleep(self, seconds: float) -> None:
        self._stop.wait(timeout=seconds)


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()
