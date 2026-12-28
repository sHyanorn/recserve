"""Where a small shop's customers find more by a simple list than by recserve,
and why (docs/DECISIONS.md, D343).

usage: small_lists.py cut WORK SET...
       small_lists.py why WORK OUT [--jobs N]

cut takes the orders of SET, `marketplace` or `megamarket`, from where they are
published and cuts the small shops that candidate.py cut for 0.6.0, by its own
code. why asks 0.6.0 for the own customers of these shops and sets each right
item beside a simple list: beside the best sellers, of the days that find most
in the 28 days before, without `own`, and beside list a of own_lists.py with
`own` "auto". It says where recserve loses an item that the simple list shows,
and which feature puts it so low, and how well each feature, the general weights and
those of 0.6.0 order the items that are bought. It counts no list but these, and
its counts are the run's, or it ends. Last it says how many shops it takes to see
a loss of 5%, by the scatter of the run. None of what WORK holds enters the
repository. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import os
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import candidate as c
import own_lists as ol
import partners as p
import short_histories as sh
import small_column as sc
import small_shops as ss
import together

import numpy as np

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


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Where a small shop's customers find more by a simple list than by recserve (D343).")
    sub = a.add_subparsers(dest="step", required=True)
    s = sub.add_parser("cut")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("sets", nargs="+", choices=SETS)
    s = sub.add_parser("why")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    a = a.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "cut":
        (a.work / "data").mkdir(parents=True, exist_ok=True)
        c.downloaded(a.work, {}, {name: c.SMALL[name] for name in a.sets}, ())
    if a.step == "why":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(why_of, sorted(d for d in a.work.glob("small/*/*") if d.is_dir())))
        why(a.work, a.out)
