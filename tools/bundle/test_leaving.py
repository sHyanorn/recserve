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
    monkeypatch.setattr(leaving, "DRAWS", 2)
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
    some, ways = [bundle(rng, user, better) for better in (.3, -.3)], {"any lead": leaving.Way(), "never": leaving.Way(np.inf)}
    for d, sign in zip(some, (1, -1)):
        lead = (d["chose"][:400, 1].astype(int) - d["chose"][:400, 0])
        first = leaving.seen_by(d)[0]
        assert first[:4] == (lead.sum(), pytest.approx((lead**2).sum() ** .5), d["chose"][:400, 0].sum(), 600) and np.sign(first.lead) == sign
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
    """The first lead of D223's list that does not certainly lose, whose steps to either side do not, and that loses half a point on the mean nowhere."""
    fine = {("X5", leaving.WITHOUT): (-.004, (-.01, .002)), ("uci", leaving.AUTO): (.01, (0, .02))}
    lost = fine | {("X5", leaving.WITHOUT): (-.004, (-.01, -.0001))}
    assert leaving.loses(fine) == [] and leaving.loses(lost) == ["X5, without own"]
    all_ = dict.fromkeys(leaving.LEADS, fine)
    assert leaving.wins(all_) == "3%"  # 2% lies beside any lead, which D223 has out
    assert leaving.wins(all_ | {"2%": lost}) == "5%" and leaving.wins(all_ | {"5%": lost}) == "2 standard errors"
    assert leaving.wins(all_ | {"3%": fine | {("uci", leaving.AUTO): (-.005, (-.02, .01))}}) == "5%"
    assert leaving.wins(dict.fromkeys(leaving.LEADS, lost)) is None
    assert all({lead, *beside} <= leaving.LEADS.keys() for lead, beside in leaving.LIST.items())


def test_the_ways():
    """X5's three builds of D164: one standard error lets the second leave the default; a share of 2% keeps all of them, and so does the luck in the error."""
    seen = {seed: leaving.Seen(lead, error, right, 5000) for seed, lead, error, right in ((1, -52, 24.7, 3694), (2, 41, 24.0, 3649), (3, -45, 24.0, 3664))}
    kept = {name: [seed for seed, s in seen.items() if way(s)] for name, way in (leaving.WAYS | leaving.BESIDE).items()}
    assert kept["any lead"] == kept["1 standard error"] == [2] and kept["2 standard errors"] == kept["2%"] == kept["1 standard error with the luck"] == [] and kept["always the other"] == [1, 2, 3]
    few = leaving.Seen(3, 1.7, 60, 29)
    assert leaving.WAYS["5%"](few) and not leaving.WAYS["5%, from 30 requests"](few) and leaving.WAYS["5%, from 30 requests"](few._replace(teach=30))
    assert not leaving.WAYS["5%"](few._replace(right=61)) and leaving.WAYS["1 standard error"](few) and not leaving.WAYS["2 standard errors and 3%"](few)
    assert not any(way(leaving.Seen(0, 0, 0, 100)) for way in leaving.WAYS.values())  # of equals the default stays
    assert leaving.BESIDE["always the other"](leaving.Seen(0, 0, 0, 0))


def test_a_mean_of_draws_keeps_one_setting():
    d = bundle(np.random.default_rng(2), np.arange(50), .1)
    leads = leaving.leads_of(d)
    line = np.median(leads[:, 0] / leads[:, 2])
    keeps = leaving.keeps_of(d, {"one": leaving.Way(share=line), "mean": leaving.Way(share=line, mean=True)})
    assert keeps[:, 1].sum() == 2 and keeps[:, 2].tolist() == [bool(leads[:, 0].sum() >= line * leads[:, 2].sum())] * 3


def test_the_parts_of_the_luck():
    """Figures with a known part for every seed and for each draw."""
    rng = np.random.default_rng(4)
    x = 100 + rng.normal(0, 3, (4000, 1)) + rng.normal(0, 2, (4000, 3))
    mean, draw, start, both = leaving.parts_of(x)
    assert (mean, draw, start) == (pytest.approx(100, abs=.2), pytest.approx(2, abs=.1), pytest.approx(3, abs=.1)) and both == pytest.approx(13**.5, abs=.1)
    assert leaving.parts_of(np.array([[1., 3.], [3., 1.]]))[2] == 0


def test_from_the_orders_to_the_table(monkeypatch, tmp_path):
    sets, names = {"uci": True, "X5": True, "Cell_Phones_and_Accessories": False}, ("X5", "Cell_Phones_and_Accessories", "uci")
    for where, what, value in ((leaving, "LARGE", names), (leaving, "D164S", names[:2]), (leaving, "SMALL_BASKETS", ("uci",)), (leaving, "bundles", lambda name: [(1, 0), (2, 0)]), (leaving, "DRAWS", 2), (sh, "RESAMPLES", 50),
                               (leaving.als_shops, "STARTS", dict.fromkeys(sets, 2)), (leaving.als_shops, "CASE", lambda *_: ba.Case(ROWS, [T - 5 * fresh.DAY, T], True, build.BASELINE_ALS)), (draws, "generals_but", lambda name: [general for _, general in build.TRIED]), (build, "LEAST", 60)):
        monkeypatch.setattr(where, what, value)
    once = sorted({(u, i): (u, i, t) for u, i, t in reversed(ROWS)}.values(), key=lambda r: r[2])  # nobody buys an item again
    monkeypatch.setattr(leaving, "case_of", lambda name, *_: ba.Case(ROWS if sets[name] else once, [T], sets[name], build.BASELINE_ALS))
    for name in sets:
        for seed, at in leaving.bundles(name):
            leaving.read((name, f"{seed}-{at}", False, None, tmp_path))
    for k in range(6):
        leaving.read(("uci", f"60-{k}", True, None, tmp_path))
    leaving.choose(tmp_path, tmp_path / "out.md")
    text = (tmp_path / "out.md").read_text()
    assert "- It takes, of the leads with the limit" in text and text.count("\n| any lead | ") == 3 and "6 of them with fewer" in text
    # The figures of a row are the right items of the setting that each draw keeps.
    some = [(d["right"][..., 1].astype(int).sum(0), leaving.WAYS["any lead"], leaving.seen_by(d)) for d in leaving.files_of(tmp_path, "uci").values()]
    want = sum(x[k, int(way(s))] for x, way, seen in some for k, s in enumerate(seen)) / sum(x[:, 0].sum() for x, *_ in some) - 1
    table = text[text.index('## With `own` "auto"') :].splitlines()
    column = next(line for line in table if line.startswith("| a build leaves")).split(" | ").index("uci")
    assert want != 0 and next(line for line in table if line.startswith("| any lead | ")).split(" | ")[column].strip("*").startswith(f"{want:+.1%} (")
    # And so are those of D214's share: beside the other setting always, both against neither, and the share against the way alone.
    (alone, both, adds), share = (leaving.of_share((tmp_path, "uci", {"x": leaving.BESIDE["always the other"]}))[k] for k in ("x", None))
    right = sum(d["right"].astype(int).sum((0, 1)) for d in leaving.files_of(tmp_path, "uci").values())  # [setting, list]
    for (got, drawn), want in ((alone, right[1, 1] / right[0, 1]), (both, right[1, 2] / right[0, 1]), (adds, right[1, 2] / right[1, 1]), (share, right[0, 2] / right[0, 1])):
        assert got == pytest.approx(want - 1) and drawn.shape == (50,)
    leaving.luck(tmp_path, tmp_path / "luck.md", names)
    assert (tmp_path / "luck.md").read_text().count("| own auto | ") == 2
    with pytest.raises(SystemExit, match="nothing is known of the lists with auto of X5 1-0, "):
        leaving.settle(tmp_path, tmp_path / "settle.md")
    for name, stem, small in [*((name, f"{seed}-{at}", False) for name in ("X5", "uci") for seed, at in leaving.bundles(name)), *(("uci", f"60-{k}", True) for k in range(6))]:
        leaving.shown((name, stem, small, None, tmp_path))
    leaving.settle(tmp_path, tmp_path / "settle.md")
    text = (tmp_path / "settle.md").read_text()
    assert "- It takes: **" in text and text.count("| nobody buys again | 3% | ") == 4
    # Of the lists with the share too the figures are the right items of the setting that a draw keeps.
    some = [(d["right"][..., 2].astype(int).sum(0), leaving.Both(leaving.WAYS["any lead"]), leaving.seen_by(d)) for d in leaving.files_of(tmp_path, "uci").values()]
    monkeypatch.setattr(leaving, "BESIDE", {"both": some[0][1]})
    change = leaving.of_large((tmp_path, "uci", leaving.BESIDE))[2][leaving.SHARE][0]
    assert change[1] == pytest.approx(sum(x[k, int(way(s))] for x, way, seen in some for k, s in enumerate(seen)) / sum(x[:, 0].sum() for x, *_ in some) - 1)
    assert any(s.auto.lead != s.lead for *_, seen in some for s in seen) and all(s.again for *_, seen in some for s in seen)
    leaving.sooner(tmp_path, tmp_path / "sooner.md", "any lead")
    kept = sum(s.lead > 0 for *_, seen in some for s in seen)
    assert f"| uci | {2 * len(some)} | " in (tmp_path / "sooner.md").read_text() and f" | {kept} | " in next(line for line in (tmp_path / "sooner.md").read_text().splitlines() if line.startswith("| uci | "))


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


def test_the_shape_of_a_shop(monkeypatch):
    rows = [("a", "x", 1), ("a", "x", 5), ("a", "y", 5), ("b", "x", 7), ("b", "x", 7)]
    assert leaving.shape(rows) == (3 / 4, 1.5, 1.5, 1 / 4)
    # A small shop's are those of the orders that its build reads.
    monkeypatch.setattr(leaving.als_shops, "STARTS", {"uci": 2})
    monkeypatch.setattr(leaving, "case_of", case := lambda *_: ba.Case(ROWS, [T - 5 * fresh.DAY, T], True, build.BASELINE_ALS))
    monkeypatch.setattr(leaving.als_shops, "CASE", case)
    _, got = leaving.shaped(("uci", [(True, "60-0"), (True, "60-3"), (False, "1-1")], None, None))
    assert [got[True, f"60-{k}"] for k in (0, 3)] == [leaving.shape(draws.shop_of("uci", 60, k // 2, k % 2, None, None, None).export) for k in (0, 3)] and len({*got.values()}) == 3


def test_the_thinner_shops():
    """The other setting gains a tenth where the first number is low and nothing where it is high, in every class of requests; the second number says nothing."""
    rng, shops = np.random.default_rng(5), []
    for name in ("p", "q"):
        for k in range(400):
            thin, teach = rng.random(), int(rng.integers(1, 499))
            shops.append((name, teach, (thin + 100 * (teach // 10), rng.random()), 1000, 1000 * (1 + .1 * (thin < .5)) + rng.normal(0, 30)))
    with pytest.MonkeyPatch.context() as m:
        m.setattr(sh, "RESAMPLES", 500)
        m.setattr(leaving.rankers, "CLASSES", {str(n): (n, n + 9) for n in range(0, 500, 10)})
        low, high, apart, (least, most), n = leaving.thinner(shops, 0)
        assert n == 800 and least > .02 and low > high
        *_, (least, most), _ = leaving.thinner(shops, 1)
        assert least < 0 < most
        # A data set whose shops all have one number says nothing, and does not count.
        assert leaving.thinner([*shops, *(("r", 50, (1, 1), 1000, 500) for _ in range(9))], 0)[4] == 800


def test_the_counts_of_d223(tmp_path):
    """A bundle keeps its stem, and a small shop has its half in the number, as read names them."""
    head = "data_set\thalf\tkind\tstem\tteach\tdraws\tsaw_default_draw_1\tsaw_other_draw_1\tsaw_error_draw_1\tsaw_default_mean\tsaw_other_mean\tsaw_error_mean\trequests\tfound_default_mean\tfound_other_mean\n"
    (tmp_path / "x.tsv").write_text(head + "uci\t1\tbundle\t3-5\t861\t3\t9\t9\t9\t486\t494.5\t18\t690\t100\t101\n" + "".join(f"uci\t{half}\tsmall shop\t50-7\t12\t3\t9\t9\t9\t4\t5\t1\t88\t10\t{half}\n" for half in (0, 1)))
    assert leaving.counts(tmp_path / "x.tsv") == {("uci", False, "3-5"): (861, 486, 494.5, 100, 101), ("uci", True, "50-14"): (12, 4, 5, 10, 0), ("uci", True, "50-15"): (12, 4, 5, 10, 1)}


def test_the_order_of_the_vectors_alone():
    """The leads are those of each draw's own customers, by the rankers first, and a stop counts the builds that would have left."""
    d = {"customers": np.array([2, 3]), "chose": np.array([[1, 2], [1, 1], [2, 1], [1, 1], [1, 1]], np.int8), "plain": np.array([[1, 1], [1, 0], [1, 2], [1, 1], [0, 1]], np.int8)}
    assert leaving.plain_of(d) == pytest.approx(np.array([[.5, -.5], [-.25, 1]]))
    leads = np.array([[.1, .1], [.1, 0], [-.1, -.03], [.1, -.06]])
    assert leaving.stops(leads, leads[:, 0] > 0) == [(.75, 2), (.5, 1), (.25, 1)]


def test_a_replay_that_is_not_the_gateway_ends_the_run(monkeypatch, tmp_path):
    """The table of the gateways is written only if each right item and each request is there, those of the strangers beside the replay's."""
    said = {side: {"ALS: factors, regularization, alpha": als, "requests": "4", "right, without own": right, "right, own auto (shops alone)": ""} for side, als, right in (("e0b7800", "64, 0.05, 1", "3"), ("1baf05a", "64, 0.01, 40", "6"))}
    monkeypatch.setattr(leaving, "reported", lambda: {("Cell_Phones_and_Accessories", "0", 1): said})
    monkeypatch.setattr(leaving, "strangers", lambda *_: (1, 1))
    right = np.zeros((3, 2, 2, 3), np.int8)  # [request, draw, setting, list]
    right[:, 0, 1], right[:2, 0, 0], right[:, 1] = [2, 2, 2], 1, 5
    right[0, 0, 1] = 1
    path = leaving.kept_at(tmp_path, "Cell_Phones_and_Accessories", "1-0", False)
    path.parent.mkdir(parents=True)
    np.savez(path, right=right, user=np.arange(3))
    assert len(leaving.served(None, tmp_path, leaving.CATEGORIES)) == 2
    for side, what, wrong in (("1baf05a", "right, without own", "7"), ("e0b7800", "right, without own", "2"), ("e0b7800", "requests", "3")):
        with monkeypatch.context() as m, pytest.raises(SystemExit, match="than the gateway"):
            m.setitem(said[side], what, wrong)
            leaving.served(None, tmp_path, leaving.CATEGORIES)


def test_which_bundles_leave_the_default(monkeypatch):
    """A row for each time, the last first, a column for each seed, and the first draw is the build."""
    def d(*leads):
        return {"customers": np.full(len(leads), 1), "chose": np.array([[20, 20 + lead] for lead in leads], np.int8), "teach": np.full((len(leads), 2), 40)}
    monkeypatch.setattr(leaving, "files_of", lambda _, name: {(1, 1): d(2, -1, 3), (2, 1): d(-2, 1, -1), (1, 0): d(-1, -1, -1)})
    monkeypatch.setattr(leaving, "bundles", lambda name: [(1, 1), (2, 1), (1, 0)])
    rows = leaving.left(None, {"any": leaving.WAYS["any lead"]})
    assert rows[2:4] == ["| any | X5 | the last | 2 of 3, the build too | 1 of 3 |", "| any | X5 | those before | 0 of 3 |  |"] and len(rows) == 6


def test_what_a_build_would_show_with_auto():
    """The ten best of a customer's best candidates and own items, by a plain sort, an own item first of equals and of candidates the lower ID; without weights the list without own."""
    rng = np.random.default_rng(3)
    lessons, scores, want, plain = [], [], [], []
    own = np.append(rng.normal(size=leaving.FEATURES + 1), .3).astype(np.float32)
    for _ in range(40):
        n, m = int(rng.integers(0, 25)), int(rng.integers(0, 6))
        y, ids, s = rng.random(n) < .3, rng.permutation(100)[:n], rng.integers(0, 6, n).astype(np.float32)
        own_x, own_y = rng.normal(size=(m, leaving.FEATURES + 2)).astype(np.float32), rng.random(m) < .5
        lessons.append((np.zeros((n, leaving.FEATURES)), y, ids, s, set(), own_x, own_y))
        scores.append(s)
        best = sorted(zip(-s, ids, y))[:10]
        all_ = [(-v, 0, j, r) for j, (v, r) in enumerate(zip(build.own_scores(own, own_x[:, :-1]), own_y))] + [(v, 1, i, r) for v, i, r in best]
        want.append(sum(r for *_, r in sorted(all_)[:10]))
        plain.append(sum(r for *_, r in best))
    assert leaving.auto_of(lessons, scores, own) == want != plain == leaving.auto_of(lessons, scores, None)
    assert plain == leaving.right_of([lessons], [scores])[:, 0].tolist()


def test_what_is_shown_is_the_draw_that_was_read(monkeypatch, tmp_path):
    """shown makes the draws of read again, with own.npy's weights, and ends the run if they are others."""
    monkeypatch.setattr(leaving, "DRAWS", 2)
    a = ("uci", "1-0", False, None, tmp_path)
    leaving.shown(a)
    assert not (tmp_path / "auto-sets").exists()  # nothing was read
    leaving.read(a)
    leaving.shown(a)
    path = leaving.kept_at(tmp_path, "uci", "1-0", False)
    d, auto = dict(np.load(path)), np.load(tmp_path / "auto-sets/uci/1-0.npz")["auto"]
    assert auto.shape == (len(d["chose"]), 2, 2) and (auto[:, :, 1] != d["chose"]).any() and auto.sum() > d["chose"].sum()
    for what in ("chose", "own"):
        (tmp_path / "auto-sets/uci/1-0.npz").unlink(missing_ok=True)
        np.savez(path, **d | {what: d[what] + 1})
        with pytest.raises(SystemExit, match="not the draw that was read"):
            leaving.shown(a)


def test_both_lists_or_nobody_buys_again():
    """Both lists have to lead, where they are one it alone, and the simpler way never leaves the default where somebody bought again."""
    lead, none = leaving.Seen(30, 5, 1000, 400), leaving.Seen(10, 5, 1000, 400)
    for way, seen, want in ((leaving.Both, lead, True), (leaving.Both, lead._replace(auto=lead), True), (leaving.Both, lead._replace(auto=none), False), (leaving.Both, none._replace(auto=lead), False), (leaving.Both, none, False),
                            (leaving.Never, lead, True), (leaving.Never, none, False), (leaving.Never, lead._replace(auto=lead, again=True), False)):
        assert bool(way(leaving.WAYS["3%, from 30 requests"])(seen)) is want


def test_what_d235_takes():
    """Both lists if their lead holds and brings more to those who buy again, else the simpler way, else nothing."""
    where = ("the mean of those who buy again", leaving.SHARE)

    def of(both, never=0., lost=()):
        return {how: {lead: {where: (change, (-1, -.001 if (how, lead) in lost else 1))} for lead in leaving.LEADS} for how, change in zip(leaving.HOW, (both, never))}
    assert leaving.taken(of(.003)) == ("both lists", "2%")
    assert leaving.taken(of(.0029)) == ("nobody buys again", "2%")
    assert leaving.taken(of(.01, lost=[("both lists", "any lead")])) == ("both lists", "3%")  # 2% stands beside a lead that loses
    every = [("both lists", lead) for lead in leaving.LEADS]
    assert leaving.taken(of(.01, lost=every)) == ("nobody buys again", "2%")
    assert leaving.taken(of(.01, lost=[*every, *(("nobody buys again", lead) for lead in leaving.LEADS)])) is None
    assert leaving.ORDER.keys() == leaving.LEADS.keys() - {"any lead"} and all(set(beside) <= leaving.LEADS.keys() for beside in leaving.ORDER.values())
