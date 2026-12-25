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


def bundle(rng, user, better, draws_=3, customers=400, teach=600):
    """What read keeps of a made-up bundle: the other setting shows `better` more right items a customer, to those who choose and in the 28 days."""
    def right(n, more, *shape):
        return rng.poisson(np.array([1., 1 + more]), (*shape, n, 2)).astype(np.int8)
    x = np.stack([right(len(user), better, draws_) for _ in leaving.LISTS], -1)  # [draw, request, setting, list]
    return {"user": user, "orders": np.ones(len(user), int), "right": x.transpose(1, 0, 2, 3), "teach": np.full((draws_, 2), teach), "customers": np.full(draws_, customers), "chose": right(customers * draws_, better)}


def test_what_each_way_keeps_and_finds():
    """A way's lists are those of the setting that it keeps, draw by draw, and a set of several seeds has a mean over the draws of each."""
    rng, user = np.random.default_rng(1), np.repeat(np.arange(300), 2)
    some, ways = [bundle(rng, user, better) for better in (.3, -.3)], {"any lead": lambda s: s.lead > 0, "never": lambda s: False}
    for d, sign in zip(some, (1, -1)):
        lead = (d["chose"][:400, 1].astype(int) - d["chose"][:400, 0])
        first = leaving.seen_by(d)[0]
        assert first == (lead.sum(), pytest.approx((lead**2).sum() ** .5), d["chose"][:400, 0].sum(), 600) and np.sign(first.lead) == sign
    s = leaving.set_of(some, ways)
    x = s.right[leaving.AUTO]
    assert x.shape == (600, 2, 3) and s.kept.tolist() == [[True, False]] * 3 + [[False, False]] * 3
    assert np.array_equal(x[:, 0, 1], some[0]["right"][:, :, 1, 1].mean(1)) and np.array_equal(x[:, 1, 1], some[1]["right"][:, :, 0, 1].mean(1))
    assert np.array_equal(x[:, :, 0], x[:, :, 2]) and not s.worse[:3, 0].any() and s.worse[:3, 1].all()
    one = leaving.set_of(some[:1], ways).right[leaving.WITHOUT]
    assert one.shape == (600, 3, 3) and np.array_equal(one[:, 2, 1], some[0]["right"][:, 2, 1, 0])
    with pytest.raises(SystemExit, match="other requests"):
        leaving.set_of([some[0], some[1] | {"user": user[::-1]}], ways)


def test_the_luck_is_in_an_interval_once():
    """Two sides that differ in nothing but their draws have an interval beside 0 about one time in twenty, also where a draw is good or bad for everyone."""
    for spread in (0, .15):
        out, rng = 0, np.random.default_rng(3)
        for _ in range(200):
            base = rng.gamma(2, .5, 200)[:, None, None]
            x = rng.poisson(base * rng.lognormal(0, spread, (1, 8, 2)), (200, 8, 2)).astype(float)
            with pytest.MonkeyPatch.context() as m:
                m.setattr(sh, "RESAMPLES", 400)
                _, d = leaving.changes([(np.arange(200), x)])
            low, high = np.percentile(d[:, 1], [2.5, 97.5])
            out += not low <= 0 <= high
        assert 3 <= out <= 18


def test_the_rule():
    lines = {("uci", leaving.WITHOUT): (-.004, (-.01, .002)), ("X5", leaving.AUTO): (.01, (0, .02)), ("under 30 requests teach", leaving.WITHOUT): (-.02, (-.05, .01))}
    assert leaving.loses(lines) == []
    assert leaving.loses(lines | {("X5", leaving.AUTO): (-.006, (-.02, .01))}) == ["X5, own auto"]
    assert leaving.loses(lines | {("30 to 499 teach", leaving.WITHOUT): (-.001, (-.002, -.0001))}) == ["30 to 499 teach, without own"]
    gain, large, none = {"a": .05, "b": .052, "c": .06}, dict.fromkeys("abc", .03), dict.fromkeys("abc", ())
    assert leaving.wins(gain, large, none) == "c" and leaving.wins(gain, large, none | {"c": ["X5"]}) == "a"
    assert leaving.wins(gain | {"a": .048}, large, none | {"c": ["X5"]}) == "b" and leaving.wins(gain, dict.fromkeys("abc", .019), none) is None


def test_the_ways():
    """X5's three builds of D164: one standard error lets the second leave the default, and with the luck of the build in the error none of them."""
    seen = {seed: leaving.Seen(lead, error, right, 5000) for seed, lead, error, right in ((1, -52, 24.7, 3694), (2, 41, 24.0, 3649), (3, -45, 24.0, 3664))}
    kept = {name: [seed for seed, s in seen.items() if way(s)] for name, way in leaving.WAYS.items()}
    assert kept["any lead"] == kept["1 standard error"] == kept["1.5 standard errors, from 30 requests"] == [2] and kept["2 standard errors"] == kept["1, with the luck"] == []
    few = leaving.Seen(3, 1.7, 5, 29)
    assert leaving.WAYS["1.5 standard errors"](few) and not leaving.WAYS["1.5 standard errors, from 30 requests"](few) and leaving.WAYS["1.5 standard errors, from 30 requests"](few._replace(teach=30))
    assert not any(way(leaving.Seen(0, 0, 0, 100)) for way in leaving.WAYS.values())  # of equals the default stays
    code = [(way.errors > 0) + way.luck + (way.least > 0) / 2 for way in leaving.WAYS.values()]
    assert len(code) == 18 and code == sorted(code)


def test_from_the_orders_to_the_table(monkeypatch, tmp_path):
    sets = ("uci", "cosmetics")
    for where, what, value in ((leaving, "LARGE", sets), (leaving, "BASKETS", sets), (leaving, "SMALL_BASKETS", sets), (leaving, "bundles", lambda name: [(1, 0), (2, 0)] if name == "uci" else [(1, 0)]), (leaving, "draws_of", lambda *_: 2),
                               (leaving.together, "CASES", sets), (sh, "RESAMPLES", 50), (leaving.als_shops, "STARTS", dict.fromkeys(sets, 2)), (leaving.als_shops, "CASE", lambda *_: ba.Case(ROWS, [T - 5 * fresh.DAY, T], True, build.BASELINE_ALS)),
                               (draws, "generals_but", lambda name: [general for _, general in build.TRIED]), (build, "LEAST", 60)):
        monkeypatch.setattr(where, what, value)
    for name in sets:
        for seed, at in leaving.bundles(name):
            leaving.read((name, f"{seed}-{at}", False, None, tmp_path))
        for k in range(6):
            leaving.read((name, f"60-{k}", True, None, tmp_path))
    leaving.choose(tmp_path, tmp_path / "out.md")
    text = (tmp_path / "out.md").read_text()
    assert "It takes: **" in text and text.count("| any lead | ") == 4 and "| 12 shops | " in text and "| 6 shops | 6 shops |" in text
    # The figures of a row are the right items of the setting that each draw keeps.
    some = [(d["right"][..., 1].astype(int).sum(0), leaving.WAYS["any lead"], leaving.seen_by(d)) for d in leaving.files_of(tmp_path, "uci").values()]
    want = sum(x[k, int(way(s))] for x, way, seen in some for k, s in enumerate(seen)) / sum(x[:, 0].sum() for x, *_ in some) - 1
    assert want != 0
    table = text[text.index('## With `own` "auto"') :]
    assert next(line for line in table.splitlines() if line.startswith("| any lead | ")).split(" | ")[3].strip("*").startswith(f"{want:+.1%} (")
    leaving.luck(tmp_path, tmp_path / "luck.md", sets)
    assert (tmp_path / "luck.md").read_text().count("\n| ") == 3


def test_nothing_after_the_build_is_read():
    """The features of a shop's requests, the share of an item among them, are the same whatever is bought from the build on; and those of the lessons whatever is bought from the newest orders on, but for whom they ask and what is right."""
    later = [(u, "sku-01", t + 1) if t >= T else (u, i, t) for u, i, t in ROWS]
    c = [ba.Case(rows, [T], True, None) for rows in (ROWS, later)]
    b = [draws.made(rows.rows, T, leaving.requests_of(rows, T, T + ba.SPAN)) for rows in c]
    q = [leaving.asked_of(some._replace(requests=[(u, T, {i for _, i, _ in ROWS}) for u in sorted({u for u, *_ in ROWS})]), build.TRIED[1][0], True) for some in b]
    assert len(q[0].n) > 100 and all(np.array_equal(x, y) for x, y in zip(*q))
    assert len({*q[0].own_x[:, -1].tolist()}) > 5
    # Each customer who teaches buys all else besides, right after the first purchase: the share in the lessons does not see it.
    first = {}
    for u, _, t in b[0].valid:
        first[u] = min(t, first.get(u, t))
    more = b[0]._replace(valid=[*b[0].valid, *((u, i, t) for u, t in first.items() for i in list(b[0].ix)[:9])])
    one, other = (leaving.lessons_of(some, True)[1][0][1] for some in (b[0], more))
    assert one.keys() == other.keys() and all(np.array_equal(one[u][-2], other[u][-2]) for u in one) and any(not np.array_equal(one[u][-1], other[u][-1]) for u in one)
