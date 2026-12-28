"""Where a small shop's customers find more by a simple list than by recserve,
why, and which way mends it (docs/DECISIONS.md, D343 and D344).

usage: small_lists.py cut WORK SET...
       small_lists.py why WORK OUT [--jobs N]
       small_lists.py draw READ [--jobs N]
       small_lists.py luck|choose READ WORK OUT [--jobs N]
       small_lists.py check WORK READ OUT [--jobs N]
       small_lists.py bound READ OUT [--jobs N]
       small_lists.py recount WORK READ OUT [--jobs N]

cut takes the orders of SET, `marketplace` or `megamarket`, from where they are
published and cuts the small shops that candidate.py cut for 0.6.0, by its own
code. why asks 0.6.0 for the own customers of these shops and sets each right
item beside a simple list: beside the best sellers, of the days that find most
in the 28 days before, without `own`, and beside list a of own_lists.py with
`own` "auto". It says where recserve loses an item that the simple list shows,
and which feature puts it so low, and how well each feature, the general weights and
those of 0.6.0 order the items that are bought. It counts no list but these, and
its counts are the run's, or it ends. Last it says how many shops it takes to see
a loss of 5%, by the scatter of the run.

draw, luck, choose and check are D344's and D346's. READ is the WORK of
own_auto.py, whose lines has run. draw cuts SHOPS from the shops that were read
and keeps how many teach each and what others buy of it. luck says how often the
rule refuses a way that is as good as the best list, by the scatter of the judged
run. choose asks every way, beside the simple lists, for those of SHOPS that the
split takes and for the judged ones that cut and why left in WORK, own customers
and others, and applies the rule to both parts. check asks the two ways that it
took, and today's, for new shops of both marketplaces, of customers whom cut left.

bound and recount are D353's. bound says in which shops own items may stand
first, by shops that are made of those sources, whose customers lose what they
bought again until hardly anybody does, and of three categories of Amazon, whose files
are in READ/data. recount writes the table of check with that bound, from what
check counted. None of what WORK and READ hold enters the
repository. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import bisect
import contextlib
import functools
import gzip
import json
import multiprocessing
import os
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import candidate as c
import own_auto as oa
import own_lists as ol
import partners as p
import shape
import short_histories as sh
import small_column as sc
import small_shops as ss
import together

import numpy as np
from scipy.stats import norm

SETS, GROUPS = tuple(c.SMALL), c.GROUPS
SOME = sc.set_of((build.PARTNERS,))
WAY = SOME.ways[sc.column(build.PARTNERS)]  # the ranker of 0.6.0
FEATURES = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES, build.PARTNER_SUM]
OWN_FEATURES = [*FEATURES[:-1], "times bought", "bought again"]
TEACH = (0, 1, 2, 3, 5, 10, 20, 50)  # requests that teach the ranker, where a row of the table begins
OURS = f"{c.OURS}, {build.PARTNERS} partners"  # as the record names 0.6.0's lists
RECORD = sh.ROOT / "bench-results/candidate-060/small.json.gz"


# What 0.6.0 has of a small shop


def lessons(b):
    """What teaches the shop b as build.py has it: by customer the requests that teach the ranker, (features, whether each candidate was bought), and of every customer with a history who bought in the newest file what build.own_weights reads."""
    history, share = together.timed(b.train, b.ix), build.bought_again(b.train, b.ix)
    begin, wanted = {}, defaultdict(set)
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted[u].add(b.ix[i])
    columns, asked, queries = WAY.columns(p.names(SOME.tables, SOME.reading)), [], {}
    for q in p.lessons_of(b.side(b.older, b.train, SOME), sorted(wanted.keys() & {u for u, *_ in b.train}), history, {u: {"moment": t} for u, t in begin.items()}, wanted, {"": WAY}):
        if len(queries) == build.MOST:
            break
        at = WAY.rows(q.bits)
        x, y = q.x[at][:, columns], q.y[at]
        if len(q.own_x):  # a customer whose history is older than the retention teaches the ranker alone
            asked.append((x, y, q.ids[at], None, q.wanted, sc.with_share(np.unique(history(*q.key)[0]), q.own_x, share), q.own_y))
        if y.any() and not y.all():
            queries[q.key] = x, y
    return [q for _, q in sorted(queries.items())], asked


def requests(b, rows, users, T):
    """Of each of users with a history in the retention by the rows before T, by their place, the candidates of a request at T and their features, and the own items and what their weights read. The others get the best sellers."""
    history, share, columns = together.timed(rows, b.ix), build.bought_again(b.known, b.ix), WAY.columns(p.names(SOME.tables, SOME.reading))
    past = [(r, h, t) for r, u in enumerate(users) for h, t in [history(u, T)[:2]] if len(h)]
    for (r, h, _), (ids, bits, x, mine, own_x) in zip(past, b.side(b.every, b.known, SOME, None, sc.Served).ask([(h, T, t) for _, h, t in past])):
        at, times = WAY.rows(bits), np.log1p(np.bincount(np.searchsorted(mine, h)))
        yield r, ids[at], x[at][:, columns], mine, sc.with_share(mine, np.column_stack([own_x, times]).astype(np.float32), share)


# Why


ALONE = [*FEATURES, "the general weights", "0.6.0's"]  # what orders the candidates in the table of below
OWN_ALONE = [*OWN_FEATURES, "the latest purchase", "the general weights", "0.6.0's"]  # and a customer's own items


def below(columns, right):
    """Of each row that is right how many of a request's other rows stand below it, as a share, by each of columns; an equal is half below."""
    return np.array([((columns < x).sum(0) + (columns == x).sum(0) / 2 - .5) / (len(columns) - 1) for x in columns[right]]).reshape(-1, columns.shape[1])


def why_of(to):
    """Keeps of a small shop of the judged run its right items, those without own and those with "auto" that either list shows."""
    out = to / "why.npz"
    T, export, who = c.given(to)
    if out.exists() or "inside" not in who:
        return
    users, theirs = who["inside"]
    build.SEED = int(to.name.split("-")[1]) + 1
    b = sc.Shop(export)
    queries, taught = lessons(b)
    n, trees = len(FEATURES), len(queries) >= build.LEAST
    graph, _ = build.train_ranker(queries, n, trees)
    own, score = build.own_weights(taught, build.unseen_scores(taught, n, trees), build.OWN_GENERAL), p.scorer(graph)
    weights = np.zeros(n) if trees else score(np.eye(n, dtype=np.float32)) - score(np.zeros((1, n), np.float32))
    before, asked = [r for r in theirs if r[2] < T], ol.Asked(theirs, T)
    earlier = ol.Asked(before, T - c.SPAN)
    (days,), _ = ol.windows(lambda d: [c.counted(earlier, ol.bestsellers(before, T - c.SPAN, earlier, d)).sum() if earlier.users else 0])
    new, old, alone, own_alone, latest = [], [], [], [], {(u, b.ix[i]): t for u, i, t in sorted(before, key=lambda r: r[2])}
    best_of, a_of = ol.bestsellers(before, T, asked, days), ol.Own(theirs, T).lists("a", users)
    for r, ids, x, mine, own_x in requests(b, before, users, T):
        u, best, a = users[r], best_of[r], a_of[r]
        wanted, s = {b.ix[i] for i in asked.bought[u] if i in b.ix}, score(x) if len(ids) else np.zeros(0)
        order, ten, best, a = ids[np.lexsort((ids, -s))].tolist(), {i for i in p.ten(s, ids) if i}, {b.ix[i] for i in best}, {b.ix[i] for i in a}
        had = {b.ix[i] for i in asked.had[u]}  # some of them more than the 500 lines ago that a gateway reads
        for i in sorted(wanted - had):
            apart = x[order and ids == i][0] - x[np.isin(ids, list(ten))].mean(0) if i in order and ten else np.full(n, np.nan)
            new.append((i in best, i in ten, order.index(i) + 1 if i in order else 0, *apart * weights))
        mark = build.own_scores(own, own_x)
        if len(ids) > 1:
            alone.append(below(np.column_stack([x, x @ build.GENERAL, s]), np.isin(ids, list(wanted))))
        if len(mine) > sh.K:
            own_alone.append(below(np.column_stack([own_x, [latest[u, i] for i in mine.tolist()], own_x @ build.OWN_GENERAL, mark]), np.isin(mine, list(wanted))))
        first, auto = mine[np.lexsort((mine, -mark))].tolist(), {i for i in p.ten(np.append(s, mark), np.append(ids, mine)) if i}
        old += [(i in a, i in auto, i in had, first.index(i) + 1 if i in first else 0, len(had)) for i in sorted(wanted & (a | auto))]
    by = np.array([bool(q[-1].any()) for q in taught])
    together.save(out, again=int(by.sum()), teach=len(queries), requests=len(users), orders=len({(u, t) for u, _, t in export}), lines=len(export), items=len(b.ix), many=sum(len(asked.had[u]) > sh.K for u in users),
                  own_rows=sum(len(q[-1]) for q in taught), own_again=sum(int(q[-1].sum()) for q in taught), new=np.array(new, float).reshape(-1, 3 + n), old=np.array(old, float).reshape(-1, 5),
                  alone=np.concatenate([np.zeros((0, len(ALONE))), *alone]), own_alone=np.concatenate([np.zeros((0, len(OWN_ALONE))), *own_alone]))


class Kept:
    """What why_of kept of a shop."""

    def __init__(self, path):
        with np.load(path) as f:
            for k in f.files:
                setattr(self, k, f[k] if f[k].ndim else f[k].item())
        self.set, self.group = path.parts[-3], ss.group_of(self.again)


def held(cells):
    """Ends the run unless the right items of every cell, own and new, are those that candidate.py counted."""
    lists = ("without own/the best sellers", f"without own/{OURS}", "own auto/list a", f"own auto/{OURS}")
    theirs = defaultdict(int)
    for x in c.read_part(RECORD)["small"]:
        for key in lists:
            theirs[x["set"], x["group"], key] += np.array(x["who"]["inside"][key][:2]) if "inside" in x["who"] else 0
    for cell, some in cells.items():
        new, old = (np.concatenate([getattr(x, k) for x in some]) for k in ("new", "old"))
        for key, had, right in zip(lists, (0, 0, *(old[:, 2] for _ in "ab")), (*new[:, :2].T, *old[:, :2].T)):
            ours = [(right * had).sum(), (right * (1 - had)).sum()]
            if ours[1] != theirs[*cell, key][1] or key.startswith("own") and ours[0] != theirs[*cell, key][0]:
                sys.exit(f"{cell}, {key}: {ours} right items, and the run had {theirs[*cell, key]}")


def shops_for(loss=.05, sure=2.8):
    """The rows of the table of recserve over each simple list, with the interval over draws of the judged shops, and of how many shops it takes for a true loss of so much to give an interval below 0 four times in five: sure standard errors, whose square goes down as the number of shops goes up."""
    rng, rows, shops = np.random.default_rng(sh.SEED), [], c.read_part(RECORD)["small"]
    for how, one, others, kinds in (("without `own`", "without own", ("the best sellers", "the simple way"), slice(1, 2)), ("`own` \"auto\"", "own auto", ("list a",), slice(2))):
        for name in SETS:
            for group in GROUPS:
                some = [x["who"]["inside"] for x in shops if (x["set"], x["group"]) == (name, group) and "inside" in x["who"]]
                for other in others:
                    x = np.array([[sum(z[f"{one}/{k}"][kinds]) for k in (other, OURS)] for z in some])
                    y = x[rng.integers(0, len(x), (sh.RESAMPLES, len(x)))].sum(1)
                    over = y[:, 1] / y[:, 0]
                    off, change = over.std(), (x[:, 1].sum() / x[:, 0].sum() - 1, *np.percentile(over - 1, [2.5, 97.5]))
                    rows.append(f"| {how} | {name} | {group} | {other} | {len(x)} | {x[:, 0].sum():,.0f} | {x[:, 1].sum():,.0f} | {c.finer(change)} | {sure * off:.1%} | {len(x) * (sure * off / loss) ** 2:,.0f} |")
    return rows


def most(parts, names):
    """The three features that of most items are the one that sets them back most, with the share of the items."""
    return ", ".join(f"{names[k]} {n / len(parts):.0%}" for k, n in Counter(parts.argmin(1).tolist()).most_common(3))


def why(work, out):
    cells = defaultdict(list)
    for path in sorted(work.glob("small/*/*/why.npz")):
        x = Kept(path)
        cells[x.set, x.group].append(x)
    cells = {cell: cells[cell] for cell in ((name, group) for name in SETS for group in GROUPS)}
    held(cells)
    first, second, last = [], [], []
    for (name, group), some in cells.items():
        new, old, start = np.concatenate([x.new for x in some]), np.concatenate([x.old for x in some]), f"| {name} | {group} | "
        best, ours, place = new[:, 0] > 0, new[:, 1] > 0, new[:, 2]
        lost, one = best & ~ours, best & ~ours & (place > 0) & new[:, 3:].any(1)
        first.append(start + f"{len(some)} | {np.median([x.lines for x in some]):,.0f} | {np.median([x.items for x in some]):,.0f} | {sum(x.requests for x in some):,} | {best.sum():,} | {ours.sum():,} | {(best & ours).sum():,} | {(lost & (place == 0)).sum()} | {(lost & (place > 0)).sum():,} | {np.median(place[lost & (place > 0)]):.0f} | {most(new[one, 3:], FEATURES)} |")
        a, auto, own, many = *(old[:, :3] > 0).T, old[:, 4] > sh.K
        order, won = own & a & ~auto & (old[:, 3] > sh.K), own & auto & ~a
        last.append(start + f"{sum(x.many for x in some) / sum(x.requests for x in some):.0%} | " + " | ".join(f"{(k & own & ~many).sum():,} | {(k & own & many).sum():,} | {(k & ~own).sum():,}" for k in (a, auto)) + f" | {order.sum():,} | {(own & a & ~auto & ~order).sum()} | {won.sum():,} | {np.median([x.own_rows for x in some]):.0f} | {np.median([x.own_again for x in some]):.0f} |")
    def ordered(key, names):
        """The table of what stands below a right item, by each of names."""
        means = {cell: np.concatenate([getattr(x, key) for x in some]).mean(0) for cell, some in cells.items()}
        return ["| | " + " | ".join(f"{name}, {group}" for name, group in cells) + " |", "|---|" + "---:|" * len(cells), *(f"| {name} | " + " | ".join(f"{x[k]:.1%}" for x in means.values()) + " |" for k, name in enumerate(names))]
    for lo, hi in zip(TEACH, (*TEACH[1:], 10**9)):
        row = f"| {lo if hi == lo + 1 else f'{lo} or more' if hi == 10**9 else f'{lo} to {hi - 1}'} |"
        for name in SETS:
            some = [x for (s, _), shops in cells.items() if s == name for x in shops if lo <= x.teach < hi]
            a, b = sum((x.new[:, :2].sum(0) for x in some), np.zeros(2))
            row += f" {len(some)} | {a:,.0f} | {b:,.0f} | " + (f"{b / a - 1:+.0%}" if a else "") + " |"
        second.append(row)
    head = "| orders of | who bought an own item again | "
    sh.write(out, ["# Where small shops lose to a simple list", "", f"`small_lists.py why` at {sh.head()}: the small shops of 0.6.0's judged run ([confirm.md](../candidate-060/confirm.md)), cut again from the same files by the same program, and 0.6.0's lists for their own customers. The counts are those of the run. No list but 0.6.0's and the two simple ones is counted.", "",
                   "## New items, without `own`", "", "Right new items of ten by the best sellers, of the days that found most in the 28 days before, and by recserve. Of the items that the best sellers have and recserve has not: how many are no candidate, how many are one and ranked below the tenth, and their median place. Last, which feature sets such a candidate back most against the mean of the ten shown, by the shop's weights, and of how many it is the one.", "",
                   head + "shops | lines, at the median | items | requests | best sellers | recserve | both | lost, no candidate | lost, ranked too low | their place | set back most by |", "|---|---|" + "---:|" * 10 + "---|", *first, "",
                   "By how many requests teach the ranker, right new items by either:", "", "| requests that teach |" + "".join(f" {name}: shops | best sellers | recserve | change |" for name in SETS), "|---|" + "---:|" * 8, *second, "",
                   "How well each feature by itself orders the candidates: how many of a request's other candidates stand below one that is bought, where chance has 50%. Then the same by the general weights and by 0.6.0's, which the shop's own requests have moved.", "", *ordered("alone", ALONE), "",
                   "## With `own` \"auto\", beside list a", "", "Right items of list a (times bought, ties by current sales, then best sellers) and of recserve: own items of customers with ten or fewer, own items of those with more, new items. Of the own items that list a alone shows: how many stand below ten other own items, and how many below a new one. Then the own items that recserve alone shows. The last two columns are of what teaches the shop's weights, at the median shop: the own items, and those bought again.", "",
                   head + "customers with more than ten | list a: ten or fewer | more | new | recserve: ten or fewer | more | new | lost by their order | lost to a new item | won | own items that teach | bought again |", "|---|---|" + "---:|" * 12, *last, "",
                   "How well each number by itself orders the own items of a customer with more than ten: how many of the others stand below one that is bought again. The latest purchase is no feature.", "", *ordered("own_alone", OWN_ALONE), "",
                   "## What the judged shops show, and how many show a loss of 5%", "", f"Right items of recserve over each list's at each marketplace by itself, with 95% intervals over {sh.RESAMPLES:,} draws of its shops. Then from what size on a true loss gives an interval below 0 four times in five, with as many shops as were judged, and with how many a loss of 5% does.", "",
                   "| | orders of | who bought an own item again | against | shops judged | its right items | recserve's | recserve over it | the loss that they show | shops for 5% |", "|---|---|---|---|---:|---:|---:|---|---:|---:|", *shops_for()])


# Ways (D344)


SIZES = {"electronics": (400, 800, 1600), "cosmetics": (400, 800, 1600), "uci": (25, 50, 100), "X5": (25, 50, 100)}  # customers of the shops that are cut beside those of D290
SHOPS = sorted({shop for some in sc.FROM.values() for shop in some}) + [(f"X5-{k % len(oa.X5)}" if source == "X5" else source, n, k) for source, sizes in SIZES.items() for n in sizes for k in range(1000, 1060)]
OWN_BELOW, NEW_BELOW = (10, 50), (5, 10)  # customers who teach and bought an own item again, and requests that teach the ranker, below which a way acts
TEACHERS = 100  # requests of other customers that a shop teaches the weights of small shops by, at the most


def buying(b, users, rows, T):
    """What users of the shop b buy in the 28 days from T, as requests that teach: of each its candidates' features and which are bought, up to TEACHERS that say something, and of the same customers the own items' numbers and which are bought again."""
    asked, teach, own = ol.Asked(rows, T), [], []
    for r, ids, x, mine, own_x in requests(b, [q for q in rows if q[2] < T], users, T):
        wanted = [b.ix[i] for i in asked.bought[users[r]] if i in b.ix]
        own.append((own_x, np.isin(mine, wanted)))
        if (y := np.isin(ids, wanted)).any() and not y.all():
            teach.append((x, y))
            if len(teach) == TEACHERS:
                break
    return teach, own


def drawn(a):
    """Keeps of a small shop of SHOPS how many teach it, whether the split takes it, and what others buy of it. One where 50 or more bought an own item again is left out, since no way acts there."""
    name, n, k, work = a
    out = work / "small-lists" / name / f"{n}-{k}.npz"
    if out.exists() or (shop := ss.shop_of(name, n, k, work, ss.case_kept)) is None:
        return
    _, T, export, who = shop
    if shape.teachers(export)[1] >= OWN_BELOW[-1]:
        return
    build.SEED = k + 1
    b = sc.Shop(export)
    if not {u for u, *_ in b.labels} & {u for u, *_ in b.train}:
        return  # nobody teaches, and the split refuses it
    queries, taught = lessons(b)
    teach, own = buying(b, *who["asked"], T)
    together.save(out, again=build.own_again(taught), teach=len(queries), let_in=ss.known_customers(export) >= build.GOLDEN_CASES, own_customers=len(who.get("inside", ((),))[0]),
                  x=np.concatenate([np.zeros((0, len(FEATURES)), np.float32), *(x for x, _ in teach)]), y=np.concatenate([np.zeros(0, bool), *(y for _, y in teach)]), sizes=np.array([len(y) for _, y in teach], int),
                  own_x=np.concatenate([np.zeros((0, len(OWN_FEATURES)), np.float32), *(x for x, _ in own)]), own_y=np.concatenate([np.zeros(0, bool), *(y for _, y in own)]))


PLACES = {"own": ("own auto", ("list a", "list b", "list c", "BM25"), OWN_BELOW, .01), "new": ("without own", ("the best sellers", "the simple way", "BM25"), NEW_BELOW, .02)}  # how a place is asked for, the simple lists there, the borders, and from what size on a certain loss refuses a way
PARTS = {"read": "the mean of those read before", "judged": "the mean of the two marketplaces"}  # of the choice (D346), and what its groups' means are called; the check has the second alone
LUCK, LEAST = .1, 30  # how often luck alone may refuse a way, and the shops of a cell that can
RUNS, DRAWS = 1000, 2000


def cells_of(shops, place, border, least=LEAST, acting=False):
    """{(source, group): its shops} for the cells of least shops or more in which a way of a place with a border changes a list, by group and source; with acting only the shops in which it acts are in them, and count."""
    cells, by = defaultdict(list), "again" if place == "own" else "teach"
    for source, group, x in shops:
        if not acting or x[by] < border:
            cells[source, group].append(x)
    order = [ss.group_of(lo) for lo, _ in ss.GROUPS]
    return {cell: cells[cell] for cell in sorted(cells, key=lambda cell: (part(cell[0]), order.index(cell[1]), cell[0])) if len(cells[cell]) >= least and any(x[by] < border for x in cells[cell])}


def part(source):
    return "judged" if source in SETS else "read"


def groups(cells):
    """The groups of each part of the choice that cells have."""
    return list(dict.fromkeys((part(source), group) for source, group in cells))


def compared(place, beside, cells):
    """How many changes the rule looks at: for own customers over each simple list in each cell of beside and at the means of its groups, and there for own items the new ones over list a's; and over today's, for own customers and for others, in each of cells and at the means."""
    return ((len(beside) + len(groups(beside))) * len(PLACES[place][1]) + len(groups(beside)) * (place == "own") + 2 * (len(cells) + len(groups(cells)))) or 1  # none where a way acts nowhere


def refused_by_luck(place, beside, cells, stand_in, rng):
    """How often, of RUNS, a way is refused that is exactly as good as the best simple list and as today's, by 95% intervals and by those that share LUCK among the changes compared. beside and cells are {(source, group): number of shops}, and stand_in says which marketplace's judged shops of a group stand for a cell's. A way scatters about a list as 0.6.0's lists do, and about today's as they do about 0.5.0's."""
    how, lists, _, least = PLACES[place]
    kinds, m = slice(2) if place == "own" else slice(1, 2), len(lists)
    keys = [("inside", OURS, kinds), *(("inside", k, kinds) for k in lists), ("inside", c.THEIRS, kinds), ("asked", OURS, kinds), ("asked", c.THEIRS, kinds), ("inside", OURS, slice(1, 2)), ("inside", lists[0], slice(1, 2))]
    upper, refused, means = (97.5, 100 * (1 - LUCK / compared(place, beside, cells))), np.zeros((2, RUNS), bool), defaultdict(list)

    def look(change, drawn_, sizes):
        for k, at in enumerate(upper):
            refused[k] |= ((np.percentile(drawn_, at, axis=1) < 0) & (change[:, 0] <= np.negative(sizes))).any(1)
    for (source, group), n in cells.items():
        some = [x["who"] for x in c.read_part(RECORD)["small"] if (x["set"], x["group"]) == (stand_in(source), "1 to 9" if group == "0" else group)]
        x = np.array([[sum(who[w][f"{how}/{k}"][kind]) if w in who else 0 for w, k, kind in keys] for who in some], float)
        total, sample = x.sum(0), x[rng.integers(0, len(x), (RUNS, n))]
        # over each list by a way as good as the best of them, and the new items beside list a's; over today's by one as good as it, for own customers and for others
        lists_ = [*((0, j, total[1 : m + 1].max() / total[0]) for j in range(1, m + 1)), *[(m + 4, m + 5, total[m + 5] / total[m + 4])] * (place == "own")]
        today_ = [(0, m + 1, total[m + 1] / total[0]), (m + 2, m + 3, total[m + 3] / total[m + 2])]
        for what, shops_, fair in (("lists", sample[:, : beside.get((source, group), 0)], lists_), ("today", sample, today_)):
            if k := shops_.shape[1]:
                both = [np.stack([y[..., a] * f / np.maximum(y[..., b], 1) - 1 for a, b, f in fair], -1) for y in (shops_.sum(1)[:, None], rng.multinomial(k, np.full(k, 1 / k), DRAWS).astype(float) @ shops_)]
                means[what, part(source), group].append(both)
                look(*(y[..., : m] for y in both), least)
    for some in means.values():
        change, drawn_ = (np.mean(y, 0) for y in zip(*some))
        look(change, drawn_, [least] * min(m, change.shape[2]) + [.02] * (change.shape[2] - m))
    return refused.mean(1)


def shops_that_teach(read, work):
    """Of the shops that choose, those that draw kept and the judged ones, the source, the group and how many teach; of a judged one too how many shops of the check stand for it."""
    out = []
    for path in sorted((read / "small-lists").glob("*/*.npz")):
        with np.load(path) as f:
            if f["let_in"] and f["own_customers"]:
                out.append((ss.source_of(path.parent.name), ss.group_of(int(f["again"])), {"again": int(f["again"]), "teach": int(f["teach"])}))
    for path in sorted(work.glob("small/*/*/why.npz")):
        x, n = Kept(path), int(path.parent.name.split("-")[0])
        out.append((x.set, x.group, {"again": x.again, "teach": x.teach, "check": dict(CHECK[x.set]).get(n, 0) / dict(c.SMALL[x.set])[n]}))
    return out


def luck(read, work, out):
    rows, rng, shops = [], np.random.default_rng(sh.SEED), shops_that_teach(read, work)
    for place, (*_, borders, _) in PLACES.items():
        for border in borders:
            choosing = [{cell: len(some) for cell, some in cells_of(shops, place, border, acting=acting).items()} for acting in (True, False)]
            check = [{cell: n for cell, some in cells_of([x for x in shops if x[0] in SETS], place, border, 1, acting).items() if (n := round(sum(x["check"] for x in some))) >= LEAST} for acting in (True, False)]
            for title, (beside, cells), stand_ins in (("the choice, both parts", choosing, [lambda source, name=name: source if source in SETS else name for name in SETS]), ("the check", check, [lambda source: source])):
                found, changes_ = [refused_by_luck(place, beside, cells, stand_in, rng) for stand_in in stand_ins], compared(place, beside, cells)
                rows.append(f"| {place} items, below {border} | {title} | " + ", ".join(f"{source} {group}: {beside.get((source, group), 0):,} of {n:,}" for (source, group), n in cells.items()) + f" | {changes_} | " + " | ".join(" and ".join(f"{x[k]:.1%}" for x in found) for k in (0, 1)) + f" | {100 * (1 - 2 * LUCK / changes_):.1f}% |")
    sh.write(out, ["# How often luck alone refuses a way, by the rule of both parts", "", f"`small_lists.py luck` at {sh.head()}, for D346. A way that is exactly as good as the best simple list and as today's, in {RUNS:,} draws of as many shops as the choice and the check have, from the judged shops of 0.6.0's run. It is refused where the interval of its change lies wholly below 0 and the change is -1% or less with `own` \"auto\", -2% or less for new items: for own customers over each simple list, in the shops in which the way acts, and over today's in all of them, for others over today's, in each cell of {LEAST} shops or more and at the mean of each group, and for the new items with \"auto\" over list a's at the means.", "",
                   "For the sources that were read before each marketplace's judged shops stand in turn, `marketplace`'s figure first. [luck.md](luck.md) has the rule of D344.", "", "| the way acts on | in | shops in which it acts, of each cell's | changes compared | refused, by 95% intervals | by intervals that share a tenth among the changes | these have |", "|---|---|---|---:|---:|---:|---:|", *rows])


TODAY, ORDER, PLACED, SMALL = "today's", "the simple list's order", "the simple list's order, placed by today's line", "the weights of small shops"
WAYS = {"own": (ORDER, PLACED, SMALL), "new": (ORDER, SMALL)}  # the one with the least code first
WINDOW, TIMES = FEATURES.index("window_count"), OWN_FEATURES.index("times bought")


def named(way):
    return way if way == TODAY else f"{way[0]}, below {way[1]}"


def learned(work):
    """{(place, border): {source: the weights that its shops below the border teach}}, of sources with three of them or more."""
    out = defaultdict(dict)
    for source in SIZES:
        files = [np.load(path) for path in sorted((work / "small-lists").glob(f"{source}*/*.npz"))]
        for place, borders in (("own", OWN_BELOW), ("new", NEW_BELOW)):
            for below in borders:
                some = [f for f in files if f["again" if place == "own" else "teach"] < below]
                if len(some) < 3:
                    continue
                x, y = (np.concatenate([f[k] for f in some]) for k in (("own_x", "own_y") if place == "own" else ("x", "y")))
                out[place, below][source] = build.fit_logistic(x, y)[0] if place == "own" else build.fit_linear(x.astype(np.float64), y, np.concatenate([f["sizes"] for f in some]), np.array(build.GENERAL))
    return dict(out)


def rankers(queries, rows):
    """{way: its ranker} for a shop that the requests queries teach: today's, and those of the ways that act. rows is {border: the weights of small shops}."""
    out = {TODAY: build.train_ranker(queries, len(FEATURES), False)[0]}
    order = np.array(build.GENERAL) / 100  # as a hundredth of itself it parts equals alone
    order[WINDOW] = 1
    for below, row in rows.items():
        if len(queries) < below:
            out |= {(ORDER, below): build.linear_ranker(order, 0), (SMALL, below): build.linear_ranker(row, 0)}
    return {way: p.scorer(graph) for way, graph in out.items()}


def first_row(general):
    """own.npy that puts own items before every new one, by the times bought and then the sales of 14 days; a hundredth of the weights general parts equals."""
    row = np.append(general / 100, 1000)
    row[[TIMES, WINDOW]] = 100, 1
    return row


def owns(way, score, taught, general, rows):
    """{way: its own.npy} beside the new items of the ranker way, as rankers gives them."""
    scores = build.unseen_scores(taught, len(FEATURES), False) if way == TODAY else [score(q[0]) if len(q[0]) else np.zeros(0, np.float32) for q in taught]
    out, first = {TODAY: build.own_weights(taught, scores, general)}, first_row(general)
    for below, row in rows.items():
        if build.own_again(taught) < below:
            with mock.patch.object(build, "PULL", 1e12):  # so that the lessons move no weight and lay the line alone
                out |= {(ORDER, below): first, (PLACED, below): build.own_weights(taught, scores, first[:-1] * general[TIMES] / 100), (SMALL, below): build.own_weights(taught, scores, row)}
    return out


def answers(b, users, rows, T, scorers, own):
    """{(how, way of new items, way of own ones): the ten items of each of users}, own a dict of owns' by the way of new items."""
    names = [None, *b.ix]
    stranger = [names[i] for i in b.state.best_sellers(T, sh.W, sh.K)]  # what a customer without an order in the retention gets
    out = {("without own", new, TODAY): [stranger] * len(users) for new in scorers} | {("own auto", new, w): [stranger] * len(users) for new in scorers for w in own[new]}
    for r, ids, x, mine, own_x in requests(b, [q for q in rows if q[2] < T], users, T):
        for new, score in scorers.items():
            marks = score(x) if len(ids) else np.zeros(0)
            out["without own", new, TODAY][r] = [names[i] for i in p.ten(marks, ids) if i]
            for way, w in own[new].items():
                out["own auto", new, way][r] = [names[i] for i in p.ten(np.append(marks, build.own_scores(w, own_x)), np.append(ids, mine)) if i]
    return out


def ask(b, who, T, general, rows, ways=None):
    """The right items of a small shop by every pair of ways, own ones and new, or by today's and the two of ways alone, for its own customers and for others, and by the simple lists for its own: {who/how/list: (own, new, 0, requests)}."""
    queries, taught = lessons(b)
    scorers = {way: score for way, score in rankers(queries, rows["new"]).items() if not ways or way in (TODAY, ways["new"])}
    own, out = {way: {k: w for k, w in owns(way, score, taught, general, rows["own"]).items() if not ways or k in (TODAY, ways["own"])} for way, score in scorers.items()}, {}
    for w, (users, theirs) in who.items():
        asked = ol.Asked(theirs, T)
        out |= {f"{w}/{how}/{named(new)}/{named(way)}": c.counted(asked, x) for (how, new, way), x in answers(b, asked.users, theirs, T, scorers, own).items()}
        if w == "inside":
            out |= {f"{w}/own auto/{k}": x for k, x in c.rivals(theirs, T, *c.tuned(theirs, T))[1].items()}
            with tempfile.TemporaryDirectory() as at:
                p.keep_case("shop", at := pathlib.Path(at), theirs, [T - c.SPAN, T])
                p.tried(("shop", 0, list(p.SETTINGS), None, at))
                p.simple(("shop", 0, None, at))
                right = c.found_new(theirs, T, "shop", at, c.chosen_new(theirs, [T - c.SPAN, T], "shop", at))[1]
            out |= {f"{w}/without own/{k}": np.column_stack([np.zeros(len(x)), x]) for k, x in right.items()}
    return {k: np.append(x.sum(0), [0, len(x)]) for k, x in out.items()} | {"again": build.own_again(taught), "teach": len(queries)}


def asked(a):
    """ask for a shop of SHOPS that the split takes and a way acts on. A source gets the weights of the others."""
    name, n, k, work, rows = a
    kept, out = (work / at / name / f"{n}-{k}.npz" for at in ("small-lists", "small-lists-asked"))
    if out.exists() or not kept.exists():
        return
    with np.load(kept) as f:
        if not f["let_in"] or not f["own_customers"]:
            return
    source = ss.source_of(name)
    _, T, export, who = ss.shop_of(name, n, k, work, ss.case_kept)
    build.SEED = k + 1
    others = {place: {below: np.mean([w for other, w in found.items() if other != source], 0) for (at, below), found in rows.items() if at == place} for place in PLACES}
    with contextlib.redirect_stdout(None):
        found = ask(sc.Shop(export), who, T, sc.others_of(source), others)
    together.save(out, orders=len({(u, t) for u, _, t in export}), **found)


def asked_judged(a):
    """ask for a judged shop in which a way acts. Its marketplace taught no weights, so it gets the mean of all that did, as an unread shop would."""
    to, work, weights = a
    out = work / "small-lists-judged" / to.parent.name / f"{to.name}.npz"
    T, export, who = c.given(to)
    if out.exists() or "inside" not in who or shape.teachers(export)[1] >= OWN_BELOW[-1]:
        return
    build.SEED = int(to.name.split("-")[1]) + 1
    with contextlib.redirect_stdout(None):
        found = ask(sc.Shop(export), who, T, np.array(build.OWN_GENERAL), mean_weights(weights))
    together.save(out, orders=len({(u, t) for u, _, t in export}), **found)


def mean_weights(weights):
    """{place: {border: the mean of the sources' weights}}."""
    return {place: {border: np.mean(list(found.values()), 0) for (at, border), found in weights.items() if at == place} for place in PLACES}


def right_of(x, w, how, new, own):
    """What a shop's customers find by a pair of ways; where a way does not act it is today's."""
    new, own = (named(way) if f"{w}/own auto/" + "/".join((named(way), TODAY) if first else (TODAY, named(way))) in x else TODAY for way, first in ((new, True), (own, False)))
    return x[f"{w}/{how}/{new}/{own if how == 'own auto' else TODAY}"]


def change_from(before, after):
    """The change from before to after, which is none where both have no right item."""
    return np.where((after == 0) & (before == 0), 0., after / np.maximum(before, 1) - 1)


def drawn_over(cells, after, before, kinds):
    """{cell or group's mean: the change from the right items of before to those of after, and the same in each of RESAMPLES draws of a cell's shops}. after and before give a shop's right items of kinds."""
    rng, out = np.random.default_rng(sh.SEED), {}
    for cell, some in cells.items():
        x = np.array([[f(y)[kinds].sum() for f in (after, before)] for y in some], float)
        all_ = rng.multinomial(len(x), np.full(len(x), 1 / len(x)), sh.RESAMPLES) @ x
        out[cell] = change_from(*x.sum(0)[::-1]), change_from(*all_.T[::-1])
    return out | {(PARTS[p], group): tuple(np.mean(y, 0) for y in zip(*(out[cell] for cell in cells if (part(cell[0]), cell[1]) == (p, group)))) for p, group in groups(cells)}


def changes(cells, after, before, kinds, share=.025):
    """{cell or group's mean: the change with its 95% interval, and the upper end that leaves out share of the draws}."""
    return {cell: (change, *np.percentile(some, [2.5, 97.5, 100 * (1 - share)])) for cell, (change, some) in drawn_over(cells, after, before, kinds).items()}


def ahead(cells, after, before, kinds):
    """The change at the mean of the groups, each group of each part alike, with its 95% interval."""
    found = [x for cell, x in drawn_over(cells, after, before, kinds).items() if cell not in cells]
    return np.mean([x for x, _ in found]), *np.percentile(np.mean([some for _, some in found], 0), [2.5, 97.5])


def judged(cells, beside, place, new, own, certain=()):
    """What the rule looks at for a pair of ways at a place, {what: changes}, and what refuses it, a cell of certain without a certain gain too. In the cells of beside, whose shops are those in which the way acts, it stands beside the simple lists, and in all of cells beside today's."""
    how, lists, _, least = PLACES[place]
    kinds, share = slice(2) if place == "own" else slice(1, 2), LUCK / compared(place, beside, cells)

    def by(w, *pair):
        return lambda x: right_of(x, w, how, *pair)
    seen = {("over " + k, least): changes(beside, by("inside", new, own), lambda x, k=k: x[f"inside/{how}/{k}"], kinds, share) for k in lists}
    seen |= {(title, least): changes(cells, by(w, new, own), by(w, TODAY, TODAY), kinds, share) for w, title in (("inside", "over today's"), ("asked", "over today's, others"))}
    if place == "own":
        found = changes(beside, by("inside", new, own), lambda x: x["inside/own auto/list a"], slice(1, 2), share)
        seen["new items over list a's", .02] = {cell: x for cell, x in found.items() if cell not in beside}
    why = [f"{what}, {', '.join(cell)}: {x[0]:+.1%}" for (what, size), some in seen.items() for cell, x in some.items() if x[3] < 0 and x[0] <= -size]
    for mean in PARTS.values():
        if (gain := seen["over today's", least].get((mean, "1 to 9"))) and gain[0] <= 0:
            why.append(f"no gain over today's, {mean}, 1 to 9: {gain[0]:+.1%}")
    for cell in certain:
        if (gain := seen["over today's", least].get(cell, (0, 0)))[1] <= 0:
            why.append(f"no certain gain over today's, {', '.join(cell)}: {gain[0]:+.1%}")
    return {what: some for (what, _), some in seen.items()}, why


def pair_of(place, way):
    """The pair of ways, that of new items first, by which a way of a place is judged alone."""
    return (TODAY, way) if place == "own" else (way, TODAY)


def taken(place, found, shops):
    """The way that the rule takes, or None. found is {way: (seen, why)}: of each kind the border that finds more, then none that another is ahead of for certain, and of those left for own items the one that loses fewer new ones, for new items the one with less code."""
    how, _, borders, _ = PLACES[place]
    kinds, wide, best = slice(2) if place == "own" else slice(1, 2), cells_of(shops, place, max(borders)), []

    def over(way, other, kinds=kinds):
        return ahead(wide, *(lambda x, y=y: right_of(x, "inside", how, *pair_of(place, y)) for y in (way, other)), kinds)
    for name in WAYS[place]:
        if some := [way for way, (_, why) in found.items() if way[0] == name and not why]:
            best.append(max(some, key=lambda way: over(way, TODAY)[0]))
    left = [way for way in best if not any(over(other, way)[1] > 0 for other in best if other != way)]
    if place == "own" and left:
        return max(left, key=lambda way: over(way, TODAY, slice(1, 2))[0])
    return left[0] if left else None


def table_of(seen, cells, beside, place, new_lost):
    """The table of what judged saw, a row for each cell and each group's mean. The loss that a row shows is that beside the first simple list which its interval says four times in five."""
    first, text = "over " + PLACES[place][1][0], []
    sure = norm.ppf(1 - LUCK / compared(place, beside, cells)) + norm.ppf(.8)
    for cell in seen["over today's"]:
        some, (_, lo, hi, _) = cells.get(cell), seen[first].get(cell, (np.nan,) * 4)
        text.append(f"| {cell[0]} | {cell[1]} | " + (f"{len(beside.get(cell, ())):,} of {len(some):,} | {sum(x['inside/own auto/list a'][3] for x in some):,.0f}" if some else " | ") + " | " + " | ".join(oa.span(x[cell][:3]) if cell in x else "" for x in seen.values()) + (f" | {new_lost[cell][0]:+.1%}" if new_lost else "") + f" | {(hi - lo) / 2 / norm.ppf(.975) * sure:.1%} |".replace("nan%", ""))
    return ["| source | who bought an own item again | shops in which it acts, if 30 or more | requests | " + " | ".join(seen) + (" | new items over today's" if new_lost else "") + f" | shows a loss {first} from |", "|---|---|---:|---:|" + "---|" * len(seen) + "---:|" * (1 + bool(new_lost)), *text]


def told(cells, beside, place, new, own, certain=()):
    """What refuses a pair of ways, and the lines of a table that say it."""
    seen, why = judged(cells, beside, place, new, own, certain)
    lost = changes(cells, lambda x: right_of(x, "inside", "own auto", new, own), lambda x: right_of(x, "inside", "own auto", TODAY, TODAY), slice(1, 2)) if place == "own" else None
    m = compared(place, beside, cells)
    return why, [f"An upper end that leaves out {LUCK / m:.2%} of the draws decides, for {m} changes. " + ("**It passes.**" if not why else "**It is refused:** " + "; ".join(why) + "."), "", *table_of(seen, cells, beside, place, lost), ""]


def of_ten(shops, place, pairs):
    """The table of right items of ten, bought before + new, by each pair of ways and each simple list, for own customers."""
    how, lists, borders, _ = PLACES[place]
    cells = cells_of(shops, place, max(borders), 3)

    def text(some, f):
        total = sum(f(x) for x in some)
        return "{:.4f} + {:.4f}".format(*total[:2] / total[3]) if place == "own" else f"{total[1] / total[3]:.4f}"
    return ["| list | " + " | ".join(f"{source}, {group}: {len(some)} shops" for (source, group), some in cells.items()) + " |", "|---|" + "---:|" * len(cells),
            *(f"| {name} | " + " | ".join(text(some, lambda x: right_of(x, "inside", how, *pair)) for some in cells.values()) + " |" for name, pair in pairs.items()),
            *(f"| {k} | " + " | ".join(text(some, lambda x: x[f"inside/{how}/{k}"]) for some in cells.values()) + " |" for k in lists)]


def shops_asked(at):
    """The shops that asked and asked_judged kept: the source, the group and the right items of every list."""
    out = []
    for path in sorted(at.glob("*/*.npz")):
        with np.load(path) as f:
            if f.get("let_in", True):
                out.append((ss.source_of(path.parent.name), ss.group_of(int(f["again"])), {k: f[k] for k in f.files}))
    return out


def choose(read, work, out, weights):
    shops, text, took = shops_asked(read / "small-lists-asked") + shops_asked(work / "small-lists-judged"), [], {}
    for place, (how, lists, borders, least) in PLACES.items():
        found, tables = {}, []
        for way in ((name, border) for name in WAYS[place] for border in borders):
            why, lines_ = told(cells_of(shops, place, way[1]), cells_of(shops, place, way[1], acting=True), place, *pair_of(place, way))
            found[way] = None, why
            tables += [f"### {named(way)}", "", *lines_]
        took[place] = taken(place, found, shops)
        text += [f"## {'Own items, with `own` \"auto\"' if place == 'own' else 'New items, without `own`'}", "", f"By the rule: **{named(took[place]) if took[place] else 'no way passes, and today\'s stays'}**.", "", "Right items of ten for the shops' own customers" + (", bought before + new" if place == "own" else "") + ":", "",
                 *of_ten(shops, place, {named(way): pair_of(place, way) for way in (TODAY, *found)}), "", *tables]
    if all(took.values()):
        beside = cells_of(shops, "own", took["own"][1], acting=True)
        text += ["## Both ways together, with `own` \"auto\"", "", *told(cells_of(shops, "own", took["own"][1]) | cells_of(shops, "new", took["new"][1]), beside, "own", took["new"], took["own"])[1]]
    (read / "small-lists-asked/chosen.json").write_text(json.dumps({"ways": took, "weights": {f"{place} {border}": np.mean(list(some.values()), 0).tolist() for (place, border), some in weights.items()}}))
    sh.write(out, ["# Which way gives a small shop what the simple list gives: both parts of the choice", "", f"`small_lists.py choose` at {sh.head()}, by the rule of docs/DECISIONS.md, D346, on small shops of `uci`, `electronics`, `cosmetics` and X5, and on the judged shops of `marketplace` and `megamarket`. All had been read before. Every change is of right items of ten, with a 95% interval over {sh.RESAMPLES:,} draws of a cell's shops. A group's is the mean over its cells, for each part by itself. Beside the simple lists a cell has the shops in which the way acts, beside today's all of them. Today's is 0.6.0. The weights of small shops are those of [choice.md](choice.md); the marketplaces taught none of them.", "", *text[:-1]])


# The check


CHECK, SEED, OTHERS = {"marketplace": ((400, 300), (800, 100)), "megamarket": ((200, 1500), (800, 300))}, 61, 100  # customers of a shop, and how many shops of the size in each period; and how many others each is asked for
LAID = {}  # the lines and the shops of the set that is asked, which the workers have from the process that starts them


def lay(name, work):
    """Lays out the shops of the check: of each its name, the start of its period, its customers and the others whom it is asked for. The set's customers stand in the period in which candidate.cut puts them, and those whom it took for the judged shops are left out."""
    lines, starts = shape.whole_set(name, work / "data")
    users, judged_ = len(lines.users), sum(n * many for n, many in c.SMALL[name])
    part, laid = np.random.default_rng(60).permutation(users) % len(starts), []
    for at, T in enumerate(starts):
        k = (part[lines.u] == at) & (lines.t >= T - ba.EXPORT) & (lines.t < T + c.SPAN)
        before, after = (np.bincount(lines.u[k & when], minlength=users) > 0 for when in (lines.t < T, lines.t >= T))
        left = np.random.default_rng((60, at)).permutation(np.flatnonzero(before))[judged_:]
        left, taken = np.random.default_rng((SEED, at)).permutation(left), 0
        shops_ = [(n, j) for n, many in CHECK[name] for j in range(many)]
        rest = left[sum(n for n, _ in shops_) :]
        rest = rest[after[rest]]
        for n, j in shops_:
            laid.append((f"{n}-{j}-{at}", T, left[taken : taken + n], np.random.default_rng((SEED, at, n, j)).choice(rest, OTHERS, replace=False)))
            taken += n
        assert taken < len(left), f"{name}: {taken} customers are needed and {len(left)} are left"
    LAID.update(lines=lines, order=np.argsort(lines.u, kind="stable"), shops=laid)
    LAID["first"] = np.searchsorted(lines.u[LAID["order"]], np.arange(users + 1))


def raw(customers, T):
    """The lines of customers of the set that is laid out, of the three years before T and the 28 days from it."""
    lines, order, first = (LAID[k] for k in ("lines", "order", "first"))
    k = np.concatenate([order[first[u] : first[u + 1]] for u in customers])
    k = k[(lines.t[k] >= T - ba.EXPORT) & (lines.t[k] < T + c.SPAN)]
    return list(zip(lines.users[lines.u[k]].tolist(), lines.items[lines.i[k]].tolist(), lines.t[k].tolist()))


def checked(a):
    """ask for a shop of the check, by the two ways that were chosen and today's."""
    at, out, ways, weights = a
    name, T, mine, others = LAID["shops"][at]
    if (out := out / f"{name}.npz").exists():
        return

    (ours, code), (theirs, other) = ((c.shops.inputs(some, np.inf, 1), c.shops.codes(some, 1)) for some in (raw(mine, T), raw(others, T)))
    item = {new: i for i, new in other.items()}  # inputs names the items of each call anew, and the others' get the names that the shop has for them
    theirs = [(u, code.get(item[i], f"new-{item[i]}"), t) for u, i, t in theirs]
    export = [q for q in ours if q[2] < T]
    if ss.known_customers(export) < build.GOLDEN_CASES or not oa.customers_of(ours, T):  # the split refuses it, or nobody comes back to be asked
        return together.save(out, let_in=False)
    build.SEED = int(name.split("-")[1]) + 1
    who = {"asked": (sorted(LAID["lines"].users[others].tolist()), theirs), "inside": (oa.customers_of(ours, T), ours)}
    with contextlib.redirect_stdout(None):
        found = ask(sc.Shop(export), who, T, np.array(build.OWN_GENERAL), weights, ways)
    together.save(out, let_in=True, orders=len({(u, t) for u, _, t in export}), **found)


def check(work, read, out, jobs):
    chosen = json.loads((read / "small-lists-asked/chosen.json").read_text())
    ways = {place: tuple(way) for place, way in chosen["ways"].items()}  # both, or this ends here: with one alone there is another check to write
    weights = {place: {way[1]: np.array(chosen["weights"][f"{place} {way[1]}"])} for place, way in ways.items()}
    for name in SETS:
        kept = work / "small-lists-check" / name
        if not (kept / "done").exists():
            lay(name, work)
            with ProcessPoolExecutor(jobs, multiprocessing.get_context("fork")) as ex:
                list(ex.map(checked, [(at, kept, ways, weights) for at in range(len(LAID["shops"]))], chunksize=10))
            (kept / "done").touch()
    check_table(work, shops_asked(work / "small-lists-check"), ways, out)


def check_table(work, shops, ways, out, bounds=(), more=()):
    """Applies the rule of the check to the right items of shops, as check asked for them, or within the bounds that these lines tell, with more behind it."""
    (new, own), certain = (ways["new"], ways["own"]), [("megamarket", "1 to 9")]
    cells = {(place, acting): cells_of(shops, place, way[1], acting=acting) for place, way in ways.items() for acting in (True, False)}
    why, first = told(cells["new", False], cells["new", True], "new", new, TODAY, certain)
    beside = TODAY if why else new  # the own items' way stands beside today's ranker where the other fails
    why_own, second = told(cells["own", False] | ({} if why else cells["new", False]), cells["own", True], "own", beside, own, certain)
    why_alone, third = told(cells["new", False], {}, "own", new, TODAY) if why_own and not why else ([], [])
    goes = [named(new)] * (not why and not why_alone) + [named(own)] * (not why_own)
    if why_own and own[1] == 50 and all("10 to 49" in x for x in why_own):
        goes.append(named((own[0], 10)))  # with 1 to 9 it is the same list
    cut_ = {name: len(list((work / "small-lists-check" / name).glob("*.npz"))) for name in SETS}
    sh.write(out, ["# Which way gives a small shop what the simple list gives: the check", "", f"`small_lists.py {'recount' if bounds else 'check'}` at {sh.head()}, by the rule of docs/DECISIONS.md, D344 and D346, with both ways fixed: for own items {named(own)}, for new ones {named(new)}. The shops are new ones of `marketplace` and `megamarket`, of customers who stood in no judged shop of 0.6.0's run. Most of those who come back had been asked there as others all the same ([counts](check-bounds.md)). **It is no check on unread orders:** both marketplaces were judged for 0.6.0, D343 found the cause on them, the second part of the choice was made on them, and these shops share their weeks and their best sellers with the judged ones.", "",
                   *bounds, f"**By the rule {' and '.join(goes) + ' may go in' if goes else 'nothing goes in, and today\'s stays'}.**", "", "; ".join(f"`{name}`: {n:,} shops cut, {n - sum(x[0] == name for x in shops):,} of them refused by the split or without a customer who came back" for name, n in cut_.items()) + f". 95% intervals over {sh.RESAMPLES:,} draws of a cell's shops.", "",
                   "## New items, without `own`", "", *first, *of_ten(shops, "new", {TODAY: (TODAY, TODAY), named(new): (new, TODAY)}), "",
                   f"## With `own` \"auto\", the way of own items beside {'today\'s ranker' if why else 'the way of new ones'}", "", *second, *(["## With `own` \"auto\", the way of new items alone", "", *third] if third else []),
                   *of_ten(shops, "own", {TODAY: (TODAY, TODAY), "own items alone": (TODAY, own), "new items alone": (new, TODAY), "both": (new, own)}), *more])


# The bounds of the row for own items (D353)


CATEGORIES = ("Video_Games", "Musical_Instruments", "Baby_Products")  # which were read before, and where nobody has an item twice
SHARES = (0, .01, .02, .05)  # of those who teach how many buy an item again in the shops that are made, and the bounds that are tried
TEACHING, TOO_MANY, EACH = ((20, 49), (50, 99), (100, 249)), 250, 60  # customers who teach in the shops that are made, from how many on the row acts nowhere, and shops of a cell


@functools.lru_cache(2)
def orders_of(source, read):
    """The rows of a source and when its periods begin."""
    if source in CATEGORIES:
        rows, _, starts, _ = ba.of_category(read / "data", source)
        return rows, starts
    x = oa.case(source, read)
    return x.rows, x.starts


@functools.lru_cache(4)
def thinned(source, at, share, read):
    """A period of a source, and by customer who had bought before it their rows of the three years before and of the period, where only so many still buy an item again that they are share of the customers who would teach a bundle of the whole source. The others lose, over the whole time, every line of an item that they had bought before."""
    rows, starts = orders_of(source, read)
    T, of, first = starts[at % len(starts)], defaultdict(list), {}
    for u, i, t in rows:  # in time order
        if T - ba.EXPORT <= t < T + c.SPAN:
            of[u].append((u, i, t))
            first.setdefault((u, i), t)
    begins = ss.split_at([r for some in of.values() for r in some if r[2] < T])
    twice = {u for u, some in of.items() if any(t > first[u, i] for _, i, t in some)}
    teach = [u for u, some in of.items() if some[0][2] < begins and any(begins <= t < T for *_, t in some)]
    keep, rng = share * len(teach) / max(sum(u in twice for u in teach), 1), np.random.default_rng((353, at, round(100 * share)))
    again = {u for u in sorted(twice) if rng.random() < keep}
    return T, {u: [r for r in some if u in again or r[2] == first[u, r[1]]] for u, some in sorted(of.items()) if some[0][2] < T}


def made(a):
    """Cuts a shop of the thinned customers of a source in which so many teach as its cell says, and asks today's way for own items and the row, both beside the ranker that the shop has with the weights of small shops, and 0.6.0's, for its own customers and for others of those left."""
    source, share, (lo, hi), k, read, weights = a
    out = read / "small-lists-bounds" / source / f"{round(100 * share)}-{lo}-{k}.npz"
    if out.exists():
        return
    T, of = thinned(source, k, share, read)
    rng = np.random.default_rng((353, lo, k, round(100 * share)))
    customers, wanted = rng.permutation(list(of)).tolist(), int(rng.integers(lo, hi + 1))

    def export(n):
        return sorted((r for u in customers[:n] for r in of[u] if r[2] < T), key=lambda r: (r[2], r[0], r[1]))
    n = bisect.bisect_left(range(len(customers) // 2), wanted, lo=wanted, key=lambda n: shape.teachers(export(n))[0])
    rows = export(n)
    teach, again = shape.teachers(rows)
    if n >= len(customers) // 2 or not lo <= teach <= hi or again >= OWN_BELOW[-1] or ss.known_customers(rows) < build.GOLDEN_CASES:
        return  # the source has too few customers for such a shop, or the split refuses it
    ours, others = [r for u in customers[:n] for r in of[u]], [u for u in customers[n:] if of[u][-1][2] >= T][:OTHERS]
    build.SEED = k + 1
    b = sc.Shop(rows)
    queries, taught = lessons(b)
    new = (SMALL, NEW_BELOW[-1]) if len(queries) < NEW_BELOW[-1] else TODAY
    scorers = {way: score for way, score in rankers(queries, {NEW_BELOW[-1]: weights}).items() if way in (TODAY, new)}
    own = {way: owns(way, score, taught, sc.others_of(source), {OWN_BELOW[-1]: np.array(build.OWN_GENERAL)}) for way, score in scorers.items()}
    pairs, found = {"0.6.0": (TODAY, TODAY), "today's": (new, TODAY), "the row": (new, (ORDER, OWN_BELOW[-1]))}, {}
    for w, theirs in (("inside", ours), ("asked", [r for u in others for r in of[u]])):
        asked_ = ol.Asked(theirs, T)
        lists = answers(b, asked_.users, theirs, T, scorers, own)
        found |= {f"{w}/{name}": np.append(c.counted(asked_, lists["own auto", *pair]).sum(0), [0, len(asked_.users)]) for name, pair in pairs.items()}
    together.save(out, teach=len(taught), again=build.own_again(taught), **found)


def acts(x, share):
    """Whether the row acts in a shop by D353, given the bound by share."""
    return x["again"] < OWN_BELOW[-1] and x["teach"] < TOO_MANY and x["again"] + 1 >= share * x["teach"]


def bound(read, out):
    cells = defaultdict(list)
    for path in sorted((read / "small-lists-bounds").glob("*/*.npz")):
        share, lo, _ = map(int, path.stem.split("-"))
        with np.load(path) as f:
            cells[path.parent.name, f"{lo} to {dict(TEACHING)[lo]} teach, {share}%"].append({k: f[k] for k in f.files})
    cells = {cell: cells[cell] for cell in sorted(cells, key=lambda cell: (int(cell[1].split("teach, ")[1][:-1]), int(cell[1].split()[0]), cell[0])) if len(cells[cell]) >= LEAST}
    compared_ = 2 * (len(cells) + len(groups(cells)))
    found, why = {}, {}
    for share in SHARES:
        for w in ("inside", "asked"):
            found[share, w] = changes(cells, lambda x: x[f"{w}/the row" if acts(x, share) else f"{w}/today's"], lambda x: x[f"{w}/today's"], slice(2), LUCK / compared_)
        why[share] = [(x[0], f"{', '.join(cell)}{', others' * (w == 'asked')}: {oa.span(x[:3])}") for w in ("inside", "asked") for cell, x in found[share, w].items() if x[3] < 0 and x[0] <= -PLACES["own"][-1]]
    plain = {share: sum(x[2] < 0 and x[0] <= -PLACES["own"][-1] for w in ("inside", "asked") for x in found[share, w].values()) for share in SHARES}
    taken_ = next((share for share in SHARES if not why[share]), None)
    released = changes(cells, lambda x: x["inside/the row"], lambda x: x["inside/0.6.0"], slice(2))
    names, text = {share: f"from {share:.0%} on" if share else "no bound" for share in SHARES}, []
    for cell in found[0, "inside"]:
        some = cells.get(cell, ())
        text.append(f"| {cell[0]} | {cell[1]} | " + (f"{len(some)} | {np.median([x['again'] / x['teach'] for x in some]):.1%} | " + " | ".join(str(sum(acts(x, share) for x in some)) for share in SHARES) + " | " + " | ".join("{:.4f} + {:.4f}".format(*(total := sum(x[f'inside/{k}'] for x in some))[:2] / total[3]) for k in ("today's", "the row")) if some else " | " * (3 + len(SHARES))) + " | "
                    + " | ".join(oa.span(found[share, w][cell][:3]) for w in ("inside", "asked") for share in SHARES) + f" | {oa.span(released[cell][:3])} |")
    (read / "small-lists-bounds/chosen.json").write_text(json.dumps(taken_))
    sh.write(out, ["# In which shops own items may stand first", "", f"`small_lists.py bound` at {sh.head()}, by the rule of docs/DECISIONS.md, D353. **These shops are made:** cut from `uci`, `electronics` and `cosmetics`, whose customers lost what they bought again until 0% to 5% of those who teach ever buy an item again, and from three categories of Amazon, where nobody has an item twice. Right items of ten with `own` \"auto\", own items first in list a's order over today's way for own items, both beside the ranker with the weights of small shops. 95% intervals over {sh.RESAMPLES:,} draws of a cell's shops.", "",
                   f"**{'The row acts where (bought again + 1) is ' + (f'{taken_:.0%} or more of those who teach' if taken_ else 'any share of those who teach') if taken_ is not None else 'With every bound some cell loses for certain'}.** An upper end that leaves out {LUCK / compared_:.2%} of the draws decides, for {compared_} changes.", "",
                   *(f"- {names[share].capitalize()}: " + (f"{len(why[share])} losses for certain, the worst " + "; ".join(text_ for _, text_ in sorted(why[share])[:5]) if why[share] else "none for certain; the lowest " + "; ".join(f"{', '.join(cell)}{', others' * (w == 'asked')}: {oa.span(x[:3])}" for x, w, cell in sorted(((x, w, cell) for w in ("inside", "asked") for cell, x in found[share, w].items()), key=lambda y: y[0][0])[:3])) + f". By 95% intervals alone {plain[share]} of {compared_} lose 1% or more" for share in SHARES), "",
                   "| source | who teaches, and how many of them ever buy again | shops | bought again in the newest file, at the median | " + " | ".join(f"it acts in, {names[share]}" for share in SHARES) + " | today's | the row | " + " | ".join(f"{names[share]}{', others' * (w == 'asked')}" for w in ("inside", "asked") for share in SHARES) + " | the row over 0.6.0 |", "|---|---|---:|---:|" + "---:|" * (len(SHARES) + 2) + "---|" * (2 * len(SHARES) + 1), *text])


def many(a):
    """Of a shop of the check the customers with ten own items or more, whose lists hold nothing else: their right items by the row and by list a, and how many they are."""
    at, kept, out = a
    name, T, mine, _ = LAID["shops"][at]
    out /= f"{name}.npz"
    with np.load(kept / f"{name}.npz") as f:
        if out.exists() or not f["let_in"] or f["again"] >= OWN_BELOW[-1]:
            return
    ours = c.shops.inputs(raw(mine, T), np.inf, 1)
    before, asked_, build.SEED = [q for q in ours if q[2] < T], ol.Asked(ours, T), int(name.split("-")[1]) + 1
    b, row, users, right = sc.Shop(before), first_row(np.array(build.OWN_GENERAL)), [u for u in asked_.users if len(asked_.had[u]) >= sh.K], 0
    for r, _, _, own, own_x in requests(b, before, users, T):
        right += np.isin(own[np.lexsort((own, -build.own_scores(row, own_x)))][: sh.K], [b.ix[i] for i in asked_.bought[users[r]] if i in b.ix]).sum()
    together.save(out, right=np.array([right, sum(len(asked_.bought[u].intersection(x)) for u, x in zip(users, ol.Own(ours, T).lists("a", users))), len(users)], float))


def teach_of(a):
    """How many teach a shop that chose, by where its result is kept."""
    path, read, work = a
    if path.parents[1].name == "small-lists-judged":
        return shape.teachers(c.given(work / "small" / path.parent.name / path.stem)[1])[0]
    return shape.teachers(ss.shop_of(path.parent.name, *map(int, path.stem.split("-")), read, ss.case_kept)[2])[0]


def recount(work, read, out, jobs):
    """The check's table once more from its own counts, where the row for own items keeps to the bounds of D353 and other shops have today's. How many teach is counted from the shops' orders. Then the same where equals among own items are parted by the latest purchase, and the customers with ten own items or more."""
    ways = {place: tuple(way) for place, way in json.loads((read / "small-lists-asked/chosen.json").read_text())["ways"].items()}
    share, shops, left, own, most = json.loads((read / "small-lists-bounds/chosen.json").read_text()) or 0, [], defaultdict(list), named(ways["own"]), defaultdict(list)

    def bounded(name, group, x, teach):
        """x, or where the row does not act by D353 x with today's in its place."""
        left[name, group].append((acts({"again": x["again"], "teach": teach}, share), teach, [not acts({"again": x["again"], "teach": teach}, s) for s in SHARES[1:]]))
        return x if left[name, group][-1][0] else x | {"again": np.inf} | {k: x[k.removesuffix(own) + TODAY] for k in x if k.endswith(own)}
    known, others = defaultdict(lambda: np.zeros(2, int)), defaultdict(list)
    for name in SETS:
        lay(name, work)
        judges = defaultdict(set)  # whom 0.6.0's run asked as others, by period
        for path in (work / "small" / name).glob("*/orders.json.gz"):
            with gzip.open(path, "rt") as f:
                d = json.load(f)
            judges[d["T"]] |= set(d["judges"])
        kept, at = work / "small-lists-check" / name, work / "small-lists-many" / name
        with ProcessPoolExecutor(jobs, multiprocessing.get_context("fork")) as ex:
            list(ex.map(many, [(k, kept, at) for k in range(len(LAID["shops"]))], chunksize=10))
        for shop, T, mine, theirs in LAID["shops"]:
            with np.load(kept / f"{shop}.npz") as f:
                if not f["let_in"]:
                    continue
                x = {k: f[k] for k in f.files}
            lines_ = raw(mine, T)
            teach, again = shape.teachers([r for r in lines_ if r[2] < T])
            assert again == x["again"], f"{name} {shop}: {again} bought again, and the check had {x['again']}"
            group = ss.group_of(again)
            back = oa.customers_of(lines_, T)
            known[name, group] += len(back), len(judges[T].intersection(back))
            others[name] += theirs.tolist()
            shops.append((name, group, bounded(name, group, x, teach)))
            if left[name, group][-1][0]:
                with np.load(at / f"{shop}.npz") as f:
                    most[name, group].append(f["right"])
    text = "; ".join(f"{name}, {group}: {sum(not x[0] for x in some):,} of {len(some):,}, with {min(x[1] for x in some)} to {max(x[1] for x in some)} who teach, and {', '.join(map(str, np.sum([x[2] for x in some], 0)))} with a bound of {', '.join(f'{s:.0%}' for s in SHARES[1:])}" for (name, group), some in sorted(left.items()))
    paths = [path for at in (work / "small-lists-judged", read / "small-lists-asked") for path in sorted(at.glob("*/*.npz"))]
    with ProcessPoolExecutor(jobs) as ex:
        chose = [(source, group, bounded(f"chose {source}", group, x, n)) for (source, group, x), n in zip([x for at in (work / "small-lists-judged", read / "small-lists-asked") for x in shops_asked(at)], ex.map(teach_of, [(path, read, work) for path in paths], chunksize=20), strict=True)]

    def latest(x):
        """Both ways, with the own items of list a where the row acts."""
        both = right_of(x, "inside", "own auto", ways["new"], ways["own"])
        return np.array([x["inside/own auto/list a"][0], *both[1:]]) if x["again"] < OWN_BELOW[-1] else both
    after = []
    for title, some in (("the check", shops), ("chose", chose)):
        cells = cells_of(some, "own", OWN_BELOW[-1])
        by = [changes(cells, latest, before, kinds) for before, kinds in ((lambda x: right_of(x, "inside", "own auto", TODAY, TODAY), slice(2)), (lambda x: x["inside/own auto/list a"], slice(2)), (lambda x: right_of(x, "inside", "own auto", TODAY, TODAY), slice(1, 2)))]
        old = changes(cells, lambda x: right_of(x, "inside", "own auto", ways["new"], ways["own"]), lambda x: x["inside/own auto/list a"], slice(2))
        after += [f"| {title} | {cell[0]} | {cell[1]} | " + (f"{len(cells[cell]):,}" if cell in cells else "") + " | " + " | ".join(c.finer(x[cell][:3]) for x in (by[0], by[1], old)) + f" | {by[2][cell][0]:+.1%} |" for cell in by[0]]
    rng, full = np.random.default_rng(sh.SEED), []
    for (name, group), some in sorted(most.items()):
        x = np.array(some)
        y = rng.multinomial(len(x), np.full(len(x), 1 / len(x)), sh.RESAMPLES) @ x
        full.append(f"| {name} | {group} | {x[:, 2].sum():,.0f} | {x[:, 1].sum():,.0f} | {x[:, 0].sum():,.0f} | " + c.finer((x[:, 0].sum() / x[:, 1].sum() - 1, *np.percentile(y[:, 0] / np.maximum(y[:, 1], 1) - 1, [2.5, 97.5]))) + " |") if x[:, 1].sum() else None
    check_table(work, shops, ways, out, ("**With the bounds of the row for own items.**", "", f"The row for own items keeps to the bounds of D353 here: fewer than {OWN_BELOW[-1]} who bought again, fewer than {TOO_MANY} who teach" + (f", and (bought again + 1) {share:.0%} or more of these" if share else ". No bound by share was taken") + f". The other shops have today's way for own items. So many fall out: {text}. The counts are those of [check-2.md](check-2.md), and no shop was asked again.", "",
                "Of the own customers who come back so many had been asked as others in 0.6.0's run, and so in the second part of the choice: " + "; ".join(f"{name}, {group}: {b:,} of {a:,}, {b / a:.1%}" for (name, group), (a, b) in sorted(known.items())) + ". The others of the check are asked for several shops: " + "; ".join(f"{name} {len(x):,} requests of {len(set(x)):,} customers" for name, x in others.items()) + ". Their intervals are over draws of the shops alone, and so too narrow.", ""),
                ["", "## Equals parted by the latest purchase, after the check", "", "**This came after the check, which asked the row above.** Equals among own items are parted by the latest purchase in place of the hundredth of the general weights, so that the own items are list a's. Counted from what was kept: list a's right own items, and the right new ones of both ways together, since as many places are left for these. The gateway counts sales by events and list a by customers, and at `uci` list a knows purchases that are over a year old, so the product's can differ by a few items. `\"auto\"`, own customers, within the bounds.", "",
                 "| shops of | source | who bought an own item again | shops | over today's | over list a | the row that was checked, over list a | new items over today's |", "|---|---|---|---:|---|---|---|---:|", *after, "",
                 "## Customers with ten own items or more", "", "Their lists hold own items alone. The shops of the check in which the row acts, by the row that was checked. With equals parted by the latest purchase these lists are list a's.", "", "| source | who bought an own item again | customers | list a's right items | the row's | the row over list a |", "|---|---|---:|---:|---:|---|", *full])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Where a small shop's customers find more by a simple list than by recserve, and which way mends it (D343, D344).")
    sub = a.add_subparsers(dest="step", required=True)
    s = sub.add_parser("cut")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("sets", nargs="+", choices=SETS)
    s = sub.add_parser("draw")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    for step, names in {"why": ("work", "out"), "luck": ("read", "work", "out"), "choose": ("read", "work", "out"), "check": ("work", "read", "out"), "bound": ("read", "out"), "recount": ("work", "read", "out")}.items():
        s = sub.add_parser(step)
        for name in names:
            s.add_argument(name, type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
    a = a.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "cut":
        (a.work / "data").mkdir(parents=True, exist_ok=True)
        c.downloaded(a.work, {}, {name: c.SMALL[name] for name in a.sets}, ())
    if a.step == "draw":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(drawn, [(*shop, a.work) for shop in sorted(SHOPS)], chunksize=15))
    if a.step == "luck":
        luck(a.read, a.work, a.out)
    if a.step == "choose":
        weights = learned(a.read)
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(asked, [(*shop, a.read, weights) for shop in sorted(SHOPS)], chunksize=15))
            list(ex.map(asked_judged, [(d, a.work, weights) for d in sorted(a.work.glob("small/*/*")) if d.is_dir()], chunksize=5))
        choose(a.read, a.work, a.out, weights)
    if a.step == "check":
        check(a.work, a.read, a.out, a.jobs)
    if a.step == "bound":
        weights = learned(a.read)["new", NEW_BELOW[-1]]
        jobs = [(source, share, teaching, k, a.read, np.mean([w for other, w in weights.items() if other != source], 0)) for source in ("uci", "electronics", "cosmetics", *CATEGORIES) for share in (SHARES[:1] if source in CATEGORIES else SHARES) for k in range(EACH) for teaching in TEACHING]
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(made, jobs, chunksize=6))
        bound(a.read, a.out)
    if a.step == "recount":
        recount(a.work, a.read, a.out, a.jobs)
    if a.step == "why":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(why_of, sorted(d for d in a.work.glob("small/*/*") if d.is_dir())))
        why(a.work, a.out)
