# IntelliGuard progress

## Roadmap
1. Verify sources and environment; create reproducible downloads and fixtures.
2. Validate observations, preserve raw data, create quality reports and EDA.
3. Implement causal features and seven baseline/ML detectors.
4. Implement MetroPT condition monitoring with event evaluation; gate supervised claims.
5. Implement passive HAI evidence classification and local configuration hashes.
6. Explain deviations and correlate evidence with explicit uncertainty.
7. Persist results and provide local REST APIs.
8. Implement timestamp-paced replay and seven dashboard pages.
9. Run comparable chronological experiments and export reports.
10. Test, document, and prepare portfolio materials.

## Initial findings
- Empty workspace; Python 3.14.7 available, Python 3.11 and Docker absent.
- 16 logical CPUs; approximately 100 GiB free disk; RAM query denied.
- Official sources verified. HAI 21.03 selected; separate normal train and labelled test files.
- MetroPT-3 has four reported failure intervals; maintenance date inconsistency and sampling-rate disagreement require caution.
- Default sandbox cannot resolve PyPI. Dependency installation retried through approved network execution.
- No experimental performance claims yet.

## Completed implementation and verification

- Phases 1–3: official downloads, all nine CSV schema checks, raw checksums, CSV/Parquet ingestion, quality reports, EDA, causal features and seven detectors.
- Phases 4–6: condition monitoring, four source failure intervals, coverage-aware warning horizons, passive HAI evidence, local configuration hashes, uncertain correlation hypotheses and deviation explanations.
- Phases 7–8: nine SQL tables, SQLite persistence, paginated FastAPI endpoints, replay controls and seven Streamlit pages.
- Phase 9: completed independent real-data studies, point/event/false-alert metrics, timing, resource diagnostics and PDF/CSV/PNG/SVG reports. Checked-in summaries are under `reports/validated/`.
- Phase 10: Windows Python 3.11.18 installed locally; 49 automated tests cover every dashboard page, API/replay lifecycle, data integrity, leakage prevention, alert severity and reports. Quick experiments executed under both Python 3.11 and 3.14. Final test status is recorded below.
- All nine official files validated: eight HAI files, 1,323,608 rows in total; MetroPT-3, 1,516,948 rows. Observed sampling medians are 1 s and 10 s respectively.
- Live localhost API `/health` returned `ok`; Streamlit `/_stcore/health` returned HTTP 200 after launching outside the sandbox's network boundary.
- Documentation includes source attribution, mathematical foundations, architecture/data-flow/ER diagrams, verified literature, methodology, results, installation, integration guide, demo script, 30 interview answers, three measured resume bullets and company proposal.

## Experimental results

Real-data fitting/scoring used Python 3.14.7; Python 3.11.18 application tests and fixture experiments also pass. Dependency locks preserve both environments.

| Study | Observations evaluated | Key finding |
|---|---:|---|
| HAI train1 → test4/test5, 12 tags | 132,002 | Isolation Forest F1 0.3116 vs fixed envelope 0.1907; 13/17 episodes detected; 3.945 false alerts/normal hour. This is not an operationally proven improvement. |
| Metro Feb fit / March calibration / April onward test | 1,071,650 | LOF F1 0.7249 vs Z-score 0.6269, but LOF detected 3/4 reports versus Z-score 4/4. Fixed envelope, context baseline and OCSVM missed all four at frozen thresholds. |

Detailed results, limitations and early-warning counts are in `docs/RESULTS.md`.
Synthetic fixture metrics are explicitly excluded from scientific and resume claims.

## Errors encountered and solutions

1. Default sandbox DNS prevented dependency downloads. Approved external network execution installed dependencies and official datasets; no source mirror was substituted.
2. Windows CIM RAM query was unavailable. `psutil` measured 15.7 GiB installed RAM; 16 logical CPUs were observed.
3. HAI official train/test files interleave in calendar time. The documented restricted protocol uses train1 fit/calibration and later test4/test5, retaining official membership without future training observations.
4. Pandas microsecond timestamps caused a replay `searchsorted` precision error and could distort duration-based metrics. Explicit nanosecond normalization fixed it; regression tests check known operating-hour rates. Metrics were recomputed from unchanged scores/alerts.
5. Metro's four reported failures fragmented into seven observed label episodes because of telemetry gaps. Separate documented-report evaluation now preserves the four-event denominator.
6. Uv cache writes were denied by the sandbox during dependency freezing. The lock was generated directly from installed Python 3.11 distribution metadata instead.
7. Sandboxed localhost servers could not accept cross-process HTTP connections. Services were restarted with approved host-local execution; both health checks passed. The README uses normal user-terminal commands.
8. HAI README license section and indexing metadata differ (BY-SA vs BY). Documentation records the discrepancy and retains the stronger attribution/ShareAlike notice.

## Pending capabilities and deliberate scope limits

- No validated supervised risk model, survival analysis, forecasting, RUL or combined predictive Model E; independent failure evidence is insufficient.
- No actual PLC alarm setpoints, validated cycle timing or maintenance reset features.
- No live controller adapters, deployed plant validation, notification delivery or authentication.
- Optional SHAP adapter exists but is not integrated/validated in the UI.
- Docker, PostgreSQL, Linux and CI are configured but were not run on this Windows host.
- Full official HAI benchmark, sensor ablations, eTaPR, external assets and event-level uncertainty studies remain future research.

## Next steps

Open the local dashboard, follow the five-minute demo, and review false alerts alongside event recall. Before publishing scientific claims, freeze a new evaluation protocol and obtain independent assets/events, validated engineering thresholds and operator review. See `docs/DELIVERY_STATUS.md` for exact phase commands and requirement boundaries.

## Final verification — 2026-12-24

- `python -m pytest -q` under Python 3.11.18: **49 passed in 9.24 seconds**. One upstream Starlette/httpx deprecation warning remains; no failed or skipped tests.
- Live localhost smoke test: replay start HTTP 200; pause returned `paused`; two elapsed observations were visible; six independent experiment assets were stored; report download began with the PDF signature; replay reset succeeded.
- API and dashboard were left running at `http://127.0.0.1:8000` and `http://127.0.0.1:8501`. Process records/logs are local-only under `reports/local/`.
- Checked-in validation summaries/plots/PDFs total approximately 1.13 MiB; large raw data, prediction histories, model binaries and environments remain Git-ignored.
