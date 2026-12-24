"""Point and event metrics without point adjustment or test threshold tuning."""
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, average_precision_score, precision_recall_curve

def episodes(labels, timestamps=None, gap_seconds=300):
    y = np.asarray(labels).astype(bool)
    output, start = [], None
    for i, value in enumerate(y):
        gap = timestamps is not None and i > 0 and (timestamps[i]-timestamps[i-1]).total_seconds() > gap_seconds
        if start is not None and (not value or gap):
            output.append((start, i-1))
            start = None
        if value and start is None:
            start = i
    if start is not None:
        output.append((start, len(y)-1))
    return output

def evaluate(labels, scores, predicted, alerts, timestamps) -> dict:
    y, pred, alerts = np.asarray(labels), np.asarray(predicted), np.asarray(alerts)
    times = pd.DatetimeIndex(timestamps).as_unit('ns')
    precision, recall, f1, _ = precision_recall_fscore_support(y, pred, average='binary', zero_division=0)
    events = episodes(y, times)
    detected, latency, event_rows = 0, [], []
    for start, end in events:
        hits = np.flatnonzero(alerts[start:end+1])
        delay = float((times[start+hits[0]]-times[start]).total_seconds()) if len(hits) else None
        if delay is not None:
            detected += 1
            latency.append(delay)
        event_rows.append({'start': str(times[start]), 'end': str(times[end]), 'detected': bool(len(hits)), 'latency_seconds': delay})
    differences = np.diff(times.asi8) / 1e9
    typical = float(np.median(differences)) if len(differences) else 0
    durations = np.r_[np.where(differences <= 5*typical, differences, 0), typical]
    normal_hours = float(durations[y == 0].sum() / 3600)
    both = len(np.unique(y)) == 2
    pr, re, _ = precision_recall_curve(y, scores) if both else ([], [], [])
    step = max(1, len(pr)//1000)
    return {'precision': float(precision), 'recall': float(recall), 'f1': float(f1),
            'pr_auc_average_precision': float(average_precision_score(y, scores)) if both else None,
            'confusion_matrix': confusion_matrix(y, pred, labels=[0, 1]).tolist(),
            'false_positive_points': int(((y == 0) & pred).sum()),
            'false_alerts_per_normal_hour': float(((y == 0) & alerts).sum()/normal_hours) if normal_hours else None,
            'normal_observed_hours': normal_hours, 'independent_labelled_episodes': len(events),
            'event_detection_rate': detected/len(events) if events else None,
            'missed_events': len(events)-detected,
            'mean_detection_latency_seconds': float(np.mean(latency)) if latency else None,
            'positive_fraction': float(y.mean()), 'events': event_rows,
            'pr_curve': {'precision': list(map(float, pr[::step])), 'recall': list(map(float, re[::step]))}}

def early_warning(alerts, timestamps, events, horizon_seconds):
    times = pd.DatetimeIndex(timestamps).as_unit('ns')
    results = []
    for event in events.itertuples():
        start = pd.Timestamp(event.start)
        begin = start-pd.Timedelta(seconds=horizon_seconds)
        if times[0] > begin or times[-1] < start:
            continue
        mask = (times >= begin) & (times < start)
        covered = times[mask]
        # A horizon crossing a telemetry outage is not evaluable.
        if len(covered) < 2 or np.max(np.diff(covered.asi8)/1e9) > 300 or (covered[0]-begin).total_seconds() > 300 or (start-covered[-1]).total_seconds() > 300:
            continue
        hits = times[mask & np.asarray(alerts, dtype=bool)]
        results.append({'failure_start': str(start), 'horizon_seconds': horizon_seconds,
                        'warning': bool(len(hits)),
                        'lead_seconds': float((start-hits[0]).total_seconds()) if len(hits) else None})
    return results

def documented_events(alerts, timestamps, events):
    """Evaluate source failure reports without counting telemetry fragments as failures."""
    times = pd.DatetimeIndex(timestamps)
    emitted = np.asarray(alerts, dtype=bool)
    output = []
    for event in events.itertuples():
        start, end = pd.Timestamp(event.start), pd.Timestamp(event.end)
        mask = (times >= start) & (times <= end)
        if not mask.any():
            output.append({'start': str(start), 'end': str(end), 'evaluable': False, 'detected': None, 'latency_seconds': None})
            continue
        hits = times[mask & emitted]
        output.append({'start': str(start), 'end': str(end), 'evaluable': True,
                       'detected': bool(len(hits)), 'latency_seconds': float((hits[0]-start).total_seconds()) if len(hits) else None})
    evaluated = [x for x in output if x['evaluable']]
    detected = sum(x['detected'] for x in evaluated)
    return {'reported_failure_count': len(events), 'evaluable_failure_count': len(evaluated),
            'detected_failures': detected, 'missed_failures': len(evaluated)-detected,
            'detection_rate': detected/len(evaluated) if evaluated else None, 'events': output}
