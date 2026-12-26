"""small_column.py: its replay is the one that the registration's lists are held to, and nothing of the judged days reaches a list."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import candidate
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
        rows = {"today": np.insert(f["own_npy"], -1, 0), "today, the share": np.append(w, b - bias) / slope}
    shop = s.Shop(export)
    rankers, own, n, model, _ = s.taught(shop)
    assert n == ss.again_of(t) > 0 and (model == "lightgbm") == (trees == 1)
    np.testing.assert_allclose(own["today, the share"], rows["today, the share"], rtol=1e-3, atol=1e-3)
    changed = 0
    for w_, (users, theirs) in who.items():
        got, r = s.lists(shop, [x for x in theirs if x[2] < start], [(u, start) for u in users], rankers, own), oa.Requests(path, w_)
        want = {(s.AUTO, name): gr.listed(r, row, [None, *shop.ix]) for name, row in rows.items()} | {(s.NEW, s.TODAY): gr.listed(r, None, [None, *shop.ix])}
        for key, lists in want.items():
            assert got[key] == [[i for i, _ in x] for x in lists]  # in the same places too, which between equal items the last digit of the customer's vector decides
        changed += np.array([[a != b_ for a, b_ in zip(got[s.NEW, n], got[s.NEW, m], strict=True)] for n, m in ((s.TODAY, "5 partners"), ("5 partners", "10 partners"))]).sum(1)
    assert any(changed) if trees == 1 else all(changed)  # each column does something, but 23 requests make no tree part at that of 5


def test_the_column_is_the_one_of_the_product(small, monkeypatch):
    """The tables are build.py's, which are the study's but for the last digits, and a request reads partner_sums' values of them, to the bit."""
    (_, start, export, _), _ = small
    shop, some = s.Shop(export), s.set_of()
    history, names = s.p.together.timed(export, shop.ix), s.p.names(some.tables)
    asks = [(*history(u, start)[:1], start, history(u, start)[1]) for u in sorted({u for u, *_ in export})]
    for n in s.WIDTHS:
        monkeypatch.setattr(build, "PARTNERS", n)
        table, at = build.partner_table(export, shop.ix), names.index(f"sum of {n}")
        np.testing.assert_allclose(s.table_of(export, shop.ix, n).toarray(), s.p.table(export, shop.ix, some.tables[str(n)]).toarray(), rtol=1e-5)
        for (h, ts, times), (ids, _, x, own, own_x) in zip(asks, shop.side(shop.every, export, some).ask(asks), strict=True):
            want = build.partner_sums(table, h, times, ts).astype(np.float32) if len(h) else np.zeros(len(table), np.float32)
            assert np.array_equal(x[:, at], want[ids]) and np.array_equal(own_x[:, at], want[own])


def test_a_list_stands_as_the_gateway_shows_it(small, monkeypatch):
    """A customer's vector is the one of the bundle's encoder to the bit, which the last digits of the study's are not, since they decide between items that were bought together once. And own items stand before new ones that score higher."""
    (_, start, export, _), _ = small
    shop, some = s.Shop(export), s.set_of()
    vecs, encoder, *_ = build.als_model(export, shop.ix, build.BASELINE_ALS, "onnx")
    session, history, users = build.session(encoder), s.p.together.timed(export, shop.ix), sorted({u for u, *_ in export})
    served, study = (shop.side(vecs, export, some, None, of) for of in (s.Served, s.p.Side))
    past = [history(u, start)[0] for u in users]
    assert all(np.array_equal(served.vector(h), build.encode(session, h.tolist())) for h in past)
    assert not all(np.array_equal(study.vector(h), served.vector(h)) for h in past)
    rankers, own, *_ = s.taught(shop)
    middle = np.zeros_like(own[s.TODAY])
    middle[-1] = np.median([np.sort(rankers[s.TODAY].score(x[:, rankers[s.TODAY].columns]))[-5] for *_, x, _, _ in served.ask([(h, start, history(u, start)[1]) for u, h in zip(users, past)])])  # what the fifth new item scores
    got = s.lists(shop, export, [(u, start) for u in users], rankers, own | {s.TODAY: middle})
    names, below = [None, *shop.ix], 0
    for h, items, new in zip(past, got[s.AUTO, s.TODAY], got[s.NEW, s.TODAY], strict=True):
        had = {names[i] for i in h}
        mine = [i in had for i in items]
        assert mine == sorted(mine, reverse=True) and [i for i in items if i not in had] == new[: len(items) - sum(mine)]
        below += 0 < sum(mine) < len(items)
    assert below  # of some customers both stand in a list
    monkeypatch.setattr(s.Served, "vector", lambda *_: 1 / 0)
    with pytest.raises(ZeroDivisionError):  # the lists are made by it
        s.lists(shop, export, [(users[0], start)], rankers, own)


def test_a_shop_that_teaches_nothing_does_not_read_the_column(small):
    """The general weights of new items hold none for it, and those of own items are the general ones."""
    (_, _, export, _), _ = small
    shop = s.Shop(export)
    shop.labels = [(u, f"i{n:03d}x", t) for n, (u, _, t) in enumerate(shop.labels)]  # nothing that a list could hold
    shop.ix |= {i: len(shop.ix) + n for n, (_, i, _) in enumerate(shop.labels, 1)}
    shop.older, shop.every = (np.pad(v, ((0, len(shop.labels)), (0, 0))) for v in (shop.older, shop.every))
    shop.state = fresh.State(shop.train, shop.ix, s.p.YEAR)
    rankers, own, n, _, teach = s.taught(shop)
    x = np.random.default_rng(1).random((50, len(rankers["5 partners"].columns))).astype(np.float32)
    assert (n, teach) == (0, 0)
    for n in s.WIDTHS:
        np.testing.assert_allclose(rankers[s.column(n)].score(x), rankers[s.TODAY].score(x[:, :-1]), rtol=1e-5)
        w = own[f"{s.column(n)}, the share"]
        np.testing.assert_allclose(w[:-1] / w[0], np.array(build.OWN_GENERAL) / build.OWN_GENERAL[0], rtol=1e-5)
        assert own[s.column(n)] is None


def moved(rows, lo, hi):
    """The rows with other items bought in [lo, hi)."""
    ids = sorted({i for _, i, _ in rows})
    return sorted(((u, ids[(ids.index(i) + 7) % len(ids)] if lo <= t < hi else i, t) for u, i, t in rows), key=lambda r: (r[2], r[0], r[1]))


def test_nothing_of_the_judged_days_reaches_a_list(small, monkeypatch):
    """Asked for at the start a customer's lists know nothing of the period, and at their own moment nothing from it on; what is bought before it they know."""
    rows = sorted([*(r for r in orders() if r[2] < T + ba.SPAN), ("gone", "i000", T - 400 * DAY)], key=lambda r: (r[2], r[0], r[1]))
    before = [r for r in rows if r[2] < T]
    shop, asked = s.Shop(before), ol.Asked(rows, T)
    rankers, own, *_ = s.taught(shop)
    first = {u: min(t for v, _, t in rows if v == u and t >= T) for u in asked.users}
    day = sorted(first.values())[len(first) // 2]
    some = [*((u, first[u]) for u in asked.users if first[u] <= day), ("gone", day)]  # whose orders are older than the retention, and who gets the best sellers

    def at_moments(rows_):
        return s.lists(shop, rows_, some, rankers, own, auto=False, state=fresh.State(rows_, shop.ix, s.p.YEAR))
    live = at_moments(rows)
    assert live == at_moments(moved(rows, day, T + ba.SPAN)) != at_moments(moved(rows, day - 3 * DAY, day))
    assert live != s.lists(shop, before, [(u, T) for u, _ in some], rankers, own, auto=False)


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


def test_new_items_are_counted_as_step_a_counts_them():
    """The change of alike is candidate.py's, which judges by it, and its interval near it: both draw a source's shops, each with numbers of its own."""
    rng, ways = np.random.default_rng(3), ("before", "after")
    shops = [ss.Counted("", "", 0, 0, True, {w: {k: np.array([0, rng.poisson(m), rng.integers(50, 200)]) for k, m in zip(ways, (30, 27))} for w in list(ss.WHO)[: 1 + (k % 5 > 0)]}) for k in range(60)]
    for x in shops:
        for some in x.who.values():
            some["after"][2] = some["before"][2]  # the same requests by either list
    cells = [shops[:20], shops[20:]]
    want = candidate.news(np.random.default_rng(1), [np.array([[[*x.who[w]["before"][:2], *x.who[w]["after"]] if w in x.who else [0] * 5 for w in ss.WHO] for x in cell], float) for cell in cells], 2, 10_000)
    got = s.alike(cells, "after", "before")
    np.testing.assert_allclose(got[0], want[0], rtol=1e-12)
    np.testing.assert_allclose(got[1:], want[1:3], atol=.004)


def test_the_general_weights_of_a_shop_are_those_of_the_four_others():
    want = {"cosmetics": .436, "uci": .058}  # of vector_score, by hand from check.md
    assert all(abs(s.others_of(source)[0] - x) < .001 for source, x in want.items()) and len(s.others_of("X5")) == 13
    assert np.allclose(np.mean([s.others_of(source) for source in oa.SETS], 0), build.OWN_GENERAL, atol=.001)
