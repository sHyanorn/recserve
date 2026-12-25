"""fresh.py's state on hand-written events: event IDs as Go computes them, the window's bounds, the pairing rule
with and without a retention, and ties; and on random events against the state and the histories counted event by event."""

from collections import Counter, defaultdict

import build  # first: it limits BLAS to one thread before numpy loads
from fresh import NONE, PAIR_SPAN, State, event_id, popularity_rank, select_window

import numpy as np
import pytest

IX = {f"i{k}": k for k in range(1, 5)}


def test_event_id_is_go_s():
    # history.EventID in Go for the same fields.
    assert event_id("AGKH", "B081TJ8YS3", 1588615855070) == 8778309058214435204
    assert event_id("u", "i", -3) == 8666530849759146750


def test_window_bounds():
    s = State([("u", "i1", 89), ("u", "i1", 90), ("v", "i1", 99), ("w", "i1", 100), ("w", "i2", 100)], IX)
    assert s.count(1, 90, 100) == 2
    assert s.popular(100, 10) == [1]
    assert s.popular(101, 10) == [1, 2]
    assert s.first(2, 100) is None and s.first(1, 100) == 89


def test_best_sellers_count_users():
    # u has three events on i1 in the window, v and w one each on i2; the one on i3 is before it.
    s = State([("u", "i1", 91), ("u", "i1", 92), ("u", "i1", 93), ("v", "i2", 90), ("w", "i2", 99), ("w", "i4", 99), ("w", "i3", 89), ("v", "i3", 100)], IX)
    assert s.popular(100, 10) == [1, 2, 4] and s.best_sellers(100, 10) == [2, 1, 4]
    assert s.best_sellers(100, 10, 2) == [2, 1] and s.best_sellers(90, 0) == []


def test_pairs_with_the_latest_events_before():
    # u's events at 1 to 7 on i1, x (unknown), i2, i3, i4, i1, i2; and one on i3 at 7, the same time as i2.
    rows = [("u", r, t) for t, r in enumerate(["i1", "x", "i2", "i3", "i4", "i1", "i2"], start=1)] + [("u", "i3", 7)]
    s = State(rows, IX)
    # Of the two at 7, i3 has the lower event ID. It pairs with the 5 latest before it, x among them, so with i1 at 6 and not at 1.
    # i2 at 7 has i3 at 7 before it and so i2 at 3 as its fifth, itself: it pairs with i3 twice, i4 and i1.
    assert event_id("u", "i3", 7) < event_id("u", "i2", 7)
    assert [*s.row(2, 8).items()] == [(3, 4), (1, 3), (4, 2)]
    assert [*s.row(2, 7).items()] == [(1, 2), (3, 1), (4, 1)]  # i1 at 3 and 6, i3 at 4, i4 at 5
    assert [*s.row(3, 7).items()] == [(1, 2), (2, 1), (4, 1)]
    assert s.row(1, 3) == {}  # the pair of i1 and i2 is made at 3


def test_pairs_and_rows_within_the_retention():
    # With a retention of 10, i2 at 20 pairs with i1 at 10 and not at 9, and a row at 30 reads the pairs from 20.
    rows = [("u", "i1", 9), ("u", "i1", 10), ("u", "i2", 20), ("v", "i3", 15), ("v", "i4", 19)]
    s, every = State(rows, IX, 10), State(rows, IX)
    assert s.row(2, 21) == {1: 1} and s.row(1, 30) == {2: 1} and every.row(1, 30) == {2: 2}
    assert s.row(4, 29) == {3: 1} and s.row(4, 30) == {} and every.row(4, 30) == {3: 1}
    assert State([("u", "i1", 9), ("u", "i2", 20)], IX, 10).row(2, 21) == {} and every.row(2, 21) == {1: 2}


def test_counts_of_more_than_16_bits():
    """The builder's table and the stream state count a best seller's events and pairs in full."""
    many = 70_000
    state = State([(f"u{u}", i, t) for u in range(many) for t, i in enumerate("ab")], {"a": 1, "b": 2})
    assert state.counts(2, 2).tolist() == [0, many, many] and state.row(1, 2) == {2: many} and state.popular(2, 2) == [1, 2]
    assert build.cooc_table(dict.fromkeys(range(many), [1, 2]), 3)[1][1:, 0].tolist() == [many, many]


def test_a_row_given_twice_is_one_event():
    rows = [("u", "i1", 1), ("u", "i2", 2), ("u", "i3", 3), ("u", "i4", 4), ("u", "i2", 5), ("u", "i3", 6), ("u", "i4", 7)]
    once, twice = State(rows, IX), State(rows + rows[4:], IX)
    assert twice.count(4, 0, 8) == once.count(4, 0, 8) == 2
    assert [twice.row(i, 8) for i in IX.values()] == [once.row(i, 8) for i in IX.values()]


def test_ties_to_the_lower_id_and_popularity_rank():
    s = State([("a", "i3", 1), ("b", "i2", 2), ("c", "i4", 3), ("d", "i4", 4)], IX)
    assert s.popular(10, 10) == [4, 2, 3]
    assert popularity_rank(s, 3, 10, 10, set()) == 3
    assert popularity_rank(s, 3, 10, 10, {4}) == 2
    assert popularity_rank(s, 1, 10, 10, set()) == 4  # no events: after every item with some, then by ID
    assert popularity_rank(s, 4, 10, 10, {4}) == 0
    assert np.array_equal(s.counts(10, 10), [0, 0, 1, 1, 2])


def test_select_window():
    # 0.05812 and 0.05808 are equal to four decimals: the higher NDCG@10, then the shorter window.
    assert select_window([(1, 0.04, 0.03), (14, 0.05812, 0.0322), (30, 0.05808, 0.0309)]) == 14
    assert select_window([(7, 0.05, 0.02), (14, 0.05, 0.02)]) == 7
    assert select_window([(7, 0.0499, 0.09), (14, 0.0501, 0.02)]) == 14


@pytest.mark.parametrize("retention", [None, 0, 6])
def test_against_a_loop_over_the_events(retention):
    """The tables that fresh.State and build.retained read from arrays, counted event by event, as both did before D196: on few items and
    times, so that much ties, with repeated rows, an item that the bundle does not know, one customer, one item, one time and no event."""
    rng, ix = np.random.default_rng(3), {f"i{k}": k for k in range(1, 8)}
    for case in range(24):
        n = 0 if case == 23 else int(rng.integers(1, 150))
        users, items, times = (1 if case % 8 == k else int(rng.integers(1, most)) for k, most in enumerate((12, 9, 30)))
        rows = [(f"u{u}", f"i{i + 1}", int(t)) for u, i, t in zip(rng.integers(users, size=n), rng.integers(items, size=n), rng.integers(times, size=n))]
        rows += rows[: n // 3]
        state, by_user = State(rows, ix, retention), defaultdict(set)
        for u, i, t in rows:
            by_user[u].add((t, event_id(u, i, t), i))
        events, pairs = [], defaultdict(list)
        for u, evs in by_user.items():
            evs = sorted(evs)
            for j, (t, _, i) in enumerate(evs):
                if i in ix:
                    events.append((t, ix[i], u))
                for before, _, q in evs[max(0, j - PAIR_SPAN) : j]:
                    if i in ix and q in ix and i != q and (retention is None or before >= t - retention):
                        pairs[ix[i]].append((t, ix[q]))
                        pairs[ix[q]].append((t, ix[i]))
        history = build.retained([r for r in rows if r[1] in ix], ix, retention, 9)
        for ts in range(0, 32, 3):
            for u, evs in by_user.items():
                assert history(u, ts) == [ix[i] for t, _, i in sorted(evs) if i in ix and (ts - (retention or ts)) <= t < ts][-9:]
            assert history("nobody", ts) == []
            for w in (0, 4, 40):
                theirs = [(i, u) for t, i, u in events if ts - w <= t < ts]
                often, buyers = Counter(i for i, _ in theirs), Counter(i for i, _ in set(theirs))
                assert state.counts(ts, w).tolist() == [often[i] for i in range(8)] and [state.count(i, ts - w, ts) for i in range(8)] == [often[i] for i in range(8)]
                assert state.popular(ts, w, 5) == sorted(often, key=lambda i: (-often[i], i))[:5]
                assert state.best_sellers(ts, w, 5) == sorted(buyers, key=lambda i: (-buyers[i], i))[:5]
            for i in range(8):
                first = min((t for t, j, _ in events if j == i), default=NONE)
                assert state.first_ts[i] == first and state.first(i, ts) == (first if first < ts else None)
                c = Counter(q for t, q in pairs[i] if t < ts and (retention is None or t >= ts - retention))
                assert list(state.row(i, ts, 4).items()) == sorted(c.items(), key=lambda x: (-x[1], x[0]))[:4]
