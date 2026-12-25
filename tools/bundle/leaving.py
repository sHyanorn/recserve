"""When a build should leave its default setting of ALS (docs/DECISIONS.md,
D233 and after).

usage: leaving.py seen DATA WORK OUT [--set NAME...] [--jobs N] [--stop]
       leaving.py read DATA WORK [--set NAME...] [--small] [--of N] [--jobs N]
       leaving.py luck WORK OUT [--set NAME...]
       leaving.py choose WORK OUT
       leaving.py shape DATA WORK OUT --counts TSV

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
says how far builds of the same orders lie apart, and choose what each way to
leave the default finds, by the rule of D233. shape says whether a shop's own
number tells which setting suits it, with the counts of D223 in TSV.
"""

import argparse
import contextlib
import csv
import functools
import hashlib
import itertools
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
import scipy.stats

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


def strangers(data, work, name, k):
    """Of the customers whom D164's run asked for in the 28 days of a category's bundle, who all had an event in the year before: how many have none of an item that the bundle knows, and the right ones of the ten best sellers that they get."""
    if name in SHOPS:
        return 0, 0
    rows, first, starts, had = ba.of_category(data, name)
    b, _ = made_of(name, f"1-{k}", False, data, work)
    asked = [r for r, h in zip(rows[first:], had) if h and b.T <= r[2] < b.T + ba.SPAN]
    lost = [(i, ts) for u, i, ts in asked if not len(b.history(u, ts)[0])]
    return len(lost), sum(b.ix.get(i) in list(b.sources(ts).popular)[: build.RANKED] for i, ts in lost)


def served(data, work, names):
    """Rows of the right items that D164's gateways showed with a bundle, and those of the first draw of its replay with the same setting, which have to be the same but for the strangers."""
    rows, lost = [], functools.cache(lambda name, k: strangers(data, work, name, k))
    for (name, k, seed), said in reported().items():
        at = 1 if name in SHOPS else int(k)
        path = kept_at(work, name, f"{seed}-{at}", False)
        if name not in names or not path.exists():
            continue
        d = np.load(path)
        right, (n_lost, best) = d["right"][:, 0].astype(int).sum(0), lost(name, at)  # [setting, list]
        for side in ("e0b7800", "1baf05a"):
            n = [i for i, (als, _) in enumerate(build.TRIED) if said[side]["ALS: factors, regularization, alpha"] == "{factors}, {regularization}, {alpha:g}".format(**als)][0]
            if side == "1baf05a" and not n:
                continue  # the same bundle
            theirs = [int(x) for x in (said[side]["right, without own"], said[side]["right, own auto (shops alone)"]) if x]
            if int(said[side]["requests"]) != len(d["user"]) + n_lost or theirs != [int(x) + best for x in right[n, : len(theirs)]]:
                sys.exit(f"{name} {k}: the replay shows other right items than the gateway")
            rows.append(f"| {name} | {k if name in CATEGORIES else ''} | {seed} | {'the other' if n else 'the default'} | {int(said[side]['requests']):,} | {n_lost} | {best} | " + " | ".join(f"{x:,} | {right[n, j]:,}" if x is not None else " | " for j, x in enumerate([*theirs, None][:2])) + " |")
    return rows


def seen_table(data, work, out, names):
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
                   "## The replay against the gateways", "", "Right items among ten in the 28 days that the bundles of D164's run showed through their gateways, and those that the first draw of the replay counts. A customer who never had an item that the bundle knows gets the best sellers from either setting; the replay leaves them out, and the two differ by the right ones among these alone, or this table would not be written.", "",
                   "| data | bundle | seed | setting | requests | of them get the best sellers | right among these | without `own`, the gateway | the replay | with `\"auto\"`, the gateway | the replay |", "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|", *served(data, work, names)])


# Builds replayed, on either setting


FEATURES, HERE = draws.FEATURES, rankers.HERE
LISTS = ("without own", "own auto", "own auto, with the share")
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
    """Of a data set: the seed of ALS and the number of each bundle. Five seeds for each, so that the luck of ALS's start can be told from that of the draws, and eight for the 28 days of X5 and Ta-Feng that D164 asked for. Of the seven sets every bundle; of D164's categories the first and the seventh, since each takes a quarter of an hour."""
    if name in SHOPS:
        return [(seed, at) for at, n in ((1, 8), (0, 5)) for seed in range(1, n + 1)]
    return [(seed, at) for at in ((0, 6) if name in CATEGORIES else range(als_shops.STARTS[name])) for seed in range(1, 6)]


DRAWS = 3  # of all but ALS's start, for each bundle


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


def kept_at(work, name, stem, small, step=""):
    return work / (step + ("small" if small else "sets")) / name / f"{stem}.npz"


def draw_of(could, asked, generals):
    """What a build with build.SEED makes of a draw: with either setting the requests that teach, the lessons, their scores by rankers that learned from other customers, and own.npy's weights without D214's share and with it."""
    out = []
    for (queries, lessons), general in zip(asked, generals):
        teach, looked = drawn(could, queries, lessons)
        scores = build.unseen_scores(looked, FEATURES, len(teach) >= build.LEAST, general)
        out.append((teach, looked, scores, [build.own_weights([(*q[:-2], q[-2][:, :width], q[-1]) for q in looked], scores) for width in (FEATURES + 1, FEATURES + 2)]))
    return zip(*out)


def in_time(b, name, stem):
    if not b.train[-1][2] < min(t for *_, t in b.valid) <= max(t for *_, t in b.valid) < b.T <= min(t for _, t, _ in b.requests):
        sys.exit(f"{name} {stem}: the vectors have seen what teaches the ranker, or it learns from what it is asked")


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
    in_time(b, name, stem)
    could, asked = lessons_of(b, whole)
    if small and len(asked[0][0]) >= build.LEAST:  # as the data sets themselves
        return
    read_, taught = time.time() - began, []
    for k in range(DRAWS):
        build.SEED = seed + NEXT * k
        queries, looked, scores, owns = draw_of(could, asked, generals)
        teach, graphs = [len(q) for q in queries], [build.train_ranker(q, FEATURES, len(q) >= build.LEAST, general)[0] for q, general in zip(queries, generals)]
        right = right_of(looked, scores)
        if [*right.sum(0)] != build.most_right(looked, scores)[2]:
            sys.exit(f"{name} {stem}: the customers' right items are not those that a build counts")
        plain = right_of(looked, [[q[3] for q in part] for part in looked])
        taught.append((teach, right, plain, graphs, owns, hashlib.sha256(b"".join(s.tobytes() for part in scores for s in part)).hexdigest()))
    if not small and len({t[-1] for t in taught}) < len(taught):
        sys.exit(f"{name} {stem}: two draws of the choice are the same")
    del asked, queries, looked, scores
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


def auto_of(lessons, scores, own):
    """The right ones of the ten items that each customer who chooses gets with "auto": the ten best by the scores of the ranker that has not seen them and their own items by the weights own, or without them if own is None. As right_lists has it, an own item comes first of equals."""
    out = []
    for (_, y, ids, _, _, own_x, own_y), s in zip(lessons, scores):
        top = np.lexsort((ids, -s))[: build.RANKED]
        right, s = y[top], s[top]
        if own is not None:
            right, s = np.concatenate([own_y, right]), np.concatenate([build.own_scores(own, own_x[:, : len(own) - 1]), s])
        out.append(int(right[np.argsort(-s, kind="stable")[: build.RANKED]].sum()))
    return out


def shown(a):
    """Of a bundle or small shop that read has replayed: in each draw the right items that a build would show the customers who choose with "auto", without D214's share and with it [customer, setting, 2]. The draws have to be those of read, by the right items without own and by own.npy's weights."""
    name, stem, small, data, work = a
    was, out = kept_at(work, name, stem, small), kept_at(work, name, stem, small, "auto-")
    if out.exists() or not was.exists():
        return
    began, d, (first, second), auto = time.time(), loaded(was), map(int, stem.split("-")), []
    build.SEED = seed = second // 2 + 1 if small else first
    b, generals = made_of(name, stem, small, data, work)
    in_time(b, name, stem)
    could, asked = lessons_of(b, True)
    for k, chose in enumerate(np.split(d["chose"], np.cumsum(d["customers"])[:-1])):
        build.SEED = seed + NEXT * k
        _, looked, scores, owns = draw_of(could, asked, generals)
        weights = np.array([np.zeros(FEATURES + 3) if of[1] is None else of[1] for of in owns], np.float32)
        if not np.array_equal(right_of(looked, scores), chose) or not np.array_equal(weights, d["own"][k]):
            sys.exit(f"{name} {stem}: this is not the draw that was read")
        n = min(map(len, looked))
        auto.append(np.array([[auto_of(some[:n], by, own) for own in of] for some, by, of in zip(looked, scores, owns)]).transpose(2, 0, 1))
    together.save(out, auto=np.concatenate(auto).astype(np.int8))
    if not small or stem.endswith("-0"):
        print(name, stem, "leads with auto and the share", ", ".join(f"{(x[:, 1, 1] - x[:, 0, 1]).sum():+d} of {x[:, 0, 1].sum()}" for x in auto), f"{time.time() - began:.0f} s", flush=True)


# Where the lead of a build comes from


def leads_of(d):
    """Of a bundle's draws: the lead of the other setting, its standard error over the customers, and the right items of the default."""
    out = []
    for right in np.split(d["chose"].astype(int), np.cumsum(d["customers"])[:-1]):
        lead = right[:, 1] - right[:, 0]
        out.append((lead.sum(), error(lead), right[:, 0].sum()))
    return np.array(out, float)


def parts_of(x):
    """Of figures [seed of ALS, draw]: the mean, the standard deviation over the draws of one seed, that over the seeds once what the draws make of it is taken off, and that between any two builds."""
    draw, seeds = x.var(1, ddof=1).mean(), x.mean(1).var(ddof=1)
    start = max(0., seeds - draw / x.shape[1])
    return x.mean(), math.sqrt(draw), math.sqrt(start), math.sqrt(draw + start)


def luck_of(a):
    """Of the bundles of the same orders, by their time: the requests that teach, parts_of of the lead as a share of the default's right items, its standard error over the customers, the least and the largest of these leads, and by setting and list parts_of of the right items of the 28 days, the standard deviations as shares of the mean."""
    work, name = a
    by, out = {}, []
    for (_, at), d in files_of(work, name).items():
        by.setdefault(at, []).append(d)
    for some in by.values():
        leads = np.array([leads_of(d) for d in some])  # [seed, draw, (lead, error, right)]
        share, found = leads[:, :, 0] / leads[:, :, 2], np.array([d["right"].sum(0, dtype=float) for d in some])  # [seed, draw, setting, list]
        parts = {}
        for n in range(2):
            for k, what in enumerate(LISTS[:2] if name in BASKETS else LISTS[:1]):
                mean, *apart = parts_of(found[:, :, n, k])
                parts[what, n] = [v / mean for v in apart]
        gain = {what: parts_of(found[:, :, 1, k] / found[:, :, 0, k].mean() - 1)[0] for k, what in enumerate(LISTS[:2])}
        out.append((np.mean([d["teach"][:, 0].mean() for d in some]), leads[:, :, 2].mean(), parts_of(share), (leads[:, :, 1] / leads[:, :, 2]).mean(), (share.min(), share.max()), parts, gain))
    return name, out


def loaded(path):
    """What read kept of a bundle, its first DRAWS draws, and what shown kept beside it, if there is something."""
    d, auto = dict(np.load(path)), path.parents[1].with_name("auto-" + path.parents[1].name) / path.parent.name / path.name
    if auto.exists():
        d |= np.load(auto)
    return d | {"right": d["right"][:, :DRAWS], "teach": d["teach"][:DRAWS], "customers": d["customers"][:DRAWS], "chose": d["chose"][: d["customers"][:DRAWS].sum()], "plain": d["plain"][: d["customers"][:DRAWS].sum()]}


def files_of(work, name):
    """What read kept of a data set's bundles, all of them or the run ends."""
    return {(seed, at): loaded(kept_at(work, name, f"{seed}-{at}", False)) for seed, at in bundles(name)}


def root(values):
    return math.sqrt(np.mean(np.square(values)))


def luck(work, out, names):
    """How far builds of the same orders lie apart, in the lead that they see and in what they find on either setting."""
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        some = dict(ex.map(luck_of, [(work, name) for name in names]))
    seen, found, asked = [], [], [name for name in names if name in D164S]
    for name, of in some.items():
        teach, right, lead, error_, ends, parts, gain = zip(*of)
        seen.append(f"| {name} | {len(of)}; {len(bundles(name)) // len(of)}; {DRAWS} | {np.mean(teach):,.0f} | {np.mean(right):,.0f} | {np.mean([x[0] for x in lead]):+.1%} | {min(x for x, _ in ends):+.1%} to {max(x for _, x in ends):+.1%} | {root(error_):.1%} | " + " | ".join(f"{root([x[k] for x in lead]):.1%}" for k in (1, 2)) + f" | **{root([x[3] for x in lead]):.1%}** |")
        for what in parts[0]:
            if what[1] == 0:
                found.append(f"| {name} | {what[0]} | {np.mean([g[what[0]] for g in gain]):+.1%} | " + " | ".join(f"{root([p[what[0], n][k] for p in parts]):.2%}" for n in range(2) for k in (0, 1)) + " |")
    between = {name: root([x[2][3] for x in of]) for name, of in some.items()}
    sh.write(out, ["# What the luck of a build moves", "", f"`leaving.py luck` at {sh.head()}, on the bundles that `leaving.py read` replays. For the same orders there are several seeds of ALS, which decide where it starts, and for each the draws of a ranker: which customers are asked, which half of them teaches which ranker, the 100 others of a request, and LightGBM's seeds. "
                   "Every standard deviation is a root of the mean of the squares over the times of a data set. That over the starts is what lies between the means of the seeds, less what their draws make of it. Nothing here compares ways to choose.", "",
                   "## The lead that a build sees", "", "How many more right items the other setting, 64, 0.01, 40, shows the customers of the newest orders, as a share of the default's. The standard error is the build's own, over the customers.", "",
                   "| data | times; seeds; draws | requests that teach | right with the default | mean lead | least to largest | standard error | over the draws | over the starts | between two builds |", "|---|---|---:|---:|---:|---|---:|---:|---:|---:|", *seen, "",
                   *([f"Between two builds of D164's sets, the root of the mean of the squares over {', '.join(asked)}: **{root([between[n] for n in asked]):.2%}**.", ""] if asked else []),
                   "## The right items of the 28 days after", "", "What a build on either setting finds, and how far its right items lie apart, as a share of their mean.", "",
                   "| data | asked | the other setting always, against the default | default, over the draws | over the starts | the other setting, over the draws | over the starts |", "|---|---|---:|---:|---:|---:|---:|", *found])


# What the ways to choose find


class Way(NamedTuple):
    """How a build chooses, as leads.py of D223 has it: it leaves the default if the other setting leads by more than so many standard errors, which are over the customers or hold the luck of the build beside them, and by such a share at least of the default's right items, and if so many requests at least teach the default's ranker."""

    errors: float = 0
    share: float = 0
    luck: float = 0  # of the default's right items
    least: int = 0
    mean: bool = False  # the lead is a mean over DRAWS draws, for which a build teaches as many times the rankers that choose

    def __call__(self, s):
        if self.share < 0:  # always, also where the default shows nothing right
            return True
        return s.lead > self.errors * math.hypot(s.error, self.luck * s.right) and s.lead >= self.share * s.right and s.teach >= self.least


LUCK = .014  # the standard deviation of the lead between builds of the same orders, as a share of the default's right items (bench-results/als/leaving-luck.md)
FROM = 30  # requests
ERRORS_WITH_LUCK = ("1 standard error with the luck", "2 standard errors with the luck")
LEADS = {"any lead": Way(), **{f"{p}%": Way(share=p / 100) for p in (2, 3, 5)}, **{f"{c} standard error{'s' if c > 1 else ''}": Way(c) for c in (1, 2, 3)}, "2 standard errors and 3%": Way(2, .03),
         **{name: Way(c, luck=LUCK) for c, name in enumerate(ERRORS_WITH_LUCK, 1)}}
WAYS = {name + more: way._replace(least=least) for name, way in LEADS.items() for more, least in (("", 0), (f", from {FROM} requests", FROM))}
# In no part of the rule: every build on the other setting, and leads that are a mean over several draws.
SHOWN = ("2%", "3%", *ERRORS_WITH_LUCK)  # whose bundles are named one by one, and which are set beside D214's share
BESIDE = {"always the other": Way(share=-math.inf), **{f"{p}%, a mean of {DRAWS} draws": Way(share=p / 100, mean=True) for p in (2, 3)}}
# D223's list, and what lies a step to either side of each on it. Any lead is out there, by uci.
LIST = {"2%": ("any lead", "3%"), "3%": ("2%", "5%"), "1 standard error": ("any lead", "2 standard errors"), "5%": ("3%",), "2 standard errors": ("1 standard error", "3 standard errors"), "2 standard errors and 3%": ("1 standard error", "3 standard errors"), "3 standard errors": ("2 standard errors",)}
OUT = ("any lead",)


class Seen(NamedTuple):
    """What a build knows when it chooses: how many more right items the other setting shows, the standard error of that over the customers, the right items of the default, and how many requests teach the default's ranker. With what shown kept also the same of the lists with "auto" and D214's share, and whether anybody who chooses bought an item again."""

    lead: float
    error: float
    right: float
    teach: int
    auto: "Seen | None" = None
    again: bool = False


def seen_by(d):
    """A Seen for each draw of a bundle."""
    some = [Seen(*x, int(t)) for x, t in zip(leads_of(d), d["teach"][:, 0])]
    if "auto" in d:
        some = [s._replace(auto=Seen(*x, s.teach), again=bool(own.any())) for s, x, own in zip(some, leads_of(d | {"chose": d["auto"][:, :, 1]}), d["own"][:, 0])]
    return some


def keeps_of(d, ways):
    """Whether each draw of a bundle keeps the other setting, first BASELINE_ALS always, which never does [draw, way]."""
    some = seen_by(d)
    mean = Seen(*np.mean([s[:4] for s in some], 0))
    return np.array([[False, *(bool(way(mean if way.mean else s)) for way in ways.values())] for s in some])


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
        keeps = keeps_of(d, ways)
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


def sets_of(work, name, ways):
    by = {}
    for (_, at), d in files_of(work, name).items():
        by.setdefault(at, []).append(d)
    return [set_of(some, ways) for some in by.values()]


def of_large(a):
    """Of a data set: its requests, by list the changes of the ways and their draws, against BASELINE_ALS always, and how often each way keeps the other setting and how often the one that finds fewer."""
    work, name, ways = a
    sets = sets_of(work, name, ways)
    out = {what: changes([(s.user, s.right[what]) for s in sets]) for what in (LISTS if name in BASKETS else LISTS[:1])}
    return name, sum(len(s.user) for s in sets), out, *(np.concatenate([getattr(s, k) for s in sets]).mean(0) for k in ("kept", "worse"))


def of_share(a):
    """Of a data set with "auto": the change of D214's share alone, and for each way those of the way alone, of both together and of the share beside the way, the last against the way alone."""
    work, name, ways = a
    sets = sets_of(work, name, ways)
    x = [(s.user, np.concatenate([s.right[AUTO], s.right[SHARE]], 2)) for s in sets]
    n, (change, drawn_) = len(ways) + 1, changes(x)
    out = {None: (change[n], drawn_[:, n])}
    for j, way in enumerate(ways, 1):
        (beside,), draw = (v[..., n + j : n + j + 1] for v in changes(x, j))
        out[way] = ((change[j], drawn_[:, j]), (change[n + j], drawn_[:, n + j]), (beside, draw[:, 0]))
    return out


WITHOUT, AUTO, SHARE = LISTS


def of_small(a):
    """Of the small shops cut from a data set: how many requests teach each, and by list the right items of BASELINE_ALS always and of each way, a mean over the draws [shop, way]."""
    work, name, ways = a
    teach, sums = [], {what: [] for what in LISTS}
    for f in sorted((work / "small" / name).glob("*.npz")):
        d = loaded(f)
        keeps = keeps_of(d, ways)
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


D164S = (*SHOPS, *CATEGORIES)
LARGE = (*D164S, *SMALL_BASKETS)
LOSS = .005  # what a way may lose on the mean of one data set, and stay on the list


def left(work, ways):
    """Rows of how many draws of each bundle of X5 and Ta-Feng leave the default, a column for each seed of ALS."""
    names = [name for name in LARGE if name in SHOPS]
    seeds = sorted({seed for name in names for seed, _ in bundles(name)})
    rows = ["| a lead of | data | the 28 days | " + " | ".join(f"seed {seed}" for seed in seeds) + " |", "|---|---|---|" + "---:|" * len(seeds)]
    for name, (title, way) in itertools.product(names, ways.items()):
        files = files_of(work, name)
        for at in sorted({at for _, at in files}, reverse=True):
            of = {seed: keeps_of(d, {"": way})[:, 1] for (seed, k), d in files.items() if k == at}
            rows.append(f"| {title} | {name} | {'the last' if at else 'those before'} | " + " | ".join(f"{of[seed].sum()} of {len(of[seed])}{', the build too' if of[seed][0] else ''}" if seed in of else "" for seed in seeds) + " |")
    return rows


def lines_of(large, small, j):
    """What D233's rule reads of way j, 0 being BASELINE_ALS always: {where: (change, its interval's ends)}. Without own D164's four sets and their mean, since D223 has the seven, and with "auto" the shops, their mean and the small shops cut from three of them."""
    found = {(name, what): f[what] for name, _, f, *_ in large for what in ((WITHOUT, AUTO) if name in SHOPS else (WITHOUT,) if name in CATEGORIES else (AUTO,))}
    found |= {("the mean", what): over_sets([f for (_, w), f in found.items() if w == what]) for what in (WITHOUT, AUTO)}
    found["the small shops", AUTO] = over_small(small, AUTO)[1]
    return {where: (c[j], als_shops.ends(d)[j]) for where, (c, d) in found.items()}


def loses(lines):
    """Where a way certainly loses."""
    return [f"{where}, {what}" for (where, what), (_, (_, high)) in lines.items() if high < 0]


def wins(lines, order=LIST, out=OUT):
    """The first lead of an order, D223's list if no other is given, that certainly loses nowhere, here or there, as those a step to either side do not, and that loses LOSS on the mean at no data set, given lines_of of each way."""
    out = {*out, *(lead for lead in LEADS if lead in lines and loses(lines[lead]))}
    return next((lead for lead, beside in order.items() if not out & {lead, *beside} and min(change for change, _ in lines[lead].values()) > -LOSS), None)


def cell(change, ends):
    return ("**{}**" if ends[1] < 0 else "{}").format(als_shops.cell(change, ends))


def choose(work, out):
    ways = WAYS | BESIDE
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        large, small = ex.map(of_large, [(work, name, ways) for name in LARGE]), ex.map(of_small, [(work, name, ways) for name in SMALL_BASKETS])
        large, small, names = list(large), list(small), list(ways)
        by = {way: lines_of(large, small, j) for j, way in enumerate(names, 1)}
        limit = f", from {FROM} requests"
        won, without_limit = wins({lead: by[lead + limit] for lead in LEADS}), wins(by)
        shops, shown = [name for name in LARGE if name in BASKETS], {way: ways[way] for way in dict.fromkeys(([won] if won else []) + [*SHOWN, "always the other"])}
        shares = list(ex.map(of_share, [(work, name, shown) for name in shops]))

    def rows(heads, cells):
        return ["| a build leaves the default for a lead of | " + " | ".join(heads) + " |", "|---|" + "---|" * len(heads), *(f"| {way} | " + " | ".join(cells(j, way)) + " |" for j, way in enumerate(names))]
    lines = {what: [where for where, w in by[names[0]] if w == what] for what in (WITHOUT, AUTO)}
    beside = {name: found[WITHOUT] for name, _, found, *_ in large if name not in D164S}
    few = {title: over_small(small, AUTO, *span) for title, span in FEW.items()}

    def without(j, way):
        return [cell(*by[way][where, WITHOUT]) for where in lines[WITHOUT]] + [cell(c[j + 1], als_shops.ends(d)[j + 1]) for c, d in beside.values()]

    def auto(j, way):
        return [cell(*by[way][where, AUTO]) for where in lines[AUTO]] + [cell(c[j + 1], als_shops.ends(d)[j + 1]) for _, (c, d) in few.values()]
    text = ["## Without `own`", "", "D164's four sets and their mean are in the rule. The three shops beside them are in D223's.", "", *rows([*lines[WITHOUT], *beside], without), "",
            '## With `own` "auto"', "", f"Where nobody buys again the list is the one without `own`. The small shops are cut from {', '.join(SMALL_BASKETS)}, {over_small(small, AUTO)[0]} of them with fewer than {build.LEAST} requests that teach, {' and '.join(f'{n} where {title}' for title, (n, _) in few.items())}, which are beside the rule.", "", *rows([*lines[AUTO], *(f"small shops, {title}" for title in few)], auto), "",
            "## What the builds keep", "", "Of all choices the share that keep the other setting, and the share that keep the one that finds fewer without `own` in the 28 days.", "", *rows([name for name, *_ in large], lambda j, _: [f"{kept[j]:.0%}, {worse[j]:.0%}" for *_, kept, worse in large]), "",
            "## What D233's rule makes of it", "", *(f"- {way}: certainly loses at {'; '.join(lost)}" for way in WAYS if (lost := loses(by[way]))), *(f"- {way}: {change:+.2%} on the mean at {where}, {what}" for way in LIST for (where, what), (change, _) in by[way].items() if change <= -LOSS), f"- It takes, of the leads with the limit of {FROM} requests, which point 3 puts there: **{won or 'none'}**; of those without it: {without_limit or 'none'}",
            *(f"- {way}{limit}: {'out' if loses(by[way + limit]) else 'certainly loses nowhere'}, and {by[way + limit]['the mean', WITHOUT][0] - (by[won + limit]['the mean', WITHOUT][0] if won else 0):+.1%} on the mean of D164's four sets against {won or 'the default, which is what the list leaves'}" for way in ERRORS_WITH_LUCK), "",
            "## Which bundles of X5 and Ta-Feng leave the default", "", "How many of a bundle's draws keep the other setting. The build is the first draw.", "", *left(work, {way: ways[way] for way in shown if way in WAYS}), "",
            '## The share of an item\'s customers who bought it again, with `own` "auto"', "", "D214's change alone, on `BASELINE_ALS`; and for some ways to choose the way alone, both together, each against neither, and what the share adds beside the way.", "", "| | " + " | ".join(shops) + " |", "|---|" + "---|" * len(shops),
            "| the share alone | " + " | ".join(cell(c, als_shops.ends(d[:, None])[0]) for of in shares for c, d in [of[None]]) + " |"]
    for way in shown:
        text += [f"| {way}: {title} | " + " | ".join(cell(c, als_shops.ends(d[:, None])[0]) for of in shares for c, d in [of[way][k]]) + " |" for k, title in enumerate(("alone", "both", "what the share adds"))]
    sh.write(out, ["# The lead for which a build leaves the default setting of ALS: D164's four sets, and lists with `own` \"auto\"", "", f"`leaving.py choose` at {sh.head()}, by the rule of D233: right items of ten in the 28 days after a build that may leave `BASELINE_ALS` for 64, 0.01, 40, against one that always keeps it, with the 95% interval over {sh.RESAMPLES:,} draws of the customers and with the luck of ALS's start and of the draws once, for small shops over the shops. "
                   f"In bold where it lies wholly below 0. {len(bundles(SHOPS[0]))} bundles of each of X5 and Ta-Feng, {len(bundles(CATEGORIES[0]))} of each category, {', '.join(f'{len(bundles(name))} of {name}' for name in SMALL_BASKETS)}, each with {DRAWS} draws. All of these orders have been read before, and the figures flatter.", "", *text])


# Ways that know what the lists with "auto" show (D235)


class Both(NamedTuple):
    """The other setting has to lead by a Way on either list, without own and with "auto" and D214's share. Where nobody buys again they are one."""

    way: Way
    mean = False

    def __call__(self, s):
        return self.way(s) and self.way(s.auto or s)


class Never(NamedTuple):
    """Only a build of whose newest orders "auto" learns nothing, since nobody there bought an item again, tries the other setting."""

    way: Way
    mean = False

    def __call__(self, s):
        return not s.again and self.way(s)


HOW = {"both lists": Both, "nobody buys again": Never}
# D223's list, and the errors with the luck where their means on its seven sets put them by its rule.
ORDER = {**{lead: LIST[lead] for lead in ("2%", "3%", "1 standard error", "5%")}, ERRORS_WITH_LUCK[0]: ("any lead", ERRORS_WITH_LUCK[1]), **{lead: LIST[lead] for lead in ("2 standard errors", "2 standard errors and 3%")},
         ERRORS_WITH_LUCK[1]: ERRORS_WITH_LUCK[:1], "3 standard errors": LIST["3 standard errors"]}
COUNTED = .014  # the luck in the error that D223 has counted on the seven sets with 1 and with 2 standard errors
MORE = .003  # what the lists with "auto" have to bring over the simpler way


def places_of(large, small, j):
    """What D235's rule reads of way j, as lines_of: every set without own, those whose customers buy again with "auto" and the share, the means of D164's four sets and of these, and the small shops on either list."""
    found = {(name, what): f[what] for name, _, f, *_ in large for what in f if what != AUTO}
    found |= {("the mean of D164's", WITHOUT): over_sets([found[name, WITHOUT] for name in D164S]), **{("the mean of those who buy again", what): over_sets([found[name, what] for name in LARGE if name in BASKETS]) for what in (WITHOUT, SHARE)}}
    found |= {("the small shops", what): over_small([(name, *x) for name, *x in small if name in SMALL_BASKETS], what)[1] for what in (WITHOUT, SHARE)}
    return {where: (c[j], als_shops.ends(d)[j]) for where, (c, d) in found.items()}


def taken(by):
    """The way that D235 takes, (how, lead), given places_of of each: the first lead of ORDER that holds with both lists if it brings MORE than the simpler way with the lead that this takes, on the mean of the shops who buy again on either list, or else the simpler way, and None if neither holds."""
    won = {how: wins(by[how], ORDER, ()) for how in HOW}
    both, never = ((how, won[how]) if won[how] else None for how in HOW)
    if both and never and max(by[both[0]][both[1]][where][0] - by[never[0]][never[1]][where][0] for where in by[both[0]][both[1]] if where[0] == "the mean of those who buy again") < MORE:
        return never
    return both or never


def settle(work, out):
    """The table of D235."""
    leads = {lead: way._replace(least=FROM, luck=COUNTED if way.luck else 0) for lead, way in LEADS.items()}
    ways = {(how, lead): make(way) for how, make in {**HOW, "one list, as D233": lambda way: way}.items() for lead, way in leads.items()} | {("always the other", ""): BESIDE["always the other"]}
    if lacks := [f"{name} {seed}-{at}" for name in LARGE if name in BASKETS for seed, at in bundles(name) if not kept_at(work, name, f"{seed}-{at}", False, "auto-").exists()] + [str(f) for name in SMALL_BASKETS for f in (work / "small" / name).glob("*.npz") if not kept_at(work, name, f.stem, True, "auto-").exists()]:
        sys.exit(f"nothing is known of the lists with auto of {', '.join(lacks)}")
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        large, small = ex.map(of_large, [(work, name, ways) for name in LARGE]), ex.map(of_small, [(work, name, ways) for name in SMALL_BASKETS])
        large, small = list(large), list(small)
        by = {way: places_of(large, small, j) for j, way in enumerate(ways, 1)}
    of = {how: {lead: by[how, lead] for lead in LEADS} for how in HOW}
    won, last = taken(of), [name for name in LARGE if name in SHOPS]
    beside = {name: found[AUTO] for name, _, found, *_ in large if AUTO in found}

    def rows(heads, cells):
        return ["| what has to lead | by more than | " + " | ".join(heads) + " |", "|---|---|" + "---|" * len(heads), *(f"| {how} | {lead} | " + " | ".join(cells(j, (how, lead))) + " |" for j, (how, lead) in enumerate(ways, 1))]
    text = []
    for what, title in ((WITHOUT, "Without `own`"), (SHARE, '`own` "auto" with the share of D214')):
        places = [where for where in by[next(iter(ways))] if where[1] == what]
        text += [f"## {title}", "", *rows([where for where, _ in places], lambda _, way: [cell(*by[way][where]) for where in places]), ""]
    text += ['## `own` "auto" without the share, beside the rule', "", *rows(beside, lambda j, _: [cell(c[j], als_shops.ends(d)[j]) for c, d in beside.values()]), "",
             "## What the builds keep", "", "Of all choices the share that keep the other setting, and the share that keep the one that finds fewer without `own` in the 28 days.", "", *rows([name for name, *_ in large], lambda j, _: [f"{kept[j - 1]:.0%}, {worse[j - 1]:.0%}" for *_, kept, worse in large]), "",
             "## What D235's rule makes of it", ""]
    for how in HOW:
        text += [*(f"- {how}, {lead}: certainly loses at {'; '.join(lost)}" for lead in LEADS if (lost := loses(of[how][lead]))), *(f"- {how}, {lead}: {change:+.2%} on the mean at {where}, {what}" for lead in ORDER for (where, what), (change, _) in of[how][lead].items() if change <= -LOSS), f"- {how}: the first lead that holds is {wins(of[how], ORDER, ()) or 'none'}"]
    text += [f"- It takes: **{', '.join(won) if won else 'none'}**{', which is for later and not for 0.6.0' if won and won[0] == 'nobody buys again' else ''}", "", f"## Which bundles of {' and '.join(last)} leave the default", "", "How many of a bundle's draws keep the other setting. The build is the first draw.", "",
             *left(work, {f"{lead}, {how}": ways[how, lead] for how, lead in dict.fromkeys(([won] if won else []) + [("both lists", "2%"), ("both lists", "3%")])})]
    n = {name: len({at for _, at in bundles(name)}) for name in LARGE}
    sh.write(out, ["# A build that leaves the default setting of ALS only if the lists with `own` \"auto\" gain too", "", f"`leaving.py settle` at {sh.head()}, by the rule of D235: right items of ten in the 28 days after a build that may leave `BASELINE_ALS` for 64, 0.01, 40, against one that always keeps it, with the 95% interval over {sh.RESAMPLES:,} draws of the customers and with the luck of ALS's start and of the draws once, for small shops over the shops. In bold where it lies wholly below 0. "
                   f"Every lead asks for {FROM} requests that teach, and the luck in an error is {COUNTED:.1%}. The bundles are those of D233, {', '.join(f'{k} of {name}' for name, k in n.items())}, and {over_small(small, SHARE)[0]} small shops. Where nobody buys again the lists are one, and the four categories of the seven sets have the figures of [D223](leads-wider.md). All of these orders have been read before, and the figures flatter.", "", *text])


# What a build could know sooner

STOPS = (0, -.02, -.05)  # the lead by the order of the vectors alone at which a build would teach the other setting no rankers


def plain_of(d):
    """Of a bundle's draws: the lead of the other setting as a share of the default's right items, by the rankers and by the order in which the vectors give the candidates, which needs no ranker [draw, 2]."""
    cuts = np.cumsum(d["customers"])[:-1]
    by, plain = (np.array([x.sum(0) for x in np.split(d[k].astype(float), cuts)]) for k in ("chose", "plain"))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.stack([x[:, 1] / x[:, 0] - 1 for x in (by, plain)], 1)


def stops(leads, keeps):
    """For each of STOPS the share of choices that stop there, and of those how many would have kept the other setting, of leads [choice, 2] as plain_of has them."""
    return [((leads[:, 1] <= at).mean(), int((keeps & (leads[:, 1] <= at)).sum())) for at in STOPS]


def sooner_of(a):
    """Of a data set's builds, or its small shops: plain_of of each choice, and whether the way keeps the other setting."""
    work, name, small, way = a
    some = [dict(np.load(f)) for f in sorted((work / "small" / name).glob("*.npz"))] if small else files_of(work, name).values()
    some = [d for d in some if not small or d["teach"][0, 0] >= FROM]
    leads, keeps = np.concatenate([plain_of(d) for d in some]), np.concatenate([keeps_of(d, {"": way})[:, 1] for d in some])
    known = np.isfinite(leads).all(1)
    return leads[known], keeps[known]


def sooner(work, out, name):
    """Whether the order of the vectors alone says that a build will not leave the default."""
    rows = []
    for small, names in ((False, LARGE), (True, SMALL_BASKETS)):
        for data in names:
            leads, keeps = sooner_of((work, data, small, WAYS[name]))
            rows.append(f"| {data}{', small shops' if small else ''} | {len(leads)} | {leads[:, 1].mean():+.1%} | {leads[:, 0].mean():+.1%} | {scipy.stats.spearmanr(*leads.T)[0]:+.2f} | {keeps.sum()} | " + " | ".join(f"{share:.0%}, {lost}" for share, lost in stops(leads, keeps)) + " |")
    sh.write(out, ["# Does the order of the vectors alone say that the other setting will not win?", "", f"`leaving.py sooner` at {sh.head()}, on the builds that `leaving.py read` replays, small shops from {FROM} requests that teach. The candidates of the customers who choose stand in the order in which the vectors give them, before any ranker, and right are those among the first ten. A build that saw the other setting far enough behind there would teach it no rankers, but it has fitted its vectors by then. "
                   f"Beside each stop are the share of the choices that would end there, and how many of these leave the default by the rankers, for \"{name}\".", "",
                   "| data | choices | mean lead by the vectors | by the rankers | rank correlation of the two | choices that leave | " + " | ".join(f"stop at {at:+.0%}" if at else "stop at 0" for at in STOPS) + " |", "|---|---:|---:|---:|---:|---:|" + "---:|" * len(STOPS), *rows])


# What a shop itself says of the setting that suits it


SHAPE = {"density": "different pairs of customer and item over customers times items", "items a customer": "", "customers an item": "", "bought again": "the share of the purchases that are the customer's second or a later one of the item"}


def shape(rows):
    """The numbers of SHAPE of a shop's orders."""
    rows = set(rows)
    pairs, users, items = {(u, i) for u, i, _ in rows}, {u for u, *_ in rows}, {i for _, i, _ in rows}
    return len(pairs) / len(users) / len(items), len(pairs) / len(users), len(pairs) / len(items), 1 - len(pairs) / len(rows)


def shaped(a):
    """shape of what each bundle or small shop of a data set reads, {(small, at or customers and number): numbers}."""
    name, stems, data, work = a
    c, out = case_of(name, data, work), {}

    @functools.cache
    def read_at(at):
        T, _, rows = draws.span(c, at)
        rows = [r for r in rows if r[2] < T]
        return rows, sorted({u for u, *_ in rows})
    for small, stem in stems:
        first, second = map(int, stem.split("-"))
        if small:
            some = als_shops.bundles(name, second % 2, als_shops.STARTS[name])
            rows, users = read_at(some[second // 2 % len(some)])
            mine = set(np.random.default_rng((first, second // 2)).choice(users, first, replace=False).tolist())  # as draws.shop_of
            out[small, stem] = shape(r for r in rows if r[0] in mine)
        else:
            out[small, stem] = shape(read_at(second)[0])
    return name, out


def thinner(shops, column, seed=sh.SEED):
    """Of small shops, [(data set, requests that teach, numbers, right with the default, with the other)]: the gain of the other setting where the number lies below the median of the shops of the same data set and class of requests, and where it does not, a mean over the data sets in which it differs, and the difference with its interval over the shops, and how many shops these are."""
    rng, sets, n = np.random.default_rng(seed), [], 0
    for name in dict.fromkeys(s[0] for s in shops):
        some = [s for s in shops if s[0] == name]
        low = np.zeros(len(some), bool)
        for lo, hi in rankers.CLASSES.values():
            of = [k for k, s in enumerate(some) if lo <= s[1] <= hi]
            if of:
                at = np.median([some[k][2][column] for k in of])
                low[of] = [some[k][2][column] < at for k in of]
        x = np.array([s[3:5] for s in some], float)
        if min(x[low, 0].sum(), x[~low, 0].sum()) == 0:  # the number is the same in all of them, as nothing is where nobody buys again
            continue
        n += len(some)
        pick = np.concatenate([[np.arange(len(some))], rng.integers(0, len(some), (sh.RESAMPLES, len(some)))])
        gains = []
        for side in (low, ~low):
            y = (x * side[:, None])[pick].sum(1)
            gains.append(y[:, 1] / np.maximum(y[:, 0], 1) - 1)
        sets.append(gains)
    mean = np.mean(sets, 0)
    return mean[0, 0], mean[1, 0], mean[0, 0] - mean[1, 0], np.percentile(mean[0, 1:] - mean[1, 1:], [2.5, 97.5]), n


def counts(path):
    """What lead-seen.tsv of D223 has: of each bundle and small shop of the seven sets the requests that teach, what the build saw with either setting, a mean over its draws, and what these find in the 28 days without own. {(data set, small, stem of read): (teach, saw default, saw other, found default, found other)}."""
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            first, second = map(int, r["stem"].split("-"))
            small = r["kind"] != "bundle"
            out[r["data_set"], small, f"{first}-{2 * second + int(r['half']) if small else second}"] = int(r["teach"]), *(float(r[k]) for k in ("saw_default_mean", "saw_other_mean", "found_default_mean", "found_other_mean"))
    return out


def shape_table(data, work, out, tsv):
    """Whether a shop's own numbers say which setting suits it: by data set, and within the data sets by the small shops."""
    known = counts(tsv)
    stems = {name: [(small, stem) for n, small, stem in known if n == name] for name in together.CASES} | {name: [(False, f"{seed}-{at}") for seed, at in bundles(name)] for name in D164S}
    with ProcessPoolExecutor(2) as ex:
        of = dict(ex.map(shaped, [(name, some, data, work) for name, some in stems.items()]))
    rows = []
    for name in stems:
        if name in D164S:
            found = np.sum([d["right"].sum((0, 1), dtype=float)[:, 0] / DRAWS for d in files_of(work, name).values()], 0)
        else:
            found = np.sum([v[3:] for (n, small, _), v in known.items() if n == name and not small], 0)
        rows.append((np.median([x for (small, _), x in of[name].items() if not small], 0), name, found[1] / found[0] - 1, len({stem.split("-")[1] for small, stem in stems[name] if not small})))
    shops = [(name, known[name, True, stem][0], of[name][True, stem], *known[name, True, stem][3:]) for name in together.CASES for small, stem in stems[name] if small and known[name, True, stem][3]]
    text = ["| data | bundles | " + " | ".join(SHAPE) + " | the other setting always, against the default |", "|---|---:|" + "---:|" * (len(SHAPE) + 1), *(f"| {name} | {n} | {x[0]:.5f} | {x[1]:.1f} | {x[2]:.1f} | {x[3]:.0%} | {gain:+.1%} |" for x, name, gain, n in sorted(rows, key=lambda r: r[0][0]))]
    text += ["", "Rank correlations over these data sets: " + ", ".join(f"{what} {scipy.stats.spearmanr([r[0][k] for r in rows], [r[2] for r in rows])[0]:+.2f}" for k, what in enumerate(SHAPE)) + ".", "", "## Within the data sets", "",
             "Small shops cut from the seven sets, each compared with those of its own data set that as many requests teach: the gain of the other setting where the number lies below their median, and where it does not, a mean over the data sets in which the number differs from shop to shop, with the 95% interval of the difference over the shops.", "",
             "| | shops | below the median | above | difference |", "|---|---:|---:|---:|---|"]
    for title, some in {"all small shops": shops, "1 to 29 requests teach": [s for s in shops if s[1] < FROM], "30 to 499 teach": [s for s in shops if s[1] >= FROM]}.items():
        for k, what in enumerate(SHAPE):
            low, high, apart, ends, n = thinner(some, k)
            text.append(f"| {title}, by {what} | {n} | {low:+.1%} | {high:+.1%} | " + ("**{}**" if ends[0] > 0 or ends[1] < 0 else "{}").format(f"{apart:+.1%} ({ends[0]:+.1%} to {ends[1]:+.1%})") + " |")
    sh.write(out, ["# Does a shop's own number say which setting of ALS suits it?", "", f"`leaving.py shape` at {sh.head()}. " + "; ".join(f"{what} is {how}" for what, how in SHAPE.items() if how).capitalize() + ", on the orders that a build reads, the median of a data set's bundles. The right items of the 28 days, without `own`, are those of [D223's bundles and small shops](lead-seen.tsv) and, of D164's four sets, of `leaving.py read`. "
                   "The reason to look at density was written down before these figures (docs/DECISIONS.md, D233); the others have none.", "", "## Between the data sets", "", *text])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="When a build should leave its default setting of ALS (D233 and after).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("seen")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=(*SHOPS, *CATEGORIES), default=(*SHOPS, *CATEGORIES))
    s.add_argument("--jobs", type=int, default=3)
    s.add_argument("--stop", action="store_true", help="write no table")
    s.add_argument("--table", action="store_true", help="build nothing, and write the table of what is there")
    s = sub.add_parser("read")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=(*together.CASES, *CATEGORIES, *SHOPS), default=(*SHOPS, *together.CASES, *CATEGORIES))
    s.add_argument("--small", action="store_true")
    s.add_argument("--of", type=int, default=16, metavar="N", help="small shops of each case and size at the bundles of either half")
    s.add_argument("--shown", action="store_true", help='of what is replayed, what a build would show with "auto" to the customers who choose')
    s.add_argument("--jobs", type=int, default=4)
    s = sub.add_parser("luck")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=LARGE, default=LARGE)
    s = sub.add_parser("choose")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s = sub.add_parser("sooner")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--way", choices=WAYS, required=True)
    s = sub.add_parser("settle")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s = sub.add_parser("shape")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--counts", type=pathlib.Path, required=True, metavar="TSV")
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if "data" in a:
        a.data = a.data.resolve()
    if a.step == "luck":
        luck(a.work, a.out, a.set)
    if a.step == "choose":
        choose(a.work, a.out)
    if a.step == "shape":
        shape_table(a.data, a.work, a.out, a.counts)
    if a.step == "read":
        again.orders_of_sets(a.data, a.work, rankers.REST)
        names = [n for n in a.set if not a.small or n in together.CASES]
        todo = [(name, stem, a.small, a.data, a.work) for name in names for stem in ([f"{m}-{k}" for m in rankers.SIZES for k in range(2 * a.of)] if a.small else [f"{seed}-{at}" for seed, at in bundles(name)])]
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(shown if a.shown else read, todo))
    if a.step == "settle":
        settle(a.work, a.out)
    if a.step == "sooner":
        sooner(a.work, a.out, a.way)
    if a.step == "seen" and a.table:
        seen_table(a.data, a.work, a.out, a.set)
    elif a.step == "seen":
        again.orders_of_sets(a.data, a.work, rankers.REST)
        jobs = [(again.written(a.work, rankers.HERE, name, 1)[0] / "split", seed, a.work / "seen" / name / f"{seed}.npz") for name in SHOPS if name in a.set for seed in again.SEEDS]
        with ProcessPoolExecutor(a.jobs) as ex:
            some = [ex.submit(seen, job) for job in jobs]
            for done in ex.map(splits, [(a.data, a.work, c) for c in CATEGORIES if c in a.set]):
                some += [ex.submit(seen, job) for job in done]
            for f in some:
                f.result()
        if not a.stop:
            seen_table(a.data, a.work, a.out, a.set)
