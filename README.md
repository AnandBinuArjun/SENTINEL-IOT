# SENTINEL-IOT

Developer: Anand Binu Arjun

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Flask](https://img.shields.io/badge/Flask-Dashboard-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Docker Compose](https://img.shields.io/badge/Docker%20Compose-Optional-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![License](https://img.shields.io/badge/License-Educational-blue)](#license)

Global IoT botnet early-warning sensor network that emulates exposed IoT services, captures hostile activity, and provides real-time threat intelligence through a backend API and SOC-style dashboard.

## Table of Contents

- Overview
- Why This Project Matters
- Key Features
- Migration Highlights (MySQL + Redis)
- System Architecture
- End-to-End Data Flow
- Database Schema
- API Reference
- Project Structure
- Prerequisites
- Installation
- Environment Configuration
- Running the System
- Docker Compose for MySQL + Redis
- Validation and Smoke Test
- Troubleshooting
- Security Notes
- Interview Talking Points
- Roadmap
- Contributing
- License

## Overview

SENTINEL-IOT simulates weakly protected IoT-facing services (SSH and Telnet) to attract opportunistic attackers. It captures brute-force attempts and command behavior, persists attack metadata, and exposes live metrics for defenders.

### Current Production-Like Stack

- Sensors: Python socket-based Telnet and Paramiko-based SSH emulation
- Ingestion: Shared attack logger and persistence layer
- Backend API: FastAPI
- Dashboard UI: Flask + Jinja templates
- Primary Database: MySQL
- Cache Layer: Redis
- Fallback Database: SQLite (local/dev mode)

## Why This Project Matters

Most systems block and discard attack traffic. SENTINEL-IOT captures and operationalizes that traffic into actionable threat intelligence:

- Who is attacking (source IP concentration)
- How they attack (service/type distribution)
- How active campaigns are evolving (time-based attack trends)

## Key Features

- Multi-service deception surface: Telnet and SSH
- Real-time attack event ingestion
- MySQL-backed persistence for scalable query patterns
- Redis-backed hot-path caching for dashboard and feed endpoints
- Cache invalidation on writes for freshness
- Clean fallback to SQLite in development
- Simple Windows scripts for one-click startup

## Migration Highlights (MySQL + Redis)

This repository was upgraded from a direct SQLite-centric flow to a layered storage architecture:

1. Persistence abstraction introduced in backend data layer
2. Attack event storage moved to MySQL
3. Dashboard and top-IP API reads cached in Redis
4. Cache invalidation implemented after new attack writes
5. SQLite kept as fallback for fast local portability

## System Architecture

```mermaid
flowchart LR
    A[Attacker Botnet Node] --> B[Telnet Emulator 2323]
    A --> C[SSH Emulator 2222]

    B --> D[Brute Logger]
    C --> D

    D --> E[(MySQL attacks/malware)]

    E --> F[FastAPI Backend]
    F <--> G[(Redis Cache)]

    F --> H[Flask Dashboard]
    F --> I[Threat Feed Consumer]
```

## End-to-End Data Flow

```mermaid
sequenceDiagram
    participant X as External Attacker
    participant T as Telnet/SSH Sensor
    participant L as Brute Logger
    participant M as MySQL
    participant R as Redis
    participant A as FastAPI
    participant D as Dashboard

    X->>T: Login attempt / brute-force event
    T->>L: log_attempt(ip, service, creds)
    L->>M: INSERT attack event
    L->>R: Invalidate cached stats/feed
    D->>A: GET /dashboard/stats
    A->>R: Try cache
    alt Cache miss
        A->>M: Query aggregate metrics
        A->>R: Cache computed response
    end
    A-->>D: JSON metrics
```

## Database Schema

### attacks

- id: BIGINT PRIMARY KEY AUTO_INCREMENT
- ip: VARCHAR(64) NOT NULL
- type: VARCHAR(64) NOT NULL
- timestamp: DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP

Indexes:

- idx_attacks_ip
- idx_attacks_ts
- idx_attacks_type

### malware

- id: BIGINT PRIMARY KEY AUTO_INCREMENT
- hash: VARCHAR(128) NOT NULL
- family: VARCHAR(128)
- timestamp: DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP

## API Reference

### GET /

Health endpoint.

Example response:

```json
{
  "status": "active",
  "system": "SENTINEL-IoT"
}
```

### GET /feed/ips

Returns top attacking IPs (Redis-cached).

Example response:

```json
[
  { "ip": "192.0.2.10", "count": 57 },
  { "ip": "198.51.100.3", "count": 23 }
]
```

### GET /dashboard/stats

Returns dashboard metrics (Redis-cached).

Example response:

```json
{
  "attacks_today": 124,
  "total_attacks": 9321,
  "active_campaigns": 3,
  "top_country": "198.51.100.3",
  "recent_activity": [
    {
      "source": "198.51.100.3",
      "port": "23/22",
      "signature": "Auth.Brute.telnet",
      "status": "Logged",
      "timestamp": "2026-04-14T10:33:24"
    }
  ]
}
```

## Project Structure

```text
SENTINEL-IOT/
  backend/
    api.py
    correlation_engine.py
    db.py
    geoip.py
  dashboard/
    app.py
    templates/
      index.html
    static/
      css/
        index.css
  sensor/
    telemetry_client.py
    capture/
      brute_logger.py
      downloader.py
      payload_sniffer.py
    services/
      ssh_emulator.py
      telnet_emulator.py
      http_admin_emulator.py
      upnp_emulator.py
  compliance/
  docs/
  docker-compose.yml
  .env.example
  requirements.txt
  setup.bat
  start_all.bat
```

## Prerequisites

- Windows 10/11 (or Linux/macOS with equivalent commands)
- Python 3.10+
- pip
- Optional but recommended: Docker Desktop (for MySQL + Redis)

## Installation

### 1) Clone and enter project

```bash
git clone https://github.com/AnandBinuArjun/SENTINEL-IOT.git
cd SENTINEL-IOT
```

### 2) Install Python dependencies

Windows helper script:

```bat
setup.bat
```

Or manual:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Environment Configuration

Create .env from .env.example:

```bash
copy .env.example .env
```

Recommended values for MySQL + Redis mode:

```env
HOST_IP=0.0.0.0

DASHBOARD_PORT=5000
API_PORT=8000
TELNET_PORT=2323
SSH_PORT=2222

BACKEND_URL=http://127.0.0.1:8000

DB_BACKEND=mysql
DB_PATH=backend/intel.db

MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=change_me
MYSQL_DATABASE=sentinel_iot

REDIS_URL=
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0
REDIS_CACHE_TTL_SECONDS=10

FLASK_SECRET_KEY=replace_with_long_random_value
API_SECRET_KEY=replace_with_long_random_value

LOG_LEVEL=INFO
```

SQLite fallback mode:

```env
DB_BACKEND=sqlite
DB_PATH=backend/intel.db
```

## Running the System

### Option A: Start all app components on Windows

```bat
start_all.bat
```

This starts:

- Backend API
- Dashboard
- Telnet sensor
- SSH sensor

### Option B: Start components individually

```bat
run_backend.bat
run_dashboard.bat
run_sensor_telnet.bat
run_sensor_ssh.bat
```

## Docker Compose for MySQL + Redis

A ready file exists: docker-compose.yml

Start infra:

```bash
docker compose up -d
```

Check status:

```bash
docker compose ps
```

Stop infra:

```bash
docker compose down
```

Reset infra + volumes:

```bash
docker compose down -v
```

If docker command is not found on Windows:

- Install Docker Desktop
- Or run MySQL/Redis manually and keep the same .env values

## Validation and Smoke Test

1. Open dashboard:
   - http://127.0.0.1:5000
2. Open backend health:
   - http://127.0.0.1:8000
3. Validate stats endpoint:
   - http://127.0.0.1:8000/dashboard/stats
4. Validate feed endpoint:
   - http://127.0.0.1:8000/feed/ips
5. Generate sensor activity by connecting to 2323/2222 and confirm records appear.

Expected outcomes:

- New attack events are persisted to MySQL
- Stats and feed endpoints return quickly on repeated calls (cache hit path)
- After new attacks, cached values refresh automatically

## Troubleshooting

### docker is not recognized

- Docker Desktop is not installed or not in PATH
- Install via winget and restart session:

```powershell
winget install -e --id Docker.DockerDesktop
```

### MySQL connection errors

- Verify MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
- Confirm port 3306 is open and container/service is healthy

### Redis cache not used

- Verify REDIS_HOST and REDIS_PORT
- Confirm Redis service is reachable on 6379
- API still works without Redis, but caching is disabled

### Sensors start but no data appears

- Confirm backend and sensors use same .env
- Check terminal output for DB insert errors
- Ensure DB_BACKEND is set correctly

## Security Notes

- Use non-root MySQL credentials in production
- Rotate all secrets from .env before deployment
- Restrict inbound ports by firewall policy
- Do not expose management ports publicly without controls
- Keep malware samples in isolated, non-executable sandbox paths

## Interview Talking Points

Use this as your concise project narrative:

- I modernized SENTINEL-IOT storage by replacing direct local persistence with a MySQL-backed data layer.
- I added Redis caching to serve real-time dashboard and feed endpoints with lower latency under repeated reads.
- I implemented write-triggered cache invalidation to balance performance and freshness.
- I preserved SQLite fallback mode for local portability and easier onboarding.

## Roadmap

- Add geo-enriched analytics (IP to country/ASN)
- Add alerting hooks for SIEM and webhooks
- Add Dockerized full stack launch (app + infra)
- Add unit/integration tests for db/cache layer
- Add role-based API auth for multi-user environments

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit focused changes
4. Open a pull request with test evidence

## License

Educational and research use. Review compliance and legal docs in compliance/ before internet-facing deployment.
