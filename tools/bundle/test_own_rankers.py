"""own_rankers.py: nothing that a ranker learns from or is asked with knows what is asked about, and what it counts is what a plain loop counts.

Each check that something did not happen is run on a broken variant too, in which it does, and has to fail there."""

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_rankers as o
import together

import numpy as np
import pytest

DAY, YEAR = fresh.DAY, together.YEAR
T = 400 * DAY


def orders(seed=5, after=6):
    """Orders of 90 customers who buy some items again and again, to 28 days after T; "long" has 700 lines before it. after draws what is bought from T on."""
    rng, later, rows = np.random.default_rng(seed), np.random.default_rng(after), set()
    for c in range(90):
        mine = rng.choice(150, 8, replace=False)
        for draw, first, last, n in ((rng, 0, T, int(rng.integers(3, 14))), (later, T, T + ba.SPAN, 1)):
            for t in draw.integers(first, last, n):
                rows |= {(f"c{c:02d}", f"i{i:03d}", int(t)) for i in {*draw.choice(mine, 3), *(150 * draw.random(3) ** 2).astype(int)}}
    rows |= {("long", f"i{150 + n // 2:03d}", T - (701 - n) * DAY // 4) for n in range(700)} | {("long", "i150", T + DAY), ("long", "i499", T + DAY), ("old", "i001", T - 390 * DAY), ("old", "i002", T + DAY)}
    return sorted(rows, key=lambda r: (r[2], r[0], r[1]))


def case_of(rows):
    return ba.Case(rows, [T], True, build.BASELINE_ALS | {"factors": 8})


class World:
    def __init__(self, rows):
        self.rows, self.c = rows, case_of(rows)
        self.known = [r for r in rows if r[2] < T]
        self.names = [None, *sorted({i for _, i, _ in self.known})]
        self.ix = {i: k for k, i in enumerate(self.names) if k}
        self.state = fresh.State(self.known, self.ix, YEAR)
        self.cut = ba.split.cuts([t for *_, t in self.known])[1]
        self.train, self.labels = self.known[: self.cut], self.known[self.cut :]

    def lessons(self):
        return o.lessons_of(self.known, self.ix, self.c, self.state)[0]

    def requests(self):
        return o.requests_of(self.rows, self.known, T, self.ix, self.c, self.state)


@pytest.fixture(scope="module")
def world():
    return World(orders())


def split(kept, what, by):
    return np.split(np.concatenate(kept.of[what]), np.cumsum(kept.of[by])[:-1])


def check(w, kept, before, bought):
    """Every number of an own item that hangs on purchases, against a loop over the lines before, those that may be known, and strictly before the request; and what is right against the lines bought."""
    share = np.zeros((len(w.names), 2), int)
    for k, i in enumerate(w.names):
        for u in {u for u, j, _ in before if j == i}:
            share[k] += 1, len({t for v, j, t in before if (v, j) == (u, i)}) > 1
    assert (kept.table[:, :2] == share).all(), "the share of who buys again"
    at = {name: k for k, name in enumerate(o.NAMES)}
    for u, ts, own, x, right, hist in zip(kept.of["user"], kept.of["ts"], *(split(kept, k, n) for k, n in (("own", "n_own"), ("own_x", "n_own"), ("own_right", "n_own"), ("hist", "n_hist")))):
        mine = [(t, fresh.event_id(u, i, t), i) for v, i, t in before if v == u and ts - YEAR <= t < ts]
        mine = [i for *_, i in sorted(mine)][-500:]  # recommend.MaxRecent
        assert [w.names[i] for i in hist] == mine, "the history"
        assert [w.names[i] for i in own] == sorted(set(mine)), "the own items"
        wanted = {i for v, i, _ in bought if v == u}
        assert right.tolist() == [w.names[i] in wanted for i in own], "what is right"
        for i, row in zip(own, x):
            sold = [t for _, j, t in w.rows if j == w.names[i] and t < ts]
            assert np.isclose(row[o.TIMES], np.log1p(mine.count(w.names[i]))), "the times bought"
            assert np.isclose(row[at["window_count"]], np.log1p(sum(t >= ts - 14 * DAY for t in sold))), "the sales of the window"
            assert np.isclose(row[at["recent_count"]], np.log1p(sum(t >= ts - 3 * DAY for t in sold))), "the sales of three days"


def test_no_number_knows_what_is_asked_about(world):
    lessons, requests = world.lessons(), world.requests()
    assert len(lessons.of["user"]) > 20 and np.concatenate(lessons.of["own_right"]).sum() > 20 and np.concatenate(requests.of["own_right"]).sum() > 50
    check(world, lessons, world.train, world.labels)
    check(world, requests, world.known, [r for r in world.rows if r[2] >= T])


@pytest.mark.parametrize("broken, what", [("again_share", "the share of who buys again"), ("history", "the history"), ("state", "the sales of the window|the sales of three days"), ("times", "the times bought")])
def test_the_check_finds_a_number_that_knows_it(world, monkeypatch, broken, what):
    """The labels counted in the share, a history that reaches into them, sales of the hours after the request, and the times bought with the purchase that is asked about."""
    if broken == "again_share":
        real = again.bought_again
        monkeypatch.setattr(again, "bought_again", lambda rows, ix: real(world.known, ix))
    if broken == "history":
        real_ = together.timed
        monkeypatch.setattr(together, "timed", lambda rows, ix: lambda u, ts: real_(world.known, ix)(u, ts + 1))
    if broken == "state":
        streamed = build.streamed
        monkeypatch.setattr(build, "streamed", lambda state, ts, *a: streamed(state, ts + DAY, *a))
    if broken == "times":
        own_input = build.own_input

        def one_more(vecs, src, hist, uv):
            ids, x = own_input(vecs, src, hist, uv)
            x[:, -1] = np.log1p(np.expm1(x[:, -1]) + 1)
            return ids, x
        monkeypatch.setattr(build, "own_input", one_more)
    with pytest.raises(AssertionError, match=what):
        check(world, world.lessons(), world.train, world.labels)


def replayed(rows, path, monkeypatch, reach=0):
    monkeypatch.setattr(o, "case", lambda *a: case_of(rows))
    if reach:  # a bundle that is built of the first days of the period too
        monkeypatch.setattr(o, "case", lambda *a: case_of(rows)._replace(starts=[T + reach]))
    o.read(("uci", 0, 1, None, path))
    return dict(np.load(path / "read/uci/1-0.npz"))


@pytest.mark.parametrize("reach", [0, 5 * DAY])
def test_what_teaches_ends_before_what_is_counted(tmp_path, monkeypatch, reach):
    """Other purchases from T on change nothing that teaches and no number of a request, but what is right; a bundle that reaches five days into the period changes, so the check would show it."""
    one, other = (replayed(orders(after=n), tmp_path / str(n), monkeypatch, reach) for n in (6, 7))
    teach = [k for k in one if k.startswith("l_") or k in ("graph", "own_npy", "teach", "table")]
    same = all(one[k].shape == other[k].shape and np.array_equal(one[k], other[k], equal_nan=one[k].dtype.kind == "f") for k in teach)
    assert same == (reach == 0) and len(teach) > 15
    if not reach:
        assert (one["user"] == other["user"]).all() and (one["own_right"] != other["own_right"]).any()
        assert all((one[k] == other[k]).all() for k in ("own", "own_x", "new", "new_x", "score", "hist", "times"))


def test_items_that_the_history_has_dropped(world):
    """The first 200 of 700 lines, 100 items, and a purchase of 390 days ago are in no own list, are said to be gone, and may be candidates."""
    r = world.requests()
    at = r.of["user"].index("long")
    own, new, had = split(r, "own", "n_own")[at], split(r, "new", "n_new")[at], split(r, "new_had", "n_new")[at]
    names = {world.names[i] for i in own}
    assert len(names) == 250 and not names & {f"i{n}" for n in range(150, 250)} and r.of["n_hist"][at] == build.HISTORY
    assert (r.of["wanted"][at], r.of["again"][at], r.of["gone"][at]) == (2, 2, 1)  # i150 was dropped and i499 not
    assert not set(own) & set(new) and {world.names[i] for i in new[had]} <= {f"i{n}" for n in range(150, 250)}
    check(world, r, world.known, [r for r in world.rows if r[2] >= T])
    old = r.of["user"].index("old")
    assert (r.of["n_own"][old], r.of["n_hist"][old]) == (0, 0) and set(split(r, "new", "n_new")[old]) == set(world.state.best_sellers(T, 14 * DAY, 10))


def test_the_check_finds_items_that_the_history_should_have_dropped(world, monkeypatch):
    monkeypatch.setattr(build, "HISTORY", 1000)
    with pytest.raises(AssertionError, match="the history"):
        check(world, world.requests(), world.known, [r for r in world.rows if r[2] >= T])


@pytest.fixture(scope="module")
def asked(world, tmp_path_factory):
    path = tmp_path_factory.mktemp("read") / "1-0.npz"
    lessons, requests = world.lessons(), world.requests()
    rng = np.random.default_rng(1)
    more = {p + "score": rng.normal(size=sum(k.of["n_new"])).round(1) for p, k in (("l_", lessons), ("", requests))}  # some alike
    together.save(path, l_table=lessons.table, table=requests.table, **more, **lessons.arrays("l_"), **requests.arrays(""))
    return path


def test_the_numbers_beside_today_s(asked):
    """What came after an item's last purchase, the share of repeats, the days and the customer's rhythm, by hand from the lines of each history."""
    for r in (o.Asked(asked, True), o.Asked(asked)):
        own, new = o.matrices(r)
        at, col = 0, {c: k for k, c in enumerate(o.COLUMNS)}
        share = o.again_share(r.d["table"])
        ends = np.cumsum(r.d["n_hist"])
        for q in range(r.size):
            h, t = (r.d[k][ends[q] - r.d["n_hist"][q] : ends[q]].tolist() for k in ("hist", "times"))
            moments = sorted(set(t))
            for i in sorted(set(h)):
                when, last = [b for a, b in zip(h, t) if a == i], max(k for k, a in enumerate(h) if a == i)
                days = (r.d["ts"][q] - max(when)) / DAY
                want = {"since": np.log1p(len(h) - 1 - last), "repeats": 1 - len(set(h)) / len(h), "again_share": share[i], "days": np.log1p(days), "orders_since": np.log1p(len(moments) - 1 - moments.index(max(when))),
                        "rhythm": np.log((1 + days) / (1 + (max(when) - min(when)) / DAY / (len(when) - 1))) if len(when) > 1 else 0}
                assert r.d["own"][at] == i and np.allclose([own[at, col[k]] for k in want], list(want.values()), atol=1e-4)
                at += 1
        assert at == len(own) and len(new) == len(r.new_of)
        assert not new[:, o.TIMES].any() and (own[:, o.TIMES] > 0).all() and np.allclose(new[:, col["again_share"]], share[r.d["new"]], atol=1e-6)
        few = np.bincount(r.of[own[:, o.TIMES] > np.log1p(1.5)], minlength=r.size)
        assert few.any()  # some items were bought more than once


def test_the_ten_best_are_those_of_a_plain_sort(asked):
    r = o.Asked(asked)
    own = np.random.default_rng(2).normal(size=len(r.of)).round(1)
    got = r.right(own, r.d["score"])
    for q in range(r.size):
        rows = [(-s, i, True, y) for s, i, y in zip(own[r.of == q], r.d["own"][r.of == q], r.y[r.of == q])] + [(-s, i, False, y) for s, i, y in zip(r.d["score"][r.new_of == q], r.d["new"][r.new_of == q], r.new_y[r.new_of == q])]
        top = sorted(rows)[:10]
        assert got[q].tolist() == [sum(y for *_, mine, y in top if mine), sum(y for *_, mine, y in top if not mine), sum(mine for *_, mine, _ in top)]


def test_today_s_row_of_weights_is_the_builder_s(tmp_path, monkeypatch):
    """The weights that the study fits on today's numbers and brings to the ranker's scale give the lists of own.npy."""
    replayed(orders(), tmp_path, monkeypatch)
    t, r = (cls(tmp_path / "read/uci/1-0.npz") for cls in (o.Taught, o.Asked))
    own, new = o.matrices(r)
    x, y, alone, _ = o.scored(o.System(o.own_weights, o.NOW), t, r, own, new, None)
    mine, theirs = r.today_auto()
    assert np.allclose(x, mine, atol=1e-3) and (y == theirs).all() and (alone == theirs).all() and (r.right(x, y) == r.right(mine, theirs)).all()


@pytest.mark.parametrize("each", [False, True])
def test_one_ranker_learns_from_both_kinds(asked, monkeypatch, each):
    """With many requests trees, whose graph takes both kinds; a list without own items has the same scores for the new ones."""
    monkeypatch.setattr(build, "LEAST", 20)
    monkeypatch.setitem(build.TREES, "min_data_in_leaf", 20)
    seen = []
    real = o.lightgbm.Dataset
    monkeypatch.setattr(o.lightgbm, "Dataset", lambda x, y, **more: seen.append((x, y, more["group"])) or real(x, y, **more))
    t, r = o.Taught(asked), o.Asked(asked)
    score, graph = o.one_ranker(t, o.NOW, each)
    x, y, group = seen[0]
    lists = np.unique(np.concatenate([t.r.of[t.r.y], t.r.new_of[t.r.new_y]]))
    assert len(group) == len(lists) and group.sum() == len(x) and y.sum() == t.r.y.sum() + t.r.new_y.sum()
    for q, rows, labels in zip(lists, np.split(x, np.cumsum(group)[:-1]), np.split(y, np.cumsum(group)[:-1])):
        mine = rows[:, o.TIMES] > 0
        own, new = (~t.r.y[t.r.of == q]).sum(), (~t.r.new_y[t.r.new_of == q]).sum()
        others = (~labels.astype(bool) & mine).sum(), (~labels.astype(bool) & ~mine).sum()
        assert others == (min(100, own), min(100, new)) if each else sum(others) == min(100, own + new)
    own, new = o.matrices(r)
    assert graph and np.array_equal(score(np.concatenate([own, new]))[len(own) :], score(new)) and len(np.unique(score(own))) > 5


def test_few_requests_teach_a_row_of_weights(asked):
    t = o.Taught(asked)
    start = np.zeros(len(o.COLUMNS))
    start[o.TIMES] = 3.
    score, graph = o.one_ranker(t, o.NOW, general=start)
    assert graph is None and score(np.eye(len(o.COLUMNS))[[o.TIMES]])[0] > 0 and o.own_trees(t, o.NOW)[1] is None


def test_each_one_ranker_starts_from_the_general_weights_of_its_own_numbers(asked, monkeypatch):
    t, r = o.Taught(asked), o.Asked(asked)
    own, new = o.matrices(r)
    r.d["graph"] = np.zeros(0, np.uint8)
    seen = []
    monkeypatch.setattr(build, "fit_linear", lambda x, y, sizes, start: seen.append(start) or start)
    rows = np.arange(3)[:, None] * 100. + np.arange(len(o.COLUMNS))
    for k, columns in enumerate(o.GENERAL):
        o.scored(o.System(o.one_ranker, columns), t, r, own, new, rows)
        assert seen[-1].tolist() == rows[k, list(columns)].tolist()


def test_every_setting_scores_every_item(asked, monkeypatch):
    monkeypatch.setattr(build, "LEAST", 20)
    t, r = o.Taught(asked), o.Asked(asked)
    own, new = o.matrices(r)
    r.d |= {"own_npy": np.zeros(len(o.NOW) + 1), "graph": np.zeros(0, np.uint8)}
    for name, system in (o.SETTINGS | o.SYSTEMS).items():
        x, y, alone, _ = o.scored(system, t, r, own, new, None)
        assert np.isfinite(x).all() and np.isfinite(y).all() and (len(x), len(y), len(alone)) == (len(own), len(new), len(new)), name


def test_the_changes_are_those_of_each_pair_alone():
    rng = np.random.default_rng(3)
    users, columns = np.array([f"u{k % 40}" for k in range(120)]), {s: rng.poisson(2, 120).astype(float) for s in ("today", "a", "b")}
    got = o.changes_of((columns, users))
    for s in ("a", "b"):
        assert np.allclose(got[s], ba.change_of(columns["today"], columns[s], users))


def ends(change, low, high):
    return {(n, part): (change, low, high) for n in o.SETS for part in ("all", *o.PLACES)}


FAST = dict.fromkeys(o.MILLISECONDS, 0.)


@pytest.mark.parametrize("system, change, fails", [
    ("trees for own items", {}, []), ("one ranker", {}, []),
    ("trees for own items", {("half", "X5", "all"): (.03, -.001, .05)}, ["X5, all customers: the interval of the gain"]), ("trees for own items", {("half", "uci", "all"): (.019, .001, .05)}, ["uci, all customers: the gain is 2%"]),
    ("one ranker", {("half", "uci", "all"): (.019, .001, .05)}, []), ("one ranker", {("half", "electronics", "one order"): (-.02, -.03, -.001)}, ["electronics, customers with one order: the interval does not lie wholly below 0, on the half"]),
    ("one ranker", {("both", "cosmetics", "several orders"): (-.02, -.03, -.001)}, ["cosmetics, customers with several orders: the interval does not lie wholly below 0, on both"]),
    ("one ranker", {("alone", "uci", "all"): (-.01, -.02, -.001)}, ["uci, without `own`"]), ("one ranker", {("alone", "uci", "all"): (-.03, -.07, .001)}, ["without `own`, the mean change"]),
    ("trees for own items", {("alone", "uci", "all"): (-.03, -.07, -.001)}, []), ("one ranker", {"own auto, the median": 1.1}, ["a request takes at most 1.0 ms more, own auto, the median"])])
def test_the_rule(system, change, fails):
    d = {"half": ends(.03, .01, .05), "both": ends(.03, .01, .05), "alone": ends(.0, -.01, .01)}
    took = FAST | {k: v for k, v in change.items() if isinstance(k, str)}
    for k, v in change.items():
        if not isinstance(k, str):
            d[k[0]][k[1:]] = v
    failed = [what for what, ok in o.rule(system, d["half"], d["both"], d["alone"], took) if not ok]
    assert len(failed) == len(fails) and all(any(what.startswith(f) for what in failed) for f in fails)


def test_the_choice():
    sets = list(o.SETS)
    gains = {s: dict.fromkeys(sets, v) for s, v in (("today", 0.), ("one ranker", .031), ("weights, three more numbers", .034), ("trees for own items", .035))}
    alone = {s: dict.fromkeys(sets, 0.) for s in gains}
    assert o.chosen_of(gains, alone) == "one ranker"  # alike, and the least code
    assert o.chosen_of(gains, alone | {"one ranker": dict.fromkeys(sets, -.006)}) == "weights, three more numbers"  # it loses in lists without own
    assert o.chosen_of(gains | {"trees for own items": dict.fromkeys(sets, .04)}, alone) == "trees for own items"
    assert o.chosen_of(gains | {"trees for own items": dict.fromkeys(sets, .04)}, alone, ["trees for own items"]) == "one ranker"


def test_the_halves_share_no_period_and_no_customer():
    assert [o.half_of("uci", at) for at in range(3)] == [0, 1, 0] and [{o.half_of(n, at) for at in (0, 1)} for n in o.X5] == [{0}, {1}, {1}]
    assert not {0, 1} & set(o.RESTS) and max(o.RESTS) < 5
