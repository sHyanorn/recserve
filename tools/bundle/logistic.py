"""The ranker of before D160, a logistic regression on each candidate by
itself (D027), for the replays of its time and the comparisons with it."""

import build  # first: it limits BLAS to one thread before numpy loads

import numpy as np
from sklearn.linear_model import LogisticRegression

RANKER = {"C": 1.0, "held_out_share": 0.2}  # inverse L2 strength, and the share of the requests held out


def fit_ranker(queries):
    """The weights and bias of a logistic regression on the raw features of
    the requests queries, each (features, labels, ...)."""
    x = np.concatenate([q[0] for q in queries]).astype(np.float64)
    # Standardized for the solver; the scaling is folded into the weights.
    mean, std = x.mean(axis=0), x.std(axis=0)
    std[std == 0] = 1
    lr = LogisticRegression(C=RANKER["C"], max_iter=1000).fit((x - mean) / std, np.concatenate([q[1] for q in queries]))
    w = lr.coef_[0] / std
    return w, float(lr.intercept_[0] - np.sum(lr.coef_[0] * mean / std))
