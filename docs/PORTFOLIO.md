# Portfolio and project defense

## Abstract

IntelliGuard is an independent, read-only platform for industrial anomaly analysis
and maintenance investigation. It evaluates conventional statistical monitoring
and multivariate machine learning using separate HAI security and MetroPT-3
compressor datasets. A causal feature pipeline, chronological calibration,
timestamp-paced historical replay, SQL-backed API and interactive dashboard make
the experiments reproducible and demonstrable without PLC hardware. Explanations
present observed deviations and uncertain hypotheses instead of asserting causes.
Maintenance functionality is limited to condition monitoring and retrospective
early-warning analysis because the available source reports do not support
dependable failure-probability or remaining-life estimation. Measured findings
are reported with false-alarm burden and event coverage, including negative results.

## Problem statement

Existing PLC alarms detect configured fault conditions and protect control
execution. They may not directly answer whether interacting signals drift across
operating modes or whether historical patterns precede a maintenance report.
An independent analytics layer can investigate these questions without changing
control software. Its value must be demonstrated against strong conventional
baselines, not assumed from the use of ML. This project makes that comparison
auditable and separates security evidence from maintenance evidence.

## Company-facing proposal

**Proposed engagement:** a bounded, read-only historian-export evaluation for one
approved asset. This is a proposal, not a claim of an existing customer deployment.

Deliverables: tag/schema inventory; quality and coverage report; baseline comparison;
operator-reviewed anomaly examples; retrospective maintenance warning analysis;
local dashboard; reproducible code; deployment risk and data-gap assessment.

Inputs required: approved sensor exports, engineering alarm setpoints, operating
mode descriptions, maintenance/failure logs, clock conventions, known normal
periods and operator review availability. No controller write access is requested.

Acceptance criteria should be agreed before evaluating a held-out period: an
operator-approved false-alert budget, event recall, useful warning lead time,
explanation quality, replay correctness and resource limits. Numerical business
targets depend on the asset; this proposal does not invent savings or uptime gains.

Milestones: data contract and risk review; baseline study; independent evaluation;
operator demonstration; decision on shadow deployment. Stop or revise the study
if data coverage or ground truth cannot support an honest conclusion. A production
pilot needs security review, ownership, support and monitoring beyond this portfolio.

## Five-minute demonstration script

1. **0:00–0:40:** Explain that PLC protection remains untouched. Open the README
   and distinguish a historical analytics demo from a deployed industrial system.
2. **0:40–1:20:** Show the independent HAI and Metro run selectors and provenance.
   Explain why the datasets cannot establish attack-versus-failure classification.
3. **1:20–2:00:** Select Live Sensor Monitoring, enable replay, select a documented
   event, start at 100x, pause and resume. Point out chronological data visibility.
4. **2:00–2:50:** Open Anomaly Detection. Show the calibrated score threshold and
   an alert's contributing deviations. Explain persistence, cooldown and uncertainty.
5. **2:50–3:35:** Select Metro Predictive Maintenance. Show condition burden and
   actual failure reports. Explain why no remaining-life countdown is displayed.
6. **3:35–4:25:** Open Model Performance. Compare a baseline and ML model using
   actual F1, false-alert rate and event recall. Discuss a negative result.
7. **4:25–5:00:** Export the PDF and CSV, show API `/docs`, and conclude with
   limitations and the additional evidence required before industrial deployment.

## Thirty technical interview questions and answers

1. **Why build this if PLCs have alarms?** To investigate historical, multivariate
   and gradual behavior outside configured alarm logic, while testing whether the
   extra analytics actually help. Safety logic remains authoritative.
2. **How is this different from SCADA?** It is a reproducible analytics experiment
   and evidence layer. SCADA can have similar capabilities; no universal functional
   superiority is claimed.
3. **Did you change PLC code?** No. All demonstrations read dataset files and
   replay past observations; there is no controller write path.
4. **Why two datasets?** HAI supports process-security experiments; Metro supports
   compressor condition analysis. Models and conclusions remain independent.
5. **Why not a single cyber/failure classifier?** Labels come from different assets
   and acquisition environments. A classifier could simply recognize the dataset.
6. **What is an anomaly?** A deviation from the fitted reference distribution. It
   can reflect a mode change, sensor issue, degradation, attack or unknown cause.
7. **How did you prevent leakage?** Use past-inclusive features, exclude labels,
   fit transformations only on training, calibrate on validation and hold out test.
8. **Why no random split?** Adjacent time-series samples are dependent and failure
   episodes would cross partitions, overstating generalization.
9. **What HAI chronology issue did you find?** Official train/test file dates
   interleave. The restricted study uses train1 and later test4/test5.
10. **How are missing values handled?** Flag quality issues, causal bounded
    forward-fill, then training median for residual missing feature values.
11. **Why keep outliers?** They may be the event of interest. Removing them before
    modeling can erase faults and invalidate evaluation.
12. **What does Isolation Forest learn?** Random partitions isolate unusual points
    with shorter paths. The score is not an attack probability.
13. **Why cap One-Class SVM fitting?** Kernel methods can be costly. A reproducible
    training sample keeps CPU and memory reasonable, with documented sampling bias.
14. **Why novelty LOF?** Novelty mode scores new observations relative to the
    training neighborhood; ordinary LOF is intended for training-set outlier finding.
15. **What is EWMA useful for?** It smooths short fluctuations and highlights
    persistent shifts, but can delay or obscure short events.
16. **How are thresholds chosen?** The default is the 99th percentile on a normal
    validation sample, chosen before evaluating final test labels.
17. **Is the fixed baseline the real PLC alarm?** No. It is a normal-data envelope;
    actual engineering limits were not supplied, so plant superiority is unproven.
18. **Why report PR metrics?** Rare anomalies can make accuracy misleading.
    Precision and recall expose false-positive and missed-event tradeoffs.
19. **Why event metrics as well?** One physical event can have many samples. Point
    metrics alone hide whether independent episodes are detected promptly.
20. **How do you measure false alarms?** Emitted alerts during non-event observed
    time divided by those operating hours, excluding long telemetry outages.
21. **What does cooldown do?** Suppresses repeated notifications, reducing operator
    load but possibly hiding closely spaced events; it is evaluated explicitly.
22. **Why no calibrated failure probability?** Four broad reports from one unit
    do not support reliable risk calibration and out-of-asset validation.
23. **Why no RUL?** There is no verified collection of complete independent
    run-to-failure trajectories with consistent reset/repair semantics.
24. **Is the condition indicator a health percentage?** No. It summarizes the
    recent fraction of anomaly-score exceedances using a declared review policy.
25. **How do explanations work?** Rank training-standardized deviations and show
    cautious engineering hypotheses. These are not verified causal attributions.
26. **Did you implement SHAP?** An optional tree-model adapter is supplied. It is
    not integrated into the tested dashboard; default evidence uses deviations.
27. **How does replay avoid future data?** It releases the elapsed prefix of
    causal held-out predictions according to historical timestamps and clock speed.
28. **How would real integration work?** An approved read-only historian/gateway
    adapter with permissions, tag contracts, load limits and operational review.
29. **What happens if ML loses?** Report the negative result and prefer the simpler
    method if its alert burden and detection utility meet the agreed requirement.
30. **What remains before publication?** Freeze the protocol, add broader assets,
    event-level uncertainty and ablations, compare official evaluation metrics,
    and reproduce on a separately held-out collection without tuning to these results.

## Research paper outline

1. Abstract: objective, independent datasets, restricted protocols, measured findings.
2. Introduction: PLC diagnostics and the incremental analytics hypothesis.
3. Related work: verified papers in LITERATURE_REVIEW.md.
4. Data: release versions, chronology, schema, event counts, licenses and limitations.
5. Methods: causal features, transformations, detectors, alert policy, condition rules.
6. Experimental protocol: fit/calibration/test boundaries, parameters, coverage,
   runtime environment and predefined metrics.
7. Results: compatible comparisons, point and event metrics, false alerts, warning
   horizons and negative findings. Do not mix synthetic results with real data.
8. Discussion: operating modes, drift, broad labels, episode fragmentation and cost.
9. Threats to validity: one compressor, selected HAI tags, sparse events, no plant
   alarm setpoints, no industrial deployment and limited causal evidence.
10. Reproducibility, data availability, conclusion and future validation plan.

## Future scope

Priority extensions are verified engineering thresholds, more independent assets
and failures, quality-aware gating, validated operating-mode models, event-level
confidence intervals and matched control-window warning studies. Only then consider
supervised classification, survival models, forecasting or RUL with suitable
targets. Production features include approved historian adapters, durable replay,
authentication, migrations, alert acknowledgement and monitored model retraining.
