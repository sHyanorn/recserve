"""candidate.py: the rule fails by each of its lines and says what goes in, nothing is learned from a judged day, small shops share no customer, and nothing starts that is not registered."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import candidate as c
import fresh
import own_lists as ol
import shape
import small_shops as ss
from test_build import lessons_with
from test_own_auto import T, orders, the_builder_s_seed  # noqa: F401

import csv
import gzip
import io
import json
import zipfile

import numpy as np
import pytest

GOOD = {(line.of, line.who): (0, line.size + .001 if line.gain else -line.size + .001, 1, -1) for line in c.LINES}


def test_each_line_of_the_rule_refuses_a_loss_of_its_size():
    """An interval that reaches a line's size fails it, one that lies beyond it holds, and a part without shops does not hold by being left out."""
    assert all(c.judged(GOOD).values())
    for line in c.LINES:
        edge = line.size if line.gain else -line.size
        for bad in (GOOD | {(line.of, line.who): (0, edge, 1, -1)}, {k: x for k, x in GOOD.items() if k != (line.of, line.who)}):
            assert [what for what, ok in c.judged(bad).items() if not ok] == [line]
    paid = [line for line in c.LINES if line.for_each]
    assert {line.of for line in paid} == {"1 to 9", "10 to 49", "50 or more"}
    for line in paid:  # more than the size may be lost for more right items in all, and never so much as the floor
        assert [line.holds((-.1, *x)) for x in ((-.149, 0, .001), (-.149, 0, 0), (-.15, 0, 9))] == [True, False, False]


def test_what_goes_in_by_which_lines_hold():
    """Both changes if every line holds, the share for larger shops if a line fails on shops where fewer than 50 bought again, neither if one on X5, Iowa or the larger small shops does, whatever the others say."""
    assert c.outcome(c.judged(GOOD)) == c.BOTH
    for line in c.LINES:
        bad = GOOD | {(line.of, line.who): (0, -1, 1, -1)}
        assert c.outcome(c.judged(bad)) == (c.LARGE if line.of in ("1 to 9", "10 to 49") else c.NEITHER)
        assert c.outcome(c.judged(bad | {("X5", "all"): (0, 0, 0)})) == c.NEITHER
    short = c.judged(GOOD, {"Iowa": 49})
    assert {line.of for line, ok in short.items() if not ok} == {"Iowa"} and c.outcome(short) == c.NEITHER
    assert {line.of for line in c.LINES} == {"X5", "Iowa", "1 to 9", "10 to 49", "50 or more"}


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
    return [ss.Counted(source, group, 0, 0, True, {w: {c.THEIRS: np.array([a, b, 0, 1000]), c.OURS: np.array([a + found, b - lost, 0, 1000])} for w, some in losing.items() for (lost, found), (a, b) in [((0, 0) if source in unchanged else some, rng.poisson(mean))]})
            for source, mean in zip(("one", "other"), means) for _ in range(60)]


def test_a_small_shop_s_change_is_the_candidate_s_over_0_5_0():
    """By who is asked, as a plain sum over the shops has it, and by the sign: a candidate that finds more stands above."""
    shops_ = made_up_shops(np.random.default_rng(4), "1 to 9", {"asked": (0, 40), "inside": (30, 10)})
    got = c.small_changes(shops_)
    assert got.keys() == {("1 to 9", who) for who in ("others", "its own", c.NEW)}
    for w, title in ss.WHO.items():
        a, b = ([sum(x.who[w][side][:2].sum() for x in shops_ if x.source == source) for source in ("one", "other")] for side in (c.THEIRS, c.OURS))
        change, low, high = got["1 to 9", title]
        assert np.isclose(change, np.mean(np.array(b) / a) - 1) and low <= change <= high and (low > .06 if w == "asked" else high < -.03)


def test_the_line_on_new_items_is_d247_s_with_an_interval():
    """It holds where hardly any new item is lost, and where more are lost if two right items come for each beyond the scatter; else not, and never where 15% are lost. It counts others and own customers alike, and has the mean of what a plain sum gives of either set."""
    line = next(line for line in c.LINES if line.for_each)
    for others, own_, holds in (((0, 0), (0, 0), True), ((2, 0), (2, 0), True), ((10, 0), (10, 0), False), ((10, 25), (10, 25), False), ((10, 50), (10, 50), True), ((0, 0), (14, 0), False), ((14, 0), (0, 0), False), ((20, 200), (20, 200), False)):
        shops_ = made_up_shops(np.random.default_rng(3), line.of, {"asked": others, "inside": own_}, ((400, 100), (900, 130)))
        x = c.small_changes(shops_)[line.of, line.who]
        assert line.holds(x) == holds, (others, own_, x)
        new, more = [], []
        for source in ("one", "other"):
            (a, b), (after, fresh_) = (sum(sum(z.who[w][side][:2] for z in shops_ if z.source == source) for w in ss.WHO) for side in (c.THEIRS, c.OURS))
            new.append(fresh_ / b - 1)
            more.append((after + fresh_ - a - b) / b)
        assert np.isclose(x[0], np.mean(new)) and x[1] <= x[0] <= x[2] and (np.isclose(x[4], -np.mean(more) / np.mean(new)) if x[0] < 0 else x[4] == np.inf)


def test_a_set_whose_customers_buy_more_does_not_speak_for_the_other():
    """A change by which one set loses half of its right new items is refused, whatever it finds for them, though the other, whose customers buy seven times as many new ones, loses none. Of both together it would be a small loss that four right items more in all pay for."""
    for line in (line for line in c.LINES if line.for_each):
        shops_ = made_up_shops(np.random.default_rng(8), line.of, dict.fromkeys(ss.WHO, (11, 55)), ((40, 22), (300, 155)), ("other",))
        x = c.small_changes(shops_)[line.of, line.who]
        assert abs(x[0] + .25) < .01 and not line.holds(x)
        pooled = [sum(z.who[w][side][1] for z in shops_ for w in ss.WHO) for side in (c.THEIRS, c.OURS)]
        assert pooled[1] / pooled[0] - 1 > -.1
        assert line.holds(c.small_changes(made_up_shops(np.random.default_rng(8), line.of, dict.fromkeys(ss.WHO, (0, 0)), ((40, 22), (300, 155))))[line.of, line.who])


def test_a_small_shop_is_counted_on_the_lists_that_are_held_to_the_gateways(tmp_path, monkeypatch):
    """What small counts of a side for a shop's own customers is, by a plain loop over its orders, what the customers buy of the lists that it holds to that side's gateway, whose sides differ. For others it is what the replay counts, by which the draws go."""
    monkeypatch.setattr(ol, "WIDER", {7: (20, 1.2, 0)})
    _, got = cuts(tmp_path, monkeypatch, sizes=((30, 1),))
    held, trees = {}, {c.THEIRS: "old", c.OURS: "new"}
    monkeypatch.setattr(c.ba, "split_of", lambda *_: None)
    monkeypatch.setattr(c, "served", lambda to, tree, data, seed, users, T, lists: held.update({to.name: (users, lists)}) or np.full(3, len(users)))
    (name, d), *_ = got.items()
    c.small((to := tmp_path / "small/made up" / name, trees))
    with np.load(to / "right.npz") as f:
        for side in trees:
            users, lists = held[side]
            had, bought = ({u: {i for v, i, t in d["rows"] if v == u and (t < d["T"]) == before} for u in users} for before in (True, False))
            shown = [{i for i, _ in x} for x in lists]
            assert f[f"inside/{side}"].tolist() == [[len(x & bought[u] & had[u]), len((x & bought[u]) - had[u]), sum(own for _, own in many)] for u, x, many in zip(users, shown, lists)]
        assert f[f"inside/{c.THEIRS}"].sum() > 0 and not np.array_equal(f[f"inside/{c.THEIRS}"], f[f"inside/{c.OURS}"]) and f["same"].tolist() == [[len(users)] * 3] * 2
        r, taught = c.oa.Requests(to / "kept.npz"), ss.lessons_of(to / "kept.npz")
        assert np.array_equal(f[f"asked/{c.THEIRS}"], ss.by_050(r)) and np.array_equal(f[f"asked/{c.OURS}"], ss.shown_by(r, c.oa.Numbers(r, r.file["items"]), ss.row_by(c.gr.WAY, taught, c.gr.GENERAL), *taught[2:]))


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
    """Its right items are the mean over the seeds, whose lists differ here, as a plain loop has them, the answers that must not change are compared one by one, and the change of the new items is theirs alone."""
    rows = orders(3, 4)
    c.write_lines(tmp_path, "X5-5", rows)
    rows, start = c.case("X5-5", tmp_path)
    had, bought = ({u: {i for v, i, t in rows if v == u and (t < start) == before} for u in {u for u, *_ in rows}} for before in (True, False))
    users, items = sorted(u for u in had if had[u] and bought[u]), sorted({i for _, i, _ in rows})
    want = {side: np.zeros((len(users), 2)) for side in (c.THEIRS, c.OURS)}
    for seed in c.SEEDS:
        sides = {}
        for side in want:
            lists = [np.random.default_rng((seed, k, side == c.OURS)).permutation(items)[:10].tolist() for k in range(len(users))]
            want[side] += [[len(set(x) & bought[u] & had[u]) / 3, len((set(x) & bought[u]) - had[u]) / 3] for u, x in zip(users, lists)]
            other = [[["x", .5 if (seed, side, k) == (2, c.OURS, 0) else 1., False]] for k in range(len(users))]  # one score of one seed differs
            sides[side] = {"own auto": [[(i, 0., True) for i in x] for x in lists], "without own": other, "own 5": other[1:] + other[1:2]}
        (at := tmp_path / "full/X5-5" / str(seed)).mkdir(parents=True)
        (at / "answers.json").write_text(json.dumps({"users": users, "sides": sides, "again": 60 + seed}))
    np.savez(tmp_path / "full/X5-5/rivals.npz", **dict.fromkeys(c.LISTS, np.zeros((len(users), 2))))
    named, before, by, same, least = c.full_of(tmp_path, ["X5-5"])
    assert named.tolist() == [f"X5-5 {u}" for u in users] and all(np.allclose(by[side], x) for side, x in want.items()) and least == 61
    assert same == {"of": 6 * len(users), "the same": 6 * len(users) - 1}
    got, (a, b) = c.full_changes(named, before, by), want.values()
    assert np.isclose(got[c.NEW][0], b[:, 1].sum() / a[:, 1].sum() - 1) and np.isclose(got["all"][0], b.sum() / a.sum() - 1) and abs(got["all"][0] - got[c.NEW][0]) > .01


def test_who_taught_a_bundle_is_read_from_what_its_builder_said(tmp_path):
    (tmp_path / "bundle").mkdir()
    for again in (0, 49, 50):
        lessons, scores = lessons_with(again)
        (tmp_path / "bundle/said.txt").write_text(f"build: reading\nbuild: {build.own_worth(lessons, build.own_weights(lessons, scores, build.OWN_GENERAL))}\n")
        assert c.taught_by(tmp_path) == again


def finished(monkeypatch, shops_, same=9, least=50):
    """table on a run that is whole: every customer of X5 finds a tenth more by the candidate and Iowa's as much, of 9 answers without own so many are the same, and so many customers taught the bundle of which the fewest did."""
    users, a = np.arange(3000).astype(str), np.random.default_rng(0).poisson(3, (3000, 2)).astype(float)

    def full(work, names):
        more = 1.1 if names[0].startswith("X5") else 1
        return users, np.arange(3000) % 3 + 1, {c.THEIRS: a, c.OURS: a * more} | dict.fromkeys(c.LISTS, a), c.Counter({"the same": same, "of": 9}), least if names[0] == "Iowa" else 99
    monkeypatch.setattr(c, "missing", lambda *_: [])
    monkeypatch.setattr(c, "full_of", full)
    monkeypatch.setattr(c, "small_dirs", lambda _: range(len(shops_)))
    monkeypatch.setattr(c, "shop_of", lambda k: shops_[k])


def test_the_table_says_what_goes_in_or_nothing(tmp_path, monkeypatch):
    """With a small shop's line lost it names the second form, and with too few who taught a bundle of a full shop that neither goes in, for that reason and with the figures. Where the run is not whole, an answer without own is not 0.5.0's, or a gateway's lists are others than those counted, or none, it ends with the line's name, without a figure and without a file."""
    rng, out = np.random.default_rng(5), tmp_path / "out.md"
    (tmp_path / "made-of.json").write_text(json.dumps({"registered": "abc"}))
    for step in ("orders", "ask", "ask"):
        c.begun(tmp_path, step)
    monkeypatch.setattr(c.sh, "RESAMPLES", 300)

    def shops_(others, items=(1000, 1000)):
        lists = [[1000, n, n] for n in items]
        groups = ("1 to 9", "10 to 49", "50 or more")
        return [x._replace(size={"same": np.array(lists)}, who={w: d | dict.fromkeys(c.LISTS[:3], np.array([300, 90, 0, 1000])) for w, d in x.who.items()}) for group in groups for x in made_up_shops(rng, group, {"asked": others if group != groups[2] else (0, 0), "inside": (0, 40)})]
    for others, least, want in (((0, 40), 50, c.BOTH), ((0, -40), 50, c.LARGE), ((0, 40), 49, c.NEITHER)):
        finished(monkeypatch, shops_(others), least=least)
        c.table(tmp_path, out)
        text = out.read_text()
        assert f"**{want}.**" in text and "`orders` 1 time, `ask` 2 times" in text and text.count("too few bought again") == (least < 50) * sum(line.of == "Iowa" for line in c.LINES)
        out.unlink()
    lists, good = "the items that are counted", shops_((0, 40))
    for bad, same, least, name in ((good, 8, 50, "every answer is 0.5.0's"), (shops_((0, 40), (1000, 998)), 9, 50, lists), (shops_((0, 40), (998, 1000)), 9, 50, lists),
                                   ([x._replace(size={"same": np.zeros((2, 3), int)}) for x in good], 9, 50, lists)):
        finished(monkeypatch, bad, same, least)
        with pytest.raises(SystemExit, match=name) as end:
            c.table(tmp_path, out)
        assert not out.exists() and "%" not in str(end.value) and "998" not in str(end.value)
    monkeypatch.undo()
    with pytest.raises(SystemExit, match="not whole.*small/megamarket/cut.json.*full/Iowa/3/answers.json"):
        c.table(tmp_path, out)
    assert not out.exists()


def test_a_loss_of_the_size_is_caught_and_none_passes(monkeypatch):
    """Of registrations drawn from made-up orders on which a change does nothing at the mean, the lines hold in nearly all where it is worth nothing and in next to none where the size is lost. A change that drifts from set to set passes less often where it does no harm."""
    monkeypatch.setattr(c, "TRIED", (200,))
    rng = np.random.default_rng(1)
    a = rng.poisson(3, (30_000, 2)).astype(float)
    x = np.concatenate([a, a + rng.integers(-1, 2, a.shape) * (a > 0)], 1)
    full = {"X5": (rng.integers(1, 4, len(x)), x, 60_000), "Iowa": (rng.integers(1, 4, len(x)), x, 60_000)}

    def shop():
        a = rng.poisson((.9, .4), (400, 2))
        return {w: np.concatenate([a, np.maximum(a + (rng.random(a.shape) < .02) * rng.choice((-1, 1), a.shape), 0)], 1).astype(float)[:n] for w, n in (("asked", 400), ("inside", 360))}
    small_ = {group: [c.Cell([shop() for _ in range(50)], back) for _ in range(2)] for group, back in c.COMING_BACK.items()}
    found = [c.one_draw((seed, full, small_, None)) for seed in range(30)]
    for line in c.LINES:
        held = {what: np.mean([some[line, what, 200 if line.of in small_ else None] for some in found]) for what in c.WORTH}
        assert held["worth nothing"] < .2 and held["the size lost"] < .2 if line.gain else held["worth nothing"] > .8 and held["the size lost"] < .2, (line, held)
    moved = [c.one_draw((seed, {}, small_, dict.fromkeys(small_, 200))) for seed in range(60)]
    for line in (line for line in c.LINES if line.for_each):
        assert np.mean([some[line, "5% lost", c.DRIFT] for some in moved]) > np.mean([some[line, "5% lost", 0.] for some in moved])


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
    y = cell.scaled(cell.all[None], "others", -.02)[0]
    assert np.allclose(y[:, 2:4].sum(1), .98 * y[:, :2].sum(1)) and cell.scaled(x, c.NEW, None) is x


def test_the_general_weights_of_a_shop_are_those_of_the_four_others():
    want = {"cosmetics": .436, "uci": .058}  # of vector_score, by hand from check.md
    assert all(abs(c.general_of(source)[0] - x) < .001 for source, x in want.items()) and len(c.general_of("X5")) == 13
    assert np.allclose(np.mean([c.general_of(source) for source in c.oa.SETS], 0), build.OWN_GENERAL, atol=.001)
