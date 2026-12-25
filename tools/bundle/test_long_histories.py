"""long_histories.py: a request reads exactly the lines that a limit leaves it, nothing that it learns from or is asked with knows what is asked about, and what it counts is what a plain loop counts.

Each check that something did not happen is run on a broken variant too, in which it does, and has to fail there."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import long_histories as l

import numpy as np
import pytest

DAY, YEAR = fresh.DAY, l.YEAR
T = 400 * DAY
LIMITS = {"500": 500, "1,000": 1000, "none": np.inf}


def orders():
    """Orders of 90 customers who buy some items again and again, to 28 days after T, and of "long", with 1,400 lines before it in orders of 40 lines of one moment each, so that every limit parts an order."""
    rng, rows = np.random.default_rng(5), set()
    for c in range(90):
        mine = rng.choice(150, 8, replace=False)
        for first, last, n in ((0, T, int(rng.integers(3, 14))), (T, T + ba.SPAN, 1)):
            for t in rng.integers(first, last, n):
                rows |= {(f"c{c:02d}", f"i{i:03d}", int(t)) for i in {*rng.choice(mine, 3), *(150 * rng.random(3) ** 2).astype(int)}}
    rows |= {("long", f"i{150 + (n * 3) % 700:03d}", T - (36 - n // 40) * 9 * DAY - 1) for n in range(1390)}
    rows |= {("long", f"i{150 + n:03d}", T + DAY) for n in (0, 7, 350, 699)} | {("old", "i001", T - 390 * DAY), ("old", "i002", T + DAY)}
    return sorted(rows, key=lambda r: (r[2], r[0], r[1]))


class World:
    def __init__(self):
        self.rows = orders()
        self.c = ba.Case(self.rows, [T], True, build.BASELINE_ALS | {"factors": 8})
        self.known = [r for r in self.rows if r[2] < T]
        self.names = [None, *sorted({i for _, i, _ in self.known})]
        self.ix = {i: k for k, i in enumerate(self.names) if k}
        self.state = fresh.State(self.known, self.ix, YEAR)
        cut = ba.split.cuts([t for *_, t in self.known])[1]
        self.train, self.labels = self.known[:cut], self.known[cut:]

    def requests(self):
        return l.Requests(self.rows, self.known, T, self.ix, self.c, self.state, LIMITS)

    def lines(self, before, user, ts, limit):
        """The customer's latest lines of the year before ts, by a loop, as (item, time)."""
        mine = sorted((t, fresh.event_id(u, i, t), i) for u, i, t in before if u == user and ts - YEAR <= t < ts)
        return [i for *_, i in (mine if limit == np.inf else mine[-limit:])]


@pytest.fixture(scope="module")
def world():
    return World()


def check(w, r):
    """The own items, the numbers of them that hang on the length of the history, the order of `own` as a number and the items that a list leaves out, against the customer's lines."""
    length, sold = l.FEATURES.index("log_history_len"), l.FEATURES.index("window_count")
    for name in (*LIMITS, l.OVER_ALL):
        for q, u in enumerate(r.users):
            ask, year = r.asked[r.at[name][q]], w.lines(w.known, u, T, np.inf)
            read = w.lines(w.known, u, T, LIMITS.get(name, 500))
            own = year if name == l.OVER_ALL else read
            assert [w.names[i] for i in ask.own] == sorted(set(own)), "the own items"
            assert r.about["lines"][q] == len(year)
            assert np.allclose(ask.own_x[:, -1], [np.log1p(own.count(w.names[i])) for i in ask.own]), "the times bought"
            if read:
                assert np.allclose(ask.own_x[:, length], np.log1p(len(read))) and np.allclose(ask.x[:, length], np.log1p(len(read))), "the length"
                assert np.allclose(ask.own_x[:, sold], [np.log1p(sum(j == w.names[i] and T - 14 * DAY <= t < T for _, j, t in w.rows)) for i in ask.own]), "the sales of the window"
            assert not set(ask.new) & set(ask.own), "an item in both kinds"
            last = {i: k for k, i in enumerate(own)}
            assert [w.names[i] for i in ask.most] == sorted(set(own), key=lambda i: (-own.count(i), -last[i])), "the order of `own` as a number"
            assert {w.names[i] for i in ask.right} == {i for v, i, t in w.rows if v == u and t >= T and i in w.ix}, "what is right"


def test_a_request_reads_what_the_limit_leaves(world):
    r = world.requests()
    at = r.users.index("long")
    sizes = [len(r.asked[r.at[n][at]].own) for n in (*LIMITS, l.OVER_ALL)]
    assert r.about["lines"][at] == 1390 and sizes[0] < sizes[1] <= sizes[2] == sizes[3] and len({r.at[n][at] for n in r.at}) == 4
    others = [q for q, n in enumerate(r.about["lines"]) if n <= 500]
    assert len(others) > 50 and all(len({r.at[n][q] for n in r.at}) == 1 for q in others)  # one request under every limit
    assert r.about["gone 500"][at] > r.about["gone none"][at] == 0
    check(world, r)


@pytest.mark.parametrize("broken, what", [("order", "the own items|the times bought"), ("asked about", "the own items|the times bought"), ("state", "the sales of the window"), ("limit", "the own items|the times bought|the length")])
def test_the_check_finds_a_history_that_is_not_the_gateway_s(world, monkeypatch, broken, what):
    """Lines of one moment by item in place of event ID, a history that reaches into the period, sales of the day after the request, and one line too many."""
    if broken == "order":
        monkeypatch.setattr(fresh, "event_id", lambda u, i, t, real=fresh.event_id: int(i[1:]) if u == "long" else real(u, i, t))
        got = world.requests()
        monkeypatch.undo()
    if broken == "asked about":
        real = build.retained
        monkeypatch.setattr(build, "retained", lambda rows, ix, *a: lambda u, ts: real([r for r in world.rows if r[1] in ix], ix, *a)(u, ts + 2 * DAY))
        got = world.requests()
    if broken == "state":
        streamed = build.streamed
        monkeypatch.setattr(build, "streamed", lambda state, ts, *a: streamed(state, ts - DAY * 5, *a))
        got = world.requests()
    if broken == "limit":
        monkeypatch.setattr(l, "cut", lambda whole, limit: whole if limit == np.inf else whole[-limit - 1 :])
        got = world.requests()
    with pytest.raises(AssertionError, match=what):
        check(world, got)


def taught(world, monkeypatch):
    """The lessons that the bundle of each limit is made of, by name."""
    seen, real = {}, build.own_weights
    names = iter((*LIMITS, l.OVER_ALL))
    monkeypatch.setattr(build, "own_weights", lambda lessons, scores: seen.setdefault(next(names), lessons) and real(lessons, scores))
    return l.bundles(world.known, world.ix, world.c, world.state, LIMITS), seen


def test_the_lessons_are_the_builder_s(world, monkeypatch):
    """With each limit what teaches is what build.main asks for with that HISTORY, to the last bit, and the own items of OVER_ALL are all of the year."""
    made, seen = taught(world, monkeypatch)
    monkeypatch.undo()
    vecs, _, user_vector, *_ = build.als_model(world.train, world.ix, world.c.als, "onnx")
    seqs = dict.fromkeys(u for u, *_ in world.train)
    first = {}
    for u, _, t in world.labels:
        first[u] = min(t, first.get(u, t))
    for name, limit in LIMITS.items():
        history = build.retained(world.train, world.ix, YEAR, limit)
        (_, want), = build.queries_by_model([(vecs, user_vector)], lambda ts: build.streamed(world.state, ts, l.sh.W, True), seqs, world.labels, world.ix, history, build.MOST)
        assert "long" in want and len(want) == len(seen[name]) and made[name].about["longer"] == 1
        for a, b in zip(want.values(), seen[name]):
            assert all(np.array_equal(x, y) for x, y in zip((*a[:4], *a[5:]), (*b[:4], *b[5:]))) and a[4] == b[4]
    assert made["500"].graph == made[l.OVER_ALL].graph
    at = list(want).index("long")
    whole = world.lines(world.train, "long", first["long"], np.inf)
    assert len(seen[l.OVER_ALL][at][-1]) == len(set(whole)) > len(seen["500"][at][-1]) and all(np.array_equal(a[0], b[0]) for a, b in zip(seen[l.OVER_ALL], seen["500"]))
    assert np.isclose(np.expm1(seen[l.OVER_ALL][at][-2][:, -1]).sum(), len(whole))


def test_the_ten_are_those_of_a_plain_sort(world):
    r = world.requests()
    rng = np.random.default_rng(2)
    w = rng.normal(size=len(l.FEATURES))
    bundle = l.Bundle(build.linear_ranker(w, 0).SerializeToString(), np.append(w, (.2, -.2)).astype(np.float32), {})
    s = l.Scored(bundle, r.asked)
    s.ready(range(len(r.asked)))
    mixed = 0
    for p, q in enumerate(r.asked):
        if q.x is None:
            continue
        new, own = s.session.run(["score"], {"features": q.x})[0], build.own_scores(bundle.own, q.own_x)
        both = sorted([(-a, 0, i) for a, i in zip(new, q.new)] + [(-a, 1, i) for a, i in zip(own, q.own)])[:10]
        auto, five, alone, _ = s.lists(p)
        assert [i for _, mine, i in both if mine] == auto[0].tolist() and [i for _, mine, i in both if not mine] == auto[1].tolist()
        assert five[0].tolist() == q.most[:5].tolist() and [*five[1]] == [*alone[1]][: 10 - len(five[0])]
        mixed += 0 < len(auto[0]) < 10
    assert mixed > 10


def test_read_counts_what_the_lists_hold(world, tmp_path, monkeypatch):
    """The columns that read keeps, against the lists that the gateway is held to and the customers' purchases."""
    monkeypatch.setattr(l, "case", lambda *a: world.c)
    monkeypatch.setattr(l, "GATEWAY", {("uci", 0): ("500", "none")})
    l.read(("uci", 0, 1, tmp_path))
    d, kept = np.load(tmp_path / "read/uci/1-0.npz"), l.json.loads((tmp_path / "lists/uci/1-0.json").read_text())
    assert set(kept["lists"]) == {"500|500", "none|none", "500|none", "none|500"} and d["user"].tolist() == kept["users"]
    for pair, lists in kept["lists"].items():
        for u, row, some in zip(kept["users"], d[f"right {pair}"].tolist(), lists):
            bought = {i for v, i, t in world.rows if v == u and t >= T}
            year = {i for v, i, t in world.known if v == u and t >= T - YEAR}
            (own, new), (first, others), (_, alone) = ([[kept["items"][i] for i in x] for x in both] for both in some[:3])
            right = [sum(i in bought for i in x) for x in (own, new, first + others, alone)]
            assert row == [right[0], right[1], len(own), sum(i in year for i in new), right[2], right[3], sum(i in year for i in alone), sum(i in year & bought for i in alone)]
    long = kept["users"].index("long")
    assert d["right 500|500"][long, 6] > d["right none|none"][long, 6] == 0  # an item that 500 lines have dropped is shown as if it were new
    assert (d[f"right {l.OVER_ALL}|{l.OVER_ALL}"][:, l.ALONE] == d["right 500|500"][:, l.ALONE]).all()


def test_no_customer_is_in_both_halves():
    users = [f"{n}" for n in range(12000, 13000)]
    halves = {h: {u for u in users for at in range(16) if l.half_of("uci", at, u) == h} for h in (0, 1)}
    assert halves[0] and halves[1] and not halves[0] & halves[1]
    assert {at % 2 for at in range(16) for u in users if l.half_of("uci", at, u) == 0} == {0}
    assert [l.half_of(n, 0, "x") for n in l.X5] == [0, 1, 1] and not {0, 1} & set(l.RESTS) and max(l.RESTS) < 5


def test_the_changes_are_those_of_each_pair_alone():
    rng = np.random.default_rng(3)
    users, right = np.array([f"u{k % 40}" for k in range(120)]), {pair: rng.poisson(2, (120, len(l.COLUMNS))) / 3 for pair in ("500|500", "none|none", "500|none")}
    d, some = l.Found(users, None, None, right, None), rng.random(120) < .4
    jobs = {(pair, what): (pair, columns, among) for pair in ("none|none", "500|none") for what, columns, among in (("auto", l.AUTO, None), ("alone", l.ALONE_RIGHT, None), ("some", l.AUTO, some))}
    got = l.changes(d, jobs)
    assert got.keys() == jobs.keys()
    for key, (pair, columns, among) in jobs.items():
        k = slice(None) if among is None else among
        assert np.allclose(got[key], ba.change_of(right["500|500"][k][:, columns].sum(1), right[pair][k][:, columns].sum(1), users[k]))


def test_the_choice():
    gains = dict.fromkeys(l.SYSTEMS, 0.)
    assert l.chosen_of(gains, {}) == l.TODAY
    better = gains | {"1,000": .012, "2,000": .018, "none": .02, l.OVER_ALL: .021}
    assert l.chosen_of(better, {}) == "2,000"
    assert l.chosen_of(better, {"2,000": [(-.01, -.02, -.001)]}) == "none"
    assert l.chosen_of(better | {l.OVER_ALL: .03}, {}) == l.OVER_ALL
    assert l.chosen_of(gains | {"1,000": .004}, {}) == l.TODAY


@pytest.mark.parametrize("changed, fails", [({}, 0), ({("uci", "auto"): (.03, -.001, .06)}, 1), ({("uci", "auto"): (.019, .001, .03)}, 1), ({("X5-4", "auto"): (-.002, -.004, -.001)}, 1), ({("uci", "alone"): (-.01, -.02, -.001)}, 1), ({("X5-3", "alone"): (-.01, -.02, .001)}, 0)])
def test_the_rule(changed, fails):
    judged = {(n, what): (.0, -.01, .01) for n in l.JUDGED for what in ("auto", "alone")} | {("uci", "auto"): (.03, .01, .05)} | changed
    held = l.rule(judged)
    assert len(held) == 2 + 4 + 5 and sum(not ok for _, ok in held) == fails
