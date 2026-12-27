"""candidate.py: the rule fails by each of its lines and says what goes in, nothing is learned from a judged day, small shops share no customer, and nothing starts that is not registered."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import candidate as c
import fresh
import own_lists as ol
import shape
import small_shops as ss
from test_build import lessons_with
from test_own_auto import Here, T, orders, the_builder_s_seed  # noqa: F401

import contextlib
import csv
import gzip
import io
import json
import math
import os
import re
import subprocess
import sys
import time
import zipfile
from concurrent.futures import Future, ThreadPoolExecutor

import numpy as np
import pytest

GOOD = {step: {(line.of, line.who): (0, line.size + .001 if line.gain else -line.size + .001, 1, -1) for line in lines} for step, lines in c.RULE.items()}


def test_each_line_of_the_rule_refuses_a_loss_of_its_size():
    """An interval that reaches a line's size fails it, one that lies beyond it holds, and a part without shops does not hold by being left out."""
    for step, good in GOOD.items():
        assert all(c.judged(step, good).values()) and len(good) == len(c.RULE[step])
        for line in c.RULE[step]:
            edge = line.size if line.gain else -line.size
            for bad in (good | {(line.of, line.who): (0, edge, 1, -1)}, {k: x for k, x in good.items() if k != (line.of, line.who)}):
                assert [what for what, ok in c.judged(step, bad).items() if not ok] == [line]
    paid = [line for line in c.LINES if line.for_each]
    assert {line.of for line in paid} == {"1 to 9", "10 to 49", "50 or more"}
    for line in paid:  # more than the size may be lost for more right items in all, and never so much as the floor
        assert [line.holds((-.1, *x)) for x in ((-.149, 0, .001), (-.149, 0, 0), (-.15, 0, 9))] == [True, False, False]


def test_what_goes_in_by_which_lines_hold():
    """The column goes in with the width of step W if every line of step A holds, those with "auto" too, whatever step C says. Of C both changes if every line holds, those on the whole candidate too, the share for larger shops if a line fails on shops where fewer than 50 bought again, neither if one on X5, Iowa or the larger small shops does, whatever step A says."""
    held = {step: c.judged(step, good) for step, good in GOOD.items()}
    for low, width in ((.001, 10), (0, 5), (-.1, 5)):  # an interval that reaches 0 leaves the narrower
        wide = held | {"W": c.judged("W", {(c.WIDER.of, c.WIDER.who): (.2, low, .4)})}
        assert c.outcome(wide) == c.forms(width)[c.OURS] == c.Form(width, c.BOTH)
        for step in ("A", c.A_AUTO):
            for line in c.RULE[step]:
                assert c.outcome(wide | {step: c.judged(step, GOOD[step] | {(line.of, line.who): (0, -1, 1, -1)})}) == c.forms(width)[c.WITHOUT] == c.Form(0, c.BOTH)
    for step in ("C", c.C_WHOLE):
        for line in c.RULE[step]:
            bad = held | {step: c.judged(step, GOOD[step] | {(line.of, line.who): (0, -1, 1, -1)})}
            assert c.outcome(bad) == c.Form(10, c.LARGE if line.of in ("1 to 9", "10 to 49") else c.NEITHER)
            assert c.outcome(bad | {"C": c.judged("C", GOOD["C"] | {("X5", "all"): (0, 0, 0)})}) == c.forms(10)[c.ALONE]
        short = c.judged(step, GOOD[step], {"Iowa": 49})
        assert {line.of for line, ok in short.items() if not ok} == {"Iowa"} and c.outcome(held | {step: short}) == c.Form(10, c.NEITHER)
    assert [line for line in c.LINES if line.gain] == [c.LINES[k - 1] for k in (1, 7, 8)] and [(line.of, line.who) for line in c.WHOLE] == [(line.of, line.who) for line in (*c.LINES[1:6], *c.LINES[8:])]
    assert {line.of for line in c.LINES} == {"X5", "Iowa", "1 to 9", "10 to 49", "50 or more"} and {line.of for line in c.COLUMN} == {line.of for line in c.LINES} | {"Amazon"}


def test_every_form_is_the_one_that_its_side_judged():
    """Each outcome is built as one of the sides was, for a group of small shops and for a full shop, and step C compares two sides that differ in the share and the general weights alone. The replay has the ranker and the weights that build.py is set for."""
    for width in (0, *c.WIDTHS):
        for share in (c.BOTH, c.LARGE, c.NEITHER):
            for group in (None, *c.GROUPS):
                side = c.built_of(c.Form(width, share), group)
                assert (side in (c.OURS, c.ALONE)) == (width > 0) and (side in (c.OURS, c.WITHOUT)) == (share == c.BOTH or share == c.LARGE and group not in c.FEW)
        assert c.compared_by(width > 0) == (c.built_of(c.Form(width, c.NEITHER)), c.built_of(c.Form(width, c.BOTH)))
    for width in c.WIDTHS:
        for side, form in c.forms(width).items():
            own = c.sc.sides_of()[c.replayed(width)[side]]
            assert all(hasattr(build, name) for name in form.sets())  # a constant that build.py has not would change nothing
            assert own.share == (form.share == c.BOTH) and own.ranker == (f"{width} partners" if form.partners else c.sc.TODAY) and form.sets()["PARTNERS"] == form.partners in (0, width)


def widths_kept(work, name, answers):
    """What widths keeps of a shop for each seed: answers gives the lists by width and way to ask."""
    for seed in c.SEEDS:
        (at := work / "full" / name / str(seed)).mkdir(parents=True, exist_ok=True)
        (at / "widths.json").write_text(json.dumps({n: {"answers": {how: lists if how == c.MOMENT else [[(i, 0., False) for i in x] for x in (*lists, ["a"])] for how, lists in answers(n, seed).items()}, "again": 60} for n in c.WIDTHS}))


def test_step_w_counts_the_new_items_of_either_width_and_keeps_its_choice(tmp_path, monkeypatch):
    """By a plain loop over a shop's orders, and the choice that the later steps were built by does not change with them. With as many right items either way the narrower stays."""
    c.write_lines(tmp_path, "X5-5", orders(3, 4))
    rows, start = c.case("X5-5", tmp_path)
    had, bought = ({u: {i for v, i, t in rows if v == u and (t < start) == before} for u in {u for u, *_ in rows}} for before in (True, False))
    users = sorted(u for u in had if had[u] and bought[u])
    new, items = {u: sorted(bought[u] - had[u]) for u in users}, sorted({i for _, i, _ in rows})

    def ten(u, many):
        return [*(some := new[u][:many]), *[i for i in items if i not in had[u] | bought[u]][: 10 - len(some)]]
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)
    for more, width in ((0, 5), (3, 10)):
        widths_kept(tmp_path, "X5-5", lambda n, seed, more=more: {"without own": [ten(u, 1 + (more + (seed == 1)) * (n == 10)) for u in users], c.MOMENT: [ten(u, n == 10) for u in users], "own auto": []})
        want = [sum(len(new[u][: 1 + (more + (seed == 1)) * (n == 10)]) for u in users for seed in c.SEEDS) / 3 for n in c.WIDTHS]
        got, right = c.widths_of(tmp_path, ["X5-5"])
        assert got[0].tolist() == [f"X5-5 {u}" for u in users] and all(np.isclose(right["without own", n][0].sum(), x) for n, x in zip(c.WIDTHS, want))
        assert [right[c.MOMENT, n][0].sum() for n in c.WIDTHS] == [0, sum(map(bool, new.values()))]
        x = c.width_change(tmp_path, ["X5-5"])
        assert np.isclose(x[0], want[1] / want[0] - 1) and x[1] < x[0] < x[2]
        monkeypatch.setattr(c, "LUCK", c.LUCK | {"X5": 9. if more == 0 else 0.})  # the first gain is within the luck of the rankers
        assert c.width_of(tmp_path, ["X5-5"]) == width
        (tmp_path / "width.json").write_text("7")
        assert c.width_of(tmp_path, ["X5-5"]) == 7
        (tmp_path / "width.json").unlink()


def test_each_side_is_built_as_its_form_says_and_with_the_width_that_was_taken(tmp_path, monkeypatch):
    """A shop of X5 is asked with either width first, and what it is judged by later are the answers of the one that was taken; Iowa's shop, which does not wait for the choice, is built with both. 0.5.0 has its own builder and none of the constants."""
    built = []

    def bundle(tree, data, out, category, seed, sets, **_):
        built.append((tree, seed, sets))
        return len(built) - 1
    monkeypatch.setattr(c.sh, "bundle", bundle)
    monkeypatch.setattr(c, "gateway", lambda to, tree, version, data: contextlib.nullcontext(tree))
    monkeypatch.setattr(c.own, "ask", lambda tree, version, *_, **asked: [{"id": [*built[version], asked.get("own")], "score": 1}] if tree == built[version][0] else None)
    monkeypatch.setattr(c, "at_moments", lambda tree, version, rows, users: [[built[version][2]]])
    monkeypatch.setattr(c, "taught_by", lambda to: 60 + built[-1][2]["PARTNERS"])
    weights = {"FEW_ARE_DRAWN": False, "ENOUGH": c.math.inf}
    for name in ("X5-5", "Iowa"):
        c.write_lines(tmp_path, name, orders(3, 4))
        if name == "X5-5":
            c.widths((name, 2, ("new", "old"), tmp_path))
            assert built == [("new", 2, {"PARTNERS": n}) for n in c.WIDTHS]
        built.append(None)
        c.asked((name, 2, (10,) if name == "X5-5" else c.WIDTHS, ("new", "old"), tmp_path))
        d = json.loads((tmp_path / "full" / name / "2/answers.json").read_text())
        want = {c.THEIRS: ("old", {}), **{c.named(c.OURS, n): ("new", {"PARTNERS": n}) for n in c.WIDTHS}, **{c.named(c.ALONE, n): ("new", {"PARTNERS": n} | weights) for n in ((10,) if name == "X5-5" else c.WIDTHS)}, c.WITHOUT: ("new", {"PARTNERS": 0})}
        assert d["again"] == 65 and d["sides"].keys() == want.keys() and len(built[built.index(None) + 1 :]) == (3 if name == "X5-5" else 6)
        for key, (tree, sets) in want.items():
            side = key.split(",")[0]
            assert d["sides"][key].keys() == set(c.ASKS[side]) - set(c.ONCE.get(side, ())) | ({c.MOMENT} if side in (c.THEIRS, c.OURS) else set())  # the second seed
            assert all(x == [[[tree, 2, sets, None if how == "without own" else "auto"], 1, False]] for how, some in d["sides"][key].items() if how != c.MOMENT for x in some) and d["sides"][key].get(c.MOMENT, [[sets]]) == [[sets]]
        built.clear()


def test_a_category_s_events_are_counted_for_each_side_and_its_rivals_choose_before(tmp_path, monkeypatch):
    """Right is whether the event's own item is among the ten, for the events whose customer had one before; the bundles take the seeds in turn, and a rival's setting is taken on the 28 days before the judged ones."""
    rows = [(f"u{k % 5}", f"i{k % 3}", T + k * fresh.DAY) for k in range(-60, 90)]
    had, starts, built, asked = np.arange(150 - 60) % 4 > 0, [T, T + ba.SPAN, T + 2 * ba.SPAN], [], []
    monkeypatch.setattr(ba, "of_category", lambda *_: (rows, 60, starts, had))
    monkeypatch.setattr(ba, "split_of", lambda *_: tmp_path)
    monkeypatch.setattr(build, "read_split", lambda *_: [("u", "i", starts[2] - 1)])
    monkeypatch.setattr(c, "bundled", lambda its, tree, data, seed, side, width: built.append((tree, seed, side, width)) or (side, width))

    def replayed(tree, its, version, files, events, asks):
        assert events == [r for r in rows if starts[2] <= r[2] < starts[2] + ba.SPAN]
        return [["i0"] if version == (c.THEIRS, 5) else ["i0", "i1"] if version[1] == 10 else ["i1"] for ask in asks if ask]
    monkeypatch.setattr(ba, "replayed", replayed)
    judged = [r for r, h in zip(rows[60:], had) if h and starts[2] <= r[2] < starts[2] + ba.SPAN]
    monkeypatch.setattr(c.p, "simple", lambda a: asked.append(("simple", a[1])))
    monkeypatch.setattr(c.p, "tried", lambda a: asked.append(("tried", a[1], len(a[2]))))
    monkeypatch.setattr(c.p, "rival", lambda name, k, work: (7, np.full(len(judged), k)))
    monkeypatch.setattr(c.p, "simple_rival", lambda name, k, work: ("", np.full(len(judged), 10 * k)))
    monkeypatch.setattr(c.new_lists, "Events", lambda *_: type("E", (), {"i": np.arange(200), "requests": lambda self, k: np.arange(len(judged)) + (k == 3)})())
    monkeypatch.setattr(c.new_lists, "best_sellers", lambda e, asked_, _, days: np.where((np.arange(len(asked_)) < 5) == (asked_[0] == (days != c.p.SPANS[1])), asked_, -1)[:, None])  # the second of SPANS finds more on the days before and fewer on the judged ones
    c.events_of(("made up", 2, ("new", "old"), tmp_path))
    with np.load(tmp_path / "amazon/made up/2/right.npz") as f:
        assert f["users"].tolist() == [u for u, *_ in judged] and f[c.THEIRS].tolist() == [i == "i0" for _, i, _ in judged] and f[c.named(c.OURS, 10)].tolist() == [i != "i2" for _, i, _ in judged] and f[c.named(c.OURS, 5)].tolist() == [i == "i1" for _, i, _ in judged]
        assert set(f["BM25"]) == {3} and set(f["the simple way"]) == {30} and f["the best sellers"].sum() == 5
    assert built == [("old", 2, c.THEIRS, 5), ("new", 2, c.OURS, 5), ("new", 2, c.OURS, 10)] and asked == [("simple", 2), ("simple", 3), ("tried", 2, len(c.new_lists.SETTINGS)), ("tried", 3, 1)]


class Pool:
    """An executor that runs a task as it is submitted; what its tasks are is kept with them."""

    def __init__(self, jobs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def submit(self, f, x):
        done = Future()
        done.what = x
        try:
            done.set_result(f(x))
        except SystemExit as end:
            done.set_exception(end)
        return done


def test_categories_run_beside_each_other_as_far_as_the_memory_goes(monkeypatch):
    """The largest first, each once, never more at a time than jobs or than there is room for, but one that is larger than the room alone; and an error of one ends the run."""
    beside, ran, needs = [], [], {"small 0": 2, "huge": 12, "large 0": 6, "small 1": 2, "large 1": 6, "small 2": 2, "small 3": 2, "small 4": 2}
    monkeypatch.setattr(c, "workers", Pool)

    def wait(running, return_when):  # the one that began first ends first
        beside.append([x.what for x in running])
        return type("Done", (), {"done": [next(iter(running))]})
    monkeypatch.setattr(c, "wait", wait)
    c.fitting(ran.append, needs, 10, 3)
    assert beside[:4] == [["huge"], ["large 0", "small 0", "small 1"], ["small 0", "small 1", "large 1"], ["small 1", "large 1", "small 2"]]
    assert sorted(ran) == sorted(needs) and max(map(len, beside)) == 3 and all(sum(map(needs.get, some)) <= 10 for some in beside[1:])
    with pytest.raises(SystemExit, match="degraded"):
        c.fitting(lambda x: sys.exit("degraded"), needs, 10, 3)


def test_a_period_of_a_category_takes_memory_by_the_size_of_its_files(tmp_path, monkeypatch):
    """Every other period of each category of the part is given to fitting, with what the machine has but for what is left to all else."""
    given = []
    for name in ("orders", "data"):
        (tmp_path / name).mkdir()
    (tmp_path / "made-of.json").write_text('{"registered": "x", "part": "health"}')
    for name, size in (("Health_and_Household", 7), ("Sports_and_Outdoors", 5)):
        for part in ("train", "valid", "test"):
            (tmp_path / f"data/{name}.{part}.csv.gz").write_bytes(b"x" * size)
    monkeypatch.setattr(c, "ProcessPoolExecutor", lambda *_, **__: contextlib.nullcontext(type("Pool", (), {"map": staticmethod(map)})))
    monkeypatch.setattr(ba, "of_category", lambda data, name: ([], 0, [T, T + ba.SPAN, T + 2 * ba.SPAN], []))
    monkeypatch.setattr(c, "fitting", lambda *a: given.append(a))
    c.answered(tmp_path, "old", 3)
    (f, needs, room, jobs), = given
    assert (f.func, f.args, jobs) == (c.guarded, (c.events_of, tmp_path), 3) and needs == {(name, at, (c.sh.ROOT, "old"), tmp_path): 3 * size * c.TAKES for name, size in (("Health_and_Household", 7), ("Sports_and_Outdoors", 5)) for at in (0, 2)}
    assert 1e9 < room + c.SPARE < 1e13  # bytes


def test_the_steps_of_a_part_wait_for_what_they_read(tmp_path, monkeypatch):
    """The first of X5's shops begins to choose the rivals' settings beside the sides and has chosen them before another reads them, and step W is taken before a side is asked for by its width; Iowa and the small shops do not wait for it and have both."""
    done = []
    monkeypatch.setattr(c, "ProcessPoolExecutor", lambda *_, **__: contextlib.nullcontext(type("P", (), {"map": staticmethod(map), "submit": staticmethod(lambda f, a: done.append(("submit", a[0])) or type("Done", (), {"result": lambda _: f(a)})())})()))
    for name in ("split", "kept_case", "widths", "asked", "small", "tried", "beside", "beside_new"):
        monkeypatch.setattr(c, name, lambda a, name=name: done.append((name, *a[:-1])))
    monkeypatch.setattr(c, "width_of", lambda *_: done.append(("width of",)) or 5)
    (tmp_path / "orders").mkdir()
    for part, names in (("x5", ("X5-5", "X5-6")), ("small", ("Iowa",))):
        (tmp_path / "made-of.json").write_text(json.dumps({"registered": "x", "part": part}))
        for name in names:
            (tmp_path / f"orders/{name}.csv.gz").write_bytes(b"")
        c.answered(tmp_path, "old", 3)
        for q in (tmp_path / "orders").iterdir():
            q.unlink()
        first, steps = names[0], [*done]
        done.clear()
        assert steps.index(("kept_case", names[-1])) + 1 == steps.index(("submit", first)) < min(k for k, x in enumerate(steps) if x[0] in ("widths", "asked")) and [x for x in steps if x[0] == "tried"] == [("tried", first, k) for k in range(4)]
        assert {x[2] for x in steps if x[0] == "asked"} == set(c.SEEDS) and {x[3] for x in steps if x[0] == "asked"} == {(5,) if part == "x5" else c.WIDTHS}
        if part == "x5":
            assert max(k for k, x in enumerate(steps) if x[0] == "widths") < steps.index(("width of",)) < min(k for k, x in enumerate(steps) if x[0] == "asked")
            assert steps.index(("beside_new", "X5-5")) < steps.index(("beside", "X5-6")) < steps.index(("beside_new", "X5-6"))


def cuts(tmp_path, monkeypatch, rows=None, sizes=((15, 2), (20, 2))):
    monkeypatch.setattr(c, "JUDGES", 25)
    monkeypatch.setattr(build, "GOLDEN_CASES", 5)
    rows = rows or [(f"{seed} {u}", i, t) for seed in range(1, 5) for u, i, t in orders(seed, seed + 9)]
    c.cut(tmp_path, "made up", shape.lines_of(rows), [T - ba.SPAN, T], sizes)
    out = {}
    for path in sorted(tmp_path.glob("small/made up/*/orders.json.gz")):
        with gzip.open(path, "rt") as f:
            out[path.parent.name] = json.load(f)
    return rows, out


def test_no_customer_stands_in_two_small_shops(tmp_path, monkeypatch):
    """Nor in two periods, nor is one asked who stands in a shop. A shop has all the orders of its customers until its period ends and none after, and the items have names that say nothing."""
    rows, got = cuts(tmp_path, monkeypatch)
    assert len(got) > 5 and json.loads((tmp_path / "small/made up/cut.json").read_text())["cut"] == 8
    mine, judges = [set(d["mine"]) for d in got.values()], [set(d["judges"]) for d in got.values()]
    assert sum(map(len, mine)) == len(set.union(*mine)) and not set.union(*mine) & set.union(*judges) and all(judges)
    for name, d in got.items():
        n, k, at = map(int, name.split("-"))
        assert d["T"] == [T - ba.SPAN, T][at] and len(d["mine"]) == n
        theirs = [(u, t) for u, _, t in d["rows"] if u in d["mine"]]
        assert sorted(theirs) == sorted((u, t) for u, _, t in rows if u in d["mine"] and t < d["T"] + ba.SPAN)
        assert not {i for _, i, _ in d["rows"]} & {i for _, i, _ in rows}
        assert ss.known_customers([tuple(r) for r in d["rows"] if r[0] in d["mine"] and r[2] < d["T"]]) >= 5
    with pytest.raises(SystemExit, match="over half of its"):
        cuts(tmp_path, monkeypatch, rows, ((100, 1),))


def test_a_shop_that_the_split_refuses_is_counted_and_left_out(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "GOLDEN_CASES", 5)
    _, got = cuts(tmp_path, monkeypatch, sizes=((3, 2),))
    assert not got and json.loads((tmp_path / "small/made up/cut.json").read_text()) == {"cut": 4, "refused by the split": 4}


def test_no_side_learns_from_a_judged_day(tmp_path, monkeypatch):
    """What a bundle is made of, of a full shop and of a small one, holds every order of its customers before the period and none from its first moment on, though there are some on its first day."""
    rows, got = cuts(tmp_path, monkeypatch)
    for name, d in got.items():
        start, export, who = c.given(tmp_path / "small/made up" / name)
        assert start == d["T"] and sorted(export) == sorted((u, i, t) for u, i, t in d["rows"] if u in d["mine"] and t < start)
        assert who["asked"][0] == d["judges"] and set(who["inside"][0]) <= set(d["mine"]) and max(t for *_, t in who["inside"][1]) >= start
    assert any(start <= t < start + fresh.DAY for d in got.values() for start in [d["T"]] for u, _, t in d["rows"] if u in d["mine"])
    rows = [(u, i, t + 20_000 * fresh.DAY) for u, i, t in rows]  # to 2024, since the split takes no time in 1970
    c.write_lines(tmp_path, "X5-5", rows)
    _, start = c.case("X5-5", tmp_path)
    c.split(("X5-5", tmp_path))
    learned = [r for s in ("train", "valid", "test") for r in build.read_split(tmp_path / "full/X5-5/split", s, "Shop")]
    assert sorted(t for *_, t in learned) == sorted(t for *_, t in set(rows) if t < start) and max(t for *_, t in rows) >= start


def test_a_marketplace_s_day_is_one_order(tmp_path, monkeypatch):
    """whole_set joins the lines of a customer's day, whose seconds differ, and has the judged days, which begin where the file's end says."""
    def lines(at, keep):
        for k in range(100):
            for more in (0, 17, 3600):  # seconds
                keep("one", f"item {more}", T + k * fresh.DAY + more * 1000)
    monkeypatch.setitem(shape.SETS, "made up", shape.Set(None, lines, 2))
    x, starts = shape.whole_set("made up", tmp_path)
    assert x.t.tolist() == [T + k * fresh.DAY for k in range(100) for _ in range(3)] and len(x.items) == 3
    assert starts == [(T // fresh.DAY + 100 - 28 * k) * fresh.DAY for k in (2, 1)]


def test_the_rivals_choose_on_the_days_before(monkeypatch):
    """The setting of BM25 and the days of the best sellers are the same whatever is bought on the judged days, and other purchases in the 28 days before them can change the lists."""
    monkeypatch.setattr(ol, "WIDER", {7: (20, 1.2, 0)})
    rows = orders()
    other = [r if r[2] < T else (r[0], "i0", r[2]) for r in rows]
    took = c.tuned(rows, T)
    assert took == c.tuned(other, T) and took[0] in range(1, 8)
    sellers = ol.bestsellers
    monkeypatch.setattr(ol, "bestsellers", lambda some, start, *a: pytest.fail("a later order") if max(t for *_, t in some) >= start else sellers(some, start, *a))
    assert c.tuned(rows, T) == took
    asked, right = c.rivals(rows, T, *took)
    assert right.keys() == set(c.LISTS) and all(x.shape == (len(asked.users), 2) and x.sum() > 0 for x in right.values())
    assert not np.array_equal(right["BM25"], c.rivals(other, T, *took)[1]["BM25"])


def test_iowa_s_lines(tmp_path):
    """A purchase of no bottle and one given back count not at all, a line that comes twice counts once, and a file with other columns ends the run."""
    head = ["invoice_line_no", "ordered_on", "store_no", "item_no", "sales_bottles"]

    def write(*parts):
        with zipfile.ZipFile(tmp_path / "iowa.zip", "w") as z:
            for n, some in enumerate(parts):
                text = io.StringIO()
                csv.writer(text).writerows(some)
                z.writestr(f"part-{n}.csv", text.getvalue())
        return list(c.iowa(tmp_path / "iowa.zip"))
    day = 1_704_067_200_000
    got = write([head, [1, "2024-01-01T00:00:00.000", "s1", "a", 6], [2, "2024-01-01", "s1", "a", 6], [3, "2024-01-01", "s1", "b", 0], [4, "2024-01-02", "s2", "a", -6]], [head, [5, "2024-01-03", "s2", "b", "12"]])
    assert got == [("s1", "a", day), ("s2", "b", day + 2 * fresh.DAY)]
    with pytest.raises(SystemExit, match="no column"):
        write([["store", *head[3:]]])


def test_iowa_s_file_is_the_same_by_what_its_zip_holds(tmp_path, monkeypatch):
    """A zip that is made anew for a request has other times in it, and is the same file. One with another line is another file, and one that came in part is not kept, so that the next start takes it again."""
    def served(line, year, end=None):
        def retrieve(url, path):
            whole = io.BytesIO()
            with zipfile.ZipFile(whole, "w", zipfile.ZIP_DEFLATED) as z:
                for name, text in (("part-2.csv", line), ("part-1.csv", "first")):
                    z.writestr(zipfile.ZipInfo(name, (year, 1, 1, 0, 0, 0)), text)
            path.write_bytes(whole.getvalue()[:end])
        monkeypatch.setattr(c.urllib.request, "urlretrieve", retrieve)
        c.fetched(tmp_path, "iowa.zip", c.IOWA, c.held_by)
        sha = c.build.sha256(kept := tmp_path / "data/iowa.zip")
        kept.unlink()
        return sha
    (tmp_path / "data").mkdir()
    with pytest.raises(zipfile.BadZipFile):
        served("second", 2026, -20)
    assert not (tmp_path / "data/iowa.zip").exists()
    assert served("second", 2026) != served("second", 2027)
    assert json.loads((tmp_path / "downloads.json").read_text()) == {"iowa.zip": c.hashlib.sha256(b"firstsecond").hexdigest()}
    with pytest.raises(SystemExit, match="iowa.zip has SHA-256"):
        served("another", 2027)


def test_a_run_that_is_not_registered_downloads_nothing(tmp_path, monkeypatch):
    def never(*_):
        raise AssertionError("a download")
    monkeypatch.setattr(c.urllib.request, "urlretrieve", never)
    monkeypatch.setattr(c.again.sh, "ROOT", tmp_path)  # no repository
    with pytest.raises(Exception, match="git"):
        c.orders(tmp_path / "work", "x5", "HEAD", None)
    assert not (tmp_path / "work").exists()
    assert not set(c.FULL["X5"]) & set(c.oa.X5) and len(c.FULL["X5"]) == 10


def test_a_draft_is_not_run(tmp_path, monkeypatch):
    """While the registration at the commit says that it is a draft, nothing is downloaded."""
    monkeypatch.setattr(c.urllib.request, "urlretrieve", lambda *_: pytest.fail("a download"))
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    assert c.DRAFT in (c.sh.ROOT / c.REGISTRATION).read_text() or pytest.skip("it is registered")
    monkeypatch.setattr(c.subprocess, "run", lambda *_, **__: type("Done", (), {"stdout": f"# A title\n\n{c.DRAFT} Nothing"}))
    with pytest.raises(SystemExit, match="still a draft"):
        c.orders(tmp_path / "work", "x5", "abc", None)
    assert not (tmp_path / "work").exists()


def test_orders_takes_the_files_of_its_part_and_no_other(tmp_path, monkeypatch):
    """Each part of a registered run, with files of a few lines in the place of the downloads: their SHA-256 are those of the part's own files, X5's customers have the remainders 5 to 14, its file is gone, and a second start downloads nothing."""
    took = []

    def retrieve(url, path):
        took.append(url)
        with zipfile.ZipFile(path, "w") as z:
            if url == c.again.X5_URL:
                z.writestr("data/purchases.csv", "client_id,product_id,transaction_datetime,product_quantity\n" + "".join(f"u{n},a,2019-03-01T10:00:00,1\n" for n in range(400)))
            else:
                z.writestr("part.csv", "store_no,item_no,ordered_on,sales_bottles\ns1,a,2024-01-01,6\n")

    def whole_set(name, data):
        (at := data / name).mkdir(parents=True)
        for file in [f"{month}.sha256" for month in c.MONTHS] if name == "marketplace" else ["set.zip"]:
            (at / file).write_text(f"{name}  -\n")
        return name, [0]

    def cut(work, name, lines, starts, sizes):
        (to := work / "small" / name).mkdir(parents=True)
        (to / "cut.json").write_text(json.dumps([lines, starts, sizes]))
    monkeypatch.setattr(c.urllib.request, "urlretrieve", retrieve)
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    monkeypatch.setattr(c.subprocess, "run", lambda *_, **__: type("Done", (), {"stdout": "# A registration"}))
    monkeypatch.setattr(c.shape, "whole_set", whole_set)
    monkeypatch.setattr(c, "cut", cut)
    monkeypatch.setattr(c, "KNOWN", {})
    for part in c.PARTS:
        c.orders(work := tmp_path / part, part, "abc", None)
        first, noted = len(took), json.loads((work / "downloads.json").read_text())
        c.orders(work, part, "abc", None)
        assert len(took) == first and noted == json.loads((work / "downloads.json").read_text()) and noted.keys() == c.downloads_of(part, False)
        assert [x.split()[:2] for x in (work / "starts.txt").read_text().splitlines()] == [["orders", "begins"], ["orders", "ends"]] * 2
        if part == "small":
            assert noted["iowa.zip"] == c.held_by(work / "data/iowa.zip") and c.lines_of(work, "Iowa") and {name: json.loads((work / "small" / name / "cut.json").read_text())[2] for name in c.SMALL} == json.loads(json.dumps(c.SMALL))
    assert len(took) == len(set(took)) == 1 + 1 + 12 and not (tmp_path / "x5/data" / c.again.X5_FILE).exists()
    for rest in range(5, 15):
        assert (rows := c.lines_of(tmp_path / "x5", f"X5-{rest}")) and all(int(c.hashlib.sha256(u.encode()).hexdigest(), 16) % 20 == rest for u, *_ in rows)


def test_the_draws_have_the_intervals_of_the_table(monkeypatch):
    """interval is change_of's by the variance, for a small change and for a large one, shops_interval over_shops', and a change scaled to a worth has it."""
    rng = np.random.default_rng(0)
    a = rng.poisson(3, 20_000).astype(float)
    b = a + rng.integers(-1, 2, len(a)) * (a > 1)
    monkeypatch.setattr(c.sh, "RESAMPLES", 2000)
    was = b.sum() / a.sum() - 1
    for worth in (was, .6):
        assert np.allclose(c.interval(a, b, worth, 1 + was), ba.change_of(a, b * (1 + worth) / (1 + was), np.arange(len(a))), atol=3e-4)
    assert np.isclose(c.interval(a, b, -.01, 1 + was)[0], -.01)
    x = np.stack([rng.poisson(50, 40), rng.poisson(60, 40)], 1).astype(float)
    cell = [ss.Counted("", "", 0, 0, True, {"asked": {"one": np.array([p, 0, 0, 9]), "other": np.array([q, 0, 0, 9])}}) for p, q in x]
    monkeypatch.setattr(c, "RESAMPLED", 4000)
    assert np.allclose(c.shops_interval(rng, [x, x]), ss.over_shops([cell, cell], "asked", "other", "one"), atol=.006)


def made_up_shops(rng, group, losing, means=((400, 100), (400, 100)), unchanged=()):
    """Shops of two sets, and in each of its others and of its own customers what 0.5.0 finds, own items and new, by the set's means, and what the candidate does: losing gives by who is asked how many new ones it loses and how many own ones it finds more, but for the sets unchanged."""
    return [ss.Counted(source, group, 0, 0, True, {w: {f"own auto/{c.THEIRS}": np.array([a, b, 0, 1000]), f"own auto/{c.OURS}": np.array([a + found, b - lost, 0, 1000])} for w, some in losing.items() for (lost, found), (a, b) in [((0, 0) if source in unchanged else some, rng.poisson(mean))]})
            for source, mean in zip(("one", "other"), means) for _ in range(60)]


def test_a_small_shop_s_change_is_the_candidate_s_over_0_5_0():
    """By who is asked, as a plain sum over the shops has it, and by the sign: a candidate that finds more stands above."""
    shops_ = made_up_shops(np.random.default_rng(4), "1 to 9", {"asked": (0, 40), "inside": (30, 10)})
    got = c.small_changes(shops_, c.THEIRS, c.OURS)
    assert got.keys() == {("1 to 9", who) for who in ("others", "its own", c.NEW)}
    for w, title in ss.WHO.items():
        a, b = ([sum(x.who[w][f"own auto/{side}"][:2].sum() for x in shops_ if x.source == source) for source in ("one", "other")] for side in (c.THEIRS, c.OURS))
        change, low, high = got["1 to 9", title]
        assert np.isclose(change, np.mean(np.array(b) / a) - 1) and low <= change <= high and (low > .06 if w == "asked" else high < -.03)


def test_the_line_on_new_items_is_d247_s_with_an_interval():
    """It holds where hardly any new item is lost, and where more are lost if two right items come for each beyond the scatter; else not, and never where 15% are lost. It counts others and own customers alike, and has the mean of what a plain sum gives of either set."""
    line = next(line for line in c.LINES if line.for_each)
    for others, own_, holds in (((0, 0), (0, 0), True), ((2, 0), (2, 0), True), ((10, 0), (10, 0), False), ((10, 25), (10, 25), False), ((10, 50), (10, 50), True), ((0, 0), (14, 0), False), ((14, 0), (0, 0), False), ((20, 200), (20, 200), False)):
        shops_ = made_up_shops(np.random.default_rng(3), line.of, {"asked": others, "inside": own_}, ((400, 100), (900, 130)))
        x = c.small_changes(shops_, c.THEIRS, c.OURS)[line.of, line.who]
        assert line.holds(x) == holds, (others, own_, x)
        new, more = [], []
        for source in ("one", "other"):
            (a, b), (after, fresh_) = (sum(sum(z.who[w][f"own auto/{side}"][:2] for z in shops_ if z.source == source) for w in ss.WHO) for side in (c.THEIRS, c.OURS))
            new.append(fresh_ / b - 1)
            more.append((after + fresh_ - a - b) / b)
        assert np.isclose(x[0], np.mean(new)) and x[1] <= x[0] <= x[2] and (np.isclose(x[4], -np.mean(more) / np.mean(new)) if x[0] < 0 else x[4] == np.inf)


def test_a_set_whose_customers_buy_more_does_not_speak_for_the_other():
    """A change by which one set loses half of its right new items is refused, whatever it finds for them, though the other, whose customers buy seven times as many new ones, loses none. Of both together it would be a small loss that four right items more in all pay for."""
    for line in (line for line in c.LINES if line.for_each):
        shops_ = made_up_shops(np.random.default_rng(8), line.of, dict.fromkeys(ss.WHO, (11, 55)), ((40, 22), (300, 155)), ("other",))
        x = c.small_changes(shops_, c.THEIRS, c.OURS)[line.of, line.who]
        assert abs(x[0] + .25) < .01 and not line.holds(x)
        pooled = [sum(z.who[w][f"own auto/{side}"][1] for z in shops_ for w in ss.WHO) for side in (c.THEIRS, c.OURS)]
        assert pooled[1] / pooled[0] - 1 > -.1
        assert line.holds(c.small_changes(made_up_shops(np.random.default_rng(8), line.of, dict.fromkeys(ss.WHO, (0, 0)), ((40, 22), (300, 155))), c.THEIRS, c.OURS)[line.of, line.who])


def test_a_small_shop_is_counted_on_the_lists_that_are_held_to_the_gateways(tmp_path, monkeypatch):
    """What small counts of a side for a shop's own customers is, by a plain loop over its orders, what the customers buy of the lists that it holds to that side's gateway. The sides differ as their forms say: without own by the column alone, and with "auto" each from the others."""
    monkeypatch.setattr(ol, "WIDER", {7: (20, 1.2, 0)})
    monkeypatch.setattr(c.p, "SETTINGS", {n: c.p.SETTINGS[n] for n in (1, 2, 7)})
    monkeypatch.setattr(build, "SEED", 1)
    _, got = cuts(tmp_path, monkeypatch, sizes=((60, 1),))
    held, trees = {}, ("new", "old")
    monkeypatch.setattr(c.ba, "split_of", lambda *_: None)
    monkeypatch.setattr(c, "served", lambda to, tree, data, seed, side, width, users, T, lists: held.update({c.named(side, width): (tree, users, lists)}) or np.full(3, len(users) + width))
    name, d = max(got.items(), key=lambda x: len(x[1]["rows"]))
    c.small((to := tmp_path / "small/made up" / name, trees))
    assert held.keys() == c.sides_at(c.WIDTHS).keys() and len(held) == 6 and all((tree == "old") == (side == c.THEIRS) for side, (tree, *_) in held.items())
    with np.load(to / "right.npz") as f:
        for side, (_, users, lists) in held.items():
            had, bought = ({u: {i for v, i, t in d["rows"] if v == u and (t < d["T"]) == before} for u in users} for before in (True, False))
            for how, theirs in lists.items():
                assert f[f"inside/{how}/{side}"].tolist() == [[len(set(x) & bought[u] & had[u]), len((set(x) & bought[u]) - had[u])] for u, x in zip(users, theirs)]
        assert f[f"inside/own auto/{c.THEIRS}"].sum() > 0 and [x[0] for x in f["same"].tolist()] == [len(users) + n for _, n in c.sides_at(c.WIDTHS).values()]
        assert all(f"inside/without own/{n}" in f.files for n in c.NEW_LISTS) and all(f"inside/own auto/{n}" in f.files for n in c.LISTS)
    lists = {side: some for side, (*_, some) in held.items()}
    for n in c.WIDTHS:
        assert lists[c.THEIRS]["without own"] == lists[c.WITHOUT]["without own"] != lists[c.named(c.OURS, n)]["without own"] == lists[c.named(c.ALONE, n)]["without own"]
        assert lists[c.named(c.ALONE, n)]["own auto"] != lists[c.named(c.OURS, n)]["own auto"]
    auto = [lists[c.named(side, 10)]["own auto"] for side in c.ASKS]
    assert all(a != b for k, a in enumerate(auto) for b in auto[:k]) and lists[c.named(c.OURS, 5)] != lists[c.named(c.OURS, 10)]
    shop = c.shop_of(to)
    assert shop.size["same"].keys() == held.keys() and shop.size["same"][c.named(c.ALONE, 10)][0] == len(users) + 10


def test_an_error_ends_the_run_and_a_break_does_not(tmp_path, monkeypatch):
    """After a degraded answer or any other error of a program no step of the part starts and no figure is written, where a run that was broken off, or lost a worker that the kernel killed, goes on, and how often is noted. A step of another program than orders' does not start either."""
    (tmp_path / "made-of.json").write_text(json.dumps({"rehearsal": c.OLD, "part": "x5"}))
    monkeypatch.setattr(c.sh, "head", lambda *_: c.OLD)
    monkeypatch.setattr(c.subprocess, "run", lambda *_, **__: None)
    for end in (AssertionError, KeyboardInterrupt, c.own.Killed, None, SystemExit):
        monkeypatch.setattr(c, "answered", lambda *_, end=end: None if end is None else (_ for _ in ()).throw(end("degraded")))
        if end is None:
            c.ask(tmp_path, tmp_path, 1)
        else:
            with pytest.raises(end):
                c.ask(tmp_path, tmp_path, 1)
        if end is AssertionError:
            assert (tmp_path / "stopped.txt").read_text() == "AssertionError: degraded\n"
            (tmp_path / "stopped.txt").unlink()
            (tmp_path / "starts.txt").unlink()
        assert (tmp_path / "stopped.txt").exists() == (end is SystemExit)
    assert [x.rsplit(" ", 1)[0] for x in (tmp_path / "starts.txt").read_text().splitlines()] == [*["ask begins"] * 3, "ask ends", "ask begins"] and "degraded" in (tmp_path / "stopped.txt").read_text()
    steps = lambda: c.ask(tmp_path, tmp_path, 1), lambda: c.figures(tmp_path, tmp_path / "x5.json.gz")
    for step in steps:
        with pytest.raises(SystemExit, match="nothing is decided and no figure is written"):
            step()
    (tmp_path / "stopped.txt").unlink()
    for made in ({"rehearsal": "abc", "part": "x5"}, {"registered": "abc", "part": "x5"}):
        (tmp_path / "made-of.json").write_text(json.dumps(made))
        monkeypatch.setattr(c.again, "registered", lambda commit: sys.exit(f"not as in {commit}"))
        for step in steps:
            with pytest.raises(SystemExit, match="abc"):
                step()
    assert not (tmp_path / "x5.json.gz").exists()


KILLED = """
import json, pathlib, shutil, subprocess, sys, time, types
sys.path.insert(0, {tools!r})
import own


def one(a):
    \"\"\"A result as a small shop's is made: a gateway, a builder that takes its time, and the figures of what the builder wrote.\"\"\"
    import numpy as np
    k, work = a
    if (out := work / f"{{k}}.npz").exists():
        return
    shutil.rmtree(to := work / f"its-{{k}}", ignore_errors=True)
    to.mkdir()
    gateway = subprocess.Popen(own.tied(["/bin/sleep", "600"]))
    subprocess.run(own.tied([sys.executable, "-S", "-c", "import sys, time\\nfor n in range(20):\\n    print(n, file=open(sys.argv[1], 'a'))\\n    time.sleep(.01)", to / "bundle"]), check=True)
    time.sleep(.1)
    np.savez(to / "right.npz", right=np.loadtxt(to / "bundle") * k)
    (to / "right.npz").rename(out)
    gateway.terminate()
    gateway.wait()
    shutil.rmtree(to)


if __name__ == "__main__":
    import candidate as c
    work = pathlib.Path(sys.argv[1])

    def answered(work, old, jobs):
        assert not c.left_in(work), "a second set of processes"
        print("goes on", flush=True)
        with c.workers(jobs) as ex:  # all but the first are started by the pool's own thread
            list(ex.map(one, [(k, work) for k in range(20)]))
        c.fitting(one, {{(k, work): 1 for k in range(20, 32)}}, 2, jobs)
    c.answered, c.begun, c.sh.head, c.subprocess = answered, lambda *_: None, lambda *_: c.OLD, types.SimpleNamespace(run=lambda *_, **__: None)
    c.ask(work, work, 3)
"""


def test_a_bundle_that_was_broken_off_is_made_anew(tmp_path, monkeypatch):
    """What the builder said is written last: a bundle with it is taken as it is, and one without it is thrown away, whole or not, since nobody could say who taught it."""
    built = []

    def bundle(tree, data, out, category, seed, sets, **_):
        assert not out.exists()
        (out / "v2").mkdir(parents=True)
        (out / "v2/manifest.json").write_text("{}")
        (out / "said.txt").write_text("build: none")
        built.append(sets)
        return "v2"
    monkeypatch.setattr(c.sh, "bundle", bundle)
    for name in ("tmp1", "v1"):
        (tmp_path / "bundle" / name).mkdir(parents=True)
        (tmp_path / "bundle" / name / "manifest.json").write_text("{}")
    assert [c.bundled(tmp_path, "tree", "data", 1, c.OURS, 10) for _ in range(3)] == ["v2"] * 3 and built == [c.Form(10).sets()]


def test_a_pool_starts_a_process_for_each_task(monkeypatch):
    """Two tasks for one would leave Python 3.13.14's pool without any after the first few."""
    asked = []
    monkeypatch.setattr(c, "ProcessPoolExecutor", lambda *_, **how: contextlib.nullcontext(asked.append(how)))
    with c.workers(3):
        assert asked == [{"max_tasks_per_child": 1, "initializer": c.own.tie, "initargs": (os.getpid(),)}]


ENDS = """
import os, pathlib, sys, time, types
sys.path.insert(0, {tools!r})


def task(a):
    \"\"\"A small shop's work, which ends as the shop's file says.\"\"\"
    to, _ = a
    if (to / "right.npz").exists():
        return
    who, _, how = (to / "how").read_text().partition(" ")
    if who == "degraded":
        sys.exit("degraded")
    if who == "worker":
        os.kill(os.getpid(), int(how))
    if who == "builder":
        import short_histories as sh
        sh.bundle(to, "data", to / "bundle", "Shop")
    if who == "gateway":
        import own
        import short_histories as sh
        with own.gateway(to, "v", [], (sh.free_port(), sh.free_port()), (), to / "gateway") as g:
            own.ask(g, "v", "/v1/recommend")
    if who == "slow":
        time.sleep(60)
    (to / "right.npz").write_bytes(b"done")


if __name__ == "__main__":
    import candidate as c
    c.small, c.sh.head, c.subprocess = task, lambda *_: c.OLD, types.SimpleNamespace(run=lambda *_, **__: None)
    c.ask(pathlib.Path(sys.argv[1]), pathlib.Path(), 3)
"""
A_BUILDER = """
import os, pathlib


def main(*_, **__):
    how = pathlib.Path(__file__).parents[2].joinpath("how").read_text().split()[1]
    if how == "error":
        raise ValueError("the builder's own")
    os.kill(os.getpid(), int(how))
"""
A_GATEWAY = """#!{python} -S
import http.server, os, pathlib, sys
who, how, when = pathlib.Path(__file__).with_name("how").read_text().split()


def end():
    os.kill(os.getpid(), 9) if how == "9" else os._exit(int(how))


class Gateway(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        end()

    def log_message(self, *_):
        pass


if when == "first":
    end()
http.server.HTTPServer(("127.0.0.1", int(sys.argv[2].split(":")[1])), Gateway).serve_forever()
"""


def shops_that_end(work, *hows):
    """WORK of a part with small shops alone, whose tasks end so."""
    for k, how in enumerate(hows):
        (to := work / f"small/one/{k}").mkdir(parents=True, exist_ok=True)
        (to / "orders.json.gz").touch()
        (to / "how").write_text(how)
        (to / "tools/bundle").mkdir(parents=True, exist_ok=True)
        (to / "tools/bundle/build.py").write_text(A_BUILDER)
        (to / "gateway").write_text(A_GATEWAY.format(python=sys.executable))
        (to / "gateway").chmod(0o755)
    (work / "made-of.json").write_text(json.dumps({"rehearsal": c.OLD, "part": "small"}))
    return work


def test_an_error_stays_where_the_main_process_is_killed_before_it_hears_of_it(tmp_path):
    """One shop's answer is degraded while another's work goes on. The main process waits for that and is killed. The same command does not go on, though every shop would do well now."""
    (script := tmp_path / "ends.py").write_text(ENDS.format(tools=str(c.HERE)))
    work = shops_that_end(tmp_path / "work", "degraded", "slow")
    with subprocess.Popen([sys.executable, script, work], stderr=subprocess.DEVNULL) as run:
        until = time.time() + 15
        while not (work / "stopped.txt").exists() and time.time() < until:
            time.sleep(.05)
        assert run.poll() is None
        run.kill()
    again_ = subprocess.run([sys.executable, script, shops_that_end(work, "well", "well")], capture_output=True, text=True, timeout=120)
    assert again_.returncode == 1 and "nothing is decided" in again_.stderr and (work / "stopped.txt").read_text() == "SystemExit: degraded\n"


def test_every_task_of_a_part_writes_its_own_error_down(tmp_path, monkeypatch):
    """The first error stands, and no kind of task goes without what writes it."""
    given = []
    pool = type("Pool", (), {"map": staticmethod(lambda f, some: given.append(f) or []), "submit": staticmethod(lambda f, a: given.append(f) or type("Done", (), {"result": lambda _: None})())})
    monkeypatch.setattr(c, "workers", lambda _: contextlib.nullcontext(pool))
    monkeypatch.setattr(c, "fitting", lambda f, *_: given.append(f))
    monkeypatch.setattr(c, "width_of", lambda *_: 5)
    (tmp_path / "made-of.json").write_text(json.dumps({"registered": "abc", "part": "x5"}))
    (tmp_path / "orders").mkdir()
    for name in ("X5-5", "X5-6"):
        (tmp_path / f"orders/{name}.csv.gz").touch()
    c.answered(tmp_path, "old", 3)
    assert [f.args for f in given] == [(f, tmp_path) for f in (c.split, c.kept_case, c.rivals_of, c.widths, c.asked, c.small, c.events_of, c.rivals_of)] and {f.func for f in given} == {c.guarded}
    for what in ("one", "other"):
        with pytest.raises(ValueError, match=what):
            c.guarded(lambda a: (_ for _ in ()).throw(ValueError(a)), tmp_path, what)
    assert (tmp_path / "stopped.txt").read_text() == "ValueError: one\n" and not [*tmp_path.glob("*.new")]


def test_what_was_killed_goes_on_and_every_other_end_is_an_error(tmp_path):
    """A worker, a builder or a gateway that ends by SIGKILL is a run broken off: nothing is written down, and the same command finishes. By another signal, by an error of its own or by an exit it is an error, after which no step starts."""
    (script := tmp_path / "ends.py").write_text(ENDS.format(tools=str(c.HERE)))
    want = {"worker 9": None, "worker 11": "BrokenProcessPool: ", "worker 15": "BrokenProcessPool: ", "builder 9": None, "builder 11": "SystemExit: ", "builder error": "SystemExit: .*ValueError: the builder's own",
            "gateway 9 first": None, "gateway 9 later": None, "gateway 3 first": "SystemExit: the gateway stopped", "gateway 3 later": "RemoteDisconnected: |ConnectionResetError: "}
    works = {how: shops_that_end(tmp_path / how.replace(" ", "-"), how, "well") for how in want}

    def run(how):
        done = subprocess.run([sys.executable, script, works[how]], capture_output=True, text=True, timeout=120)
        return done.returncode, done.stderr
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        first = dict(zip(want, ex.map(run, want)))
        said = {how: path.read_text() if (path := work / "stopped.txt").exists() else None for how, work in works.items()}
        for how, work in works.items():
            shops_that_end(work, "well", "well")
        second = dict(zip(want, ex.map(run, want)))
    for how, error in want.items():
        assert first[how][0] == 1 and (said[how] is None if error is None else said[how] and re.match(error, said[how], re.S)), (how, said[how], first[how][1][-2000:])
        assert second[how][0] == (error is not None), (how, second[how][1][-2000:])
        assert len([*works[how].glob("small/*/*/right.npz")]) == 2 or error


def test_a_run_that_is_killed_goes_on_alone(tmp_path, monkeypatch):
    """Ten times the main process is killed where it stands and the same command started at once. No worker, builder or gateway of a killed one is there when the next goes on, and at the end every result is the one of a run in one go. While one runs a second ask and orders end with its name and have touched nothing, and figures reads what is there."""
    (script := tmp_path / "killed.py").write_text(KILLED.format(tools=str(c.HERE)))

    def begun(work):
        run = subprocess.Popen([sys.executable, script, work], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert run.stdout.readline() == "goes on\n", run.stderr.read()
        return run

    def results(work):
        return {q.name: c.digest(q) for q in work.glob("*.npz")}
    whole, broken = tmp_path / "whole", tmp_path / "broken"
    for work in (whole, broken):
        work.mkdir()
    run = begun(whole)
    assert run.wait(120) == 0 and len(want := results(whole)) == 32 and not c.left_in(whole)
    rng, seen = np.random.default_rng(7), []
    for _ in range(10):
        run = begun(broken)
        time.sleep(rng.uniform(.3, 1))
        seen.append(len(c.left_in(broken)))
        run.kill()
        if rng.random() < .5:  # the kernel ends what it had started, before a next one looks for it
            run.wait()
            until = time.time() + 5
            while c.left_in(broken) and time.time() < until:
                time.sleep(.01)
            assert not c.left_in(broken)
    assert max(seen) > 3, seen  # the three workers, and a builder or a gateway of theirs
    assert 0 < len(results(broken)) < 32, "it was killed too late"
    run = begun(broken)
    held = f"held by process {run.pid}, `ask` since .*Nothing was touched"
    second = subprocess.run([sys.executable, script, broken], capture_output=True, text=True)
    assert second.returncode == 1 and re.search(held, second.stderr) and not second.stdout
    (broken / "made-of.json").write_text(made := json.dumps({"rehearsal": "abc", "read": str(tmp_path), "part": "health"}))
    monkeypatch.setattr(c.sh, "head", lambda *_: "abc")
    with pytest.raises(SystemExit, match=held):
        c.orders(broken, "health", None, tmp_path)
    for name, text in (("starts.txt", "orders begins 2027-01-01T00:00:00Z\n"), ("downloads.json", "{}")):
        (broken / name).write_text(text)
    monkeypatch.setattr(c, "results", lambda *_: [broken / f"{k}.npz" for k in range(33)])
    c.figures(broken, tmp_path / "beside.gz")
    assert 0 < len(c.read_part(tmp_path / "beside.gz")["results"]) < 33 and run.poll() is None, "it was over too soon"
    assert run.wait(120) == 0 and results(broken) == want and not c.left_in(broken)
    assert not (broken / "stopped.txt").exists() and (broken / "made-of.json").read_text() == made


def test_a_process_whose_parent_is_gone_does_not_start():
    """What starts a worker, a gateway or a builder may have ended before the kernel was told to end it with it."""
    for args in ([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(c.HERE)!r}); import own; own.tie(1); print('on')"], [*c.own.tied(["/bin/echo", "on"])[:5], "1", "/bin/echo", "on"]):
        done = subprocess.run(args, capture_output=True, text=True)
        assert done.returncode == 1 and not done.stdout
    assert subprocess.run(c.own.tied(["/bin/echo", "on"]), capture_output=True, text=True).stdout == "on\n"


def test_builders_and_gateways_end_with_the_run(tmp_path, monkeypatch):
    started = []

    def start(args, **_):
        started.append(args)
        raise InterruptedError
    monkeypatch.setattr(subprocess, "run", start)
    monkeypatch.setattr(subprocess, "Popen", start)
    with pytest.raises(InterruptedError):
        c.sh.bundle(tmp_path, "data", tmp_path, "Shop")
    with pytest.raises(InterruptedError), c.gateway(tmp_path, tmp_path, "v", tmp_path):
        pass
    first = c.own.tied(["it"])[:-1]
    assert [args[:len(first)] for args in started] == [first] * 2 and [args[len(first)] for args in started] == [sys.executable, str(tmp_path / "bin/gateway")]


def test_what_is_left_of_a_step_is_ended_before_the_next_goes_on(tmp_path, monkeypatch):
    """A process of another step for this WORK is found by its environment, but none for another one, and none that this process started: Python has one of its own beside its workers. The next step goes on when it is gone, and where it does not end the step does, and has touched nothing."""
    at = {**os.environ, c.TAG: str(tmp_path)}
    with subprocess.Popen(["/bin/sleep", "60"], env=at) as mine, subprocess.Popen(["/bin/sh", "-c", "/bin/sleep 60 & echo $!; wait"], env=at, stdout=subprocess.PIPE, text=True) as shell:
        theirs = int(shell.stdout.readline())
        try:
            assert c.left_in(tmp_path) == [theirs] and not c.left_in(tmp_path / "other") and not c.left_in(tmp_path.parent)
            with monkeypatch.context() as patch:
                patch.setattr(c, "PATIENCE", .3)
                patch.setattr(c.os, "kill", lambda *_: None)
                with pytest.raises(SystemExit, match=f"do not end in .*: {theirs}. Nothing was touched"), c.alone(tmp_path, "ask"):
                    pytest.fail("it went on")
            with c.alone(tmp_path, "ask"):
                assert not c.left_in(tmp_path) and mine.poll() is None
        finally:
            mine.kill()
            shell.kill()


def test_the_parts_have_every_set_of_the_registration_once():
    """And a rehearsal's have others, all of which were read before."""
    for part in c.PARTS.values():
        assert len(part) == 3
    full, small_, categories = zip(*c.PARTS.values())
    assert [x for some in full for x in some.items()] == [*c.FULL.items()] and [x for some in small_ for x in some.items()] == [*c.SMALL.items()] and sorted(x for some in categories for x in some) == sorted(c.CATEGORIES)
    assert c.PARTS.keys() == c.REHEARSED.keys() and not set(c.CATEGORIES) & {x for *_, some in c.REHEARSED.values() for x in some}
    assert [c.first_of(n) for n in ("X5-5", "X5-14", "Iowa", "X5-0", "uci")] == ["X5-5", "X5-5", "Iowa", "X5-0", "uci"]
    files = [c.downloads_of(part, False) for part in c.PARTS]
    assert len(set().union(*files)) == sum(map(len, files)) == 1 + 1 + 7 + 1 + 12 and c.KNOWN.keys() < set().union(*files)


def test_a_file_that_was_read_before_is_the_same_file_still(tmp_path, monkeypatch):
    """One that shape.md or confirm.md knows has their SHA-256, and one that is taken a second time for a part has the first one's, or the run ends."""
    root = c.sh.ROOT / "bench-results"
    said = (root / "again/confirm.md").read_text() + (root / "small-shops/shape.md").read_text()
    assert all(sha in said for sha in c.KNOWN.values()) and all(f"{name} {sha}" in said for name, sha in c.KNOWN.items() if name.endswith(".csv"))
    c.noted(tmp_path, c.again.X5_FILE, c.KNOWN[c.again.X5_FILE])
    (tmp_path / "data").mkdir()
    for text in (b"one", b"one", b"other"):
        monkeypatch.setattr(c.urllib.request, "urlretrieve", lambda url, path, text=text: path.write_bytes(text))
        if text == b"one":
            c.fetched(tmp_path, "a.csv", "url")
            (tmp_path / "data/a.csv").unlink()
        else:
            with pytest.raises(SystemExit, match="a.csv has SHA-256"):
                c.fetched(tmp_path, "a.csv", "url")
            assert not (tmp_path / "data/a.csv").exists()
    (tmp_path / "new").mkdir()
    for work in (tmp_path, tmp_path / "new"):  # taken before, and for the first time
        with pytest.raises(SystemExit, match="retailhero"):
            c.noted(work, c.again.X5_FILE, "0" * 64)
    assert json.loads((tmp_path / "downloads.json").read_text()).keys() == {c.again.X5_FILE, "a.csv"}


def test_what_a_part_tells_has_no_customer_and_the_changes_of_the_table(monkeypatch):
    """Every change between two lists is to the bit the one that is counted from the requests of the two alone, by the orders before too, and neither a customer nor a request of theirs stands in what a part tells."""
    rng = np.random.default_rng(3)
    monkeypatch.setattr(c.sh, "RESAMPLES", 200)
    users, orders_ = np.array([f"customer {k // 2}" for k in range(500)]), rng.integers(1, 4, 500)
    names = [*c.sides_at(c.WIDTHS), *c.LISTS]
    right = {(how, n): rng.poisson(2, (500, 2)) / 3 for how in ("without own", c.MOMENT, "own auto") for n in names}
    x = c.told(c.Full(users, orders_, right, c.Counter(of=2), 70))
    for who in ("all", "one order", "several orders"):
        k = c.of_orders(orders_, who)
        for how, before, after in (("without own", c.THEIRS, c.named(c.OURS, 5)), (c.MOMENT, "BM25", c.WITHOUT), ("own auto", "list a", c.THEIRS)):
            a, b = right[how, before][k], right[how, after][k]
            assert c.change_in(x, how, before, after, who) == ba.change_of(a[:, 1], b[:, 1], users[k])
            assert how != "own auto" or c.change_in(x, how, before, after, who, "all") == ba.change_of(a.sum(1), b.sum(1), users[k])
        assert x["asked"][who]["requests"] == k.sum() and x["asked"][who]["new"][c.MOMENT]["BM25"] == right[c.MOMENT, "BM25"][k, 1].mean()
    assert c.auto_changes(x, c.THEIRS, "list b")["all"] == ba.change_of(right["own auto", c.THEIRS].sum(1), right["own auto", "list b"].sum(1), users)
    of = {n: rng.integers(0, 2, 500).astype(float) for n in (c.THEIRS, *(c.named(c.OURS, n) for n in c.WIDTHS), *c.NEW_LISTS)}
    y = c.told_category(users, of)
    ours = c.named(c.OURS, 10)
    assert tuple(y["changes"][c.THEIRS][ours]) == ba.change_of(of[c.THEIRS], of[ours], users) and y["drawn"].keys() == {c.named(c.OURS, n) for n in c.WIDTHS}
    means = c.sh.resampled([of[c.THEIRS], of[ours]], users)
    assert y["drawn"][ours] == (means[:, 1] / means[:, 0] - 1).tolist()
    said = json.dumps([x, y])
    assert "customer" not in said and json.loads(said) == json.loads(json.dumps(json.loads(said)))


def test_the_width_that_step_w_leaves_out_is_gone_before_a_line_is_counted():
    x = {"own auto/" + key: k for k, key in enumerate(c.sides_at(c.WIDTHS))} | {"BM25": {c.named(c.OURS, 5): [1], c.named(c.OURS, 10): [2]}}
    for n, (ours, alone, new) in {5: (1, 3, [1]), 10: (2, 4, [2])}.items():
        assert c.judged_by(x, n) == {f"own auto/{c.THEIRS}": 0, f"own auto/{c.OURS}": ours, f"own auto/{c.ALONE}": alone, f"own auto/{c.WITHOUT}": 5, "BM25": {c.OURS: new}}


def test_a_full_shop_s_answers_are_counted_over_every_seed(tmp_path):
    """The right items of each side and way to ask are the mean over the seeds, whose lists differ here, as a plain loop has them; the answers that must not change are compared one by one, that to a customer without an order too; and the change of the new items is theirs alone."""
    rows = orders(3, 4)
    c.write_lines(tmp_path, "X5-5", rows)
    rows, start = c.case("X5-5", tmp_path)
    had, bought = ({u: {i for v, i, t in rows if v == u and (t < start) == before} for u in {u for u, *_ in rows}} for before in (True, False))
    users, items = sorted(u for u in had if had[u] and bought[u]), sorted({i for _, i, _ in rows})
    want = {(how, side): np.zeros((len(users), 2)) for side, hows in c.ASKS.items() for how in (*hows, *([c.MOMENT] if side in (c.THEIRS, c.OURS) else [])) if how != "own 5" and (how, side) != ("without own", c.WITHOUT)}
    for seed in c.SEEDS:
        sides = {side: {} for side in c.ASKS}
        for n, (how, side) in enumerate(want):
            lists = [np.random.default_rng((seed, k, n)).permutation(items)[:10].tolist() for k in range(len(users))]
            want[how, side] += [[len(set(x) & bought[u] & had[u]) / 3, len((set(x) & bought[u]) - had[u]) / 3] for u, x in zip(users, lists)]
            sides[side][how] = lists if how == c.MOMENT else [[(i, 0., True) for i in x] for x in (*lists, items[:10])]
        if seed == 1:
            for side in (c.THEIRS, c.WITHOUT):
                sides[side]["own 5"] = [[("x", 1., False)]] * len(users) + [[("x", .5 if side == c.WITHOUT else 1., False)]]  # one score differs, to a customer without an order
            sides[c.WITHOUT]["without own"] = sides[c.THEIRS]["without own"]
        (at := tmp_path / "full/X5-5" / str(seed)).mkdir(parents=True)
        (at / "answers.json").write_text(json.dumps({"users": users, "sides": sides, "again": 60 + seed}))
    np.savez(tmp_path / "full/X5-5/rivals.npz", **dict.fromkeys(c.LISTS, np.zeros((len(users), 2))))
    np.savez(tmp_path / "full/X5-5/new.npz", **{f"{how}/{n}": np.full(len(users), k) for how in (c.START, c.MOMENT) for k, n in enumerate(c.NEW_LISTS)})
    x = c.full_of(tmp_path, ["X5-5"])
    assert x.users.tolist() == [f"X5-5 {u}" for u in users] and x.least == 61 and all(np.allclose(x.right[key], some) for key, some in want.items())
    assert x.right[c.MOMENT, c.NEW_LISTS[2]].tolist() == [[0, 2]] * len(users)
    assert x.same == {"of": 2 * (len(users) + 1), "the same": 2 * (len(users) + 1) - 1} and ("without own", c.WITHOUT) not in x.right
    got, (a, b) = c.auto_changes(c.told(x), c.ALONE, c.OURS), (want["own auto", side] for side in (c.ALONE, c.OURS))
    assert np.isclose(got[c.NEW][0], b[:, 1].sum() / a[:, 1].sum() - 1) and np.isclose(got["all"][0], b.sum() / a.sum() - 1) and abs(got["all"][0] - got[c.NEW][0]) > .01


def test_the_column_is_judged_on_new_items_over_0_5_0(monkeypatch):
    """Step A's lines read the lists without own of 0.5.0 and of the candidate alone, by a plain sum: at the start, of the customers with one order, at the own moment, at each event of a category, and in small shops of others and own customers alike, either set with the same say. The luck of the rankers makes an interval wider and moves no change."""
    rng = np.random.default_rng(2)
    users, orders_ = np.arange(400).astype(str), rng.integers(1, 4, 400)
    right = {(how, side): rng.poisson(3, (400, 2)).astype(float) for how in ("without own", c.MOMENT, "own auto") for side in c.ASKS}
    full = c.Full(users, orders_, right, c.Counter(), 99)
    events = {name: (np.arange(500).astype(str), {side: rng.integers(0, 2, 500).astype(float) for side in (c.THEIRS, c.OURS)}) for name in c.CATEGORIES}
    shops_ = [ss.Counted(source, "1 to 9", 0, 0, True, {w: {f"without own/{side}": np.array([50, rng.poisson(m), 0, 100 * n]) for side in (c.THEIRS, c.OURS)} | {f"own auto/{side}": np.array([*rng.poisson(m, 2), 0, 100 * n]) for side in c.ASKS} for w, n in (("asked", 10), ("inside", 1))}) for source, m in (("one", 30), ("other", 90)) for _ in range(5)]
    got = {}
    for luck in (0., .05):
        monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, luck))
        got[luck] = c.column_changes({"X5": c.told(full), "Iowa": c.told(full)}, {name: c.told_category(*x) for name, x in events.items()}, shops_)

    def change(how, k=slice(None)):
        return right[how, c.OURS][k, 1].sum() / right[how, c.THEIRS][k, 1].sum() - 1
    x = got[0.]
    assert np.allclose([x["X5", who][0] for who in (c.START, "one order", c.MOMENT)], [change("without own"), change("without own", orders_ == 1), change(c.MOMENT)])
    each = [some[c.OURS].sum() / some[c.THEIRS].sum() - 1 for _, some in events.values()]
    assert np.allclose([x["Amazon", name][0] for name in (*c.CATEGORIES, c.MEAN)], [*each, np.mean(each)])
    for who, how, after, cols in ((c.START, "without own", c.OURS, [1]), (c.AUTO, "own auto", c.ALONE, [0, 1])):
        sets = [[sum(z.who[w][f"{how}/{side}"][cols].sum() for z in shops_ if z.source == source) / n for w, n in (("asked", 10), ("inside", 1))] for source in ("one", "other") for side in (c.THEIRS, after)]
        assert np.isclose(x["1 to 9", who][0], np.mean([sum(b) / sum(a) - 1 for a, b in (sets[:2], sets[2:])]))
    a, b = (right["own auto", side].sum() for side in (c.THEIRS, c.ALONE))  # with "auto" the column alone, without the share
    assert np.isclose(x["X5", c.AUTO][0], b / a - 1)
    assert x.keys() == {(line.of, line.who) for line in c.COLUMN if line.of not in c.GROUPS[1:]} | {("Iowa", "one order"), ("Iowa", c.MOMENT)}
    for key, (change_, low, high) in got[.05].items():
        assert change_ == x[key][0] and (low < x[key][1] and high > x[key][2] if key[0] not in c.GROUPS else (low, high) == x[key][1:])


def test_the_lines_over_0_5_0_with_auto_have_the_luck_of_two_rankers(monkeypatch):
    """Each compares 0.5.0 with the side that it is given, on all right items by the orders before and on the new ones, as a plain sum has it. At a full shop the interval has the luck of the rankers where the column makes them two, and in a small one it has none."""
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)
    assert all((line.of, c.AUTO, line.who) in c.LUCK for line in (*c.ALONE_TOO, *c.WHOLE) if line.of not in c.GROUPS)
    rng = np.random.default_rng(2)
    users, orders_, a = np.arange(400).astype(str), rng.integers(1, 4, 400), rng.poisson(3, (400, 2)).astype(float)
    sides = {c.THEIRS: a, c.ALONE: a * (1.01, .9), c.WITHOUT: a * 1.1, c.OURS: a * (1.2, .8)}
    found = {shop: c.told(c.Full(users, orders_, {("own auto", side): x for side, x in sides.items()}, c.Counter(), 99)) for shop in ("X5", "Iowa")}
    shops_ = [ss.Counted(source, "1 to 9", 0, 0, True, {w: {f"own auto/{side}": np.array([*x[k::5].sum(0), 0, 80]) for side, x in sides.items()} for w in ss.WHO}) for source in ("one", "other") for k in range(5)]
    for after in (c.ALONE, c.WITHOUT, c.OURS):
        got = {}
        for luck in (0., .05):
            monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, luck))
            got[luck] = c.over_released(found, shops_, after)
        x = got[0.]
        assert np.isclose(x["X5", "one order"][0], sides[after][orders_ == 1].sum() / a[orders_ == 1].sum() - 1) and np.isclose(x["Iowa", c.NEW][0], sides[after][:, 1].sum() / a[:, 1].sum() - 1) and np.isclose(x["1 to 9", c.NEW][0], sides[after][:, 1].sum() / a[:, 1].sum() - 1, atol=.02)
        assert {(line.of, line.who) for line in (*c.ALONE_TOO, *c.WHOLE) if line.of not in c.GROUPS[1:]} <= x.keys()
        for of, who in x:
            wider = got[.05][of, who][1] < x[of, who][1] - .01
            assert wider == (after != c.WITHOUT and (of, c.AUTO, who) in c.LUCK), (after, of, who)


def test_a_gateway_at_a_customer_s_moment_has_the_orders_until_then_alone():
    """Every order before the moment that a customer is asked for at has been sent, in calls of 1,000 at most, and none of that moment or after it."""
    rows = [(f"u{k % 7}", f"i{k}", T + k // 3) for k in range(5000)] + [("late", "i1", T + 4000), ("late", "i2", T + 4001)]
    first, sent, asked = {}, [], []
    for u, _, t in rows:
        first.setdefault(u, t)

    class Gateway:
        status = 202

        def request(self, _, path, body):
            some = json.loads(body)["events"]
            assert path == "/v1/events" and 0 < len(some) <= 1000
            sent.extend((e["user_id"], e["item_id"], e["ts"]) for e in some)

        def getresponse(self):
            return self

        def read(self):
            return b""

    def answer(g, version, path, user_id, k, ts):
        assert ts == first[user_id] and sent == [r for r in rows if r[2] < ts]
        asked.append(user_id)
        return [{"id": f"for {user_id}"}]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(c.own, "ask", answer)
        assert c.at_moments(Gateway(), "v", rows, ["late", "u3", "u0"]) == [["for late"], ["for u3"], ["for u0"]]
    assert asked == ["u0", "u3", "late"] and len(sent) == 5000


def test_who_taught_a_bundle_is_read_from_what_its_builder_said(tmp_path):
    (tmp_path / "bundle").mkdir()
    for again in (0, 49, 50):
        lessons, scores = lessons_with(again)
        (tmp_path / "bundle/said.txt").write_text(f"build: reading\nbuild: {build.own_worth(lessons, build.own_weights(lessons, scores, build.OWN_GENERAL))}\n")
        assert c.taught_by(tmp_path) == again


def finished(work, shops_, same=9, least=50, wider=.02, built=None, one=1000, x5=lambda right, one: None):
    """The files of the four parts of a run, of whose 3,000 customers so many had one order, with what x5 makes of X5's right items: the wider column finds so much more at X5, every customer of X5 finds a tenth more by the candidate and Iowa's as much, of 9 answers without own so many are the same, and so many customers taught the bundle of which the fewest did. What step W does not take would change every line of the small shops and the categories."""
    users, a = np.arange(3000).astype(str), np.random.default_rng(0).poisson(3, (3000, 2)).astype(float)
    took = built or (10 if wider > 0 else 5)

    def full(shop):
        def more(how, key):
            if shop == "Iowa" or not key.startswith((c.OURS, c.WITHOUT)) or key == c.WITHOUT and how != "own auto":
                return 1
            return 1.1 * (1 + wider * key.endswith(", 10 partners") * (how != c.MOMENT))  # step W reads the start alone
        names = c.sides_at(c.WIDTHS) if shop == "Iowa" else [n for n in c.sides_at(c.WIDTHS) if n != c.named(c.ALONE, 15 - took)]
        right = {(how, n): a * more(how, n) for how in ("without own", "own auto", c.MOMENT) for n in names} | {("own auto", n): a for n in c.LISTS} | {(how, n): a for how in ("without own", c.MOMENT) for n in c.NEW_LISTS}
        orders_ = np.where(users.astype(int) < one, 1, 2 + users.astype(int) % 2)
        if shop == "X5":
            x5(right, orders_ == 1)
        return c.told(c.Full(users, orders_, right, c.Counter({"the same": same, "of": 9}), least if shop == "Iowa" else 99))

    def category(name):
        return c.told_category(users, {c.THEIRS: a[:, 0], c.named(c.OURS, took): a[:, 0] * 1.1, c.named(c.OURS, 15 - took): a[:, 0] * .1} | {n: a[:, 0] * 1.3 for n in c.NEW_LISTS})
    out = []
    for part, (full_, small_, categories) in c.PARTS.items():
        d = {"made of": {"registered": "abc", "part": part}, "program at": "abc", "steps": [f"{what} 2027-01-01T0{k}:00:00Z" for k, what in enumerate(("orders begins", "orders ends", "ask begins", "ask begins", "ask ends"))], "before": [], "results": {}, "downloads": {name: c.KNOWN.get(name, "0" * 64) for name in c.downloads_of(part, False)}, "full": {shop: full(shop) for shop in full_},
             "cut": {name: {"cut": 3} for name in small_}, "small": [x | {"same": {n: x["same"][side] if width in (took, c.WIDTHS[0]) and side in (c.THEIRS, c.WITHOUT) or width == took else [1000, 0, 0] for n, (side, width) in c.sides_at(c.WIDTHS).items()}, "who": {w: {f"{k}, {n} partners": y if n == took else [1e6] * 4 for k, y in some.items() if k.endswith((c.OURS, c.ALONE)) for n in c.WIDTHS} | {k: y for k, y in some.items() if not k.endswith((c.OURS, c.ALONE))} for w, some in x["who"].items()}} for x in shops_ if small_],
             "categories": {name: category(name) for name in categories}}
        out.append(work / f"{part}.json.gz")
        out[-1].write_bytes(gzip.compress(json.dumps(d).encode()))
    return out


def changed(path, of):
    """The file of a part with something else in it."""
    d = json.loads(gzip.decompress(path.read_bytes()))
    of(d)
    (new := path.with_name(f"{len([*path.parent.iterdir()])}-{path.name}")).write_bytes(gzip.compress(json.dumps(d).encode()))
    return new


def test_the_table_says_what_goes_in_or_nothing(tmp_path, monkeypatch):
    """With a small shop's line lost it names the second form, with too few who taught a bundle of a full shop that neither goes in, for that reason and with the figures, and with a line on the column lost that it does not, where the share is judged beside 0.5.0's ranker. It names the simple lists that are ahead for certain. Where an answer without own is not 0.5.0's, or a gateway's lists are others than those counted, or none, or X5's shops were built with another width than step W takes, it ends with the line's name, without a figure and without a file."""
    rng, out = np.random.default_rng(5), tmp_path / "out.md"
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)

    def shops_(others, items=(1000,) * 4, column=1.):
        """Small shops of which others find so many by the share, and all so many new items by the column."""
        def lists(d):
            before, after = (d[f"own auto/{side}"].tolist() for side in (c.THEIRS, c.OURS))
            new = {side: [0, 100 * (column if side in (c.OURS, c.ALONE) else 1), 0, 1000] for side in c.ASKS}
            return {f"own auto/{side}": x for side, x in ((c.THEIRS, before), (c.ALONE, before), (c.WITHOUT, after), (c.OURS, after))} | {f"without own/{side}": x for side, x in new.items()}
        simple = {f"own auto/{n}": [300, 90, 0, 1000] for n in c.LISTS} | {f"without own/{n}": [0, 50, 0, 1000] for n in c.NEW_LISTS}
        return [{"set": x.source, "group": group, "orders": x.orders, "same": {side: [1000, n, n] for side, n in zip(c.ASKS, items)}, "who": {w: lists(d) | (simple if w == "inside" else {}) for w, d in x.who.items()}} for group in c.GROUPS for x in made_up_shops(rng, group, {"asked": others if group != c.GROUPS[2] else (0, 0), "inside": (0, 40)})]
    for others, least, column, wider, want in (((0, 40), 50, 1, .02, c.Form(10, c.BOTH)), ((0, -40), 50, 1, -.02, c.Form(5, c.LARGE)), ((0, 40), 49, 1, .02, c.Form(10, c.NEITHER)), ((0, 40), 50, .9, .02, c.Form(0, c.BOTH))):
        files = finished(tmp_path, shops_(others, column=column), least=least, wider=wider)
        c.table(out, files[::-1])  # in any order
        text = out.read_text()
        assert f"**{want}.**" in text and text.count("`orders` 1 time, `ask` 2 times, from 2027-01-01T00:00:00Z to 2027-01-01T04:00:00Z") == 4 and text.count("too few bought again") == (least < 50) * sum(line.of == "Iowa" for line in (*c.LINES, *c.WHOLE))
        assert "what had been found on it: no part." in text
        assert "`own` \"auto\", {1} over {0}.".format(*c.compared_by(want.partners > 0)) in text and f"The column from {10 if wider > 0 else 5} partners." in text and "| at the start | one order | 1,000 |" in text
        behind = text.split("## Where a simple list is ahead for certain")[1].split("## The orders")[0]
        assert all(behind.count(f"- {name}, at each event, {n}: -15.38%") == 1 for name in c.CATEGORIES for n in c.NEW_LISTS) and "X5" not in behind
        out.unlink()
    lists, good = "the items that are counted", shops_((0, 40))
    x5, small_, health, pet = finished(tmp_path, good)
    c.table(out, (x5, small_, health, changed(pet, lambda d: d["before"].append({"steps": d["steps"], "results": 7}))))  # begun anew with --first
    assert "what had been found on it: **`pet`, 7 results**." in (text := out.read_text()) and text.count("whose 7 results came out the same") == 1
    out.unlink()
    for bad, same, built, name in ((good, 8, None, "is 0.5.0's"), *((shops_((0, 40), tuple(998 if k == side else 1000 for k in range(4))), 9, None, lists) for side in range(4)),
                                   ([x | {"same": dict.fromkeys(c.ASKS, [0, 0, 0])} for x in good], 9, None, lists), (good, 9, 5, "step W takes")):
        files = finished(tmp_path, bad, same, built=built)
        with pytest.raises(SystemExit, match=name) as end:
            c.table(out, files)
        assert not out.exists() and "%" not in str(end.value) and "998" not in str(end.value)
    monkeypatch.setattr(c, "LUCK", c.LUCK | {"X5": 9.})  # the wider one's gain is within the luck of the rankers, so W takes the other
    with pytest.raises(SystemExit, match="step W takes"):
        c.table(out, finished(tmp_path, good))


def registered_lines():
    """{number: (on whom and what, the size as it is written, the luck in percent)} of the tables of section 6: a row speaks of the numbers in its first cell, and what it says once holds for all of them, as does what stands before a colon or a "with". "as 9" is what 9 is, but for what the row says itself."""
    def numbers(cell):
        step = cell[0] if cell[0] in "WA" else ""
        got = [int(n) for n in re.findall(r"\d+", cell)]
        return [step + str(n) for n in (range(got[0], got[1] + 1) if " to " in cell else got)] or ["W"]
    out = {}
    text = (c.sh.ROOT / c.REGISTRATION).read_text().split("\n## 6. ")[1].split("\n## 7. ")[0].split("| | Beside these")[0]
    for row in (line for line in text.splitlines() if re.match(r"\| (W|A?\d)", line)):
        name, whom, size, luck = (x.strip() for x in row.strip("|").split("|"))
        names = numbers(name)
        cells = [x.split("; ") for x in (whom, size, luck)]
        assert all(len(x) in (1, len(names)) for x in cells), row
        if len(cells[0]) > 1 and (first := re.match(r".*?: |(?!.*: ).*? with ", cells[0][0])):
            cells[0][1:] = [first[0] + x for x in cells[0][1:]]
        for k, n in enumerate(names):
            whom_, size_, luck_ = (x[k % len(x)] for x in cells)
            if like := re.match(r"(?:as )?(\d+)$", whom_):
                whom_, size_ = out[like[1]][0], size_ or out[like[1]][1]
            out[n] = whom_, size_, float(luck_.rstrip("%") or 0)
    return out


def test_the_program_has_the_lines_of_the_registration(tmp_path, monkeypatch):
    """Each line of section 6 is one of RULE's, in the order of its number: on the shop, the customers and the items that the table names, with its size, and with its luck in the interval that is judged, or with none. The rest of the program's lines there are none. A set speaks in a group from three shops on, as section 5 has it."""
    want, by = registered_lines(), {"W": c.RULE["W"], "A": (*c.COLUMN, *c.ALONE_TOO), "": c.LINES, "whole": c.WHOLE}
    steps = {"W": "W", "A": "A", "": "C", "whole": c.C_WHOLE}
    lines = {f"{k if k != 'whole' else ''}{'' if k == 'W' else n + (19 if k == 'whole' else 1)}": (c.A_AUTO if k == "A" and n >= len(c.COLUMN) else steps[k], line) for k, some in by.items() for n, line in enumerate(some)}
    assert want.keys() == lines.keys() and len(lines) == 1 + 23 + 15 + 12
    seen = {}
    monkeypatch.setattr(c, "lines_table", lambda held, changes, *_: seen.setdefault(len(seen), (held, changes)) and [])
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)
    rng, changes = np.random.default_rng(5), {}

    def small(group):
        def lists(x):
            before, after = (x[f"own auto/{side}"] for side in (c.THEIRS, c.OURS))
            return {f"own auto/{side}": y.tolist() for side, y in ((c.THEIRS, before), (c.ALONE, before), (c.WITHOUT, after), (c.OURS, after))} | {f"without own/{side}": [0, 100, 0, 1000] for side in c.ASKS} | {f"own auto/{n}": [300, 90, 0, 1000] for n in c.LISTS} | {f"without own/{n}": [0, 50, 0, 1000] for n in c.NEW_LISTS}
        return [{"set": x.source, "group": group, "orders": 1, "same": {side: [1000] * 3 for side in c.ASKS}, "who": {w: lists(d) for w, d in x.who.items()}} for x in made_up_shops(rng, group, {"asked": (0, 40), "inside": (0, 40)})]
    files, luck = finished(tmp_path, [x for group in c.GROUPS for x in small(group)]), c.LUCK
    for many in (1, 2):  # twice the luck still lets the column in
        seen.clear()
        monkeypatch.setattr(c, "LUCK", {k: many * x for k, x in luck.items()})
        c.table(tmp_path / f"{many}.md", files)
        changes[many] = {step: some[1] for step, some in zip(("W", "A", c.A_AUTO, "C", c.C_WHOLE), seen.values(), strict=True)}
        assert all(tuple(some[0]) == c.RULE[step] for step, some in zip(changes[many], seen.values()))
    places = {"X5": "X5", "Iowa": "Iowa", "Amazon": "categories", **{group: group for group in c.GROUPS}}
    who = {"one order": "one order", "several orders": "several", c.MOMENT: "own moment", c.NEW: "new", "others": "others", "its own": "its own", c.MEAN: "the mean"}
    for n, (step, line) in lines.items():
        whom, size, luck_ = want[n]
        assert places[line.of] in whom and (line.who not in who or who[line.who] in whom), n
        assert line.who in (c.NEW, c.START, "all", *c.CATEGORIES, c.MEAN, c.WIDER.who, c.AUTO) or not re.search(r"\bnew\b", whom), n
        said = float(re.search(r"[-+]?[\d.]+", size)[0]) / 100 + 0.
        assert said == (line.size if line.gain else -line.size) and line.gain == size.startswith("**"), n
        assert (line.for_each, line.floor) == ((2, .15) if "or above -15% where two are won for one" in size else (None, None)), n
        one, two = (changes[k][step][line.of, line.who] for k in (1, 2))
        added = [math.sqrt(max((x[0] - x[1]) ** 2, 0)) / 1.96 * 100 for x in (one, two)] if line.of not in c.GROUPS else [0., 0.]
        assert np.allclose(added, (luck_, 2 * luck_), atol=1e-6) and (line.of not in c.GROUPS or one == two and not luck_), (n, added, luck_)
    assert "A set counts with three shops or more." in (c.sh.ROOT / c.REGISTRATION).read_text()
    shops_ = [ss.Counted(name, group, 0, 0, True, {}) for group, some in (("1 to 9", {"two": 2, "three": 3}), ("50 or more", {"two": 2})) for name, many in some.items() for _ in range(many)]
    assert [(group, [[x.source for x in cell] for cell in some]) for group, some in c.by_group(shops_)] == [("1 to 9", [["three"] * 3])]
    assert [ss.group_of(n) for n in (1, 9, 10, 49, 50, 5000)] == ["1 to 9"] * 2 + ["10 to 49"] * 2 + ["50 or more"] * 2


def test_the_whole_candidate_loses_nothing_with_auto_that_no_line_sees(tmp_path, monkeypatch):
    """Four candidates of a reader's that every line of before takes, both changes of them, while the whole of them loses with "auto" against 0.5.0: 43% of the new items in small shops, 3.0% of all right items in those with 10 or more, 18% of those of X5's customers with one order, and 31% of X5's new items. None of them goes in whole. The fifth loses in both steps what each allows by itself, and the lines on the whole candidate alone stop it."""
    out = tmp_path / "out.md"
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)

    def shops_(alone, ours, groups):
        """Small shops whose lists with "auto" have so many own items and new ones, by the column alone and by the whole candidate, for 1,000 and 100 by 0.5.0, in groups; the others find a tenth more by the share."""
        def lists(m, bad):
            auto = {c.THEIRS: (1000, 100), c.WITHOUT: (1100, 100), c.ALONE: alone if bad else (1000, 100), c.OURS: ours if bad else (1100, 100)}
            return {f"own auto/{side}": [x * m, y * m, 0, 1000] for side, (x, y) in auto.items()} | {f"without own/{side}": [0, 100 * m, 0, 1000] for side in c.ASKS} | {f"own auto/{n}": [300, 90, 0, 1000] for n in c.LISTS} | {f"without own/{n}": [0, 50, 0, 1000] for n in c.NEW_LISTS}
        return [{"set": name, "group": group, "orders": 100, "same": {side: [1000] * 3 for side in c.ASKS}, "who": {w: lists(m, group in groups) for w in ("asked", "inside")}} for name in c.SMALL for group in c.GROUPS for m in (1, 2, 3)]

    def x5(alone, ours, of=lambda one: slice(None)):
        """X5's right items with "auto", for all or some customers so many times 0.5.0's own and new ones, by the column alone and by the whole candidate."""
        def change(right, one):
            for (how, n), x in right.items():
                if how == "own auto" and n.startswith((c.ALONE, c.OURS)):
                    x[of(one)] = right[how, c.THEIRS][of(one)] * (alone if n.startswith(c.ALONE) else ours)
        return change
    good = shops_((1000, 100), (1100, 100), ())
    both = c.Form(10, c.BOTH)
    for some, how, lost, want in ((shops_((1033, 67), (1093, 57), c.GROUPS), {}, "1 to 9 | new items | -43.00%", c.Form(0, c.BOTH)),
                                  (shops_((985, 98.5), (970, 97), c.GROUPS[1:]), {}, "10 to 49 | others | -3.00%", c.Form(10, c.NEITHER)),
                                  (good, {"one": 30, "x5": x5(.825, .82, lambda one: one)}, "X5 | one order | -18.00%", c.Form(0, c.BOTH)),
                                  (good, {"x5": x5((1.3, .719), (1.5, .69))}, "X5 | new items | -31.00%", c.Form(0, c.BOTH)),
                                  (good, {"one": 30, "x5": x5(.985, .977, lambda one: one)}, "X5 | one order | -2.30%", c.Form(10, c.NEITHER))):
        files = finished(tmp_path, some, **how)
        c.table(out, files)
        text = out.read_text()
        assert f"**{want}.**" in text and f"| {lost}" in text
        out.unlink()
        with monkeypatch.context() as patch:
            patch.setattr(c, "RULE", c.RULE | {c.A_AUTO: (), c.C_WHOLE: ()})
            c.table(out, files)
        assert f"**{both}.**" in out.read_text()
        out.unlink()


def test_a_run_is_judged_with_each_part_once_and_all_of_one_commit(tmp_path, monkeypatch):
    """A part that is not there, or there twice, one of another commit, one without a set or a file of its own, and one that read another file than was read before each end table without a figure, and so does a program that is not the parts'."""
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    monkeypatch.setattr(c.sh, "RESAMPLES", 20)
    x5, small, health, pet = files = finished(tmp_path, [])
    out = tmp_path / "out.md"
    for some, said in (((x5, small, health), "pet is there 0 times"), ((*files, health), "health is there 2 times"), ((x5, small, health, health), "health is there 2 times, pet is there 0 times"),
                       ((x5, small, health, changed(pet, lambda d: d["made of"].update(registered="abd"))), "not of one commit.*abc.*abd"),
                       ((x5, small, health, changed(pet, lambda d: d["categories"].popitem())), "pet has not its own sets"),
                       ((x5, changed(small, lambda d: d["cut"].popitem()), health, pet), "small has not its own sets"),
                       ((x5, small, changed(health, lambda d: d["downloads"].popitem()), pet), "health has not its own sets"),
                       ((x5, small, changed(health, lambda d: d.pop("full")), pet), "health is not whole"), ((x5, small, changed(health, lambda d: d["steps"].pop()), pet), "health is not whole"),
                       ((x5, small, changed(health, lambda d: d["steps"].insert(0, d["steps"][2])), pet), "health is not whole"),
                       ((changed(x5, lambda d: d["downloads"].update({c.again.X5_FILE: "1" * 64})), small, health, pet), "x5 has not its own sets")):
        with pytest.raises(SystemExit, match=said) as end:
            c.table(out, some)
        assert "nothing is decided and no figure is written" in str(end.value) and not out.exists()
    parts, made = c.whole(files[::-1])
    assert [*parts] == [*c.PARTS] and made == {"registered": "abc"}
    monkeypatch.setattr(c.again, "registered", lambda commit: sys.exit(f"not as in {commit}"))
    with pytest.raises(SystemExit, match="not as in abc"):
        c.table(out, files)


def test_a_part_that_begins_anew_finds_what_it_had_found(tmp_path, monkeypatch):
    """Before a part is whole its file has a digest of each result and no figure, which is the same for the same arrays whenever they were written. On another machine each result of the first must come out the same, or no step starts any more; the table says how often that was."""
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    monkeypatch.setattr(c.sh, "RESAMPLES", 20)
    monkeypatch.setattr(c, "periods_of", lambda *_: (0, 2))
    monkeypatch.setattr(c, "files_of", lambda names: [])
    rng = np.random.default_rng(1)
    right = {n: rng.integers(0, 2, 50).astype(float) for n in (c.THEIRS, *(c.named(c.OURS, k) for k in c.WIDTHS), *c.NEW_LISTS)}

    def run(name, some, other=0.):
        """A part of two categories with two periods each, of which some are there."""
        work = tmp_path / name
        (work / "small").mkdir(parents=True)
        (work / "made-of.json").write_text(json.dumps({"registered": "abc", "part": "health", "read": "a path"}))
        (work / "downloads.json").write_text(json.dumps({"a": "1"}))
        for step in ("orders begins", "orders ends", "ask begins", "ask ends"):
            c.at_time(work, step)
        for k, (category, at) in enumerate([(x, at) for x in c.PARTS["health"][2] for at in (0, 2)][:some]):
            (to := work / "amazon" / category / str(at)).mkdir(parents=True)
            np.savez(to / "right.npz", users=np.array([f"customer {n}" for n in range(50)]), **{n: x + other * (k == 1) for n, x in right.items()})
        return work
    c.figures(run("one", 3), tmp_path / "one.gz")
    first = c.read_part(tmp_path / "one.gz")
    assert len(first["results"]) == 3 and "full" not in first and "categories" not in first and "a path" not in json.dumps(first)
    c.figures(run("two", 4), tmp_path / "two.gz", tmp_path / "one.gz")
    second = c.read_part(tmp_path / "two.gz")
    assert second["results"].items() > first["results"].items() and second["categories"].keys() == set(c.PARTS["health"][2]) and "customer" not in json.dumps(second)
    assert "begun before on a machine that was lost, `orders` 1 time, `ask` 1 time, from" in c.story(second) and "whose 3 results came out the same" in c.story(second)
    work = run("three", 4, 1.)
    with pytest.raises(SystemExit, match="not as on the machine before.*amazon/Health_and_Household/2/right.npz$"):
        c.figures(work, tmp_path / "three.gz", tmp_path / "one.gz")
    with pytest.raises(SystemExit, match="failed"):
        c.figures(work, tmp_path / "three.gz")
    assert not (tmp_path / "three.gz").exists()
    (tmp_path / "two/made-of.json").write_text(json.dumps({"registered": "abc", "part": "pet"}))
    with pytest.raises(SystemExit, match="is of"):
        c.figures(tmp_path / "two", tmp_path / "three.gz", tmp_path / "one.gz")


def test_what_a_whole_part_has_written(tmp_path):
    for part, said in (("small", ["small/megamarket/cut.json", "full/Iowa/3/answers.json", "full/Iowa/new.npz"]), ("health", ["amazon/Health_and_Household/0/right.npz"]), ("x5", ["full/X5-14/3/widths.json", "full/X5-5/rivals.npz"])):
        names = [str(q.relative_to(tmp_path)) for q in c.results(tmp_path, *c.PARTS[part])]
        assert set(said) <= set(names) and len(names) == {"x5": 80, "small": 7, "health": 2}[part]


def test_a_loss_of_the_size_is_caught_and_none_passes(monkeypatch):
    """Of registrations drawn from made-up orders on which a change does nothing at the mean, the lines of either step hold in nearly all where it is worth nothing and in next to none where the size is lost. A change that drifts from set to set passes less often where it does no harm, and so does one of rankers with luck."""
    monkeypatch.setattr(c, "EXPECTED", dict.fromkeys(c.GROUPS, 200))
    monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, 0.))
    monkeypatch.setattr(c, "READ", {"one": (100_000, {5: (0., .001), 10: (.5, .001)})})
    rng = np.random.default_rng(1)
    a = rng.poisson(3, (30_000, 2)).astype(float)
    x = np.concatenate([a, a + rng.integers(-1, 2, a.shape) * (a > 0)], 1)

    def full(luck):
        return {shop: {how: (rng.integers(1, 4, len(x)), x, 60_000, {False: luck, True: 0.}) for how in (c.START, c.MOMENT)} for shop in ("X5", "Iowa")}

    def shop():
        a = rng.poisson((.9, .4), (400, 2))
        return {w: np.concatenate([a, np.maximum(a + (rng.random(a.shape) < .02) * rng.choice((-1, 1), a.shape), 0)], 1).astype(float)[:n] for w, n in (("asked", 400), ("inside", 360))}
    small_ = {group: [c.Cell([shop() for _ in range(50)], back) for _ in range(2)] for group, back in c.COMING_BACK.items()}
    for step, lines in c.RULE.items():
        views = [c.View(step, tuple(line for line in lines if (line.who == c.AUTO) == auto), full(0.), small_ if step != "W" else {}, step in ("W", "A") and not auto) for auto in (False, True)]
        found = [c.one_draw((seed, views)) for seed in range(30)]
        for line in lines:
            held = {what: np.mean([some[step, line, what, None] for some in found]) for what in c.WORTH}
            assert held["worth nothing"] < .2 and held["100% of the size lost"] < .2 if line.gain else held["worth nothing"] > .8 and held["100% of the size lost"] < .2, (step, line, held)
        for line in (line for line in lines if line.for_each):
            assert np.mean([some[step, line, "5% lost", c.DRIFT] for some in found]) > np.mean([some[step, line, "5% lost", 0.] for some in found])
    lucky = [c.one_draw((seed, [c.View("C", c.LINES, full(.02), {}, False)])) for seed in range(30)]
    line = next(line for line in c.LINES if (line.of, line.who) == ("X5", "several orders"))
    assert .2 < np.mean([some["C", line, "worth nothing", None] for some in lucky]) < .8
    for step in (c.A_AUTO, c.C_WHOLE):  # the new items have a luck of their own, and the interval that is judged has it too
        news, = (line for line in c.RULE[step] if (line.of, line.who) == ("X5", c.NEW))
        for lucks, known, holds in (({False: 9., True: 0.}, 0., True), ({False: 0., True: 0.}, 9., False)):
            monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, known))
            view = c.View(step, (news,), {"X5": {c.START: (np.ones(len(a)), np.concatenate([a, a], 1), 60_000, lucks)}}, {}, False)
            assert {c.one_draw((seed, [view]))[step, news, "worth nothing", None] for seed in range(9)} == {holds}
    gain = {"X5": {c.START: (np.ones(len(a)), np.concatenate([a, a * 1.02], 1), 60_000, {True: 0.})}}
    for luck, holds in ((0., True), (.02, False)):  # step W, and A as well, have the luck in the interval that is judged, as the table does
        monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, luck))
        assert c.one_draw((0, [c.View("W", (c.WIDER,), gain, {}, True)]))["W", c.WIDER, c.AS_IT_WAS, None] == holds


def test_the_draws_compare_what_the_table_does(monkeypatch):
    """Each line of the rule is drawn once in each step, from the two sides that the table compares for it, with the column from the width that is named, and X5 as it was in the period that is."""
    monkeypatch.setattr(c, "view_of", lambda read, step, lines, lists, new=False, at=1, width=5: (step, lines, lists, new, at))
    views = c.views_of("read")
    assert views.keys() == {(step, title, n) for title in c.PERIODS for step, some in (("W", (None,)), ("A", (5, 10)), ("C", (5, 10, 0))) for n in some}
    for (first, title, n), theirs in views.items():
        for step in {step for step, *_ in theirs}:
            assert sorted((line for k, lines, *_ in theirs if k == step for line in lines), key=str) == sorted(c.RULE[step], key=str)
        for step, lines, lists, new, at in theirs:
            assert at == c.PERIODS[title]
            if step in ("W", "A") and new:
                assert lists == tuple(f"{c.sc.NEW}/{x}" for x in ((c.sc.column(5), c.sc.column(10)) if step == "W" else (c.sc.TODAY, c.sc.column(n)))) and c.AUTO not in {line.who for line in lines}
            else:
                of = {"A": (c.THEIRS, c.ALONE), c.A_AUTO: (c.THEIRS, c.ALONE), "C": (c.ALONE, c.OURS) if n else (c.THEIRS, c.WITHOUT), c.C_WHOLE: (c.THEIRS, c.OURS)}[step]
                assert lists == tuple(f"{c.sc.AUTO}/{c.replayed(n or 5)[side]}" for side in of)
        assert {step for step, *_ in theirs} == {"W": {"W"}, "A": {"A", c.A_AUTO}, "C": {"C", c.C_WHOLE} if n else {"C"}}[first]


def test_a_drawn_shop_has_customers_of_its_own_drawn_anew():
    """Shops drawn from a cell keep what their others find, and of their own customers each gets as many as are asked for, all of that shop. A worth of the new items leaves the own ones as 0.5.0 has them, or adds so many as are to come for each."""
    rng = np.random.default_rng(6)
    cell = c.Cell([{"asked": np.full((1000, 4), k), "inside": np.full((30 + k, 4), k)} for k in range(1, 5)] + [{"asked": np.full((1000, 4), 7)}], 43)
    x = cell.drawn(rng, 500)
    k = x[:, 0, 0] / 1000
    assert set(k) == {1, 2, 3, 4, 7} and (x[:, 0, 4] == 1000).all() and np.array_equal(x[k < 5, 1, :4], np.repeat(43 * k[k < 5, None], 4, 1)) and not x[k == 7, 1].any()
    uneven = c.Cell([{"asked": np.full((1000, 4), k), "inside": np.tile([k, 0, 0, 1], (n, 1))} for k, n in ((1, 10), (9, 990))], 43)
    assert np.allclose(uneven.drawn(rng, 20_000).mean(0), uneven.all / 2, rtol=.05) and uneven.all[1].tolist() == [430, 0, 0, 86, 86]  # a scaled change is worth what it says where shops differ in size
    rows = [{w: rng.poisson(2, (n, 4)).astype(float) for w, n in (("asked", 1000), ("inside", 80))} for _ in range(30)]
    cell = c.Cell(rows, 43)
    y = cell.scaled(cell.all[None], c.NEW, -.05)[0]
    assert np.allclose(y[:, 3], .95 * y[:, 1]) and np.allclose(y[:, 2], y[:, 0])
    y = cell.scaled(cell.all[None], c.NEW, c.PAID)[0]
    assert np.allclose(y[:, 2:4].sum(1) - y[:, :2].sum(1), 4.4 * (y[:, 1] - y[:, 3])) and np.allclose(y[:, 3], .89 * y[:, 1])
    y = cell.scaled(cell.all[None], c.NEW, c.HALF)[0]
    assert np.allclose(y[:, 2:4], (cell.all[:, :2] + cell.all[:, 2:4]) / 2) and np.allclose(y[:, :2], cell.all[:, :2])
    y = cell.scaled(cell.all[None], "others", -.02)[0]
    assert np.allclose(y[:, 2:4].sum(1), .98 * y[:, :2].sum(1)) and cell.scaled(x, c.NEW, c.AS_IT_WAS) is x


def test_the_draws_choose_a_width_first_and_judge_it_then(tmp_path, monkeypatch):
    """Of ten registrations W takes the wider in six. The table has how often A passes with either width, how often W is wrong, and in how many A, C and both pass with what W took, by all lines and by those of before alone. Where the new items of small shops change otherwise from set to set, those lines alone are asked so."""
    lost = {"W": {6, 7, 8, 9}, ("A", 5): {3, 4, 5, 6, 7, 8}, ("A", 10): {1, 3, 5, 7, 9}, c.A_AUTO: {4}, "C": {1}, c.C_WHOLE: {0}}
    drifting = {"A": {2}, c.A_AUTO: set(), "C": set(), c.C_WHOLE: {9}}

    def one_draw(a):
        seed, theirs = a
        return {(v.step, line, what, drift): seed not in lost.get((v.step, v.width), lost.get(v.step, ())) and not (drift == c.DRIFT and (seed in drifting[v.step] or line.of not in c.GROUPS))
                for v in theirs if v.step != "W" for line in v.lines for what in (*c.WORTH, *c.MOVED) for drift in (None, 0., c.DRIFT)} | {("W", c.WIDER, what, None): seed not in lost["W"] for what in c.WORTH}
    x = {c.START: (None, np.array([[0, 5, 0, 6]]), 1, {True: 0.})}

    def views(step, n):
        return [c.View(k, c.RULE[k], {"X5": x}, {}, True, n) for k in ("W", "A", c.A_AUTO, "C", c.C_WHOLE) if k[0] == step and (k != c.C_WHOLE or n)]
    monkeypatch.setattr(c, "views_of", lambda _: {(step, title, n): views(step, n) for title in c.PERIODS for step, some in (("W", (None,)), ("A", c.WIDTHS), ("C", (*c.WIDTHS, 0))) for n in some})
    monkeypatch.setattr(c, "one_draw", one_draw)
    monkeypatch.setattr(c, "was_of", lambda *_: "")
    monkeypatch.setattr(c, "ProcessPoolExecutor", type("H", (Here,), {"map": staticmethod(lambda run, some, chunksize: list(map(run, some)))}))
    monkeypatch.setattr(c, "DRAWS", 10)
    c.draws(tmp_path, tmp_path / "out.md", 1)
    text = (tmp_path / "out.md").read_text()
    for title in c.PERIODS:  # W is right to take the wider, which finds 6 to 5; 0 and 2 pass A with it, and 9 with the narrower
        for what in (c.AS_IT_WAS, c.HALF):
            assert f"| {title} | {what} | 40.0% | 40.0% | 6 | 4 | 30.0% | 80.0% | 20.0% | 20.0% | 70.0% | 0.0% |" in text
            assert f"| {title} | {what} | 40.0% | 90.0% | 40.0% |" in text
        assert all(f"| with the column from {n} partners | {title} | 80.0% | 80.0% | 80.0% |" in text for n in c.WIDTHS) and f"| of 0.5.0 | {title} | 90.0% | 90.0% | 90.0% |" in text
    assert text.count("| the whole over 0.5.0: X5, new items: the interval lies above -5.0% |") == 4 and text.count("| the column alone with `own` \"auto\": Iowa, new items: the interval lies above -30.0% |") == 2


def test_two_steps_are_drawn_from_the_same_customers_and_shops():
    """Whatever lines a view has before, each shop and each group of the next view are drawn as in the first, so that a loss that two steps see is one loss."""
    rng, drawn, asked = np.random.default_rng(1), [], []

    class Seen(c.Cell):
        def drawn(self, rng, n):
            drawn.append(super().drawn(rng, n))
            return drawn[-1]
    x = np.repeat(rng.poisson(3, (500, 4)), 1, 0).astype(float)
    full = {shop: {c.START: (rng.integers(1, 4, 500), x, 400, {False: 0., True: 0.})} for shop in ("X5", "Iowa")}
    small_ = {group: [Seen([{w: rng.poisson(2, (50, 4)).astype(float) for w in ("asked", "inside")} for _ in range(5)], 40) for _ in range(2)] for group in c.GROUPS}
    line = c.Line("X5", "all", .001)
    views = [c.View("C", c.LINES, full, small_, False), c.View(c.C_WHOLE, (line, *c.WHOLE), full, small_, False), c.View("C", c.LINES[-1:], {}, {c.GROUPS[-1]: small_[c.GROUPS[-1]]}, False)]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, 0.) | {("X5", c.AUTO, "all"): 0.})
        patch.setattr(c, "interval", lambda before, after, *_: asked.append(before.sum()) or (0, -1, 1))
        c.one_draw((3, views))
    assert len(asked) == 2 * 6 * len(c.WORTH) and asked[:len(asked) // 2] == asked[len(asked) // 2:]
    assert len(drawn) == 14 and all(np.array_equal(a, b) for a, b in zip([*drawn[:6], *drawn[4:6]], drawn[6:])) and not np.array_equal(drawn[0], drawn[2])
