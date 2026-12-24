"""What counts of the items that customers buy together find, by how they are
weighed and read (docs/DECISIONS.md, D150 to D154).

usage: together.py alone|ease WORK --data DATA --shops DIR [--case NAME...] [--at N...]
       together.py path WORK --data DATA --shops DIR [--case NAME...] [--at N...] [--seed N...] [--kept] [--few]
       together.py gateway WORK OUT --old TREE --shops DIR [--case NAME...] [--every N]
       together.py confirm DATA WORK OUT --old TREE [--category C...] [--stop]
       together.py table WORK OUT

DATA holds the files of make data. DIR is tools/bundle of a worktree at
aeedcf5, whose shops.py downloads and cuts the orders of three shops; no line
at or after a shop's validation cut is kept. WORK keeps what the steps
compute, none of which enters the repository, and the same command goes on
after a stop.

The bundles and the requests are those of bundle_age.py: what README.md's Your
own data makes of the events of the three years before a time T, for each T of
a case, and the requests of the 28 days from T. alone asks each way of
counting for its own ten best items, without the ranker, and counts the right
ones. ease does so for EASE (Steck, 2019), as an upper mark. path puts each of
DESIGNS in the place of the ranker's co-occurrence source, teaches the ranker
on it as build.py does and counts the right items of the lists that it makes.
gateway runs the builder and the gateway of TREE, with bin/gateway built in it,
and of here on the shops' periods, and confirm on two categories, with the
rule that is registered for them. table writes what alone, ease and path
found. OUT must not exist.
"""

import argparse
import bisect
import csv
import datetime
import gzip
import io
import math
import os
import pathlib
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import fresh
import short_histories as sh

import numpy as np
import scipy.linalg
import scipy.sparse as sp

AMAZON = ("Video_Games", "Musical_Instruments", "Baby_Products", "Industrial_and_Scientific")
CASES = [*AMAZON, *ba.SHOPS]
YEAR = 365 * fresh.DAY
SPAN = build.COOC_WINDOW


def case(name, data, shops_dir, work):
    if name not in AMAZON:
        return ba.case(name, data, shops_dir, work)
    rows, _, starts, _ = ba.of_category(data, name)
    return ba.Case(rows, starts, False, build.BASELINE_ALS, kept=(0,))


# Pairs: how often two items go together, a symmetric matrix by internal ID


class Orders:
    """The events rows as matrices of ones: who has bought what (by customer) and what was in each order, the orders by customer, then time."""

    def __init__(self, rows, ix):
        n = len(ix) + 1
        rows = sorted({(u, t, ix[i]) for u, i, t in rows})
        users, orders = {}, {}
        at = np.array([(users.setdefault(u, len(users)), orders.setdefault((u, t), len(orders)), i) for u, t, i in rows])
        self.of = np.zeros(len(orders), int)  # each order's customer
        self.of[at[:, 1]] = at[:, 0]
        self.customers, self.orders = (ones(at[:, k], at[:, 2], size, n) for k, size in ((0, len(users)), (1, len(orders))))
        self.lines = np.bincount(at[:, 0])
        self.n = np.asarray(self.customers.sum(0)).ravel()  # each item's customers


def ones(rows, cols, m, n):
    x = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(m, n))
    x.sum_duplicates()
    x.data[:] = 1
    return x


def positions(rows, ix, weight):
    """Today's table before its cut to 50: pairs at most SPAN places apart in a customer's sequence, in which the lines of one order lie by ID."""
    n, a, b, w = len(ix) + 1, [], [], []
    for u, seq in build.sequences(rows, ix).items():
        s = np.array(seq)
        for d in range(1, min(SPAN + 1, len(s))):
            keep = s[d:] != s[:-d]
            a.append(s[d:][keep])
            b.append(s[:-d][keep])
            w.append(np.full(keep.sum(), weight[u], np.float32))
    m = sp.csr_matrix((np.concatenate(w), (np.concatenate(a), np.concatenate(b))), shape=(n, n))
    return (m + m.T).tocsr()


def pairs(o, how, weight):
    """how: the items of a customer, of an order, or of orders at most SPAN apart; each customer's pairs times weight."""
    if how == "customer":
        x = sp.diags(np.sqrt(weight).astype(np.float32)) @ o.customers
        m = x.T @ x
    else:
        w = weight[o.of]
        m = o.orders.T @ sp.diags(w.astype(np.float32)) @ o.orders
        for d in range(1, SPAN + 1) if how == "orders" else ():
            same = np.flatnonzero(o.of[d:] == o.of[:-d])
            one = o.orders[same + d].T @ sp.diags(w[same].astype(np.float32)) @ o.orders[same]
            m = m + one + one.T
    m = m.tocsr()
    m.setdiag(0)
    m.eliminate_zeros()
    return m


# Weights: what a pair counts for


def times(m, left, right):
    return (sp.diags(left.astype(np.float32)) @ m @ sp.diags(right.astype(np.float32))).tocsr()


def cosine(m, n, prior):
    m = m.tocoo()
    return sp.csr_matrix((m.data / (np.sqrt(n[m.row] * n[m.col]) + prior), (m.row, m.col)), shape=m.shape, dtype=np.float32)


def lift(m, n, customers, prior):
    """The logarithm of how much more often than by chance, prior customers added to both, 0 where it is less."""
    m = m.tocoo()
    w = np.log((m.data + prior) / (n[m.row] * n[m.col] / customers + prior))
    k = w > 0
    return sp.csr_matrix((w[k], (m.row[k], m.col[k])), shape=m.shape, dtype=np.float32)


def bm25_customers(o):
    """The square of the weight that implicit's BM25 gives a customer, by their number of items."""
    return (np.log(np.count_nonzero(o.n)) - np.log1p(np.asarray(o.customers.sum(1)).ravel())) ** 2


def bm25(m, n, k1, b):
    """implicit's BM25Recommender on ones, given the pairs weighed by bm25_customers."""
    g = np.where(n > 0, (k1 + 1) / (k1 * (1 - b + b * n / n[n > 0].mean()) + 1), 0)
    return times(m, g, g)


def cut(m, k):
    """The k highest of each row, ties to the lower ID, and 1 / (r + 1) for each at its place r."""
    n = m.shape[0]
    if m.nnz < n * n / 20:
        m = m.tocoo()
        by = np.lexsort((m.col, -m.data, m.row))
        row = m.row[by]
        place = np.arange(len(by)) - np.searchsorted(row, row)
        keep = (place < k) & (m.data[by] > 0)
        at = row[keep], m.col[by][keep]
        return tuple(sp.csr_matrix((x.astype(np.float32), at), shape=m.shape) for x in (m.data[by][keep], 1 / (place[keep] + 1)))
    rows, cols, vals, places = [], [], [], []
    tie = 1 - np.arange(n) * 1e-12  # less than float32 tells apart
    for a in range(0, n, 1000):
        v = m[a : a + 1000].toarray() * tie
        top = np.argpartition(-v, k, axis=1)[:, :k] if n > k + 1 else np.tile(np.arange(n), (len(v), 1))
        top = np.take_along_axis(top, np.argsort(-np.take_along_axis(v, top, 1), axis=1), 1)
        got = np.take_along_axis(v, top, 1)
        r, c = np.nonzero(got > 0)
        rows.append(r + a)
        cols.append(top[r, c])
        vals.append(got[r, c])
        places.append(1 / (c + 1))
    at = np.concatenate(rows), np.concatenate(cols)
    return tuple(sp.csr_matrix((np.concatenate(x).astype(np.float32), at), shape=m.shape) for x in (vals, places))


# Reads: an item's score for a history


def histories(hists, n):
    """The matrices requests x items of the histories, by internal ID, oldest first: the whole of each, and its latest ten entries by their places."""
    whole = ones(np.repeat(np.arange(len(hists)), [len(h) for h, _ in hists]), np.concatenate([h for h, _ in hists]), len(hists), n)
    rows, cols, back = [], [], []
    for r, (h, t) in enumerate(hists):
        seen = {}
        orders = np.unique(t, return_inverse=True)[1]
        for i, k in zip(h.tolist(), (orders.max() - orders).tolist()):
            seen[i] = k  # the latest order that holds it
        rows += [r] * len(seen)
        cols += seen
        back += seen.values()
    latest = sp.csr_matrix((1 / (np.array(back, np.float32) + 1), (rows, cols)), shape=whole.shape)
    return whole, latest


def largest(hists, ranks, n):
    """Today's score: the largest 1 / ((s + 1)(r + 1)) over the ten latest entries, s and r from 0."""
    out = sp.csr_matrix((len(hists), n), dtype=np.float32)
    for s in range(build.COOC_SEEDS):
        have = [(r, h[-1 - s]) for r, (h, _) in enumerate(hists) if len(h) > s]
        if have:
            r, i = map(np.array, zip(*have))
            out = out.maximum(sp.csr_matrix((np.full(len(r), 1 / (s + 1), np.float32), (r, i)), shape=(len(hists), n)) @ ranks)
    return out


def ten(scores, whole):
    """The ten best of each row that the history does not hold, 0 for a place left empty, ties to the lower ID."""
    m = scores.tocsr() - scores.multiply(whole)
    m.eliminate_zeros()
    m.sort_indices()
    out = np.zeros((m.shape[0], sh.K), np.int32)
    for r in range(m.shape[0]):
        a, b = m.indptr[r], m.indptr[r + 1]
        v, i = m.data[a:b], m.indices[a:b]
        k = v > 0
        v, i = v[k], i[k]
        if len(v) > 4 * sh.K:
            k = v >= np.partition(v, len(v) - sh.K)[len(v) - sh.K]
            v, i = v[k], i[k]
        top = i[np.lexsort((i, -v))[: sh.K]]
        out[r, : len(top)] = top
    return out


def ten_dense(scores, whole):
    out = np.zeros((len(scores), sh.K), np.int32)
    for r, v in enumerate(scores):
        v[whole.indices[whole.indptr[r] : whole.indptr[r + 1]]] = -np.inf
        v[0] = -np.inf
        top = np.argpartition(-v, sh.K)[: sh.K]
        out[r] = top[np.lexsort((top, -v[top]))]
    return out


# What a bundle is asked


class Asked:
    """The bundle of a case at one of its times: its events, items and customers' orders, and the requests of the periods it serves."""

    def __init__(self, c, at, kept):
        T = c.starts[at]
        self.known = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
        first, _ = ba.split.cuts([t for *_, t in self.known])
        oldest = self.known[first - 1][2]
        self.ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in self.known}), 1)}
        first_sold = {i: t for _, i, t in reversed(self.known)}
        ends, end = [*c.starts[1:], c.starts[-1] + ba.SPAN], None
        rows = [r for r in c.rows if T - ba.EXPORT <= r[2]]
        history, self.requests = timed(rows, self.ix), []
        for j in range(at, len(c.starts) if kept else at + 1):
            for u, ts, right in ba.requests(c, c.starts[j], ends[j]):
                h, t, orders, lines = history(u, ts)
                if len(h):
                    want = {self.ix[i]: first_sold[i] > oldest for i in right if i in self.ix}
                    self.requests.append((u, ts, j, (h, t), orders, lines, want))
        self.rows = rows

    def score(self, lists):
        """The right items of each request, those sold by the end of the oldest file and those first sold since."""
        out = np.zeros((len(lists), 2), np.int16)
        for r, (top, q) in enumerate(zip(lists.tolist(), self.requests)):
            for i in top:
                if i in q[-1]:
                    out[r, int(q[-1][i])] += 1
        return out

    def about(self):
        return {"user": np.array([q[0] for q in self.requests]), "period": np.array([q[2] for q in self.requests]),
                "orders": np.array([q[4] for q in self.requests]), "lines": np.array([q[5] for q in self.requests]),
                "wanted": np.array([len(q[-1]) for q in self.requests])}


def timed(rows, ix):
    """history(user, ts): the internal IDs and the times of what build.retained gives, and the orders and lines of the history."""
    names = {}
    by_user = {}
    for u, i, t in rows:
        by_user.setdefault(u, set()).add((t, fresh.event_id(u, i, t), names.setdefault(i, ix.get(i, 0))))
    by_user = {u: (np.array([e[0] for e in v]), np.array([e[2] for e in v])) for u, v in ((u, sorted(v)) for u, v in by_user.items())}

    def history(u, ts):
        t, i = by_user[u]
        a, b = np.searchsorted(t, [ts - YEAR, ts])
        t, i = t[max(a, b - build.HISTORY) : b], i[max(a, b - build.HISTORY) : b]
        return i[i > 0], t[i > 0], len(np.unique(t)), len(t)
    return history


BM25 = [(1.2, 0.75), (1.2, 0.2), (100, 0.8)]  # K1 and B: implicit's defaults, those with little for an item's length, and its tutorial's for ALS


PAIRS = {"5 places": "all", "customer": "all", "order": "few", "5 orders": "few"}


LAMBDAS = (10, 100, 500, 2000)


def tables(a):
    """The counts by name: each a matrix of weights, and how many partners of an item are kept."""
    o = Orders(a.known, a.ix)
    n, N = o.n, len(o.lines)
    weights = {"plain": np.ones(N), "idf": bm25_customers(o)}
    users = sorted({u for u, _, _ in a.known})  # as Orders numbers them
    for how, which in PAIRS.items():
        m, w = (positions(a.known, a.ix, dict(zip(users, v))) if how == "5 places" else pairs(o, "orders" if how == "5 orders" else how, v) for v in weights.values())
        some = which == "all"
        ks = (50, 200) if how == "customer" else (50,)
        yield how, "count", ks, m
        for prior in (0, 10, 100) if some else (10,):
            yield how, f"cosine, {prior} added", ks, cosine(m, n, prior)
        for prior in (1, 10) if some else (10,):
            yield how, f"lift, {prior} added", ks, lift(m, n, N, prior)
        for k1, b in BM25 if some else BM25[:1]:
            yield how, f"BM25 {k1:g}, {b:g}", ks, bm25(w, n, k1, b)


def alone(a):
    name, at, data, shops_dir, work = a
    out = work / "alone" / name / f"{at}.npz"
    if out.exists():
        return
    began = time.time()
    c = case(name, data, shops_dir, work)
    a = Asked(c, at, at == 0)
    hists, n = [q[3] for q in a.requests], len(a.ix) + 1
    whole, latest = histories(hists, n)
    right = {}
    # Today's: the pairs of the event stream, read at each request's time, and the bundle's table.
    state = Apart(a.rows, a.ix, YEAR)
    lists = np.zeros((len(hists), sh.K), np.int32)
    for r, (_, ts, *_) in enumerate(a.requests):
        h, cooc = hists[r][0].tolist(), {}
        for s, i in enumerate(h[::-1][: build.COOC_SEEDS], 1):
            for place, j in enumerate(state.row(i, ts, build.COOC_TOP), 1):
                cooc[j] = max(cooc.get(j, 0), 1 / (s * place))
        mine = set(h)
        top = sorted((-s, i) for i, s in cooc.items() if i not in mine)[: sh.K]
        lists[r, : len(top)] = [i for _, i in top]
    right["the stream's pairs, as today"] = a.score(lists)
    ids, _ = build.cooc_table(build.sequences(a.known, a.ix), n)
    row, col = np.nonzero(ids)
    right["the bundle's table, as today"] = a.score(ten(largest(hists, sp.csr_matrix((1 / (col + 1).astype(np.float32), (row, ids[row, col])), shape=(n, n)), n), whole))
    best = fresh.State(a.rows, a.ix, YEAR).popular
    lists[:] = 0
    for r, (u, ts, *_) in enumerate(a.requests):
        if not r or ts != a.requests[r - 1][1]:
            top = best(ts, sh.W, 600)
        mine = set(hists[r][0].tolist())
        got = [i for i in top if i not in mine][: sh.K]
        lists[r] = [*got, *[0] * (sh.K - len(got))]
    right["best sellers"] = a.score(lists)
    for how, weight, ks, m in tables(a):
        for k in ks:
            w, ranks = cut(m, k)
            for read, s in (("largest", lambda: largest(hists, ranks, n)), ("sum", lambda: whole @ w), ("sum, latest more", lambda: latest @ w)):
                right[f"{how} | {weight} | {k} | {read}"] = a.score(ten(s(), whole))
    for seed in (1, 2, 3):
        build.SEED = seed
        vecs = build.als_vectors(a.known, a.ix, c.als)
        m = build.fold_in_matrix(vecs, c.als["regularization"])
        user = np.stack([build.fold_in(m, vecs, h) for h, _ in hists])
        parts = [ten_dense((user[b : b + 2000] @ vecs.T).astype(np.float64), whole[b : b + 2000]) for b in range(0, len(hists), 2000)]
        right[f"ALS, seed {seed}"] = a.score(np.concatenate(parts))
    save(out, systems=list(right), right=np.stack(list(right.values()), 1), **a.about())
    print(name, at, f"{len(hists)} requests, {time.time() - began:.0f} s", flush=True)


# Through the ranker


class Apart(fresh.State):
    """fresh.State's pairs as they were before D150: an event does not pair with the others of its own time, so an order's lines go with the last five of the orders before it alone."""

    def __init__(self, rows, ix, retention):
        self.retention, pairs, by_user = retention, {}, {}
        for u, raw, ts in set(rows):
            by_user.setdefault(u, []).append((ts, fresh.event_id(u, raw, ts), ix.get(raw, 0)))
        for events in by_user.values():
            events.sort()
            times = [t for t, *_ in events]
            for ts, _, i in events:
                j = bisect.bisect_left(times, ts)
                for before, _, q in events[max(0, j - fresh.PAIR_SPAN) : j]:
                    if i and q and i != q and before >= ts - retention:
                        pairs.setdefault(i, []).append((ts, q))
                        pairs.setdefault(q, []).append((ts, i))
        self.pairs = {i: (np.array([t for t, _ in sorted(some)]), *np.unique([q for _, q in sorted(some)], return_inverse=True)) for i, some in pairs.items()}


def counted(state, i, ts, k):
    """The k items paired with i most often before ts, as fresh.State.row gives them, and how often; and the pairs of i with any."""
    if (p := state.pairs.get(i)) is None:
        return np.zeros(0, int), np.zeros(0), 0
    c = np.bincount(p[2][np.searchsorted(p[0], ts - state.retention) : np.searchsorted(p[0], ts)], minlength=len(p[1]))
    at = np.flatnonzero(c)
    at = at[np.lexsort((at, -c[at]))[:k]]
    return p[1][at], c[at].astype(float), int(c.sum())


class Sources:
    """Every source that path compares, for the bundle of the events rows and the state of the event stream. ask gives each one's scores by internal ID."""

    def __init__(self, rows, ix, state, few):
        self.n, self.state, self.few = len(ix) + 1, state, few
        self.apart = Apart(state.rows, ix, YEAR)
        self.table = build.cooc_table(build.sequences(rows, ix), self.n)
        if not few:
            o = Orders(rows, ix)
            self.lift = cut(lift(pairs(o, "customer", np.ones(len(o.lines))), o.n, len(o.lines), 10), 50)[0]
            self.bm25 = cut(bm25(pairs(o, "customer", bm25_customers(o)), o.n, *BM25[0]), 50)[0]
        self.at = None

    def ask(self, h, t, ts):
        if ts != self.at:
            self.events, self.at = self.state.counts(ts, YEAR), ts
            self.total = max(self.events.sum(), 1)
            sold = self.events[self.events > 0]
            self.g = 2.2 / (1.2 * (.25 + .75 * self.events / (sold.mean() if len(sold) else 1)) + 1)
        out = {}

        def add(name, items, scores):
            np.add.at(out.setdefault(name, np.zeros(self.n)), items, scores)
        today, latest = out.setdefault("today", np.zeros(self.n)), h[::-1].tolist()
        for s, i in enumerate(latest[: build.COOC_SEEDS]):
            some, c, of = counted(self.apart, i, ts, build.COOC_TOP)
            today[some] = np.maximum(today[some], 1 / ((s + 1) * np.arange(1, len(some) + 1)))
            add("counts", some, c / (s + 1))
            add("counts, no decay", some, c)
            add("counts, root decay", some, c / (s + 1) ** .5)
            some, c, _ = counted(self.state, i, ts, build.COOC_TOP)
            add("counts, orders too", some, c / (s + 1))
            add("counts, orders too, root decay", some, c / (s + 1) ** .5)
            row = self.table[0][i] > 0
            add("the table's counts", self.table[0][i][row], self.table[1][i][row] / (s + 1))
        if self.few:
            return out
        seen = set()
        for s, i in enumerate(latest):
            if i in seen:
                continue
            seen.add(i)
            some, c, _ = counted(self.apart, i, ts, build.COOC_TOP)
            add("counts, whole history", some, c / (s + 1))
            if s >= build.COOC_SEEDS:
                continue
            some, c, of = counted(self.apart, i, ts, 200)
            add("counts, 200 partners", some, c / (s + 1))
            for name, w in (("lift", np.log((c + 10) / (of * self.events[some] / self.total + 10))), ("BM25", c * self.g[i] * self.g[some])):
                best = np.lexsort((some, -w))[: build.COOC_TOP]
                add(f"counts, {name}", some[best], np.maximum(w[best], 0) / (s + 1))
        orders = np.unique(t, return_inverse=True)[1]
        last = dict(zip(h.tolist(), (orders.max() - orders).tolist()))
        for name, table in (("the customers' table, lift", self.lift), ("the customers' table, BM25", self.bm25)):
            row = table[list(last)]
            add(name, row.indices, row.data * np.repeat(1 / (1 + np.fromiter(last.values(), float)), np.diff(row.indptr)))
        return out


# What stands in the ranker's column of the pairs: a source and how its score is written.
DESIGNS = {
    "as today": [("today", None)], "no pairs at all": [],
    "the customers' table, BM25": [("the customers' table, BM25", None)], "the customers' table, lift": [("the customers' table, lift", np.log1p)],
    "the table's counts": [("the table's counts", np.log1p)],
    "the stream's counts, by lift": [("counts, lift", np.log1p)], "the stream's counts, by BM25": [("counts, BM25", np.log1p)],
    "the stream's counts, no logarithm": [("counts", None)], "the stream's counts": [("counts", np.log1p)],
    "the stream's counts, no decay": [("counts, no decay", np.log1p)], "the stream's counts, root decay": [("counts, root decay", np.log1p)],
    "the stream's counts, whole history": [("counts, whole history", np.log1p)], "the stream's counts, 200 partners": [("counts, 200 partners", np.log1p)],
    "the stream's counts, and as today": [("counts", np.log1p), ("today", None)],
    "the stream's counts, orders too": [("counts, orders too", np.log1p)],
    "the stream's counts, orders too, root decay": [("counts, orders too, root decay", np.log1p)],
}
FEW = ("as today", "no pairs at all", "the table's counts", "the stream's counts", "the stream's counts, root decay", "the stream's counts, orders too, root decay")


CHOSEN = "the stream's counts, orders too, root decay"


class Request:
    """What a request's candidates and features are made of, for every design."""

    def __init__(self, reader, sources, h, t, ts):
        state, hist = sources.state, h.tolist()
        user = build.unit(build.fold_in(reader.m, reader.vecs, hist)).astype(np.float64)
        best = state.popular(ts, sh.W, build.POPULAR_CANDIDATES)
        dots, nearest = reader.v @ user, np.zeros(0, int)
        if user.any():
            pool = np.where(reader.some, dots, -np.inf)
            pool[hist] = -np.inf
            some = np.flatnonzero(pool >= np.partition(pool, -build.VECTOR_TOP)[-build.VECTOR_TOP]) if len(pool) > build.VECTOR_TOP else np.arange(len(pool))
            some = some[np.isfinite(pool[some])]
            nearest = some[np.lexsort((some, -pool[some]))[: build.VECTOR_TOP]]
        self.scores = sources.ask(h, t, ts) if hist else {}
        for v in self.scores.values():
            v[[0, *hist]] = 0
        named = np.zeros(len(reader.v), bool)
        named[nearest], named[best] = True, True
        named[[0, *hist]] = False
        every = named | np.any([v > 0 for v in self.scores.values()], axis=0) if self.scores else named
        self.ids = np.flatnonzero(every)
        self.named, ids = named[self.ids], self.ids
        x = self.x = np.zeros((len(ids), 7))
        popular = np.zeros(len(reader.v))
        popular[best] = 1 / np.arange(1, len(best) + 1)
        x[:, 0], x[:, 1], x[:, 2] = dots[ids], popular[ids], reader.norm[ids]
        if hist and reader.norm[hist[-1]]:
            ok = reader.norm[ids] > 0
            x[ok, 3] = (reader.v[ids[ok]] @ reader.v[hist[-1]]) / (reader.norm[ids[ok]] * reader.norm[hist[-1]])
        first = np.minimum(state.first_ts[ids], ts)
        x[:, 4], x[:, 5], x[:, 6] = np.log1p(len(hist)), np.log1p(state.counts(ts, sh.W)[ids]), np.log1p((ts - first) / fresh.DAY)

    def rows(self, design):
        """The candidates of a design and their features, the source's last."""
        keep, columns = self.named, []
        for source, scale in design:
            v = self.scores[source][self.ids] if self.scores else np.zeros(len(self.ids))
            keep = keep | (v > 0)
            columns.append(scale(v) if scale else v)
        x = np.column_stack([self.x, *columns])
        at = np.flatnonzero(keep)
        if len(at) > build.RANKER_ROWS:
            at = at[np.lexsort((at, -x[at, 0]))[: build.RANKER_ROWS]]
        return self.ids[at], x[at].astype(np.float32)


def path(a):
    """The lists of the ranker for each design, taught as build.py teaches it on the two older files, on the bundle of every event."""
    name, at, data, shops_dir, work, seed, kept, few = a
    out = work / ("kept" if kept else "few" if few else "path") / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    c = case(name, data, shops_dir, work)
    a = Asked(c, at, kept)
    designs = {n: d for n, d in DESIGNS.items() if not few or n in FEW}

    def reads(rows, seen):
        """The bundle of rows, asked where the gateway has the events seen."""
        state = fresh.State(seen, a.ix, YEAR)
        state.rows = seen
        reader, sources = ba.Reader(build.als_vectors(rows, a.ix, c.als), c.als["regularization"]), Sources(rows, a.ix, state, few)
        return lambda h, t, ts: Request(reader, sources, h, t, ts)
    first, second = ba.split.cuts([t for *_, t in a.known])
    train, valid = a.known[:first], a.known[first:second]
    read, history = reads(train, train + valid), timed(train, a.ix)
    customers, wanted, begin = {u for u, _, _ in train}, {}, {}
    for u, i, t in valid:
        wanted.setdefault(u, set()).add(a.ix[i])
        begin[u] = min(t, begin.get(u, t))
    taught = {n: [] for n in designs}
    for u in sorted(customers & set(wanted)):
        h, t, *_ = history(u, begin[u])
        r = read(h, t, begin[u])
        for n, d in designs.items():
            ids, x = r.rows(d)
            y = np.isin(ids, list(wanted[u]))
            if y.any():
                taught[n].append((x, y, 1))
    fits = {n: ba.fitted(some, lambda x, _: x) for n, some in taught.items()}
    del taught
    read, lists = reads(a.known, a.rows), np.zeros((len(designs), len(a.requests), sh.K), np.int32)
    for k, (_, ts, _, (h, t), *_) in enumerate(a.requests):
        r = read(h, t, ts)
        for j, (n, d) in enumerate(designs.items()):
            ids, x = r.rows(d)
            top = ids[np.lexsort((ids, -(x.astype(np.float64) @ fits[n][0])))[: sh.K]]
            lists[j, k, : len(top)] = top
    save(out, systems=list(designs), right=np.stack([a.score(l) for l in lists], 1), **a.about())
    print(name, seed, at, "kept" if kept else "", f"{len(a.requests)} requests, {time.time() - began:.0f} s", flush=True)


def ease_weights(g, reg):
    """EASE's weights, a column for each item, from the pairs of customers g: ridge regression on the other items, by one inverse."""
    g = np.array(g, np.float32, order="F")
    g[np.diag_indices(len(g))] += reg
    g, wrong = scipy.linalg.lapack.spotrf(g, lower=1, overwrite_a=1)
    if not wrong:
        g, wrong = scipy.linalg.lapack.spotri(g, lower=1, overwrite_c=1)
    if wrong:
        sys.exit(f"lambda {reg} leaves no inverse")
    for k in range(1, len(g)):  # the lower half is the inverse
        g[: k, k] = g[k, : k]
    g /= -np.diag(g).copy()
    np.fill_diagonal(g, 0)
    return g


def ease(a):
    name, at, data, shops_dir, work = a
    out = work / "ease" / name / f"{at}.npz"
    if out.exists():
        return
    began = time.time()
    a = Asked(case(name, data, shops_dir, work), at, False)
    hists, n = [q[3] for q in a.requests], len(a.ix) + 1
    whole, latest = histories(hists, n)
    o, right = Orders(a.known, a.ix), {}
    for reg in LAMBDAS:
        w = ease_weights((o.customers.T @ o.customers).toarray()[1:, 1:], reg)
        for read, h in (("sum", whole), ("sum, latest more", latest)):
            parts = [ten_dense(np.column_stack([np.zeros(len(b)), h[b][:, 1:] @ w]).astype(np.float64), whole[b])
                     for b in np.array_split(np.arange(len(hists)), max(1, len(hists) // 1000))]
            right[f"EASE, lambda {reg} | {read}"] = a.score(np.concatenate(parts))
        del w
    save(out, systems=list(right), right=np.stack(list(right.values()), 1), **a.about())
    print(name, at, f"{len(hists)} requests, {time.time() - began:.0f} s", flush=True)


def save(out, **arrays):
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".new"), "wb") as f:
        np.savez(f, **arrays)
    out.with_suffix(".new").rename(out)


# Through the gateway


def alike(lists):
    """The share of all places that the ten commonest items hold, and how many items there are."""
    items, places = np.unique(np.concatenate([np.array(x) for x in lists]), return_counts=True)
    return np.sort(places)[-10:].sum() / places.sum(), len(items)


def gateway(a):
    """What the gateways and builders of a.old and of here find for the customers of the shops' periods, beside the best sellers that a stranger gets, without what the customer has bought and filled to ten."""
    shops, theirs = sh.load(a.shops)
    trees, found, beside = {"old": a.old.resolve(), "new": sh.ROOT}, [], []
    for name in a.case:
        first, last = map(shops.ms, ba.SHOPS[name])
        dates = [str(np.datetime64(t, "ms").astype("datetime64[D]")) for t in range(first, last + 1, ba.SPAN)][:: a.every]
        rows = sh.lines(shops, a.work, name)
        periods = [sh.period(shops, a.work / "gateway", name, d, rows) for d in dates]
        for at in periods:
            sh.three_files(at)
        with ThreadPoolExecutor(os.cpu_count()) as ex:  # each builds a bundle in a process of its own and asks a gateway
            list(ex.map(lambda job: sh.kept(*job[:2], lambda: sh.served(shops, job[0], job[2], job[2])), [(at, tag, tree) for at in periods for tag, tree in trees.items()]))
        got, same = [], []
        for at in periods:
            answers = {tag: sh.kept(at, tag, None) for tag in trees} | {"best": sh.kept(at, "best", lambda: theirs.best(shops.given(at), 1, 1, None, False)[1])}
            users, group, right = sh.right(shops, at, answers)
            some = np.array(group) > 0  # a customer without orders gets the best sellers from both
            got.append((np.array(users)[some], np.array([right[t] for t in ("old", "new", "best")], float)[:, some]))
            same.append((some.sum(), *(x for t in ("old", "new", "best") for x in alike([answers[t][u] for u in got[-1][0]]))))
        users, (old, new, best) = np.concatenate([u for u, _ in got]), np.concatenate([x for _, x in got], 1)
        found.append(f"| {name} | {', '.join(dates)} | {len(users):,} | {old.mean() * 100:.2f} | {new.mean() * 100:.2f} | " + "{:+.1%} | {:+.1%} to {:+.1%} |".format(*ba.change_of(old, new, users)))
        drawn, n = sh.resampled([old, new, best], users) * 100, np.array([x[0] for x in same])
        less = ["{:+.2f} ({:+.2f} to {:+.2f})".format((x - best).mean() * 100, *np.percentile(drawn[:, j] - drawn[:, 2], [2.5, 97.5])) for j, x in enumerate((old, new))]
        alikeness = [np.average([x[k] for x in same], weights=n) for k in range(1, 7)]
        beside.append(f"| {name} | {best.mean() * 100:.2f} | {less[0]} | {less[1]} | " + " | ".join(f"{share:.0%}, {items:.0f}" for share, items in zip(alikeness[::2], alikeness[1::2])) + " |")
    sh.write(a.out, ["# Three shops through the gateways", "", f"`together.py gateway` at {sh.head()} against {sh.head(trees['old'])}, one seed of ALS. Right items of ten per 100 customers with orders, asked for at the start of 28 days in which they buy. "
                     f"95% intervals over {sh.RESAMPLES:,} draws of the customers.", "", "| shop | periods from | requests | before | after | change | 95% |", "|---|---|---:|---:|---:|---:|---|", *found, "",
                     "## Beside the best sellers, and how alike the lists are", "",
                     "The best sellers are those of the 14 days before, by customers, as a stranger gets them, without what the customer has bought and filled to ten. "
                     "The last three columns are the share of all places that the ten commonest items hold and the number of items shown, a mean over the periods.", "",
                     "| shop | best sellers | before less them | after less them | before | after | best sellers |", "|---|---:|---|---|---|---|---|", *beside])


# The confirmation


CATEGORIES = ("Office_Products", "Arts_Crafts_and_Sewing")
KEPT = -0.05  # what a kept bundle may lose at most
GROCERY = "Ta-Feng"
GROCERY_URL = "https://www.kaggle.com/api/v1/datasets/download/chiranjivdas09/ta-feng-grocery-dataset"
GROCERY_START = "2001-01-01"  # the first bundle, 61 days after the first order; the last order is of 2001-02-28


def rule(categories):
    """The rule of D153: whether each part holds, and whether these are its data."""
    def judge(ends):
        anew, kept = ends["built anew"], ends["kept"]
        if tuple(categories) == (GROCERY,):
            return [("built anew: the interval does not lie wholly below 0", anew[GROCERY][1] >= 0)], True
        return [("built anew, both categories: the interval lies above 0", anew["both categories"][0] > 0),
                *((f"built anew, {c}: the interval does not lie wholly below 0", anew[c][1] >= 0) for c in categories),
                (f"kept, both categories: the interval lies above {KEPT:.0%}", kept["both categories"][0] > KEPT)], tuple(categories) == CATEGORIES
    return judge


def grocery(data):
    """Writes Ta-Feng as the three files of a category, whose test file begins with the first bundle: a line for each customer, product and day, the day's first millisecond in UTC as its time."""
    path = data / "ta-feng.zip"
    if not path.exists():
        urllib.request.urlretrieve(GROCERY_URL, path.with_suffix(".part"))
        path.with_suffix(".part").rename(path)
    print(f"{path.name} has SHA-256 {build.sha256(path)}", flush=True)
    rows = set()
    with zipfile.ZipFile(path) as z:
        name, = [n for n in z.namelist() if n.endswith(".csv")]
        with z.open(name) as f:
            for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
                if row["CUSTOMER_ID"] and row["PRODUCT_ID"] and float(row["AMOUNT"]) > 0:
                    day = datetime.datetime.strptime(row["TRANSACTION_DT"], "%m/%d/%Y").replace(tzinfo=datetime.UTC)
                    rows.add((int(day.timestamp() * 1000), row["CUSTOMER_ID"], row["PRODUCT_ID"]))
    start = int(np.datetime64(GROCERY_START, "ms").astype(int))
    for split, some in (("train", [r for r in rows if r[0] < start]), ("valid", []), ("test", [r for r in rows if r[0] >= start])):
        with gzip.open(data / f"{GROCERY}.{split}.csv.gz", "wt", newline="") as f:
            csv.writer(f).writerows([build.COLUMNS, *((u, i, 1, t) for t, u, i in sorted(some))])


def confirm(a):
    """D146's comparison of the builder and the gateway of a.old and of here, by this registration's rule."""
    if a.category == [GROCERY] and not (a.data / f"{GROCERY}.test.csv.gz").exists():
        grocery(a.data)
    about = ba.confirm(a.data.resolve(), a.work, a.category, a.old.resolve())
    if not a.stop:
        ba.compared(a.work, a.out, a.old.resolve(), a.category, about, "Counts in place of places", rule(a.category))


# The tables


EVENTS = 43.2 + 42.6 + 99.5 + 70.9, 218.8 + 210.8  # thousand events in the test files of the four categories read and of CATEGORIES, by the page that D153 names
GROUPS = {"all": lambda d: np.ones(len(d["user"]), bool), "one order": lambda d: d["orders"] == 1, "several orders": lambda d: d["orders"] > 1, "more than 20 lines": lambda d: d["lines"] > 20}


def gathered(work, step, name):
    """The mean over the seeds of the right items of every bundle built anew, or of the one kept: (seeds, systems, [request, system, sold by the oldest file's end or since], about, the bundles)."""
    by_seed = {}
    for f in (work / step / name).glob("*.npz"):
        seed, at = map(int, f.stem.split("-")) if "-" in f.stem else (0, int(f.stem))
        by_seed.setdefault(seed, {})[at] = dict(np.load(f))
    if not by_seed:
        return None
    ats = sorted(set.intersection(*map(set, by_seed.values())))

    def rows(d, at):
        return slice(None) if step == "kept" else d["period"] == at  # alone asks the first bundle to the end too
    one = by_seed[min(by_seed)]
    systems = one[ats[0]]["systems"].tolist()
    right = np.mean([np.concatenate([d[at]["right"][rows(d[at], at)] for at in ats]) for d in by_seed.values()], 0)
    return len(by_seed), systems, right, {k: np.concatenate([one[at][k][rows(one[at], at)] for at in ats]) for k in ("user", "period", "orders", "lines", "wanted")}, ats


def against_first(x, users):
    """The change of each column against the first, and its 95% interval over the customers."""
    drawn = sh.resampled(list(x.T), users)
    return x.sum(0) / x[:, 0].sum() - 1, np.percentile((drawn - drawn[:, :1]) / x[:, 0].mean(), [2.5, 97.5], axis=0).T


ITEMS = ("items sold by the end of the oldest file", "items first sold since")


def pooled(a):
    """The half-width of the change of CHOSEN over the four Amazon categories together, and the number of requests."""
    work, step = a
    some = [g for n in AMAZON if (g := gathered(work, step, n))]
    x = np.concatenate([g[2].sum(2)[:, [0, g[1].index(CHOSEN)]] for g in some])
    change, ends = against_first(x, np.concatenate([np.char.add(n, g[3]["user"]) for n, g in zip(AMAZON, some)]))
    return len(x), change[1], (ends[1, 1] - ends[1, 0]) / 2


def changes(a):
    """The change of every system against the first one, with its interval, for each group."""
    if (got := gathered(*a)) is None:
        return None
    seeds, systems, right, d, ats = got
    out, total = {}, right.sum(2)
    for group, which in GROUPS.items():
        k = which(d)
        if not total[k, 0].any():
            continue
        out[group] = int(k.sum()), total[k].mean(0) * 100, *against_first(total[k], d["user"][k])
    for item, x in zip(ITEMS, (right[:, :, 0], right[:, :, 1])):
        if x[:, 0].any():
            out[item] = len(x), x.mean(0) * 100, *against_first(x, d["user"])
    return a[2], seeds, systems, out, len(ats)


def table(work, out):
    text = ["# What counts of the items bought together find", "",
            f"`together.py table` at {sh.head()}, from what `alone`, `ease` and `path` computed. Right items of ten per 100 requests, with bundles built every 28 days unless a heading says otherwise. A request at Amazon is an event whose customer had one in the 365 days "
            "before, right if its item is among the ten. At a shop it is a customer who buys in 28 days, asked for at their start, right for each item bought in them and never before."]
    alone_, eased = ({n: g for n in CASES if (g := gathered(work, step, n))} for step in ("alone", "ease"))
    names = list(alone_)
    text += ["", "## The source alone, without the ranker", "", "A way of counting | its weights | the partners kept for an item | how a history reads them. The best of each column in bold.", "",
             "| | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names), "| requests | " + " | ".join(f"{len(g[2]):,}" for g in alone_.values()) + " |"]
    figures = {n: dict(zip(g[1], g[2].sum(2).mean(0) * 100)) for n, g in alone_.items()}
    best = {n: max(f.values()) for n, f in figures.items()}
    for system in next(iter(figures.values())):
        text.append(f"| {system.replace(' | ', ', ')} | " + " | ".join(f"**{v:.2f}**" if v == best[n] else f"{v:.2f}" for n in names for v in [figures[n][system]]) + " |")
    text += ["", "### By customer and item", "", "Items sold by the end of the bundle's oldest file + first sold since.", ""]
    some = ["the stream's pairs, as today", "the bundle's table, as today", "5 places | count | 50 | sum, latest more", "customer | lift, 10 added | 50 | sum, latest more", "customer | BM25 1.2, 0.75 | 50 | sum, latest more", "ALS, seed 1", "best sellers"]
    for n, (_, systems, right, d, _) in alone_.items():
        groups = {g: k for g, which in GROUPS.items() if (k := which(d)).any()}
        text += [f"| {n} | " + " | ".join(groups) + " |", "|---|" + "---:|" * len(groups), "| requests | " + " | ".join(f"{k.sum():,}" for k in groups.values()) + " |"]
        text += [f"| {system.replace(' | ', ', ')} | " + " | ".join("{:.2f} + {:.2f}".format(*(right[k, systems.index(system)].mean(0) * 100)) for k in groups.values()) + " |" for system in some] + [""]
    text += ["### EASE, on some of the bundles", "", "| | " + " | ".join(eased) + " |", "|---|" + "---:|" * len(eased),
             "| bundles | " + " | ".join(str(len(g[4])) for g in eased.values()) + " |", "| requests | " + " | ".join(f"{len(g[2]):,}" for g in eased.values()) + " |"]
    for j, system in enumerate(next(iter(eased.values()))[1] if eased else ()):
        text.append(f"| {system.replace(' | ', ', ')} | " + " | ".join(f"{g[2][:, j].sum(1).mean() * 100:.2f}" for g in eased.values()) + " |")
    for system in some[:-1] if eased else ():
        cells = []
        for n, g in eased.items():
            k = np.isin(alone_[n][3]["period"], g[4])
            cells.append(f"{alone_[n][2][k, alone_[n][1].index(system)].sum(1).mean() * 100:.2f}")
        text.append(f"| {system.replace(' | ', ', ')} | " + " | ".join(cells) + " |")
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        widths = list(ex.map(pooled, [(work, "few"), (work, "kept")]))
        done = list(ex.map(changes, [(work, step, n) for step in ("path", "few", "kept") for n in CASES]))
    size = len(CASES)
    for title, some in (("Through the ranker, bundles built every 28 days, every design", done[:size]), ("Through the ranker, bundles built every 28 days", done[size : 2 * size]),
                        ("Through the ranker, the first bundle kept to the end", done[2 * size :])):
        some = [x for x in some if x]
        if not some:
            continue
        text += ["", f"## {title}", "", "What stands in the place of the ranker's co-occurrence source. The change against the first row, with its 95% interval over the customers.", "",
                 "| | " + " | ".join(n for n, *_ in some) + " |", "|---|" + "---|" * len(some),
                 "| requests, seeds | " + " | ".join(f"{g['all'][0]:,}, {seeds}" for _, seeds, _, g, _ in some) + " |"]
        for j, system in enumerate(some[0][2]):
            cells = [f"{g['all'][1][j]:.2f}" + ("" if j == 0 else ", {:+.1%} ({:+.1%} to {:+.1%})".format(g["all"][2][j], *g["all"][3][j])) for *_, g, _ in some]
            text.append(f"| {system} | " + " | ".join(cells) + " |")
        if CHOSEN not in some[0][2]:
            continue
        text += ["", f"`{CHOSEN}` against `as today`, by customer and item, with the right items per 100 requests before and after:", "",
                 "| | " + " | ".join([*list(GROUPS)[1:], *ITEMS]) + " |", "|---|" + "---|" * (len(GROUPS) + 1)]
        for n, _, systems, g, _ in some:
            j = systems.index(CHOSEN)
            cells = ["{:.2f} to {:.2f}, {:+.1%} ({:+.1%} to {:+.1%})".format(g[x][1][0], g[x][1][j], g[x][2][j], *g[x][3][j]) if x in g else "" for x in [*list(GROUPS)[1:], *ITEMS]]
            text.append(f"| {n} | " + " | ".join(cells) + " |")
    scale = (EVENTS[0] / EVENTS[1]) ** .5
    text += ["", "## How wide the intervals of D153 will be", "", f"The half-width of the change over the four Amazon categories together, and that times the root of {EVENTS[0]:.1f} / {EVENTS[1]:.1f}, the events of their test files and of D153's two in thousands. "
             "Passes: how often a change that is worth nothing, or a gain of 5%, passes that part of the rule, if the estimate is normal with that width.", "",
             "| bundles | requests | change | half-width | expected | the rule | worth nothing passes | a gain of 5% passes |", "|---|---:|---:|---:|---:|---|---:|---:|"]
    for what, (n, change, half), margin in zip(("built every 28 days", "the first one kept"), widths, (0, KEPT)):
        passes = [(1 + math.erf(1.96 * ((gain - margin) / (half * scale) - 1) / 2 ** .5)) / 2 for gain in (0, .05)]
        text.append(f"| {what} | {n:,} | {change:+.1%} | {half:.1%} | {half * scale:.1%} | lower end above {margin:.0%} | {passes[0]:.0%} | {passes[1]:.0%} |")
    sh.write(out, text)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What counts of the items that customers buy together find (D150 to D154).")
    sub = p.add_subparsers(dest="step", required=True)
    for step, run in (("alone", alone), ("ease", ease), ("path", path)):
        s = sub.add_parser(step)
        s.set_defaults(run=run)
        if step == "path":
            s.add_argument("--seed", nargs="+", type=int, default=[1, 2, 3])
            s.add_argument("--kept", action="store_true", help="the first bundle of each case, asked to the end")
            s.add_argument("--few", action="store_true", help="the designs of FEW alone")
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
        s.add_argument("--data", type=pathlib.Path, required=True)
        s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        s.add_argument("--at", nargs="+", type=int)
    s = sub.add_parser("gateway")
    s.set_defaults(run=gateway)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s.add_argument("--case", nargs="+", choices=list(ba.SHOPS), default=list(ba.SHOPS))
    s.add_argument("--every", type=int, default=1, metavar="N", help="one period of N")
    s = sub.add_parser("confirm")
    s.set_defaults(run=confirm)
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--category", nargs="+", default=list(CATEGORIES))
    s.add_argument("--stop", action="store_true", help="ask for every answer and count nothing")
    s = sub.add_parser("table")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "table":
        sys.exit(table(a.work, a.out))
    if a.step == "confirm":
        sys.exit(confirm(a))
    a.shops = a.shops.resolve()
    if a.step == "gateway":
        sys.exit(gateway(a))
    todo = [(name, at, a.data, a.shops, a.work) for name in a.case for at in (a.at or range(len(case(name, a.data, a.shops, a.work).starts)))]
    if a.step == "path":
        todo = [(*job, seed, a.kept, a.few or a.kept) for seed in a.seed for job in todo if job[1] == 0 or not a.kept]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(a.run, todo))
