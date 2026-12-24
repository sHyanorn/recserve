"""together.py: with the stream's counts it gives the candidates and features of bundle_age.Reader, which the gateway's lists hold,
and each way of counting is worked out by hand or by a plain loop."""

import zipfile

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import short_histories as sh
import together as t
from test_bundle_age import shop

import numpy as np
import pytest

DAY = fresh.DAY


@pytest.fixture(scope="module")
def world():
    rows = shop(np.random.default_rng(5))
    rows += [(u, f"i{int(i[1:]) // 2:03d}", ts) for u, i, ts in rows[::9]]  # orders of two lines
    rows = sorted(set(rows), key=lambda r: (r[2], r[0], r[1]))
    return rows, {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}


def test_the_stream_s_counts_are_what_the_gateway_reads(world):
    rows, ix = world
    old = [r for r in rows if r[2] < 300 * DAY]
    reader = ba.Reader(build.als_vectors(old, ix, build.BASELINE_ALS | {"factors": 8}), .05)
    state, plain = fresh.State(rows, ix, t.YEAR), fresh.State(rows, ix, t.YEAR)
    state.rows = rows
    sources, history, asked = t.Sources(old, ix, state, True), t.timed(rows, ix), 0
    for u, _, ts in rows[::40]:
        h, times, orders, lines = history(u, ts)
        if not len(h):
            continue
        ids, x = t.Request(reader, sources, h, times, ts).rows(t.DESIGNS[t.CHOSEN])
        want, y, length = reader.ask(build.streamed(plain, ts, sh.W, True), h.tolist())
        by = np.argsort(want)
        assert np.sort(ids).tolist() == want[by].tolist()
        columns = [ba.V, ba.P, ba.N, ba.L, ba.H, ba.S, ba.A, ba.C]
        assert np.allclose(x[np.argsort(ids)], ba.unit(y, length)[by][:, columns], atol=1e-6)
        asked += 1
    assert asked > 50


def test_an_order_s_lines_pair_with_those_before_them():
    rows = [("u", "a", 1), ("u", "b", 5), ("u", "c", 5), ("v", "b", 7)]
    ix = {"a": 1, "b": 2, "c": 3}
    apart, together = t.Apart(rows, ix, 10), fresh.State(rows, ix, 10)
    assert [t.counted(apart, i, 9, 5)[0].tolist() for i in (1, 2, 3)] == [[2, 3], [1], [1]]
    assert [t.counted(together, i, 9, 5)[0].tolist() for i in (1, 2, 3)] == [[2, 3], [1, 3], [1, 2]]
    assert t.counted(together, 2, 5, 5)[0].tolist() == []  # a pair is read after its time
    assert t.counted(together, 1, 16, 5)[0].tolist() == []  # and no longer than the retention


def test_the_weights(world):
    rows, ix = world
    o, n = t.Orders(rows, ix), len(ix) + 1
    bought = {}
    for u, i, _ in rows:
        bought.setdefault(u, set()).add(ix[i])
    customers = np.bincount([i for some in bought.values() for i in some], minlength=n)
    assert o.n.tolist() == customers.tolist()
    m = np.zeros((n, n))
    for some in bought.values():
        for i in some:
            m[i, [j for j in some if j != i]] += 1
    got = t.pairs(o, "customer", np.ones(len(bought)))
    assert (got.toarray() == m).all()
    a, b = np.argwhere(m > 1)[7]
    assert np.isclose(t.cosine(got, o.n, 10)[a, b], m[a, b] / ((customers[a] * customers[b]) ** .5 + 10))
    lifted = np.log((m[a, b] + 10) / (customers[a] * customers[b] / len(bought) + 10))
    assert np.isclose(t.lift(got, o.n, len(bought), 10)[a, b], max(lifted, 0))


def test_bm25_is_implicit_s(world):
    from implicit.nearest_neighbours import BM25Recommender

    rows, ix = world
    o = t.Orders(rows, ix)
    model = BM25Recommender(K=len(ix) + 1, K1=1.2, B=.75)
    model.fit(o.customers[:, 1:], show_progress=False)
    want = model.similarity.toarray()
    np.fill_diagonal(want, 0)
    assert np.allclose(t.bm25(t.pairs(o, "customer", t.bm25_customers(o)), o.n, 1.2, .75).toarray()[1:, 1:], want, rtol=1e-4)


def test_cut_and_ten_are_sorts():
    rng = np.random.default_rng(6)
    for dense in (.02, .4):  # one for each way of cut
        m = t.sp.random(300, 300, dense, random_state=1, format="csr", dtype=np.float32)
        m.data = np.ceil(m.data * 4)  # many ties
        values, places = (x.toarray() for x in t.cut(m, 7))
        held = t.ones(np.arange(300), rng.integers(300, size=300), 300, 300)
        top = t.ten(m, held)
        for r, row in enumerate(m.toarray()):
            order = [i for i in np.lexsort((np.arange(300), -row)) if row[i]]
            assert np.flatnonzero(values[r]).tolist() == sorted(order[:7]) and np.argsort(-places[r])[: len(order[:7])].tolist() == order[:7]
            left = [i for i in order if not held[r, i]][:10]
            assert top[r].tolist() == left + [0] * (10 - len(left))


def test_ease_leaves_an_item_out_of_its_own_score():
    x = np.random.default_rng(7).integers(2, size=(40, 6)).astype(np.float32)
    p = np.linalg.inv(x.T @ x + 10 * np.eye(6))
    want = -p / np.diag(p)
    np.fill_diagonal(want, 0)
    # Each column of EASE is the ridge regression of an item on the others.
    others = [1, 2, 3, 4, 5]
    assert np.allclose(np.linalg.solve(x[:, others].T @ x[:, others] + 10 * np.eye(5), x[:, others].T @ x[:, 0]), want[others, 0], atol=1e-5)
    assert np.allclose(t.ease_weights(x.T @ x, 10), want, atol=1e-4)


def test_a_grocery_s_days(tmp_path):
    lines = ["TRANSACTION_DT,CUSTOMER_ID,AGE_GROUP,PIN_CODE,PRODUCT_SUBCLASS,PRODUCT_ID,AMOUNT,ASSET,SALES_PRICE",
             "11/1/2000,7,A,1,1,p1,2,1,1", "11/1/2000,7,A,1,1,p1,1,1,1",  # one line for a customer, product and day
             "12/31/2000,7,A,1,1,p2,1,1,1", "1/1/2001,8,A,1,1,p2,3,1,1", "2/28/2001,7,A,1,1,p3,1,1,1", "1/2/2001,8,A,1,1,p4,0,1,1", "1/2/2001,8,A,1,1,p4,-1,1,1"]
    with zipfile.ZipFile(tmp_path / "ta-feng.zip", "w") as z:
        z.writestr("ta_feng.csv", "\n".join(lines) + "\n")
    t.grocery(tmp_path)
    rows, first, starts, had = ba.of_category(tmp_path, t.GROCERY)
    day = 978_307_200_000  # 2001-01-01T00:00:00Z
    assert rows == [("7", "p1", day - 61 * DAY), ("7", "p2", day - DAY), ("8", "p2", day), ("7", "p3", day + 58 * DAY)]
    assert first == 2 and starts == [day, day + 28 * DAY, day + 56 * DAY] and had.tolist() == [False, True]


@pytest.mark.parametrize("both, office, arts, kept, want", [
    ((.001, .1), (-.1, .1), (.1, .2), (-.04, .1), [True] * 4), ((-.001, .1), (-.1, .1), (.1, .2), (-.04, .1), [False, True, True, True]),
    ((.001, .1), (-.1, -.01), (.1, .2), (-.04, .1), [True, False, True, True]), ((.001, .1), (-.1, .1), (.1, .2), (-.051, .1), [True, True, True, False])])
def test_the_rule(both, office, arts, kept, want):
    judged, registered = t.rule(t.CATEGORIES)({"built anew": {"both categories": both, "Office_Products": office, "Arts_Crafts_and_Sewing": arts}, "kept": {"both categories": kept}})
    assert registered and [ok for _, ok in judged] == want
    assert not t.rule(["Musical_Instruments"])({"built anew": {"both categories": both, "Musical_Instruments": office}, "kept": {"both categories": kept}})[1]
    judged, registered = t.rule([t.GROCERY])({"built anew": {t.GROCERY: office}, "kept": {}})
    assert registered and [ok for _, ok in judged] == [office[1] >= 0]


def test_how_alike_lists_are():
    lists = [[f"i{k}" for k in range(10)], [f"i{k}" for k in range(5, 15)]]
    share, items = t.alike(lists)
    assert items == 15 and share == 15 / 20  # five items twice, and five of the rest once
