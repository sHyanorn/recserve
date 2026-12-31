"""Right items of the lists shown to customers, and the interval of a difference between two systems."""

import math

import numpy as np
from scipy import stats


def hits(shown, bought):
    """For each customer how many of the items shown they bought, given both as lists of items or sets of them."""
    return np.array([len(set(s) & set(b)) for s, b in zip(shown, bought, strict=True)], dtype=float)


def contrast(a, b):
    """The mean difference a - b of the hits of the same customers, and the ends of its 95% interval by Student's t. Percentiles of customers drawn again
    left out 0 for up to 9.5% of the small files of two lists that are equally good (D390)."""
    d = a - b
    half = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else math.inf
    return d.mean(), d.mean() - half, d.mean() + half
