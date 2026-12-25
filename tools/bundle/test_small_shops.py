"""small_shops.py: what teaches a small shop and what it is asked with knows nothing of the judged days, and the shops that choose a way are not those that check it.

Each check that something did not happen is run on a broken variant too, in which it does, and has to fail there."""

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import own_auto as oa
import small_shops as s
from test_build import lessons_with
from test_own_auto import Here, T, orders, the_builder_s_seed  # noqa: F401

import json
import math

import numpy as np
import pytest


def case_of(rows):
    """A shop of the rows, judged from T by an even number and from 28 days before by an odd one."""
    return lambda *_: ba.Case(rows, [T, T - ba.SPAN], True, build.BASELINE_ALS | {"factors": 8})


@pytest.fixture(autouse=True)
def small(monkeypatch):
    monkeypatch.setattr(oa, "case", case_of(orders()))
    monkeypatch.setattr(oa, "JUDGES", 30)
    monkeypatch.setattr(s, "ProcessPoolExecutor", Here)
    monkeypatch.setattr(s.sh, "RESAMPLES", 50)
    s.case_kept.cache_clear()


def drawn(rows, path, monkeypatch, k=0, name="uci", n=40):
    """What draw keeps of the small shop k of n customers."""
    monkeypatch.setattr(oa, "case", case_of(rows))
    s.drawn((name, n, k, path))
    return path / "drawn" / name / f"{n}-{k}.npz"


@pytest.fixture(scope="module")
def shop(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(build, "SEED", build.SEED)
        patch.setattr(oa, "JUDGES", 30)
        rows, path = orders(), tmp_path_factory.mktemp("small_shops")
        return rows, drawn(rows, path, patch), path


JUDGED = ("own_right", "new_right", "wanted")  # what the judged days may change


def test_what_is_bought_in_the_period_changes_only_what_is_right(shop, tmp_path, monkeypatch):
    """No lesson, no share, no weight, no score and no choice of list c knows the judged days: other purchases on them, by the same customers, leave all of it to the bit."""
    rows, path, _ = shop
    ids = sorted({i for _, i, t in rows if t < T})
    other = [r if r[2] < T else (r[0], ids[(ids.index(r[1]) + 7) % len(ids)] if r[1] in ids else r[1], r[2]) for r in rows]
    a, b = np.load(path), np.load(drawn(other, tmp_path, monkeypatch))
    assert a.files == b.files
    changed = {k for k in a.files if not np.array_equal(a[k], b[k])}
    assert changed == {f"{who}/{k}" for who in s.WHO for k in JUDGED} | {k for k in a.files if " list/" in k and k in changed}
    before = [(u, ids[(ids.index(i) + 7) % len(ids)], t) if t < T and t >= T - 2 * 86_400_000 else (u, i, t) for u, i, t in rows]
    c = np.load(drawn(before, tmp_path / "before", monkeypatch))
    assert not np.array_equal(a["items"], c["items"]) and not np.array_equal(a["asked/own_x"], c["asked/own_x"])  # the same change two days earlier is seen


def test_who_teaches_and_who_is_asked(shop):
    """The others who are asked are none of the shop's customers. The shop's own teach by orders before the build alone, and the split's count is a plain one."""
    rows, path, work = shop
    c, start, export, who = s.shop_of("uci", 40, 0, work)
    d, mine = np.load(path), {u for u, *_ in export}
    assert start == T and max(t for *_, t in export) < T and len(mine) <= 40
    others, own = set(d["asked/user"].tolist()), set(d["inside/user"].tolist())
    assert mine & set(oa.customers_of(c.rows, T))  # who could be drawn among the others
    assert others and own and not others & mine and own <= mine and set(d["taught/user"].tolist()) <= mine
    assert (d["taught/ts"] < T).all() and (d["asked/ts"] == T).all() and (d["inside/ts"] == T).all()
    lines = sorted(export, key=lambda r: r[2])
    first, second = s.split.cuts([t for *_, t in lines])
    assert int(d["known"]) == len({u for u, *_ in lines[second:]} & {u for u, *_ in lines[:first]}) and int(d["orders"]) == len({(u, t) for u, _, t in export})


def test_a_line_of_another_program_ends_the_run_unless_a_tie_explains_it(shop, tmp_path):
    """A file whose line is not the one that its lessons give is refused, but where two candidates of a lesson have one score at the tenth place and the next, of which the builder may have taken the other."""
    with np.load(shop[1]) as f:
        d = {k: f[k] for k in f.files}
    assert not s.tied(s.oa.Requests(shop[1], "taught"))
    d["slope"] = d["slope"] * 1.5
    np.savez(tmp_path / "moved.npz", **d)
    with pytest.raises(SystemExit, match="the line is"):
        s.lessons_of(tmp_path / "moved.npz")
    n = int(d["taught/n_new"][0])
    assert n > 10
    d["taught/new_score"][10] = d["taught/new_score"][9]
    np.savez(tmp_path / "tied.npz", **d)
    assert s.lessons_of(tmp_path / "tied.npz")[2] == d["slope"]


def test_the_product_draws_as_the_study_did():
    """build.own_weights gives the weights that WAYS' third way with a penalty of 10 gave a small shop, on the scale of the ranker (D248, D259)."""
    pull = s.WAYS["drawn to a general row, 10"].pull
    for again in (0, 1, 7, 49):
        lessons, scores = lessons_with(again)
        x, y = (np.concatenate([q[k] for q in lessons]) for k in (2, 3))
        w, b = s.drawn_to(x, y, build.OWN_GENERAL, pull)
        slope, bias = build.line(np.concatenate(scores), np.concatenate([q[1] for q in lessons]))
        assert np.allclose(build.own_weights(lessons, scores, build.OWN_GENERAL), np.append(w, b - bias) / slope, rtol=1e-4, atol=1e-4)
        assert not np.allclose(s.drawn_to(x, y, build.OWN_GENERAL, 100)[0], w, atol=1e-3) or not again


def test_the_shares_are_those_of_the_shop_s_own_items(shop):
    """Counted in a plain loop by the items' names, for the items asked for and for those that teach, whose shares leave out the file that teaches."""
    rows, path, work = shop
    _, _, export, _ = s.shop_of("uci", 40, 0, work)
    names, d = [None, *sorted({i for _, i, _ in export})], np.load(path)
    second = s.split_at(export)
    for key, some in (("items", export), ("taught_items", [r for r in export if r[2] < second])):
        for k, name in enumerate(names):
            times = {u: {t for v, i, t in some if v == u and i == name} for u in {v for v, i, _ in some if i == name}}
            assert d[key][k].tolist() == [len(times), sum(len(t) > 1 for t in times.values())]
    assert not np.array_equal(d["items"], d["taught_items"]) and not np.array_equal(d["items"], np.roll(d["items"], 1, 0))


def test_orders_again():
    rows = [("u", "a", 1), ("u", "b", 1), ("u", "a", 2), ("u", "a", 3), ("u", "b", 3), ("v", "a", 2), ("v", "c", 3), ("w", "a", 3)]
    assert s.orders_again(rows) == (3, 2, 3)  # u's second and third order, and v's second
    assert s.orders_again(rows, 2) == (1, 1, 1)  # of u the second alone; v's and w's first from then on has none before it


def test_a_row_is_drawn_to_the_general_one():
    rng = np.random.default_rng(4)
    x, general = rng.normal(size=(400, 3)) * [1, 5, 1e-9], np.array([1., -.2, .5])
    y = rng.random(400) < 1 / (1 + np.exp(1 - x[:, 0] * 3))
    free, near = (s.drawn_to(x, y, general, pull)[0] for pull in (1e-6, 1e9))
    assert np.allclose(near, general, atol=1e-4) and 2 < free[0] < 4
    assert abs(free[2]) < 1  # a number that does not vary says nothing, and today's row gives it any weight
    assert abs(build.fit_logistic(x, y)[0][2]) > 1e4
    for some in (y, np.zeros(400, bool)):
        w, b = s.drawn_to(x, some, general, 10)
        assert np.isclose((1 / (1 + np.exp(-(x @ w + b)))).sum(), some.sum() + .5)  # half a positive more, as D191's line
    assert s.drawn_to(x, np.zeros(400, bool), general, 10)[0].tolist() == general.tolist()


def test_the_ways(shop):
    """Below n the own items stand first, by today's row or by list b's order; elsewhere such a way is today's. A shop where nobody taught has no row today and shows no own item."""
    _, path, _ = shop
    taught, general = oa.newest_lessons(path), np.linspace(-.1, 1, oa.F + 2)
    n, r = s.again_of(taught), oa.Requests(path)
    numbers, all_own = oa.Numbers(r, r.file["items"]), np.minimum(r.d["n_own"], 10)
    y = taught[1]
    assert n == len({u for u, bought in zip(taught[0].r.of[y], y[y])}) > 0
    today = s.row_by(None, taught, general)
    for way, want in ((s.Way(1, n), None), (s.Way(1, n + 1), all_own), (s.Way(2, n + 1, "b"), all_own)):
        row = s.row_by(way, taught, general)
        got = s.shown_by(r, numbers, row, *taught[2:])
        assert got[:, 2].tolist() == (s.shown_by(r, numbers, today, *taught[2:])[:, 2] if want is None else want).tolist()
    own = np.lexsort((r.d["own"], -np.log1p(r.n) - numbers.share, r.of))  # list b's order in a plain sort
    first = r.of[own] == 0
    assert r.place(s.row_of(numbers, *row[:2]))[own][first].tolist() == list(range(first.sum()))
    nobody = taught[0], np.zeros(len(y), bool), *taught[2:]
    assert not s.shown_by(r, numbers, s.row_by(None, nobody, general), *taught[2:])[:, [0, 2]].any()
    assert s.row_by(s.Way(1, 10), nobody, general)[0].tolist() == general.tolist()


def test_a_shop_without_a_row_has_a_line(shop, tmp_path):
    """Where nobody who taught bought an own item again, a file holds no line. It is laid anew, as own.npy's would be, and own items stand on the ranker's scale by it; by the file's they stand elsewhere."""
    _, path, _ = shop
    with np.load(path) as f:
        d = {k: f[k] for k in f.files}
    *_, slope, bias = s.lessons_of(path)
    assert (slope, bias) == (d["slope"], d["bias"])
    nobody = d | {"taught/own_right": np.zeros(len(d["taught/own_right"]), bool), "own_npy": np.zeros(0), "slope": 1., "bias": 0.}
    np.savez(tmp_path / "nobody.npz", **nobody)
    taught, theirs, r = s.lessons_of(tmp_path / "nobody.npz"), oa.newest_lessons(tmp_path / "nobody.npz"), oa.Requests(path)
    assert np.allclose(taught[2:], (slope, bias), rtol=1e-3) and theirs[2:] == (1., 0.)
    row = s.row_by(s.Way(3, pull=10), taught, np.where(np.arange(oa.F + 2) == oa.TIMES, 1., 0.))
    right, wrong = (s.shown_by(r, oa.Numbers(r, r.file["items"]), row, *x[2:])[:, 2] for x in (taught, theirs))
    assert right.tolist() != wrong.tolist()
    np.savez(tmp_path / "other.npz", **d | {"bias": d["bias"] + 1})
    with pytest.raises(SystemExit, match="the line is"):
        s.lessons_of(tmp_path / "other.npz")


def fake(number, source="cosmetics", group="1 to 9", good=()):
    """A small shop whose requests find 100 right own items and 20 new ones by every list, and more by the ways of good."""
    return s.Counted(source, group, number, 1000, True, {who: {way: np.array([*good.get(way, (100, 20)), 500, 200]) if good else np.array([100, 20, 500, 200]) for way in (s.TODAY, *s.WAYS, "list a", "list b", "list c")} for who in s.WHO})


def test_the_choice_reads_no_shop_that_checks_it():
    a, b = "own items first below 50", "drawn to a general row, 10"
    even, odd = [fake(k, good={a: (130, 20)}) for k in range(0, 12, 2)], [fake(k, good={b: (190, 20)}) for k in range(1, 12, 2)]
    way, score, _ = s.choice(even + odd)
    assert way == a and score == s.choice(even)[1]
    assert s.choice([x._replace(number=x.number + 1) for x in even + odd])[0] == b  # and it would be the other way if the odd ones chose


def test_the_choice_and_the_check_judge_other_days():
    starts = {"uci": 16, "electronics": 6, "cosmetics": 2, "X5": 2}
    for source, n in starts.items():
        numbers = {k for name, _, k in s.SHOPS + s.MORE + s.X5 if s.source_of(name) == source}
        assert not {k % n for k in numbers if k % 2} & {k % n for k in numbers if not k % 2}


def test_a_turning_point_holds_for_every_larger_step():
    up, touching, down = (.1, .05, .2), (.1, 0., .2), (.1, -.01, .2)
    assert s.turning([(0, down), (500, up), (1000, touching), (2000, up)]) == 500
    assert s.turning([(500, up), (1000, down), (2000, up)]) == 2000 and s.turning([(500, up), (1000, down)]) is None


def test_a_larger_shop_has_all_the_orders_of_its_customers(monkeypatch):
    """Drawn until it has as many orders as asked for, and asked for its own customers alone, by what they bought before the build."""
    monkeypatch.setattr(oa, "case", case_of([r for r in orders() if r[0] != "long"]))
    c, start, export, who = s.cut_of("uci", 200, 0, None)
    mine, orders_ = {u for u, *_ in export}, len({(u, t) for u, _, t in export})
    assert 200 <= orders_ < 230 and len(mine) < 60 and sorted(export) == sorted(r for r in c.rows if r[0] in mine and start - ba.EXPORT <= r[2] < start)
    users, rows = who["inside"]
    assert users and set(users) <= mine and {u for u, *_ in rows} == mine and max(t for *_, t in rows) > start


def test_new_items_are_not_lost_for_nothing():
    a, b, c = "own items first below 10", "own items first below 50", "list b's order first below 10"
    way, _, new = s.choice([fake(k, good={a: (119, 10), b: (131, 10), c: (103, 19)}) for k in range(0, 8, 2)])
    assert way == b  # a finds 9 more for 10 new ones lost, b 21 and the most, and c 2 for 1 but loses 5% alone
    assert [s.pays(*new[x]["1 to 9"]) for x in (a, b, c)] == [False, True, True]


def test_the_check_names_what_fails():
    good, news = {("1 to 9", w): (.2, .1, .3) for w in s.WHO} | {("0", "asked"): (.2, .1, .3), ("0", "inside"): (.2, -.1, .3), ("50 or more", "asked"): (0., -.01, .01)}, {"1 to 9": (-.2, 2.1), "50 or more": (-.04, 0.)}
    full = {("uci", "all"): ((0., -.01, .01), -.04)}
    assert s.check((good, news), full) == []
    for small, theirs, want in (((good | {("1 to 9", "inside"): (.1, -.01, .2)}, news), full, "1 to 9, its own: not wholly above today's"), ((good | {("50 or more", "asked"): (-.1, -.2, -.01)}, news), full, "50 or more, others: wholly below today's"),
                                ((good, news | {"1 to 9": (-.2, 1.9)}), full, "1 to 9: -20.0% right new items, 1.9 more in all for each lost"), ((good, news), {("uci", "all"): ((-.1, -.2, -.01), 0.)}, "uci, all: wholly below today's"),
                                ((good, news), {("uci", "all"): ((0., -.01, .01), -.06)}, "uci, all: -6.0% right new items")):
        assert s.check(small, theirs) == [want]


def test_what_050_has_is_a_plain_count(shop):
    """The row of 13 numbers, list a and the best sellers that a customer has not bought, against lists made one by one."""
    rows, path, work = shop
    got = s.with_050((path, work))
    _, _, export, asked = s.shop_of("uci", 40, 0, work)
    recent, names = {}, [None, *sorted({i for _, i, _ in export})]
    for u, i, t in export:
        if t >= T - s.sh.W:
            recent.setdefault(i, set()).add(u)
    sellers = sorted(recent, key=lambda i: (-len(recent[i]), i))
    for w, (users, theirs) in asked.items():
        r, right = oa.Requests(path, w), {way: 0 for way in ("best sellers", "list a", "\"auto\"", "without `own`", "`own` 10")}
        scores = build.own_scores(r.file["own_npy"], r.x)
        for k, u in enumerate(users):
            before = [(i, t) for v, i, t in theirs if v == u and T - s.build.fresh.DAY * 365 <= t < T and i in names]  # within the retention
            mine = {i: [t for j, t in before if j == i] for i, _ in before}
            bought = {i for v, i, t in theirs if v == u and t >= T}
            fill = [i for i in sellers if i not in mine]
            a = sorted(mine, key=lambda i: (-len(set(mine[i])), -len(recent.get(i, ())), -max(mine[i]), i))[:10]
            new = [names[i] for i in r.d["new"][r.new_of == k]]
            often = sorted(mine, key=lambda i: (-len(set(mine[i])), -max(mine[i]), i))[:10]
            both = sorted([(-x, names[i]) for x, i in zip(scores[r.of == k], r.d["own"][r.of == k])] + [(-float(x), i) for x, i in zip(r.d["new_score"][r.new_of == k], new)])[:10]
            for way, items in (("best sellers", fill[:10]), ("list a", a + fill[: 10 - len(a)]), ("\"auto\"", [i for _, i in both]), ("without `own`", new[:10]), ("`own` 10", (often + new)[:10])):
                right[way] += len(bought & set(items))
        assert {way: int(x[:2].sum()) for way, x in got.who[w].items()} == right and sum(right.values()) > 0


def test_the_tables_from_end_to_end(tmp_path, monkeypatch):
    """Every step on made-up orders, the same for every shop: each table has its rows and no hole."""
    for seed in oa.SEEDS:
        for at in (0, 1):
            oa.read(("uci", at, seed, tmp_path))
    for name in oa.CASES:
        if name != "uci":
            (tmp_path / "read" / name).symlink_to(tmp_path / "read/uci")
    for source in ("uci", "X5-0"):
        for n, k in ((30, 0), (35, 0), (40, 0), (30, 1), (35, 1), (40, 1)):
            s.drawn((source, n, k, tmp_path))
    for k in range(4):
        s.cut(("electronics", 200, k, tmp_path))
    s.why(tmp_path, tmp_path / "why.md")
    with pytest.raises(SystemExit, match="after.md"):
        s.choose(tmp_path, tmp_path / "ways.md", 1)
    monkeypatch.setattr(s, "held", lambda _: None)
    s.choose(tmp_path, tmp_path / "ways.md", 1)
    way = json.loads((tmp_path / "chosen.json").read_text()) or "drawn to a general row, 10"
    (tmp_path / "chosen.json").write_text(json.dumps(way))
    s.checked(tmp_path, tmp_path / "check.md", 1)
    s.of_050(tmp_path, tmp_path / "from-050.md", 1)
    assert "nan" not in (tmp_path / "from-050.md").read_text() and (tmp_path / "from-050.md").read_text().count("\n| uci | ") >= 4
    texts = [(tmp_path / f"{name}.md").read_text() for name in ("why", "ways", "check")]
    assert "nan" not in texts[0] + texts[2]
    assert all(texts[1].count(f"\n| {way} | ") >= 3 for way in s.WAYS)
    assert f"**{way}**" in texts[2] and texts[2].count("\n| uci | ") >= 3
