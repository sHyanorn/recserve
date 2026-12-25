"""Where `own` "auto" finds fewer right items than a good simple list of a
customer's own purchases, and which change gets them back (docs/DECISIONS.md,
D239 to D244).

usage: own_auto.py lines WORK [--x5 ZIP] [--grocery DIR] [--case NAME...]
       own_auto.py read|teach WORK [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       own_auto.py read WORK --earlier [--case NAME...] [--seed N...] [--jobs N]
       own_auto.py small WORK [--jobs N]
       own_auto.py gap|ways|curve|after WORK OUT

A study: nothing of the product is changed or read by the product. The cases are
X5's customers whose ID has a SHA-256 that leaves 0 to 4 when divided by 20,
each remainder a shop of its own, and Ta-Feng, with the last two periods of 28
days of their files, and the periods of `uci`, `electronics` and `cosmetics`
before their validation cuts. ZIP is X5's file as D194 names it, and DIR the
directory where together.py puts Ta-Feng's. WORK keeps what the steps compute,
none of which enters the repository, and the same command goes on after a stop.
OUT must not exist.

lines writes the orders of the cases. read replays what build.py and the
gateway do for one period and one seed of ALS: the requests of the period, those
that teach the bundle built at its start, and today's weights; with --earlier
for the 28 days before a case's first period, which teach a way of WAYS. teach
asks the customers who teach in other ways, for gap, which takes the difference
between "auto" and list c of own_lists.py apart, in the last period of X5's
remainder 1 and of Ta-Feng, whose figures own-lists.md has. small does what
read does for the small shops of D214. ways compares WAYS, ways to order the
own items, by the rule that D240 gives, and curve shows what the one chosen
finds as the places for own items move. after shows what was looked at once the
choice stood.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import datetime
import functools
import hashlib
import inspect
import io
import json
import math
import os
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_lists
import short_histories as sh
import together

import numpy as np

SHOPS, GROCERY = tuple(ba.SHOPS), together.GROCERY
RESTS = (0, 1, 2, 3, 4)  # of X5's customers by again.PART; 5 and up are for a confirmation
X5 = tuple(f"X5-{rest}" for rest in RESTS)
CASES = (*X5, GROCERY, *SHOPS)
SEEDS = again.SEEDS
F = len(again.FEATURES)  # the ranker's numbers of an item; own.npy reads these and the times bought
EARLIER = "earlier"  # the directory of WORK for the period before each case's first
KEEP = 20  # new items kept of a request, the best by the ranker


# The orders


def x5_lines(path, rests):
    """x5_rows of RESTS alone."""
    if sealed := set(rests) - set(RESTS):
        sys.exit(f"X5's remainders {sorted(sealed)} are for a registered confirmation")
    return x5_rows(path, rests)


def x5_rows(path, rests):
    """The lines of X5's customers by the remainder of their ID, each as again.cards gives one: one reading of the file, no line of another remainder kept or counted."""
    rows = {rest: {} for rest in rests}
    with zipfile.ZipFile(path) as z:
        name, = [n for n in z.namelist() if n.split("/")[-1] == "purchases.csv"]
        with z.open(name) as f:
            lines = csv.reader(io.TextIOWrapper(f, "utf-8", newline=""))
            head = next(lines)
            u, i, t, n = (head.index(c) for c in ("client_id", "product_id", "transaction_datetime", "product_quantity"))
            taken = {}
            for row in lines:
                if (mine := taken.get(row[u])) is None:
                    rest = int(hashlib.sha256(row[u].encode()).hexdigest(), 16) % again.PART if row[u] else None
                    mine = taken[row[u]] = (row[u], rows.get(rest))
                if mine[1] is not None and row[i] and float(row[n]) > 0:
                    when = int(datetime.datetime.fromisoformat(row[t]).replace(tzinfo=datetime.UTC).timestamp() * 1000)
                    mine[1][mine[0], sys.intern(row[i]), when] = None
    return rows


def case(name, work):
    """again.py's periods of a shop, or the last two periods of 28 days of another set's file; in WORK/earlier the one before the first of these alone."""
    if work.name == EARLIER:
        c = case(name, work.parent)
        return c._replace(starts=[c.starts[0] - ba.SPAN])
    if name in SHOPS:
        return again.case(name, HERE, work)
    rows = again.kept_lines(work / name / "lines.csv.gz")
    end = (max(t for *_, t in rows) // fresh.DAY + 1) * fresh.DAY  # the end of the file's last day
    return ba.Case(sh.load(HERE)[0].inputs(rows, end, 1), [end - 2 * ba.SPAN, end - ba.SPAN], True, build.BASELINE_ALS)


def lines(work, names, x5, grocery):
    def missing(name):
        return name in names and not (work / name / "lines.csv.gz").exists()
    if some := [n for n in X5 if missing(n)]:
        if not x5:
            sys.exit("--x5 names X5's file")
        for rest, rows in x5_lines(x5, [int(n.split("-")[1]) for n in some]).items():
            again.keep_lines(work / f"X5-{rest}" / "lines.csv.gz", rows)
    if missing(GROCERY):
        if not grocery:
            sys.exit("--grocery names a directory for Ta-Feng's file")
        together.grocery(grocery)
        again.keep_lines(work / GROCERY / "lines.csv.gz", [r for s in ("train", "test") for r in build.read_split(grocery, s, GROCERY)])
    for name in names:
        c = case(name, work)
        days = [str(np.datetime64(t, "ms").astype("datetime64[D]")) for t in c.starts]
        print(name, f"{len(c.rows):,} lines of {len({u for u, *_ in c.rows}):,} customers, {len(days)} periods from {days[0]} to {days[-1]}", flush=True)


# What the builder and the gateway read


FLAT = ("new", "new_score", "new_right", "own", "own_right", "own_x", "hist", "times")  # a row for each item or line; the rest has one for each request


class Kept:
    """Requests: of each the new items that the ranker puts first, every own item with what own.npy reads of it, and the history with its times."""

    def __init__(self):
        self.of = defaultdict(list)

    def add(self, user, ts, orders, wanted, new, own, own_x, hist, times):
        """new are the IDs and the scores of the candidates; wanted the IDs of what the customer buys."""
        ids, scores = new
        by, wanted = np.lexsort((ids, -scores))[:KEEP], list(wanted)
        many = {"new": ids[by].astype(np.int32), "new_score": scores[by].astype(np.float32), "new_right": np.isin(ids[by], wanted), "own": own.astype(np.int32), "own_right": np.isin(own, wanted),
                "own_x": own_x.astype(np.float32), "hist": np.asarray(hist, np.int32), "times": np.asarray(times, np.int64)}
        assert tuple(many) == FLAT
        for k, v in ({"user": user, "ts": ts, "orders": orders, "wanted": len(wanted), "n_new": len(by), "n_own": len(own), "n_hist": len(hist)} | many).items():
            self.of[k].append(v)

    def arrays(self, name):
        return {f"{name}/{k}": np.concatenate(v) if k in FLAT else np.array(v) for k, v in self.of.items()}


def lessons_of(older, labels, ix, c, state, vecs, user_vector, most=build.MOST):
    """The requests that build.main reads of the rows labels to teach a bundle: those that teach the ranker, those with a history, and when each customer is asked."""
    lessons, begin = {}, {}
    queries = build.ranker_queries(vecs, lambda ts: build.streamed(state, ts, sh.W, True), dict.fromkeys(u for u, *_ in older), labels, ix, user_vector, build.retained(older, ix, c.retention), most, lessons)
    for u, _, t in labels:
        begin[u] = min(t, begin.get(u, t))
    return queries, lessons, begin


def kept_lessons(lessons, scores, begin, history):
    """lessons_of's requests with a history as Kept, with the scores of their candidates."""
    kept = Kept()
    for (u, (_, _, ids, _, wanted, own_x, _)), s in zip(lessons.items(), scores):
        h, times, orders, _ = history(u, begin[u])
        kept.add(u, begin[u], orders, wanted, (ids, s), np.unique(h), own_x, h, times)
    return kept


def line_of(lessons, scores):
    """The slope and the bias of the line that build.own_weights lays through the scores of the lessons' best candidates."""
    best = [np.argsort(-s, kind="stable")[: build.RANKED] for s in scores]
    return build.line(*(np.concatenate([v[k] for v, k in zip(some, best)]) for some in (scores, [q[1] for q in lessons])))


def asked_of(rows, users, T, ix, c, state, model, ranker):
    """The requests of users at T, as the gateway reads them of the events rows with a bundle of the model and the ranker given. A customer without an event within the retention gets the best sellers, as a stranger does."""
    vecs, encoder = model[0].astype(np.float64), build.session(model[1])
    history, src = together.timed([r for r in rows if r[2] < T], ix), build.streamed(state, T, sh.W, True)
    src = src._replace(row=functools.cache(src.row))
    orders, bought = defaultdict(set), defaultdict(set)
    for u, i, t in rows:
        if t < T:
            orders[u].add(t)
        elif t < T + ba.SPAN:
            bought[u].add(ix.get(i, 0))  # 0 for an item first sold in the period
    sellers, kept = np.array(state.best_sellers(T, sh.W, sh.K)), Kept()
    for u in users:
        h, times, *_ = history(u, T)
        if len(h):
            uv = build.encode(encoder, h.tolist())
            uv = uv if uv.any() else None
            ids, _, x = build.ranker_input(vecs, src, h.tolist(), uv)
            new, own = (ids, ranker.run(["score"], {"features": x})[0] if len(x) else np.zeros(0)), build.own_input(vecs, src, h.tolist(), uv)
        else:
            new, own = (sellers, 1 / np.arange(1, len(sellers) + 1)), (np.zeros(0, int), np.zeros((0, F + 1)))
        kept.add(u, T, len(orders[u]), bought[u] - {0}, new, *own, h, times)
    return kept


def customers_of(rows, T):
    """The customers who buy in the 28 days from T and had bought before."""
    return sorted({u for u, _, t in rows if t < T} & {u for u, _, t in rows if T <= t < T + ba.SPAN})


def items_of(rows, ix):
    """Of each item by its ID the customers who bought it, and those who did at two moments or more."""
    return again.bought_again(rows, ix)[:, :2]


def bundle_of(known, ix, c, state):
    """What build.py makes of the events known: the model and the ranker, as the gateway runs them, and what a file of read holds of the bundle and of its lessons."""
    _, second = ba.split.cuts([t for *_, t in known])
    older, labels = known[:second], known[second:]
    model = build.als_model(older, ix, c.als, "onnx")
    queries, lessons, begin = lessons_of(older, labels, ix, c, state, model[0], model[2])
    trees, some = len(queries) >= build.LEAST, list(lessons.values())
    graph, stats = build.train_ranker(list(queries.values()), F, trees)
    scores = build.unseen_scores(some, F, trees)
    weights = build.own_weights(some, scores)
    slope, bias = line_of(some, scores) if weights is not None else (1., 0.)
    return build.als_model(known, ix, c.als, "onnx"), build.session(graph.SerializeToString()), {
        "model": stats["model"], "teach": len(queries), "slope": slope, "bias": bias, "own_npy": weights if weights is not None else np.zeros(0), "taught_items": items_of(older, ix), "items": items_of(known, ix),
        **kept_lessons(lessons, scores, begin, together.timed(older, ix)).arrays("taught")}


def period(a):
    """The case of a job of read, the start of its period, the events that its bundle is made of, their items and the stream state."""
    name, at, seed, work = a
    build.SEED = seed
    c = case(name, work)
    known = [r for r in c.rows if c.starts[at] - ba.EXPORT <= r[2] < c.starts[at]]
    ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    return c, c.starts[at], known, ix, fresh.State(known, ix, c.retention)


def read(a):
    name, at, seed, work = a
    out, began = work / "read" / name / f"{seed}-{at}.npz", time.time()
    if out.exists():
        return
    c, T, known, ix, state = period(a)
    model, ranker, arrays = bundle_of(known, ix, c, state)
    kept = asked_of(known + [r for r in c.rows if T <= r[2] < T + ba.SPAN], customers_of(c.rows, T), T, ix, c, state, model, ranker)
    together.save(out, **arrays, **kept.arrays("asked"))
    print(name, seed, at, f"{arrays['model']} of {arrays['teach']} requests, {len(arrays['taught/user'])} lessons, {len(kept.of['user'])} requests, {time.time() - began:.0f} s", flush=True)


def teach(a):
    """The customers of the newest file as other lessons than read's: all of them, or asked at the file's start, or with the vectors of the whole bundle."""
    name, at, seed, work = a
    out, began = work / "taught" / name / f"{seed}-{at}.npz", time.time()
    if out.exists():
        return
    c, _, known, ix, state = period(a)
    _, second = ba.split.cuts([t for *_, t in known])
    older, labels = known[:second], known[second:]
    history, model, bundle, kept = together.timed(older, ix), *(build.als_model(rows, ix, c.als, "onnx") for rows in (older, known)), {}
    for way, some, (vecs, _, user_vector, *_), most in (("every customer", labels, model, math.inf), ("at the start of the newest file", [(u, i, labels[0][2]) for u, i, _ in labels], model, build.MOST), ("by vectors that saw the labels", labels, bundle, build.MOST)):
        _, lessons, begin = lessons_of(older, some, ix, c, state, vecs, user_vector, most)
        kept |= kept_lessons(lessons, [np.zeros(len(q[2])) for q in lessons.values()], begin, history).arrays(way)
    together.save(out, **kept)
    print(name, seed, at, "taught", f"{time.time() - began:.0f} s", flush=True)


# Requests that were kept, and lists made of them


class Requests:
    """The requests of one name in a file of read. Of each own item, over all requests in a row: whose it is (of), the days since each purchase (purchases, with the own item of each, event), the times it was bought (n) and the latest (last)."""

    def __init__(self, path, name="asked"):
        with np.load(path) as f:
            self.d = d = {k.split("/")[1]: f[k] for k in f.files if k.startswith(f"{name}/")}
            self.file = {k: f[k] for k in f.files if "/" not in k}
        self.size, self.path = len(d["ts"]), path
        self.of, self.new_of, by = (np.repeat(np.arange(self.size), d[k]) for k in ("n_own", "n_new", "n_hist"))
        base = int(max(d["own"].max(initial=0), d["hist"].max(initial=0))) + 1
        self.event = np.searchsorted(self.of * base + d["own"], by * base + d["hist"])
        self.purchases = (d["ts"][by] - d["times"]) / fresh.DAY
        self.n, self.last = np.bincount(self.event, minlength=len(self.of)), np.zeros(len(self.of), np.int64)
        np.maximum.at(self.last, self.event, d["times"])
        self.y, self.new_y, self.x = d["own_right"], d["new_right"], d["own_x"]
        self.start = np.cumsum(d["n_own"]) - d["n_own"]

    def auto(self):
        """The scores of the own items by today's own.npy."""
        w = self.file["own_npy"]
        return build.own_scores(w, self.x) if len(w) else np.full(len(self.of), -np.inf)

    def place(self, *keys):
        """The place of each own item among its customer's, from 0, by the keys, the highest first, the first key first; ties to the lower ID."""
        by, place = np.lexsort((self.d["own"], *(-k for k in reversed(keys)), self.of)), np.empty(len(self.of), int)
        place[by] = np.arange(len(by)) - self.start[self.of]
        return place

    def places(self, scores):
        """How many own items stand among the ten best of own and new ones; of equals the lower ID."""
        of, ids = np.concatenate([self.of, self.new_of]), np.concatenate([self.d["own"], self.d["new"]])
        by = np.lexsort((ids, -np.concatenate([scores, self.d["new_score"].astype(np.float64)]), of))
        top = by[np.arange(len(by)) - np.searchsorted(of[by], of[by]) < sh.K]
        return np.bincount(self.of[top[top < len(self.of)]], minlength=self.size)

    def right(self, place, places):
        """The right items of lists that hold the own items by place in so many places, one number for each request, and in those left the ranker's new ones: the own ones and the new."""
        shown = np.minimum(places, self.d["n_own"])
        new = np.arange(len(self.new_of)) - np.searchsorted(self.new_of, self.new_of)
        return np.stack([np.bincount(self.of, self.y & (place < shown[self.of]), self.size), np.bincount(self.new_of, self.new_y & (new < (sh.K - shown)[self.new_of]), self.size)], 1)


def mean_over(paths, run):
    return np.mean([run(p) for p in paths], 0)


# Where the difference to list c goes


GAP = (("X5-1", "X5"), (GROCERY, GROCERY))  # the cases of own-lists.md, by its name
# own-lists.md's right items of all customers for "auto", by the builder and the gateway themselves, and for list c: of X5's remainder 1 and Ta-Feng the last 28 days, of the others every period.
KNOWN = {"X5-1": ("3.0732", "3.1533"), GROCERY: ("0.9441", "0.9418"), "uci": ("3.1023", "3.0260"), "electronics": ("0.1396", "0.1323"), "cosmetics": ("0.6934", "0.6582")}
ORDERS = {"most": "most, the times bought", "a": "a, of equals what sells more", "b": "b, × the repurchase share", "c": "c, older purchases count less"}


class Listed:
    """The own items of a file's requests as own_lists.py orders them, all of it from the rows before the period."""

    def __init__(self, rows, T, picked):
        self.own, self.how = own_lists.Own(rows, T), {"most": "most", "a": "a", "b": "b", "c": picked}
        best = np.lexsort((np.arange(len(self.own.items)), -self.own.sold))
        self.sellers = best[self.own.sold[best] > 0] + 1  # every one, the best first, by the IDs of read

    def place(self, r, how):
        """Of each own item its place, by the lines that the gateway reads. The IDs of read are those of the same items in the same order."""
        o, item = self.own, r.d["own"] - 1
        if how == "c":
            half, power = self.how["c"]
            keys = [np.bincount(r.event, .5 ** (r.purchases / half), len(r.of)) * o.share[item] * (1. + o.sold[item]) ** power, o.sold[item]]
        else:
            keys = {"most": [r.n], "a": [r.n, o.sold[item]], "b": [r.n * o.share[item], o.sold[item]]}[how]
        return r.place(*keys, r.last)

    def filled(self, r, shown, wanted):
        """How many of the new items that each customer wants stand in lists that hold, after so many own ones, the best sellers that the customer never had."""
        out = np.zeros(r.size)
        for k in np.flatnonzero(shown < sh.K):
            mine = r.d["own"][r.start[k] : r.start[k] + r.d["n_own"][k]]
            first = self.sellers[: sh.K + len(mine)]
            out[k] = len(set(first[~np.isin(first, mine)][: sh.K - shown[k]].tolist()) & wanted[k])
        return out


def wanted_new(asked, listed):
    """What each customer asked buys and never had, by the IDs of read."""
    ix = {i: k for k, i in enumerate(listed.own.items.tolist(), 1)}
    return [{ix[i] for i in asked.bought[u] - asked.had[u] if i in ix} for u in asked.users]


def span(x):
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(*x)


def gap_of(a):
    """Of a case's last period the tables of gap."""
    work, name, known = a
    c = case(name, work)
    T = c.starts[1]
    paths = [work / "read" / name / f"{seed}-1.npz" for seed in SEEDS]
    picked = own_lists.chosen(c.rows, T)[1]
    listed, asked = Listed(c.rows, T, picked), own_lists.Asked(c.rows, T)
    wanted = wanted_new(asked, listed)

    @functools.cache
    def requests(path):
        r = Requests(path)
        assert r.d["user"].tolist() == asked.users and (r.d["orders"] == asked.orders).all()
        return r
    whole = asked.right(listed.own.lists(picked, asked.users))
    if (got := f"{whole.sum(1).mean():.4f}") != KNOWN[name][1]:
        sys.exit(f"{name}: list c gives {got}, and own-lists.md has {KNOWN[name][1]}")

    def lists(how, all_own, sellers):
        def run(path):
            r = requests(path)
            place, places = r.place(r.auto()) if how == "auto" else listed.place(r, how), r.places(r.auto())
            places = np.minimum(r.d["n_own"], sh.K) if all_own else places
            right = r.right(place, places)
            if sellers:
                right[:, 1] = listed.filled(r, places, wanted)
            return right
        return mean_over(paths, run)
    today = lists("auto", False, False)
    if (got := f"{today.sum(1).mean():.4f}") != KNOWN[name][0]:
        sys.exit(f"{name}: the replay gives {got}, and own-lists.md has {KNOWN[name][0]}")
    users = np.array(asked.users)

    def row(first, right, against=today):
        return f"| {known} | {first} | {right[:, 0].mean():.4f} | {right[:, 1].mean():.4f} | {right.sum(1).mean():.4f} | " + ("" if right is against else span(ba.change_of(against.sum(1), right.sum(1), users))) + " |"
    steps = [row("\"auto\"", today)]
    for how, title in ORDERS.items():
        steps.append(row(f"own items by {title}", lists(how, False, False)))
    steps += [row("own items by \"auto\", in all places", lists("auto", True, False)), row("own items by \"auto\", best sellers for the new ones", lists("auto", False, True)), row("own items by c, in all places", lists("c", True, False)),
              row("own items by c, best sellers for the new ones", lists("c", False, True)), row("own items by c, in all places, best sellers for the new ones", lists("c", True, True)), row("c as own-lists.md has it, from every line of a customer", whole)]

    def by(weights, name_="asked"):
        """The right items of today's places with the own items by a row of weights that weights gives of a path."""
        def run(path):
            r = requests(path)
            w, b = weights(path)
            return r.right(r.place(r.x.astype(np.float64) @ w + b), r.places(r.auto()))
        return mean_over(paths, run)

    def taught(some):
        """The row of weights that the own items of requests teach, as build.own_weights learns it."""
        return build.fit_logistic(some.x, some.y)

    def first(n):
        def weights(path):
            r = Requests(work / "taught" / name / path.name, "every customer")
            k = r.of < n
            return build.fit_logistic(r.x[k], r.y[k])
        return weights

    def crossed(path):
        """Weights that the judged requests of the other half of the customers teach."""
        r = requests(path)
        half, score = np.arange(r.size) % 2, np.empty(len(r.of))
        for h in (0, 1):
            w, b = build.fit_logistic(r.x[half[r.of] == h], r.y[half[r.of] == h])
            score[half[r.of] != h] = (r.x.astype(np.float64) @ w + b)[half[r.of] != h]
        return r.right(r.place(score), r.places(r.auto()))
    n = {way: len(Requests(work / "taught" / name / paths[0].name, way).d["ts"]) for way in ("every customer", "at the start of the newest file", "by vectors that saw the labels")}
    n["today"], n["month"] = len(Requests(paths[0], "taught").d["ts"]), len(Requests(work / "read" / name / f"{SEEDS[0]}-0.npz").d["ts"])
    ways = [(f"as today, {n['today']:,} customers at their first purchase in the newest file", by(lambda p: taught(Requests(p, "taught")))), *((f"{k:,} of them", by(first(k))) for k in (500, 1000, 2000) if k < n["today"]),
            (f"every customer of the newest file, {n['every customer']:,}", by(first(math.inf))), (f"asked at the newest file's start, {n['at the start of the newest file']:,}", by(lambda p: taught(Requests(work / "taught" / name / p.name, "at the start of the newest file")))),
            (f"by vectors that saw the labels, {n['by vectors that saw the labels']:,}", by(lambda p: taught(Requests(work / "taught" / name / p.name, "by vectors that saw the labels")))),
            (f"asked 28 days before for what they buy in 28 days, {n['month']:,}", by(lambda p: taught(Requests(work / "read" / name / f"{p.stem.split('-')[0]}-0.npz")))),
            ("the other half of the judged customers, on the judged days: the best that better lessons could give", mean_over(paths, crossed))]
    r = requests(paths[0])
    days = [(T - labels) / fresh.DAY for labels in [Requests(paths[0], "taught").d["ts"].min()]]
    long = np.array([listed.own.start[k + 1] - listed.own.start[k] for k in (listed.own.at[u] for u in asked.users)])
    about = [f"- {known}: c counts a purchase half after {picked[0]:g} days and takes the sales to the power {picked[1]:g}, as chosen on the 28 days before. \"auto\" gives {np.mean([requests(p).places(requests(p).auto()).mean() for p in paths]):.2f} of the ten places to own items. "
             f"{(r.d['n_hist'] >= build.HISTORY).sum():,} of the {r.size:,} customers have {build.HISTORY} lines or more, and {(long > r.d['n_own']).sum():,} lose an item by it. The newest file begins {days[0]:.0f} days before the period"]
    return steps, [row(way, right) for way, right in ways], about


def gap(work, out):
    with ProcessPoolExecutor(2) as ex:
        found = list(ex.map(gap_of, [(work, *g) for g in GAP]))
    head = "right, bought before | right, new | right of ten | change over \"auto\" |"
    sh.write(out, ["# Where `own` \"auto\" loses against a simple list", "", f"`own_auto.py gap` at {sh.head()}: the replay of the builder and the gateway in the last 28 days of X5's remainder 1 and of Ta-Feng, whose right items are those of [own-lists.md](../rankers/own-lists.md) to the fourth decimal for \"auto\" and for list c. "
                   f"A request for each customer who buys in them and had bought before. A mean over {len(SEEDS)} seeds of ALS. 95% intervals over {sh.RESAMPLES:,} draws of the customers.", "", *(line for _, _, about in found for line in about), "",
                   "## One thing changed at a time", "", "\"auto\" with one or more of its parts taken from the lists of own-lists.md. In all places means that new items get only what the own ones leave. The orders are by the lines that the gateway reads, the latest 500 of a year.", "",
                   f"| shop | list | {head}", "|---|---|---:|---:|---:|---|", *(line for steps, *_ in found for line in steps), "",
                   "## What the weights learn from", "", "The row of weights of today, taught by other requests, orders the own items in the places that \"auto\" gives them. The numbers that it reads stay.", "", f"| shop | taught by | {head}", "|---|---|---:|---:|---:|---|", *(line for _, ways, _ in found for line in ways)])


# Ways to order the own items


TIMES, SOLD = F, again.FEATURES.index("window_count")
MONTHS = (56,)  # days, the half-life that own-lists.md's rule chose for list c at X5 and at Ta-Feng


class Numbers:
    """The numbers that a way may read of the own items of Requests. items is the bundle's: of each item the customers who bought it, and those who did at two moments or more."""

    def __init__(self, r, items):
        self.r, (customers, twice) = r, items.astype(np.float64).T
        share = (twice + own_lists.PRIOR * max(twice.sum(), .5) / max(customers.sum(), 1)) / (customers + own_lists.PRIOR)  # own_lists.py's list b; the half is for a shop where nobody bought again
        self.share, self.faded = np.log(share)[r.d["own"]], functools.cache(self.faded)

    def faded(self, half):
        """The logarithm of the times bought, where a purchase counts half after each half-life."""
        return np.log(np.maximum(np.bincount(self.r.event, .5 ** (self.r.purchases / half), len(self.r.of)), 1e-300))

    def of(self, names, half, power):
        x = self.r.x.astype(np.float64)
        some = {"the ranker's": lambda: x[:, :F], "times": lambda: x[:, TIMES], "sold": lambda: x[:, SOLD], "share": lambda: self.share, "faded": lambda: self.faded(half),
                "list c": lambda: self.faded(half) + self.share + power * x[:, SOLD]}
        return np.column_stack([some[n]() for n in names])


class Way(NamedTuple):
    names: tuple  # the numbers that the row of weights reads
    settings: tuple = ((math.inf, 0),)  # the half-lives, and for list c the powers of the sales, of which the lessons choose
    code: int = 0  # the order of what there is to write and to keep, the least first
    before: bool = False  # taught by the customers who buy in the 28 days before the build, asked at their start, in place of the newest file's


HALVES, FIXED = tuple((h, 0) for h in own_lists.HALF_LIVES), tuple((h, 0) for h in MONTHS)
TODAY, TODAY_BEFORE = "today's row", "today's row, taught by the 28 days before"
WAYS = {
    TODAY: Way(("the ranker's", "times")),
    "the repurchase share": Way(("the ranker's", "times", "share"), code=1),
    "a fading count, 56 days": Way(("the ranker's", "faded"), FIXED, 2),
    "a fading count, the build's half-life": Way(("the ranker's", "faded"), HALVES, 3),
    "both, 56 days": Way(("the ranker's", "faded", "share"), FIXED, 4),
    "both, the build's half-life": Way(("the ranker's", "faded", "share"), HALVES, 5),
    "list c's three numbers, the build's half-life": Way(("faded", "share", "sold"), HALVES, 6),
    "list c, only the line learned": Way(("list c",), tuple((h, p) for h in own_lists.HALF_LIVES for p in own_lists.POWERS), 7),
    "both, taught by the 28 days before": Way(("the ranker's", "faded", "share"), HALVES, 8, True),
}


def fitted(way, numbers, y):
    """The setting of a way under which lessons are the likeliest, of equals the first, with its weights and bias."""
    best = None
    for setting in way.settings:
        x = numbers.of(way.names, *setting)
        w, b = build.fit_logistic(x, y)
        score = x @ w + b
        loss = np.logaddexp(0, score).sum() - score[y].sum()
        if best is None or loss < best[0]:
            best = loss, setting, w, b
    return best[1:]


def scores_of(way, asked, lessons, y, slope, bias):
    """The scores of the own items asked by a way that the lessons teach, on the ranker's scale, and the setting that they choose."""
    setting, w, b = fitted(way, lessons, y)
    return (asked.of(way.names, *setting) @ w + b - bias) / slope, setting


def newest_lessons(path):
    """What the newest file teaches a way for a file of read or small: the numbers of own items, whether each was bought, and the slope and the bias of build.own_weights' line through the best new items."""
    t = Requests(path, "taught")
    return Numbers(t, t.file["taught_items"]), t.y, float(t.file["slope"]), float(t.file["bias"])


def lessons_of_file(path):
    """What teaches a way for a file of read or small, by whether the 28 days before teach it: the numbers of own items, whether each was bought, and the slope and the bias of build.own_weights' line through the best new items. The 28 days before are the period before, in read's file of it or in that of read --earlier, and those of a small shop are kept beside it. Where nobody bought an own item again in them, the newest file teaches."""
    newest = newest_lessons(path)
    if path.parts[-3] == "small":
        m = Requests(path.parents[1].with_name("small-earlier") / path.parent.name / path.name)
    else:
        seed, at = path.stem.split("-")
        m = Requests(path.with_name(f"{seed}-{int(at) - 1}.npz") if int(at) else path.parents[2] / EARLIER / "read" / path.parent.name / path.name)
    if not m.y.any():
        return {False: newest, True: newest}
    first = (np.arange(len(m.new_of)) - np.searchsorted(m.new_of, m.new_of) < build.RANKED) & (m.d["n_hist"][m.new_of] > 0)
    return {False: newest, True: (Numbers(m, m.file["items"]), m.y, *build.line(m.d["new_score"][first].astype(np.float64), m.new_y[first]))}


def counted(path):
    """Writes, for each request of a file of read or small, the right own items, the right new ones and the own items shown of every way, and what its lessons chose. A shop where nobody who teaches bought an own item again has no own.npy, and every way is as today."""
    out = path.parents[2] / "ways" / path.parent.relative_to(path.parents[2]) / path.name
    if out.exists():
        return
    r, t, save = Requests(path), Requests(path, "taught"), {}
    if len(r.file["own_npy"]):
        asked, lessons = Numbers(r, r.file["items"]), lessons_of_file(path)
        for name, way in (WAYS | {TODAY_BEFORE: WAYS[TODAY]._replace(before=True)}).items():
            score, setting = scores_of(way, asked, *lessons[way.before])
            places = r.places(score)
            save[f"{name}/right"], save[f"{name}/setting"] = np.column_stack([r.right(r.place(score), places), places]).astype(np.int16), np.array(setting, float)
            if name == TODAY and np.abs(score - r.auto()).max() > 1e-3 * np.abs(r.auto()).max():
                sys.exit(f"{path}: today's row is not own.npy's")
    together.save(out, user=r.d["user"], orders=r.d["orders"], lessons=len(t.d["ts"]), again=len(np.unique(t.of[t.y])), **save)


def rival(a):
    """List c as own_lists.py has it for a case's period, its half-life and power chosen on the 28 days before: the right own and new items of each request."""
    name, at, work = a
    out = work / "list" / name / f"{at}.npz"
    if out.exists():
        return
    c = case(name, work)
    T = c.starts[at]
    how, asked = own_lists.chosen(c.rows, T)[1], own_lists.Asked(c.rows, T)
    together.save(out, user=np.array(asked.users), right=asked.right(own_lists.Own(c.rows, T).lists(how, asked.users)).astype(np.int16), setting=np.array(how, float))


# Small shops


SIZES, OF, JUDGES = (200, 400, 800, 1600), 12, 1000  # customers of a small shop, how many shops of each size, and the most customers who judge one: D214's


def small(a):
    """D214's small shop: n customers drawn from a shop with all of their orders, and its bundle asked for other customers of the shop who buy in the 28 days from the build and had bought before, with list c of the small shop's own numbers beside it."""
    name, n, k, work = a
    out, beside, earlier = (work / step / name / f"{n}-{k}.npz" for step in ("small", "list-small", "small-earlier"))
    if out.exists() and beside.exists() and earlier.exists():
        return
    build.SEED, c, rng = k + 1, case(name, work), np.random.default_rng((n, k, 14))
    T = c.starts[k % len(c.starts)]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + ba.SPAN]
    users = sorted({u for u, _, t in rows if t < T})
    if n > len(users) / 2:
        return
    mine = set(rng.choice(users, n, replace=False).tolist())
    export = [r for r in rows if r[0] in mine and r[2] < T]
    judges = rng.permutation([u for u in customers_of(rows, T) if u not in mine])[:JUDGES].tolist()
    known, ix = set(judges), {i: j for j, i in enumerate(sorted({i for _, i, _ in export}), 1)}

    def shown(path, export, ix, rows, users, T):
        """What read keeps, of a bundle of export and requests of users at T."""
        state = fresh.State(export, ix, c.retention)
        model, ranker, arrays = bundle_of(export, ix, c, state)
        together.save(path, **arrays, **asked_of(rows, users, T, ix, c, state, model, ranker).arrays("asked"))
        return arrays
    start = T - ba.SPAN
    before = [r for r in export if r[2] < start]
    shown(earlier, before, {i: j for j, i in enumerate(sorted({i for _, i, _ in before}), 1)}, export, customers_of(export, start), start)
    arrays = shown(out, export, ix, [r for r in rows if r[0] in known], judges, T)
    r, listed, wanted = Requests(out), Listed(export, T, own_lists.chosen(export, T)[1]), {u: set() for u in judges}
    had = {(u, i) for u, i, t in rows if u in known and t < T}
    for u, i, t in rows:
        if t >= T and u in known and (u, i) not in had:
            wanted[u].add(ix.get(i, 0))
    places = np.minimum(r.d["n_own"], sh.K)
    together.save(beside, right=np.column_stack([r.right(listed.place(r, "c"), places)[:, 0], listed.filled(r, places, [wanted[u] for u in judges])]).astype(np.int16), setting=np.array(listed.how["c"], float))
    print(name, n, k, f"{arrays['model']}, {arrays['teach']} requests teach", flush=True)


def smalls(work):
    return [(name, n, k, work) for name in SHOPS for k in range(OF) for n in SIZES]


# The choice


SETS = {"X5": X5, GROCERY: (GROCERY,), **{name: (name,) for name in SHOPS}}  # X5's remainders are read as one supermarket
GROUPS = {"all": (1, 10**9), "one order": (1, 1), "several orders": (2, 10**9)}  # before the request
C = "list c"
ALIKE, NEWS = .003, -.05  # when two ways are alike, and the most that a way may lose of the right new items


class Found(NamedTuple):
    """The requests of a set, a mean over the seeds: whose they are, their orders before, their period, and by way the right own items, the right new ones and the own items shown."""

    user: np.ndarray
    orders: np.ndarray
    at: np.ndarray
    ways: dict


def ways_of(paths):
    """{way: a mean over the files, one for each seed, of right and shown}, with the file's users and orders and the settings chosen."""
    some = [dict(np.load(p)) for p in paths]
    names = [k.removesuffix("/right") for k in some[0] if k.endswith("/right")]
    return some[0]["user"], some[0]["orders"], {n: np.mean([d[f"{n}/right"] for d in some], 0) for n in names}, {n: [tuple(d[f"{n}/setting"].tolist()) for d in some] for n in names}


def found_of(work, cases):
    parts, chose = [], defaultdict(list)
    for name in cases:
        for at in range(len(case(name, work).starts)):
            users, orders, ways, settings = ways_of([work / "ways/read" / name / f"{seed}-{at}.npz" for seed in SEEDS])
            theirs = np.load(work / "list" / name / f"{at}.npz")
            assert (theirs["user"] == users).all()
            ways[C] = np.column_stack([theirs["right"], np.zeros(len(users))]).astype(float)
            parts.append((np.char.add(f"{name} ", users), orders, np.full(len(users), at), ways))
            for n, x in settings.items():
                chose[n] += x
            chose[C].append(tuple(theirs["setting"].tolist()))
    names = [n for n in parts[0][3] if all(n in p[3] for p in parts)]
    return Found(*(np.concatenate([p[k] for p in parts]) for k in range(3)), {n: np.concatenate([p[3][n] for p in parts]) for n in names}), chose


def held(found):
    """Ends the run if today's row or list c finds others than own-lists.md has."""
    for name, want in KNOWN.items():
        shop = next(shop for shop, cases in SETS.items() if name in cases)
        k = np.char.startswith(found[shop].user, f"{name} ") & (np.isin(name, SHOPS) | (found[shop].at == 1))
        if (got := tuple(f"{found[shop].ways[way][k, :2].sum(1).mean():.4f}" for way in (TODAY, C))) != want:
            sys.exit(f"{name}: today's row and list c give {got}, and own-lists.md has {want}")


def changes_of(a):
    """{way: its change over the first, and over list c, each with its 95% interval}, all on the same draws of the customers."""
    ways, users = a
    drawn, names = sh.resampled(list(ways.values()), users), list(ways)
    out = {}
    for k, n in enumerate(names):
        out[n] = [(ways[n].sum() / ways[m].sum() - 1, *np.percentile((drawn[:, k] - drawn[:, names.index(m)]) / ways[m].mean(), [2.5, 97.5]).tolist()) for m in (TODAY, C)]
    return out


def small_found(work):
    """{shop: the right items of every small shop drawn from it, a row for each and a column for each way}, with how many of its customers taught by an own item bought again, and the ways."""
    out, names = defaultdict(list), [*WAYS, C]
    for name, n, k, _ in smalls(work):
        if (path := work / "ways/small" / name / f"{n}-{k}.npz").exists() and f"{TODAY}/right" in (d := np.load(path)).files:
            right = [d[f"{way}/right"][:, :2].sum() for way in WAYS] + [np.load(work / "list-small" / name / path.name)["right"].sum()]
            out[name].append((np.array(right, float), int(d["again"]), len(d["user"])))
    return out, names


def rule(changes, by_period, small, news):
    """{way: why it is out, nothing if it is not}, and the way that is chosen. changes are {(shop, group): changes_of}, by_period the same of X5's periods, small changes_of over the small shops, news {(shop, way): the change of the right new items}."""
    out = {}
    for way in WAYS:
        out[way] = [f"{shop}, {group}: wholly below today's" for (shop, group), c in (changes | by_period | {("small shops", "all"): small}).items() if c[way][0][2] < 0]
        out[way] += [f"{shop}: {news[shop, way]:+.1%} right new items" for shop in SETS if news[shop, way] < NEWS]
    gain = {way: float(np.mean([changes[shop, "all"][way][0][0] for shop in SETS])) for way in WAYS}
    may = [way for way in WAYS if not out[way]]
    alike = [way for way in may if gain[way] >= max(gain[w] for w in may) - ALIKE]
    return out, gain, min(alike, key=lambda way: (WAYS[way].code, -gain[way]))


def ways_table(work, out):
    todo = [p for step in ("read", "small") for p in sorted((work / step).glob("*/*-*.npz"))]
    if len([p for p in todo if p.parts[-3] == "read"]) != (n := sum(len(case(name, work).starts) for name in CASES) * len(SEEDS)):
        sys.exit(f"read has not kept all of the {n} files")
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(counted, todo))
        list(ex.map(rival, [(name, at, work) for name in CASES for at in range(len(case(name, work).starts))]))
        found = dict(zip(SETS, ex.map(found_of, [work] * len(SETS), SETS.values())))
        held({shop: f for shop, (f, _) in found.items()})
        jobs = {(shop, group): ({n: x[k, :2].sum(1) for n, x in f.ways.items()}, f.user[k]) for shop, (f, _) in found.items() for group, (lo, hi) in GROUPS.items() for k in [(f.orders >= lo) & (f.orders <= hi)]}
        x5 = found["X5"][0]
        periods = {("X5", when): ({n: x[k, :2].sum(1) for n, x in x5.ways.items()}, x5.user[k]) for at, when in enumerate(("the 28 days before the last 28", "the last 28 days")) for k in [x5.at == at]}
        kinds, names = small_found(work)
        shops = [x for some in kinds.values() for x, *_ in some]
        smalls_ = {("small shops", what): (dict(zip(names, np.array(some).T)), np.arange(len(some))) for what, some in {"all": shops, **{f"drawn from {name}": [x for x, *_ in some] for name, some in kinds.items()},
                   **{f"{lo} or more who taught by an own item bought again" if hi > 10**8 else f"{lo} to {hi} who did": [x for some in kinds.values() for x, again_, _ in some if lo <= again_ <= hi] for lo, hi in ((1, 9), (10, 49), (50, 10**9))}}.items() if some}
        changes = dict(zip(everything := jobs | periods | smalls_, ex.map(changes_of, everything.values())))
    news = {(shop, way): f.ways[way][:, 1].mean() / f.ways[TODAY][:, 1].mean() - 1 for shop, (f, _) in found.items() for way in WAYS}
    small = changes["small shops", "all"]
    why, gain, pick = rule({k: changes[k] for k in jobs}, {k: changes[k] for k in periods}, small, news)
    (work / "chosen.json").write_text(json.dumps(pick))
    text = ["# Ways to order a customer's own items", "", f"`own_auto.py ways` at {sh.head()}, by the rule of docs/DECISIONS.md, D240, which was pushed before the first of these tables. Right items of ten with `own` \"auto\": a request for each customer who buys in 28 days and had bought before, asked for at their start, by the replay of the builder and the gateway. "
            f"A mean over {len(SEEDS)} seeds of ALS. 95% intervals over {sh.RESAMPLES:,} draws of the customers. List c is that of [own-lists.md](../rankers/own-lists.md), chosen anew on the 28 days before each period. Where that file has figures, of X5's remainder 1 and Ta-Feng in the last 28 days and of the other three shops, today's row and list c find the same here to the fourth decimal, or the program ends.", "", f"By the rule: **{pick}**.", "",
            "## The rule", "", "| way | mean change over the five shops | order of code | out because |", "|---|---:|---:|---|", *(f"| {way} | {gain[way]:+.2%} | {WAYS[way].code} | {'; '.join(why[way])} |" for way in WAYS)]
    for title, against in (("Change over today's", 0), ("Change over list c", 1)):
        text += ["", f"## {title}", "", "All customers.", "", "| way | " + " | ".join(f"{shop}, {len(f.user):,} requests" for shop, (f, _) in found.items()) + f" | small shops, {len(shops)} |", "|---|" + "---|" * (len(SETS) + 1),
                 *(f"| {way} | " + " | ".join(span(changes[shop, "all"][way][against]) for shop in SETS) + f" | {span(small[way][against])} |" for way in [*WAYS, C] if way != (TODAY, C)[against])]
    text += ["", "## Right items, bought before + new, and own items shown", "", "| way | " + " | ".join(SETS) + " |", "|---|" + "---|" * len(SETS),
             *(f"| {way} | " + " | ".join("{:.4f} + {:.4f}, {:.2f}".format(*f.ways[way].mean(0)) if way != C else "{:.4f} + {:.4f}".format(*f.ways[way].mean(0)) for f, _ in found.values()) + " |" for way in [*WAYS, C])]
    text += ["", "## Groups", "", "The change over today's.", "", "| shop | customers | requests | " + " | ".join([*list(WAYS)[1:], C]) + " |", "|---|---|---:|" + "---|" * len(WAYS),
             *(f"| {shop} | {group} | {len(everything[shop, group][1]):,} | " + " | ".join(span(changes[shop, group][way][0]) for way in [*list(WAYS)[1:], C]) + " |" for shop, group in everything if group != "all")]
    f = {shop: x for shop, (x, _) in found.items()}
    text += ["", "## Taught by the 28 days before", "", "The customers who bought in the 28 days before a period, asked for at their start by a bundle of the orders before them, as lessons in place of the newest file's. The change over the same numbers taught as today, all customers.", "", "| the numbers of | " + " | ".join(SETS) + " |", "|---|" + "---|" * len(SETS),
             *(f"| {way} | " + " | ".join(span(ba.change_of(f[shop].ways[way][:, :2].sum(1), f[shop].ways[before][:, :2].sum(1), f[shop].user)) for shop in SETS) + " |" for way, before in ((TODAY, TODAY_BEFORE), ("both, the build's half-life", "both, taught by the 28 days before")))]
    text += ["", "## What the lessons chose", "", "The half-lives in days, and for list c the power of the sales, with how many bundles took each.", "", "| way | " + " | ".join(SETS) + " |", "|---|" + "---|" * len(SETS)]
    for way in [*(w for w in WAYS if len(WAYS[w].settings) > 1), C]:
        cells = []
        for _, chose in found.values():
            some = sorted(chose[way], reverse=True)
            cells.append(", ".join(f"{h:g}{f' and {p:g}' if way in (C, 'list c, only the line learned') else ''}: {some.count((h, p))}" for h, p in dict.fromkeys(some)).replace("inf", "none"))
        text.append(f"| {way} | " + " | ".join(cells) + " |")
    sh.write(out, text)


# All right items against the new ones


SHIFTS = (-math.inf, -2, -1, -.5, 0, .5, 1, 2, math.inf)  # logits added to the own items' scores: with the first a list holds none, with the last nothing else while there are any
CURVES = {"X5, the last 28 days": (X5, 1), "X5, the 28 days before": (X5, 0), f"{GROCERY}, the last 28 days": ((GROCERY,), 1)}


def curve_of(a):
    """For a file of read the sums over its requests of the right own items, the right new ones and the own items shown: by today's way and by the one chosen with every shift, and with the own items by either in 0 to 10 places for everybody."""
    path, pick = a
    r, lessons, out = Requests(path), lessons_of_file(path), {}
    asked = Numbers(r, r.file["items"])
    for way in dict.fromkeys((TODAY, pick)):
        numbers, y, slope, bias = lessons[WAYS[way].before]
        score, _ = scores_of(WAYS[way], asked, numbers, y, slope, bias)
        place = r.place(score)
        for shift in SHIFTS:
            places = np.full(r.size, sh.K if shift > 0 else 0) if math.isinf(shift) else r.places(score + shift / slope)
            out[way, shift] = [*r.right(place, places).sum(0), np.minimum(places, r.d["n_own"]).sum()]
        for k in range(sh.K + 1):
            out[way, k, "places"] = [*r.right(place, np.full(r.size, k)).sum(0), np.minimum(k, r.d["n_own"]).sum()]
    return r.size, out


def curve(work, out):
    pick, text = json.loads((work / "chosen.json").read_text()), []
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for title, (cases, at) in CURVES.items():
            some = list(ex.map(curve_of, [(work / "read" / name / f"{seed}-{at}.npz", pick) for name in cases for seed in SEEDS]))
            n = sum(size for size, _ in some)
            mean = {k: np.sum([x[k] for _, x in some], 0) / n for k in some[0][1]}
            theirs = np.concatenate([np.load(work / "list" / name / f"{at}.npz")["right"] for name in cases]).mean(0)
            cell = "{:.4f} | {:.4f} | {:.2f}".format
            text += ["", f"## {title}", "", f"List c: {theirs.sum():.4f} right items, {theirs[1]:.4f} of them new.", "", "| logits added to an own item's score | " + " | ".join(f"{way}: right of ten | of them new | own items shown" for way in dict.fromkeys((TODAY, pick))) + " |", "|---:|" + "---:|" * 3 * len({TODAY, pick}),
                     *(f"| {'no own item' if shift == -math.inf else 'own items first' if shift == math.inf else f'{shift:+g}'} | " + " | ".join(cell(mean[way, shift][:2].sum(), *mean[way, shift][1:]) for way in dict.fromkeys((TODAY, pick))) + " |" for shift in SHIFTS), "",
                     "| places for own items, the same for everybody | " + " | ".join(f"{way}: right of ten | of them new | own items shown" for way in dict.fromkeys((TODAY, pick))) + " |", "|---:|" + "---:|" * 3 * len({TODAY, pick}),
                     *(f"| {k} | " + " | ".join(cell(mean[way, k, "places"][:2].sum(), *mean[way, k, "places"][1:]) for way in dict.fromkeys((TODAY, pick))) + " |" for k in range(sh.K + 1))]
    sh.write(out, ["# All right items against the new ones", "", f"`own_auto.py curve` at {sh.head()}: what a list of ten finds when more or fewer of its places go to own items, by today's row of weights and by the way that `ways` chose, **{pick}**. The requests, the seeds and list c are those of ways.md. With 0 logits it is `own` \"auto\".", *text])


# Looked at after the choice, in no rule


START = "asked at the newest file's start"


def small_of(path):
    """Of a small shop how many who taught bought an own item again, and over its requests the sums of the right own and new items and of the own items shown of today's row, of the share, of today's order with own items in every place, and of list c."""
    r = Requests(path)
    if not len(r.file["own_npy"]):
        return None
    d, places = np.load(path.parents[2] / "ways/small" / path.parent.name / path.name), np.minimum(r.d["n_own"], sh.K)
    first = np.column_stack([r.right(r.place(r.auto()), places), places])
    theirs = np.column_stack([np.load(path.parents[2] / "list-small" / path.parent.name / path.name)["right"], places])
    return path.parent.name, int(d["again"]), r.size, np.array([d[f"{TODAY}/right"].sum(0), d["the repurchase share/right"].sum(0), first.sum(0), theirs.sum(0)], float)


def start_of(a):
    """The right items of each request of a period of GAP by some ways taught as today, and by the same customers asked at the start of the newest file. The line through the new items' scores stays today's."""
    work, name, seed = a
    path = work / "read" / name / f"{seed}-1.npz"
    r, t, lessons, out = Requests(path), Requests(work / "taught" / name / path.name, "at the start of the newest file"), lessons_of_file(path)[False], {}
    asked = Numbers(r, r.file["items"])
    for way in (TODAY, "the repurchase share", "both, the build's half-life"):
        for title, some in ((way, lessons), (f"{way}, {START}", (Numbers(t, r.file["taught_items"]), t.y, *lessons[2:]))):
            score, _ = scores_of(WAYS[way], asked, *some)
            out[title] = r.right(r.place(score), r.places(score))
    return r.d["user"], out


def after(work, out):
    ways = [TODAY, "the repurchase share", "both, the build's half-life", "list c's three numbers, the build's half-life", C]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        found = {shop: found_of(work, SETS[shop])[0] for shop in ("X5", GROCERY)}
        parts = {(shop, at): ({n: f.ways[n][f.at == at] for n in ways}, f.user[f.at == at]) for shop, f in found.items() for at in (0, 1)}
        changes = dict(zip(parts, ex.map(changes_of, [({n: x[:, :2].sum(1) for n, x in some.items()}, users) for some, users in parts.values()])))
        one = {(name, at): (f.ways, f.user, k) for f in [found["X5"]] for name in X5 for at in (0, 1) for k in [np.char.startswith(f.user, f"{name} ") & (f.at == at)]}
        rests = dict(zip(one, ex.map(changes_of, [({n: some[n][k, :2].sum(1) for n in ways}, users[k]) for some, users, k in one.values()])))
        small_ = [x for x in ex.map(small_of, sorted((work / "small").glob("*/*.npz"))) if x]
        starts = {known: list(ex.map(start_of, [(work, name, seed) for seed in SEEDS])) for name, known in GAP}
    text = ["# Looked at after the choice", "", f"`own_auto.py after` at {sh.head()}. None of this is in the rule of D240, and nothing was chosen by it. The requests, the seeds and list c are those of [ways.md](ways.md).", "", "## X5 and Ta-Feng by period", "",
            "| shop | period | way | right, bought before | right, new | right of ten | change over list c |", "|---|---|---|---:|---:|---:|---|"]
    for (shop, at), (some, users) in parts.items():
        text += [f"| {shop} | {('the 28 days before the last 28', 'the last 28 days')[at]}, {len(users):,} requests | {n} | {x[:, 0].mean():.4f} | {x[:, 1].mean():.4f} | {x[:, :2].sum(1).mean():.4f} | {span(changes[shop, at][n][1]) if n != C else ''} |" for n, x in some.items()]
    text += ["", "## The repurchase share, by X5's remainders", "", "| remainder | period | requests | today's row | the share | change over today's row | change over list c |", "|---|---|---:|---:|---:|---|---|",
             *(f"| {name} | {('the 28 days before the last 28', 'the last 28 days')[at]} | {one[name, at][2].sum():,} | " + " | ".join([*(f"{one[name, at][0][n][one[name, at][2], :2].sum(1).mean():.4f}" for n in ways[:2]), *map(span, c["the repurchase share"])]) + " |" for (name, at), c in rests.items())]
    text += ["", "## Small shops", "", "By how many of the customers who taught bought an own item again. In all places means that the own items stand first, by today's order, and new ones get what they leave.", "",
             "| shops drawn from | taught by an own item bought again | shops | list | right, bought before | right, new | right of ten | own items shown |", "|---|---|---:|---|---:|---:|---:|---:|"]
    for name in SHOPS:
        for lo, hi in ((1, 9), (10, 49), (50, 10**9)):
            if some := [x for x in small_ if x[0] == name and lo <= x[1] <= hi]:
                mean = sum(x[3] for x in some) / sum(x[2] for x in some)
                text += [f"| {name} | {f'{lo} to {hi}' if hi < 10**9 else f'{lo} or more'} | {len(some)} | {title} | {a:.4f} | {b:.4f} | {a + b:.4f} | {c:.2f} |" for title, (a, b, c) in zip((TODAY, "the repurchase share", "today's row, own items in all places", C), mean)]
    text += ["", f"## The newest file's customers {START}", "", "In place of their first purchase in it, as in gap.md, with the numbers of two ways. The last period of X5's remainder 1 and of Ta-Feng.", "", "| shop | way | right, bought before | right, new | right of ten | change over today's row |", "|---|---|---:|---:|---:|---|"]
    for known, some in starts.items():
        mean = {n: np.mean([x[n] for _, x in some], 0) for n in some[0][1]}
        text += [f"| {known} | {n} | {x[:, 0].mean():.4f} | {x[:, 1].mean():.4f} | {x.sum(1).mean():.4f} | {span(ba.change_of(mean[TODAY].sum(1), x.sum(1), some[0][0])) if n != TODAY else ''} |" for n, x in mean.items()]
    sh.write(out, text)


def made_of(name, work):
    """What the replays of a case hang on: its orders and the text of what reads them."""
    program = [HERE / f"{m}.py" for m in ("build", "fresh", "again", "together", "bundle_age", "short_histories", "split")]
    texts = "".join([*map(build.sha256, program), *map(inspect.getsource, (Kept, lessons_of, kept_lessons, line_of, asked_of, customers_of, items_of, read))])
    return {"program": hashlib.sha256(texts.encode()).hexdigest(), "orders": build.sha256((work.parent if work.name == EARLIER else work) / name / "lines.csv.gz")}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Where `own` \"auto\" loses against a simple list (D239 to D244).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("lines")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--x5", type=pathlib.Path, metavar="ZIP")
    s.add_argument("--grocery", type=pathlib.Path, metavar="DIR")
    s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    for step in ("read", "teach"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
        s.add_argument("--at", nargs="+", type=int)
        s.add_argument("--seed", nargs="+", type=int, default=SEEDS)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step == "read":
            s.add_argument("--earlier", action="store_true", help="the 28 days before each case's first period, which teach a way for it")
    s = sub.add_parser("small")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    for step in ("gap", "ways", "curve", "after"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "lines":
        lines(a.work, a.case, a.x5, a.grocery and a.grocery.resolve())
    if "earlier" in a and a.earlier:
        a.work = a.work / EARLIER
    if a.step in ("read", "teach"):
        run, kept = (read, "read") if a.step == "read" else (teach, "taught")
        for n in a.case:
            again.held_to(a.work / kept / n, made_of(n, a.work))
        todo = [(n, at, seed, a.work) for seed in a.seed for n in a.case for at in range(len(case(n, a.work).starts)) if a.at is None or at in a.at]
        with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
            list(ex.map(run, todo))
    if a.step == "small":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(small, smalls(a.work)))
    if a.step == "gap":
        gap(a.work, a.out)
    if a.step == "ways":
        ways_table(a.work, a.out)
    if a.step == "curve":
        curve(a.work, a.out)
    if a.step == "after":
        after(a.work, a.out)
