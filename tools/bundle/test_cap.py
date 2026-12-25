"""cap.py: which candidates each way keeps, by hand on a small shop with a limit of 30, and that a way holds where the ranker learns and
where it is asked."""

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import bundle_age as ba
import cap
import fresh
import rankers
import shop_fixture
import short_histories as sh
import together

import numpy as np

ROWS = shop_fixture.rows(16)
T = ROWS[-1][2] - 10 * fresh.DAY
LIMIT = 30


def test_which_candidates_stay(monkeypatch):
    export = [r for r in ROWS if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    vecs, _, user_vector, *_ = build.als_model(export, ix, build.BASELINE_ALS, "onnx")
    src, history = build.streamed(fresh.State(export, ix, together.YEAR), T, sh.W, True), together.timed(export, ix)
    monkeypatch.setattr(build, "VECTOR_TOP", 20)
    src = src._replace(popular=src.popular[:15], row=lambda i, row=src.row: tuple(x[:3] for x in row(i)))
    over = under = 0
    for u in sorted({u for u, _, _ in export})[::5]:
        h = history(u, T)[0]
        asked = vecs.astype(np.float64), src, h, user_vector(h)
        every, score, x = build.ranker_input(*asked)
        assert np.array_equal(every, cap.everyone(*asked)[0])
        with monkeypatch.context() as m:
            m.setattr(build, "RANKER_ROWS", LIMIT)
            assert np.array_equal(every, cap.everyone(*asked)[0])
            ids, s, z = cap.counts_first(*asked)
            if len(every) <= LIMIT:
                under += 1
                assert np.array_equal(ids, every)
                continue
        over += 1
        cooc, pop, _ = build.source_scores(src, h, len(vecs))
        counts = [i for i in every.tolist() if cooc[i] or pop[i]]
        want = set((counts + [i for i in every.tolist() if i not in counts])[:LIMIT])
        at = [k for k, i in enumerate(every.tolist()) if i in want]
        assert len(ids) == LIMIT and ids.tolist() == every[at].tolist() and np.array_equal(s, score[at]) and np.array_equal(z, x[at])
    assert over > 5 and under > 1


def test_a_way_holds_where_the_ranker_learns_and_where_it_is_asked(monkeypatch, tmp_path):
    monkeypatch.setattr(als_shops, "STARTS", {name: 1 for name in together.CASES})
    monkeypatch.setattr(als_shops, "CASE", lambda *_: ba.Case(ROWS, [T], False, build.BASELINE_ALS))
    monkeypatch.setattr(als_shops, "general", lambda *_: build.GENERAL)
    monkeypatch.setattr(build, "RANKER_ROWS", LIMIT)
    path = rankers.SETS["path"]  # whose rankers have a limit of their own, from when rankers.py was loaded
    monkeypatch.setitem(rankers.SETS, "path", path | {"as built": path["as built"]._replace(most=LIMIT)})
    sizes, train = {}, build.train_ranker
    for way in cap.WAYS:
        seen = sizes[way] = []
        monkeypatch.setattr(build, "train_ranker", lambda queries, *a: seen.extend(len(q[1]) for q in queries) or train(queries, *a))
        assert cap.lists((way, "uci", 0, None, None, tmp_path, 1))
    today, more, first = ((np.load(tmp_path / str(w) / "path/uci/1-0.npz")["lists"]) for w in cap.WAYS)
    assert max(sizes[cap.TODAY]) == max(sizes[cap.COUNTS_FIRST]) == LIMIT < max(sizes[cap.MORE])
    assert not np.array_equal(today, more) and not np.array_equal(today, first) and not np.array_equal(more, first)
    assert build.ranker_input is cap.RANKER_INPUT and build.RANKER_ROWS == LIMIT  # nothing stays changed


def test_what_is_left_out(monkeypatch, tmp_path):
    monkeypatch.setattr(als_shops, "CASE", lambda *_: ba.Case(ROWS, [T], False, build.BASELINE_ALS))
    monkeypatch.setattr(build, "RANKER_ROWS", LIMIT)
    cap.left_out(("uci", 0, None, None, tmp_path))
    n, beyond, wanted, lost, kept = np.load(tmp_path / "cap/uci/0.npz")["asked"].T
    assert len(n) > 50 and np.array_equal(beyond, np.maximum(n - LIMIT, 0)) and (kept <= lost).all() and (lost <= wanted).all() and (wanted <= 1).all()
    assert 0 < lost.sum() < wanted.sum()


def test_the_rule():
    sets = {name: (-.01, .02) for name in together.CASES}
    assert [ok for _, ok in cap.judged(.01, (-.01, .03), sets, 0)] == [True, True]
    assert [ok for _, ok in cap.judged(.01, (-.01, .03), sets, 1)] == [False, True]
    assert [ok for _, ok in cap.judged(.01, (.001, .03), sets | {"uci": (-.02, -.01)}, 1)] == [True, False]


def test_the_way_that_goes_on():
    more, first = cap.MORE, cap.COUNTS_FIRST
    assert cap.goes_on({more: .03, first: .026}, {more, first}) == first and cap.goes_on({more: .03, first: .024}, {more, first}) == more
    assert cap.goes_on({more: .01, first: .03}, {more, first}) == first
    assert cap.goes_on({more: .03, first: .029}, {more}) == more and cap.goes_on({more: .03, first: .029}, {first}) == first
    assert cap.goes_on({more: .03, first: .029}, set()) is None


def test_the_time_is_of_the_rows_of_today_and_of_more(monkeypatch, tmp_path):
    monkeypatch.setattr(als_shops, "CASE", lambda *_: ba.Case(ROWS, [T], False, build.BASELINE_ALS))
    monkeypatch.setattr(cap, "LIMIT", LIMIT)
    monkeypatch.setitem(cap.WAYS, cap.MORE, {"RANKER_ROWS": LIMIT + 10})
    monkeypatch.setattr(cap, "ASKED", 40)
    x = cap.timed("uci", None, None, tmp_path)
    assert x.shape == (40, 4) and x[:, 0].max() == LIMIT and x[:, 1].max() == LIMIT + 10 and (x[:, 0] == np.minimum(x[:, 1], LIMIT)).all() and (x[:, 2:] > 0).all()
    assert build.RANKER_ROWS != LIMIT + 10
