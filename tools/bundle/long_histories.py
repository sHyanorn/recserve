"""What a history of more than a customer's latest 500 lines finds of what they
buy again, and what it costs (docs/DECISIONS.md, D229 to D232).

usage: long_histories.py lines WORK [--x5 ZIP] [--case NAME...]
       long_histories.py lengths WORK OUT
       long_histories.py read WORK [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       long_histories.py choose|judge|touched WORK OUT
       long_histories.py gateway WORK OUT [--jobs N]
       long_histories.py time WORK OUT [--valkey ADDR]

A study: nothing of the product is changed or read by the product. The cases
are those of D204: the three shops' periods of 28 days before their validation
cuts and, of X5's customers, those whose ID has a SHA-256 that leaves 2, 3 or
4 when divided by 20, each remainder a shop of its own with its last two
periods. ZIP is X5's file as D194 names it. WORK keeps what the steps compute,
none of which enters the repository, and the same command goes on after a stop.

lines writes the orders of the cases. lengths counts which customers and
requests have more lines in a year than a request reads. read replays what the
builder and the gateway do, once for each of LIMITS and for OVER_ALL, on the
same requests, and keeps what each list shows. choose compares them on the half
that chooses and judge applies the registered rule to the other half. touched
says what else the limit changes. gateway builds the builder and the gateway
with other limits, in worktrees in WORK, and holds the replay against their
answers. time asks these gateways, one after another, with the Valkey of
deploy/compose.yaml at ADDR and with their own store, how long a request
takes: run it with nothing beside it. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import contextlib
import csv
import functools
import gzip
import hashlib
import http.client
import inspect
import json
import math
import os
import subprocess
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own
import short_histories as sh
import together

import numpy as np

YEAR, K = together.YEAR, sh.K
SHOPS = tuple(ba.SHOPS)
RESTS = (2, 3, 4)  # of X5's customers by again.PART; 0 and 1 were read before, 5 and up are for a confirmation
X5 = tuple(f"X5-{rest}" for rest in RESTS)
CASES = (*SHOPS, *X5)
SEEDS = (1, 2, 3)
TODAY, NONE, OVER_ALL = "500", "none", "500, bought over all"
LIMITS = {TODAY: 500, "1,000": 1000, "2,000": 2000, "5,000": 5000, NONE: math.inf}  # the latest lines of the 365 days that a request reads
SYSTEMS = (*LIMITS, OVER_ALL)  # what is compared, in the order in which one that is alike goes before another


def case(name, work):
    if name in X5:
        return again.case("X5", HERE, work / "x5" / name.split("-")[1])
    return again.case(name, HERE, work)


def lines(work, x5, names):
    """The orders of the cases, as again.py and D194 read and clean them."""
    if some := [n for n in names if n in X5 and not orders_file(work, n).exists()]:
        if not x5:
            sys.exit("--x5 names X5's file")
        with ProcessPoolExecutor(len(some)) as ex:
            list(ex.map(cards, [(x5, work, n) for n in some]))
    for name in names:
        c = case(name, work)
        days = [str(np.datetime64(t, "ms").astype("datetime64[D]")) for t in c.starts]
        print(name, f"{len(c.rows):,} lines of {len({u for u, *_ in c.rows}):,} customers, {len(days)} periods from {days[0]} to {days[-1]}", flush=True)


def orders_file(work, name):
    return work / "x5" / name.split("-")[1] / "X5/lines.csv.gz" if name in X5 else work / name / "lines.csv.gz"


def cards(a):
    path, work, name = a
    again.keep_lines(orders_file(work, name), again.cards(path, int(name.split("-")[1])))


# Who has more lines than a request reads


OVER = (500, 1000, 2000, 5000)


def lengths_of(a):
    """Of a case the lines in the year before each period, of every customer with one and of those who buy in the period and so are asked for, with whose they are and the period."""
    name, work = a
    c, times = case(name, work), defaultdict(list)
    for u, _, t in c.rows:
        times[u].append(t)
    names, by, had, asked = sorted(times), {u: np.sort(t) for u, t in times.items()}, [], []
    for at, T in enumerate(c.starts):
        for k, u in enumerate(names):
            old, a, b = np.searchsorted(by[u], [T - YEAR, T, T + ba.SPAN])
            if a > old:
                had.append((at, k, a - old))
            if a and b > a:
                asked.append((at, k, a - old))
    return name, np.array(had), np.array(asked), (c.starts[-1] - c.rows[0][2]) / fresh.DAY


def lengths(work, out):
    with ProcessPoolExecutor(3) as ex:
        got = {name: x for name, *x in ex.map(lengths_of, [(n, work) for n in CASES])}
    head = " | ".join(f"over {n:,}" for n in OVER)
    text = ["# Who has more lines than a request reads", "", f"`long_histories.py lengths` at {sh.head()}. A line is a customer's purchase of an item at a moment, one event of their history. Counted are the lines of the 365 days before a period of 28 days: "
            "of every customer with one, before the set's last period, and of the requests of all its periods, one for each customer who buys in a period and had bought before it. No list was made for this.", "",
            f"| | days of orders before the last period | customers | the longest | {head} | requests | {head} | of so many customers |", "|---|---:|---:|---:|" + "---:|" * (2 * len(OVER) + 2)]
    cells, spans = {}, []
    for name, (had, asked, days) in got.items():
        last = had[had[:, 0] == had[:, 0].max()]

        def share(x):
            return [f"{(x[:, 2] > n).sum():,} ({(x[:, 2] > n).mean():.2%})" for n in OVER]
        more = asked[asked[:, 2] > OVER[0]]
        cells[name] = more
        text.append(f"| `{name}` | {days:.0f} | {len(last):,} | {had[:, 2].max():,} | " + " | ".join(share(last)) + f" | {len(asked):,} | " + " | ".join(share(asked)) + f" | {len(set(more[:, 1])):,} |")
        if days < 365:
            spans.append(f"`{name}` {(last[:, 2] > OVER[0] * days / 365).mean():.2%}")
    text += ["", f"X5's file holds {got[X5[0]][2]:.0f} days before its last period and so no whole year. Customers with more than {OVER[0]} lines a year at the rate of those days, before the last period: " + ", ".join(s for s in spans if "X5" in s) + ".", "",
             "## `uci`'s requests with more than 500 lines, by the halves of D229", "", "| half | requests | over 500 lines | of so many customers | over 1,000 | of so many | over 2,000 | of so many |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    c, asked = case("uci", work), got["uci"][1]
    names = sorted({u for u, *_ in c.rows})
    halves = np.array([half_of("uci", at, names[k]) for at, k, _ in asked.tolist()])
    for half, what in ((0, "chooses"), (1, "judges"), (-1, "neither")):
        x = asked[halves == half]
        text.append(f"| {what} | {len(x):,} | " + " | ".join(f"{(x[:, 2] > n).sum():,} | {len(set(x[x[:, 2] > n][:, 1])):,}" for n in OVER[:3]) + " |")
    sh.write(out, text)


def odd(user):
    """Whether a customer is of the half that judges, by their ID alone."""
    return int(hashlib.sha256(user.encode()).hexdigest(), 16) % 2


def half_of(name, at, user):
    """0 for the requests on which a limit is chosen, 1 for those on which it is judged, -1 for neither. No customer is in both: of a shop, the even periods' requests of one half of the customers and the odd periods' of the other; X5's remainders share none."""
    if name in X5:
        return int(name != X5[0])
    return at % 2 if at % 2 == odd(user) else -1


# What the builder and the gateway read


class Asked(NamedTuple):
    """A request of a customer with some of their lines as history: the candidates for a place as a new item and their features, the own items and what own.npy reads of them, the own items in the order of `own` as a number, and what is right."""

    new: np.ndarray
    x: np.ndarray
    own: np.ndarray
    own_x: np.ndarray
    most: np.ndarray
    right: set


def by_count(lines):
    """The items of a history in the order of `own` as a number (D092): the most lines, then the latest first."""
    ids, back, n = np.unique(lines[::-1], return_index=True, return_counts=True)
    return ids[np.lexsort((back, -n))]


def over_all(vecs, src, hist, uv, scores, whole):
    """build.own_input, but with every item of the lines whole and how often it is in them, and the ranker's numbers of the shorter history hist."""
    ids, events = np.unique(whole, return_counts=True)
    return ids, np.column_stack([build.features(vecs, scores, hist, uv, ids, src.recency), np.log1p(events).astype(np.float32)])


@contextlib.contextmanager
def once():
    """build.ranker_input and build.own_input, each run once for a history and a time: most customers have the same one under every limit. For one set of vectors alone."""
    real, kept = {name: getattr(build, name) for name in ("source_scores", "ranker_input", "own_input")}, {}

    def of(name):
        def run(vecs, src, hist, uv, scores):
            if (key := (name, tuple(hist), src.recency.ts)) not in kept:
                kept[key] = real[name](vecs, src, hist, uv, scores())
            return kept[key]
        return run
    try:
        build.source_scores = lambda *args: functools.cache(lambda: real["source_scores"](*args))  # worked out when a request is new
        build.ranker_input, build.own_input = of("ranker_input"), of("own_input")
        yield
    finally:
        for name, f in real.items():
            setattr(build, name, f)


def cut(whole, limit):
    """The latest lines of a history that a limit leaves."""
    return whole if limit == math.inf else whole[-limit:]


class Bundle(NamedTuple):
    """What a bundle holds that hangs on the length of a history, and what taught it."""

    graph: bytes
    own: np.ndarray | None
    about: dict


def bundles(known, ix, c, state, limits):
    """The Bundle that the builder makes of the events known for each limit, {name: Bundle}, and for OVER_ALL. As build.main, the newest tenth is the labels, and every count and vector is of the events before it."""
    _, second = ba.split.cuts([t for *_, t in known])
    train, labels = known[:second], known[second:]
    vecs, _, user_vector, *_ = build.als_model(train, ix, c.als, "onnx")
    whole = functools.cache(build.retained(train, ix, c.retention, math.inf))
    seqs, first, n = dict.fromkeys(u for u, _, _ in train), {}, len(build.RANKER_FEATURES + build.RECENCY_FEATURES)
    for u, _, t in labels:
        first[u] = min(t, first.get(u, t))
    longest = max(len(whole(u, t)) for u, t in first.items() if u in seqs)

    def sources(ts):
        return build.streamed(state, ts, sh.W, True)

    def about(lessons, own, **more):
        return {"requests": len(lessons), "longer": sum(len(whole(u, first[u])) > build.HISTORY for u in lessons), "own_rows": sum(len(q[-1]) for q in lessons.values()), "own_bought": int(sum(q[-1].sum() for q in lessons.values())),
                "own": None if own is None else own.tolist(), **more}

    made, out = {}, {}
    with once():
        for name, limit in limits.items():
            if (key := min(limit, longest)) not in made:  # no history that teaches is longer: the same bundle
                (queries, lessons), = build.queries_by_model([(vecs, user_vector)], sources, seqs, labels, ix, lambda u, ts: cut(whole(u, ts), limit), build.MOST)
                graph, stats = build.train_ranker(list(queries.values()), n)
                unseen = build.unseen_scores(list(lessons.values()), n)
                weights = build.own_weights(list(lessons.values()), unseen)
                made[key] = Bundle(graph.SerializeToString(), weights, about(lessons, weights, model=stats["model"], teach=stats["requests"]))
                if limit == build.HISTORY:
                    today, scores, kind = lessons, unseen, stats
            out[name] = made[key]
    counted = dict(today)
    for u, q in today.items():
        if len(lines_ := whole(u, first[u])) > build.HISTORY:
            hist, src = cut(lines_, build.HISTORY), sources(first[u])
            uv = user_vector(hist)
            ids, x = over_all(vecs.astype(np.float64), src, hist, uv if uv.any() else None, build.source_scores(src, hist, len(vecs)), lines_)
            counted[u] = *q[:-2], x, np.isin(ids, list(q[4]))
    weights = build.own_weights(list(counted.values()), scores)
    out[OVER_ALL] = Bundle(out[TODAY].graph, weights, about(counted, weights, model=kind["model"], teach=kind["requests"]))
    return out


class Requests:
    """The customers who buy in the 28 days from T and had bought before, asked for at T, as the gateway reads them with the vectors of a bundle of the events known, under each limit. at[limit] says which of asked each request is."""

    def __init__(self, rows, known, T, ix, c, state, limits):
        vecs, encoder, *_ = build.als_model(known, ix, c.als, "onnx")
        v, encoder, whole = vecs.astype(np.float64), build.session(encoder), build.retained(known, ix, c.retention, math.inf)
        src = build.streamed(state, T, sh.W, True)
        src = src._replace(row=functools.cache(src.row))
        orders, had, bought = defaultdict(set), defaultdict(set), defaultdict(set)
        for u, i, t in rows:
            if t < T:
                orders[u].add(t)
                had[u].add(ix.get(i, 0))
            elif t < T + ba.SPAN:
                bought[u].add(ix.get(i, 0))  # 0 for an item first sold in the period, or not in the export
        self.users = sorted(set(bought) & set(orders))
        strange = np.array(state.best_sellers(T, sh.W, K))
        self.asked, self.at, self.year, self.about = [], {n: [] for n in (*limits, OVER_ALL)}, [], defaultdict(list)
        for u in self.users:
            lines_, want, places = whole(u, T), bought[u] - {0}, {}
            for name, limit in limits.items():
                hist = cut(lines_, limit)
                if len(hist) not in places:
                    places[len(hist)] = len(self.asked)
                    self.asked.append(self.of(v, encoder, src, hist, want, strange))
                self.at[name].append(places[len(hist)])
                self.about["gone " + name].append(len(want & had[u] - set(hist)))
            if len(lines_) > build.HISTORY:
                hist, q = cut(lines_, build.HISTORY), self.asked[self.at[TODAY][-1]]
                ids, x = over_all(v, src, hist, self.vector(encoder, hist), build.source_scores(src, hist, len(v)), lines_)
                others = ~np.isin(q.new, ids)
                self.at[OVER_ALL].append(len(self.asked))
                self.asked.append(Asked(q.new[others], q.x[others], ids, x, by_count(lines_), want))
            else:
                self.at[OVER_ALL].append(self.at[TODAY][-1])
            self.year.append(set(lines_))
            for k, x in (("lines", len(lines_)), ("orders", len(orders[u])), ("wanted", len(want)), ("again", len(want & had[u]))):
                self.about[k].append(x)

    @staticmethod
    def vector(encoder, hist):
        uv = build.encode(encoder, hist)  # the gateway's encoder rounds otherwise than the vectors that teach
        return uv if uv.any() else None

    def of(self, v, encoder, src, hist, want, strange):
        if not hist:  # nothing within the retention: a stranger, who gets the best sellers in order
            none = np.zeros(0, np.int64)
            return Asked(strange, None, none, np.zeros((0, len(FEATURES) + 1), np.float32), none, want)
        uv, scores = self.vector(encoder, hist), build.source_scores(src, hist, len(v))
        ids, _, x = build.ranker_input(v, src, hist, uv, scores)
        return Asked(ids, x, *build.own_input(v, src, hist, uv, scores), by_count(hist), want)


FEATURES = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES]


class Scored:
    """The scores that a bundle gives the items of the requests asked for, each request once."""

    def __init__(self, bundle, asked):
        self.session, self.own, self.asked, self.kept = build.session(bundle.graph), bundle.own, asked, {}

    def ready(self, places):
        """Scores the requests at places, many at a time."""
        todo = [p for p in dict.fromkeys(places) if p not in self.kept]
        for some in (todo[k : k + 500] for k in range(0, len(todo), 500)):
            ranked = [p for p in some if self.asked[p].x is not None and len(self.asked[p].new)]
            x = np.concatenate([self.asked[p].x for p in ranked]) if ranked else np.zeros((0, len(FEATURES)), np.float32)
            got = self.session.run(["score"], {"features": x})[0] if ranked else x[:, 0]
            scores = dict(zip(ranked, np.split(got, np.cumsum([len(self.asked[p].new) for p in ranked])[:-1])))
            for p in some:
                q = self.asked[p]
                new = scores.get(p, 1 / np.arange(1, len(q.new) + 1))
                mine = build.own_scores(self.own, q.own_x) if self.own is not None else np.full(len(q.own), -np.inf)
                by, own_ = np.lexsort((q.new, -new))[:K], np.lexsort((q.own, -mine))[:K]
                self.kept[p] = q.new[by], new[by], q.own[own_], mine[own_]

    def lists(self, p):
        """The ten items of `own` "auto", of `own` 5 and without own items, as (own items, new ones) and the scores of the first, as the gateway counts the places of own items (likelyOwn, ownItems)."""
        new, score, own_, mine = self.kept[p]
        n = 0
        while self.own is not None and n < len(own_) and (K - n > len(new) or mine[n] > score[K - n - 1]):
            n += 1
        five = self.asked[p].most[:FIVE]
        return (own_[:n], new[: K - n]), (five, new[: K - len(five)]), (own_[:0], new), (mine[:n], score[: K - n])


FIVE = 5  # the places of `own` as a number that is counted beside "auto"
COLUMNS = ("auto, bought before", "auto, new", "auto, own shown", "auto, shown as new and bought in the year", "five", "alone", "alone, shown and bought in the year", "alone, right and bought in the year")
AUTO, ALONE = slice(0, 2), slice(5, 8)


def limits_of(name, T, first):
    """The limits by name, and for X5 besides them 500 lines a year at the rate of the days that its file holds before T."""
    more = {A_YEAR: round(build.HISTORY * (T - first) / fresh.DAY / 365)} if name in X5 else {}
    return LIMITS | more


A_YEAR = "500 a year at the rate of the file's days"
GATEWAY = {("uci", 15): (TODAY, "2,000", NONE), ("uci", 5): (TODAY, NONE), ("X5-2", 1): (TODAY, NONE)}  # the periods and limits whose answers are asked of the gateway, with the first seed; the first period besides with the bundle of one limit in the gateway of the other


def pairs(limits):
    """Which bundles are asked with which histories: each limit's with its own, today's with every longer one, and those of the longer ones with today's."""
    longer = [n for n, limit in limits.items() if limit > build.HISTORY]
    return [(n, n) for n in (*limits, OVER_ALL)] + [(TODAY, n) for n in longer] + [(n, TODAY) for n in longer]


def made_of(name, work):
    """What the replays of a case hang on: its orders and the text of what reads them."""
    program = [HERE / f"{m}.py" for m in ("build", "fresh", "again", "together", "bundle_age", "short_histories", "split", "shops")]
    texts = "".join([*map(build.sha256, program), *(inspect.getsource(f) for f in (by_count, over_all, once, cut, bundles, Requests, Scored, limits_of, pairs, read)), repr(LIMITS)])
    return {"program": hashlib.sha256(texts.encode()).hexdigest(), "orders": build.sha256(orders_file(work, name))}


def read(a):
    """What the lists of one period show under each limit, with one seed of ALS."""
    name, at, seed, work = a
    out = work / "read" / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    c = case(name, work)
    T = c.starts[at]
    known = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    state, limits = fresh.State(known, ix, c.retention), limits_of(name, T, known[0][2])
    made = bundles(known, ix, c, state, limits)
    r = Requests(c.rows, known, T, ix, c, state, limits)
    keep = {(n, n) for n in GATEWAY.get((name, at), ())} if seed == SEEDS[0] else set()
    if keep and (name, at) == next(iter(GATEWAY)):
        keep |= {(TODAY, NONE), (NONE, TODAY)}
    same, arrays, lists = {}, {}, {}  # by the bundle's graph and weights
    for bundle, asked in pairs(limits):
        b = made[bundle]
        s = same.setdefault((b.graph, None if b.own is None else b.own.tobytes()), Scored(b, r.asked))
        s.ready(r.at[asked])
        got, kept = np.zeros((len(r.users), len(COLUMNS)), np.int16), []
        for q, p in enumerate(r.at[asked]):
            auto, five, alone, scores = s.lists(p)
            want, year = r.asked[p].right, r.year[q]
            right = [[i in want for i in x.tolist()] for x in (*auto, *five, alone[1])]
            again_ = [i in year for i in alone[1].tolist()]
            got[q] = sum(right[0]), sum(right[1]), len(auto[0]), sum(i in year for i in auto[1].tolist()), sum(right[2]) + sum(right[3]), sum(right[4]), sum(again_), sum(x and y for x, y in zip(right[4], again_))
            if (bundle, asked) in keep:
                kept.append([[[int(i) for i in x] for x in some] for some in (auto, five, alone)] + [[x.tolist() for x in scores]])
        if asked == OVER_ALL:
            got[:, ALONE] = arrays[f"right {TODAY}|{TODAY}"][:, ALONE]
        arrays[f"right {bundle}|{asked}"] = got
        if kept:
            lists[f"{bundle}|{asked}"] = kept
    if lists:
        path = work / "lists" / name / f"{seed}-{at}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"users": r.users, "items": [None, *ix], "lists": lists}))
    together.save(out, user=np.array(r.users), about=json.dumps({n: b.about for n, b in made.items()}), limits=json.dumps({n: None if x == math.inf else x for n, x in limits.items()}), **{k: np.array(v) for k, v in r.about.items()}, **arrays)
    print(name, seed, at, f"{len({id(b) for b in made.values()})} bundles, {len(r.users)} requests, {len(r.asked)} with histories of their own, {time.time() - began:.0f} s", flush=True)


# The comparison


SETS = CASES
GAIN, ALIKE = .02, .005  # what a longer history has to gain at uci, and how far behind the best one a smaller limit may be
SAME = ("electronics", "cosmetics")  # no customer has more than 500 lines: gateway builds a bundle of each without a limit, which is today's


class Found(NamedTuple):
    """The requests of a set in some half: the customers, their lines in the year before, the period, by bundle and history COLUMNS as a mean over the seeds, and how many items they buy again and, by limit, how many of these the lines read have dropped."""

    user: np.ndarray
    lines: np.ndarray
    at: np.ndarray
    right: dict
    gone: dict


def files(work, name):
    by = defaultdict(list)
    for f in sorted((work / "read" / name).glob("*-*.npz")):
        by[int(f.stem.split("-")[1])].append(f)
    return dict(sorted(by.items()))


def found(work, name, halves):
    """The Found of a case, of the requests whose half is among halves."""
    parts = []
    for at, paths in files(work, name).items():
        if len(paths) != len(SEEDS):
            sys.exit(f"{name} {at} has {len(paths)} seeds")
        some = [np.load(f) for f in paths]
        users = some[0]["user"].tolist()
        assert all(d["user"].tolist() == users for d in some)
        k = np.array([half_of(name, at, u) in halves for u in users])
        if k.any():
            parts.append(Found(some[0]["user"][k], some[0]["lines"][k], np.full(k.sum(), at), {w.removeprefix("right "): np.mean([d[w][k] for d in some], 0) for w in some[0].files if w.startswith("right ")},
                               {w.removeprefix("gone "): some[0][w][k] for w in some[0].files if w.startswith("gone ")} | {"again": some[0]["again"][k]}))
    if not parts:
        return None
    return Found(*(np.concatenate([p[j] for p in parts]) for j in range(3)), *({w: np.concatenate([p[j][w] for p in parts]) for w in parts[0][j]} for j in (3, 4)))


def changes(d, jobs):
    """The changes of the right items over today's, each with its 95% interval over the customers, of jobs, {key: (bundle and history, columns, among which requests, None for all)}: ba.change_of's, on the same draws, but all of one group of requests at a time."""
    groups, out = defaultdict(list), {}
    for key, (_, _, among) in jobs.items():
        groups[None if among is None else among.tobytes()].append(key)
    for keys in groups.values():
        among = jobs[keys[0]][2]
        k = np.ones(len(d.user), bool) if among is None else among
        x = np.stack([d.right[pair][k][:, columns].sum(1) for key in keys for pair, columns in ((own_pair(TODAY), jobs[key][1]), jobs[key][:2])], 1)
        _, at = np.unique(d.user[k], return_inverse=True)
        m = np.zeros((at.max() + 1, x.shape[1] + 1))
        np.add.at(m, at, np.column_stack([x, np.ones(len(x))]))
        rng, n = np.random.default_rng(sh.SEED), len(m)
        drawn = np.concatenate([np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(PART)]).astype(float) @ m for _ in range(sh.RESAMPLES // PART)])
        drawn = drawn[:, :-1] / drawn[:, -1:]
        for j, key in enumerate(keys):
            a, b = x[:, 2 * j], x[:, 2 * j + 1]
            out[key] = b.sum() / a.sum() - 1, *np.percentile((drawn[:, 2 * j + 1] - drawn[:, 2 * j]) / a.mean(), [2.5, 97.5]).tolist()
    return out


PART = 200  # draws at a time


def own_pair(name):
    return f"{name}|{name}"


ALONE_RIGHT, FIVE_RIGHT = slice(5, 6), slice(4, 5)
ZERO = (0., 0., 0.)


def compared(a):
    work, name, halves, systems, more = a
    if name in SAME:
        return name, None, {}
    d = found(work, name, halves)
    jobs = {(s, what): (own_pair(s), columns, None) for s in systems for what, columns in (("auto", AUTO), ("alone", ALONE_RIGHT), ("five", FIVE_RIGHT))}
    if more:
        jobs |= {(s, what): (own_pair(s), AUTO, k) for s in systems for what, k in by_lines(d).items() if k.any()}
    return name, d, changes(d, jobs)


def by_lines(d):
    return {"up to 500 lines": d.lines <= 500, "over 500 lines": d.lines > 500, "over 1,000 lines": d.lines > 1000}


def span(x):
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(*x)


def chosen_of(gains, others):
    """The one to judge: of the systems, in the order of SYSTEMS, for which none of others' intervals lies wholly below 0, the first whose gain at uci is within ALIKE of the best one's."""
    may = {s: g for s, g in gains.items() if all(x[2] >= 0 for x in others.get(s, []))}
    return next(s for s in SYSTEMS if s in may and may[s] >= max(may.values()) - ALIKE)


def choose(work, out):
    names, systems = ("uci", X5[0]), SYSTEMS
    with ProcessPoolExecutor(2) as ex:
        got = {n: (d, c) for n, d, c in ex.map(compared, [(work, n, (0,), (*systems, A_YEAR) if n in X5 else systems, True) for n in names])}
    uci, x5 = (got[n][1] for n in names)
    gains = {s: uci[s, "auto"][0] for s in systems}
    pick = chosen_of(gains, {s: [x5[s, "auto"], uci[s, "alone"], x5[s, "alone"]] for s in systems})
    sh.write(out, ["# How many lines of a history a request reads: the choice", "", f"`long_histories.py choose` at {sh.head()}, on the half that chooses (docs/DECISIONS.md, D229): `uci`'s even periods, customers with an even SHA-256, and X5's remainder 2. {ASKED}", "",
                   f"By the registered way this one is judged: **{pick}**.", "", *table({n: got[n] for n in names}, systems)])
    (work / "chosen.json").write_text(json.dumps(pick))


ASKED = (f"A request for each customer who buys in the 28 days from a period's start and had bought before. Right items among ten, a mean over {len(SEEDS)} seeds of ALS, and the change over today's 500 lines with its 95% interval over {sh.RESAMPLES:,} draws of the customers.")


def table(got, systems):
    text, names = [], list(got)

    def rows(title, what, columns, cell):
        text.extend([f"## {title}", "", "| lines read | " + " | ".join(f"`{n}`, {cell_n(n):,} requests" for n in names) + " |", "|---|" + "---|" * len(names)])
        for s in systems:
            text.append(f"| {s} | " + " | ".join(cell(n, s) for n in names) + " |")
        text.append("")

    def cell_n(n):
        return len(got[n][0].user)
    for title, what, columns in (("With `own` \"auto\"", "auto", AUTO), ("Without `own`", "alone", ALONE_RIGHT), ("With `own` 5, in no rule", "five", FIVE_RIGHT)):
        def cell(n, s):
            d, c = got[n]
            x = d.right[own_pair(s)]
            parts = f" ({x[:, 0].mean():.4f} bought before + {x[:, 1].mean():.4f} new, {x[:, 2].mean():.2f} own shown)" if what == "auto" else ""
            return f"{x[:, columns].sum(1).mean():.4f}{parts}" + (f", {span(c[s, what])}" if s != TODAY else "")
        rows(title, what, columns, cell)
    for n in names:
        d, c = got[n]
        groups = {w: k for w, k in by_lines(d).items() if k.any()}
        text.extend([f"## `{n}` by the lines of the year before, `own` \"auto\", in no rule", "", "| lines read | " + " | ".join(f"{w}, {k.sum():,} requests of {len(set(d.user[k])):,} customers" for w, k in groups.items()) + " |", "|---|" + "---|" * len(groups)])
        for s in (*systems, *([A_YEAR] if n in X5 else [])):
            text.append(f"| {s} | " + " | ".join(f"{d.right[own_pair(s)][k][:, AUTO].sum(1).mean():.4f}" + (f", {span(c[s, w])}" if s != TODAY else "") for w, k in groups.items()) + " |")
        text.append("")
    return text


def rule(judged):
    """The registered rule, as lines that hold or do not. judged is {(set, "auto" or "alone"): (change, low, high)}."""
    return [("`uci` with `own` \"auto\": the interval of the gain lies above 0", judged["uci", "auto"][1] > 0), (f"`uci` with `own` \"auto\": the gain is {GAIN:.0%} or more", judged["uci", "auto"][0] >= GAIN),
            *((f"`{n}` with `own` \"auto\": the interval does not lie wholly below 0", judged[n, "auto"][2] >= 0) for n in JUDGED if n != "uci"),
            *((f"`{n}` without `own`: the interval does not lie wholly below 0", judged[n, "alone"][2] >= 0) for n in JUDGED)]


JUDGED = ("uci", *SAME, *X5[1:])


def judge(work, out):
    system = json.loads((work / "chosen.json").read_text())
    if system == TODAY:
        sys.exit("today's limit was chosen: there is nothing to judge")
    if json.loads((work / "same.json").read_text()) != sorted(SAME):
        sys.exit("gateway has not shown that the bundles of the shops without long histories stay the same")
    with ProcessPoolExecutor(3) as ex:
        got = {n: (d, c) for n, d, c in ex.map(compared, [(work, n, (1,), (TODAY, system), True) for n in JUDGED])}
    held = rule({(n, what): got[n][1].get((system, what), ZERO) for n in JUDGED for what in ("auto", "alone")})
    sh.write(out, ["# How many lines of a history a request reads: the judgement", "", f"`long_histories.py judge` at {sh.head()}, on the half that judges (docs/DECISIONS.md, D229): `uci`'s odd periods, customers with an odd SHA-256, and X5's remainders 3 and 4. {ASKED} "
                   f"{' and '.join(f'`{n}`' for n in SAME)} have no customer with more than 500 lines in a year, and the same bundles and answers under every limit.", "", f"Judged: **{system}**.", "", *(f"- {what}: **{'holds' if ok else 'does not hold'}**" for what, ok in held), "",
                   f"By the rule a longer history is **{'worth it' if all(ok for _, ok in held) else 'not worth it'}**.", "", *table({n: x for n, x in got.items() if n not in SAME}, (TODAY, system))])


# What else the limit changes


def touched_of(a):
    work, name = a
    d = found(work, name, (0,))
    longer, own_ = [n for n in LIMITS if n != TODAY], ("auto", AUTO, None)
    jobs = {(pair, what): (pair, columns, among) for n in longer for pair in (f"{TODAY}|{n}", f"{n}|{TODAY}") for what, columns, among in (own_, ("alone", ALONE_RIGHT, None), ("over", AUTO, d.lines > 500))}
    if name in X5:
        cut_ = d.lines > np.array([limits_at(work, name, at)[A_YEAR] for at in range(2)])[d.at]
        jobs |= {(own_pair(A_YEAR), what): (own_pair(A_YEAR), columns, among) for what, columns, among in (own_, ("alone", ALONE_RIGHT, None), ("over", AUTO, cut_))}
    about = [json.loads(str(np.load(f)["about"])) for at, paths in files(work, name).items() if name in X5 or at % 2 == 0 for f in paths]
    return name, d, changes(d, jobs), about, None if name not in X5 else (int(cut_.sum()), [limits_at(work, name, at)[A_YEAR] for at in range(2)])


def limits_at(work, name, at):
    return json.loads(str(np.load(files(work, name)[at][0])["limits"]))


def touched(work, out):
    """What a limit changes beside the lists that choose compares, on the half that chooses."""
    with ProcessPoolExecutor(2) as ex:
        got = {n: x for n, *x in ex.map(touched_of, [(work, n) for n in ("uci", X5[0])])}
    text = ["# What the length of a history changes", "", f"`long_histories.py touched` at {sh.head()}, on the half that chooses (D229) and in no rule. {ASKED}", "", "## Why a longer history finds little", "",
            "The requests with more than 500 lines. Items bought again: among the lines read, and dropped from them. A perfect order would put the ones that are read into the ten places; shown is what `own` \"auto\" does.", "",
            "| | requests | lines read | bought again, read | bought again, dropped | the most that ten places hold | shown, bought before |", "|---|---:|---|---:|---:|---:|---:|"]
    for n, (d, *_) in got.items():
        k = d.lines > 500
        for s in LIMITS:
            read_ = (d.gone["again"] - d.gone[s])[k]
            text.append(f"| `{n}` | {k.sum()} | {s} | {read_.mean():.2f} | {d.gone[s][k].mean():.2f} | {np.minimum(read_, K).mean():.2f} | {d.right[own_pair(s)][k, 0].mean():.2f} |")
    text += ["", "## Items that a list without `own` leaves out", "", "An item that was bought in the 365 days before, but not in the lines read, is a candidate again. Of the ten items for each request with more than 500 lines:", "", "| | lines read | bought in the year and shown again | of these right | all right ones |", "|---|---|---:|---:|---:|"]
    for n, (d, *_) in got.items():
        k = d.lines > 500
        text += [f"| `{n}` | {s} | {d.right[own_pair(s)][k, 6].mean():.4f} | {d.right[own_pair(s)][k, 7].mean():.4f} | {d.right[own_pair(s)][k, 5].mean():.4f} |" for s in LIMITS]
    text += ["", "## A bundle made for one limit in a gateway with another", "", "The change over today's bundle in today's gateway. The third column is `own` \"auto\" for the requests with more than 500 lines alone.", "",
             "| | the bundle's limit | the gateway's | `own` \"auto\" | over 500 lines | without `own` |", "|---|---|---|---|---|---|"]
    for n, (_, c, *_) in got.items():
        text += [f"| `{n}` | {pair.replace('|', ' | ')} | " + " | ".join(span(c[pair, what]) for what in ("auto", "over", "alone")) + " |" for limit in LIMITS if limit != TODAY for pair in (f"{TODAY}|{limit}", f"{limit}|{TODAY}")]
    d, c, _, (many, limits) = got[X5[0]]
    text += ["", "## 500 lines a year at a supermarket, an estimate", "", f"X5's file holds no whole year, so 500 lines cut next to nobody there. At the rate of its days 500 a year are {limits[0]} lines before the first period and {limits[1]} before the second. Read with these, `{X5[0]}` against today's 500, which stand for the whole year:", "",
             f"- all {len(d.user):,} requests, `own` \"auto\": {span(c[own_pair(A_YEAR), 'auto'])}", f"- the {many:,} requests with more lines than that: {span(c[own_pair(A_YEAR), 'over'])}", f"- without `own`: {span(c[own_pair(A_YEAR), 'alone'])}",
             "", "## What teaches", "", "Means over the bundles of the half's periods and the seeds. A lesson is a customer of the newest orders with a history; the ranker learns from those who bought a candidate; `own.npy` from the own items of all lessons.", "",
             "| | lines read | lessons | with more than 500 lines | that teach the ranker | own items | of these bought | weight of the times bought | of the length of the history |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for n, (_, _, about, _) in got.items():
        for s in SYSTEMS:
            some = [b[s] for b in about]
            mean = [np.mean([b[k] for b in some]) for k in ("requests", "longer", "teach", "own_rows", "own_bought")]
            weights = np.mean([b["own"] for b in some if b["own"]], 0)
            text.append(f"| `{n}` | {s} | " + " | ".join(f"{x:,.1f}" for x in mean) + f" | {weights[len(FEATURES)]:.3f} | {weights[FEATURES.index('log_history_len')]:.3f} |")
    sh.write(out, text)


# Through the gateway


UNLIMITED = 1 << 30
CONSTANTS = (("internal/recommend/recommend.go", "MaxRecent     = 500 ", "MaxRecent     = {} "), ("tools/bundle/build.py", "\nHISTORY = 500 ", "\nHISTORY = {} "))


def tree(work, name):
    """A worktree of this commit whose builder and gateway read as many lines as the limit name, with bin/gateway built in it."""
    at = work / "trees" / f"{sh.head().split()[0]}-{name.replace(',', '')}"
    if not (at / "bin/gateway").exists():
        subprocess.run(["git", "worktree", "add", "--force", "--detach", at, "HEAD"], cwd=sh.ROOT, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for file, was, now in CONSTANTS:
            text = (at / file).read_text()
            if text.count(was) != 1:
                sys.exit(f"{file} does not hold {was!r} once")
            (at / file).write_text(text.replace(was, now.format(UNLIMITED if LIMITS[name] == math.inf else LIMITS[name])))
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=at, check=True)
    return at


HOW = ({"own": "auto"}, {"own": 5}, {})


def through(a):
    """Asks for one period the gateway that reads as many lines as asked, with the bundle of the builder of the limit bundle, both of the first seed, and holds the answers against read's lists: for each of HOW how many requests, how many answers hold the replay's items in its places, and the largest difference of a score; and what the bundle's golden cases hold."""
    name, at, bundle, asked, work = a
    out = work / "gateway" / name / str(at) / f"{bundle}-{asked}.json".replace(",", "")
    if out.exists():
        return json.loads(out.read_text())
    began, c, kept = time.time(), case(name, work), json.loads((work / "lists" / name / f"{SEEDS[0]}-{at}.json").read_text())
    T, to = c.starts[at], work / "gateway" / name / str(at)
    files_, got = [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")], []
    with tempfile.TemporaryDirectory(dir=to) as d:
        d = pathlib.Path(d)
        version = sh.bundle(tree(work, bundle), to / "split", d / "bundle", "Shop", SEEDS[0], baseline=True, **sh.SHOP)
        cases = [len(json.loads(line)["history"]) for line in (d / "bundle" / version / "golden.jsonl").read_text().splitlines()]
        size = (d / "bundle" / version / "golden.jsonl").stat().st_size
        with own.gateway(d, version, files_, (sh.free_port(), sh.free_port()), (), tree(work, asked) / "bin/gateway") as conn:
            for k, more in enumerate(HOW):
                same, apart = 0, 0.
                for u, lists in zip(kept["users"], kept["lists"][f"{bundle}|{asked}"]):
                    answer = own.ask(conn, version, "/v1/recommend", user_id=u, k=K, ts=T, **more)
                    mine, new = ([kept["items"][i] for i in x] for x in lists[k])
                    ok = [(i["id"], i.get("own", False)) for i in answer][: len(mine) + len(new)] == [*((i, True) for i in mine), *((i, False) for i in new)]
                    same += ok
                    if ok and not k:
                        apart = max(apart, max((abs(i["score"] - s) for i, s in zip(answer, [*lists[3][0], *lists[3][1]]) if len(mine)), default=0.))
                got.append((len(kept["users"]), same, apart))
    done = {"how": got, "golden": cases, "bytes": size, "version": version}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(done))
    print(name, at, bundle, asked, got, f"{time.time() - began:.0f} s", flush=True)
    return done


def version_of(a):
    """The version of the bundle of a case's last period by the builder of a limit."""
    name, limit, work = a
    at = len(case(name, work).starts) - 1
    to = work / "gateway" / name / str(at)
    with tempfile.TemporaryDirectory(dir=to) as d:
        return sh.bundle(tree(work, limit), to / "split", pathlib.Path(d) / "bundle", "Shop", SEEDS[0], **sh.SHOP)


def baseline(work):
    """Today's list of `uci` in the replay beside that of bench-results/again/gateway-trees.md."""
    some = [[np.load(f) for f in paths] for paths in files(work, "uci").values()]
    orders, right = np.concatenate([x[0]["orders"] for x in some]), np.concatenate([np.mean([d[f"right {own_pair(TODAY)}"][:, AUTO].sum(1) for d in x], 0) for x in some])
    return [f"| {what} | {k.sum():,} | {their:.4f} | {right[k].mean():.4f} |" for what, k, their in (("several orders", orders > 1, 3.2689), ("one order", orders == 1, 2.0480))]


def gateway(work, out, jobs):
    """Holds the replay's lists against the answers of the builder and the gateway with other limits."""
    todo = [(name, at, n, n, work) for (name, at), some in GATEWAY.items() for n in some]
    first = next(iter(GATEWAY))
    todo += [(*first, TODAY, NONE, work), (*first, NONE, TODAY, work)]
    for name, at in dict.fromkeys([j[:2] for j in todo] + [(n, len(case(n, work).starts) - 1) for n in SAME]):
        c = case(name, work)
        ba.split_of(work / "gateway" / name / str(at), c.rows, c.starts[at])
    for n in dict.fromkeys(n for j in todo for n in j[2:4]):
        tree(work, n)
    with ProcessPoolExecutor(jobs) as ex:
        done = list(ex.map(through, todo))
        versions = dict(zip(some := [(n, limit, work) for n in SAME for limit in (TODAY, NONE)], ex.map(version_of, some)))
    same = [n for n in SAME if versions[n, TODAY, work] == versions[n, NONE, work]]
    (work / "same.json").write_text(json.dumps(sorted(same)))
    text = ["# The replay against the gateway, with longer histories", "", f"`long_histories.py gateway` at {sh.head()}: the answers of the builder and the gateway themselves, each in a worktree of this commit in which only `MaxRecent` and `HISTORY` are another number, against the lists of `read`. Seed {SEEDS[0]} of ALS. An answer is the same if it holds the same items in the same places, each marked `own` or not. "
            "The last column is the largest difference of a score with `own` \"auto\".", "", "| case | period | the bundle's limit | the gateway's | requests | `own` \"auto\", the same | `own` 5, the same | without `own`, the same | a score differs by |", "|---|---:|---|---|---:|---:|---:|---:|---:|"]
    for (name, at, bundle, asked, _), x in zip(todo, done):
        text.append(f"| `{name}` | {at} | {bundle} | {asked} | {x['how'][0][0]:,} | " + " | ".join(f"{same_:,}" for _, same_, _ in x["how"]) + f" | {x['how'][0][2]:.0e} |")
    text += ["", "Today's limit over all periods and three seeds, right items with `own` \"auto\" by the gateway, from bench-results/again/gateway-trees.md, and by the replay:", "", "| `uci`'s customers with | requests | the gateway | the replay |", "|---|---:|---:|---:|", *baseline(work), "", "Every gateway took every bundle, also one that was made for another limit, and no answer named a degradation.", "", "## The golden cases", "", "Half of a bundle's 20 cases are the customers with the longest histories.", "", "| case | period | the bundle's limit | cases with more than 500 lines | the longest | bytes of `golden.jsonl` |", "|---|---:|---|---:|---:|---:|"]
    for (name, at, bundle, asked, _), x in zip(todo, done):
        if bundle == asked:
            text.append(f"| `{name}` | {at} | {bundle} | {sum(n > 500 for n in x['golden'])} | {max(x['golden']):,} | {x['bytes']:,} |")
    text += ["", "## Shops without long histories", "", "The version of a bundle names every byte of it. Each shop's last period, by the builder as it is, with a limit of 500 and with none:", "", *(f"- `{n}`: {versions[n, TODAY, work]} and {versions[n, NONE, work]}, {'the same' if n in same else 'NOT the same'}" for n in SAME)]
    sh.write(out, text)


# What a request takes


SIZES = {"40 to 60": (40, 60), "501 to 1,000": (501, 1000), "1,001 to 2,000": (1001, 2000), "2,001 to 5,000": (2001, 5000), "over 5,000": (5001, math.inf)}  # lines in the year before, of the customers who are asked for
ROUNDS, EACH, RATE = 3, 500, 200  # rounds; requests of each size in one; requests a second of loadgen's
BUDGETS = [x for b, ms in (("history", 5), ("encoder", 30), ("retrieval", 15), ("shard", 15), ("ranker", 15)) for x in (f"-budget-{b}", f"{ms}ms")]  # SPEC §5's


def one_by_one(port, asked, more, T):
    """How long the gateway takes for each of asked, in ms, and how many answers name each degradation."""
    conn, took, less = http.client.HTTPConnection("127.0.0.1", port), [], Counter()
    for u in asked:
        body = json.dumps({"user_id": u, "k": K, "ts": T, **more})
        began = time.perf_counter()
        conn.request("POST", "/v1/recommend", body)
        r = conn.getresponse()
        answer = r.read()
        took.append((time.perf_counter() - began) * 1000)
        if r.status != 200:
            sys.exit(f"{u}: {r.status} {answer}")
        less.update(json.loads(answer)["degraded"])
    return took, less


def timed(work, out, valkey):
    name, at = next(iter(GATEWAY))
    c = case(name, work)
    T, to, rng = c.starts[at], work / "time", np.random.default_rng(1)
    split_, year, buys = ba.split_of(to, c.rows, T), Counter(u for u, _, t in c.rows if T - YEAR <= t < T), [r for r in c.rows if T <= r[2] < T + ba.SPAN]
    sizes = {s: sorted({u for u, *_ in buys if lo <= year[u] <= hi}) for s, (lo, hi) in SIZES.items()}
    with gzip.open(to / "asked.csv.gz", "wt", newline="") as f:
        csv.writer(f).writerows([build.COLUMNS, *((u, i, 1, t) for u, i, t in buys)])
    with ProcessPoolExecutor(3) as ex:
        trees = {n: tree(work, n) for n in LIMITS}
        versions = dict(zip(trees, ex.map(functools.partial(built, to), trees.items())))
    subprocess.run(["go", "build", "-o", to / "loadgen", "./cmd/loadgen"], cwd=sh.ROOT, check=True)
    subprocess.run(["go", "build", "-o", to / "read", "./experiments/long-histories/read.go"], cwd=sh.ROOT, check=True)
    os.sched_setaffinity(0, range(1, os.cpu_count()))  # the gateways', which inherit it
    reads = subprocess.run([to / "read", "-valkey", valkey], check=True, stdout=subprocess.PIPE, text=True).stdout.strip()
    stores, got, less, load = {"Valkey": ("-valkey-addr", valkey), "the gateway's own": ()}, defaultdict(list), defaultdict(Counter), defaultdict(list)
    for turn in range(ROUNDS):
        for store, flags in stores.items():
            for n in np.roll(list(LIMITS), turn).tolist():
                port = sh.free_port()
                with own.gateway(to / versions[n][0], versions[n][1], [split_ / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (port, sh.free_port()), (*BUDGETS, "-cache-size", "0", *flags), trees[n] / "bin/gateway"):
                    one_by_one(port, rng.choice(sizes["40 to 60"], 200).tolist(), {"own": "auto"}, T)  # to warm it up
                    for s in rng.permutation(list(sizes)).tolist():
                        for what, more in (("auto", {"own": "auto"}), ("alone", {})):
                            took, reasons = one_by_one(port, rng.choice(sizes[s], EACH).tolist(), more, T)
                            got[store, n, s, what].append(np.percentile(took, [50, 99]))
                            less[store, n] += reasons
                    report = to / "report.json"
                    subprocess.run(["taskset", "-c", "0", to / "loadgen", "-addr", f"127.0.0.1:{port}", "-split", to / "asked.csv.gz", "-rate", str(RATE), "-warmup", "3s", "-duration", "15s", "-k", str(K), "-own", "auto", "-out", report], check=True, stdout=subprocess.PIPE)
                    r = json.loads(report.read_text())
                    load[store, n].append((r["latency_us"]["reply"]["p50"] / 1000, r["latency_us"]["reply"]["p99"] / 1000, r))
                print(turn, store, n, flush=True)

    def cell(some):
        return "{:.2f} ({:.2f} to {:.2f})".format(np.median(some), min(some), max(some))
    text = ["# What a longer history takes", "", f"`long_histories.py time` at {sh.head()}, on {os.cpu_count()} vCPUs with nothing else running, with the Valkey of `deploy/compose.yaml` and with the gateway's own store. In milliseconds.", "", "## The read alone", "", f"`experiments/long-histories/read.go`: the gateway's code for a history. {reads}", "",
            "## A request", "", f"Requests of `uci`'s last period, `k` 10, one after another, to a gateway with this limit on the bundle of this limit, SPEC §5's budgets and no result cache, asked over HTTP from the same machine. Each is of a customer drawn from those of its size in the year before, {', '.join(f'{len(u)} with {s} lines' for s, u in sizes.items())}. "
            f"The median of {ROUNDS} rounds of {EACH} requests, and the lowest to the highest. The gateways take turns.", ""]
    for store in stores:
        for what, title in (("auto", '`own` "auto"'), ("alone", "without `own`")):
            for k, p in enumerate(("p50", "p99")):
                text += [f"### {store}, {title}, {p}", "", "| lines read | " + " | ".join(sizes) + " |", "|---|" + "---:|" * len(sizes), *(f"| {n} | " + " | ".join(cell([x[k] for x in got[store, n, s, what]]) for s in sizes) + " |" for n in LIMITS), ""]
    text += ["### Answers with a degradation", "", f"Of {ROUNDS * EACH * len(sizes) * 2:,} for each line.", "", "| store | lines read | |", "|---|---|---|", *(f"| {store} | {n} | {', '.join(f'{x} {why}' for why, x in less[store, n].items()) or 'none'} |" for store in stores for n in LIMITS), "",
             f"## All customers of the period, {RATE} requests a second", "", f"`bin/loadgen`, a request for each line that the customers buy in the period, at its time, `own` \"auto\", 15 s after 3 s, on CPU 0 and the gateway on the others. A customer who buys much is asked for often: {np.mean([year[u] > 500 for u, *_ in buys]):.0%} of the requests are of customers with more than 500 lines.", "",
             "| store | lines read | p50 | p99 | outcomes |", "|---|---|---:|---:|---|"]
    for store in stores:
        for n in LIMITS:
            some = load[store, n]
            text.append(f"| {store} | {n} | {cell([x[0] for x in some])} | {cell([x[1] for x in some])} | " + ", ".join(f"{sum(r['outcomes'].get(o, 0) for *_, r in some):,} {o}" for o in sorted({o for *_, r in some for o in r["outcomes"]})) + " |")
    sh.write(out, text)


def built(to, a):
    """The bundle of a limit's builder on the files in to, and where it is."""
    name, at = a
    where = to / name.replace(",", "")
    if not (where / "bundle").exists():
        where.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=to) as d:
            sh.bundle(at, to / "split", pathlib.Path(d) / "bundle", "Shop", SEEDS[0], baseline=True, **sh.SHOP)
            (pathlib.Path(d) / "bundle").rename(where / "bundle")
    version, = os.listdir(where / "bundle")
    return where, version


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Longer histories than 500 lines (D229 to D232).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("lines")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--x5", type=pathlib.Path, metavar="ZIP")
    s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    s = sub.add_parser("read")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--case", nargs="+", choices=CASES, default=("uci", *X5))
    s.add_argument("--at", nargs="+", type=int)
    s.add_argument("--seed", nargs="+", type=int, default=SEEDS)
    s.add_argument("--jobs", type=int, default=3)
    for step in ("lengths", "choose", "judge", "touched", "gateway", "time"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        if step == "gateway":
            s.add_argument("--jobs", type=int, default=3)
        if step == "time":
            s.add_argument("--valkey", default="localhost:6379", metavar="ADDR")
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "lines":
        lines(a.work, a.x5, a.case)
    if a.step == "lengths":
        lengths(a.work, a.out)
    if a.step == "read":
        for n in a.case:
            again.held_to(a.work / "read" / n, made_of(n, a.work))
        todo = [(n, at, seed, a.work) for seed in a.seed for n in a.case for at in range(len(case(n, a.work).starts)) if a.at is None or at in a.at]
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(read, todo))
    if a.step in ("choose", "judge", "touched"):
        globals()[a.step](a.work, a.out)
    if a.step == "gateway":
        gateway(a.work, a.out, a.jobs)
    if a.step == "time":
        timed(a.work, a.out, a.valkey)
