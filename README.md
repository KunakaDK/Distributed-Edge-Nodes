# Distributed Edge Nodes: Edge–Cloud IoT Pipeline

[![CI](https://github.com/KunakaDK/Distributed-Edge-Nodes/actions/workflows/ci.yml/badge.svg)](https://github.com/KunakaDK/Distributed-Edge-Nodes/actions/workflows/ci.yml)

A hybrid edge–cloud IoT architecture: an ESP32 produces sensor data, microservices on a Raspberry Pi 5 (orchestrated by K3s) process it locally, and a FastAPI service on an Azure VM stores aggregates in PostgreSQL behind Nginx and Let's Encrypt TLS. A Streamlit dashboard compares edge and cloud latency.

Team project (5 people), *Virtualisation, Cloud and Edge Computing*, ENSA Tétouan, May 2026, run as a one-week Scrum sprint. **My part was data ingestion: the ESP32 firmware (Microservice A)** and the shared data contract used by every other component. The full report (French) is in [`docs/report_projet09.pdf`](docs/report_projet09.pdf).

## Architecture

```
ESP32 (Microservice A)          Raspberry Pi 5, K3s namespace "edge"          Azure VM (South Africa North)
  generate → clamp → EMA  ──►  Microservice B: alerts + 5-min aggregation
  JSON over HTTP, 1 Hz         Microservice C: sync to cloud  ───HTTPS──►  Nginx → FastAPI → PostgreSQL 16
                                                                                    ▲
                                       Streamlit dashboard (EdgePulse) ─────────────┘
```

## Microservice A (ESP32)

- **Data contract:** one C++ struct (temperature, humidity, pressure, 3-axis acceleration and gyroscope, voltage, current, GPS) shared with the whole team.
- **Generation:** constrained pseudo-random values within physical ranges, seeded from the ESP32 hardware RNG (`esp_random()`), so the pipeline could be built before real sensors were wired.
- **Filtering at the source:** clamping to valid ranges, then exponential smoothing (70% history, 30% new reading).
- **Transport:** ISO 8601 UTC timestamps via NTP, serialised with ArduinoJson (`StaticJsonDocument<512>` to avoid heap fragmentation), posted once per second to Microservice B.

## Results reported by the team

| | Latency |
|---|---|
| Edge processing (Microservice B on the Pi) | < 10 ms |
| Cloud round trip (Tétouan → Azure South Africa North) | ≈ 670 ms |

Local 5-minute aggregation also sends far fewer messages to the cloud than forwarding every reading.

## Repository layout

```
esp32/microservice_a/   ESP32 firmware (Microservice A); copy config.example.h → config.h
cloud_api/              FastAPI + SQLAlchemy service, Dockerfile, docker-compose, Nginx config
edge/k8s/               K3s manifest for Microservice B (deployment + liveness probe)
dashboard/              EdgePulse Streamlit dashboard
scripts/                smoke tests against running services
tests/                  unit tests for the cloud API (SQLite, no services needed)
docs/                   project report
```

The source of Microservices B and C was maintained by teammates and is not in this repository; the K3s manifest for B is included for reference.

## Running

**Cloud API**

```bash
cd cloud_api
cp .env.example .env           # set POSTGRES_PASSWORD and API_KEY
docker compose up -d --build   # API on 127.0.0.1:8000, behind Nginx in production
```

**ESP32:** copy `esp32/microservice_a/config.example.h` to `config.h`, set Wi-Fi credentials and the Microservice B URL, then flash with the Arduino IDE (library: ArduinoJson).

**Dashboard**

```bash
pip install streamlit plotly pandas requests
CLOUD_API_URL=https://<your-api-host> API_KEY=<key> MICRO_B_URL=http://<pi>:8001 \
  streamlit run dashboard/edgepulse.py
```

## Development

```bash
pip install -r requirements-dev.txt
pytest                          # 7 cloud API tests on a temporary SQLite database
ruff check . && ruff format --check .
```

The same checks run on every push via GitHub Actions.
