"""small_column.py: its replay is the one that the registration's lists are held to, and nothing of the judged days reaches a list."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import general_row as gr
import own_auto as oa
import own_lists as ol
import small_column as s
import small_shops as ss
from test_own_auto import DAY, Here, T, orders, the_builder_s_seed  # noqa: F401

import numpy as np
import pytest


@pytest.fixture
def small(monkeypatch, tmp_path):
    """A small shop of 40 customers drawn from orders, as draw and ask read it."""
    monkeypatch.setattr(oa, "case", lambda *_: ba.Case(orders(), [T, T - ba.SPAN], True, build.BASELINE_ALS))
    monkeypatch.setattr(oa, "JUDGES", 30)
    monkeypatch.setattr(s, "ProcessPoolExecutor", Here)
    ss.case_kept.cache_clear()
    yield ss.shop_of("uci", 40, 0, tmp_path), tmp_path
    ss.case_kept.cache_clear()


@pytest.mark.parametrize("trees, enough", [(10**9, 50), (1, 1)])
def test_the_replay_is_the_study_s(small, monkeypatch, trees, enough):
    """Without the column the lists are those of small_shops.py's replay, by which the registration counts and which is held to the gateways: with a linear ranker and drawn weights, and with trees and the shop's own."""
    (c, start, export, who), work = small
    monkeypatch.setattr(build, "LEAST", trees)
    monkeypatch.setattr(build, "ENOUGH", enough)
    ss.drawn(("uci", 40, 0, work))
    path = work / "drawn/uci/40-0.npz"
    again, y, slope, bias = (t := ss.lessons_of(path))
    w, b, _ = ss.row_by(gr.WAY if ss.again_of(t) < enough else None, t, gr.GENERAL)
    with np.load(path) as f:
        rows = {"0.5.0": np.insert(f["own_npy"], -1, 0), "the draft": np.append(w, b - bias) / slope}
    shop = s.Shop(export)
    rankers, own, n, model, _ = s.taught(shop)
    assert n == ss.again_of(t) > 0 and (model == "lightgbm") == (trees == 1)
    np.testing.assert_allclose(own["the draft"], rows["the draft"], rtol=1e-3, atol=1e-3)
    changed = 0
    for w_, (users, theirs) in who.items():
        got, r = s.lists(shop, [x for x in theirs if x[2] < start], [(u, start) for u in users], rankers, own), oa.Requests(path, w_)
        want = {(s.AUTO, name): gr.listed(r, row, [None, *shop.ix]) for name, row in rows.items()} | {(s.NEW, s.TODAY): gr.listed(r, None, [None, *shop.ix])}
        for key, lists in want.items():
            assert [sorted(x) for x in got[key]] == [sorted(i for i, _ in x) for x in lists]
        changed += sum(a != b_ for a, b_ in zip(got[s.NEW, s.TODAY], got[s.NEW, "the column"]))
    assert changed  # the column does something


def test_a_shop_that_teaches_nothing_does_not_read_the_column(small):
    """The general weights hold none for it, in the ranker and in the own items' weights."""
    (_, _, export, _), _ = small
    shop = s.Shop(export)
    shop.labels = [(u, f"i{n:03d}x", t) for n, (u, _, t) in enumerate(shop.labels)]  # nothing that a list could hold
    shop.ix |= {i: len(shop.ix) + n for n, (_, i, _) in enumerate(shop.labels, 1)}
    shop.older, shop.every = (np.pad(v, ((0, len(shop.labels)), (0, 0))) for v in (shop.older, shop.every))
    shop.state = fresh.State(shop.train, shop.ix, s.p.YEAR)
    rankers, own, n, _, teach = s.taught(shop)
    x = np.random.default_rng(1).random((50, len(rankers["the column"].columns))).astype(np.float32)
    assert (n, teach) == (0, 0)
    np.testing.assert_allclose(rankers["the column"].score(x), rankers[s.TODAY].score(x[:, :-1]), rtol=1e-5)
    assert own["both"][len(s.p.FEATURES)] == 0 and own["0.5.0"] is None


def moved(rows, lo, hi):
    """The rows with other items bought in [lo, hi)."""
    ids = sorted({i for _, i, _ in rows})
    return sorted(((u, ids[(ids.index(i) + 7) % len(ids)] if lo <= t < hi else i, t) for u, i, t in rows), key=lambda r: (r[2], r[0], r[1]))


def test_nothing_of_the_judged_days_reaches_a_list(small, monkeypatch):
    """Asked for at the start a customer's lists know nothing of the period, and at their own moment nothing from it on; what is bought before it they know."""
    rows = [r for r in orders() if r[2] < T + ba.SPAN]
    before = [r for r in rows if r[2] < T]
    shop, asked = s.Shop(before), ol.Asked(rows, T)
    rankers, own, *_ = s.taught(shop)
    first = {u: min(t for v, _, t in rows if v == u and t >= T) for u in asked.users}
    day = sorted(first.values())[len(first) // 2]
    some = [(u, first[u]) for u in asked.users if first[u] <= day]

    def at_moments(rows_):
        return s.lists(shop, rows_, some, rankers, own, sides={}, state=fresh.State(rows_, shop.ix, s.p.YEAR))
    live = at_moments(rows)
    assert live == at_moments(moved(rows, day, T + ba.SPAN)) != at_moments(moved(rows, day - 3 * DAY, day))
    assert live != s.lists(shop, before, [(u, T) for u, _ in some], rankers, own, sides={})


def test_the_sellers_of_a_stranger_stop_at_their_moment(small, monkeypatch):
    """What small_column.newcomers counts is a plain loop's, and other items bought from a stranger's moment on change no list."""
    (_, start, export, _), work = small
    mine, rows = {u for u, *_ in export}, orders()
    strangers = [(f"n{k}", rows[-k - 1][1], T + k * DAY) for k in range(1, 20)] + [(f"n{k}", "i000", T + k * DAY) for k in range(1, 20)]
    rows = sorted(rows + strangers, key=lambda r: (r[2], r[0], r[1]))
    monkeypatch.setattr(oa, "case", lambda *_: ba.Case(rows, [T, T - ba.SPAN], True, build.BASELINE_ALS))
    ss.case_kept.cache_clear()
    s.newcomers(("uci", 40, 0, work))
    got = np.load(work / "small-column/newcomers/uci/40-0.npz")["right"]
    known, want = {i for _, i, _ in export}, []

    def best(lo, hi):
        who = {}
        for u, i, t in rows:
            if u in mine and i in known and lo <= t < hi:
                who.setdefault(i, set()).add(u)
        return sorted(who, key=lambda i: (-len(who[i]), i))
    for k in range(1, 20):
        ts, theirs = T + k * DAY, {i for u, i, _ in strangers if u == f"n{k}"}
        want.append([len(theirs & set(list(dict.fromkeys(best(ts - d * DAY, ts)[:10] + best(T - 30 * DAY, T)))[:10])) for d in s.DAYS])
    assert sorted(got.tolist()) == sorted(want) and got.any() and (got != got[:, :1]).any()


def test_the_general_weights_of_a_shop_are_those_of_the_four_others():
    want = {"cosmetics": .436, "uci": .058}  # of vector_score, by hand from check.md
    assert all(abs(s.others_of(source)[0] - x) < .001 for source, x in want.items()) and len(s.others_of("X5")) == 13
    assert np.allclose(np.mean([s.others_of(source) for source in oa.SETS], 0), build.OWN_GENERAL, atol=.001)


def test_own_orders_are_what_sets_a_teacher_s_own_items_apart(small, monkeypatch):
    """apart reads the column of a customer's own items from a table that their orders are not in, by hand here, and changes nothing else of a lesson. It is lower there, since the orders pair what the customer bought."""
    (_, _, export, _), _ = small
    shop, seen = s.Shop(export), {}

    def change(b, lessons, history):
        seen["before"], seen["after"], seen["history"] = lessons, s.apart(b, lessons, history), history
        return seen["after"]
    s.taught(shop, change=change)
    lower = []
    for q, r in zip(seen["before"], seen["after"], strict=True):
        (u, ts), at = q.key, len(s.p.FEATURES)
        assert r._replace(own_x=0) == q._replace(own_x=0) and np.array_equal(np.delete(q.own_x, at, 1), np.delete(r.own_x, at, 1))
        ids, times = seen["history"](u, ts)[:2]
        if not len(ids):
            continue
        table = s.p.table([x for x in shop.train if x[0] != u], shop.ix, s.SET.tables["fading"]).toarray()
        want = [np.log1p(sum(table[i, own] * .5 ** ((ts - t) / DAY / 120) for i, t in zip(ids, times))) for own in np.unique(ids)]
        np.testing.assert_allclose(r.own_x[:, at], want, rtol=1e-4)
        lower.append(r.own_x[:, at].mean() < q.own_x[:, at].mean())
    assert np.mean(lower) > .9
