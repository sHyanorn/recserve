"""Why `own` "auto" gives too few places to a small shop's own items, and which
change mends it (docs/DECISIONS.md, D246 to D250).

usage: small_shops.py draw WORK [--jobs N] [--from D214|more|X5|cuts|nine|larger]
       small_shops.py why|choose|check|from-050 WORK OUT [--jobs N]

WORK is that of own_auto.py, whose lines has run. draw makes the small shops:
those of D214, of 200 to 1,600 customers of `uci`, `electronics` and `cosmetics`,
192 more of the last two, and 136 drawn in the same way from X5's remainders 0
to 4. Each has
all of its customers' orders, gets the bundle that build.py makes of them, and
is asked for up to 1,000 other customers of the shop that it was drawn from, who
buy in the 28 days from the build and had bought before. Beside it stand the
lists of own_lists.py on the small shop's own orders. why says how the own
items' weights come out by how many customers teach them. choose compares WAYS
by the rule that D247 gives, on the shops of even number alone, and check holds
the way that it takes against today's on the shops of odd number and on the full
ones, of which own_auto.py's read has kept every bundle. from-050 counts what
0.5.0 has in the same small shops, and is in no part of D247.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import functools
import hashlib
import inspect
import json
import math
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_auto as oa
import own_lists
import short_histories as sh
import split
import together

import numpy as np
import scipy.optimize
from scipy.special import expit

SHOPS = [(name, n, k) for name in oa.SHOPS for k in range(oa.OF) for n in oa.SIZES]  # D214's
MORE = [(name, n, k) for name in ("electronics", "cosmetics") for k in range(oa.OF, 3 * oa.OF) for n in oa.SIZES]  # drawn on in the same way, where few teach
X5 = [(f"X5-{k // 2 % len(oa.X5)}", n, k) for k in range(34) for n in oa.SIZES]  # k even for the 28 days before the last 28, odd for the last
CUTS = [(name, orders, k) for name in ("electronics", "cosmetics") for orders, of in ((5000, 12), (10_000, 8), (20_000, 6), (40_000, 4)) for k in range(of)]  # larger shops, for from-050 alone
NINE = [("cosmetics", 800, k) for k in range(3 * oa.OF, 13 * oa.OF)]  # of these many that the split takes have 1 to 9 who teach by an own item bought again; for candidate.py's draws alone
LARGER = [(name, n, k) for name, n in (("electronics", 20_000), ("cosmetics", 6400)) for k in range(60)]  # in nearly all of these 50 or more do, which the first two periods of `electronics` have too few customers for; for candidate.py and general_row.py's fifty
LISTS = ("most", "a", "b", "c")


def shop_of(name, n, k, work, case=None):
    """The small shop k of n customers drawn from a shop: the case, the period's start, the orders of its customers before it, and who is asked with their orders: up to JUDGES others, and its own customers. None if n is over half of the shop's customers. For D214's shops this is own_auto.small's draw."""
    c, rng = (case or oa.case)(name, work), np.random.default_rng((n, k, 14) if name in oa.SHOPS else (n, k, 14, 5))
    T = c.starts[k % len(c.starts)]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + ba.SPAN]
    users = sorted({u for u, _, t in rows if t < T})
    if n > len(users) / 2:
        return None
    mine = set(rng.choice(users, n, replace=False).tolist())
    export = [r for r in rows if r[0] in mine and r[2] < T]
    judges = rng.permutation([u for u in oa.customers_of(rows, T) if u not in mine])[: oa.JUDGES].tolist()
    known = set(judges)
    ours = [r for r in rows if r[0] in mine]
    who = {"asked": (judges, [r for r in rows if r[0] in known]), "inside": (oa.customers_of(ours, T), ours)}
    return c, T, export, {name_: x for name_, x in who.items() if x[0]}  # in a very small shop nobody may come back


def known_customers(export):
    """How many customers split.py finds of whom it needs GOLDEN_CASES: those of the newest tenth who had bought in the oldest 80% within the retention."""
    times = sorted(t for *_, t in export)
    first, second = split.cuts(times)
    last = times[second - 1]
    old = {u for u, _, t in export if last - split.RETENTION_DAYS * fresh.DAY < t <= times[first - 1]}
    return len({u for u, _, t in export if t >= times[second]} & old)


def cut_of(name, orders, k, work, case=None):
    """The larger shop k: customers drawn from a shop until they have so many orders, with all of theirs, at the period k of those before which the shop has five thirds of that or more. It is asked for its own customers alone. Else as shop_of gives it."""
    c, rng = (case or oa.case)(name, work), np.random.default_rng((orders, k, 14))
    before = {T: [r for r in c.rows if T - ba.EXPORT <= r[2] < T] for T in c.starts}
    may = [T for T, rows in before.items() if len({(u, t) for u, _, t in rows}) >= orders * 5 / 3]
    T = may[k % len(may)]
    moments = defaultdict(set)
    for u, _, t in before[T]:
        moments[u].add(t)
    users = rng.permutation(sorted(moments)).tolist()
    mine = set(users[: int(np.searchsorted(np.cumsum([len(moments[u]) for u in users]), orders)) + 1])
    ours = [r for r in c.rows if r[0] in mine and T - ba.EXPORT <= r[2] < T + ba.SPAN]
    return c, T, [r for r in ours if r[2] < T], {"inside": (oa.customers_of(ours, T), ours)}


def split_at(export):
    """When the newest file of the three that split.py makes begins."""
    times = sorted(t for *_, t in export)
    return times[split.cuts(times)[1]]


def orders_again(rows, start=None):
    """Of the orders in rows that are not their customer's first how many there are, how many hold an item that the customer had bought before, and how many such items; given start, of each customer's first order from start on alone."""
    baskets = defaultdict(lambda: defaultdict(set))
    for u, i, t in rows:
        baskets[u][t].add(i)
    n = with_own = items = 0
    for days in baskets.values():
        had, first = set(), min((t for t in days if start is not None and t >= start), default=None)
        for t in sorted(days):
            if had and (start is None or t == first):
                again = len(days[t] & had)
                n, with_own, items = n + 1, with_own + (again > 0), items + again
            had |= days[t]
    return n, with_own, items


def drawn(a, step="drawn"):
    name, n, k, work = a
    out, began = work / step / name / f"{n}-{k}.npz", time.time()
    if out.exists() or (shop := (shop_of if step == "drawn" else cut_of)(name, n, k, work)) is None:
        return
    model, teach, orders = keep(out, k + 1, *shop)
    print(name, n, k, f"{model}, {teach} requests teach, {orders} orders, {time.time() - began:.0f} s", flush=True)


def keep(out, seed, c, T, export, who):
    """Writes what build.py makes of a small shop's export, what it is asked, and the lists of own_lists.py on its own orders. The kind of its ranker, the requests that teach it and its orders."""
    build.SEED = seed
    ix = {i: j for j, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state = fresh.State(export, ix, c.retention)
    model, ranker, arrays = oa.bundle_of(export, ix, c, state)
    for name_, (users, rows) in who.items():
        arrays |= oa.asked_of(rows, users, T, ix, c, state, model, ranker).arrays(name_)
    known = known_customers(export)
    facts = {"orders": len({(u, t) for u, _, t in export}), "customers": len({u for u, *_ in export}), "known": known, "again_all": np.array(orders_again(export)), "again_first": np.array(orders_again(export, split_at(export))),
             "days": (T - min(t for *_, t in export)) / fresh.DAY, "newest_days": (T - split_at(export)) / fresh.DAY}
    path = out.with_suffix(".half.npz")
    together.save(path, **arrays, **facts)
    listed, lists = oa.Listed(export, T, own_lists.chosen(export, T)[1]), {}
    for name_, (users, rows) in who.items():
        r, wanted = oa.Requests(path, name_), [set() for _ in users]
        had, at = {(u, i) for u, i, t in rows if t < T}, {u: j for j, u in enumerate(users)}
        for u, i, t in rows:
            if t >= T and u in at and (u, i) not in had:
                wanted[at[u]].add(ix.get(i, 0))
        places = np.minimum(r.d["n_own"], sh.K)
        filled = listed.filled(r, places, wanted)
        lists |= {f"{name_} list/{how}": np.column_stack([r.right(listed.place(r, how), places)[:, 0], filled]).astype(np.int16) for how in LISTS}
    with np.load(path) as f:
        together.save(out, **{key: f[key] for key in f.files}, **lists, half_life_and_power=np.array(listed.how["c"], float))
    path.unlink()
    return arrays["model"], arrays["teach"], facts["orders"]


# Why


GROUPS = ((0, 0), (1, 9), (10, 49), (50, 10**9))  # customers who teach and bought an own item again in the newest file
WHO = {"asked": "others", "inside": "its own"}  # who is asked
AUTO = oa.WAYS["the repurchase share"].names  # the numbers that the product's row of weights reads


def group_of(again):
    lo, hi = next(g for g in GROUPS if g[0] <= again <= g[1])
    return str(lo) if lo == hi else f"{lo} or more" if hi > 10**8 else f"{lo} to {hi}"


def row_of(numbers, w, b):
    return numbers.of(AUTO, math.inf, 0) @ w + b


def why_of(path):
    """Of a small shop what teaches its row of weights, and for the customers of WHO sums over their requests of what the row and the line through the ranker's scores claim, in items bought, and of what is bought; the means of the own logits' standard deviation over the lessons and over the requests."""
    with np.load(path) as d:
        facts = {k: d[k] for k in ("orders", "known", "newest_days", "again_all", "again_first")}
        lists = {k: d[k] for k in d.files if " list/" in k}
    lessons, y, slope, bias = oa.newest_lessons(path)
    t, w = lessons.r, None
    again = len(np.unique(t.of[y]))
    out = {"source": path.parent.name if not path.parent.name.startswith("X5") else "X5", "group": group_of(again), "facts": facts | {"teach": t.size, "again": again, "own bought": int(y.sum()), "new bought": int((t.new_y & first_new(t)).sum())}}
    if y.any():
        w, b = build.fit_logistic(lessons.of(AUTO, math.inf, 0), y)
        out["facts"] |= {"spread": row_of(lessons, w, b).std(), "against": w[[oa.TIMES, oa.TIMES + 1]] < 0}
    for who in WHO:
        if f"{who} list/a" not in lists:
            continue
        r = oa.Requests(path, who)
        numbers, to_show = oa.Numbers(r, r.file["items"]), np.minimum(r.d["n_own"], sh.K)
        claimed_new = expit(slope * r.d["new_score"].astype(np.float64) + bias)
        some = {"requests": r.size, "own to show": to_show.sum(), "own bought": r.y.sum(), "new bought": (r.new_y & first_new(r)).sum(), "new claimed": claimed_new[first_new(r)].sum(), "own claimed": 0., "own shown": 0, "spread": np.nan}
        for how in ("a", "c"):
            some[f"list {how}"] = lists[f"{who} list/{how}"].sum(0)
        none = np.zeros(len(r.of), int)
        some["auto"], some["own first"] = r.right(none, np.zeros(r.size, int)).sum(0), np.zeros(2)
        if w is not None:
            logits = row_of(numbers, w, b)
            place, places = r.place(logits), r.places((logits - bias) / slope)
            some |= {"own claimed": expit(logits).sum(), "own shown": places.sum(), "spread": logits.std(), "auto": r.right(place, places).sum(0), "own first": r.right(place, to_show).sum(0)}
        out[who] = some
    return out


def kept(work):
    """The files of draw in which a customer teaches. Of the others the split finds nobody, and refuses them."""
    paths = sorted(p for p in (work / "drawn").glob("*/*.npz") if ".half" not in p.name)
    out = [p for p in paths if "taught/ts" in np.load(p).files]
    print(f"{len(paths)} small shops, {len(paths) - len(out)} of them without a customer who teaches", file=sys.stderr)
    return out


def why(work, out):
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        found = list(ex.map(why_of, kept(work)))
    cells = defaultdict(list)
    for x in found:
        cells[x["source"], x["group"]].append(x)
    order = [(source, group_of(lo)) for source in (*oa.SHOPS, "X5") for lo, _ in GROUPS if (source, group_of(lo)) in cells]
    first, second, third = [], [], []
    for cell in order:
        some = cells[cell]
        facts, name = [x["facts"] for x in some], "| {} | {} | {} | ".format(*cell, len(some))

        def total(k, at=None):
            return sum(f[k] if at is None else f[k][at] for f in facts)
        spread = [f["spread"] for f in facts if "spread" in f]
        first.append(name + f"{np.median([f['orders'] for f in facts]):,.0f} | {np.mean([f['newest_days'] for f in facts]):.0f} | {total('teach') / len(some):.1f} | {total('own bought') / len(some):.1f} | {total('new bought') / len(some):.1f} | "
                     + (f"{np.median(spread):.2f} | {sum(f['against'][0] for f in facts)} | {sum(f['against'][1] for f in facts)} | " if spread else " | | | ") + " | ".join(f"{total(k, 1) / max(total(k, 0), 1):.0%}" for k in ("again_first", "again_all")) + " |")
        for who, title in WHO.items():
            asked = [x[who] for x in some if who in x]
            n = sum(x["requests"] for x in asked)

            def mean(k):
                return sum(x[k] for x in asked) / n
            spread = [x["spread"] for x in asked if x["spread"] == x["spread"]]
            second.append(name + f"{title} | {n:,} | " + (f"{mean('own claimed'):.3f}" if spread else "no row") + f" | {mean('own bought'):.3f} | {mean('new claimed') if spread else math.nan:.3f} | {mean('new bought'):.3f} | ".replace("nan", "") + (f"{np.median(spread):.2f}" if spread else "") + f" | {mean('own shown'):.2f} of {mean('own to show'):.2f} |")
            third.append(name + f"{title} | " + " | ".join("{:.4f} + {:.4f}".format(*mean(k)) if spread or k != "own first" else "" for k in ("auto", "own first", "list a", "list c")) + " |")
    head = "| drawn from | who bought an own item again | shops | "
    sh.write(out, ["# Why `own` \"auto\" gives a small shop's own items too few places", "", f"`small_shops.py why` at {sh.head()}, on the small shops that `draw` made: D214's, those of its draw in which nobody who taught bought an own item again among them, and those of X5. The rows part them by how many of the customers who teach did so in the newest file. \"auto\" is the product's, with the repurchase share.", "",
                   "## What teaches", "", "The means over the shops, and of the orders and the spread the median. The spread is the standard deviation of what the row of weights gives the own items that taught it, in logits. The two columns after it count the shops whose row says that an item is the less likely to be bought the more often the customer bought it, and the more of its customers bought it again. The last two columns: of the orders of customers who had bought before, how many hold an item of theirs, in each one's first order in the newest file, and in all orders of the export.", "",
                   head + "orders | days of the newest file | customers who teach | own items they bought again | new items they bought among the ranker's best ten | spread | times bought count against an item | the repurchase share does | first order in the newest file | all orders |", "|---|---|---:|" + "---:|" * 10, *first, "",
                   "## What is claimed, and what is bought", "", "Asked at the build for the 28 days from it: up to 1,000 other customers of the shop that the small one was drawn from, as D214 did, and the small shop's own customers who came back. Claimed is the sum of the likelihoods that the row of weights gives a customer's own items, and that D191's line gives the ranker's ten best new ones, both as bought in the newest file. The spread is that of the own items asked for.", "",
                   head + "asked | requests | own items claimed | bought | new items claimed | bought | spread | own items shown, of ten places or as many as there are |", "|---|---|---:|---|" + "---:|" * 7, *second, "",
                   "## Right items of ten, bought before + new", "", "Own items first keeps the order that the row of weights gives them. Lists a and c are those of own_lists.py on the small shop's orders: own items first, then best sellers.", "",
                   head + "asked | \"auto\" | the same order, own items first | list a | list c |", "|---|---|---:|---|" + "---:|" * 4, *third])


# Ways


LEAST_SPREAD = .1  # of a number over the lessons, under which a weight on it costs no less


class Way(NamedTuple):
    code: int  # the order of what there is to write, the least first
    below: int = 0  # own items first where fewer who taught bought an own item again
    order: str = "row"  # by the row of weights, or by list b's two numbers
    pull: float | None = None  # the penalty that draws the row to the general one; None for today's row


WAYS = {  # of equals the first
    "own items first below 10": Way(1, 10), "own items first below 50": Way(1, 50),
    "list b's order first below 10": Way(2, 10, "b"), "list b's order first below 50": Way(2, 50, "b"),
    **{f"drawn to a general row, {pull:,}": Way(3, pull=pull) for pull in (10, 100, 1000, 1)},
    "drawn, 10, and own items first below 10": Way(4, 10, pull=10), "drawn, 10, and own items first below 50": Way(4, 50, pull=10),
}
TODAY = "today's"


def drawn_to(x, y, general, pull):
    """The weights of a logistic regression on the raw columns x, drawn to general by a penalty of pull on each weight's difference times its column's spread, and the bias that expects half a positive more than y has. Without a positive the weights are general."""
    x = x.astype(np.float64)
    w = np.asarray(general, float)
    if y.any() and not y.all():
        spread, base = np.maximum(x.std(0), LEAST_SPREAD), x @ w
        z = (x - x.mean(0)) / spread

        def loss(v):
            s = base + z @ v[1:] + v[0]
            wrong = expit(s) - y
            return np.logaddexp(0, s).sum() - s[y].sum() + pull * (v[1:] @ v[1:]) / 2, np.append(wrong.sum(), wrong @ z + pull * v[1:])
        w = w + scipy.optimize.minimize(loss, np.zeros(z.shape[1] + 1), jac=True, method="L-BFGS-B").x[1:] / spread
    return w, build.level(x @ w, y)


def source_of(name):
    return "X5" if name.startswith("X5") else name


def row_taught(path):
    numbers, y, *_ = oa.newest_lessons(path)
    return build.fit_logistic(numbers.of(AUTO, math.inf, 0), y)[0]


def general_rows(work):
    """{source: the mean of the other sources' rows}, a source's row the mean over its bundles that own_auto.py read has kept of the weights that they teach today."""
    rows = {}
    for source, cases in oa.SETS.items():
        found = [p for name in cases for p in sorted((work / "read" / name).glob("*-*.npz"))]
        if len(found) != (n := len(oa.SEEDS) * sum(len(oa.case(name, work).starts) for name in cases)):
            sys.exit(f"{source}: {len(found)} of {n} bundles are read")
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            rows[source] = np.mean(list(ex.map(row_taught, found)), 0)
    return {source: np.mean([w for other, w in rows.items() if other != source], 0) for source in rows}, rows


def lessons_of(path):
    """newest_lessons', with the line through the ranker's scores laid here where nobody who taught bought an own item again, since a file has none there. Elsewhere it is the file's, to which the one laid here comes within 0.1%: of candidates with one score at the tenth place the builder takes the one found first, and a file holds the lower ID first (D214). Where few teach, one such lesson can move the line much further."""
    numbers, y, *theirs = oa.newest_lessons(path)
    t, top = numbers.r, first_new(numbers.r)
    line = build.line(t.d["new_score"][top], t.new_y[top])
    if y.any() and not np.allclose(line, theirs, rtol=1e-3, atol=1e-3) and not tied(t):
        sys.exit(f"{path}: the line is {line}, and the file has {theirs}")
    return numbers, y, *(theirs if y.any() else line)


def tied(t):
    """Whether a request of t has two candidates with one score at the tenth place and the next."""
    place = np.arange(len(t.new_of)) - np.searchsorted(t.new_of, t.new_of)
    tenth, next_ = ({int(k): s for k, s in zip(t.new_of[place == at], t.d["new_score"][place == at])} for at in (build.RANKED - 1, build.RANKED))
    return any(next_.get(k) == s for k, s in tenth.items())


def again_of(taught):
    """How many of the customers who teach bought an own item again; taught is lessons_of'."""
    return len(np.unique(taught[0].r.of[taught[1]]))


def row_by(way, taught, general):
    """The weights and the bias of a way, with today's for None, and whether own items stand first; None in place of the weights where a bundle has no row today."""
    x, y, few = taught[0].of(AUTO, math.inf, 0), taught[1], way is not None and again_of(taught) < way.below
    if few and way.order == "b":
        return np.where(np.arange(x.shape[1]) >= oa.TIMES, 1., 0.), 0., few  # the times bought and the share stand last
    if way is not None and (way.pull is not None or not y.any()):
        return *drawn_to(x, y, general, way.pull), few
    return *(build.fit_logistic(x, y) if y.any() else (None, 0.)), few


def shown_by(r, numbers, row, slope, bias):
    """The right own items of each request, the right new ones and the own items shown."""
    w, b, first = row
    if w is None:
        logits, places = np.zeros(len(r.of)), np.zeros(r.size, int)
    else:
        logits = row_of(numbers, w, b)
        places = np.minimum(r.d["n_own"], sh.K) if first else r.places((logits - bias) / slope)
    return np.column_stack([r.right(r.place(logits), places), np.minimum(places, r.d["n_own"])])


def by_050(r):
    """What 0.5.0's row, without the repurchase share, shows each request, as shown_by says it. A bundle without own.npy shows no own item."""
    places = r.places(r.auto()) if len(r.file["own_npy"]) else np.zeros(r.size, int)
    return np.column_stack([r.right(r.place(r.auto()), places), np.minimum(places, r.d["n_own"])])


def counted(a):
    """Writes for a file of draw or read what every way shows each request of WHO."""
    path, general, out = a
    if out.exists():
        return
    taught, save = lessons_of(path), {}
    with np.load(path) as d:
        who = {w for w in WHO if f"{w}/user" in d.files}
        save |= {k: d[k] for k in d.files if " list/" in k or k in ("orders", "known")}
    for w in who:
        r = oa.Requests(path, w)
        numbers = oa.Numbers(r, r.file["items"])
        for name, way in {TODAY: None, **WAYS}.items():
            save[f"{w} {name}"] = shown_by(r, numbers, row_by(way, taught, general), *taught[2:]).astype(np.int16)
        save |= {f"{w}/user": r.d["user"], f"{w}/orders": r.d["orders"]}
    together.save(out, again=again_of(taught), **save)


def made_of():
    """What the counts of a step hang on, beside the files that they read."""
    texts = "".join([build.sha256(HERE / "build.py"), json.dumps({name: list(way) for name, way in WAYS.items()}), str(LEAST_SPREAD), *map(inspect.getsource, (counted, shown_by, row_by, row_of, lessons_of, drawn_to, row_taught, general_rows))])
    return {"program": hashlib.sha256(texts.encode()).hexdigest()}


def job(work, step, path, general):
    return path, general[source_of(path.parent.name)], work / "small-ways" / step / path.parent.name / path.name


def counted_shops(work, jobs):
    """Every small shop that draw kept, as (source, group, number, orders, let in by the split, {who: {way: right own, right new and own items shown over its requests, and the requests}}), with today's row and list a, b and c among the ways."""
    general = general_rows(work)[0]
    again.held_to(work / "small-ways", made_of())
    todo = [job(work, "drawn", p, general) for p in kept(work)]
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(counted, todo))
    shops = []
    for path, _, out in todo:
        with np.load(out) as d:
            sums = {who: {n.removeprefix(f"{who} ").replace("list/", "list "): np.append(d[n].sum(0), [0] * (3 - d[n].shape[1]) + [len(d[n])]) for n in d.files if n.startswith(f"{who} ")} for who in WHO}
            shops.append(Counted(source_of(path.parent.name), group_of(int(d["again"])), int(path.stem.split("-")[1]), int(d["orders"]), int(d["known"]) >= build.GOLDEN_CASES, {who: x for who, x in sums.items() if x}))
    return shops


class Counted(NamedTuple):
    source: str
    group: str
    number: int
    orders: int
    let_in: bool
    who: dict
    size: dict = {}


def cells_of(shops, least=3):
    """{(source, group): its shops}, of those with least or more."""
    cells = defaultdict(list)
    for x in shops:
        cells[x.source, x.group].append(x)
    return {cell: some for cell, some in cells.items() if len(some) >= least}


def per_request(shops, who, way):
    """The right own items, the right new ones and the own items shown, over the shops' requests by the customers who."""
    total = sum(x.who[who][way] for x in shops if who in x.who)
    return total[:3] / total[3]


def news(shops, way):
    """{group: (the relative change of the right new items by a way over today's row, right items more in all for each right new one lost)}, both on the means over the group's cells and both kinds of customers."""
    out = {}
    for group in {x.group for x in shops}:
        some = [(per_request(cell, who, TODAY), per_request(cell, who, way)) for (_, g), cell in cells_of(shops).items() if g == group for who in WHO]
        if some:
            before, after = np.mean(some, 0)
            lost, more = before[1] - after[1], after[:2].sum() - before[:2].sum()
            out[group] = -lost / before[1], more / lost if lost > 0 else math.inf
    return out


LESS, FOR_EACH, ALIKE = .05, 2, .005  # the right new items that a way may lose for nothing, the right items more in all that it must find for each if it loses more, and what counts as alike


def pays(change, for_each):
    return change >= -LESS or for_each >= FOR_EACH


def choice(shops):
    """By the shops of even number: the way taken, and of each its mean over list a and what it does to the new items."""
    even = [x for x in shops if x.number % 2 == 0]
    score = {way: float(np.mean([per_request(cell, who, way)[:2].sum() / per_request(cell, who, "list a")[:2].sum() for cell in cells_of(even).values() for who in WHO])) for way in (TODAY, *WAYS, "list b", "list c")}
    new = {way: news(even, way) for way in WAYS}
    may = [way for way in WAYS if all(pays(*x) for x in new[way].values())]
    best = max((score[way] for way in may), default=0)
    return next((way for way in may if score[way] >= best - ALIKE), None), score, new


KNOWN = {("uci", "10 to 49"): "2.7703 + 0.0236", ("uci", "50 or more"): "2.9210 + 0.0369", ("electronics", "1 to 9"): "0.0241 + 0.0201", ("electronics", "10 to 49"): "0.0487 + 0.0247", ("cosmetics", "1 to 9"): "0.2191 + 0.1304", ("cosmetics", "10 to 49"): "0.3875 + 0.1303"}  # after.md's right items of the share in D214's shops


def held(shops):
    """Ends the run if the row of today finds others in D214's shops than after.md has."""
    for cell, want in KNOWN.items():
        some = [x for x in shops if (x.source, x.group) == cell and x.number < oa.OF]
        if (got := "{:.4f} + {:.4f}".format(*per_request(some, "asked", TODAY))) != want:
            sys.exit(f"{cell}: today's row gives {got}, and after.md has {want}")


def over_shops(cells, who, way, against=TODAY):
    """The mean over cells, lists of shops, of the relative change of all right items over those of against, with its 95% interval over draws of each cell's shops."""
    rng, drawn, change = np.random.default_rng(sh.SEED), 0., 0.
    for cell in cells:
        x = np.array([[z.who[who][k][:2].sum() for k in (against, way)] for z in cell if who in z.who], float)
        some = x[rng.integers(0, len(x), (sh.RESAMPLES, len(x)))].sum(1)
        drawn, change = drawn + (some[:, 1] / np.maximum(some[:, 0], 1) - 1) / len(cells), change + (x[:, 1].sum() / max(x[:, 0].sum(), 1) - 1) / len(cells)
    return change, *np.percentile(drawn, [2.5, 97.5])


def full_of(a):
    """A full shop's requests, a mean over the seeds: whose they are, their orders before, their period, and what each of the ways shows."""
    work, cases, ways, general = a
    parts = []
    for name in cases:
        for at in range(len(oa.case(name, work).starts)):
            jobs = [job(work, "read", work / "read" / name / f"{seed}-{at}.npz", general) for seed in oa.SEEDS]
            some = [np.load(out) for *_, out in jobs]
            users = np.char.add(f"{name} ", some[0]["asked/user"])
            parts.append((users, some[0]["asked/orders"], np.full(len(users), at), {way: np.mean([d[f"asked {way}"] for d in some], 0) for way in ways}))
    return *(np.concatenate([p[k] for p in parts]) for k in range(3)), {way: np.concatenate([p[3][way] for p in parts]) for way in ways}


def check(small, full):
    """What the way taken fails of the rule's third point, nothing if it goes in. small is {(what, who): over_shops' change}, full {(shop, who): (the change, that of the right new items)}, and what the way does to the new items of the small shops comes with it."""
    changes, new = small
    out = [f"{what}, {WHO[who]}: not wholly above today's" for (what, who), x in changes.items() if x[1] <= 0 and (what == "1 to 9" or (what, who) == ("0", "asked"))]
    out += [f"{what}, {WHO[who]}: wholly below today's" for (what, who), x in changes.items() if x[2] < 0]
    out += [f"{group}: {change:+.1%} right new items, {for_each:.1f} more in all for each lost" for group, (change, for_each) in new.items() if not pays(change, for_each)]
    out += [f"{shop}, {who}: wholly below today's" for (shop, who), (x, _) in full.items() if x[2] < 0]
    return out + [f"{shop}, {who}: {change:+.1%} right new items" for (shop, who), (_, change) in full.items() if change < -LESS]


def cell_text(x):
    return "{:.4f} + {:.4f}, {:.2f}".format(*x)


def choose(work, out, jobs):
    shops = counted_shops(work, jobs)
    held(shops)
    way, score, new = choice(shops)
    even = cells_of([x for x in shops if x.number % 2 == 0])
    (work / "chosen.json").write_text(json.dumps(way))
    lists = [TODAY, *WAYS, "list a", "list b", "list c"]
    text = ["# Which way mends `own` \"auto\" in small shops: the choice", "", f"`small_shops.py choose` at {sh.head()}, by the rule of docs/DECISIONS.md, D247, on the small shops of even number alone. Today's is the row of weights with the repurchase share. Today's row finds in D214's shops what [after.md](../own-auto/after.md) has, or the program ends.", "", f"By the rule: **{way}**.", "", "## The rule", "",
            "The mean over the cells below, and over both kinds of customers, of the right items over list a's. Then by group what a way does to the right items that are new to the customer, and how many more right items in all it finds for each of them that it loses.", "", "| way | order of code | over list a | " + " | ".join(group_of(lo) for lo, _ in GROUPS) + " | out |", "|---|---:|---:|" + "---|" * len(GROUPS) + "---|"]
    for name in lists:
        if name == "list a":
            text.append("| list a |  | 1.0000 |" + " |" * (len(GROUPS) + 1))
            continue
        cells = [f"{x[0]:+.1%}" + ("" if x[0] >= -LESS else f", {x[1]:+.1f} for each") for x in (new[name].get(group_of(lo), (math.nan, 0)) for lo, _ in GROUPS)] if name in new else [""] * len(GROUPS)
        text.append(f"| {name} | {WAYS[name].code if name in WAYS else ''} | {score[name]:.4f} | " + " | ".join(cells) + f" | {'' if name not in new or all(pays(*x) for x in new[name].values()) else 'out'} |")
    text += ["", "## Right items of ten", "", "Bought before + new, and own items shown. The groups are of how many who taught bought an own item again.", ""]
    for who, title in WHO.items():
        text += [f"### Asked: {title}", "", "| way | " + " | ".join(f"{source}, {group}: {len(cell)} shops, {sum(x.who[who][TODAY][3] for x in cell if who in x.who):,} requests" for (source, group), cell in even.items()) + " |", "|---|" + "---|" * len(even),
                 *(f"| {name} | " + " | ".join(cell_text(per_request(cell, who, name)) for cell in even.values()) + " |" for name in lists), ""]
    sh.write(out, text[:-1])


SIZES = ((0, 999), (1000, 1999), (2000, 4999), (5000, 10**9))  # orders


def by_orders(shops, way):
    """The way against list a by the orders of a shop, the shops apart that the split refuses."""
    text = ["| drawn from | orders | the split | shops | asked | requests | the way | today's | list a | the way over list a |", "|---|---|---|---:|---|---:|---|---|---|---|"]
    for source in (*oa.SHOPS, "X5"):
        for lo, hi in SIZES:
            for let_in in (False, True):
                some = [x for x in shops if x.source == source and lo <= x.orders <= hi and x.let_in == let_in]
                for who in WHO if len(some) >= 3 else ():
                    text.append(f"| {source} | {f'under {hi + 1:,}' if not lo else f'{lo:,} or more' if hi > 10**8 else f'{lo:,} to {hi:,}'} | {'takes them' if let_in else 'refuses them'} | {len(some)} | {WHO[who]} | {sum(x.who[who][TODAY][3] for x in some if who in x.who):,} | "
                                + " | ".join(cell_text(per_request(some, who, name)) for name in (way, TODAY, "list a")) + f" | {oa.span(over_shops([some], who, way, 'list a'))} |")
    return text


def table_of_general(rows):
    names = [*oa.again.FEATURES, "ln(1 + times bought)", "ln(repurchase share)"]
    return ["| shop | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names), *(f"| {source} | " + " | ".join(f"{x:.3f}" for x in w) + " |" for source, w in {**rows, "**the mean of the five**": np.mean(list(rows.values()), 0)}.items())]


def checked(work, out, jobs):
    way = json.loads((work / "chosen.json").read_text())
    if way is None:
        sys.exit("no way was taken")
    shops = counted_shops(work, jobs)
    held(shops)
    odd = [x for x in shops if x.number % 2]
    cells, everything, new = cells_of(odd), [way, TODAY, "list a", "list b", "list c"], news(odd, way)
    changes = {}
    for lo, _ in GROUPS:
        for who in WHO:
            if some := [cell for (_, g), cell in cells.items() if g == group_of(lo)]:
                changes[group_of(lo), who] = {other: over_shops(some, who, way, other) for other in everything[1:]}
    general, rows = general_rows(work)
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(counted, [job(work, "read", p, general) for cases in oa.SETS.values() for name in cases for p in sorted((work / "read" / name).glob("*-*.npz"))]))
        full = dict(zip(oa.SETS, ex.map(full_of, [(work, cases, (TODAY, way), general) for cases in oa.SETS.values()])))
        parts = {(shop, group): (orders >= lo) & (orders <= hi) for shop, (_, orders, _, _) in full.items() for group, (lo, hi) in oa.GROUPS.items()}
        parts |= {(shop, when): full[shop][2] == at for shop in ("X5", oa.GROCERY) for at, when in enumerate(("the 28 days before the last 28", "the last 28 days"))}
        asked = [(full[shop][3][TODAY][k], full[shop][3][way][k], full[shop][0][k]) for (shop, _), k in parts.items()]
        theirs = dict(zip(parts, ex.map(ba.change_of, *([x[i][:, :2].sum(1) for x in asked] for i in (0, 1)), [x[2] for x in asked])))
    of_full = {part: (theirs[part], after[:, 1].mean() / before[:, 1].mean() - 1) for part, (before, after, _) in zip(parts, asked)}
    fails = check(({k: x[TODAY] for k, x in changes.items()}, new), of_full)
    text = ["# Which way mends `own` \"auto\" in small shops: the check", "", f"`small_shops.py check` at {sh.head()}, by the rule of docs/DECISIONS.md, D247. The way is the one that [ways.md](ways.md) took on the small shops of even number, **{way}**. These are the shops of odd number and the full ones, which had no part in the choice.", "",
            "**It goes in:** each line of the rule holds." if not fails else "**It does not go in:** " + "; ".join(fails) + ".", "", "## Small shops", "", f"The change in right items of ten: the mean over the group's cells, with a 95% interval over {sh.RESAMPLES:,} draws of the shops of each cell.", "",
            "| who bought an own item again | asked | over today's | over list a | over list b | over list c | right new items | more in all for each lost |", "|---|---|---|---|---|---|---:|---:|",
            *(f"| {group} | {WHO[who]} | " + " | ".join(oa.span(x) for x in c.values()) + f" | {new[group][0]:+.1%} | {new[group][1]:.1f} |".replace("inf", "") for (group, who), c in changes.items()), "", "## Right items of ten, by cell", "", "Bought before + new, and own items shown.", ""]
    for who, title in WHO.items():
        text += [f"### Asked: {title}", "", "| list | " + " | ".join(f"{source}, {group}: {len(cell)} shops, {sum(x.who[who][TODAY][3] for x in cell if who in x.who):,} requests" for (source, group), cell in cells.items()) + " |", "|---|" + "---|" * len(cells),
                 *(f"| {name} | " + " | ".join(cell_text(per_request(cell, who, name)) for cell in cells.values()) + " |" for name in everything), ""]
    text += ["## By the number of orders", "", "Three shops or more of a size. The split takes a shop that has 20 customers of the newest tenth who had bought in the oldest 80%.", "", *by_orders(odd, way), ""]
    text += ["## Full shops", "", f"A mean over {len(oa.SEEDS)} seeds of ALS, with the general row of the four other shops. 95% intervals over {sh.RESAMPLES:,} draws of the customers.", "", "| shop | customers | requests | today's | the way | change | right new items |", "|---|---|---:|---|---|---|---:|",
             *(f"| {shop} | {group} | {len(users):,} | {cell_text(before.mean(0))} | {cell_text(after.mean(0))} | {"{:+.3%} ({:+.3%} to {:+.3%})".format(*theirs[shop, group])} | {of_full[shop, group][1]:+.1%} |" for (shop, group), (before, after, users) in zip(parts, asked)), "", "## The general row", "", "Each shop's weights on the numbers of an own item, a mean over its bundles. The shops here got the mean of the four others; the mean of all five is what a product would have.", "", *table_of_general(rows)]
    sh.write(out, text)


# What 0.5.0 has, asked for besides after D247 was written, and in no part of it


AGAINST = {"\"auto\"": ("list a", "`own` 10"), "without `own`": ("best sellers",)}


@functools.lru_cache(1)
def case_kept(name, work):
    return oa.case(name, work)


def cut(a):
    drawn(a, "cuts")


def with_050(a):
    """Of a small shop what of_050 needs, or of a file of read: for the customers of WHO the right items of `own` "auto" by the row of 0.5.0, without the share, of list a, of `own` 10, which are the items that the customer bought most often, of equals the latest, before the ranker's new ones, of the answer without `own` and of the best sellers of 14 days that the customer has not bought, as Counted."""
    path, work = a
    name, taught, d = path.parent.name, oa.newest_lessons(path), np.load(path)
    small = path.parts[-3] != "read"
    if small:
        n, k = map(int, path.stem.split("-"))
        _, T, export, asked = {"drawn": shop_of, "cuts": cut_of}[path.parts[-3]](name, n, k, work, case_kept)
    else:
        k = int(path.stem.split("-")[1])
        c = case_kept(name, work)
        T = c.starts[k]
        export = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
        users = oa.customers_of(c.rows, T)
        asked = {"inside": (users, [r for r in c.rows if T <= r[2] < T + ba.SPAN])}
    listed, ix, who = oa.Listed(export, T, (math.inf, 0)), {i: j for j, i in enumerate(sorted({i for _, i, _ in export}), 1)}, {}
    for w, (users, rows) in asked.items():
        r, at, bought = oa.Requests(path, w if small else "asked"), {u: j for j, u in enumerate(users)}, [set() for _ in users]
        assert r.d["user"].tolist() == list(users)
        for u, i, t in rows:
            if t >= T and u in at:
                bought[at[u]].add(ix.get(i, 0))
        none, all_own = np.zeros(r.size, int), np.minimum(r.d["n_own"], sh.K)
        places = r.places(r.auto()) if len(r.file["own_npy"]) else none
        some = {"\"auto\"": r.right(r.place(r.auto()), places), "without `own`": r.right(none[r.of], none), "best sellers": np.column_stack([none, listed.filled(r, none, bought)]), "`own` 10": r.right(r.place(r.n, r.last), all_own),
                "list a": np.column_stack([r.right(listed.place(r, "a"), all_own)[:, 0], listed.filled(r, all_own, bought)])}
        who[w] = {way: np.array([*x.sum(0), 0, r.size]) for way, x in some.items()}
    orders, again = len({(u, t) for u, _, t in export}), again_of(taught)
    return Counted(source_of(name), group_of(again), k, orders, known_customers(export) >= build.GOLDEN_CASES, who,
                   {"orders": orders, "order lines of an item": len(set(export)) / len(ix), "orders of a customer": orders / len({u for u, *_ in export}), "customers who taught and bought an own item again": again})


# Where the steps of a size begin, written before the larger shops were counted.
STEPS = {"orders": (0, 500, 1000, 2000, 5000, 10_000, 20_000, 40_000), "order lines of an item": (0, 1.5, 2, 3, 5, 10, 20, 50), "orders of a customer": (0, 1.5, 2, 3, 5, 10),
         "customers who taught and bought an own item again": (0, 1, 10, 50, 200, 1000)}
ORDERS = tuple(zip(STEPS["orders"], (*(x - 1 for x in STEPS["orders"][1:]), 10**9)))


def turning(steps):
    """The first of steps, (where it begins, the interval of a change), from which on no interval reaches below 0, or None."""
    at = None
    for begins, (_, low, _) in steps:
        at = (begins if at is None else at) if low >= 0 else None
    return at


def whole_of(some):
    """The bundles of one period of a full shop, which differ in the seed of ALS, as one shop."""
    return some[0]._replace(let_in=True, who={"inside": {way: np.mean([x.who["inside"][way] for x in some], 0) for way in some[0].who["inside"]}})


def of_050(work, out, jobs):
    full = {name: [[p for seed in oa.SEEDS if (p := work / "read" / name / f"{seed}-{at}.npz").exists()] for at in range(len(oa.case(name, work).starts))] for name in (*oa.SHOPS, "X5-1", oa.GROCERY)}
    if holes := [name for name, some in full.items() if any(len(x) < len(oa.SEEDS) for x in some)]:
        sys.exit(f"read has not kept every bundle of {holes}")
    with ProcessPoolExecutor(jobs) as ex:
        shops = list(ex.map(with_050, [(p, work) for p in kept(work)]))
        cuts = list(ex.map(with_050, [(p, work) for p in sorted((work / "cuts").glob("*/*.npz")) if ".half" not in p.name]))
        done = iter(ex.map(with_050, [(p, work) for some in full.values() for paths in some for p in paths]))
        whole = [whole_of([next(done) for _ in paths]) for some in full.values() for paths in some]
    small, shops = shops, [*shops, *cuts, *whole]
    text = ["# What `own` \"auto\" of 0.5.0 and its answer without `own` get in small shops", "", f"`small_shops.py from-050` at {sh.head()}. **Orders read before, counted after the event** for a question of 0.5.0's README, after the rule of docs/DECISIONS.md, D247, was pushed and before its first table; neither knows of the other. "
            f"The shops: the {len(small)} small ones of `draw`, of even and of odd number; {len(cuts)} larger ones cut from `electronics` and `cosmetics`, about 5,000 (12 from each), 10,000 (8), 20,000 (6) and 40,000 orders (4); and the {len(whole)} periods of the full shops, each one shop here. Cuts of one shop share customers, most of all the larger ones, so their intervals are too narrow, and a cut has a wider range of items than a real shop with as many orders.", "",
            "\"auto\" is by the row of weights of 0.5.0, without the repurchase share. List a is the customer's own items by the times bought, of equals the one that more customers bought in 14 days, and then the best sellers. `own` 10 is what the gateway gives to that number: the customer's own items by the times bought, of equals the latest, and then the ranker's new ones. The best sellers are those of 14 days that the customer has not bought. Right items of ten in the 28 days from the build.", "",
            f"Its own are the shop's customers who came back in these days, whom a gateway is asked for. Others are customers of the shop that a small one was drawn from. 95% intervals over {sh.RESAMPLES:,} draws of the shops. The split takes a shop with 20 customers of the newest tenth who had bought in the oldest 80%."]
    names = {source: source for source in (*oa.SHOPS, "X5", oa.GROCERY)}

    def table(way, title, groups, asked=("inside", "asked"), of_=shops):
        others, steps = AGAINST[way], defaultdict(list)
        lines = [f"| drawn from | {title} | shops | asked | requests | {' | '.join((way, *others))} | " + " | ".join(f"{way} over {other}" for other in others) + " |", "|---|---|---:|---|---:|---:|" + "---:|" * len(others) + "---|" * len(others)]
        for source in names:
            for what, of in groups:
                for who in asked:
                    some = [x for x in of_ if x.source == source and of(x) and who in x.who]
                    if len(some) < 3:
                        continue
                    changes = [over_shops([some], who, way, other) for other in others]
                    steps[source, who].append((what, changes[0]))
                    lines.append(f"| {source} | {what} | {len(some)} | {WHO[who]} | {sum(x.who[who][way][3] for x in some):,.0f} | " + " | ".join(f"{per_request(some, who, n)[:2].sum():.4f}" for n in (way, *others)) + " | " + " | ".join(map(oa.span, changes)) + " |")
        return lines, steps

    def named(lo, hi):
        return f"under {hi:g}" if not lo else f"{lo:,g} or more" if hi == math.inf else f"{lo:,g} to {hi:,g}"
    by_group = [(group_of(lo), lambda x, g=group_of(lo): x.group == g) for lo, _ in GROUPS]
    taken = {g: [x for x in small if x.group == g] for g, _ in by_group}
    text += ["", "Of the small ones the split takes " + ", ".join(f"{sum(x.let_in for x in some)} of the {len(some)} shops with {g}" for g, some in taken.items()) + " customers who taught and bought an own item again."]
    turns, tables = [], []
    for way, head in zip(AGAINST, ("`own` \"auto\" of 0.5.0 against list a", "The answer without `own` against best sellers")):
        tables += ["", f"## {head}", "", "By how many of the customers who taught bought an own item again, of the small shops alone:", "", *table(way, "who bought an own item again", by_group, of_=small)[0]]
        for size, begins in STEPS.items():
            groups = [(lo, lambda x, lo=lo, hi=hi, size=size: x.let_in and lo <= x.size[size] < hi) for lo, hi in zip(begins, (*begins[1:], math.inf))]
            lines, steps = table(way, size, groups, ("inside", "asked") if size == "orders" else ("inside",))
            text_of = {f"{lo}": named(lo, hi) for lo, hi in zip(begins, (*begins[1:], math.inf))}
            lines = lines[:2] + ["| " + " | ".join([cells[0], text_of[cells[1]], *cells[2:]]) + " |" for cells in (line.strip("| ").split(" | ") for line in lines[2:])]
            tables += ["", f"By the {'number of ' if size.startswith('customers') else ''}{size}, of the shops that the split takes:", "", *lines]
            found = {source: turning(steps[source, "inside"]) for source in names if (source, "inside") in steps}
            at = [x for x in found.values() if x]
            turns.append(f"| {way} over {AGAINST[way][0]} | {size} | " + " | ".join("not counted" if source not in found else "none" if found[source] is None else text_of[f"{found[source]}"] + ("" if steps[source, "inside"][0][0] != found[source] else ", its first") for source in names) + f" | {sum(x is None for x in found.values())} | {f'{max(at) / min(at):.1f}' if at else ''} |")
    text += ["", "## From where on", "", "The first step whose interval lies nowhere below 0, for the shop's own customers, if no later one does either. Its first says that no smaller shop of this source was counted. A step counts with three shops or more. The last column is the largest turning point over the smallest, by where their steps begin.", "",
             "| what | size | " + " | ".join(names) + " | shops without one | largest over smallest |", "|---|---|" + "---|" * len(names) + "---:|---:|", *turns, *tables,
             "", "## The full shops", "", "All customers, every period, a mean over three seeds of ALS. The intervals are over the periods, which share customers and orders, so they are too narrow. The order lines of an item are all of them over the number of items.", "", "| shop | orders, the median of the periods | order lines of an item | periods | " + " | ".join(f"{way} | {other} | change" for way, (other, *_) in AGAINST.items()) + " |", "|---|---:|---|---:|" + "---:|---:|---|" * 2]
    at, each = 0, []
    for name, some in full.items():
        mine, at = whole[at : at + len(some)], at + len(some)
        lines_ = [x.size["order lines of an item"] for x in mine]
        each += [f"| {name} | {k + 1} | {x.orders:,} | {lines_[k]:.0f} | " + " | ".join("{:.4f} | {:.4f} | {:+.1%}".format(a := per_request([x], "inside", way)[:2].sum(), b := per_request([x], "inside", other)[:2].sum(), a / b - 1) for way, (other, *_) in AGAINST.items()) + " |" for k, x in enumerate(mine)]
        text.append(f"| {name} | {np.median([x.orders for x in mine]):,.0f} | {min(lines_):.0f} to {max(lines_):.0f} | {len(mine)} | " + " | ".join(" | ".join(f"{per_request(mine, 'inside', n)[:2].sum():.4f}" for n in (way, other)) + f" | {oa.span(over_shops([mine], 'inside', way, other))}" for way, (other, *_) in AGAINST.items()) + " |")
    text += ["", "By period:", "", "| shop | period | orders | order lines of an item | " + " | ".join(f"{way} | {other} | change" for way, (other, *_) in AGAINST.items()) + " |", "|---|---:|---:|---:|" + "---:|---:|---:|" * 2, *each]
    sh.write(out, text)


def first_new(r):
    """Whether each new item kept is among the RANKED best of its request."""
    return np.arange(len(r.new_of)) - np.searchsorted(r.new_of, r.new_of) < build.RANKED


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Why `own` \"auto\" gives too few places to a small shop's own items (D246 to D250).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("draw")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    s.add_argument("--from", dest="source", choices=("D214", "more", "X5", "cuts", "nine", "larger"))
    for step in ("why", "choose", "check", "from-050"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "why":
        why(a.work, a.out)
    if a.step == "choose":
        choose(a.work, a.out, a.jobs)
    if a.step == "check":
        checked(a.work, a.out, a.jobs)
    if a.step == "from-050":
        of_050(a.work, a.out, a.jobs)
    if a.step == "draw":
        with ProcessPoolExecutor(a.jobs) as ex:
            if a.source == "cuts":
                list(ex.map(cut, [(*s, a.work) for s in CUTS]))
            else:
                list(ex.map(drawn, [(*s, a.work) for s in {"D214": SHOPS, "more": MORE, "X5": X5, "nine": NINE, "larger": LARGER, None: SHOPS + MORE + X5}[a.source]]))
