"""How much of what a ranker finds is the luck of the draw that taught it, and
what takes that away (docs/DECISIONS.md, D219 to D223).

usage: draws.py read WORK --data DATA --shops DIR --half 0|1 [--case NAME...]
       draws.py teach WORK --half 0|1 --ranker NAME... [--draws N] [--drawn WHAT] [--case NAME...]
       draws.py luck|intervals WORK OUT
       draws.py choose WORK OUT [--ranker NAME...] [--once]
       draws.py count WORK OUT --ranker NAME [--once]
       draws.py small WORK --data DATA --shops DIR [--of N]
       draws.py teach-small WORK --ranker NAME...
       draws.py smalls|requests|costs WORK OUT --ranker NAME...
       draws.py cost WORK --shop 31k|3m --ranker NAME... [--rounds N]

DATA, DIR, WORK, the bundles and the halves are those of als_shops.py. read
keeps, of each bundle on the vectors of the ALS setting that build.py keeps,
every request that could teach its ranker and every request of its 28 days,
with their candidates. teach makes rankers from the former, each as today's or
with what the PARTS in its name change, several that differ only in what DRAWN
says, and counts the right ones of the ten items that each shows for the
latter. Draw 1 of today's is build.py's ranker.

luck says how far the draws of today's ranker lie apart, and intervals what
that adds to the intervals of other tables. choose compares the ways of
FAMILIES, and those of --ranker, on the half that chooses, and count one of
them on the other, by D219's rule. small, teach-small and smalls do the same
for small shops, and requests for the four categories as one shop, which more
requests teach than a build takes. cost times the build of the shop whose
three files are in WORK/cost/SHOP/split. The same command goes on after a
stop. OUT must not exist.
"""

import argparse
import contextlib
import hashlib
import itertools
import json
import os
import pathlib
import re
import resource
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import bundle_age as ba
import fresh
import rankers
import short_histories as sh
import together

import lightgbm
import numpy as np
import scipy.stats

FEATURES = als_shops.FEATURES
RISING = [int(name in build.RISING) for name in build.RANKER_FEATURES + build.RECENCY_FEATURES]


# What a bundle's ranker learns from, and what it is asked


class Made(NamedTuple):
    """What a build at a time T reads, and what its bundle is asked afterwards."""

    T: int
    train: list  # the orders of the vectors that teach the ranker
    valid: list  # the newest tenth, which its labels are of
    export: list  # both
    ix: dict
    sources: object  # of a request at a time
    history: object  # of a customer at a time
    requests: list


def made(rows, T, requests, history=None):
    export = [r for r in rows if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state, (train, valid) = fresh.State(rows, ix, together.YEAR), rankers.slices(export)[rankers.CUTS.index(als_shops.NEWEST)]
    return Made(T, train, valid, export, ix, lambda ts: build.streamed(state, ts, sh.W, True), history or together.timed(rows, ix), requests)


def span(c, at):
    """The time of a bundle of a case, that of the next, and the orders that it reads or its requests do."""
    T, end = c.starts[at], [*c.starts[1:], c.starts[-1] + ba.SPAN][at]
    return T, end, [r for r in c.rows if T - ba.EXPORT <= r[2] < end]


def bundle_of(name, at, data, shops_dir, work):
    c = case_of(name, data, shops_dir, work)
    T, end, rows = span(c, at)
    return made(rows, T, ba.requests(c, T, end))


def shop_of(name, m, k, half, data, shops_dir, work):
    """A shop of m customers of a case, asked for up to rankers.JUDGES requests of others: in half 1 those of als_shops.small. None if m are too many."""
    c, ats = als_shops.CASE(name, data, shops_dir, work), als_shops.bundles(name, half, als_shops.STARTS[name])
    T, end, rows = span(c, ats[k % len(ats)])
    users, rng = sorted({u for u, _, t in rows if t < T}), np.random.default_rng((m, k))
    if m > len(users) / 2:
        return None
    mine = set(rng.choice(users, m, replace=False).tolist())
    theirs, had, requests = [r for r in rows if r[0] in mine], {u for u, *_ in rows}, ba.requests(c, T, end)
    history = together.timed(rows, {i: n for n, i in enumerate(sorted({i for u, i, t in theirs if t < T}), 1)})
    others = (q for q in (requests[j] for j in rng.permutation(len(requests))) if q[0] not in mine and q[0] in had and len(history(q[0], q[1])[0]))
    return made(theirs, T, sorted(itertools.islice(others, rankers.JUDGES), key=lambda q: q[1]), history)


def models_of(b):
    """The vectors and the user vector of each of TRIED's settings that teach a build's ranker, with the histories and the customers whom it draws the requests from."""
    seqs = build.sequences(b.train, b.ix)
    models = [build.als_model(b.train, b.ix, als, "onnx") for als, _ in build.TRIED]
    return [(m[0], m[2]) for m in models], seqs, build.retained(b.train, b.ix, together.YEAR), sorted({u for u, *_ in b.valid} & seqs.keys())


def lessons_of(b, generals):
    """As build.main asks them with TRIED, the settings' general weights being generals: which setting it keeps, how many customers it draws the requests from, which of these teach, and their requests, every one of them."""
    models, seqs, had, could = models_of(b)
    asked = build.queries_by_model(models, b.sources, seqs, b.valid, b.ix, had, build.MOST)
    lessons = [list(some.values()) for _, some in asked]
    kept, *_ = build.most_right(lessons, [build.unseen_scores(some, FEATURES, len(queries) >= build.LEAST, general) for some, (queries, _), general in zip(lessons, asked, generals)])
    teach = asked[kept][0]
    if len(teach) == build.MOST:
        teach = build.ranker_queries(models[kept][0], b.sources, seqs, b.valid, b.ix, models[kept][1], had)
    return kept, len(could), np.searchsorted(could, list(teach)), list(teach.values())


def answered(b, als):
    """Each request, (customer, time, items that are right), whose customer has a history: the customer, and of every candidate its features, its ID and whether it is right."""
    vecs, encoder, *_ = build.als_model(b.export, b.ix, als, "onnx")
    vecs, encoder, then, out = vecs.astype(np.float64), build.session(encoder), None, []
    for u, ts, right in b.requests:
        h = b.history(u, ts)[0]
        if not len(h):  # a stranger, who gets the best sellers
            continue
        if ts != then:
            src, then = b.sources(ts), ts
        uv = build.encode(encoder, h.tolist())
        ids, _, x = build.ranker_input(vecs, src, h, uv if uv.any() else None)
        out.append((u, x, ids.astype(np.int32), np.isin(ids, [b.ix[i] for i in right if i in b.ix])))
    return out


def keep(out, b, lessons, general, asked, **more):
    kept, could, who, teach = lessons
    none = np.zeros((0, FEATURES), np.float32), np.zeros(0, np.int32), np.zeros(0, bool)
    together.save(out, kept=kept, general=general, could=could, who=who, **{k: np.concatenate([none[j], *(q[i] for q in teach)]) for k, i, j in (("tx", 0, 0), ("ty", 1, 2))}, tn=np.array([len(q[1]) for q in teach], int),
                  user=np.array([q[0] for q in asked]), **{k: np.concatenate([none[j], *(q[j + 1] for q in asked)]) for j, k in enumerate(("x", "ids", "y"))}, n=np.array([len(q[2]) for q in asked], int),
                  times=np.array([b.train[-1][2], min(t for *_, t in b.valid), max(t for *_, t in b.valid), b.T]), **more)


def case_of(name, data, shops_dir, work):
    """A case of together.py, or the four categories as the orders of one shop, whose newest tenth more requests teach from than from any of theirs."""
    if name != UNION:
        return als_shops.CASE(name, data, shops_dir, work)
    some = [als_shops.CASE(n, data, shops_dir, work) for n in together.AMAZON]
    return some[0]._replace(rows=sorted({r for c in some for r in c.rows}, key=lambda r: (r[2], r[0], r[1])))


UNION, UNION_AT = "the four categories", (0, 4, 8)


def read(a):
    """What teaches the ranker of a bundle, and the requests of its 28 days."""
    name, at, data, shops_dir, work, seed = a
    out = work / "read" / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    build.SEED, began, b = seed, time.time(), bundle_of(name, at, data, shops_dir, work)
    generals = [general for _, general in build.TRIED]
    lessons = lessons_of(b, generals)
    asked = answered(b, build.TRIED[lessons[0]][0])
    keep(out, b, lessons, generals[lessons[0]], asked)
    print(name, seed, at, f"setting {lessons[0]}, {len(lessons[2])} of {lessons[1]} teach, {len(asked)} asked, {time.time() - began:.0f} s", flush=True)


def small(a):
    """The same of a shop of m customers of a case, only the requests that a ranker can get right being kept: the shops of als_shops.small, at the bundles that do not choose."""
    name, m, k, data, shops_dir, work = a
    out = work / "small/read" / name / f"{m}-{k}.npz"
    if out.exists():
        return
    build.SEED, began, b = k + 1, time.time(), shop_of(name, m, k, 1, data, shops_dir, work)
    if not b:
        return
    generals = generals_but(name)
    lessons = lessons_of(b, generals)
    asked = answered(b, build.TRIED[lessons[0]][0])
    keep(out, b, lessons, generals[lessons[0]], [q for q in asked if q[3].any()])
    print(name, m, k, f"{len(lessons[2])} teach, {len(asked)} asked, {time.time() - began:.0f} s", flush=True)


def generals_but(name):
    """The general weights of each setting that a build tries, by the six other data sets: the mean of theirs in bench-results/als/general.md."""
    parts, out = (sh.ROOT / "bench-results/als/general.md").read_text().split("## Setting ")[1:], []
    for (als, _), part in zip(build.TRIED, parts, strict=True):
        if "{factors}, {regularization:g}, {alpha:g}".format(**als) != part.split(": ")[1].split(", by data set")[0]:
            sys.exit(f"general.md has other settings than {als}")
        by = {row[1].strip(): [float(x) for x in row[2:-1]] for row in (line.split("|") for line in part.splitlines()) if len(row) == FEATURES + 3 and row[1].strip() in together.CASES}
        out.append(np.mean([w for n, w in by.items() if n != name], 0).tolist())
    return out


# Rankers


class Way(NamedTuple):
    """What teaches a bundle's ranker, and how; as build.py has it, but for what is given."""

    others: float = build.OTHERS  # candidates beside the bought ones of a request
    most: float = build.MOST  # requests, of those that the shop has
    members: int = 1  # rankers whose scores are averaged, each of so many trees and taught by draws of its own
    trees: int = build.ROUNDS
    rate: float = build.TREES["learning_rate"]
    more: dict = {}  # LightGBM's own drawing
    linear: float = float("inf")  # others of the linear ranker, which has all
    has: float = float("inf")  # requests of the bundle's that are the shop's, the same for all members


class Seeds(NamedTuple):
    requests: int
    others: int
    lightgbm: int


EVERY = float("inf")
# What a way changes of today's, by its name; the names joined with " + " are a way of their own.
PARTS = {
    "today": {},
    **{f"{n:,} requests": {"has": n, "most": EVERY} for n in (500, 1000, 2500, 10_000)}, "every request": {"most": EVERY},
    "200 others": {"others": 200}, "400 others": {"others": 400}, "all others": {"others": EVERY},
    "rows by request 0.5": {"more": {"bagging_by_query": True, "bagging_fraction": .5, "bagging_freq": 1}},  # above a half LightGBM 4.7.0 loses the scores of the rest: its issue 7570
    **{f"features {n}": {"more": {"feature_fraction": n}} for n in (.5, .8)},
    **{f"{m} of {t} trees at {rate}": {"members": m, "trees": t, "rate": rate} for m, t, rates in ((3, 100, (.1, .15, .2)), (5, 60, (.15, .25, .35)), (10, 30, (.3, .5, .7))) for rate in rates},
    "linear, 100 others": {"linear": build.OTHERS},
}
# D219's ways to take the luck away, those with the least code first: another number, two of LightGBM's own settings, a loop and a merge of the trees.
FAMILIES = {"more others": ("200 others", "400 others", "all others"), "LightGBM's own drawing": tuple(n for n in PARTS if n.startswith(("rows", "features"))), "several rankers": tuple(n for n in PARTS if " trees at " in n)}
# What differs from draw to draw.
DRAWN = {"all": lambda k: Seeds(k, k, k), "the requests": lambda k: Seeds(k, 1, 1), "the others": lambda k: Seeds(1, k, 1), "LightGBM's own": lambda k: Seeds(1, 1, k)}


def way_of(system):
    """The way of a name: today's, with what its parts change."""
    fields = {}
    for part in system.split(" + "):
        for k, v in PARTS[part].items():
            fields[k] = fields.get(k, {}) | v if k == "more" else v
    return Way(**fields)


def seed_of(seed, member):
    """The seed of a member: the first has that of build.py."""
    return [seed, member] if member else seed


def taught(d, way, seeds, member=0, trees=False):
    """The rows that teach a member, and how many each of its requests has: the requests and the others of build.queries_by_model and build.train_ranker, for the same seeds. trees says that trees learn from them, however few they are."""
    def first(some, n, seed):
        place = np.empty(could, int)
        place[np.random.default_rng(seed).permutation(could)] = np.arange(could)
        return some[np.argsort(place[d["who"][some]])[: min(n, len(some))]]
    could = int(d["could"])
    some = first(first(np.arange(len(d["who"])), way.has, seeds.requests), way.most, seed_of(seeds.requests, member))
    rows = np.flatnonzero(np.isin(np.repeat(np.arange(len(d["tn"])), d["tn"]), some))
    y, sizes = d["ty"][rows], d["tn"][np.sort(some)]
    others = way.others if trees or len(sizes) >= build.LEAST else way.linear
    if others < EVERY:
        of = np.repeat(np.arange(len(sizes)), sizes)
        order = np.lexsort((np.where(y, -1, np.random.default_rng(seed_of(seeds.others, member)).random(len(y))), of))
        at = np.empty(len(y), int)
        at[order] = rankers.places_of(sizes)
        near = at < others + np.bincount(of, y)[of]
        rows, sizes = rows[near], np.bincount(of[near])
    return rows, sizes


class Averaged:
    """The mean of the scores of several of LightGBM's models as the one model that build.tree_ranker reads: all of their trees, each leaf over the number of models."""

    def __init__(self, models):
        self.models = [m.dump_model() for m in models]

    def dump_model(self):
        def shared(node):
            if "leaf_value" in node:
                return node | {"leaf_value": node["leaf_value"] / len(self.models)}
            return node | {side: shared(node[side]) for side in ("left_child", "right_child")}
        trees = [t for m in self.models for t in m["tree_info"]]
        return {"tree_info": [t | {"tree_index": k, "tree_structure": shared(t["tree_structure"])} for k, t in enumerate(trees)], "max_feature_idx": self.models[0]["max_feature_idx"]}


def fit(d, way, seeds, member=0):
    """One of LightGBM's models, as build.train_ranker makes it."""
    rows, sizes = taught(d, way, seeds, member, True)
    seed = seeds.lightgbm if not member else int(np.random.default_rng([seeds.lightgbm, member]).integers(2**31 - 1))
    data = lightgbm.Dataset(d["tx"][rows].astype(np.float64), d["ty"][rows].astype(int), group=sizes)
    return lightgbm.train({**build.TREES, "learning_rate": way.rate, **way.more, "monotone_constraints": RISING, "seed": seed}, data, way.trees)


def merged(models):
    return build.tree_ranker(models[0] if len(models) == 1 else Averaged(models))


def ranker(d, way, seeds):
    """The graph of the ranker that build.py would put into the bundle if it taught in this way with these draws, and what is known of it: the requests and rows that taught its members, whether anything of it was drawn, its trees, the most leaves of one, and how many times the least scale of a member's scores the largest has."""
    rows, sizes = zip(*(taught(d, way, seeds, k) for k in range(way.members)))
    about = {"requests": sum(map(len, sizes)), "rows": sum(map(len, rows)), "drawn": True, "trees": 0, "leaves": 0, "scales": 1.}
    if len(sizes[0]) < build.LEAST:
        w = build.fit_linear(d["tx"][rows[0]].astype(np.float64), d["ty"][rows[0]], sizes[0], d["general"]) if len(sizes[0]) else d["general"]
        return build.linear_ranker(w, 0), about | {"drawn": len(rows[0]) < len(d["ty"])}
    models = [fit(d, way, seeds, k) for k in range(way.members)]
    leaves = [t["num_leaves"] for m in models for t in m.dump_model()["tree_info"]]
    x, of = d["tx"][: d["tn"][:50].sum()], np.repeat(np.arange(50), d["tn"][:50])
    spread = [np.mean([s[of == q].std() for q in range(50)]) for m in models for s in [m.predict(x, raw_score=True, num_threads=1)]]
    return merged(models), about | {"trees": len(leaves), "leaves": max(leaves), "scales": max(spread) / min(spread)}


class Asked(NamedTuple):
    """The requests of a bundle that a ranker could show a right item: the others have none among their candidates."""

    x: np.ndarray
    ids: np.ndarray
    y: np.ndarray
    n: np.ndarray


def hits_of(d):
    return np.add.reduceat(d["y"].astype(int), np.cumsum(d["n"]) - d["n"]) > 0 if len(d["n"]) else np.zeros(0, bool)


def asked_of(d):
    hit = hits_of(d)
    rows = np.repeat(hit, d["n"])
    return Asked(d["x"][rows], d["ids"][rows], d["y"][rows], d["n"][hit])


def shown(graph, asked):
    """The rows of the ten items that a ranker shows for each request, as the gateway orders them."""
    if not len(asked.n):
        return np.zeros((0, sh.K), int)
    sess, step = build.session(graph.SerializeToString()), 20_000
    score = np.concatenate([sess.run(["score"], {"features": asked.x[k : k + step]})[0] for k in range(0, len(asked.x), step)])
    return ba.best(score, asked.ids, asked.n)


def right_of(work, name, system, stem, draw, drawn="all"):
    return work / "right" / f"{system}, {drawn}".replace(" ", "-") / name / f"{stem}-{draw}.npz"


def teach(a):
    """Makes draws of rankers for one bundle and counts what they show right."""
    work, name, stem, systems, draws, drawn = a  # work, or its small for the small shops
    todo = [(s, k) for s in systems for k in draws if not right_of(work, name, s, stem, k, drawn).exists()]
    if not todo:
        return
    began, d = time.time(), dict(np.load(work / "read" / name / f"{stem}.npz"))
    if not d["times"][0] < d["times"][1] <= d["times"][2] < d["times"][3]:
        sys.exit(f"{name} {stem}: the vectors have seen what teaches the ranker, or it learns from what it is asked")
    asked = asked_of(d)
    for system, k in todo:
        started = time.time()
        graph, about = ranker(d, way_of(system), DRAWN[drawn](k))
        took, top = time.time() - started, shown(graph, asked)
        together.save(right_of(work, name, system, stem, k, drawn), right=(asked.y[top] & (top >= 0)).sum(1).astype(np.int8), graph=hashlib.sha256(graph.SerializeToString()).hexdigest(),
                      lists=hashlib.sha256(top.tobytes()).hexdigest(), took=took, **about)
    if name in als_shops.STARTS and len(stem) < 5:
        print(name, stem, f"{len(todo)} rankers, {time.time() - began:.0f} s", flush=True)


# What the draws find


class Found(NamedTuple):
    """What a ranker finds in some bundles: the right items of each request that has a right candidate, by draw [request, draw], and by bundle what is known of its rankers, {key: [bundle, draw]}, with their right items as total."""

    right: np.ndarray
    about: dict


def stems(name, half):
    return [f"{seed}-{at}" for seed in als_shops.SEEDS[half] for at in (UNION_AT if name == UNION else als_shops.bundles(name, half, als_shops.STARTS[name]))]


def found(work, name, system, some, draws, drawn="all"):
    rows, about = [], {}
    for stem in some:
        files = [dict(np.load(right_of(work, name, system, stem, k, drawn))) for k in draws]
        rows.append(np.stack([f.pop("right") for f in files], 1))
        for k in files[0]:
            about.setdefault(k, []).append([f[k].item() for f in files])
        about.setdefault("total", []).append(rows[-1].sum(0))
        if wrong := amiss({k: v[-1] for k, v in about.items()}, way_of(system)):
            sys.exit(f"{system}, {name} {stem}: {wrong}")
    return Found(np.concatenate(rows).astype(float), {k: np.array(v) for k, v in about.items()})


SCALES = 1.5  # times the least scale of a member's scores that the largest may have


def amiss(about, way):
    """What is wrong with the draws of a ranker for one bundle: two that are the same, though what is drawn differs, other trees than the way's, or members whose scores are not on one scale."""
    trees = [n for n in about["trees"] if n]
    if all(about["drawn"]) and len(set(about["graph"])) < len(about["graph"]):
        return "two draws gave the same ranker"
    if any(n != way.members * way.trees for n in trees):
        return f"{trees} trees"
    if max(about["scales"]) > SCALES:
        return f"the scores of one member have {max(about['scales']):.2f} times the scale of another's"
    return None


def customers(work, name, some):
    """The customer of each request of the bundles, which of the requests found holds, and the number of its bundle."""
    users, hit = [], []
    for stem in some:
        with np.load(work / "read" / name / f"{stem}.npz") as d:
            users.append(d["user"])
            hit.append(hits_of({k: d[k] for k in ("n", "y")}))
    return np.concatenate(users), np.concatenate(hit), np.repeat(np.arange(len(some)), [len(u) for u in users])


def twice(x, users, bundle):
    """Of the variance over the draws [request, draw] of each bundle's sum, the part that an interval over the customers holds already: the sum over the customers of the variance of what each finds. A draw that suits one customer by chance and not the next moves the sum, and makes the customers differ."""
    out = []
    for b in range(bundle.max() + 1):
        of = np.unique(users[bundle == b], return_inverse=True)[1]
        out.append(np.stack([np.bincount(of, column) for column in x[bundle == b].T], 1).var(1, ddof=1).sum())
    return np.array(out)


def whole(right, hit):
    out = np.zeros((len(hit), right.shape[1]))
    out[hit] = right
    return out


LUCK = 10  # draws of today's ranker


def luck_of(a):
    """Of a data set: requests, bundles, the right items by draw for each of what is drawn, the requests that teach, and for all the draws together each pair of rankers' change with its interval over the customers."""
    work, name = a
    some, draws = stems(name, 0), range(1, LUCK + 1)
    users, hit, bundle = customers(work, name, some)
    by = {(s, w): found(work, name, s, some, draws, w) for s, w in KINDS if right_of(work, name, s, some[0], 1, w).exists()}
    today = by["today", "all"]
    x = whole(today.right, hit)
    return name, len(x), len(some), {k: f.about["total"].sum(0) for k, f in by.items()}, today.about["requests"][:, 0], *alike(x, users, bundle)


SPLITS = 200  # ways to draw three rankers for either side


def alike(x, users, bundle):
    """What tables would say of rankers of the same settings, given the right items x [request, ranker]. Of each pair of them the change and the ends of its interval over the customers, the ends with the luck of both sides added, by the other rankers, and the ends by the standard deviation of these alone; and the ends of the first kind for SPLITS draws of three rankers for either side, whose right items are averaged."""
    n, rng, pairs, total = x.shape[1], np.random.default_rng(sh.SEED), [], np.stack([x[bundle == b].sum(0) for b in range(bundle.max() + 1)])
    means = sh.resampled(list(x.T), users)

    def over_customers(one, other):
        base = x[:, other].mean()
        return x[:, one].mean() / base - 1, *np.percentile((means[:, one].mean(1) - means[:, other].mean(1)) / base, [2.5, 97.5])
    for i, j in ((i, j) for i in range(n) for j in range(i)):
        change, low, high = over_customers([i], [j])
        rest = np.delete(np.arange(n), (i, j))
        some = total[:, rest]
        part = 1.96 * np.sqrt(2 * max(0, some.var(1, ddof=1).sum() - twice(x[:, rest], users, bundle).sum())) / some.mean(1).sum()
        alone = scipy.stats.t.isf(.025, len(rest) - 1) * np.sqrt(2) * some.sum(0).std(ddof=1) / some.sum(0).mean()
        pairs.append((change, low, high, change - np.hypot(change - low, part), change + np.hypot(high - change, part), change - alone, change + alone))
    threes = [over_customers(some[:3], some[3:]) for some in (rng.choice(n, 6, replace=False) for _ in range(SPLITS))]
    return np.array(pairs), np.array(threes)


def one_side(low, high):
    return ((low > 0) | (high < 0)).sum()


KINDS = {("today", "all"): "all of it", ("today", "the others"): "only the 100 others of each request", ("today", "LightGBM's own"): "only LightGBM's own seeds", ("1,000 requests", "the requests"): "if 1,000 requests taught at most: only which"}


def luck(work, out):
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = list(ex.map(luck_of, [(work, name) for name in together.CASES]))
    wrong, held, alone, threes = ([one_side(b[j][:, k], b[j][:, k + 1]) for b in by] for j, k in ((5, 1), (5, 3), (5, 5), (6, 1)))
    sh.write(out, ["# The luck of the ranker's draw", "", f"`draws.py luck` at {sh.head()}: every other of the bundles built every 28 days, from the first, seed 1 of ALS, on the setting that the build keeps. For each bundle {LUCK} rankers that differ only in what was drawn to teach them.", "",
                   "The standard deviation of the right items of ten over the ten rankers, as a share of their mean. Each bundle has a draw of its own, so with more bundles the luck evens out.", "",
                   "| | " + " | ".join(n for n, *_ in by) + " |", "|---|" + "---:|" * len(by),
                   "| bundles; requests | " + " | ".join(f"{b}; {n:,}" for _, n, b, *_ in by) + " |",
                   f"| requests that teach a bundle's ranker, the fewest and the most; {build.MOST:,} may | " + " | ".join(f"{b[4].min():,} to {b[4].max():,}" for b in by) + " |",
                   "| right items of ten per 100 requests, the mean | " + " | ".join(f"{r['today', 'all'].mean() / n * 100:.2f}" for _, n, _, r, *_ in by) + " |",
                   *(f"| drawn: {what} | " + " | ".join(f"{r[k].std(ddof=1) / r[k].mean():.2%}" if k in r else "" for _, _, _, r, *_ in by) + " |" for k, what in KINDS.items()),
                   "| all of it: the best of the ten over the worst | " + " | ".join(f"{r['today', 'all'].max() / r['today', 'all'].min() - 1:+.1%}" for _, _, _, r, *_ in by) + " |", "",
                   "## Two rankers of the same settings", "", f"Each pair of the ten, compared as the tables of `bench-results` compare two settings: the change of the right items with its 95% interval over {sh.RESAMPLES:,} draws of the customers. The settings are the same, so an interval that lies wholly on one side of 0 tells of the draw alone.", "",
                   "| | " + " | ".join(n for n, *_ in by) + " | all |", "|---|" + "---:|" * (len(by) + 1),
                   "| pairs whose interval lies wholly on one side of 0 | " + " | ".join(f"{w} of {len(b[5])}" for w, b in zip(wrong, by)) + f" | {sum(wrong)} of {sum(len(b[5]) for b in by)} |",
                   "| half of the interval's width, the median | " + " | ".join(f"{np.median(b[5][:, 2] - b[5][:, 1]) / 2:.1%}" for b in by) + " | |",
                   "| the change without its sign, the median and the largest | " + " | ".join(f"{np.median(abs(b[5][:, 0])):.1%}, {abs(b[5][:, 0]).max():.1%}" for b in by) + " | |",
                   "| added: the same pairs with the luck in the interval, wholly on one side of 0 | " + " | ".join(f"{w} of {len(b[5])}" for w, b in zip(held, by)) + f" | {sum(held)} of {sum(len(b[5]) for b in by)} |",
                   f"| added: the same pairs, by the other {LUCK - 2} rankers alone, wholly on one side of 0 | " + " | ".join(f"{w} of {len(b[5])}" for w, b in zip(alone, by)) + f" | {sum(alone)} of {sum(len(b[5]) for b in by)} |",
                   "| added: three rankers a side, wholly on one side of 0 | " + " | ".join(f"{w / len(b[6]):.0%}" for w, b in zip(threes, by)) + f" | {sum(threes) / sum(len(b[6]) for b in by):.0%} |",
                   "| added: of these half of the interval's width, the median | " + " | ".join(f"{np.median(b[6][:, 2] - b[6][:, 1]) / 2:.1%}" for b in by) + " | |", "",
                   f"The pairs of a data set share {LUCK} rankers, so they are not independent: {sum(wrong) / sum(len(b[5]) for b in by):.0%} is the share that was counted and has no interval.", "",
                   f"The rows that begin with added are of 2026-12-25, after D219's answer, and in no part of its rule. The first puts the luck of both sides into the interval over the customers, as the root of the sum of the two squares, with the variance over the {LUCK - 2} rankers that are not in the pair, bundle by bundle, less what the interval over the customers holds already: what a ranker finds more for one customer and less for the next. The second has no customers in it: √2 times the standard deviation of the data set's right items over those {LUCK - 2} rankers, by Student's t with {LUCK - 3} degrees of freedom. The third averages the right items, not the scores, of three rankers on each side, no ranker being on both, and has intervals over the customers alone, for {SPLITS} draws of the six. The mean of three takes from the luck and from the width alike, so it does not mend the interval."])


# What that does to the intervals of other tables


TABLES = {"counted.md": ("8: 64, 0.01, 4", "the build tries 1, 3"), "limit-counted.md": ("768 rows",)}  # of bench-results/als: rows that D200 and D202 judge


def lucks(work, name):
    """The variance of the right items of one bundle's ranker over its draws, their mean, and the variance less what an interval over the customers holds already, of each bundle and seed of ALS: for the half that chooses and for the other."""
    out = []
    for half, draws in ((0, LUCK), (1, DRAWS[name])):
        users, hit, bundle = customers(work, name, stems(name, half))
        some = found(work, name, "today", stems(name, half), range(1, draws + 1))
        total = some.about["total"].astype(float)
        out.append((total.var(1, ddof=1), total.mean(1), total.var(1, ddof=1) - twice(whole(some.right, hit), users, bundle)))
    return out


def cells(table, row):
    """{data set: (change, half of the interval's width)} of a row of one of als_shops.py's tables, the first with that name, which is of all customers."""
    lines = (sh.ROOT / "bench-results/als" / table).read_text().splitlines()
    head, line = next(x for x in lines if x.startswith("| | ") and "uci" in x), next(x for x in lines if x.startswith(f"| {row} |"))
    out = {}
    for name, cell in zip(head.split("|")[2:-1], line.split("|")[2:-1]):
        change, low, high = (float(x) for x in re.findall(r"([+-][\d.]+)%", cell))
        out[name.strip()] = change / 100, (high - low) / 200
    return out


def nothing(a):
    """How often of two builds that differ only in the draws of their rankers the second has an interval over the customers wholly below 0: of all bundles of a data set, one seed of ALS each in turn, as D164 asks a category, and of its last bundle that does not choose, a mean over the seeds, as D164 asks a shop."""
    work, name = a
    rng, last, out = np.random.default_rng(sh.SEED), max(at for at in als_shops.bundles(name, 1, als_shops.STARTS[name])), []
    turn = [(0, f"1-{at}") if at % 2 == 0 else (1, f"{at // 2 % 3 + 1}-{at}") for at in range(als_shops.STARTS[name])]
    for some in (turn, [(1, f"{seed}-{last}") for seed in als_shops.SEEDS[1]]):
        parts = []
        for half, stem in some:
            users, hit, _ = customers(work, name, [stem])
            parts.append((users, whole(found(work, name, "today", [stem], range(1, (DRAWS[name] if half else LUCK) + 1)).right, hit)))
        who = np.unique(np.concatenate([u for u, _ in parts]), return_inverse=True)[1]
        ends, below = np.cumsum([0, *(len(u) for u, _ in parts)]), 0
        by = [np.stack([np.bincount(who[a:b], column, who.max() + 1) for column in x.T], 1) for a, b, (_, x) in zip(ends, ends[1:], parts)]  # right items by customer and draw
        for _ in range(PAIRS):
            pairs = [rng.choice(x.shape[1], 2, replace=False) for x in by]
            one, other = (sum(x[:, p[j]] for x, p in zip(by, pairs)) for j in (0, 1))
            change = other.sum() / one.sum() - 1
            below += change + 1.96 * np.sqrt(((other - one - change * one)**2).sum()) / one.sum() < 0
        out.append(below / PAIRS)
    return out


PAIRS = 2000


def intervals(work, out):
    """What the luck of the rankers adds to intervals over the customers alone, where each of two systems has rankers of its own."""
    by = {name: lucks(work, name) for name in together.CASES}
    one, own = ({n: (max(0, sum(y[j].sum() for y in x)) / sum((y[1] ** 2).sum() for y in x)) ** .5 for n, x in by.items()} for j in (0, 2))  # of a bundle, those with more right items counting more; own without what the customers' part has
    seeds = len(als_shops.SEEDS[1])
    three = {n: max(0, x[1][2].sum()) ** .5 / x[1][1].sum() for n, x in by.items()}  # of the half that does not choose, a mean over the seeds
    every = {n: max(0, x[0][2].sum() + x[1][2].sum() / seeds) ** .5 / (x[0][1].sum() + x[1][1].sum() / seeds) for n, x in by.items()}  # of all bundles, one ranker each

    def half(sd):
        return 1.96 * 2**.5 * sd
    names, mean = [als_shops.MEAN, *by], len(by)
    for some in (three, every):
        some[als_shops.MEAN] = sum(x**2 for x in some.values()) ** .5 / mean
    text = ["# What the luck of the rankers adds to an interval over the customers", "", f"`draws.py intervals` at {sh.head()}. The tables of `bench-results` that compare two builds draw the customers, for the rankers that happened to be made. Each side has rankers of its own, so the luck of both is in the difference: its part is 1.96 times the standard deviation that it gives the difference. What a ranker finds more for one customer and less for the next moves its sum too, but the interval over the customers has that already, so it is taken off the luck's part. An interval that holds both is as wide as the root of the sum of the two squares.", "",
            "| | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names),
            "| the standard deviation of the right items of one bundle, by the draw of its ranker | | " + " | ".join(f"{x:.1%}" for x in one.values()) + " |",
            "| the same without what an interval over the customers has already | | " + " | ".join(f"{x:.1%}" for x in own.values()) + " |",
            f"| the luck's part of a difference: the bundles that do not choose, a mean over {seeds} seeds, as in D200 and D202 | " + " | ".join(f"±{half(three[n]):.1%}" for n in names) + " |",
            "| all bundles, one ranker each, as D164 has them for a category | " + " | ".join(f"±{half(every[n]):.1%}" for n in names) + " |",
            f"| one bundle, a mean over {seeds} seeds, as D164 has it for a shop | | " + " | ".join(f"±{half(x / seeds**.5):.1%}" for x in own.values()) + " |", "",
            "## The rows that D200 and D202 judge", "", "The change, half the width of its interval over the customers, the same with the luck, and how often such an interval over the customers alone lies wholly on one side of 0 where nothing differs but the draw: it should in 5% of cases.", "", "| | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for table, rows in TABLES.items():
        for row in rows:
            line = []
            for change, width, part in ((*cells(table, row)[n], half(three[n])) for n in names):
                wide = (width**2 + part**2) ** .5
                line.append(f"{change:+.1%} ±{width:.1%}, ±{wide:.1%}, {2 * scipy.stats.norm.sf(1.96 * width / wide):.0%}" + (", **no longer certain**" if width < abs(change) <= wide else "") if width else f"{change:+.1%}, the same builds")
            text.append(f"| {row} | " + " | ".join(line) + " |")
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        below = dict(zip(by, ex.map(nothing, [(work, name) for name in by])))
    category, shop = (np.mean([below[n][j] for n in some]) for j, some in enumerate((together.AMAZON, [n for n in by if n not in together.AMAZON])))
    text += ["", "## Builds of the same settings under D164's second step", "", f"How often an interval over the customers lies wholly below 0 where the two builds differ only in the draws of their rankers, in {PAIRS:,} pairs of them: it should in 2.5% of cases.", "",
             "| | " + " | ".join(by) + " |", "|---|" + "---:|" * mean, *(f"| {what} | " + " | ".join(f"{below[n][j]:.1%}" for n in by) + " |" for j, what in enumerate(("all bundles, one ranker each, as a category", f"one bundle, a mean over {seeds} seeds, as a shop"))), "",
             f"Two categories at the mean of the four, {category:.1%}, and two shops at the mean of the three, {shop:.1%}: one of the four intervals of all customers would refuse a change that is worth nothing in {1 - (1 - category)**2 * (1 - shop)**2:.0%} of cases, where it should in {1 - .975**4:.0%}. The eight intervals of customers with one order or several come on top."]
    sh.write(out, text)


# What the ways find against today's


DRAWS = {name: 3 for name in together.CASES} | {"electronics": 8, "cosmetics": 24}  # of each way: as many rankers of a data set as the others have, whose half has eight bundles


def teaching(work, name, some):
    """How many requests could teach the ranker of each of the bundles."""
    return np.array([np.load(work / "read" / name / f"{stem}.npz")["tn"].size for stem in some])


def against(a):
    """Of a data set: requests, right items per 100 of each of systems, their changes against the first, the same in each draw of the customers and of the rankers, how far one draw of each lies from the others. The luck of the rankers is added as D219 has it, where what differs from customer to customer counts twice, or once."""
    work, name, some, systems, draws, once = a
    users, hit, bundle = customers(work, name, some)
    by = [found(work, name, s, some, draws) for s in systems]
    ways, teach = [way_of(s) for s in systems], teaching(work, name, some)
    want = [w.members * np.minimum(w.most, np.minimum(w.has, teach)) for w in ways]
    for s, way, n, f in zip(systems, ways, want, by):
        if (f.about["requests"] != n[:, None]).any():
            sys.exit(f"{s}, {name}: not as many requests taught as the way says")
        alike = (n == want[0]) & (way._replace(has=EVERY, most=EVERY) == ways[0]._replace(has=EVERY, most=EVERY))  # as today's, if no more could teach than teach today
        if ((f.about["graph"] == by[0].about["graph"]) & (f.about["trees"] > 0) & ~alike[:, None]).any():
            sys.exit(f"{s}, {name}: a ranker is that of {systems[0]}, so the way was not in effect")
    each = [whole(f.right, hit) for f in by]
    x = np.stack([some.mean(1) for some in each], 1)
    change, alone = als_shops.drawn(x, users)
    total = np.stack([f.about["total"] for f in by], 2).astype(float)  # [bundle, draw, system]
    var = (total - total[:, :, :1]).var(1, ddof=1).sum(0)
    if once:
        var = np.maximum(0, var - [twice(some - each[0], users, bundle).sum() for some in each])
    noise = np.sqrt(var / len(draws)) / total[:, :, 0].mean(1).sum()
    luck = np.sqrt(total.var(1, ddof=1).sum(0)) / total.mean(1).sum(0)
    return name, len(x), x.mean(0) * 100, change, alone + np.random.default_rng(sh.SEED).normal(size=alone.shape) * noise, luck, {k: np.array([f.about[k].mean() for f in by]) for k in ("requests", "rows", "trees", "leaves", "took")}


def compared(work, half, systems, once=False):
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = list(ex.map(against, [(work, name, stems(name, half), systems, range(1, DRAWS[name] + 1), once) for name in together.CASES]))
    return by, *als_shops.together_([(c, d) for _, _, _, c, d, *_ in by])


def rows_of(systems, by, change, draws):
    """For each system the mean change and those of the data sets, with their intervals, and the luck of one draw."""
    out = ["| | the mean of the seven | " + " | ".join(n for n, *_ in by) + " |", "|---|" + "---|" * (len(by) + 1), "| requests; draws | | " + " | ".join(f"{n:,}; {DRAWS[name]}" for name, n, *_ in by) + " |"]
    for j, system in enumerate(systems):
        cells = [f"{x[j]:.2f}" + (f", {als_shops.cell(c[j], als_shops.ends(d)[j])}" if j else "") for _, _, x, c, d, *_ in by]
        out.append(f"| {system} | " + (als_shops.cell(change[j], als_shops.ends(draws)[j]) if j else "") + " | " + " | ".join(cells) + " |")
    return out + ["", "The luck of one draw: the standard deviation of a data set's right items over the draws, and what teaches one bundle's ranker, a mean over the data sets.", "",
                  "| | " + " | ".join(n for n, *_ in by) + " | requests | rows | trees | seconds to teach |", "|---|" + "---:|" * (len(by) + 4),
                  *(f"| {system} | " + " | ".join(f"{b[5][j]:.2%}" for b in by) + " | " + " | ".join("{:,.0f}".format(np.mean([b[6][k][j] for b in by])) for k in ("requests", "rows", "trees")) + f" | {np.mean([b[6]['took'][j] for b in by]):.1f} |" for j, system in enumerate(systems))]


def code_of(system):
    """How much code a way takes, of which only the order counts: a family's comes after all that the families before it take together."""
    return sum(2**k for k, names in enumerate(FAMILIES.values()) if set(names) & set(system.split(" + ")))


NEAR = .003  # between the mean gains of two ways: nearer, the one with less code goes on


def goes_on(change, lost):
    """D219's way for the half that does not choose: of those with a mean gain above 0 and no data set that certainly loses, those NEAR the best, and of these the one with the least code. None if there is none."""
    left = [s for s in change if change[s] > 0 and not lost[s]]
    return min((s for s in left if change[s] >= max(change[t] for t in left) - NEAR), key=lambda s: (code_of(s), -change[s]), default=None)


def together_of(change):
    """The best way of each family, if it gains, and every two and three of these at once."""
    best = [max(names, key=change.get) for names in FAMILIES.values()]
    best = [s for s in best if change[s] > 0]
    return [" + ".join(some) for k in (2, 3) for some in itertools.combinations(best, k)]


def choose(work, out, more, once):
    """The half that chooses: the ways one by one, and more, those of together_of."""
    systems = ["today", *itertools.chain(*FAMILIES.values()), *more]
    by, change, draws = compared(work, 0, systems, once)
    mean, lost = dict(zip(systems[1:], change[1:])), {s: [name for name, _, _, _, d, *_ in by if als_shops.ends(d)[j][1] < 0] for j, s in enumerate(systems) if j}
    both = together_of({s: mean[s] for s in mean if s not in more})
    sh.write(out, ["# Ways to take the luck out of the ranker: the bundles that choose", "", f"`draws.py choose` at {sh.head()}: {HOW}{ONCE if once else ''} Every other bundle from the first, seed 1 of ALS.", "", *rows_of(systems, by, change, draws), "",
                   "## What D219's rule makes of it", "", "- The best of each family together: " + ("; ".join(both) or "none gains") + ("" if set(both) <= set(more) else ". **Not computed yet**"),
                   *(f"- {s} certainly loses at {', '.join(v)}" for s, v in lost.items() if v),
                   *([f"- To the other half goes: **{goes_on(mean, lost) or 'none'}**"] if set(both) <= set(more) else [])])


HOW = f"right items of ten per 100 requests, on the setting of ALS that the build keeps, and the change against today's ranker. Each figure is a mean over the draws, which are paired: draw k of a way has the seeds of draw k of today's. The 95% interval is over {sh.RESAMPLES:,} draws of the customers and holds the luck of the rankers' draws too. The mean gives each data set the same weight."
ONCE = " **Added 2026-12-25 and judges nothing: D219's intervals count twice what a draw changes from customer to customer, in the draws of the customers and in the luck. Here it counts once.**"
WORTH = .005  # the least mean gain, below which the luck is small change
FEW = ("500 requests", "1,000 requests")  # that teach the trees of a small shop
LIMITS = {"31k": (90., "a build of the shop with 31,572 customers"), "3m": (420., "a build of 3,000,000 lines")}  # seconds
MORE_MEMORY = 1.  # GB


def as_built(work):
    """Right items per 100 requests of today's rankers of the half that does not choose where the draw has the seed of the vectors, so that they are the builds' own, and those that als_shops.py counted of the builds."""
    line = next(x for x in (sh.ROOT / "bench-results/als/counted.md").read_text().splitlines() if x.startswith("| the build tries 1, 3 |"))
    ours = []
    for name in together.CASES:
        by = [(some, seed) for seed in als_shops.SEEDS[1] for some in [[s for s in stems(name, 1) if s.startswith(f"{seed}-")]]]
        ours.append(np.mean([whole(found(work, name, "today", some, [seed]).right, customers(work, name, some)[1]).mean() for some, seed in by]) * 100)
    return ours, [float(c.split(",")[0]) for c in line.split("|")[3:-1]]


def count(work, out, system, once):
    """The half that does not choose, once, and what D219's rule says of the way."""
    by, change, draws = compared(work, 1, ["today", system], once)
    few = {n: compared(work, 1, [n, f"{n} + {system}"], once) for n in FEW}
    tiny, cost = small_change(work, system), costs_of(work, system)
    parts = [(f"the mean is {WORTH:.1%} or more", change[1] >= WORTH), ("the interval of the mean lies above 0", als_shops.ends(draws)[1][0] > 0),
             *((f"{name}: the interval does not lie wholly below 0", als_shops.ends(d)[1][1] >= 0) for name, _, _, _, d, *_ in by),
             *((f"{n} that teach, {als_shops.cell(c[1], als_shops.ends(d)[1])}: the interval of the mean does not lie wholly below 0", als_shops.ends(d)[1][1] >= 0) for n, (_, c, d) in few.items()),
             (f"small shops, {als_shops.cell(*tiny)}: the interval of the mean does not lie wholly below 0", tiny[1][1] >= 0),
             ("no request asks more trees or leaves", all(b[6]["trees"][1] <= build.ROUNDS and b[6]["leaves"][1] <= build.TREES["num_leaves"] for b in by)),
             *((f"{what} takes {now[0]:.0f} s where it took {was[0]:.0f}, and {now[1]:.1f} GB where it took {was[1]:.1f}: at most {LIMITS[k][0]:.0f} s and {MORE_MEMORY:g} GB more", now[0] <= LIMITS[k][0] and now[1] - was[1] <= MORE_MEMORY) for k, (what, was, now) in cost.items())]
    ours, theirs = as_built(work)
    sh.write(out, ["# Ways to take the luck out of the ranker: the bundles that did not choose", "", f"`draws.py count` at {sh.head()}: {HOW}{ONCE if once else ''} The other bundles, a mean over the seeds 1 to 3 of ALS too, each with draws of its own.", "", *rows_of(["today", system], by, change, draws), "",
                   *itertools.chain(*(["## " + f"{n} that teach", "", f"As above, but of those that could teach a bundle's ranker {n} are drawn, as a small shop has them.", "", *rows_of([n, f"{n} + {system}"], *few[n]), ""] for n in FEW)),
                   "## The rule of D219", "", *(f"- {part}: **{'holds' if ok else 'does not hold'}**" for part, ok in parts), "", f"The rule says **{system if all(ok for _, ok in parts) else 'today'}**.", "",
                   "## Today's rankers are the builds'", "", "Right items per 100 requests, the draw of each ranker having the seed of its vectors.", "", "| | " + " | ".join(together.CASES) + " |", "|---|" + "---:|" * len(ours),
                   *(f"| {what} | " + " | ".join(f"{x:.2f}" for x in some) + " |" for what, some in (("here", ours), ("the build that tries two, in `bench-results/als/counted.md`", theirs)))])


# Small shops


def small_sums(work, systems, name):
    """The shops of a data set: how many requests teach each, and the right items by system, a mean over the draws [shop, system]."""
    some = [f.stem for f in sorted((work / "small/read" / name).glob("*.npz"))]
    by = [found(work / "small", name, s, some, range(1, 4)) for s in systems]
    return by[0].about["requests"][:, 0], np.stack([f.about["total"].mean(1) for f in by], 1)


def over_shops(sums):
    """The change of each column against the first, and its draws of the shops."""
    rng = np.random.default_rng(sh.SEED)
    some = sums[rng.integers(0, len(sums), (sh.RESAMPLES, len(sums)))].sum(1)
    return sums.sum(0) / sums[:, 0].sum() - 1, some / some[:, :1] - 1


def small_change(work, system):
    """In all the small shops the change of a way against today's, a mean over the data sets, and its interval."""
    change, draws = als_shops.together_([over_shops(small_sums(work, ["today", system], name)[1]) for name in together.CASES])
    return change[1], als_shops.ends(draws)[1]


def smalls(work, out, systems):
    systems, rows = ["today", *systems], []
    by = {name: small_sums(work, systems, name) for name in together.CASES}
    for title, (lo, hi) in {**rankers.CLASSES, "all": (0, EVERY)}.items():
        some = [sums[(teach >= lo) & (teach <= hi)] for teach, sums in by.values()]
        n, some = sum(map(len, some)), [x for x in some if len(x) > 2 and x[:, 0].sum()]
        if some:
            change, draws = als_shops.together_([over_shops(x) for x in some])
            rows.append(f"| {title} | {n}; {len(some)} | " + " | ".join(als_shops.cell(change[j], als_shops.ends(draws)[j]) for j in range(1, len(systems))) + " |")
    sh.write(out, ["# Ways to teach the ranker of a small shop", "", f"`draws.py smalls` at {sh.head()}: shops of {', '.join(map(str, rankers.SIZES))} customers, those of `bench-results/als/small.md`, judged by others' requests. From {build.LEAST} requests on trees learn, below a linear ranker, which has every candidate of a request today, drawn to the general weights of the six other data sets. "
                   "Right items against today's ranker, each shop a mean over three draws, then a mean over the data sets with more than two shops in the class, with its 95% interval over the shops.", "",
                   "| requests that teach | shops; data sets | " + " | ".join(systems[1:]) + " |", "|---|---|" + "---|" * (len(systems) - 1), *rows])


# More requests than build.MOST


def requests(work, out, systems):
    """What the ranker of the four categories as one shop finds, by how many requests teach it."""
    some, draws = stems(UNION, 0), range(1, 6)
    _, n, right, change, drawn, luck, about = against((work, UNION, some, ["today", *systems], draws, False))
    could = teaching(work, UNION, some)
    sh.write(out, ["# More requests that teach", "", f"`draws.py requests` at {sh.head()}: the orders of the four categories as those of one shop, since none of the seven data sets has more than {build.MOST:,} requests that teach. Its bundles at {len(some)} of the times that choose have {could.min():,} to {could.max():,}, and {n:,} requests ask them. "
                   f"Today at most {build.MOST:,} teach. A mean over {len(draws)} draws, with the 95% interval over the customers and the draws.", "",
                   "| requests that teach | right of ten per 100 requests | change against today | the luck of one draw | seconds to teach |", "|---|---:|---|---:|---:|",
                   *(f"| {s}, {about['requests'][j]:,.0f} | {right[j]:.2f} | {als_shops.cell(change[j], als_shops.ends(drawn)[j]) if j else ''} | {luck[j]:.2%} | {about['took'][j]:.1f} |" for j, s in enumerate(["today", *systems]))])


# The time of a build


def trainer(way):
    """build.train_ranker, had it this way of teaching the trees."""
    was = build.train_ranker

    def train(queries, n_features, trees=None, general=None):
        if not (len(queries) >= build.LEAST if trees is None else trees):
            return was(queries, n_features, trees, general)
        d = {"could": len(queries), "who": np.arange(len(queries)), "tx": np.concatenate([q[0] for q in queries]), "ty": np.concatenate([q[1] for q in queries]), "tn": np.array([len(q[1]) for q in queries])}
        seeds = Seeds(build.SEED, build.SEED, build.SEED)
        return merged([fit(d, way, seeds, k) for k in range(way.members)]), {"model": "lightgbm", "rounds": way.members * way.trees, "requests": len(queries), "wanted": int(d["ty"].sum())}
    return train


def timed(split, system):
    """In a process of its own: README.md's build of the three files in split, had it a way, in seconds and GB."""
    began = time.time()
    with tempfile.TemporaryDirectory(dir=split.parent) as d, open(os.devnull, "w") as f, contextlib.redirect_stdout(f), mock.patch.object(build, "train_ranker", trainer(way_of(system))):
        build.main(str(split), d, "onnx", True, "Shop", stream_days=sh.SHOP["stream_days"], recency=True, retention_days=sh.SHOP["retention_days"])
    print(json.dumps([time.time() - began, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6]))


def cost(work, systems, rounds, shop):
    """Times the builds of one of the made-up shops of LIMITS, one at a time and in turn: nothing else may run meanwhile."""
    for k, system in itertools.product(range(rounds), systems):
        if not (out := work / "cost" / shop / f"{system.replace(' ', '-')}-{k}.json").exists():
            done = subprocess.run([sys.executable, __file__, "timed", str(work / "cost" / shop / "split"), "--ranker", system], capture_output=True, text=True)
            if done.returncode:
                sys.exit(done.stderr)
            out.write_text(done.stdout.splitlines()[-1])
            print(shop, system, k, out.read_text(), flush=True)


def took(work, shop, system):
    return np.median([json.loads(f.read_text()) for f in sorted((work / "cost" / shop).glob(f"{system.replace(' ', '-')}-[0-9]*.json"))], 0)


def costs_of(work, system):
    return {shop: (what, took(work, shop, "today"), took(work, shop, system)) for shop, (_, what) in LIMITS.items()}


def costs(work, out, systems):
    rows = [f"| {s} | " + " | ".join("{:.0f} s, {:.2f} GB".format(*took(work, shop, s)) if list((work / "cost" / shop).glob(f"{s.replace(' ', '-')}-[0-9]*.json")) else "" for shop in LIMITS) + " |" for s in ["today", *systems]]
    sh.write(out, ["# The time of a build with other ways to teach the ranker", "", f"`draws.py cost`, written at {sh.head()}: README.md's build of two made-up shops, {os.cpu_count()} vCPUs with nothing else to do, in turn, the medians of {{}} rounds.".format(" and ".join(str(len(list((work / "cost" / shop).glob("today-[0-9]*.json")))) for shop in LIMITS)), "",
                   "| | " + " | ".join(what.removeprefix("a build of ") for _, what in LIMITS.values()) + " |", "|---|" + "---:|" * len(LIMITS), *rows])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="How much of what a ranker finds is the luck of its draw, and what takes that away (D219 to D223).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("read", "teach", "luck", "intervals", "choose", "count", "small", "teach-small", "smalls", "requests", "cost", "timed", "costs"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step in ("luck", "intervals", "choose", "count", "smalls", "requests", "costs"):
            s.add_argument("out", type=pathlib.Path)
        if step in ("read", "teach"):
            s.add_argument("--half", type=int, choices=(0, 1), required=True)
            s.add_argument("--case", nargs="+", choices=[*together.CASES, UNION], default=together.CASES)
        if step in ("read", "small"):
            s.add_argument("--data", type=pathlib.Path, required=True)
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        if step not in ("read", "small", "luck", "intervals"):
            s.add_argument("--ranker", nargs="+", default=[], metavar="NAME", type=lambda name: way_of(name) and name)
        if step in ("choose", "count"):
            s.add_argument("--once", action="store_true", help="count once what a draw changes from customer to customer; D219's rule has it twice")
        if step == "teach":
            s.add_argument("--draws", type=int, metavar="N", help="in place of DRAWS")
            s.add_argument("--drawn", choices=DRAWN, default="all")
        if step == "small":
            s.add_argument("--of", type=int, default=16, metavar="N", help="shops of each case and size")
        if step == "cost":
            s.add_argument("--rounds", type=int, default=3)
            s.add_argument("--shop", choices=LIMITS, required=True)
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step in ("luck", "intervals"):
        globals()[a.step](a.work, a.out)
    if a.step in ("smalls", "requests", "costs"):
        globals()[a.step](a.work, a.out, a.ranker)
    if a.step == "choose":
        choose(a.work, a.out, a.ranker, a.once)
    if a.step == "count":
        count(a.work, a.out, *a.ranker, a.once)
    if a.step == "timed":
        timed(a.work, *a.ranker)
    if a.step == "cost":
        cost(a.work, a.ranker, a.rounds, a.shop)
    if a.step in ("read", "teach", "small", "teach-small"):
        do = {"read": read, "small": small}.get(a.step, teach)
        if a.step == "read":
            todo = [(name, int(stem.split("-")[1]), a.data.resolve(), a.shops.resolve(), a.work, int(stem.split("-")[0])) for name in a.case for stem in stems(name, a.half)]
        if a.step == "teach":
            todo = [(a.work, name, stem, a.ranker, range(1, (a.draws or DRAWS.get(name, 5)) + 1), a.drawn) for name in a.case for stem in stems(name, a.half)]
        if a.step == "small":
            todo = [(name, m, k, a.data.resolve(), a.shops.resolve(), a.work) for name in together.CASES for m in rankers.SIZES for k in range(a.of)]
        if a.step == "teach-small":
            todo = [(a.work / "small", name, f.stem, a.ranker, range(1, 4), "all") for name in together.CASES for f in sorted((a.work / "small/read" / name).glob("*.npz"))]
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map(do, todo))
