# IntelliGuard

**Intelligent PLC-Based Anomaly Detection and Predictive Maintenance Platform**

A local, read only industrial analytics research project. It compares statistical
monitoring with multivariate anomaly detectors on independent HAI and MetroPT-3
datasets, then exposes calculated results through FastAPI, SQL storage, historical
replay and a seven-page Streamlit dashboard. No physical PLC is required.

This project complements existing PLC alarms and interlocks. It never changes
controller logic or sends commands to machinery. An anomaly is not automatically
a cyberattack, a verified failure, or a calibrated maintenance probability.

## Start the delivered Windows workspace

A Python 3.11 environment is installed locally as `.venv311`. From this directory,
run these commands in **two terminals**:

```powershell
.venv311/Scripts/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
```

```powershell
.venv311/Scripts/python -m streamlit run dashboard/app.py
```

Dashboard: http://127.0.0.1:8501 · API documentation: http://127.0.0.1:8000/docs

Completed local experiment artifacts are discovered automatically. Select the run,
detector and page in the sidebar. Enable **Live replay view**, choose a period and
speed, then press **Start selected period**. Pause/resume/stop/reset control only
historical playback. With replay off, the dashboard is an entire-test research view.

## Fresh Windows installation

Install Python 3.11, then:

```powershell
cd IntelliGuard
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install -r requirements-lock-py311.txt
.venv/Scripts/python -m scripts.run_experiment --mode quick
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn backend.main:app --host 127.0.0.1 --workers 1
# In another terminal:
.venv/Scripts/python -m streamlit run dashboard/app.py
```

## Fresh Linux installation

```bash
cd IntelliGuard
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.run_experiment --mode quick
python -m pytest -q
python -m uvicorn backend.main:app --host 127.0.0.1 --workers 1
# In another terminal with the environment activated:
python -m streamlit run dashboard/app.py
```

The Windows Python 3.11 lock records the tested dependency set. `requirements.txt`
provides compatible ranges for another platform. Linux and containers require
their own smoke test; the supplied CI workflow targets Ubuntu/Python 3.11.
No GPU, paid service or XGBoost/PyTorch dependency is needed for the core system.
Plan for at least 8 GiB RAM for full runs, preferably 16 GiB, and 5 GiB free storage.
Quick mode is much smaller. Raw frame loading is in memory; derived feature batches
and ML fitting samples are bounded. This is not an unlimited-scale streaming stack.

## Official data and experiments

```bash
python -m scripts.download_data --dataset all
python -m scripts.verify_data
python -m scripts.run_experiment --dataset hai --mode full
python -m scripts.run_experiment --dataset metro --mode full
```

Use `.venv311/Scripts/python` in place of `python` in the delivered Windows
workspace. The download is roughly a few hundred MB; extracted data and reports
need additional disk. Raw data, virtual environments and model binaries are not
tracked in Git. [Dataset contracts and manual fallback](docs/DATASETS.md) explain
sources, versions, attribution, integrity checks and the HAI chronology restriction.

Each run creates `reports/runs/<run_id>/` with JSON provenance, comparison CSV,
complete prediction CSV/Parquet, alert evidence, PDF, PNG/SVG figures and EDA HTML.
Models are stored under `models/`. Only load model files you created or trust.
The SQL store retains all alert summaries and the last 2,000 readings/predictions
per run; full series are in Parquet. Records from the datasets are never joined.

`--mode quick` produces deliberately synthetic test fixtures. Its metrics establish
software behavior only. **Do not put fixture accuracy on a resume or in a paper.**
See [actual results and limitations](docs/RESULTS.md) for measured real-data findings.

## Implemented capabilities and honest boundaries

| Capability | Status |
|---|---|
| CSV/Parquet ingestion, quality checks, EDA, causal features | Implemented and tested |
| Fixed envelope, Z-score, EWMA, context baseline, IF, OCSVM, novelty LOF | Implemented and compared |
| Metro condition monitoring, priorities, four-horizon retrospective warnings | Implemented; not calibrated prognosis |
| HAI passive anomalies, historical labels, local export hash checking | Implemented; no attack attribution |
| Evidence ranking and uncertain engineering hypotheses | Implemented; not verified root cause |
| Timestamp-paced replay at 1/10/50/100x and seven dashboard pages | Implemented and tested |
| FastAPI, SQLAlchemy/SQLite, local alerts, PDF/CSV exports | Implemented and tested |
| PostgreSQL and Docker configurations | Provided; local execution not verified here |
| SHAP tree adapter | Optional code; not integrated or validated in this UI |
| Distribution drift diagnostics | Implemented retrospective diagnostic; not automatic retraining |
| Supervised maintenance, survival/RUL, combined predictive model | Deferred: insufficient independent failure evidence |
| OPC UA, Modbus and OpenPLC adapters | Future work; interface only |
| Authentication, notifications, plant deployment | Future work |

The fixed-envelope baseline is learned from normal data because actual PLC
setpoints are unavailable. Results do not establish superiority over plant alarms.
The HAI study uses 12 sensor tags, train1 for fit/calibration and later test4/test5;
it is not the complete official HAI benchmark. Metro has four broad failure reports
from one unit. These limitations are part of the experiment, not hidden exceptions.

## API and storage

Read endpoints: `/health`, `/assets`, `/sensors`, `/anomalies`, `/maintenance`,
`/security-events`, `/model-performance`, `/reports`, `/predictions`, `/alerts`,
`/datasets`. Table endpoints accept `asset_id`, `offset`, and `limit` (1–1000).
Replay endpoints: POST `/simulation/start`, `/simulation/pause`,
`/simulation/resume`, `/simulation/stop`, `/simulation/reset`; GET
`/simulation/status` and `/simulation/readings`. OpenAPI is available at `/docs`.

```json
{"run_id":"hai-quick-0123456789","speed":10,"timestamp":"2020-01-01T02:40:00"}
```

Replace the example run ID with one returned by `/reports`. Unknown runs and
out-of-range timestamps are rejected. One local replay session is shared across
clients; run exactly one API worker. Environment variables are read from the
process, not automatically from `.env`. Example PowerShell PostgreSQL configuration:

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://intelliguard:local-demo-only@127.0.0.1:5432/intelliguard'
```

For containers, first create the quick artifacts, then run `docker compose up
--build`. Local SQLite is the default. Optional PostgreSQL uses `docker compose
--profile postgres up -d postgres`; set `DATABASE_URL` for the experiment and API
consistently. Containers use hostname `postgres`, host processes use `127.0.0.1`.

## Documentation and project defense

- [Progress, verification and next steps](PROGRESS.md)
- [Architecture, data flow and ER diagrams](docs/ARCHITECTURE.md)
- [Algorithms, equations and experimental protocol](docs/METHODOLOGY.md)
- [Verified literature review](docs/LITERATURE_REVIEW.md)
- [Industrial integration and operational boundaries](docs/INDUSTRIAL_INTEGRATION.md)
- [Abstract, problem statement, proposal, demo and interview preparation](docs/PORTFOLIO.md)
- [Results, negative findings and resume bullets](docs/RESULTS.md)
- [Requirements traceability and phase commands](docs/DELIVERY_STATUS.md)

The central engineering argument is testable: multivariate context may identify
behavior that single-sensor bounds miss, but extra sensitivity can also increase
false alarms. Compare both accuracy and operator burden before claiming benefit.

This directory is the standalone repository root for publishing. Keep the raw
datasets and local environments excluded. The existing parent workspace Git
repository can also track this folder; its nested GitHub Actions workflow runs
only if IntelliGuard is published as the repository root.
