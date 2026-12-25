"""leads.py: what a way keeps and finds, what its interval holds, D223's rule, and that it ends where D222's tables say otherwise."""

import build  # noqa: F401  first: it limits BLAS to one thread before numpy loads
import leads
import short_histories as sh
import together

import numpy as np
import pytest


def test_what_a_way_keeps():
    def kept(lead, teach, default=100):
        right = np.array([[0, x] for x in lead] + [[1, 1]] * default, np.int8)
        return [name for name, way in leads.WAYS.items() if way.keeps(np.array([leads.seen(right)], float), teach).tolist() == [True]]
    assert list(leads.LEADS) == ["any lead", "1 standard errors", "2 standard errors", "3 standard errors", "2%", "3%", "5%", "2 standard errors and 3%"] and len(leads.WAYS) == 16
    assert leads.WAYS["2 standard errors and 3%, from 30 requests"] == leads.Way(2, .03, 30)
    assert kept([0, 0], 500) == kept([1, -1], 500) == []
    assert kept([1, 1, -1], 29) == ["any lead"]  # 1 of 1.73 and of 100
    assert kept([1, 1], 29) == ["any lead", "1 standard errors", "2%"]  # 2 of 1.41 and of 100
    assert kept([1, 1], 30, 60) == [f"{way}{more}" for way in ("any lead", "1 standard errors", "2%", "3%") for more in ("", ", from 30 requests")]
    assert kept([1] * 5, 5) == ["any lead", "1 standard errors", "2 standard errors", "2%", "3%", "5%", "2 standard errors and 3%"]  # 5 of 2.24
    assert kept([1] * 5, 5, 200) == ["any lead", "1 standard errors", "2 standard errors", "2%"]
    assert kept([1] * 10, 30) == list(leads.WAYS)


def test_what_the_ways_beside_the_rule_keep():
    """Leads of 12, 1 and 8 of 300 items with a standard error of 5, and 1.4% of 300 is 4.2, so 6.5 with the luck; the mean lead is 7, or 2.3%."""
    saw = np.array([[12, 300, 5], [1, 300, 5], [8, 300, 5]], float)
    kept = {name: way.keeps(saw, 40).tolist() for name, way in leads.BESIDE.items()}
    assert kept == {"1 standard errors with a luck of 1.4%": [True, False, True], "2 standard errors with a luck of 1.4%": [False] * 3, "2% by the mean of three draws": [True] * 3, "3% by the mean of three draws": [False] * 3}
    assert leads.Way(errors=2).keeps(saw, 40).tolist() == [True, False, False] and leads.Way(errors=2, luck=.01).keeps(saw, 40).tolist() == [True, False, False]
    assert [(way.errors, way.share, way.least, way.luck) for way in leads.LUCKS.values()] == [(1, 0, 30, .014), (1, 0, 0, .02), (1, 0, 30, .02), (1, 0, 0, .025), (1, 0, 30, .025), (1, 0, 0, .03), (1, 0, 30, .03)]
    assert leads.LUCKS["1 standard errors with a luck of 2.5%, from 30 requests"].keeps(saw, 29).tolist() == [False] * 3 and leads.LUCKS["1 standard errors with a luck of 3%"].keeps(saw, 29).tolist() == [True, False, False]  # above 10.3
    more = np.array([[9, 300, 5], [9, 300, 5], [9, 300, 5], [0, 300, 5]], float)
    assert leads.Way(share=.03, draws=3).keeps(more, 40).tolist() == [True, False, False, False]  # a draw and the two after it


def test_the_list():
    a, b, c, d = "any lead", "1 standard errors", "2 standard errors and 3%", "2%"
    gain, fine = {a: .05, b: .04, c: .04, d: .042}, dict.fromkeys((a, b, c, d), [])
    assert leads.listed(gain, fine) == [a, d, b, c] and leads.listed(gain, fine | {a: ["uci, half 0"]}) == [d, b, c]
    assert leads.listed(gain | {a: .038}, fine) == [d, a, b, c]  # .004 behind, then near the next
    assert leads.listed(gain | {c: .046}, fine | {a: ["uci"]}) == [c, d, b] and leads.listed(gain, dict.fromkeys(gain, ["uci"])) == []


def made_up(work, name, half, small, stem, rng, teach, better):
    """A bundle of 60 customers with two requests each, of which the first of either 20 finds nothing, and three draws. The other setting shows the customers of the newest orders better more right items."""
    both, tail = work / "both", f"-small-{half}" if small else ""
    hit = np.arange(120) % 20 > 0
    for n in (0, 1):
        together.save(both / f"{n}{tail}/read" / name / f"{stem}.npz", all=np.repeat([f"u{k}" for k in range(60)], 2), hit=hit)
        for k in (1, 2, 3):
            together.save(both / f"{n}{tail}/right/today,-all" / name / f"{stem}-{k}.npz", right=rng.integers(n, 4, hit.sum()).astype(np.int8))
    for k in (1, 2, 3):
        right = np.ones((40, 2), np.int8)
        right[: abs(better), 1] += np.sign(better)
        together.save(both / f"own-{half}{'-small' if small else ''}/today" / name / f"{stem}-{k}.npz", right=right, teach=teach)


def test_from_the_files_to_the_list(monkeypatch, tmp_path):
    rng = np.random.default_rng(0)
    monkeypatch.setattr(together, "CASES", ["uci", "cosmetics"])
    monkeypatch.setattr(sh, "RESAMPLES", 200)
    for name in together.CASES:
        for stem in ("1-0", "1-1", "2-1", "3-1"):
            made_up(tmp_path, name, int(stem[-1]), False, stem, rng, 600, 1 if stem == "3-1" else 9)
        for half in (0, 1):
            for k in range(12):
                made_up(tmp_path, name, half, True, f"50-{k}", rng, (5, 20, 40, 200)[k % 4], (-3, 9)[k % 2])
    # What a way finds is what the setting that it keeps finds: with a lead of one item of 40, one standard error, 2% passes and 3% does not.
    b = leads.load(tmp_path, "uci", "3-1", 1, False, leads.WAYS)
    default, other = (np.stack([np.load(tmp_path / f"both/{n}/right/today,-all/uci/3-1-{k}.npz")["right"] for k in (1, 2, 3)], 1) for n in (0, 1))
    hit = np.arange(120) % 20 > 0
    ways = ["always", *leads.WAYS]
    assert b.x.shape == (120, 3, 17) and b.teach == 600 and not b.x[~hit].any()
    assert np.array_equal(b.x[hit][:, :, 0], default) and np.array_equal(b.x[hit][:, :, 1], other) and np.array_equal(b.x[hit][:, :, ways.index("2%")], other) and np.array_equal(b.x[hit][:, :, ways.index("3%")], default)
    assert b.seen.tolist() == [[1, 40, 1]] * 3 and b.found.tolist() == [default.sum() / 3, other.sum() / 3]
    # A half has its own bundles, and the classes their shops.
    by = leads.columns(tmp_path, 1)
    some = [leads.load(tmp_path, "uci", stem, 1, False, leads.WAYS).x.mean(1).sum(0) for stem in ("1-1", "2-1", "3-1")]
    assert by["uci"][0] == pytest.approx(sum(some) / sum(some)[0] - 1) and by["uci"][0][ways.index("3%")] < by["uci"][0][1]
    assert not by["1 to 9 teach"][0].any()  # they lead by less than nothing
    assert not by["10 to 29 teach"][0][2] and by["10 to 29 teach"][0][1] > 0
    monkeypatch.setattr(leads, "misses", lambda *_: [])
    leads.main(tmp_path, tmp_path / "leads.md")
    text = (tmp_path / "leads.md").read_text()
    assert "The list, the first one first: **any lead**" in text and text.count("| 2 standard errors and 3%, from 30 requests |") == 3
    leads.what_builds_see(tmp_path, tmp_path / "seen.md")
    text = (tmp_path / "seen.md").read_text()
    assert "| uci | 1 | 600 | 11.55% | 0.00% |" in text and "| all | 2 | 600 | " in text and "| 2% to 3% | 2.0; " in text  # 9, 9 and 1 of 40


    leads.beside(tmp_path, tmp_path / "beside.md")
    assert (tmp_path / "beside.md").read_text().count("| 3% by the mean of three draws |") == (tmp_path / "beside.md").read_text().count("| 1 standard errors with a luck of 3%, from 30 requests |") == 2
    leads.rows(tmp_path, tmp_path / "rows.tsv")
    head, *some = [line.split("\t") for line in (tmp_path / "rows.tsv").read_text().splitlines()]
    assert len(some) == 2 * (4 + 24) and all(len(line) == len(head) for line in some)
    line = dict(zip(head, next(x for x in some if x[:4] == ["uci", "1", "bundle", "3-1"])))
    assert [line[k] for k in ("teach", "draws", "saw_default_draw_1", "saw_other_draw_1", "saw_error_mean", "requests")] == ["600", "3", "40", "41", "1.000", "120"] and float(line["found_other_mean"]) == pytest.approx(other.sum() / 3, abs=.001)


def bundle(teach, leads_, found=(100., 110.)):
    return leads.Bundle(None, None, teach, np.array([[x, 100, 8] for x in leads_], float), np.array(found))


def test_how_far_a_lead_moves():
    """By hand: builds that see leads of 1%, 2% and 3% of 100 items, one with draws of 1% and 5% on its vectors; and three of 4%, 4% and -4%."""
    some = {"1-1": bundle(500, [1, 5]), "2-1": bundle(510, [2, 2]), "3-1": bundle(520, [3, 3]), "1-3": bundle(900, [4, 4]), "2-3": bundle(900, [4, 4]), "3-3": bundle(900, [-4, -4])}
    got = leads.spread(some)
    assert got == pytest.approx(np.array([[510, .01**2, .0008 / 3, .08**2, 1], [900, np.var([.04, .04, -.04], ddof=1), 0, .08**2, 0]]))


def test_how_often_the_other_setting_is_the_better_one():
    """A bundle that sees 2% in one draw and 6% in the other, one that sees 2% and loses, one that sees nothing, and one that finds nothing, which has no say."""
    got = leads.later([bundle(500, [2, 6]), bundle(500, [2, 2], (100., 90.)), bundle(500, [0, 0]), bundle(500, [9, 9], (0., 5.))])
    assert got["1% to 2%"] == pytest.approx((1.5, 1 / 3, (.05 - .1) / 1.5)) and got["more than 5%"] == pytest.approx((.5, 1, .1)) and got["0% or less"] == pytest.approx((1, 1, .1))
    assert got["to 1%"] is None and got["2% to 3%"] is None


def test_the_luck_counts_once():
    """Rankers whose draws differ from customer to customer alone add nothing to the interval over the customers but chance, and one that is better for all adds what it moves."""
    rng, users = np.random.default_rng(0), np.arange(2000)
    base = rng.integers(0, 5, (2000, 1, 1)).astype(float)
    for whole in (0., .2):
        apart = rng.normal(0, .5, (2000, 24, 1)) + whole * rng.normal(size=(1, 24, 1))
        x = np.concatenate([np.repeat(base, 24, 1), base + apart], 2)
        total, held = apart.sum(0).var(ddof=1), leads.twice(x, users)[1]
        assert (abs(total - held) < 1.5 * held) if not whole else total > 20 * held
        change, drawn = leads.against([leads.Bundle(users, x, 600)])
        customers = (sh.resampled([x[:, :, 1].mean(1) - x[:, :, 0].mean(1)], users)[:, 0] / base.mean()).std()
        assert change[1] == pytest.approx(apart.mean() / base.mean()) and drawn[:, 1].std() == pytest.approx((customers**2 + max(0, total - held) / 24 / base.sum()**2) ** .5, rel=.1)


def test_it_ends_where_d222_says_otherwise():
    table = (sh.ROOT / "bench-results/als/choice-counted.md").read_text()
    row = next(line for line in table.split("## The same intervals without")[1].splitlines() if line.startswith("| today, against `BASELINE_ALS` always |"))
    assert "| +7.4% (+6.3% to +8.4%) | +13.6% (+10.4% to +16.9%) |" in row

    def drawn(change, low, high):
        out = np.zeros((1000, 1 + len(leads.WAYS)))
        out[:] = np.interp(np.arange(1000), [0, 24.975, 974.025, 999], [low, low, high, high])[:, None]
        return np.full(1 + len(leads.WAYS), change), out
    by = {column: drawn(.074, .063, .084) for column in (leads.MEAN, leads.SMALL, *together.CASES)}
    wrong = leads.misses(table, by)
    assert not any(w.startswith(f"any lead, {leads.MEAN}") for w in wrong) and any(w.startswith("any lead, Video_Games") for w in wrong) and any(w.startswith(f"1 standard errors, {leads.MEAN}") for w in wrong)
    by[leads.MEAN] = drawn(.074, .060, .084)
    assert any(w.startswith(f"any lead, {leads.MEAN}") for w in leads.misses(table, by))
