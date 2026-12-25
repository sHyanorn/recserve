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
