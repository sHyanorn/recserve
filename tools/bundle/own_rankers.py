"""Which of a customer's own items they will buy again: rankers for them beside
today's row of weights, on the same requests (docs/DECISIONS.md, D204 to D208).

usage: own_rankers.py lines WORK --shops DIR [--x5 ZIP] [--case NAME...]
       own_rankers.py read WORK --shops DIR [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       own_rankers.py left WORK OUT
       own_rankers.py general WORK
       own_rankers.py fit WORK --half 0|1 [--case NAME...] [--seed N...] [--jobs N]
       own_rankers.py settings|choose|judge WORK OUT
       own_rankers.py cost WORK OUT
       own_rankers.py gateway WORK OUT --shops DIR

A study: nothing of the product is changed or read by the product. DIR is
tools/bundle of a worktree at aeedcf5, as again.py has it. The cases are the
three shops' periods before their validation cuts and, of X5's customers,
those whose ID has a SHA-256 that leaves 2, 3 or 4 when divided by 20, each
remainder a shop of its own with the last two periods of 28 days. ZIP is X5's
file as D194 names it. WORK keeps what the steps compute, none of which
enters the repository, and the same command goes on after a stop.

lines writes the orders of the cases. read replays what the builder and the
gateway do, as again.py's does, and keeps of each request, and of each one
that teaches, every candidate's features and those of the customer's own
items. left counts what today's list misses. general learns the weights that a
shop with few requests starts from. fit teaches the rankers of SYSTEMS and
counts their right items. settings tries others on a few periods of the half
that chooses. choose compares them on that half, and judge applies the
registered rule to the other one, on which fit teaches the chosen one alone.
cost times the rankers: run it with nothing beside it. gateway holds the
replay against the gateway's own answers and figures. OUT must not exist.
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
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import short_histories as sh
import together

import lightgbm
import numpy as np

SHOPS = tuple(ba.SHOPS)
RESTS = (2, 3, 4)  # of X5's customers by again.PART; 0 and 1 were read before, 5 and up are for a confirmation
X5 = tuple(f"X5-{rest}" for rest in RESTS)
CASES = (*SHOPS, *X5)
SEEDS = (1, 2, 3)
NAMES = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES]


def home(name, work):
    """Where again.py finds a case: its name there and its WORK."""
    return ("X5", work / "x5" / name.split("-")[1]) if name in X5 else (name, work)


def case(name, shops_dir, work):
    theirs, at = home(name, work)
    return again.case(theirs, shops_dir, at)


def lines(work, shops_dir, x5, names):
    """The orders of the cases, as again.py and D194 read and clean them."""
    if some := [n for n in names if n in X5 and not (work / "x5" / n.split("-")[1] / "X5/lines.csv.gz").exists()]:
        if not x5:
            sys.exit("--x5 names X5's file")
        with ProcessPoolExecutor(len(some)) as ex:
            list(ex.map(cards, [(x5, work, n) for n in some]))
    for name in names:
        c = case(name, shops_dir, work)
        days = [str(np.datetime64(t, "ms").astype("datetime64[D]")) for t in c.starts]
        print(name, f"{len(c.rows):,} lines of {len({u for u, *_ in c.rows}):,} customers, {len(days)} periods from {days[0]} to {days[-1]}", flush=True)


def cards(a):
    path, work, name = a
    rest = int(name.split("-")[1])
    again.keep_lines(work / "x5" / str(rest) / "X5/lines.csv.gz", again.cards(path, rest))


# What the builder and the gateway read


FLAT = ("new", "new_right", "new_x", "new_had", "own", "own_right", "own_x", "about", "hist", "times")  # a row for each item or line; the rest has one for each request


class Kept:
    """Requests as again.Requests reads them, but with every candidate and its features, new and own items by ID."""

    def __init__(self):
        self.of = defaultdict(list)

    def add(self, hist, times, about, ids, x, right, own, own_x, own_right, had=(), **one):
        """ids and own are the candidates and the history's items; had, of the candidates, those that the customer bought before all the same, too long ago for the history."""
        by = np.argsort(ids, kind="stable")
        one |= {"n_new": len(ids), "n_own": len(own), "n_hist": len(hist)}
        many = {"new": ids[by].astype(np.int32), "new_x": x[by], "new_right": right[by], "new_had": np.isin(ids[by], list(had)), "own": own.astype(np.int32), "own_x": own_x, "own_right": own_right,
                "about": about[own].astype(np.float32), "hist": np.asarray(hist, np.int32), "times": np.asarray(times, np.int64)}
        assert many.keys() == set(FLAT)
        for k, v in (one | many).items():
            self.of[k].append(v)

    def arrays(self, prefix):
        return {prefix + k: np.concatenate(v) if k in FLAT else np.array(v) for k, v in self.of.items()}


def lessons_of(known, ix, c, state):
    """The requests that build.main reads to teach a bundle of the events known, as Kept, those of customers without a history last; and as build.ranker_queries has them, those that teach the ranker and those with a history. The newest tenth is the labels, and every count and vector is of the events before it."""
    _, second = ba.split.cuts([t for *_, t in known])
    train, labels = known[:second], known[second:]
    vecs, _, user_vector, *_ = build.als_model(train, ix, c.als, "onnx")
    lessons, history, about, begin, kept = {}, together.timed(train, ix), again.bought_again(train, ix), {}, Kept()
    queries = build.ranker_queries(vecs, lambda ts: build.streamed(state, ts, sh.W, True), build.sequences(train, ix), labels, ix, user_vector, build.retained(train, ix, c.retention), build.MOST, lessons)
    for u, _, t in labels:
        begin[u] = min(t, begin.get(u, t))
    for u, (x, y, ids, _, wanted, own_x, own_y) in lessons.items():
        h, times, orders, _ = history(u, begin[u])
        kept.add(h, times, about, ids, x, y, np.unique(h), own_x, own_y, user=u, ts=begin[u], orders=orders, wanted=len(wanted))
    for u in sorted(queries.keys() - lessons.keys()):  # nothing within the retention
        x, y, ids, _, wanted = queries[u]
        kept.add([], [], about, ids, x, y, np.zeros(0, int), np.zeros((0, x.shape[1] + 1), np.float32), np.zeros(0, bool), user=u, ts=begin[u], orders=0, wanted=len(wanted))
    kept.table = about
    return kept, queries, list(lessons.values()), labels


def requests_of(rows, known, T, ix, c, state):
    """The customers who buy in the 28 days from T and had bought before, asked for at T, as the gateway reads them with a bundle of the events known."""
    vecs, encoder, *_ = build.als_model(known, ix, c.als, "onnx")
    v, encoder, history, about = vecs.astype(np.float64), build.session(encoder), together.timed(known, ix), again.bought_again(known, ix)
    src = build.streamed(state, T, sh.W, True)
    src = src._replace(row=functools.cache(src.row))
    orders, had, bought = defaultdict(set), defaultdict(set), defaultdict(set)
    for u, i, t in rows:
        if t < T:
            orders[u].add(t)
            had[u].add(ix.get(i, 0))
        elif t < T + ba.SPAN:
            bought[u].add(ix.get(i, 0))  # 0 for an item first sold in the period, or not in the export
    strange, kept = np.array(state.best_sellers(T, sh.W, sh.K)), Kept()
    for u in sorted(set(bought) & set(orders)):
        want, before = bought[u] - {0}, had[u] - {0}
        h, times, *_ = history(u, T)
        if len(h):
            uv = build.encode(encoder, h.tolist())
            uv = uv if uv.any() else None  # the gateway's encoder rounds otherwise than the vectors that teach
            ids, _, x = build.ranker_input(v, src, h.tolist(), uv)
            own, own_x = build.own_input(v, src, h.tolist(), uv)
        else:  # nothing within the retention: a stranger, who gets the best sellers
            ids, x, own, own_x = strange, np.zeros((len(strange), len(NAMES))), np.zeros(0, int), np.zeros((0, len(NAMES) + 1))
            x[:, NAMES.index("popular_score")] = 1 / np.arange(1, len(strange) + 1)
        gone = before - set(h.tolist())  # bought before, and dropped from the history
        kept.add(h, times, about, ids, np.float32(x), np.isin(ids, list(want)), own, np.float32(own_x), np.isin(own, list(want)), gone, user=u, ts=T, orders=len(orders[u]), wanted=len(want),
                 again=len(want & before), gone=len(want & gone))
    kept.table = about
    return kept


def read(a):
    """The requests of one period and those that teach the bundle built at its start, with the new items' scores by today's ranker and, of those that teach, by one that did not learn from them."""
    name, at, seed, shops_dir, work = a
    out = work / "read" / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    c = case(name, shops_dir, work)
    T = c.starts[at]
    known = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    state = fresh.State(known, ix, c.retention)
    taught, queries, lessons, labels = lessons_of(known, ix, c, state)
    if not labels[-1][2] < T:
        sys.exit("a label of the lessons lies in the period that is counted")
    graph, stats = build.train_ranker(list(queries.values()), len(NAMES))
    unseen = build.unseen_scores(lessons, len(NAMES))
    own = build.own_weights(lessons, unseen)
    unseen = [s[np.argsort(q[2], kind="stable")] for q, s in zip(lessons, unseen)]
    unseen += [np.full(n, np.nan, np.float32) for n in taught.of["n_new"][len(lessons) :]]
    asked = requests_of(c.rows, known, T, ix, c, state)
    x = np.concatenate(asked.of["new_x"])
    graph = graph.SerializeToString()
    score = build.session(graph).run(["score"], {"features": x})[0]
    strange = np.repeat(np.array(asked.of["n_hist"]) == 0, asked.of["n_new"])
    score[strange] = x[strange, NAMES.index("popular_score")]
    together.save(out, model=stats["model"], teach=stats["requests"], graph=np.frombuffer(graph, np.uint8), own_npy=own if own is not None else np.zeros(0), l_score=np.concatenate(unseen), score=score, l_table=taught.table, table=asked.table, **taught.arrays("l_"), **asked.arrays(""))
    print(name, seed, at, f"{stats['model']} of {stats['requests']} requests, {len(lessons)} lessons, {len(asked.of['user'])} requests, {time.time() - began:.0f} s", flush=True)


class Asked(again.Requests):
    """again.Requests of one file of read, new and own items by ID, so that a tie goes to the lower one."""

    def __init__(self, path, lessons=False):
        super().__init__(path, lessons)
        self.path = path

    def top(self, own, new, k=sh.K):
        """The rows, own ones and after them new ones, of the k best of each request by the scores of both, by request and place; ties to the lower ID, as the gateway has them."""
        of, score, ids = np.concatenate([self.of, self.new_of]), np.concatenate([own, new]), np.concatenate([self.d["own"], self.d["new"]])
        by = np.lexsort((ids, -score, of))
        place = np.arange(len(of)) - np.searchsorted(of[by], of[by])
        return by[place < k]

    def right(self, own, new, k=sh.K):
        """Of each request's k best: how many are own and right, new and right, and own."""
        by, m = self.top(own, new, k), len(self.of)
        mine, other = by[by < m], by[by >= m] - m
        return np.stack([np.bincount(self.of[mine], self.y[mine], self.size), np.bincount(self.new_of[other], self.new_y[other], self.size), np.bincount(self.of[mine], minlength=self.size)], 1)

    def today_auto(self):
        """The scores of own and new items for `own` "auto" of today: own.npy's and the trees'."""
        w = self.d["own_npy"]
        return build.own_scores(w, self.d["own_x"]) if len(w) else np.full(len(self.of), -np.inf), self.d["score"].astype(np.float64)


GATEWAY = (("uci", 15), ("uci", 4), ("electronics", 5), ("cosmetics", 1), (X5[0], 1))  # the periods whose answers are asked of the gateway, with the first seed


def through(a):
    name, at, shops_dir, work = a
    theirs, there = home(name, work)
    if not (there / "gateway" / theirs / str(at) / f"{SEEDS[0]}.json").exists():
        again.through((theirs, at, SEEDS[0], None, shops_dir, there))


def held_against(a):
    """Of a period: requests, answers of the gateway without own and with own "auto" that hold the replay's items in its places, and the largest difference of a score."""
    name, at, shops_dir, work = a
    theirs, there = home(name, work)
    c = case(name, shops_dir, work)
    T = c.starts[at]
    ids = [None, *sorted({i for _, i, t in c.rows if T - ba.EXPORT <= t < T})]
    r, got = Asked(work / "read" / name / f"{SEEDS[0]}-{at}.npz"), json.loads((there / "gateway" / theirs / str(at) / f"{SEEDS[0]}.json").read_text())
    assert r.d["user"].tolist() == got["users"]
    own, new = r.today_auto()
    items, m, out = np.concatenate([r.d["own"], r.d["new"]]), len(r.of), []
    of, scores = np.concatenate([r.of, r.new_of]), np.concatenate([own, new])
    for how, mine in (("new, without own", np.full(m, -np.inf)), ("new, own auto", own)):
        by = r.top(mine, new)
        by = by[np.isfinite(np.concatenate([mine, new])[by])]
        by = by[np.lexsort((np.arange(len(by)), by >= m, of[by]))]  # own items first, as the answer has them
        same, apart = 0, 0.
        for answer, some, long in zip(got[how], np.split(by, np.cumsum(np.bincount(of[by], minlength=r.size))[:-1]), r.d["n_hist"]):
            if ok := [(i, mine_) for i, _, mine_ in answer][: len(some)] == [(ids[items[j]], bool(j < m)) for j in some]:
                same += 1
                if long:  # a stranger's scores are places
                    apart = max(apart, max((abs(s - scores[j]) for (_, s, _), j in zip(answer, some)), default=0.))
        out.append((same, apart))
    return name, at, r.size, out


# `own` "auto" of the builder and the gateway over all of the shops' periods and three seeds, for customers with several orders and with one: bench-results/again/gateway-trees.md on pm-rs-rank at 0723018
BASELINE = {"uci": (3.2689, 2.0480), "electronics": (.1691, .1092), "cosmetics": (.8033, .6223)}


def baseline(work):
    """The same of the replay."""
    rows = []
    for name, theirs in BASELINE.items():
        some = [[(r.d["orders"], r.right(*r.today_auto())[:, :2].sum(1)) for r in map(Asked, paths)] for paths in files(work, name).values()]
        orders, right = np.concatenate([x[0][0] for x in some]), np.concatenate([np.mean([y for _, y in x], 0) for x in some])
        for what, k, their in (("several orders", orders > 1, theirs[0]), ("one order", orders == 1, theirs[1])):
            rows.append(f"| `{name}` | {what} | {k.sum():,} | {their:.4f} | {right[k].mean():.4f} |")
    return rows


def gateway(work, out, shops_dir):
    """Holds the replay's lists against the answers of the builder and the gateway of here."""
    jobs = [(name, at, shops_dir, work) for name, at in GATEWAY]
    with ProcessPoolExecutor(2) as ex:
        list(ex.map(through, jobs))
        done = list(ex.map(held_against, jobs))
    sh.write(out, ["# The replay against the gateway", "", f"`own_rankers.py gateway` at {sh.head()}: the answers of the builder and the gateway themselves, seed {SEEDS[0]} of ALS, against the lists that the replay of `read` makes of today's trees and own.npy. An answer is the same if it holds the same items in the same places, each marked `own` or not.", "",
                   "| case | period | requests | without `own`, the same | the largest difference of a score | `own` \"auto\", the same | the largest difference of a score |", "|---|---:|---:|---:|---:|---:|---:|",
                   *(f"| `{name}` | {at} | {n:,} | " + " | ".join(f"{same:,} | {apart:.1e}" for same, apart in some) + " |" for name, at, n, some in done), "",
                   "## All periods of the three shops", "", "Right items of `own` \"auto\" by the gateway, from bench-results/again/gateway-trees.md on pm-rs-rank at 0723018, and by the replay, three seeds of ALS each.", "", "| shop | customers with | requests | the gateway | the replay |", "|---|---|---:|---:|---:|", *baseline(work)])


# What today's list misses


GROUPS = {"one order": (1, 1), "2 to 5 orders": (2, 5), "more than 5": (6, 10**9)}  # before the request
SETS = {**{n: (n,) for n in SHOPS}, "X5": X5}  # X5's three samples are read as one supermarket


def files(work, name):
    """The files of read by period, one for each seed."""
    by = defaultdict(list)
    for f in sorted((work / "read" / name).glob("*-*.npz")):
        by[int(f.stem.split("-")[1])].append(f)
    return dict(sorted(by.items()))


def count(rows, y, size):
    return np.bincount(rows, y, size).astype(float)


def left_of(paths):
    """Of a period's requests, a mean over the seeds, what today's `own` "auto" shows and what other orders of the same items would, the right ones known."""
    some = []
    for path in paths:
        r = Asked(path)
        own, new = r.today_auto()
        got = r.right(own, new)
        mine, other = count(r.of, r.y, r.size), count(r.new_of, r.new_y, r.size)
        fixed = [r.first(own, k)[0] for k in range(sh.K + 1)]
        ordered, split = (np.stack(x, 1) for x in ([np.minimum(mine, k) + x[:, 1] for k, x in enumerate(fixed)], [x[:, :2].sum(1) for x in fixed]))
        some.append({"right, bought before": got[:, 0], "right, new": got[:, 1], "own items shown": got[:, 2], "own items": r.d["n_own"], "bought again": mine, "new ones among the candidates": other,
                     "own items in a perfect order, in today's places": np.minimum(mine, got[:, 2]) + got[:, 1], "own items in a perfect order, in the best places": ordered.max(1),
                     "both as today, in the best places": split.max(1), "a perfect order of all": np.minimum(mine + other, sh.K), "a perfect order of all, bought before": np.minimum(mine, sh.K),
                     "bought before, but dropped from the history": r.d["gone"]})
    return {k: np.mean([x[k] for x in some], 0) for k in some[0]} | {"orders": r.d["orders"], "user": r.d["user"]}


def left(work, out):
    text = ["# What is left to win", "", f"`own_rankers.py left` at {sh.head()}, from what `read` computed: today's trees for new items and own.npy for own ones, `own` \"auto\", ten places, a request for each customer who buys in the 28 days from a period's start and had bought before. "
            f"Right is every item bought in them. A mean over the seeds of ALS that a set's title names. X5 is the three samples together. Orders are those before the request.", ""]
    rows = ["requests", "own items in the history, the median", "own items bought again", "today: bought before + new", "today, all", "own items shown", "own items in a perfect order, in today's places", "both as today, in the best places", "own items in a perfect order, in the best places",
            "a perfect order of all", "bought before, but dropped from the history"]
    for name, cases in SETS.items():
        jobs = [paths for n in cases for paths in files(work, n).values()]
        seeds = set.intersection(*({f.stem.split("-")[0] for f in paths} for paths in jobs))
        with ProcessPoolExecutor(2) as ex:
            some = list(ex.map(left_of, [[f for f in paths if f.stem.split("-")[0] in seeds] for paths in jobs]))
        d = {k: np.concatenate([x[k] for x in some]) for k in some[0]}
        parts = {"all": np.ones(len(d["orders"]), bool), **{g: (d["orders"] >= lo) & (d["orders"] <= hi) for g, (lo, hi) in GROUPS.items()}}
        text += [f"## `{name}`, {len(jobs)} periods, {len(seeds)} seed{'s' if len(seeds) > 1 else ''}", "", "| | " + " | ".join(parts) + " |", "|---|" + "---:|" * len(parts)]
        d["today, all"] = d["right, bought before"] + d["right, new"]
        for row in rows:
            cells = []
            for k in parts.values():
                if row == "requests":
                    cells.append(f"{k.sum():,}")
                elif "median" in row:
                    cells.append(f"{np.median(d['own items'][k]):.0f}")
                elif "+" in row:
                    cells.append("{:.4f} + {:.4f}".format(d["right, bought before"][k].mean(), d["right, new"][k].mean()))
                else:
                    x = d["bought again" if row == "own items bought again" else row][k].mean()
                    cells.append(f"{x:.4f}" + (f", {x / d['today, all'][k].mean():.2f} times" if "perfect" in row or "best" in row else ""))
            text.append(f"| {row} | " + " | ".join(cells) + " |")
        text.append("")
    sh.write(out, text)


# Rankers


TIMES = len(NAMES)  # the column of ln(1 + how often the customer bought it), as own.npy has it
MORE = ["since", "repeats", "again_share"]  # what the gateway can count of the history that it reads, and a number for each item in the bundle
TIMED = ["days", "orders_since", "rhythm"]  # what needs the times of the history, which the store holds and a read does not return
COLUMNS = [*NAMES, "times", *MORE, *TIMED]
PRIOR = again.PRIOR  # customers at the shop's mean added to an item's own
FAR = 365.  # days since the last purchase of an item that the history does not hold
RISING = {*build.RISING, "times", "again_share"}  # the numbers whose rise never lowers a score of trees over own items
WITH_MORE = tuple(range(TIMES + 1 + len(MORE)))


def again_share(table):
    """Of each item the logarithm of the share of its customers who bought it at two moments or more, drawn to the shop's mean."""
    customers, repeaters = table[:, 0], table[:, 1]
    return np.log((repeaters + PRIOR * max(repeaters.sum(), .5) / max(customers.sum(), 1)) / (customers + PRIOR))


def matrices(r):
    """The rows of COLUMNS of the own and of the new items of an Asked. A new item was bought 0 times, and longer ago than the history goes back."""
    d, m, n = r.d, len(r.of), len(r.new_of)
    share, lines_ = again_share(d["table"].astype(np.float64)), np.maximum(d["n_hist"], 1)
    by = np.repeat(np.arange(r.size), d["n_hist"])
    start = np.ones(len(by), bool)
    start[1:] = (by[1:] != by[:-1]) | (d["times"][1:] != d["times"][:-1])  # of an order
    order, orders = np.cumsum(start), np.bincount(by[start], minlength=r.size)  # the number of each line's order over all requests
    first = np.full(m, np.iinfo(np.int64).max)
    np.minimum.at(first, r.event, d["times"])
    usual = ((d["ts"][r.of] - first) / fresh.DAY - r.days) / np.maximum(r.n - 1, 1)  # days between two purchases of the item
    repeats = 1 - d["n_own"] / lines_
    own = np.column_stack([d["own_x"], np.log1p(again.back(r)), repeats[r.of], share[d["own"]],
                           np.log1p(r.days), np.log1p(np.cumsum(orders)[r.of] - order[r.last]), np.where(r.n > 1, np.log((1 + r.days) / (1 + usual)), 0)])
    one = np.ones(n)
    new = np.column_stack([d["new_x"], 0 * one, np.log1p(d["n_hist"])[r.new_of], repeats[r.new_of], share[d["new"]], np.log1p(FAR) * one, np.log1p(orders)[r.new_of], 0 * one])
    return own.astype(np.float32), new.astype(np.float32)


class Taught:
    """What the requests that teach a bundle hold: the own and the new items, and the line through the trees' scores that says how likely the best new ones are."""

    def __init__(self, path):
        self.r = r = Asked(path, True)
        self.own, self.new = matrices(r)
        by = np.lexsort((np.arange(len(r.new_of)), -r.d["score"], r.new_of))  # those of a customer without a history, whose scores are none, last
        place = np.arange(len(by)) - np.searchsorted(r.new_of[by], r.new_of[by])
        best = by[(place < build.RANKED) & (r.d["n_hist"] > 0)[r.new_of[by]]]
        self.slope, self.bias = build.line(r.d["score"][best], r.new_y[best]) if r.y.any() else (1., 0.)

    def enough(self):
        return len(np.unique(self.r.of[self.r.y])) >= build.LEAST


def as_graph(params, x, y, group, columns, rising, rounds=build.ROUNDS, start=None):
    """The scorer that the gateway would run of trees over some of COLUMNS, and its graph. start holds a score of each row that they are added to."""
    data = lightgbm.Dataset(x, y.astype(int), group=group, init_score=start)
    rises = [int(COLUMNS[c] in rising) for c in columns]
    fitted = lightgbm.train({**build.TREES, "monotone_constraints": rises, "seed": build.SEED, **params}, data, rounds)
    graph = build.tree_ranker(fitted).SerializeToString()
    sess = build.session(graph)
    return (lambda z: sess.run(["score"], {"features": z[:, columns].astype(np.float32)})[0].astype(np.float64)), graph


def own_weights(t, columns):
    """D191's row of weights, with more columns or fewer."""
    w, b = build.fit_logistic(t.own[:, columns], t.r.y)
    return (lambda z: z[:, columns].astype(np.float64) @ w + b), None


def own_trees(t, columns, rounds=build.ROUNDS, **more):
    """Trees that say how likely each own item is, as a logit; the row of weights where few requests teach."""
    if not t.enough():
        return own_weights(t, columns)
    return as_graph({"objective": "binary", **more}, t.own[:, columns], t.r.y, None, columns, RISING, rounds)


def trees_on_weights(t, columns, rounds):
    """Trees that learn what the row of weights gets wrong, added to it."""
    row, _ = own_weights(t, columns)
    trees, graph = as_graph({"objective": "binary"}, t.own[:, columns], t.r.y, None, columns, RISING, rounds, row(t.own))
    return (lambda z: row(z) + trees(z)), graph


def own_lists(t, columns):
    """Trees that order the own items of one customer against each other, and a line through their scores for how likely each is."""
    size, right = np.bincount(t.r.of, minlength=t.r.size), np.bincount(t.r.of, t.r.y, t.r.size)
    teach = ((right > 0) & (right < size))[t.r.of]
    trees, graph = as_graph({}, t.own[teach][:, columns], t.r.y[teach], np.unique(t.r.of[teach], return_counts=True)[1], columns, RISING)
    w, b = build.fit_logistic(trees(t.own)[:, None], t.r.y)
    return (lambda z: trees(z) * w[0] + b), graph


def one_ranker(t, columns, each=False, general=None, others=build.OTHERS, **more):
    """One ranker for own and new items: as build.train_ranker, on lists of both. With each, others of the own and of the new items that were not wanted, else others of all."""
    r = t.r
    of, y, x = np.concatenate([r.of, r.new_of]), np.concatenate([r.y, r.new_y]), np.concatenate([t.own, t.new])[:, columns]
    size, wanted = np.bincount(of, minlength=r.size), np.bincount(of, y, r.size)
    teach = np.flatnonzero((wanted > 0) & (wanted < size))[: build.MOST]  # they are in an order drawn at random
    kept = np.isin(of, teach)
    if len(teach) < build.LEAST:
        by = np.flatnonzero(kept)[np.argsort(of[kept], kind="stable")]
        w = build.fit_linear(x[by].astype(np.float64), y[by], np.bincount(of[by], minlength=r.size)[teach], general[list(columns)])
        return (lambda z: z[:, columns].astype(np.float64) @ w), None
    kind = np.arange(len(of)) < len(r.of) if each else np.zeros(len(of), bool)
    by = np.lexsort((np.where(y, -1, np.random.default_rng(build.SEED).random(len(y))), kind, of))
    by = by[kept[by]]
    part = of[by] * 2 + kind[by]
    start = np.flatnonzero(np.concatenate([[True], part[1:] != part[:-1]]))
    place = np.arange(len(by)) - np.repeat(start, np.diff([*start, len(by)]))
    right = np.bincount(of[y] * 2 + kind[y], minlength=2 * r.size)[part]
    by = by[place < others + right]
    by = by[np.argsort(of[by], kind="stable")]
    params = {**more}
    return as_graph(params, x[by], y[by], np.unique(of[by], return_counts=True)[1], columns, build.RISING, params.pop("rounds", build.ROUNDS))


class System(NamedTuple):
    fit: Callable | None  # None for today's
    columns: tuple = ()
    more: dict = {}
    code: int = 2  # what there is to write and to keep, today's 2: without own.npy less, with a number for each item in the bundle more, with trees for own items beside the others' more, with the times of the history the most


NOW = tuple(range(TIMES + 1))  # the numbers that own.npy reads today: the ranker's and the times bought
ALL = tuple(range(len(COLUMNS)))
GENERAL = NOW, WITH_MORE, ALL  # the rows of general.npz
SYSTEMS = {
    "today": System(None),
    "one ranker": System(one_ranker, NOW, {}, 1),
    "one ranker, 100 others of each kind": System(one_ranker, NOW, {"each": True}, 1),
    "weights, three more numbers": System(own_weights, WITH_MORE, {}, 3),
    "one ranker, three more numbers": System(one_ranker, WITH_MORE, {}, 4),
    "one ranker, three more numbers, 100 others of each kind": System(one_ranker, WITH_MORE, {"each": True}, 4),
    "trees for own items": System(own_trees, NOW, {}, 5),
    "trees for own items, three more numbers": System(own_trees, WITH_MORE, {}, 6),
    "one ranker, and the times of the history": System(one_ranker, ALL, {"each": True}, 7),
    "trees for own items, and the times of the history": System(own_trees, ALL, {}, 8),
}


# Other settings of the trees, looked at on the half that chooses alone, to see whether trees do no better than the row because they are set badly.
SETTINGS = {
    "today": System(None), "weights, three more numbers": SYSTEMS["weights, three more numbers"], "weights, and the times of the history": System(own_weights, ALL),
    **{f"weights and {what} alone": System(own_weights, (*NOW, COLUMNS.index(c))) for c, what in (("again_share", "the share of who buys the item again"), ("since", "the lines after the last purchase"), ("repeats", "the share of repeats among the customer's lines"))},
    **{f"trees for own items{more}, {rounds} trees, {leaf:,} rows in a leaf, L2 {pull}": System(own_trees, columns, {"rounds": rounds, "min_data_in_leaf": leaf, "lambda_l2": pull})
       for more, columns in (("", NOW), (", three more numbers", WITH_MORE)) for rounds, leaf, pull in ((100, 500, 1.), (300, 500, 1.), (300, 2000, 1.), (300, 100, 10.))},
    "trees for own items, three more numbers, by request": System(own_lists, WITH_MORE),
    "trees on top of the weights, three more numbers": System(trees_on_weights, WITH_MORE, {"rounds": 100}),
    "one ranker, three more numbers, 600 trees": System(one_ranker, WITH_MORE, {"rounds": 600}),
    "one ranker, three more numbers, 15 leaves": System(one_ranker, WITH_MORE, {"num_leaves": 15}),
    "one ranker, three more numbers, 300 others": System(one_ranker, WITH_MORE, {"others": 300}),
    "one ranker, and the times of the history, 100 others of all": System(one_ranker, ALL),
}
SET_ON = (("uci", 2), ("uci", 6), ("uci", 10), ("uci", 14), ("X5-2", 0))


def set_of(a):
    """The right items of each request of one period by the settings, with the first seed."""
    work, name, at = a
    assert half_of(name, at) == 0
    build.SEED, path = SEEDS[0], work / "read" / name / f"{SEEDS[0]}-{at}.npz"
    t, r = Taught(path), Asked(path)
    own, new = matrices(r)
    return {n: r.right(*scored(system, t, r, own, new, None)[:2])[:, :2].sum(1) for n, system in SETTINGS.items()}


def settings(work, out):
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(set_of, [(work, n, at) for n, at in SET_ON]))
    names = list(dict.fromkeys(n for n, _ in SET_ON))
    right = {n: {s: np.concatenate([g[s] for g, (m, _) in zip(got, SET_ON) if m == n]) for s in SETTINGS} for n in names}
    sh.write(out, ["# Other settings of the trees for own items", "", f"`own_rankers.py settings` at {sh.head()}, on {', '.join(f'`{n}` {at}' for n, at in SET_ON)}, periods of the half that chooses, seed {SEEDS[0]} of ALS. Right items among ten with `own` \"auto\", and the change over today's.", "",
                   "| | " + " | ".join(f"`{n}`, {len(right[n]['today']):,} requests" for n in names) + " |", "|---|" + "---:|" * len(names),
                   *(f"| {s} | " + " | ".join(f"{right[n][s].mean():.4f}, {right[n][s].sum() / right[n]['today'].sum() - 1:+.1%}" for n in names) + " |" for s in SETTINGS)])


def slug(system):
    return system.replace(", ", "--").replace(" ", "-")


def scored(system, t, r, own, new, general):
    """The scores of the own and the new items of requests by a system, and of the new ones in a list without own items, and its graph."""
    today = r.d["score"].astype(np.float64)
    if system.fit is None:
        return *r.today_auto(), today, r.d["graph"].tobytes()
    if system.fit is one_ranker:
        score, graph = system.fit(t, system.columns, general=None if general is None else general[GENERAL.index(system.columns)], **system.more)
        x, y = score(own), score(new)
        y[r.d["n_hist"][r.new_of] == 0] = today[r.d["n_hist"][r.new_of] == 0]  # a stranger gets the best sellers whatever the ranker
        return x, y, y, graph
    if not t.r.y.any():
        return np.full(len(own), -np.inf), today, today, None
    score, graph = system.fit(t, system.columns, **system.more)
    return (score(own) - t.bias) / t.slope, today, today, graph


def fit(a):
    """Teaches some systems on what read kept of one period and counts the right items of each request."""
    work, name, path, systems = a
    seed, at = map(int, path.stem.split("-"))
    todo = {n: out for n in systems if not (out := work / "fit" / slug(n) / name / path.name).exists()}
    if not todo:
        return
    began, build.SEED = time.time(), seed
    t, r = Taught(path), Asked(path)
    own, new = matrices(r)
    general = np.load(work / "general.npz")[next(k for k, v in SETS.items() if name in v)] if (work / "general.npz").exists() else None
    for n, out in todo.items():
        x, y, alone, graph = scored(SYSTEMS[n], t, r, own, new, general)
        beside = {"counts": np.stack([r.first(r.today(), k)[0] for k in range(sh.K + 1)], 1).astype(np.int16)} if n == "today" else {}
        together.save(out, **beside, right=r.right(x, y).astype(np.int16), alone=r.right(np.full(len(x), -np.inf), alone)[:, 1].astype(np.int16), user=r.d["user"], orders=r.d["orders"], graph=np.frombuffer(graph or b"", np.uint8))
    print(name, path.stem, f"{len(todo)} systems, {time.time() - began:.0f} s", flush=True)


def half_of(name, at):
    """0 for what the systems are chosen on, 1 for what the chosen one is judged on: every other period of a shop, and of X5's samples the first."""
    return int(name != X5[0]) if name in X5 else at % 2


def general_of(path):
    """The weights of a linear ranker for own and new items that the requests of one file teach, if they are enough for trees."""
    t = Taught(path)
    of, y, x = np.concatenate([t.r.of, t.r.new_of]), np.concatenate([t.r.y, t.r.new_y]), np.concatenate([t.own, t.new]).astype(np.float64)
    size, wanted = np.bincount(of, minlength=t.r.size), np.bincount(of, y, t.r.size)
    teach = np.flatnonzero((wanted > 0) & (wanted < size))[: build.MOST]
    if len(teach) < build.LEAST:
        return None
    by = np.flatnonzero(np.isin(of, teach))
    by = by[np.argsort(of[by], kind="stable")]
    return [build.fit_linear(x[by][:, some], y[by], np.bincount(of[by], minlength=t.r.size)[teach], np.zeros(len(some))) for some in map(list, GENERAL)]


def general(work, jobs):
    """general.npz: for a shop where few requests teach the one ranker, what the three other sets' teach, by D162's way, from the half that chooses and its first seed."""
    todo = [(name, f) for name, cases in SETS.items() for n in cases for at, (f, *_) in files(work, n).items() if half_of(n, at) == 0]
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(general_of, [f for _, f in todo]))
    by = {name: [np.stack([np.pad(w, (0, len(COLUMNS) - len(w))) for w in x]) for (n, _), x in zip(todo, got) if n == name and x is not None] for name in SETS}
    means = {name: np.mean(v, 0) for name, v in by.items() if v}
    together.save(work / "general.npz", **{name: np.mean([v for other, v in means.items() if other != name], 0) for name in SETS})
    print({name: len(v) for name, v in by.items()})


# The comparison


PLACES = ("one order", "several orders")
CODE, GAIN, ALIKE, LOSS = 2, .02, .005, -.005  # today's place in the order of code; the least gain of what is no less code; when two are alike; the most that lists without own may lose on average
MILLISECONDS = {"own auto, the median": 1., "own auto, the 99th percentile": 2., "without own, the median": .2}


BM25, MOST, TEN = "implicit's BM25, the best of its settings for these requests", "the times bought, in the best number of places for these requests", "the times bought, in all ten places"


class Found(NamedTuple):
    """The requests of a set in some half, a mean over the seeds: by system the right items, own and new, and how many own ones are shown, and the right ones without own; the same by the count's number of places and by BM25's setting."""

    user: np.ndarray
    orders: np.ndarray
    right: dict
    alone: dict
    counts: np.ndarray
    bm25: np.ndarray

    def part(self, what):
        return {"all": np.ones(len(self.user), bool), "one order": self.orders == 1, "several orders": self.orders > 1}[what]

    def lists(self, part):
        """By system, and by BM25 and the count, those three columns of the requests of a part, and which setting and how many places are best for them."""
        k = self.part(part)
        setting, places = (int(np.argmax(x[k][:, :, :2].sum((0, 2)))) for x in (self.bm25, self.counts))
        return {s: x[k] for s, x in self.right.items()} | {BM25: self.bm25[k][:, setting], MOST: self.counts[k][:, places], TEN: self.counts[k][:, sh.K]}, {BM25: f", setting {setting + 1}", MOST: f", {places} places"}


def changes_of(a):
    """The change of each column over the first, today's, with its 95% interval: ba.change_of's, all on the same draws of the customers."""
    columns, users = a
    drawn, first = sh.resampled(list(columns.values()), users), next(iter(columns.values()))
    return {s: (x.sum() / first.sum() - 1, *np.percentile((drawn[:, k] - drawn[:, 0]) / first.mean(), [2.5, 97.5]).tolist()) for k, (s, x) in enumerate(columns.items())}


def changes(data):
    """{(set, part, whether without own): {system: its change}}."""
    todo = {}
    for n, d in data.items():
        for part in ("all", *PLACES):
            todo[n, part, False] = {s: x[:, :2].sum(1) for s, x in d.lists(part)[0].items()}, d.user[d.part(part)]
        todo[n, "all", True] = {s: d.alone[s].astype(float) for s in d.alone if SYSTEMS[s].fit in (None, one_ranker)}, d.user
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        return dict(zip(todo, ex.map(changes_of, todo.values())))


def found(work, halves):
    """{set: Found} of the periods and samples in halves."""
    out = {}
    for name, cases in SETS.items():
        parts = []
        for n in cases:
            theirs, there = home(n, work)
            for at, paths in files(work, n).items():
                if half_of(n, at) not in halves:
                    continue
                if len(paths) != len(SEEDS):
                    sys.exit(f"{n} {at} has {len(paths)} seeds")
                got = {system: [dict(np.load(work / "fit" / slug(system) / n / p.name)) for p in paths] for system in SYSTEMS if (work / "fit" / slug(system) / n / paths[0].name).exists()}
                rival_ = np.load(there / "bm25" / theirs / f"{at}.npz")
                first = got["today"][0]
                assert (rival_["user"] == first["user"]).all()
                parts.append((np.char.add(f"{n} ", first["user"].astype(str)), first["orders"], {k: np.mean([d["right"] for d in v], 0) for k, v in got.items()}, {k: np.mean([d["alone"] for d in v], 0) for k, v in got.items()},
                              np.mean([d["counts"] for d in got["today"]], 0), rival_["right"].transpose(1, 0, 2).astype(float)))
        systems = [k for k in SYSTEMS if all(k in p[2] for p in parts)]
        out[name] = Found(np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), {k: np.concatenate([p[2][k] for p in parts]) for k in systems}, {k: np.concatenate([p[3][k] for p in parts]) for k in systems},
                          np.concatenate([p[4] for p in parts]), np.concatenate([p[5] for p in parts]))
    return out


def span(x):
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(*x)


def chosen_of(gains, alone, late=()):
    """The system that is judged: of those that lose no more than LOSS on average in lists without own and take no longer than they may, the best by the mean gain over the sets, or one of less code that is alike."""
    may = {s: np.mean(list(g.values())) for s, g in gains.items() if s != "today" and np.mean(list(alone[s].values())) >= LOSS and s not in late}
    if not may:
        return None
    return min((s for s in may if may[s] >= max(may.values()) - ALIKE), key=lambda s: (SYSTEMS[s].code, -may[s]))


def rule(system, judged, both, alone, took):
    """The registered rule, as lines that hold or do not. judged and both are {(set, part): (change, low, high)} on the half that did not choose and on both, alone the same of lists without own, took the milliseconds more by MILLISECONDS' names."""
    out = [(f"{name}, all customers: the interval of the gain lies above 0", judged[name, "all"][1] > 0) for name in ("X5", "uci")]
    if SYSTEMS[system].code >= CODE:
        out += [(f"{name}, all customers: the gain is {GAIN:.0%} or more", judged[name, "all"][0] >= GAIN) for name in ("X5", "uci")]
    out += [(f"{name}, {part if part == 'all' else 'customers with ' + part}: the interval does not lie wholly below 0, {where}", d[name, part][2] >= 0)
            for where, d in (("on the half that judges", judged), ("on both halves", both)) for name in SETS for part in ("all", *PLACES)]
    if SYSTEMS[system].fit is one_ranker:
        out += [(f"{name}, without `own`: the interval does not lie wholly below 0", alone[name, "all"][2] >= 0) for name in SETS]
        out += [(f"without `own`, the mean change of the {len(SETS)} sets is {LOSS:.1%} or more", np.mean([alone[name, "all"][0] for name in SETS]) >= LOSS)]
    return out + [(f"a request takes at most {most} ms more, {what}", took[what] <= most) for what, most in MILLISECONDS.items()]


def tables(data, change):
    text = ["Right items among the ten with `own` \"auto\": all (bought before + new, own items shown), and the change over today's with its 95% interval over the customers."]

    def table(part, cells):
        return ["| | " + " | ".join(f"`{n}`, {d.part(part).sum():,} requests" for n, d in data.items()) + " |", "|---|" + "---|" * len(data), *(f"| {s} | " + " | ".join(c) + " |" for s, c in cells.items())]
    for part in ("all", *PLACES):
        cells = defaultdict(list)
        for n, d in data.items():
            lists, which = d.lists(part)
            for s, x in lists.items():
                cells[s].append("{:.4f} ({:.4f} + {:.4f}, {:.1f})".format(x[:, :2].sum(1).mean(), *x.mean(0)) + (f", {span(change[n, part, False][s])}{which.get(s, '')}" if s != "today" else ""))
        text += ["", f"### {'All customers' if part == 'all' else 'Customers with ' + part}", "", *table(part, cells)]
    cells = defaultdict(list)
    for n, d in data.items():
        for s, x in change[n, "all", True].items():
            cells[s].append(f"{d.alone[s].mean():.4f}" + (f", {span(x)}" if s != "today" else ""))
    return [*text, "", "### Without `own`", "", "Right items of lists without the customer's own items. The systems for own items alone leave them as they are.", "", *table("all", cells)]


HALVES = ("The shops' even periods, from the first, and X5's sample 2: what the systems were chosen on.", "The shops' odd periods and X5's samples 3 and 4: no system was chosen on them.")
ASKED = f"A request for each customer who buys in the 28 days from a period's start and had bought before. A mean over {len(SEEDS)} seeds of ALS, {sh.RESAMPLES:,} draws of the customers."


def choose(work, out):
    data = found(work, (0,))
    change, took = changes(data), json.loads((work / "cost.json").read_text())
    gains = {s: {n: change[n, "all", False][s][0] for n in data} for s in SYSTEMS}
    alone = {s: {n: change[n, "all", True][s][0] if SYSTEMS[s].fit is one_ranker else 0. for n in data} for s in SYSTEMS}
    late = [s for s in SYSTEMS if any(took[s][k] > most for k, most in MILLISECONDS.items())]
    pick = chosen_of(gains, alone, late)
    sh.write(out, ["# Rankers for a customer's own items: the choice", "", f"`own_rankers.py choose` at {sh.head()}. {HALVES[0]} {ASKED}", "", f"By the registered way (docs/DECISIONS.md, D204) this one is judged: **{pick}**.", "",
                   "| | mean gain over the sets | without `own` | order of code | in time |", "|---|---:|---:|---:|---|",
                   *(f"| {s} | {np.mean(list(gains[s].values())):+.2%} | {np.mean(list(alone[s].values())):+.2%} | {SYSTEMS[s].code} | {'no' if s in late else 'yes'} |" for s in SYSTEMS), "", *tables(data, change)])
    (work / "chosen.json").write_text(json.dumps(pick))


def judge(work, out):
    system = json.loads((work / "chosen.json").read_text())
    if system is None:
        sys.exit("no system passed the choice")
    half, whole = found(work, (1,)), found(work, (0, 1))
    whole = {n: d._replace(right={s: d.right[s] for s in ("today", system)}, alone={s: d.alone[s] for s in ("today", system)}) for n, d in whole.items()}
    change, more = changes(half), changes(whole)
    judged, both, alone = ({(n, part): c[n, part, without][system] for n in SETS for part in parts} for c, parts, without in ((change, ("all", *PLACES), False), (more, ("all", *PLACES), False), (change, ("all",) if SYSTEMS[system].fit is one_ranker else (), True)))
    held = rule(system, judged, both, alone, json.loads((work / "cost.json").read_text())[system])
    sh.write(out, ["# Rankers for a customer's own items: the judgement", "", f"`own_rankers.py judge` at {sh.head()}. {HALVES[1]} {ASKED}", "", f"Judged: **{system}**. The rule is D204's in docs/DECISIONS.md.", "",
                   *(f"- {what}: **{'holds' if ok else 'does not hold'}**" for what, ok in held), "", f"By the rule it {'may take' if all(ok for _, ok in held) else 'does **not** take'} the place of D191.", "", "## The half that judges", "", *tables(half, change), "",
                   "## Both halves", "", "The change over today's, all right items, for the judged one.", "", "| | " + " | ".join(f"`{n}`" for n in SETS) + " |", "|---|" + "---|" * len(SETS), *(f"| {part} | " + " | ".join(span(both[n, part]) for n in SETS) + " |" for part in ("all", *PLACES))])


ROUNDS, TIMED_REQUESTS = 3, 1000


def cost(work, out):
    """How long ONNX Runtime takes for the rows of a request, as the gateway runs it: to run with nothing beside it."""
    text = ["# What the rankers take", "", f"`own_rankers.py cost` at {sh.head()}: milliseconds that ONNX Runtime takes on one thread for a request's rows, the median and the 99th percentile over {TIMED_REQUESTS:,} requests of one period, {ROUNDS} rounds, the systems in turn at each request, {os.cpu_count()} vCPUs with nothing else to do. "
            "The rows of own items are computed today too, so the run is what comes on top. One ranker takes both kinds in one run, trees for own items a run of their own.", "",
            "| | " + " | ".join(f"`{n}`, `own` \"auto\" | `{n}`, without `own`" for n, _ in COSTED) + " |", "|---|" + "---:|" * 2 * len(COSTED)]
    took, sizes = {s: {} for s in SYSTEMS}, []
    for name, at in COSTED:
        path = work / "read" / name / f"{SEEDS[0]}-{at}.npz"
        r = Asked(path)
        own, new = matrices(r)
        some = np.flatnonzero(r.d["n_hist"])[:TIMED_REQUESTS]
        ends = [np.cumsum(r.d[k]) for k in ("n_own", "n_new")]
        rows = [(own[a - n : a], new[b - m : b]) for q in some for a, n, b, m in [(ends[0][q], r.d["n_own"][q], ends[1][q], r.d["n_new"][q])]]
        sizes.append("{:.0f} own and {:.0f} new".format(*(np.median([len(x[k]) for x in rows]) for k in (0, 1))))
        now, runs = build.session(r.d["graph"].tobytes()), {}
        for s, system in SYSTEMS.items():
            graph, cols = np.load(work / "fit" / slug(s) / name / path.name)["graph"].tobytes(), list(system.columns or range(TIMES))
            sess = build.session(graph) if graph else None
            if system.fit is one_ranker:
                runs[s] = [([(sess, np.concatenate([mine, others])[:, cols])], [(sess, others[:, cols])]) for mine, others in rows]
            else:
                runs[s] = [([(now, others[:, :TIMES])] + ([(sess, mine[:, cols])] if sess and len(mine) and system.fit else []),) for mine, others in rows]
        spent = {s: ([], []) for s in SYSTEMS}
        for turn in range(ROUNDS * len(rows)):  # the systems take turns at each request, each beginning as often as another
            for s in np.roll(list(SYSTEMS), turn % len(SYSTEMS)).tolist():
                for part, into in zip(runs[s][turn % len(rows)], spent[s]):
                    began = time.perf_counter()
                    for run, x in part:
                        run.run(["score"], {"features": x})
                    into.append((time.perf_counter() - began) * 1000)
        for s, (both, alone) in spent.items():
            alone = alone or both  # without own the trees for new items alone, which is all that today's run is
            took[s][name] = [*np.percentile(both, [50, 99]), *np.percentile(alone, [50, 99])]
    for s, system in SYSTEMS.items():
        cells = []
        for name, _ in COSTED:
            a, b, c, d = took[s][name]
            cells += [f"{a:.2f}, {b:.2f}", f"{c:.2f}, {d:.2f}" if system.fit in (None, one_ranker) else "as today"]
        text.append(f"| {s} | " + " | ".join(cells) + " |")
    more = {s: dict(zip(MILLISECONDS, (max(took[s][n][k] - took["today"][n][k] for n, _ in COSTED) if system.fit is one_ranker or k < 2 else 0. for k in (0, 1, 2)))) for s, system in SYSTEMS.items()}
    text += ["", "Rows of a request, the median: " + "; ".join(f"`{n}` {x}" for (n, _), x in zip(COSTED, sizes)) + ".", "", "What comes on top of today, the larger of the two:", "", "| | " + " | ".join(MILLISECONDS) + " |", "|---|" + "---:|" * len(MILLISECONDS),
             "| at most, by the rule | " + " | ".join(f"{x:.2f}" for x in MILLISECONDS.values()) + " |", *(f"| {s} | " + " | ".join(f"{x:+.2f}" for x in more[s].values()) + " |" for s in SYSTEMS)]
    (work / "cost.json").write_text(json.dumps(more))
    sh.write(out, text)


COSTED = (("uci", 14), ("X5-2", 1))  # the newest periods of the half that chooses, of the sets with the longest histories


def rival(a):
    """implicit's BM25 with each of its six settings, as again.py counts it."""
    name, at, shops_dir, work = a
    theirs, there = home(name, work)
    again.rival((theirs, at, shops_dir, there))


def job(a):
    return a[0](a[1])


def made_of(name, work, shops_dir):
    """What the replays of a case hang on: its orders and the text of what reads them."""
    shops, _ = sh.load(shops_dir)
    program = [HERE / f"{m}.py" for m in ("build", "fresh", "again", "together", "bundle_age", "short_histories", "split")]
    texts = "".join([*map(build.sha256, program), *(inspect.getsource(f) for f in (Kept, lessons_of, requests_of, read))])
    return {"program": hashlib.sha256(texts.encode()).hexdigest(), "orders": shops.SHOPS[name].sha256 if name in SHOPS else build.sha256(home(name, work)[1] / "X5/lines.csv.gz")}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Rankers for a customer's own items (D204 to D208).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("lines")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s.add_argument("--x5", type=pathlib.Path, metavar="ZIP")
    s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    s = sub.add_parser("read")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    s.add_argument("--at", nargs="+", type=int)
    s.add_argument("--seed", nargs="+", type=int, default=SEEDS)
    s.add_argument("--jobs", type=int, default=2)
    s = sub.add_parser("fit")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    s.add_argument("--half", type=int, choices=(0, 1), required=True)
    s.add_argument("--seed", nargs="+", type=int, default=SEEDS)
    s.add_argument("--jobs", type=int, default=2)
    s = sub.add_parser("general")
    s.add_argument("work", type=pathlib.Path)
    for step in ("left", "settings", "choose", "judge", "cost", "gateway"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        if step == "gateway":
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "lines":
        lines(a.work, a.shops.resolve(), a.x5, a.case)
    if a.step == "read":
        a.shops = a.shops.resolve()
        for n in a.case:
            again.held_to(a.work / "read" / n, made_of(n, a.work, a.shops))
        size = {n: len(case(n, a.shops, a.work).starts) for n in a.case}
        todo = [(rival, (n, at, a.shops, a.work)) for n in a.case for at in range(size[n]) if a.at is None or at in a.at]
        todo += [(read, (n, at, seed, a.shops, a.work)) for seed in a.seed for n in a.case for at in range(size[n]) if a.at is None or at in a.at]
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(job, todo))
    if a.step == "gateway":
        gateway(a.work, a.out, a.shops.resolve())
    if a.step in ("left", "settings", "choose", "judge", "cost"):
        globals()[a.step](a.work, a.out)
    if a.step == "general":
        general(a.work, 2)
    if a.step == "fit":
        # On the half that judges, the chosen one alone.
        systems = list(SYSTEMS) if a.half == 0 else ["today", json.loads((a.work / "chosen.json").read_text())]
        todo = [(a.work, n, f, systems) for n in a.case for at, some in files(a.work, n).items() if half_of(n, at) == a.half for f in some if int(f.stem.split("-")[0]) in a.seed]
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(fit, todo))
