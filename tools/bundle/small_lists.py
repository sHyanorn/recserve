"""Where a small shop's customers find more by a simple list than by recserve,
why, and which way mends it (docs/DECISIONS.md, D343 and D344).

usage: small_lists.py cut WORK SET...
       small_lists.py why WORK OUT [--jobs N]
       small_lists.py draw READ [--jobs N]
       small_lists.py luck|choose READ OUT [--jobs N]
       small_lists.py check WORK READ OUT [--jobs N]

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

draw, luck and choose are D344's. READ is the WORK of own_auto.py, whose lines
has run. draw cuts SHOPS from the shops that were read and keeps how many teach
each and what others buy of it. luck says how often the rule refuses a way that
is as good as the best list, by the scatter of the judged run. choose asks every
way for the shops that the split takes, own customers and others, beside the
simple lists, and applies the rule. check asks the two ways that it took, and
today's, for new shops of both marketplaces, of customers whom cut left. None of what WORK and READ hold enters the
repository. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import contextlib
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
EXPECTED = {("marketplace", "1 to 9"): 640, ("marketplace", "10 to 49"): 430, ("megamarket", "1 to 9"): 2200, ("megamarket", "10 to 49"): 900}  # shops of the check
LUCK, LEAST = .1, 30  # how often luck alone may refuse a way, and the shops of a cell that can
RUNS, DRAWS = 1000, 2000


def group_cells(work, place, below, least):
    """{(source, group): how many shops that the split takes} for the cells of least shops or more in which a way of the place with that border changes a list."""
    found = defaultdict(list)
    for path in sorted((work / "small-lists").glob("*/*.npz")):
        with np.load(path) as f:
            if f["let_in"] and f["own_customers"]:
                found[ss.source_of(path.parent.name), ss.group_of(int(f["again"]))].append(int(f["again" if place == "own" else "teach"]) < below)
    return {cell: len(acts) for cell, acts in found.items() if len(acts) >= least and any(acts)}


def compared(place, cells):
    """How many changes the rule looks at: over each simple list and over today's for own customers, and over today's for others, in each cell and at the mean of each group, and there, for own items, the new ones over list a's."""
    groups = len({group for _, group in cells})
    return (len(cells) + groups) * (len(PLACES[place][1]) + 2) + groups * (place == "own")


def refused_by_luck(place, cells, stand_in, rng):
    """How often, of RUNS, a way is refused that is exactly as good as the best simple list and as today's, by 95% intervals and by those that share LUCK among the changes compared. cells is {(source, group): number of shops}, and stand_in says which marketplace's judged shops of a group stand for a cell's. A way scatters about a list as 0.6.0's lists do, and about today's as they do about 0.5.0's."""
    how, lists, _, least = PLACES[place]
    kinds, m = slice(2) if place == "own" else slice(1, 2), len(lists)
    keys = [("inside", OURS, kinds), *(("inside", k, kinds) for k in lists), ("inside", c.THEIRS, kinds), ("asked", OURS, kinds), ("asked", c.THEIRS, kinds), ("inside", OURS, slice(1, 2)), ("inside", lists[0], slice(1, 2))]
    upper, refused, means = (97.5, 100 * (1 - LUCK / compared(place, cells))), np.zeros((2, RUNS), bool), defaultdict(list)

    def look(change, drawn_):
        for k, at in enumerate(upper):
            refused[k] |= ((np.percentile(drawn_, at, axis=1) < 0) & (change[:, 0] <= [-least] * (m + 2) + [-.02] * (change.shape[2] - m - 2))).any(1)
    for (source, group), n in cells.items():
        some = [x["who"] for x in c.read_part(RECORD)["small"] if (x["set"], x["group"]) == (stand_in(source), "1 to 9" if group == "0" else group)]
        x = np.array([[sum(who[w][f"{how}/{k}"][part]) if w in who else 0 for w, k, part in keys] for who in some], float)
        total, sample = x.sum(0), x[rng.integers(0, len(x), (RUNS, n))]
        # over each list by a way as good as the best of them, and over today's by one as good as it, for own customers and for others; and the new items beside list a's
        fair = [*((0, j, total[1 : m + 1].max() / total[0]) for j in range(1, m + 1)), *((j, j + 1, total[j + 1] / total[j]) for j in (m + 2, m + 4)[: 1 + (place == "own")])]
        fair.insert(m, (0, m + 1, total[m + 1] / total[0]))
        both = [np.stack([y[..., a] * f / np.maximum(y[..., b], 1) - 1 for a, b, f in fair], -1) for y in (sample.sum(1)[:, None], rng.multinomial(n, np.full(n, 1 / n), DRAWS).astype(float) @ sample)]
        means[group].append(both)
        look(*(y[..., : m + 2] for y in both))
    for some in means.values():
        look(*(np.mean(y, 0) for y in zip(*some)))
    return refused.mean(1)


def luck(work, out):
    rows, rng = [], np.random.default_rng(sh.SEED)
    for place, (*_, borders, _) in PLACES.items():
        for below in borders:
            check = {cell: n for cell, n in EXPECTED.items() if cell[1] == "1 to 9" or place == "new" or below == 50}
            for title, cells, stand_ins in (*((f"the choice, cells from {least} shops on", group_cells(work, place, below, least), [lambda _, name=name: name for name in SETS]) for least in (3, LEAST)), ("the check", check, [lambda source: source])):
                found = [refused_by_luck(place, cells, stand_in, rng) for stand_in in stand_ins]
                rows.append(f"| {place} items, below {below} | {title} | " + ", ".join(f"{source} {group}: {n}" for (source, group), n in cells.items()) + f" | {compared(place, cells)} | " + " | ".join(" and ".join(f"{x[k]:.1%}" for x in found) for k in (0, 1)) + f" | {100 * (1 - 2 * LUCK / compared(place, cells)):.1f}% |")
    sh.write(out, ["# How often luck alone refuses a way", "", f"`small_lists.py luck` at {sh.head()}. A way that is exactly as good as the best simple list and as today's, in {RUNS:,} draws of as many shops as the choice and the check of D344 have, from the judged shops of 0.6.0's run. It is refused where the interval of its change lies wholly below 0 and the change is -1% or less with `own` \"auto\", -2% or less for new items: over each simple list and over today's for own customers, and over today's for others, in each cell and at the mean of each group, and for the new items with \"auto\" over list a's at the means.", "",
                   "The shops that choose are of other sources, so each marketplace's judged shops stand for them in turn, `marketplace`'s figure first. No list of the shops that choose was counted for this.", "", "| the way acts on | in | shops in each cell | changes compared | refused, by 95% intervals | by intervals that share a tenth among the changes | these have |", "|---|---|---|---:|---:|---:|---:|", *rows])


TODAY, ORDER, SMALL = "today's", "the simple list's order", "the weights of small shops"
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


def owns(way, score, taught, general, rows):
    """{way: its own.npy} beside the new items of the ranker way, as rankers gives them."""
    scores = build.unseen_scores(taught, len(FEATURES), False) if way == TODAY else [score(q[0]) if len(q[0]) else np.zeros(0, np.float32) for q in taught]
    out, order = {TODAY: build.own_weights(taught, scores, general)}, general / 100
    order[[TIMES, WINDOW]] = 100, 1
    for below, row in rows.items():
        if build.own_again(taught) < below:
            with mock.patch.object(build, "PULL", 1e12):  # so that the lessons move no weight and lay the line alone
                out |= {(ORDER, below): np.append(order, 1000), (SMALL, below): build.own_weights(taught, scores, row)}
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


def right_of(x, w, how, new, own):
    """What a shop's customers find by a pair of ways; where a way does not act it is today's."""
    new, own = (named(way) if f"{w}/own auto/" + "/".join((named(way), TODAY) if first else (TODAY, named(way))) in x else TODAY for way, first in ((new, True), (own, False)))
    return x[f"{w}/{how}/{new}/{own if how == 'own auto' else TODAY}"]


def changes(cells, after, before, kinds, share):
    """{cell or group: the change from the right items of before to those of after with its 95% interval, and the upper end that leaves out share of the draws}; a group's is the mean over its cells. after and before give a shop's right items of kinds."""
    rng, draws = np.random.default_rng(sh.SEED), {}
    for (source, group), some in cells.items():
        x = np.array([[f(y)[kinds].sum() for f in (after, before)] for y in some], float)
        all_ = rng.multinomial(len(x), np.full(len(x), 1 / len(x)), sh.RESAMPLES) @ x
        draws[source, group] = x[:, 0].sum() / max(x[:, 1].sum(), 1) - 1, all_[:, 0] / np.maximum(all_[:, 1], 1) - 1
    for group in dict.fromkeys(group for _, group in cells):
        draws["the mean", group] = tuple(np.mean(y, 0) for y in zip(*(x for (_, g), x in draws.items() if g == group)))
    return {cell: (change, *np.percentile(some, [2.5, 97.5, 100 * (1 - share)])) for cell, (change, some) in draws.items()}


def judged(cells, place, new, own, beside=None):
    """What the rule looks at for a pair of ways at a place, {what: changes}, and what refuses it. The cells of beside, if they are given, stand beside the simple lists and all of cells beside today's: where a way for new items alone changes what "auto" shows, a loss to a list may be today's."""
    how, lists, _, least = PLACES[place]
    kinds, share = slice(2) if place == "own" else slice(1, 2), LUCK / compared(place, cells)

    def by(w, *pair):
        return lambda x: right_of(x, w, how, *pair)
    beside = beside or cells
    seen = {("over " + k, least): changes(beside, by("inside", new, own), lambda x, k=k: x[f"inside/{how}/{k}"], kinds, share) for k in lists}
    seen |= {(title, least): changes(cells, by(w, new, own), by(w, TODAY, TODAY), kinds, share) for w, title in (("inside", "over today's"), ("asked", "over today's, others"))}
    if place == "own":
        found = changes(beside, by("inside", new, own), lambda x: x["inside/own auto/list a"], slice(1, 2), share)
        seen["new items over list a's", .02] = {cell: x for cell, x in found.items() if cell[0] == "the mean"}
    why = [f"{what}, {', '.join(cell)}: {x[0]:+.1%}" for (what, size), some in seen.items() for cell, x in some.items() if x[3] < 0 and x[0] <= -size]
    if (gain := seen["over today's", least].get(("the mean", "1 to 9"))) and gain[0] <= 0:
        why.append(f"no gain over today's with 1 to 9: {gain[0]:+.1%}")
    return {what: some for (what, _), some in seen.items()}, why


def cells_of(shops, place, below, least=LEAST):
    """{(source, group): its shops} for the cells of least shops or more in which a way of a place with a border changes a list, by group and source."""
    cells = defaultdict(list)
    for source, group, x in shops:
        cells[source, group].append(x)
    order = [ss.group_of(lo) for lo, _ in ss.GROUPS]
    return {cell: cells[cell] for cell in sorted(cells, key=lambda cell: (order.index(cell[1]), cell[0])) if len(cells[cell]) >= least and any(x["again" if place == "own" else "teach"] < below for x in cells[cell])}


def taken(place, found, shops):
    """The way that D344's rule takes, or None. found is {way: (seen, why)}."""
    passed, best = [way for way, (_, why) in found.items() if not why], []
    for name in (ORDER, SMALL):
        some = [way for way in passed if way[0] == name]
        wide = cells_of(shops, place, max(PLACES[place][2]))

        def gain(way, wide=wide):
            pair = (TODAY, way) if place == "own" else (way, TODAY)
            seen = judged(wide, place, *pair)[0]["over today's"]
            return np.mean([x[0] for cell, x in seen.items() if cell[0] == "the mean"])
        if some:
            best.append(max(some, key=gain))
    if len(best) < 2 or place == "new":
        return best[0] if best else None  # of two ways for new items the one with less code
    wide = cells_of(shops, place, max(way[1] for way in best))

    def between(kinds):
        return [changes(wide, *(lambda x, way=way: right_of(x, "inside", "own auto", TODAY, way) for way in best), kinds, .025)["the mean", group] for group in dict.fromkeys(g for _, g in wide)]
    more = [x for x in between(slice(2)) if x[1] > 0 or x[2] < 0]
    ahead = np.mean([x[0] for x in (more or between(slice(1, 2)))])
    return best[0] if ahead >= 0 else best[1]


def table_of(seen, cells, place, new_lost):
    """The table of what judged saw, a row for each cell and each group's mean. The loss that a row shows is that beside the first simple list which its interval says four times in five."""
    first, text = "over " + PLACES[place][1][0], []
    sure = norm.ppf(1 - LUCK / compared(place, cells)) + norm.ppf(.8)
    for cell in seen["over today's"]:
        some, (_, lo, hi, _) = cells.get(cell), seen[first].get(cell, (np.nan,) * 4)
        text.append(f"| {cell[0]} | {cell[1]} | " + (f"{len(some)} | {sum(x['inside/own auto/list a'][3] for x in some):,.0f}" if some else " | ") + " | " + " | ".join(oa.span(x[cell][:3]) if cell in x else "" for x in seen.values()) + (f" | {new_lost[cell][0]:+.1%}" if new_lost else "") + f" | {(hi - lo) / 2 / norm.ppf(.975) * sure:.1%} |".replace("nan%", ""))
    return ["| source | who bought an own item again | shops | requests | " + " | ".join(seen) + (" | new items over today's" if new_lost else "") + f" | shows a loss {first} from |", "|---|---|---:|---:|" + "---|" * len(seen) + "---:|" * (1 + bool(new_lost)), *text]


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


def choose(work, out, weights):
    shops = []
    for path in sorted((work / "small-lists-asked").glob("*/*.npz")):
        with np.load(path) as f:
            x = {k: f[k] for k in f.files}
        shops.append((ss.source_of(path.parent.name), ss.group_of(int(x["again"])), x))
    text, took = [], {}
    for place, (how, lists, borders, least) in PLACES.items():
        found, tables = {}, []
        for name in (ORDER, SMALL):
            for below in borders:
                way, cells = (name, below), cells_of(shops, place, below)
                pair = (TODAY, way) if place == "own" else (way, TODAY)
                found[way] = seen, why = judged(cells, place, *pair)
                lost = changes(cells, lambda x: right_of(x, "inside", how, *pair), lambda x: right_of(x, "inside", how, TODAY, TODAY), slice(1, 2), .025) if place == "own" else None
                tables += [f"### {named(way)}", "", f"{sum(x['again' if place == 'own' else 'teach'] < below for some in cells.values() for x in some)} of {sum(map(len, cells.values()))} shops are below the border. An upper end that leaves out {LUCK / compared(place, cells):.2%} of the draws decides, for {compared(place, cells)} changes. " + ("**It passes.**" if not why else "**It is refused:** " + "; ".join(why) + "."), "",
                           *table_of(seen, cells, place, lost), ""]
        took[place] = taken(place, found, shops)
        text += [f"## {'Own items, with `own` \"auto\"' if place == 'own' else 'New items, without `own`'}", "", f"By the rule: **{named(took[place]) if took[place] else 'no way passes, and today\'s stays'}**.", "", "Right items of ten for the shops' own customers" + (", bought before + new" if place == "own" else "") + ":", "",
                 *of_ten(shops, place, {named(way): (TODAY, way) if place == "own" else (way, TODAY) for way in (TODAY, *found)}), "", *tables]
    if all(took.values()):
        beside = cells_of(shops, "own", took["own"][1])
        cells = {**beside, **cells_of(shops, "new", took["new"][1])}
        seen, why = judged(cells, "own", took["new"], took["own"], beside)
        lost = changes(cells, lambda x: right_of(x, "inside", "own auto", took["new"], took["own"]), lambda x: right_of(x, "inside", "own auto", TODAY, TODAY), slice(1, 2), .025)
        text += ["## Both ways together, with `own` \"auto\"", "", "**They pass.**" if not why else "**They are refused:** " + "; ".join(why) + ".", "", *table_of(seen, cells, "own", lost), ""]
    text += ["## New items, looked at after the choice", "", "In no rule. In how many shops of each cell a way acts, how the weights of small shops stand beside the simple list's order there, and how today's stands beside the simple way.", "", "| border | source | who bought an own item again | shops | below the border | the weights over the order | others | today's over the simple way |", "|---|---|---|---:|---:|---|---|---|"]
    for below in NEW_BELOW:
        cells = cells_of(shops, "new", below)

        def by(w, way):
            return lambda x: right_of(x, w, "without own", way, TODAY)
        three = [changes(cells, by(w, (SMALL, below)), by(w, (ORDER, below)), slice(1, 2), .025) for w in ("inside", "asked")] + [changes(cells, by("inside", TODAY), lambda x: x["inside/without own/the simple way"], slice(1, 2), .025)]
        text += [f"| below {below} | {cell[0]} | {cell[1]} | " + (f"{len(cells[cell])} | {sum(x['teach'] < below for x in cells[cell])}" if cell in cells else " | ") + " | " + " | ".join(oa.span(x[cell][:3]) for x in three) + " |" for cell in three[0]]
    text += ["", "## The weights of small shops", "", "What each source's shops below a border teach. A judged source has the mean of the others.", ""]
    for place, names in (("own", OWN_FEATURES), ("new", FEATURES)):
        text += ["| | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names), *(f"| {place} items, below {below}, {source} | " + " | ".join(f"{x:.3f}" for x in w) + " |" for (at, below), some in weights.items() if at == place for source, w in {**some, "**the mean**": np.mean(list(some.values()), 0)}.items()), ""]
    (work / "small-lists-asked/chosen.json").write_text(json.dumps({"ways": took, "weights": {f"{place} {below}": np.mean(list(some.values()), 0).tolist() for (place, below), some in weights.items()}}))
    sh.write(out, ["# Which way gives a small shop what the simple list gives: the choice", "", f"`small_lists.py choose` at {sh.head()}, by the rule of docs/DECISIONS.md, D344, on small shops of `uci`, `electronics`, `cosmetics` and X5, which had all been read before. Every change is of right items of ten, with a 95% interval over {sh.RESAMPLES:,} draws of a cell's shops. A group's is the mean over its cells. Today's is 0.6.0.", "", *text[:-1]])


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


def checked(a):
    """ask for a shop of the check, by the two ways that were chosen and today's."""
    at, out, ways, weights = a
    (name, T, mine, others), lines, order, first = LAID["shops"][at], *(LAID[k] for k in ("lines", "order", "first"))
    if (out := out / f"{name}.npz").exists():
        return

    def rows(some):
        k = np.concatenate([order[first[u] : first[u + 1]] for u in some])
        k = k[(lines.t[k] >= T - ba.EXPORT) & (lines.t[k] < T + c.SPAN)]
        return c.shops.inputs(list(zip(lines.users[lines.u[k]].tolist(), lines.items[lines.i[k]].tolist(), lines.t[k].tolist())), np.inf, 1)
    ours, theirs = rows(mine), rows(others)
    export = [q for q in ours if q[2] < T]
    if ss.known_customers(export) < build.GOLDEN_CASES:
        return together.save(out, let_in=False)
    build.SEED = int(name.split("-")[1]) + 1
    who = {"asked": (sorted(lines.users[others].tolist()), theirs), "inside": (oa.customers_of(ours, T), ours)}
    with contextlib.redirect_stdout(None):
        found = ask(sc.Shop(export), who, T, np.array(build.OWN_GENERAL), weights, ways)
    together.save(out, let_in=True, orders=len({(u, t) for u, _, t in export}), **found)


def check(work, read, out, jobs):
    chosen = json.loads((read / "small-lists-asked/chosen.json").read_text())
    ways = {place: tuple(way) for place, way in chosen["ways"].items()}
    weights = {place: {way[1]: np.array(chosen["weights"][f"{place} {way[1]}"])} for place, way in ways.items()}
    shops, refused = [], {}
    for name in SETS:
        kept = work / "small-lists-check" / name
        if not (kept / "done").exists():
            lay(name, work)
            with ProcessPoolExecutor(jobs, multiprocessing.get_context("fork")) as ex:
                list(ex.map(checked, [(at, kept, ways, weights) for at in range(len(LAID["shops"]))], chunksize=10))
            (kept / "done").touch()
        found = [np.load(path) for path in sorted(kept.glob("*.npz"))]
        refused[name] = len(found), sum(not f["let_in"] for f in found)
        shops += [(name, ss.group_of(int(f["again"])), {k: f[k] for k in f.files}) for f in found if f["let_in"]]
    text, new, own = [], ways["new"], ways["own"]
    for place, pair in (("own", (new, own)), ("new", (new, TODAY))):
        how, *_ = PLACES[place]
        beside = cells_of(shops, "own", own[1]) if place == "own" else {}
        cells = {**cells_of(shops, "new", new[1]), **beside}
        seen, why = judged(cells, place, *pair, beside)
        if (gain := seen["over today's"]["megamarket", "1 to 9"])[1] <= 0:
            why.append(f"no certain gain over today's at megamarket with 1 to 9: {oa.span(gain[:3])}")
        lost = changes(cells, lambda x: right_of(x, "inside", how, *pair), lambda x: right_of(x, "inside", how, TODAY, TODAY), slice(1, 2), .025) if place == "own" else None
        text += [f"## {'With `own` \"auto\"' if place == 'own' else 'New items, without `own`'}", "", "**The rule holds.**" if not why else "**The rule does not hold:** " + "; ".join(why) + ".", "", *table_of(seen, cells, place, lost), "", "Right items of ten for the shops' own customers" + (", bought before + new" if place == "own" else "") + ":", "",
                 *of_ten(shops, place, {TODAY: (TODAY, TODAY), "the two ways" if place == "own" else named(new): pair} | ({"the way of own items alone": (TODAY, own)} if place == "own" else {})), ""]
    sh.write(out, ["# Which way gives a small shop what the simple list gives: the check", "", f"`small_lists.py check` at {sh.head()}, by the rule of docs/DECISIONS.md, D344, with both ways fixed: for own items {named(own)}, for new ones {named(new)}. The shops are new ones of `marketplace` and `megamarket`, of customers who were in no judged shop of 0.6.0's run. **It is no check on unread orders:** both marketplaces were judged for 0.6.0, D343 found the cause on them, and these shops share their weeks and their best sellers with the judged ones.", "",
                   "; ".join(f"`{name}`: {n:,} shops cut, {k:,} refused by the split" for name, (n, k) in refused.items()) + f". 95% intervals over {sh.RESAMPLES:,} draws of a cell's shops.", "", *text[:-1]])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Where a small shop's customers find more by a simple list than by recserve, and which way mends it (D343, D344).")
    sub = a.add_subparsers(dest="step", required=True)
    s = sub.add_parser("cut")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("sets", nargs="+", choices=SETS)
    s = sub.add_parser("draw")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    for step in ("why", "luck", "choose"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
    s = sub.add_parser("check")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("read", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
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
        luck(a.work, a.out)
    if a.step == "choose":
        weights = learned(a.work)
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(asked, [(*shop, a.work, weights) for shop in sorted(SHOPS)], chunksize=15))
        choose(a.work, a.out, weights)
    if a.step == "check":
        check(a.work, a.read, a.out, a.jobs)
    if a.step == "why":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(why_of, sorted(d for d in a.work.glob("small/*/*") if d.is_dir())))
        why(a.work, a.out)
