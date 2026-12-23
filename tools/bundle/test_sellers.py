"""sellers.py against plain counts on random events."""

import random
from collections import Counter

import build  # first: it limits BLAS to one thread before numpy loads
import numpy as np
import sellers
from sellers import CUSTOMERS, EVENTS, K, WEEK, WINDOW


def plain(rows, by):
    """The K items of the (ms, customer, item) that sold most."""
    count = Counter(i for _, _, i in rows) if by == EVENTS else Counter(i for _, i in {(u, i) for _, u, i in rows})
    return sorted(count, key=lambda i: (-count[i], i))[:K]


def test_a_week_against_a_plain_count(monkeypatch):
    """Each new customer's hits, read before their first event, and what the lists owe to one customer at the start."""
    rng = random.Random(1)
    start = 10 * WEEK
    seen = Counter()
    for _ in range(30):
        rows = sorted({(start + rng.randrange(-3 * WEEK, 2 * WEEK), f"u{rng.choice((0, rng.randrange(80)))}", f"i{rng.randrange(30):02d}")
                       for _ in range(300)})
        first = {}
        for t, u, _ in rows:
            first.setdefault(u, t)
        monkeypatch.setitem(sellers.DATA, "random", rows)
        hits, differ, owed = sellers.week(("random", start, first))
        known = {i for t, _, i in rows if t < start}
        want = []
        for u, t in sorted(first.items(), key=lambda e: e[1]):
            if start <= t < start + WEEK:
                after = {i for s, v, i in rows if v == u and s < t + WEEK}
                window = [r for r in rows if t - WINDOW <= r[0] < t and r[2] in known]
                want.append(tuple(len(after & set(plain(window, by))) for by in (EVENTS, CUSTOMERS)))
        assert sorted(hits) == sorted(want)
        window = [r for r in rows if start - WINDOW <= r[0] < start]
        assert differ == K - len(set(plain(window, EVENTS)) & set(plain(window, CUSTOMERS)))
        for k, by in enumerate((EVENTS, CUSTOMERS)):
            n = 0
            for i in plain(window, by):
                most = Counter(u for _, u, j in window if j == i).most_common(1)[0][0]
                n += i not in plain([r for r in window if r[1:] != (most, i)], by)
            seen[by] += n
            assert owed[k] == n
        seen["hits"] += sum(map(sum, want))
        seen["differ"] += differ
    assert min(seen[k] for k in (EVENTS, "hits", "differ")) > 20 and seen[CUSTOMERS] < seen[EVENTS]


def test_resampled():
    """The interval of the difference is that of the customers drawn one by one."""
    rng = np.random.default_rng(0)
    pairs = [tuple(map(int, p)) for p in rng.integers(0, 3, (400, 2))]
    a, b, gap, low, high = sellers.resampled(pairs)
    d = np.array(pairs) / K
    assert np.allclose((a, b, gap), (*d.mean(0), (d[:, 1] - d[:, 0]).mean()))
    error = (d[:, 1] - d[:, 0]).std() / 20
    assert abs(low - (gap - 1.96 * error)) < 0.1 * error and abs(high - (gap + 1.96 * error)) < 0.1 * error


def test_the_two_counts_of_popular_npy():
    pairs = [("u", "a"), ("u", "a"), ("u", "a"), ("v", "b"), ("w", "b")]
    assert Counter(sellers.sold_by[EVENTS](pairs)) == {"a": 3, "b": 2} == Counter(build.sold(pairs))
    assert Counter(sellers.sold_by[CUSTOMERS](pairs)) == {"a": 1, "b": 2}
