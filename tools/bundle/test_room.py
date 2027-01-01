from collections import defaultdict

import numpy as np
import pytest

import arrivals as ar
import build
import fresh
import partners as p
import room
from test_arrivals import made_up


@pytest.fixture
def shop(tmp_path, monkeypatch):
    """The made-up shop with a ranker that sees 340 candidates, where its requests have 310 to 390 without likeness."""
    monkeypatch.setattr(build, "RANKER_ROWS", 340)
    monkeypatch.setattr(p, "SPAN", ar.WEEK)
    *_, (_, b), x = made_up(tmp_path)
    rows = b.known + b.week
    return b, room.tables(b, x), p.Asked(p.Case(rows, [b.T], True), 0, rows, b.ix, True), ar.vectors("uci", tmp_path, b)


def test_the_likest_items_push_nothing_out(shop):
    """Against a plain sum over the history: the second way fills the places that 0.7.0's candidates leave with the likest others, the third has room for all, and the column of D363 loses some of 0.7.0's."""
    b, tables, x, vecs = shop
    side = room.Side(vecs[1], .01, fresh.State(b.known + b.week, b.ix, p.YEAR), {n: (how, last) for n, (how, _, last) in tables.items()}, p.Reading(live=True))
    how, _, table = tables["likeness"]
    table, free, pushed = table.toarray(), 0, 0
    asks = [r for r, hist in enumerate(x.hists) if len(hist)][:150]
    for r, (ids, bits, *_) in zip(asks, side.ask([(x.hists[r], x.ts[r], x.times[r]) for r in asks])):
        like = (.5 ** ((x.ts[r] - x.times[r]) / fresh.DAY / how.half)) @ table[x.hists[r]]
        seen = {way: ids[some.rows(bits)].tolist() for way, some in room.WAYS.items()}
        today = seen[ar.KNOWN]
        named = sorted((i for i in range(len(like)) if like[i] > 0 and i not in x.hists[r]), key=lambda i: -like[i])[: p.NAMED]
        others = [i for i in named if i not in ids[bits & room.TODAY > 0]]
        assert seen[room.ALONE] == today and set(seen[room.WIDE]) == {*today, *others} and len(seen[room.WIDE]) == len(today) + len(others)
        n = min(340 - len(today), len(others))
        assert set(today) <= set(seen[room.FILLED]) and len(seen[room.FILLED]) == len(today) + n
        np.testing.assert_allclose(sorted(like[list(set(seen[room.FILLED]) - set(today))]), sorted(like[others[:n]]), rtol=1e-5)
        free, pushed = free + (0 < n < len(others)), pushed + (not set(today) <= set(seen["the column of D363"]))
    assert free > 10 and pushed > 10


def test_the_rarest_item_is_counted_by_the_other_customers(shop):
    b, _, x, _ = shop
    buyers = defaultdict(set)
    for u, i, _ in b.known:
        buyers[b.ix[i]].add(u)
    got = room.rarest(b, x)
    assert got.tolist() == [min(len(buyers[i] - {u}) for i in hist.tolist()) for u, hist in zip(x.users, x.hists)] and len(set(got.tolist())) > 3


def test_the_released_gateway_reads_what_seven_customers_bought(tmp_path, monkeypatch):
    """Against counts by plain loops: what is read of a history, by the partners and not by the likeness, the best sellers, and what those get of whom nothing is read. A history goes back a year from the request, here 30 days."""
    monkeypatch.setattr(p, "SPAN", ar.WEEK)
    monkeypatch.setattr(p, "YEAR", 30 * fresh.DAY)
    monkeypatch.setattr(p, "scorer", p.scorer)
    *_, (_, b), words = made_up(tmp_path)
    vecs, rows, had, lines = ar.vectors("uci", tmp_path, b), b.known + b.week, defaultdict(set), defaultdict(list)
    x, shown, _ = room.released(b, vecs)
    tables = {n: (how, last) for n, (how, _, last) in ar.tables(b, words).items()}
    side = room.Served(b, vecs[1], .01, None, tables)
    for u, i, _ in b.known:
        had[u].add(b.ix[i])
    for u, i, t in rows:
        lines[u].append((t, b.ix.get(i, 0)))
    pairs = [(u, *some, two[0]) for u, its in lines.items() for n, two in enumerate(its) for one in its[max(n - 5, 0) : n] if two[0] - one[0] <= p.YEAR and one[1] != two[1] and one[1] and two[1] for some in [(one[1], two[1])]]
    bought = [sum(i in its for its in had.values()) for i in range(len(b.ix) + 1)]
    seen, strangers = [], 0
    for r in np.random.default_rng(1).permutation(len(x.users))[:40].tolist():
        ts, hist = x.ts[r], x.hists[r].tolist()
        assert all(t >= ts - p.YEAR for t in x.times[r]) and len(hist) == sum(ts - p.YEAR <= t < ts and i > 0 for t, i in lines[x.users[r]])
        for i, read in zip(hist, side.reads(x.hists[r], ts).tolist()):
            live = {u for u, one, two, t in pairs if i in (one, two) and ts - p.YEAR <= t < ts}
            built = {u for u, its in had.items() if i in its and len(its) > 1}
            assert read == (len(live) >= 7 and len(built) >= 7)
            seen.append(read)
        lately = defaultdict(set)
        for u, i, t in rows:
            if ts - 14 * fresh.DAY <= t < ts and i in b.ix:
                lately[b.ix[i]].add(u)
        best = sorted((i for i in lately if len(lately[i]) >= 5), key=lambda i: (-len(lately[i]), i))
        best += [i for i in sorted(range(1, len(bought)), key=lambda i: (-bought[i], i))[:500] if i not in best]
        new = [i for i in best if i not in hist][:10]
        assert side.sellers(ts).tolist() == best[:100] and side.best_sellers == best and side.stranger(x.hists[r], ts, 14) == new
        weights, read = .5 ** ((ts - x.times[r]) / fresh.DAY / build.HALF_LIFE), side.reads(x.hists[r], ts)
        if read.any():
            ids, _, found, *_ = next(side.ask([(x.hists[r], ts, x.times[r])]))
            for name, some in (("10", read), ("likeness", read | True)):
                np.testing.assert_allclose(found[:, p.names(tables).index(f"sum of {name}")], np.log1p((weights * some) @ tables[name][1][x.hists[r]].toarray())[ids], rtol=1e-4, atol=1e-5)
        else:
            assert shown[r].tolist() == new
            strangers += 1
    assert 0 < sum(seen) < len(seen) and strangers


def test_a_customer_who_buys_an_item_again_counts_once():
    rng = np.random.default_rng(1)
    rows = [(int(u), int(i), int(t)) for u, i, t in zip(rng.integers(8, size=900), rng.integers(1, 31, size=900) // 2, np.sort(rng.integers(90 * fresh.DAY, size=900)))]
    state = fresh.State(rows, {i: i + 1 for i in range(16)})
    now = room.Buyers(state, 7)
    for ts in np.sort(rng.integers(100 * fresh.DAY, size=300)).tolist():
        now.to(ts)
        assert now.best(5)[:5] == state.best_sellers(ts, 7 * fresh.DAY, 5)


def test_a_column_is_tested_on_requests_that_did_not_teach_it():
    """A column that says what is wanted finds it in the other half; one that is right in the half that teaches alone does not."""
    rng, lessons = np.random.default_rng(1), []
    every = p.names(room.NAMES)
    for n in range(1200):
        y, ids = np.arange(60) == rng.integers(60), np.arange(1, 61)
        x = np.zeros((60, len(every)), np.float32)
        x[:, every.index("sum of likeness")] = y
        lessons.append(p.Lesson((n, 0), {"moment"}, ids, np.full(60, p.NEAR), x, None, y, None, None))
    assert room.tested(room.WAYS[room.ALONE], lessons) == 1200 > 3 * room.tested(room.WAYS[ar.KNOWN], lessons)
    assert len({room.tested(room.WAYS[way], lessons[: build.FEW - 1]) for way in (ar.KNOWN, room.ALONE)}) == 1  # the fixed weights have none for the column
    for q in lessons[1::2]:
        q.x[:] = 0
    assert room.tested(room.WAYS[room.ALONE], lessons) < 600


def kept(work, name, gains, simple=-.1, tested=(100, 110, 110, 110), where="room"):
    """Bundles in which 0.7.0 has two right items for each of 400 customers, each of OURS a share more or less, or of RELEASED the one with the column, and the best simple method a share of them."""
    (work / name / where).mkdir(parents=True)
    for k in (-1, 0):
        out = {}
        for n, gain in enumerate((0, 0, *gains, 0) if where == "room" else (0, *gains)):
            right = np.zeros((400, 3), int)
            right[:, 2] = 2
            right[: round(abs(gain) * 800), 2] += int(np.sign(gain))
            out[f"right-{n}"] = right
        found, one = np.zeros((400, len(room.SIMPLE)), int), np.full(400, 2)
        one[: round(abs(simple) * 800)] += int(np.sign(simple))
        found[:, 3] = one
        if k == 0:
            found[:, 4] = 9  # which nobody could know before
        np.savez(work / name / where / f"{k}.npz", users=np.array([f"{n}" for n in range(400)]), orders=np.tile((1, 3), 200), rarest=np.tile((0, 4, 9, 9), 100), tested=np.array(tested), simple=found, **out)


@pytest.fixture
def taken(tmp_path, monkeypatch):
    names = [*(n for n in room.FIVE if n != "X5"), *ar.PARTS, room.APART, "small uci 01"]
    monkeypatch.setattr(ar.sh, "RESAMPLES", 400)
    monkeypatch.setattr(ar.sh, "head", lambda: "a commit")
    monkeypatch.setattr(room, "tuned", lambda name, k: k < 0)
    monkeypatch.setattr(room, "asked_at", lambda work: dict.fromkeys(names, (-1, 0)))

    def of(at, *slow, every=(.03, .04, .04), **others):
        for name in names:
            kept(tmp_path / at, name, **{"gains": every} | others.get(name.split()[0].split(",")[0], {}))
        room.choose(tmp_path / at, tmp_path / f"{at}.md", slow)
        return (tmp_path / f"{at}.md").read_text().split("Taken: ")[1].split(".**")[0]
    return of


def test_the_choice_takes_the_least_code_that_holds_every_line(taken):
    most = (.03, .06, .06)
    assert taken("three quarters of the best") == room.ALONE
    assert taken("under three quarters", every=most) == room.FILLED
    assert taken("too slow", room.FILLED, every=most) == room.WIDE
    assert taken("under 2%", every=(.01, .01, .01)) == "none"
    assert taken("under 2% at uci", uci={"gains": (.01, .06, .06)}) == room.FILLED
    assert taken("pakistan is no part of the mean", every=(.01, .01, .01), uci={"gains": (.03, .03, .03)}, pakistan={"gains": (.5, .5, .5)}) == "none"
    assert taken("a simple method is as good", every=most, **{name: {"gains": most, "simple": .06} for name in ("uci", "electronics", "cosmetics", "X5", "jewelry")}) == "none"
    assert taken("the small shops lose", small={"gains": (-.1, .04, .04)}) == room.FILLED
    loses = {"gains": (-.1, -.1, -.1)}
    assert taken("one loses and its build does not see it", every=most, pakistan=loses) == "none"
    assert taken("one loses and its build sees it", every=most, pakistan=loses | {"tested": (100, 100, 100, 100)}) == f"{room.FILLED}, tested"


def test_the_second_count_opens_the_check_or_keeps_it_shut(tmp_path, monkeypatch):
    names = [*(n for n in room.FIVE if n != "X5"), *ar.PARTS, room.APART, "small uci 01"]
    monkeypatch.setattr(ar.sh, "RESAMPLES", 400)
    monkeypatch.setattr(ar.sh, "head", lambda: "a commit")
    monkeypatch.setattr(room, "tuned", lambda name, k: k < 0)
    monkeypatch.setattr(room, "asked_at", lambda work: dict.fromkeys(names, (-1, 0)))
    for at, first, second in (("opened", .01, .03), ("shut", .03, .01)):
        for name in names:
            kept(tmp_path / at, name, (first,) * 3)
            kept(tmp_path / at, name, (second,), where="again")
        room.again(tmp_path / at, tmp_path / f"{at}.md")
    assert "**The check may be opened.**" in (tmp_path / "opened.md").read_text()
    assert "**The check stays shut.**" in (tmp_path / "shut.md").read_text()


def test_each_line_of_the_check_can_refuse(tmp_path, monkeypatch):
    names = "synerise", "parts", "small synerise 001"
    monkeypatch.setattr(ar.sh, "RESAMPLES", 400)
    monkeypatch.setattr(ar.sh, "head", lambda: "a commit")
    monkeypatch.setattr(room, "asked_at", lambda work, half: dict.fromkeys(names, (-1, 0)))

    def lines(at, **others):
        for name in names:
            kept(tmp_path / at, name, **{"gains": (.04,), "where": "again"} | others.get(name.split()[0], {}))
        room.check(tmp_path / at, tmp_path / f"{at}.md")
        return ["yes" in line.split("|")[-2] for line in (tmp_path / f"{at}.md").read_text().split("|---|---|---|\n")[1].split("\n\n")[0].split("\n")]
    assert lines("whole") == [True] * 5
    assert lines("under 2%", synerise={"gains": (.01,)}) == [False] + [True] * 4
    assert lines("a simple method is as good", synerise={"gains": (.04,), "simple": .04}) == [True, False] + [True] * 3
    assert lines("the parts lose", parts={"gains": (-.05,)}) == [True, True, False, True, True]
    assert lines("the small shops find fewer", small={"gains": (-.005,)}) == [True] * 3 + [False, True]
    assert lines("further behind a simple method", parts={"gains": (-.005,), "simple": .1}) == [True] * 4 + [False]
    assert lines("less far behind", parts={"gains": (.04,), "simple": .1}) == [True] * 5
    lines("customers 0, 1 and 2 gain", synerise={"gains": (3 / 800,)})
    beside, = (line.split(" | ") for line in (tmp_path / "customers 0, 1 and 2 gain.md").read_text().split("## By")[0].split("\n") if "even IDs" in line)
    assert beside[1] == "200" and beside[4].startswith("+0.5%")


def test_names_as_codes_open_the_check_if_they_keep_half_of_the_gain(tmp_path, monkeypatch):
    monkeypatch.setattr(ar.sh, "RESAMPLES", 400)
    monkeypatch.setattr(ar.sh, "head", lambda: "a commit")
    monkeypatch.setattr(room, "asked_at", lambda work, half="choose": {"uci" if half == "choose" else room.CODES: (-1, 0)})
    for at, gain in (("kept", .03), ("lost", .02)):
        kept(tmp_path / at, "uci", (.05, 0, 0))
        kept(tmp_path / at, room.CODES, (gain, 0, 0))
        room.codes(tmp_path / at, room.ALONE, tmp_path / f"{at}.md")
    assert "keep 60% of the gain, so the check may be opened" in (tmp_path / "kept.md").read_text()
    assert "keep 40% of the gain, so the check stays shut" in (tmp_path / "lost.md").read_text()


def test_both_sets_of_weights_are_asked_of_one_bundle(tmp_path, monkeypatch):
    """Where every shop counts as small: first the weights of small shops, then the shop's own, and the simple method by what the same gateway reads, which knows no item that first sold in the week."""
    monkeypatch.setattr(p, "SPAN", ar.WEEK)
    monkeypatch.setattr(p, "scorer", p.scorer)
    monkeypatch.setattr(build, "FEW", 10**6)
    monkeypatch.setattr(room, "start", lambda *_: 93 * fresh.DAY)
    *_, (b, _), _ = made_up(tmp_path)
    name, users, x, same = room.both_weights(("uci", 0, 1, tmp_path))
    asked, ten, ranker = room.released(b, ar.vectors("uci", tmp_path, b))
    assert name == "uci" and users == asked.users and not same and build.FEW == 10**6 and ranker.requests > 10
    assert x[1].tolist() == [len(want & set(row)) for want, row in zip(asked.wanted, ten.tolist())] and x[1].tolist() != x[2].tolist()
    monkeypatch.setattr(build, "FEW", 0)
    _, ten, _ = room.released(b, ar.vectors("uci", tmp_path, b))
    assert x[2].tolist() == [len(want & set(row)) for want, row in zip(asked.wanted, ten.tolist())]
    side, rows = room.Served(b, ar.vectors("uci", tmp_path, b)[1], .01, None, {}), b.known + b.week
    names = [None, *sorted({i for _, i, _ in rows})]
    assert x[0].tolist() == [any(side.reads(h, ts)) for h, ts in zip(asked.hists, asked.ts)]

    def reads(hist, ts):
        return np.array([names[i] in b.ix and side.reads(np.array([b.ix[names[i]]]), ts)[0] for i in hist.tolist()])
    for n, how in ((3, None), (4, reads)):
        assert x[n].tolist() == p.simple_right(p.Case(rows, [b.T], True), 0, rows, {i: k for k, i in enumerate(names) if k}, True, how)[1][:, p.SIMPLE.index(room.BM25)].tolist()
    assert x[3].tolist() != x[4].tolist()


def test_the_weights_of_small_shops_go_out_by_a_loss_for_certain_alone(monkeypatch):
    monkeypatch.setattr(ar.sh, "RESAMPLES", 400)

    def told(small, shops=1, same=False):
        """200 customers, in every shop, of whom each finds two items by the shop's own weights and so many of them one more or less."""
        own, other = np.full(200, 2), np.full(200, 2)
        other[: abs(small)] += np.sign(small)
        stay, text = room.told([(f"shop {n}", [f"{u}" for u in range(200)], np.stack([own > 2, other, own, own + 1, own]), same and n > 0) for n in range(shops)])
        return stay, "\n".join(text)
    assert [told(n)[0] for n in (-40, -1, 0, 40)] == [False, True, True, True]
    assert "| those of small shops | 360 | -10.0% (" in told(-40)[1] and "the whole history | 600 | +66.7% (" in told(-40)[1] and "customers bought | 400 | +11.1% (" in told(-40)[1]
    one, three = (told(-40, shops)[1].split("-10.0% (")[1].split(")")[0] for shops in (1, 3))
    assert one == three and "All lists are the same by both at 2 of the shops" in told(-40, 3, True)[1]  # a customer of three shops is one customer
