"""newcomers.py: its lists are a plain loop's, know nothing of their moment or later, and the choice does not see the other half."""

import build  # first: it limits BLAS to one thread before numpy loads
import json
import subprocess
import sys

import bundle_age as ba
import newcomers as s
import own_auto as oa
import small_shops as ss
from test_own_auto import DAY, T, orders

import numpy as np
import pytest

rows = sorted(orders() + [(f"n{k}", f"i{i:03d}", T + k * DAY + k) for k in range(1, 28) for i in (k % 5, 3 * k)] + [("n9", "new", T + 9 * DAY)] + [(f"c{k:02d}", "new", T + 9 * DAY - k) for k in range(20)]
              + [(f"m{k}", "new", T + (12 + k) * DAY) for k in range(6)], key=lambda r: (r[2], r[0], r[1]))


def plain(rows, ts, had, bought, every):
    """Of one request what count keeps, counted anew."""
    at = T + (ts - T) // every * every
    known = {i for _, i, t in rows if t < at}

    def sold(lo, hi):
        who = {}
        for u, i, t in rows:
            if i in known and lo <= t < hi:
                who.setdefault(i, set()).add(u)
        return sorted(((i, len(x)) for i, x in who.items()), key=lambda x: (-x[1], x[0]))
    live = [[i for i, _ in sold(ts - d * DAY, ts) if i not in had][:10] for d in (14, 28, 56)]
    popular = [i for i, _ in sold(at - 30 * DAY, at)[:500] if i not in had]
    lists = [list(dict.fromkeys(x))[:10] for x in (*(x + popular for x in live), popular + live[0])]
    made = {d: {(u, t) for u, i, t in rows if i in known and ts - d * DAY <= t < ts} for d in (14, 28)}
    return [len((bought - had) & set(x)) for x in lists], [len(made[d]) for d in (14, 28)], [([0] * 10 + sorted(n for _, n in sold(ts - d * DAY, ts)))[-10] for d in (14, 28)]


@pytest.mark.parametrize("every", [s.WEEK, s.NEVER])
def test_what_is_counted_is_a_plain_loop_s(every):
    asked = s.asked_of(rows, T)
    assert len(asked["new"]) == 33
    for some in (asked["new"], [(f"o{k}", T + k * DAY, {f"i{i:03d}" for i in range(k % 7)}, {f"i{i:03d}" for i in range(3, 20)}) for k in range(28)]):
        got = s.count(rows, some, T, every)
        want = [plain(rows, ts, had, bought, every) for _, ts, had, bought in some]
        assert want and all(got[k].tolist() == [x[n] for x in want] for n, k in enumerate(("right", "orders", "tenth")))
    got = s.count(rows, asked["new"], T, every)
    assert len({tuple(x) for x in got["right"].T.tolist()}) == 4  # no list is another


def test_an_item_waits_for_the_bundle_that_knows_it():
    """"new" first sells nine days after the first build, so the second bundle lacks it and the third, of day 14, has it."""
    some = [(f"m{k}", T + (12 + k) * DAY, set(), {"new"}) for k in range(6)]
    assert s.count(rows, some, T)["right"][:, 0].tolist() == [0, 0, 1, 1, 1, 1]
    assert not s.count(rows, some, T, s.NEVER)["right"].any()


def test_what_is_bought_from_a_moment_on_changes_no_list():
    asked = [x for x in s.asked_of(rows, T)["new"] if x[1] <= T + 12 * DAY]
    last = asked[-1][1]
    ids = sorted({i for _, i, _ in rows})

    def moved(lo, hi):
        return [(u, ids[(ids.index(i) + 7) % len(ids)] if lo <= t < hi else i, t) for u, i, t in rows]
    was = {k: x.tolist() for k, x in s.count(rows, asked, T).items()}
    assert was == {k: x.tolist() for k, x in s.count(moved(last, 10**15), asked, T).items()} != {k: x.tolist() for k, x in s.count(moved(last - 5 * DAY, last), asked, T).items()}


def test_a_shop_of_some_customers_goes_on_getting_new_ones(monkeypatch, tmp_path):
    """As many of the new customers as of the old are its own, and those are not asked."""
    many = sorted(rows + [(f"x{k}", "i001", T + k * DAY // 40) for k in range(1000)], key=lambda r: (r[2], r[0], r[1]))
    monkeypatch.setattr(oa, "case", lambda *_: ba.Case(many, [T], True, build.BASELINE_ALS))
    ss.case_kept.cache_clear()
    shop, still = s.drawn("uci", 40, 0, tmp_path), s.drawn("uci", 40, 0, tmp_path, still=True)
    ss.case_kept.cache_clear()
    own = {u for u, *_ in shop.rows}
    came = {u for u in own if min(t for v, _, t in many if v == u) >= T}
    old = {u for u, _, t in many if t < T}
    assert len(own - came) == 40 and abs(len(came) / 1033 - 40 / len(old)) < .05
    assert still.rows == [r for r in shop.rows if r[0] not in came] and still.asked == shop.asked  # D289's
    assert not own & {u for x in shop.asked.values() for u, *_ in x} and len(shop.asked["new"]) == 1033 - len(came)


def test_split_takes_what_let_in_takes(tmp_path):
    """On shops of fewer and fewer of the customers, and on ones that sell few items."""
    before, seen = [(u, i, t + 1_600_000_000_000) for u, i, t in rows if t < T], set()  # split.py refuses times of 1970
    for n in (90, 60, 40, 30, 25, 20, 10):
        for items in (500, 30, 12):
            some = [(u, i, t) for u, i, t in before if u < f"c{n:02d}" and int(i[1:]) < items]
            (tmp_path / "orders.csv").write_text("customer_id,item_id,timestamp\n" + "".join(f"{u},{i},{t}\n" for u, i, t in some))
            taken = subprocess.run([sys.executable, s.HERE / "split.py", tmp_path / "orders.csv", tmp_path / f"{n}-{items}", "--category", "Shop"], capture_output=True).returncode == 0
            assert s.let_in(some) == taken, (n, items)
            seen.add((items, taken))
    assert seen == {(500, True), (500, False), (30, True), (30, False), (12, False)}


def shop(group, was, now, source="uci", unit="1", few=0):
    """A shop whose requests find was by the 14 days and now by the bundle's list, where the way acts."""
    n = len(was)
    x = {"right": np.stack([was, was, was, now], 1), "orders": np.zeros((n, 2), int), "tenth": np.zeros((n, 2), int)}
    return s.Asked(source, group, unit, group, few, {("new", "week"): x})


def test_a_draw_takes_the_periods_of_one_brand_together():
    """Three units that change alike have an interval without width, whatever their periods do, and two are too few to say."""
    way = s.Way("bundle", "tenth", 5)
    some = [shop(0, np.array([10]), np.array([b]), unit=u) for u in "abc" for b in (5, 19)]
    assert s.change_of(some, way.right) == pytest.approx((.2, .2, .2)) and s.change_of(some[:4], way.right) is None


def test_a_group_s_change_is_the_mean_of_its_sources():
    way = s.Way("bundle", "tenth", 5)
    some = [shop(0, np.array([was]), np.array([now]), source, u) for source, was, now in (("uci", 100, 110), ("X5", 1000, 1300)) for u in "abc"]
    assert s.change_of(some, way.right) == pytest.approx((.2, .2, .2))


def test_the_way_acts_under_its_least_and_nowhere_else():
    x = {"right": np.array([[1, 2, 3, 4]] * 4), "orders": np.array([[249, 249], [249, 250], [250, 249], [300, 900]]), "tenth": np.array([[4, 4], [4, 5], [5, 4], [9, 9]])}
    for by, least in (("orders", 250), ("tenth", 5)):
        assert [s.Way(list_, by, least).right(x).tolist() for list_ in ("bundle", "28 days", "grows")] == [[4, 4, 1, 1], [2, 2, 1, 1], [3, 2, 1, 1]]


def test_the_choice_is_the_rule_s():
    """The best way of each kind that harms no group, or one with less code within a point of it; where the kinds differ, what harms neither."""
    a, b, c = s.Way("bundle", "tenth", 10), s.Way("bundle", "tenth", 20), s.Way("28 days", "orders", 500)

    def ways(**mean):
        return {way: {0: (x, x - .01, x + .01)} for way, x in zip((a, b, c), mean.values())}
    assert s.choice({"customers": ways(a=.05, b=.055, c=.06), "items": ways(a=.05, b=.055, c=.06)}) == ({"customers": b, "items": b}, b)
    assert s.choice({"customers": ways(a=.05, b=.055, c=.07), "items": ways(a=.01, b=.03, c=.0)}) == ({"customers": c, "items": b}, b)
    harms = ways(a=.05, b=.06, c=.02) | {b: {0: (.2, .1, .3), 100: (-.02, -.03, -.01)}}
    assert s.choice({"customers": ways(a=.02, b=.08, c=.02), "items": harms}) == ({"customers": b, "items": a}, a)
    assert s.loses({0: (-.004, -.005, -.003), 100: (-.02, -.05, .001), 250: (-.006, -.02, -.001)}) == [250]
    assert s.choice({"customers": {b: harms[b]}, "items": {b: harms[b]}})[1] is None


def test_the_choice_does_not_see_the_other_half(monkeypatch, tmp_path):
    """Whatever the shops and the customers of the second half find, the table of the choice is the same; the halves share no shop, no brand and no customer."""
    monkeypatch.setattr(s.sh, "head", lambda: "here")
    monkeypatch.setattr(s.sh, "RESAMPLES", 100)
    rng = np.random.default_rng(1)

    def written(at, other):
        for kind, names in (("customers", [f"{n}-{k}" for n in (200, 400) for k in range(8)]), ("items", [f"brand-{b}-{at_}" for b in "abcdefgh" for at_ in (0, 1)])):
            for source in ("electronics", "cosmetics"):
                for name in names:
                    r = np.random.default_rng([ord(x) for x in kind + source + name])
                    asked = {"half": r.integers(0, 2, 40), **{f"{how}/{k}": r.integers(0, 9, (40, n)) for how in ("week", "never") for k, n in (("right", 4), ("orders", 2), ("tenth", 2))}}
                    s.together.save(s.path_of(at, kind, source, name), let_in=True, fortnight=int(r.integers(0, 400)), few=3, **{f"{w}/{k}": x for w in s.WHO for k, x in asked.items()})
        second = {x[0] for kind in s.KINDS for x in s.halves(at, kind)[1]}
        for path in sorted((at / "newcomers").glob("*/*/*.npz")) if other else ():
            d = dict(np.load(path))
            for w in s.WHO:
                hidden = np.ones(40, bool) if path in second else d[f"{w}/half"] == 1
                d[f"{w}/week/right"][hidden] = rng.integers(0, 9, (hidden.sum(), 4))
            s.together.save(path, **d)
        s.choose(at, at / "out.md")
        return (at / "out.md").read_text(), json.loads((at / "newcomers/chosen.json").read_text())
    was = written(tmp_path / "a", False)
    assert was == written(tmp_path / "b", True)
    for kind in s.KINDS:
        first, second = s.halves(tmp_path / "a", kind)
        assert first and second and not {x[3] for x in first} & {x[3] for x in second}
        assert abs(len(first) - len(second)) <= 6
    if was[1]:
        s.confirm(tmp_path / "a", tmp_path / "a/check.md")
        assert "onfirmed.**" in (tmp_path / "a/check.md").read_text()
