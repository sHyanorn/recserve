"""shape.py: it keeps no line of a judged day, and counts who teaches as the builder does."""

import build  # first: it limits BLAS to one thread before numpy loads
import again
import fresh
import shape
import small_shops as ss
from test_small_shops import shop, small, the_builder_s_seed  # noqa: F401

import json

import numpy as np

T = 1_700_000_000_000 // fresh.DAY * fresh.DAY


def test_no_line_of_a_judged_day_is_kept(tmp_path, monkeypatch):
    """Of a set whose file says when it ends the last periods are left out, a line at the first judged moment among them, and a line counts once."""
    lines = [("a", "x", T - 1), ("a", "x", T - 1), ("", "x", T - 5), ("b", "y", T), ("b", "y", T + 2 * shape.SPAN - 1)]
    monkeypatch.setitem(shape.SETS, "made up", shape.Set(None, lambda at, keep: [keep(*r) for r in lines], 2))
    shape.fetch("made up", tmp_path)
    at = tmp_path / "unread/made up"
    assert again.kept_lines(at / "lines.csv.gz") == [("a", "x", T - 1)]
    assert json.loads((at / "read.json").read_text()) == {"T": T, "read": 3, "without a customer or an item": 1, "kept": 1}


def test_who_teaches_is_who_teaches_the_builder(shop):  # noqa: F811
    """teachers counts the lessons of a small shop as draw kept them, and a customer whose last purchase before is older than the retention is none."""
    _, path, work = shop
    _, start, export, _ = ss.shop_of("uci", 40, 0, work)
    lessons = ss.lessons_of(path)
    assert shape.teachers(export) == (lessons[0].r.size, ss.again_of(lessons)) and ss.again_of(lessons) > 3
    early = [(u, i, t - 400 * fresh.DAY if t < ss.split_at(export) else t) for u, i, t in export]
    assert shape.teachers(early)[0] == 0
    ones = shape.cut((export, 15, 1, start))
    assert ones["orders"] == len({(u, t) for u, _, t in export if u in set(np.random.default_rng((15, 1, 14)).choice(sorted({u for u, *_ in export}), 15, replace=False).tolist())})


def test_a_set_fits_by_each_point_of_the_rule():
    good = [{"takes": True, "again": 5, "own": 9}] * 12 + [{"takes": True, "again": k, "own": 9} for k in (0, 10)] * 6
    x = {"periods": [("", 0, 0, .05, .5)]}
    assert shape.fits(x, good) == []
    for bad, cuts in (({"periods": [("", 0, 0, .04, .5)]}, good), ({"periods": [("", 0, 0, .05, .4)]}, good), (x, good[1:]), (x, good[:-1]), (x, good[:23] + [good[23] | {"takes": False}]), (x, [c | {"own": 2} for c in good])):
        assert len(shape.fits(bad, cuts)) == 1
