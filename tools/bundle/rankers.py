"""Where the items that customers go on to buy are lost, and what other rankers
make of the same candidates (docs/DECISIONS.md, D160 to D164).

usage: rankers.py read WORK --data DATA --shops DIR [--case NAME...] [--seed N...] [--at N...] [--half 0|1]
       rankers.py path WORK --data DATA --shops DIR [--case NAME...] [--seed N...] [--at N...] [--half 0|1] [--kept] [--models path|lighter]
       rankers.py lost|paths WORK OUT
       rankers.py periods|numbering WORK OUT --shops DIR
       rankers.py lighter WORK OUT [--half 0|1]
       rankers.py cost WORK OUT --old TREE --shops DIR
       rankers.py small WORK OUT --data DATA --shops DIR [--of N]
       rankers.py small-auto WORK OUT --shops DIR [--of N]
       rankers.py fit WORK --models SET [--case NAME...] [--seed N...] [--half 0|1]
       rankers.py table WORK OUT --models SET [--half 0|1]
       rankers.py confirm DATA WORK OUT --old TREE --registered COMMIT | --made-up CATEGORY... [--periods N] [--jobs N] [--stop]

DATA, DIR, WORK and the cases are those of together.py: for each time T of a
case the bundle that README.md's Your own data makes of the events of the three
years before it, and the requests of the 28 days from T. read writes what those
requests, and those that teach the ranker, read of every candidate. lost says
where the wanted items are lost between the bundle and the ten places. fit
teaches the rankers of a set of SETS on what read wrote and keeps the ten rows
that each puts first; table counts the right ones against the set's first.
path does so for the rankers of the set path from the export to the lists, as
the builder and the gateway would, and paths writes what they found; periods
does so for each period of the shops, and numbering for one shop whose items
have other IDs. cost
times a request at the gateway of TREE and at the one of here, each on the
bundle of its own builder. small makes N shops of each size of some of a case's
customers and asks whether their rankers beat the order of retrieval, by RULE;
small-auto asks whether `own` "auto" is as good there as before D160.
lighter asks what fewer trees and fewer rows lose, by LIGHTER_RULE.
Half 0, every other bundle from the first, chose between the rankers of a set,
and half 1 was counted once the choice was made. OUT must not exist.

confirm applies the rule that D164 registers to two categories, whose files
DATA must hold (scripts/data.sh), and to two shops, which it downloads there.
It runs only if COMMIT is on origin and holds the program, the builder and the
gateway as they stand here; the same command goes on after a stop. With
--made-up it runs from end to end on the files that again.py made-up writes
and on the first N bundles of categories that were read; with --stop it ends
before it counts.
"""

import argparse
import functools
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import logistic
import own
import short_histories as sh
import together

import lightgbm
import numpy as np
import scipy.optimize

COLUMNS = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES[:2]]  # those before D160
V, C, P, N, L, H, S, A = range(8)
# The features that were tried beside them, in the order of Bundle.more.
MORE = ["vector_place", "seeds", "pair_share", "last_order_count", "last_entry_count", "nearest_cosine", "sales_3_days", "sales_90_days", "sales_year", "sales_decayed", "sales_trend", "sales_below_top", "taste", "days_since_last", "gap_ratio"]
SOURCES = ("vector", "bought together", "best sellers")
# What becomes of a wanted item, and the places at which its row says so.
FATES = ("not in the bundle", "bought before", "no candidate", "beyond 512", "place 51 and on", "place 21 to 50", "place 11 to 20", "shown")
WIDE = 5  # times the items that vectors and best sellers name
NAMED = WIDE * build.VECTOR_TOP
HALF = 30 * fresh.DAY  # sales_decayed counts a sale of so long ago as half of one
# Where the events that teach a ranker are cut, in shares of the export: the vectors are of those before a cut, the labels of those up to the next. Today's is .8.
CUTS = (.5, .6, .7, .8, .9)


class Bundle:
    """The bundle of the events rows, asked where the gateway has the events of state: every item's features at once."""

    def __init__(self, rows, ix, state, als):
        self.state, self.vecs = state, build.als_vectors(rows, ix, als)
        self.m, self.v = build.fold_in_matrix(self.vecs, als["regularization"]), self.vecs.astype(np.float64)
        self.norm, self.some = np.sqrt((self.v * self.v).sum(1)), np.any(self.vecs != 0, axis=1)
        self.unit = self.v / np.where(self.norm, self.norm, 1)[:, None]
        self.at = None

    def ask(self, hist, ts):
        """The features of every item for a customer with the history hist, and each source's places, from 1, 0 for an item that it does not know or that lies beyond the NAMED nearest."""
        if ts != self.at:
            self.counts, self.at = self.state.counts(ts, sh.W), ts
            ids = np.flatnonzero(self.counts)
            self.sold = places(self.counts, ids)
            self.recent = np.column_stack([np.log1p(self.counts), age(self.state.first_ts, ts)])
        x, place = np.zeros((len(self.v), len(COLUMNS))), np.zeros((len(self.v), 3), np.int32)
        x[:, N], x[:, H], x[:, [S, A]] = self.norm, np.log1p(len(hist)), self.recent
        user = build.unit(build.fold_in(self.m, self.vecs, hist)).astype(np.float64) if hist else np.zeros(self.v.shape[1])
        if user.any():
            x[:, V] = self.v @ user
            pool = np.where(self.some, x[:, V], -np.inf)
            pool[hist] = -np.inf
            least = np.partition(pool, -NAMED)[-NAMED] if len(pool) > NAMED else -np.inf
            near = np.flatnonzero(pool >= least)
            place[:, 0] = places(x[:, V], near[np.isfinite(pool[near])])
        for s, i in enumerate(hist[::-1][: build.COOC_SEEDS]):
            some = self.state.row(i, ts, build.COOC_TOP)
            x[list(some), C] += np.array(list(some.values())) / (s + 1) ** .5
        x[:, C] = np.log1p(x[:, C])
        place[:, 1] = places(x[:, C], np.flatnonzero(x[:, C]))
        place[:, 2] = self.sold
        top = (self.sold > 0) & (self.sold <= build.POPULAR_CANDIDATES)
        x[top, P] = 1 / self.sold[top]
        if hist:
            x[:, L] = self.unit @ self.unit[hist[-1]]
        return x.astype(np.float32), place, user.any()

    def more(self, ids, hist, times, ts, x, place):
        """The features MORE of the candidates ids for a history and the times of its entries, given what ask says of them."""
        def sales(days):
            return np.log1p(self.state.counts(ts, days * fresh.DAY)[ids])
        out = np.zeros((len(ids), len(MORE)))
        out[:, 0] = np.log(np.where(place[ids, 0], place[ids, 0], NAMED + 1))
        if len(hist):
            pairs = np.zeros((4, len(self.v)))
            for s, i in enumerate(hist[::-1][: build.COOC_SEEDS]):
                some = self.state.row(i, ts, build.COOC_TOP)
                if some:
                    partners, c = list(some), np.array(list(some.values()))
                    pairs[0, partners] += 1
                    pairs[1, partners] += c / c.sum() / (s + 1) ** .5
                    pairs[2, partners] += c * (times[-1 - s] == times[-1])
                    pairs[3, partners] += c * (s == 0)
            out[:, 1:5] = np.column_stack([pairs[0], np.log1p(100 * pairs[1]), np.log1p(pairs[2]), np.log1p(pairs[3])])[ids]
            latest = hist[-build.COOC_SEEDS :]
            out[:, 5] = (self.unit[ids] @ self.unit[latest].T).max(1)
            orders = np.unique(times)
            since = (ts - orders[-1]) / fresh.DAY
            out[:, 12] = np.log1p(self.counts[latest]).mean()
            out[:, 13] = np.log1p(since)
            out[:, 14] = np.log((1 + since) / (1 + (orders[-1] - orders[0]) / fresh.DAY / (len(orders) - 1))) if len(orders) > 1 else 0
        out[:, 6], out[:, 7], out[:, 8] = sales(3), sales(90), sales(365)
        a, b = np.searchsorted(self.state.ev_ts, [ts - together.YEAR, ts])
        out[:, 9] = np.log1p(np.bincount(self.state.ev_item[a:b], .5 ** ((ts - self.state.ev_ts[a:b]) / HALF), len(self.v))[ids])
        out[:, 10] = x[ids, S] - np.log1p(self.state.counts(ts - sh.W, 3 * sh.W)[ids] / 3)
        out[:, 11] = x[ids, S] - np.log1p(self.counts.max())
        return out.astype(np.float32)


def places(score, ids):
    """The places from 1 of the items ids by score, ties to the lower ID, 0 for the others."""
    out = np.zeros(len(score), np.int32)
    out[ids[np.lexsort((ids, -score[ids]))]] = np.arange(1, len(ids) + 1)
    return out


def age(first, ts):
    first = np.minimum(first, ts)
    return np.where(first < ts, np.log1p((ts - first) / fresh.DAY), 0)


def named(place, wide=1):
    """Which of the sources names each item, the first two source's lists wide times as long."""
    return np.column_stack([(place[:, 0] > 0) & (place[:, 0] <= build.VECTOR_TOP * wide), place[:, 1] > 0, (place[:, 2] > 0) & (place[:, 2] <= build.POPULAR_CANDIDATES * wide)])


def candidates(x, by, hist, has_user, most=build.RANKER_ROWS):
    """The candidates of build.ranker_input, in its order, and those that most leaves out."""
    every = by.any(1)
    every[[0, *hist]] = False
    ids = np.flatnonzero(every)
    ids = ids[np.lexsort((ids, -(x[ids, V] if has_user else np.maximum(x[ids, C], x[ids, P]))))]
    return ids[:most], ids[most:]


def ten(score, ids):
    return ids[np.lexsort((ids, -score))[: sh.K]]


def slices(export):
    """The events before each of CUTS and those from it to the next, cut where the time changes, as split.cuts does."""
    times = [t for *_, t in export]
    ends = [k for k in range(1, len(times)) if times[k - 1] < times[k]]
    at = [min(ends, key=lambda k: abs(k - share * len(times))) for share in CUTS]
    return [(export[:a], export[a:b]) for a, b in zip(at, [*at[1:], len(export)])]


def teachers(bundle, train, valid, ix):
    """The requests that teach the ranker, as build.ranker_queries makes them of the events before a cut and those after it: the features, with MORE, and the labels of each."""
    history = together.timed(train, ix)
    known, wanted, first = {u for u, _, _ in train}, {}, {}
    for u, i, t in valid:
        wanted.setdefault(u, set()).add(ix[i])
        first[u] = min(t, first.get(u, t))
    out = []
    for u in sorted(known & set(wanted)):
        h, times, *_ = history(u, first[u])
        x, place, has_user = bundle.ask(h.tolist(), first[u])
        ids, _ = candidates(x, named(place), h, has_user)
        y = np.isin(ids, list(wanted[u]))
        if y.any():
            out.append((np.column_stack([x[ids], bundle.more(ids, h, times, first[u], x, place)]), y))
    return out


class Shop:
    """The bundle of a case at one of its times, with the requests that teach its ranker from the events after each of cuts, and what the gateway holds of the events to come."""

    def __init__(self, name, at, data, shops_dir, work, cuts):
        c = self.case = together.case(name, data, shops_dir, work)
        T = c.starts[at]
        self.rows = [r for r in c.rows if r[2] >= T - ba.EXPORT]
        self.export = [r for r in self.rows if r[2] < T]
        self.ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in self.export}), 1)}
        self.state, taught = fresh.State(self.rows, self.ix, together.YEAR), []  # a request reads what was before it
        for cut, (train, valid) in zip(CUTS, slices(self.export)):
            if cut in cuts:
                taught.append(self.teachers(train, valid))
            if cut == .8:
                self.oldest = train[-1][2]  # the time of the oldest file's last event
        every = [q for some in taught for q in some]
        self.taught = {"tcut": np.repeat(cuts, [len(some) for some in taught]), "tx": np.concatenate([x for x, _ in every]), "ty": np.concatenate([y for _, y in every]), "tn": np.array([len(y) for _, y in every])}
        self.history = together.timed(self.rows, self.ix)
        self.first_sold = {i: t for _, i, t in reversed(c.rows)}
        self.ends = [*c.starts[1:], c.starts[-1] + ba.SPAN]

    def teachers(self, train, valid):
        return teachers(Bundle(train, self.ix, self.state, self.case.als), train, valid, self.ix)


class Built(Shop):
    """A Shop whose requests build.py reads, which gives each the features of LINEAR and TREES and not the rest of MORE."""

    def sources(self, ts):
        return build.streamed(self.state, ts, sh.W, True)

    def teachers(self, train, valid):
        vecs, _, user_vector, *_ = build.als_model(train, self.ix, self.case.als, "onnx")
        asked = build.ranker_queries(vecs, self.sources, build.sequences(train, self.ix), valid, self.ix, user_vector, build.retained(train, self.ix, together.YEAR))
        return [(placed(x), y) for x, y, *_ in asked.values()]


def placed(x):
    """build.features' columns where read has them."""
    out = np.zeros((len(x), len(COLUMNS) + len(MORE)), np.float32)
    out[:, TREES.columns] = x
    return out


def read(a):
    name, at, data, shops_dir, work, seed = a
    out = work / "read" / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    shop = Shop(name, at, data, shops_dir, work, CUTS)
    c, ix, taught = shop.case, shop.ix, shop.taught
    bundle = Bundle(shop.export, ix, shop.state, c.als)
    rows, n = taught_on(taught, seed, None, (.8,))
    weights, _ = logistic.fit_ranker([(taught["tx"][rows][:, : len(COLUMNS)], taught["ty"][rows])])
    rec, lost = {k: [] for k in ("n", "x", "ids", "right", "user", "lines", "orders", "ts", "wanted", "shown", "perfect", "every", "wide")}, []
    for u, ts, right in ba.requests(c, c.starts[at], shop.ends[at]):
        h, times, orders, _ = shop.history(u, ts)
        if not len(h):  # a stranger, who gets the best sellers
            continue
        x, place, has_user = bundle.ask(h.tolist(), ts)
        by, score = named(place), x.astype(np.float64) @ weights
        ids, beyond = candidates(x, by, h, has_user)
        want, order = {ix[i]: i for i in right if i in ix}, ids[np.lexsort((ids, -score[ids]))]
        q = len(rec["n"])
        for i in right:
            k = ix.get(i, 0)
            if not k:
                fate = 0
            elif k in h:
                fate = 1
            elif k in order:
                r = int(np.flatnonzero(order == k)[0])
                fate = 7 if r < 10 else 6 if r < 20 else 5 if r < 50 else 4
            else:
                fate = 3 if k in beyond else 2
            lost.append((q, fate, *place[k], bundle.counts[k] if k else 0, k and shop.first_sold[i] > shop.oldest))
        y = np.isin(ids, list(want))
        mine = np.isin(np.arange(len(x)), [0, *h])
        everything = np.where(mine, -np.inf, score)
        some, _ = candidates(x, named(place, WIDE), h, has_user, len(x))
        for k, v in (("n", len(ids)), ("x", np.column_stack([x[ids], bundle.more(ids, h, times, ts, x, place)])), ("ids", ids.astype(np.int32)), ("right", y), ("user", u), ("lines", len(h)), ("ts", ts), ("wanted", len(right)),
                     ("orders", orders), ("shown", len(want.keys() & set(order[: sh.K].tolist()))), ("perfect", min(sh.K, int(y.sum()))),
                     ("every", len(want.keys() & set(ten(everything, np.arange(len(x))).tolist()))), ("wide", len(want.keys() & set(ten(score[some], some).tolist())))):
            rec[k].append(v)
    arrays = {k: np.concatenate(v) if k in ("x", "ids", "right") else np.array(v) for k, v in rec.items()}
    together.save(out, **arrays, lost=np.array(lost, np.int64), weights=weights, **taught)
    print(name, seed, at, f"{len(taught['tn'])} requests teach, {len(rec['n'])} asked, {time.time() - began:.0f} s", flush=True)


# Where the wanted items are lost


def gathered(work, name, keep):
    """The files of read of a case, {seed: [arrays of each bundle]}, only the arrays keep."""
    out = {}
    for f in sorted((work / "read" / name).glob("*.npz"), key=lambda f: tuple(map(int, f.stem.split("-")))):
        with np.load(f) as d:
            out.setdefault(int(f.stem.split("-")[0]), []).append({k: d[k] for k in keep})
    return out


def moves(d):
    """How far each feature moves a candidate's score within a request: its weight times its standard deviation there, the mean over the requests."""
    n, x = d["n"], d["x"][:, : len(COLUMNS)].astype(np.float64)
    of = np.repeat(np.arange(len(n)), n)
    mean = np.stack([np.bincount(of, c, len(n)) for c in x.T], 1) / n[:, None]
    square = np.stack([np.bincount(of, c, len(n)) for c in (x - mean[of]).T ** 2], 1) / n[:, None]
    return np.sqrt(square).mean(0) * d["weights"]


def lost(work, out):
    names, funnel, ceiling, by_source, by_lines, by_place, missed, moved = [n for n in together.CASES if (work / "read" / n).exists()], {}, {}, {}, {}, {}, {}, {}
    for name in names:
        rows, per, spread = [], [], []
        for some in gathered(work, name, ("lost", "n", "lines", "shown", "perfect", "every", "wide", "x", "weights")).values():
            for d in some:
                if len(d["n"]):
                    rows.append(np.column_stack([d["lost"], d["lines"][d["lost"][:, 0]]]))
                    per.append(np.column_stack([d[k] for k in ("n", "shown", "perfect", "every", "wide")]))
                    spread.append(moves(d))
        r, per = np.concatenate(rows), np.concatenate(per)
        fate, place, sold, lines = r[:, 1], r[:, 2:5], r[:, 5], r[:, 7]
        size, shown, below, none = len(r), fate == 7, (fate >= 4) & (fate < 7), fate == 2
        funnel[name] = [f"{size:,}", *(f"{(fate == k).mean():.1%}" for k in range(8))]
        ceiling[name] = [f"{len(per):,}", f"{per[:, 0].mean():.0f}", *(f"{x:.2f}" for x in per[:, 1:].mean(0) * 100)]
        source = named(place) & (fate >= 3)[:, None]
        by_source[name] = [f"{source[:, k].mean():.1%}, {(source[:, k] & shown).mean():.1%}, {(source[:, k] & (source.sum(1) == 1)).mean():.1%}" for k in range(3)]

        def split(groups):
            return [f"{k.mean():.0%}: {none[k].mean():.1%}, {below[k].mean():.1%}, {shown[k].mean():.1%}" if k.any() else "" for k in groups]
        by_lines[name] = split([(lines >= lo) & (lines <= hi) for lo, hi in LINES.values()])
        by_place[name] = split([(place[:, 2] >= lo) & (place[:, 2] <= hi) for lo, hi in PLACES.values()])
        near = named(place, WIDE) & none[:, None]
        missed[name] = [f"{x.sum() / none.sum():.0%}" for x in (near[:, 0], near[:, 2], none & (sold > 0), none & (sold == 0), none & (r[:, 6] > 0))]
        moved[name] = [f"{x:+.2f}" for x in np.mean(spread, 0)]

    def table(rows, first):
        return ["| | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names), *(f"| {what} | " + " | ".join(rows[n][k] for n in names) + " |" for k, what in enumerate(first))]
    sh.write(out, ["# Where the items that customers go on to buy are lost", "",
                   f"`rankers.py lost` at {sh.head()}, seed 1 of ALS, bundles built every 28 days. A wanted item is one that a customer with a history buys: at Amazon each event, at a shop each item of the 28 days from the build.", "",
                   "## Of all wanted items", "", *table(funnel, ("wanted items", *FATES)), "",
                   "## Right items per 100 requests, and what they could be", "",
                   "A perfect ranker puts every wanted candidate first. The two rows below it keep today's ranker and give it more candidates: every item of the bundle, "
                   f"or {NAMED:,} by the vectors and {WIDE * build.POPULAR_CANDIDATES} best sellers beside those bought together, none of them dropped.", "",
                   *table(ceiling, ("requests", "candidates of a request", "today", "a perfect ranker", "today's ranker, every item", f"today's ranker, {WIDE} times the candidates")), "",
                   "## By source", "", "The wanted items that a source names, those of them that are shown, and those that no other source names, of all wanted items.", "", *table(by_source, SOURCES), "",
                   "## By the lines of the history", "", "The share of the wanted items: no candidate, a candidate below place ten, shown, of those.", "", *table(by_lines, LINES), "",
                   "## By the item's place among the best sellers of 14 days", "", "As above.", "", *table(by_place, PLACES), "",
                   "## The wanted items that are no candidates", "", *table(missed, ("among the 1,000 nearest vectors", "among the 500 best sellers", "sold in the 14 days", "not sold in the 14 days", "first sold since the oldest file")), "",
                   "## How far each feature moves a score between the candidates of a request", "",
                   "Its weight in today's ranker times its standard deviation among the candidates of a request, a mean over requests and bundles. The length of the history is the same for all of them.", "", *table(moved, COLUMNS)])


# Rankers over the features that read wrote


class Ranker(NamedTuple):
    kind: str  # of KINDS
    columns: tuple = tuple(range(len(COLUMNS)))
    requests: int | None = None  # teach it on so many, drawn by the seed
    cuts: tuple = (.8,)  # of CUTS
    more: dict = {}  # than LIGHTGBM's
    others: int | None = None  # so many of a request's candidates that were not wanted, drawn by the seed
    held: bool = True  # leave out the fifth of the requests that logistic.RANKER holds out
    most: int = build.RANKER_ROWS  # it learns from and ranks so many candidates of a request, the best by retrieval, which Built has first


# Published rerankers of 300 to 4,000 requests take 7 to 31 leaves and hundreds of small steps; one thread and row-wise histograms give the same trees each time.
LIGHTGBM = {"num_leaves": 15, "learning_rate": .05, "rounds": 150, "min_data_in_leaf": 100, "lambda_l2": 1., "lambdarank_truncation_level": 15,
            "num_threads": 1, "deterministic": True, "force_row_wise": True, "verbose": -1}


def regression(x, y, n):
    """logistic.fit_ranker's regression: each candidate by itself."""
    w, b = logistic.fit_ranker([(x, y)])
    return lambda z: z @ w + b


def softmax(x, y, n, c=logistic.RANKER["C"], once=False, terms=None):
    """A linear score by the order within a request: the likelihood that its wanted items are drawn from its candidates (conditional logit), with an inverse L2 strength c.
    once weighs each request as one, not as its wanted items. terms adds functions of a row to it, which the ranker's graph can work out."""
    if terms:
        inner = softmax(terms(x), y, n, c, once)
        return lambda z: inner(terms(z))
    mean, std = x.mean(0), x.std(0)
    std[std == 0] = 1
    z, at, of, k = (x - mean) / std, np.cumsum(n) - n, np.repeat(np.arange(len(n)), n), np.add.reduceat(y.astype(float), np.cumsum(n) - n)
    each = 1 / k if once else np.ones(len(n))

    def loss(w):
        s = z @ w
        s -= np.maximum.reduceat(s, at)[of]
        e = np.exp(s)
        total = np.add.reduceat(e, at)
        return -(each[of][y] @ s[y] - (each * k) @ np.log(total)) + w @ w / 2 / c, -(each[of][y] @ z[y] - (e * (each * k / total)[of]) @ z) + w / c
    w = scipy.optimize.minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B").x / std
    return lambda z: z @ w


def by_length(x):
    """The features, and each times the logarithm of the history's length."""
    return np.column_stack([x, x * x[:, [H]]])


def by_customer(x):
    """The features but the last, which is one of the customer, and it times the vector's, the pairs' and the sales'."""
    return np.column_stack([x[:, :-1], x[:, [V, C, S]] * x[:, [-1]]])


def by_pairs(x):
    """The features, and the product of every two of them."""
    a, b = np.triu_indices(x.shape[1])
    return np.column_stack([x, x[:, a] * x[:, b]])


def trees(x, y, n, objective, on=None, **more):
    """LightGBM's trees, added to the score of the linear ranker on where there is one."""
    more = LIGHTGBM | more
    rounds, start = more.pop("rounds"), on(x, y, n) if on else None
    data = lightgbm.Dataset(x, y.astype(int), group=None if objective == "binary" else n, init_score=start(x) if on else None, free_raw_data=False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = lightgbm.train(more | {"objective": objective, "seed": build.SEED}, data, rounds)
    return lambda z: model.predict(z, raw_score=True, num_threads=1) + (start(z) if on else 0)


def as_built(x, y, n, rounds=build.ROUNDS, rate=build.TREES["learning_rate"]):
    """The ranker that build.py puts into a bundle that is taught by these requests, run as the gateway runs it, with other ROUNDS and another learning rate."""
    ends, build.ROUNDS, build.TREES["learning_rate"] = np.cumsum(n), rounds, rate
    graph = build.train_ranker([(x[a:b], y[a:b]) for a, b in zip(ends - n, ends)], x.shape[1])[0].SerializeToString()
    sess = build.session(graph)

    def score(z):
        return sess.run(None, {"features": z.astype(np.float32)})[0]
    score.graph = graph
    return score


KINDS = {
    "as built": as_built,
    "logistic": regression, "softmax": softmax,
    **{f"trees, {o}": lambda *a, o=o, **more: trees(*a, o, **more) for o in ("binary", "lambdarank", "rank_xendcg")},
    "logistic, then trees, binary": lambda *a, **more: trees(*a, "binary", regression, **more),
    "softmax, then trees, lambdarank": lambda *a, **more: trees(*a, "lambdarank", softmax, **more),
    "softmax, then trees, rank_xendcg": lambda *a, **more: trees(*a, "rank_xendcg", softmax, **more),
}
SMALL = {"num_leaves": 7, "rounds": 60, "min_data_in_leaf": 500}
RISING = {"monotone_constraints": [1, 1, 1, 0, 1, 0, 1, 0]}  # no item gets worse by more sales, more pairs or a nearer vector
FOUR = {"logistic": Ranker("logistic"), "softmax": Ranker("softmax"), **{f"trees, {o}, small and rising": Ranker(f"trees, {o}", more=SMALL | RISING) for o in ("binary", "lambdarank")}}
NEW = {"softmax": Ranker("softmax", cuts=(.8, .9)), "trees": Ranker("trees, binary", cuts=(.8, .9), more=SMALL | RISING),
       "after logistic": Ranker("logistic, then trees, binary", cuts=(.8, .9), others=100, more=SMALL | RISING | {"rounds": 200}),
       "rank_xendcg": Ranker("trees, rank_xendcg", cuts=(.8, .9), others=100, more=SMALL | RISING | {"rounds": 600})}
CHOSEN = ("pair_share", "nearest_cosine", "sales_3_days")
LAST, BEST = (f"{k}, pair_share and nearest_cosine, sales_3_days" for k in ("after logistic", "rank_xendcg"))
GAINED = ("pair_share", "nearest_cosine")
CUSTOMER = ("taste", "days_since_last", "gap_ratio")  # the same for each candidate of a request
FALLING, EITHER = ("vector_place",), ("sales_trend", *CUSTOMER)


def beside(kind, *names):
    """The ranker NEW[kind] with some of MORE beside the eight features."""
    r = NEW[kind]
    columns = (*r.columns, *(len(COLUMNS) + MORE.index(n) for n in names))
    if kind != "softmax":
        return r._replace(columns=columns, more=r.more | {"monotone_constraints": r.more["monotone_constraints"] + [0 if n in EITHER else -1 if n in FALLING else 1 for n in names]})
    if names[-1] in CUSTOMER:
        return r._replace(columns=columns, more={"terms": by_customer})
    return r._replace(columns=columns)


# The two that the comparisons left, taught from every request of the newest tenth of the events, as build.train_ranker has them.
LINEAR, TREES = (beside(k, *CHOSEN)._replace(cuts=(.9,), held=False) for k in ("softmax", "rank_xendcg"))
TREES = TREES._replace(more=TREES.more | {"rounds": build.ROUNDS})
SETS = {
    "objectives": {"today": Ranker("logistic"), **{k: Ranker(k) for k in KINDS if k not in ("logistic", "as built")}},
    "grid": {
        "today": Ranker("logistic"), "softmax": Ranker("softmax"),
        **{f"{kind}{what}": Ranker(kind, more=SMALL | more) for kind in ("trees, binary", "trees, lambdarank", "trees, rank_xendcg") for what, more in {
            ", small": {}, ", small and rising": RISING, ", small, 200 rounds": {"rounds": 200}, ", small, 4 leaves": {"num_leaves": 4}, ", small, 2000 in a leaf": {"min_data_in_leaf": 2000}}.items()},
    },
    # Requests from more cuts of the same export, for each kind alike.
    "cuts": {"today": Ranker("logistic"), **{k: r for k, r in FOUR.items() if k != "logistic"},
             **{f"{k}, cuts {', '.join(map(str, cuts))}": r._replace(cuts=cuts) for cuts in ((.8, .9), (.6, .7, .8, .9), CUTS) for k, r in FOUR.items()}},
    "linear": {"today": Ranker("logistic"), "softmax": Ranker("softmax"), "softmax, each request as one": Ranker("softmax", more={"once": True}),
               **{f"softmax, C {c:g}": Ranker("softmax", more={"c": c}) for c in (.01, .1, 10)},
               **{f"softmax{what}{", cuts 0.8, 0.9" if len(cuts) > 1 else ""}": Ranker("softmax", cuts=cuts, more=more) for cuts in ((.8,), (.8, .9)) for what, more in {
                   ", times the length": {"terms": by_length}, ", every product, C 0.1": {"terms": by_pairs, "c": .1}}.items()}},
    # Which of the newest events to teach from, and what else the trees and the ranking objectives could want.
    "newest": {"today": Ranker("logistic"), **{f"{k}, cuts {', '.join(map(str, cuts))}": r._replace(cuts=cuts) for cuts in ((.9,), (.8, .9)) for k, r in FOUR.items() if "lambdarank" not in k},
               **{f"trees, {o}, small and rising, {what}, cuts 0.8, 0.9": Ranker(f"trees, {o}", cuts=(.8, .9), more=SMALL | RISING | more) for o, what, more in (
                   ("binary", "200 rounds", {"rounds": 200}), ("binary", "15 leaves, 200 rounds", {"num_leaves": 15, "rounds": 200}), ("rank_xendcg", "600 rounds", {"rounds": 600}),
                   ("lambdarank", "600 rounds", {"rounds": 600}), ("lambdarank", "600 rounds, every pair", {"rounds": 600, "lambdarank_truncation_level": build.RANKER_ROWS}))},
               "logistic, then trees, binary, small and rising, cuts 0.8, 0.9": Ranker("logistic, then trees, binary", cuts=(.8, .9), more=SMALL | RISING)},
    # The two kinds that won there with more rounds, on fewer candidates, and one from the other.
    "deeper": {"today": Ranker("logistic"), **{f"trees, {what}, cuts {', '.join(map(str, cuts))}{f', {others} others' if others else ''}": Ranker(kind, cuts=cuts, others=others, more=SMALL | RISING | more) for what, kind, cuts, others, more in (
        ("rank_xendcg, small and rising, 600 rounds", "trees, rank_xendcg", (.8, .9), None, {"rounds": 600}), ("rank_xendcg, small and rising, 600 rounds", "trees, rank_xendcg", (.8, .9), 100, {"rounds": 600}),
        ("rank_xendcg, small and rising, 600 rounds", "trees, rank_xendcg", (.9,), 100, {"rounds": 600}), ("binary, small and rising, 600 rounds", "trees, binary", (.8, .9), 100, {"rounds": 600}),
        ("binary after logistic, 60 rounds", "logistic, then trees, binary", (.8, .9), 100, {}), ("binary after logistic, 200 rounds", "logistic, then trees, binary", (.8, .9), 100, {"rounds": 200}),
        ("binary after logistic, 200 rounds", "logistic, then trees, binary", (.9,), 100, {"rounds": 200}), ("binary after logistic, 600 rounds", "logistic, then trees, binary", (.8, .9), 100, {"rounds": 600}),
        ("rank_xendcg after softmax, 200 rounds, L2 100", "softmax, then trees, rank_xendcg", (.8, .9), 100, {"rounds": 200, "lambda_l2": 100.}))}},
    # The whole path: today's ranker, the same taught from the newest tenth, and with the features that gained the linear one by the order within a request and the trees, and the one of the two that the builder takes.
    "path": {"today": Ranker("logistic"), "today's, taught from the newest tenth": Ranker("logistic", cuts=(.9,)), "linear, by request": LINEAR, "trees, by request": TREES, "as built": TREES._replace(kind="as built", others=None, more={})},
    # The one that the builder takes with fewer trees, their learning rate the higher, and on fewer candidates.
    "lighter": {f"{trees} trees, {most} rows": TREES._replace(kind="as built", others=None, more={"rounds": trees, "rate": 15 / trees}, most=most) for trees in (300, 200, 150, 100) for most in (512, 384, 256)},
    # From how many requests on the trees win against the linear one.
    "threshold": {"today": Ranker("logistic"), "linear, by request": LINEAR, "trees, by request": TREES,
                  **{f"{k}, by request, {n} requests": r._replace(requests=n) for n in (100, 200, 300, 500, 700, 1000, 1500) for k, r in (("linear", LINEAR), ("trees", TREES))}},
    # The two kinds of trees with the features that gained: on how much of what there is, and with how many trees.
    "amounts": {"today": Ranker("logistic"), LAST: beside("after logistic", *CHOSEN), f"{LAST}, none held out, 200 others": beside("after logistic", *CHOSEN)._replace(others=200, held=False),
                BEST: beside("rank_xendcg", *CHOSEN), **{f"{BEST}, {what}": beside("rank_xendcg", *CHOSEN)._replace(**more) for what, more in {
                    "none held out": {"held": False}, "none held out, 200 others": {"others": 200, "held": False}, "none held out, cut 0.9": {"cuts": (.9,), "held": False},
                    "none held out, 300 rounds": {"held": False, "more": beside("rank_xendcg", *CHOSEN).more | {"rounds": 300}}}.items()}},
    "features": {"today": Ranker("logistic"), "softmax, cuts 0.8, 0.9": NEW["softmax"], "trees, binary, small and rising, cuts 0.8, 0.9": NEW["trees"], **{f"{k}, {n}": beside(k, n) for k in ("softmax", "trees") for n in MORE}},
    # The same on the two kinds that deeper chose, and the rest beside the two that gained there.
    **{f"features, {k}": {"today": Ranker("logistic"), k: NEW[k], **{f"{k}, {n}": beside(k, n) for n in alone}, **{f"{k}, {' and '.join(GAINED)}{n and ', ' + n}": beside(k, *GAINED, *([n] if n else [])) for n in ("", *more) if n not in GAINED}}
       for k, alone, more in (("after logistic", MORE, MORE), ("rank_xendcg", GAINED, ("sales_3_days", "sales_decayed", "days_since_last", "taste")))},
    "fewer": {"today": Ranker("logistic"), "softmax, cuts 0.8, 0.9": NEW["softmax"], **{k: NEW[k] for k in ("after logistic", "rank_xendcg")}, **{f"{k}, {n} requests of cuts 0.8, 0.9": NEW[k]._replace(requests=n) for n in (50, 100, 300, 1000) for k in ("softmax", "after logistic", "rank_xendcg")}},
    # From how many requests on a kind wins, of those of all cuts.
    "requests": {"today": Ranker("logistic"), **{f"{k}, {n} requests": r._replace(cuts=CUTS, requests=n) for n in (50, 100, 300, 1000, 3000) for k, r in FOUR.items()}},
}


def taught_on(d, seed, requests, cuts, others=None, held=True):
    """The rows of the requests that teach: those of the cuts, where held but for the share that logistic.RANKER holds out, or requests of them; and how many of each."""
    k = np.flatnonzero(np.isin(d["tcut"], cuts))
    rng = np.random.default_rng(seed)
    some = np.delete(k, rng.choice(len(k), int(len(k) * logistic.RANKER["held_out_share"]) if held else 0, replace=False))
    if requests:
        some = np.sort(rng.choice(some, min(requests, len(some)), replace=False))
    of = np.repeat(np.arange(len(d["tn"])), d["tn"])
    rows = np.isin(of, some)
    if others:
        drawn, those = np.full(len(of), -1.), np.isin(of, k)
        drawn[those] = np.where(d["ty"][those], -1, rng.random(those.sum()))  # the wanted ones first
        order = np.lexsort((drawn, of))
        place = np.empty(len(of), int)
        place[order] = np.arange(len(of)) - np.repeat(np.cumsum(d["tn"]) - d["tn"], d["tn"])
        rows &= place < others + np.bincount(of, d["ty"])[of]
    return rows, np.bincount(of[rows], minlength=len(d["tn"]))[some]


def lists_of(work, system, name, stem):
    return work / "lists" / system.replace(" ", "-") / name / f"{stem}.npy"


def fit(a):
    work, name, stem, which = a
    todo = {s: r for s, r in SETS[which].items() if not lists_of(work, s, name, stem).exists()}
    if not todo:
        return
    began, build.SEED = time.time(), int(stem.split("-")[0])
    d = dict(np.load(work / "read" / name / f"{stem}.npz"))
    for system, r in todo.items():
        score, out = taught_ranker(r, d), lists_of(work, system, name, stem)
        out.parent.mkdir(parents=True, exist_ok=True)
        np.save(out.with_suffix(".new.npy"), ba.best(score(d["x"][:, r.columns].astype(np.float64)), d["ids"], d["n"]))
        out.with_suffix(".new.npy").rename(out)
    print(name, stem, f"{len(todo)} rankers, {time.time() - began:.0f} s", flush=True)


def taught_ranker(r, d):
    rows, n = taught_on(d, build.SEED, r.requests, r.cuts, r.others, r.held)
    x, y = d["tx"][rows][:, r.columns].astype(np.float64), d["ty"][rows]
    if r.most < build.RANKER_ROWS:
        near, of = places_of(n) < r.most, np.repeat(np.arange(len(n)), n)
        wanted = np.bincount(of[near], y[near], len(n))
        near &= ((wanted > 0) & (wanted < np.minimum(n, r.most)))[of]
        x, y, n = x[near], y[near], np.unique(of[near], return_counts=True)[1]
    return KINDS[r.kind](x, y, n, **r.more)


def places_of(n):
    """The place, from 0, of each row in its request, of requests of n rows each."""
    return np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)


def path(a):
    """The lists of the rankers of a set for the requests of a bundle's 28 days, or of every day from it on where it is kept."""
    name, at, data, shops_dir, work, seed, kept, which = a
    out = work / ("kept" if kept else which) / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    shop = Built(name, at, data, shops_dir, work, sorted({cut for r in SETS[which].values() for cut in r.cuts}))
    scores = {s: taught_ranker(r, shop.taught) for s, r in SETS[which].items()}
    c, waiting, rec = shop.case, [], {k: [] for k in ("lists", "right", "user", "period", "orders", "lines", "wanted")}
    vecs, encoder, *_ = build.als_model(shop.export, shop.ix, c.als, "onnx")
    # The gateway's encoder rounds otherwise than the vectors that teach, enough to put a candidate on the other side of a tree's threshold.
    vecs, encoder, then = vecs.astype(np.float64), build.session(encoder), None

    def answer():
        x, ids, n = np.concatenate([w[0] for w in waiting]), np.concatenate([w[1] for w in waiting]), np.array([len(w[1]) for w in waiting])
        place, tops = places_of(n), []
        for r, score in zip(SETS[which].values(), scores.values()):
            near = np.flatnonzero(place < r.most)
            top = ba.best(score(x[near][:, r.columns].astype(np.float64)), ids[near], np.minimum(n, r.most))
            tops.append(np.where(top >= 0, near[top], -1))
        if which == "lighter" and seed == 1 and not rec["lists"]:  # for the time of a run
            together.save(work / "lighter-runs" / name / f"{at:02d}.npz", x=x[:, TREES.columns][place < build.RANKER_ROWS], n=n, **{f"graph {k}": np.frombuffer(score.graph, np.uint8) for k, score in enumerate(scores.values())})
        lists = np.stack([np.where(top >= 0, ids[top], 0) for top in tops], 1).astype(np.int32)
        for (*_, want), some in zip(waiting, lists):
            rec["right"].append([[sum(want.get(i, -1) == since for i in top) for since in (0, 1)] for top in some.tolist()])
        rec["lists"].extend(lists)
        waiting.clear()
    for j in range(at, len(c.starts) if kept else at + 1):
        for u, ts, right in ba.requests(c, c.starts[j], shop.ends[j]):
            h, _, orders, lines = shop.history(u, ts)
            if not len(h):  # a stranger, who gets the best sellers
                continue
            if ts != then:  # a shop's requests are all of one time
                src, then = shop.sources(ts), ts
            uv = build.encode(encoder, h.tolist())
            ids, _, x = build.ranker_input(vecs, src, h, uv if uv.any() else None)
            waiting.append((placed(x), ids, {shop.ix[i]: int(shop.first_sold[i] > shop.oldest) for i in right if i in shop.ix}))
            for k, v in (("user", u), ("period", j), ("orders", orders), ("lines", lines), ("wanted", len(waiting[-1][-1]))):
                rec[k].append(v)
            if len(waiting) == 1000:
                answer()
    if waiting:
        answer()
    together.save(out, systems=list(scores), taught=len(shop.taught["tn"]), **{k: np.array(v, np.int32 if k == "lists" else np.int16 if k == "right" else None) for k, v in rec.items()})
    print(name, seed, at, "kept" if kept else "", f"{len(rec['user'])} requests, {time.time() - began:.0f} s", flush=True)


def counted(work, name, which, seeds, half):
    """The right items of each request by each ranker of a set, the mean over the seeds, with the requests' customers and how many requests taught each bundle's ranker."""
    by_seed, about = [], {}
    for seed in seeds:
        parts = []
        for f in sorted((work / "read" / name).glob(f"{seed}-*.npz"), key=lambda f: int(f.stem.split("-")[1])):
            at = int(f.stem.split("-")[1])
            tops = [lists_of(work, s, name, f.stem) for s in SETS[which]]
            if half in (None, at % 2) and all(t.exists() for t in tops):
                with np.load(f) as d:
                    right = d["right"]
                    parts.append(np.stack([(right[t] & (t >= 0)).sum(1) for t in map(np.load, tops)], 1))
                    about.setdefault(at, {k: d[k] for k in ("user", "lines", "orders")} | {"taught": [(d["tcut"] == cut).sum() for cut in (.8, .9)]})
        by_seed.append(np.concatenate(parts))
    return np.mean(by_seed, 0), {k: np.concatenate([d[k] for d in about.values()]) for k in ("user", "lines", "orders")}, [d["taught"] for d in about.values()]


def table(work, out, which, names, seeds, half):
    systems, cells, heads = list(SETS[which]), {s: [] for s in SETS[which]}, []
    for name in names:
        right, about, taught = counted(work, name, which, seeds, half)
        change, ends = together.against_first(right, about["user"])
        heads.append("{:,}; {}; {:,.0f} and {:,.0f}".format(len(right), len(taught), *np.median(taught, 0)))
        for j, s in enumerate(systems):
            cells[s].append(f"{right[:, j].mean() * 100:.2f}" + (f", {change[j]:+.1%} ({ends[j, 0]:+.1%} to {ends[j, 1]:+.1%})" if j else ""))
    sh.write(out, [f"# Rankers on the same candidates: {which}", "", f"`rankers.py table` at {sh.head()}, ALS's seed{'s' if len(seeds) > 1 else ''} {', '.join(map(str, seeds))}, "
                   + ("bundles built every 28 days" if half is None else f"every other of the bundles built every 28 days, from the {('first', 'second')[half]}") + ". Right items of ten per 100 requests, and the change against the first row with its 95% interval over the customers.", "",
                   "| | " + " | ".join(names) + " |", "|---|" + "---|" * len(names), "| requests; bundles; requests that teach from the cuts 0.8 and 0.9, the median | " + " | ".join(heads) + " |", *(f"| {s} | " + " | ".join(c) + " |" for s, c in cells.items())])


# What a bundle is asked at, of path's requests: the bundles that chose the rankers and those that did not, and the customer.
PARTS = {"all": lambda d: np.ones(len(d["user"]), bool), "bundles that chose": lambda d: d["period"] % 2 == 0, "bundles that did not": lambda d: d["period"] % 2 == 1,
         **{k: together.GROUPS[k] for k in ("one order", "several orders", "more than 20 lines")}}
KEPT_FOR = {"all": PARTS["all"], "the first 28 days": lambda d: d["period"] == 0, "28 to 168 days": lambda d: (d["period"] > 0) & (d["period"] < 6), "after 168 days": lambda d: d["period"] >= 6}


def compared(a):
    """What each ranker of path finds in a case with bundles built anew, or with the one kept: by part and by the kind of item, and how alike its lists are."""
    work, step, name = a
    if (got := together.gathered(*a)) is None:
        return None
    seeds, systems, right, d, _ = got
    columns, taught = list(range(len(systems))), min(int(np.load(f)["taught"]) for f in (work / step / name).glob("*.npz"))
    if "as built" not in systems:  # asked before there was such a row
        if taught < 4 * build.LEAST:
            sys.exit(f"{name} has bundles that few requests teach: run path again")
        columns.append(systems.index("trees, by request"))
        systems, right = [*systems, "as built"], right[:, columns]
    out, total = {}, right.sum(2)
    for part, which in (KEPT_FOR if step == "kept" else PARTS).items():
        if total[k := which(d), 0].any():
            out[part] = f"{k.sum():,}; {len(np.unique(d['period'][k]))}; {seeds}", total[k].mean(0) * 100, *together.against_first(total[k], d["user"][k])
    for item, x in zip(together.ITEMS, (right[:, :, 0], right[:, :, 1])):
        if x[:, 0].any():
            out[item] = f"{len(x):,}; {len(np.unique(d['period']))}; {seeds}", x.mean(0) * 100, *together.against_first(x, d["user"])
    alike = []
    for f in sorted((work / step / name).glob("*.npz")):
        with np.load(f) as z:
            for period in np.unique(z["period"]):
                lists = z["lists"][z["period"] == period][:, columns]
                alike.append((len(lists), *(x for j in range(len(systems)) for x in together.alike([lists[:, j][lists[:, j] > 0]]))))
    alike = np.average([x[1:] for x in alike], axis=0, weights=[x[0] for x in alike]).reshape(-1, 2)
    return name, systems, out, alike


def paths(work, out):
    text = ["# Rankers through the whole path", "", f"`rankers.py paths` at {sh.head()}, from what `path` computed of README.md's bundles in the gateway's place. Right items of ten per 100 requests, a mean over ALS's seeds, and the change against the first row with its 95% interval over the customers. "
            "The seven data sets chose the features and the rankers, by every other bundle of the first seed, so their figures flatter the change. "
            f"The last row is what the builder puts into a bundle: the trees, or the linear ranker drawn to general weights where fewer than {build.LEAST} requests of the newest tenth teach. No Amazon bundle has so few: the two newest tenths, near halves, have {4 * build.LEAST:,} or more, and the row repeats the trees'."]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        done = list(ex.map(compared, [(work, step, name) for step in ("path", "kept") for name in together.CASES]))
    for title, some in (("Bundles built every 28 days", done[: len(together.CASES)]), ("The first bundle, kept to the end", done[len(together.CASES) :])):
        some = [x for x in some if x]
        if not some:
            continue
        head = ["| | " + " | ".join(n for n, *_ in some) + " |", "|---|" + "---|" * len(some)]
        text += ["", f"## {title}", ""]
        for part in dict.fromkeys(k for *_, g, _ in some for k in g):
            text += [f"### {part[0].upper()}{part[1:]}", "", *head, "| requests; periods of 28 days; seeds | " + " | ".join(g[part][0] if part in g else "" for *_, g, _ in some) + " |"]
            for j, system in enumerate(some[0][1]):
                text.append(f"| {system} | " + " | ".join((f"{g[part][1][j]:.2f}" + (", {:+.1%} ({:+.1%} to {:+.1%})".format(g[part][2][j], *g[part][3][j]) if j else "")) if part in g else "" for *_, g, _ in some) + " |")
            text.append("")
        text += ["### How alike the lists are", "", "The share of all places that the ten commonest items hold, and the number of items shown, a mean over the periods of 28 days.", "", *head]
        text += [f"| {system} | " + " | ".join("{:.1%}, {:.0f}".format(*x[-1][j]) for x in some) + " |" for j, system in enumerate(some[0][1])]
    sh.write(out, text)


def cost(a):
    """How long a request takes at the gateways of a.old and of here, one at a time, for the customers of each shop's last period, and the ranker alone."""
    shops, _ = sh.load(a.shops)
    text = ["# What a request costs", "", f"`rankers.py cost` at {sh.head()} against {sh.head(a.old)}: milliseconds, {os.cpu_count()} vCPUs with nothing else to do, requests of `k` 10 one after another, each of another customer, {ROUNDS} rounds of the two gateways in turn. "
            f"The ranker alone is ONNX Runtime on one thread for the candidates of the golden cases, before with rows of zeros up to {build.RANKER_ROWS} as its gateway adds them, after without.", "", "| shop | requests | candidates, the median | request before, p50 and p99 | after | ranker before, p50 and p99 | after |", "|---|---:|---:|---|---|---|---|"]
    for name in ba.SHOPS:
        last = shops.ms(ba.SHOPS[name][1])
        date = str(np.datetime64(last - (last - shops.ms(ba.SHOPS[name][0])) % ba.SPAN, "ms").astype("datetime64[D]"))
        at = sh.period(shops, a.work / "gateway", name, date, sh.lines(shops, a.work, name))
        files, given = [sh.three_files(at) / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], shops.given(at)
        users = given.asked[:200] + given.asked[:3000]  # the first ones warm it up
        took, alone, sizes = {"old": [], "new": []}, {}, []
        with tempfile.TemporaryDirectory(dir=at) as d:
            work, trees = pathlib.Path(d), {"old": a.old, "new": sh.ROOT}
            versions = {tag: sh.bundle(tree, files[0].parent, work / tag / "bundle", "Shop", **sh.SHOP) for tag, tree in trees.items()}
            for _ in range(ROUNDS):
                for tag, tree in trees.items():
                    with own.gateway(work / tag, versions[tag], files, (sh.free_port(), sh.free_port()), ("-cache-size", "0"), tree / "bin/gateway") as c:
                        for k, user in enumerate(users):
                            began = time.perf_counter()
                            own.ask(c, versions[tag], "/v1/recommend", user_id=user, k=sh.K, ts=given.cut)
                            if k >= 200:
                                took[tag].append(time.perf_counter() - began)
            for tag in trees:
                sess = build.session(str(work / tag / "bundle" / versions[tag] / "ranker.onnx"))
                cases = [json.loads(line)["features"] for line in (work / tag / "bundle" / versions[tag] / "golden.jsonl").read_text().splitlines()]
                sizes, runs = [len(x) for x in cases], []
                cases = [np.float32(x + [[0] * len(x[0])] * (build.RANKER_ROWS - len(x) if tag == "old" else 0)) for x in cases]
                for x in cases * 250:
                    began = time.perf_counter()
                    sess.run(None, {"features": x})
                    runs.append(time.perf_counter() - began)
                alone[tag] = runs
        text.append(f"| {name}, from {date} | {len(took['old']):,} | {np.median(sizes):.0f} | " + " | ".join("{:.2f} and {:.2f}".format(*np.percentile(x, [50, 99]) * 1000) for x in (took["old"], took["new"], alone["old"], alone["new"])) + " |")
    sh.write(a.out, text)


def lighter(work, out, which, half):
    """What the rankers of a set find against its first, and how long ONNX Runtime takes for the candidates of a request: to run with nothing beside it."""
    systems, names = list(SETS[which]), [n for n in together.CASES if (work / which / n).exists()]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        found = list(ex.map(against, [(work, which, name, half) for name in names]))
    change, low, high = (np.array([f[k] for f in found]) for k in (1, 2, 3))
    took, nodes = np.zeros((len(names), len(systems), 2)), np.zeros((len(names), len(systems)))
    for j, name in enumerate(names):
        with np.load(sorted((work / "lighter-runs" / name).glob("*.npz"))[-1]) as z:
            x, n = z["x"].astype(np.float32), z["n"][:300]
            for k, r in enumerate(SETS[which].values()):
                graph = z[f"graph {list(SETS['lighter'].values()).index(r)}"].tobytes()
                nodes[j, k] = graph.count(b"BRANCH_LEQ") + graph.count(b"LEAF")
                sess, runs = build.session(graph), []
                for _ in range(3):
                    for a, rows in zip(np.cumsum(n) - n, np.minimum(n, r.most)):
                        began = time.perf_counter()
                        sess.run(None, {"features": x[a : a + rows]})
                        runs.append(time.perf_counter() - began)
                took[j, k] = np.percentile(runs, [50, 99]) * 1000
    text = [f"# Fewer trees and fewer rows: {'the bundles that ' + ('chose', 'did not')[half]}", "", f"`rankers.py lighter` at {sh.head()}, bundles built every 28 days, a mean over ALS's seeds, {found[0][4]}. The first row is the ranker of 725051a. Right items of ten against it, with the 95% interval over the customers; the mean is of the seven changes. "
            "The time is of ONNX Runtime on one thread for the candidates of a request alone, without rows of zeros, the median and the 99th percentile over 300 requests of one bundle of each data set, a mean over the data sets.", "", LIGHTER_RULE, "",
            "| | " + " | ".join(names) + " | mean | passes | p50, p99 ms | nodes |", "|---|" + "---|" * len(names) + "---:|---|---|---:|",
            "| requests | " + " | ".join(f"{f[0]:,}" for f in found) + " | | | | |"]
    for k, system in enumerate(systems):
        cells = [f"{f[5][k]:.2f}" + (f", {c:+.1%} ({a:+.1%} to {b:+.1%})" if k else "") for f, c, a, b in zip(found, change[:, k], low[:, k], high[:, k])]
        passes = change[:, k].mean() >= -.005 and (high[:, k] >= 0).all()
        text.append(f"| {system} | " + " | ".join(cells) + f" | {change[:, k].mean():+.2%} | {'yes' if passes else 'no'} | " + "{:.2f}, {:.2f}".format(*took[:, k].mean(0)) + f" | {nodes[:, k].mean():,.0f} |")
    sh.write(out, text)


LIGHTER_RULE = """The rule, set before the run: on the bundles that chose the ranker, the mean change over the seven data sets is -0.5% or more and no data set's interval lies wholly below 0. Of those that pass, the one whose run takes the least time is taken and counted once on the other bundles. If none passes the 300 trees stay."""


def against(a):
    work, which, name, half = a
    seeds, _, right, d, ats = together.gathered(work, which, name)
    keep = d["period"] % 2 == half
    total = right.sum(2)[keep]
    change, ends = together.against_first(total, d["user"][keep])
    return len(total), change, ends[:, 0], ends[:, 1], f"{seeds} of them", total.mean(0) * 100


# Small shops, made of some of a case's customers


SIZES = (50, 100, 200, 400, 800, 1600, 3200, 6400, 12800)  # customers of a shop
CLASSES = {"none": (0, 0), "1 to 9": (1, 9), "10 to 29": (10, 29), "30 to 99": (30, 99), "100 to 299": (100, 299), "300 to 499": (300, 499), "500 or more": (500, 10**9)}  # by the requests that teach
SMALL_SYSTEMS = ("retrieval order", "today's ranker", "the ranker of here", "linear, drawn to general weights", "best sellers")
JUDGES = 1000  # requests of customers who are not the shop's
RULE = """Written before the run. Every shop is judged by customers who are not in it, asked at their own times with the bundle and the events of the shop, so that a shop of 50 customers has up to 1,000 requests to tell better from worse.
By the requests that teach the ranker, a class of shops keeps the ranker of here if both hold: over the data sets, the mean change of its right items against the retrieval order's is above 0, and in at most one shop of ten is it certainly worse, the 95% interval of the difference wholly below 0.
In a class that fails, the retrieval order takes its place, or the linear ranker that is drawn to general weights if that finds at least 2% more there, since it costs eleven numbers in the build. The general weights are those of the six other data sets, so no shop is judged on weights that its own data set gave."""


def weights_of(a):
    """The linear ranker's weights on the raw features in a case, a mean over the bundles that chose."""
    work, name = a
    some = []
    for f in sorted((work / "read" / name).glob("1-*.npz")):
        with np.load(f) as z:
            d = {k: z[k] for k in ("tcut", "tn", "tx", "ty")}
        rows, n = taught_on(d, 1, None, (.9,), None, False)
        some.append(softmax(d["tx"][rows][:, TREES.columns].astype(np.float64), d["ty"][rows], n)(np.eye(len(TREES.columns))))
    return np.mean(some, 0)


@functools.lru_cache(1)
def case_of(name, data, shops_dir, work):
    """A case of together.py or one of D194's sets, kept for the next shop drawn from it."""
    return again.case(name, shops_dir, work) if name in again.CONFIRM else together.case(name, data, shops_dir, work)


def small(job):
    """What each of SMALL_SYSTEMS finds with the bundle of a shop of n customers of a case, for others' requests and for its own."""
    name, n, k, data, shops_dir, work, w0 = job
    out = work / "small" / name / f"{n}-{k}.npz"
    if out.exists():
        return
    build.SEED = k + 1
    c = case_of(name, data, shops_dir, work)
    at = k % len(c.starts)
    T, end = c.starts[at], [*c.starts[1:], c.starts[-1] + ba.SPAN][at]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < end]
    users, rng = sorted({u for u, _, t in rows if t < T}), np.random.default_rng((n, k))
    if n > len(users) / 2:
        return
    mine = set(rng.choice(users, n, replace=False).tolist())
    theirs = [r for r in rows if r[0] in mine]
    export = [r for r in theirs if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state = fresh.State(theirs, ix, together.YEAR)

    def model(some):
        vecs = build.als_vectors(some, ix, c.als)
        m = build.fold_in_matrix(vecs, c.als["regularization"])
        return vecs, lambda h: build.unit(build.fold_in(m, vecs, h))

    def sources(ts):
        return build.streamed(state, ts, sh.W, True)

    def asked(cut):
        train, valid = slices(export)[CUTS.index(cut)]
        vecs, user_vector = model(train)
        return list(build.ranker_queries(vecs, sources, build.sequences(train, ix), valid, ix, user_vector, build.retained(train, ix, together.YEAR)).values())
    old, new = asked(.8), asked(.9)
    old = [q for q, held in zip(old, np.isin(np.arange(len(old)), np.random.default_rng(build.SEED).choice(len(old), int(len(old) * logistic.RANKER["held_out_share"]), replace=False))) if not held]
    scores = {"best sellers": lambda x: x[:, S]}
    if old and not all(q[1].all() for q in old):
        w, _ = logistic.fit_ranker([(q[0][:, : len(COLUMNS)], q[1]) for q in old])
        scores["today's ranker"] = lambda x: x[:, : len(COLUMNS)] @ w
    general = w0
    if new and not all(q[1].all() for q in new):
        x, y, sizes = np.concatenate([q[0] for q in new]).astype(np.float64), np.concatenate([q[1] for q in new]), np.array([len(q[1]) for q in new])
        scores["the ranker of here"] = (softmax if len(new) < build.LEAST else as_built)(x, y, sizes)
        general = build.fit_linear(x, y, sizes, w0)
    scores["linear, drawn to general weights"] = lambda x: x @ general
    vecs, user_vector = model(export)
    vecs, history, then, rec, had = vecs.astype(np.float64), together.timed(rows, ix), None, [], {u for u, *_ in rows}
    requests = ba.requests(c, T, end)
    order = rng.permutation(len(requests))
    own, others = ([requests[j] for j in order if (requests[j][0] in mine) == whose] for whose in (True, False))
    for whose, some in ((1, own), (0, others)):
        done = 0
        for u, ts, right in some:
            if u not in had or done == JUDGES:
                continue
            h, *_ = history(u, ts)
            if not len(h):
                continue
            if ts != then:
                src, then = sources(ts), ts
            uv = user_vector(h)
            ids, retrieval, x = build.ranker_input(vecs, src, h, uv if uv.any() else None)
            want, x, done = {ix[i] for i in right if i in ix}, x.astype(np.float64), done + 1
            rec.append((whose, len(right), *(len(want & set(ten(retrieval if s == "retrieval order" or s not in scores else scores[s](x), ids).tolist())) for s in SMALL_SYSTEMS)))
    together.save(out, right=np.array(rec, np.int16).reshape(-1, 2 + len(SMALL_SYSTEMS)), about=np.array([len(new), len(export), len(ix)]))
    print(name, n, k, f"{len(new)} requests teach", flush=True)


def by_period(a):
    """Of a shop's period, from what path computed: its start, how many requests teach its bundle's ranker, over how many days, and the right items of each request and of each item, by today's ranker and as built, a mean over the seeds."""
    work, name, at, shops_dir = a
    c = case_of(name, None, shops_dir, work)
    T, seeds, right, items = c.starts[at], sorted((work / "path" / name).glob(f"*-{at}.npz")), 0., {}
    export = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    ids, bought, newest = [None, *sorted({i for _, i, _ in export})], {u: want for u, _, want in ba.requests(c, T, T + ba.SPAN)}, slices(export)[-1][1]
    had = {u for u, *_ in export[: -len(newest)]}
    for f in seeds:
        with np.load(f) as d:
            systems, users = d["systems"].tolist(), d["user"]
            for k, system in enumerate(("today", "as built")):
                for u, top in zip(users.tolist(), d["lists"][:, systems.index(system)].tolist()):
                    for i in {ids[n] for n in top if n} & bought[u]:
                        items.setdefault(i, [0., 0.])[k] += 1 / len(seeds)
            right = right + d["right"][:, [systems.index(s) for s in ("today", "as built")]].sum(2) / len(seeds)
    return T, (T - newest[0][2]) / fresh.DAY, len({u for u, *_ in newest} & had), right, users, items


def periods_table(work, out, shops_dir):
    """Every period of the shops, so that those which lose show."""
    text = ["# The shops period by period", "", f"`rankers.py periods` at {sh.head()}, from what `path` computed: right items of ten, a mean over ALS's seeds, by the ranker before and by the builder's, with bundles built at each period's start. 95% intervals over {sh.RESAMPLES:,} draws of the customers. "
            "The newest tenth of the orders teaches the ranker. The item is the one whose right places fell the most, and how many of them went.", "",
            "| shop | from | the newest tenth | customers in it who had bought before | requests | right before | after | change | 95% | the item that lost most |", "|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for name in [n for n in ba.SHOPS if (work / "path" / n).exists()]:
        ats = sorted({int(f.stem.split("-")[1]) for f in (work / "path" / name).glob("*.npz")})
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            for T, days, teach, right, users, items in ex.map(by_period, [(work, name, at, shops_dir) for at in ats]):
                share, low, high = ba.change_of(right[:, 0], right[:, 1], users)
                was, now = min(items.values(), key=lambda x: x[1] - x[0])
                text.append(f"| {name} | {np.datetime64(T, 'ms').astype('datetime64[D]')} | {days:.0f} days | {teach:,} | {len(users):,} | {right[:, 0].sum():.0f} | {right[:, 1].sum():.0f} | {share:+.1%} | {low:+.1%} to {high:+.1%} | {was:.0f} to {now:.0f} |")
    sh.write(out, text)


def small_table(work, out, weights):
    """Where the ranker of here is worse than the order of retrieval, by the requests that teach it."""
    shops = [(name, int(f.stem.split("-")[0]), dict(np.load(f))) for name in together.CASES for f in sorted((work / "small" / name).glob("*.npz"))]
    text = ["# Rankers of small shops", "", f"`rankers.py small` at {sh.head()}: shops of {', '.join(map(str, SIZES))} customers, drawn from each data set's with all of their events, {len({f.stem.split('-')[1] for f in (work / 'small').glob('*/*.npz')})} of each size, their bundles as build.py makes them. "
            f"The ranker of here is that of c349200, which wrote the rule: it learns from the shop alone, from {build.LEAST} requests on by trees and below by a linear score. A shop on whose newest events nothing teaches gets the retrieval order from it and from today's.", "", "## The rule", "", RULE, "", "## Right items by the requests that teach", "",
            "Of other customers. The change against the retrieval order is of a data set's shops together, and its mean over the data sets that have at least three shops in the class.", "",
            "| requests that teach | shops; data sets | " + " | ".join(SMALL_SYSTEMS[1:]) + " |", "|---|---|" + "---:|" * (len(SMALL_SYSTEMS) - 1)]
    lines = []
    for title, (lo, hi) in CLASSES.items():
        some = [(name, d["right"]) for name, _, d in shops if lo <= d["about"][0] <= hi]
        by = {name: [x[x[:, 0] == 0][:, 2:].sum(0) for n, x in some if n == name] for name in together.CASES}
        by = {name: np.sum(v, 0) for name, v in by.items() if len(v) >= 3}
        if not by:
            continue
        change = np.mean([v / max(v[0], 1) - 1 for v in by.values()], 0)
        text.append(f"| {title} | {len(some)}; {len(by)} | " + " | ".join(f"{x:+.1%}" for x in change[1:]) + " |")
        for j, system in ((2, "the ranker of here"), (3, "linear, drawn to general weights"), (1, "today's ranker")):
            tally = []
            for whose in (0, 1):
                d = [x[x[:, 0] == whose][:, 2:].astype(float) for _, x in some]
                d = [x[:, j] - x[:, 0] for x in d if len(x)]
                worse = [(x.sum() < 0, x.sum() > 0, x.mean() + 1.96 * x.std() / len(x) ** .5 < 0) for x in d]
                tally.append((len(d), *np.mean(worse, 0)) if d else (0, 0, 0, 0))
            lines.append(f"| {title} | {system} | {tally[0][0]} | {tally[0][1]:.0%} | {tally[0][2]:.0%} | {tally[0][3]:.0%} | {tally[1][0]} | {tally[1][1]:.0%} | {tally[1][2]:.0%} |")
    text += ["", "## How often it is worse than the retrieval order", "", "The share of the shops where a ranker has fewer right items than the retrieval order, more, and certainly fewer. Judged by other customers, and by the shop's own in the 28 days after the build, as a shop would see it. The rest have as many.", "",
             "| requests that teach | ranker | shops | fewer | more | certainly fewer | shops with requests of their own | fewer, by their own | more, by their own |", "|---|---|---:|---:|---:|---:|---:|---:|---:|", *lines, "",
             "## By data set", "", "The change of the ranker of here, and of the linear one drawn to general weights, against the retrieval order's right items per 100 requests of other customers.", "",
             "| requests that teach | " + " | ".join(together.CASES) + " |", "|---|" + "---|" * len(together.CASES)]
    for title, (lo, hi) in CLASSES.items():
        cells = []
        for name in together.CASES:
            x = [d["right"][d["right"][:, 0] == 0] for n, _, d in shops if n == name and lo <= d["about"][0] <= hi]
            v, m = (np.sum([q[:, 2:].sum(0) for q in x], 0), sum(map(len, x))) if x else (None, 0)
            cells.append(f"{len(x)} shops: {v[0] / m * 100:.2f}, {v[2] / max(v[0], 1) - 1:+.0%}, {v[3] / max(v[0], 1) - 1:+.0%}" if m else "")
        text.append(f"| {title} | " + " | ".join(cells) + " |")
    names = [*COLUMNS, *CHOSEN]
    text += ["", "## The general weights", "", "What the linear ranker learns from each data set, a mean over the bundles that chose, and the mean of them, which build.py has as GENERAL.", "",
             "| | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names), *(f"| {name} | " + " | ".join(f"{x:.2f}" for x in w) + " |" for name, w in {**weights, "the mean": np.mean(list(weights.values()), 0)}.items())]
    sh.write(out, text)


# How much of a shop's gain hangs on how its items are numbered


NUMBERED = "uci"  # its orders have the most lines
DRAWS = {"2": "other IDs, draw 2", "3": "other IDs, draw 3", "4": "other IDs, draw 4", "a": "the lines of an order in another order, draw a", "b": "the lines of an order in another order, draw b"}


def numbered(a):
    """path of the shop with its items under other IDs, or with the same IDs and the lines of one moment, which stand by a hash of the item's, in another order."""
    draw, at, shops_dir, work = a
    shops, _ = sh.load(shops_dir)
    inputs, event_id = shops.inputs, fresh.event_id
    if draw.isdigit():
        shops.inputs = lambda rows, cut, _: inputs(rows, cut, int(draw))
    else:
        fresh.event_id = lambda user, item, ts: event_id(user, draw + item, ts)
    try:
        path((NUMBERED, at, None, shops_dir, work / "numbering" / draw, 1, False, "path"))
    finally:
        shops.inputs, fresh.event_id = inputs, event_id


def numbering_table(work, out):
    rows = ["| | right before | now | change | 95% |", "|---|---:|---:|---:|---|"]
    kinds = [(f"the comparison's IDs, ALS's seed {seed}", work, seed) for seed in (1, 2, 3)] + [(f"{what}, ALS's seed 1", work / "numbering" / draw, 1) for draw, what in DRAWS.items()]
    for what, at, seed in kinds:
        right, users = [], []
        for f in sorted((at / "path" / NUMBERED).glob(f"{seed}-*.npz")):
            with np.load(f) as d:
                right.append(d["right"][:, [d["systems"].tolist().index(s) for s in ("today", "as built")]].sum(2).astype(float))
                users.append(d["user"])
        x = np.concatenate(right)
        share, low, high = ba.change_of(x[:, 0], x[:, 1], np.concatenate(users))
        rows.append(f"| {what} | {x[:, 0].sum():,.0f} | {x[:, 1].sum():,.0f} | {share:+.1%} | {low:+.1%} to {high:+.1%} |")
    sh.write(out, [f"# `{NUMBERED}` with its items numbered otherwise", "", f"`rankers.py numbering` at {sh.head()}, from what `path` computed of the {len(right)} periods of 28 days: right items of ten by the ranker before and by the builder's. An item's ID enters at three places: the numbers from which ALS starts, the order of equals, and the order of the lines of one moment, "
                   f"which says which ten lines of a large order count as the customer's latest. 95% intervals over {sh.RESAMPLES:,} draws of the customers, who are the same in every row.", "", *rows])


# A customer's own items in a small shop


AUTO_SIZES = (200, 400, 800, 1600)  # customers of a shop


def small_auto(job):
    """The right items of `own` "auto" with the bundle of a shop of n customers of a case, by the ranker and the shift of before D160 and by build.py's, for other customers who buy again or anew in the 28 days from the build."""
    name, n, k, shops_dir, work = job
    out = work / "small-auto" / name / f"{n}-{k}.npz"
    if out.exists():
        return
    build.SEED = k + 1
    c = case_of(name, None, shops_dir, work)
    T = c.starts[k % len(c.starts)]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + ba.SPAN]
    users, rng = sorted({u for u, _, t in rows if t < T}), np.random.default_rng((n, k))
    if n > len(users) / 2:
        return
    mine = set(rng.choice(users, n, replace=False).tolist())
    export = [r for r in rows if r[0] in mine and r[2] < T]
    ix = {i: j for j, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state = fresh.State(export, ix, c.retention)

    def model(some):
        vecs = build.als_vectors(some, ix, c.als)
        m = build.fold_in_matrix(vecs, c.als["regularization"])
        return vecs, lambda h: build.unit(build.fold_in(m, vecs, h))

    def sources(ts):
        return build.streamed(state, ts, sh.W, True)

    def asked(cut):
        (train, labels), lessons = slices(export)[CUTS.index(cut)], {}
        vecs, user_vector = model(train)
        queries = build.ranker_queries(vecs, sources, build.sequences(train, ix), labels, ix, user_vector, build.retained(train, ix, c.retention), build.MOST, lessons)
        return list(queries.values()), list(lessons.values())
    old, lessons = asked(.8)
    held = np.isin(np.arange(len(old)), np.random.default_rng(build.SEED).choice(len(old), int(len(old) * logistic.RANKER["held_out_share"]), replace=False)) if old else []
    new, later = asked(.9)
    own = build.own_weights(later, build.unseen_scores(later, len(COLUMNS) + 3, len(new) >= build.LEAST))
    if own is None or not old or not any(q[-1].any() for q in lessons):
        return  # nobody bought again: "auto" shows no own item, before or now
    w, b = logistic.fit_ranker([(q[0][:, : len(COLUMNS)], q[1]) for q, out_ in zip(old, held) if not out_])
    then = [*range(len(COLUMNS)), -1]  # the columns of an own item's features before D161, and the times bought
    v, a = build.fit_logistic(np.concatenate([q[-2][:, then] for q in lessons]), np.concatenate([q[-1] for q in lessons]))
    scores = [q[0][:, : len(COLUMNS)].astype(np.float64) @ w + b for q in lessons]
    tops = [np.argsort(-s, kind="stable")[: sh.K] for s in scores]
    shift = build.level(np.concatenate([s[t] for s, t in zip(scores, tops)]), np.concatenate([q[1][t] for q, t in zip(lessons, tops)]))
    graph, stats = build.train_ranker(new, len(COLUMNS) + 3)
    ranker = build.session(graph.SerializeToString())
    ways = [(lambda x: x[:, : len(COLUMNS)].astype(np.float64) @ w + b + shift, lambda x: x[:, then].astype(np.float64) @ v + a),
            (lambda x: ranker.run(["score"], {"features": x})[0], lambda x: build.own_scores(own, x))]
    vecs, user_vector = model(export)
    vecs, history, src, had, wanted, rec = vecs.astype(np.float64), together.timed(rows, ix), sources(T), set(), {}, []
    for u, i, t in rows:
        if t < T:
            had.add(u)
        else:
            wanted.setdefault(u, set()).add(ix.get(i, 0))
    for u in rng.permutation(sorted(had & wanted.keys() - mine))[:JUDGES].tolist():
        h = history(u, T)[0].tolist()
        if not h:
            continue
        uv = user_vector(h)
        uv = uv if uv.any() else None
        ids, _, x = build.ranker_input(vecs, src, h, uv)
        bought, mine_x = build.own_input(vecs, src, h, uv)
        right = np.isin(np.concatenate([ids, bought]), list(wanted[u] - {0}))
        rec.append([(right[t].sum(), (t >= len(ids)).sum()) for t in (np.argsort(-np.concatenate([of_new(x), of_own(mine_x)]), kind="stable")[: sh.K] for of_new, of_own in ways)])
    together.save(out, right=np.array(rec, np.int16), taught=stats["requests"])
    print(name, n, k, f"{stats['model']}, {stats['requests']} requests teach", np.mean(rec, 0)[:, 0].round(3), flush=True)


def small_auto_table(work, out):
    rows = ["| shops drawn from | shops | requests that teach, the least, the median and the most | right before | now | change | 95%, over the shops | own items shown, before and now |", "|---|---:|---|---:|---:|---:|---|---|"]
    for name in ba.SHOPS:
        some = [np.load(f) for f in sorted((work / "small-auto" / name).glob("*.npz"))]
        some = [(d["right"].astype(float), int(d["taught"])) for d in some if d["taught"] < build.LEAST]
        right, taught = np.array([x[:, :, 0].sum(0) for x, _ in some]), [n for _, n in some]
        share, low, high = ba.change_of(right[:, 0], right[:, 1], np.arange(len(some)))
        of = sum(len(x) for x, _ in some)
        shown = sum(x[:, :, 1].sum(0) for x, _ in some) / of
        rows.append(f"| {name} | {len(some)} | {min(taught)}, {np.median(taught):.0f}, {max(taught)} | " + " | ".join(f"{x:.4f}" for x in right.sum(0) / of) + f" | {share:+.1%} | {low:+.1%} to {high:+.1%} | {shown[0]:.1f}, {shown[1]:.1f} |")
    sh.write(out, ["# `own` \"auto\" in small shops", "", f"`rankers.py small-auto` at {sh.head()}: shops of {', '.join(map(str, AUTO_SIZES))} customers drawn from the three shops' with all of their orders, so that fewer than {build.LEAST} requests teach and the ranker is a linear score drawn to general weights (D162). "
                   f"Right items among the ten of `\"auto\"`, bought before or not, for up to {JUDGES:,} customers of the same shop who are not in the small one, asked at the start of 28 days in which they buy, by the small shop's bundle and events and their own histories. "
                   f"Before is the ranker of 44d18aa with its shift and now is build.py's, both worked out in one process. 95% intervals over {sh.RESAMPLES:,} draws of the shops.", "", *rows])


# The confirmation


CATEGORIES = ("Cell_Phones_and_Accessories", "Patio_Lawn_and_Garden")  # D164's, by the rule of D146
SHOPS = again.CONFIRM  # X5 and Ta-Feng
HERE = pathlib.Path(__file__).resolve().parent
REST = 1  # X5's customers whose ID has a SHA-256 that leaves this when divided by again.PART, where D194 read those that leave 0
SIDES = {"old": "44d18aa", "middle": "e0b7800"}  # what stood before the ranker of trees, and that ranker on the settings of ALS that stood; the third side is here
TOGETHER = "the categories together"
WITHOUT, AUTO = "without own", "own auto"
SMALL_SIZES, SMALL_OF = SIZES[:6], 16  # customers of a small shop drawn from X5's, and how many shops of each size
ALONE, DRAWN = "the ranker of here", "linear, drawn to general weights"  # of SMALL_SYSTEMS; the first learns from the shop alone where fewer than build.LEAST requests teach
SMALL_ASKED = ("retrieval order", ALONE, DRAWN)
SMALL_CLASSES = {"no request": (0, 0), "1 to 9": (1, 9), "10 to 99": (10, 99), f"100 to {build.LEAST - 1}": (100, build.LEAST - 1), "small shops": (1, build.LEAST - 1)}
GROUPS = {"all": (1, 10**9), **{name: (n, n if n == 1 else 10**9) for name, n in again.GROUPS.items()}}  # orders of the customer before the request


def anew(job):
    """The answers of the bundle that one of the trees builds for 28 days of a category, asked for each event whose customer has a history, before the gateway gets it."""
    work, c, k, tag, tree, files, events, had = job
    path = work / c / f"{tag}-{k}.json"
    if path.exists():
        return
    began = time.time()
    with tempfile.TemporaryDirectory(dir=work) as d:
        at = pathlib.Path(d)
        version = sh.bundle(tree, files, at / "bundle", "Shop", again.SEEDS[k % len(again.SEEDS)], **sh.SHOP)
        ranker, got = again.ranker_of(at / "bundle" / version), ba.replayed(tree, at, version, own.preloads(files), events, had)
    path.with_suffix(".new").write_text(json.dumps({"ranker": ranker, "lists": got}))
    path.with_suffix(".new").rename(path)
    print(c, tag, k, f"{len(got)} requests, {time.time() - began:.0f} s", flush=True)


def periods(data, work, c):
    """Of a category, for each of its bundles: the files, the events of its 28 days, and which of these ask."""
    rows, first, starts, had = ba.of_category(data, c)
    events = rows[first:]
    ends = np.searchsorted([t for *_, t in events], [*starts, events[-1][2] + 1])
    return [(files, events[a:b], had[a:b]) for files, a, b in zip(ba.exports(work, c, rows, starts), ends, ends[1:])]


def orders_before(files, events, had):
    """The orders, so the different times, of the 365 days before each of the events that ask."""
    of, out = {}, []
    for s in ("train", "valid", "test"):
        for u, _, t in build.read_split(files, s, "Shop"):
            of.setdefault(u, set()).add(t)
    for (u, _, t), ask in zip(events, had):
        if ask:
            out.append(sum(t - together.YEAR <= x < t for x in of[u]))
        of.setdefault(u, set()).add(t)
    return out


class Asked(NamedTuple):
    """The requests of a set of data: their customers, the orders of these before, and by way and side the request and the item of each right place, over so many seeds."""

    users: np.ndarray
    orders: np.ndarray
    right: dict
    rankers: dict  # {side: of each bundle again.ranker_of}
    seeds: int = 1

    def change(self, how, k, sides=("old", "new")):
        """Of the requests k: the right items of each by the first side and by the second, the change with its 95% interval over the customers, and that over the items bought, or None if the first has none."""
        (before, was), (after, now) = ((np.bincount(q, minlength=len(k))[k] / self.seeds, i[k[q]]) for q, i in (self.right[how][tag] for tag in sides))
        if not before.any():
            return None
        names, of = np.unique(np.concatenate([was, now]), return_inverse=True)
        old, new = (np.bincount(some, minlength=len(names)).astype(float) for some in np.split(of, [len(was)]))
        return before, after, ba.change_of(before, after, self.users[k]), ba.change_of(old, new, names)[1:]


def pairs(some):
    """Two arrays of a list of requests and items."""
    return np.array([q for q, _ in some], int), np.array([i for _, i in some], str)


def of_category(work, c, some, sides):
    """The requests of a category, whose one right item is their event's."""
    asked = [e for _, events, had in some for e, ask in zip(events, had) if ask]
    got = {tag: [json.loads((work / c / f"{tag}-{k}.json").read_text()) for k in range(len(some))] for tag in sides}
    right = {tag: pairs([(q, i) for q, ((_, i, _), top) in enumerate(zip(asked, [top for d in ds for top in d["lists"]], strict=True)) if i in top]) for tag, ds in got.items()}
    return Asked(np.array([u for u, *_ in asked]), np.concatenate([orders_before(*p) for p in some]), {WITHOUT: right}, {tag: [d["ranker"] for d in ds] for tag, ds in got.items()})


def together_of(parts):
    """The requests of some categories, whose customers and items have nothing to do with one another."""
    starts, (first, *_) = np.cumsum([0, *(len(a.users) for a in parts.values())]), parts.values()
    right = {tag: tuple(np.concatenate(x) for x in zip(*((a.right[WITHOUT][tag][0] + at, [f"{c} {i}" for i in a.right[WITHOUT][tag][1]]) for (c, a), at in zip(parts.items(), starts)))) for tag in first.right[WITHOUT]}
    return Asked(np.concatenate([[f"{c} {u}" for u in a.users] for c, a in parts.items()]), np.concatenate([a.orders for a in parts.values()]), {WITHOUT: right}, {})


def of_shop(work, name, sides):
    """The requests of X5 or Ta-Feng in its last 28 days, for which every item is right that the customer buys in them."""
    to, T, users, _, bought, _ = again.written(work, HERE, name, 1)
    seeds = [json.loads((to / f"{seed}.json").read_text()) for seed in again.SEEDS]
    right = {how: {tag: pairs([(q, i) for d in seeds for q, (u, items) in enumerate(zip(users, d[f"{tag}, {how}"], strict=True)) for i, *_ in items if i in bought[u]]) for tag in sides} for how in again.ASKED}
    orders = {}
    for u, _, t in again.case(name, HERE, work).rows:
        if t < T:
            orders.setdefault(u, set()).add(t)
    return Asked(np.array(users), np.array([len(orders[u]) for u in users]), right, {tag: [d[f"{tag}, ranker"] for d in seeds] for tag in sides}, len(seeds))


def small_shops(work):
    """Of the small shops drawn from X5's customers, by how many requests taught their rankers: the shops, and the right items of each for other customers by the retrieval order, by what the shop alone teaches and by that drawn to the general weights."""
    of = {name: [] for name in SMALL_CLASSES}
    for f in sorted((work / "small" / SHOPS[0]).glob("*.npz")):
        with np.load(f) as d:
            right = d["right"][d["right"][:, 0] == 0][:, 2:].sum(0).astype(float)
            for name, (lo, hi) in SMALL_CLASSES.items():
                if lo <= d["about"][0] <= hi:
                    of[name].append(right[[SMALL_SYSTEMS.index(s) for s in SMALL_ASKED]])
    return {name: np.array(x).reshape(-1, len(SMALL_ASKED)) for name, x in of.items()}


def rule(ends, gain):
    """The rule of a step of D164, given {(data, way, group): the 95% interval of the change over the side before}: a gain for all customers of the data gain, no loss of a part, and "auto" as good as before."""
    parts = [(f"{c}, all customers: the interval lies above 0", ends[c, WITHOUT, "all"][0] > 0) for c in gain]
    parts += [(f"{c}, {'all customers' if g == 'all' else 'customers with ' + g}: the interval does not lie wholly below 0", high >= 0) for (c, how, g), (_, high) in ends.items() if how == WITHOUT and c != TOGETHER and not (c in gain and g == "all")]
    return parts + [(f"{c}, all customers, `own` \"auto\": the interval lies above {again.MARGIN:.0%}", ends[c, AUTO, "all"][0] > again.MARGIN) for c in SHOPS]


def span(low, high):
    return f"{low:+.1%} to {high:+.1%}"


def changes(found, sides):
    """The table of the changes from the first side to the second, and their 95% intervals over the customers by data, way and group."""
    ends, rows = {}, ["| data | asked | customers with | requests | customers | before | after | change | 95%, over the customers | 95%, over the items |", "|---|---|---|---:|---:|---:|---:|---:|---|---|"]
    for c, asked in found.items():
        for how in asked.right:
            for g, (lo, hi) in GROUPS.items():
                k = (asked.orders >= lo) & (asked.orders <= hi)
                if (got := asked.change(how, k, sides)) is None:
                    continue
                before, after, (share, *ends[c, how, g]), items = got
                rows.append(f"| {c} | {how} | {'one order or more' if g == 'all' else g} | {k.sum():,} | {len(set(asked.users[k])):,} | {before.mean():.4f} | {after.mean():.4f} | {share:+.1%} | {span(*ends[c, how, g])} | {span(*items)} |")
    return rows, ends


def confirm(a):
    """Applies D164's rule to two categories and two shops: to the ranker of trees and, given the side between, to the settings of ALS that a build of here tries."""
    commit, data, categories = None if a.made_up else again.registered(a.registered), a.data.resolve(), a.made_up or CATEGORIES
    trees = {"old": a.old.resolve(), **({"middle": a.middle.resolve()} if a.middle else {}), "new": sh.ROOT}
    names = {tag: SIDES.get(tag) or commit or f"{sh.head()}, a rehearsal" for tag in trees}
    for tag, tree in trees.items():
        if tag in SIDES and sh.head(tree) != SIDES[tag]:
            sys.exit(f"{tree} is at {sh.head(tree)}, and D164 asks for {SIDES[tag]}")
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=tree, check=True)
    sums = again.fetched(data, a.made_up) | {f"{c}.{s}": build.sha256(data / f"{c}.{s}.csv.gz") for c in categories for s in ("train", "valid", "test")}
    again.held_to(a.work, {**names, "files": sums})
    again.orders_of_sets(data, a.work, REST)
    for name in SHOPS:
        again.written(a.work, HERE, name, 1)  # before the processes read it
    some = {c: periods(data, a.work, c)[: a.periods if a.made_up else None] for c in categories}
    with ProcessPoolExecutor(a.jobs) as ex:
        asked = [ex.submit(again.through, (name, 1, seed, trees, HERE, a.work)) for seed in again.SEEDS for name in SHOPS]
        asked += [ex.submit(anew, (a.work, c, k, tag, tree, *p)) for c in categories for k, p in enumerate(some[c]) for tag, tree in trees.items()]
        asked += [ex.submit(small, (SHOPS[0], n, k, data, HERE, a.work, np.array(build.GENERAL))) for k in range(2 if a.made_up else SMALL_OF) for n in SMALL_SIZES]
        for f in asked:
            f.result()
    if a.stop:
        return
    found = {c: of_category(a.work, c, some[c], trees) for c in categories}
    found |= {TOGETHER: together_of(found)} | {name: of_shop(a.work, name, trees) for name in SHOPS}
    steps = [("The ranker of trees", ("old", "middle" if a.middle else "new"), (TOGETHER, SHOPS[0]))]
    if a.middle:
        steps += [("The settings of ALS that a build tries", ("middle", "new"), (TOGETHER,)), ("Both, in no rule", ("old", "new"), ())]
    text, stands = [], True
    for title, sides, gain in steps:
        rows, ends = changes(found, sides)
        text += [f"## {title}", "", "Before is {}, and after is {}.".format(*(names[tag] for tag in sides)), "", *rows, ""]
        if gain:
            judged = rule(ends, gain)
            holds = all(ok for _, ok in judged)
            text += ["The rule, without `own` but where it says `\"auto\"`:", "", *(f"- {what}: **{'holds' if ok else 'does not hold'}**" for what, ok in judged), ""]
            if not a.made_up:
                text += [f"{title}: **{'confirmed' if holds else 'not confirmed'}**." if stands else f"{title}: **not judged**, since the step before does not hold.", ""]
            stands &= holds
    kinds = ["| data | bundles | " + " | ".join(names.values()) + " |", "|---|---:|" + "---|" * len(names)]
    for c, asked in found.items():
        if asked.rankers:
            cells = []
            for bundles in asked.rankers.values():
                (models, taught, als), n = zip(*bundles), len(bundles)
                cells.append("; ".join([", ".join(f"{some.count(x)} {what}{x}" for x in dict.fromkeys(some)) for what, some in (("", models), ("on ALS ", als))] + [f"{min(taught):,} to {max(taught):,} requests"]))
            kinds.append(f"| {c} | {n} | " + " | ".join(cells) + " |")
    shops = ["| requests that teach | shops | against the retrieval order: the shop alone | drawn to general weights | drawn against alone | 95%, over the shops |", "|---|---:|---:|---:|---:|---|"]
    for name, right in small_shops(a.work).items():
        if not len(right) or not right[:, 1].any():
            shops.append(f"| {name} | {len(right)} | | | | |")
            high = 0.
            continue
        plain, alone, drawn = right.sum(0)
        share, low, high = ba.change_of(right[:, 1], right[:, 2], np.arange(len(right)))
        shops.append(f"| {name.replace('small shops', f'1 to {build.LEAST - 1}')} | {len(right)} | {alone / plain - 1:+.1%} | {drawn / plain - 1:+.1%} | {share:+.1%} | {span(low, high)} |")
    sh.write(a.out, ["# A rehearsal of D164's run" if a.made_up else "# D164's run: the ranker of trees on two more Amazon categories, X5's other customers, and Ta-Feng, which had been read before", "",
                     (f"`rankers.py confirm --made-up` at {sh.head()}: a rehearsal, on two shops that a program made up and on a category that had a part in the choice. It shows that the program runs and confirms nothing."
                      if a.made_up else f"`rankers.py confirm` as registered at {commit}. The rule is D164's.")
                     + f" Right items among the ten a request, by the builder and the gateway of each side, and the change with its 95% interval over {sh.RESAMPLES:,} draws of the customers. Of a category a request for each event of its test file whose customer had one in the 365 days before, the bundles built every 28 days; "
                     f"of a shop one for each customer who buys in its last 28 days, a mean over {len(again.SEEDS)} seeds of ALS. Asked without `own` a list holds nothing that the customer had, but for customers with more than 500 lines: the gateway reads their newest 500, so an older item can be in it. The last column draws the items that were bought in place of the customers; it is wider where few items carry the change, and in no rule.", "", *text,
                     "## The rankers", "", "What each build says of its own (D160, D162): what it is, the factors, the regularization and alpha of ALS, and how many requests taught it.", "", *kinds, "",
                     "## Small shops", "", f"Shops of {', '.join(map(str, SMALL_SIZES))} customers drawn from {SHOPS[0]}'s with all of their orders, judged by other customers, as `rankers.py small` has it (D162), on the settings of ALS that stood.", "", *shops, "",
                     f"By itself: small shops drawn from {SHOPS[0]}, 1 to {build.LEAST - 1} requests teach: the interval of the ranker drawn to general weights against what the shop alone teaches does not lie wholly below 0: **{'holds' if high >= 0 else 'does not hold'}**.", "",
                     "## The data", "", *(f"- {name}: SHA-256 `{x}`" for name, x in sums.items())])


ROUNDS = 3
LINES = {"1 line": (1, 1), "2 to 5": (2, 5), "6 to 20": (6, 20), "21 or more": (21, 10**9)}
PLACES = {"1 to 10": (1, 10), "11 to 100": (11, 100), "101 to 1,000": (101, 1000), "beyond": (1001, 10**9), "not sold": (0, 0)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Where wanted items are lost, and what other rankers make of the candidates (D160 to D164).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("read", "path"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("--data", type=pathlib.Path, required=True)
        s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        s.add_argument("--case", nargs="+", choices=together.CASES, default=together.CASES)
        s.add_argument("--seed", nargs="+", type=int, default=[1, 2, 3])
        s.add_argument("--at", nargs="+", type=int)
        s.add_argument("--half", type=int, choices=(0, 1))
        if step == "path":
            s.add_argument("--kept", action="store_true", help="the first bundle of each case, asked to the end")
            s.add_argument("--models", choices=("path", "lighter"), default="path")
    for step in ("lost", "paths"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
    for step in ("periods", "numbering"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s = sub.add_parser("small-auto")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s.add_argument("--of", type=int, default=6, metavar="N", help="shops of each case and size")
    s = sub.add_parser("lighter")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--models", choices=("lighter",), default="lighter")
    s.add_argument("--half", type=int, choices=(0, 1), default=0)
    s = sub.add_parser("cost")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s = sub.add_parser("small")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--data", type=pathlib.Path, required=True)
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s.add_argument("--of", type=int, default=16, metavar="N", help="shops of each case and size")
    for step in ("fit", "table"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step == "table":
            s.add_argument("out", type=pathlib.Path)
        s.add_argument("--models", choices=SETS, required=True)
        s.add_argument("--half", type=int, choices=(0, 1))
        s.add_argument("--case", nargs="+", choices=together.CASES, default=together.CASES)
        s.add_argument("--seed", nargs="+", type=int, default=[1])
    s = sub.add_parser("confirm")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--middle", type=pathlib.Path, metavar="TREE", help="the side between, for the second step")
    which = s.add_mutually_exclusive_group(required=True)
    which.add_argument("--registered", metavar="COMMIT", help="the commit that registers the rule and this program")
    which.add_argument("--made-up", nargs="+", choices=together.AMAZON, metavar="CATEGORY", help="a rehearsal")
    s.add_argument("--periods", type=int, metavar="N", help="of a rehearsal, how many bundles of each category")
    s.add_argument("--jobs", type=int, default=3, help="how many bundles are built at a time")
    s.add_argument("--stop", action="store_true", help="ask for every answer and count nothing")
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step in ("read", "path"):
        a.shops = a.shops.resolve()
        todo = [(name, at, a.data, a.shops, a.work, seed) for seed in a.seed for name in a.case for at in (a.at or range(len(together.case(name, a.data, a.shops, a.work).starts))) if a.half in (None, at % 2)]
        if a.step == "path":
            todo = [(*job, a.kept, a.models) for job in todo if job[1] == 0 or not a.kept]
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map(read if a.step == "read" else path, todo))
    if a.step == "fit":
        stems = [(name, f) for name in a.case for f in sorted((a.work / "read" / name).glob("*.npz")) if int(f.stem.split("-")[0]) in a.seed and a.half in (None, int(f.stem.split("-")[1]) % 2)]
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map(fit, [(a.work, name, f.stem, a.models) for name, f in stems]))
    if a.step == "table":
        table(a.work, a.out, a.models, a.case, a.seed, a.half)
    if a.step == "lighter":
        lighter(a.work, a.out, a.models, a.half)
    if a.step == "small":
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            weights = dict(zip(together.CASES, ex.map(weights_of, [(a.work, name) for name in together.CASES])))
            general = {name: np.mean([w for other, w in weights.items() if other != name], 0) for name in weights}
            list(ex.map(small, [(name, n, k, a.data, a.shops.resolve(), a.work, general[name]) for k in range(a.of) for name in together.CASES for n in SIZES]))
        small_table(a.work, a.out, weights)
    if a.step == "numbering":
        starts = len(together.case(NUMBERED, None, a.shops.resolve(), a.work).starts)
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map(numbered, [(draw, at, a.shops.resolve(), a.work) for draw in DRAWS for at in range(starts)]))
        numbering_table(a.work, a.out)
    if a.step == "small-auto":
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map(small_auto, [(name, n, k, a.shops.resolve(), a.work) for name in ba.SHOPS for k in range(a.of) for n in AUTO_SIZES]))
        small_auto_table(a.work, a.out)
    if a.step == "confirm":
        confirm(a)
    if a.step == "periods":
        periods_table(a.work, a.out, a.shops.resolve())
    if a.step == "cost":
        a.old, a.shops = a.old.resolve(), a.shops.resolve()
        cost(a)
    if a.step in ("lost", "paths"):
        globals()[a.step](a.work, a.out)
