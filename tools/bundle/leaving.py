"""When a build should leave its default setting of ALS (docs/DECISIONS.md,
D233 and after).

usage: leaving.py seen DATA WORK OUT [--set NAME...] [--jobs N] [--stop]
       leaving.py read DATA WORK [--set NAME...] [--small] [--of N] [--jobs N]
       leaving.py luck WORK OUT [--set NAME...]

seen makes the bundles of D164's last run again, those that tried two settings:
X5's and Ta-Feng's with three seeds each and those of the two categories. It
notes what every customer of the newest orders would have been shown right on
either setting, so by how many standard errors the other one led. DATA holds the
files of `rankers.py confirm` and WORK what the step computes; the same command
goes on after a stop, and with --stop it ends before it counts. OUT must not
exist.

read replays builds and the lists of their gateways, without a gateway: of the
seven data sets of draws.py, of D164's four, and with --small of small shops
cut from the seven. Each bundle has one start of ALS and several draws of all
that the ranker draws. A draw chooses between the two settings as the build
does, teaches the ranker and the weights of own items on either, and shows each
customer of the 28 days after ten items without `own`, with "auto", and with
"auto" that knows how often an item is bought again (D214). read keeps what
each customer who chooses and each request gets right on either setting. luck
says how far the leads of builds of the same orders lie apart.
"""

import argparse
import contextlib
import csv
import functools
import hashlib
import json
import math
import os
import pathlib
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import again
import als_shops
import bundle_age as ba
import draws
import rankers
import short_histories as sh
import together

import numpy as np

CATEGORIES, SHOPS = ("Cell_Phones_and_Accessories", "Patio_Lawn_and_Garden"), again.CONFIRM  # D164's
REPORT = sh.ROOT / "bench-results/rankers/confirm-posthoc.tsv"  # what D164's run says of each bundle


def error(lead):
    """The standard error of the sum of the customers' leads, as D220 has it: the root of the sum of the squares."""
    return float(np.sqrt((np.asarray(lead, float) ** 2).sum()))


def right_of(lessons, scores):
    """The right items that every customer whom each setting looked at gets among the first ten [customer, setting]."""
    n = min(map(len, lessons))
    return np.array([[int(y[np.lexsort((ids, -s))[: build.RANKED]].sum()) for (_, y, ids, *_), s in zip(some[:n], by)] for some, by in zip(lessons, scores)], int).reshape(len(lessons), -1).T


def seen(a):
    """Builds a bundle of D164's run again as README.md has it, and keeps the choice between the two settings."""
    split, seed, out = a
    if out.exists():
        return
    began, kept, was, build.SEED = time.time(), {}, build.most_right, seed

    def noted(lessons, scores):
        got = was(lessons, scores)
        right = right_of(lessons, scores)
        if right.sum(0).tolist() != got[2]:
            sys.exit(f"{out}: the customers' right items are not those that the build counts")
        kept.update(kept=got[0], right=right)
        return got
    with tempfile.TemporaryDirectory(dir=split.parent) as d, open(os.devnull, "w") as f, contextlib.redirect_stdout(f), mock.patch.object(build, "most_right", noted):
        build.main(str(split), d, "onnx", True, "Shop", **sh.SHOP)
        (made,) = pathlib.Path(d).iterdir()
        manifest = json.loads((made / "manifest.json").read_text())
        about = manifest["build"]
    if about["als"] != build.TRIED[kept["kept"]][0]:
        sys.exit(f"{out}: the bundle has another setting than the choice")
    together.save(out, **kept, version=made.name, ranker=about["ranker"]["requests"], files=json.dumps(manifest["sha256"]))
    lead = kept["right"][:, 1] - kept["right"][:, 0]
    print(*out.parts[-2:], f"{len(lead)} customers, lead {lead.sum()}, error {error(lead):.1f}, kept {kept['kept']}, {time.time() - began:.0f} s", flush=True)


def splits(a):
    """Writes the three files of each of a category's bundles."""
    data, work, c = a
    rows, _, starts, _ = ba.of_category(data, c)
    return [(ba.split_of(work / c / str(k), rows, T), again.SEEDS[k % len(again.SEEDS)], work / "seen" / c / f"{k}.npz") for k, T in enumerate(starts)]


@functools.cache
def reported():
    """What D164's run says of its bundles that tried two settings and of those that did not: {(data, bundle, seed): {side: row}}."""
    out = {}
    with open(REPORT, newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out.setdefault((r["data"], r["bundle"], int(r["seed"])), {})[r["builder"]] = r
    return out


def choice_of(work, name, k, seed):
    """What a build of D164 saw: the right items of each customer who chose [customer, setting], and how many requests teach the ranker, as the build made again says or else as the first draw of its replay does, and None if there is neither."""
    shop = name in SHOPS
    built, replayed = work / "seen" / name / f"{seed if shop else k}.npz", kept_at(work, name, f"{seed}-{1 if shop else k}", False)
    some = []
    if built.exists():
        d = np.load(built)
        said = reported()[name, "last 28 days" if shop else str(k), seed]["1baf05a"]
        if int(said["requests that taught"]) != int(d["ranker"]) or shop and said["model_version (the run kept none; empty where the bundle was not built again)"] != str(d["version"]):
            sys.exit(f"{name} {k}: this is not D164's bundle")
        some.append((d["right"].astype(int), int(d["ranker"])))
    if replayed.exists():
        d = np.load(replayed)
        some.append((d["chose"][: d["customers"][0]].astype(int), int(d["teach"][0].max())))
    if len(some) == 2 and not (np.array_equal(some[0][0], some[1][0])):
        sys.exit(f"{name} {k}: the replay is not the build")
    return (*some[0], len(some) == 2) if some else None


def served(work, names):
    """Rows of the right items that D164's gateways showed with a bundle, and those of the first draw of its replay with the same setting."""
    rows = []
    for (name, k, seed), said in reported().items():
        path = kept_at(work, name, f"{seed}-{1 if name in SHOPS else k}", False)
        if name not in names or not path.exists():
            continue
        right = np.load(path)["right"][:, 0].astype(int).sum(0)  # [setting, list]
        for side in ("e0b7800", "1baf05a"):
            n = [i for i, (als, _) in enumerate(build.TRIED) if said[side]["ALS: factors, regularization, alpha"] == "{factors}, {regularization}, {alpha:g}".format(**als)][0]
            if side == "1baf05a" and not n:
                continue  # the same bundle
            theirs = [int(x) for x in (said[side]["right, without own"], said[side]["right, own auto (shops alone)"]) if x]
            rows.append(f"| {name} | {k if name in CATEGORIES else ''} | {seed} | {'the other' if n else 'the default'} | " + " | ".join(f"{x:,} | {right[n, j]:,}" if x is not None else " | " for j, x in enumerate([*theirs, None][:2])) + " |")
    return rows


def seen_table(work, out, names):
    """What each build saw, and what came of it."""
    rows, leads, twice = [], {}, 0
    for (name, k, seed), said in reported().items():
        if name not in names or not (got := choice_of(work, name, k if name in SHOPS else int(k), seed)):
            continue
        (right, teach, both), (before, tried) = got, (said[side] for side in ("e0b7800", "1baf05a"))
        lead = right[:, 1] - right[:, 0]
        kept, z, twice = int(lead.sum() > 0), lead.sum() / error(lead), twice + both
        if tried["ALS: factors, regularization, alpha"] != "{factors}, {regularization}, {alpha:g}".format(**build.TRIED[kept][0]):
            sys.exit(f"{name} {k}: D164's build kept another setting")
        leads.setdefault(name, []).append((z, lead.sum() / right[:, 0].sum()))
        change = [f"{int(tried[c]) / int(before[c]) - 1:+.1%}" if before[c] and int(before[c]) else "" for c in ("right, without own", "right, own auto (shops alone)")]
        rows.append(f"| {name} | {'' if name in SHOPS else k} | {seed} | {len(lead):,} | {teach:,} | {right[:, 0].sum():,} | {right[:, 1].sum():,} | {lead.sum():+,} | {lead.sum() / right[:, 0].sum():+.1%} | {error(lead):.1f} | **{z:+.1f}** | {'the other' if kept else 'the default'} | {change[0]} | {change[1]} |")
    sh.write(out, ["# What the builds of D164 saw when they chose", "", f"`leaving.py seen` at {sh.head()}: bundles of D164's run that tried two settings of ALS, made again or replayed by `leaving.py read`, whose first draw is the build; {twice} are both, and the same customer by customer. Those of the categories that are missing were not made again. A build shows each customer of its newest orders ten items by either setting, from rankers that learned from other customers, and D164's kept the setting with more right ones. "
                   "The lead is how many more the other setting, 64, 0.01, 40, shows them, also as a share of the default's, and its standard error the root of the sum of the squares of the customers' leads. Every build keeps the setting that it kept in D164, X5's and Ta-Feng's have the same `model_version`, and the last two columns are that run's, of its bundle against the default's.", "",
                   "| data | bundle | seed | customers who choose | requests that teach | right with the default | with the other | lead | | standard error | lead in standard errors | kept | right items in the 28 days, without `own` | with `\"auto\"` |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|", *rows, "",
                   "| data | builds | least lead in standard errors | median | largest | least lead as a share | median | largest |", "|---|---:|---:|---:|---:|---:|---:|---:|", *(f"| {name} | {len(x)} | " + " | ".join(f"{f(z):+.1f}" for f in (min, np.median, max)) + " | " + " | ".join(f"{f(r):+.1%}" for f in (min, np.median, max)) + " |" for name, x in leads.items() for z, r in [zip(*x)]), "",
                   "## The replay against the gateways", "", "Right items among ten in the 28 days that the bundles of D164's run showed through their gateways, and those that the first draw of the replay counts.", "",
                   "| data | bundle | seed | setting | without `own`, the gateway | the replay | with `\"auto\"`, the gateway | the replay |", "|---|---:|---:|---|---:|---:|---:|---:|", *served(work, names)])


# Builds replayed, on either setting


FEATURES, HERE = draws.FEATURES, rankers.HERE
LISTS = ("without own", "own auto", "own auto, with the share")
FEWEST = 3000  # requests of a bundle of D164's categories: the nine with fewer hold 0.9% of the requests and take as long
NEXT = 100  # between the seeds of two draws, more than any seed of a bundle


@functools.lru_cache(1)
def case_of(name, data, work):
    """The orders of a data set and the times of its bundles: of X5 and Ta-Feng the last two periods of 28 days, of which D164 asked for the second."""
    if name in SHOPS:
        return again.case(name, HERE, work)
    if name in CATEGORIES:
        rows, _, starts, _ = ba.of_category(data, name)
        return ba.Case(rows, starts, False, build.BASELINE_ALS)
    return together.case(name, data, HERE, work)


def bundles(name):
    """Of a data set: the seed of ALS and the number of each bundle. Of the seven sets the bundles that chose in D199, with seed 1, and the others, with the seeds in turn where there are many and with each where there are few; of D164's categories every other from the first with FEWEST requests or more, with the seed that it had."""
    if name in SHOPS:
        return [(seed, at) for at in (0, 1) for seed in again.SEEDS]
    if name in CATEGORIES:
        asked = {int(k): int(sides["e0b7800"]["requests"]) for (d, k, _), sides in reported().items() if d == name}
        return [(again.SEEDS[k % len(again.SEEDS)], k) for k in sorted(asked)[::2] if asked[k] >= FEWEST]
    n = als_shops.STARTS[name]
    chose, others = (als_shops.bundles(name, half, n) for half in (0, 1))
    return [(1, at) for at in chose] + ([(seed, at) for at in others for seed in again.SEEDS] if len(others) <= len(again.SEEDS) else [(again.SEEDS[j % len(again.SEEDS)], at) for j, at in enumerate(others)])


def draws_of(name, small=False):
    """How many draws a bundle gets: three, or as many as give a data set with few bundles 24 in all."""
    return 3 if small else max(3, math.ceil(24 / len(bundles(name))))


def requests_of(c, start, end):
    """bundle_age.requests, but of a shop every item is right that the customer buys in the period, had before or not, as D194 and D164 count."""
    if not c.basket:
        return PLAIN(c, start, end)
    bought = {}
    for u, i, t in c.rows:
        if start <= t < end:
            bought.setdefault(u, set()).add(i)
    return [(u, start, items) for u, items in sorted(bought.items())]


PLAIN = ba.requests


def made_of(name, stem, small, data, work):
    """What a build of the bundle or the small shop reads and is asked (draws.Made), with the weights that a small shop's linear ranker is drawn to on either setting. None if the shop has too many customers."""
    first, second = map(int, stem.split("-"))
    if small:
        with mock.patch.object(ba, "requests", requests_of):
            return draws.shop_of(name, first, second // 2, second % 2, data, HERE, work), draws.generals_but(name)
    c = case_of(name, data, work)
    T, end, rows = draws.span(c, second)
    return draws.made(rows, T, requests_of(c, T, end)), [general for _, general in build.TRIED]


NOTHING = np.zeros((1, FEATURES), np.float32), np.zeros(1, bool), np.zeros(1, int), np.zeros(1), set(), np.zeros((0, FEATURES + 2), np.float32), np.zeros(0, bool)


def lessons_of(b, whole):
    """The customers whom a build draws its requests from, and with either setting the requests that teach and the lessons, as build.queries_by_model has them, of every one of these customers. Unless whole, a customer who finds nothing that they bought is kept as one wrong candidate, which is as much to a choice and saves the memory."""
    (models, seqs, had, could), share = draws.models_of(b), build.bought_again(b.train, b.ix)
    out, by = [({}, {}) for _ in models], {}
    for r in b.valid:
        by.setdefault(r[0], []).append(r)
    for k in range(0, len(could), 2000):
        some = build.queries_by_model(models, b.sources, seqs, [r for u in could[k : k + 2000] for r in by[u]], b.ix, had, math.inf, share)
        for (queries, lessons), (asked, looked) in zip(out, some):
            if not whole and any(q[-1].any() for q in looked.values()):
                sys.exit("a customer bought an item again where nobody should")
            queries.update(asked)
            lessons.update({u: q if whole or q[1].any() else NOTHING for u, q in looked.items()})
    return could, out


def drawn(could, queries, lessons):
    """The requests that teach and the lessons of a build with build.SEED, which asks the customers in an order of its own until MOST teach."""
    teach, looked = {}, []
    for u in np.random.default_rng(build.SEED).permutation(could).tolist():
        if len(teach) == build.MOST:
            break
        if u in lessons:
            looked.append(lessons[u])
        if u in queries:
            teach[u] = queries[u]
    return [teach[u] for u in sorted(teach)], looked


class Asked(NamedTuple):
    """The requests of customers with a history: whose, and of how many orders. Of those with a right item in reach (hit) the candidates and the own items: their features, whether right, and how many for each request."""

    user: list
    orders: list
    hit: np.ndarray
    x: np.ndarray
    ids: np.ndarray
    y: np.ndarray
    n: np.ndarray
    own_x: np.ndarray
    own_y: np.ndarray
    own_n: np.ndarray


def asked_of(b, als, whole):
    """What the gateway with the bundle of a setting reads for the requests of its 28 days."""
    vecs, encoder, *_ = build.als_model(b.export, b.ix, als, "onnx")
    vecs, encoder, share, then, user, orders, hit, out = vecs.astype(np.float64), build.session(encoder), build.bought_again(b.export, b.ix), None, [], [], [], []
    for u, ts, right in b.requests:
        h, _, n, _ = b.history(u, ts)
        if not len(h):  # a stranger, who gets the best sellers
            continue
        if ts != then:
            src, then = b.sources(ts), ts
            src = src._replace(row=functools.lru_cache(2000)(src.row))  # a shop's customers all ask at one time
        uv = build.encode(encoder, h.tolist())
        uv, want, scores = uv if uv.any() else None, [b.ix[i] for i in right if i in b.ix], build.source_scores(src, h.tolist(), len(vecs))
        ids, _, x = build.ranker_input(vecs, src, h.tolist(), uv, scores)
        y, own = np.isin(ids, want), (np.zeros(0, bool), np.zeros((0, FEATURES + 2), np.float32))
        if whole:
            mine, own_x = build.own_input(vecs, src, h.tolist(), uv, scores, share)
            own = np.isin(mine, want), own_x
        user.append(u)
        orders.append(n)
        hit.append(bool(y.any() or own[0].any()))
        if hit[-1]:
            out.append((x, ids.astype(np.int32), y, own[1], own[0]))
    none = np.zeros((0, FEATURES), np.float32), np.zeros(0, np.int32), np.zeros(0, bool), np.zeros((0, FEATURES + 2), np.float32), np.zeros(0, bool)
    x, ids, y, own_x, own_y = (np.concatenate([none[j], *(q[j] for q in out)]) for j in range(5))
    return Asked(user, orders, np.array(hit, bool), x, ids, y, np.array([len(q[2]) for q in out], int), own_x, own_y, np.array([len(q[4]) for q in out], int))


def right_lists(q, graph, owns):
    """The right ones of the ten items that each request of q.hit gets: without own, and with "auto" by each of owns, own.npy's weights, or None if nobody bought again [request, list]."""
    if not len(q.n):
        return np.zeros((0, 1 + len(owns)), np.int8)
    sess = build.session(graph.SerializeToString())
    score = np.concatenate([sess.run(["score"], {"features": q.x[k : k + 20_000]})[0] for k in range(0, len(q.x), 20_000)])
    top = ba.best(score, q.ids, q.n)
    there, out = top >= 0, [(q.y[top] & (top >= 0)).sum(1)]
    of, new = np.repeat(np.arange(len(q.n)), q.own_n), np.nonzero(there)[0]
    for w in owns:
        if w is None:
            out.append(out[0])
            continue
        whose, right = np.concatenate([of, new]), np.concatenate([q.own_y, q.y[top[there]]])
        by = np.lexsort((-np.concatenate([build.own_scores(w, q.own_x[:, : len(w) - 1]), score[top[there]]]), whose))
        first = by[np.arange(len(by)) - np.searchsorted(whose[by], whose[by]) < sh.K]
        out.append(np.bincount(whose[first], right[first], len(q.n)).astype(int))
    return np.stack(out, 1).astype(np.int8)


def kept_at(work, name, stem, small):
    return work / ("small" if small else "sets") / name / f"{stem}.npz"


def read(a):
    """Replays a bundle of a data set, or a small shop, in all of its draws."""
    name, stem, small, data, work = a
    out, (first, second) = kept_at(work, name, stem, small), map(int, stem.split("-"))
    if out.exists():
        return
    began, seed = time.time(), second // 2 + 1 if small else first
    build.SEED = seed
    b, generals = made_of(name, stem, small, data, work)
    if not b:
        return
    whole = not name in together.AMAZON + CATEGORIES
    if not b.train[-1][2] < min(t for *_, t in b.valid) <= max(t for *_, t in b.valid) < b.T <= min(t for _, t, _ in b.requests):
        sys.exit(f"{name} {stem}: the vectors have seen what teaches the ranker, or it learns from what it is asked")
    could, asked = lessons_of(b, whole)
    if small and len(asked[0][0]) >= build.LEAST:  # as the data sets themselves
        return
    read_, taught = time.time() - began, []
    for k in range(draws_of(name, small)):
        build.SEED, some = seed + NEXT * k, []
        for (queries, lessons), general in zip(asked, generals):
            teach, looked = drawn(could, queries, lessons)
            trees = len(teach) >= build.LEAST
            scores = build.unseen_scores(looked, FEATURES, trees, general)
            owns = [build.own_weights([(*q[:-2], q[-2][:, :width], q[-1]) for q in looked], scores) for width in (FEATURES + 1, FEATURES + 2)]
            some.append((len(teach), looked, scores, build.train_ranker(teach, FEATURES, trees, general)[0], owns))
        teach, looked, scores, graphs, owns = zip(*some)
        right = right_of(looked, scores)
        if [*right.sum(0)] != build.most_right(looked, scores)[2]:
            sys.exit(f"{name} {stem}: the customers' right items are not those that a build counts")
        plain = right_of(looked, [[q[3] for q in part] for part in looked])
        taught.append((teach, right, plain, graphs, owns, hashlib.sha256(b"".join(s.tobytes() for part in scores for s in part)).hexdigest()))
    if not small and len({t[-1] for t in taught}) < len(taught):
        sys.exit(f"{name} {stem}: two draws of the choice are the same")
    del asked, some, looked, scores
    build.SEED, rights = seed, []
    for n, (als, _) in enumerate(build.TRIED):
        q = asked_of(b, als, whole)
        got = np.zeros((len(q.user), len(taught), len(LISTS)), np.int8)
        for k, (_, _, _, graphs, owns, _) in enumerate(taught):
            got[q.hit, k] = right_lists(q, graphs[n], owns[n])
        rights.append(got)
    together.save(out, user=np.array(q.user), orders=np.array(q.orders), right=np.stack(rights, 2), teach=np.array([t[0] for t in taught]), customers=np.array([len(t[1]) for t in taught]),
                  chose=np.concatenate([t[1] for t in taught]).astype(np.int8), plain=np.concatenate([t[2] for t in taught]).astype(np.int8), graphs=np.array([[hashlib.sha256(g.SerializeToString()).hexdigest() for g in t[3]] for t in taught]),
                  own=np.array([[np.zeros(FEATURES + 3) if of[1] is None else of[1] for of in t[4]] for t in taught], np.float32))
    if not small or stem.endswith("-0"):
        leads = ", ".join(f"{(r[:, 1] - r[:, 0]).sum():+d} ({(r[:, 1] - r[:, 0]).sum() / max(error(r[:, 1] - r[:, 0]), 1e-9):+.1f})" for _, r, *_ in taught)
        print(name, stem, f"{taught[0][0]} teach, {len(q.user)} asked, leads {leads}, read in {read_:.0f} s, {time.time() - began:.0f} s", flush=True)


# Where the lead of a build comes from


def leads_of(d):
    """Of a bundle's draws: the lead of the other setting, its standard error over the customers, and the right items of the default."""
    out = []
    for right in np.split(d["chose"].astype(int), np.cumsum(d["customers"])[:-1]):
        lead = right[:, 1] - right[:, 0]
        out.append((lead.sum(), error(lead), right[:, 0].sum()))
    return np.array(out, float)


def luck_of(name, some):
    """Of a data set's bundles, {(seed, at): file}: the mean lead as a share of the default's right items, the error over the customers likewise, and the standard deviations of the lead over the draws of one bundle and, where several seeds of ALS fitted the same orders, over the seeds, less what the draws make of it."""
    by, within = {}, []
    for (_, at), d in some.items():
        x = leads_of(d)
        share = x[:, 0] / x[:, 2].mean()
        within.append((share.var(ddof=1), share.mean(), (x[:, 1] / x[:, 2]).mean(), x[:, 2].mean(), (x[:, 0] / x[:, 1]).max(), (x[:, 0] / x[:, 1]).min()))
        by.setdefault(at, []).append((share.mean(), share.var(ddof=1) / len(share)))
    draw, lead, customers, right, most, least = zip(*within)
    starts = [np.var([m for m, _ in v], ddof=1) - np.mean([w for _, w in v]) for v in by.values() if len(v) > 1]
    return len(some), np.mean(right), np.mean(lead), np.mean(customers), math.sqrt(np.mean(draw)), math.sqrt(max(np.mean(starts), 0)) if starts else None, min(least), max(most)


def files_of(work, name):
    """What read kept of a data set's bundles, all of them or the run ends."""
    return {(seed, at): dict(np.load(kept_at(work, name, f"{seed}-{at}", False))) for seed, at in bundles(name)}


def luck(work, out, names):
    """How far the leads of builds of the same orders lie apart, beside the error that a build works out."""
    rows = []
    for name in names:
        n, right, lead, customers, draw, start, least, most = luck_of(name, files_of(work, name))
        rows.append(f"| {name} | {n}; {draws_of(name)} | {right:,.0f} | {lead:+.1%} | {customers:.1%} | {draw:.1%} | {'' if start is None else f'{start:.1%}'} | {least:+.1f} to {most:+.1f} |")
    sh.write(out, ["# What the lead of the other setting hangs on", "", f"`leaving.py luck` at {sh.head()}, on the bundles that `leaving.py read` replays. A build shows the customers of its newest orders ten items by either setting of ALS. The lead is how many more right ones the other setting, 64, 0.01, 40, shows them, here as a share of the default's right items. "
                   "Its standard error over the customers is the root of the sum of the squares of their leads. The draws of one bundle have the same vectors and differ in the customers that are asked, in the halves of these and in what LightGBM draws. The starts are seeds of ALS on the same orders, and what the draws make of their distance is taken off. Nothing here compares ways to choose.", "",
                   "| data | bundles; draws of each | right with the default | mean lead | standard error over the customers | standard deviation over the draws | over the starts of ALS | least and largest lead in standard errors |", "|---|---:|---:|---:|---:|---:|---:|---|", *rows])


# What the ways to choose find


class Way(NamedTuple):
    """How a build chooses: the lead that the other setting needs, in standard errors, whether these hold the luck of the build beside the customers', and the least requests that teach the default's ranker."""

    errors: float = 0
    luck: bool = False
    least: int = 0

    def __call__(self, s):
        return s.lead > self.errors * math.hypot(s.error, self.luck * LUCK * s.right) and s.teach >= self.least


LUCK = .014  # of the default's right items, the standard deviation of the lead over builds of the same orders (bench-results/als/leaving-luck.md)
FROM = 30  # requests
LEADS = {"any lead": Way()} | {f"{c:g} standard error{'s' if c != 1 else ''}": Way(c) for c in (2, 1.5, 1, .5)} | {f"{c:g}, with the luck": Way(c, True) for c in (2, 1.5, 1, .5)}
# In the order of their code, and of the same code the more careful first.
WAYS = {name + more: way._replace(least=least) for kind in (0, 1, 2) for more, least in (("", 0), (f", from {FROM} requests", FROM)) for name, way in LEADS.items() if kind == (way.errors > 0) + way.luck}


class Seen(NamedTuple):
    """What a build knows when it chooses: how many more right items the other setting shows, the standard error of that over the customers, the right items of the default, and how many requests teach the default's ranker."""

    lead: float
    error: float
    right: float
    teach: int


def seen_by(d):
    """A Seen for each draw of a bundle."""
    return [Seen(*x, int(t)) for x, t in zip(leads_of(d), d["teach"][:, 0])]


class Set(NamedTuple):
    """Bundles of the same orders: the customer of each request, how many orders each had had, and by list the right items of BASELINE_ALS always and of each way [request, luck, way], where the luck is the seed of ALS, each a mean over its draws, or the draw where there is one seed."""

    user: np.ndarray
    orders: np.ndarray
    right: dict
    kept: np.ndarray  # whether each way kept the other setting [choice, way]
    worse: np.ndarray  # and whether that finds fewer, without own, than the setting that it did not keep


def set_of(some, ways):
    """The Set of the bundles of one data set at one time, the files of read by their seeds of ALS."""
    first, right, kept, worse = some[0], {what: [] for what in LISTS}, [], []
    for d in some:
        if not np.array_equal(d["user"], first["user"]):
            sys.exit("bundles of the same orders were asked other requests")
        keeps = np.array([[False, *(bool(way(s)) for way in ways.values())] for s in seen_by(d)])  # [draw, way], first BASELINE_ALS always
        found = d["right"][..., 0].sum(0)  # [draw, setting]
        kept.append(keeps[:, 1:])
        worse.append(np.where(keeps[:, 1:], (found[:, 1] < found[:, 0])[:, None], (found[:, 0] < found[:, 1])[:, None]))
        for k, what in enumerate(LISTS):
            x = d["right"][..., k].astype(float)
            right[what].append(np.where(keeps, x[:, :, 1, None], x[:, :, 0, None]))
    return Set(first["user"], first["orders"], {what: np.stack([x.mean(1) for x in v], 1) if len(v) > 1 else v[0] for what, v in right.items()}, np.concatenate(kept), np.concatenate(worse))


def changes(parts, base=0):
    """The change of each column of arrays [request, luck, column] of some customers, [(user, x)], against the column base, and its draws of the customers with the luck in it once: of the variance that the luck gives a part's sum, what it makes differ from customer to customer is in the draws of these already (D221). The luck's draws are Student's, since a few seeds say little of how far seeds lie apart, with Welch's degrees of freedom."""
    x, users = np.concatenate([x.mean(1) for _, x in parts]), np.concatenate([u for u, _ in parts])
    x = np.concatenate([x[:, [base]], x], 1)
    change, alone = als_shops.drawn(x, users)
    var, spread = 0., 0.
    for u, y in parts:
        d, none = y - y[:, :, [base]], np.zeros(len(u), int)
        own = np.maximum(0, d.sum(0).var(0, ddof=1) - np.array([draws.twice(d[:, :, j], u, none)[0] for j in range(d.shape[2])])) / d.shape[1]
        var, spread = var + own, spread + own**2 / (d.shape[1] - 1)
    freedom = np.divide(var**2, spread, out=np.ones(len(var)), where=spread > 0)
    luck = np.random.default_rng(sh.SEED).standard_t(freedom, size=alone[:, 1:].shape) * np.sqrt(var) / x[:, 0].sum()
    return change[1:], alone[:, 1:] + luck


BASKETS = ("uci", "electronics", "cosmetics", *SHOPS)  # whose customers buy again: elsewhere "auto" is the list without own
SMALL_BASKETS = tuple(name for name in together.CASES if name in BASKETS)
FEW = {"under 30 requests teach": (0, 29), "30 to 499 teach": (30, build.LEAST - 1)}


def of_large(a):
    """Of a data set: the changes of the ways and their draws by list, against BASELINE_ALS always; the same of the share for each way, against that way without it; the requests; and how often each way keeps the other setting and how often the one that finds fewer."""
    work, name, ways = a
    files, by = files_of(work, name), {}
    for (_, at), d in files.items():
        by.setdefault(at, []).append(d)
    sets = [set_of(some, ways) for some in by.values()]
    out = {what: changes([(s.user, s.right[what]) for s in sets]) for what in (LISTS if name in BASKETS else LISTS[:1])}
    both = {}
    if name in BASKETS:
        # The share on the setting that each way keeps, against the same without it, and both changes together against neither.
        for j in range(len(ways) + 1):
            x = [(s.user, np.stack([s.right[AUTO][:, :, 0], s.right[AUTO][:, :, j], s.right[SHARE][:, :, 0], s.right[SHARE][:, :, j]], 2)) for s in sets]
            both[j] = changes(x), changes(x, 1)
    kept, worse = (np.concatenate([getattr(s, k) for s in sets]).mean(0) for k in ("kept", "worse"))
    return name, sum(len(s.user) for s in sets), out, both, kept, worse


WITHOUT, AUTO, SHARE = LISTS


def of_small(a):
    """Of the small shops cut from a data set: how many requests teach each, and by list the right items of BASELINE_ALS always and of each way, a mean over the draws [shop, way]."""
    work, name, ways = a
    teach, sums = [], {what: [] for what in LISTS}
    for f in sorted((work / "small" / name).glob("*.npz")):
        d = dict(np.load(f))
        keeps = np.array([[False, *(bool(way(s)) for way in ways.values())] for s in seen_by(d)])
        teach.append(int(d["teach"][0, 0]))
        for k, what in enumerate(LISTS):
            x = d["right"][..., k].astype(int).sum(0)
            sums[what].append(np.where(keeps, x[:, 1, None], x[:, 0, None]).mean(0))
    return name, np.array(teach), {what: np.array(v) for what, v in sums.items()}


def over_sets(some):
    """The mean of the changes of data sets, and of their draws."""
    return als_shops.together_(some)


def over_small(small, what, lo=0, hi=build.LEAST):
    """The change over the shops with lo to hi requests that teach, a mean over the data sets that have more than two of them, and how many shops these are."""
    some = [sums[what][(teach >= lo) & (teach <= hi)] for name, teach, sums in small if what == WITHOUT or name in SMALL_BASKETS]
    some = [x for x in some if len(x) > 2 and x[:, 0].sum()]
    return sum(map(len, some)), over_sets([draws.over_shops(x) for x in some])


LARGE = (*together.CASES, *CATEGORIES, *SHOPS)
LOSS = .005  # the most that a way may lose on the mean of one data set
ALIKE = .003  # between the gains of two ways: nearer, the one with less code wins
WORTH = .02  # the least mean gain over the large sets, since every build pays with a second fit (D199)


def lines_of(large, small, j):
    """What D233's rule reads of way j, 0 being BASELINE_ALS always: {where: (change, its interval's ends)}, the large sets first."""
    out = {(name, what): (c[j], als_shops.ends(d)[j]) for name, _, found, *_ in large for what, (c, d) in found.items() if what != SHARE}
    return out | {(few, what): (c[j], als_shops.ends(d)[j]) for few, (lo, hi) in FEW.items() for what in (WITHOUT, AUTO) for _, (c, d) in [over_small(small, what, lo, hi)]}


def loses(lines):
    """Where a way loses by D233's rule: a mean of -LOSS or less at a large set, or anywhere an interval wholly below 0."""
    return [f"{where}, {what}" for (where, what), (change, (_, high)) in lines.items() if high < 0 or where in LARGE and change <= -LOSS]


def gain_of(large, small, j):
    """A way's gain: the mean of its four mean changes, over the large sets and over the small shops, without own and with "auto". Where nobody buys again "auto" is the list without own."""
    sets = {what: np.mean([found.get(what, found[WITHOUT])[0][j] for _, _, found, *_ in large]) for what in (WITHOUT, AUTO)}
    return float(np.mean([*sets.values(), *(over_small(small, what)[1][0][j] for what in (WITHOUT, AUTO))])), sets[WITHOUT]


def wins(gain, large, lost):
    """The way that D233's rule takes, given by way its gain, its mean over the large sets without own, and where it loses: WAYS has them in the order of their code, and of those with the same code the more careful first."""
    left = [way for way in gain if not lost[way] and large[way] >= WORTH]
    return next((way for way in left if gain[way] >= max(gain[w] for w in left) - ALIKE), None)


def cell(change, ends):
    return ("**{}**" if ends[1] < 0 else "{}").format(als_shops.cell(change, ends))


def choose(work, out):
    asked = [(work, name, WAYS) for name in LARGE]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        large, small = ex.map(of_large, asked), ex.map(of_small, [(work, name, WAYS) for name in together.CASES])
        large, small = list(large), list(small)
    names, text = list(WAYS), []

    def table(what, sets):
        mean = over_sets([found.get(what, found[WITHOUT]) for _, _, found, *_ in large])
        shops, some = over_small(small, what)
        rows = [f"| | the mean of the {len(large)} | small shops | " + " | ".join(name for name, *_ in sets) + " | " + " | ".join(f"small, {few}" for few in FEW) + " |", "|---|" + "---|" * (len(sets) + 4),
                f"| requests | | {shops} shops | " + " | ".join(f"{n:,}" for _, n, *_ in sets) + " | " + " | ".join(f"{over_small(small, what, *span)[0]} shops" for span in FEW.values()) + " |"]
        for j, way in enumerate(names, 1):
            parts = [mean, some, *(found[what] for _, _, found, *_ in sets), *(over_small(small, what, *span)[1] for span in FEW.values())]
            rows.append(f"| {way} | " + " | ".join(cell(c[j], als_shops.ends(d)[j]) for c, d in parts) + " |")
        return rows
    shops = [x for x in large if x[0] in BASKETS]
    text += ["## Without `own`", "", *table(WITHOUT, large), "", '## With `own` "auto"', "", "Elsewhere nobody buys an item again, and the list is the one without `own`, which is in the mean.", "", *table(AUTO, shops), "",
             "## What the builds keep", "", "Of all choices the share that keep the other setting, and the share that keep the one that finds fewer without `own` in the 28 days.", "", "| | " + " | ".join(name for name, *_ in large) + " |", "|---|" + "---|" * len(large),
             *(f"| {way} | " + " | ".join(f"{kept[j]:.0%}, {worse[j]:.0%}" for *_, kept, worse in large) + " |" for j, way in enumerate(names)), ""]
    lines = {way: lines_of(large, small, j) for j, way in enumerate(names, 1)}
    gains = {way: gain_of(large, small, j) for j, way in enumerate(names, 1)}
    lost = {way: loses(x) for way, x in lines.items()}
    won = wins({way: g for way, (g, _) in gains.items()}, {way: m for way, (_, m) in gains.items()}, lost)
    text += ["## What D233's rule makes of it", "", "| way | gain | mean of the large sets, without `own` | loses at |", "|---|---:|---:|---|", *(f"| {way} | {g:+.2%} | {m:+.2%} | {'; '.join(lost[way])} |" for way, (g, m) in gains.items()), "", f"It takes: **{won or 'none'}**.", ""]
    j = names.index(won) + 1 if won else 0
    text += ['## The share of an item\'s customers who bought it again, with `own` "auto"', "", "D214's change alone, on `BASELINE_ALS`; the same beside the way that the rule takes; and both together against neither.", "",
             "| | " + " | ".join(name for name, *_ in shops) + " |", "|---|" + "---|" * len(shops)]
    for title, base, column in (("the share, on `BASELINE_ALS`", 0, 2), (f"the share, beside {won or 'the default'}", 1, 3), (f"{won or 'the default'}, without the share", 0, 1), ("both", 0, 3)):
        text.append(f"| {title} | " + " | ".join(cell(c[column], als_shops.ends(d)[column]) for *_, both, _, _ in shops for c, d in [both[j][base]]) + " |")
    sh.write(out, ["# Ways to leave the default setting of ALS", "", f"`leaving.py choose` at {sh.head()}, by the rule of D233: right items of ten in the 28 days after a build that may leave `BASELINE_ALS` for 64, 0.01, 40, against one that always keeps it, with the 95% interval over {sh.RESAMPLES:,} draws of the customers and with the luck of the draws and of ALS's start once, for small shops over the shops. "
                   "In bold where it lies wholly below 0. The bundles and draws are those of `leaving.py read`. All of these orders have been read before, and the figures flatter.", "", *text])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="When a build should leave its default setting of ALS (D233 and after).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("seen")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=(*SHOPS, *CATEGORIES), default=(*SHOPS, *CATEGORIES))
    s.add_argument("--jobs", type=int, default=3)
    s.add_argument("--stop", action="store_true")
    s = sub.add_parser("read")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=(*together.CASES, *CATEGORIES, *SHOPS), default=(*SHOPS, *together.CASES, *CATEGORIES))
    s.add_argument("--small", action="store_true")
    s.add_argument("--of", type=int, default=16, metavar="N", help="small shops of each case and size at the bundles of either half")
    s.add_argument("--jobs", type=int, default=4)
    s = sub.add_parser("luck")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=(*together.CASES, *CATEGORIES, *SHOPS), default=(*together.CASES, *CATEGORIES, *SHOPS))
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if "data" in a:
        a.data = a.data.resolve()
    if a.step == "luck":
        luck(a.work, a.out, a.set)
    if a.step == "read":
        again.orders_of_sets(a.data, a.work, rankers.REST)
        names = [n for n in a.set if not a.small or n in together.CASES]
        todo = [(name, stem, a.small, a.data, a.work) for name in names for stem in ([f"{m}-{k}" for m in rankers.SIZES for k in range(2 * a.of)] if a.small else [f"{seed}-{at}" for seed, at in bundles(name)])]
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(read, todo))
    if a.step == "seen":
        again.orders_of_sets(a.data, a.work, rankers.REST)
        jobs = [(again.written(a.work, rankers.HERE, name, 1)[0] / "split", seed, a.work / "seen" / name / f"{seed}.npz") for name in SHOPS if name in a.set for seed in again.SEEDS]
        with ProcessPoolExecutor(a.jobs) as ex:
            some = [ex.submit(seen, job) for job in jobs]
            for done in ex.map(splits, [(a.data, a.work, c) for c in CATEGORIES if c in a.set]):
                some += [ex.submit(seen, job) for job in done]
            for f in some:
                f.result()
        if not a.stop:
            seen_table(a.work, a.out, a.set)
