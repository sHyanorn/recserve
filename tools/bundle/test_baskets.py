"""TIFU-KNN and UP-CF as the papers have them, counted again in plain loops."""

import math

import build  # first: it limits BLAS to one thread before numpy loads
import baskets as b
from test_own_auto import Here, T, orders, the_builder_s_seed  # noqa: F401
from test_small_column import small  # noqa: F401

import numpy as np
import pytest

CUSTOMERS, ITEMS = 9, 14


@pytest.fixture
def baskets_():
    """Customers with 1 to 11 orders, as lists of sets, and the same as Orders."""
    rng = np.random.default_rng(5)
    orders = [[set(rng.integers(0, ITEMS, rng.integers(1, 5)).tolist()) for _ in range(n)] for n in (1, 2, 3, 4, 5, 7, 8, 10, 11)]
    lines = [(u, k, i) for u, some in enumerate(orders) for k, order in enumerate(some) for i in order]
    return orders, b.Orders(*np.array(lines).T, CUSTOMERS, ITEMS)


def vector(orders, m, within, between, worded):
    """One customer's, the longer groups last. worded: an order's weight by the orders after it in its group and by the groups that there are, as the paper has it, and not by all orders after it and by m groups, as the program does."""
    n = len(orders)
    sizes = [1] * n if n < m else [n // m + (g >= m - n % m) for g in range(m)]
    out, at = np.zeros(ITEMS), 0
    for g, size in enumerate(sizes):
        mean = np.zeros(ITEMS)
        for k in range(at, at + size):
            for i in orders[k]:
                mean[i] += within ** ((at + size if worded else n) - 1 - k) / size
        out, at = out + between ** ((len(sizes) if worded else m) - 1 - g) * mean, at + size
    return out / len(sizes)


def scored(method, o, setting, among=None):
    asked, out = np.arange(CUSTOMERS), np.zeros((CUSTOMERS, ITEMS))
    for at, s, scores in method(o, asked, [setting], np.arange(CUSTOMERS) if among is None else among):
        assert s == setting
        out[at] = scores
    return out


@pytest.mark.parametrize("worded", [False, True])
@pytest.mark.parametrize("among", [None, np.array([0, 2, 3, 7, 8])])
def test_tifu_knn_is_the_paper_s_sum(baskets_, among, worded):
    orders, o = baskets_
    s = b.Tifu(3, .7, 4, .9, .6, worded)
    v = np.array([vector(x, *s[2:]) for x in orders])
    got, others = scored(b.by_tifu, o, s, among), range(CUSTOMERS) if among is None else among.tolist()
    for u in range(CUSTOMERS):
        near = sorted((math.dist(v[u], v[w]), w) for w in others if w != u)[: s.k]
        np.testing.assert_allclose(got[u], s.alpha * v[u] + (1 - s.alpha) * np.mean([v[w] for _, w in near], 0), atol=1e-12)


@pytest.mark.parametrize("s", [b.Upcf(3, 5, .25), b.Upcf(0, 1, 0), b.Upcf(1, 20, 1)])
def test_up_cf_is_the_paper_s_sum(baskets_, s):
    orders, o = baskets_
    had = [set().union(*x) for x in orders]
    latest = [x[-s.r :] for x in orders]
    got = scored(b.by_upcf, o, s)
    for u in range(CUSTOMERS):
        for i in range(ITEMS):
            want = sum((len(had[u] & had[w]) / (len(had[u]) ** s.alpha * len(had[w]) ** (1 - s.alpha))) ** s.q * sum(i in x for x in latest[w]) / len(latest[w]) for w in range(CUSTOMERS) if w != u)
            assert got[u, i] == pytest.approx(want + sum(i in x for x in latest[u]) / len(latest[u]), rel=1e-9)


def test_the_highest_scores_come_first_and_equals_by_place():
    no = -np.inf
    scores = np.array([[no, 3, 1, 3, 2, 2, 0], [no, no, 5, no, no, no, no], [1, 1, 1, 1, 1, 1, 1]])
    assert b.first(scores, 4).tolist() == [[1, 3, 4, 5], [2, -1, -1, -1], [0, 1, 2, 3]]


# The shops


@pytest.fixture
def rows():
    return sorted(set(orders()), key=lambda r: (r[2], r[0], r[1]))


def test_the_right_items_are_a_plain_count(rows, monkeypatch):
    """Of ten items of any kind, of ten that are new and of the five own ones that come first, by scores with equals and with none, whose places the best sellers of 28 days fill."""
    monkeypatch.setattr(b, "AT_ONCE", 7)
    period = b.Period(rows, T)
    items, before = period.items.tolist(), [r for r in rows if r[2] < T]
    sold = {i: len({u for u, j, t in before if j == i and t >= T - b.SPAN}) for i in items}
    best = sorted((i for i in items if sold[i]), key=lambda i: (-sold[i], i))
    scores = np.random.default_rng(3).integers(0, 4, (len(period.who), len(items))) * (np.random.default_rng(4).random((len(period.who), len(items))) < .1).astype(float)
    fill, seen = period.sellers(28), np.zeros(4, int)
    for a in range(0, len(scores), b.AT_ONCE):
        at = slice(a, a + b.AT_ONCE)
        got = period.rights(at, scores[at], {"all": fill, "new": fill}, list(b.COUNTS))
        for row, s, u in zip(got.tolist(), scores[at].tolist(), period.users[at], strict=True):
            had, bought = {i for v, i, _ in before if v == u}, {i for v, i, t in rows if v == u and T <= t < T + b.SPAN}
            order = [i for x, i in sorted(zip(s, items), key=lambda y: (-y[0], y[1]))]
            by = dict(zip(items, s))
            whole = [i for i in order if by[i]]
            ten = (whole + [i for i in best if i not in whole])[:10]
            new = [i for i in dict.fromkeys(whole + best) if i not in had][:10]
            shelf = [i for i in order if i in had][: b.SHELF]
            assert row == [len(bought & had & set(ten)), len((bought - had) & set(ten)), len(bought & set(new)), len(bought & set(shelf))]
            seen += row
    assert all(seen > 0)


def test_an_order_is_what_a_customer_buys_on_one_day(rows):
    period = b.Period(rows, T)
    names = np.unique([u for u, _, t in rows if t < T]).tolist()
    for k, u in enumerate(names):
        days = sorted({t // b.fresh.DAY for v, _, t in rows if v == u and t < T})
        assert period.orders.n[k] == len(days)
        mine = {(days.index(t // b.fresh.DAY), i) for v, i, t in rows if v == u and t < T}
        of = period.orders.of == k
        assert set(zip(period.orders.place[of].tolist(), period.items[period.orders.item[of]].tolist())) == mine


def small_grid(monkeypatch):
    monkeypatch.setattr(b, "METHODS", {
        "best sellers": (b.Sold, None, (((7, 14), 3, 28),)),
        "TIFU-KNN": (b.Tifu, b.by_tifu, (((3, 9), 1, 27), ((.1, .5), 0, 1), ((3,), 1, 7), ((.9,), None, None), ((.5, .7), .3, 1), ((False,), None, None))),
        "UP-CF": (b.Upcf, b.by_upcf, (((1, 5), None, None), ((1, 5), .5, 20), ((0, .5), None, None))),
    })


def test_the_settings_know_nothing_of_the_judged_days(rows, monkeypatch):
    """Other purchases on the judged days change no setting and change what is right; the same change in the 28 days before moves a setting."""
    small_grid(monkeypatch)
    items = sorted({i for _, i, _ in rows})

    def other(lo, hi):
        rng = np.random.default_rng(1)
        return [(u, items[rng.integers(len(items) // 6)] if lo <= t < hi else i, t) for u, i, t in rows]
    _, right, took, _ = b.rivals(rows, T)
    _, changed, same, _ = b.rivals(other(T, T + b.SPAN), T)
    assert took == same and any((right[m] != changed[m]).any() for m in right)
    assert b.rivals(other(T - b.SPAN, T), T)[2] != took


def test_a_choice_at_an_end_goes_one_step_on(rows, monkeypatch):
    """Of settings whose sums are given: a value at an end of those tried first has the one beyond it tried, for the counts that took it alone, which wins only by more, and a value inside has none."""
    small_grid(monkeypatch)
    asked = []

    def counted(period, method, wanted, fills):
        asked.append({s: set(c) for s, c in wanted.items()})
        return {s: np.tile([0, 2 if s.r == 5 else 1, 5 - abs(s.q - 5), 1], (3, 1)).astype(np.int8) + 20 * (s.q == 20) for s in wanted}
    monkeypatch.setattr(b, "counted", counted)
    took, tried = b.chosen(None, "UP-CF", {})
    assert set(tried) == {(c, s) for c in b.COUNTS for s in asked[0]} and len(asked[0]) == 8
    assert {(s.q, *sorted(c)) for s, c in asked[1].items()} == {(.5, "all", "own"), (20, "new")}
    assert took["new"].q == 20 and took["all"] == b.Upcf(5, 1, 0)


def test_recserve_s_lists_are_the_replay_s(small, monkeypatch):  # noqa: F811
    """What the product finds for a small shop's own customers is what small_lists.py counts for today's ways, whose lists are held to the gateway's."""
    (_, start, _, who), _ = small
    general, few = b.weights_of("uci")
    assert np.allclose(b.weights_of("marketplace")[0], build.OWN_GENERAL, atol=1e-3) and not np.allclose(few, build.OF_SMALL)
    shop = b.sc.Shop([r for r in who["inside"][1] if r[2] < start])
    asked, right, teach, again_ = b.ours(who["inside"][1], start, build.SEED, "uci")
    right = right[b.p.TODAY]
    queries, taught = b.sl.lessons(shop)
    score = b.sl.rankers(queries, {})
    lists = b.sl.answers(shop, asked.users, who["inside"][1], start, score, {b.sl.TODAY: b.sl.owns(b.sl.TODAY, score[b.sl.TODAY], taught, general, {})})
    assert (teach, again_) == (len(queries), build.own_again(taught)) and teach >= build.FEW
    for how, columns in (("own auto", right[:, :2]), ("without own", right[:, 2:3])):
        want = b.sl.c.counted(asked, lists[how, b.sl.TODAY, b.sl.TODAY])[:, :2]
        assert (columns.sum(1) == (want.sum(1) if how == "own auto" else want[:, 1])).all() and columns.any()
    for r, u in enumerate(asked.users):
        mine = [(sum(q[:2] == (u, i) for q in who["inside"][1] if q[2] < start), max(q[2] for q in who["inside"][1] if q[:2] == (u, i) and q[2] < start), i) for i in asked.had[u]]
        shelf = [i for *_, i in sorted(mine, key=lambda x: (-x[0], -x[1], x[2]))][: b.SHELF]
        assert right[r, 3] == len(asked.bought[u].intersection(shelf)) or any(q[2] < start - b.sh.R for q in who["inside"][1] if q[0] == u)


def test_the_table_from_end_to_end(rows, monkeypatch, tmp_path):
    """Two large shops and small ones cut from them, on made-up orders: every step goes on after a stop, and the table marks what the rule marks. A rival that finds far more is ahead for certain in each cell, and the same list as recserve's in none."""
    small_grid(monkeypatch)
    monkeypatch.setattr(b, "FULL", {name: (name,) for name in ("uci", "cosmetics", "X5")})
    monkeypatch.setattr(b, "X5", ("X5",))
    monkeypatch.setattr(b, "SIZES", {40: 3})
    monkeypatch.setattr(b, "SEEDS", (1, 2))
    monkeypatch.setattr(b.sl, "LEAST", 2)
    monkeypatch.setattr(b.sl, "SETS", ())
    monkeypatch.setattr(b, "ProcessPoolExecutor", type("Pool", (Here,), {"map": staticmethod(lambda run, some, chunksize=1: list(map(run, some)))}))
    for name in ("case", "kept_case"):
        monkeypatch.setattr(b, name, lambda *_: b.ba.Case(rows, [T - b.SPAN, T], True, build.BASELINE_ALS))
    monkeypatch.setattr(b.sh, "RESAMPLES", 200)
    monkeypatch.setattr(b.sh, "head", lambda *_: "here")
    b.full(tmp_path, 1)
    b.small_ones(tmp_path, tmp_path, 1)
    made = {path: path.stat().st_mtime_ns for path in tmp_path.glob("*/**/*.npz")}
    assert len(list(tmp_path.glob("full/*.npz"))) == 5 + 9 and len(list(tmp_path.glob("small/*/*.npz"))) == 9
    b.full(tmp_path, 1)
    b.small_ones(tmp_path, tmp_path, 1)
    assert made == {path: path.stat().st_mtime_ns for path in tmp_path.glob("*/**/*.npz")}
    b.table(tmp_path, tmp_path / "out.md", "there")
    before = (tmp_path / "out.md").read_text()

    def give(change, paths=made):
        for path in paths:
            with np.load(path) as f:
                x = {k: f[k] for k in f.files}
            if {"recserve", "UP-CF", b.p.TODAY} & x.keys():
                b.together.save(path, **{k: change(k, v) for k, v in x.items()})
    cells = [line for line in before.splitlines() if line.startswith(("| uci |", "| cosmetics |", "| X5 |"))]
    give(lambda k, v: np.concatenate([np.full_like(v[..., :4], 90), v[..., 4:]], -1) if k.startswith("UP-CF") else v)
    b.table(tmp_path, tmp_path / "all.md", "there")
    text = (tmp_path / "all.md").read_text()
    assert "recserve does not hold" in text and len(cells) >= 3 * 4
    for line in text.splitlines():
        if line in cells:
            raise AssertionError("a cell without the change")
        if line.startswith(("| uci |", "| cosmetics |", "| X5 |")):
            parts = [x.strip() for x in line.split("|")]
            assert parts[11].startswith("**-") and (parts[13].startswith("**-") or parts[2] == "the whole shop")
    b.ways_everywhere(tmp_path, tmp_path, 1)
    b.ways_table(tmp_path, tmp_path / "ways.md")
    said = (tmp_path / "ways.md").read_text()
    assert said.count("| the whole shop |") == 3 * 3 and all(f"## {w}" in said for w in b.COUNTED)
    found = {b.p.TODAY: 1, b.COLUMN: 90, b.CANDIDATES: 1, b.WEIGHT: 0}
    give(lambda k, v: np.concatenate([np.full_like(v[..., :4], found[k]), v[..., 4:]], -1) if k in found else v, list(tmp_path.glob("ways/*/*.npz")))
    b.ways_table(tmp_path, tmp_path / "changed.md")
    parts = {x.split("\n")[0]: x for x in (tmp_path / "changed.md").read_text().split("## ")}
    assert "It passes" in parts[b.COLUMN] and "**-" not in parts[b.COLUMN]
    assert "It is out" in parts[b.CANDIDATES] and "**-" not in parts[b.CANDIDATES]
    assert "It is out" in parts[b.WEIGHT] and parts[b.WEIGHT].count("**-100") == 2 * parts[b.WEIGHT].count("\n| ") - 2
    b.shelf_everywhere(tmp_path, tmp_path, 1)
    kept, seen = {path: dict(np.load(path)) for path in tmp_path.glob("shelf/*/*.npz")}, {}
    for name, (a, c, today) in {"alike": (1, 1, 1), "a": (5, 4, 1), "b": (4, 5, 1), "near": (1100, 1105, 1000), "worse": (0, 0, 1), "late": (5, 4, 1)}.items():
        for path, x in kept.items():
            if "judged 7" in x:
                by = np.array([today, a, *[c] * (len(b.ORDERS) - 2)])
                if name == "b":  # one pair finds far more at uci, and another a little more elsewhere
                    at, more = (5, 45) if "uci" in str(path.relative_to(tmp_path)) else (9, 1)
                    by[at] += more
                after = np.minimum(by, 1) if name == "late" else by  # what the days of the choice show is gone on the judged ones
                b.together.save(path, **{k: np.concatenate([np.tile(after if k.startswith("judged") else by, (*v.shape[:-1], 1)), v[..., len(by) :]], -1) if v.dtype.kind in "iu" and v.ndim else v for k, v in x.items()})
        with monkeypatch.context() as patched:
            whole, cut = b.of_customers, b.small_cells
            patched.setattr(b, "of_customers", lambda *a: todays(whole(*a), today))
            patched.setattr(b, "small_cells", lambda *a: ({cell: todays(x, today) for cell, x in cut(*a)[0].items()}, {}))
            b.shelf_table(tmp_path, tmp_path / f"shelf-{name}.md", "there")
        seen[name] = (tmp_path / f"shelf-{name}.md").read_text()
    assert all(f"**({x}) is taken**" in seen[name] for name, x in (("a", "a"), ("b", "b"), ("near", "a"), ("alike", "a"), ("late", "a")))
    pairs = {line.split(" | ")[0][2:]: line.split(" | ")[5] for line in seen["b"].splitlines() if line.count(" | ") == 7}
    assert b.ORDERS[5] == (np.inf, .5) and b.ORDERS[9] == (112, .2)
    assert pairs["uci"] == "112 days, 0.2" and pairs["cosmetics"] == pairs["X5"] == "never, 0.5"
    assert "**It passes**" in seen["a"] and "+400" in seen["a"] and "**It passes**" in seen["b"] and "the mean gain is +0.0%" in seen["alike"] and "(a) and +300.00% by (b)" in seen["late"] and "the mean gain is +0.0%" in seen["late"]
    assert "**It is out:**" in seen["worse"] and seen["worse"].count("**-100") == len(b.FULL) + len(b.small_cells(tmp_path / "small")[0])
    give(lambda k, v: np.concatenate([np.ones_like(v[..., :4]), v[..., 4:]], -1) if v.ndim and v.shape[-1] in (4, 5) and v.dtype.kind in "iuf" else v)
    b.table(tmp_path, tmp_path / "same.md", "there")
    assert "recserve holds" in (tmp_path / "same.md").read_text() and "**-" not in (tmp_path / "same.md").read_text()


def todays(cell, right):
    """A cell whose recserve has so many right ones among the first five own items."""
    lists, users = cell
    return lists | {"recserve": np.concatenate([lists["recserve"][:, :3], np.full((len(lists["recserve"]), 1), right), lists["recserve"][:, 4:]], 1)}, users


def test_the_shelf_s_orders_are_plain_counts(small, monkeypatch):  # noqa: F811
    """What stands first by the times bought and by list c in one formula, counted in plain loops with an item of fewer than seven customers at the shop's mean share and without sales, and with every item read; and by the score of "auto", which is that of the replay where every item is read, and else made of nothing that is known of an item of fewer than seven."""
    (_, start, _, who), _ = small
    rows = who["inside"][1]
    before = [r for r in rows if r[2] < start]
    shop, reads = b.sc.Shop(before), []
    real = b.own_input
    monkeypatch.setattr(b, "own_input", lambda *a: reads.append(a) or real(*a))
    asked, right, *counts = b.shelves(rows, start, build.SEED, "uci")
    monkeypatch.setattr(b, "own_input", real)
    monkeypatch.setattr(b.p, "NAMED", 5)
    _, lists, *same = b.ours(rows, start, build.SEED, "uci", ("UP-CF", {"new": b.Upcf(5, 5, .5), "all": b.Upcf(5, 5, .5)}))
    assert counts == same and (right[0][:, 0] == lists[b.p.TODAY][:, 3]).all() and (right[0][:, 1] == lists[b.COLUMN][:, 3]).all()
    known = sum(any(v == u and t >= start - b.p.YEAR for v, _, t in before) for u in asked.users)
    assert b.behind([("a", "x", 1), ("a", "y", 2), ("c", "x", 1), ("c", "x", 3)], {"x": 1, "y": 2}).tolist() == [0, 1, 1]
    year, share = start - b.p.YEAR, np.exp(build.bought_again(before, shop.ix))
    items = {}
    for u, i, t in before:
        if t >= year:
            items.setdefault(u, set()).add(i)
    behind = {i: sum(i in some and len(some) > 1 for some in items.values()) for i in shop.ix}
    lines = {i: sum(j == i and t >= start - b.sh.W for _, j, t in before) for i in shop.ix}
    changed = 0
    for least in (b.SEVEN, 0):
        for at, (half, power) in [(0, (np.inf, 0)), *((b.ORDERS.index(x), x) for x in ((28, .3), (np.inf, 1), (7, 0)))]:
            for r, u in enumerate(asked.users):
                mine = {}
                for v, i, t in before:
                    if v == u and t >= year:
                        mine.setdefault(i, []).append(t)
                score = {}
                for i, ts in mine.items():
                    stands = behind[i] >= least
                    score[i] = len(ts) if at == 0 else sum(.5 ** ((start - t) / b.fresh.DAY / half) for t in ts) * share[shop.ix[i] if stands else 0] * (1 + (lines[i] if stands else 0)) ** power
                first_ = sorted(mine, key=lambda i: (-round(score[i], 12), -max(mine[i]), i))[: b.SHELF]
                assert right[least][r, at] == len(asked.bought[u].intersection(first_)), (least, at, u)
        changed += (right[least] != right[b.SEVEN]).any()
    names = {n: i for i, n in shop.ix.items()}
    few = 0
    for x, _, mine, ids, _ in reads[-2 * known : -known]:
        for row, i, read in zip(x, mine.tolist(), ids.tolist()):
            assert read == (i if behind[names[i]] >= b.SEVEN else 0) and (read > 0 or np.count_nonzero(row) <= 1)
            few += read == 0
    assert changed and few and all((ids == mine).all() for _, _, mine, ids, _ in reads[-known:])


@pytest.mark.parametrize("method, setting", [("TIFU-KNN", b.Tifu(5, .5, 3, .9, .7)), ("UP-CF", b.Upcf(5, 5, .5))])
def test_what_of_theirs_goes_in_is_each_customer_s_own(small, monkeypatch, method, setting):  # noqa: F811
    """The neighbours' scores that the ranker and the weights read are those of the customer who is asked for, by the orders before the newest file where they teach; each way changes lists, and today's are the same with them beside it."""
    (_, start, _, who), _ = small
    rows, seen = who["inside"][1], []
    before = [r for r in rows if r[2] < start]
    shop = b.sc.Shop(before)
    real = b.Near.of_next

    def noted(self, n):
        out = real(self, n)
        seen.append((self, self.at - n, out))
        return out
    monkeypatch.setattr(b.Near, "of_next", noted)
    monkeypatch.setattr(b.p, "NAMED", 5)
    learned, lessons_of = [], b.p.lessons_of
    monkeypatch.setattr(b.p, "lessons_of", lambda *a: learned.append(lessons_of(*a)) or learned[-1])
    _, right, *counts = b.ours(rows, start, build.SEED, "uci", (method, {"new": setting, "all": setting}))
    asked, alone, *same = b.ours(rows, start, build.SEED, "uci")
    assert counts == same and (right[b.p.TODAY] == alone[b.p.TODAY]).all()
    assert all((right[w] != right[b.p.TODAY]).any() for w in (b.COLUMN, b.CANDIDATES, b.WEIGHT))
    lines, stood, column = {True: shop.train, False: before}, set(), b.p.names([*b.sl.SOME.tables, "near"], b.sl.SOME.reading).index("sum of near")
    assert all(near.at == len(near.who) for near, *_ in seen)
    for near, first_, out in seen:
        teaches = near.orders.of.size == len({(u, i, t // b.fresh.DAY) for u, i, t in shop.train})
        stood.add((teaches, near.new))
        names, items, *_, o = b.orders_of(lines[teaches])
        (_, _, scores), = b.METHODS[method][1](o, near.who[first_ : first_ + out.shape[0]], [setting], np.arange(len(names)))
        for r, u in enumerate(near.who[first_ : first_ + out.shape[0]].tolist()):
            had = {i for v, i, _ in lines[teaches] if v == names[u]}
            assert {i: x for i, x in zip(items.tolist(), scores[r]) if x and (i in had) != near.new} == pytest.approx({i: out[r, shop.ix[i]] for i in items.tolist() if out[r, shop.ix[i]]})
            for q in learned[0] if teaches and near.new else ():
                if q.key[0] == names[u]:
                    assert q.x[:, column] == pytest.approx(np.log1p(out[r, q.ids].toarray().ravel()), rel=1e-5)
    assert len(stood) == 4
