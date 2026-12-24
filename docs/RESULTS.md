# Measured results and discussion
These tables are generated from completed real-data experiments. Synthetic fixture metrics are excluded. No plant deployment or business impact is claimed.
Experiments were run on Windows with Python 3.14.7, 16 logical CPUs and 15.7 GiB RAM. The application and complete test suite also pass under the supplied Python 3.11.18 environment. The two dependency locks record their distinct versions.
## HAI — `hai-full-9b72858518`
Test observations: 132,002. Fit/calibration/test ranges and checksums are preserved in [the validation snapshot](../reports/validated/hai/summary.json).
| Model | Precision | Recall | F1 | AP | False alerts/normal hour | Event detection |
|---|---:|---:|---:|---:|---:|---:|
| threshold | 0.1093 | 0.7466 | 0.1907 | 0.5387 | 6.5192 | 0.7059 |
| zscore | 0.1274 | 0.7244 | 0.2167 | 0.5520 | 5.5679 | 0.7059 |
| ewma | 0.1337 | 0.7648 | 0.2276 | 0.5532 | 4.1689 | 0.7647 |
| isolation_forest | 0.2130 | 0.5804 | 0.3116 | 0.3522 | 3.9451 | 0.7647 |
| one_class_svm | 0.1355 | 0.8485 | 0.2338 | 0.6768 | 5.2601 | 0.7059 |
| lof | 0.0944 | 0.8707 | 0.1703 | 0.6700 | 5.6518 | 0.8235 |
| context_threshold | 0.1274 | 0.7244 | 0.2167 | 0.5520 | 5.5679 | 0.7059 |

Recorded model-pipeline wall time: 33.37 s; CPU: 46.78 s; RSS at completion: 536.9 MiB. These exclude final artifact serialization and are not peak-memory measurements.
## METRO — `metro-full-5f0a3ab800`
Test observations: 1,071,650. Fit/calibration/test ranges and checksums are preserved in [the validation snapshot](../reports/validated/metro/summary.json).
| Model | Precision | Recall | F1 | AP | False alerts/normal hour | Event detection |
|---|---:|---:|---:|---:|---:|---:|
| threshold | 0.0000 | 0.0000 | 0.0000 | 0.0827 | 0.0000 | 0.0000 |
| zscore | 0.4628 | 0.9713 | 0.6269 | 0.3649 | 0.2881 | 1.0000 |
| ewma | 0.4580 | 0.9616 | 0.6204 | 0.5577 | 0.5066 | 1.0000 |
| isolation_forest | 0.5396 | 0.5795 | 0.5588 | 0.5060 | 0.2357 | 1.0000 |
| one_class_svm | 0.0000 | 0.0000 | 0.0000 | 0.3437 | 0.0000 | 0.0000 |
| lof | 0.5896 | 0.9409 | 0.7249 | 0.5675 | 0.2329 | 0.7500 |
| context_threshold | 0.0000 | 0.0000 | 0.0000 | 0.0831 | 0.0000 | 0.0000 |

Recorded model-pipeline wall time: 318.97 s; CPU: 416.72 s; RSS at completion: 658.4 MiB. These exclude final artifact serialization and are not peak-memory measurements.

Event detection above refers to the four documented failure intervals. The generic comparison CSV separately counts seven contiguous observed label episodes caused by telemetry gaps. These seven fragments are not seven independent failures.

| Model | 30-min warnings / evaluable failures | 1-hour warnings | 6-hour warnings | 24-hour warnings |
|---|---:|---:|---:|---:|
| threshold | 0/4 | 0/4 | 0/4 | 0/1 |
| zscore | 3/4 | 3/4 | 3/4 | 1/1 |
| ewma | 3/4 | 3/4 | 3/4 | 1/1 |
| isolation_forest | 2/4 | 2/4 | 3/4 | 1/1 |
| one_class_svm | 0/4 | 0/4 | 0/4 | 0/1 |
| lof | 2/4 | 2/4 | 2/4 | 1/1 |
| context_threshold | 0/4 | 0/4 | 0/4 | 0/1 |

Warnings are temporal associations, not proof that an alert predicted the failure. Only one 24-hour lookback met the coverage rule. High warning counts can occur with frequent false alerts.

## Interpretation

On the restricted HAI protocol, Isolation Forest improved point F1 relative to the
fixed envelope, while retaining the same event recall as EWMA and reducing its
false-alert rate slightly. Its average detected-event latency was longer than
EWMA, and its AP was lower. Approximately four false alerts per normal hour still
represents substantial operator burden. LOF detected more labelled attack episodes
but had lower precision. There is no universal winner across these metrics.

On MetroPT-3, LOF improved point F1 over Z-score, but the report-interval detection
and early-warning results must also be considered. Fixed envelopes, context
thresholds and One-Class SVM produced no detections at the frozen validation
threshold. These negative results are retained. A possible explanation is
validation-to-test distribution shift or overly conservative calibration; this
has not been established causally and the test threshold was not retuned.

Z-score and EWMA remain strong baselines. Better point F1 alone does not prove
earlier or more reliable maintenance warnings. Four failures, broad reporting
intervals, missing telemetry and a single unit preclude a general industrial
effectiveness claim. No calibrated maintenance probability or RUL was fitted.

The observed Metro file ends at 2020-09-01 03:59:50, beyond the source's general
February–August description. The actual measured timestamps govern the split.
All nine downloaded CSV files passed schema/timestamp validation. Sampling medians
are 1 second for HAI and 10 seconds for MetroPT-3.

## Corrections and reproducibility

An early software test exposed a pandas timestamp-resolution mismatch. Replay was
normalized to nanoseconds, and all saved-result metrics were recomputed with
explicit nanosecond conversion. Scores, thresholds and alerts were unchanged.
Source failure intervals are now reported independently of telemetry fragments.
The revision is recorded in each summary. A frozen report does not imply that
later source-code extensions were part of the original fitting run.

The real-data results are exploratory single-protocol measurements. Full official
HAI coverage, wider sensor ablations, official eTaPR, calibrated uncertainty,
matched control windows and out-of-asset validation remain future work. PostgreSQL,
Docker and Linux configurations have not been executed on this host.

## Three ATS-friendly resume bullets

- Built IntelliGuard, a Python/FastAPI/Streamlit industrial analytics platform with
  seven dashboard pages, nine relational tables, read-only historical replay and
  automated PDF/CSV reporting; verified with 49 automated tests on Python 3.11.
- Implemented seven statistical and machine-learning anomaly detectors with causal
  features and chronological validation; evaluated 132,002 held-out HAI observations
  and 1,071,650 held-out MetroPT-3 observations while tracking event recall and
  false alerts per operating hour.
- Achieved point F1 of 0.725 using novelty LOF versus 0.627 for Z-score on the
  specified MetroPT-3 split; documented sparse-event limitations and negative
  model results without claiming production maintenance savings or calibrated RUL.

Dataset attribution: HAI — Shin, Lee, Yun and Min (2021),
https://doi.org/10.1145/3474718.3474719; repository License section CC BY-SA 4.0
(metadata differs). MetroPT-3 — Davari, Veloso, Ribeiro and Gama (2021),
https://doi.org/10.24432/C5VW3R, CC BY 4.0. Raw datasets are not redistributed here.
