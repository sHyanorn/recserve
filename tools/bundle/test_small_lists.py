"""small_lists.py: what it teaches and asks is what small_column.py's replay does, which is held to the gateways, and what stands below a right item is counted by hand."""

import build  # first: it limits BLAS to one thread before numpy loads
import small_column as sc
import small_lists as s
from test_own_auto import T, orders, the_builder_s_seed  # noqa: F401
from test_small_column import small  # noqa: F401

import gzip
import json

import numpy as np
import pytest


def test_the_lists_are_the_replay_s(small):  # noqa: F811
    """The ranker and the weights of own items taught by lessons order what requests gives as small_column.py's do, for the shop's own customers and for others."""
    (_, start, export, who), _ = small
    shop = sc.Shop(export)
    rankers, own, *_ = sc.taught(shop, (build.PARTNERS,))
    queries, taught = s.lessons(shop)
    n = len(s.FEATURES)
    graph, _ = build.train_ranker(queries, n, False)
    score, weights, names = s.p.scorer(graph), build.own_weights(taught, build.unseen_scores(taught, n, False), build.OWN_GENERAL), [None, *shop.ix]
    side = f"{sc.column(build.PARTNERS)}, the share"
    for users, theirs in who.values():
        rows = [r for r in theirs if r[2] < start]
        want = sc.lists(shop, rows, [(u, start) for u in users], rankers, own, (build.PARTNERS,))
        got = list(s.requests(shop, rows, users, start))
        assert len(users) - 1 <= len(got) <= len(users)  # one of the others bought last over a year ago
        for r, ids, x, mine, own_x in got:
            new, auto = want[sc.NEW, sc.column(build.PARTNERS)][r], want[sc.AUTO, side][r]
            marks = np.append(score(x), build.own_scores(weights, own_x))
            assert [names[i] for i in s.p.ten(marks[: len(ids)], ids) if i] == new
            assert {names[i] for i in s.p.ten(marks, np.append(ids, mine)) if i} == set(auto)


def test_what_stands_below_a_right_item():
    """Of four others an item with two lower ones and an equal stands above 2.5, and by a column that says nothing above half."""
    columns = np.array([[3, 1], [1, 1], [3, 1], [2, 1], [9, 1]], float)
    assert s.below(columns, np.array([True, False, False, False, True])).tolist() == [[2.5 / 4, .5], [1, .5]]
    assert s.below(columns, np.zeros(5, bool)).shape == (0, 2)


def test_each_way_shows_what_it_says(small):  # noqa: F811
    """Below its border the simple list's order shows own items first, by the times bought and then the sales of 14 days, and new ones by these sales; placed by today's line the own items that are shown come in that order too, and fewer of them; the weights of small shops stand in own.npy as they were given, times one number, whatever the shop's lessons say. At its border a way is today's."""
    (_, start, export, who), _ = small
    shop, general = sc.Shop(export), np.array(build.OWN_GENERAL)
    queries, taught = s.lessons(shop)
    n, m = len(queries), build.own_again(taught)
    assert n > 2 and m > 2
    row, own_row = np.array(build.GENERAL)[::-1], general[::-1]
    scorers = s.rankers(queries, {n: row, n + 1: row})
    assert set(scorers) == {s.TODAY, (s.ORDER, n + 1), (s.SMALL, n + 1)}
    own = {way: s.owns(way, score, taught, general, {m: own_row, m + 1: own_row}) for way, score in scorers.items()}
    assert all(set(x) == {s.TODAY, (s.ORDER, m + 1), (s.PLACED, m + 1), (s.SMALL, m + 1)} for x in own.values())
    for x in own.values():
        w = x[s.SMALL, m + 1][:-1]
        np.testing.assert_allclose(w / w[-1], own_row / own_row[-1], rtol=1e-5)
    np.testing.assert_allclose(scorers[s.SMALL, n + 1](np.eye(len(row), dtype=np.float32)), row, rtol=1e-6)
    users, theirs = who["inside"]
    ranker = scorers[s.TODAY]
    scorers[s.TODAY] = lambda x: 3 + ranker(x)  # so that new items stand among the own ones
    placed = s.answers(shop, users, theirs, start, scorers, own)
    scorers[s.TODAY] = lambda x: 200 + ranker(x)  # a ranker whose scores run high
    lists = s.answers(shop, users, theirs, start, scorers, own)
    sales, bought = {}, {}
    for u, i, t in export:
        if t >= start - s.p.YEAR:  # what a gateway still knows
            bought.setdefault(u, []).append(i)
        if t >= start - s.sh.W:
            sales[i] = sales.get(i, 0) + 1
    parted = fewer = equal = 0
    for r, u in enumerate(users):
        if u not in bought:
            continue  # the others get the best sellers
        mine = [(bought[u].count(i), sales.get(i, 0)) for i in set(bought[u])]
        shown = lists["own auto", s.TODAY, (s.ORDER, m + 1)][r]
        had = [i for i in shown if i in bought[u]]
        assert shown[: len(had)] == had and [(bought[u].count(i), sales.get(i, 0)) for i in had] == sorted(mine, reverse=True)[:10]
        some = [i for i in placed["own auto", s.TODAY, (s.PLACED, m + 1)][r] if i in bought[u]]
        latest = {i: max(t for v, j, t in export if (v, j) == (u, i)) for i in set(bought[u])}
        assert some == sorted(latest, key=lambda i: (-bought[u].count(i), -sales.get(i, 0), -latest[i], shop.ix[i]))[: len(some)]
        equal += len({(bought[u].count(i), sales.get(i, 0)) for i in some}) < len(some)
        fewer += len(some) < len(had)
        new = [sales.get(i, 0) for i in lists["without own", (s.ORDER, n + 1), s.TODAY][r]]
        assert new == sorted((k for i, k in sales.items() if i not in bought[u]), reverse=True)[:10]
        parted += len(set(new)) > 1 and len(had) > 0
    assert parted and fewer and equal


def made(source, group, n, **over):
    """n shops of a cell in which every list finds 50 own items and 50 new ones for 100 requests, but for those that over names, which are functions of the shop's number."""
    names = [f"own auto/{k}" for k in s.PLACES["own"][1]] + [f"without own/{k}" for k in s.PLACES["new"][1]] + [f"{how}/{new}/{own}" for how in ("own auto", "without own") for new, own in ((s.TODAY, s.TODAY), ("new way", s.TODAY), (s.TODAY, "own way"))]
    return [(source, group, {f"{w}/{k}": np.array([*over.get(f"{w}/{k}", lambda _: (50, 50))(at), 0, 100], float) for k in names for w in ("inside", "asked")} | {"again": 5, "teach": 3}) for at in range(n)]


def test_a_way_is_refused_for_a_certain_loss_of_its_size_alone(monkeypatch):
    """1% with "auto" in one cell, over any list and over today's; not 0.97%, and not a loss that hangs on one shop. Without own it takes 2%, as it does for the new items beside list a's. No gain over today's with 1 to 9 refuses too."""
    monkeypatch.setattr(s, "named", lambda way: way)

    def why(place="own", **over):
        shops = made("uci", "1 to 9", 30, **{"inside/own auto/today's/own way": lambda _: (52, 50), "inside/without own/new way/today's": lambda _: (0, 52)} | over)
        cells = {("uci", "1 to 9"): [x for *_, x in shops]}
        return s.judged(cells, cells, place, s.TODAY if place == "own" else "new way", "own way" if place == "own" else s.TODAY)[1]
    assert why() == why("new") == []
    assert why(**{"inside/own auto/list c": lambda _: (53, 50)}) == []  # 0.97% fewer
    assert len(why(**{"inside/own auto/list c": lambda _: (54, 50)})) == 2  # in the cell and at the mean
    assert why(**{"inside/own auto/list c": lambda at: (52 + 60 * (at == 0), 50)}) == []  # one shop alone has it
    assert len(why(**{"asked/own auto/today's/own way": lambda _: (48, 50)})) == 2
    assert len(why(**{"inside/own auto/list a": lambda _: (40, 60)})) == 1  # the new items, at the mean alone
    assert why(**{"inside/own auto/today's/own way": lambda _: (50, 50)}) == ["no gain over today's, the mean of those read before, 1 to 9: +0.0%"]
    assert why("new", **{"inside/without own/BM25": lambda _: (0, 53)}) == []  # 1.9%
    assert len(why("new", **{"inside/without own/BM25": lambda _: (0, 54)})) == 2


def test_beside_a_simple_list_a_cell_has_the_shops_in_which_a_way_acts():
    """Of 40 shops a way acts in 29: it stands beside no simple list. One more, and those 30 do, and the 11 others, who lose to every list by today's ranker, are not among them. Beside today's all stand."""
    shops = [(source, group, x | {"teach": 3 if k < 29 else 9}) for k, (source, group, x) in enumerate(made("X5", "10 to 49", 40))]
    assert s.cells_of(shops, "new", 5, acting=True) == {} and len(s.cells_of(shops, "new", 5)["X5", "10 to 49"]) == 40
    shops[29][2]["teach"] = 4
    (some,) = s.cells_of(shops, "new", 5, acting=True).values()
    assert len(some) == 30 and all(x["teach"] < 5 for x in some)
    assert s.cells_of(shops, "new", 3) == {}


@pytest.mark.parametrize("other, taken", [((60, 50), s.SMALL), ((55, 45), s.ORDER), ((45, 55), s.SMALL)])
def test_which_of_two_ways_is_taken(monkeypatch, other, taken):
    """Two ways pass at both borders. For each the border that finds more stands. The way that finds more for certain is taken. Of two that find as many it is for own items the one with more right new items, and for new items the one with less code."""
    monkeypatch.setattr(s, "named", lambda way: way if way == s.TODAY else f"{way[0]} {way[1]}")
    shops = made("uci", "1 to 9", 30) + made("megamarket", "1 to 9", 30)
    for *_, x in shops:
        for (name, border), right in {(s.ORDER, 10): (55 - (other[0] == 45) * 5, 45 + (other[0] == 45) * 5), (s.ORDER, 50): (52, 45), (s.SMALL, 10): other, (s.SMALL, 50): (50, 45)}.items():
            x[f"inside/own auto/{s.TODAY}/{name} {border}"] = np.array([*right, 0, 100.])
        for name, right in ((s.ORDER, 60), (s.SMALL, sum(other) - 40)):
            x[f"inside/own auto/{name} 5/{s.TODAY}"] = x[f"inside/without own/{name} 5/{s.TODAY}"] = np.array([0, right, 0, 100.])
    assert s.taken("own", {(name, border): ({}, []) for name in (s.ORDER, s.SMALL) for border in (10, 50)}, shops) == (taken, 10)
    assert s.taken("own", {(s.ORDER, 50): ({}, []), (s.SMALL, 10): ({}, ["refused"])}, shops) == (s.ORDER, 50)
    assert s.taken("new", {(name, 5): ({}, []) for name in (s.ORDER, s.SMALL)}, shops) == (s.SMALL if sum(other) == 110 else s.ORDER, 5)
    assert s.taken("new", {(s.ORDER, 5): ({}, ["refused"])}, shops) is None


def test_the_check_asks_nobody_whom_the_judged_shops_had(monkeypatch, tmp_path):
    """The customers of the check's shops stand in no shop that candidate.py cuts from the same lines, in none of the others and not among those whom a shop is asked for beside its own; a shop has bought before its period, and the others buy in it."""
    rows = [r for r in orders() if r[0][-1] not in "048" or r[2] < T - s.ba.SPAN]  # some never come back
    lines, starts = s.shape.lines_of(rows), [T - s.ba.SPAN, T]
    monkeypatch.setitem(s.c.SMALL, "made", ((5, 3),))
    monkeypatch.setitem(s.CHECK, "made", ((5, 3), (4, 1)))
    monkeypatch.setattr(s, "OTHERS", 2)
    monkeypatch.setattr(build, "GOLDEN_CASES", 0)
    monkeypatch.setattr(s.shape, "whole_set", lambda *_: (lines, starts))
    s.c.cut(tmp_path, "made", lines, starts, s.c.SMALL["made"])
    judged = [set(json.loads(gzip.open(path, "rt").read())["mine"]) for path in tmp_path.glob("small/made/*/orders.json.gz")]
    assert len(judged) == 6 and all(len(x) == 5 for x in judged)
    s.lay("made", tmp_path)
    mine, first, last = [set(lines.users[x].tolist()) for _, _, x, _ in s.LAID["shops"]], {}, {}
    for u, _, t in rows:
        first.setdefault(u, t)
        last[u] = t
    assert [len(x) for x in mine] == [5, 5, 5, 4] * 2 and len(set().union(*mine, *judged)) == 68
    for (_, start, _, others), x in zip(s.LAID["shops"], mine):
        assert all(first[u] < start for u in x) and all(last[u] >= start for u in lines.users[others]) and not set().union(*mine) & set(lines.users[others].tolist())


def test_the_check_asks_the_chosen_ways_and_counts_them(monkeypatch, tmp_path):
    """A shop of the check, cut from 90 customers whose orders are made up, is asked for its own customers who come back and for the others that lay names, by today's and the two chosen ways alone; its table says of each place whether the way may go in."""
    lines = s.shape.lines_of(orders())
    monkeypatch.setattr(s, "LAID", {})
    monkeypatch.setitem(s.c.SMALL, "marketplace", ((5, 1),))
    monkeypatch.setitem(s.c.SMALL, "megamarket", ((5, 1),))
    monkeypatch.setattr(s, "CHECK", {name: ((30, 1),) for name in s.SETS})
    monkeypatch.setattr(s, "OTHERS", 8)
    monkeypatch.setattr(s.cells_of, "__defaults__", (1, False))  # one shop is a cell
    monkeypatch.setattr(build, "GOLDEN_CASES", 5)
    monkeypatch.setattr(s.shape, "whole_set", lambda *_: (lines, [T]))
    monkeypatch.setattr(s.sh, "RESAMPLES", 50)
    chosen = {"ways": {"own": [s.ORDER, 50], "new": [s.SMALL, 100]}, "weights": {"own 50": build.OWN_GENERAL, "new 100": build.GENERAL}}
    (tmp_path / "small-lists-asked").mkdir()
    (tmp_path / "small-lists-asked/chosen.json").write_text(json.dumps(chosen))
    s.check(tmp_path, tmp_path, tmp_path / "check.md", 1)
    bought = {u for u, _, t in orders() if t >= T}
    for name in s.SETS:
        (_, _, mine, others), = s.LAID["shops"]
        with np.load(tmp_path / f"small-lists-check/{name}/30-0-0.npz") as f:
            pairs = {k.removeprefix("inside/own auto/") for k in f.files if k.startswith("inside/own auto/") and k.count("/") == 3}
            assert pairs == {f"{new}/{own}" for new in (s.TODAY, f"{s.SMALL}, below 100") for own in (s.TODAY, f"{s.ORDER}, below 50")}
            assert f[f"inside/own auto/{s.TODAY}/{s.TODAY}"][3] == len(set(lines.users[mine].tolist()) & bought) and f[f"asked/own auto/{s.TODAY}/{s.TODAY}"][3] == len(others) == 8
    text = (tmp_path / "check.md").read_text()
    assert "## New items, without `own`" in text and "## With `own` \"auto\", the way of own items beside" in text and "By the rule" in text


def test_a_shop_of_the_check_and_the_others_name_an_item_alike(monkeypatch, tmp_path):
    """Items get new names before a list is made. Each item of the lines that a shop's own customers and the others have was bought at the same moments by the same customers under its new name, whoever of the two bought it."""
    lines, asked = s.shape.lines_of(orders()), {}
    monkeypatch.setattr(s, "LAID", {})
    monkeypatch.setitem(s.c.SMALL, "made", ((5, 1),))
    monkeypatch.setitem(s.CHECK, "made", ((30, 1),))
    monkeypatch.setattr(s, "OTHERS", 8)
    monkeypatch.setattr(build, "GOLDEN_CASES", 5)
    monkeypatch.setattr(s.shape, "whole_set", lambda *_: (lines, [T]))
    monkeypatch.setattr(s, "ask", lambda b, who, *_: asked.update(who) or {})
    s.lay("made", tmp_path)
    s.checked((0, tmp_path, {}, {}))

    def moments(rows):
        found = {}
        for u, i, t in rows:
            found.setdefault(i, set()).add((u, t))
        return sorted(map(sorted, found.values()))
    (_, _, mine, others), = s.LAID["shops"]
    known = {u for some in (mine, others) for u in lines.users[some].tolist()}
    there = [r for r in orders() if r[0] in known and r[2] >= T - s.ba.EXPORT]
    assert moments(asked["inside"][1] + asked["asked"][1]) == moments(there)
    shared = {i for u, i, _ in asked["inside"][1]} & {i for u, i, _ in asked["asked"][1]}
    assert len(shared) > 10


def test_a_thinned_source_has_so_many_who_buy_an_item_again(monkeypatch, tmp_path):
    """With 0 no customer has an item twice, before the period or in it, and each keeps their first purchase of every item. With a half some still buy again and have all of their lines."""
    monkeypatch.setattr(s, "orders_of", lambda *_: (orders(), [T]))
    s.thinned.cache_clear()
    began, twice = {}, set()
    for u, i, t in orders():
        if t >= T - s.ba.EXPORT:
            twice |= {u} if began.setdefault((u, i), t) != t else set()
    start, none = s.thinned("made", 0, 0, tmp_path)
    assert start == T and all(len({i for _, i, _ in some}) == len(some) for some in none.values())
    assert {(u, i): t for some in none.values() for u, i, t in some} == {k: t for k, t in began.items() if k[0] in none}
    _, half = s.thinned("made", 0, .5, tmp_path)
    again = {u for u, some in half.items() if len({i for _, i, _ in some}) < len(some)}
    assert again and again < twice & half.keys() and all(half[u] == [r for r in orders() if r[0] == u and r[2] >= T - s.ba.EXPORT] for u in again)
    s.thinned.cache_clear()


def shops_beside(n, **over):
    """n shops in which either way finds 50 own items and 50 new ones for 100 requests, but for those that over names."""
    names = [f"{w}/{name}" for w in ("inside", "asked", "many") for name in ("0.6.0", "today's", "placed", "list a")]
    return [{k: np.array([*over.get(k, lambda _: (50, 50))(at), 0, 100], float) for k in names} | {"again": 5, "teach": 20} for at in range(n)]


def test_what_refuses_the_placed_way():
    """A loss of 1% against 0.6.0's way for own items in one cell, for own customers or others; not 0.97%, not a loss that hangs on one shop, and none against list a. And a cell that has to gain and does not for certain."""
    cell = ("megamarket", "1 to 9")

    def why(certain=(), **over):
        return s.placed_table({cell: shops_beside(30, **over)}, certain)[0]
    assert why() == why(**{"inside/list a": lambda _: (60, 50), "many/placed": lambda _: (40, 50), "inside/0.6.0": lambda _: (60, 50)}) == []
    assert why(**{"inside/today's": lambda _: (53, 50)}) == ["megamarket, 1 to 9: -2.9% (-2.9% to -2.9%)", "the mean of the two marketplaces, 1 to 9: -2.9% (-2.9% to -2.9%)"]
    assert len(why(**{"asked/placed": lambda _: (50, 49)})) == 2 and why(**{"inside/today's": lambda _: (50.9, 50)}) == []
    assert why(**{"inside/today's": lambda at: (50 + 90 * (at == 0), 50)}) == []
    assert why([cell]) == ["no gain for certain, megamarket, 1 to 9: +0.0% (+0.0% to +0.0%)"] and why([cell], **{"inside/placed": lambda _: (51, 50)}) == []


def test_the_placed_way_is_asked_for_beside_0_6_0_s(monkeypatch, tmp_path):
    """At a made shop and at one of the check each customer who comes back is asked by either way and by list a, and those with ten own items or more once more by themselves. The table has the made shops and the check's apart."""
    lines = s.shape.lines_of(orders())
    monkeypatch.setattr(s, "LAID", {})
    monkeypatch.setitem(s.c.SMALL, "marketplace", ((5, 1),))
    monkeypatch.setitem(s.c.SMALL, "megamarket", ((5, 1),))
    for name, value in {"CHECK": {name: ((30, 1),) for name in s.SETS}, "OTHERS": 8, "LEAST": 1, "SHARES": (0, 1), "TEACHING": ((5, 30),), "EACH": 1, "orders_of": lambda *_: (orders(), [T])}.items():
        monkeypatch.setattr(s, name, value)
    monkeypatch.setattr(build, "GOLDEN_CASES", 5)
    monkeypatch.setattr(s.shape, "whole_set", lambda *_: (lines, [T]))
    monkeypatch.setattr(s.sh, "RESAMPLES", 50)
    monkeypatch.setattr(s.ss, "group_of", lambda again: "1 to 9")
    s.thinned.cache_clear()
    s.placed(tmp_path, tmp_path, tmp_path / "placed.md", 1, {source: np.array(build.OF_SMALL) for source in ("uci", "electronics", "cosmetics", "X5")})
    s.thinned.cache_clear()
    had, bought = ({u: {i for v, i, t in orders() if v == u and (T - s.ba.EXPORT <= t < T) == before and t >= T - s.ba.EXPORT} for u in {u for u, *_ in orders()}} for before in (True, False))
    (_, _, mine, _), = s.LAID["shops"]
    mine = [u for u in lines.users[mine].tolist() if bought[u] and had[u]]
    with np.load(tmp_path / "small-lists-placed/megamarket/30-0-0.npz") as f:
        assert {k: f[k][3] for k in f.files if k.startswith(("inside", "many"))} == {f"{w}/{name}": n for w, n in (("inside", len(mine)), ("many", sum(len(had[u]) >= 10 for u in mine))) for name in ("0.6.0", "today's", "placed", "list a")}
        right = s.ol.Own([r for r in orders() if r[0] in mine], T).lists("a", mine)
        assert f["inside/list a"][:2].sum() == sum(len(bought[u] & set(x)) for u, x in zip(mine, right)) > 0
    text = (tmp_path / "placed.md").read_text()
    assert "| uci | 5 to 30 teach, 0% |" in text.split("## The shops of the check")[0] and "| megamarket | " in text.split("## The shops of the check")[1] and "The placed way " in text


@pytest.mark.parametrize("market, new, both, stay", [
    ("here", (30, 60), (50, 50), True), ("here", (60, 30), (50, 50), False), ("here", (50, 50), (50, 50), False), ("here", (30, 60), (60, 30), False), (s.PUBLIC, (30, 60), (50, 50), False)],
    ids=["more new ones", "fewer", "as many", "more new ones and fewer in all", "more where the weights were taught"])
def test_whether_the_weights_of_small_shops_stay(market, new, both, stay):
    """Of 100 customers so many have a right item by the shop's own weights, and so many by those of small shops. By D439's line one certain gain keeps the weights, but not one at
    the shops that taught them, if nothing is lost for certain."""
    def shop(new, both):
        return {"same": new[0] == new[1], "users": [[f"u{k}", k < 25, k < new[0], k < new[1], k < both[0], k < both[1]] for k in range(100)]}
    got, text = s.seven_told({market: [("a", shop(new, both))], "there": [("b", shop((50, 50), (50, 50)))]})
    assert got == stay and "| there | 1 | 1 | 100 | 100 | 25.0% | 0.5000 | 0.5000 | +0.0% (+0.0% to +0.0%) | 0.5000 | 0.5000 | +0.0% (+0.0% to +0.0%) |" in text


def test_a_customer_of_several_shops_is_drawn_once():
    """Two customers who stand in 50 shops each say no more than two, so nothing is certain. In the shops of another set they are others."""
    def shops(source):
        return [(source, {"same": False, "users": [["u", True, 0, 1, 0, 1], ["v", True, 1, 1, 1, 1]]})] * 50
    stay, text = s.seven_told({"here": shops("a")})
    assert not stay and "| here | 50 | 0 | 2 | 100 | 100.0% | 0.5000 | 1.0000 |" in text[-1]
    assert "| here | 100 | 0 | 4 | 200 |" in s.seven_told({"here": shops("a") + shops("b")})[1][-1]


@pytest.mark.parametrize("teach", [9, 10])
def test_what_is_kept_of_a_shop_under_the_rule_of_seven(monkeypatch, tmp_path, teach):
    """Of a shop that fewer than FEW requests teach, both bundles and what each finds: new items without own, all with it. The customer had "old" and buys "old" and "new". Of one that more teach nothing is kept."""
    rows, made = [("u", "old", T - 1), ("u", "old", T + 1), ("u", "new", T + 2)], []

    def bundle(tree, data, out, category, seed, sets, **_):
        made.append((seed, sets))
        (out / "v").mkdir(parents=True)
        (out / "v/manifest.json").write_text(json.dumps({"build": {"ranker": {"requests": teach}}}))
        return "v"

    @s.contextlib.contextmanager
    def gateway(at, *_):
        yield at.name

    def answer(side, version, path, user_id, k, ts, own=0):
        assert (version, path, user_id, k, ts) == ("v", "/v1/recommend", "u", 10, T)
        return {"items": [{"id": i} for i in ["old", "x", *(["new"] if side == "small" else [])]], "coverage": None if own else {"shards": 2}}
    monkeypatch.setattr(s.ss, "shop_of", lambda *_: (None, T, rows[:1], {"inside": (["u"], rows)}))
    monkeypatch.setattr(s.ss, "known_customers", lambda export: build.GOLDEN_CASES)
    monkeypatch.setattr(s.ba, "split_of", lambda to, *_: to)
    monkeypatch.setattr(s.sh, "bundle", bundle)
    monkeypatch.setattr(s.own, "gateway", gateway)
    monkeypatch.setattr(s.own, "answer", answer)
    s.sevened((("uci", 25, 7), tmp_path, tmp_path / "kept"))
    got = json.loads((tmp_path / "kept/25-7.json").read_text())
    assert got == ({"same": False, "users": [["u", True, 0, 1, 1, 2]]} if teach == 9 else {})
    assert made == [(8, {"FEW": 0}), (8, {})][: 2 if teach == 9 else 1]
