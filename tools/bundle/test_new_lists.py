"""new_lists.py: its lists are those of a plain loop, of the comparison's program and of the stream state, and read nothing from the request on."""

import math
import re
from collections import Counter
from unittest import mock

import build  # noqa: F401  first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import new_lists as n
import shops
import shops_systems
import together
from test_bundle_age import shop

import numpy as np
import pytest

DAY = fresh.DAY
STARTS = [300 * DAY, 300 * DAY + ba.SPAN]


@pytest.fixture(scope="module")
def world():
    rows = shop(np.random.default_rng(6), users=300, items=150)
    rows += [(u, f"i{int(i[1:]) // 2:03d}", ts) for u, i, ts in rows[::9]]  # orders of two lines
    rows = sorted({r for r in rows if r[2] < STARTS[-1] + ba.SPAN}, key=lambda r: (r[2], r[0], r[1]))
    return rows, n.Events(rows, STARTS), sorted({i for _, i, _ in rows})


def test_who_asks_and_what_they_had(world):
    rows, e, items = world
    for q in range(0, len(rows), 7):
        u, _, t = rows[q]
        past = [r for r in rows if r[0] == u and r[2] < t]
        assert [rows[p] for p in e.past(q)] == past
        assert e.asks[q] == any(r[2] >= t - 365 * DAY for r in past)
    assert [rows[q][2] >= STARTS[0] for q in e.requests(1)] == [True] * len(e.requests(1)) and len(e.requests(0))
    assert {rows[q][2] >= STARTS[0] for q in e.requests(0)} == {False}


def test_the_best_sellers_are_the_stream_state_s(world):
    rows, e, items = world
    known = {i for *_, i, _ in rows[e.export(1)]}
    among = np.isin(items, sorted(known))
    assert not among.all()
    asked = e.requests(1)
    for marks, ids in ((among, sorted(known)), (None, items)):
        state = fresh.State(rows, {i: k for k, i in enumerate(ids, 1)})
        for days in (14, 3):
            for q, got in zip(asked.tolist(), n.best_sellers(e, asked, marks, days).tolist()):
                had = {rows[p][1] for p in e.past(q)}
                want = [ids[k - 1] for k in state.best_sellers(rows[q][2], days * DAY, 1000)]
                assert [items[i] for i in got if i >= 0] == [i for i in want if i not in had][:10]


def test_bm25_is_the_comparison_s(world):
    rows, e, items = world
    T = STARTS[0]
    known = [r for r in rows if r[2] < T]
    users = sorted({u for u, *_ in known})
    # A request of every customer at the start itself, where the comparison asks.
    asked = [*known, *((u, items[0], T) for u in users)]
    f = n.Events(sorted(asked, key=lambda r: (r[2], r[0], r[1])), STARTS)
    q = np.arange(len(known), len(asked))
    sellers = n.best_sellers(f, q)
    for setting in n.SETTINGS:
        k, *more = n.SETTINGS[setting]
        with mock.patch.dict(shops_systems.BM25, {setting: (k or len(items), *more)}):  # every neighbour, by implicit's own fit
            want = shops_systems.bm25(shops.Input(None, T, known, users), setting, 1, None, False)[setting]
        near = n.near(f, 1, q, setting)
        with mock.patch.multiple(n, PART=7, MANY=1):  # a few requests at a time, without implicit's own fit, change nothing
            assert np.array_equal(n.near(f, 1, q, setting), near) and len(q) > 14
        for u, got in zip(users, n.filled(near, sellers).tolist()):
            assert [items[i] for i in got if i >= 0] == want[u]


def test_what_a_customer_had_before_the_export_is_left_out_before_the_ten():
    """b was bought by everybody who bought a, and by the one who asks before the export."""
    T, items = 2000 * DAY, [f"x{k:02d}" for k in range(12)]
    rows = [(f"u{k}", i, T - (20 + k) * DAY) for k in range(3) for i in ("a", "b", *items[: 0 if k == 2 else 12])] + [(f"v{k}", f"y{k}", T - 9 * DAY) for k in range(9)]
    rows += [("w", "b", T - 1500 * DAY), ("w", "a", T - 5 * DAY), ("w", "a", T)]
    rows.sort(key=lambda r: (r[2], r[0], r[1]))
    e, names = n.Events(rows, [T, T + ba.SPAN]), sorted({i for _, i, _ in rows})
    got = [names[i] for i in n.near(e, 1, np.array([len(rows) - 1]), 9)[0].tolist() if i >= 0]
    assert len(got) == 10 and set(got) < set(items)


def test_recent_purchases_and_sales_by_hand():
    """Five items, so a customer of two weighs ln 5/3 = 0.511 and one of three ln 5/4 = 0.223.

    a and b: u1 0.261 + u3 0.050 = 0.311, a and c: u2 and u3 0.311, d and e: u4 0.261.
    v had a 30 days before the request and d 1,200 days before it, and three customers bought e in the week before it.
    """
    T = 2000 * DAY
    t = T + 20 * DAY
    old = [("u1", "a"), ("u1", "b"), ("u2", "a"), ("u2", "c"), ("u3", "a"), ("u3", "b"), ("u3", "c"), ("u4", "d"), ("u4", "e")]
    more = [("v", "a", t - 30 * DAY), ("v", "d", t - 1200 * DAY)] + [(f"x{k}", "e", t - (k + 1) * DAY) for k in range(3)] + [("v", "a", t)]

    def lists(old, days=100, k=None):
        rows = sorted([(u, i, T - 50 * DAY - n) for n, (u, i) in enumerate(old)] + more, key=lambda r: (r[2], r[0], r[1]))
        e, names = n.Events(rows, [T, T + ba.SPAN]), sorted({i for _, i, _ in rows})
        got = n.recent(e, n.neighbours(e, T, days, k), np.array([len(rows) - 1]))
        return {way: "".join(names[i] for i in x[0].tolist() if i >= 0) for way, x in got.items()}
    # v's a is of these 100 days too: it makes a customer of one item, which brings no two together.
    got = lists(old)
    assert got[None, None, 0] == "cbe"  # 0.311, 0.311 and 0.261: of equals the higher number
    assert got[None, 7, .5] == got[None, 30, .5] == "ecb"  # e: 0.261 x (1 + 3) ^ 1/2 = 0.522
    assert got[None, 7, 1] == "ecb" and got[30, None, 0] == "cbe"
    assert got[30, 7, 1] == "cbe"  # half of 0.311, and next to nothing of e: d is 40 half-lives old
    assert got[120, 7, .5] == "cbe"  # 0.311 / 2 ^ 1/4 = 0.261, and 0.522 / 2 ^ 10 = 0.001
    # With two neighbours a keeps itself, 0.572, and c, and d keeps itself and e.
    assert lists(old, k=2)[None, None, 0] == "ce"
    # Bought twice b weighs 2 x 2.2 / 3.2 = 1.375 times as much for u1: 0.359 + 0.050.
    assert lists([*old, ("u1", "b")])[None, None, 0] == "bce"
    # 40 days before T are none of these purchases, and v had both items that its own names.
    assert set(lists(old, days=40).values()) == {""}


def test_recent_purchases_and_sales_are_those_of_a_plain_loop(world):
    rows, e, items = world
    asked = e.requests(1)[::9]
    for days, k in ((60, None), (1095, None), (1095, 5)):
        window, bought = [r for r in rows if STARTS[0] - days * DAY <= r[2] < STARTS[0]], {}
        for u, i, _ in window:
            bought.setdefault(u, Counter())[i] += 1
        size = len({i for _, i, _ in window})
        weight = {u: {i: x * 2.2 / (1.2 + x) * (math.log(size) - math.log(1 + len(c))) for i, x in c.items()} for u, c in bought.items()}
        s = {}
        for x in weight.values():
            for i in x:
                for j in x:
                    s.setdefault(i, Counter())[j] += x[i] * x[j]
        if k:
            s = {i: dict(sorted(x.items(), key=lambda y: (round(y[1], 9), y[0]))[-k:]) for i, x in s.items()}
        got = n.recent(e, n.neighbours(e, STARTS[0], days, k), asked)
        assert len(got) == 15
        for r, q in enumerate(asked.tolist()):
            u, _, t = rows[q]
            past = [x for x in rows if x[0] == u and x[2] < t]
            for (half, of, power), lists in got.items():
                score = Counter()
                for _, i, ts in past:
                    for j, x in s.get(i, {}).items():
                        score[j] += x * (.5 ** ((t - ts) / DAY / half) if half else 1)
                sold = Counter(i for _, i in {(v, i) for v, i, ts in rows if of and t - of * DAY <= ts < t})
                want = {j: x * (1 + sold[j]) ** power for j, x in score.items() if j not in {i for _, i, _ in past}}
                shown = [items[i] for i in lists[r] if i >= 0]
                assert len(shown) == min(10, len(want)) and len(set(shown)) == len(shown)
                assert np.allclose([want[j] for j in shown], sorted(want.values(), reverse=True)[: len(shown)], rtol=1e-9)


def test_the_settings_of_recent_purchases_and_sales():
    assert len(n.WAYS) == len(set(n.WAYS)) == 60
    # The rows of the table, and in each the five columns.
    assert n.WAYS[:6] == [(1095, None, None, None, 0), (1095, None, None, 7, .5), (1095, None, None, 7, 1), (1095, None, None, 30, .5), (1095, None, None, 30, 1), (1095, None, 30, None, 0)]
    assert [w[:3] for w in n.WAYS[::5]] == [(days, k, half) for days in (1095, 365) for k in (None, 20) for half in (None, 30, 120)]


def periods_kept(tmp_path, c, users, right):
    """Files as recents writes them: right[k][way] are the right requests of the k-th 28 days, with the best sellers of 7 days and of 14."""
    path = tmp_path / "lists" / c
    path.mkdir(parents=True)
    for k, some in enumerate(right):
        x = np.zeros((2, 60, len(users[k])), bool)
        for way, of in some.items():
            x[1, way, of] = True
        x[0, 59] = True  # with the days that the period does not take
        np.savez(path / f"recent-{k}.npz", fills=[7, 14], user=users[k], right=x)
    return n.Recents(tmp_path, c, [14] * (len(right) - 1))


def test_the_setting_of_recent_purchases_and_sales_comes_from_the_days_before(tmp_path):
    x = periods_kept(tmp_path, "c", [[0, 1, 2], [0, 0, 1], [2, 2]], [{4: [0, 1], 9: [1, 2], 20: [0]}, {4: [2], 9: [0, 1], 20: [0, 1, 2]}, {9: [1], 20: [0]}])
    assert x.chosen() == [n.WAYS[4], n.WAYS[20]]  # of equals the first, and never by the period's own requests
    assert x.right(x.chosen()).tolist() == [False, False, True, True, False]
    assert x.chosen(half=np.array([False, True, True])) == [n.WAYS[9], n.WAYS[4]]
    assert x.chosen(n.WAYS[5:15]) == [n.WAYS[9]] * 2


def test_a_customer_of_both_categories_is_in_one_half(tmp_path):
    names = {"c": np.array(["a", "b", "d", "e"]), "d": np.array(["b", "c", "e", "f"])}
    ways = {c: periods_kept(tmp_path, c, [[0, 1], [3, 2]], [{}, {}]) for c in names}
    got = n.halves(names, ways)
    of = {c: dict(zip(names[c].tolist(), got[c].tolist())) for c in names}
    assert of["c"]["b"] == of["d"]["b"] and of["c"]["e"] == of["d"]["e"]
    assert sum((of["c"] | of["d"]).values()) == 3  # of six


def test_a_list_reads_nothing_from_its_request_on(world):
    rows, e, items = world
    asked = e.requests(1)
    q = asked[len(asked) // 2]
    t = rows[q][2]
    cut = [r for r in rows if r[2] < t] + [(rows[q][0], items[-1], t)]
    f = n.Events(cut + [(cut[-1][0], i, t + 1) for i in items], STARTS)  # the same items for the numbers
    last = np.array([len(cut) - 1])
    sellers, had = n.best_sellers(e, asked), n.best_sellers(f, last)
    assert sellers[len(asked) // 2].tolist() == had[0].tolist()
    assert n.near(e, 1, asked, 2)[len(asked) // 2].tolist() == n.near(f, 1, last, 2)[0].tolist()
    for days, k in n.FITS:
        some, one = (n.recent(x, n.neighbours(x, STARTS[0], days, k), r) for x, r in ((e, asked), (f, last)))
        assert {way: x[len(asked) // 2].tolist() for way, x in some.items()} == {way: x[0].tolist() for way, x in one.items()}


def test_the_setting_comes_from_the_days_before():
    right = [[5, 7, 7, 0, 0, 0], [9, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 9]]
    assert n.chosen(right, n.FIRST) == [2, 1]


def test_the_settings():
    assert n.FIRST == [1, 2, 3, 4, 5, 6] and len(n.SETTINGS) == 18
    assert n.SETTINGS[6] == shops_systems.BM25[6] == (200, 1.2, .2)
    assert {x for x in n.SETTINGS.values() if not x[2]} == {(k, 1.2, 0) for k in (2, 3, 5, 10, 20, 50, 200, 1000, None)}
    assert n.SETTINGS[7] == (20, 1.2, 0) and n.SETTINGS[24] == (None, 1.2, .1)  # WORK keeps their lists by these numbers


def of_row(before, after, users):
    (row,) = n.compared(("data", after, {"list": before}, users))
    return (float(x) / 100 for x in re.findall(r"([+-][0-9.]+)%", row))


def of_columns(before, after, users):
    change, ends = together.against_first(np.stack([before, after], 1), users)
    return change[1], *ends[1]


@pytest.mark.parametrize("of", [ba.change_of, of_columns, of_row])
def test_a_large_change_is_over_each_draw_s_own_before(of):
    """D267: over the before of the whole sample the first interval has a width of 0.74, and the second one of 0.74 in place of none."""
    users, k = np.array([f"u{k}" for k in range(1000)]), np.arange(1000)
    before, after = (k < 100).astype(float), ((k >= 100) & (k < 400)).astype(float)
    change, low, high = of(before, after, users)
    # 100 customers have a right item before and 300 others after: the ratio 3 has the relative variance 1/100 + 1/300.
    assert abs(change - 2) < 1e-9 and abs((high - low) / (2 * 1.96 * 3 * (1 / 100 + 1 / 300) ** .5) - 1) < .06
    assert low < change < high and high - change > change - low
    # Where everybody has three times as many as before, every draw says so.
    assert np.allclose(tuple(of(before, 3 * before, users)), 2, atol=1e-9)
