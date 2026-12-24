"""Lists for shops whose customers buy again: where the right items are lost,
and which order of a customer's own items and new ones shows the most of them
(docs/DECISIONS.md, D190 to D194).

usage: again.py read WORK --shops DIR [--case NAME...] [--at N...] [--seed N...] [--late]
       again.py loss WORK OUT
       again.py order WORK OUT
       again.py late WORK OUT
       again.py gateway WORK OUT --old TREE --shops DIR [--case NAME...] [--at N...] [--seed N...] [--stop]
       again.py time WORK OUT --old TREE --shops DIR

DIR is tools/bundle of a worktree at aeedcf5, whose shops.py downloads and cuts
the orders of three shops; no line at or after a shop's validation cut is kept.
WORK keeps what the steps compute, none of which enters the repository, and the
same command goes on after a stop.

The periods are bundle_age.py's, 28 days each, all before the validation cut. A
request is a customer who buys in a period, asked for at its start; right is
every item bought in it, whether the customer had it before or not. read
replays what the builder and the gateway do and keeps, for each request and for
each one that teaches the ranker, the best new items with the ranker's scores,
the history with its times and the features of the customer's own items; and
the lists of implicit's BM25 without its filter, as the comparison of the shops
runs it. With --late the bundle of a period is asked for the next one, 28 days
old, by a gateway that has the events since. loss counts from these where today's own places miss what is bought
again, and order how many right items other orders of the own items show, in
fixed places and in one list with the new ones. late counts what read --late
kept. OUT must not exist.

gateway builds with the builder of this commit and asks its gateway without
own, with own 5 and with own "auto", and counts the same. TREE is a worktree at
90d69e4, the commit before "auto", with bin/gateway built in it, as here; with
seed 1 its builder and gateway get the same requests without own and with own 5,
and their answers must be the same but for the version's name. With --stop it
ends before it counts. A shop's name with -valid after it is its validation
period, for one look once the change is fixed. time asks the two gateways for a shop's last period with
bin/loadgen and gives the latencies.
"""

import argparse
import contextlib
import csv
import gzip
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import own
import short_histories as sh
import together

import numpy as np

SHOPS = tuple(ba.SHOPS)
VALID = "-valid"  # after a shop's name: its validation period in place of the ones before it
KEEP = 50  # new items kept of a request, the ranker's best
BM25 = {"uci": 1, "cosmetics": 6, "electronics": 6}  # the comparison's settings, chosen on new items (chosen.json)


def case(name, shops_dir, work):
    """bundle_age.py's periods of a shop, or its validation period, of whose file no line at or after the test cut is kept."""
    if not name.endswith(VALID):
        return ba.case(name, None, shops_dir, work)
    shops, _ = sh.load(shops_dir)
    shop, kept = shops.SHOPS[name.removesuffix(VALID)], work / name / "lines.csv.gz"
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(kept.with_suffix(".new"), "wt", newline="") as f:
            csv.writer(f).writerows(dict.fromkeys(r for r in shop.lines(work / name.removesuffix(VALID) / shop.file) if r[2] < shops.ms(shop.test)))
        kept.with_suffix(".new").rename(kept)
    with gzip.open(kept, "rt", newline="") as f:
        rows = [(u, i, int(t)) for u, i, t in csv.reader(f)]
    return ba.Case(shops.inputs(rows, shops.ms(shop.test), 1), [shops.ms(shop.valid)], True, build.BASELINE_ALS)


class Shown:
    """What the ranker reads of a request's new items and of the customer's own."""

    def __init__(self, vecs, reg, state):
        self.reader, self.state = ba.Reader(vecs, reg), state

    def ask(self, hist, ts):
        r, state = self.reader, self.state
        user = build.unit(build.fold_in(r.m, r.vecs, hist))
        src = build.streamed(state, ts, sh.W, True)
        cooc, pop = build.source_scores(src, hist)
        own, dots, pool = np.unique(hist), None, np.zeros(0, int)
        if user.any():
            dots = r.v @ user.astype(np.float64)
            left = np.where(r.some, dots, -np.inf)
            left[own] = -np.inf
            pool = np.flatnonzero(left >= np.partition(left, -build.VECTOR_TOP)[-build.VECTOR_TOP]) if len(left) > build.VECTOR_TOP else np.arange(len(left))
            pool = pool[np.isfinite(left[pool])]
            pool = pool[np.lexsort((pool, -left[pool]))[: build.VECTOR_TOP]]
        ids = np.array(sorted((set(cooc) | set(pop) | set(pool.tolist())) - set(own.tolist()) - {0}), dtype=np.int64)
        score = dots[ids] if dots is not None else np.array([max(cooc.get(i, 0.), pop.get(i, 0.)) for i in ids.tolist()])
        ids = ids[np.lexsort((ids, -score))[: build.RANKER_ROWS]]
        x = build.features(r.vecs, cooc, pop, hist, user if user.any() else None, np.concatenate([ids, own]), src.recency)
        return ids, x[: len(ids)], own, x[len(ids) :]


def bought_again(rows, ix):
    """Of each item: its customers, those who bought it at two moments or more, and the number, mean and mean square of the logarithms of the days between."""
    times = defaultdict(set)
    for u, i, t in rows:
        times[u, ix[i]].add(t)
    out = np.zeros((len(ix) + 1, 5))
    for (_, i), t in times.items():
        gaps = np.log1p(np.diff(sorted(t)) / fresh.DAY)
        out[i] += 1, len(gaps) > 0, len(gaps), gaps.sum(), (gaps * gaps).sum()
    return out


class Kept:
    """The arrays of requests: one entry for each in user, group, wanted; the new items of request r at new_at[r] : new_at[r + 1], its history at hist_at, its own items at own_at."""

    def __init__(self):
        self.of = defaultdict(list)

    def add(self, user, group, ts, bought, ids, scores, own, x, hist, times, about):
        o = self.of
        by = np.lexsort((ids, -scores))[:KEEP]
        for k, v in (("user", user), ("group", group), ("wanted", len(bought)), ("ts", ts), ("n_new", len(by)), ("n_own", len(own)), ("n_hist", len(hist))):
            o[k].append(v)
        want = np.fromiter(bought, int, len(bought))
        for k, v in (("new", ids[by].astype(np.int32)), ("score", scores[by]), ("new_right", np.isin(ids[by], want)), ("own", own.astype(np.int32)),
                     ("own_right", np.isin(own, want)), ("own_x", x), ("about", about[own].astype(np.float32)), ("hist", np.asarray(hist, np.int32)), ("times", np.asarray(times, np.int64))):
            o[k].append(v)

    def arrays(self, prefix):
        flat = ("new", "score", "new_right", "own", "own_right", "own_x", "about", "hist", "times")
        return {prefix + k: np.concatenate(v) if k in flat else np.array(v) for k, v in self.of.items()}


def read(a):
    """The requests of one period with the bundle that the builder makes at its start, as the gateway reads them, and those that teach the ranker."""
    name, at, seed, shops_dir, work, late = a
    out = work / ("late" if late else "read") / name / f"{seed}-{at + late}.npz"  # by the period asked for
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    c = case(name, shops_dir, work)
    T = c.starts[at]
    known = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    first, second = ba.split.cuts([t for *_, t in known])
    train, valid = known[:first], known[first:second]
    ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    reg = c.als["regularization"]

    # What teaches the ranker: each customer of the middle file with events in the oldest, at their first event in the middle one.
    shown, history = Shown(build.als_vectors(train, ix, c.als), reg, fresh.State(train + valid, ix, c.retention)), together.timed(train, ix)
    wanted, begin = defaultdict(set), {}
    for u, i, t in valid:
        wanted[u].add(ix[i])
        begin[u] = min(t, begin.get(u, t))
    asked, before = [], {u for u, _, _ in train}
    for u in sorted(before & set(wanted)):
        h, t, *_ = history(u, begin[u])
        if len(h):
            asked.append((u, begin[u], h, t, shown.ask(h.tolist(), begin[u])))
    teach = [(x, y) for u, _, _, _, (ids, x, *_) in asked if (y := np.isin(ids, list(wanted[u]))).any()]
    w, b = ba.fitted([(x, y, 1) for x, y in teach], lambda x, _: x)
    lessons, about = Kept(), bought_again(train, ix)
    for u, ts, h, t, (ids, x, mine, mine_x) in asked:
        lessons.add(u, 0, ts, wanted[u], ids, x.astype(np.float64) @ w + b, mine, mine_x, h, t, about)

    # The period's requests, on the bundle of every event before it, or before the period that precedes it.
    vecs, T = build.als_vectors(known, ix, c.als), T + late * ba.SPAN
    seen = [r for r in c.rows if c.starts[at] - ba.EXPORT <= r[2] < T]
    shown, history = Shown(vecs, reg, fresh.State(seen, ix, c.retention)), together.timed(seen, ix)
    orders, bought = defaultdict(set), defaultdict(set)
    for u, i, t in c.rows:
        if t < T:
            orders[u].add(t)
        elif t < T + ba.SPAN:
            bought[u].add(ix.get(i, 0))  # 0 for an item first sold in the period
    requests, about, strange = Kept(), bought_again(known, ix), np.array(shown.state.best_sellers(T, sh.W, sh.K))
    for u in sorted(set(bought) & set(orders)):
        h, t, *_ = history(u, T)
        if len(h):
            ids, x, mine, mine_x = shown.ask(h.tolist(), T)
            scores = x.astype(np.float64) @ w + b
        else:  # nothing within the retention: the best sellers, as a stranger gets them
            ids, scores, mine, mine_x = strange, -np.arange(len(strange), dtype=float), np.zeros(0, int), np.zeros((0, 8), np.float32)
        requests.add(u, min(len(orders[u]), 2), T, bought[u] - {0}, ids, scores, mine, mine_x, h, t, about)
    together.save(out, weights=np.append(w, b), items=len(ix), customers=len({u for u, _, _ in known}), **lessons.arrays("l_"), **requests.arrays(""))
    print(name, seed, at, f"{len(asked)} lessons, {len(requests.of['user'])} requests, {time.time() - began:.0f} s", flush=True)


def rival(a):
    """The lists of implicit's BM25 with each of the comparison's six settings, bought items allowed, as right items of each request in the order of read."""
    name, at, shops_dir, work = a
    out = work / "bm25" / name / f"{at}.npz"
    if out.exists():
        return
    began = time.time()
    shops, theirs = sh.load(shops_dir)
    c = case(name, shops_dir, work)
    T = c.starts[at]
    known, bought = [r for r in c.rows if r[2] < T], defaultdict(set)
    for u, i, t in c.rows:
        if T <= t < T + ba.SPAN:
            bought[u].add(i)
    had = theirs.had(shops.Input(None, T, known, []))
    users = sorted(set(bought) & set(had))
    x, right = shops.Input(None, T, known, users), []
    for n in theirs.BM25:
        got = theirs.bm25(x, n, 1, None, True)[n]
        right.append([(len(set(got[u]) & bought[u] & had[u]), len(set(got[u]) & bought[u] - had[u]), len(set(got[u]) & had[u])) for u in users])
    together.save(out, user=np.array(users), right=np.array(right, np.int16))  # setting, request, (own right, new right, own shown)
    print(name, at, "BM25", f"{len(users)} requests, {time.time() - began:.0f} s", flush=True)


def job(a):
    return a[0](a[1])


# What read kept, and lists made of it


class Requests:
    """The requests of one file of read, or with lessons those that teach. Of each own item, over all requests in a row: whose it is (of), the times it was bought (n), the days since the last (days), its place in the history (last), whether it was right (y)."""

    def __init__(self, path, lessons=False):
        p = "l_" if lessons else ""
        d = {k.removeprefix(p): v for k, v in np.load(path).items() if k.startswith("l_") == lessons}
        self.d, self.size = d, len(d["ts"])
        self.of, self.new_of, by = (np.repeat(np.arange(self.size), d[k]) for k in ("n_own", "n_new", "n_hist"))
        base = int(max(d["own"].max(initial=0), d["hist"].max(initial=0))) + 1
        self.event = np.searchsorted(self.of * base + d["own"], by * base + d["hist"])  # the own item of each line of a history
        m = len(self.of)
        self.n = np.bincount(self.event, minlength=m)
        self.last, bought = np.zeros(m, int), np.zeros(m, np.int64)
        np.maximum.at(self.last, self.event, np.arange(len(self.event)))
        np.maximum.at(bought, self.event, d["times"])
        self.days = (d["ts"][self.of] - bought) / fresh.DAY
        self.y, self.new_y = d["own_right"], d["new_right"]

    def shown(self, own, new, k=sh.K):
        """The k best of each request by the scores of the own and of the new items: how many are own and right, new and right, and own; and whether each own item is among them."""
        of, score = np.concatenate([self.of, self.new_of]), np.concatenate([own, new])
        by = np.lexsort((np.arange(len(of)), -score, of))
        place = np.arange(len(of)) - np.searchsorted(of[by], of[by])
        top = np.zeros(len(of), bool)
        top[by[place < k]] = True
        mine, other = top[: len(self.of)], top[len(self.of) :]
        return np.stack([np.bincount(of[: len(mine)], mine & self.y, self.size), np.bincount(self.new_of, other & self.new_y, self.size),
                         np.bincount(self.of, mine, self.size)], 1), mine

    def first(self, own, k, of=sh.K):
        """shown, of the first of places, where the first k places, one number or one for each request, go to the own items of the highest score and the others to the new ones, as own does."""
        by = np.lexsort((-own, self.of))
        place = np.empty(len(by), int)
        place[by] = np.arange(len(by)) - np.searchsorted(self.of, self.of)
        return self.shown(np.where(place < np.broadcast_to(k, self.size)[self.of], 1e9 - place, -1e9), self.d["score"], of)

    def today(self):
        """The order of own (D092): the times bought, then the latest first."""
        return self.n + self.last / (len(self.event) + 1)


GROUPS = {"several orders": 2, "one order": 1}


def files(work, name, step="read"):
    """The files of read by period, one for each seed."""
    by = defaultdict(list)
    for f in sorted((work / step / name).glob("*.npz")):
        by[int(f.stem.split("-")[1])].append(f)
    return dict(sorted(by.items()))


def bm25(work, name, at, users, setting=None):
    d = np.load(work / "bm25" / name / f"{at}.npz")
    assert (d["user"] == users).all()
    return d["right"][(setting or BM25[name.removesuffix(VALID)]) - 1].astype(float)


def labels(edges):
    return [f"{a} to {b}" if a < b else f"{a}" for a, b in zip([1, *(e + 1 for e in edges)], edges)] + [f"more than {edges[-1]}"]


LOSS = {"own items": [1, 5, 10, 20, 50, 100], "times bought": [1, 2, 4, 8], "days since the last time": [7, 28, 56, 112, 224]}


SPLIT, ITEMS = "the best number of places for each customer, known afterwards", "the best items for each customer, known afterwards"


def loss_of(a):
    """For a shop's period: right items by system and request, what the requests are, and for each way to cut the own items the counts of items, bought again, shown and right, shown and wrong, and of requests."""
    work, name, at, paths = a
    by_seed = []
    for path in paths:
        r = Requests(path)
        order, one = r.today(), {}
        for k in range(sh.K + 1):
            one[f"own {k}"], _ = r.first(order, k)
        best = np.stack([one[f"own {k}"][:, :2].sum(1) for k in range(sh.K + 1)], 1).argmax(1)
        one[SPLIT], _ = r.first(order, best)
        one[ITEMS], _ = r.shown(np.where(r.y, 2e9, -1e9), np.where(r.new_y, 1e9, 0) + r.d["score"])
        by_seed.append(one)
    right = {k: np.mean([o[k] for o in by_seed], 0) for k in by_seed[0]} | {"BM25": bm25(work, name, at, r.d["user"])}
    about = {"user": r.d["user"], "group": r.d["group"], "wanted": np.bincount(r.of, r.y, r.size), "own": r.d["n_own"], "best": best}
    _, mine = r.first(order, 5)  # the own items shown do not hang on the seed
    cuts = {}
    for what, values in (("own items", r.d["n_own"][r.of]), ("times bought", r.n), ("days since the last time", np.maximum(np.ceil(r.days), 1))):
        at_, size = np.searchsorted(LOSS[what], values), len(LOSS[what]) + 1
        cuts[what] = np.stack([np.bincount(at_, v, size) for v in (np.ones(len(at_)), r.y, mine & r.y, mine & ~r.y)] + [np.zeros(size)], 1)
    some = r.d["n_own"][r.d["n_own"] > 0]
    cuts["own items"][:, 4] = np.bincount(np.searchsorted(LOSS["own items"], some), minlength=len(LOSS["own items"]) + 1)
    return right, about, cuts


def by_shop(run, work, step="read"):
    """{shop: what run gives for each of its periods}."""
    jobs = [(work, name, at, paths) for name in SHOPS for at, paths in files(work, name, step).items()]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        done = list(ex.map(run, jobs))
    return {name: [d for j, d in zip(jobs, done) if j[1] == name] for name in SHOPS}


def joined(dicts):
    return {k: np.concatenate([d[k] for d in dicts]) for k in dicts[0]}


def right_and_interval(x, users):
    """The mean of a column of right items with its 95% interval over the customers."""
    return "{:.4f} ({:.4f} to {:.4f})".format(x.mean(), *np.percentile(sh.resampled([x], users)[:, 0], [2.5, 97.5]))


def loss(work, out):
    text = ["# Where the right items are lost", "",
            f"`again.py loss` at {sh.head()}, from what `again.py read` computed: the lists that the builder and the gateway of this commit give in the periods of 28 days before each shop's validation cut, asked for at a period's start. "
            f"Right is every item that the customer buys in the period, had before or not. The mean over three seeds of ALS. 95% intervals over {sh.RESAMPLES:,} draws of the customers."]
    for name, periods in by_shop(loss_of, work).items():
        right, about = (joined([p[k] for p in periods]) for k in (0, 1))
        cuts = {what: sum(p[2][what] for p in periods) for what in LOSS}
        g, of = about["group"], right["own 5"]
        fixed = {k: max(range(sh.K + 1), key=lambda n: right[f"own {n}"][g == k, :2].sum()) for k in GROUPS.values()}
        text += ["", f"## `{name}`", "", "| | " + " | ".join(f"{n}, {(g == k).sum():,} requests" for n, k in GROUPS.items()) + " |", "|---|" + "---|" * len(GROUPS)]
        rows = [("own items in the history, the median", lambda k: f"{np.median(about['own'][k]):.0f}"),
                ("of them bought again in the period, a customer", lambda k: f"{about['wanted'][k].mean():.3f}"),
                ("of these shown by `own` 5", lambda k: f"{of[k, 0].mean():.3f}"),
                ("places that `own` 5 gives to own items, and to ones not bought", lambda k: f"{of[k, 2].mean():.2f}, {(of[k, 2] - of[k, 0]).mean():.2f}"),
                ("right new items at `own` 0 and at `own` 5", lambda k: f"{right['own 0'][k, 1].mean():.3f}, {of[k, 1].mean():.3f}")]
        text += [f"| {what} | " + " | ".join(f(g == k) for k in GROUPS.values()) + " |" for what, f in rows]
        text += ["", "Right items among the ten, own + new, and all with the interval:", "", "| | " + " | ".join(GROUPS) + " |", "|---|" + "---|" * len(GROUPS)]
        systems = {"`own` 0": lambda k: "own 0", "`own` 5": lambda k: "own 5", "the best fixed `own`": lambda k: f"own {fixed[k]}", f"BM25 without its filter, setting {BM25[name]}": lambda k: "BM25",
                   SPLIT: lambda k: SPLIT, ITEMS: lambda k: ITEMS}
        for what, system in systems.items():
            cells = []
            for k in GROUPS.values():
                x, u = right[system(k)][g == k], about["user"][g == k]
                cells.append(f"{x[:, 0].mean():.3f} + {x[:, 1].mean():.3f}, {right_and_interval(x[:, :2].sum(1), u)}" + (f", at {fixed[k]}" if "fixed" in what else ""))
            text.append(f"| {what} | " + " | ".join(cells) + " |")
        text += ["", "How many places the best split gives to own items, in percent of the customers with ten own items or more, for 0 to 10 places: "
                 + ", ".join(f"{x:.0f}" for x in np.bincount(about["best"][about["own"] >= sh.K], minlength=sh.K + 1) / max((about["own"] >= sh.K).sum(), 1) * 100) + ". Of equals the lowest."]
        for what, edges in LOSS.items():
            text += ["", f"| {what} | " + ("requests | " if what == "own items" else "") + "own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |", "|---|" + "---:|" * (6 if what == "own items" else 5)]
            for label, (n, y, hit, miss, asked) in zip(labels(edges), cuts[what]):
                if not n:
                    continue
                text.append(f"| {label} | " + (f"{asked:,.0f} | " if what == "own items" else "") + f"{n:,.0f} | {y:,.0f} ({y / max(n, 1):.1%}) | {y - hit:,.0f} ({(y - hit) / max(y, 1):.0%}) | {hit + miss:,.0f} | {miss:,.0f} ({miss / max(hit + miss, 1):.0%}) |")
    sh.write(out, text)


# Orders of the own items


HALF_LIVES = (14, 28, 56, 112)  # days
TIFU = 7, .9, .7  # groups, and what a step back costs within one and between them: Hu et al.'s for Ta-Feng (Table 3, and Garcarz et al., arXiv:2402.17925)
PRIOR = 10  # customers added to an item's own, at the shop's mean


def published(r, about, learned):
    """A score of each own item by each of the published ways that a gateway can count from a history and one small table, above 0. about is bought_again's of the own items; learned the requests from which the shop's rates come."""
    d, m = r.d, len(r.of)
    days = (np.repeat(d["ts"], d["n_hist"]) - d["times"]) / fresh.DAY  # of each line of a history
    by = np.repeat(np.arange(r.size), d["n_hist"])
    new_order = np.concatenate([[True], (by[1:] != by[:-1]) | (d["times"][1:] != d["times"][:-1])]) if len(by) else np.zeros(0, bool)
    order = np.cumsum(new_order) - 1
    orders = np.bincount(by[new_order], minlength=r.size)
    place = order - (np.cumsum(orders) - orders)[by]  # from 0, the first order
    out = {"times bought, the latest first among equals (D092)": r.today() + 1, "the latest first": 1 / (1 + r.days)}
    for h in HALF_LIVES:
        out[f"times bought, each worth half after {h} days"] = np.bincount(r.event, .5 ** (days / h), m)
    groups, within, between = TIFU
    size = np.ceil(orders / np.minimum(groups, orders).clip(1))[by]
    back = orders[by] - 1 - place
    out["TIFU-KNN's vector of the customer, without neighbours"] = np.bincount(r.event, within ** (back % size) * between ** (back // size), m)
    customers, repeaters, gaps, total, squares = about.T
    whole = about.sum(0)
    rcp = (repeaters + PRIOR * whole[1] / max(whole[0], 1)) / (customers + PRIOR)
    out["how many of the item's customers bought it again (RCP)"] = rcp
    mean = whole[3] / max(whole[2], 1)
    spread = max(whole[4] / max(whole[2], 1) - mean * mean, .01)
    mu = (total + PRIOR * mean) / (gaps + PRIOR)
    var = (squares + PRIOR * (spread + mean * mean)) / (gaps + PRIOR) - mu * mu
    x = np.log1p(r.days)
    out["RCP by the item's usual days between (ATD)"] = rcp * np.exp(-(x - mu) ** 2 / (2 * var)) / np.sqrt(var) / (1 + r.days) + 1e-12
    first = np.full(m, 0.)
    np.maximum.at(first, r.event, days)
    alpha, beta = learned
    flat = (r.n + alpha) / (first + beta)
    out["RCP by the customer's own rate (PG)"] = rcp * flat
    usual = (first - r.days) / np.maximum(r.n - 1, 1)
    bent = (r.n + alpha) / (first - r.days + 2 * np.abs(usual - r.days) + beta)
    out["RCP by that rate, highest at the customer's usual days between (MPG)"] = rcp * np.where((r.n > 1) & (r.days < 2 * usual), bent, flat)
    return out


def rates(r):
    """The gamma distribution, by its moments, of the times a day at which the customers of the requests buy what they bought twice or more."""
    first = np.zeros(len(r.of))
    np.maximum.at(first, r.event, (np.repeat(r.d["ts"], r.d["n_hist"]) - r.d["times"]) / fresh.DAY)
    x = (r.n / np.maximum(first, 1))[r.n > 1]
    if len(x) < 2 or not x.var():
        return 1., 100.
    return x.mean() ** 2 / x.var(), x.mean() / x.var()


FEATURES = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES]


def back(r):
    """How many lines of the history came after the item's last."""
    return np.cumsum(r.d["n_hist"])[r.of] - 1 - r.last


def columns(r, about):
    return dict(zip(FEATURES, r.d["own_x"].astype(np.float64).T)) | {"times": np.log1p(r.n), "since": np.log1p(back(r)), "days": np.log1p(r.days),
                                                                     "rcp": np.log((about[:, 1] + .5) / (about[:, 0] + 5))}


CHOSEN = "the ranker's, times"
# The columns that a row of weights for own items reads.
ROWS = {
    "times": ["times"], "times, days": ["times", "days"], "times, since": ["times", "since"], "times, window_count": ["times", "window_count"],
    "times, window_count, vector_score": ["times", "window_count", "vector_score"], "the ranker's": FEATURES, CHOSEN: [*FEATURES, "times"],
    "the ranker's, times, since": [*FEATURES, "times", "since"], "the ranker's, times, days": [*FEATURES, "times", "days"], "the ranker's, times, rcp": [*FEATURES, "times", "rcp"],
    **{f"the ranker's less {f}, times": [g for g in FEATURES if g != f] + ["times"] for f in FEATURES},
}
FIRST = 5  # of the ten places, for a page that shows few


def regression(x, y):
    """build.fit_ranker's logistic regression on the rows x."""
    return build.fit_ranker([(x, y)])


def orders_of(a):
    """The right items of every way of a shop's period: {way: [request, (own right, new right, own shown)]}, a mean over the seeds."""
    work, name, at, paths = a
    sums = defaultdict(float)
    for path in paths:
        lesson, r = Requests(path, True), Requests(path)
        place = np.arange(len(lesson.new_of)) - np.searchsorted(lesson.new_of, lesson.new_of)
        rivals = place < sh.K  # the new items of a lesson that own ones compete with
        new = r.d["score"] + build.level(lesson.d["score"][rivals], lesson.new_y[rivals])
        ways, today = {}, r.today()
        for k in range(sh.K + 1):
            ways[f"own {k}"] = r.first(today, k)[0]
        mine, theirs = lesson.d["about"].astype(np.float64), r.d["about"].astype(np.float64)
        learned = rates(lesson)
        scores, taught = published(r, theirs, learned), published(lesson, mine, learned)
        for what, s in scores.items():
            w, c = regression(np.log(taught[what])[:, None], lesson.y)
            for k in PLACES:
                ways[f"{what} | {k} places"] = r.first(s, k)[0]
            ways[f"{what} | one list"] = r.shown(np.log(s) * w[0] + c, new)[0]
        x, z = columns(lesson, mine), columns(r, theirs)
        for what, some in ROWS.items():
            w, c = regression(np.column_stack([x[f] for f in some]), lesson.y)
            s = np.column_stack([z[f] for f in some]) @ w + c
            ways[f"weights for {what} | one list"], _ = r.shown(s, new)
            if what == CHOSEN:
                for k in PLACES:
                    ways[f"weights for {what} | {k} places"] = r.first(s, k)[0]
                ways[f"weights for {what} | one list, the ranker's score as it is"] = r.shown(s, r.d["score"])[0]
                ways["first: today's `own` 5"] = r.first(today, 5, FIRST)[0]
                ways["first: the chosen one, likeliest first"] = r.shown(s, new, FIRST)[0]
                ways["first: the chosen one, own items first"] = r.first(s, ways[f"weights for {what} | one list"][:, 2], FIRST)[0]
        for what, v in ways.items():
            sums[what] = sums[what] + v / len(paths)
    for n in range(1, 7):
        sums[f"BM25 without its filter, setting {n}"] = bm25(work, name, at, r.d["user"], n)
    return dict(sums), r.d["user"], r.d["group"]


PLACES = (5, 8, 10)


def order(work, out):
    shops = {name: (joined([p[0] for p in some]), np.concatenate([p[1] for p in some]), np.concatenate([p[2] for p in some])) for name, some in by_shop(orders_of, work).items()}
    text = ["# Orders of a customer's own items", "", f"`again.py order` at {sh.head()}, from what `again.py read` computed. Right items among the ten, own + new, and the mean number of own items shown. The mean over three seeds of ALS.", "",
            "In 5, 8 or 10 places the own items stand first, by the score that the row names, and new ones fill the rest. In one list both kinds stand by how likely they are to be bought: a logistic regression on the requests that teach the ranker turns a score into that, "
            "and the ranker's scores are moved until the ten best new items of those requests are bought as often as they say.", "", f"The chosen one is: weights for {CHOSEN}, one list."]
    chosen = f"weights for {CHOSEN} | one list"
    text += ["", "## The chosen one against the others", "", f"The difference in right items with its 95% interval over {sh.RESAMPLES:,} draws of the customers, and the ratio. The best fixed `own` and the best setting of BM25 are the best for these very requests.", "",
             "| shop | customers with | requests | the chosen one | less `own` 5 | less the best fixed `own` | less BM25, the comparison's setting | less BM25, its best setting |", "|---|---|---:|---:|---|---|---|---|"]
    for name, (ways, users, group_of) in shops.items():
        for group, g in GROUPS.items():
            k = group_of == g
            total = {w: x[k, :2].sum(1) for w, x in ways.items()}
            fixed = max((f"own {n}" for n in range(sh.K + 1)), key=lambda w: total[w].sum())
            rival = max((w for w in total if w.startswith("BM25")), key=lambda w: total[w].sum())
            cells = []
            for other in ("own 5", fixed, f"BM25 without its filter, setting {BM25[name]}", rival):
                drawn = sh.resampled([total[chosen], total[other]], users[k])
                cells.append("{:+.4f} ({:+.4f} to {:+.4f}), {:.2f} times".format((total[chosen] - total[other]).mean(), *np.percentile(drawn[:, 0] - drawn[:, 1], [2.5, 97.5]), total[chosen].sum() / total[other].sum()))
            cells[1] += f", at {fixed.split()[1]}"
            cells[3] += f", setting {rival.split()[-1]}"
            text.append(f"| `{name}` | {group} | {k.sum():,} | {total[chosen].mean():.4f} | " + " | ".join(cells) + " |")
    text += ["", f"## The first {FIRST} of the ten places", "", "Right items there. Own items first is a list whose number of own places is that of the one list.", "", "| | " + " | ".join(f"`{n}`, {group}" for n in shops for group in GROUPS) + " |", "|---|" + "---:|" * len(shops) * 2]
    for way in [w for w in shops[SHOPS[0]][0] if w.startswith("first: ")]:
        text.append(f"| {way.removeprefix('first: ')} | " + " | ".join(f"{ways[way][group_of == g, :2].sum(1).mean():.4f}" for ways, _, group_of in shops.values() for g in GROUPS.values()) + " |")
    for group, g in GROUPS.items():
        text += ["", f"## Every order, customers with {group}", "", "| | " + " | ".join(f"`{n}`, {(s[2] == g).sum():,} requests" for n, s in shops.items()) + " |", "|---|" + "---|" * len(shops)]
        for way in [w for w in shops[SHOPS[0]][0] if not w.startswith("first: ")]:
            cells = []
            for ways, _, group_of in shops.values():
                x = ways[way][group_of == g]
                cells.append(f"{x[:, :2].sum(1).mean():.4f} ({x[:, 0].mean():.3f} + {x[:, 1].mean():.3f}, {x[:, 2].mean():.1f})")
            text.append(f"| {way.replace(' | ', ', ')} | " + " | ".join(cells) + " |")
    sh.write(out, text)


def auto_of(lesson, r):
    """The lists of `own` "auto", as build.own_weights and the gateway make them."""
    w, c = regression(np.column_stack([lesson.d["own_x"], np.log1p(lesson.n)]), lesson.y)
    rivals = np.arange(len(lesson.new_of)) - np.searchsorted(lesson.new_of, lesson.new_of) < sh.K
    return r.shown(np.column_stack([r.d["own_x"], np.log1p(r.n)]) @ w + c, r.d["score"] + build.level(lesson.d["score"][rivals], lesson.new_y[rivals]))[0]


def late_of(a):
    """Of a period asked of the bundle of the one before: the right items of `own` 5, of "auto" and of BM25 fitted on the day."""
    work, name, at, paths = a
    got = []
    for path in paths:
        r = Requests(path)
        got.append({"`own` 5": r.first(r.today(), 5)[0], "`own` \"auto\"": auto_of(Requests(path, True), r)})
    return {k: np.mean([g[k] for g in got], 0) for k in got[0]} | {"BM25 without its filter, fitted anew": bm25(work, name, at, r.d["user"])}, r.d["user"], r.d["group"], len(paths)


def late(work, out):
    text = ["# With a bundle 28 days old", "", f"`again.py late` at {sh.head()}, from what `again.py read --late` computed: each period asked, at its start, of the bundle that was built at the start of the period before, by a gateway that has the events since. "
            f"Right items among the ten, own + new, and the mean number of own items shown. Differences with their 95% interval over {sh.RESAMPLES:,} draws of the customers.", ""]
    for name, some in by_shop(late_of, work, "late").items():
        ways, users, group = joined([p[0] for p in some]), np.concatenate([p[1] for p in some]), np.concatenate([p[2] for p in some])
        if name == SHOPS[0]:
            text += [f"| shop, {some[0][3]} seed{'s' if some[0][3] > 1 else ''} | customers with | requests | " + " | ".join(ways) + " | \"auto\" less `own` 5 | \"auto\" less BM25 |", "|---|---|---:|" + "---|" * (len(ways) + 2)]
        five, auto, rival_ = ways
        for what, g in GROUPS.items():
            k = group == g
            cells = [f"{x[k, :2].sum(1).mean():.4f} ({x[k, 0].mean():.3f} + {x[k, 1].mean():.3f}, {x[k, 2].mean():.1f})" for x in ways.values()]
            for other in (five, rival_):
                x, y = ways[auto][k, :2].sum(1), ways[other][k, :2].sum(1)
                drawn = sh.resampled([x, y], users[k])
                cells.append("{:+.4f} ({:+.4f} to {:+.4f}), {:.2f} times".format((x - y).mean(), *np.percentile(drawn[:, 0] - drawn[:, 1], [2.5, 97.5]), x.sum() / y.sum()))
            text.append(f"| `{name}` | {what} | {k.sum():,} | " + " | ".join(cells) + " |")
    sh.write(out, text)


# Through the gateway


ASKED = {"without own": None, "own 5": 5, "own auto": "auto"}
CPUS = os.cpu_count()


def written(work, shops_dir, name, at):
    """The three files that split.py makes of what is known at the start of a shop's period, that start, the customers with an order before it who buy in it, and what each has bought before and buys."""
    c = case(name, shops_dir, work)
    T, to = c.starts[at], work / "gateway" / name / str(at)
    known = [r for r in c.rows if r[2] < T]
    had, bought = defaultdict(set), defaultdict(set)
    for u, i, t in c.rows:
        if t < T:
            had[u].add(i)
        elif t < T + ba.SPAN:
            bought[u].add(i)
    if not (to / "split/Shop.test.csv.gz").exists():
        to.mkdir(parents=True, exist_ok=True)
        with open(to / "orders.csv", "w", newline="") as f:
            csv.writer(f).writerows([["customer_id", "item_id", "timestamp"], *(r for r in known if r[2] >= T - ba.EXPORT)])
        with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
            ba.split.main([str(to / "orders.csv"), str(to / "split"), "--category", "Shop"])
    return to, T, sorted(set(had) & set(bought)), had, bought, [r for r in c.rows if T <= r[2] < T + ba.SPAN]


def through(a):
    """Asks for one period with one seed, and keeps the answers."""
    name, at, seed, old, shops_dir, work = a
    out = work / "gateway" / name / str(at) / f"{seed}.json"
    if out.exists():
        return
    began = time.time()
    to, T, users, *_ = written(work, shops_dir, name, at)
    files, got = [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")], {}
    for tag, tree in {"new": sh.ROOT, **({"old": old} if seed == 1 else {})}.items():
        with tempfile.TemporaryDirectory(dir=to) as d:
            d = pathlib.Path(d)
            version = sh.bundle(tree, to / "split", d / "bundle", "Shop", seed, **sh.SHOP)
            with own.gateway(d, version, files, (sh.free_port(), sh.free_port()), (), tree / "bin/gateway") as c:
                for how, places in ASKED.items():
                    if tag == "new" or how != "own auto":
                        more = {} if places is None else {"own": places}
                        got[f"{tag}, {how}"] = [[(i["id"], i["score"], i.get("own", False)) for i in own.ask(c, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, **more)] for u in users]
    out.write_text(json.dumps({"users": users, **got}))
    print(name, at, seed, f"{len(users)} requests, {time.time() - began:.0f} s", flush=True)


def answered(a):
    """{way: [request, (own right, new right, own shown)]}, a mean over the seeds, the customers, their groups, how many answers of the old gateway were asked for again and how many differ, and how many lists of "auto" hold the items of read's replay."""
    work, shops_dir, name, at, seeds = a
    to, T, users, had, bought, _ = written(work, shops_dir, name, at)
    sums, same, replayed = defaultdict(float), [0, 0], [0, 0]
    for seed in seeds:
        d = json.loads((to / f"{seed}.json").read_text())
        for how in ASKED:
            sums[how] = sums[how] + np.array([[sum(i in bought[u] & had[u] for i, _, _ in items), sum(i in bought[u] - had[u] for i, _, _ in items), sum(mine for *_, mine in items)]
                                              for u, items in zip(users, d[f"new, {how}"])]) / len(seeds)
            if f"old, {how}" in d:
                same[0] += len(users)
                same[1] += sum(x != y for x, y in zip(d[f"new, {how}"], d[f"old, {how}"]))
        if name.endswith(VALID):  # read keeps no replay of it
            continue
        r, lesson = (Requests(work / "read" / name / f"{seed}-{at}.npz", which) for which in (False, True))
        assert r.d["user"].tolist() == users
        x = auto_of(lesson, r)
        got = np.array([[sum(i in bought[u] & had[u] for i, _, _ in items), sum(i in bought[u] - had[u] for i, _, _ in items), sum(m for *_, m in items)] for u, items in zip(users, d["new, own auto"])])
        replayed[0] += len(users)
        replayed[1] += int((x == got).all(1).sum())
    orders = defaultdict(set)
    for u, _, t in case(name, shops_dir, work).rows:
        if t < T:
            orders[u].add(t)
    sums["BM25 without its filter"] = bm25(work, name, at, np.array(users))
    return dict(sums), np.array(users), np.array([min(len(orders[u]), 2) for u in users]), same, replayed


def gateway(a):
    jobs = [(name, at, seed, a.old.resolve(), a.shops, a.work) for seed in a.seed for name in a.case for at in a.at or range(len(case(name, a.shops, a.work).starts))]
    valid = {name: (name, 0, a.shops, a.work) for name in a.case if name.endswith(VALID)}
    for name in valid:
        case(name, a.shops, a.work)  # writes its lines before the processes read them
    with ProcessPoolExecutor(CPUS) as ex:
        list(ex.map(job, [*((rival, v) for v in valid.values()), *((through, j) for j in jobs)]))
    if a.stop:
        return
    text = ["# The customers' own items, through the gateway", "", f"`again.py gateway` at {sh.head()}, beside {sh.head(a.old.resolve())}. Right items among the ten, own + new, and the mean number of own items shown, for the customers who buy in a period and had bought before it, asked for at its start: the builder and the gateway themselves, over {len(a.seed)} seed{'s' if len(a.seed) > 1 else ''} of ALS. "
            f"Differences with their 95% interval over {sh.RESAMPLES:,} draws of the customers.", "",
            "| shop | customers with | requests | without own | `own` 5 | `own` \"auto\" | BM25, the comparison's setting | \"auto\" less `own` 5 | \"auto\" less BM25 |", "|---|---|---:|---|---|---|---|---|---|"]
    same, replayed = np.zeros(2, int), np.zeros(2, int)
    for name in a.case:
        with ProcessPoolExecutor(CPUS) as ex:
            got = list(ex.map(answered, [(a.work, a.shops, name, at, a.seed) for at in sorted({j[1] for j in jobs if j[0] == name})]))
        ways, users, group = joined([g[0] for g in got]), np.concatenate([g[1] for g in got]), np.concatenate([g[2] for g in got])
        same, replayed = same + sum(np.array(g[3]) for g in got), replayed + sum(np.array(g[4]) for g in got)
        for what, g in GROUPS.items():
            k, cells = group == g, []
            for x in ways.values():
                cells.append(f"{x[k, :2].sum(1).mean():.4f} ({x[k, 0].mean():.3f} + {x[k, 1].mean():.3f}, {x[k, 2].mean():.1f})")
            auto = ways["own auto"][k, :2].sum(1)
            for other in ("own 5", "BM25 without its filter"):
                x = ways[other][k, :2].sum(1)
                drawn = sh.resampled([auto, x], users[k])
                cells.append("{:+.4f} ({:+.4f} to {:+.4f}), {:.2f} times".format((auto - x).mean(), *np.percentile(drawn[:, 0] - drawn[:, 1], [2.5, 97.5]), auto.sum() / x.sum()))
            text.append(f"| `{name}` | {what} | {k.sum():,} | " + " | ".join(cells) + " |")
    text += ["", f"Answers without own and with `own` 5, asked of the gateway before too, each on the bundle of its own builder, seed 1: {same[0]:,}, of which {same[1]:,} differ in an item, a score or a mark."]
    if replayed[0]:
        text += ["", f"Lists of \"auto\" with as many right own, right new and own items as `order.md`'s replay has: {replayed[1]:,} of {replayed[0]:,}."]
    sh.write(a.out, text)


RATE, WARMUP, SECONDS, ROUNDS = 200, "3s", "15s", 3


def timed_of(a):
    """The latencies of the two gateways on a shop's last period, a request for each line that the customers buy in it, at its time, by bin/loadgen on one CPU and the gateway on the others."""
    text = ["# What a request with own takes", "", f"`again.py time` at {sh.head()}, beside {sh.head(a.old.resolve())}. bin/loadgen at {RATE} requests a second for {SECONDS} after {WARMUP}, `k` 10, on CPU 0, a gateway on the other {CPUS - 1}, on the machine that computed the rest. "
            f"A request for each line of the shop's last period, at its time, on the bundle of its start, with the histories in the process and no result cache. In milliseconds, the median of {ROUNDS} rounds, and the lowest to the highest. The gateways take turns.", "",
            "| shop | lines in the history, the median | gateway | asked | p50 | p99 |", "|---|---:|---|---|---:|---:|"]
    for name in SHOPS:
        at = len(case(name, a.shops, a.work).starts) - 1
        to, T, _, _, _, lines = written(a.work, a.shops, name, at)
        files = [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
        lengths = {}
        with gzip.open(files[0], "rt") as f0, gzip.open(files[1], "rt") as f1, gzip.open(files[2], "rt") as f2:
            for f in (f0, f1, f2):
                for u, *_, t in csv.reader(f):
                    if t.isdigit() and int(t) >= T - 365 * fresh.DAY:
                        lengths[u] = min(lengths.get(u, 0) + 1, build.HISTORY)
        with gzip.open(to / "asked.csv.gz", "wt", newline="") as f:
            csv.writer(f).writerows([build.COLUMNS, *((u, i, 1, t) for u, i, t in lines)])
        found, trees = defaultdict(list), {"before": a.old.resolve(), "now": sh.ROOT}
        with tempfile.TemporaryDirectory(dir=to) as d:
            d, versions = pathlib.Path(d), {}
            for tag, tree in trees.items():
                (d / tag).mkdir()
                versions[tag] = sh.bundle(tree, to / "split", d / tag / "bundle", "Shop", **sh.SHOP)
            os.sched_setaffinity(0, range(1, CPUS))  # the gateways', which inherit it
            for _ in range(ROUNDS):
                for tag, tree in trees.items():
                    port = sh.free_port()
                    with own.gateway(d / tag, versions[tag], files, (port, sh.free_port()), ("-cache-size", "0"), tree / "bin/gateway"):
                        for how in ("0", "5", *(["auto"] if tag == "now" else [])):
                            report = d / "report.json"
                            subprocess.run(["taskset", "-c", "0", sh.ROOT / "bin/loadgen", "-addr", f"127.0.0.1:{port}", "-split", to / "asked.csv.gz", "-rate", str(RATE), "-warmup", WARMUP,
                                            "-duration", SECONDS, "-k", str(sh.K), "-own", how, "-out", report], check=True, stdout=subprocess.PIPE)
                            r = json.loads(report.read_text())
                            if not r["valid"] or set(r["outcomes"]) != {"recommend_ok"}:
                                sys.exit(f"{name} {tag} own {how}: {r['outcomes']} {r.get('problems')}")
                            found[tag, how].append(r["latency_us"]["reply"])
        for (tag, how), got in found.items():
            cells = ["{:.2f} ({:.2f} to {:.2f})".format(*(np.array([np.median(x), min(x), max(x)]) / 1000)) for x in ([g[p] for g in got] for p in ("p50", "p99"))]
            text.append(f"| `{name}` | {np.median([lengths.get(u, 0) for u, *_ in lines]):.0f} | {tag} | " + ("without own" if how == "0" else f"`own` {how}") + " | " + " | ".join(cells) + " |")
        print(name, flush=True)
    sh.write(a.out, text)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Lists for shops whose customers buy again (D190 to D194).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("read")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s.add_argument("--case", nargs="+", choices=SHOPS, default=SHOPS)
    s.add_argument("--at", nargs="+", type=int)
    s.add_argument("--seed", nargs="+", type=int, default=[1, 2, 3])
    s.add_argument("--late", action="store_true", help="ask each bundle for the period after its own")
    for step, run in (("loss", loss), ("order", order), ("late", late)):
        s = sub.add_parser(step)
        s.set_defaults(run=run)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
    for step, run in (("gateway", gateway), ("time", timed_of)):
        s = sub.add_parser(step)
        s.set_defaults(run=run)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
        s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        if step == "gateway":
            s.add_argument("--case", nargs="+", choices=[*SHOPS, *(n + VALID for n in SHOPS)], default=SHOPS)
            s.add_argument("--at", nargs="+", type=int)
            s.add_argument("--seed", nargs="+", type=int, default=[1, 2, 3])
            s.add_argument("--stop", action="store_true", help="ask for every answer and count nothing")
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step in ("loss", "order", "late"):
        sys.exit(a.run(a.work, a.out))
    a.shops = a.shops.resolve()
    if a.step != "read":
        sys.exit(a.run(a))
    size = {name: len(case(name, a.shops, a.work).starts) for name in a.case}
    spans = {name: a.at or range(size[name]) for name in a.case}
    todo = [(rival, (name, at, a.shops, a.work)) for name in a.case for at in spans[name]]
    todo += [(read, (name, at, seed, a.shops, a.work, a.late)) for seed in a.seed for name in a.case for at in spans[name] if at + a.late < size[name]]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(job, todo))
