"""visits.py: what counts as a visitor's first order, and what they had looked at before it."""

import numpy as np

import visits
from visits import BUY, CART, DAY, VIEW

T = 100 * DAY


def events(*rows):
    """The rows (time, visitor, product, kind) in time order."""
    t, u, i, k = map(np.array, zip(*sorted(rows, key=lambda r: r[0])))
    return visits.Events(t.astype(np.int32), u, i, k.astype(np.int8), np.zeros(10, int))


def test_what_was_looked_at_before_a_first_order():
    """By hand. Visitor 0 bought before the period, so no order of theirs is a
    first one. Visitor 1 looks at 1 two days before, comes back, looks at 2 and
    3, puts 3 into the basket and buys 1, 3 and 4, and 5 an hour later. Visitor
    2 looks at the one product they buy, twice, and buys another the day after."""
    e = events((T - 9 * DAY, 0, 1, BUY), (T + 9 * DAY, 0, 1, VIEW), (T + 9 * DAY + 9, 0, 1, BUY),
               (T - 2 * DAY, 1, 1, VIEW), (T, 1, 2, VIEW), (T + 60, 1, 3, VIEW), (T + 70, 1, 3, CART), (T + 90, 1, 1, BUY), (T + 90, 1, 3, BUY), (T + 90, 1, 4, BUY), (T + 3600, 1, 5, BUY),
               (T + 5, 2, 6, VIEW), (T + 6, 2, 6, VIEW), (T + 7, 2, 6, BUY), (T + 7 + DAY, 2, 7, BUY))
    got = visits.ceiling_of(e, T)
    assert (got["orders"], got["buyers"], got["first"], got["lines first"]) == (4, 2, 2 / 4, 5 / 7)
    assert (got["bought"], got["median"], got["one"], got["two"]) == (2.5, 1.5, 1 / 2, 1 / 2)
    assert (got["inside"], got["earlier"], got["never"]) == (2 / 5, 1 / 5, 2 / 5)
    assert (got["asked"], got["open"]) == (1, 1 / 2)  # all three pages of visitor 1, and the one of visitor 2 has nothing to find


def test_a_visit_ends_after_half_an_hour():
    u, t = np.array([0, 0, 0, 1, 1]), np.array([0, 1_800, 3_601, 3_602, 3_603])
    assert visits.visits(u, t).tolist() == [1, 1, 2, 3, 3]


def some_events(seed, visitors, visits_=600, products=12, days=60):
    """Random visits, some with a pause that ends them, products looked at again and purchases."""
    rng = np.random.default_rng(seed)
    rows = []
    for u, start, n in zip(rng.integers(0, visitors, visits_).tolist(), rng.integers(0, days * 24, visits_).tolist(), rng.integers(1, 7, visits_).tolist()):
        at = T + start * 3600 + np.cumsum(rng.choice([0, 60, 1_800, 1_801], n, p=[0.2, 0.6, 0.1, 0.1]))
        i = rng.integers(0, products, n) ** 2 // products
        rows += zip(at.tolist(), [u] * n, np.where(rng.random(n) < 0.2, i[0], i).tolist(), rng.choice([VIEW, CART, BUY], n, p=[0.8, 0.1, 0.1]).tolist())
    return events(*rows)


def test_a_page_knows_its_visit_alone_and_no_purchase(monkeypatch):
    """Every page against a plain reading of the events: what this visit looked
    at before it, the page's own product last, and of what is bought in the
    seven days after it what was looked at before and what was not."""
    e = some_events(1, 1_500, 6_000, 2_000)
    begin, end = T + 20 * DAY, T + 48 * DAY
    e = visits.Events(*(x[: np.searchsorted(e.t, end)] for x in e[:4]), np.arange(2_000) % 3)
    rows, want = list(zip(*(x.tolist() for x in e[:4]))), []
    for u in range(1_500):
        mine = [r for r in rows if r[1] == u]
        order = min((t for t, *_, k in mine if k == BUY), default=0)
        for n, (t, _, i, k) in enumerate(mine):
            if (t, k) >= (order, BUY):
                break
            first = n
            while first and mine[first][0] - mine[first - 1][0] <= 1_800:
                first -= 1
            here = [r[2] for r in mine[first:n]]
            if k == VIEW and i not in here and begin <= order and t >= max(begin, order - 7 * DAY):
                then = None
                for a, b in zip(mine[n:], mine[n + 1 :]):
                    if b[0] - a[0] > 1_800 or then is not None:
                        break
                    then = b[2] if b[3] == VIEW and b[2] != i else None
                bought, had = {r[2] for r in mine if r[3] == BUY and r[0] <= t + 7 * DAY}, {r[2] for r in mine[: n + 1]}
                want.append(visits.Page(u, t, list(dict.fromkeys([i, *reversed(here)]))[::-1], bought - had, bought & had, then))
    monkeypatch.setattr(visits, "PAGES", 99)
    got = visits.pages(e, begin, end)
    assert sorted(got, key=str) == sorted(want, key=str) and len(got) > 500 and [p.t for p in got] == sorted(p.t for p in got)
    early = [r for r in rows if r[0] < begin]
    find = [(i, p) for p in got for i in p.new]
    share = lambda which: sum(which(i, p) for i, p in find) / len(find)
    assert visits.known(e, begin, end) == {"known": share(lambda i, p: any(r[2] == i and r[3] == BUY for r in early)), "viewed": share(lambda i, p: any(r[2] == i for r in early)),
                                           "alike": share(lambda i, p: any(j % 3 == i % 3 for j in p.looked))}
    monkeypatch.setattr(visits, "PAGES", 2)
    monkeypatch.setattr(visits, "VISITORS", 50)
    few = visits.pages(e, begin, end)
    assert all(p in got for p in few) and len({p.u for p in few}) <= 50 and np.unique([p.u for p in few], return_counts=True)[1].max() == 2


def test_the_sellers_stop_at_their_moment():
    """The lists of a page, of all products and of one category, against a plain count of the customers of the 14 days before it, then of all from before the period. Product 5, first bought in the period, is in none."""
    e, begin = some_events(2, 60), T + 20 * DAY
    late = (e.i != 5) | (e.k != BUY) | (e.t >= begin)
    e = visits.Events(*(x[late] for x in e[:4]), np.arange(12) % 3)
    assert BUY in e.k[e.i == 5]
    sellers = visits.Sellers(e, begin)
    rows = [(t, u, i) for t, u, i, k in zip(e.t.tolist(), e.u.tolist(), e.i.tolist(), e.k.tolist()) if k == BUY]
    for t in sorted(np.random.default_rng(3).integers(begin, T + 48 * DAY, 60).tolist() + [t for t, *_ in rows if t >= begin][:20]):
        sellers.move(t)
        now, ever = (lambda i: len({u for s, u, j in rows if j == i and t - 14 * DAY <= s < t})), (lambda i: len({u for s, u, j in rows if j == i and s < begin}))
        for of in (None, 0, 1, 2):
            some = [i for i in range(12) if of in (None, i % 3) and i != 4 and ever(i)]
            assert sellers.best({4}, of) == sorted(some, key=lambda i: (-now(i), 0 if now(i) else -ever(i), i))[: visits.K]


def test_what_a_build_learns_ends_before_the_period():
    """The pairs against plain loops over the events before it, and the same with other events after it."""
    e = some_events(4, 60)
    begin = T + 40 * DAY
    e = e._replace(c=np.zeros(12, int))
    learned = visits.Learned(e, begin, np.ones(12, bool))
    early = [r for r in zip(e.t.tolist(), e.u.tolist(), e.i.tolist(), e.k.tolist()) if r[0] < begin]
    seqs = {u: [i for _, i in sorted({(t // DAY, i) for t, v, i, k in early if v == u and k == BUY})] for u in range(60)}
    ids, counts = visits.build.cooc_table({u: s for u, s in seqs.items() if s}, 12)
    for i, (j, n) in learned.tables["orders",].items():
        assert (j.tolist(), n.tolist()) == (ids[i][: len(j)].tolist(), counts[i][: len(j)].tolist())
    assert (counts > 0).sum() == sum(len(j) for j, _ in learned.tables["orders",].values())
    pairs, held = {}, {}
    for u in range(60):
        mine, visit = [r for r in early if r[1] == u], []
        for r, after in zip(mine, [*mine[1:], (1 << 60, 0, 0, 0)]):
            visit.append(r)
            if after[0] - r[0] > 1_800:
                for s in {i for _, _, i, _ in visit}:
                    held[s] = held.get(s, 0) + 1
                    for b in {i for _, _, i, k in visit if k == BUY} - {s}:
                        pairs[s, b] = pairs.get((s, b), 0) + 1
                visit = []
    assert {(s, b): n for s, (j, c) in learned.tables["bought", 0].items() for b, n in zip(j.tolist(), c.tolist())} == pairs
    assert dict(enumerate(learned.held["views", 0].tolist())) == {i: held.get(i, 0) for i in range(12)}
    late = e._replace(i=np.where(e.t < begin, e.i, 11 - e.i), k=np.where(e.t < begin, e.k, BUY))
    for way in visits.WAYS[2:]:
        assert learned.best(way, [3, 1]) == visits.Learned(late, begin, np.ones(12, bool)).best(way, [3, 1])


def test_neighbours_by_hand():
    """Three visits: {0, 1}, {1, 2} newer, {1, 3} the newest, where 3 was bought. Beside [0, 1] the first shares both products, 1 + 1/2, and the others one."""
    one = visits.Neighbours(np.array([1, 1, 2, 2, 3, 3]), np.array([1, 1, 2, 2, 3, 3]), np.array([0, 1, 1, 2, 1, 3]), np.array([0, 0, 0, 0, 0, 1], bool), 5)
    assert one.best([1], 500, 100, 1) == [0, 2, 3]  # equals, by their number
    assert one.best([1], 500, 100, 5) == [3, 0, 2]
    assert (one.best([1], 1, 100, 1), one.best([1], 500, 2, 1)) == ([3], [2, 3])  # the newest visit, and the newest two
    assert (one.best([0, 1], 500, 100, 1), one.best([0, 1], 500, 1, 1), one.best([4], 500, 100, 1)) == ([2, 3], [], [])


def test_a_category_is_the_latest_before_the_build(tmp_path):
    """Product 0 moves from category 7 to 8 before the build and to 9 after it, 1 is named after it alone and 2 never."""
    (tmp_path / "events").mkdir()
    changes = visits.changes(*(np.array(x) for x in zip((0, 40, 8), (0, 10, 7), (0, 20, 7), (0, 60, 9), (1, 50, 5), (0, 0, -1), (1, 0, -1), (2, 0, -1))))
    assert changes.T.tolist() == [[0, 0, -1], [0, 10, 7], [0, 40, 8], [0, 60, 9], [1, 0, -1], [1, 50, 5], [2, 0, -1]]
    for name, x in zip("tuikc", ([45, 55, 70], [0, 0, 1], [0, 2, 1], [VIEW] * 3, changes)):
        np.save(tmp_path / f"events/{name}.npy", np.array(x))
    e = visits.load(tmp_path, "events", 50, 60)
    assert (e.t.tolist(), e.c.tolist()) == ([45, 55], [8, -1, -1])


def test_the_mix_by_hand():
    """Beside [1, 2]: 2's row gives 5 a whole and 6 a half, its category 6 and 7; 1 has no row, and its category gives half as much for 7 and 1, which is not shown."""
    table = {2: (np.array([5, 6]), np.array([9, 1]))}
    assert visits.mixed(table, [[6, 7], [7, 1]], [1, 2], 10, 1) == [6, 5, 7]  # 1.5, 1 and 1, by their number
    assert visits.mixed(table, [[6, 7], [7, 1]], [1, 2], 1, 1) == [6, 5, 7]  # 7 has a half alone
    assert visits.mixed(table, [[6, 7], [7, 1]], [1, 2], 10, 3) == [6, 7, 5]
    assert visits.mixed({}, [[], []], [1, 2], 10, 1) == []
