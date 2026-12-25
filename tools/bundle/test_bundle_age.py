"""bundle_age.py: its reader gives the candidates and features of build.ranker_input, its histories those of a gateway that drops
the items it does not know, and which requests and files the confirmation takes is worked out by hand."""

import gzip
import os

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as b
import fresh
import new_lists
import own
import shop_fixture
import short_histories as sh

import numpy as np
import pytest

DAY = b.DAY


def shop(rng, users=60, items=700, events=4000):
    # Popular items first, days 0 to 400; the last 100 items are first sold after day 300.
    rows = {(f"u{rng.integers(users)}", f"i{int(items * rng.random() ** 2):03d}", int(rng.integers(400 * DAY))) for _ in range(events)}
    return sorted((r for r in rows if r[1] < f"i{items - 100:03d}" or r[2] >= 300 * DAY), key=lambda r: (r[2], r[0], r[1]))


def test_reader_is_the_builder_s():
    rows = shop(np.random.default_rng(3))
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}
    old = [r for r in rows if r[2] < 300 * DAY]
    vecs = build.als_vectors(old, ix, build.BASELINE_ALS | {"factors": 8})
    assert not vecs[1:].any(axis=1).all()  # some items have no vector
    reader, state, history = b.Reader(vecs, .05), fresh.State(rows, ix, 365 * DAY), build.retained(rows, ix, 365 * DAY)
    m, asked = build.fold_in_matrix(vecs, .05), 0
    for u, _, ts in rows[::40]:
        if h := history(u, ts):
            src, uv = build.streamed(state, ts, 14 * DAY, True), build.fold_in(m, vecs, h)
            want, _, x = build.ranker_input(vecs, src, h, uv if uv.any() else None)
            ids, got, length = reader.ask(src, h)
            assert ids.tolist() == want.tolist() and np.allclose(got, x[:, :8], atol=1e-6) and abs(length - np.linalg.norm(uv)) < 1e-6
            asked += 1
    assert asked > 50


def test_an_unknown_item_takes_a_place_of_the_history():
    rows = [("u", f"i{n:03d}", n) for n in range(600)]
    history = b.histories(rows, {f"i{n:03d}": n + 1 for n in range(0, 600, 2)}, None)
    assert history("u", 600) == list(range(101, 601, 2))  # the latest 500 events, from i100 on, without the odd ones


def test_best_is_a_sort():
    rng = np.random.default_rng(4)
    sizes = np.array([3, 10, 11, 40, 200])
    ids = np.concatenate([rng.choice(1000, n, replace=False) for n in sizes])
    scores = rng.integers(6, size=len(ids)).astype(float)  # many ties
    at = 0
    for top, n in zip(b.best(scores, ids, sizes), sizes):
        want = sorted(range(at, at + n), key=lambda r: (-scores[r], ids[r]))[:10]
        assert top.tolist() == want + [-1] * (10 - len(want))
        at += n


def test_what_the_confirmation_asks_and_builds_from(tmp_path):
    T = b.TEST
    train = [("a", "x", T - 1200 * DAY), ("a", "x", T - 400 * DAY), ("b", "y", T - 300 * DAY)]
    test = [("a", "z", T), ("b", "z", T + DAY), ("c", "x", T + DAY), ("c", "y", T + DAY), ("c", "z", T + 30 * DAY)]
    for name, rows in (("train", train), ("valid", [("d", "y", T - DAY)]), ("test", test)):
        with gzip.open(tmp_path / f"C.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n" + "".join(f"{u},{i},1,{t}\n" for u, i, t in rows))
    rows, first, starts, had = b.of_category(tmp_path, "C")
    assert rows[first:] == test and starts == [T, T + b.SPAN]
    # a's last event is too old, b's is not, c's first two are of one moment, and the third comes after them
    assert had.tolist() == [False, True, False, False, True]


def test_the_change_and_its_interval():
    users = np.array([f"u{n % 50}" for n in range(1000)])
    a = (np.arange(1000) % 4 == 0).astype(float)
    share, low, high = b.change_of(a, a, users)
    assert share == low == high == 0
    share, low, high = b.change_of(a, a * 1.1, users)
    assert abs(share - .1) < 1e-9 and low <= share <= high


def test_a_draw_s_change_is_over_its_own_right_items():
    """A list that finds 1.6 times as much for every customer does so in each draw of them, so its interval has no width, in bundle_age.py and in
    new_lists.py. Over the mean of all customers, as it was, it had one."""
    a, users = np.random.default_rng(2).poisson(2, 400).astype(float) ** 2, np.arange(400).astype(str)
    assert np.allclose(b.change_of(a, 1.6 * a, users), .6)
    row, = new_lists.compared(("head", 1.6 * a, {"list": a}, users))
    assert row.endswith("| +60.0% (+60.0% to +60.0%) |")


def test_an_export_is_there_whole_or_not_at_all(tmp_path, monkeypatch):
    """A run that is killed while the split writes goes on when it is started again."""
    start, whole = 1_600_000_000_000, b.split.main
    rows = [(u, i, start + t) for u, i, t in shop(np.random.default_rng(4))]

    def killed(argv):
        whole(argv)
        (tmp_path / "C/0/split.new/Shop.test.csv.gz").unlink()
        raise KeyboardInterrupt
    monkeypatch.setattr(b.split, "main", killed)
    with pytest.raises(KeyboardInterrupt):
        b.exports(tmp_path, "C", rows, [start + 350 * DAY])
    assert not (tmp_path / "C/0/split").exists()
    monkeypatch.setattr(b.split, "main", whole)
    (files,) = b.exports(tmp_path, "C", rows, [start + 350 * DAY])
    assert sorted(r for s in ("train", "valid", "test") for r in build.read_split(files, s, "Shop")) == sorted(r for r in rows if r[2] < start + 350 * DAY)
