"""Condition indicators, not calibrated health percentages or failure probabilities."""
import numpy as np
import pandas as pd

def condition_summary(scores, threshold: float, window: int = 30) -> dict:
    values = np.asarray(scores, dtype=float)[-window:]
    if not len(values):
        return {'status': 'Unknown', 'priority': 'Unavailable', 'exceedance_fraction': None, 'trend': None}
    fraction = float(np.mean(values > threshold))
    trend = float(np.polyfit(np.arange(len(values)), values, 1)[0]) if len(values) > 1 else 0.
    return {'status': 'Critical' if fraction >= .5 else 'Warning' if fraction > 0 else 'Normal',
            'priority': 'Review promptly' if fraction >= .5 else 'Inspect trend' if fraction > 0 else 'Routine monitoring',
            'exceedance_fraction': fraction, 'trend': trend,
            'meaning': 'Recent score exceedance burden; not physical remaining life or failure probability'}

def interval_labels(timestamps, events: pd.DataFrame):
    labels = np.zeros(len(timestamps), dtype=int)
    for event in events.itertuples():
        labels[(timestamps >= pd.Timestamp(event.start)) & (timestamps <= pd.Timestamp(event.end))] = 1
    return labels

def downtime_scenario(hours: float, cost_per_hour: float, repair_cost: float = 0) -> float:
    if min(hours, cost_per_hour, repair_cost) < 0:
        raise ValueError('Financial assumptions must be nonnegative')
    return hours * cost_per_hour + repair_cost
