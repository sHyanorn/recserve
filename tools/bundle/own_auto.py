"""Where `own` "auto" finds fewer right items than a good simple list of a
customer's own purchases, and which change gets them back (docs/DECISIONS.md,
D239 to D244).

usage: own_auto.py lines WORK [--x5 ZIP] [--grocery DIR] [--case NAME...]
       own_auto.py read|teach WORK [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       own_auto.py gap WORK OUT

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
that teach the bundle built at its start, and today's weights. teach asks the
customers who teach in other ways, for gap, which takes the difference between
"auto" and list c of own_lists.py apart, in the last period of X5's remainder 1
and of Ta-Feng, whose figures own-lists.md has.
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
KEEP = 20  # new items kept of a request, the best by the ranker


# The orders


def x5_lines(path, rests):
    """The lines of X5's customers by the remainder of their ID, each as again.cards gives one: one reading of the file, no line of another remainder kept."""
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
    """again.py's periods of a shop, or the last two periods of 28 days of another set's file."""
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
KNOWN = {name: own_lists.KNOWN[known][0] for name, known in GAP}
LIST = {"X5-1": "3.1533", GROCERY: "0.9418"}  # c there
ORDERS = {"most": "most, the times bought", "a": "a, of equals what sells more", "b": "b, × the repurchase share", "c": "c, older purchases count less"}


class Listed:
    """The own items of a file's requests as own_lists.py orders them, all of it from the rows before the period."""

    def __init__(self, rows, T, picked):
        self.own, self.how = own_lists.Own(rows, T), {"most": "most", "a": "a", "b": "b", "c": picked}
        best = np.lexsort((np.arange(len(self.own.items)), -self.own.sold))
        self.sellers = best[self.own.sold[best] > 0] + 1  # every one, the best first, by the IDs of read

    def pairs(self, r):
        """The place in own_lists.py's arrays of each own item of the requests r."""
        o, users = self.own, np.array([self.own.at[u] for u in r.d["user"].tolist()])
        want = users[r.of] * len(o.items) + r.d["own"] - 1
        at = np.searchsorted(key := o.of * len(o.items) + o.item, want)
        assert (key[at] == want).all()
        return at

    def place(self, r, how):
        """Of each own item its place, by the lines that the gateway reads."""
        o, at = self.own, self.pairs(r)
        item = o.item[at]
        if how == "c":
            half, power = self.how["c"]
            keys = [np.bincount(r.event, .5 ** (r.purchases / half), len(r.of)) * o.share[item] * (1. + o.sold[item]) ** power, o.sold[item]]
        else:
            keys = {"most": [r.n], "a": [r.n, o.sold[item]], "b": [r.n * o.share[item], o.sold[item]]}[how]
        return r.place(*keys, r.last)

    def filled(self, r, shown):
        """The right new items of lists that hold, after so many own ones, the best sellers that the customer never had."""
        out, wanted = np.zeros(r.size), r.d["wanted_new"]
        for k in np.flatnonzero(shown < sh.K):
            mine = r.d["own"][r.start[k] : r.start[k] + r.d["n_own"][k]]
            first = self.sellers[: sh.K + len(mine)]
            out[k] = len(set(first[~np.isin(first, mine)][: sh.K - shown[k]].tolist()) & wanted[k])
        return out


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
    ix = {i: k for k, i in enumerate(listed.own.items.tolist(), 1)}
    wanted = [{ix[i] for i in asked.bought[u] - asked.had[u] if i in ix} for u in asked.users]

    @functools.cache
    def requests(path):
        r = Requests(path)
        assert r.d["user"].tolist() == asked.users and (r.d["orders"] == asked.orders).all()
        r.d["wanted_new"] = wanted
        return r
    whole = asked.right(listed.own.lists(picked, asked.users))
    if (got := f"{whole.sum(1).mean():.4f}") != LIST[name]:
        sys.exit(f"{name}: list c gives {got}, and own-lists.md has {LIST[name]}")

    def lists(how, all_own, sellers):
        def run(path):
            r = requests(path)
            place, places = r.place(r.auto()) if how == "auto" else listed.place(r, how), r.places(r.auto())
            places = np.minimum(r.d["n_own"], sh.K) if all_own else places
            right = r.right(place, places)
            if sellers:
                right[:, 1] = listed.filled(r, places)
            return right
        return mean_over(paths, run)
    today = lists("auto", False, False)
    if (got := f"{today.sum(1).mean():.4f}") != KNOWN[name]:
        sys.exit(f"{name}: the replay gives {got}, and own-lists.md has {KNOWN[name]}")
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


def job(a):
    return a[0](a[1])


def made_of(name, work):
    """What the replays of a case hang on: its orders and the text of what reads them."""
    program = [HERE / f"{m}.py" for m in ("build", "fresh", "again", "together", "bundle_age", "short_histories", "split")]
    texts = "".join([*map(build.sha256, program), *map(inspect.getsource, (Kept, lessons_of, kept_lessons, line_of, asked_of, customers_of, items_of, read))])
    return {"program": hashlib.sha256(texts.encode()).hexdigest(), "orders": build.sha256(work / name / "lines.csv.gz")}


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
    s = sub.add_parser("gap")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "lines":
        lines(a.work, a.case, a.x5, a.grocery and a.grocery.resolve())
    if a.step in ("read", "teach"):
        run, kept = (read, "read") if a.step == "read" else (teach, "taught")
        for n in a.case:
            again.held_to(a.work / kept / n, made_of(n, a.work))
        todo = [(n, at, seed, a.work) for seed in a.seed for n in a.case for at in range(len(case(n, a.work).starts)) if a.at is None or at in a.at]
        with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
            list(ex.map(run, todo))
    if a.step == "gap":
        gap(a.work, a.out)
