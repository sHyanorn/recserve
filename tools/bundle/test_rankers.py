"""rankers.py: what it reads for every item at once is what the builder's requests read, nothing of it comes from the time of a request
on, and its linear ranker by the order within a request is worked out by a plain loop."""

import copy
import gzip
import json
import os

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import own
import rankers as r
import rankers_posthoc
import shop_fixture
import short_histories as sh
import together
from test_build import requests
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
        # In one order, but for scores that are one in float32.
        assert not len(beyond) and (not has_user or np.array_equal(every[ids, 0], x[:, 0]))
        ids, by = np.sort(ids), np.argsort(want)
        assert ids.tolist() == want[by].tolist()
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


def test_the_builder_teaches_the_same(monkeypatch):
    """build.train_ranker scores as TREES from build.LEAST requests on, and below, if it drew to 0, as LINEAR."""
    monkeypatch.setattr(build, "GENERAL", [0] * 11)
    monkeypatch.setattr(build, "PULL", 1)
    asked = list(requests(build.LEAST, 11))
    new = np.concatenate([x for x, _ in requests(9, 11)])
    for some, ranker in ((asked, r.TREES), (asked[1:], r.LINEAR)):
        d = {"tcut": np.full(len(some), .9), "tn": np.full(len(some), 60), "ty": np.concatenate([y for _, y in some]), "tx": np.zeros((60 * len(some), len(r.COLUMNS) + len(r.MORE)))}
        d["tx"][:, ranker.columns] = np.concatenate([x for x, _ in some])
        graph, _ = build.train_ranker(some, 11)
        assert np.allclose(build.session(graph.SerializeToString()).run(None, {"features": new})[0], r.taught_ranker(ranker, d)(new.astype(np.float64)), atol=1e-5)


@pytest.mark.skipif(not (own.HERE / "../../bin/gateway").exists() and not os.environ.get("RECSERVE_REQUIRE_GATEWAY"), reason="needs make build")
@pytest.mark.parametrize("shops, model", [(1, "conditional_logit"), (7, "lightgbm")])
def test_the_replay_gives_the_gateway_s_lists(tmp_path, monkeypatch, shops, model):
    """On so many of the fixture's shops as one, built from all but the last 10 days: each customer's ten items at each of their
    events in those days, from the builder and the gateway, are the replay's."""
    rows = sorted({(f"{n}-{u}", i, t) for n in range(shops) for u, i, t in shop_fixture.rows(16 + n)}, key=lambda e: (e[2], e[0], e[1]))
    T = rows[-1][2] - 10 * fresh.DAY
    monkeypatch.setattr(together, "case", lambda *_: ba.Case(rows, [T], False, build.BASELINE_ALS))
    monkeypatch.setitem(r.SETS, "path", {"as built": r.SETS["path"]["as built"]})
    r.path(("shop", 0, None, None, tmp_path, 1, False, "path"))
    d, ids = np.load(tmp_path / "path/shop/1-0.npz"), [None, *sorted({i for _, i, t in rows if t < T})]
    replay = [[ids[n] for n in top if n] for top in d["lists"][:, 0].tolist()]

    (files,) = ba.exports(tmp_path, "C", rows, [T])
    version = sh.bundle(sh.ROOT, files, tmp_path / "bundle", "Shop", 1, sets={"PARTNERS": 0, "NEW_CUSTOMER_DAYS": 14}, **sh.SHOP)  # the replay is of before both (D283, D285)
    assert json.loads((tmp_path / "bundle" / version / "manifest.json").read_text())["build"]["ranker"]["model"] == model
    events, history = [e for e in rows if e[2] >= T], together.timed(rows, {i: n for n, i in enumerate(ids) if i})
    got = ba.replayed(sh.ROOT, tmp_path, version, own.preloads(files), events, [len(history(u, t)[0]) > 0 for u, _, t in events])
    assert len(got) == len(replay) > 50 and got == replay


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


def test_the_rule_of_the_confirmation():
    """A gain on the categories together and, in the first step, on X5, no loss of any other part, and "auto" as good as before on both shops."""
    x5, ta_feng = r.SHOPS
    data = [*r.CATEGORIES, r.TOGETHER, *r.SHOPS]
    ends = {(c, how, g): (.01, .1) for c in data for how in (r.WITHOUT, r.AUTO) for g in r.GROUPS}

    def fails(change, gain=(r.TOGETHER, x5)):
        return [what for what, ok in r.rule(ends | change, gain) if not ok]
    assert fails({}) == [] and len(r.rule(ends, (r.TOGETHER, x5))) == 2 + 11 + 2 and len(r.rule(ends, (r.TOGETHER,))) == 1 + 12 + 2
    worth_nothing, worse = {(x5, r.WITHOUT, "all"): (-.1, .1)}, {(x5, r.WITHOUT, "all"): (-.1, -.01)}
    assert fails(worth_nothing, (r.TOGETHER,)) == [] and len(fails(worth_nothing)) == len(fails(worse, (r.TOGETHER,))) == 1
    for key in ((r.TOGETHER, r.WITHOUT, "all"), (x5, r.WITHOUT, "all")):
        assert len(fails({key: (0., .1)})) == 1
    for key in ((ta_feng, r.WITHOUT, "all"), (x5, r.WITHOUT, "one order"), (r.CATEGORIES[1], r.WITHOUT, "several orders"), (r.CATEGORIES[0], r.WITHOUT, "all")):
        assert fails({key: (-.1, 0.)}) == [] and len(fails({key: (-.1, -.01)})) == 1
    for c in r.SHOPS:
        assert fails({(c, r.AUTO, "all"): (-.029, .1)}) == [] and len(fails({(c, r.AUTO, "all"): (-.03, .1)})) == 1
    assert fails({(ta_feng, r.AUTO, "one order"): (-.5, -.4), (x5, "own 5", "all"): (-.5, -.4)}) == []  # in no rule


def test_the_requests_of_a_category(tmp_path):
    """Each event whose customer had one in the year before asks; right is its own item; the orders before are the different times of that year."""
    old, asked, had = [("u", "a", 9100), ("u", "b", 9100), ("v", "a", 9500)], [("u", "c", 9460), ("v", "c", 9501), ("v", "d", 9501), ("v", "e", 9502)], [True] * 4
    old, events = ([(u, i, day * fresh.DAY) for u, i, day in some] for some in (old, asked))
    (tmp_path / "C").mkdir()
    for s, rows in (("train", old), ("valid", []), ("test", [])):
        with gzip.open(tmp_path / f"Shop.{s}.csv.gz", "wt") as f:
            f.writelines(",".join(map(str, row)) + "\n" for row in [build.COLUMNS, *((u, i, 1, t) for u, i, t in rows)])
    for tag, lists in (("old", [["c"], ["x"], ["c", "d"], []]), ("new", [["x"], ["c"], ["d"], ["e"]])):
        (tmp_path / f"C/{tag}-0.json").write_text(json.dumps({"ranker": ["lightgbm", 9], "lists": lists}))
    got = r.of_category(tmp_path, "C", [(tmp_path, events, had)], ("old", "new"))
    assert {tag: (q.tolist(), i.tolist()) for tag, (q, i) in got.right[r.WITHOUT].items()} == {"old": ([0, 2], ["c", "d"]), "new": ([1, 2, 3], ["c", "d", "e"])}
    assert got.users.tolist() == ["u", "v", "v", "v"] and got.orders.tolist() == [1, 1, 1, 2] and got.rankers["new"] == [["lightgbm", 9]]
    both = r.together_of({"C": got, "D": got})
    old, new, (share, low, high), items = both.change(r.WITHOUT, np.ones(8, bool))
    assert old.tolist() == [1, 0, 1, 0] * 2 and new.tolist() == [0, 1, 1, 1] * 2 and share == .5 and low < share < high
    assert [x.tolist() for x in both.change(r.WITHOUT, np.ones(8, bool), ("new", "old"))[:2]] == [new.tolist(), old.tolist()]
    assert len(set(both.users)) == 4 and items[0] < .5 < items[1]  # c as often as before, d too, e new
    old, new, (share, *_), _ = both.change(r.WITHOUT, both.orders == 1)
    assert len(old) == 6 and share == 0 and got.change(r.WITHOUT, got.orders == 2) is None


def test_the_right_items_of_a_shop_by_customer_and_by_item(tmp_path, monkeypatch):
    """The mean over the seeds, items bought before and new ones alike."""
    monkeypatch.setattr(r.again, "written", lambda *a: (tmp_path, 9, ["u", "v"], None, {"u": {"a", "b"}, "v": {"b"}}, None))
    monkeypatch.setattr(r.again, "case", lambda *a: ba.Case([("u", "a", 1), ("u", "a", 2), ("v", "b", 1), ("v", "b", 9)], [], True, {}))
    lists = {"old": [["a", "x"], ["x"]], "new": [["a", "b"], ["b"]]}
    for seed in r.again.SEEDS:
        some = {tag: [[[i, 1., False] for i in (items if seed < 3 or tag == "old" else ["x"])] for items in by] for tag, by in lists.items()}
        (tmp_path / f"{seed}.json").write_text(json.dumps({f"{tag}, {how}": v for tag, v in some.items() for how in r.again.ASKED} | {f"{tag}, ranker": ["conditional_logit", seed] for tag in some}))
    got = r.of_shop(tmp_path, "X5", ("old", "new"))
    old, new, (share, *_), _ = got.change(r.AUTO, np.ones(2, bool))
    assert got.orders.tolist() == [2, 1] and old.tolist() == [1, 0] and np.allclose(new, [4 / 3, 2 / 3]) and np.isclose(share, 1) and got.rankers["old"][2] == ["conditional_logit", 3]


def test_what_a_customer_bought_most():
    rows = [("u", "once", 5), ("u", "late", 1), ("u", "late", 4), ("u", "early", 1), ("u", "early", 3), ("u", "after", 9), ("v", "b", 2), ("v", "a", 2)]
    filled = lambda items, sellers, without: (items, sellers, without)
    assert rankers_posthoc.bought_most(rows, 9, ["x"], filled) == {"u": (["late", "early", "once"], ["x"], ()), "v": (["a", "b"], ["x"], ())}
