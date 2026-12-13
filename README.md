# SOC Log Analysis & Anomaly Detection

A local security analytics application built for university cybersecurity coursework. It brings log ingestion, explainable detection rules, unsupervised machine learning, and analyst triage into one dashboard.

![Dashboard showing alert trends, severity and ingestion integrity for 49 synthetic events](screenshots/01-dashboard.png)

| Log exploration | Alert comparison |
| --- | --- |
| [![Normalized logs](screenshots/02-normalized-logs.png)](screenshots/02-normalized-logs.png) | [![Rule and ML alerts](screenshots/03-alert-comparison.png)](screenshots/03-alert-comparison.png) |
| **Timeline investigation** | **Detection gaps** |
| [![Correlated event timeline](screenshots/04-incident-timeline.png)](screenshots/04-incident-timeline.png) | [![Rule matches outside the latest ML decisions](screenshots/05-detection-gaps.png)](screenshots/05-detection-gaps.png) |

## Quick start

Install Docker with the Compose plugin, then run:

```bash
git clone https://github.com/agharahimov/ai-soc-log-anomaly-detection.git
cd ai-soc-log-anomaly-detection
docker compose up --build
```

Open [the dashboard](http://127.0.0.1:5173) or [the API documentation](http://127.0.0.1:8000/docs). Both ports bind to loopback. Set `SOC_WEB_PORT` and `SOC_API_PORT` to override the host ports. Compose stores SQLite data in a named volume that persists across restarts. Earlier bind-mounted databases remain in `backend/soc_mvp.db`, where the local backend can still open them.

## Demo workflow

1. Open **Sample Data** and load all six bundled files. Alternatively, upload a UTF-8 CSV, JSONL, NDJSON or structured text file in **Logs**. Text records use `key=value` fields and quoted values for messages with spaces.
2. In **Logs**, inspect the normalized records, expand individual raw records, and review the SHA-256 checksums. Timestamps use ISO 8601. Naive timestamps are treated as UTC, and offsets are converted to UTC.
3. In **Alerts**, choose rules, ML, or both. Select Isolation Forest or Local Outlier Factor and run detection. Filter by type, severity, status, host, user, or event.
4. Open an alert, save a status and analyst note, then investigate the chronological timeline. Events correlate on any available shared user, host, or IP within the selected time window.
5. Open **Model Summary** to inspect run settings and flagged counts. **Detection Gaps** compares stored rule matches with the latest run's saved decisions and reports rule-matched events outside that run separately.

## Architecture

```mermaid
flowchart LR
    Files["Uploads and bundled samples"] --> Parse["FastAPI parser and normalizer"]
    Parse --> DB[("SQLite")]
    DB --> Rules["Deterministic rules"]
    DB --> Features["Event and history features"]
    Features --> ML["Isolation Forest or LOF"]
    Rules --> DB
    ML -->|"Alerts and model decisions"| DB
    DB <-->|"Triage, timelines and comparisons"| API["FastAPI REST API"]
    API <-->|"Same-origin /api proxy"| UI["React dashboard"]
```

The backend uses Python, FastAPI, SQLAlchemy, SQLite, NumPy and scikit-learn. The frontend uses React, TypeScript, Vite and Recharts. Docker Compose runs Uvicorn and serves the production frontend through nginx.

### How detection works

- Rules evaluate timed, parsed events with usable identities. They check burst and spread-out failures, overnight logins, IP changes, repeated denials, new user-host pairings and ordered authentication/privilege sequences. A login IP change is an observation about the logs and uses no geolocation.
- ML uses categorical event and source features, severity, message length, recent failure and denial counts, observed user-host and user-IP pairings, and integrity indicators. The default minimum batch is 10 events. Isolation Forest uses seed 42 and 150 trees. LOF uses max-absolute feature scaling and a neighborhood sized to the batch.
- Both models use a default contamination setting of 0.12. An event must satisfy the model's outlier decision and the default relative-score threshold of 0.55. The 0–1 score is min–max scaled within the run. It is an outlier ranking aid with no probability interpretation. ML alert severity follows score bands, and each alert lists observed feature values for context.
- Files are deduplicated by filename, parser and checksum. Stored alerts retain their notes and status across reruns. Rule alerts are stored once per event and rule, and ML alerts once per event. The latest identical ML run is reused. Changing model settings records a new comparison while preserving earlier alerts.

## Synthetic sample evaluation

The [six sample files](sample_data/) form one 49-event batch with routine logins, credential-guessing activity, an IP change, multi-host activity, a maintenance window, and timestamp integrity issues. The table counts **distinct events**. Both models were fit and scored on this combined batch using the default settings.

| Dataset | Events | Rule matched | Isolation Forest | LOF | Rule ∩ IF | Rule ∩ LOF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `brute_force_attack.jsonl` | 8 | 8 | 3 | 1 | 3 | 1 |
| `lateral_movement_sequence.log` | 6 | 2 | 0 | 0 | 0 | 0 |
| `low_and_slow_evasion.log` | 13 | 3 | 2 | 0 | 0 | 0 |
| `noisy_admin_activity.csv` | 10 | 1 | 1 | 0 | 1 | 0 |
| `normal_auth_activity.csv` | 8 | 0 | 0 | 2 | 0 | 0 |
| `unusual_login_ip.jsonl` | 4 | 3 | 0 | 2 | 0 | 2 |
| **Combined** | **49** | **17** | **6** | **5** | **4** | **3** |

The rule engine produced 19 alerts across 17 events. The models flagged one common event. For example, LOF flagged two events in the routine-authentication sample while Isolation Forest and the rules both flagged an event during planned maintenance. The scenario filenames supply educational context and the records lack systematic ground-truth labels. These in-sample coverage counts cannot establish precision, recall, F1, or performance on another batch.

Reproduce the table from the backend directory with `python evaluate_samples.py`. The script uses an in-memory database.

## Development and verification

Use Python 3.12 and Node.js 22. From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-test.txt
(cd backend && python -m pytest -q && python check_consistency.py)
(cd frontend && npm ci && npm run build)
(cd frontend && npx playwright install chromium && npm run test:browser)
```

The browser smoke test starts a temporary FastAPI database and serves the production build through Vite preview. It exercises all sample loads, duplicate handling, rule and ML alerts, filters, triage, timelines, summaries, gap analysis and file upload. The consistency script checks frontend paths against FastAPI's registered routes and verifies the bundled sample counts. The [CI workflow](.github/workflows/ci.yml) runs these checks on Linux.

For live development, activate the virtual environment and run the first command in one terminal and the second in another:

```bash
(cd backend && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000)
(cd frontend && npm run dev)
```

## Limitations

This unauthenticated application is intended for local educational demonstrations with synthetic data. It accepts a limited set of log formats, caps uploads at 2 MiB and 5,000 records, caps the detection batch at 5,000 stored events, and displays the latest 500 records in the log view. Recoverable malformed records are retained for integrity review. Files can be checked against their ingestion checksum, but the application provides no signed chain of custody.

Rule matches require analyst validation. Timelines model temporal and entity association. An untimed alert shows only its source event. LOF can be sensitive to duplicated feature vectors and neighborhood size. The model learns from the whole local batch, including any anomalous activity present in it. The original course project explores how rules and statistical anomaly detection complement each other during triage.
