"""own_auto.py: nothing that the weights learn from or are asked with knows what is asked about, and what it counts is what a plain loop counts.

Each check that something did not happen is run on a broken variant too, in which it does, and has to fail there."""

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_auto as o
import own_lists
import together

import csv
import hashlib
import io
import json
import re
import shutil
import zipfile

import numpy as np
import pytest

DAY, YEAR = fresh.DAY, together.YEAR
T = 400 * DAY


@pytest.fixture(autouse=True)
def the_builder_s_seed(monkeypatch):
    """read and small set the seed of the build, which other files' tests go by."""
    monkeypatch.setattr(build, "SEED", build.SEED)


def orders(seed=5, after=6):
    """Orders of 90 customers who buy some items again and again, to 28 days after T; "long" has 700 lines before it. after draws what is bought from T on."""
    rng, later, rows = np.random.default_rng(seed), np.random.default_rng(after), set()
    for c in range(90):
        mine = rng.choice(150, 8, replace=False)
        for draw, first, last, n in ((rng, 0, T, int(rng.integers(3, 14))), (later, T, T + ba.SPAN, 1)):
            for t in draw.integers(first, last, n):
                rows |= {(f"c{c:02d}", f"i{i:03d}", int(t)) for i in {*draw.choice(mine, 3), *(150 * draw.random(3) ** 2).astype(int)}}
    rows |= {("long", f"i{150 + n // 2:03d}", T - (701 - n) * DAY // 4) for n in range(700)} | {("long", "i150", T + DAY), ("long", "i499", T + DAY), ("old", "i001", T - 390 * DAY), ("old", "i002", T + DAY)}
    return sorted(rows, key=lambda r: (r[2], r[0], r[1]))


def replayed(rows, path, monkeypatch, reach=0, step="read"):
    """What read or teach keeps of the period from T, or with reach of one that begins so much later, and in earlier of the one before T."""
    monkeypatch.setattr(o, "case", lambda _, work: ba.Case(rows, [T - ba.SPAN if work.name == o.EARLIER else T + reach], True, build.BASELINE_ALS | {"factors": 8}))
    (o.read if step == "read" else o.teach)(("uci", 0, 1, path))
    return path / step / "uci/1-0.npz"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(build, "SEED", build.SEED)
        rows, path = orders(), tmp_path_factory.mktemp("own_auto")
        replayed(rows, path / o.EARLIER, patch)
        return rows, replayed(rows, path, patch), replayed(rows, path, patch, step="taught")


def parts(r, what, by):
    return np.split(r.d[what], np.cumsum(r.d[by])[:-1])


def check(rows, r, items, before, bought, at=None, whole=T):
    """Every number of an own item that hangs on purchases, against a loop over the lines before, those that may be known, and strictly before the request; and what is right against the lines bought. items are those of the bundle, of the events before whole."""
    names, of = [None, *sorted({i for _, i, t in rows if t < whole})], {}
    for u, i, t in before:
        of.setdefault((u, i), set()).add(t)
    for k, i in enumerate(names):
        mine = [t for (_, j), t in of.items() if j == i]
        assert items[k].tolist() == [len(mine), sum(len(t) > 1 for t in mine)], "who buys again"
    n = {name: k for k, name in enumerate(again.FEATURES)}
    for u, ts, own, x, right, hist, times in zip(r.d["user"], r.d["ts"], *(parts(r, k, by) for k, by in (("own", "n_own"), ("own_x", "n_own"), ("own_right", "n_own"), ("hist", "n_hist"), ("times", "n_hist")))):
        wanted = {i for v, i, _ in bought if v == u}
        assert ts == (at or min(t for v, _, t in bought if v == u)), "the time of the request"
        mine = [(i, t) for t, _, i in sorted((t, fresh.event_id(u, i, t), i) for v, i, t in before if v == u and ts - YEAR <= t < ts)][-500:]  # recommend.MaxRecent
        assert [(names[i], t) for i, t in zip(hist, times)] == mine, "the history"
        assert [names[i] for i in own] == sorted({i for i, _ in mine}), "the own items"
        assert right.tolist() == [names[i] in wanted for i in own], "what is right"
        for i, row in zip(own, x):
            sold = [t for _, j, t in rows if j == names[i] and t < ts]
            assert np.isclose(row[o.F], np.log1p(sum(j == names[i] for j, _ in mine))), "the times bought"
            assert np.isclose(row[n["window_count"]], np.log1p(sum(t >= ts - 14 * DAY for t in sold))), "the sales of the window"


def cut_of(rows):
    known = [r for r in rows if r[2] < T]
    k = ba.split.cuts([t for *_, t in known])[1]
    return known, known[:k], known[k:]


def test_no_number_knows_what_is_asked_about(world):
    rows, read, taught = world
    known, older, labels = cut_of(rows)
    asked, lessons = o.Requests(read), o.Requests(read, "taught")
    assert len(lessons.d["user"]) > 20 and lessons.y.sum() > 20 and asked.y.sum() > 50
    check(rows, asked, asked.file["items"], known, [r for r in rows if r[2] >= T], T)
    check(rows, lessons, lessons.file["taught_items"], older, labels)
    check(rows, o.Requests(taught, "every customer"), lessons.file["taught_items"], older, labels)
    check(rows, o.Requests(taught, "by vectors that saw the labels"), lessons.file["taught_items"], older, labels)
    check(rows, o.Requests(taught, "at the start of the newest file"), lessons.file["taught_items"], older, labels, labels[0][2])
    assert "old" in asked.d["user"] and "old" not in lessons.d["user"]


@pytest.mark.parametrize("broken, what", [("items", "who buys again"), ("history", "the history"), ("state", "the sales of the window"), ("times", "the times bought")])
def test_the_check_finds_a_number_that_knows_it(world, tmp_path, monkeypatch, broken, what):
    """The labels counted in the share, a history that reaches into them, sales of the day after the request, and the times bought with the purchase that is asked about."""
    rows = world[0]
    known, older, labels = cut_of(rows)
    if broken == "items":
        real = again.bought_again
        monkeypatch.setattr(again, "bought_again", lambda _, ix: real(known, ix))
    if broken == "history":
        real_ = together.timed
        monkeypatch.setattr(together, "timed", lambda _, ix: lambda u, ts: real_(known, ix)(u, ts + 1))
    if broken == "state":
        streamed = build.streamed
        monkeypatch.setattr(build, "streamed", lambda state, ts, *a: streamed(state, ts + DAY, *a))
    if broken == "times":
        own_input = build.own_input

        def one_more(*a):
            ids, x = own_input(*a)
            x[:, -1] = np.log1p(np.expm1(x[:, -1]) + 1)
            return ids, x
        monkeypatch.setattr(build, "own_input", one_more)
    r = o.Requests(replayed(rows, tmp_path, monkeypatch), "taught")
    with pytest.raises(AssertionError, match=what):
        check(rows, r, r.file["taught_items"], older, labels)


def test_what_is_bought_in_the_period_changes_only_what_is_right(world, tmp_path, monkeypatch):
    """Other purchases from T on change no byte of what teaches, and none of what a request reads. A bundle built five days into the period does."""
    def of(path, skip=()):
        with np.load(path) as f:
            return {k: f[k].tobytes() for k in f.files if k.split("/")[-1] not in skip}
    theirs = ("user", "ts", "orders", "wanted", "new_right", "own_right")
    rows = [r for r in world[0] if r[2] < T] + [r for r in orders(after=7) if r[2] >= T]
    assert rows != world[0]
    assert of(world[1], theirs) == of(replayed(rows, tmp_path / "a", monkeypatch), theirs)
    late = of(replayed(rows, tmp_path / "b", monkeypatch, 5 * DAY), theirs)
    assert late["taught/own_x"] != of(world[1])["taught/own_x"]


def test_two_lines_of_one_order_are_one_purchase(world, tmp_path, monkeypatch):
    rows = sorted([*world[0], *world[0][::3]], key=lambda r: (r[2], r[0], r[1]))
    a, b = (o.Requests(p) for p in (world[1], replayed(rows, tmp_path, monkeypatch)))
    assert (a.n == b.n).all() and (a.purchases == b.purchases).all() and (a.file["items"] == b.file["items"]).all()


def test_the_lists_are_those_of_a_plain_loop(world):
    """auto's own items and new ones in one list by their scores, and lists of so many own places."""
    r = o.Requests(world[1])
    own, rng = r.auto(), np.random.default_rng(3)
    places, place = r.places(own), r.place(own)
    some = rng.integers(0, 11, r.size)
    got, fixed = r.right(place, places), r.right(place, some)
    assert 0 < places.min() + 10 and places.max() > 4 and got.sum() > 50
    for k, (mine, x, ok, ids, s, y) in enumerate(zip(*(np.split(v, np.cumsum(n)[:-1]) for v, n in ((r.d["own"], r.d["n_own"]), (own, r.d["n_own"]), (r.y, r.d["n_own"]), (r.d["new"], r.d["n_new"]), (r.d["new_score"], r.d["n_new"]), (r.new_y, r.d["n_new"]))))):
        one = sorted([(-a, i, True, b) for a, i, b in zip(x, mine, ok)] + [(-float(a), i, False, b) for a, i, b in zip(s, ids, y)])[:10]
        assert places[k] == sum(m for *_, m, _ in one)
        assert got[k].tolist() == [sum(b for *_, m, b in one if m), sum(b for *_, m, b in one if not m)]
        first = sorted((-a, i, b) for a, i, b in zip(x, mine, ok))[: some[k]]
        rest = sorted((-float(a), i, b) for a, i, b in zip(s, ids, y))[: 10 - len(first)]
        assert fixed[k].tolist() == [sum(b for *_, b in first), sum(b for *_, b in rest)]


def test_the_orders_are_those_of_own_lists(world):
    """Where all lines fit into what the gateway reads, the latest 500 of a year; "long" has more."""
    r = o.Requests(world[1])
    rows = [(u, i, t) for u, i, t in world[0] if t >= T - YEAR or u == "old"]
    for how in ("most", "a", "b", "c"):
        listed = o.Listed(rows, T, (56, .3))
        place, lists = listed.place(r, how), listed.own.lists(listed.how[how], r.d["user"].tolist())
        for u, mine, at, theirs in zip(r.d["user"], np.split(r.d["own"], r.start[1:]), np.split(place, r.start[1:]), lists):
            shown = [listed.own.items[i - 1] for i in mine[np.argsort(at)][:10]]
            assert u == "long" or shown == theirs[: len(shown)], (how, u)


def test_the_sellers_fill_what_own_items_leave(world):
    rows, r = world[0], o.Requests(world[1])
    listed = o.Listed(rows, T, (56, .3))
    names, sold = listed.own.items.tolist(), {}
    for u, i, t in rows:
        if T - 14 * DAY <= t < T:
            sold.setdefault(i, set()).add(u)
    got = listed.filled(r, shown := np.arange(r.size) % 11, [set(range(1, len(names) + 1, 2))] * r.size)
    for k, mine in enumerate(np.split(r.d["own"], r.start[1:])):
        had = {names[i - 1] for i in mine}
        first = sorted((i for i in sold if i not in had), key=lambda i: (-len(sold[i]), i))[: 10 - shown[k]]
        assert got[k] == sum(names.index(i) % 2 == 0 for i in first)


def test_x5_is_read_once_for_all_remainders(tmp_path):
    again.made_up(tmp_path)
    got = o.x5_lines(tmp_path / again.X5_FILE, (0, 3))
    assert got.keys() == {0, 3} and all(got[rest] for rest in got)
    assert all(list(got[rest]) == list(again.cards(tmp_path / again.X5_FILE, rest)) for rest in got)


def test_x5_s_other_customers_leave_nothing(tmp_path, capsys):
    """Of the remainders from 5 on, which wait for a registered run, lines keeps no line, prints no count and refuses to be asked."""
    again.made_up(tmp_path)
    with zipfile.ZipFile(tmp_path / again.X5_FILE) as z:
        users = {row["client_id"] for row in csv.DictReader(io.StringIO(z.read("data/purchases.csv").decode()))}
    capsys.readouterr()
    o.lines(tmp_path / "work", o.X5, tmp_path / again.X5_FILE, None)
    kept = {u for path in (tmp_path / "work").rglob("*") if path.is_file() for u, *_ in again.kept_lines(path)}
    assert kept and {int(hashlib.sha256(u.encode()).hexdigest(), 16) % 20 for u in kept} == {0, 1, 2, 3, 4} and len(kept) < len(users) / 3
    assert [line.split()[0] for line in capsys.readouterr().out.splitlines()] == list(o.X5)
    for rest in (5, 19):
        with pytest.raises(SystemExit, match="are for a registered confirmation"):
            o.x5_lines(tmp_path / again.X5_FILE, (0, rest))


def test_the_choice_of_list_c_reads_no_judged_day(world):
    rows = [r for r in world[0] if r[2] < T] + [r for r in orders(after=7) if r[2] >= T]
    assert own_lists.chosen(rows, T) == own_lists.chosen(world[0], T)


def plain_numbers(before, u, i, ts, half):
    """The share and the fading count by their definitions, from the lines before alone, one customer and one item at a time."""
    when = {}
    for v, j, t in set(before):
        when.setdefault(j, {}).setdefault(v, set()).add(t)
    pairs = [t for theirs in when.values() for t in theirs.values()]
    whole = sum(len(t) > 1 for t in pairs) / len(pairs)
    share = (sum(len(t) > 1 for t in when[i].values()) + 10 * whole) / (len(when[i]) + 10)
    return np.log(share), np.log(sum(.5 ** ((ts - t) / 86_400_000 / half) for t in when[i][u] if ts - YEAR <= t < ts))


def numbers_of(r, items, rows, before, half=7):
    """Holds share and faded against plain_numbers for every tenth own item."""
    names, n = [None, *sorted({i for _, i, t in rows if t < T})], o.Numbers(r, items)
    for k in range(0, len(r.of), 10):
        q = r.of[k]
        if r.d["user"][q] != "long":  # whose oldest lines are not read
            assert np.allclose((n.share[k], n.faded(half)[k]), plain_numbers(before, r.d["user"][q], names[r.d["own"][k]], r.d["ts"][q], half)), (r.d["user"][q], names[r.d["own"][k]])


def test_the_share_and_the_fading_count_are_a_plain_loop_s_and_see_nothing_of_what_is_asked_about(world):
    """Days are 86,400,000 ms, two lines of one order are one purchase, and for what teaches only the files before the labels count."""
    rows, asked, lessons = world[0], o.Requests(world[1]), o.Requests(world[1], "taught")
    known, older, _ = cut_of(rows)
    numbers_of(asked, asked.file["items"], rows, known + known[::5])
    numbers_of(lessons, lessons.file["taught_items"], rows, older)
    with pytest.raises(AssertionError):  # the broken variant: shares that count the labels
        numbers_of(lessons, lessons.file["items"], rows, older)
    late = o.Requests(world[1], "taught")
    late.purchases = late.purchases * 86_400_000 / 86_400  # and a time in seconds
    with pytest.raises(AssertionError):
        numbers_of(late, late.file["taught_items"], rows, older)


def test_a_way_learns_from_lessons_that_end_before_the_period(world, tmp_path, monkeypatch):
    """Other purchases from T on change no setting, weight or list of a way, only what is right; and today's way is own.npy's."""
    rows, got = [r for r in world[0] if r[2] < T] + [r for r in orders(after=7) if r[2] >= T], []
    for k, some in enumerate((world[0], rows)):
        replayed(some, tmp_path / f"{k}" / o.EARLIER, monkeypatch)
        o.counted(replayed(some, tmp_path / f"{k}", monkeypatch))
        got.append(dict(np.load(tmp_path / f"{k}" / "ways/read/uci/1-0.npz")))
    a, b = got
    assert {k.split("/")[0] for k in a if "/" in k} == {*o.WAYS, o.TODAY_BEFORE}
    both = [u in set(b["user"]) for u in a["user"]], [u in set(a["user"]) for u in b["user"]]
    for name in o.WAYS:
        assert (a[f"{name}/setting"] == b[f"{name}/setting"]).all()
        assert (a[f"{name}/right"][both[0], 2] == b[f"{name}/right"][both[1], 2]).all()  # the own items shown
    assert (a[f"{o.TODAY}/right"][both[0], 0] != b[f"{o.TODAY}/right"][both[1], 0]).any()
    before = o.Requests(tmp_path / "0" / o.EARLIER / "read/uci/1-0.npz")
    assert (o.Requests(world[1], "taught").d["ts"] < T).all() and max(t for *_, t in cut_of(rows)[2]) < T
    check([r for r in rows if r[2] < T], before, before.file["items"], [r for r in rows if r[2] < T - ba.SPAN], [r for r in rows if T - ba.SPAN <= r[2] < T], T - ba.SPAN, T - ba.SPAN)


def test_the_lessons_choose_the_half_life(world):
    """Labels that hang on purchases which count half after 14 days choose 14 days."""
    r = o.Requests(world[1])
    n, rng = o.Numbers(r, r.file["items"]), np.random.default_rng(1)
    y = rng.random(len(r.of)) < 1 / (1 + np.exp(-(1.5 * n.faded(14) + 1)))
    assert o.fitted(o.Way(("faded",), o.HALVES), n, y)[0] == (14, 0)


def test_a_small_shop_is_judged_by_others(world, tmp_path, monkeypatch):
    monkeypatch.setattr(o, "case", lambda *_: ba.Case(world[0], [T], True, build.BASELINE_ALS | {"factors": 8}))
    o.small(("uci", 40, 0, tmp_path))
    r = o.Requests(tmp_path / "small/uci/40-0.npz")
    taught = set(o.Requests(tmp_path / "small/uci/40-0.npz", "taught").d["user"])
    assert r.size > 30 and taught and not taught & set(r.d["user"])
    assert len(np.load(tmp_path / "list-small/uci/40-0.npz")["right"]) == r.size
    before = o.Requests(tmp_path / "small-earlier/uci/40-0.npz")
    assert before.size and set(before.d["ts"]) == {T - ba.SPAN} and not set(before.d["user"]) & set(r.d["user"])
    o.counted(tmp_path / "small/uci/40-0.npz")
    assert r.file["items"][:, 0].max() <= 40


def test_the_rule():
    """A way is out by one group wholly below today's or by its new items, and of ways that are alike the one with the least code is taken."""
    ways = list(o.WAYS)

    def ruled(gain, low=(), news=()):
        changes = {(shop, group): {w: [(gain.get(w, 0.), -.01, -.001 if (shop, group, w) in low else .01), (0, 0, 0)] for w in ways} for shop in o.SETS for group in o.GROUPS}
        return o.rule(changes, {("X5", "the last 28 days"): changes["X5", "all"]}, changes["uci", "all"], {(shop, w): -.06 if (shop, w) in news else -.04 for shop in o.SETS for w in ways})[2]
    share, both, c = "the repurchase share", "both, the build's half-life", "list c, only the line learned"
    assert ruled({share: .02, both: .0229}) == share
    assert ruled({share: .02, both: .0231}) == both
    assert ruled({share: .02, both: .0231, c: .05}, low={("uci", "one order", c)}) == both
    assert ruled({share: .02, both: .0231}, news={("X5", both)}) == share
    assert ruled({}) == o.TODAY


def test_the_curve_moves_places_alone(world):
    """Without a shift it is "auto", with the largest the own items stand first, and it asks for as many places as it shows."""
    r = o.Requests(world[1])
    n, got = o.curve_of((world[1], "both, the build's half-life"))
    today = r.right(r.place(r.auto()), r.places(r.auto())).sum(0)
    assert n == r.size and got[o.TODAY, 0][:2] == today.tolist() and got[o.TODAY, 0][2] == r.places(r.auto()).sum()
    for way in (o.TODAY, "both, the build's half-life"):
        shown = [got[way, shift][2] for shift in o.SHIFTS]
        assert shown == sorted(shown) and shown[0] == 0 and got[way, o.math.inf] == got[way, 10, "places"]


def test_another_figure_than_the_gateway_s_ends_the_run():
    def found(more=0.):
        out = {}
        for shop, cases in o.SETS.items():
            some = [(name, at, list(map(float, o.KNOWN[name])) if name in o.KNOWN and (at or name in o.SHOPS) else [9., 9.]) for name in cases for at in (0, 1)]
            ways = {way: np.array([[x[k] + more * (name == "uci"), 0, 0] for name, _, x in some]) for k, way in enumerate((o.TODAY, o.C))}
            out[shop] = o.Found(np.array([f"{name} u" for name, *_ in some]), np.ones(len(some)), np.array([at for _, at, _ in some]), ways)
        return out
    o.held(found())
    with pytest.raises(SystemExit, match="uci"):
        o.held(found(.0002))


class Here:
    """An executor in this process, where what a test has changed holds."""

    def __init__(self, *_, **__):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    map = staticmethod(lambda run, *some: list(map(run, *some)))


def test_the_tables_from_end_to_end(world, tmp_path, monkeypatch):
    """ways and curve on made-up orders, the same for every shop: each way has its rows, and the way chosen is one that is not out."""
    rows = world[0]
    monkeypatch.setattr(o, "case", lambda _, work: ba.Case(rows, [T - 2 * ba.SPAN] if work.name == o.EARLIER else [T - ba.SPAN, T], True, build.BASELINE_ALS | {"factors": 8}))
    monkeypatch.setattr(o, "ProcessPoolExecutor", Here)
    monkeypatch.setattr(o, "SIZES", (40,))
    monkeypatch.setattr(o, "OF", 2)
    monkeypatch.setattr(o.sh, "RESAMPLES", 50)
    for seed in o.SEEDS:
        for name, at, work in (("uci", 0, tmp_path), ("uci", 1, tmp_path), ("uci", 0, tmp_path / o.EARLIER)):
            o.read((name, at, seed, work))
    for name in o.CASES:
        for work in (tmp_path, tmp_path / o.EARLIER):
            if name != "uci":
                shutil.copytree(work / "read/uci", work / "read" / name)
    for job in o.smalls(tmp_path):
        o.small(job)
    with pytest.raises(SystemExit, match="own-lists.md"):
        o.ways_table(tmp_path, tmp_path / "ways.md")
    r = [o.Requests(tmp_path / f"read/uci/{seed}-1.npz") for seed in o.SEEDS]
    today = np.mean([x.right(x.place(x.auto()), x.places(x.auto())).sum() / x.size for x in r])
    monkeypatch.setattr(o, "held", lambda found: None)
    o.ways_table(tmp_path, tmp_path / "ways.md")
    o.curve(tmp_path, tmp_path / "curve.md")
    for name, _ in o.GAP:
        for seed in o.SEEDS:
            o.teach((name, 1, seed, tmp_path))
    o.after(tmp_path, tmp_path / "after.md")
    assert "nan" not in (tmp_path / "after.md").read_text() + (tmp_path / "ways.md").read_text()
    text, pick = (tmp_path / "ways.md").read_text(), json.loads((tmp_path / "chosen.json").read_text())
    assert all(text.count(f"\n| {way} | ") >= 3 for way in o.WAYS)
    assert re.search(rf"\n\| {re.escape(pick)} \| [-+.0-9%]+ \| {o.WAYS[pick].code} \|  \|\n", text)
    assert f"| +0 | {today:.4f} |" in (tmp_path / "curve.md").read_text()
