# Dataset provenance and contracts

## HAI 21.03

Official source: https://github.com/icsdataset/hai. Selected release: `hai-21.03`.
Three normal training files and five labelled test files are distributed as gzip CSV.
The downloader resolves the repository commit, downloads immutable URLs, checks each
Git blob digest and gzip CRC, then records SHA-256 checksums. Raw bytes remain intact.
`time` is the timestamp; all `attack*` columns are excluded from input features.
Global `attack` is historical evaluation ground truth, never evidence available to a live detector.

**Important chronology finding:** train1 starts July 11, 2020, while test1 starts
July 7. train2/train3 occur after the July test files. The supplied full experiment
therefore fits the first 70% of train1, calibrates on its last 30%, and evaluates
test4/test5, which occur later. All eight files are downloaded, but the others are
not used in this strict temporal study. Twelve configured sensors cover the three
processes. This is NOT a complete official-release benchmark. Report this protocol
alongside every result. Do not compare its numbers directly with full-release eTaPR.

The repository recommends eTaPR. This project implements explicit point metrics and
alert-based event metrics instead; it does not claim eTaPR equivalence. A labelled
attack interval does not identify a confirmed physical root cause.

The repository's License section states **CC BY-SA 4.0**, while its indexing
metadata lists CC BY 4.0. Retain the stronger ShareAlike attribution notice and
clarify the discrepancy with maintainers before redistributing adaptations. Cite
Shin, Lee, Yun and Min (2021), DOI 10.1145/3474718.3474719. Raw data are excluded
from Git; local derived reports retain dataset attribution. License-section source:
https://github.com/icsdataset/hai#license

## MetroPT-3, UCI dataset 791

Source: https://archive.ics.uci.edu/dataset/791/metropt+3+dataset
DOI: https://doi.org/10.24432/C5VW3R
Attribution: Davari, N., Veloso, B., Ribeiro, R., and Gama, J. (2021), MetroPT-3
Dataset, UCI Machine Learning Repository. License: CC BY 4.0.

The official ZIP contains `MetroPT3(AirCompressor).csv` and documentation. The
dataset reports 1,516,948 rows and 15 sensor features. Preserve the ID column in raw
data but exclude it from modeling. The actual CSV spells two tags `DV_eletric` and
`Towers`; never silently assume corrected tag names. Sampling frequency is described
inconsistently as 1 Hz and 0.1 Hz on the source page; use observed timestamp differences.

`configs/metro_failures.csv` transcribes the four source failure intervals using ISO
dates. It does not create row-level verified diagnostic labels: interval labels
only mark the broad reported event windows. The source contains an inconsistent
maintenance-date entry ('30Apr' attached to a May event). No maintenance dates,
time-since-maintenance features, or run-to-failure labels are inferred from it.
Four intervals from one unit are insufficient here for dependable supervised risk
calibration or a representative RUL study. We use condition monitoring and report
exploratory warnings at 30 min, 1 h, 6 h and 24 h only where telemetry covers the
lookback. These are study horizons, not validated operational warning requirements.

Train before March 1, calibrate March, final test from April 1. Complete documented
failure windows lie in the test partition. No claims of supervised generalization
are made. A reported failure can contain telemetry gaps: contiguous labelled
segments and independent failure reports must be counted separately.

## Download and integrity

```bash
python -m scripts.download_data --dataset all
```

The downloader fails on partial transport, corrupt archives, Git blob mismatches,
or an existing unverified file. `.part` files are never accepted as complete data.
UCI does not expose an independently authenticated SHA-256 in the inspected source;
our recorded checksum detects subsequent local changes, not upstream authenticity.
HTTPS and archive CRC provide additional checks. Raw checksums are included in
experiment summaries. Schema and timestamp checks run during ingestion.

Manual fallback:

1. Open the HAI source, select `hai-21.03`, download `train1.csv.gz` through
   `train3.csv.gz` and `test1.csv.gz` through `test5.csv.gz`. Put them in
   `data/raw/hai/` without changing bytes or names. This release does not need LFS.
2. Open the UCI source and click Download. Keep the ZIP in `data/raw/metro/` and
   extract the CSV and PDF there. Exact official download URL:
   https://archive.ics.uci.edu/static/public/791/metropt%2B3%2Bdataset.zip
3. Run `python -m scripts.verify_data` and then the full experiment. Manual files
   are checked locally; provenance remains a user responsibility. The automatic
   downloader deliberately refuses to overwrite unverified preexisting files.

The two datasets never share fitted transformations, assets, models or timelines.
Fixtures in `data/samples/` are generated synthetic data solely for software tests.
