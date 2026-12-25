"""leaving.py: a replay is the build that it stands for, and its lists are those of a gateway that is asked for them."""

import hashlib
import io
import json

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import draws
import fresh
import leaving
import shop_fixture
import short_histories as sh

import numpy as np
import pytest

ROWS = shop_fixture.rows(16)
T = ROWS[-1][2] - 10 * fresh.DAY


@pytest.fixture(autouse=True)
def as_a_small_build(monkeypatch):
    """Trees from few requests, fewer requests than the customers have, and build.SEED as the next test expects it."""
    for where, what, value in ((build, "SEED", 1), (build, "MOST", 40), (build, "LEAST", 30), (leaving, "case_of", lambda *_: ba.Case(ROWS, [T], True, build.BASELINE_ALS))):
        monkeypatch.setattr(where, what, value)
    monkeypatch.setitem(build.TREES, "min_data_in_leaf", 20)


def test_a_draw_is_the_build(monkeypatch, tmp_path):
    """The first draw chooses by the same customers' right items as build.main, and has its ranker and its own.npy, byte for byte."""
    split = ba.split_of(tmp_path / "uci", ROWS, T)
    monkeypatch.setattr(leaving, "draws_of", lambda *_: 2)
    leaving.seen((split, 1, tmp_path / "seen/uci/1.npz"))
    leaving.read(("uci", "1-0", False, None, tmp_path))
    d, made = np.load(tmp_path / "sets/uci/1-0.npz"), np.load(tmp_path / "seen/uci/1.npz")
    n, k, files, own = int(d["customers"][0]), int(made["kept"]), json.loads(str(made["files"])), io.BytesIO()
    assert n == len(made["right"]) and np.array_equal(d["chose"][:n], made["right"]) and d["teach"][0].tolist() == [40, 40]
    assert not np.array_equal(d["chose"][:n].sum(0), d["chose"][n:].sum(0))  # the other draw is another
    assert files["ranker.onnx"] == d["graphs"][0, k] != d["graphs"][0, 1 - k]
    np.save(own, d["own"][0, k])
    assert files["own.npy"] == hashlib.sha256(own.getvalue()).hexdigest()


def test_every_draw_asks_as_a_build_would():
    """Whichever customers a seed takes, the requests and the lessons are those of build.queries_by_model with that seed."""
    b = draws.made(ROWS, T, [])
    could, some = leaving.lessons_of(b, True)
    models, seqs, had, _ = draws.models_of(b)
    for seed in (1, 101, 201):
        build.SEED = seed
        for (queries, lessons), one in zip(build.queries_by_model(models, b.sources, seqs, b.valid, b.ix, had, build.MOST, build.bought_again(b.train, b.ix)), some):
            teach, looked = leaving.drawn(could, *one)
            assert len(teach) == build.MOST < len(one[0])
            for got, want in ((teach, list(queries.values())), (looked, list(lessons.values()))):
                assert len(got) == len(want) and all(np.array_equal(x, y) if isinstance(x, np.ndarray) else x == y for g, w in zip(got, want) for x, y in zip(g, w))


def test_the_lists_are_a_plain_sort():
    """Without own the ten best candidates, with it the ten best of candidates and own items by own.npy's weights, with the share or without."""
    b = draws.made(ROWS, T, leaving.requests_of(ba.Case(ROWS, [T], True, None), T, T + ba.SPAN))
    q, rng = leaving.asked_of(b, build.BASELINE_ALS, True), np.random.default_rng(1)
    graph = build.linear_ranker(np.array(build.GENERAL), 0)
    owns = [rng.normal(size=leaving.FEATURES + more).astype(np.float32) for more in (2, 3)]
    got, score = leaving.right_lists(q, graph, [*owns, None]), q.x.astype(np.float64) @ build.GENERAL
    assert got.shape == (q.hit.sum(), 4) and np.array_equal(got[:, 3], got[:, 0]) and len({*map(tuple, got.T)}) > 1
    for r in range(len(q.n)):
        new, own = (slice(sum(n[:r]), sum(n[: r + 1])) for n in (q.n, q.own_n))
        assert got[r, 0] == q.y[new][np.argsort(-score[new])[: sh.K]].sum()
        for j, w in enumerate(owns, 1):
            both = np.append(score[new], q.own_x[own][:, : len(w) - 1] @ w[:-1] + w[-1])
            assert got[r, j] == np.append(q.y[new], q.own_y[own])[np.argsort(-both)[: sh.K]].sum()


def test_every_item_bought_is_right():
    c = ba.Case([("a", "x", 1), ("a", "x", 12), ("a", "y", 13), ("b", "z", 14), ("a", "z", 10 + ba.SPAN)], [10], True, None)
    assert leaving.requests_of(c, 10, 10 + ba.SPAN) == [("a", 10, {"x", "y"}), ("b", 10, {"z"})]
    assert leaving.requests_of(c._replace(basket=False), 10, 20) == [("a", 12, {"x"}), ("a", 13, {"y"}), ("b", 14, {"z"})]


def test_the_error_and_the_customers():
    lead = np.array([1, 1, -1, 0])
    assert leaving.error(lead) == pytest.approx(3**.5)
    y = np.arange(20) < 2
    lesson, best, worst = (None, y, np.arange(1, 21)), np.where(y, 1., 0.), np.where(y, 0., 1.)
    assert leaving.right_of([[lesson] * 3, [lesson] * 2], [[best, worst, best], [worst, best]]).tolist() == [[2, 0], [0, 2]]


def test_draws_that_are_the_same_end_the_run(monkeypatch, tmp_path):
    monkeypatch.setattr(leaving, "NEXT", 0)
    with pytest.raises(SystemExit, match="two draws of the choice are the same"):
        leaving.read(("uci", "1-0", False, None, tmp_path))
