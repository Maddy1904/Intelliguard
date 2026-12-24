# Requirements traceability and phase commands

All commands below run from the IntelliGuard root with the project environment
active. On the delivered Windows machine, replace `python` with
`.venv311/Scripts/python`.

| Phase | Implemented files and verification | Reproduce |
|---|---|---|
| 1 | Official downloader, nine-file validation, immutable raw archives, local Python 3.11 environment | `python -m scripts.download_data --dataset all`; `python -m scripts.verify_data` |
| 2 | `loader.py`, quality JSON, EDA statistics/correlation/distribution/time-series exports | `python -m scripts.run_experiment --mode quick`; inspect `reports/runs/*/eda/` |
| 3 | Seven detector implementations, causal features and normal calibration | `python -m pytest tests/test_core.py -q` |
| 4 | Metro condition summaries, documented intervals, four lookback horizons, cost scenarios | `python -m scripts.run_experiment --dataset metro --mode full` |
| 5 | Passive security classification, local approved-export hashes, HAI test study | `python -m scripts.run_experiment --dataset hai --mode full` |
| 6 | Deviation evidence, uncertain rule-based hypotheses, optional SHAP adapter | Inspect `alerts.json`; test core correlation checks |
| 7 | Nine SQL tables, foreign keys, paginated API and structured request logs | `python -m pytest tests/test_api.py -q`; `python -m uvicorn backend.main:app --host 127.0.0.1` |
| 8 | Clock-paced replay controls, seven Streamlit pages, local HTTP integration | `python -m streamlit run dashboard/app.py`; `python -m pytest tests/test_dashboard.py -q` |
| 9 | Real-data point/event metrics, false-alert exposure, timing, CSV/PDF/PNG/SVG reports | Full experiment commands above; `python -m scripts.refresh_metrics` recomputes saved-output metrics without tuning |
| 10 | Tests, environment lock, documentation, demo and interview materials | `python -m pytest -q`; review `docs/` and `PROGRESS.md` |

## Deliberate limitations and unimplemented requirements

- No supervised Logistic Regression/Random Forest/XGBoost, survival or forecasting
  model is trained: four source failure intervals do not justify the intended
  supervised claims. Optional XGBoost/SHAP dependencies are separated.
- No RUL target, calibrated probability, validated health percentage, maintenance
  reset time or confirmed mechanical root cause is fabricated.
- Equipment state duration is implemented; validated full operating-cycle duration
  and time since maintenance require additional context and remain unimplemented.
- Model D is an unsupervised condition-monitoring approach. Model E as an
  independently validated combined predictor is deferred rather than given fake
  performance numbers. Regression MAE/RMSE is inapplicable to the current targets.
- The fixed envelope is not an actual PLC alarm setpoint benchmark. HAI does not
  currently configure an operating-mode tag for the context detector.
- Sensor drift uses retrospective distribution diagnostics. Score drift, online
  drift alarms and automatic retraining are not implemented.
- No live OPC UA/Modbus/OpenPLC adapter is supplied. Only a read-only protocol
  interface and deployment guide are implemented.
- The dashboard does not have user accounts, alert acknowledgement or outbound
  notification delivery. Alerts, recommendations and exports are local.
- Explanations use standardized deviations, not integrated SHAP. Optional SHAP
  adapter execution is not verified here.
- PostgreSQL, Docker, Linux and GitHub CI configuration are supplied but not
  executed on this Windows host. SQLite, the local API and Streamlit are tested.
- A notebook review template is included; it requires Jupyter separately and was
  not executed as a notebook. Its source reads completed artifacts only.

## Engineering rationale

Dependencies are kept CPU-friendly. Small normal-data samples cap expensive kernel
and neighborhood fitting. Training transforms remain separate from validation
thresholds. Test episodes are not randomly shuffled, and raw data are preserved
for audit. Error conditions are surfaced rather than silently replaced by fake
healthy values. Null metrics mean unavailable evidence, not zero performance.

This is a working local research prototype with explicit boundaries. It is not a
safety-certified system or a production OT security product. A defensible portfolio
explains those boundaries as carefully as it explains the dashboard.
