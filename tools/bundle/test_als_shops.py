"""als_shops.py: a setting's lists are those of rankers.py's path, its vectors and its ranker are of the setting and have not seen what they
are judged by, a build's choice reads nothing from the day of the build on, and D199's rule is worked out by hand."""

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops as a
import bundle_age as ba
import fresh
import rankers
import shop_fixture
import together

import numpy as np
import pytest

ROWS = shop_fixture.rows(16)
T = ROWS[-1][2] - 10 * fresh.DAY


@pytest.fixture
def one(monkeypatch, tmp_path):
    """lists of a shop with one bundle, built 10 days before its last event: run(setting, rows) gives the directory of what it wrote."""
    monkeypatch.setattr(a, "STARTS", {name: 1 for name in together.CASES})

    def run(n, rows=ROWS, weights=build.GENERAL, tag=""):
        monkeypatch.setattr(a, "CASE", lambda *_: ba.Case(rows, [T], False, build.BASELINE_ALS))
        monkeypatch.setattr(a, "general", lambda *_: weights)
        done = a.lists((n, "uci", 0, None, None, tmp_path / tag, 1))
        return done, tmp_path / tag / str(n)
    return run


def test_a_setting_s_lists_are_the_path_s(one, monkeypatch, tmp_path):
    assert a.SETTINGS[1] == build.BASELINE_ALS
    alone = {}
    for n in (1, 2):
        done, at = one(n)
        assert done
        monkeypatch.setattr(together, "case", lambda *_, als=a.SETTINGS[n]: ba.Case(ROWS, [T], False, als))
        rankers.path(("uci", 0, None, None, tmp_path / f"alone-{n}", 1, False, "path"))
        want, got = np.load(tmp_path / f"alone-{n}/path/uci/1-0.npz"), np.load(at / "path/uci/1-0.npz")
        j = want["systems"].tolist().index("as built")
        assert len(got["user"]) > 50 and np.array_equal(got["lists"][:, 0], want["lists"][:, j]) and np.array_equal(got["right"][:, 0], want["right"][:, j])
        alone[n] = got["lists"]
    assert not np.array_equal(alone[1], alone[2])
    assert build.als_vectors.__name__ == "als_vectors" and rankers.Built is not a.Built  # nothing stays changed


def test_a_choice_reads_nothing_from_the_build_on(one):
    """The right items on the newest orders, and the weights of the linear ranker, are the same whatever is bought after the build."""
    _, at = one(2, tag="as it was")
    later = [e for e in ROWS if e[2] < T] + [(u, "i000" if k % 2 else i, t) for k, (u, i, t) in enumerate(ROWS) if t >= T]
    _, other = one(2, sorted(set(later), key=lambda e: (e[2], e[0], e[1])), tag="otherwise")
    for what, keys in (("own", ("user", "right", "teach")), ("weights", ("weights",))):
        x, y = (np.load(d / what / "uci/1-0.npz") for d in (at, other))
        assert all(np.array_equal(x[k], y[k]) for k in keys)
    assert np.load(at / "own/uci/1-0.npz")["right"].sum() > 0
    assert not np.array_equal(np.load(at / "path/uci/1-0.npz")["right"], np.load(other / "path/uci/1-0.npz")["right"])


def test_a_small_ranker_waits_for_its_setting_s_general_weights(one):
    done, at = one(2, weights=[np.nan] * a.FEATURES)
    assert not done and (at / "weights/uci/1-0.npz").exists() and not (at / "path").exists()
    assert one(2)[0]


def test_a_small_shop_is_asked_by_others_and_by_its_own(monkeypatch, tmp_path):
    """Shops of 60 of the fixture's 250 customers, at the second of two bundles, drawn as the same whatever the settings."""
    monkeypatch.setattr(a, "CASE", lambda *_: ba.Case(ROWS, [T - 28 * fresh.DAY, T], False, build.BASELINE_ALS))
    monkeypatch.setattr(a, "general", lambda *_: build.GENERAL)
    got = []
    for settings in ([1, 2], [1, 6]):
        a.small(("uci", 60, 0, None, None, tmp_path, settings))
        got.append(dict(np.load(tmp_path / f"small/{settings[0]}-{settings[1]}/uci/60-0.npz")))
    x, y = got
    assert x["about"][2] == 1 and x["right"].shape == (len(x["mine"]), 2) and 0 < x["mine"].sum() < len(x["mine"]) and x["right"].sum(0).min() > 0
    for k in ("right", "own", "teach"):
        assert np.array_equal(x[k][..., 0], y[k][..., 0])
    assert not np.array_equal(x["right"][:, 0], x["right"][:, 1])
    a.small(("uci", 130, 0, None, None, tmp_path, [1, 2]))  # more than half of the customers leave too few to ask
    assert not (tmp_path / "small/1-2/uci/130-0.npz").exists()


def test_the_general_weights_are_of_the_setting_and_the_other_sets(monkeypatch, tmp_path):
    monkeypatch.setattr(a, "STARTS", {name: 3 for name in together.CASES})
    for k, name in enumerate(together.CASES):
        for at in (0, 2):
            assert np.isnan(a.general(tmp_path, 4)).all()
            together.save(tmp_path / "4/weights" / name / f"1-{at}.npz", weights=np.full(11, k + at / 2))
    assert a.general(tmp_path, 4) == [3.5] * 11  # the sets' 0.5 to 6.5
    assert a.general(tmp_path, 4, together.CASES[0]) == [4.] * 11
    assert np.isnan(a.general(tmp_path, 5)).all()


def test_misfits():
    als, other = a.SETTINGS[1], a.SETTINGS[2]
    assert a.misfits([(als, 9), (als, 19)], als, 10, 20) is None
    assert "another setting" in a.misfits([(als, 9), (other, 19)], als, 10, 20)
    assert "seen its labels" in a.misfits([(als, 10), (als, 19)], als, 10, 20)
    for newest in (9, 20):
        assert "elsewhere" in a.misfits([(als, 9), (als, newest)], als, 10, 20)
    assert "1 fits" in a.misfits([(als, 9)], als, 10, 20)


def test_customers_are_judged_by_a_ranker_that_did_not_learn_from_them():
    """The wanted candidate of the odd requests has the highest value of a feature and that of the even ones the lowest: each half's ranker is wrong about the other."""
    rng, lessons = np.random.default_rng(1), {}
    for u in range(200):
        x = rng.random((30, a.FEATURES)).astype(np.float32)
        y = np.arange(30) == (x[:, 3].argmax() if u % 2 else x[:, 3].argmin())
        lessons[u] = x, y, np.arange(1, 31), x[:, 0], {int(np.flatnonzero(y)[0]) + 1}
    assert a.tried(lessons, len(lessons)).sum() < 20
    assert a.tried({u: q for u, q in lessons.items() if u % 2}, len(lessons) // 2).sum() == 100


def test_a_build_keeps_the_setting_with_the_most_right_items_on_its_own_orders():
    assert a.picked([5, 5, 7, 7], [1, 2, 3, 4], (1, 2)) == 1  # of equals the first
    assert a.picked([5, 5, 7, 7], [1, 2, 3, 4], (1, 4, 3)) == 4
    # Two bundles with two seeds of ALS, requests 0 and 1 to the bundle 1 and request 2 to the bundle 3.
    about = {"period": np.array([1, 1, 3])}
    right = np.array([[[1, 1, 1], [2, 2, 2]], [[0, 0, 0], [0, 0, 0]], [[3, 3, 3], [1, 1, 1]]], float)
    own = {(1, 1): [4, 5], (1, 3): [4, 5], (2, 1): [5, 4], (2, 3): [4, 4], (3, 1): [0, 9], (3, 3): [9, 0]}
    x, kept = a.trying(right, about, own, [1, 6], (1, 6), 1)
    assert x.tolist() == [[2, 1, 2], [0, 0, 0], [1, 3, 3]]
    assert kept == [(6, 1), (6, -2), (1, 0), (1, 0), (6, 1), (1, 0)]


def test_the_candidates_of_the_rule():
    lost = {1: [], 2: [], 3: ["uci"], 4: []}
    assert a.candidate({1: 0, 2: .01, 3: .09, 4: .02}, lost) == 4
    assert a.candidate({1: 0, 2: -.01, 3: .09, 4: 0.}, lost) is None
    assert a.trial({(1, 2): .02, (1, 3): .03, (1, 2, 3): .0402}) == (1, 3)
    assert a.trial({(1, 2): .02, (1, 3): .03, (1, 2, 3): .0404}) == (1, 2, 3)
    assert a.trial({(1, 2): -.02, (1, 3): 0., (1, 2, 3): -.01}) is None


def test_the_parts_of_the_rule():
    sets = {name: (-.01, .02) for name in together.CASES}

    def fails(mean=(.03, (.01, .05)), sets=sets, small=(-.02, .01), least=0.):
        return [what for what, ok in a.judged(mean, sets, small, least) if not ok]
    assert fails() == [] and len(a.judged((.03, (.01, .05)), sets, (-.02, .01), .02)) == 2 + 7 + 1
    assert len(fails(mean=(.03, (0., .05)))) == len(fails(sets=sets | {"uci": (-.02, -.001)})) == len(fails(small=(-.02, -.001))) == 1
    assert fails(least=.02) == [] and len(fails(mean=(.019, (.01, .05)), least=.02)) == 1


def test_certainly():
    assert a.certainly(np.zeros(50)) == 0 and a.certainly(np.ones(50)) == 1 and a.certainly(-np.ones(50)) == -1
    assert a.certainly(np.array([1, -1] * 25)) == 0
