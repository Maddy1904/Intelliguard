"""Chronological partitioning; keep contiguous labelled episodes intact."""
import numpy as np

def chronological_split(labels, train_fraction=.6, validation_fraction=.2):
    labels = np.asarray(labels)
    n = len(labels)
    a, b = int(n * train_fraction), int(n * (train_fraction + validation_fraction))
    for which in (0, 1):
        cut = [a, b][which]
        while 0 < cut < n and labels[cut] == 1 and labels[cut-1] == 1:
            cut += 1
        if which == 0:
            a = cut
        else:
            b = cut
    if not 0 < a < b < n:
        raise ValueError('Cannot create nonempty episode-safe chronological partitions')
    return slice(0, a), slice(a, b), slice(b, n)
