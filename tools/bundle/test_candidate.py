"""candidate.py: the rule fails by each of its lines, small shops share no customer, and nothing starts that is not registered."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import candidate as c
import fresh
import own_lists as ol
import shape
import small_shops as ss
from test_own_auto import T, orders, the_builder_s_seed  # noqa: F401

import csv
import gzip
import io
import json
import zipfile

import numpy as np
import pytest

GOOD = {(line.of, line.who): (0, line.size + .001 if line.gain else -line.size + .001, 1) for line in c.LINES}


def test_each_line_of_the_rule_refuses_a_loss_of_its_size():
    """An interval that reaches a line's size fails it, one that lies beyond it holds, and a part without shops does not hold by being left out."""
    assert all(ok for _, ok in c.judged(GOOD, {"facts": True}))
    for line in c.LINES:
        edge = line.size if line.gain else -line.size
        for bad in (GOOD | {(line.of, line.who): (0, edge, 1)}, {k: x for k, x in GOOD.items() if k != (line.of, line.who)}):
            assert [what for what, ok in c.judged(bad, {}) if not ok] == [str(line)]
    assert [what for what, ok in c.judged(GOOD, {"answers": False}) if not ok] == ["answers"]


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


def test_the_rivals_choose_on_the_days_before(monkeypatch):
    """The setting of BM25 and the days of the best sellers are the same whatever is bought on the judged days, and other purchases in the 28 days before them can change the lists."""
    monkeypatch.setattr(ol, "WIDER", {7: (20, 1.2, 0)})
    rows = orders()
    other = [r if r[2] < T else (r[0], "i0", r[2]) for r in rows]
    took = c.tuned(rows, T)
    assert took == c.tuned(other, T) and took[0] in range(1, 8)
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
    """interval is change_of's by the variance, shops_interval over_shops', and a change scaled to a worth has it."""
    rng = np.random.default_rng(0)
    a = rng.poisson(3, 20_000).astype(float)
    b = a + rng.integers(-1, 2, len(a)) * (a > 1)
    monkeypatch.setattr(c.sh, "RESAMPLES", 2000)
    want = ba.change_of(a, b, np.arange(len(a)))
    was = b.sum() / a.sum() - 1
    assert np.allclose(c.interval(a, b, was, 1 + was), want, atol=2e-4)
    assert np.isclose(c.interval(a, b, -.01, 1 + was)[0], -.01)
    x = np.stack([rng.poisson(50, 40), rng.poisson(60, 40)], 1).astype(float)
    cell = [ss.Counted("", "", 0, 0, True, {"asked": {"one": np.array([p, 0, 0, 9]), "other": np.array([q, 0, 0, 9])}}) for p, q in x]
    was = x[:, 1].sum() / x[:, 0].sum() - 1
    monkeypatch.setattr(c, "RESAMPLED", 4000)
    assert np.allclose(c.shops_interval(rng, [(x, was)] * 2, None), ss.over_shops([cell, cell], "asked", "other", "one"), atol=.006)
    assert np.isclose(c.shops_interval(rng, [(x, was)], -.02)[0], -.02)


def test_a_loss_of_the_size_is_caught_and_none_passes():
    """Of registrations drawn from made-up orders on which a change does nothing at the mean, the lines hold in nearly all where it is worth nothing and in next to none where the size is lost."""
    rng = np.random.default_rng(1)
    a = rng.poisson(3, (30_000, 2)).astype(float)
    x = np.concatenate([a, a + rng.integers(-1, 2, a.shape) * (a > 0)], 1)
    full = {shop: (rng.integers(1, 4, len(x)), x, 60_000) for shop in ("X5", "Iowa")}
    shops_ = rng.poisson(200, (50, 1)) + rng.integers(-9, 10, (50, 2))
    small_ = {(group, w): [shops_.astype(float)] * 2 for group in ("1 to 9", "10 to 49") for w in ss.WHO}
    new_ = np.concatenate([rng.poisson(200, (50, 2, 4)), np.full((50, 2, 1), 1000)], 2).astype(float)
    found = [c.one_draw((seed, full, small_, {line.of: [new_] * 2 for line in c.NEW})) for seed in range(40)]
    for line in c.LINES + c.NEW:
        held = {what: np.mean([some[line, what, 100 if line.of in c.COMING_BACK else None] for some in found]) for what in c.WORTH}
        assert held["nothing"] < .2 and held["the size lost"] < .2 if line.gain else held["nothing"] > .9 and held["the size lost"] < .2, (line, held)


def test_the_general_weights_of_a_shop_are_those_of_the_four_others():
    want = {"cosmetics": .436, "uci": .058}  # of vector_score, by hand from check.md
    assert all(abs(c.general_of(source)[0] - x) < .001 for source, x in want.items()) and len(c.general_of("X5")) == 13
    assert np.allclose(np.mean([c.general_of(source) for source in c.oa.SETS], 0), build.OWN_GENERAL, atol=.001)


def made_up_shops(rng, group, new, more):
    """Shops of two sets whose right new items change by new and all right items by more for each."""
    out = []
    for source in ("one", "other"):
        for _ in range(60):
            own_, fresh_, n = rng.poisson(400), rng.poisson(100), 1000
            who = {w: {c.NONE: np.array([own_, fresh_, 0, n]), c.OURS: np.array([own_ + more - new, fresh_ + new, 0, n]), ss.TODAY: np.array([own_, fresh_, 0, n])} for w in ss.WHO}
            out.append(ss.Counted(source, group, 0, 0, True, who))
    return out


def test_the_line_on_new_items_is_d247_s_with_an_interval():
    """It holds where hardly any new item is lost, and where more are lost if two right items come for each beyond the scatter; else not. Its numbers are small_shops.news'."""
    rng, line = np.random.default_rng(3), c.NEW[0]
    for new, more, holds in ((0, 0, True), (-2, -2, True), (-10, -10, False), (-10, 15, False), (-10, 40, True)):
        shops_ = made_up_shops(rng, line.of, new, more)
        cells = [c.pairs_of(cell) for cell in ss.cells_of(shops_).values()]
        low = c.news(rng, cells, line.for_each, 2000)
        assert line.holds(low) == holds, (new, more, low)
        change, each = c.ss_news(shops_)[line.of]
        x = np.mean([(cell[:, :, :4].sum(0) / cell[:, :, 4:].sum(0)).mean(0) for cell in cells], 0)
        assert np.isclose(change, x[3] / x[1] - 1) and low[0] <= change + 1e-9
        assert new >= 0 or np.isclose(each, (x[2] + x[3] - x[0] - x[1]) / (x[1] - x[3]))
    y = c.worth_news(cells[0], cells[0], -.05)
    before, after = y[:, :, 1].sum(0), y[:, :, 3].sum(0)
    assert np.allclose(after / before, .95) and np.allclose(y[:, :, 0].sum(0), y[:, :, 2].sum(0))
