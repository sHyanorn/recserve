"""Right items of the lists shown to customers, and the interval of a difference between two systems."""

import numpy as np

RESAMPLES, SEED = 10_000, 42


def hits(shown, bought):
    """For each customer how many of the items shown they bought, given both as lists of items or sets of them."""
    return np.array([len(set(s) & set(b)) for s, b in zip(shown, bought, strict=True)], dtype=float)


def resampled(*columns):
    """The sums of the columns, one value a customer, over RESAMPLES draws of
    as many customers with replacement."""
    x, rng = np.stack(columns, 1), np.random.default_rng(SEED)
    return np.array([x[rng.integers(0, len(x), len(x))].sum(0) for _ in range(RESAMPLES)])


def contrast(a, b):
    """The figures of the hits a against b of the same customers: the
    difference of their means and the ratio of their sums, each with its 95%
    interval over the customers."""
    drawn = resampled(a, b)
    ratio = drawn[:, 0] / np.maximum(drawn[:, 1], 1e-9)
    return {"difference": a.mean() - b.mean(), "difference_95": np.percentile((drawn[:, 0] - drawn[:, 1]) / len(a), [2.5, 97.5]).tolist(),
            "ratio": a.sum() / max(b.sum(), 1e-9), "ratio_95": np.percentile(ratio, [2.5, 97.5]).tolist()}
