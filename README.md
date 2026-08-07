# LeakSense

**Intelligent Multi-Gas Leak Detection & Monitoring Dashboard**

A professional, real-time dashboard for an IoT-based gas-leak detection system.
An ESP32 streams sensor data over USB serial (JSON @ 115200 baud); LeakSense
validates, stores, visualises, and alerts on that data — live, with no page
refresh.

Runs **unchanged** on a Windows dev laptop and a Raspberry Pi 4 deployment.
The *only* difference between the two is the configured serial port.

---

## Features

- **Live dashboard** — sensor cards, system/hardware status, dark professional UI.
- **Real-time charts** — rolling MQ2 / MQ5 / MQ135 / temperature / humidity graphs (Chart.js + Socket.IO, 1 Hz).
- **Alerts** — edge-triggered threshold + flame detection, logged and toasted live.
- **Logs** — every packet stored in SQLite, searchable, exportable to CSV.
- **Settings** — view the serial link, live system health, and adjust gas thresholds on the fly.
- **Resilient ingestion** — background serial thread with JSON validation, auto-reconnect, and an offline watchdog. Invalid packets are ignored & logged; the app never crashes.
- **Simulator mode** — generate realistic synthetic data with no ESP32 attached, so the whole stack is demonstrable anywhere.

## Architecture

```
ESP32 ──USB Serial(115200)──▶ Serial Reader (bg thread)
                                   │  validate JSON
                                   ▼
                             SQLite (SQLAlchemy)
                                   │
                             Flask + Flask-SocketIO
                        ┌──────────┴───────────┐
                        ▼                      ▼
               Real-time dashboard        REST API
```

## Tech stack

Python 3.12 · Flask · Flask-SocketIO · Flask-SQLAlchemy · PySerial · SQLite ·
Bootstrap 5 · Chart.js · Socket.IO · Bootstrap Icons.

## Project layout

```
LeakSense/
├── app.py                # application factory + entry point
├── config.py             # env-driven configuration (Windows/Pi portable)
├── extensions.py         # shared db + socketio instances
├── requirements.txt
├── .env.example
├── serial_io/            # (not "serial" — that would shadow PySerial)
│   ├── serial_reader.py  # background ingestion thread + watchdog
│   ├── simulator.py      # synthetic packet generator
│   └── validator.py      # JSON packet validation
├── database/
│   └── models.py         # SensorData + Alert ORM models
├── routes/
│   ├── dashboard.py      # page routes
│   └── api.py            # REST API + CSV export
├── services/
│   ├── storage_service.py
│   ├── alert_service.py
│   └── socket_service.py
├── templates/            # base, dashboard, alerts, logs, settings
├── static/               # css / js / images
└── utils/logger.py       # rotating file + console logging
```

## Getting started

### 1. Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate         # Linux / Raspberry Pi
pip install -r requirements.txt
```

### 2. Configure

```powershell
copy .env.example .env              # Windows
# cp .env.example .env              # Linux
```

Edit `.env` as needed. Out of the box `SIMULATE=true`, so it runs with no
hardware. To use a real ESP32, set `SIMULATE=false` and the correct port:

| Platform      | `SERIAL_PORT` example |
|---------------|-----------------------|
| Windows       | `COM3`                |
| Raspberry Pi  | `/dev/ttyUSB0` or `/dev/ttyACM0` |

### 3. Run

```powershell
python app.py
```

Open <http://localhost:5000>.

## REST API

| Method | Endpoint         | Description                          |
|--------|------------------|--------------------------------------|
| GET    | `/api/latest`    | Most recent sensor reading           |
| GET    | `/api/history`   | Recent readings (chronological)      |
| GET    | `/api/alerts`    | Alert history                        |
| GET    | `/api/logs`      | Raw sensor rows (`?limit`, `?search`)|
| GET    | `/api/logs.csv`  | CSV export                           |
| GET    | `/api/system`    | Connection / health + thresholds     |
| POST   | `/api/settings`  | Update live gas thresholds           |

## ESP32 packet format

One JSON object per second over serial:

```json
{
  "timestamp": "2026-08-08T12:01:15",
  "mq2": 235, "mq5": 182, "mq135": 301,
  "temperature": 30.2, "humidity": 58.4,
  "flame": false, "relay": true, "fan": false, "buzzer": false,
  "gasDetected": false, "gsm": "READY"
}
```

## Deploying on Raspberry Pi 4

No code changes. Install dependencies, copy `.env`, set
`SERIAL_PORT=/dev/ttyUSB0` and `SIMULATE=false`, then run `python app.py`
(optionally as a `systemd` service for 24/7 operation). The dashboard is
reachable from any device on the LAN at `http://<pi-ip>:5000`.

## Roadmap

User auth · MQTT · GSM SMS delivery + logs · multiple ESP32 nodes ·
camera integration · Pi GPIO · historical analytics · OTA firmware trigger.

## License

Proprietary — internal project.
