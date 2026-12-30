"""TIFU-KNN and UP-CF as the papers have them, counted again in plain loops."""

import math

import build  # noqa: F401  first: it limits BLAS to one thread before numpy loads
import baskets as b

import numpy as np
import pytest

CUSTOMERS, ITEMS = 9, 14


@pytest.fixture
def shop():
    """Customers with 1 to 11 orders, as lists of sets, and the same as Orders."""
    rng = np.random.default_rng(5)
    orders = [[set(rng.integers(0, ITEMS, rng.integers(1, 5)).tolist()) for _ in range(n)] for n in (1, 2, 3, 4, 5, 7, 8, 10, 11)]
    lines = [(u, k, i) for u, some in enumerate(orders) for k, order in enumerate(some) for i in order]
    return orders, b.Orders(*np.array(lines).T, CUSTOMERS, ITEMS)


def vector(orders, m, within, between, worded):
    """One customer's, the longer groups last. worded: an order's weight by the orders after it in its group and by the groups that there are, as the paper has it, and not by all orders after it and by m groups, as the program does."""
    n = len(orders)
    sizes = [1] * n if n < m else [n // m + (g >= m - n % m) for g in range(m)]
    out, at = np.zeros(ITEMS), 0
    for g, size in enumerate(sizes):
        mean = np.zeros(ITEMS)
        for k in range(at, at + size):
            for i in orders[k]:
                mean[i] += within ** ((at + size if worded else n) - 1 - k) / size
        out, at = out + between ** ((len(sizes) if worded else m) - 1 - g) * mean, at + size
    return out / len(sizes)


def scored(method, o, setting, among=None):
    asked, out = np.arange(CUSTOMERS), np.zeros((CUSTOMERS, ITEMS))
    for at, s, scores in method(o, asked, [setting], np.arange(CUSTOMERS) if among is None else among):
        assert s == setting
        out[at] = scores
    return out


@pytest.mark.parametrize("worded", [False, True])
@pytest.mark.parametrize("among", [None, np.array([0, 2, 3, 7, 8])])
def test_tifu_knn_is_the_paper_s_sum(shop, among, worded):
    orders, o = shop
    s = b.Tifu(3, .7, 4, .9, .6, worded)
    v = np.array([vector(x, *s[2:]) for x in orders])
    got, others = scored(b.by_tifu, o, s, among), range(CUSTOMERS) if among is None else among.tolist()
    for u in range(CUSTOMERS):
        near = sorted((math.dist(v[u], v[w]), w) for w in others if w != u)[: s.k]
        np.testing.assert_allclose(got[u], s.alpha * v[u] + (1 - s.alpha) * np.mean([v[w] for _, w in near], 0), atol=1e-12)


@pytest.mark.parametrize("s", [b.Upcf(3, 5, .25), b.Upcf(0, 1, 0), b.Upcf(1, 20, 1)])
def test_up_cf_is_the_paper_s_sum(shop, s):
    orders, o = shop
    had = [set().union(*x) for x in orders]
    latest = [x[-s.r :] for x in orders]
    got = scored(b.by_upcf, o, s)
    for u in range(CUSTOMERS):
        for i in range(ITEMS):
            want = sum((len(had[u] & had[w]) / (len(had[u]) ** s.alpha * len(had[w]) ** (1 - s.alpha))) ** s.q * sum(i in x for x in latest[w]) / len(latest[w]) for w in range(CUSTOMERS) if w != u)
            assert got[u, i] == pytest.approx(want + sum(i in x for x in latest[u]) / len(latest[u]), rel=1e-9)


def test_the_highest_scores_come_first_and_equals_by_place():
    scores = np.array([[0, 3, 1, 3, 2, 2, 0], [0, 0, 5, 0, 0, 0, 0], [1, 1, 1, 1, 1, 1, 1]], float)
    assert b.first(scores, 4).tolist() == [[1, 3, 4, 5], [2, -1, -1, -1], [0, 1, 2, 3]]
