"""What simple lists of a customer's own purchases get beside `own` "auto"
(docs/DECISIONS.md, D164, "Added after the result"). In no rule of D164.

usage: own_lists.py ask DATA WORK --middle TREE [--case NAME...]
       own_lists.py before WORK
       own_lists.py table WORK OUT --registered COMMIT
       own_lists.py new WORK OUT --registered COMMIT
       own_lists.py wider DATA WORK OUT --registered COMMIT
       own_lists.py sellers WORK OUT --registered COMMIT
       own_lists.py everyone DATA WORK OUT --registered COMMIT

ask builds the bundles and keeps what the gateway answers with `own` "auto",
three seeds of ALS each: at X5 and Ta-Feng those of rankers_posthoc.py, by the
builder and the gateway of TREE, a worktree at e0b7800 with bin/gateway built
in it; at the shops that chose the ranker, in every period of bundle_age.py, by
those of here. DATA gets the downloads of X5 and Ta-Feng, and WORK the rest.
None of it enters the repository, and the same command goes on after a stop.
before counts the lists on the 28 days before the judged ones alone. table
counts them on the judged days too. It runs only if COMMIT is on origin and
holds this program as it stands here, and ends if X5 and Ta-Feng do not give
the figures of confirm-posthoc.md again. new came later: it adds to OUT what
X5's and Ta-Feng's customers buy of ten items that they never had, asked
without `own`, beside the best sellers of 14 days and implicit's BM25, both
without what the customer had. BM25 takes the one of its six settings that has
the most right items on the 28 days before, of equals the first. It ends if
the answers do not give the figures of confirm.md again. wider came last: the
one taken was always the sixth, at the edge of the six, so it counts BM25 once
more with those of WIDER beside them, by the same rule, of new items and with
bought items allowed. They were written down after new had been read, and after
a look at some of them on five periods of new_lists.py, where they found more.
They go to the ends: B to 0; K from 2, one neighbour beside the item itself,
to every one; K1 from 0, by which a pair counts once, to 100, by which it
counts nearly as often as it was bought. wider counts X5's customers of D194 too, whose rule has a line on BM25,
and ends if the first six do not give the figures of new, of
confirm-posthoc.md and of ../again/confirm.md again. sellers does the same for
the best sellers beside new items, whose 14 days nobody had chosen.

THE RULE FOR THE DAYS OF THE BEST SELLERS, here and in new_lists.py, written
after the figures with 14 days had been read and 7 days had been seen to find
more at Amazon: of 3, 7, 14 and 28 days a period takes those with the most
right items on the 28 days before it, of equals the nearest to 14. If one takes
the shortest or the longest that was tried, the next of DAYS is tried too, for
all periods, until none does or DAYS ends.

everyone needs no answers of recserve: it counts the best sellers where a list
may hold what the customer had, by the same rule, and how many of BM25's places
the best sellers fill, with the settings that wider took.

A list holds ten items: a customer's own by its order, and in the places left
the best sellers of 14 days. All of it comes from the rows before the request.
A purchase is a customer, an item and a moment, however many lines it has. The
orders of the own items, the first number first:

most  the times bought, then the latest (what confirm-posthoc.md has)
a     the times bought, then the item's customers in the last 14 days
b     the times bought x the item's repurchase share, which is (its customers
      who bought it at two or more moments + 10 x the shop's share) / (its
      customers + 10); the shop's share is the sum of the former over the sum
      of the latter, of all items
c     b, where a purchase counts half after each half-life, x (1 + the item's
      customers in the last 14 days) to a power

What is equal then goes in b and c by the customers in the last 14 days, and
in all by the latest purchase, then the lower ID.

THE RULE THAT CHOOSES, written before anything was counted on the judged days.
On the 28 days before them, with the rows before their start alone, count the
right items of every list, over all customers who had bought before and buy in
them. c takes the half-life and the power that have the most, of equals the
longer half-life, then the lower power. The list picked is the one of the four
that has the most, of equals the first in the order above. A shop with several
judged periods chooses for each anew.
"""

import argparse
import datetime
import itertools
import json
import os
import pathlib
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import rankers
import short_histories as sh

import numpy as np
import scipy.sparse as sp

HERE, SPAN = rankers.HERE, ba.SPAN
PRIOR = 10  # customers added to an item's own, at the shop's share
HALF_LIVES = (np.inf, 112, 56, 28, 14, 7)  # days; a purchase never fades with the first
POWERS = (0, .1, .2, .3, .5, 1)
GRID = [(h, p) for h in HALF_LIVES for p in POWERS][1:]  # the first is b
SIMPLE = ("most", "a", "b")
DAYS = (1, 2, 3, 7, 14, 28, 56, 112, 224, 448, 1095)  # of the best sellers; a bundle is built of 1,095
WIDER = dict(enumerate([(k, k1, 0) for k1 in (1.2, 0, 100) for k in (20, 50, 200, 1000, None)] + [(k, 1.2, .1) for k in (200, 1000, None)] + [(k, k1, 0) for k1 in (1.2, 0, 100) for k in (2, 3, 5, 10)], 7))  # K, K1, B of BM25, after the six of shops_systems.py; without a K every neighbour
JUDGED = {name: "middle" for name in again.CONFIRM} | {name: "new" for name in ba.SHOPS}  # whose answers
KNOWN = {"X5": ("3.0732", "2.9543"), "Ta-Feng": ("0.9441", "0.8223")}  # confirm-posthoc.md: "auto", and what each bought most
WITHOUT = {"X5": "0.7784", "Ta-Feng": "0.2591"}  # confirm.md: without own, after
SIX = {("X5", True): "2.6217", ("X5", False): "0.7662", ("Ta-Feng", True): "0.8121", ("Ta-Feng", False): "0.2362"}  # confirm-posthoc.md with bought items allowed, and what new gave
D194 = {"X5": ("3.0175", "2.5786"), "Ta-Feng": ("0.7962", "0.8121")}  # ../again/confirm.md: "auto" of then, and BM25
DECIDES = ("tools/bundle/build.py", "tools/bundle/fresh.py", "tools/bundle/split.py", "tools/bundle/uv.lock", "cmd", "internal", "go.mod", "go.sum")  # the answers of here


class Own:
    """What every customer had bought before T: of each pair of a customer and an item the times and the latest, of each item its customers."""

    def __init__(self, rows, T):
        u, i, t = zip(*{r for r in rows if r[2] < T})  # each moment once
        (users, u), (self.items, i), t = np.unique(u, return_inverse=True), np.unique(i, return_inverse=True), np.array(t)
        self.at, size = {name: k for k, name in enumerate(users.tolist())}, len(self.items)
        pair, self.pair = np.unique(u * size + i, return_inverse=True)
        self.of, self.item = np.divmod(pair, size)
        self.start = np.searchsorted(self.of, np.arange(len(users) + 1))
        self.days, self.n, self.last = (T - t) / fresh.DAY, np.bincount(self.pair), np.zeros(len(pair), np.int64)
        np.maximum.at(self.last, self.pair, t)
        customers, twice = np.bincount(self.item), np.bincount(self.item, self.n > 1)
        self.share = (twice + PRIOR * twice.sum() / customers.sum()) / (customers + PRIOR)
        self.sold = np.bincount(np.unique(pair[self.pair[t >= T - sh.W]]) % size, minlength=size)
        best = np.lexsort((np.arange(size), -self.sold))
        self.sellers = self.items[best[self.sold[best] > 0][: 2 * sh.K]].tolist()

    def scores(self, how):
        """What the own items stand by, the first first: how is one of SIMPLE, or c's half-life and power."""
        sold = self.sold[self.item]
        if how == "most":
            return [self.n]
        if how == "a":
            return [self.n, sold]
        if how == "b":
            return [self.n * self.share[self.item], sold]
        half, power = how
        return [np.bincount(self.pair, .5 ** (self.days / half)) * self.share[self.item] * (1. + sold) ** power, sold]

    def lists(self, how, asked):
        """The ten items of each customer asked."""
        by, out = np.lexsort((self.item, -self.last, *(-s for s in reversed(self.scores(how))), self.of)), []
        for k in (self.at[u] for u in asked):
            mine = self.items[self.item[by[self.start[k] : self.start[k + 1]][: sh.K]]].tolist()
            out.append(mine + [i for i in self.sellers if i not in mine][: sh.K - len(mine)])
        return out

    def ties(self, asked):
        """Of each customer asked the number of own items, and whether the tenth and the eleventh were bought equally often."""
        n = [np.sort(self.n[self.start[k] : self.start[k + 1]])[::-1] for k in (self.at[u] for u in asked)]
        return np.array([(len(x), len(x) > sh.K and x[sh.K - 1] == x[sh.K]) for x in n], int)


class Asked:
    """The customers who buy in the 28 days from T and had bought before: what each had and buys, and at how many moments they had bought."""

    def __init__(self, rows, T):
        self.had, self.bought, moments = defaultdict(set), defaultdict(set), defaultdict(set)
        for u, i, t in rows:
            if t < T:
                self.had[u].add(i)
                moments[u].add(t)
            elif t < T + SPAN:
                self.bought[u].add(i)
        self.users = sorted(set(self.had) & set(self.bought))
        self.orders = np.array([len(moments[u]) for u in self.users])
        self.known = set().union(*self.had.values())

    def right(self, lists):
        """The right items of each list that the customer had and those new to them. Ends the run at a list without ten different items that had been sold before."""
        out = []
        for u, items in zip(self.users, lists, strict=True):
            if len(items) != sh.K or len(set(items)) < sh.K or not self.known.issuperset(items):
                sys.exit(f"the list of {u} is not ten items that can be shown: {items}")
            good = self.bought[u].intersection(items)
            out.append((len(good & self.had[u]), len(good - self.had[u])))
        return np.array(out, float)


def chosen(rows, T):
    """THE RULE for the 28 days from T: the list picked, c's half-life and power, and the right items a customer of most, a, b and c on the 28 days before, with their number of customers."""
    rows = [r for r in rows if r[2] < T]
    own, asked = Own(rows, T - SPAN), Asked(rows, T - SPAN)
    found = {how: asked.right(own.lists(how, asked.users)).sum() for how in (*SIMPLE, *GRID)}
    c = max(GRID, key=found.get)
    four = {**{how: found[how] for how in SIMPLE}, "c": found[c]}
    return max(four, key=four.get), c, {how: x / len(asked.users) for how, x in four.items()}, len(asked.users)


def before(a):
    work, name, at = a
    c = again.case(name, HERE, work)
    return chosen(c.rows, c.starts[at])


def judged(a):
    """A judged period: the customers, their orders, their ties, the right items of each list and of "auto", and what chosen gives."""
    work, name, at = a
    c = again.case(name, HERE, work)
    T, picked = c.starts[at], before(a)
    own, asked = Own(c.rows, T), Asked(c.rows, T)
    right = {how: asked.right(own.lists(how if how != "c" else picked[1], asked.users)) for how in (*SIMPLE, "c")}
    right["picked"], seeds = right[picked[0]], []
    for seed in again.SEEDS:
        d = json.loads((work / "gateway" / name / str(at) / f"{seed}.json").read_text())
        assert d["users"] == asked.users
        seeds.append(asked.right([[i for i, *_ in items] for items in d[f"{JUDGED[name]}, own auto"]]))
    return np.array(asked.users), asked.orders, own.ties(asked.users), right | {"auto": np.mean(seeds, 0)}, picked


def every(work, run):
    """{shop: what run gives for each of its judged periods, the first period first}."""
    jobs = [(work, name, at) for name in JUDGED for at in ats(work, name)]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        done = list(ex.map(run, jobs))
    return {name: [d for j, d in zip(jobs, done) if j[1] == name] for name in JUDGED}


def ats(work, name):
    """The judged periods: of X5 and Ta-Feng the last 28 days, of the others every one."""
    return [1] if name in again.CONFIRM else list(range(len(again.case(name, HERE, work).starts)))


def choices(work, found):
    """The table of what the 28 days before chose."""
    text = ["| shop | judged days from | customers in the 28 days before | most | a | b | c | c's half-life in days, and power | picked |", "|---|---|---:|---:|---:|---:|---:|---|---|"]
    for name, some in found.items():
        for at, (pick, (half, power), four, n) in zip(ats(work, name), some):
            day = datetime.datetime.fromtimestamp(again.case(name, HERE, work).starts[at] / 1000, datetime.UTC)
            text.append(f"| {name} | {day:%Y-%m-%d} | {n:,} | " + " | ".join(f"{x:.4f}" for x in four.values()) + f" | {'none' if half == np.inf else half}, {power:g} | {pick} |")
    return text


def prepared(a):
    """Writes the rows of a shop, or the three files of a judged period, before two processes read them."""
    work, name, *at = a
    if at:
        again.written(work, HERE, name, *at)
    else:
        again.case(name, HERE, work)


def ask(a):
    trees = {"middle": a.middle.resolve(), "new": sh.ROOT}
    if not sh.head(trees["middle"]).startswith(rankers.SIDES["middle"]):
        sys.exit(f"{a.middle} is not at {rankers.SIDES['middle']}")
    for tree in trees.values():
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=tree, check=True)
    git = [subprocess.run(["git", "-C", sh.ROOT, *args, "--", *DECIDES], check=True, stdout=subprocess.PIPE, text=True).stdout.strip() for args in (("log", "-1", "--format=%h"), ("status", "--porcelain"))]
    if git[1]:
        sys.exit(f"not as committed: {git[1]}")
    sums = again.fetched(a.data.resolve(), False)
    if missing := [s for s in sums.values() if s not in (sh.ROOT / "bench-results/rankers/confirm.md").read_text()]:
        sys.exit(f"not the files of confirm.md: {missing}")
    again.held_to(a.work, {"middle": rankers.SIDES["middle"], "new": git[0], "files": sums})
    again.orders_of_sets(a.data.resolve(), a.work, rankers.REST)
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for names in ([n for n in some if n in a.case] for some in (again.CONFIRM, ba.SHOPS)):  # X5 and Ta-Feng first, whose figures are known
            list(ex.map(prepared, [(a.work, name) for name in names]))
            jobs = [(name, at) for name in names for at in ats(a.work, name)]
            list(ex.map(prepared, [(a.work, *j) for j in jobs]))
            list(ex.map(again.through, [(*j, seed, {JUDGED[j[0]]: trees[JUDGED[j[0]]]}, HERE, a.work) for seed in again.SEEDS for j in jobs]))


def table(a):
    commit = again.registered(a.registered)
    found = every(a.work, judged)
    rows, ties, joined = [], [], {}
    for name, some in found.items():
        users, orders, tied = (np.concatenate([s[k] for s in some]) for k in range(3))
        right = joined[name] = again.joined([s[3] for s in some])
        if name in KNOWN and (got := tuple(f"{right[k].sum(1).mean():.4f}" for k in ("auto", "most"))) != KNOWN[name]:
            sys.exit(f"{name} gives {got}, and confirm-posthoc.md has {KNOWN[name]}")
        for g, (lo, hi) in rankers.GROUPS.items():
            k = (orders >= lo) & (orders <= hi)
            for how, x in right.items():
                over = "" if how == "auto" else "{:+.1%} ({:+.1%} to {:+.1%})".format(*ba.change_of(x[k].sum(1), right["auto"][k].sum(1), users[k]))
                rows.append(f"| {name} | {'one order or more' if g == 'all' else g} | {k.sum():,} | {NAMES[how]} | {x[k].sum(1).mean():.4f} | {x[k, 1].mean():.4f} | {over} |")
        many, tie = tied[:, 0] > sh.K, tied[:, 1] > 0
        ties.append(f"| {name} | {len(users):,} | {many.sum():,} ({many.mean():.0%}) | {tie.sum():,} ({tie.mean():.0%}) | " + " | ".join(f"{right[how][tie].sum(1).mean():.4f}" for how in ("most", "a")) + " |")
    sh.write(a.out, [
        "# Simple lists of a customer's own purchases beside `own` \"auto\"", "",
        f"`own_lists.py table` as pushed at {commit}, before anything was counted on the judged days but the first list. Asked after D164's result, in no rule of it. The requests are those of `confirm-posthoc.md`: a customer who buys in 28 days and had bought before, asked for at their start. Right is every item of the ten bought in them. "
        f"At X5 and Ta-Feng \"auto\" is by the builder and the gateway of e0b7800, in the file's last 28 days. `uci`, `electronics` and `cosmetics` chose the ranker, which flatters \"auto\" there; it is by the builder and the gateway of here, in the periods of `../again/order-trees.md`. A mean over {len(again.SEEDS)} seeds of ALS. 95% intervals over {sh.RESAMPLES:,} draws of the customers.", "",
        "Each list holds the customer's own items by its order, and in the places left the best sellers of 14 days:", "",
        "- **most:** the times bought, of equals the latest. This is the list of `confirm-posthoc.md`",
        "- **a:** the times bought, of equals the one that more customers bought in the last 14 days",
        "- **b:** the times bought × the item's repurchase share: (customers who bought it at two or more times + 10 × the shop's share) / (customers who bought it + 10). The shop's share is (customers who bought it at two or more times, summed over all items) / (customers who bought it, summed over all items). Of equals the one that more customers bought in the last 14 days",
        f"- **c:** b, where a purchase counts half after each half-life, times (1 + the customers of the last 14 days) to a power, of equals as in b. {len(GRID)} pairs of a half-life and a power were tried on the 28 days before",
        "- **picked:** of these four the one with the most right items on the 28 days before. The rule stands in the program", "",
        "What is still equal goes by the latest purchase, then the lower ID.", "",
        "New are right items that the customer had never had. The lists show such an item only to customers with fewer than ten own items, and then the same best sellers, so they have the same number of them.", "",
        "| shop | customers with | requests | list | right of ten | of them new | \"auto\" over the list |", "|---|---|---:|---|---:|---:|---:|", *rows, "",
        "## What the 28 days before chose", "", "Right items of ten there, from the rows before their start alone.", "", *choices(a.work, {name: [s[4] for s in some] for name, some in found.items()}), "",
        "## Ties in the list \"most\"", "", "A tie: the customer's tenth and eleventh own items by the times bought were bought equally often, so the order among equals decides which is shown. The last two columns are of the requests with a tie.", "",
        "| shop | requests | with more than ten own items | with a tie | right, of equals the latest (most) | right, of equals what sold more (a) |", "|---|---:|---:|---:|---:|---:|", *ties])


def named(setting):
    k, k1, b = setting
    return f"K {k or 'all'}, K1 {k1:g}, B {b:g}"


def highest(s, k):
    """The k highest of each row of a product. Of equals at the border those that implicit's heap keeps, which has the row in the same order: the first k enter, then what is higher than the lowest, which leaves, of equals the first by ID."""
    kept = np.ones(s.nnz, bool)
    for a, b in zip(s.indptr, s.indptr[1:]):
        if b - a > k:
            x = s.data[a:b]
            least = np.partition(x, -k)[-k]
            lower, later = (x[:k] < least).sum(), k + np.flatnonzero(x[k:] >= least)  # each of the later ones that enters takes the place of a lower one, as long as there are any
            equal = [j for j in (*np.flatnonzero(x[:k] == least), *later[:lower]) if x[j] == least]
            kept[a:b] = x > least
            kept[a + np.array(sorted(equal, key=lambda j: s.indices[a + j])[(x[later[lower:]] > least).sum() :], int)] = True
    got = some_of(s, kept)
    got.sort_indices()  # as implicit's own fit leaves them, since of equal scores the order says which are shown
    return got


def some_of(s, kept):
    """s without the entries that are not kept."""
    return sp.csr_matrix((s.data[kept], s.indices[kept], np.append(0, np.cumsum(kept))[s.indptr]), shape=s.shape)


def bm25(m, k, k1, b, of=None):
    """implicit's BM25 fitted on the matrix of customers and items. implicit's own fit takes the memory of k neighbours of every item, and without a k, which keeps every neighbour, that of a full matrix. With of the model has those of these items alone."""
    from implicit.nearest_neighbours import BM25Recommender, NearestNeighboursScorer, bm25_weight

    model = BM25Recommender(K=k or 1, K1=k1, B=b, num_threads=1)
    if k and of is None:
        model.fit(m, show_progress=False)
    else:
        x = bm25_weight(m.T, k1, b).tocsr()
        some = x if of is None else some_of(x, np.repeat(np.isin(np.arange(x.shape[0]), of), np.diff(x.indptr)))
        s = (some @ x.T).tocsr().astype(np.float64, copy=False)
        model.similarity = highest(s, k) if k else s
        model.scorer = NearestNeighboursScorer(model.similarity)
    return model


def unseen(rows, T, asked, how, again_=False):
    """Ten items for each customer asked that they had not bought before T: the best sellers of 14 days, or implicit's BM25 with the setting how, its empty places filled with these. With again_ BM25 may name what they had."""
    shops, theirs = sh.load(HERE)
    x = shops.Input(None, T, [r for r in rows if r[2] < T], asked.users)
    if how == "best sellers":
        sellers = theirs.best_sellers(x)
        lists = [theirs.filled([], sellers, asked.had[u]) for u in asked.users]
    else:
        got = theirs.implicit_with(x, again_, lambda m: (bm25(m, *(theirs.BM25 | WIDER)[how]), m))
        lists = [got[u] for u in asked.users]
    if not again_ and (old := [u for u, items in zip(asked.users, lists) if asked.had[u].intersection(items)]):
        sys.exit(f"{how}: the lists of {len(old)} customers hold an item that they had")
    return lists


def counted(a):
    """The right items of unseen's lists for the 28 days before, at 0, or the judged ones, at 1."""
    work, name, at, how = a
    c = again.case(name, HERE, work)
    T = c.starts[at]
    rows = [r for r in c.rows if r[2] < T + SPAN]
    asked = Asked(rows, T)
    return asked.right(unseen(rows, T, asked, how))


def tried(a):
    """{setting: the right items of BM25's lists} for the 28 days before, at 0, or the judged ones, at 1. WORK keeps each."""
    work, name, at, again_, settings = a
    paths = {n: work / "wider" / f"{name}-{at}-{'all' if again_ else 'new'}-{named((sh.load(HERE)[1].BM25 | WIDER)[n])}.npy" for n in settings}
    if missing := [n for n, path in paths.items() if not path.exists()]:
        c = again.case(name, HERE, work)
        T = c.starts[at]
        rows = [r for r in c.rows if r[2] < T + SPAN]
        asked = Asked(rows, T)
        for n in missing:
            began = time.time()
            right = asked.right(unseen(rows, T, asked, n, again_))
            paths[n].parent.mkdir(exist_ok=True)
            np.save(paths[n].with_suffix(".new.npy"), right)
            paths[n].with_suffix(".new.npy").rename(paths[n])
            print(paths[n].stem, f"{time.time() - began:.0f} s", flush=True)
    return {n: np.load(path) for n, path in paths.items()}


def without(a):
    """The customers of the judged days, their orders, and the right items of the answers without own, or asked as the third of a says, a mean over the seeds."""
    work, name, *asked_ = a
    c = again.case(name, HERE, work)
    asked, seeds = Asked(c.rows, c.starts[1]), []
    for seed in again.SEEDS:
        d = json.loads((work / "gateway" / name / "1" / f"{seed}.json").read_text())
        assert d["users"] == asked.users
        seeds.append(asked.right([[i for i, *_ in items] for items in d[f"{JUDGED[name]}, {(asked_ or ['without own'])[0]}"]]))
    return np.array(asked.users), asked.orders, np.mean(seeds, 0)


NEW = "## Items new to the customer"


def new(a):
    commit = again.registered(a.registered)
    if NEW in a.out.read_text():
        sys.exit(f"{a.out} has the section already")
    settings = list(sh.load(HERE)[1].BM25)
    text, about = [], []
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        ours = {name: ex.submit(without, (a.work, name)) for name in again.CONFIRM}
        best = {name: ex.submit(counted, (a.work, name, 1, "best sellers")) for name in again.CONFIRM}
        tried = {name: list(ex.map(counted, [(a.work, name, 0, n) for n in settings])) for name in again.CONFIRM}
        setting = {name: settings[int(np.argmax([x.sum() for x in some]))] for name, some in tried.items()}
        bm25 = {name: ex.submit(counted, (a.work, name, 1, setting[name])) for name in again.CONFIRM}
        for name in again.CONFIRM:
            users, orders, x = ours[name].result()
            if (got := f"{x.sum(1).mean():.4f}") != WITHOUT[name]:
                sys.exit(f"{name} gives {got} without own, and confirm.md has {WITHOUT[name]}")
            about.append(f"{setting[name]} at {name}")
            for g, (lo, hi) in rankers.GROUPS.items():
                k = (orders >= lo) & (orders <= hi)
                head = f"| {name} | {'one order or more' if g == 'all' else g} | {k.sum():,} | "
                for what, y in (("best sellers", best[name].result()), ("BM25", bm25[name].result())):
                    change = ("{:+.1%} ({:+.1%} to {:+.1%})".format(*ba.change_of(y[k].sum(1), z, users[k])) for z in (x[k].sum(1), x[k, 1]))
                    text.append(f"{head}{what} | {y[k].sum(1).mean():.4f} | {y[k, 1].mean():.4f} | {' | '.join(change)} |")
                text.append(f"{head}recserve without `own` | {x[k].sum(1).mean():.4f} | {x[k, 1].mean():.4f} | | |")
    with a.out.open("a") as f:
        f.write("\n".join([
            "", NEW, "", f"`own_lists.py new` at {commit}, counted after the result of D164 and after the tables above, in no rule. The same customers at the same moments, each shown ten items that they had never bought: the best sellers of 14 days, by the customers who bought them; implicit's BM25 with its filter; and what e0b7800 answers without `own`, as in `confirm.md`. "
            f"BM25 fills its empty places with the best sellers and has the best of its six settings on the 28 days before: {' and '.join(about)}.", "",
            "recserve reads a customer's newest 500 lines, so a few of its right items had been bought before them. The last column leaves these out.", "",
            "| shop | customers with | requests | list | right of ten | of them new | recserve over the list | of new items alone |", "|---|---|---:|---|---:|---:|---:|---:|", *text]) + "\n")


WIDE = "## BM25 with more settings"


def picked(sums, settings):
    """The setting with the most right items on the 28 days before, of equals the first."""
    return max(settings, key=lambda n: sums[n])


def wider(a):
    commit = again.registered(a.registered)
    if WIDE in a.out.read_text():
        sys.exit(f"{a.out} has the section already")
    settings = sh.load(HERE)[1].BM25 | WIDER
    six, then = [n for n in settings if n not in WIDER], a.work / "D194"
    if not (kept := then / "X5" / "lines.csv.gz").exists():
        again.keep_lines(kept, again.cards(a.data / again.X5_FILE, 0))
    cases = [(a.work, name, again_) for name in again.CONFIRM for again_ in (True, False)]
    text, heads, grid, old = [], [], {n: [] for n in settings}, []
    with ProcessPoolExecutor(a.jobs) as ex:
        ours = {k: ex.submit(without, (*k[:2], "own auto" if k[2] else "without own")) for k in cases}
        parts = [list(settings)[j::3] for j in range(3)]
        before_ = {k: [ex.submit(tried, (*k[:2], 0, k[2], part)) for part in parts] for k in (*cases, (then, "X5", True))}
        for k, some in before_.items():
            work, name, again_ = k
            some = {n: x for part in some for n, x in part.result().items()}
            sums = {n: x.sum() for n, x in some.items()}
            took = [picked(sums, of) for of in (six, settings)]
            judged_ = ex.submit(tried, (work, name, 1, again_, sorted(set(took)))).result()
            lists = [judged_[n] for n in took]
            means = [f"{y.sum(1).mean():.4f}" for y in lists]
            if again_ and (work == then or name != "X5"):
                auto, known = D194[name]
                if means[0] != known:
                    sys.exit(f"{name} gives {means[0]} by the six, and ../again/confirm.md has {known}")
                old.append(f"| {name} | {len(lists[0]):,} | {auto} | {' | '.join(f'{m}, {float(auto) / float(m) - 1:+.1%}' for m in means)} |")
            what = f"{name} | {'bought before or not' if again_ else 'new alone'}"
            heads.append(f"{name}{', of D194' if work == then else ''}, {'bought before or not' if again_ else 'new alone'}, {len(some[1]):,} customers")
            for n, cells in grid.items():
                cells.append(f"{sums[n] / len(some[n]):.4f}{', of the six' * (n == took[0])}{', of all' * (n == took[1])}")
            if work == then:
                continue
            users, orders, x = ours[k].result()
            known = KNOWN[name][0] if again_ else WITHOUT[name], SIX[name, again_]
            if (got := (f"{x.sum(1).mean():.4f}", means[0])) != known:
                sys.exit(f"{what} gives {got}, and the records have {known}")
            for g, (lo, hi) in rankers.GROUPS.items():
                j = (orders >= lo) & (orders <= hi)
                for of, n, y in zip(("the six", "all"), took, lists):
                    change = "{:+.1%} ({:+.1%} to {:+.1%})".format(*ba.change_of(y[j].sum(1), x[j].sum(1), users[j]))
                    text.append(f"| {what} | {'one order or more' if g == 'all' else g} | {j.sum():,} | {of}: {named(settings[n])} | {y[j].sum(1).mean():.4f} | {x[j].sum(1).mean():.4f} | {change} |")
    with a.out.open("a") as f:
        f.write("\n".join([
            "", WIDE, "", f"`own_lists.py wider` at {commit}, counted after the tables above, in no rule. Of the comparison's six settings the 28 days before had taken the sixth each time, which stands at the edge of the six. So {len(WIDER)} more were written down, after the tables above had been read and after a look at some of them on five periods of the Amazon categories, where they found more. The 28 days before take one of all {len(settings)}, of equals the first. "
            "recserve is e0b7800, with `own` \"auto\" where bought items are allowed and without `own` where they are not. The best sellers above are those of the 14 days before the request with every item sold until then, since the bundle was built at that moment.", "",
            "The settings are implicit's. K is the number of neighbours that an item keeps, itself as a rule among them, and all keeps every one; with a small K the best sellers fill many of the places. B 0 takes no account of how much an item sells. K1 0 counts a pair of a customer and an item once, and K1 100 nearly as often as it was bought.", "",
            "| shop | items | customers with | requests | taken among | BM25, right of ten | recserve | recserve over BM25 |", "|---|---|---|---:|---|---:|---:|---:|", *text, "",
            "The same for the requests of D194, whose rule asks that `own` \"auto\" by the ranker of then lies above BM25 less 3% at X5. Its answers are deleted, so the change is without an interval.", "",
            "| shop | requests | `own` \"auto\" of then | BM25 of the six, and the change | of all, and the change |", "|---|---:|---:|---:|---:|", *old, "",
            "Right items of ten on the 28 days before, and which setting was taken of the six and of all:", "",
            f"| setting | {' | '.join(heads)} |", "|---|" + "---:|" * len(heads), *(f"| {named(settings[n])} | {' | '.join(cells)} |" for n, cells in grid.items())]) + "\n")
    print(*text, *old, sep="\n")


SOLD = "## Best sellers with the days chosen"
FOURTEEN = {"X5": "0.7654", "Ta-Feng": "0.2240"}  # what new gave


def windows(sums):
    """THE RULE for the days of the best sellers. sums(days) gives the right items on the 28 days before each period. Returns the days of each period, and the sums of all that were tried."""
    lo, hi, kept = DAYS.index(3), DAYS.index(28), {}
    while True:
        some = sorted(DAYS[lo : hi + 1], key=lambda d: abs(DAYS.index(d) - DAYS.index(14)))
        kept |= {d: sums(d) for d in some if d not in kept}
        took = [max(some, key=lambda d: kept[d][k]) for k in range(len(kept[14]))]
        if lo and DAYS[lo] in took:
            lo -= 1
        elif hi + 1 < len(DAYS) and DAYS[hi] in took:
            hi += 1
        else:
            return took, dict(sorted(kept.items()))


def bestsellers(rows, T, asked, days, again_=False, lists=None):
    """The ten items that most customers bought in the days before T, of equals the lower ID, without what each customer asked had bought, but with again_. They follow the items of lists, if there are any."""
    sold = Counter(i for _, i in {(u, i) for u, i, t in rows if T - days * fresh.DAY <= t < T})
    order = sorted(sold, key=lambda i: (-sold[i], i))
    return [x + list(itertools.islice((i for i in order if i not in x and (again_ or i not in asked.had[u])), sh.K - len(x))) for u, x in zip(asked.users, lists or [[]] * len(asked.users))]


def by_days(a):
    """Of X5 or Ta-Feng: the days that THE RULE takes, the right items a customer of all that were tried on the 28 days before, with their number of customers, and those of the judged days by 14 and by the days taken."""
    work, name = a
    c = again.case(name, HERE, work)
    asked = [Asked([r for r in c.rows if r[2] < T + SPAN], T) for T in c.starts]

    def right(at, days):
        return asked[at].right(bestsellers(c.rows, c.starts[at], asked[at], days))
    (days,), sums = windows(lambda d: [right(0, d).sum()])
    return days, {d: x / len(asked[0].users) for d, (x,) in sums.items()}, len(asked[0].users), right(1, 14), right(1, days)


def sellers(a):
    commit = again.registered(a.registered)
    if SOLD in a.out.read_text():
        sys.exit(f"{a.out} has the section already")
    text, grid = [], []
    with ProcessPoolExecutor(a.jobs) as ex:
        ours, theirs = ([ex.submit(run, (a.work, name)) for name in again.CONFIRM] for run in (without, by_days))
        for name, x, y in zip(again.CONFIRM, ours, theirs):
            users, orders, x = x.result()
            days, before_, n, fourteen, taken = y.result()
            if (got := (f"{x.sum(1).mean():.4f}", f"{fourteen.sum(1).mean():.4f}")) != (WITHOUT[name], FOURTEEN[name]):
                sys.exit(f"{name} gives {got}, and the records have {WITHOUT[name], FOURTEEN[name]}")
            grid += [f"| {name} | {n:,} | {d} | {v:.4f} |{' taken' if d == days else ''} |" for d, v in before_.items()]
            for g, (lo, hi) in rankers.GROUPS.items():
                k = (orders >= lo) & (orders <= hi)
                for what, z in ((f"{days}, taken", taken), ("14", fourteen)):
                    change = "{:+.1%} ({:+.1%} to {:+.1%})".format(*ba.change_of(z[k].sum(1), x[k].sum(1), users[k]))
                    text.append(f"| {name} | {'one order or more' if g == 'all' else g} | {k.sum():,} | {what} | {z[k].sum(1).mean():.4f} | {x[k].sum(1).mean():.4f} | {change} |")
    with a.out.open("a") as f:
        f.write("\n".join([
            "", SOLD, "", f"`own_lists.py sellers` at {commit}, counted after the tables above, in no rule. New items alone, asked without `own`. The best sellers had 14 days, which nobody had chosen, and a look at Amazon found more with 7. So the 28 days before choose the days: of 3, 7, 14 and 28 those with the most right items, of equals the nearest to 14, and if the shortest or the longest is taken, the next one beyond is tried too. This is against recserve, since the best sellers can only gain by it on the days that choose. "
            "An item stands by the number of customers who bought it in the days before the request, of equals the lower ID.", "",
            "| shop | customers with | requests | days | best sellers, right of ten | recserve | recserve over them |", "|---|---|---:|---|---:|---:|---:|", *text, "",
            "Right items of ten on the 28 days before, by days:", "", "| shop | customers | days | right of ten | |", "|---|---:|---:|---:|---|", *grid]) + "\n")
    print(*text, *grid, sep="\n")


ANY = "## Best sellers with bought items allowed, and the places that BM25 leaves"
TAKEN = {("X5", True): (33, "2.6470"), ("X5", False): (32, "0.8143"), ("Ta-Feng", True): (6, "0.8121"), ("Ta-Feng", False): (24, "0.3188")}  # the settings of wider, and what they gave


def alone(rows, T, asked, setting, again_):
    """BM25's own items for each customer asked, up to ten."""
    with mock.patch.object(sh.load(HERE)[1], "best_sellers", lambda x: []):
        return unseen(rows, T, asked, setting, again_)


def places(a):
    """Of X5 or Ta-Feng, with bought items allowed or not: the days that THE RULE takes, the right items a customer of all that were tried on the 28 days before, those of the judged days by 14 and by the days taken, and of BM25 the share of its places left empty and its right items with either in them."""
    work, name, again_ = a
    c = again.case(name, HERE, work)
    asked = [Asked([r for r in c.rows if r[2] < T + SPAN], T) for T in c.starts]

    def right(at, days, lists=None):
        return asked[at].right(bestsellers(c.rows, c.starts[at], asked[at], days, again_, lists)).sum() / len(asked[at].users)
    (days,), sums = windows(lambda d: [right(0, d)])
    x = alone([r for r in c.rows if r[2] < c.starts[1] + SPAN], c.starts[1], asked[1], TAKEN[name, again_][0], again_)
    return days, {d: v for d, (v,) in sums.items()}, len(asked[1].users), {d: right(1, d) for d in (14, days)}, 1 - np.mean([len(i) for i in x]) / sh.K, {d: right(1, d, x) for d in (14, days)}


def everyone(a):
    commit = again.registered(a.registered)
    if ANY in a.out.read_text():
        sys.exit(f"{a.out} has the section already")
    if missing := [s for s in again.fetched(a.data.resolve(), False).values() if s not in (sh.ROOT / "bench-results/rankers/confirm.md").read_text()]:
        sys.exit(f"not the files of confirm.md: {missing}")
    again.orders_of_sets(a.data.resolve(), a.work, rankers.REST)
    text, grid, left = [], [], []
    with ProcessPoolExecutor(a.jobs) as ex:
        some = {(name, again_): ex.submit(places, (a.work, name, again_)) for name in again.CONFIRM for again_ in (True, False)}
        for (name, again_), y in some.items():
            days, before_, n, sold, empty, near = y.result()
            (setting, known), items = TAKEN[name, again_], "bought before or not" if again_ else "new alone"
            if (got := f"{near[14]:.4f}") != known or not again_ and f"{sold[14]:.4f}" != FOURTEEN[name]:
                sys.exit(f"{name}, {items}: BM25 gives {got} and the best sellers {sold[14]:.4f}, not as recorded")
            left.append(f"| {name} | {items} | {named((sh.load(HERE)[1].BM25 | WIDER)[setting])} | {empty:.2%} | {near[14]:.4f} | {days} | {near[days]:.4f} |")
            if again_:
                text += [f"| {name} | {n:,} | {d}{', taken' * (d == days)} | {v:.4f} | {KNOWN[name][0]} |" for d, v in sold.items()]
                grid += [f"| {name} | {d}{', taken' * (d == days)} | {v:.4f} |" for d, v in before_.items()]
    with a.out.open("a") as f:
        f.write("\n".join([
            "", ANY, "", f"`own_lists.py everyone` at {commit}, counted after the tables above, in no rule. The requests are the same, all customers. The best sellers are the same ten for everybody here, bought before or not, and the 28 days before choose their days by the rule above. recserve is `own` \"auto\"; its answers were deleted before this count, so there is no interval.", "",
            "| shop | requests | days | best sellers, right of ten | recserve |", "|---|---:|---|---:|---:|", *text, "",
            "On the 28 days before:", "", "| shop | days | right of ten |", "|---|---|---:|", *grid, "",
            "BM25 fills the places that it leaves empty with best sellers. How many these are with the settings of \"BM25 with more settings\", and what it finds with the best sellers of 14 days, as there, and of the days taken:", "",
            "| shop | items | setting | places left empty | right of ten, 14 days | days taken | right of ten with these |", "|---|---|---|---:|---:|---:|---:|", *left]) + "\n")
    print(*text, *grid, *left, sep="\n")


NAMES = {"most": "most", "a": "a", "b": "b", "c": "c", "picked": "picked", "auto": "`own` \"auto\""}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Simple lists of a customer's own purchases beside `own` \"auto\".")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("ask")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--middle", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--case", nargs="+", choices=JUDGED, default=list(JUDGED), metavar="NAME")
    s = sub.add_parser("before")
    s.add_argument("work", type=pathlib.Path)
    for step in ("table", "new", "wider", "sellers", "everyone"):
        s = sub.add_parser(step)
        if step in ("wider", "everyone"):
            s.add_argument("data", type=pathlib.Path)
        if step in ("wider", "sellers", "everyone"):
            s.add_argument("--jobs", type=int, default=4, help="how many parts at a time")
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--registered", required=True, metavar="COMMIT")
    a = p.parse_args()
    a.work = a.work.resolve()
    if a.step == "ask":
        ask(a)
    elif a.step == "before":
        print(*choices(a.work, every(a.work, before)), sep="\n")
    elif a.step == "new":
        new(a)
    elif a.step == "wider":
        wider(a)
    elif a.step == "sellers":
        sellers(a)
    elif a.step == "everyone":
        everyone(a)
    elif a.out.exists():
        sys.exit(f"{a.out} exists")
    else:
        table(a)
