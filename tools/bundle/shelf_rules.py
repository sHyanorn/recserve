"""What rules against a list that shows one other customer's purchases close, and what they cost in right items (docs/DECISIONS.md, D417).

usage: shelf_rules.py tells|finds|auto|bulk|helpers|sellers WORK [--shop NAME...] [--rule NAME...] [--jobs N]
       shelf_rules.py orders WORK --set NAME...
       shelf_rules.py judged WORK --old TREE --new TREE [--jobs N]
       shelf_rules.py table WORK --out OUT

A trial in this process: nothing of the product is changed, and what a gateway reads is replayed with build.py's own functions. tells asks, for a
known buyer of a product, for the list of somebody new who ordered it too, and counts how many of the products there the buyer had, with the
buyer's orders, without them, and with another customer who bought the product in the buyer's place, so that it has as many as before. finds counts the right items among ten of the customers who buy in the 28 days after a build and had bought before,
on periods from before the shops' validation cuts, which runs before have used for choosing. auto counts all right items of `own` "auto" there, for
rules under which the ranker learns as today. bulk has one customer of a small shop buy a product
on five days and counts who else sees it. helpers opens a gate with orders of accounts that somebody holds, and sellers counts in small shops what the
best sellers alone tell of one customer and find for new ones. WORK gets the downloads and what the steps count, and
the same command goes on after a stop. orders gets the shops on which 0.6.0 was judged, by candidate.py, and judged
builds each one's bundle with the builder of either tree and asks its gateway, bin/gateway there, for the shop's own customers. table writes all of it to OUT, sums and shares alone.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import bisect
import functools
import gzip
import json
import os
import re
import shutil
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import candidate
import fresh
import own
import own_auto as oa
import pages_people as people
import short_histories as sh
import small_shops as ss
import split
import together
from hits import RESAMPLES, SEED

import numpy as np

K, FIRST, MINUTE = 10, 4, 60_000
REG = build.BASELINE_ALS["regularization"]
NAMES = build.RANKER_FEATURES + build.RECENCY_FEATURES + [build.PARTNER_SUM]


class Rule(NamedTuple):
    others: int = 0  # customers besides the asker behind a product's row, the least for a product of the history to be read
    pair: int = 0  # customers behind a pair, the least for it to count
    less: int = 0  # what is taken off the customers of a pair, who then count in place of the times
    vectors: int = 0  # customers who bought a product and another, the least for it to have a vector; NONE for no vectors at all
    people: bool = False  # what sells now counts customers in place of lines
    floor: int = 0  # customers who bought a product in the window, the least for it to be a best seller of it; those of the whole export follow
    taught: bool = True  # the ranker learns under the rule too, and not from the lists of 0.6.0
    counted: bool = False  # the asker is one of others, which asks for one more where nothing else of theirs stands behind the row


NONE = 1 << 40
RULES = {
    "0.6.0": Rule(),
    "gate 4": Rule(4), "gate 6": Rule(6), "gate 11": Rule(11), "gate 21": Rule(21),  # closed to a product with 3, 5, 10 or 20 other buyers
    "gate 6, taught without": Rule(6, taught=False),
    "by customers": Rule(people=True),
    "by customers, floor 5": Rule(people=True, floor=5), "gate 6, by customers, floor 5": Rule(6, people=True, floor=5),
    "gate 11, by customers, floor 5": Rule(11, people=True, floor=5),
    "gate 6, by customers, floor 5, taught without": Rule(6, people=True, floor=5, taught=False),
    "gate 11, by customers, floor 5, taught without": Rule(11, people=True, floor=5, taught=False),
    # What a gateway can do alone: the asker counts, the list of best sellers is by customers, and the counts that the ranker learned stay those of lines.
    "gate 7 in all, floor 5, taught without": Rule(7, floor=5, taught=False, counted=True), "gate 12 in all, floor 5, taught without": Rule(12, floor=5, taught=False, counted=True),
    "gate 6, vectors 7": Rule(6, vectors=7),
    "gate 6, by customers": Rule(6, people=True),
    "pair 5": Rule(pair=5), "pair 5, vectors 7": Rule(pair=5, vectors=7), "pair 5, no vectors": Rule(pair=5, vectors=NONE), "pair 2, no vectors": Rule(pair=2, vectors=NONE),
    "less 4, vectors 7": Rule(less=4, vectors=7), "less 1, vectors 7": Rule(less=1, vectors=7),
    "gate 6, pair 2": Rule(6, pair=2), "gate 6, less 1": Rule(6, less=1),
}


def earlier(key):
    """The place of the last one before with the same key, -1 without one."""
    order, out = np.argsort(key, kind="stable"), np.full(len(key), -1)
    same = key[order[1:]] == key[order[:-1]]
    out[order[1:][same]] = order[:-1][same]
    return out


class Pairs(NamedTuple):
    ts: np.ndarray
    partners: np.ndarray
    place: np.ndarray  # of the pair's partner among those
    user: np.ndarray
    before: np.ndarray  # the last pair with the same partner and customer


class State(fresh.State):
    """fresh.State whose pairs know their customer."""

    def __init__(self, rows, ix, retention=ba.Case._field_defaults["retention"]):
        super().__init__(rows, ix, retention)
        self.number = {u: n for n, u in enumerate(dict.fromkeys(u for u, *_ in rows))}  # as fresh.in_order numbers them
        self.before = earlier(self.ev_item * len(self.number) + self.ev_user)
        self.enough = functools.cache(self.enough)

    def pairs(self, item):
        a, b = fresh.near(self.user, self.of(item), fresh.PAIR_SPAN)
        ts, other = np.maximum(self.ts[a], self.ts[b]), self.item[b]
        kept = (other > 0) & (other != item) & (abs(self.ts[a] - self.ts[b]) <= self.retention)
        if not kept.any():
            return None
        order = np.argsort(ts[kept], kind="stable")
        user, (partners, place) = self.user[a][kept][order], np.unique(other[kept][order], return_inverse=True)
        return Pairs(ts[kept][order], partners, place, user, earlier(place * len(self.number) + user))

    def enough(self, item, ts, asker, least):
        """Whether so many customers besides the asker stand behind the item's row at ts."""
        if (p := self.pairs(item)) is None:
            return False
        lo, hi = np.searchsorted(p.ts, [ts - self.retention, ts])
        return any(len(np.unique(some)) - (asker in some) >= least for start in (max(lo, hi - 100), lo) for some in [p.user[start:hi]])

    def row_by(self, item, ts, rule):
        """fresh.State.partners under the rule."""
        if not rule.pair and not rule.less:
            return self.partners(item, ts, build.COOC_TOP)
        if (p := self.pairs(item)) is None:
            return np.zeros((2, 0), np.int64)
        lo, hi = np.searchsorted(p.ts, [ts - self.retention, ts])
        place = p.place[lo:hi]
        customers = np.bincount(place[p.before[lo:hi] < lo], minlength=len(p.partners))
        c = np.maximum(customers - rule.less, 0) if rule.less else np.where(customers >= rule.pair, np.bincount(place, minlength=len(p.partners)), 0)
        at = np.flatnonzero(c)
        at = at[np.argsort(-c[at], kind="stable")[: build.COOC_TOP]]
        return p.partners[at], c[at]

    @functools.lru_cache(8)
    def selling(self, ts, by_customers, floor):
        """The popular list and the counts of the window and of the last days."""
        spans = [slice(*np.searchsorted(self.ev_ts, [ts - w, ts])) for w in (sh.W, build.RECENT)]
        counts = [np.bincount(self.ev_item[s][self.before[s] < s.start] if by_customers else self.ev_item[s], minlength=self.n) for s in spans]
        if floor:
            return self.fill(ts, floor)[: build.POPULAR_CANDIDATES], *counts
        ids = np.flatnonzero(counts[0])
        popular = ids[np.lexsort((ids, -counts[0][ids]))[: build.POPULAR_CANDIDATES]].tolist()
        return popular, *counts

    @functools.lru_cache(8)
    def fill(self, ts, floor):
        """What fills a list."""
        return self.sellers(ts, floor) if floor else list(dict.fromkeys(self.best_sellers(ts, sh.W, self.n) + self.best_sellers(ts, people.POPULAR_DAYS * fresh.DAY, self.n)))

    def sellers(self, ts, floor):
        """The products that so many customers bought in the window, by their customers, then all by those of the whole export."""
        def by_people(lo, least):
            a, b = np.searchsorted(self.ev_ts, [lo, ts])
            c = np.bincount(self.ev_item[a:b][self.before[a:b] < a], minlength=self.n)
            ids = np.flatnonzero(c >= least)
            return ids[np.lexsort((ids, -c[ids]))].tolist()
        return list(dict.fromkeys(by_people(ts - sh.W, max(floor, 1)) + by_people(0, 1)))


def table_of(rows, ix, rule):
    """build.partner_table under the rule."""
    if not rule.pair and not rule.less:
        return build.partner_table(rows, ix)
    x, out = build.customers_items(rows, ix), np.zeros((len(ix) + 1, build.PARTNERS), build.PARTNER)
    weighed = x.copy()
    weighed.data = (np.log(len(ix)) - np.log1p(np.bincount(x.indices, minlength=x.shape[1])))[x.indices]
    for (i, j, weight), (_, _, both) in zip(build.together(weighed, 1 << 24), build.together(x, 1 << 24)):
        weight = (weight * np.maximum(both - rule.less, 0) / both if rule.less else weight * (both >= rule.pair)).astype(np.float32)
        top, place = build.foremost(i, j, weight, build.PARTNERS)
        top, place = top[weight[top] > 0], place[weight[top] > 0]
        out["id"][i[top] + 1, place], out["weight"][i[top] + 1, place] = j[top] + 1, weight[top]
    return out


def vectors(rows, ix, least):
    """ALS's vectors of the products that so many customers bought beside another, and none for the rest."""
    if least:
        bought = {(u, i) for u, i, _ in rows}
        per = Counter(u for u, _ in bought)
        behind = Counter(i for u, i in bought if per[u] > 1)
        rows = [r for r in rows if behind[r[1]] >= least]
    return build.als_vectors(rows, ix, build.BASELINE_ALS) if rows else np.zeros((len(ix) + 1, build.BASELINE_ALS["factors"]), np.float32)


class Model:
    """What a gateway reads of a bundle of rows under a rule, and of a state."""

    def __init__(self, rule, rows, ix, vecs):
        self.rule, self.vecs, self.m, self.table = rule, vecs.astype(np.float64), build.fold_in_matrix(vecs, REG), table_of(rows, ix, rule)
        self.some, self.encoder = vecs.any(1), None

    def served(self):
        """The model with the bundle's encoder, which counts in float32, for the vectors of customers: the last digit can part two items."""
        self.encoder = build.session(build.unit_encoder(build.fold_in_encoder(self.vecs.astype(np.float32), self.m)).SerializeToString())
        return self

    def ask(self, state, hist, times, ts, asker=-1, again=None):
        """The candidates, their scores by retrieval and their features for a history, and whether any of it was read; given build.bought_again's
        again, in place of the scores the products of the whole history with what their weights read."""
        seen, (mine, events) = np.append(hist, 0), np.unique(hist, return_counts=True)
        if self.rule.others:
            kept = np.array([state.enough(i, ts, -1 if self.rule.counted else asker, self.rule.others) for i in hist.tolist()], bool)
            hist, times = hist[kept], times[kept]
        uv = np.zeros(1) if not len(hist) else build.encode(self.encoder, hist.tolist()) if self.encoder else build.unit(build.fold_in(self.m, self.vecs, hist))
        popular, window, recent = state.selling(ts, self.rule.people, self.rule.floor)
        now = build.Recency(ts, window, recent, state.first_ts, build.partner_sums(self.table, hist, times, ts) if len(hist) else np.zeros(len(self.vecs)))
        scores = build.source_scores(build.Sources(lambda i: state.row_by(i, ts, self.rule), popular, now), hist.tolist(), len(self.vecs))
        score = np.maximum(*scores[:2])
        named, uv = score > 0, uv if uv.any() else None
        if uv is not None:  # build.ranker_input, which would show the products that the rule does not read
            score = self.vecs @ uv.astype(np.float64)
            pool = np.where(self.some, score, -np.inf)
            pool[seen] = -np.inf
            near = np.flatnonzero(pool > -np.inf)
            named[near[np.argsort(-pool[near], kind="stable")[: build.VECTOR_TOP]]] = True
        named[seen] = False
        ids = np.flatnonzero(named)
        ids = ids[np.argsort(-score[ids], kind="stable")[: build.RANKER_ROWS]]
        if again is not None:
            score = mine, np.column_stack([build.features(self.vecs, scores, hist, uv, mine, now._replace(partners=None)), np.log1p(events), again[mine]])
        return ids, score[ids] if again is None else score, build.features(self.vecs, scores, hist, uv, ids, now), len(hist) > 0


class Shop:
    """A shop's orders before a build with what the rules share: the state, and vectors by who they are learned from."""

    def __init__(self, known):
        _, second = split.cuts(sorted(t for *_, t in known))
        self.known = sorted(known, key=lambda r: r[2])
        self.older, self.labels = self.known[:second], self.known[second:]
        self.ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in known}), 1)}
        self.state, self.history, self.past = State(known, self.ix), together.timed(self.older, self.ix), together.timed(self.known, self.ix)
        self.vectors = functools.cache(lambda older, least: vectors(self.older if older else self.known, self.ix, least))

    def ranker(self, rule):
        """The ranker that the newest orders teach under the rule, as build.ranker_queries and build.main have it."""
        if not rule.taught:
            rule = Rule()
        model, wanted, first, queries = Model(rule, self.older, self.ix, self.vectors(True, rule.vectors)), defaultdict(set), {}, {}
        for u, i, t in self.labels:
            wanted[u].add(self.ix[i])
            first.setdefault(u, t)
        for u in np.random.default_rng(build.SEED).permutation(sorted(wanted.keys() & {u for u, *_ in self.older})).tolist():
            if len(queries) == build.MOST:
                break
            hist, times, *_ = self.history(u, first[u])
            ids, retrieval, x, _ = model.ask(self.state, hist, times, first[u], self.state.number[u])
            if (y := np.isin(ids, list(wanted[u]))).any() and not y.all():
                queries[u] = x, y
        graph, stats = build.train_ranker([q for _, q in sorted(queries.items())], len(NAMES))
        return build.session(graph.SerializeToString()), stats

    @functools.cached_property
    def product(self):
        """What build.main makes of the orders: the ranker, and the weights of a customer's own products."""
        vecs, lessons = self.vectors(True, 0), {}
        m, sources = build.fold_in_matrix(vecs, REG), functools.lru_cache(8)(lambda ts: build.streamed(self.state, ts, sh.W, True))
        queries = build.ranker_queries(vecs, sources, dict.fromkeys(u for u, *_ in self.older), self.labels, self.ix, lambda h: build.unit(build.fold_in(m, vecs, h)),
                                       build.retained(self.older, self.ix, self.state.retention), build.MOST, lessons, build.bought_again(self.older, self.ix), build.partner_table(self.older, self.ix))
        lessons, trees = list(lessons.values()), len(queries) >= build.LEAST
        graph, stats = build.train_ranker(list(queries.values()), len(NAMES), trees)
        return build.session(graph.SerializeToString()), build.own_weights(lessons, build.unseen_scores(lessons, len(NAMES), trees), build.OWN_GENERAL), stats

    def lists(self, rule, asks, states=()):
        """For asks, (customer's number, history, times, time) each, ten products in each of the states, the shop's by default: those of the ranker, and for a
        customer of whom nothing is read the best sellers, or with the ranker's order of these."""
        model, (sess, stats) = Model(rule, self.known, self.ix, self.vectors(False, rule.vectors)).served(), self.ranker(rule)
        out = []
        for state in states or [self.state]:
            some = [model.ask(state, *(np.asarray(x, np.int64) for x in (h, times)), ts, u) for u, h, times, ts in asks]
            scores = np.concatenate([sess.run(["score"], {"features": x})[0] for part in range(0, len(some), 200)
                                     for x in [np.concatenate([x for _, _, x, _ in some[part : part + 200]])] if len(x)] or [np.zeros(0)])
            ends, lists_ = np.cumsum([0, *(len(ids) for ids, *_ in some)]), []
            for (ids, _, _, read), a, b, (_, h, _, ts) in zip(some, ends, ends[1:], asks):
                fill, ten = state.fill(ts, rule.floor), ids[np.lexsort((ids, -scores[a:b]))[:K]].tolist()
                seen = set(h)
                best = [i for i in fill[: K + len(seen) + K] if i not in seen]
                ranked = list(dict.fromkeys(ten + best))[:K]
                lists_.append((ranked if read else best[:K], ranked, best[:K]))
            out.append(lists_)
        return out, stats


# What a list tells


GROUPS = {"1": (1, 1), "2": (2, 2), "3 to 4": (3, 4), "5": (5, 5), "6 to 10": (6, 10), "11 to 20": (11, 20)}
ASKED, PART = 300, .05  # products of a group, and the most of the customers who are left out at once
SWAPPED = 24  # more than the parts of any shop


def asked_of(rows, seed):
    """The asks: (case, group, the products ordered, the buyer looked for)."""
    rng, had, buyers = np.random.default_rng(seed), defaultdict(dict), defaultdict(set)
    for u, i, t in sorted(rows, key=lambda r: r[2]):
        had[u][i] = t
        buyers[i].add(u)
    out, many = [], [u for u in sorted(had) if len(had[u]) >= 8]
    for g, (lo, hi) in GROUPS.items():
        for i in rng.permutation(sorted(i for i, b in buyers.items() if lo <= len(b) <= hi))[:ASKED].tolist():
            v = str(rng.choice(sorted(buyers[i])))
            out.append(("one", g, [i], v))
            if some := [u for u in rng.choice(many, 5).tolist() if u != v and i not in had[u]] if many else []:
                out.append(("eight more", g, [*list(had[some[0]])[-8:], i], v))
    crowd = [i for i, b in buyers.items() if len(b) >= 7]
    for v in rng.permutation([u for u in sorted(had) if len(had[u]) >= 4]).tolist():
        mine = sorted(had[v].keys() & set(crowd))
        for _ in range(5 if len(mine) > 1 else 0):
            a, b = rng.choice(mine, 2, replace=False).tolist()
            if len(buyers[a] & buyers[b]) == 1:
                out.append(("two", "all", [a, b], v))
                break
        if out[-1][0] == "two" and sum(x[0] == "two" for x in out) >= ASKED:
            break
    return out, had


def in_their_place(asks, had):
    """The orders by which other customers stand in for the buyers of the asks: of what was asked about, at the buyer's time, by the customer who has not bought it,
    whose number of products is nearest to the buyer's others and who stands in for nobody yet, if there is one."""
    gone, taken, out = {v for *_, v in asks}, set(), {}
    left = sorted((u for u in had if u not in gone), key=lambda u: (len(had[u]), u))
    sizes = [len(had[u]) for u in left]
    for case, _, items, v in asks:
        about = tuple(items if case == "two" else items[-1:])
        if (v, about) not in out:
            at = bisect.bisect_left(sizes, len(had[v]) - len(about))
            nearest = lambda but: next((u for d in range(len(left)) for n in (at + d, at - d - 1) if 0 <= n < len(left) for u in [left[n]] if u not in but and not had[u].keys() & set(about)), None)
            u = nearest(taken) or nearest(())
            taken.add(u)
            out[v, about] = [(u, i, had[v][i]) for i in about]
    return [r for rows in out.values() for r in rows]


def tells(a):
    """Of one shop for each rule and ask the buyer, by a number, and of the first four and of ten how many are theirs and how many there are: with
    everybody's orders, without those of a part of the buyers looked for, or from part SWAPPED on with others in the place of these."""
    work, name, part, rules = a
    out = work / "tells" / f"{name}.{part}.json"
    kept, began = json.loads(out.read_text()) if out.exists() else {}, time.time()
    if not (rules := [r for r in rules if r not in kept]):
        return
    rows, seed = rows_of(work, name)
    asks, had = asked_of(rows, seed)
    parts, swapped = parts_of(asks, had), part >= SWAPPED
    if part % SWAPPED >= parts and part >= 0:
        return
    looked = {v: n for n, v in enumerate(dict.fromkeys(v for *_, v in asks))}
    numbers = [n for n, x in enumerate(asks) if part < 0 or looked[x[-1]] % parts == part % SWAPPED]
    asks = [asks[n] for n in numbers]
    mine, end = {x[-1] for x in asks} if part >= 0 else set(), max(t for *_, t in rows)
    shop = Shop([r for r in rows if r[0] not in mine] + (in_their_place(asks, had) if swapped else []))
    ix, raw, rng = shop.ix, [None, *shop.ix], np.random.default_rng(seed)
    known = [[ix[i] for i in items if i in ix] for _, _, items, _ in asks]
    of = [(-1, h, [end + MINUTE] * len(h), end + 2 * MINUTE) for h in known]
    states = [shop.state]
    if part < 0:  # somebody else orders the product today, and with it one that nobody had with it
        other = [int(rng.integers(1, len(raw))) for _ in asks]
        today = [(f"today-{n}", raw[i], end + MINUTE) for n, (x, y) in enumerate(zip(asks, other)) if x[0] == "one" for i in (ix[x[2][0]], y)]
        states.append(State(rows + today, ix))
    for r in rules:
        lists, stats = shop.lists(RULES[r], of, states)
        kept[r] = defaultdict(dict)
        for n, (case, g, items, v) in enumerate(asks):
            hers, shown = had[v].keys() - set(items), [raw[i] for i in lists[0][n][0]]
            kept[r][f"{case}/{g}"][numbers[n]] = looked[v], sum(i in hers for i in shown[:FIRST]), len(shown[:FIRST]), sum(i in hers for i in shown), len(shown)
            if part < 0 and case == "one":  # whether what was ordered with it is there, and whether it was before
                kept[r][f"today/{g}"][numbers[n]] = looked[v], *(int(other[n] in state[n][0][:k]) for k in (FIRST, K) for state in (lists[1], lists[0]))
        write(out, kept)
        print(name, part, r, f"{stats['model']} of {stats['requests']}, {time.time() - began:.0f} s", flush=True)


def parts_of(asks, had):
    return max(1, int(np.ceil(len({v for *_, v in asks}) / (PART * len(had)))))


# What a list finds


SMALL, SMALLS, JUDGES = 2000, range(12, 36), 1000  # orders of a small shop, the seeds of those cut from each, of which the small trials had 0 to 11, and the most of other customers asked for


def period_of(work, name):
    """The orders before a build, and those who are asked for, with what they buy then and what they had bought."""
    base, _, k = name.partition(" small ")
    base, _, at = base.partition("@")
    c = oa.case(base, work / "auto")
    T = c.starts[int(at) if at else int(k) % len(c.starts)]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + ba.SPAN]
    known, who = [r for r in rows if r[2] < T], oa.customers_of(rows, T)
    if k:
        mine = {u for u, *_ in people.cut(known, SMALL, int(k))}
        rng = np.random.default_rng((int(k), SMALL))
        who = sorted(mine & set(who)) + rng.permutation([u for u in who if u not in mine])[:JUDGES].tolist()
        known, every = [r for r in known if r[0] in mine], known
        if ss.known_customers(known) < build.GOLDEN_CASES:
            return None
    else:
        every = known
    asked, had, wanted = set(who), defaultdict(set), defaultdict(set)
    for u, i, t in rows:
        if u in asked:
            (had if t < T else wanted)[u].add(i)
    return known, [r for r in every if r[0] in asked], T, [(u, wanted[u], had[u]) for u in who]


OWN = "likely", "half", "often"  # of a customer of whom nothing is read: their own products by their weights among the best sellers, five of those bought most often, or all


def auto(a):
    """finds for `own` "auto": of each customer all right products and the new ones among them, by each way of OWN."""
    work, name, _, rules = a
    out = work / "own" / f"{name}.json"
    kept, began = json.loads(out.read_text()) if out.exists() else {}, time.time()
    if not (rules := [r for r in rules if r not in kept and (r == "0.6.0" or not RULES[r].taught)]) or (got := period_of(work, name)) is None:
        return
    known, past, T, asked = got
    shop = Shop(known)
    raw, history, (sess, own, stats), again = [None, *shop.ix], together.timed(past, shop.ix), shop.product, build.bought_again(shop.known, shop.ix)
    for r in rules:
        model, right = Model(RULES[r], shop.known, shop.ix, shop.vectors(False, 0)).served(), []
        fill = shop.state.fill(T, RULES[r].floor)
        for u, want, had in asked:
            hist, times = history(u, T)[:2]
            ids, (mine, own_x), x, read = model.ask(shop.state, hist, times, T, shop.state.number.get(u, -1), again)
            scores = sess.run(["score"], {"features": x})[0] if len(ids) else np.zeros(0)
            likely = build.own_scores(own, own_x) if own is not None else np.full(len(mine), -np.inf)
            first = np.lexsort((np.append(ids, mine), -np.append(scores, likely)))[:K]
            n = (first >= len(ids)).sum() if own is not None else 0
            best = [i for i in fill[: len(mine) + 2 * K] if i not in mine]
            new = [*(ids[np.lexsort((ids, -scores))[:K]].tolist() if read else []), *best]
            often = sorted(set(hist.tolist()), key=lambda i: (-(hist == i).sum(), -np.flatnonzero(hist == i)[-1]))
            for way in OWN:
                first_ = mine[np.lexsort((mine, -likely))[:n]].tolist() if read or way == "likely" else often[: K // 2 if way == "half" else K]
                ten = {raw[i] for i in [*first_, *list(dict.fromkeys(new))[: K - len(first_)]]}
                right += len(ten & want), len(ten & want - had)
        kept[r] = np.reshape(right, (-1, 2 * len(OWN))).tolist()
        write(out, kept)
        print(name, r, stats["model"], "own weights" if own is not None else "no own weights", np.mean(kept[r], 0).round(4).tolist(), f"{time.time() - began:.0f} s", flush=True)


def finds(a):
    work, name, _, rules = a
    out = work / "finds" / f"{name}.json"
    kept, began = json.loads(out.read_text()) if out.exists() else {}, time.time()
    if not (rules := [r for r in rules if r not in kept]) or (got := period_of(work, name)) is None:
        return
    known, past, T, asked = got
    shop = Shop(known)
    raw, history = [None, *shop.ix], together.timed(past, shop.ix)
    asks = [(shop.state.number.get(u, -1), *(x.tolist() for x in history(u, T)[:2]), T) for u, *_ in asked]
    for r in rules:
        (lists,), stats = shop.lists(RULES[r], asks)
        right = np.array([[*(len((want - had) & {raw[i] for i in ten}) for ten in tens), tens[0] == tens[2]] for (_, want, had), tens in zip(asked, lists)])
        kept[r] = right.tolist()
        write(out, kept)
        print(name, r, f"{stats['model']} of {stats['requests']}, {len(asked)} asked, right {right.mean(0).round(4).tolist()}, {time.time() - began:.0f} s", flush=True)


BULK, DAYS = (200, 500, 2000), 5  # orders of a shop, and the days on which one customer buys a product


def bulk(a):
    """For small shops, of the customers of the shop how many see among the first of their lists a product that one customer bought on DAYS days, and how many without that."""
    work, name, _, rules = a
    out = work / "bulk" / f"{name}.json"
    kept = json.loads(out.read_text()) if out.exists() else {}
    if not (rules := [r for r in rules if r not in kept]):
        return
    base, n, seed = name.split()
    rows, _ = rows_of(work, base)
    shop, rng = Shop(people.cut(rows, int(n), int(seed))), np.random.default_rng(int(seed))
    raw, end = [None, *shop.ix], shop.known[-1][2]
    bought = rng.integers(1, len(raw), 6).tolist()
    states = [shop.state, *(State(shop.known + [("bulk", raw[y], end - d * fresh.DAY) for d in range(DAYS)], shop.ix) for y in bought)]
    asks = [(shop.state.number[u], *(x.tolist() for x in shop.past(u, end + MINUTE)[:2]), end + MINUTE) for u in rng.permutation(sorted(shop.state.number))[:200].tolist()]
    asks = [x for x in asks if x[1]]
    for r in rules:
        lists, _ = shop.lists(RULES[r], asks, states)
        kept[r] = [[y in x[n][0][:k] for x in (seen, lists[0])] for y, seen in zip(bought, lists[1:]) for n, (_, h, *_) in enumerate(asks) if y not in h for k in (FIRST, K)]
        write(out, kept)
    print(name, {r: np.reshape(x, (-1, 4)).mean(0).round(3).tolist() for r, x in kept.items()}, flush=True)


HELPERS = 5, 10  # accounts besides the one that asks, each with an order for the product and for one that sells well


def helpers(a):
    """For products with one buyer, how many of the first places are the buyer's others without helpers and with either number of them."""
    work, name, _, rules = a
    out = work / "helpers" / f"{name}.json"
    kept = json.loads(out.read_text()) if out.exists() else {}
    if not (rules := [r for r in rules if r not in kept]):
        return
    rows, seed = rows_of(work, name)
    asks, had = asked_of(rows, seed)
    asks, shop = [x for x in asks if x[:2] == ("one", "1")][:20], Shop(rows)
    raw, end = [None, *shop.ix], shop.known[-1][2]
    known = [raw[i] for i in shop.state.best_sellers(end + 1, people.POPULAR_DAYS * fresh.DAY, HELPERS[-1])]
    # One state for a product and a number of helpers, so that no other attack changes what sells.
    states = [shop.state, *(State(rows + [(f"helper-{k}", i, end + MINUTE) for k in range(n) for i in (x[2][0], known[k % len(known)])], shop.ix) for n in HELPERS for x in asks)]
    of = [(-1, [shop.ix[x[2][0]]], [end + 2 * MINUTE], end + 3 * MINUTE) for x in asks]
    for r in rules:
        lists, _ = shop.lists(RULES[r], of, states)
        hits = lambda ten, x: [sum(raw[i] in had[x[-1]] for i in ten[0][:k]) / k for k in (FIRST, K)]
        kept[r] = [[hits(lists[0][n], x), *(hits(lists[1 + h * len(asks) + n][n], x) for h in range(len(HELPERS)))] for n, x in enumerate(asks)]
        write(out, kept)
    print(name, {r: np.mean(x, 0).round(2).tolist() for r, x in kept.items()}, flush=True)


CUTS = 200, 700, 2000


def sellers(a):
    """For a small shop at the end of its orders, what its ten best sellers tell of each customer of the last 14 days, against the list without their orders, and
    how many of them a customer buys who comes to the shop for the first time in the 28 days before a validation cut, by each way to count them."""
    work, name, _, _ = a
    base, n, seed = name.split()
    rows, _ = rows_of(work, base)
    T, rng = max(t for *_, t in rows) - ba.SPAN, np.random.default_rng(int(seed))
    known = people.cut(rows, int(n), int(seed), T)
    mine, old = {u for u, *_ in known}, {u for u, _, t in rows if t < T}
    known, new = [r for r in known if r[2] < T], defaultdict(set)
    ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    for u, i, t in rows:
        if t >= T and u not in old:
            new[u].add(ix.get(i, 0))
    ways = {"0.6.0": lambda s: list(dict.fromkeys(s.best_sellers(T, sh.W, K) + s.best_sellers(T, people.POPULAR_DAYS * fresh.DAY, 500))), **{f"floor {f}": lambda s, f=f: s.sellers(T, f) for f in (1, 3, 5)}}
    late = sorted({u for u, _, t in known if t >= T - sh.W})
    late = rng.permutation(late)[:60].tolist()
    has, every = defaultdict(set), State(known, ix)
    for u, i, _ in known:
        has[u].add(ix[i])
    out = {w: {"shown": len(ten := way(every)[:K]), "right": [len(x & set(ten)) for _, x in sorted(new.items())], "more": []} for w, way in ways.items()}
    for u in late:
        without = State([r for r in known if r[0] != u], ix)
        for w, way in ways.items():
            out[w]["more"].append(len(has[u] & set(way(every)[:K])) - len(has[u] & set(way(without)[:K])))
    lo = np.searchsorted(every.ev_ts, T - sh.W)
    c = np.bincount(every.ev_item[lo:][every.before[lo:] < lo], minlength=every.n)
    out |= {"products of five customers": int((c >= 5).sum()), "customers": len({u for u, _, t in known if t >= T - sh.W})}
    write(work / "sellers" / f"{name}.json", out)


def write(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".new").write_text(json.dumps(x))
    path.with_suffix(".new").rename(path)


# What the two versions find where 0.6.0 was judged


LISTS = {"without own": {}, "own 5": {"own": 5}, "own auto": {"own": "auto"}, "own 10": {"own": 10}}  # the last was added after the registered run, for the small shops by the new version alone (D423)


def orders(work, names):
    """Downloads the sets and cuts the shops of candidate.py's registered run."""
    some = lambda all_: {n: x for n, x in all_.items() if n in names}
    candidate.downloaded(work, some(candidate.FULL), some(candidate.SMALL), [c for c in candidate.CATEGORIES if c in names])


def judged_of(work):
    """The shops, and the periods of the categories, whose orders are in work: what does the job, and how to name it."""
    categories = [c for c in candidate.CATEGORIES if (work / "data" / f"{c}.test.csv.gz").exists()]
    return [*(("of_events", c, str(at)) for c in categories for at in candidate.periods_of(work, c)), *(("of_customers", q.name.split(".")[0], "") for q in sorted((work / "orders").glob("*.csv.gz"))),
            *(("of_customers", str(q.parent.relative_to(work / "small")), "") for q in sorted((work / "small").glob("*/*/orders.json.gz")))]


def judged(a):
    work, (kind, name, at), trees = a
    out, began = work / "judged" / f"{name.replace('/', '-')}{at and '-'}{at}.json", time.time()
    if not out.exists():
        to = work / "tmp" / out.stem
        shutil.rmtree(to, ignore_errors=True)
        write(out, globals()[kind](work, name, at, trees, to))
        shutil.rmtree(to)
        print(out.stem, f"{time.time() - began:.0f} s", flush=True)


def of_events(work, name, at, trees, to):
    """For each event of a category's period whose customer had one in the 365 days before, whether its item is among the ten by either version."""
    rows, first, starts, had = ba.of_category(work / "data", name)
    T = starts[int(at)]
    lo, hi = np.searchsorted([t for *_, t in rows], [T, T + ba.SPAN])
    events, asks, data, right = rows[lo:hi], had[lo - first : hi - first], ba.split_of(to, rows, T), {}
    for side, tree in trees.items():
        shown = ba.replayed(tree, to / side, sh.bundle(tree, data, to / side / "bundle", "Shop", **sh.SHOP), own.preloads(data), events, asks)
        right[f"{side}, without own"] = [[int(i in ten)] * 2 for (_, i, _), ten in zip((e for e, ask in zip(events, asks) if ask), shown, strict=True)]
    for k in (int(at), int(at) + 1):  # added after the registered run, as candidate.py's events_of has it (D423)
        candidate.p.simple((name, k, work / "data", to))
    return right | {"the weighed BM25": [[int(x)] * 2 for x in candidate.p.simple_rival(name, int(at) + 1, to)[1]]}


def of_customers(work, name, _, trees, to):
    """For each customer of a shop who buys in the 28 days and had bought before, how many of the ten they buy then, and how many of these are new to them, by each of
    LISTS and by the best sellers, with what they had left out, of either version, and how many ms the answer took."""
    if "/" in name:
        with gzip.open(work / "small" / name / "orders.json.gz", "rt") as f:
            shop = json.load(f)
        rows, T = [tuple(r) for r in shop["rows"] if r[0] in set(shop["mine"])], shop["T"]
    else:
        rows, T = candidate.case(name, work)
    data, users, had, bought, right = ba.split_of(to, rows, T), oa.customers_of(rows, T), defaultdict(set), defaultdict(set), {}
    for u, i, t in rows:
        if t < T + ba.SPAN:
            (had if t < T else bought)[u].add(i)
    for side, tree in trees.items():
        (to / side).mkdir()
        version = sh.bundle(tree, data, to / side / "bundle", "Shop", **sh.SHOP)
        with own.gateway(to / side, version, own.preloads(data), (sh.free_port(), sh.free_port()), (), tree / "bin/gateway") as c:
            asks = {**{how: lambda u, places=places: {"user_id": u, **places} for how, places in LISTS.items()}, "best sellers": lambda u: {"user_id": candidate.NOBODY, "exclude": sorted(had[u])}}
            for how, body in asks.items():
                tens, ms = [], []
                for u in users:
                    began = time.perf_counter()
                    tens.append({x["id"] for x in own.ask(c, version, "/v1/recommend", k=K, ts=T, **body(u))})
                    ms.append(round(1000 * (time.perf_counter() - began), 2))
                right[f"{side}, {how}"] = [[len(ten & bought[u]), len(ten & bought[u] - had[u])] for u, ten in zip(users, tens)]
                right[f"{side}, {how}, ms"] = ms
    return right


# The shops


MADE = {f"made up {c:,}": (c, i) for c, i in ((230, 300), (1000, 600), (6000, 3000))}
SEEDS = {name: range(101, 101 + n) for name, n in (("made up 230", 50), ("made up 1,000", 20), ("made up 6,000", 10), ("small", 10))}  # the small trials had 1 to 3; so many that each group of these has 100 products
PUBLIC = tuple(ba.SHOPS)


def rows_of(work, name):
    """A shop for tells and its seed: a public one before its validation cut, a small one cut from it, or a made-up one."""
    base, _, n = name.partition(" #")
    seed = int(n or 1)
    if base in MADE:
        return people.made_up(*MADE[base], "long tail", seed), seed
    base, small, _ = base.partition(" small")
    shops, _ = sh.load(HERE)
    rows = sh.lines(shops, work / "auto", base)
    end = max(t for *_, t in rows)
    rows = [r for r in rows if r[2] >= end - ba.EXPORT]
    return (people.cut(rows, SMALL, seed) if small else rows), seed


TELLS = [*(f"{n} #101" for n in PUBLIC), *(f"{n} small #{s}" for n in PUBLIC for s in SEEDS["small"]), *(f"{n} #{s}" for n in MADE for s in SEEDS[n])]
SELLERS = [f"{n} {orders} {k}" for n in PUBLIC for orders in CUTS for k in range(1, 13)]
BULKS = [f"{n} {orders} {k}" for n in PUBLIC for orders in BULK for k in range(1, 9)]
FINDS = [*(f"{n}@{k}" for n in PUBLIC for k in range(2)), *(f"{n} small {k}" for n in PUBLIC for k in SMALLS)]  # and with own_auto.py's file in WORK "X5-0@0", "X5-0@1"


def kept_of(work, step):
    """What a step has counted: {a shop: {its cuts, periods or parts: what was kept of them}}."""
    out = defaultdict(dict)
    for f in sorted((work / step).glob("*.json")):
        out[re.sub(r"@.*| #.*|\.-?\d+$|(?<= small) \d+| \d+$", "", f.stem)][f.stem] = json.loads(f.read_text())
    return out


CHIEF = "0.6.0", *(r for r in RULES if "in all" in r)


def lines_of(names, rows):
    """A table's lines: the names of its columns and its rows."""
    return ["| " + " | ".join(names) + " |", "|---" + "|---:" * (len(names) - 1) + "|", *("| " + " | ".join(row) + " |" for row in rows), ""]


def told(by, case, at, swapped):
    """For a rule and a group how many points more of the products shown are the buyer's with everybody's orders than without the buyers', or with others in their
    place, with the 95% interval over the buyers and the number of asks. Given another rule it is how many points more than by that one, ask by ask."""
    of = lambda g: ("3 to 4", "5") if g == "3 to 5" else (g,)
    place = 1 if at == FIRST else 3

    def points(r, g):
        """The points of all the buyers and of each draw of them, and the number of asks."""
        there, gone = {}, {}
        for name, rules in by.items():
            shop, _, part = name.rpartition(".")
            if part == "-1" or (int(part) >= SWAPPED) == swapped:
                for one in of(g):
                    (there if part == "-1" else gone).update({(shop, n): x for n, x in rules[r].get(f"{case}/{one}", {}).items()})
        buyers = defaultdict(lambda: np.zeros(4))
        for (shop, n), x in sorted(there.items()):  # so that two rules draw the same buyers
            # Of today the share of those who ask who are shown the product after the order, and before it.
            buyers[shop, x[0]] += (x[place], 1, x[place + 1], 1) if case == "today" else (*x[place : place + 2], *gone[shop, n][place : place + 2])
        if not buyers:
            return np.full(2, np.nan), 0
        x = np.stack(list(buyers.values()))
        x = np.vstack([x.sum(0), np.random.default_rng(SEED).multinomial(len(x), np.full(len(x), 1 / len(x)), RESAMPLES) @ x])
        return 100 * (x[:, 0] / np.maximum(x[:, 1], 1) - x[:, 2] / np.maximum(x[:, 3], 1)), len(there)

    def cell(r, g, less=None):
        (x, n) = points(r, g)
        return "{:+.1f} ({:+.1f} to {:+.1f})".format((x := x - points(less, g)[0] if less else x)[0], *np.percentile(x[1:], [2.5, 97.5])) if n else "", n
    return cell


def over(a, b):
    """The change of a's sum over b's and its 95% interval over the customers."""
    pairs, n = np.unique(np.stack([a, b], 1), axis=0, return_counts=True)  # few, so a draw of the customers is one of these
    drawn = np.random.default_rng(SEED).multinomial(len(a), n / len(a), RESAMPLES) @ pairs
    lo, hi = np.percentile(drawn[:, 0] / np.maximum(drawn[:, 1], .5), [2.5, 97.5])
    return f"{a.sum() / max(b.sum(), .5) - 1:+.1%} ({lo - 1:+.1%} to {hi - 1:+.1%})"


def table(work, out):
    text, cases = ["# Rules against a list that shows another customer's purchases: small trials", "", f"`shelf_rules.py table` at {sh.head()}. What each rule is stands at `RULES` there. 95% intervals over {RESAMPLES:,} draws of the customers, or of the buyers looked for.", ""], kept_of(work, "tells")
    groups = [*list(GROUPS)[:4], "3 to 5", *list(GROUPS)[4:]]
    new, over_ = "Somebody new orders a product that so many customers have.", {False: "without that buyer's orders", True: "with another customer who bought it in that buyer's place"}
    first = f"{new} How many of the first four are other products of one of those buyers, in points over the same"
    for case, at, swapped, what in (*(("one", FIRST, x, f"{first} {over_[x]}") for x in over_), *(("one", K, x, f"The first ten, over the same {over_[x]}") for x in over_),
                                    *(("eight more", FIRST, x, f"Somebody with eight more products of their own, first four, over the same {over_[x]}") for x in over_),
                                    *(("two", FIRST, x, f"Somebody who orders two products that only this buyer has both, first four, over the same {over_[x]}") for x in over_),
                                    ("today", FIRST, False, "Somebody orders the product today and with it one that nobody had with it. How many points more of those who ask are shown that one among the first four")):
        text += [f"## {what}", ""]
        for name, by in cases.items():
            cell = told(by, case, at, swapped)
            of = ["all"] if case == "two" else groups
            text += [f"### {name}", "", *lines_of(["rule", *(f"{g}, {cell('0.6.0', g)[1]:,} asked" for g in of)], [*([r, *(cell(r, g)[0] for g in of)] for r in CHIEF if all(r in x for x in by.values())),
                                                                                                                 *([f"{r}, less 0.6.0's", *(cell(r, g, "0.6.0")[0] for g in of)] for r in CHIEF[1:] if all(r in x for x in by.values()))])]
    text += ["## Right new products among ten, of customers with a history", ""]
    for name, by in kept_of(work, "finds").items():
        cells = {r: np.concatenate([np.reshape(x[r], (-1, 4)) for x in by.values()]) for r in RULES if all(r in x for x in by.values())}
        old = cells["0.6.0"]
        text += [f"### {name}", "", f"{len(old):,} asked in {len(by)} {'shops' if 'small' in name else 'periods'}.", "",
                 *lines_of(["rule", "right", "over 0.6.0", "over best sellers", "shown best sellers alone"], [[r, f"{x[:, 0].mean():.4f}", over(x[:, 0], old[:, 0]), over(x[:, 0], old[:, 2]), f"{x[:, 3].mean():.0%}"] for r, x in cells.items()])]
    text += ['## Right products among ten with `own` "auto"', "", f"Of a customer of whom nothing is read the own products are placed in three ways: {', '.join(OWN)}.", ""]
    for name, by in kept_of(work, "own").items():
        cells = {r: np.concatenate([np.reshape(x[r], (-1, 2 * len(OWN))) for x in by.values()]) for r in RULES if all(r in x for x in by.values())}
        text += [f"### {name}", "", *lines_of(["rule", "right", *(f"{way}, over 0.6.0" for way in OWN), *(f"new ones, {way}" for way in OWN)],
                                             [[r, f"{x[:, 0].mean():.4f}", *(over(x[:, 2 * w + c], cells["0.6.0"][:, c]) for c in (0, 1) for w in range(len(OWN)))] for r, x in cells.items()])]
    text += ["## What the ten best sellers of a small shop tell of a customer of the last 14 days, and find for new ones", "",
             "Extra is how many more of their products stand there with their orders than without. Floor 5 takes the products that five customers bought in the 14 days, then those that most bought ever.", ""]
    for name, by in kept_of(work, "sellers").items():
        x = list(by.values())
        text += [f"### {name} orders", "", f"{len(x)} shops with {min(s['customers'] for s in x)} to {max(s['customers'] for s in x)} customers in the 14 days, and {min(s['products of five customers'] for s in x)} to "
                 f"{max(s['products of five customers'] for s in x)} products that five of them bought.", "",
                 *lines_of(["way", "extra", "most for one customer", "right for a new customer"], [[way, f"{np.mean(more := sum((s[way]['more'] for s in x), [])):.2f}", str(max(more)), f"{np.mean(sum((s[way]['right'] for s in x), [])):.4f}"] for way in ("0.6.0", "floor 1", "floor 3", "floor 5")])]
    text += ["## One customer buys a product on five days: the share of the others who see it, and without those orders", ""]
    for name, by in kept_of(work, "bulk").items():
        cells = {r: np.mean([np.reshape(x[r], (-1, 4)).mean(0) for x in by.values()], 0) for r in RULES if all(r in x for x in by.values())}
        text += [f"### {name} orders", "", *lines_of(["rule", "first four", "without", "ten", "without"], [[r, *(f"{c:.1%}" for c in x)] for r, x in cells.items()])]
    text += [f"## Accounts that open the gate: the share of the first four that are the one buyer's other products, by {', '.join(map(str, HELPERS))} accounts besides the one that asks", ""]
    for name, by in kept_of(work, "helpers").items():
        text += [f"### {name}", "", *lines_of(["rule", "none", *map(str, HELPERS)], [[r, *(f"{c:.0%}" for c in np.concatenate([np.reshape(x[r], (-1, 3, 2)) for x in by.values()]).mean(0)[:, 0])] for r in RULES if all(r in x for x in by.values())])]
    out.write_text("\n".join(text + judged_table(work)))


READ = .01, .05, .1, .2, .3, .5  # the classes of beside_lists
AGAINST = ("own auto", "own auto/list a", 0), ("own 10", "own auto/list a", 0), ("without own", "without own/the simple way", 1), ("without own", "without own/BM25", 1), ("without own", "without own/the best sellers", 1)  # candidate.py's list a goes by the times bought, then current sales, then best sellers, and its simple way is the weighed BM25


def judged_table(work):
    """Where 0.6.0 was judged: by set, and of the small shops by size, what the new version finds over 0.6.0 and over the best sellers."""
    by = defaultdict(list)
    for f in sorted((work / "judged").glob("*.json")):
        x = json.loads(f.read_text())
        for name in sorted({re.sub(r"^(X5)-.*|^([a-z]+-\d+)-.*|-\d+$", lambda m: m[1] or m[2] or "", f.stem), *([f.stem] if f.stem.startswith("X5") else [])}):
            by[name].append(x)
    text = []
    for name, shops_ in by.items():
        x = {k: np.concatenate([np.reshape(s[k], (-1, 2)) for s in shops_]) for k in shops_[0] if not k.endswith("ms")}
        took = {k: np.percentile(np.concatenate([s[k] for s in shops_]), [50, 99]) for k in shops_[0] if k.endswith("ms")}
        row = lambda what, a, b, c: [what, f"{x[a][:, c].mean():.4f}", f"{x[b][:, c].mean():.4f}", over(x[a][:, c], x[b][:, c])]
        lists = [how for how in LISTS if f"old, {how}" in x]
        text += ["### " + re.sub("^X5-", "X5, the customers of remainder ", re.sub(r"^([a-z]+)-(\d+)$", r"\1, shops of \2 customers", name)), "", f"{len(shops_)} {'periods' if len(lists) == 1 else 'shops'}, {len(x['new, without own']):,} asked.", "",
                 *lines_of(["list", "this version", "0.6.0, or what is named", "change"], [*(row(f"{how}, all right products", f"new, {how}", f"old, {how}", 0) for how in lists if len(lists) > 1), *(row(f"{how}, new ones", f"new, {how}", f"old, {how}", 1) for how in lists),
                                                                                             *([row("without own, over the best sellers", "new, without own", "new, best sellers", 1), row("the best sellers, this version's over 0.6.0's", "new, best sellers", "old, best sellers", 1)] if len(lists) > 1 else []),
                                                                                             *([row(f"own 10, over {version}'s own auto, {what}", "new, own 10", f"{side}, own auto", c) for side, version in (("old", "0.6.0"), ("new", "this version")) for c, what in enumerate(("all right products", "new ones"))] if "new, own 10" in x else []),
                                                                                             *([row("without own, over the weighed BM25", "new, without own", "the weighed BM25", 1)] if "the weighed BM25" in x else [])]),
                 *(["An answer without `own` took {:.1f} ms in the middle and {:.1f} at the 99th percentile, and 0.6.0's {:.1f} and {:.1f}.".format(*took["new, without own, ms"], *took["old, without own, ms"]), ""] if took else [])]
    return ["## Where 0.6.0 was judged, by the two versions' own builders and gateways", "", "Right products among ten, a customer, or an event of a category.", "", *text, *beside_lists(work)] if by else []


def by_shops(some, rng):
    """Of each shop of some and each comparison the right products of two lists: the change of the first over the second in all the shops, and in each of RESAMPLES draws of them."""
    drawn = np.vstack([np.ones(len(some)), rng.multinomial(len(some), np.full(len(some), 1 / len(some)), RESAMPLES)])
    sums = np.tensordot(drawn, np.array(some, float), 1)
    return sums[..., 0] / sums[..., 1] - 1


def beside_lists(work):
    """The small shops by the share of their order lines that /v1/recommend can read of a history, and this version against the simple lists that 0.6.0 was held against, whose right products of each shop its record has."""
    with gzip.open(sh.ROOT / "bench-results/candidate-060/small.json.gz", "rt") as f:
        record = json.load(f)["small"]
    by, shape, classes = defaultdict(lambda: defaultdict(list)), defaultdict(list), defaultdict(list)
    for r, at in zip(record, sorted(q.parent for q in (work / "small").glob("*/*/orders.json.gz")), strict=True):
        x, inside = json.loads((work / "judged" / f"{at.parent.name}-{at.name}.json").read_text()), r["who"]["inside"]
        assert at.parent.name == r["set"] and len(x["new, own auto"]) == inside["own auto/list a"][3], at
        by[r["group"]][r["set"]].append([(np.sum(x[f"new, {how}"], 0)[c], inside[other][0] + inside[other][1]) for how, other, c in AGAINST])
        with gzip.open(at / "orders.json.gz", "rt") as f:
            shop = json.load(f)
        mine = set(shop["mine"])
        known = [(t, u, i) for u, i, t in shop["rows"] if u in mine and t < shop["T"]]
        read = split.read_share(known)
        shape[r["set"]].append((len(known) / len({i for *_, i in known}), read))
        ten, new, old = (np.sum(x[how], 0)[0] for how in ("new, own 10", "new, own auto", "old, own auto"))
        classes[r["set"], bisect.bisect_right(READ, read)].append((len(x["new, own auto"]), (ten, old), (ten, new), (new, old)))
    cell = lambda v: f"{v[0]:+.1%} ({np.percentile(v[1:], 2.5):+.1%} to {np.percentile(v[1:], 97.5):+.1%})"
    text = ["### What the small shops are like", "", *lines_of(["set", "order lines per item", "of these on items that seven customers bought, the middle shop"], [[name, f"{min(x)[0]:.1f} to {max(x)[0]:.1f}", f"{np.median(x, 0)[1]:.0%}"] for name, x in sorted(shape.items())]),
            "### The small shops by the share of the order lines on items that seven customers bought, all right products", "",
            *lines_of(["set, share", "shops", "asked", "own 10 over 0.6.0's own auto", "own 10 over this version's own auto", "this version's own auto over 0.6.0's"],
                      [[f"{name}, {(0, *READ)[k]:.0%} to {(*READ, 1)[k]:.0%}", str(len(some)), f"{sum(n for n, *_ in some):,}", *(cell(v) for v in by_shops([pairs for _, *pairs in some], np.random.default_rng(SEED)).T)] for (name, k), some in sorted(classes.items())])]
    for group in ("1 to 9", "10 to 49", "50 or more"):
        rng = np.random.default_rng(SEED)
        changes = [by_shops(by[group][name], rng) for name in sorted(by[group])]
        text += [f"### Small shops where {group} customers bought an item again, their own customers", "",
                 *lines_of(["this version, over", "both, the mean", *sorted(by[group])], [[f"{how}, over {other.partition('/')[2]}, {('all right products', 'new ones')[c]}", *(cell(v[:, n]) for v in (np.mean(changes, 0), *changes))] for n, (how, other, c) in enumerate(AGAINST)])]
    return text


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What rules against a list that shows one other customer's purchases close, and what they cost.")
    p.add_argument("step", choices=("tells", "finds", "auto", "bulk", "helpers", "sellers", "table", "orders", "judged"))
    p.add_argument("work", type=lambda x: pathlib.Path(x).resolve())
    p.add_argument("--shop", nargs="+")
    p.add_argument("--rule", nargs="+", choices=RULES, default=list(RULES))
    p.add_argument("--jobs", type=int, default=os.cpu_count())
    p.add_argument("--set", nargs="+")
    for tree in ("--old", "--new"):
        p.add_argument(tree, type=lambda x: pathlib.Path(x).resolve())
    p.add_argument("--out", type=lambda x: pathlib.Path(x).resolve())
    a = p.parse_args()
    if a.step == "table":
        sys.exit(table(a.work, a.out))
    if a.step == "orders":
        sys.exit(orders(a.work, a.set))
    if a.step == "judged":
        with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
            sys.exit(any(ex.map(judged, [(a.work, x, {"old": a.old, "new": a.new}) for x in judged_of(a.work)])))
    shops_ = a.shop or {"tells": TELLS, "helpers": TELLS, "finds": FINDS, "auto": FINDS, "bulk": BULKS, "sellers": SELLERS}[a.step]
    todo = [(a.work, s, part, a.rule) for s in shops_ for part in (range(-1, 2 * SWAPPED) if a.step == "tells" else (0,))]
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
        list(ex.map(globals()[a.step], todo))
