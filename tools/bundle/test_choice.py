"""choice.py: a draw of the choice is the build's own, each way keeps what it says, and what it finds is what the setting that it keeps finds."""

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import bundle_age as ba
import choice
import draws
import fresh
import shop_fixture
import short_histories as sh
import together

import numpy as np
import pytest

ROWS = shop_fixture.rows(16)
T = ROWS[-1][2] - 10 * fresh.DAY


@pytest.fixture(autouse=True)
def seed_of_the_build(monkeypatch):
    """The steps set build.SEED, and the next test shall not have theirs."""
    monkeypatch.setattr(build, "SEED", 1)


def test_what_each_way_keeps():
    def kept(lead, teach):
        return [way for way, keeps in choice.WAYS.items() if keeps(np.array(lead), teach)]
    assert kept([0, 0], 500) == [] and kept([1, -1], 500) == []
    assert kept([1, 1, -1], 29) == ["today"]  # a lead of 1, and a standard error of 1.7
    assert kept([1, 1, -1], 30) == ["today", "from 30 requests"]
    assert kept([1, 1, 0], 100) == ["today", "from 30 requests", "from 100 requests", "a lead of 1 standard errors"]
    assert kept([1] * 5, 10) == ["today", "a lead of 1 standard errors", "a lead of 2 standard errors"]


def test_what_goes_on():
    gain, lost = {"from 30 requests": .004, "a lead of 1 standard errors": .0055, "by x": .005}, dict.fromkeys(("from 30 requests", "a lead of 1 standard errors", "by x"), [])
    assert choice.goes_on(gain, lost, False) == "from 30 requests" and choice.goes_on(gain, lost, True) == "by x"
    assert choice.goes_on(gain | {"from 30 requests": .003}, lost, False) == "a lead of 1 standard errors"
    assert choice.goes_on(gain, lost | {"from 30 requests": ["uci"]}, False) == "a lead of 1 standard errors"
    assert choice.goes_on(dict.fromkeys(gain, 0.), lost, False) is None


def test_how_often_the_worse_is_kept():
    """Of two bundles the first finds more with the default, 10 to 8, the second more with the other setting, 5 to 6."""
    def one(kept, total, teach):
        kept = np.array(kept)[:, None]
        return None, None, np.array(total, float)[kept], kept, np.array(total, float), teach
    some = [one([1, 0], (10, 8), 20), one([0, 0], (5, 6), 40)]
    n, other, worse, behind = choice.kept_wrong(some)
    assert n == 2 and other == .25 and worse == .75 and behind == pytest.approx((9 + 5) / 16 - 1)
    assert choice.kept_wrong(some, 30, 50)[1:] == (0, 1, pytest.approx(5 / 6 - 1))


def test_from_the_orders_to_the_table(monkeypatch, tmp_path):
    monkeypatch.setattr(als_shops, "STARTS", {name: 2 for name in together.CASES})
    monkeypatch.setattr(als_shops, "CASE", lambda *_: ba.Case(ROWS, [T - 5 * fresh.DAY, T], False, build.BASELINE_ALS))
    monkeypatch.setattr(together, "CASES", ["uci", "cosmetics"])
    monkeypatch.setattr(draws, "generals_but", lambda name: [general for _, general in build.TRIED])
    monkeypatch.setattr(build, "LEAST", 50)
    monkeypatch.setitem(build.TREES, "min_data_in_leaf", 20)
    monkeypatch.setattr(draws, "DRAWS", dict.fromkeys(together.CASES, 3))
    monkeypatch.setattr(sh, "RESAMPLES", 50)
    by = "3 of 100 trees at 0.15"
    for half in (0, 1):
        for name in together.CASES:
            for seed in als_shops.SEEDS[half]:
                draws.read((name, half, None, None, tmp_path, seed))
            for small, stems in ((False, draws.stems(name, half)), (True, [f"60-{k}" for k in range(3)])):
                for stem in stems:
                    choice.read((name, stem, half, small, None, None, tmp_path))
                    for n in (0, 1):
                        draws.teach((choice.at(tmp_path, n, small, half), name, stem, ["today"], range(1, 4), "all"))
                    for system in ("today", by):
                        choice.attempt((tmp_path, name, stem, system, half, small))
    # A bundle finds what draws.py has for the setting that the build keeps.
    kept = int(np.load(tmp_path / "read/uci/1-0.npz")["kept"])
    draws.teach((tmp_path, "uci", "1-0", ["today"], range(1, 4), "all"))
    users, hit, _ = draws.customers(tmp_path, "uci", ["1-0"])
    who, some = choice.outcomes(tmp_path, "uci", "1-0", "today", 0, False)
    assert np.array_equal(who, users) and np.array_equal(some[kept], draws.whole(draws.found(tmp_path, "uci", "today", ["1-0"], range(1, 4)).right, hit)) and some[0].sum() != some[1].sum()
    # And a way what the setting that it keeps in each draw finds.
    ways = choice.choices(tmp_path, "uci", "1-0", 0, False, by)
    assert ways.shape == (3, len(choice.WAYS) + 1) and ways[0, 0] == kept
    _, x, sums, *_ = choice.bundle((tmp_path, "uci", "1-0", "today", 0, False, by))
    assert all(sums[k, j] == some[ways[k, j]][:, k].sum() for k in range(3) for j in range(ways.shape[1])) and np.allclose(x.sum(0), sums.mean(0))
    assert np.array_equal(sums[:, -1], some[0].sum(0))  # BASELINE_ALS always
    choice.choose(tmp_path, tmp_path / "choosing.md", "today", by)
    text = (tmp_path / "choosing.md").read_text()
    ours, first = (np.concatenate([choice.bundle((tmp_path, name, "1-0", "today", 0, False, by))[2].mean(0)[[j]] for name in together.CASES]) for j in (0, -1))
    row = next(line for line in text[text.index("## Against a build") :].splitlines() if line.startswith("| today | "))
    assert row.split("|")[2].strip(" *").startswith(f"{np.mean(ours / first - 1):+.1%} (") and ours.sum() != first.sum()
    assert f"| by {by} | " in text and "To the other half goes: **" in text and "| shops | " in text
    choice.count(tmp_path, tmp_path / "counted.md", "from 30 requests", "today", by)
    assert "The rule says **" in (tmp_path / "counted.md").read_text()
    # What differs from customer to customer is in the luck once: no interval gets wider, and some get narrower.
    some = [choice.bundle((tmp_path, "uci", stem, "today", 1, False, by)) for stem in draws.stems("uci", 1)]
    for order in ([0, 5, 1], [-1, 0, 5]):
        change, twice, once = choice.against(some, order)
        x = np.concatenate([b[1] for b in some])[:, order]
        assert np.allclose(change, x.sum(0) / x[:, 0].sum() - 1)
        customers = als_shops.drawn(x, np.concatenate([b[0] for b in some]))[1]
        parts = [((d - customers) ** 2).sum(0) for d in (twice, once)]
        assert (parts[1] <= parts[0] + 1e-12).all() and (order[0] == 0 or parts[1].sum() < parts[0].sum())
    # A choice that is not the build's ends the table, and so does a way that was not in effect.
    d = dict(np.load(own := choice.own_of(tmp_path, "uci", "1-0", "today", 1, False, 0)))
    together.save(own, **d | {"kept": 1 - d["kept"]})
    with pytest.raises(SystemExit, match="does not choose as the build does"):
        choice.choices(tmp_path, "uci", "1-0", 0, False, None)
    together.save(own, **d | {"scores": np.load(choice.own_of(tmp_path, "uci", "1-0", by, 1, False, 0))["scores"]})
    with pytest.raises(SystemExit, match="was not in effect"):
        choice.choices(tmp_path, "uci", "1-0", 0, False, by)
    with monkeypatch.context() as linear:
        linear.setattr(build, "LEAST", 10**6)
        choice.choices(tmp_path, "uci", "1-0", 0, False, by)
    together.save(own, **d | {"scores": np.load(choice.own_of(tmp_path, "uci", "1-0", "today", 2, False, 0))["scores"]})
    with pytest.raises(SystemExit, match="two draws of the choice are the same"):
        choice.choices(tmp_path, "uci", "1-0", 0, False, None)
