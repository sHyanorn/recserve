"""leads.py: what a way keeps and finds, what its interval holds, D223's rule, and that it ends where D222's tables say otherwise."""

import build  # noqa: F401  first: it limits BLAS to one thread before numpy loads
import leads
import short_histories as sh
import together

import numpy as np
import pytest


def test_what_a_way_keeps():
    def kept(lead, teach):
        return [name for name, way in leads.WAYS.items() if way.keeps(np.array([[1, 1 + x] for x in lead], np.int8), teach)]
    assert list(leads.WAYS) == ["any lead", "any lead, from 30 requests", "0.5 standard errors", "0.5 standard errors, from 30 requests", "1 standard errors", "1 standard errors, from 30 requests", "1.5 standard errors", "1.5 standard errors, from 30 requests"]
    assert kept([0, 0], 500) == kept([1, -1], 500) == []
    assert kept([1, 1, -1], 29) == ["any lead", "0.5 standard errors"]  # 1 of 1.73
    assert kept([1, 1, -1], 30) == list(leads.WAYS)[:4]
    assert kept([1, 1, 0], 29) == ["any lead", "0.5 standard errors", "1 standard errors"]  # 2 of 1.41
    assert kept([1, 1, 1], 30) == list(leads.WAYS)


def test_the_list():
    a, b, c, d = "any lead", "1 standard errors", "1 standard errors, from 30 requests", "1.5 standard errors"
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
    # What a way finds is what the setting that it keeps finds: with a lead of one item, one standard error, 1.5 keep the default.
    b = leads.load(tmp_path, "uci", "3-1", 1, False)
    default, other = (np.stack([np.load(tmp_path / f"both/{n}/right/today,-all/uci/3-1-{k}.npz")["right"] for k in (1, 2, 3)], 1) for n in (0, 1))
    hit = np.arange(120) % 20 > 0
    assert b.x.shape == (120, 3, 9) and b.teach == 600 and not b.x[~hit].any()
    assert np.array_equal(b.x[hit][:, :, 0], default) and np.array_equal(b.x[hit][:, :, 1], other) and np.array_equal(b.x[hit][:, :, 7], default)
    # A half has its own bundles, and the classes their shops.
    by = leads.columns(tmp_path, 1)
    some = [leads.load(tmp_path, "uci", stem, 1, False).x.mean(1).sum(0) for stem in ("1-1", "2-1", "3-1")]
    assert by["uci"][0] == pytest.approx(sum(some) / sum(some)[0] - 1) and by["uci"][0][7] < by["uci"][0][1]
    assert not by["1 to 9 teach"][0].any()  # they lead by less than nothing
    assert not by["10 to 29 teach"][0][2] and by["10 to 29 teach"][0][1] > 0
    monkeypatch.setattr(leads, "misses", lambda *_: [])
    leads.main(tmp_path, tmp_path / "leads.md")
    text = (tmp_path / "leads.md").read_text()
    assert "The list, the first one first: **any lead**" in text and text.count("| 1.5 standard errors, from 30 requests |") == 3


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
