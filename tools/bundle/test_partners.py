"""partners.py: its replay reads and ranks as build.py does, its tables are implicit's, and nothing at or after a request, or of the days judged, reaches either."""

import itertools
import math
from collections import Counter, defaultdict

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import own_lists
import partners as p
import split
import together
from test_bundle_age import shop

import numpy as np
import pytest

DAY, T = fresh.DAY, 372 * fresh.DAY
ALS = build.BASELINE_ALS


@pytest.fixture(scope="module")
def rows():
    some = shop(np.random.default_rng(6), users=300, items=150)
    some += [(u, f"i{int(i[1:]) // 2:03d}", ts) for u, i, ts in some[::3]]  # orders of two lines
    # Of one customer the only order is older than the retention at the first label, and of one at the period's start.
    some += [("old", "i001", 0), ("old", "i002", 370 * DAY), ("older", "i001", DAY), ("older", "i003", T + DAY)]
    return sorted(set(some), key=lambda r: (r[2], r[0], r[1]))


@pytest.fixture
def world(rows, tmp_path, monkeypatch):
    """A period of the rows as a shop's, and what lists makes of it."""
    monkeypatch.setattr(p, "case", lambda *_: p.Case(rows, [T - p.SPAN, T], True))
    monkeypatch.setattr(build, "SEED", 1)
    return p.Bundle("some", 1, 1, None, tmp_path)


HOWS = {"all": p.How("customer", 1.2, .1), "few": p.How("customer", 0, 0, True, 5)}


def sides(b):
    older, every = b.vectors()
    state = fresh.State(b.known, b.ix, p.YEAR)
    return tuple(p.Side(v, ALS["regularization"], state, p.tables_of(r, b.ix, HOWS)) for v, r in ((older, b.train), (every, b.known)))


def test_a_request_reads_what_build_reads(world):
    side, state = sides(world)[1], fresh.State(world.known, world.ix, p.YEAR)
    history = build.retained(world.known, world.ix, p.YEAR)
    vecs, _, user_vector, *_ = build.als_model(world.known, world.ix, ALS, "onnx")
    assert (vecs == world.vectors()[1]).all()
    users = sorted({u for u, *_ in world.known})
    timed, some = together.timed(world.known, world.ix), []
    for u in users:
        some.append((timed(u, T)[0], T, timed(u, T)[1]))
        assert some[-1][0].tolist() == history(u, T)
    assert min(len(h) for h, *_ in some) == 0  # one whose orders are older than the retention
    for (h, *_), (ids, bits, x, own, own_x) in zip(some, side.ask(some, batch=7), strict=True):
        h = h.tolist()
        uv, src = user_vector(h) if h else None, build.streamed(state, T, 14 * DAY, True)
        want, _, features = build.ranker_input(vecs.astype(np.float64), src, h, uv if np.any(uv) else None)
        rows = p.Way().rows(bits)
        assert ids[rows].tolist() == want.tolist()
        np.testing.assert_allclose(x[rows][:, : len(p.FEATURES)], features, atol=1e-6)
        if h:
            mine, theirs = build.own_input(vecs.astype(np.float64), src, h, uv if np.any(uv) else None)
            assert own.tolist() == mine.tolist()
            np.testing.assert_allclose(own_x[:, : len(p.FEATURES)], theirs[:, :-1], atol=1e-6)


def test_the_ranker_is_the_one_that_build_teaches(world, monkeypatch):
    b = world
    side, state = sides(b)[0], fresh.State(b.known, b.ix, p.YEAR)
    vecs, _, user_vector, *_ = build.als_model(b.train, b.ix, ALS, "onnx")
    begin, wanted, theirs = {}, {}, {}
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted.setdefault(u, set()).add(b.ix[i])
    for most, trees in ((10**9, 1), (40, 10**9)):  # trees on all, and the linear one on a few
        monkeypatch.setattr(build, "MOST", most)
        monkeypatch.setattr(build, "LEAST", trees)
        theirs.clear()
        queries = build.ranker_queries(vecs, lambda ts: build.streamed(state, ts, 14 * DAY, True), dict.fromkeys(u for u, *_ in b.train), b.labels, b.ix, user_vector, build.retained(b.train, b.ix, p.YEAR), most, theirs)
        lessons = p.lessons_of(side, sorted(wanted.keys() & {u for u, *_ in b.train}), together.timed(b.train, b.ix), {u: {"moment": t} for u, t in begin.items()}, wanted, {p.TODAY: p.Way()})
        graph, stats = build.train_ranker(list(queries.values()), len(p.FEATURES))
        got = p.taught(p.Way(), p.names(HOWS), lessons, True)
        assert got.requests == len(queries) and got.model == stats["model"]
        x = np.concatenate([q[0] for q in queries.values()])
        np.testing.assert_allclose(got.score(x), build.session(graph.SerializeToString()).run(["score"], {"features": x})[0], atol=1e-3)
        some = list(theirs.values())
        np.testing.assert_allclose(got.own, build.own_weights(some, build.unseen_scores(some, len(p.FEATURES), trees == 1)), rtol=.05, atol=.05)


def test_the_weights_apart_do_not_read_a_way_s_column(world, tmp_path, monkeypatch):
    b, begin, wanted = world, {}, {}
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted.setdefault(u, set()).add(b.ix[i])
    way, every = p.Way(more=("sum of all",)), p.names(HOWS)
    lessons = p.lessons_of(sides(b)[0], sorted(wanted.keys() & {u for u, *_ in b.train}), together.timed(b.train, b.ix), {u: {"moment": t} for u, t in begin.items()}, wanted, {"a way": way})
    got = p.taught(way, every, lessons, True)
    column, rng = every.index("sum of all"), np.random.default_rng(1)
    for q in lessons:
        q.own_x[:, column] = rng.random(len(q.own_x))
    other = p.taught(way, every, lessons, True)
    assert (got.apart == other.apart).all() and np.abs(got.own - other.own).max() > .01
    assert len(got.own) == len(p.FEATURES) + 3 and len(got.apart) == len(p.FEATURES) + 2  # the count of purchases and the bias come last
    # Today's recserve has no such column, so that its lists are the same either way, and those of a way differ.
    monkeypatch.setitem(p.WAYS, "test", p.Set(HOWS, {p.TODAY: p.Way(), "a way": way}, auto=True, both=True, apart=True))
    p.lists(("some", 1, 1, "test", None, tmp_path))
    with np.load(tmp_path / "lists/test/some/1-1.npz") as d:
        lists = dict(zip(d["ways"].tolist(), d["shown"].transpose(1, 0, 2)))
    for at in ("", ", at their moment"):
        assert (lists[f"{p.TODAY}, auto{at}"] == lists[f"{p.TODAY}, {p.APART}{at}"]).all()
        assert (lists[f"a way, auto{at}"] != lists[f"a way, {p.APART}{at}"]).any()


def test_a_way_changes_no_name_for_good_and_a_table_s_column_never_lowers_a_score():
    before = list(build.RANKER_FEATURES), set(build.RISING), list(build.GENERAL)
    way = p.Way(p.ALL, ("sum of all",), p.COUNTS)
    columns = [p.names(HOWS)[c] for c in way.columns(p.names(HOWS))]
    assert columns == [f for f in p.FEATURES if f not in p.COUNTS] + ["sum of all"]
    rng = np.random.default_rng(3)
    x = rng.random((4000, len(columns))).astype(np.float32)
    y = rng.random(4000) < .1 + .5 * (1 - x[:, -1])  # bought the more, the lower it is
    with p.ranker_of(columns):
        assert build.RANKER_FEATURES == columns and build.GENERAL[-1] == before[2][before[0].index("cooc_count")]
        graph, _ = build.train_ranker([(x[a : a + 20], y[a : a + 20]) for a in range(0, 4000, 20)], len(columns), True)
    assert (list(build.RANKER_FEATURES), set(build.RISING), list(build.GENERAL)) == before
    grid = np.tile(x[:1], (50, 1))
    grid[:, -1] = np.linspace(0, 1, 50)
    assert (np.diff(build.session(graph.SerializeToString()).run(["score"], {"features": grid})[0]) >= 0).all()


@pytest.mark.parametrize("k, k1, b", [(None, 1.2, .1), (10, 0, 0), (200, 100, .8)])
def test_a_table_is_implicit_s_bm25(world, k, k1, b):
    """Row by row in the bundle's IDs, so a table in another order than the items fails it."""
    import scipy.sparse as sp

    users = {u: n for n, u in enumerate(sorted({u for u, *_ in world.known}))}
    m = sp.csr_matrix((np.ones(len(world.known), np.float32), ([users[u] for u, *_ in world.known], [world.ix[i] - 1 for _, i, _ in world.known])), shape=(len(users), len(world.ix)))
    m.sum_duplicates()
    want = own_lists.bm25(m, k, k1, b).similarity.toarray()
    np.fill_diagonal(want, 0)
    got = p.table(world.known[::-1], world.ix, p.How("customer", k1, b, True, None)).toarray()
    assert not got[0].any() and not got[:, 0].any()
    some = np.arange(1, len(got), 3)
    assert np.array_equal(p.Pairs(world.known[::-1], world.ix, p.How("customer", k1, b, True, None))[some].toarray(), got[some])
    if k is None:
        np.testing.assert_allclose(got[1:, 1:], want, rtol=1e-4, atol=1e-6)
        return
    cut = p.table(world.known, world.ix, p.How("customer", k1, b, True, k - 1)).toarray()
    kept = cut > 0
    np.testing.assert_allclose(cut[kept], got[kept], rtol=1e-6)
    assert (kept.sum(1) <= k - 1).all()
    # implicit's partners of an item have the same weights, though of equals it may keep another.
    itself = [np.isclose(cut[r + 1][kept[r + 1]].sum(), np.sort(got[r + 1])[::-1][: (want[r] > 0).sum()].sum(), rtol=.2) for r in range(len(want))]
    assert np.mean(itself) > .9


@pytest.mark.parametrize("k1, b", [(1.2, .1), (0, 0)])
def test_a_narrow_table_is_what_plain_loops_count(world, k1, b):
    """The definition that D257 gives for the product, in plain Python."""
    ix, bought, sold = world.ix, defaultdict(Counter), Counter()
    for u, i, _ in world.known:
        bought[u][ix[i]] += 1
        sold[ix[i]] += 1
    mean, said = sum(sold.values()) / len(ix), defaultdict(Counter)
    for some in bought.values():
        weight = {i: x * (k1 + 1) / (k1 * (1 - b + b * sold[i] / mean) + x) * (math.log(len(ix)) - math.log(1 + len(some))) for i, x in some.items()}
        assert k1 or len(set(weight.values())) == 1  # the same however often it was bought
        for i, j in itertools.permutations(weight, 2):
            said[i][j] += weight[i] * weight[j]
    five = p.tables_of(world.known, ix, {"five": p.How("customer", k1, b, True, 5, 120)})["five"][1].toarray()
    for i in ix.values():
        np.testing.assert_allclose(np.sort(five[i][five[i] > 0])[::-1], sorted(said[i].values(), reverse=True)[:5], rtol=1e-5)
        np.testing.assert_allclose(five[i][five[i] > 0], [said[i][j] for j in np.flatnonzero(five[i] > 0).tolist()], rtol=1e-5)


def test_the_other_ways_to_count():
    rows = [("u", "a", 1), ("u", "b", 1), ("u", "c", 2), ("v", "a", 3), ("v", "b", 4), ("v", "a", 5)]
    ix = {"a": 1, "b": 2, "c": 3}
    plain = p.table(rows, ix, p.How(weighed=False)).toarray()
    np.testing.assert_allclose(plain, [[0, 0, 0, 0], [0, 0, 2, 1], [0, 2, 0, 1], [0, 1, 1, 0]], rtol=1e-5)
    orders = p.table(rows, ix, p.How("order", weighed=False)).toarray()
    np.testing.assert_allclose(orders, [[0, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 0]], rtol=1e-5)
    assert p.table(rows, ix, p.How("places")).toarray()[1].tolist() == [0, 0, 3, 1]


def shown(b, tmp_path, monkeypatch, later):
    """The lists of the period from T with the rows later in place of those from T on."""
    monkeypatch.setattr(p, "case", lambda *_: p.Case([r for r in b.known] + later, [T - p.SPAN, T], True))
    monkeypatch.setitem(p.WAYS, "test", p.Set(HOWS, {p.TODAY: p.Way(), "both": p.Way(p.ALL | p.FIRST_TABLE << 1, ("sum of all", "share of few"))}, auto=True))
    monkeypatch.setattr(build, "LEAST", 50)
    p.lists(("some", 1, 1, "test", None, tmp_path))
    with np.load(tmp_path / "lists/test/some/1-1.npz") as d:
        return d["users"].tolist(), d["shown"], d["right"]


def test_nothing_from_the_judged_days_reaches_a_list(world, tmp_path, monkeypatch):
    b = world
    later = [r for r in b.rows if r[2] >= T]
    users, lists, right = shown(b, tmp_path / "a", monkeypatch, later)
    # The same customers buy other things, at other times, and strangers buy one item a thousand times.
    items = sorted(b.ix)
    other = [(u, items[(n * 7) % len(items)], T + n) for n, u in enumerate(sorted({u for u, *_ in later}))] + [(f"new {n}", items[0], T + 1) for n in range(1000)]
    again, same, other_right = shown(b, tmp_path / "b", monkeypatch, sorted(other, key=lambda r: r[2]))
    assert users == again and (lists == same).all() and right.any() and (right != other_right).any()
    # And the day before the period does.
    moved = [(f"new {n}", items[0], T - DAY) for n in range(1000)]
    monkeypatch.setattr(b, "known", sorted(b.known + moved, key=lambda r: r[2]))
    third, changed, _ = shown(b, tmp_path / "c", monkeypatch, later)
    assert users == third and (lists != changed).any()


def test_what_teaches_has_not_seen_its_labels(world):
    """The tables and vectors that a lesson reads are of the rows before every label."""
    assert max(t for *_, t in world.train) < min(t for *_, t in world.labels) and world.labels[-1][2] < T
    assert len(world.train) + len(world.labels) == len(world.known) and split.cuts([t for *_, t in world.known])[1] == len(world.train)
    whole, part = (p.table(r, world.ix, HOWS["all"]) for r in (world.known, world.train))
    assert (whole != part).nnz


def test_the_rule_takes_its_setting_from_the_period_before(tmp_path):
    at = tmp_path / "rival/X5-0"
    at.mkdir(parents=True)
    for n in p.SETTINGS:
        np.save(at / f"0-{n}.npy", np.array([1., n == 7]))
        np.save(at / f"1-{n}.npy", np.array([1., n == 9]))  # better on the judged days
    n, right = p.rival("X5-0", 1, tmp_path)
    assert n == 7 and right.tolist() == [1, 0]
    assert p.rival("X5-0", 2, tmp_path)[0] == 9
    for n in p.SETTINGS:
        np.save(at / f"0-{n}.npy", np.array([1., 0]))
    assert p.rival("X5-0", 1, tmp_path)[0] == min(p.SETTINGS)


def test_how_much_of_a_history_a_table_reads(world, tmp_path):
    times = np.array([1, 1, 2, 3, 3, 3])
    assert [list(read(times)) for read in list(p.READS.values())[2:]] == [[0, 0, 0, 1, 1, 1], [1] * 6, [1] * 6]
    np.testing.assert_allclose(p.read_ten(np.arange(12)), [0, 0, *(1 / np.sqrt(np.arange(10, 0, -1)))])
    p.ladder(("some", 1, "all of a customer's, weighed, K1 1.2, B 0.1", None, tmp_path))
    with np.load(next((tmp_path / "ladder/some").iterdir())) as d:
        got = d["got"][:, list(p.READS).index("all") * len(p.CUTS), 0]
        assert d["wanted"].sum() > got.sum() > 0
    # The same as the list of implicit's BM25 that own_lists.py makes, but for the history's 500 lines and 365 days.
    setting, = [n for n, s in p.SETTINGS.items() if s == (None, 1.2, .1)]
    asked = own_lists.Asked(world.rows, T)
    lists = own_lists.unseen(world.rows, T, asked, setting)
    assert abs(asked.right(lists)[:, 1].sum() - got.sum()) <= .1 * got.sum()


def test_bm25_s_lists_are_those_of_own_lists(world):
    c, asked = p.Case(world.rows, [T - p.SPAN, T], True), own_lists.Asked(world.rows, T)
    lists = p.of_shop(c, 1)
    for n in (6, 11, 17, 24, 27, 30):
        assert lists(n).tolist() == asked.right(own_lists.unseen(world.rows, T, asked, n)).sum(1).tolist()
    assert lists(6).any()
    assert lists(p.BEST).tolist() == asked.right(own_lists.unseen(world.rows, T, asked, "best sellers")).sum(1).tolist()


def test_a_stranger_is_asked_for_at_their_first_moment(rows, tmp_path, monkeypatch):
    first = [("stranger", "i001", T + 5 * DAY), ("stranger", "i140", T + 5 * DAY), ("stranger", "i002", T + 6 * DAY)]
    # Five customers buy one item four days before and ten another ten days before, and a hundred a third at that very moment.
    rows = [r for r in rows if r[2] < T] + first + [(f"n{k}", "i140" if k < 5 else "i001", T + (k >= 5 and -5 or 1) * DAY) for k in range(15)] + [(f"m{k}", "i002", T + 5 * DAY) for k in range(100)]
    rows.sort(key=lambda r: (r[2], r[0], r[1]))
    monkeypatch.setattr(p, "case", lambda *_: p.Case(rows, [T - p.SPAN, T], True))
    p.strangers(("some", 1, None, tmp_path))
    with np.load(tmp_path / "strangers/some/1.npz") as d:
        users, right = d["users"], d["right"]
    who = sorted({u for u, *_ in rows}).index("stranger")
    known = [r for r in rows if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    state, want = fresh.State(rows, ix), {ix["i001"], ix["i140"]}
    assert right[users.tolist().index(who)].tolist() == [len(want.intersection(state.best_sellers(T + 5 * DAY, d * DAY, 10))) for d in p.DAYS]
    assert right[users.tolist().index(who)].max() > 0
    before = {u for u, *_ in known}
    assert len(users) == len({u for u, *_ in rows} - before)


def test_a_customer_asked_for_at_their_moment_wants_the_same(world):
    c = p.case()
    at_start, live = (p.Asked(c, 1, world.rows, world.ix, live) for live in (False, True))
    assert at_start.users == live.users and at_start.wanted == live.wanted and set(at_start.ts) == {T}
    assert [h.tolist() for h in at_start.hists] == [h.tolist() for h in live.hists]
    first = {}
    for u, _, t in world.rows:
        if t >= T:
            first.setdefault(u, t)
    assert live.ts == [first[u] for u in live.users]


def test_bm25_at_a_customer_s_moment(world, tmp_path, monkeypatch):
    seen, fitted = [], p.fitted
    monkeypatch.setattr(p, "fitted", lambda rows, day, users, had, fill=None: seen.append((day, max(t for *_, t in rows), users)) or fitted(rows, day, users, had, fill))
    for at in (0, 1):
        p.sellers_at(("some", at, None, tmp_path))
    p.refitted(("some", 1, None, tmp_path))
    n, days, filled, right = p.moment_rival("some", 1, tmp_path)
    asked, first = own_lists.Asked(world.rows, T), {}
    for u, _, t in world.rows:
        if t >= T:
            first.setdefault(u, t)
    assert seen[0][0] == T - p.SPAN and min(day for day, *_ in seen) == T - p.SPAN  # the setting is of the period before
    assert all(last < day for day, last, _ in seen) and max(last for _, last, _ in seen) >= T
    assert days == p.SPANS[int(np.load(tmp_path / "sellers/some/0.npz")["right"].sum(0).argmax())]
    # Another way to the same: the rows before the day through own_lists.unseen, and the best sellers at the moment in the places that it leaves.
    for r, u in list(enumerate(asked.users))[::9]:
        day = T + (first[u] - T) // DAY * DAY
        shown, = fitted([q for q in world.rows if q[2] < day], day, [u], asked.had, {})(n)
        who = {}
        for v, i, t in world.rows:
            if first[u] - days * DAY <= t < first[u]:
                who.setdefault(i, set()).add(v)
        rest = [i for i in sorted(who, key=lambda i: (-len(who[i]), i)) if i not in asked.had[u] and i not in shown]
        assert right[r] == len(asked.bought[u].intersection(shown + rest[: 10 - len(shown)]))
    assert 0 <= filled <= 1


def test_the_cut_of_a_table_is_that_of_together(world):
    import together as t

    whole = p.table(world.known, world.ix, p.How("customer", 0, 0))
    for k in (1, 7, 50):
        assert (p.most_of(whole, k, rows=11) != t.cut(whole, k)[0].tocsr()).nnz == 0


def test_both_moments_in_one_run_are_those_of_two(world, tmp_path, monkeypatch):
    monkeypatch.setattr(build, "LEAST", 50)
    found = {}
    for which, one in {"both": p.Set({}, {p.TODAY: p.Way()}, auto=True, both=True), "live": p.Set({}, {p.TODAY: p.Way()}, p.Reading(live=True), True)}.items():
        monkeypatch.setitem(p.WAYS, which, one)
        p.lists(("some", 1, 1, which, None, tmp_path))
        with np.load(tmp_path / f"lists/{which}/some/1-1.npz") as d:
            found[which] = dict(zip(d["ways"].tolist(), d["shown"].transpose(1, 0, 2)))
    assert list(found["both"]) == ["today, new", "today, auto", "today, new, at their moment", "today, auto, at their moment"]
    for how in ("new", "auto"):
        assert (found["both"][f"today, {how}, at their moment"] == found["live"][f"today, {how}"]).all()
        assert (found["both"][f"today, {how}"] != found["live"][f"today, {how}"]).any()


def test_every_line_changes_the_counts_and_not_the_candidates(world):
    state, history = fresh.State(world.known, world.ix, p.YEAR), together.timed(world.known, world.ix)
    some = [(h, T, t) for u in sorted({u for u, *_ in world.known}) for h, t, *_ in [history(u, T)] if len(h) > 15]
    today, every = (list(p.Side(world.vectors()[1], .05, state, {}, r).ask(some)) for r in (p.Reading(), p.Reading(every=True)))
    column = p.names({}, p.Reading(every=True)).index("cooc_count of every line")
    for (h, *_), (ids, bits, x, *_), (same, same_bits, y, *_) in zip(some, today, every, strict=True):
        assert ids.tolist() == same.tolist() and bits.tolist() == same_bits.tolist() and (x == y[:, : x.shape[1]]).all()
        sums = np.zeros(state.n)
        for s, i in enumerate(h[::-1].tolist()):
            for j, c in state.row(i, T).items():
                sums[j] += c / (s + 1) ** .5
        np.testing.assert_allclose(y[:, column], np.log1p(sums[ids]), rtol=1e-5)
    assert some and any((y[:, column] != y[:, p.FEATURES.index("cooc_count")]).any() for _, _, y, *_ in every)


def test_the_sales_and_the_best_sellers_of_other_lengths(world):
    """14 days as one more length give today's columns and candidates again, and 3 days recent_count."""
    reading, state = p.Reading(lengths=(3, 14)), fresh.State(world.known, world.ix, p.YEAR)
    side, history = p.Side(world.vectors()[1], .05, state, {}, reading), together.timed(world.known, world.ix)
    columns = p.names({}, reading)
    for u in sorted({u for u, *_ in world.known})[::20]:
        h, t, *_ = history(u, T)
        (ids, bits, x, *_), = side.ask([(h, T, t)])
        at = {c: x[:, k] for k, c in enumerate(columns)}
        for ours, theirs in (("sales of 14 days", "window_count"), ("place of 14 days", "popular_score"), ("sales of 3 days", "recent_count")):
            assert (at[ours] == at[theirs]).all()
        assert ((bits & p.SELLERS > 0) == (bits & p.FIRST_LENGTH << 1 > 0)).all()
        assert set(ids[bits & p.FIRST_LENGTH > 0]) == set(state.popular(T, 3 * DAY)) - set(h.tolist())


def test_the_trees_score_as_onnx_runtime_does():
    rng = np.random.default_rng(5)
    x = np.round(rng.random((6000, 5)), 2).astype(np.float32)  # values that lie on the thresholds
    y = rng.random(6000) < .05 + .3 * x[:, 0] * x[:, 1]
    with p.ranker_of(["vector_score", "cooc_count", "popular_score", "item_norm", "sum of 50"]):
        graph, about = build.train_ranker([(x[a : a + 20], y[a : a + 20]) for a in range(0, 6000, 20)], 5, True)
    assert about["model"] == "lightgbm" and isinstance(p.scorer(graph), p.Trees)
    got, want = p.scorer(graph)(x), build.session(graph.SerializeToString()).run(["score"], {"features": x})[0]
    np.testing.assert_allclose(got, want, atol=1e-5)
    assert len(np.unique(want)) > 1000


def test_who_teaches_when(world):
    side, _ = sides(world)
    history, begin, wanted = together.timed(world.train, world.ix), {}, {}
    for u, i, t in world.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted.setdefault(u, set()).add(world.ix[i])
    begin, first = {u: {"moment": t, "start": world.labels[0][2]} for u, t in begin.items()}, world.labels[0][2]
    users = sorted(wanted.keys() & {u for u, *_ in world.train})
    ways = {"one": p.Way(), "two": p.Way(teach=p.BOTH), "start": p.Way(teach=("start",))}
    lessons = p.lessons_of(side, users, history, begin, wanted, ways)
    assert len(lessons) == sum(len(set(begin[u].values())) for u in users)
    for q in lessons:
        u, ts = q.key
        assert q.when == {w for w, t in begin[u].items() if t == ts}
    alone = p.lessons_of(side, users, history, begin, wanted, {"one": p.Way()})
    few = p.lessons_of(side, users, history, begin, wanted, {"one": p.Way()}, False)
    assert [q.key for q in few] == [q.key for q in alone if q.y.any()] and len(few) < len(alone)
    assert p.taught(p.Way(), p.names(HOWS), few, False).requests == p.taught(p.Way(), p.names(HOWS), alone, False).requests
    assert [q.key for q in lessons if "moment" in q.when] == [q.key for q in alone]
    n = {w: p.taught(way, p.names(HOWS), lessons, False).requests for w, way in ways.items()}
    assert n["one"] == p.taught(p.Way(), p.names(HOWS), alone, False).requests and max(n["one"], n["start"]) < n["two"] <= n["one"] + n["start"] and first in {q.key[1] for q in lessons}


def test_a_column_in_a_feature_s_place_has_its_general_weight():
    general = dict(zip(p.FEATURES, build.GENERAL))
    way = p.WAYS["ways"].ways["7 days"]
    columns = [p.names(p.WAYS["ways"].tables, p.WAYS["ways"].reading)[c] for c in way.columns(p.names(p.WAYS["ways"].tables, p.WAYS["ways"].reading))]
    with p.ranker_of(columns):
        got = dict(zip(columns, build.GENERAL))
    assert got["sales of 7 days"] == general["window_count"] and got["place of 7 days"] == general["popular_score"]
    with p.ranker_of([*p.FEATURES, "sum of 50", "sales of 1 days"]):
        assert build.GENERAL[-2:] == [0, 0]


def test_the_rule_of_d252():
    """The least code among those alike, no way that loses for certain anywhere, and none without a gain."""
    gains = {w: {"X5": .01 * k, "uci": .01 * k} for k, w in enumerate(p.CODE)}
    ends = {w: {("X5", "new"): (.05, .1), ("uci", "auto"): (.05, .1)} for w in p.CODE}
    assert p.verdict(gains, ends) == ({w: [] for w in p.CODE}, p.CODE[-1])
    ends[p.CODE[-1]]["uci", "auto"] = -.004, -.001  # a loss for certain, of less than 0.5%
    assert p.verdict(gains, ends)[1] == p.CODE[-1]
    ends[p.CODE[-1]]["uci", "auto"] = -.005, -.001
    out, taken = p.verdict(gains, ends)
    assert out[p.CODE[-1]] == [("uci", "auto")] and taken == p.CODE[-2]
    gains[p.CODE[1]] = {"X5": .0685, "uci": .066}  # 0.3 points below, with less code
    assert p.verdict(gains, ends)[1] == p.CODE[1]
    gains[p.CODE[1]] = {"X5": .066, "uci": .066}
    assert p.verdict(gains, ends)[1] == p.CODE[-2]
    assert p.verdict({w: {"X5": -.01} for w in p.CODE}, ends)[1] is None


def test_the_simple_way_is_bm25_and_what_its_words_say(world, tmp_path, monkeypatch):
    p.simple(("some", 1, None, tmp_path))
    with np.load(tmp_path / "simple/some/1.npz") as d:
        start, moment = d["start"], d["moment"]
    asked = own_lists.Asked(world.rows, T)
    setting, = [n for n, s in p.SETTINGS.items() if s == (None, 1.2, 0)]
    want = asked.right(own_lists.unseen(world.rows, T, asked, setting)).sum(1)
    got = start[:, p.SIMPLE.index((None, 14, 0))]
    assert (want == got).mean() > .97 and abs(int(want.sum()) - int(got.sum())) <= .03 * want.sum()  # but for ties
    assert (start != moment).any()
    # One customer by a plain loop, with a half-life and the sales of 7 days.
    ix, known = world.ix, world.known
    s, state, k = p.table(known, ix, p.How("customer", 1.2, 0)).toarray(), fresh.State(known, ix), p.SIMPLE.index((60, 7, .5))
    names = [None, *ix]
    for r, u in list(enumerate(asked.users))[::9]:
        score = np.zeros(len(names))
        for v, i, t in set(known):
            if v == u:
                score += s[ix[i]] * .5 ** ((T - t) / DAY / 60)
        score *= np.sqrt(1 + state.counts(T, 7 * DAY))
        score[[ix[i] for i in asked.had[u]]] = 0
        top = np.lexsort((np.arange(len(score)), -score))[:10]
        assert (score[top] > 0).all()
        assert start[r, k] == len(asked.bought[u] & {names[j] for j in top})


def test_the_simple_way_s_setting_comes_from_the_period_before(tmp_path):
    (tmp_path / "simple/uci").mkdir(parents=True)
    for at, k in enumerate((5, 9)):
        right = np.zeros((3, len(p.SIMPLE)), np.int8)
        right[0, k] = 1
        np.savez(tmp_path / f"simple/uci/{at}.npz", start=right, moment=right)
    setting, right = p.simple_rival("uci", 1, tmp_path)
    assert setting == p.SIMPLE[5] and right.sum() == 0


def test_a_customer_s_moment_reads_nothing_of_its_own_day(rows, tmp_path, monkeypatch):
    """With the day as the time of every purchase, as Ta-Feng has it: the rows of the day of the request and after it may be any."""
    days = sorted({(u, i, t // DAY * DAY) for u, i, t in rows}, key=lambda r: (r[2], r[0], r[1]))
    monkeypatch.setattr(p, "case", lambda *_: p.Case(days, [T - p.SPAN, T], True))
    monkeypatch.setattr(build, "LEAST", 50)
    asked, on, differ, control = p.later(("some", 1, 1, None, tmp_path))
    assert asked > on > 5 and differ == 0 and control == on
    # The state that lets the day itself in, as with at most in place of before, is caught.
    counts = fresh.State.counts
    monkeypatch.setattr(fresh.State, "counts", lambda self, ts, w: counts(self, ts + 1, w))
    assert p.later(("some", 1, 1, None, tmp_path))[2] > 0
    monkeypatch.setattr(fresh.State, "counts", counts)
    partners = fresh.State.partners
    monkeypatch.setattr(fresh.State, "partners", lambda self, i, ts, n=50: partners(self, i, ts + 1, n))
    assert p.later(("some", 1, 1, None, tmp_path))[2] > 0


def test_the_best_sellers_of_a_customer_s_moment(world, tmp_path):
    p.sellers_at(("some", 1, None, tmp_path))
    with np.load(tmp_path / "sellers/some/1.npz") as d:
        users, right = d["users"].tolist(), d["right"]
    asked, first = own_lists.Asked(world.rows, T), {}
    assert users == asked.users
    for u, _, t in world.rows:
        if t >= T:
            first.setdefault(u, t)
    for r, u in list(enumerate(users))[::7]:
        for k, d in enumerate(p.SPANS):
            who = {}
            for v, i, t in world.rows:
                if first[u] - d * DAY <= t < first[u]:
                    who.setdefault(i, set()).add(v)
            best = [i for i in sorted(who, key=lambda i: (-len(who[i]), i)) if i not in asked.had[u]][:10]
            assert right[r, k] == len(asked.bought[u].intersection(best))


def test_the_simple_way_at_a_customer_s_moment(world, tmp_path):
    p.simple(("some", 1, None, tmp_path))
    with np.load(tmp_path / "simple/some/1.npz") as d:
        moment = d["moment"]
    asked, first, k = own_lists.Asked(world.rows, T), {}, p.SIMPLE.index((30, 14, 1))
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in world.rows}), 1)}
    names = [None, *ix]
    for u, _, t in world.rows:
        if t >= T:
            first.setdefault(u, t)
    for r, u in list(enumerate(asked.users))[::23]:
        ts = first[u]
        before = [q for q in world.rows if q[2] < T + (ts - T) // DAY * DAY]
        s, score = p.table(before, ix, p.How("customer", 1.2, 0)).toarray(), np.zeros(len(names))
        for v, i, t in set(world.rows):
            if v == u and t < ts:
                score += s[ix[i]] * .5 ** ((ts - t) / DAY / 30)
        score *= 1 + fresh.State(world.rows, ix).counts(ts, 14 * DAY)
        score[[ix[i] for i in asked.had[u]]] = 0
        assert moment[r, k] == len(asked.bought[u] & {names[j] for j in np.lexsort((np.arange(len(score)), -score))[:10] if score[j] > 0})


def test_the_simple_way_names_nothing_of_the_customer_s_that_it_does_not_read(world):
    """By a plain loop, where of a history every fourth item is read, by its ID: the others add nothing, and no list names them, nor the best sellers that fill it up."""
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in world.rows}), 1)}
    asked, right = p.simple_right(p.Case(world.rows, [T], True), 0, world.rows, ix, True, lambda hist, ts: hist % 4 == 0)
    state, k, lines, tables, strangers = fresh.State(world.rows, ix), p.SIMPLE.index((30, 14, 1)), {}, {}, 0
    for u, i, t in set(world.rows):
        lines.setdefault(u, []).append((ix[i], t))
    for r, u in enumerate(asked.users):
        ts, day = asked.ts[r], (asked.ts[r] - T) // DAY
        had = [(i, t) for i, t in lines[u] if t < ts]
        if day not in tables:
            tables[day] = p.table([q for q in world.rows if q[2] < T + day * DAY], ix, p.How("customer", 1.2, 0)).toarray()
        score, sold, own = np.zeros(len(ix) + 1), state.counts(ts, 14 * DAY), {i for i, _ in had}
        for i, t in had:
            score += tables[day][i] * (i % 4 == 0) * .5 ** ((ts - t) / DAY / 30)
        named, best = ([i for i in np.lexsort((np.arange(len(x)), -x)).tolist() if x[i] > 0 and i not in own] for x in (score * (1 + sold), sold))
        ten = named[:10] + [i for i in best if i not in named[:10]]
        assert right[r, k] == len(asked.wanted[r] & set(ten[:10]))
        strangers += not any(i % 4 == 0 for i in own)
    assert 10 < strangers < len(asked.users) / 2


def test_a_line_that_counts_for_less_and_the_week_s_sales(world):
    hows = {"plain": p.How("customer", 1.2, 0), "simple": p.How("customer", 1.2, 0, True, None, 60, True)}
    state, history = fresh.State(world.known, world.ix, p.YEAR), together.timed(world.known, world.ix)
    side = p.Side(world.vectors()[1], .05, state, p.tables_of(world.known, world.ix, hows))
    assert side.tables["plain"][1] is side.tables["simple"][1]
    s, week = side.tables["plain"][1].toarray(), state.counts(T, 7 * DAY)
    column = p.names(hows).index("sum of simple")
    for u in sorted({u for u, *_ in world.known})[::20]:
        h, t, *_ = history(u, T)
        (ids, _, x, own, own_x), = side.ask([(h, T, t)])
        want = sum((s[i] * .5 ** ((T - at) / DAY / 60) for i, at in zip(h, t)), np.zeros(len(s))) * np.sqrt(1 + week)
        np.testing.assert_allclose(x[:, column], np.log1p(want[ids]), rtol=1e-4)
        np.testing.assert_allclose(own_x[:, column], np.log1p(want[own]), rtol=1e-4)


def test_the_interval_of_a_large_change_has_each_draw_s_own_denominator():
    """A list that finds 1.6 times as much for every customer does so in every draw of them, so its interval has no width; over the mean of all customers in place of the draw's own it had one. And where the change differs between customers it is the interval of the ratio."""
    import new_lists

    rng = np.random.default_rng(11)
    users, a = np.array([f"u{k:03d}" for k in range(300)]), np.floor(rng.pareto(1.5, 300) * 3) + 1
    many = rng.random(300) < .5
    for b in (1.6 * a, np.where(many, 3 * a, a)):
        drawn = [(b[k].sum() / a[k].sum() - 1) for k in (rng.integers(0, 300, 300) for _ in range(4000))]
        want = b.sum() / a.sum() - 1, *np.percentile(drawn, [2.5, 97.5])
        cell, = new_lists.compared(("head", b, {"list": a}, users))
        told = [float(x.strip("%+").replace("%", "")) / 100 for x in cell.split("|")[-2].replace("(", "").replace(")", "").replace(" to", "").split()]
        for got, near in ((ba.change_of(a, b, users), .03), (p.spans((users, [a, b], [(0, 1)]))[0], .03), (told, .035)):
            np.testing.assert_allclose(got, want, atol=near)
        if b[0] == 1.6 * a[0] and (b == 1.6 * a).all():
            np.testing.assert_allclose(ba.change_of(a, b, users), .6, atol=1e-9)
            np.testing.assert_allclose(p.spans((users, [a, b], [(0, 1)]))[0], .6, atol=1e-9)
            assert told == [.6, .6, .6]


def test_the_simple_way_s_list_goes_on_by_a_step(tmp_path):
    """At an end of the list of 60 the step beyond it counts, and no step beyond a value that stands inside."""
    (tmp_path / "simple/uci").mkdir(parents=True)

    def taken(**found):
        right = np.zeros((9, len(p.SIMPLE)), np.int8)
        for setting, n in found.values():
            right[:n, p.SIMPLE.index(setting)] = 1
        for at in (0, 1):
            np.savez(tmp_path / f"simple/uci/{at}.npz", start=right)
        return p.simple_rival("uci", 1, tmp_path)[0]
    assert taken(end=((60, 7, 1), 5), inside=((15, 14, .5), 9), beyond=((60, 3, 2), 6)) == (60, 3, 2)
    assert taken(end=((60, 14, .5), 5), beyond=((60, 3, 2), 6)) == (60, 14, .5)
    assert taken(end=((30, 28, 0), 5), other=((60, 14, .5), 5), beyond=((15, 56, 0), 5)) == (60, 14, .5)  # of equals the first
    assert taken(end=((30, 28, 0), 6), other=((60, 14, .5), 5), beyond=((15, 56, 0), 7), more=((15, 56, 2), 9)) == (15, 56, 0)


def test_the_sales_that_go_on_are_the_state_s(world):
    state, rng = fresh.State(world.known, world.ix), np.random.default_rng(2)
    for days in (3, 56):
        sales = p.Sales(state, days)
        for ts in np.sort(np.append(rng.integers(300 * DAY, 372 * DAY, 60), 100 * DAY)).tolist():
            sales.to(ts)
            want = state.counts(ts, days * DAY)
            assert (sales.n == want).all()
            if rng.random() < .7:
                most = int(rng.integers(1, 30))
                by = np.lexsort((np.arange(len(want)), -want))
                assert sales.best(most)[:most] == by[want[by] > 0][:most].tolist()


@pytest.fixture
def results(tmp_path, monkeypatch):
    """Files as the steps write them, for every set, with 60 customers a period and three periods each, and changes put in."""
    from concurrent.futures import ThreadPoolExecutor

    rng, names = np.random.default_rng(3), list(p.WAYS["ways"].ways)
    monkeypatch.setattr(p, "periods_of", lambda _: 3)
    monkeypatch.setattr(p.sh, "RESAMPLES", 300)
    for name in p.SETS:
        asks = list(p.ASKS) if name in p.SHOPS else ["new"]
        for at in range(3):
            users, orders, first = np.array([f"u{k:02d}" for k in range(60)]), np.arange(60) % 3 + 1, rng.integers(5, 9, 60)
            cells = {(w, how): first + 0. for w in names for how in asks}
            for how in asks:
                cells[p.CODE[2], how] = first * 1.10
                cells[p.CODE[3], how] = first * (1.20 if (name, how) != ("uci", "auto") else .98)
                cells[p.CODE[5], how] = first * (1.05 if (name, how) != ("Ta-Feng", "new, at their moment") else .997)
                cells["1 days", how] = first * (1.04 if name != "electronics" else .999)
                cells["7 days", how] = first * (1.02 if name != "cosmetics" else 1)
            for seed in p.SEEDS:
                p.together.save(tmp_path / f"lists/ways/{name}/{seed}-{at}.npz", ways=np.array([f"{w}, {how}" for w, how in cells]), users=users, orders=orders, right=np.stack(list(cells.values()), 1))
                narrow = {(w, how): first * (x if (name, how) != ("Ta-Feng", "new, at their moment") or w != "10 partners, K1 0 and B 0" else .97) for w, x in zip((p.TODAY, *p.NARROW), (1, 1.22, 1.25, 1.3, 1.24, 1.5)) for how in asks}
                narrow |= {(w, how): first * (x if name != "uci" else .99) for w, x in (("10 partners", 1.1), ("5 partners", 1.15)) for how in (p.APARTS if name in p.SHOPS else ())}
                p.together.save(tmp_path / f"lists/loss/{name}/{seed}-{at}.npz", ways=np.array([f"{p.TODAY}, new", "BM25's score as a feature, new"]), users=users, orders=orders, right=np.stack([first, first * 1.5], 1))
                p.together.save(tmp_path / f"lists/narrow/{name}/{seed}-{at}.npz", ways=np.array([f"{w}, {how}" for w, how in narrow]), users=users, orders=orders, right=np.stack(list(narrow.values()), 1))
            (tmp_path / "rival" / name).mkdir(parents=True, exist_ok=True)
            for n in (p.BEST, *p.settings_of(name)):
                np.save(tmp_path / f"rival/{name}/{at}-{n}.npy", first * (.5 if n == p.BEST else 2. if n == 7 else .9))
            simple = np.tile(first[:, None], (1, len(p.SIMPLE)))
            p.together.save(tmp_path / f"simple/{name}/{at}.npz", users=users, start=simple, **({"moment": simple} if name in p.SHOPS else {}))
            p.together.save(tmp_path / f"sellers/{name}/{at}.npz", users=users, right=np.tile(first[:, None], (1, 6)))
            p.together.save(tmp_path / f"rival/{name}/{at}-moment.npz", right=first * 1.1, setting=7, days=1, filled=0)
            p.together.save(tmp_path / f"strangers/{name}/{at}.npz", users=np.arange(60) + 60 * at, right=np.stack([first * x for x in (1.1, 1.05, 1.05, 1, 1, .9)], 1))
    with ThreadPoolExecutor(2) as ex:
        yield tmp_path, ex


def cells_of(text, head, row):
    part = text.split(head)[1]
    return [x.strip() for x in next(line for line in part.splitlines() if line.startswith(f"| {row} |")).split("|")[1:-1]]


def test_the_table_of_the_ways(results):
    work, ex = results
    p.ways(None, work, work / "ways.md", ex, "a commit")
    text = (work / "ways.md").read_text()
    rule = {w: cells_of(text, "## What the rule says", w) for w in p.CODE}
    assert rule[p.CODE[3]][1:] == ["+20.0%", 'uci, `own` "auto": -2.0%', "none", "out"]
    assert rule[p.CODE[2]][1:] == ["+10.0%", "none", "none", "taken"]
    assert rule[p.CODE[5]][1:] == ["+5.0%", "none", "Ta-Feng, without `own`, at their moment: -0.3%", ""]
    assert cells_of(text, "Every way over BM25, without `own`\n", "uci")[3] == "-50.0% (-50.0% to -50.0%)"
    row = next(line for line in text.split("By the customer's orders")[1].splitlines() if line.startswith("| uci | without `own` | all |")).split("|")
    assert [x.strip() for x in row[-7:-1]] == ["-50.0% (-50.0% to -50.0%)", "+0.0% (+0.0% to +0.0%)", "+100.0% (+100.0% to +100.0%)", "-45.0% (-45.0% to -45.0%)", "+10.0% (+10.0% to +10.0%)", "+120.0% (+120.0% to +120.0%)"]
    assert len({line.count("|") for line in text.split("By the customer's orders")[1].splitlines() if line.startswith("|")}) == 1


def test_the_table_of_the_narrower_tables(results):
    """Ten partners win, and ten of the other weights are out, so that of the two tables of five one is read and the other is not named."""
    work, ex = results
    p.narrower(None, work, work / "narrower.md", ex, "a commit")
    text = (work / "narrower.md").read_text()
    said = {w: cells_of(text, "## What the rule says", w)[-1] for w in (p.TAKEN, "20 partners", "10 partners", "10 partners, K1 0 and B 0", "5 partners")}
    assert said == {p.TAKEN: "out", "20 partners": "", "10 partners": "taken", "10 partners, K1 0 and B 0": "out", "5 partners": ""}
    assert "5 partners, K1 0" not in text
    assert cells_of(text, "## The weights of the customer's own items do not read the column", "cosmetics")[3:] == ["+25.0% (+25.0% to +25.0%)", "+10.0% (+10.0% to +10.0%)"]
    assert "for certain below today's: uci: -1.0% (-1.0% to -1.0%)." in text
    assert [cells_of(text, "## Where the question comes from", w)[1].split(" ")[0] for w in ("BM25's own table, " + p.own_lists.named(p.SETTINGS[7]), "50 partners, K1 1.2 and B 0.1")] == ["+50.0%", "+10.0%"]
    behind = cells_of(text, "## Where it stays behind for certain", "BM25")
    assert behind[1].count(": -50.0% (-50.0% to -50.0%)") == 13 and behind[2].count("-37.5% (-37.5% to -37.5%)") == 13 and "uci, without `own`: -37.5%" in behind[2]
    assert cells_of(text, "## Where it stays behind for certain", "the best sellers")[1:] == ["nowhere", "nowhere"]


def test_the_table_of_ten_partners_stays_in_view_where_five_are_taken(results, monkeypatch):
    work, ex = results
    monkeypatch.setattr(p, "ALIKE", .06)  # so that five are as good as ten
    p.narrower(None, work, work / "narrower.md", ex, "a commit")
    text = (work / "narrower.md").read_text()
    assert [cells_of(text, "## What the rule says", w)[-1] for w in ("10 partners", "5 partners")] == ["", "taken"]
    assert cells_of(text, "## The step from 10 partners to 5", "uci")[1:] == ["-0.8% (-0.8% to -0.8%)"] * 4  # 1.24 / 1.25
    assert cells_of(text, "## The step from 10 partners to 5", "Baby_Products")[1:] == ["-0.8% (-0.8% to -0.8%)", "", "", ""]
    assert [x.split(" ")[0] for x in cells_of(text, "## The weights of the customer's own items do not read the column", "cosmetics")[3:]] == ["+24.0%", "+15.0%", "+25.0%", "+10.0%"]
    assert text.count("for certain below today's: uci: -1.0% (-1.0% to -1.0%).") == 2
    assert [cells_of(text, "## Where it stays behind for certain", "BM25")[k].count(": -38.0%" if k == 2 else ": -37.5%") for k in (2, 3)] == [13, 13]


def test_today_s_lists_must_be_the_same_in_both_runs(results):
    work, ex = results
    f = work / "lists/narrow/uci/1-1.npz"
    with np.load(f) as d:
        d = dict(d)
    d["right"][0, 0] += 1
    p.together.save(f, **d)
    with pytest.raises(AssertionError):
        p.period((work, "uci", 1, ("ways", "narrow")))


def test_the_rule_for_a_narrower_table():
    def told(**mean):
        gains = {w: {"a": mean.get(k, 0.)} for k, w in dict(taken=p.TAKEN, twenty="20 partners", ten="10 partners", even="10 partners, K1 0 and B 0", five="5 partners", five_even="5 partners, K1 0 and B 0").items()}
        return gains, {w: {("a", "new"): (.01, .02)} for w in gains}
    gains, ends = told(taken=.046, twenty=.048, ten=.044, even=.04, five=.09)
    assert p.narrower_of(gains, ends)[1:] == ("20 partners", ["20 partners", "10 partners", "10 partners, K1 0 and B 0"])  # ten are 0.4 points below the best
    assert p.narrower_of(*told(taken=.046, twenty=.02))[1] == p.TAKEN
    assert p.narrower_of(*told(taken=.046, twenty=.06, ten=.058))[1] == "20 partners"  # more than 0.3 points above, so it is the best alone
    gains, ends = told(taken=.046, ten=.047, even=.048, five=.09, five_even=.0465)
    out, taken, read = p.narrower_of(gains, ends)  # of ten and ten the better one, and then five of the same weights, within 0.3 points
    assert taken == "5 partners, K1 0 and B 0" and "5 partners" not in read
    ends[taken]["a", "auto"] = -.01, -.001
    assert p.narrower_of(gains, ends)[1] == "10 partners, K1 0 and B 0"


def test_the_table_of_the_lengths(results):
    """One day finds more at 12 sets and fewer for certain at one, so seven days are proposed for the ranker; for customers without an order it is one day."""
    work, ex = results
    p.lengths(None, work, work / "lengths.md", ex, "a commit")
    text = (work / "lengths.md").read_text()
    strangers, ranker = text.split("## In the ranker, for customers with an order, at the start")
    assert "The rule proposes 1 day." in strangers and "The rule proposes 7 days." in ranker
    assert cells_of(ranker, "| | requests", "electronics")[3] == "-0.1% (-0.1% to -0.1%)"
    assert "1 days" not in text


def test_the_rule_for_a_length():
    gains = {"1 days": {"a": .02}, "7 days": {"a": .03}}
    up, flat, down = (.02, .01, .03), (0., -.01, .01), (-.02, -.03, -.001)
    assert p.length_of({"1 days": [up, up, flat], "7 days": [up, up, flat]}, gains) == "7 days"
    assert p.length_of({"1 days": [up, up, flat], "7 days": [up, up, down]}, gains) == "1 days"
    assert p.length_of({"1 days": [up, flat, flat], "7 days": [up, up, down]}, gains) is None


def test_what_a_table_costs(rows):
    took, items, held, pairs = p.held_by(rows, p.How("customer", 1.2, .1, True, 5, 120))
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}
    s = p.table(rows, ix, p.How("customer", 1.2, .1))
    assert took > 0 and items == len(ix) and held == np.minimum(np.diff(s.indptr), 5).sum() and pairs == s.nnz * 8 / 1e6
