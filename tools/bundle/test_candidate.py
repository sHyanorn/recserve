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
import sys
import zipfile
from concurrent.futures import Future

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
    """The column goes in with the width of step W if every line of step A holds, whatever step C says. Of C both changes if every line holds, the share for larger shops if a line fails on shops where fewer than 50 bought again, neither if one on X5, Iowa or the larger small shops does, whatever step A says."""
    held = {step: c.judged(step, good) for step, good in GOOD.items()}
    for low, width in ((.001, 10), (0, 5), (-.1, 5)):  # an interval that reaches 0 leaves the narrower
        wide = held | {"W": c.judged("W", {(c.WIDER.of, c.WIDER.who): (.2, low, .4)})}
        assert c.outcome(wide) == c.forms(width)[c.OURS] == c.Form(width, c.BOTH)
        for line in c.COLUMN:
            assert c.outcome(wide | {"A": c.judged("A", GOOD["A"] | {(line.of, line.who): (0, -1, 1, -1)})}) == c.forms(width)[c.WITHOUT] == c.Form(0, c.BOTH)
    for line in c.LINES:
        bad = GOOD["C"] | {(line.of, line.who): (0, -1, 1, -1)}
        assert c.outcome(held | {"C": c.judged("C", bad)}) == c.Form(10, c.LARGE if line.of in ("1 to 9", "10 to 49") else c.NEITHER)
        assert c.outcome(held | {"C": c.judged("C", bad | {("X5", "all"): (0, 0, 0)})}) == c.forms(10)[c.ALONE]
    short = c.judged("C", GOOD["C"], {"Iowa": 49})
    assert {line.of for line, ok in short.items() if not ok} == {"Iowa"} and c.outcome(held | {"C": short}) == c.Form(10, c.NEITHER)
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
    """A shop of X5 is asked with either width first, and what it is judged by later are the answers of the one that was taken; Iowa's shop is built with that one alone. 0.5.0 has its own builder and none of the constants."""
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
        c.asked((name, 2, 10, ("new", "old"), tmp_path))
        d = json.loads((tmp_path / "full" / name / "2/answers.json").read_text())
        want = {c.THEIRS: ("old", {}), c.OURS: ("new", {"PARTNERS": 10}), c.ALONE: ("new", {"PARTNERS": 10} | weights), c.WITHOUT: ("new", {"PARTNERS": 0})}
        assert d["again"] == 70 and d["sides"].keys() == want.keys() and len(built[built.index(None) + 1 :]) == (3 if name == "X5-5" else 4)
        for side, (tree, sets) in want.items():
            assert d["sides"][side].keys() == set(c.ASKS[side]) - set(c.ONCE.get(side, ())) | ({c.MOMENT} if side in (c.THEIRS, c.OURS) else set())  # the second seed
            assert all(x == [[[tree, 2, sets, None if how == "without own" else "auto"], 1, False]] for how, some in d["sides"][side].items() if how != c.MOMENT for x in some) and d["sides"][side].get(c.MOMENT, [[sets]]) == [[sets]]
        built.clear()


def test_a_category_s_events_are_counted_for_each_side_and_its_rivals_choose_before(tmp_path, monkeypatch):
    """Right is whether the event's own item is among the ten, for the events whose customer had one before; the bundles take the seeds in turn, and a rival's setting is taken on the 28 days before the judged ones."""
    rows = [(f"u{k % 5}", f"i{k % 3}", T + k * fresh.DAY) for k in range(-60, 90)]
    had, starts, built, asked = np.arange(150 - 60) % 4 > 0, [T, T + ba.SPAN, T + 2 * ba.SPAN], [], []
    monkeypatch.setattr(ba, "of_category", lambda *_: (rows, 60, starts, had))
    monkeypatch.setattr(ba, "split_of", lambda *_: tmp_path)
    monkeypatch.setattr(build, "read_split", lambda *_: [("u", "i", starts[2] - 1)])
    monkeypatch.setattr(c, "bundled", lambda its, tree, data, seed, side, width: built.append((tree, seed, side, width)) or side)

    def replayed(tree, its, version, files, events, asks):
        assert events == [r for r in rows if starts[2] <= r[2] < starts[2] + ba.SPAN]
        return [["i0"] if version == c.THEIRS else ["i0", "i1"] for ask in asks if ask]
    monkeypatch.setattr(ba, "replayed", replayed)
    judged = [r for r, h in zip(rows[60:], had) if h and starts[2] <= r[2] < starts[2] + ba.SPAN]
    monkeypatch.setattr(c.p, "simple", lambda a: asked.append(("simple", a[1])))
    monkeypatch.setattr(c.p, "tried", lambda a: asked.append(("tried", a[1], len(a[2]))))
    monkeypatch.setattr(c.p, "rival", lambda name, k, work: (7, np.full(len(judged), k)))
    monkeypatch.setattr(c.p, "simple_rival", lambda name, k, work: ("", np.full(len(judged), 10 * k)))
    monkeypatch.setattr(c.new_lists, "Events", lambda *_: type("E", (), {"i": np.arange(200), "requests": lambda self, k: np.arange(len(judged)) + (k == 3)})())
    monkeypatch.setattr(c.new_lists, "best_sellers", lambda e, asked_, _, days: np.where((np.arange(len(asked_)) < 5) == (asked_[0] == (days != c.p.SPANS[1])), asked_, -1)[:, None])  # the second of SPANS finds more on the days before and fewer on the judged ones
    c.events_of(("made up", 2, 10, ("new", "old"), tmp_path))
    with np.load(tmp_path / "amazon/made up/2/right.npz") as f:
        assert f["users"].tolist() == [u for u, *_ in judged] and f[c.THEIRS].tolist() == [i == "i0" for _, i, _ in judged] and f[c.OURS].tolist() == [i != "i2" for _, i, _ in judged]
        assert set(f["BM25"]) == {3} and set(f["the simple way"]) == {30} and f["the best sellers"].sum() == 5
    assert built == [("old", 2, c.THEIRS, 10), ("new", 2, c.OURS, 10)] and asked == [("simple", 2), ("simple", 3), ("tried", 2, len(c.new_lists.SETTINGS)), ("tried", 3, 1)]


class Pool:
    """An executor that runs a task as it is submitted; what its tasks are is kept with them."""

    def __init__(self, jobs, max_tasks_per_child):
        assert max_tasks_per_child == 1  # what a period took is given back before the next one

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
    monkeypatch.setattr(c, "ProcessPoolExecutor", Pool)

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
    """Every other period of each category is given to fitting, with what the machine has but for what is left to all else."""
    given = []
    for name in ("orders", "data"):
        (tmp_path / name).mkdir()
    (tmp_path / "made-of.json").write_text('{"rehearsal": "x"}')
    for name, size in (("Video_Games", 7), ("Musical_Instruments", 5)):
        for part in ("train", "valid", "test"):
            (tmp_path / f"data/{name}.{part}.csv.gz").write_bytes(b"x" * size)
    monkeypatch.setattr(c, "ProcessPoolExecutor", lambda *_, **__: contextlib.nullcontext(type("Pool", (), {"map": staticmethod(map)})))
    monkeypatch.setattr(c, "widths", lambda a: None)
    monkeypatch.setattr(c, "width_of", lambda *_: 10)
    monkeypatch.setattr(ba, "of_category", lambda data, name: ([], 0, [T, T + ba.SPAN, T + 2 * ba.SPAN], []))
    monkeypatch.setattr(c, "fitting", lambda *a: given.append(a))
    c.answered(tmp_path, "old", 3)
    (f, needs, room, jobs), = given
    assert (f, jobs) == (c.events_of, 3) and needs == {(name, at, 10, (c.sh.ROOT, "old"), tmp_path): 3 * size * c.TAKES for name, size in (("Video_Games", 7), ("Musical_Instruments", 5)) for at in (0, 2)}
    assert 1e9 < room + c.SPARE < 1e13  # bytes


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


def test_a_run_that_is_not_registered_downloads_nothing(tmp_path, monkeypatch):
    def never(*_):
        raise AssertionError("a download")
    monkeypatch.setattr(c.urllib.request, "urlretrieve", never)
    monkeypatch.setattr(c.again.sh, "ROOT", tmp_path)  # no repository
    with pytest.raises(Exception, match="git"):
        c.orders(tmp_path / "work", "HEAD", None)
    assert not (tmp_path / "work").exists()
    assert not set(c.FULL["X5"]) & set(c.oa.X5) and len(c.FULL["X5"]) == 10


def test_a_draft_is_not_run(tmp_path, monkeypatch):
    """While the registration at the commit says that it is a draft, nothing is downloaded."""
    monkeypatch.setattr(c.urllib.request, "urlretrieve", lambda *_: pytest.fail("a download"))
    monkeypatch.setattr(c.again, "registered", lambda commit: commit)
    assert c.DRAFT in (c.sh.ROOT / c.REGISTRATION).read_text() or pytest.skip("it is registered")
    monkeypatch.setattr(c.subprocess, "run", lambda *_, **__: type("Done", (), {"stdout": f"# A title\n\n{c.DRAFT} Nothing"}))
    with pytest.raises(SystemExit, match="still a draft"):
        c.orders(tmp_path / "work", "abc", None)
    assert not (tmp_path / "work").exists()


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
    monkeypatch.setattr(c, "served", lambda to, tree, data, seed, side, width, users, T, lists: held.update({side: (tree, users, lists)}) or np.full(3, len(users) if width == 10 else 0))
    name, d = max(got.items(), key=lambda x: len(x[1]["rows"]))
    c.small((to := tmp_path / "small/made up" / name, 10, trees))
    assert held.keys() == c.ASKS.keys() and all((tree == "old") == (side == c.THEIRS) for side, (tree, *_) in held.items())
    with np.load(to / "right.npz") as f:
        for side, (_, users, lists) in held.items():
            had, bought = ({u: {i for v, i, t in d["rows"] if v == u and (t < d["T"]) == before} for u in users} for before in (True, False))
            for how, theirs in lists.items():
                assert f[f"inside/{how}/{side}"].tolist() == [[len(set(x) & bought[u] & had[u]), len((set(x) & bought[u]) - had[u])] for u, x in zip(users, theirs)]
        assert f[f"inside/own auto/{c.THEIRS}"].sum() > 0 and f["same"].tolist() == [[len(users)] * 3] * len(c.ASKS)
        assert all(f"inside/without own/{n}" in f.files for n in c.NEW_LISTS) and all(f"inside/own auto/{n}" in f.files for n in c.LISTS)
    lists = {side: some for side, (*_, some) in held.items()}
    assert lists[c.THEIRS]["without own"] == lists[c.WITHOUT]["without own"] != lists[c.OURS]["without own"] == lists[c.ALONE]["without own"]
    auto = [lists[side]["own auto"] for side in c.ASKS]
    assert all(a != b for k, a in enumerate(auto) for b in auto[:k])


def test_an_error_ends_the_run_and_a_break_does_not(tmp_path, monkeypatch):
    """After a degraded answer no step of the run starts and no table is written, where a run that was broken off goes on, and how often is noted."""
    monkeypatch.setattr(c.sh, "head", lambda *_: c.OLD)
    monkeypatch.setattr(c.subprocess, "run", lambda *_, **__: None)
    for end in (KeyboardInterrupt, OSError, None, SystemExit):
        monkeypatch.setattr(c, "answered", lambda *_, end=end: None if end is None else (_ for _ in ()).throw(end("degraded")))
        if end is None:
            c.ask(tmp_path, tmp_path, 1)
        else:
            with pytest.raises(end):
                c.ask(tmp_path, tmp_path, 1)
    assert [x.split()[0] for x in (tmp_path / "starts.txt").read_text().splitlines()] == ["ask"] * 4 and "degraded" in (tmp_path / "stopped.txt").read_text()
    for step in (lambda: c.ask(tmp_path, tmp_path, 1), lambda: c.table(tmp_path, tmp_path / "out.md")):
        with pytest.raises(SystemExit, match="nothing is decided and no figure is written"):
            step()
    assert not (tmp_path / "out.md").exists()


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
    got, (a, b) = c.auto_changes(x, c.ALONE, c.OURS), (want["own auto", side] for side in (c.ALONE, c.OURS))
    assert np.isclose(got[c.NEW][0], b[:, 1].sum() / a[:, 1].sum() - 1) and np.isclose(got["all"][0], b.sum() / a.sum() - 1) and abs(got["all"][0] - got[c.NEW][0]) > .01


def test_the_column_is_judged_on_new_items_over_0_5_0(monkeypatch):
    """Step A's lines read the lists without own of 0.5.0 and of the candidate alone, by a plain sum: at the start, of the customers with one order, at the own moment, at each event of a category, and in small shops of others and own customers alike, either set with the same say. The luck of the rankers makes an interval wider and moves no change."""
    rng = np.random.default_rng(2)
    users, orders_ = np.arange(400).astype(str), rng.integers(1, 4, 400)
    right = {(how, side): rng.poisson(3, (400, 2)).astype(float) for how in ("without own", c.MOMENT, "own auto") for side in c.ASKS}
    full = c.Full(users, orders_, right, None, 99)
    events = {name: (np.arange(500).astype(str), {side: rng.integers(0, 2, 500).astype(float) for side in (c.THEIRS, c.OURS)}) for name in c.CATEGORIES}
    shops_ = [ss.Counted(source, "1 to 9", 0, 0, True, {w: {f"without own/{side}": np.array([50, rng.poisson(m), 0, 100 * n]) for side in (c.THEIRS, c.OURS)} | {f"own auto/{side}": np.array([*rng.poisson(m, 2), 0, 100 * n]) for side in c.ASKS} for w, n in (("asked", 10), ("inside", 1))}) for source, m in (("one", 30), ("other", 90)) for _ in range(5)]
    got = {}
    for luck in (0., .05):
        monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, luck))
        got[luck] = c.column_changes({"X5": full, "Iowa": full}, events, shops_)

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


def finished(monkeypatch, shops_, same=9, least=50, wider=.02):
    """table on a run that is whole: the wider column finds so much more at X5, every customer of X5 finds a tenth more by the candidate and Iowa's as much, of 9 answers without own so many are the same, and so many customers taught the bundle of which the fewest did."""
    users, a = np.arange(3000).astype(str), np.random.default_rng(0).poisson(3, (3000, 2)).astype(float)

    def full(work, names):
        more = 1.1 if names[0].startswith("X5") else 1
        right = {(how, side): a * (more if side == c.OURS or (how, side) == ("own auto", c.WITHOUT) else 1) for how in ("without own", "own auto", c.MOMENT) for side in c.ASKS} | {("own auto", n): a for n in c.LISTS} | {(how, n): a for how in ("without own", c.MOMENT) for n in c.NEW_LISTS}
        return c.Full(users, np.arange(3000) % 3 + 1, right, c.Counter({"the same": same, "of": 9}), least if names[0] == "Iowa" else 99)
    monkeypatch.setattr(c, "missing", lambda *_: [])
    monkeypatch.setattr(c, "widths_of", lambda *_: ([users], {(how, n): [a[:, 1] * (1 + wider * (n == 10))] for how in ("without own", c.MOMENT) for n in c.WIDTHS}))
    monkeypatch.setattr(c, "width_of", lambda *_: 10 if wider > 0 else 5)
    monkeypatch.setattr(c, "full_of", full)
    monkeypatch.setattr(c, "small_dirs", lambda _: range(len(shops_)))
    monkeypatch.setattr(c, "shop_of", lambda k: shops_[k])
    monkeypatch.setattr(c, "category_of", lambda *_: (users, {side: a[:, 0] * (1.1 if side == c.OURS else 1) for side in (c.THEIRS, c.OURS)} | {n: a[:, 0] * 1.3 for n in c.NEW_LISTS}))


def test_the_table_says_what_goes_in_or_nothing(tmp_path, monkeypatch):
    """With a small shop's line lost it names the second form, with too few who taught a bundle of a full shop that neither goes in, for that reason and with the figures, and with a line on the column lost that it does not, where the share is judged beside 0.5.0's ranker. It names the simple lists that are ahead for certain. Where the run is not whole, an answer without own is not 0.5.0's, or a gateway's lists are others than those counted, or none, it ends with the line's name, without a figure and without a file."""
    rng, out = np.random.default_rng(5), tmp_path / "out.md"
    (tmp_path / "made-of.json").write_text(json.dumps({"registered": "abc"}))
    for step in ("orders", "ask", "ask"):
        c.begun(tmp_path, step)
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)

    def shops_(others, items=(1000,) * 4, column=1.):
        """Small shops of which others find so many by the share, and all so many new items by the column."""
        def lists(d):
            before, after = (d[f"own auto/{side}"] for side in (c.THEIRS, c.OURS))
            new = {side: np.array([0, 100 * (column if side in (c.OURS, c.ALONE) else 1), 0, 1000]) for side in c.ASKS}
            return {f"own auto/{side}": x for side, x in ((c.THEIRS, before), (c.ALONE, before), (c.WITHOUT, after), (c.OURS, after))} | {f"without own/{side}": x for side, x in new.items()}
        simple = {f"own auto/{n}": np.array([300, 90, 0, 1000]) for n in c.LISTS} | {f"without own/{n}": np.array([0, 50, 0, 1000]) for n in c.NEW_LISTS}
        return [x._replace(size={"same": np.array([[1000, n, n] for n in items])}, who={w: lists(d) | (simple if w == "inside" else {}) for w, d in x.who.items()}) for group in c.GROUPS for x in made_up_shops(rng, group, {"asked": others if group != c.GROUPS[2] else (0, 0), "inside": (0, 40)})]
    for others, least, column, wider, want in (((0, 40), 50, 1, .02, c.Form(10, c.BOTH)), ((0, -40), 50, 1, -.02, c.Form(5, c.LARGE)), ((0, 40), 49, 1, .02, c.Form(10, c.NEITHER)), ((0, 40), 50, .9, .02, c.Form(0, c.BOTH))):
        finished(monkeypatch, shops_(others, column=column), least=least, wider=wider)
        c.table(tmp_path, out)
        text = out.read_text()
        assert f"**{want}.**" in text and "`orders` 1 time, `ask` 2 times" in text and text.count("too few bought again") == (least < 50) * sum(line.of == "Iowa" for line in c.LINES)
        assert "`own` \"auto\", {1} over {0}.".format(*c.compared_by(want.partners > 0)) in text and f"The column from {10 if wider > 0 else 5} partners." in text and "| at the start | one order | 1,000 |" in text
        behind = text.split("## Where a simple list is ahead for certain")[1].split("## The orders")[0]
        assert all(behind.count(f"- {name}, at each event, {n}: -15.38%") == 1 for name in c.CATEGORIES for n in c.NEW_LISTS) and "X5" not in behind
        out.unlink()
    lists, good = "the items that are counted", shops_((0, 40))
    for bad, same, least, name in ((good, 8, 50, "is 0.5.0's"), *((shops_((0, 40), tuple(998 if k == side else 1000 for k in range(4))), 9, 50, lists) for side in range(4)),
                                   ([x._replace(size={"same": np.zeros((4, 3), int)}) for x in good], 9, 50, lists), (good, 9, 51, "step W takes")):
        finished(monkeypatch, bad, same, least)
        if least == 51:
            monkeypatch.setattr(c, "width_of", lambda *_: 5)
        with pytest.raises(SystemExit, match=name) as end:
            c.table(tmp_path, out)
        assert not out.exists() and "%" not in str(end.value) and "998" not in str(end.value)
    monkeypatch.undo()
    with pytest.raises(SystemExit, match="not whole.*small/megamarket/cut.json.*full/Iowa/3/answers.json.*amazon/Health_and_Household/0/right.npz"):
        c.table(tmp_path, out)
    assert not out.exists()


def test_a_loss_of_the_size_is_caught_and_none_passes(monkeypatch):
    """Of registrations drawn from made-up orders on which a change does nothing at the mean, the lines of either step hold in nearly all where it is worth nothing and in next to none where the size is lost. A change that drifts from set to set passes less often where it does no harm, and so does one of rankers with luck."""
    monkeypatch.setattr(c, "EXPECTED", dict.fromkeys(c.GROUPS, 200))
    monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, 0.))
    monkeypatch.setattr(c, "READ", {"one": (100_000, {5: (0., .001), 10: (.5, .001)})})
    rng = np.random.default_rng(1)
    a = rng.poisson(3, (30_000, 2)).astype(float)
    x = np.concatenate([a, a + rng.integers(-1, 2, a.shape) * (a > 0)], 1)

    def full(luck):
        return {shop: {how: (rng.integers(1, 4, len(x)), x, 60_000, luck) for how in (c.START, c.MOMENT)} for shop in ("X5", "Iowa")}

    def shop():
        a = rng.poisson((.9, .4), (400, 2))
        return {w: np.concatenate([a, np.maximum(a + (rng.random(a.shape) < .02) * rng.choice((-1, 1), a.shape), 0)], 1).astype(float)[:n] for w, n in (("asked", 400), ("inside", 360))}
    small_ = {group: [c.Cell([shop() for _ in range(50)], back) for _ in range(2)] for group, back in c.COMING_BACK.items()}
    for step, lines in c.RULE.items():
        views = [c.View(tuple(line for line in lines if (line.who == c.AUTO) == auto), full(0.), small_ if step != "W" else {}, step != "C" and not auto) for auto in (False, True)]
        found = [c.one_draw((seed, views)) for seed in range(30)]
        for line in lines:
            held = {what: np.mean([some[line, what, None] for some in found]) for what in c.WORTH}
            assert held["worth nothing"] < .2 and held["100% of the size lost"] < .2 if line.gain else held["worth nothing"] > .8 and held["100% of the size lost"] < .2, (step, line, held)
        for line in (line for line in lines if line.for_each):
            assert np.mean([some[line, "5% lost", c.DRIFT] for some in found]) > np.mean([some[line, "5% lost", 0.] for some in found])
    lucky = [c.one_draw((seed, [c.View(c.LINES, full(.02), {}, False)])) for seed in range(30)]
    line = next(line for line in c.LINES if (line.of, line.who) == ("X5", "several orders"))
    assert .2 < np.mean([some[line, "worth nothing", None] for some in lucky]) < .8
    gain = {"X5": {c.START: (np.ones(len(a)), np.concatenate([a, a * 1.02], 1), 60_000, 0.)}}
    for luck, holds in ((0., True), (.02, False)):  # step W, and A as well, have the luck in the interval that is judged, as the table does
        monkeypatch.setattr(c, "LUCK", dict.fromkeys(c.LUCK, luck))
        assert c.one_draw((0, [c.View((c.WIDER,), gain, {}, True)]))[c.WIDER, c.AS_IT_WAS, None] == holds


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
    """Of ten registrations W takes the wider in six, which passes A in every second, and the narrower passes in the first three: the table has the two alone, how often W is wrong, and what passes if each registration is judged with what W took. One of those is lost if the new items of small shops change otherwise from set to set, and those lines alone are asked so."""
    def one_draw(a):
        seed, step = a
        took = {"W": seed < 6, 5: seed < 3 or seed == 9, 10: seed % 2 == 0, "C": True}[step]
        return {(line, what, drift): took and not (drift == c.DRIFT and (seed == 2 or line.of not in c.GROUPS)) for lines in c.RULE.values() for line in lines for what in (*c.WORTH, *c.MOVED) for drift in (None, 0., c.DRIFT)}
    x = {c.START: (None, np.array([[0, 5, 0, 6]]), 1, 0.)}
    views = {("W", title, None): "W" for title in c.PERIODS} | {("A", title, n): n for title in c.PERIODS for n in c.WIDTHS} | {("C", None, n): "C" for n in (*c.WIDTHS, 0)}
    drawn = {key: [type("V", (), {"lines": c.RULE[key[0]], "full": {"X5": x}, "small": {}, "new": True, "width": 5, "step": step})()] for key, step in views.items()}
    monkeypatch.setattr(c, "views_of", lambda _: drawn)
    monkeypatch.setattr(c, "one_draw", lambda a: one_draw((a[0], a[1][0].step)))
    monkeypatch.setattr(c, "was_of", lambda *_: "")
    monkeypatch.setattr(c, "ProcessPoolExecutor", type("H", (Here,), {"map": staticmethod(lambda run, some, chunksize: list(map(run, some)))}))
    monkeypatch.setattr(c, "DRAWS", 10)
    c.draws(tmp_path, tmp_path / "out.md", 1)
    text = (tmp_path / "out.md").read_text()
    for title in c.PERIODS:  # W is right to take the wider, which finds 6 to 5; 0, 2 and 4 pass with it, and 9 with the narrower
        assert f"| {title} | as it was | 40.0% | 50.0% | 6 | 4 | 40.0% | 30.0% |" in text
