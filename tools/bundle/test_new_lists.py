"""new_lists.py: its lists are those of a plain loop, of the comparison's program and of the stream state, and read nothing from the request on."""

from unittest import mock

import build  # noqa: F401  first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import new_lists as n
import shops
import shops_systems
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
        for u, got in zip(users, n.filled(n.near(f, 1, q, setting), sellers).tolist()):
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


def test_the_setting_comes_from_the_days_before():
    right = [[5, 7, 7, 0, 0, 0], [9, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 9]]
    assert n.chosen(right, n.FIRST) == [2, 1]


def test_the_settings():
    assert n.FIRST == [1, 2, 3, 4, 5, 6] and len(n.SETTINGS) == 18
    assert n.SETTINGS[6] == shops_systems.BM25[6] == (200, 1.2, .2)
    assert {x for x in n.SETTINGS.values() if not x[2]} == {(k, 1.2, 0) for k in (2, 3, 5, 10, 20, 50, 200, 1000, None)}
    assert n.SETTINGS[7] == (20, 1.2, 0) and n.SETTINGS[24] == (None, 1.2, .1)  # WORK keeps their lists by these numbers
