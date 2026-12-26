"""What the column of D252 does in small shops, whose table is made of few
orders and whose ranker is mostly a linear one (docs/DECISIONS.md, D289).

usage: small_column.py ask|newcomers WORK [--from SOURCE...] [--jobs N]
       small_column.py full WORK [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       small_column.py events WORK [--case NAME...] [--jobs N]
       small_column.py table|sellers WORK OUT [--jobs N]

WORK is that of own_auto.py, whose lines has run. ask draws the small shops of
small_shops.py and candidate.py from the shops that were read, builds each one's
rankers, today's and the one that reads the column too, and keeps for others and
for the shop's own customers the right items of ten: without own by either
ranker, and with `own` "auto" by SIDES. The replay is partners.py's, which holds
to build.py; the weights of a customer's own items are build.own_weights',
with the repurchase share and the general weights as D214 and D259 have them.
The general weights hold none for the column, neither for new items nor for own
ones, so a shop that teaches nothing does not read it. full does the same for
all customers of the full shops, at the start and at each one's own moment, and
events, without own, at each event of categories whose files are in WORK/data.
table writes the change of each group of shops, by D279's mean of the shops they
are drawn from, and of the full ones, and teaches the shops of CAUSE once more
from tables without the orders of the customer who teaches. newcomers counts
what the best sellers of other days than 14 find in the small shops for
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

PARTNERS = 50  # of an item in the table, as D252 took them
COLUMN, TODAY = "sum of fading", p.TODAY
WAYS = {TODAY: p.Way(), "the column": p.Way(more=(COLUMN,))}
SET = p.Set({"fading": p.WHOLE._replace(most=PARTNERS, half=120)}, WAYS)


class Own(NamedTuple):
    """How a side orders the customer's own items with `own` "auto"."""

    ranker: str  # whose scores of new items they stand among
    share: bool  # whether their weights have the share and, below build.ENOUGH, the general weights
    reads: bool = True  # and whether they read the column where the ranker does


SIDES = {"0.5.0": Own(TODAY, False), "the draft": Own(TODAY, True), "the column alone": Own("the column", False), "both": Own("the column", True),
         "the column for new items alone": Own("the column", False, False), "both, the column for new items alone": Own("the column", True, False)}
NEW, AUTO = "without own", "auto"
DAYS = (14, 7, 3, 28)  # of the best sellers that a customer without an order gets, the product's first
GROUPS = tuple(ss.group_of(lo) for lo, _ in ss.GROUPS)
FROM = {"D214": ss.SHOPS, "more": ss.MORE, "X5": ss.X5, "nine": ss.NINE, "larger": ss.LARGER}


class Shop:
    """The orders of a shop before its build, in time order, and the vectors that ALS makes of the two older files and of all three."""

    def __init__(self, export):
        _, second = p.split.cuts([t for *_, t in export])
        self.known, self.train, self.labels = export, export[:second], export[second:]
        self.ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
        self.older, self.every = (build.als_vectors(some, self.ix, build.BASELINE_ALS) for some in (self.train, export))
        self.state = fresh.State(export, self.ix, p.YEAR)

    def side(self, vecs, rows, some, state=None):
        return p.Side(vecs, build.BASELINE_ALS["regularization"], state or self.state, p.tables_of(rows, self.ix, some.tables), some.reading, some.used())


def general_of(columns, general):
    """The general weights of own items for a ranker's columns, the times bought and the share, and none for a column that build.py has not."""
    known = dict(zip(p.FEATURES, general))
    return [known.get(c, 0.) for c in columns] + list(general[-2:])


def read_by(side, x):
    """The columns of with_share's that the weights of a side read."""
    keep = np.ones(x.shape[1], bool)
    keep[-1], keep[len(p.FEATURES) : -2] = side.share, side.reads
    return x[:, keep]


def with_share(own, own_x, columns, share):
    """What is known of the own items: a ranker's columns, those of today first, the times bought, which stand last in own_x, and the share."""
    return np.column_stack([own_x[:, [*columns, -1]], share[own]]).astype(np.float32)


def apart(b, lessons, history):
    """The lessons with the column of each customer's own items read from a table without the orders of that customer. That of their new items stays: nobody's own orders pair what they bought with what they did not."""
    out, (how,) = [], SET.tables.values()
    for q in lessons:
        (u, ts), at = q.key, len(p.FEATURES)
        ids, times = history(u, ts)[:2]
        if len(ids):
            weights = np.bincount(ids, .5 ** ((ts - times) / fresh.DAY / how.half), len(b.ix) + 1)
            x = q.own_x.copy()
            x[:, at] = np.log1p(p.sp.csr_matrix(weights) @ p.table([r for r in b.train if r[0] != u], b.ix, how)).toarray()[0, np.unique(ids)]
            q = q._replace(own_x=x)
        out.append(q)
    return out


def taught(b, some=SET, sides=SIDES, general=build.OWN_GENERAL, change=None):
    """What the shop b teaches as build.py has it: the rankers of the ways of some, own.npy of each of sides, how many of those who teach bought an own item again, and of the last ranker its kind and its requests. change makes other lessons of the ones that it is given with the shop and its histories."""
    history, share, every = together.timed(b.train, b.ix), build.bought_again(b.train, b.ix), p.names(some.tables, some.reading)
    begin, wanted = {}, defaultdict(set)
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted[u].add(b.ix[i])
    lessons = p.lessons_of(b.side(b.older, b.train, some), sorted(wanted.keys() & {u for u, *_ in b.train}), history, {u: {"moment": t} for u, t in begin.items()}, wanted, some.ways)
    lessons = change(b, lessons, history) if change else lessons
    rankers, own = {}, {}
    for n, way in some.ways.items():
        columns, asked, queries = way.columns(every), [], {}
        for q in lessons:
            if len(queries) == build.MOST:
                break
            at = way.rows(q.bits)
            x, y = q.x[at][:, columns], q.y[at]
            if len(q.own_x):  # a customer whose history is older than the retention teaches the ranker alone
                asked.append((x, y, q.ids[at], None, q.wanted, with_share(np.unique(history(*q.key)[0]), q.own_x, columns, share), q.own_y))
            if y.any() and not y.all():
                queries[q.key] = x, y
        with p.ranker_of([every[c] for c in columns]):
            trees = len(queries) >= build.LEAST
            graph, stats = build.train_ranker([q for _, q in sorted(queries.items())], len(columns), trees)
            scores = build.unseen_scores(asked, len(columns), trees)
        rankers[n] = p.Taught(columns, p.scorer(graph), None, stats["model"], len(queries))
        for name, of in sides.items():
            if of.ranker == n:
                own[name] = build.own_weights([(*q[:-2], read_by(of, q[-2]), q[-1]) for q in asked], scores, general_of([c for c in (every[c] for c in columns) if of.reads or c in p.FEATURES], general) if of.share else None)
    return rankers, own, build.own_again(asked), stats["model"], len(queries)


def lists(b, rows, asks, rankers, own, some=SET, sides=SIDES, state=None):
    """For asks, (customer of rows, time) each, {(NEW, way) or (AUTO, side): ten items each}, or as many as the shop has for them. The gateway has the events of state, or those of the bundle alone."""
    history, share, names, side = together.timed(rows, b.ix), build.bought_again(b.known, b.ix), [None, *b.ix], b.side(b.every, b.known, some, state)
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
                    shown[AUTO, name] = (scores, ids[at]) if own[name] is None else (np.append(scores, build.own_scores(own[name], read_by(of, with_share(mine, own_x, k.columns, share)))), np.append(ids[at], mine))
            for key, x_ in shown.items():
                out[key][r] = [names[i] for i in p.ten(*x_) if i]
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
    out, began = work / "small-column" / str(PARTNERS) / name / f"{n}-{k}.npz", time.time()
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


READ, UNREAD = "both", "both, the column for new items alone"
CAUSE = [(f"X5-{k % len(oa.X5)}", 400, k) for k in range(1, 11, 2)] + [("uci", 400, k) for k in range(1, 6, 2)]  # the shops of cause, all of the last period of X5


def cause(a):
    """Of a small shop with 50 or more who bought again what others and its own customers find with "auto" over the draft, by own weights that read the column, by ones that read it but learn from a table without the orders of the customer who teaches, and by ones that do not read it: the right items, a request."""
    name, n, k, work = a
    build.SEED = k + 1
    _, T, export, who = ss.shop_of(name, n, k, work, ss.case_kept)
    b, out = Shop(export), {}
    for what, change in (("", None), (", taught apart", apart)):
        rankers, own, *_ = taught(b, general=others_of(ss.source_of(name)), change=change)
        for w, (users, rows) in who.items():
            asked = ol.Asked(rows, T)
            got = lists(b, [r for r in rows if r[2] < T], [(u, T) for u in asked.users], rankers, own)
            out |= {(w, f"{side}{what}"): right_of(asked, got[AUTO, side]).sum(1) for side in ("the draft", READ, UNREAD)}
    return out


def cause_table(jobs, work):
    with ProcessPoolExecutor(jobs) as ex:
        found = list(ex.map(cause, [(*shop, work) for shop in CAUSE]))
    rows = []
    for source in ("X5", "uci"):
        some = [(shop, x) for shop, x in zip(CAUSE, found) if ss.source_of(shop[0]) == source]
        for w, title in ss.WHO.items():
            def right(side):
                return np.concatenate([x[w, side] for _, x in some]).astype(float)
            users = np.concatenate([[f"{shop} {k}" for k in range(len(x[w, "the draft"]))] for shop, x in some])
            rows.append(f"| {source} | {len(some)} | {title} | {len(users):,} | {right('the draft').mean():.4f} | " + " | ".join(oa.span(p.ba.change_of(right("the draft"), right(side), users)) for side in (READ, f"{READ}, taught apart", UNREAD)) + " |")
    return ["| drawn from | shops | asked | requests | the draft, right of ten | own items read the column | the same, taught apart | they do not read it |", "|---|---:|---|---:|---:|---|---|---|", *rows]


def full(a):
    """The same for all customers of a full shop's period, asked for at its start and, without own, once more at their own first moment in it, with the events until then."""
    name, at, seed, work = a
    out, began = work / "full-column" / str(PARTNERS) / name / f"{seed}-{at}.npz", time.time()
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
    save |= {f"moment/{how}/{s}": right_of(asked, x) for (how, s), x in lists(b, rows, [(u, first[u]) for u in asked.users], rankers, own, sides={}, state=fresh.State(rows, b.ix, p.YEAR)).items()}
    together.save(out, users=np.array(asked.users), orders=asked.orders, again=again, model=model, teach=teach, **save)
    print(name, seed, at, f"{model} of {teach}, {again} bought again, {len(asked.users)} requests, " + ", ".join(f"{k} {x.sum(1).mean():.4f}" for k, x in save.items()) + f", {time.time() - began:.0f} s", flush=True)


def events(a):
    """partners.py's lists at each event of a period of a category that was read, without own, by today's ranker and by the one that reads the column."""
    name, at, seed, work = a
    p.WAYS["column"] = SET
    p.lists((name, at, seed, "column", work / "data", work))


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
    popular = state.best_sellers(T, build.POPULAR_DAYS * fresh.DAY, build.POPULAR_TOP)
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
    shops = [shop_of(f) for f in sorted((work / "small-column" / str(PARTNERS)).glob("*/*.npz"))]
    return [x for x in shops if x.let_in], len(shops)


# Of each way to ask the list with the column and what it stands over.
ASKED = {"without `own`": (f"{NEW}/the column", (f"{NEW}/{TODAY}",)), "\"auto\", own items do not read it": (f"{AUTO}/{UNREAD}", (f"{AUTO}/0.5.0", f"{AUTO}/the draft")), "\"auto\", they read it": (f"{AUTO}/{READ}", (f"{AUTO}/0.5.0", f"{AUTO}/the draft")),
         "\"auto\" without the share, they do not read it": (f"{AUTO}/the column for new items alone", (f"{AUTO}/0.5.0",))}


def over_new(cells, w, way, against):
    """small_shops.over_shops of the right new items alone."""
    return ss.over_shops([[x._replace(who={w: {k: np.append([0, v[1]], v[2:]) for k, v in x.who[w].items()}}) for x in cell if w in x.who] for cell in cells], w, way, against)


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
    with ProcessPoolExecutor(jobs) as ex:
        jobs_ = [(g, w, how, over) for g in GROUPS for w in ss.WHO for how, (_, some) in ASKED.items() for over in some]
        groups = {g: [cell for (_, h), cell in cells.items() if h == g] for g in GROUPS}
        pooled = [ex.submit(changes_of, groups[g], w, ASKED[how][0], over) if groups[g] else None for g, w, how, over in jobs_]
        alone = {(cell, w, how): ex.submit(changes_of, [some], w, way, over[-1]) for cell, some in cells.items() for w in ss.WHO for how, (way, over) in ASKED.items()}
        for (g, w, how, over), x in zip(jobs_, pooled):
            if x:
                all_, new = x.result()
                rows.append(f"| {g} | {ss.WHO[w]} | {how} | {'today\'s ranker' if over.startswith(NEW) else over.split('/')[1]} | {oa.span(all_)} | {oa.span(new) if how != 'without `own`' else ''} |")
        for (source, g), some in sorted(cells.items(), key=lambda x: (GROUPS.index(x[0][1]), x[0][0])):
            for w, title in ss.WHO.items():
                n = sum(x.who[w][f"{NEW}/{TODAY}"][2] for x in some if w in x.who)
                each.append(f"| {g} | {source} | {len(some)} | {sum(x.size['model'] == 'lightgbm' for x in some)} | {np.median([x.size['teach'] for x in some]):.0f} | {np.median([x.orders for x in some]):,.0f} | {title} | {n:,} | " + " | ".join(
                    "{:.4f} | {}".format(sum(x.who[w][over[-1]][:2].sum() for x in some if w in x.who) / n, oa.span(alone[(source, g), w, how].result()[0])) for how, (_, over) in ASKED.items()) + " |")
    sh.write(out, ["# The column of partners in small shops", "", f"`small_column.py table` at {sh.head()}. {len(shops)} of {every} small shops that are drawn from shops read before, those that the split takes, by how many of the customers who teach bought an own item again. The column is that of {PARTNERS} partners, older lines counting for less (D252). The draft is the candidate of docs/registration/candidate-060.md without it. Right items of ten in the 28 days from the build. 95% intervals over {sh.RESAMPLES:,} draws of each source's shops, a group's change the mean of its sources'.", "",
                   "| who bought an own item again | asked | how | the column over | right items | right new items |", "|---|---|---|---|---|---|", *rows, "", "## By source", "", "With `own` \"auto\" over the draft.", "",
                   "| who bought an own item again | drawn from | shops | with trees | requests that teach, the median | orders, the median | asked | requests | " + " | ".join(f"{how}, without the column | with it" for how in ASKED) + " |", "|---|---|---:|---:|---:|---:|---|---:|" + "---:|---|" * len(ASKED), *each, "",
                   "## Full shops, with `own` \"auto\"", "", f"All customers of a shop, a mean over {len(oa.SEEDS)} seeds of ALS: X5's last 28 days, five shops of its customers together, and the 16 periods of `uci`. 95% intervals over the customers. Without `own` the ranker is the same, whatever own items read.", "", *full_table(work), "",
                   "## Why own items that read the column lose", "", "The customers who teach the weights of own items have their own orders in the table, which pair what they bought with what else they bought, so the column stands higher at their own items than at those of a customer whose orders are not in it. Taught apart, the column of a customer's own items is read from a table without the orders of that customer, and nothing else changes. Of a new item it hardly differs: nobody's own orders pair what they bought with what they did not. `with \"auto\"`, over the draft, 95% intervals over the customers.", "", *cause_table(jobs, work)])


def full_table(work):
    """X5's and uci's right items with "auto" by either way over the draft's and 0.5.0's, and without own over today's ranker."""
    rows = []
    for source, names in (("X5", oa.X5), ("uci", ("uci",))):
        by, users = {}, []
        for name in names:
            for at in range(len(oa.case(name, work).starts)):
                files = [f for seed in oa.SEEDS if (f := work / "full-column" / str(PARTNERS) / name / f"{seed}-{at}.npz").exists()]
                if len(files) == len(oa.SEEDS):
                    some = [np.load(f) for f in files]
                    users.append(np.char.add(f"{name} ", some[0]["users"]))
                    for k in (k for k in some[0].files if "/" in k):
                        by.setdefault(k, []).append(np.mean([f[k] for f in some], 0))
        users, by = np.concatenate(users), {k: np.concatenate(x).sum(1) for k, x in by.items()}

        def change(b, a):
            return oa.span(p.ba.change_of(by[a], by[b], users))
        for way, over in ((READ, "the draft"), (UNREAD, "the draft"), (UNREAD, READ), ("the column alone", "0.5.0"), ("the column for new items alone", "0.5.0")):
            rows.append(f"| {source} | {len(users):,} | \"auto\" | {way} | {over} | {by[f'start/{AUTO}/{over}'].mean():.4f} | {change(f'start/{AUTO}/{way}', f'start/{AUTO}/{over}')} |")
        for at, title in (("start", "without `own`"), ("moment", "without `own`, at their own moment")):
            rows.append(f"| {source} | {len(users):,} | {title} | the column | {TODAY} | {by[f'{at}/{NEW}/{TODAY}'].mean():.4f} | {change(f'{at}/{NEW}/the column', f'{at}/{NEW}/{TODAY}')} |")
    return ["| shop | requests | asked | | over | right of ten | change |", "|---|---:|---|---|---|---:|---|", *rows]


def sellers(work, out):
    sh.write(out, ["# The best sellers of how many days in small shops", "", f"`small_column.py sellers` at {sh.head()}, on the small shops that `small_shops.py` and `candidate.py` draw from shops read before, those that the split takes. D252's rule had proposed 7 days in place of 14, on 13 sets of full shops and categories ([lengths.md](../partners/lengths.md)).", "",
                   f"Asked for are customers who buy in the 28 days from the build in the shop that the small one was drawn from, and never did before, up to {oa.JUDGES:,} for each, at their first moment. Right is what they buy then, among the ten that most customers of the small shop bought in so many days until then, with the bundle's best sellers of {build.POPULAR_DAYS} days behind them where these are fewer, as the gateway has it. 95% intervals over {sh.RESAMPLES:,} draws of each source's shops, from three shops on; the change of a row that is made of all is the mean of its sources'.", "",
                   *sellers_table(work), "", "A shop here is a small part of a large one, so an item of it sells less often than in a real shop of its size, whose best sellers may need fewer orders."])


if __name__ == "__main__":
    q = argparse.ArgumentParser(description="What the column from 50 partners does in small shops (D289).")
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
