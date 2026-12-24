# Experimental methodology and mathematical foundations

Research question: can context-aware multivariate analytics improve reliability or
warning time over conventional threshold monitoring? The answer is empirical, and
may be negative or inconclusive.

## Inputs and quality

Raw files are immutable. CSV and Parquet loaders validate timestamps, numeric
conversion, missingness, interval gaps, constants and near-perfect correlations.
Ambiguous duplicate/out-of-order timestamps are rejected rather than silently
merged. Non-numeric sensor values become missing and are counted. No blanket
outlier removal is applied. Short missing sequences may forward-fill for at most
the configured maximum window; residual missing values use a training-fitted
median. Long outages reset feature history after 300 seconds. This fixed gap
parameter is a modeling assumption, not an industrial standard.

## Features

For window w ending at t, rolling mean is sum(x[t-w+1:t])/w; standard deviation,
minimum and maximum use that same past-inclusive window. Lag k is x[t-k]. Rate of
change is (x[t]-x[t-1])/(time[t]-time[t-1]). EWMA obeys
z[t] = alpha*x[t] + (1-alpha)*z[t-1], alpha = 2/(w+1).
Deviation subtracts a strictly prior rolling mean. COMP/mode duration is elapsed
time in the observed current state; it is not total equipment age or measured
cycle duration when a cycle begins before the observed segment. TP3 minus
Reservoirs captures a pressure relationship. Labels, IDs and attack sublabels
cannot enter the feature matrix.

Windows are observation counts; inspect sampling intervals before interpreting
them in seconds. Batches use a 5*maximum-window prefix for bounded EWMA warm-up;
this yields a finite-history EWMA approximation at batch boundaries. Partition
boundaries reset history. No future observation is used. Training and validation
sampling is evenly spaced after causal feature construction. The normal training
sample supplies medians/scales; the normal calibration sample supplies the 99th
percentile score threshold. This is a nominal calibration exceedance target, not
a guaranteed test false alarm rate.

## Compared detectors

| Detector | Inputs and scoring rule |
|---|---|
| Fixed envelope | Raw sensors; training 0.5/99.5 percentiles; maximum normalized bound exceedance |
| Z-score | Raw sensors; max absolute (x-training_mean)/training_std |
| EWMA | Smoothed sensor levels; max absolute training-standardized deviation |
| Context envelope | Raw sensors standardized within observed COMP/mode; falls back to global Z-score without an available mode |
| Isolation Forest | Causal multivariate features; negative scikit-learn score_samples, larger means more unusual |
| One-Class SVM | Same standardized features; RBF boundary, nu=0.02; maximum 5,000 fitting samples |
| Novelty LOF | Same features; negative novelty score relative to sampled training neighborhood |

The fixed envelope is a **data-derived conventional-method proxy**. Actual PLC
engineering setpoints are unavailable; this project cannot establish improvement
over the original plant alarms. A tiny floor handles zero variance but can
exaggerate changes in constant signals. Investigate this effect before deployment.
LOF novelty predictions are only evaluated on held-out observations. Isolation
Forest limits tree sampling internally. All models are CPU-only and single-job
where supported. HAI lacks an explicitly configured context mode in the current
runner, so its context baseline equals global Z-score; do not claim dynamic-mode
improvement there. Metro COMP supplies a documented operating context.

## Evaluation

All thresholds are fixed before final test scoring. HAI uses the restricted
chronological protocol in DATASETS.md. Metro uses calendar splits with no failure
report split between partitions. Synthetic quick mode is excluded from scientific
claims. No test-set selection, resampling of labelled episodes, or point-adjusted
scoring is allowed.

Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = harmonic mean. The PR summary is
average precision (step-wise area), explicitly named rather than confused with
trapezoidal interpolation. Scores are higher for more anomalous observations.
Undefined PR summaries and event rates return null. Confusion matrices fix class
order [normal,event].

Alerts need three consecutive exceedances; 300-second cooldown prevents repeats.
Telemetry gaps reset persistence. New runs assign Warning to initial alerts, Critical after 30 consecutive
exceedances, or Unknown when source measurements are missing. These are configurable
review-priority labels, not validated plant-safety severity. Frozen initial runs
retain their original Warning-only annotation. Point metrics evaluate every score threshold
crossing; event metrics use actual emitted alerts. Event detection is any emitted
alert during the event; latency is first emitted alert minus event start. False
alerts per normal observed hour excludes long telemetry gaps and counts emitted
alerts, not every anomalous point. No delayed point is retrospectively relabelled.
Metro also reports results against the four source intervals separately from
contiguous observed label episodes, which may be fragmented by outages.

Early warning is the first emitted alert in a pre-event horizon; lead time is
event start minus warning time. An alert in that window is association, not proof
of predictive causality. A 24-hour horizon increases chance matches; inspect false
alarm burden and matched control windows before claiming practical value. Coverage
checks exclude incomplete lookbacks. No MAE/RMSE is reported because no validated
regression target is fitted. No supervised Model D, survival model, or RUL model is
claimed. The condition recommendation layer is a transparent rule over recent
anomaly burden, not an independently trained predictive model. Combined Model E
requires a validated maintenance target and remains future experimental work.

Runtime includes feature construction, scoring and alert explanation for each
detector. Training time includes calibration. CPU seconds and RSS at completion
are recorded; RSS is not peak memory. Compare timings only on matched hardware
and software. No confidence interval is asserted from the small event sample.

## Explanations and uncertainty

The default explanation ranks training-standardized feature deviations. It is
not an attribution to the ML prediction and not a root-cause proof. Engineering
rules suggest current/pressure-related degradation or operating change; missing
telemetry suggests sensor/communication issues. Security labels are reserved for
historical overlays. Optional Tree SHAP is available through a separate adapter,
but is not integrated into the dashboard or claimed as validated output. Only
load trusted local joblib artifacts; serialized models can execute code.
