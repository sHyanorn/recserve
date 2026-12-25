"""A build with a ranker tries the ALS settings of build.TRIED on the shop's newest orders and keeps the one that shows more right items
(D200): two shops that take one each, held to als_shops.py, which measured it, and what goes without a trial."""

import functools
import json
import pathlib
import re

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import fresh
import shop_fixture
import short_histories as sh
import together
import verify

import numpy as np
import pytest

MORE = dict(stream_days=14, recency=True, retention_days=365)


def made(d, name="out", ranker=True, category="Shop", **more):
    build.main(str(d), str(d / name), "onnx", ranker, category, **(MORE if ranker else {}), **more)
    (b,) = (d / name).iterdir()
    verify.main(str(b))
    return b, json.loads((b / "manifest.json").read_text())


def files(d):
    train, valid, test = (build.read_split(str(d), s, "Shop") for s in ("train", "valid", "test"))
    return train + valid, test, {i: n for n, i in enumerate(sorted({i for _, i, _ in train + valid + test}), 1)}


@pytest.mark.parametrize("seed, kept", [(0, 0), (2, 1)])
def test_a_shop_gets_the_setting_that_als_shops_finds_better(tmp_path, monkeypatch, capsys, seed, kept):
    """The build says how many right items each setting shows and takes the better one, as the measurement does with the same orders.
    The vectors of every order, the ranker, own.npy and the encoder are of that setting. The same files give the same bytes."""
    shop_fixture.write(tmp_path, shop_fixture.rows(seed))
    b, m = made(tmp_path)
    said = capsys.readouterr().err
    older, newest, ix = files(tmp_path)
    state, rights, taught = fresh.State(older + newest, ix, together.YEAR), [], []
    for als, general in build.TRIED:
        with monkeypatch.context() as patch:
            patch.setattr(build, "GENERAL", general)
            patch.setattr(build, "ranker_queries", functools.partial(build.ranker_queries, again=build.bought_again(older, ix)))  # which the measurement did not have
            asked, lessons = als_shops.lessons_of(older, newest, ix, als, lambda ts: build.streamed(state, ts, sh.W, True))
            rights.append(int(als_shops.tried(lessons, len(asked)).sum()))
            scores = build.unseen_scores(list(lessons.values()), als_shops.FEATURES, len(asked) >= build.LEAST)
            taught.append((build.train_ranker(list(asked.values()), als_shops.FEATURES)[0].SerializeToString(), build.own_weights(list(lessons.values()), scores)))
    line, = [line for line in said.splitlines() if "the bundle takes" in line]
    assert [int(x) for x in re.findall(r"(\d+) (?:customers|with 64 factors)", line)] == [len(lessons), *rights]
    assert als_shops.picked(rights, [1, 3], (1, 3)) == [1, 3][kept] and abs(rights[0] - rights[1]) > 5
    assert m["build"]["als"] == build.TRIED[kept][0] and line.endswith("the bundle takes " + build.settings_text(m["build"]["als"]))
    assert np.array_equal(np.load(b / "items.npy"), build.als_vectors(older + newest, ix, build.TRIED[kept][0]))
    assert (b / "ranker.onnx").read_bytes() == taught[kept][0] != taught[1 - kept][0] and np.array_equal(np.load(b / "own.npy"), taught[kept][1])
    assert build.TRIED[0] == (als_shops.SETTINGS[1], build.GENERAL) and build.TRIED[1][0] == als_shops.SETTINGS[3]
    again, _ = made(tmp_path, "again")
    assert again.name == b.name and (again / "manifest.json").read_bytes() == (b / "manifest.json").read_bytes()
    # A later bundle with this one's ranker has vectors of the settings that taught it, whatever its orders would choose.
    cutoff = max(t for *_, t in older) + 1
    r, after = made(tmp_path, "with its ranker", False, ranker_from=str(b), cutoff_at=cutoff)
    assert after["build"]["als"] == m["build"]["als"] and np.array_equal(np.load(r / "items.npy"), build.als_vectors(older, ix, build.TRIED[kept][0]))


def test_what_goes_without_a_trial(tmp_path, monkeypatch, capsys):
    """--baseline, a category with settings of its own and a bundle without a ranker have one setting. An export's vectors are in test_vectors_from.py."""
    shop_fixture.write(tmp_path, shop_fixture.rows(2))  # it would take the second
    assert made(tmp_path, "baseline", baseline=True)[1]["build"]["als"] == build.BASELINE_ALS
    assert made(tmp_path, "no ranker", False)[1]["build"]["als"] == build.BASELINE_ALS
    monkeypatch.setitem(build.ALS, "Shop", build.BASELINE_ALS | {"factors": 8})
    assert made(tmp_path, "its own")[1]["dim"] == 8
    assert "the bundle takes" not in capsys.readouterr().err


def test_settings_are_asked_together_as_each_alone():
    """The requests of each setting are those that it gets alone, also where most ends the one before the other."""
    rows = shop_fixture.rows(2)
    cut = shop_fixture.START + 90 * shop_fixture.DAY
    older, newest = [r for r in rows if r[2] < cut], [r for r in rows if r[2] >= cut]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}
    state, history = fresh.State(rows, ix, together.YEAR), build.retained(older, ix, together.YEAR)
    models = [build.als_model(older, ix, als, "onnx") for als, _ in build.TRIED]
    # The second has no vector of most items, so fewer of its customers find one that they bought.
    models[1][0][20:] = 0
    rest = build.sequences(older, ix), newest, ix
    for most in (20, 60, float("inf")):
        together_ = build.queries_by_model([(m[0], m[2]) for m in models], lambda ts: build.streamed(state, ts, sh.W, True), *rest, history, most)
        for m, (queries, lessons) in zip(models, together_):
            alone = {}
            want = build.ranker_queries(m[0], lambda ts: build.streamed(state, ts, sh.W, True), *rest, m[2], history, most, alone)
            for got, want in ((queries, want), (lessons, alone)):
                assert list(got) == list(want) and all(np.array_equal(a, b) if isinstance(a, np.ndarray) else a == b for u in got for a, b in zip(got[u], want[u]))
        first, second = (list(lessons) for _, lessons in together_)
        assert first == second[: len(first)] or second == first[: len(second)]


def test_the_customers_who_choose_are_those_of_every_setting():
    """A setting that was asked for more customers does not win by them, and of equals the first stays."""
    y = np.arange(20) < 2
    lesson, best, worst = (None, y, np.arange(1, 21)), np.where(y, 1., 0.), np.where(y, 0., 1.)
    assert build.most_right([[lesson] * 3, [lesson] * 5], [[best, best, worst], [best, worst, worst, best, best]]) == (0, 3, [4, 2])
    assert build.most_right([[lesson] * 2, [lesson] * 3], [[best, worst], [worst, best, best]]) == (0, 2, [2, 2])
    assert build.most_right([[lesson] * 2, [lesson] * 3], [[worst, worst], [worst, best, worst]]) == (1, 2, [0, 2])
    assert build.most_right([[], []], [[], []]) == (0, 0, [0, 0])
    assert build.most_right([[lesson], [lesson]], [[np.zeros(20)], [-np.arange(20.)]]) == (0, 1, [2, 2])  # of equal scores the lower IDs


def test_the_general_weights_are_those_of_the_record():
    """TRIED's weights are the means of bench-results/als/general.md, each at its feature's place."""
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in (pathlib.Path(__file__).parent / "../../bench-results/als/general.md").read_text().splitlines() if line.startswith("|")]
    assert rows[0][1:] == build.RANKER_FEATURES + build.RECENCY_FEATURES
    of = {row[0]: [float(x) for x in row[1:]] for row in rows if row[0][:1].isdigit()}
    assert [of[als_shops.name_of(n)] for n in (1, 3)] == [general for _, general in build.TRIED]
