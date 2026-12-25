"""draws.py: today's ranker is build.py's to the byte, each draw changes what it says and nothing else, no other place in the code sets a limit
again, the mean of several rankers is the mean of their scores, and no request teaches and is asked."""

import contextlib

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import bundle_age as ba
import draws
import fresh
import rankers
import shop_fixture
import short_histories as sh
import together

import lightgbm
import numpy as np
import pytest

ROWS = shop_fixture.rows(16)
T = ROWS[-1][2] - 10 * fresh.DAY


@pytest.fixture(autouse=True)
def seed_of_the_build(monkeypatch):
    """The steps set build.SEED, and the next test shall not have theirs."""
    monkeypatch.setattr(build, "SEED", 1)


def made_up(requests=700, seed=0):
    """What read keeps of a shop whose requests have 150 to 250 candidates, of which the likelier are bought, asked for 60 of them."""
    rng = np.random.default_rng(seed)
    n = rng.integers(150, 251, requests)
    x = rng.random((n.sum(), draws.FEATURES), np.float32)
    y = rng.random(len(x)) < .03 * x[:, 0] * (1 + x[:, 6])
    y[np.cumsum(n) - 1], y[np.cumsum(n) - n] = False, True
    k = n[:60].sum()
    return {"could": requests + 300, "who": np.sort(rng.permutation(requests + 300)[:requests]), "tx": x, "ty": y, "tn": n, "general": np.array(build.GENERAL),
            "x": x[:k], "y": y[:k], "ids": np.arange(k, dtype=np.int32), "n": n[:60], "times": np.array([1, 2, 3, 4])}


SHOP = made_up()


def requests_of(d):
    ends = np.cumsum(d["tn"])
    return [(d["tx"][a:b], d["ty"][a:b]) for a, b in zip(ends - d["tn"], ends)]


@pytest.mark.parametrize("seed", (1, 2))
@pytest.mark.parametrize("requests", (700, 60))
def test_today_s_ranker_is_that_of_build(monkeypatch, seed, requests):
    d = SHOP if requests == 700 else made_up(requests)
    monkeypatch.setattr(build, "SEED", seed)
    graph, _ = draws.ranker(d, draws.Way(), draws.Seeds(seed, seed, seed))
    assert graph.SerializeToString() == build.train_ranker(requests_of(d), draws.FEATURES)[0].SerializeToString()


@pytest.mark.parametrize("most", (1, 40, 10**6))
def test_the_requests_are_those_that_build_draws(monkeypatch, most):
    b = draws.made([r for r in ROWS if r[2] < T], T, [])
    kept, could, who, teach = draws.lessons_of(b, [general for _, general in build.TRIED])
    d = {"could": could, "who": who, "tx": np.concatenate([q[0] for q in teach]), "ty": np.concatenate([q[1] for q in teach]), "tn": np.array([len(q[1]) for q in teach])}
    monkeypatch.setattr(build, "SEED", 1)
    vecs, _, user_vector, *_ = build.als_model(b.train, b.ix, build.TRIED[kept][0], "onnx")
    for seed in (1, 2):
        monkeypatch.setattr(build, "als_vectors", lambda *a: vecs)
        monkeypatch.setattr(build, "SEED", seed)
        want = list(build.ranker_queries(vecs, b.sources, build.sequences(b.train, b.ix), b.valid, b.ix, user_vector, build.retained(b.train, b.ix, together.YEAR), most).values())
        rows, sizes = draws.taught(d, draws.Way(most=most), draws.Seeds(seed, 9, 9))
        assert np.array_equal(sizes, [len(q[1]) for q in want]) and np.array_equal(d["tx"][rows], np.concatenate([q[0] for q in want])) and len(want) == min(most, len(teach))


def test_what_teaches_lightgbm_is_what_the_way_says(monkeypatch):
    seen, train = [], lightgbm.train
    monkeypatch.setattr(lightgbm, "train", lambda params, data, rounds: seen.append((params, data.num_data(), len(data.get_group()), rounds)) or train(params, data, rounds))
    monkeypatch.setattr(lightgbm.Dataset, "num_data", lambda self: len(self.data))
    monkeypatch.setattr(lightgbm.Dataset, "get_group", lambda self: self.group)
    bought = np.add.reduceat(SHOP["ty"].astype(int), np.cumsum(SHOP["tn"]) - SHOP["tn"])
    for others in (100, 180, draws.EVERY):
        _, about = draws.ranker(SHOP, draws.Way(others=others, trees=20), draws.Seeds(1, 1, 1))
        assert seen[-1][1] == about["rows"] == np.minimum(SHOP["tn"], others + bought).sum() and seen[-1][2] == about["requests"] == 700 and seen[-1][3] == about["trees"] == 20
    _, about = draws.ranker(SHOP, draws.Way(most=600, members=3, trees=10, rate=.4), draws.Seeds(1, 1, 1))
    assert [s[2:] for s in seen[-3:]] == [(600, 10)] * 3 and len({s[0]["seed"] for s in seen[-3:]}) == 3 and all(s[0]["learning_rate"] == .4 for s in seen[-3:]) and about["trees"] == 30 and about["leaves"] <= 7


def test_each_draw_draws_what_it_says():
    way, first = draws.Way(most=600, trees=20), draws.Seeds(1, 1, 1)
    rows, sizes = draws.taught(SHOP, way, first)
    of = np.repeat(np.arange(len(SHOP["tn"])), SHOP["tn"])
    for seeds, requests, others in ((draws.Seeds(2, 1, 1), False, False), (draws.Seeds(1, 2, 1), True, False), (draws.Seeds(1, 1, 2), True, True)):
        other, _ = draws.taught(SHOP, way, seeds)
        assert np.array_equal(np.unique(of[rows]), np.unique(of[other])) == requests and np.array_equal(rows, other) == others
        assert draws.ranker(SHOP, way, seeds)[0] != draws.ranker(SHOP, way, first)[0]
    assert not np.array_equal(draws.taught(SHOP, way, first, 1)[0], rows) and SHOP["ty"][rows].sum() == SHOP["ty"][np.isin(of, of[rows])].sum()


def test_the_members_of_a_small_shop_s_ranker_share_its_requests():
    """A shop that has 500 requests has no others for the second member; one that has more than teach draws again for each."""
    of = np.repeat(np.arange(len(SHOP["tn"])), SHOP["tn"])
    small, large = ([draws.taught(SHOP, way, draws.Seeds(1, 1, 1), k)[0] for k in range(3)] for way in (draws.way_of("500 requests"), draws.Way(most=500)))
    assert np.array_equal(small[0], large[0])
    assert len({tuple(rows) for rows in small}) == 3 and len({tuple(np.unique(of[rows])) for rows in small}) == 1 and len(np.unique(of[small[0]])) == 500
    assert len({tuple(np.unique(of[rows])) for rows in large}) == 3


def test_lightgbm_draws_requests_and_features_for_each_tree():
    """About half of the rows stand at a tree's root, another number for each tree, where a draw of rows in place of requests would have the same; and a tree splits by half of the 11 features at most."""
    rows, _ = draws.taught(SHOP, draws.Way(), draws.Seeds(1, 1, 1))
    trees = {s: draws.fit(SHOP, draws.way_of(s)._replace(trees=40), draws.Seeds(1, 1, 1)).dump_model()["tree_info"] for s in ("today", "rows by request 0.5", "features 0.5")}
    counts = {s: [t["tree_structure"]["internal_count"] for t in some] for s, some in trees.items()}
    assert set(counts["today"]) == {len(rows)} and len(set(counts["rows by request 0.5"])) > 20 and .4 < np.mean(counts["rows by request 0.5"]) / len(rows) < .6

    def splits(node):
        return {node["split_feature"]} | splits(node["left_child"]) | splits(node["right_child"]) if "split_feature" in node else set()
    used = [splits(t["tree_structure"]) for t in trees["features 0.5"]]
    assert max(map(len, used)) <= 6 and len(set.union(*used)) > 6


@pytest.mark.parametrize("system", ["today", *draws.FAMILIES["LightGBM's own drawing"]])
def test_lightgbm_learns_from_the_scores_of_its_trees(system):
    """Where bagging_by_query draws more than half of the requests, LightGBM 4.7.0 adds the scores of the others to the first row (its issue 7570), and then ends after some dozen trees without a word. So no way draws more."""
    rows, sizes = draws.taught(SHOP, draws.Way(), draws.Seeds(1, 1, 1))
    x, y, held = SHOP["tx"][rows].astype(float), SHOP["ty"][rows].astype(int), []
    params = {**build.TREES, **draws.way_of(system).more, "monotone_constraints": draws.RISING, "metric": "None", "seed": 1}

    def wrong(params):
        data = lightgbm.Dataset(x, y, group=sizes)
        model = lightgbm.train(params, data, 5, valid_sets=[data], feval=lambda scores, _: held.append(scores.copy()) or ("none", 0., True))
        return np.mean(abs(held[-1] - model.predict(x, raw_score=True)) > 1e-9)
    assert wrong(params) == 0
    if "bagging_fraction" in params:
        assert wrong(params | {"bagging_fraction": .8}) > .1  # if this fails, LightGBM is mended


def test_the_mean_of_several_rankers():
    way, seeds = draws.Way(members=3, trees=30, rate=.3), draws.Seeds(1, 1, 1)
    models = [draws.fit(SHOP, way, seeds, k) for k in range(3)]
    graph, about = draws.ranker(SHOP, way, seeds)
    want = np.mean([m.predict(SHOP["x"], raw_score=True) for m in models], 0)
    got = build.session(graph.SerializeToString()).run(["score"], {"features": SHOP["x"]})[0]
    assert np.abs(got - want).max() < 1e-5 and np.std(want) > .01 and 1 < about["scales"] < 1.2
    assert build.check_ranker(build.session(graph.SerializeToString()), draws.FEATURES) is None


def test_what_ends_a_table():
    fine, way = {"trees": [300, 300], "drawn": [True, True], "graph": ["a", "b"], "scales": [1.1, 1.2]}, draws.Way()
    assert draws.amiss(fine, way) is None and draws.amiss(fine, draws.Way(members=3, trees=100)) is None
    assert draws.amiss(fine | {"graph": ["a", "a"]}, way) == "two draws gave the same ranker"
    linear = {"trees": [0, 0], "graph": ["a", "a"], "scales": [1., 1.]}
    assert draws.amiss(linear | {"drawn": [False, False]}, way) is None and draws.amiss(linear | {"drawn": [True, True]}, way) == "two draws gave the same ranker"
    assert "trees" in draws.amiss(fine, draws.Way(members=3)) and "scale" in draws.amiss(fine | {"scales": [1.1, 1.6]}, way)


def test_members_of_other_scales_show(monkeypatch):
    fit = draws.fit
    monkeypatch.setattr(draws, "fit", lambda d, way, seeds, member=0: fit(d, way._replace(rate=way.rate * (1 + 2 * member)), seeds, member))
    assert draws.ranker(SHOP, draws.Way(members=2, trees=20), draws.Seeds(1, 1, 1))[1]["scales"] > draws.SCALES


def test_the_linear_ranker_learns_from_every_candidate_or_from_100_others():
    d = made_up(60)
    first, second = draws.Seeds(1, 1, 1), draws.Seeds(2, 2, 2)
    (all_, about), (again, _) = (draws.ranker(d, draws.way_of("today"), s) for s in (first, second))
    assert all_ == again and not about["drawn"] and about["rows"] == len(d["ty"]) and not about["trees"]
    (some, about), (other, _) = (draws.ranker(d, draws.way_of("linear, 100 others"), s) for s in (first, second))
    assert len({g.SerializeToString() for g in (all_, some, other)}) == 3 and about["drawn"] and about["rows"] == 60 * 100 + d["ty"].sum()
    assert draws.ranker(SHOP, draws.way_of("linear, 100 others"), first)[0] == draws.ranker(SHOP, draws.way_of("today"), first)[0]  # trees


def test_the_name_of_a_way():
    way = draws.way_of("all others + rows by request 0.5 + features 0.8 + 3 of 100 trees at 0.15")
    assert way == draws.Way(others=draws.EVERY, members=3, trees=100, rate=.15, more={"bagging_by_query": True, "bagging_fraction": .5, "bagging_freq": 1, "feature_fraction": .8})
    assert draws.way_of("today") == draws.Way() == (build.OTHERS, build.MOST, 1, build.ROUNDS, build.TREES["learning_rate"], {}, draws.EVERY, draws.EVERY)
    assert all(w.members * w.trees == build.ROUNDS for names in draws.FAMILIES.values() for w in map(draws.way_of, names)) and sum(map(len, draws.FAMILIES.values())) == 15


def test_what_goes_on():
    a, d, c = "all others", "features 0.5", "3 of 100 trees at 0.1"
    none = dict.fromkeys((a, d, c, f"{a} + {d}"), ())
    assert [draws.code_of(s) for s in (a, d, f"{a} + {d}", c, f"{a} + {d} + {c}")] == [1, 2, 3, 4, 7]
    assert draws.goes_on({a: .01, d: .011, c: .012, f"{a} + {d}": .0125}, none) == a and draws.goes_on({a: .009, d: .011, c: .012, f"{a} + {d}": .013}, none) == d
    assert draws.goes_on({a: .01, d: .011, c: .012, f"{a} + {d}": .0125}, none | {a: ("uci",)}) == d and draws.goes_on({a: -.01, d: -.002}, none) is None
    change = {n: .001 for names in draws.FAMILIES.values() for n in names} | {a: .01, d: .01, c: -.01}
    assert draws.together_of(change | {n: -.01 for n in draws.FAMILIES["several rankers"]}) == [f"{a} + {d}"]
    assert draws.together_of(change | {c: .02}) == [f"{a} + {d}", f"{a} + {c}", f"{d} + {c}", f"{a} + {d} + {c}"]


def test_the_general_weights_leave_a_data_set_out():
    without = [draws.generals_but(name) for name in together.CASES]
    assert np.abs(np.mean([w[1] for w in without], 0) - build.TRIED[1][1]).max() < .02 and np.abs(np.mean([w[0] for w in without], 0) - build.TRIED[0][1]).max() < .02
    assert without[0] != without[1]


def test_the_interval_holds_the_luck_of_the_draws(monkeypatch, tmp_path):
    """Two ways whose requests are the same but for one, and whose totals jump from draw to draw."""
    rng, users = np.random.default_rng(0), np.repeat(np.arange(500), 2)
    base, graph = rng.integers(0, 3, 1000), {}
    totals = {"today": np.array([1000., 1000, 1000]), "all others": np.array([1100., 1000, 900])}
    monkeypatch.setattr(draws, "teaching", lambda *_: np.ones(1, int))
    monkeypatch.setattr(draws, "customers", lambda *_: (users, np.ones(1000, bool), np.zeros(1000, int)))
    monkeypatch.setattr(draws, "found", lambda w, n, s, some, k: draws.Found(np.repeat(base[:, None], 3, 1).astype(float), {"total": totals[s][None], "graph": np.array([[graph.get(s, s) + str(j) for j in k]])} | {x: np.ones((1, 3)) for x in ("requests", "rows", "trees", "leaves", "took")}))
    _, n, _, change, drawn, luck, _ = draws.against((None, "uci", ["1-0"], ["today", "all others"], range(3), False))
    assert n == 1000 and change[1] == 0 and np.allclose(luck, [0, .1]) and abs(drawn[:, 1].std() - .1 / 3**.5) < .002 and not drawn[:, 0].any()


@pytest.mark.parametrize("whole", (0., .01, .02))  # what a draw moves for all customers alike
def test_rankers_of_the_same_settings(monkeypatch, whole):
    """The first pair by hand; and of made-up rankers that differ in nothing but their draws about 5% lie apart once each part of the luck is in the interval once: fewer if a part is in it twice, as in D219's, and as many by the other rankers alone."""
    monkeypatch.setattr(sh, "RESAMPLES", 200)
    monkeypatch.setattr(draws, "SPLITS", 2)
    rng, users, bundle = np.random.default_rng(0), np.tile(np.arange(400), 8), np.repeat(np.arange(8), 400)
    apart, times = np.zeros(4), 40
    for _ in range(times):
        x = 3 + rng.normal(size=(3200, 1)) + rng.normal(0, whole * 8**.5, (8, 10))[bundle] + rng.normal(0, .5, (3200, 10))
        pairs, threes = draws.alike(x, users, bundle)
        assert pairs.shape == (45, 7) and threes.shape == (2, 3)
        rest = np.stack([x[bundle == b] for b in range(8)]).sum(1)
        twice = [abs(change) > np.hypot((high - low) / 2, 1.96 * np.sqrt(2 * np.delete(rest, pair, 1).var(1, ddof=1).sum()) / rest.mean(1).sum())
                 for (change, low, high, *_), pair in zip(pairs, ((i, j) for i in range(10) for j in range(i)))]
        apart += [draws.one_side(pairs[:, 1], pairs[:, 2]), np.sum(twice), draws.one_side(pairs[:, 3], pairs[:, 4]), draws.one_side(pairs[:, 5], pairs[:, 6])]
    customers, twice, once, alone = apart / 45 / times
    assert twice < .035 < once < .075 and .03 < alone < .07 and customers > (.03, .09, .25)[int(whole * 100)]
    total, others = x.sum(0), np.arange(2, 10)
    change, low, high, below, above, *ends = pairs[0]  # ranker 1 against ranker 0
    luck = rest[:, others].var(1, ddof=1).sum() - x[:, others].var(1, ddof=1).sum()
    part = 1.96 * (2 * max(0, luck))**.5 / total[others].mean()
    assert change == pytest.approx(total[1] / total[0] - 1) and change - below == pytest.approx(((change - low)**2 + part**2)**.5) and above - change == pytest.approx(((high - change)**2 + part**2)**.5)
    assert ends[1] - change == pytest.approx(2.3646 * 2**.5 * total[others].std(ddof=1) / total[others].mean(), rel=1e-4)


@pytest.mark.parametrize("once", (False, True))
def test_what_a_draw_changes_from_customer_to_customer_counts_once(monkeypatch, once):
    """Two ways worth the same, each customer liking one or the other better, and eight bundles with three draws: the interval holds 0 in about 95% of cases with it counted once, and in more with it counted twice."""
    monkeypatch.setattr(sh, "RESAMPLES", 300)
    rng, users, bundle, held = np.random.default_rng(0), np.tile(np.arange(300), 8), np.repeat(np.arange(8), 300), 0
    monkeypatch.setattr(draws, "customers", lambda *_: (users, np.ones(2400, bool), bundle))
    monkeypatch.setattr(draws, "teaching", lambda *_: np.ones(8, int))

    def made(like):
        return 3 + like + rng.normal(0, .02, (8, 3))[bundle] + rng.normal(0, .7, (2400, 3))
    for _ in range(300):
        by = {"today": made(0), "all others": made(rng.normal(0, .3, 300)[users][:, None])}
        monkeypatch.setattr(draws, "found", lambda w, n, s, some, k: draws.Found(by[s], {"total": np.stack([by[s][bundle == b].sum(0) for b in range(8)]), "graph": np.full((8, 3), s)} | {x: np.ones((8, 3)) for x in ("requests", "rows", "trees", "leaves", "took")}))
        low, high = als_shops.ends(draws.against((None, "uci", [], ["today", "all others"], range(3), once))[4])[1]
        held += low <= 0 <= high
    assert (.92 < held / 300 < .975) if once else held / 300 > .97


def test_a_way_that_changed_nothing_ends_the_table(monkeypatch):
    """Today's rankers under the name of another way, and 5,000 requests where all 6,000 should teach. Where 4,000 could teach, every request gives today's ranker by right."""
    monkeypatch.setattr(draws, "customers", lambda *_: (np.arange(9), np.ones(9, bool), np.zeros(9, int)))
    monkeypatch.setattr(draws, "found", lambda w, n, s, some, k: draws.Found(np.ones((9, 3)), {"total": np.full((1, 3), 9), "graph": np.array([["a", "b", "c"]]), "requests": np.full((1, 3), min(could, 5000))} | {x: np.ones((1, 3)) for x in ("rows", "trees", "leaves", "took")}))
    monkeypatch.setattr(draws, "teaching", lambda *_: np.array([could]))
    for could, system, says in ((4000, "all others", "not in effect"), (6000, "all others", "not in effect"), (6000, "every request", "not as many"), (4000, "every request", None)):
        with pytest.raises(SystemExit, match=says) if says else contextlib.nullcontext():
            draws.against((None, "uci", ["1-0"], ["today", system], range(3), False))


def below(a):
    return .1, .2


@pytest.mark.parametrize("luck", (0, 40))
def test_builds_that_differ_only_in_their_draws(monkeypatch, luck):
    """Two draws of 1,000 customers' right items lie wholly apart in one direction in 2.5% of pairs if only the customers differ, and far more often if a draw moves many customers at once."""
    rng = np.random.default_rng(0)
    right = {stem: rng.integers(0, 4, (1000, 24)) + (rng.random((1000, 24)) < rng.random(24) * luck / 100) for stem in [f"{s}-{at}" for s in (1, 2, 3) for at in range(2)]}
    monkeypatch.setattr(draws, "customers", lambda w, n, some: (np.arange(1000), np.ones(1000, bool), np.zeros(1000, int)))
    monkeypatch.setattr(draws, "found", lambda w, n, s, some, k: draws.Found(right[some[0]][:, : len(k)].astype(float), {}))
    share = draws.nothing((None, "cosmetics"))
    assert max(share) < .06 if not luck else min(share) > .1


def test_what_the_luck_adds_to_an_interval(monkeypatch, tmp_path):
    """By hand: every bundle's ranker finds 90, 100 or 110, so 10% apart, half of it with each of two customers. Each has a variance of 25, which their interval holds, so 50 of the 100 are left, or 7.1%. The half that does not choose has 7 bundles and 3 seeds."""
    monkeypatch.setattr(draws, "stems", lambda name, half: [f"{s}-{at}" for s in als_shops.SEEDS[half] for at in range(7 + (not half))])
    monkeypatch.setattr(draws, "found", lambda w, n, s, some, k: draws.Found(np.tile([45., 50, 55], (2 * len(some), 1)), {"total": np.tile([90, 100, 110], (len(some), 1))}))
    monkeypatch.setattr(draws, "customers", lambda w, n, some: (np.tile([0, 1], len(some)), np.ones(2 * len(some), bool), np.repeat(np.arange(len(some)), 2)))
    monkeypatch.setattr(draws, "nothing", below)
    draws.intervals(tmp_path, tmp_path / "intervals.md")
    assert "in 48% of cases, where it should in 10%" in (tmp_path / "intervals.md").read_text()
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in (tmp_path / "intervals.md").read_text().splitlines() if line.startswith("| ")]
    one, own, three, every, shop = rows[1:6]
    assert set(one[2:]) == {"10.0%"} and set(own[2:]) == {"7.1%"} and set(three[2:]) == {f"±{1.96 * 10 / 21**.5:.1f}%"} and set(shop[2:]) == {f"±{1.96 * 10 / 3**.5:.1f}%"}
    assert set(every[2:]) == {f"±{1.96 * 10 / 15**.5:.1f}%"} and three[1] == f"±{1.96 * 10 / 21**.5 / 7**.5:.1f}%"
    line = next(row for row in rows if row[0] == "768 rows")
    more = dict(zip(rows[0], line))
    assert more["electronics"] == f"-2.4% ±1.2%, ±{(1.25**2 + 1.96**2 * 100 / 21)**.5:.1f}%, 58%, **no longer certain**"


def test_what_a_build_would_take(monkeypatch):
    monkeypatch.setattr(build, "SEED", 1)
    queries = requests_of(SHOP)
    graph, _ = draws.trainer(draws.way_of("today"))(queries, draws.FEATURES)
    assert graph == build.train_ranker(queries, draws.FEATURES)[0]
    system = "all others + 10 of 30 trees at 0.5"
    assert draws.trainer(draws.way_of(system))(queries, draws.FEATURES)[0] == draws.ranker(SHOP, draws.way_of(system), draws.Seeds(1, 1, 1))[0]
    assert draws.trainer(draws.way_of(system))(queries[:60], draws.FEATURES)[0] == build.train_ranker(queries[:60], draws.FEATURES)[0]
    # The halves that judge the settings of ALS learn by trees even with fewer than LEAST requests, and then too from 100 others.
    assert draws.trainer(draws.way_of("today"))(queries[:300], draws.FEATURES, True)[0] == build.train_ranker(queries[:300], draws.FEATURES, True)[0]


def test_small_shops(monkeypatch, tmp_path):
    monkeypatch.setattr(als_shops, "STARTS", {name: 2 for name in together.CASES})
    monkeypatch.setattr(als_shops, "CASE", lambda *_: ba.Case(ROWS, [T - 5 * fresh.DAY, T], False, build.BASELINE_ALS))
    monkeypatch.setattr(together, "CASES", ["uci", "cosmetics"])
    monkeypatch.setattr(draws, "generals_but", lambda name: [general for _, general in build.TRIED])
    systems = ["today", "linear, 100 others"]
    monkeypatch.setitem(draws.PARTS, systems[1], {"linear": 10})  # the shop has few items
    for name in together.CASES:
        for k in range(3):
            draws.small((name, 100, k, None, None, tmp_path))
            draws.teach((tmp_path / "small", name, f"100-{k}", systems, range(1, 4), "all"))
    d = np.load(tmp_path / "small/read/uci/100-0.npz")
    assert len(d["tn"]) and d["y"].any() and draws.hits_of(d).all()
    teach, sums = draws.small_sums(tmp_path, systems, "uci")
    assert len(teach) == 3 and sums.min() > 0 and (sums[:, 0] != sums[:, 1]).any()
    draws.smalls(tmp_path, tmp_path / "small.md", systems[1:])
    assert "| all | 6; 2 | " in (tmp_path / "small.md").read_text()


def test_four_categories_as_one_shop(monkeypatch, tmp_path):
    """Each a part of the shop's customers; together they teach by more requests than build.MOST."""
    parts = {name: ba.Case([r for r in ROWS if sum(map(ord, r[0])) % 4 == k], [T], False, build.BASELINE_ALS) for k, name in enumerate(together.AMAZON)}
    monkeypatch.setattr(als_shops, "CASE", lambda name, *_: parts[name])
    assert draws.case_of(draws.UNION, None, None, None).rows == ROWS
    for where, what, value in ((build, "MOST", 60), (build, "LEAST", 30), (draws, "UNION_AT", (0,))):
        monkeypatch.setattr(where, what, value)
    monkeypatch.setitem(build.TREES, "min_data_in_leaf", 20)
    monkeypatch.setitem(draws.PARTS, "today", {"most": 60})
    monkeypatch.setitem(draws.PARTS, "500 requests", {"has": 40})
    systems = ["500 requests", "every request"]
    draws.read((draws.UNION, 0, None, None, tmp_path, 1))
    draws.teach((tmp_path, draws.UNION, "1-0", ["today", *systems], range(1, 6), "all"))
    draws.requests(tmp_path, tmp_path / "requests.md", systems)
    text = (tmp_path / "requests.md").read_text()
    assert "| today, 60 |" in text and "| 500 requests, 40 |" in text and f"| every request, {len(np.load(tmp_path / 'read' / draws.UNION / '1-0.npz')['who'])} |" in text


def test_from_the_orders_to_the_table(monkeypatch, tmp_path):
    monkeypatch.setattr(als_shops, "STARTS", {name: 1 for name in together.CASES})
    monkeypatch.setattr(als_shops, "CASE", lambda *_: ba.Case(ROWS, [T], False, build.BASELINE_ALS))
    monkeypatch.setattr(together, "CASES", ["uci", "cosmetics"])
    monkeypatch.setattr(build, "LEAST", 50)
    monkeypatch.setitem(build.TREES, "min_data_in_leaf", 20)
    monkeypatch.setattr(draws, "LUCK", 6)
    for name in together.CASES:
        draws.read((name, 0, None, None, tmp_path, 1))
        for drawn in ("all", "the others", "LightGBM's own"):
            draws.teach((tmp_path, name, "1-0", ["today"], range(1, 7), drawn))
    # The ranker of draw 1 shows what rankers.path has for the build's own, with the setting that the build keeps.
    d = dict(np.load(tmp_path / "read/uci/1-0.npz"))
    case = ba.Case(ROWS, [T], False, build.TRIED[d["kept"]][0])
    monkeypatch.setattr(together, "case", lambda *_: case)
    monkeypatch.setattr(build, "GENERAL", build.TRIED[d["kept"]][1])
    monkeypatch.setitem(rankers.SETS, "path", {"as built": rankers.SETS["path"]["as built"]})
    rankers.path(("uci", 0, None, None, tmp_path, 1, False, "path"))
    want = np.load(tmp_path / "path/uci/1-0.npz")
    users, hit, _ = draws.customers(tmp_path, "uci", ["1-0"])
    got = draws.whole(draws.found(tmp_path, "uci", "today", ["1-0"], [1]).right, hit)[:, 0]
    assert np.array_equal(got, want["right"].sum((1, 2))) and np.array_equal(users, want["user"]) and got.sum() > 10
    d["times"][3] = d["times"][2]  # a request that teaches and is asked
    together.save(tmp_path / "read/uci/2-0.npz", **d)
    with pytest.raises(SystemExit, match="learns from what it is asked"):
        draws.teach((tmp_path, "uci", "2-0", ["today"], [1], "all"))
    monkeypatch.setattr(sh, "RESAMPLES", 50)
    draws.luck(tmp_path, tmp_path / "luck.md")
    assert (tmp_path / "luck.md").read_text().count("of 30 |") == 3
    # And the ways, by the rule.
    monkeypatch.setattr(draws, "DRAWS", dict.fromkeys(together.CASES, 3))
    monkeypatch.setattr(draws, "FAMILIES", {"more others": ("200 others",), "several rankers": ("3 of 100 trees at 0.15",)})
    monkeypatch.setattr(draws, "stems", lambda name, half: ["1-0"])
    monkeypatch.setattr(als_shops, "SEEDS", {0: (1,), 1: (1,)})
    monkeypatch.setitem(draws.PARTS, "200 others", {"others": 20})
    monkeypatch.setattr(draws, "FEW", ("500 requests",))
    monkeypatch.setitem(draws.PARTS, "500 requests", {"has": 60})
    both = "200 others + 3 of 100 trees at 0.15"
    for name in together.CASES:
        draws.teach((tmp_path, name, "1-0", ["200 others", "3 of 100 trees at 0.15", both, "500 requests", f"500 requests + {both}"], range(1, 4), "all"))
    draws.choose(tmp_path, tmp_path / "choosing.md", [both], False)
    draws.choose(tmp_path, tmp_path / "once.md", [both], True)
    text, once = ((tmp_path / f"{name}.md").read_text() for name in ("choosing", "once"))
    assert "To the other half goes" in text and "judges nothing" not in text and "judges nothing" in once and text != once.replace(draws.ONCE, "")
    monkeypatch.setattr(draws, "small_change", lambda *_: (0., np.array([-.01, .01])))
    for shop in draws.LIMITS:
        (tmp_path / "cost" / shop).mkdir(parents=True)
        for system, took in (("today", 70), (both, 85)):
            (tmp_path / "cost" / shop / f"{system.replace(' ', '-')}-0.json").write_text(f"[{took}, 1.1]")
    draws.count(tmp_path, tmp_path / "counted.md", both, False)
    text = (tmp_path / "counted.md").read_text()
    assert "takes 85 s where it took 70, and 1.1 GB where it took 1.1: at most 90 s and 1 GB more: **holds**" in text and "The rule says **" in text
    assert f"| here | {got.mean() * 100:.2f} | " in text
