"""own_lists.py: what it says of an item comes from the rows before the request, each purchase once, and its lists are those of a plain loop."""

import types
from unittest import mock

import build  # noqa: F401  first: it limits BLAS to one thread before numpy loads
import fresh
import own_lists as o
import rankers_posthoc
import shops
import shops_systems
from test_bundle_age import shop

import numpy as np
import pytest
import scipy.sparse as sp

DAY = fresh.DAY


@pytest.fixture(scope="module")
def world():
    rows = [r for k, r in enumerate(shop(np.random.default_rng(8))) if int(r[0][1:]) % 2 or k % 12 == 0]  # half of the customers buy little
    rows += [(u, i, ts + d * DAY) for d in (9, 30) for u, i, ts in rows[::4]]  # bought again
    return sorted(set(rows), key=lambda r: (r[2], r[0], r[1])), sorted(t for *_, t in rows)[len(rows) * 3 // 4]


def test_the_repurchase_share_reads_no_judged_day_and_counts_an_order_once():
    T = 100 * DAY
    rows = [("u", "a", 1 * DAY), ("u", "a", 5 * DAY), ("v", "a", 2 * DAY), ("v", "a", 2 * DAY), ("w", "a", 3 * DAY), ("w", "b", 3 * DAY)]
    judged = [("v", "a", T), ("w", "a", T + DAY), ("w", "b", T + 2 * DAY), ("x", "b", T)]
    shop_s = 1 / 4  # of the four pairs of a customer and an item u bought a at two moments; v had two lines at one
    for later in ([], judged):
        own = o.Own(rows + later, T)
        assert own.items.tolist() == ["a", "b"]
        assert np.allclose(own.share, [(1 + 10 * shop_s) / (3 + 10), (0 + 10 * shop_s) / (1 + 10)])
        assert own.n[own.of == own.at["v"]].tolist() == [1]
    assert o.Own(rows + judged, T + o.SPAN).share[0] > own.share[0]  # they count once they are past


def plain(rows, T, how, asked):
    """The lists by the definitions, one customer and one item at a time."""
    past = {r for r in rows if r[2] < T}
    who, when = {}, {}
    for u, i, t in past:
        who.setdefault(i, set()).add(u)
        when.setdefault((u, i), []).append(t)
    twice = {i: sum(len(when[u, i]) > 1 for u in us) for i, us in who.items()}
    whole = sum(twice.values()) / sum(map(len, who.values()))
    sold = {i: sum(max(when[u, i]) >= T - 14 * DAY for u in us) for i, us in who.items()}
    sellers = sorted((i for i in who if sold[i]), key=lambda i: (-sold[i], i))
    out = []
    for u in asked:
        def score(i):
            t = when[u, i]
            share = (twice[i] + 10 * whole) / (len(who[i]) + 10)
            if how == "a":
                return len(t), sold[i], max(t)
            if how == "b":
                return round(len(t) * share, 12), sold[i], max(t)
            half, power = how
            return round(sum(.5 ** ((T - x) / DAY / half) for x in t) * share * (1 + sold[i]) ** power, 12), sold[i], max(t)
        mine = sorted(sorted(i for v, i in when if v == u), key=score, reverse=True)[:10]
        out.append(mine + [i for i in sellers if i not in mine][: 10 - len(mine)])
    return out


def test_the_lists_are_those_of_a_plain_loop(world):
    rows, T = world
    own, asked = o.Own(rows, T), o.Asked(rows, T)
    assert len(asked.users) > 20
    n = own.ties(asked.users)[:, 0]
    assert (n > 10).any() and (n < 10).any()
    known = [r for r in rows if r[2] < T]
    sellers = shops_systems.best_sellers(shops.Input(None, T, known, []))
    assert own.sellers == sellers[:20]
    most = rankers_posthoc.bought_most(known, T, sellers, shops_systems.filled)
    assert own.lists("most", asked.users) == [most[u] for u in asked.users]
    for how in ("a", "b", (28, .3), (np.inf, 1)):
        assert own.lists(how, asked.users) == plain(rows, T, how, asked.users)


def test_a_tie_is_between_the_tenth_and_the_eleventh():
    items = [f"i{k:02d}" for k in range(11)]
    once = [(u, i, k) for u in "uvw" for k, i in enumerate(items) if u != "w" or k < 10]
    own = o.Own(once + [("v", i, 50) for i in items[:10]], DAY)
    assert own.ties(["u", "v", "w"]).tolist() == [[11, 1], [11, 0], [10, 0]]


def test_the_choice_reads_no_judged_day(world):
    rows, T = world
    got = o.chosen(rows, T)
    assert got == o.chosen([r for r in rows if r[2] < T], T)
    before = o.Asked([r for r in rows if r[2] < T], T - o.SPAN)
    own = o.Own(rows, T - o.SPAN)
    assert got[2]["b"] == before.right(own.lists("b", before.users)).sum() / len(before.users)
    assert got[2][got[0]] == max(got[2].values()) and got[1] in o.GRID and "b" not in o.GRID and (np.inf, 0) not in o.GRID


def test_a_list_must_hold_ten_items_that_can_be_shown(world):
    rows, T = world
    asked = o.Asked(rows, T)
    lists = o.Own(rows, T).lists("b", asked.users)
    right = asked.right(lists)
    u = asked.users[0]
    assert right[0].sum() == len(set(lists[0]) & asked.bought[u]) and right[0, 1] == len(set(lists[0]) & asked.bought[u] - asked.had[u])
    for wrong in (["never sold", *lists[0][1:]], lists[0][:9], [lists[0][1], *lists[0][1:]]):
        with pytest.raises(SystemExit):
            asked.right([wrong, *lists[1:]])


def test_new_items_alone(world):
    rows, T = world
    asked = o.Asked(rows, T)
    known = [r for r in rows if r[2] < T]
    sellers = shops_systems.best_sellers(shops.Input(None, T, known, []))
    lists = o.unseen(rows, T, asked, "best sellers")
    assert lists == [[i for i in sellers if i not in asked.had[u]][:10] for u in asked.users]
    assert any(items != sellers[:10] for items in lists) and lists == o.unseen(known, T, asked, "best sellers")  # nothing of the judged days
    for items in (lists, o.unseen(rows, T, asked, 1)):
        right = asked.right(items)
        assert not right[:, 0].any() and right[:, 1].any()


@pytest.mark.parametrize("k, b", [(5, 0), (12, 0), (20, .8)])
def test_the_neighbours_of_some_items_are_implicit_s(k, b):
    """The same of equals too, of which customers who bought as many items each make many; the items that nobody asks for have none."""
    m = sp.csr_matrix(np.random.default_rng(k).permuted(np.tile(np.arange(40) < 6, (90, 1)), axis=1).astype(np.float32))
    of = np.arange(40) % 7 > 0
    whole, some = o.bm25(m, k, 1.2, b).similarity, o.bm25(m, k, 1.2, b, np.repeat(np.flatnonzero(of), 2)).similarity
    assert all(np.array_equal(getattr(some[of], x), getattr(whole[of], x)) for x in ("indptr", "indices", "data"))  # in the same order
    assert not some[~of].nnz and (np.diff(some[of].indptr) == k).any()


def test_bm25_with_more_settings(world, tmp_path, monkeypatch):
    rows, T = world
    asked = o.Asked(rows, T)
    x = shops.Input(None, T, [r for r in rows if r[2] < T], asked.users)
    for n in (6, *o.WIDER):
        lists = o.unseen(rows, T, asked, n, True)
        k, *more = (shops_systems.BM25 | o.WIDER)[n]
        with mock.patch.dict(shops_systems.BM25, {n: (k or len(asked.known), *more)}):  # every neighbour, by implicit's own fit
            want = shops_systems.bm25(x, n, 1, None, True)[n]
        assert lists == [want[u] for u in asked.users]
        assert asked.right(lists)[:, 0].any() and not asked.right(o.unseen(rows, T, asked, n))[:, 0].any()
    got = asked.right(o.unseen(rows, T, asked, 8, True))
    monkeypatch.setattr(o.again, "case", lambda *a: types.SimpleNamespace(rows=rows, starts=[T]))
    for _ in range(2):  # counted, then read
        kept = o.tried((tmp_path, "X5", 0, True, [6, 8]))
        assert list(kept) == [6, 8] and (kept[8] == got).all()
        monkeypatch.setattr(o, "unseen", None)
    assert sorted(shops_systems.BM25) == [1, 2, 3, 4, 5, 6]
    assert o.picked({1: 3, 2: 5, 3: 5}, (1, 2, 3)) == 2 and o.picked({1: 3, 2: 5, 3: 5}, (1,)) == 1


def test_best_sellers_by_days(world):
    rows, T = world
    asked = o.Asked(rows, T)
    assert o.bestsellers(rows, T, asked, 14) == o.unseen(rows, T, asked, "best sellers")
    week = o.bestsellers(rows, T, asked, 7)
    assert week != o.bestsellers(rows, T, asked, 14) and week == o.unseen([r for r in rows if not T - 14 * DAY <= r[2] < T - 7 * DAY], T, types.SimpleNamespace(users=asked.users, had=asked.had), "best sellers")


def test_the_places_that_bm25_leaves(world):
    rows, T = world
    asked = o.Asked(rows, T)
    known = [r for r in rows if r[2] < T]
    top = shops_systems.best_sellers(shops.Input(None, T, known, []))[:10]
    assert o.bestsellers(rows, T, asked, 14, True) == [top] * len(asked.users)
    for again_ in (True, False):
        own = o.alone(rows, T, asked, 25, again_)
        assert any(len(x) < 10 for x in own) and any(own)
        assert o.bestsellers(rows, T, asked, 14, again_, own) == o.unseen(rows, T, asked, 25, again_)
    assert {k: (shops_systems.BM25 | o.WIDER)[n] for k, (n, _) in o.TAKEN.items()} == {("X5", True): (2, 100, 0), ("X5", False): (10, 0, 0), ("Ta-Feng", True): (200, 1.2, .2), ("Ta-Feng", False): (None, 1.2, .1)}


def test_the_rule_for_the_days():
    def rule(*periods):
        took, tried = o.windows(lambda d: [p.get(d, 0) for p in periods])
        return took, list(tried)
    assert rule({7: 5, 28: 4}) == ([7], [3, 7, 14, 28])
    assert rule({7: 5, 14: 5}, {}) == ([14, 14], [3, 7, 14, 28])
    assert rule({3: 5, 2: 6, 1: 4}, {28: 1}) == ([2, 28], [1, 2, 3, 7, 14, 28, 56])
    assert rule({d: d for d in o.DAYS}) == ([1095], [3, 7, 14, 28, 56, 112, 224, 448, 1095])
