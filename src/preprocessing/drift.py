"""Retrospective distribution drift diagnostics, never used for test-set fitting."""
import numpy as np
from scipy.stats import ks_2samp

def drift_report(training, observed, columns, max_rows=5000):
    results = []
    for column in columns:
        reference = training[column].dropna().to_numpy()
        current = observed[column].dropna().to_numpy()
        reference = reference[::max(1, len(reference)//max_rows)][:max_rows]
        current = current[::max(1, len(current)//max_rows)][:max_rows]
        if not len(reference) or not len(current):
            results.append({'sensor': column, 'status': 'unavailable'})
            continue
        distance = float(ks_2samp(reference, current).statistic)
        scale = max(float(np.std(reference)), 1e-6)
        results.append({'sensor': column, 'ks_distance': distance,
                        'median_shift_training_std': float((np.median(current)-np.median(reference))/scale),
                        'status': 'review' if distance > .2 else 'stable',
                        'caution': 'Temporal dependence and operating mode changes prevent causal drift attribution'})
    return results
