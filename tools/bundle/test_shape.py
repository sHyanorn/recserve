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


def test_the_shape_is_a_plain_count(shop):  # noqa: F811
    """By loops over the lines: the whole set's shares, and a small shop's customers, drawn from their names in order."""
    _, start, export, _ = ss.shop_of("uci", 40, 0, shop[2])
    x = shape.lines_of(export)
    assert [(x.users[u], x.items[i], t) for u, i, t in zip(x.u, x.i, x.t.tolist())] == export and sorted(x.users) == x.users.tolist()
    got, of_item = shape.whole(x, start), {(u, i): {t for v, j, t in export if (v, j) == (u, i)} for u, i, _ in export}
    n, with_own, _ = ss.orders_again(export)
    assert np.isclose(got["own"], with_own / n) and np.isclose(got["again"], np.mean([len(ts) > 1 for ts in of_item.values()])) and got["orders"] == len({(u, t) for u, _, t in export})
    since = start - shape.SPAN
    users, before = {u for u, _, t in export if t >= since}, [r for r in export if r[2] < since]
    lines = [i for _, i, t in export if t >= since]
    assert np.allclose(got["periods"][0][1:], (len(lines), len(users), len(users & {u for u, *_ in before}) / len(users), np.mean([i in {i for _, i, _ in before} for i in lines])))
    mine = set(np.random.default_rng((15, 1, 14)).choice(sorted({u for u, *_ in export}), 15, replace=False).tolist())
    some, c = [r for r in export if r[0] in mine], shape.cut(x, 15, 1, start)
    assert c["orders"] == len({(u, t) for u, _, t in some}) and (c["teach"], c["again"]) == shape.teachers(some)
    assert c["back"] == len({u for u, _, t in some if t >= since} & {u for u, _, t in some if t < since})
    assert c["own"] == len({(u, t) for u, i, t in some if t >= since and any((v, j) == (u, i) and s < t for v, j, s in some)})


def test_what_a_customer_buys_on_a_day_is_one_order(shop):  # noqa: F811
    """A repeat on the same day is no second purchase, and an item that comes twice in a day counts once."""
    _, start, export, _ = ss.shop_of("uci", 40, 0, shop[2])
    hour = fresh.DAY // 24
    base = start // fresh.DAY * fresh.DAY
    rows = [("a", "x", base), ("a", "y", base + hour), ("a", "x", base + 2 * hour), ("a", "x", base + fresh.DAY), ("b", "x", base + 3 * hour), ("a", "x", base + 3 * fresh.DAY - 1), ("a", "x", base + 3 * fresh.DAY)]
    x, today = shape.by_day(shape.lines_of(rows))
    assert [(x.users[u], x.items[i], (t - base) / hour) for u, i, t in zip(x.u, x.i, x.t)] == [("a", "x", 0), ("a", "y", 0), ("a", "x", 24), ("b", "x", 3), ("a", "x", 72 - 1 / 3_600_000), ("a", "x", 72)]
    assert today == 1 / 4
    first = {}
    for u, _, t in export:
        first[u, t // fresh.DAY] = min(t, first.get((u, t // fresh.DAY), t))
    y, _ = shape.by_day(shape.lines_of(export))
    assert sorted((y.users[u], y.items[i], t) for u, i, t in zip(y.u, y.i, y.t.tolist())) == sorted({(u, i, first[u, t // fresh.DAY]) for u, i, t in export})


def test_a_set_fits_by_each_point_of_the_rule():
    good = [{"takes": True, "again": 5, "own": 9}] * 12 + [{"takes": True, "again": k, "own": 9} for k in (0, 10)] * 6
    x = {"periods": [("", 0, 0, .05, .5)]}
    assert shape.fits(x, good) == []
    for bad, cuts in (({"periods": [("", 0, 0, .04, .5)]}, good), ({"periods": [("", 0, 0, .05, .4)]}, good), (x, good[1:]), (x, good[:-1]), (x, good[:23] + [good[23] | {"takes": False}]), (x, [c | {"own": 2} for c in good])):
        assert len(shape.fits(bad, cuts)) == 1


def test_repeats_within_an_order_are_told_from_later_ones():
    """Of the lines that repeat an item of their customer, by how long after the last time, and what a day as one order leaves of the share, the hint and who teaches."""
    minute = 60_000
    rows = [("a", "x", T), ("a", "x", T + 30_000), ("a", "x", T + 30 * minute), ("a", "x", T + 5 * 60 * minute), ("a", "x", T + 3 * fresh.DAY), ("a", "y", T), ("b", "x", T)]
    assert shape.repeats(shape.lines_of(rows)) == (4, [1 / 4, 2 / 4, 3 / 4])
    rows = [(f"u{u}", f"i{(u + k) % 9}", T + (10 * k + u) * fresh.DAY // 4 + twice) for u in range(9) for k in range(8) for twice in (0, 1000)]
    x = shape.lines_of(rows)
    _, _, share, hint = shape.taught_by(x)
    assert share == 1 and hint == .5  # every item comes twice in its order
    _, again_, share, hint = shape.taught_by(shape.by_day(x)[0])
    assert again_ == 0 and hint == 0 and share < .01


def test_what_two_shops_share(tmp_path):
    one, other = [("a", "x", T), ("b", "y", T + 1), ("c", "z", T + 2), ("c", "z", T + 60 * fresh.DAY)], [("a", "x", T), ("b", "w", T + 1)]
    other += [("d", "z", T - 5), ("a", "z", T - 9)]
    for name, rows in (("unread/marketplace", one), ("cosmetics", other), ("electronics", [("e", "v", T)])):
        again.keep_lines(tmp_path / name / "lines.csv.gz", rows)
    shape.shared(tmp_path, tmp_path / "out.md")
    cells = {row.split(" | ")[0].strip("| "): row.strip("| ").split(" | ")[6:] for row in (tmp_path / "out.md").read_text().split("## ")[0].splitlines() if row.startswith("| ")}
    assert cells["cosmetics"][:5] == ["2", "2", "2", "1", "100.0%"] and cells["electronics"][:5] == ["0"] * 4 + ["100.0%"]


def test_one_shop_with_two_clocks_is_told(tmp_path):
    """The purchases of a shop under other IDs and by a clock that is three and a half hours behind meet at that shift, far above the same shift in other weeks. Another shop's do not."""
    rng = np.random.default_rng(3)
    seconds, others = (T // 1000 + np.sort(rng.integers(0, 40 * 86_400, 3000)) for _ in range(2))
    for name, times, letter in (("unread/marketplace", seconds, "u"), ("electronics", seconds - 3 * 3600 - 1800, "v"), ("cosmetics", others, "w")):
        again.keep_lines(tmp_path / name / "lines.csv.gz", [(f"{letter}{k}", f"{letter}{k % 50}", 1000 * int(t)) for k, t in enumerate(times)])
    shape.shared(tmp_path, tmp_path / "out.md")
    cells = {row.split(" | ")[0].strip("| "): row.strip("| ").split(" | ") for row in (tmp_path / "out.md").read_text().split("## With clocks that differ")[1].splitlines() if row.startswith("| ")}
    (_, _, best, over, at, *_), (_, _, _, chance, *_) = cells["electronics"], cells["cosmetics"]
    assert (best, at) == ("+3.5", "+3.5") and float(over.strip("+%")) > 98 and float(chance.strip("+%")) < 1
