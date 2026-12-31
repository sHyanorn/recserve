"""What a column of partners does in small shops, whose table is made of few
orders and whose ranker is mostly a linear one (docs/DECISIONS.md, D290 and
D293).

usage: small_column.py ask|newcomers WORK [--from SOURCE...] [--jobs N]
       small_column.py full WORK [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       small_column.py events WORK [--case NAME...] [--jobs N]
       small_column.py table|sellers WORK OUT [--jobs N]

WORK is that of own_auto.py, whose lines has run. ask draws the small shops of
small_shops.py and candidate.py from the shops that were read, builds each one's
rankers, today's and those that read the column from each of WIDTHS partners,
and keeps for others and for the shop's own customers the right items of ten:
without own by each ranker, and with `own` "auto" by sides_of. The replay is
partners.py's, which holds to build.py, whose table of partners it reads; the weights of a customer's own items
are build.own_weights', with the repurchase share and the general weights as
D214 and D259 have them, and do not read the column (D290). The general weights
of new items hold none for it, so a shop that teaches nothing does not read it.
full does the same for all customers of the full shops, at the start and at each
one's own moment, and events, without own, at each event of categories whose
files are in WORK/data. table writes the change of each group of shops, by
D279's mean of the shops they are drawn from, and of the full ones. newcomers
counts what the best sellers of other days than 14 find in the small shops for
customers without an order, and sellers writes it down (D289). None of what WORK
holds enters the repository. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import functools
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import general_row as gr
import own_auto as oa
import own_lists as ol
import partners as p
import short_histories as sh
import small_shops as ss
import together

import numpy as np

WIDTHS = 5, 10  # the partners of an item in the two tables of D257 that the unread orders choose between
TODAY, ROUND = p.TODAY, "5-and-10"  # and what names this round where its counts are kept


def column(n):
    """The ranker that reads the column from n partners."""
    return f"{n} partners"


def set_of(widths=WIDTHS):
    """Today's way and one for each of widths: D257's, with K1 and B 0 and a line of the history counting half after 120 days."""
    return p.Set({str(n): p.WHOLE._replace(most=n, half=build.HALF_LIFE, k1=0, b=0) for n in widths}, {TODAY: p.Way(), **{column(n): p.Way(more=(f"sum of {n}",)) for n in widths}})


class Own(NamedTuple):
    """How a side orders the customer's own items with `own` "auto"."""

    ranker: str  # whose scores of new items they stand among
    share: bool  # whether their weights have the share and, below build.ENOUGH, the general weights


def sides_of(widths=WIDTHS):
    """0.5.0, the share and the general weights, a column alone, and a column with them, by name."""
    return {f"{ranker}{', the share' * share}": Own(ranker, share) for ranker in (TODAY, *map(column, widths)) for share in (False, True)}


NEW, AUTO = "without own", "auto"
POPULAR_DAYS = 30  # of the best sellers of a bundle until D421
DAYS = (14, 7, 3, 28)  # of the best sellers that a customer without an order gets, the product's first
GROUPS = tuple(ss.group_of(lo) for lo, _ in ss.GROUPS)
FROM = {"D214": ss.SHOPS, "more": ss.MORE, "X5": ss.X5, "nine": ss.NINE, "larger": ss.LARGER}


class Served(p.Side):
    """A side whose customers' vectors are the gateway's, by the bundle's encoder. It counts in float32, and of items that a customer bought together once the last digit says which comes first."""

    def __init__(self, vecs, *rest):
        super().__init__(vecs, *rest)
        self.encoder = build.session(build.unit_encoder(build.fold_in_encoder(vecs, self.m)).SerializeToString())

    def vector(self, hist):
        return build.encode(self.encoder, hist.tolist())


class Shop:
    """The orders of a shop before its build, in time order, and the vectors that ALS makes of the two older files and of all three."""

    def __init__(self, export):
        _, second = p.split.cuts([t for *_, t in export])
        self.known, self.train, self.labels = export, export[:second], export[second:]
        self.ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
        self.older, self.every = (build.als_vectors(some, self.ix, build.BASELINE_ALS) for some in (self.train, export))
        self.state = fresh.State(export, self.ix, p.YEAR)

    def side(self, vecs, rows, some, state=None, of=p.Side):
        return of(vecs, build.BASELINE_ALS["regularization"], state or self.state, {n: (how, table_of(rows, self.ix, how.most)) for n, how in some.tables.items()}, some.reading, some.used())


def table_of(rows, ix, width):
    """build.partner_table's of so many partners as a matrix, in float64, in which build.partner_sums adds it up: a tree can part two values that differ in the last digit of a float32."""
    kept, build.PARTNERS = build.PARTNERS, width
    try:
        table = build.partner_table(rows, ix)
    finally:
        build.PARTNERS = kept
    at = table["id"] > 0
    return p.sp.csr_matrix((table["weight"][at].astype(np.float64), (np.nonzero(at)[0], table["id"][at])), shape=(len(table), len(table)))


def with_share(own, own_x, share):
    """What is known of the own items: today's columns, the times bought, which stand last in own_x, and the share."""
    return np.column_stack([own_x[:, [*range(len(p.FEATURES)), -1]], share[own]]).astype(np.float32)


def read_by(side, x):
    """The columns of with_share's that the weights of a side read."""
    return x if side.share else x[:, :-1]


def taught(b, widths=WIDTHS, general=build.OWN_GENERAL):
    """What the shop b teaches as build.py has it: the rankers of set_of's ways, own.npy of each of sides_of's, how many of those who teach bought an own item again, and of the last ranker its kind and its requests."""
    some, sides = set_of(widths), sides_of(widths)
    history, share, every = together.timed(b.train, b.ix), build.bought_again(b.train, b.ix), p.names(some.tables, some.reading)
    begin, wanted = {}, defaultdict(set)
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted[u].add(b.ix[i])
    lessons = p.lessons_of(b.side(b.older, b.train, some), sorted(wanted.keys() & {u for u, *_ in b.train}), history, {u: {"moment": t} for u, t in begin.items()}, wanted, some.ways)
    rankers, own = {}, {}
    for n, way in some.ways.items():
        columns, asked, queries = way.columns(every), [], {}
        for q in lessons:
            if len(queries) == build.MOST:
                break
            at = way.rows(q.bits)
            x, y = q.x[at][:, columns], q.y[at]
            if len(q.own_x):  # a customer whose history is older than the retention teaches the ranker alone
                asked.append((x, y, q.ids[at], None, q.wanted, with_share(np.unique(history(*q.key)[0]), q.own_x, share), q.own_y))
            if y.any() and not y.all():
                queries[q.key] = x, y
        with p.ranker_of([every[c] for c in columns]):
            trees = len(queries) >= build.LEAST
            graph, stats = build.train_ranker([q for _, q in sorted(queries.items())], len(columns), trees)
            scores = build.unseen_scores(asked, len(columns), trees)
        rankers[n] = p.Taught(columns, p.scorer(graph), None, None, stats["model"], len(queries))
        for name, of in sides.items():
            if of.ranker == n:
                own[name] = build.own_weights([(*q[:-2], read_by(of, q[-2]), q[-1]) for q in asked], scores, general if of.share else None)
    return rankers, own, build.own_again(asked), stats["model"], len(queries)


def lists(b, rows, asks, rankers, own, widths=WIDTHS, auto=True, state=None):
    """For asks, (customer of rows, time) each, {(NEW, way) or (AUTO, side): ten items each}, or as many as the shop has for them, without auto the first alone. The gateway has the events of state, or those of the bundle alone."""
    some, sides = set_of(widths), sides_of(widths) if auto else {}
    history, share, names, side = together.timed(rows, b.ix), build.bought_again(b.known, b.ix), [None, *b.ix], b.side(b.every, b.known, some, state, Served)
    past = [history(u, ts)[:2] for u, ts in asks]
    out = {k: [()] * len(asks) for k in (*((NEW, n) for n in some.ways), *((AUTO, s) for s in sides))}
    known = [r for r, (h, _) in enumerate(past) if len(h)]
    for r in set(range(len(asks))) - set(known):  # what a customer without an order in the retention gets
        best = [names[i] for i in side.state.best_sellers(asks[r][1], sh.W, sh.K)]
        for x in out.values():
            x[r] = best
    for r, (ids, bits, x, mine, own_x) in zip(known, side.ask([(past[r][0], asks[r][1], past[r][1]) for r in known])):
        own_x = np.column_stack([own_x, np.log1p(np.bincount(np.searchsorted(mine, past[r][0])))]).astype(np.float32)
        for n, way in some.ways.items():
            at, k = way.rows(bits), rankers[n]
            scores = k.score(x[at][:, k.columns]) if len(at) else np.zeros(0)
            shown = {(NEW, n): (scores, ids[at])}
            for name, of in sides.items():
                if of.ranker == n:
                    shown[AUTO, name] = (scores, ids[at]) if own[name] is None else (np.append(scores, build.own_scores(own[name], read_by(of, with_share(mine, own_x, share)))), np.append(ids[at], mine))
            for key, x_ in shown.items():
                ten = [i for i in p.ten(*x_) if i]
                out[key][r] = [names[i] for i in (sorted(ten, key=lambda i: i not in mine) if key[0] == AUTO else ten)]  # as the gateway shows them, own items first
    return out


@functools.cache
def others_of(source):
    """The general weights that the other full shops teach, by the table that ends check.md, as an unread shop would have them."""
    return np.mean([w for shop, w in gr.of_the_record().items() if shop != source], 0)


def right_of(asked, lists_):
    """The right items of lists that may be shorter than ten: the ones that the customer had, and the new."""
    return np.array([(len(good & asked.had[u]), len(good - asked.had[u])) for u, items in zip(asked.users, lists_, strict=True) for good in [asked.bought[u].intersection(items)]], np.int16).reshape(-1, 2)


def ask(a):
    name, n, k, work = a
    out, began = work / "small-column" / ROUND / name / f"{n}-{k}.npz", time.time()
    if out.exists() or (shop := ss.shop_of(name, n, k, work, ss.case_kept)) is None:
        return
    build.SEED = k + 1
    _, T, export, who = shop
    b = Shop(export)
    if not {u for u, *_ in b.labels} & {u for u, *_ in b.train}:
        return  # nobody teaches, and the split refuses it
    rankers, own, again, model, teach = taught(b, general=others_of(ss.source_of(name)))
    save = {}
    for w, (users, rows) in who.items():
        asked = ol.Asked(rows, T)
        assert asked.users == sorted(users)
        save |= {f"{w}/{how}/{s}": right_of(asked, x) for (how, s), x in lists(b, [r for r in rows if r[2] < T], [(u, T) for u in asked.users], rankers, own).items()}
    together.save(out, again=again, orders=len({(u, t) for u, _, t in export}), known=ss.known_customers(export), model=model, teach=teach, **save)
    print(name, n, k, f"{model} of {teach}, {again} bought again, {time.time() - began:.0f} s", flush=True)


def full(a):
    """The same for all customers of a full shop's period, asked for at its start and, without own, once more at their own first moment in it, with the events until then."""
    name, at, seed, work = a
    out, began = work / "full-column" / ROUND / name / f"{seed}-{at}.npz", time.time()
    if out.exists():
        return
    build.SEED = seed
    c = oa.case(name, work)
    T = c.starts[at]
    rows = [r for r in c.rows if T - p.ba.EXPORT <= r[2] < T + p.SPAN]
    b, asked, first = Shop([r for r in rows if r[2] < T]), ol.Asked([r for r in c.rows if r[2] < T + p.SPAN], T), {}
    for u, _, t in rows:
        if t >= T:
            first.setdefault(u, t)
    rankers, own, again, model, teach = taught(b)
    save = {f"start/{how}/{s}": right_of(asked, x) for (how, s), x in lists(b, [r for r in rows if r[2] < T], [(u, T) for u in asked.users], rankers, own).items()}
    save |= {f"moment/{how}/{s}": right_of(asked, x) for (how, s), x in lists(b, rows, [(u, first[u]) for u in asked.users], rankers, own, auto=False, state=fresh.State(rows, b.ix, p.YEAR)).items()}
    together.save(out, users=np.array(asked.users), orders=asked.orders, again=again, model=model, teach=teach, **save)
    print(name, seed, at, f"{model} of {teach}, {again} bought again, {len(asked.users)} requests, " + ", ".join(f"{k} {x.sum(1).mean():.4f}" for k, x in save.items()) + f", {time.time() - began:.0f} s", flush=True)


def events(a):
    """partners.py's lists at each event of a period of a category that was read, without own, by today's ranker and by those that read the column."""
    name, at, seed, work = a
    p.WAYS[ROUND] = set_of()
    p.lists((name, at, seed, ROUND, work / "data", work))


def newcomers(a):
    """A small shop's best sellers of each of DAYS for up to oa.JUDGES customers who buy in the period in the shop that it was drawn from and never did before: each asked for at their first moment, right is what they buy then. As the gateway fills a stranger's list, the items that most customers bought in the days before come first and those of the bundle's 30 days after them."""
    name, n, k, work = a
    out = work / "small-column/newcomers" / name / f"{n}-{k}.npz"
    if out.exists() or (shop := ss.shop_of(name, n, k, work, ss.case_kept)) is None:
        return
    c, T, export, _ = shop
    mine, ix = {u for u, *_ in export}, {i: j for j, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    first, bought = {}, defaultdict(set)
    for u, i, t in c.rows:  # in time order
        if first.setdefault(u, t) == t and T <= t < T + p.SPAN:
            bought[u].add(ix.get(i, 0))
    asked = np.random.default_rng((n, k, 15)).permutation(sorted(bought))[: oa.JUDGES].tolist()
    state = fresh.State([r for r in c.rows if r[0] in mine and T - p.ba.EXPORT <= r[2] < T + p.SPAN], ix)
    popular = state.best_sellers(T, POPULAR_DAYS * fresh.DAY, build.POPULAR_TOP)
    right = [[len(bought[u].intersection(list(dict.fromkeys(state.best_sellers(first[u], d * fresh.DAY, sh.K) + popular))[: sh.K])) for d in DAYS] for u in asked]
    fortnight = len({(u, t) for u, _, t in export if t >= T - 14 * fresh.DAY})
    together.save(out, right=np.array(right, np.int16).reshape(-1, len(DAYS)), fortnight=fortnight, known=ss.known_customers(export))


def shop_of(path):
    """A shop that ask kept, as small_shops.Counted: by list the right own items, the right new ones and the requests."""
    with np.load(path) as f:
        who = {w: {k.removeprefix(f"{w}/"): np.append(f[k].sum(0), len(f[k])) for k in f.files if k.startswith(f"{w}/")} for w in ss.WHO}
        return ss.Counted(ss.source_of(path.parent.name), ss.group_of(int(f["again"])), int(path.stem.split("-")[1]), int(f["orders"]), int(f["known"]) >= build.GOLDEN_CASES, {w: x for w, x in who.items() if x}, {"model": str(f["model"]), "teach": int(f["teach"])})


def kept(work):
    """The shops of ask that the split takes: the others get no bundle."""
    shops = [shop_of(f) for f in sorted((work / "small-column" / ROUND).glob("*/*.npz"))]
    return [x for x in shops if x.let_in], len(shops)


OLD, SHARE = f"{AUTO}/{TODAY}", f"{AUTO}/{TODAY}, the share"
# Of each way to ask a list with the column and what it stands over.
ASKED = {"without `own`": [(f"{NEW}/{column(n)}", f"{NEW}/{TODAY}") for n in WIDTHS] + [(f"{NEW}/{column(WIDTHS[1])}", f"{NEW}/{column(WIDTHS[0])}")],
         "`own` \"auto\", the column alone": [(f"{AUTO}/{column(n)}", OLD) for n in WIDTHS],
         "`own` \"auto\", the share too": [(f"{AUTO}/{column(n)}, the share", over) for n in WIDTHS for over in (OLD, SHARE)]}


def named(key):
    return {TODAY: "0.5.0", f"{TODAY}, the share": "0.5.0 with the share"}.get(side := key.split("/")[1], side)


def over_new(cells, w, way, against):
    """small_shops.over_shops of the right new items alone."""
    return ss.over_shops([[x._replace(who={w: {k: np.append([0, v[1]], v[2:]) for k, v in x.who[w].items()}}) for x in cell if w in x.who] for cell in cells], w, way, against)


def alike(cells, way, against):
    """The change of the right new items as step A of 0.6.0's registration counts it, others and own customers weighing alike in a cell: the mean over the cells, with its interval over draws of each cell's shops."""
    rng, drawn, change = np.random.default_rng(sh.SEED), 0., 0.
    for cell in cells:
        x = np.array([[(*(x.who[w][k][1] for k in (against, way)), x.who[w][way][2]) if w in x.who else (0, 0, 0) for w in ss.WHO] for x in cell], float)
        for_all, some = (y[..., 1] / y[..., 0] - 1 for y in ((z[..., :2] / np.maximum(z[..., 2:], 1)).mean(-2) for z in (x.sum(0), x[rng.integers(0, len(x), (sh.RESAMPLES, len(x)))].sum(1))))
        drawn, change = drawn + some / len(cells), change + for_all / len(cells)
    return change, *np.percentile(drawn, [2.5, 97.5])


def changes_of(cells, w, way, against):
    """The mean over the cells of the change of all right items and of the right new ones, each with its interval over draws of each cell's shops."""
    return ss.over_shops(cells, w, way, against), over_new(cells, w, way, against)


FORTNIGHT = (0, 100, 250, 500, 1000, 2500)  # orders of a shop in the 14 days before the build, where a row of the table of the best sellers begins


def sellers_of(path):
    """A shop that newcomers kept, as small_shops.Counted: the right items of each of DAYS as new ones, by how many orders it had in 14 days, and whether the split takes it."""
    with np.load(path) as f:
        lo = max(x for x in FORTNIGHT if x <= int(f["fortnight"]))
        return ss.Counted(ss.source_of(path.parent.name), lo, 0, int(f["fortnight"]), int(f["known"]) >= build.GOLDEN_CASES, {"asked": {d: np.array([0, n, 0, len(f["right"])]) for d, n in zip(DAYS, f["right"].sum(0))}} if len(f["right"]) else {})


def sellers_table(work):
    """What the best sellers of other days than 14 find for customers without an order, by a shop's orders in 14 days: the mean over the sources, and each source."""
    cells = ss.cells_of([x for f in sorted((work / "small-column/newcomers").glob("*/*.npz")) for x in [sellers_of(f)] if x.let_in and x.who])
    rows = []
    for k, lo in enumerate(FORTNIGHT):
        some = {source: cell for (source, h), cell in sorted(cells.items()) if h == lo}
        for name, group in [("**all**", list(some.values())), *((source, [cell]) for source, cell in some.items())]:
            if group:
                shops = [x for cell in group for x in cell]
                rows.append(f"| {f'{lo:,} to {FORTNIGHT[k + 1] - 1:,}' if lo != FORTNIGHT[-1] else f'{lo:,} or more'} | {name} | {len(shops)} | {sum(x.who['asked'][14][3] for x in shops):,} | {sum(x.who['asked'][14][1] for x in shops) / sum(x.who['asked'][14][3] for x in shops):.4f} | " + " | ".join(oa.span(ss.over_shops(group, "asked", d, 14)) for d in DAYS[1:]) + " |")
    return ["| orders of the shop in 14 days | drawn from | shops | requests | 14 days, right of ten | " + " | ".join(f"{d} days" for d in DAYS[1:]) + " |", "|---|---|---:|---:|---:|" + "---|" * (len(DAYS) - 1), *rows]


def table(work, out, jobs):
    shops, every = kept(work)
    cells, rows, each = ss.cells_of(shops), [], []
    pairs = [(how, *pair) for how, some in ASKED.items() for pair in some]
    kinds, of_new = ss.cells_of([x._replace(group=x.size["model"]) for x in shops]), ASKED["without `own`"]
    by_kind = [(title, [cell for (_, h), cell in some.items() if h == key]) for title, some, key in (*((g, cells, g) for g in GROUPS), ("a linear ranker", kinds, "conditional_logit"), ("trees", kinds, "lightgbm"))]
    with ProcessPoolExecutor(jobs) as ex:
        new_rows = [(title, some, [(ex.submit(alike, some, *pair), *(ex.submit(over_new, some, w, *pair) for w in ss.WHO)) for pair in of_new]) for title, some in by_kind if some]
        groups = {g: [cell for (_, h), cell in cells.items() if h == g] for g in GROUPS}
        pooled = [(g, w, pair, ex.submit(changes_of, groups[g], w, *pair[1:])) for g in GROUPS if groups[g] for w in ss.WHO for pair in pairs]
        alone = {(cell, w, pair): ex.submit(ss.over_shops, [some], w, *pair[1:]) for cell, some in cells.items() for w in ss.WHO for pair in pairs if pair[2] != SHARE}
        for g, w, (how, way, over), x in pooled:
            all_, new = x.result()
            rows.append(f"| {g} | {ss.WHO[w]} | {how} | {named(way)} | {named(over)} | {oa.span(all_)} | {oa.span(new) if way.startswith(AUTO) else ''} |")
        new_rows = [f"| {title} | {sum(map(len, some)):,} | " + " | ".join(oa.span(x.result()) for x_ in xs for x in x_) + " |" for title, some, xs in new_rows]
        shown = [pair for pair in pairs if pair[2] != SHARE]
        for (source, g), some in sorted(cells.items(), key=lambda x: (GROUPS.index(x[0][1]), x[0][0])):
            for w, title in ss.WHO.items():
                n = sum(x.who[w][f"{NEW}/{TODAY}"][2] for x in some if w in x.who)
                each.append(f"| {g} | {source} | {len(some)} | {sum(x.size['model'] == 'lightgbm' for x in some)} | {np.median([x.size['teach'] for x in some]):.0f} | {np.median([x.orders for x in some]):,.0f} | {title} | {n:,} | " + " | ".join(
                    f"{sum(x.who[w][key][:2].sum() for x in some if w in x.who) / n:.4f}" for key in (f"{NEW}/{TODAY}", OLD)) + " | " + " | ".join(oa.span(alone[(source, g), w, pair].result()) for pair in shown) + " |")
    sh.write(out, ["# A column of 5 or of 10 partners in small shops", "", f"`small_column.py table` at {sh.head()}. {len(shops)} of {every} small shops that are drawn from shops read before, those that the split takes, by how many of the customers who teach bought an own item again. The columns are those that D257 leaves to the unread orders, K1 and B 0 and older lines counting for less, and the weights of own items do not read them (D290). The share is the repurchase share with the general weights below {build.ENOUGH}. Right items of ten in the 28 days from the build. 95% intervals over {sh.RESAMPLES:,} draws of each source's shops, a group's change the mean of its sources'.", "",
                   "| who bought an own item again | asked | how | the column | over | right items | right new items |", "|---|---|---|---|---|---|---|", *rows, "", "## New items without `own`", "", f"As step A of 0.6.0's registration counts them: in a source's shops others and own customers weigh alike, and the change is the mean of the sources'. Once by how many bought an own item again, and once by the kind of the ranker, which is linear where fewer than {build.LEAST} requests teach it.", "",
                   "| shops | | " + " | ".join(f"{named(way)} over {named(over)}: {what}" for way, over in of_new for what in ("both alike", *ss.WHO.values())) + " |", "|---|---:|" + "---|" * 3 * len(of_new), *new_rows, "", "## By source", "",
                   "| who bought an own item again | drawn from | shops | with trees | requests that teach, the median | orders, the median | asked | requests | 0.5.0 without `own` | with \"auto\" | " + " | ".join(f"{how}: {named(way)} over {named(over)}" for how, way, over in shown) + " |", "|---|---|---:|---:|---:|---:|---|---:|---:|---:|" + "---|" * len(shown), *each, "",
                   "## Full shops", "", f"All customers of a shop, a mean over {len(oa.SEEDS)} seeds of ALS: X5's last 28 days and the 28 before, five shops of its customers together, and the periods of `uci`. 95% intervals over the customers.", "", *full_table(work)])


def periods_kept(work):
    """Of X5's last 28 days, the 28 before and uci's periods together what full kept: the customers and, by list, the right items of each request, own and new, a mean over the seeds."""
    for title, names, ats in (("X5, the last 28 days", oa.X5, (1,)), ("X5, the 28 before", oa.X5, (0,)), ("uci", ("uci",), range(len(oa.case("uci", work).starts)))):
        by, users = {}, []
        for name, at in ((name, at) for name in names for at in ats):
            some = [np.load(work / "full-column" / ROUND / name / f"{seed}-{at}.npz") for seed in oa.SEEDS]
            users.append(np.char.add(f"{name} ", some[0]["users"]))
            for k in (k for k in some[0].files if "/" in k):
                by.setdefault(k, []).append(np.mean([f[k] for f in some], 0))
        yield title, np.concatenate(users), {k: np.concatenate(x) for k, x in by.items()}


def full_table(work):
    rows = []
    for title, users, by in periods_kept(work):
        for at, when in (("start", ""), ("moment", ", at their own moment")):
            for how, some in ASKED.items():
                for way, over in some:
                    if f"{at}/{way}" in by:
                        a, b = (by[f"{at}/{key}"].sum(1) for key in (over, way))
                        rows.append(f"| {title} | {len(users):,} | {how}{when} | {named(way)} | {named(over)} | {a.mean():.4f} | {oa.span(p.ba.change_of(a, b, users))} |")
    return ["| shop | requests | asked | the column | over | right of ten | change |", "|---|---:|---|---|---|---:|---|", *rows]


def sellers(work, out):
    sh.write(out, ["# The best sellers of how many days in small shops", "", f"`small_column.py sellers` at {sh.head()}, on the small shops that `small_shops.py` and `candidate.py` draw from shops read before, those that the split takes. D252's rule had proposed 7 days in place of 14, on 13 sets of full shops and categories ([lengths.md](../partners/lengths.md)).", "",
                   f"Asked for are customers who buy in the 28 days from the build in the shop that the small one was drawn from, and never did before, up to {oa.JUDGES:,} for each, at their first moment. Right is what they buy then, among the ten that most customers of the small shop bought in so many days until then, with the bundle's best sellers of {POPULAR_DAYS} days behind them where these are fewer, as the gateway has it. 95% intervals over {sh.RESAMPLES:,} draws of each source's shops, from three shops on; the change of a row that is made of all is the mean of its sources'.", "",
                   *sellers_table(work), "", "A shop here is a small part of a large one, so an item of it sells less often than in a real shop of its size, whose best sellers may need fewer orders."])


if __name__ == "__main__":
    q = argparse.ArgumentParser(description="What a column of partners does in small shops (D290, D293).")
    sub = q.add_subparsers(dest="step", required=True)
    for step in ("ask", "newcomers"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("--from", dest="source", nargs="+", choices=FROM, default=list(FROM))
        s.add_argument("--jobs", type=int, default=os.cpu_count())
    s = sub.add_parser("full")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--case", nargs="+", choices=oa.CASES, default=[*oa.X5, "uci"], metavar="NAME")
    s.add_argument("--at", nargs="+", type=int)
    s.add_argument("--seed", nargs="+", type=int, default=oa.SEEDS)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    s = sub.add_parser("events")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--case", nargs="+", choices=p.AMAZON, default=["Video_Games", "Musical_Instruments"], metavar="NAME")
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    for step in ("table", "sellers"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
    a = q.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step in ("ask", "newcomers"):
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map({"ask": ask, "newcomers": newcomers}[a.step], sorted((*shop, a.work) for source in a.source for shop in FROM[source]), chunksize=8))
    if a.step == "table":
        table(a.work, a.out, a.jobs)
    if a.step == "full":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(full, [(n, at, seed, a.work) for n in a.case for at in a.at or range(len(oa.case(n, a.work).starts)) for seed in a.seed]))
    if a.step == "sellers":
        sellers(a.work, a.out)
    if a.step == "events":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(events, [(n, at, seed, a.work) for n in a.case for at in range(1, p.periods_of((n, a.work / "data", a.work)), 2) for seed in p.SEEDS]))
