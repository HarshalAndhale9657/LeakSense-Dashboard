# LeakSense Dashboard

A real-time web dashboard for a multi-gas leak detector: it reads sensor packets from an ESP32 over USB serial, stores them in SQLite, and shows live charts and alerts in the browser.

Built as the software side of a gas-leak safety prototype; it also runs with no hardware via a built-in simulator. (The related hardware/system design is in [VayuRakshak](https://github.com/HarshalAndhale9657/VayuRakshak).)

## What it does

- Live dashboard with sensor cards (MQ2, MQ5, MQ135, temperature, humidity, flame) and system status, updated over Socket.IO.
- Rolling charts of recent readings (Chart.js).
- Edge-triggered alerts: one alert when a threshold is crossed (or flame is detected), not one per packet.
- Log page with every stored packet, text search and CSV export.
- Settings page to change thresholds at runtime (in memory only; a restart reloads the `.env` values).
- Background serial thread with JSON validation, auto-reconnect and an offline watchdog; invalid packets are logged and skipped.
- Simulator mode generates synthetic packets so everything works without an ESP32.

## How it works

```mermaid
flowchart LR
  E[ESP32] -- "USB serial, JSON" --> R[Serial reader thread]
  S[Simulator] -.-> R
  R --> V[Validate] --> DB[(SQLite)]
  V --> A[Alert service]
  DB --> F[Flask + Socket.IO]
  A --> F
  F --> UI[Browser dashboard]
  F --> API[REST API / CSV]
```

The ESP32 firmware is not part of this repo; it is expected to send one JSON object per line:

```json
{"timestamp":"2026-08-08T12:01:15","mq2":235,"mq5":182,"mq135":301,"temperature":30.2,"humidity":58.4,"flame":false,"relay":true,"fan":false,"buzzer":false,"gasDetected":false,"gsm":"READY"}
```

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python app.py                    # then open http://localhost:5000
```

`SIMULATE=true` is the default in `.env.example`, so this runs without hardware. For a real ESP32 set `SIMULATE=false` and `SERIAL_PORT` (for example `COM3` on Windows or `/dev/ttyUSB0` on Linux).

| Variable | Default | Purpose |
|---|---|---|
| `SIMULATE` | `true` | Use synthetic data instead of serial |
| `SERIAL_PORT`, `BAUD_RATE` | `COM3`, `115200` | Serial link |
| `HOST`, `PORT` | `0.0.0.0`, `5000` | Web server |
| `SECRET_KEY` | placeholder | Flask secret; set your own |
| `DATABASE_PATH` | `database/sensor.db` | SQLite file |
| `THRESHOLD_MQ2/MQ5/MQ135/TEMPERATURE` | 600/600/700/50.0 | Alert thresholds (ADC 0-4095; deg C) |
| `OFFLINE_TIMEOUT`, `RECONNECT_INTERVAL` | 5.0, 5.0 | Watchdog and retry seconds |

REST endpoints: `GET /api/latest`, `/api/history`, `/api/alerts`, `/api/logs` (`?limit`, `?search`), `/api/logs.csv`, `/api/system`; `POST /api/settings`.

## Tech stack

Python, Flask, Flask-SocketIO, Flask-SQLAlchemy, PySerial, SQLite, Bootstrap 5, Chart.js.

## Limitations

- No automated tests, and no screenshots committed yet.
- Developed on Windows; the Raspberry Pi setup is intended (only the serial port changes) but has not been verified here.
- Gas thresholds are raw ADC values with no calibration; the sensors are not calibrated gas measurements.
- No authentication on the dashboard or API; CORS is open. Run on a trusted network only.
- Runtime threshold changes are not persisted. Single device only.
- Roadmap ideas (not implemented): MQTT, SMS alerts, multiple nodes, auth.

## License

MIT, see [LICENSE](LICENSE).
