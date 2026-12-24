"""rankers.py: what it reads for every item at once is what the builder's requests read, nothing of it comes from the time of a request
on, and its linear ranker by the order within a request is worked out by a plain loop."""

import copy

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import rankers as r
import short_histories as sh
import together
from test_bundle_age import shop

import numpy as np
import pytest

HOUR = fresh.DAY // 24
ALS = build.BASELINE_ALS | {"factors": 8}


@pytest.fixture(scope="module")
def world():
    rows = shop(np.random.default_rng(8))
    rows += [(u, f"i{int(i[1:]) // 2:03d}", ts) for u, i, ts in rows[::9]]  # orders of two lines
    rows = sorted(set(rows), key=lambda e: (e[2], e[0], e[1]))
    return rows, {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}


def test_the_candidates_and_features_are_the_builder_s(world):
    rows, ix = world
    old = [e for e in rows if e[2] < 300 * fresh.DAY]
    state, history, asked = fresh.State(rows, ix, together.YEAR), together.timed(rows, ix), 0
    bundle = r.Bundle(old, ix, state, ALS)
    for u, _, ts in rows[::40]:
        h, times, *_ = history(u, ts)
        h = h.tolist()
        user = build.unit(build.fold_in(bundle.m, bundle.vecs, h)) if h else np.zeros(8)
        want, _, x = build.ranker_input(bundle.vecs, build.streamed(state, ts, sh.W, True), h, user if user.any() else None)
        every, place, has_user = bundle.ask(h, ts)
        ids, beyond = r.candidates(every, r.named(place), h, has_user)
        by = np.argsort(want)
        assert ids.tolist() == want[by].tolist() and not len(beyond)
        chosen = bundle.more(ids, h, times, ts, every, place)[:, [r.MORE.index(name) for name in r.CHOSEN]]  # in the order of build.RECENCY_FEATURES
        assert np.allclose(np.column_stack([every[ids], chosen]), x[by], atol=1e-6)
        asked += len(h) > 0
    assert asked > 50


def looks_ahead(rows, ix, late):
    """The features of a request that change with the events from its time on, where the state is read late ms after it: those of the shop,
    and one of another customer, half an hour after the request, on the item that this one bought last."""
    changed, old, history = set(), [e for e in rows if e[2] < 300 * fresh.DAY], together.timed(rows, ix)
    vectors, names, ids = r.Bundle(old, ix, None, ALS), sorted(ix), np.arange(1, len(ix) + 1)
    for u, _, ts in [e for e in rows if e[2] > 390 * fresh.DAY][::12]:
        h, times, *_ = history(u, ts)
        if not len(h):
            continue
        reads, known = [], [e for e in rows if e[2] < ts]
        for events in (known, [*rows, ("another", names[h[-1] - 1], ts + HOUR // 2)]):
            bundle = copy.copy(vectors)
            bundle.state = fresh.State(events, ix, together.YEAR)
            x, place, _ = bundle.ask(h.tolist(), ts + late)
            reads.append(np.column_stack([x[1:], bundle.more(ids, h, times, ts + late, x, place)]))
        changed |= {name for name, a, b in zip([*r.COLUMNS, *r.MORE], *(x.T for x in reads)) if (a != b).any()}
    return changed


def test_nothing_is_read_from_the_time_of_a_request_on(world):
    assert not looks_ahead(*world, 0)
    # An hour too late shows in each that reads the events of the shop; the rest come from the vectors and the customer's own times.
    own = {"vector_score", "item_norm", "last_item_cosine", "log_history_len", "vector_place", "nearest_cosine", "days_since_last", "gap_ratio"}
    assert looks_ahead(*world, HOUR) == {*r.COLUMNS, *r.MORE} - own


def test_a_request_that_teaches_reads_nothing_from_its_time_on(world):
    rows, ix = world
    export = rows[: len(rows) // 2]
    state, checked = fresh.State(rows, ix, together.YEAR), 0
    assert [round(len(train) / len(export), 1) for train, _ in r.slices(export)] == list(r.CUTS)
    for train, valid in r.slices(export):
        assert train[-1][2] < valid[0][2]
        bundle = r.Bundle(train, ix, state, ALS)
        got = r.teachers(bundle, train, valid, ix)
        first = {u: t for u, _, t in reversed(valid)}
        asked = [u for u in sorted(first) if u in {u for u, _, _ in train}]
        for u in asked[::9]:
            # The same shop on the day of the request: nothing after it has happened, but for what this customer goes on to buy.
            known = [e for e in rows if e[2] < first[u]]
            bundle.state = fresh.State(known, ix, together.YEAR)
            alone = r.teachers(bundle, train, [e for e in valid if e[0] == u], ix)
            bundle.state = state
            checked += len(alone)
            assert all(any(np.array_equal(x, z) and np.array_equal(y, w) for z, w in got) for x, y in alone)
    assert checked > 10


def test_softmax_is_the_most_likely_linear_score():
    rng = np.random.default_rng(2)
    n = rng.integers(3, 9, 60)
    x, y = rng.normal(size=(n.sum(), 2)), np.zeros(n.sum(), bool)
    ends = np.cumsum(n)
    for a, b in zip(ends - n, ends):
        y[a + np.argmax(x[a:b] @ [2., -1.] + rng.gumbel(size=b - a))] = True

    def loss(w):
        z = (x - x.mean(0)) / x.std(0)
        return sum(np.log(np.exp(z[a:b] @ w).sum()) - (z[a:b] @ w)[y[a:b]].sum() for a, b in zip(ends - n, ends)) + w @ w / 2
    w = np.array([r.softmax(x, y, n)(e[None])[0] for e in np.eye(2)]) * x.std(0)
    assert w[0] > 0 > w[1]
    once = np.array([r.softmax(x, y, n, once=True)(e[None])[0] for e in np.eye(2)]) * x.std(0)
    assert np.allclose(once, w)  # one wanted item in each request
    assert all(loss(w) < loss(w + d) for d in (np.array([.02, 0]), np.array([-.02, 0]), np.array([0, .02]), np.array([0, -.02])))


def test_which_rows_teach():
    rng = np.random.default_rng(4)
    n = rng.integers(3, 40, 50)
    d = {"tn": n, "tcut": np.repeat([.8, .9], [30, 20]), "ty": rng.random(n.sum()) < .1}
    of = np.repeat(np.arange(50), n)
    rows, k = r.taught_on(d, 1, None, (.9,))
    assert len(k) == 16 and set(of[rows]) < set(range(30, 50)) and k.sum() == rows.sum()  # a fifth is held out
    some, k = r.taught_on(d, 1, None, (.9,), 5)
    assert not (some & ~rows).any() and (d["ty"] & rows).sum() == (d["ty"] & some).sum()  # every wanted candidate stays
    assert np.bincount(of[some & ~d["ty"]], minlength=50)[30:].max() == 5 and k.tolist() == [c for c in np.bincount(of[some], minlength=50) if c]
    assert len(r.taught_on(d, 1, 7, (.8, .9))[1]) == 7


def test_a_ranker_s_name_is_its_own():
    """The lists of a ranker are kept under its name, whatever set it is in."""
    named = {}
    for some in r.SETS.values():
        for name, ranker in some.items():
            assert repr(named.setdefault(name, ranker)) == repr(ranker)
