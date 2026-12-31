import math
import re
from collections import Counter

import numpy as np
import pytest
import scipy.sparse as sp

import arrivals
from fresh import DAY


def test_a_week_is_counted_by_what_was_bought_before_it():
    """Against a plain loop: a purchase of the week itself makes an item no older, but for the count by days, and a customer who comes for the first time in the week is asked nothing."""
    rng = np.random.default_rng(3)
    t = np.sort(rng.integers(0, 70 * DAY, 3000))
    u, i = rng.integers(0, 900, 3000), (rng.pareto(1, 3000) * 9 + t // (2 * DAY)).astype(int) % 900
    starts = [42 * DAY + k * arrivals.WEEK for k in range(4)]
    want = np.zeros((4, 10), int)
    rows = list(zip(u.tolist(), i.tolist(), t.tolist()))
    for n, (who, item, ts) in enumerate(rows):
        k = (ts - starts[0]) // arrivals.WEEK
        if k < 0:
            continue
        sold = [r for r in rows[:n] if r[1] == item]
        old = sum(r[2] < starts[k] for r in sold)
        kinds = [1, old == 0, 1 <= old <= 4, not any(r[2] < ts // DAY * DAY for r in sold), not sold]
        want[k, :5] += np.array(kinds, int)
        if any(r[0] == who and r[2] < starts[k] for r in rows) and not any(r[0] == who and r[2] < starts[k] for r in sold):
            want[k, 5:] += np.array(kinds, int)
    assert (want[:, [1, 2, 3, 4, 6, 7]].sum(0) > 20).all()  # each kind is there
    np.testing.assert_array_equal(arrivals.counted(u, i, t, starts), want)


def test_the_day_from_which_an_item_was_there():
    assert arrivals.there({"Date First Available": "April 3, 2022"}) == 1648944000000
    assert arrivals.there({"Publisher": "Little, Brown and Company; 1st edition (May 8, 2012)"}) == 1336435200000
    assert arrivals.there({"Publisher": "Heinemann"}) is None


def test_an_item_is_likened_to_those_that_sold():
    """Against a plain loop, with items of the same words, one word that is everywhere, and more items than a block has."""
    rng = np.random.default_rng(5)
    bags = [[], *([*(f"w{w}" for w in set(rng.zipf(1.6, 4).clip(0, 60).tolist())), "everywhere"] for _ in range(700))]
    x, sold = arrivals.weighed(bags), np.append(0, rng.permutation(np.r_[np.zeros(300, int), np.arange(1, 401)]))
    (got, other), has = (t.toarray() for t in arrivals.likened(x, sold, sold * (np.arange(701) % 2))), Counter(w for bag in bags for w in bag)
    weight = {w: math.log(len(bags) / n) for w, n in has.items() if n <= arrivals.COMMON * len(bags)}

    def like(a, b):
        a, b = ({w: weight[w] for w in set(bag) if w in weight} for bag in (a, b))
        return sum(a[w] * b[w] for w in a.keys() & b.keys()) / (math.hypot(*a.values()) * math.hypot(*b.values()) or 1)
    for n in (1, 2, 250, 503, 700):
        best = sorted(((like(bags[i], bags[n]) - (sold > sold[i]).sum() * 1e-3 / 399, sold[i]) for i in range(1, 701) if sold[i] and i != n), reverse=True)[:arrivals.NEAREST]
        want = [(v, s) for v, s in best if v > 0]
        assert len({s for _, s in want}) == len(want)
        near = np.flatnonzero(got[:, n])
        np.testing.assert_allclose(sorted(got[near, n]), sorted(v for v, _ in want), atol=1e-5)
        assert {sold[i] for i in near} == {s for _, s in want}
    assert other.any() and not other[::2].any()  # a table of its own for other sales


def test_a_vector_is_borrowed_for_as_long_as_an_item_has_few_purchases():
    vecs, table = np.array([[0, 0], [2, 0], [0, 4], [0, 0], [1, 1], [3, 3]], np.float32), np.zeros((6, 6))
    table[1, 3], table[2, 3] = .75, .25
    table[1, [4, 5]] = .5
    got = arrivals.borrowed(vecs, sp.csr_matrix(table), np.array([0, 50, 50, 0, 1, 5]))
    np.testing.assert_allclose(got, [[0, 0], [2, 0], [0, 4], [1.5, 1], [2, 1], [3, 3]])


def made_up(at, later=0):
    """A shop of 100 days, in which kinds of items come in one after the other, and the customers of a kind take what is new in it. later draws the purchases anew that come after the first two days of the last week."""
    rng = np.random.default_rng(2)
    n = 9000
    t = np.sort(rng.integers(0, 100 * DAY, n))
    if later:
        n_late = (t >= 95 * DAY).sum()
        rng_late = np.random.default_rng(later)
    u = rng.integers(0, 500, n)
    kind = np.where(rng.random(n) < .85, u % 16, rng.integers(0, 16, n))
    i = kind + 16 * ((t / DAY / 2).astype(int) - rng.integers(0, 10, n)).clip(0)
    if later:
        u[-n_late:], i[-n_late:] = rng_late.integers(0, 500, n_late), rng_late.permutation(i[-n_late:])
    (at / "uci").mkdir(exist_ok=True)
    np.savez(at / "uci/orders.npz", u=u, i=i, t=t, names=np.arange(i.max() + 1))
    b = [arrivals.bundle("uci", at, 93 * DAY, 1, new) for new in (False, True)]
    return t, i, b, arrivals.weighed([[], *([f"kind {item % 16}", f"season {item // 16}"] for item in b[1].names[1:])])


def test_a_bundle_knows_what_is_for_sale_and_nothing_of_its_sales(tmp_path):
    t, i, (old, b), _ = made_up(tmp_path)
    first = {item: ts for item, ts in reversed(list(zip(i.tolist(), t.tolist())))}
    came, new = ({item for item, ts in first.items() if lo <= ts < hi} for lo, hi in ((2 * DAY, 93 * DAY), (93 * DAY, 100 * DAY)))
    real = [item for code, item in zip(b.ix, b.names[1:]) if len(code) == 7]
    assert set(old.names[1:]) == set(i[t < 93 * DAY]) and set(real) - set(old.names[1:]) == new != set() and len(set(real)) == len(real)
    made_up_ones = [item for code, item in zip(b.ix, b.names[1:]) if len(code) > 7]  # the file ends 84 days too early
    assert set(made_up_ones) <= came and len(made_up_ones) == round((93 * DAY + arrivals.AHEAD - int(t[-1])) / arrivals.AHEAD * len(came))
    assert old.known == b.known and max(ts for *_, ts in b.known) < 93 * DAY <= min(ts for *_, ts in b.week)
    assert (b.sold(b.known) == 0).sum() - 1 == len(b.names) - len(old.names)


def test_the_ways_find_new_items_and_see_no_purchase_to_come(tmp_path):
    """In a shop whose customers want what is new of a kind the ways that read words show items that nobody had bought, and are right. The purchases of the last days drawn anew change no list of a moment before them."""
    ways, shown = arrivals.WAYS, []
    for later in (0, 9):
        *_, (old, b), x = made_up(tmp_path, later)
        got = arrivals.shown_by(ways, old, b, arrivals.vectors("uci", tmp_path / str(later), b), x)
        y = got[arrivals.KNOWN][0]
        never = b.sold(b.known) == 0
        shown.append({way: {(u, ts): (row.tolist(), want) for u, ts, row, want in zip(y.users, y.ts, rows, y.wanted)} for way, (_, rows, _) in got.items()})
    right = {way: sum(never[i] and i in want for row, want in lists.values() for i in row if i) for way, lists in shown[0].items()}
    assert right[arrivals.TODAY] == 0 < min(right[arrivals.VECTOR], right[arrivals.COLUMN], right[arrivals.LAST])
    pairs = [(row, shown[0][arrivals.TODAY][asked][0]) for asked, (row, _) in shown[0][arrivals.LAST].items()]
    assert all(a[:-1] == b[:-1] and (a[-1] == b[-1] or never[a[-1]]) for a, b in pairs)
    for way in ways:
        early = {asked for asked in shown[0][way].keys() & shown[1][way].keys() if asked[1] < 95 * DAY}
        assert len(early) > 50 and all(shown[0][way][asked][0] == shown[1][way][asked][0] for asked in early), way


def kept(work, name, ks, gains, never=(0, .01, .06, .06, .02), orders=(1, 3)):
    """What ask leaves in WORK of a shop where 0.7.0 finds one right item for each of 400 customers, all among those bought more often, each way so many more of them, and so many never bought ones besides. All but the first customers of a gain find as many as before."""
    (work / name / "lists").mkdir(parents=True)
    users = np.array([f"{name} {n}" for n in range(400)])
    for k in ks:
        out = {}
        for n, (gain, new) in enumerate(zip((0, *gains), never)):
            right = np.zeros((400, 3), int)
            right[:, 2] = 2
            right[: round(abs(gain) * 800), 2] += int(np.sign(gain))
            right[400 - round(new * 400):, 0] = 1
            out |= {f"right-{n}": right, f"places-{n}": right}
        np.savez(work / name / "lists" / f"{k}.npz", ways=np.array(arrivals.WAYS), users=users, wanted=np.zeros((400, 3)), orders=np.tile(orders, 200), **out)


@pytest.fixture
def few_draws(monkeypatch):
    monkeypatch.setattr(arrivals.sh, "RESAMPLES", 400)
    monkeypatch.setattr(arrivals.sh, "head", lambda: "a commit")
    monkeypatch.setattr(arrivals, "beside", lambda *_: [])


def test_the_choice_takes_less_code_where_the_gain_is_as_good_and_no_way_that_loses(tmp_path, few_draws):
    def taken(electronics, at):
        for name, ks, gains in (("uci", range(26), (.02, .1, .103, .3)), ("electronics", range(11), electronics), ("choose a", range(4), (.02, .1, .103, .3)), ("choose b", range(4), (.02, .1, .103, .3))):
            kept(tmp_path / at, name, ks, gains)
        arrivals.choose(tmp_path / at, tmp_path / f"{at}.md")
        text = (tmp_path / f"{at}.md").read_text()
        assert all(float(lo) <= float(value) <= float(hi) for value, lo, hi in re.findall(r"(\S+)% \((\S+)% to (\S+)%\)", text))
        return text.split("Taken: ")[1].split(".**")[0]
    assert taken((.02, .1, .103, .3), "a") == arrivals.VECTOR
    assert taken((.02, .1, .13, .3), "b") == arrivals.COLUMN
    assert taken((.02, -.1, .103, .3), "c") == arrivals.COLUMN
    assert taken((.02, -.1, -.1, .3), "d") == arrivals.KNOWN


def test_each_line_of_the_check_can_refuse(tmp_path, few_draws):
    def lines(at, broken=None, **worse):
        for name, ks in arrivals.half(tmp_path, "check").items():
            kept(tmp_path / at, name, ks, *worse[name.split()[0]] if name.split()[0] in worse else [(0, .05, .05, 0)])
        for name in ("check a", "check b"):
            kept(tmp_path / at, name, range(4), (0, .05, .05, 0), *([broken] if broken else []))
        arrivals.check(tmp_path / at, arrivals.VECTOR, tmp_path / f"{at}.md")
        return ["yes" in line.split("|")[-2] for line in (tmp_path / f"{at}.md").read_text().split("|---|---|---|\n")[1].split("\n\n")[0].split("\n")]
    assert lines("whole") == [True] * 7
    small = (0, -.05, 0, 0)
    assert lines("no gain", electronics=[small], jewelry=[small]) == [False, True, False] + [True] * 4
    assert lines("none where items are sold once", pakistan=[small]) == [True, False, False] + [True] * 4
    assert lines("one shop loses", cosmetics=[(0, -.03, 0, 0)]) == [True, True, False] + [True] * 4
    assert lines("reviews find it by its events", (0, .06, .06, .06, .02)) == [True] * 6 + [False]
    assert lines("reviews find it by the last place", (0, .01, .06, .06, .2)) == [True] * 4 + [False, True, True]
