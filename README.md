# SOC Log Analysis and Anomaly Detection MVP

An educational SOC-style web application for university security coursework. Logs go in, alerts come out, and analysts can review suspicious events, compare AI alerts against baseline rules, inspect integrity issues, and reconstruct incident timelines.

## Proposed folder structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   └── types/
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
├── sample_data/
├── docker-compose.yml
└── README.md
```

## Architecture diagram

![Architecture Diagram](/Users/agasi/Documents/New%20project/docs/architecture.png)

```mermaid
flowchart LR
    A["React Frontend\nDashboard / Alerts / Timeline"] --> B["FastAPI Backend\nREST API"]
    B --> C["Parser + Normalizer\nCSV / JSONL / Text"]
    C --> D["SQLite Database\nfiles, events, alerts, notes, runs"]
    D --> E["Rule Engine\nfailed logins, unusual hour,\nimpossible travel, access denied"]
    D --> F["AI Detection\nIsolation Forest / LOF\nwith feature engineering"]
    E --> G["Alerts + Analyst Workflow"]
    F --> G
    G --> H["Timeline Reconstruction\nuser / host / IP correlation"]
    I["Sample Data Generator\nbenign noise / brute force /\nlow-and-slow / lateral movement"] --> B
```

## 1-minute presentation explanation

This system takes uploaded log files, parses them into one normalized schema, and stores both the normalized fields and the raw original record for forensic integrity. From those events, the backend extracts simple security features such as failed login bursts, unusual login hours, repeated IP use, and new user-host combinations. It then runs two detection paths in parallel: explainable rule-based detections and lightweight AI anomaly detection using scikit-learn. Both produce alerts that an analyst can triage, annotate, close, or mark as false positives. When an alert looks important, the timeline view reconstructs nearby user, host, and IP activity so the class can walk through what happened, what the AI caught, and what it missed.

## What the MVP demonstrates

- Log ingestion from CSV, JSONL, and simple structured text
- Normalization into a single event schema with raw log preservation
- File checksum tracking and ingestion metadata for integrity checks
- Feature engineering for anomaly detection with `IsolationForest` or `LocalOutlierFactor`
- Human-readable anomaly reasons instead of overclaiming AI certainty
- Rule-based detections to compare what AI catches versus what it misses
- SOC workflow: alert status, notes, false positives, and timeline reconstruction
- Demo datasets for brute force noise, benign bursts, unusual IPs, lateral movement, and low-and-slow behavior

## Backend overview

- `FastAPI` for APIs
- `SQLAlchemy` + `SQLite` for persistence
- `scikit-learn` for local anomaly detection
- Main API groups:
  - `POST /api/logs/upload`
  - `GET /api/logs`
  - `GET /api/logs/files`
  - `POST /api/detection/run`
  - `GET /api/detection/summary`
  - `GET /api/alerts`
  - `GET /api/alerts/{id}`
  - `PATCH /api/alerts/{id}`
  - `GET /api/alerts/{id}/timeline`
  - `GET /api/dashboard`
  - `GET /api/demo/datasets`
  - `POST /api/demo/load/{dataset_name}`

## Frontend pages

- Dashboard
- Logs
- Alerts
- Alert Details
- Timeline Investigation
- Model Summary
- Sample Data / Demo Loader

## Sample datasets

Files in [`/Users/agasi/Documents/New project/sample_data`](/Users/agasi/Documents/New%20project/sample_data):

- `normal_auth_activity.csv`
- `brute_force_attack.jsonl`
- `unusual_login_ip.jsonl`
- `lateral_movement_sequence.log`
- `noisy_admin_activity.csv`
- `low_and_slow_evasion.log`

These are intentionally mixed so students can demonstrate:

- obvious attacks
- benign bursts that look noisy
- simplified lateral movement
- stealthier behavior that can evade anomaly thresholds
- parsing and timestamp integrity problems

## Docker setup

Default setup for macOS and Windows:

1. Install Docker Desktop.
2. From the project root, run:

```bash
docker compose up --build
```

Or with npm from the project root:

```bash
npm run dev-all
```

3. Open:
   - Frontend: [http://localhost:5173](http://localhost:5173)
   - Backend API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Optional non-Docker local setup

### Backend on macOS or Windows

Requirements:

- Python 3.12 recommended for easiest local dependency installation

Commands:

```bash
cd backend
python -m venv .venv
```

macOS/Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend on macOS or Windows

Requirements:

- Node.js 20+

Commands:

```bash
cd frontend
npm install
npm run dev
```

The frontend expects the backend at `http://localhost:8000/api`.

## Demo flow for class presentation

1. Start the stack.
2. Go to Sample Data and load one or more bundled datasets.
3. Open Alerts and click `Run Detection`.
4. Compare AI alerts and rule alerts.
5. Open an alert detail page and add analyst notes or mark a false positive.
6. Use Timeline Investigation to reconstruct nearby activity.
7. Return to Dashboard to discuss integrity issues and model limitations.

## Educational framing

- Integrity matters: checksums, missing timestamps, out-of-order records, and parsing failures are surfaced.
- AI has limits: anomaly scoring is assistive and can miss stealthy behavior or overreact to benign bursts.
- Evasion matters: the low-and-slow sample is designed to show reduced visibility.
- Rules still matter: deterministic detections provide a baseline for comparison.
- Forensics matters: raw logs are preserved and correlated in timelines.

## Demonstrating AI Detection Limits

- The new `AI Missed Attacks` panel highlights suspicious events that match security patterns but were not promoted to AI alerts.
- This demonstrates that anomaly detection models can miss stealthy or low-and-slow attacks, especially when the behavior stays below the alert threshold.
- Rule-style logic can still identify these patterns, which is why SOC analysts should combine AI assistance with deterministic checks and human review.
- The bundled low-and-slow sample data includes a slow brute-force sequence followed by a successful login and privilege change so this gap is visible during demos.

## TODO extension points

- Add analyst labeling and validation metrics
- Add additional parsers for Windows Event Logs or firewall logs
- Add richer correlation rules and host/user baselining
- Add exportable case reports
- Add red-team scenario generators for student exercises

## Screenshots

Placeholder section for class report screenshots:

- Dashboard screenshot
- Alerts screenshot
- Alert detail screenshot
- Timeline screenshot

## Exact commands

Docker:

```bash
docker compose up --build
```

Alternative one-command launcher:

```bash
npm run dev-all
```

Consistency check:

```bash
cd backend
.venv/bin/python check_consistency.py
```

Local backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Local frontend:

```bash
cd frontend
npm install
npm run dev
```
