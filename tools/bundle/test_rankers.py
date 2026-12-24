"""rankers.py: what it reads for every item at once is what the builder's requests read, nothing of it comes from the time of a request
on, and its linear ranker by the order within a request is worked out by a plain loop."""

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
    state, history, asked = fresh.State(rows, ix, together.YEAR), build.retained(rows, ix, together.YEAR), 0
    bundle = r.Bundle(old, ix, state, ALS)
    for u, _, ts in rows[::40]:
        h = history(u, ts)
        user = build.unit(build.fold_in(bundle.m, bundle.vecs, h)) if h else np.zeros(8)
        want, _, x = build.ranker_input(bundle.vecs, build.streamed(state, ts, sh.W, True), h, user if user.any() else None)
        every, place, has_user = bundle.ask(h, ts)
        ids, beyond = r.candidates(every, r.named(place), h, has_user)
        by = np.argsort(want)
        assert ids.tolist() == want[by].tolist() and not len(beyond)
        assert np.allclose(every[ids], x[by], atol=1e-6)
        asked += len(h) > 0
    assert asked > 50


def looks_ahead(rows, ix, late):
    """Whether what a request reads changes with the events from its time on, where the state is read late ms after it."""
    old, history = [e for e in rows if e[2] < 300 * fresh.DAY], build.retained(rows, ix, together.YEAR)
    whole = r.Bundle(old, ix, fresh.State(rows, ix, together.YEAR), ALS)
    for u, _, ts in [e for e in rows if e[2] > 390 * fresh.DAY][::12]:
        before = r.Bundle(old, ix, fresh.State([e for e in rows if e[2] < ts], ix, together.YEAR), ALS)
        if h := history(u, ts):
            a, b = whole.ask(h, ts + late), before.ask(h, ts + late)
            if not np.array_equal(a[0], b[0]) or not np.array_equal(a[1], b[1]):
                return True
    return False


def test_nothing_is_read_from_the_time_of_a_request_on(world):
    assert not looks_ahead(*world, 0)
    assert looks_ahead(*world, HOUR)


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
    assert all(loss(w) < loss(w + d) for d in (np.array([.02, 0]), np.array([-.02, 0]), np.array([0, .02]), np.array([0, -.02])))
