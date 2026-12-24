"""again.py: what it reads of a request is what the builder and the gateway read, and its lists are those that a plain loop makes."""

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import short_histories as sh
import together
from test_bundle_age import shop

import numpy as np
import pytest

DAY = fresh.DAY


@pytest.fixture(scope="module")
def world():
    rows = shop(np.random.default_rng(5))
    rows = sorted(set(rows + [(u, i, ts + 40 * DAY) for u, i, ts in rows[::5]]), key=lambda r: (r[2], r[0], r[1]))  # bought again
    return rows, {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}


@pytest.fixture(scope="module")
def kept(world, tmp_path_factory):
    rows, ix = world
    T = rows[len(rows) * 3 // 4][2]
    known = [r for r in rows if r[2] < T]
    vecs = build.als_vectors(known, ix, build.BASELINE_ALS | {"factors": 8})
    shown, history, requests = again.Shown(vecs, .05, fresh.State(rows, ix, 365 * DAY)), together.timed(rows, ix), again.Kept()
    m, plain, bought, asked = build.fold_in_matrix(vecs, .05), fresh.State(known, ix, 365 * DAY), {}, []
    for u, i, t in rows:
        if t >= T:
            bought.setdefault(u, set()).add(ix[i])
    for u in sorted(bought):
        h, t, *_ = history(u, T)
        if len(h):
            ids, x, own, own_x = shown.ask(h.tolist(), T)
            requests.add(u, 2, T, bought[u], ids, x[:, 0].astype(float), own, own_x, h, t, again.bought_again(known, ix))
            asked.append((h.tolist(), t.tolist(), bought[u], ids, x, own, own_x))
            uv = build.unit(build.fold_in(m, vecs, h.tolist()))
            want, _, y = build.ranker_input(vecs, build.streamed(plain, T, sh.W, True), h.tolist(), uv if uv.any() else None)  # from events before T alone
            assert ids.tolist() == want.tolist() and np.allclose(x, y, atol=1e-6)
    assert len(asked) > 20
    path = tmp_path_factory.mktemp("again") / "1-0.npz"
    together.save(path, **requests.arrays("l_"), **requests.arrays(""))
    return path, asked


def test_the_lists_are_those_of_a_plain_loop(kept):
    path, asked = kept
    r = again.Requests(path)
    order = r.today()
    own = np.random.default_rng(1).normal(size=len(r.of))
    results = {"5": r.first(order, 5)[0], "one": r.shown(own, r.d["score"])[0]}
    at = np.concatenate([[0], np.cumsum(r.d["n_own"])])
    for k, (h, _, want, ids, x, mine, _) in enumerate(asked):
        new = sorted(zip(-x[:, 0].astype(float), ids.tolist()))
        top = sorted(set(h), key=lambda i: (-h.count(i), -max(j for j, v in enumerate(h) if v == i)))[:5]
        rest = [i for _, i in new[: 10 - len(top)]]
        assert results["5"][k].tolist() == [len(want & set(top)), len(want & set(rest)), len(top)]
        both = sorted([*((-s, 0, i) for s, i in zip(own[at[k] : at[k + 1]].tolist(), mine.tolist())), *((s, 1, i) for s, i in new)])[:10]
        assert results["one"][k].tolist() == [sum(i in want and kind == j for _, kind, i in both) for j in (0, 1)] + [sum(kind == 0 for _, kind, _ in both)]


def test_what_a_history_says_of_an_item(kept):
    path, asked = kept
    r = again.Requests(path, True)
    at, back = 0, again.back(r)
    for h, t, _, _, _, mine, _ in asked:
        for i in mine.tolist():
            when = [j for j, v in enumerate(h) if v == i]
            assert (r.n[at], back[at]) == (len(when), len(h) - 1 - when[-1])
            assert np.isclose(r.days[at], (r.d["ts"][r.of[at]] - t[when[-1]]) / DAY)
            at += 1
    assert at == len(r.of)


def test_tifu_knn_s_groups_by_hand():
    """Eight orders in seven groups: Hu et al.'s groups hold ⌈8 / 7⌉ = 2 orders from the latest back."""
    class R:
        d = {"ts": np.array([9 * DAY]), "n_hist": np.array([8]), "times": np.arange(1, 9) * DAY}
        of, event, size = np.array([0, 0]), np.array([0, 0, 1, 1, 1, 1, 1, 0]), 1
        n, days, last = np.array([3, 5]), np.array([1., 2.]), np.array([7, 6])
        today = again.Requests.today
    got = again.published(R(), np.ones((2, 5)), (1., 100.))["TIFU-KNN's vector of the customer, without neighbours"]
    assert np.isclose(got[0], 1 + .7 ** 3 + .7 ** 3 * .9) and np.isclose(got[1], .9 + .7 + .7 * .9 + .7 ** 2 + .7 ** 2 * .9)


def test_bought_again():
    rows = [("u", "a", 0), ("u", "a", 10 * DAY), ("u", "a", 10 * DAY), ("v", "a", 0), ("v", "b", 5)]
    got = again.bought_again(rows, {"a": 1, "b": 2})
    gap = np.log1p(10)
    assert np.allclose(got, [[0] * 5, [2, 1, 1, gap, gap * gap], [1, 0, 0, 0, 0]])
    assert ba.DAY == DAY


def test_the_validation_period_ends_before_the_test_period(tmp_path, monkeypatch):
    """No line at or after the test cut is written, nor one before the validation cut taken for bought in it."""
    class Shops:
        class shop:
            valid, test, file = 28 * DAY, 56 * DAY, "download"
            lines = staticmethod(lambda _: [("u", f"i{d}", d * DAY) for d in (1, 27, 28, 55, 56, 90)])
        SHOPS = {"uci": shop}
        ms = staticmethod(lambda t: t)
        inputs = staticmethod(lambda rows, cut, order: sorted((r for r in rows if r[2] < cut), key=lambda r: r[2]))
    monkeypatch.setattr(sh, "load", lambda _: (Shops, None))
    for _ in range(2):  # the second from the file
        c = again.case("uci-valid", None, tmp_path)
        assert [t // DAY for *_, t in c.rows] == [1, 27, 28, 55] and c.starts == [28 * DAY] and ba.SPAN == 28 * DAY
    with again.gzip.open(tmp_path / "uci-valid/lines.csv.gz", "rt") as f:
        assert "i56" not in f.read()
