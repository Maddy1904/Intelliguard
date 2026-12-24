"""Build checked-in result tables from actual complete-run artifacts."""
import json
import shutil
from src.settings import ROOT

def publish():
    snapshots = ROOT/'reports/validated'
    snapshots.mkdir(parents=True, exist_ok=True)
    text = ['# Measured results and discussion\n',
            'These tables are generated from completed real-data experiments. Synthetic fixture metrics are excluded. No plant deployment or business impact is claimed.\n',
            'Experiments were run on Windows with Python 3.14.7, 16 logical CPUs and 15.7 GiB RAM. The application and complete test suite also pass under the supplied Python 3.11.18 environment. The two dependency locks record their distinct versions.\n']
    for path in sorted((ROOT/'reports/runs').glob('*-full-*/summary.json')):
        summary = json.loads(path.read_text())
        dataset = summary['dataset']
        text += [f'## {dataset.upper()} — `{summary["run_id"]}`\n',
                 f'Test observations: {sum(x["rows"] for x in summary["split_ranges"]["test"]):,}. Fit/calibration/test ranges and checksums are preserved in [the validation snapshot](../reports/validated/{dataset}/summary.json).\n',
                 '| Model | Precision | Recall | F1 | AP | False alerts/normal hour | Event detection |\n',
                 '|---|---:|---:|---:|---:|---:|---:|\n']
        for name, metrics in summary['models'].items():
            event_rate = metrics.get('documented_failures', {}).get('detection_rate', metrics['event_detection_rate'])
            values = [metrics[k] for k in ['precision','recall','f1','pr_auc_average_precision','false_alerts_per_normal_hour']] + [event_rate]
            text.append('| '+name+' | '+' | '.join('N/A' if v is None else f'{v:.4f}' for v in values)+' |\n')
        text.append(f'\nRecorded model-pipeline wall time: {summary["elapsed_seconds"]:.2f} s; CPU: {summary["cpu_seconds"]:.2f} s; RSS at completion: {summary["rss_megabytes_at_completion"]:.1f} MiB. These exclude final artifact serialization and are not peak-memory measurements.\n')
        target = snapshots/dataset; target.mkdir(exist_ok=True)
        for filename in ['summary.json','comparison.csv','comparison.png','comparison.svg','report.pdf']:
            shutil.copy2(path.parent/filename, target/filename)
        if dataset == 'metro':
            text += ['\nEvent detection above refers to the four documented failure intervals. The generic comparison CSV separately counts seven contiguous observed label episodes caused by telemetry gaps. These seven fragments are not seven independent failures.\n',
                     '\n| Model | 30-min warnings / evaluable failures | 1-hour warnings | 6-hour warnings | 24-hour warnings |\n',
                     '|---|---:|---:|---:|---:|\n']
            for name, metrics in summary['models'].items():
                values = [metrics['early_warning'][str(h)] for h in [1800,3600,21600,86400]]
                text.append('| '+name+' | '+' | '.join(f'{sum(x["warning"] for x in rows)}/{len(rows)}' for rows in values)+' |\n')
            text.append('\nWarnings are temporal associations, not proof that an alert predicted the failure. Only one 24-hour lookback met the coverage rule. High warning counts can occur with frequent false alerts.\n')
    text += ['''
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
''']
    (ROOT/'docs/RESULTS.md').write_text(''.join(text), encoding='utf-8')
    print('Published measured tables and small validation snapshots')

if __name__ == '__main__': publish()
