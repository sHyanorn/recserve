"""Where recserve loses new items that BM25 between items finds, and ways to
find them (docs/DECISIONS.md, D251 to D257).

usage: partners.py lines|rival|sellers|moment|simple|strangers DATA WORK [--case NAME...] [--at N...]
       partners.py ladder|later DATA WORK [--case NAME...] [--at N...]
       partners.py lists DATA WORK --ways SET [--case NAME...] [--at N...] [--seed N...]
       partners.py loss|cost DATA WORK OUT
       partners.py ways|lengths DATA WORK OUT --registered COMMIT

DATA holds the files of make data for the six categories, X5's and Ta-Feng's
(again.py fetches the two), and WORK keeps what the steps compute, none of
which enters the repository; the same command goes on after a stop.

The sets are X5's customers whose ID has a SHA-256 that leaves 0 to 4 when
divided by 20, Ta-Feng, the three shops before their validation cuts and six
Amazon categories. A bundle is built every 28 days as README.md's Your own data
builds it, of the three years before. At the shops a request is a customer who
buys in the 28 days and had bought before, asked for at their start; right is
what they buy in them. At Amazon it is each event whose customer had one in
the 365 days before, asked for at its time. X5 and Ta-Feng are judged on the
last 28 days of their files and on the 28 before.

lines writes the orders of the shops. rival counts implicit's BM25 between
items by the rule of own_lists.py wider and new_lists.py: of the 36 settings,
of which 20 differ at Amazon's one line for a customer and an item, the one with
the most right items in the 28 days before a period, of equals the first. lists
replays what the builder and the gateway do (Side.ask, held against build.py by
test_partners.py), with the ways of a set of WAYS beside today's: a way names
which sources give candidates and which columns the ranker reads, and has a
ranker of its own, taught on its own candidates. sellers, moment and simple count
the other rivals, the best sellers of so many days, BM25 fitted anew each day
and a simple way of an independent reader, the first two at the customer's own
moment; strangers the customers without an order. loss, ways and lengths write
the tables from what these steps left in WORK, and cost what a table of partners
costs a build and a bundle.
"""

import argparse
import contextlib
import functools
import itertools
import json
import operator
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import build_time
import bundle_age as ba
import fresh
import new_lists
import own_lists
import rankers
import short_histories as sh
import split
import together

import numpy as np
import scipy.sparse as sp

HERE, SPAN, YEAR = pathlib.Path(__file__).resolve().parent, ba.SPAN, together.YEAR
X5 = tuple(f"X5-{r}" for r in range(5))
FILES = (*X5, together.GROCERY)  # judged on the last two periods of 28 days
SHOPS = (*FILES, *ba.SHOPS)
AMAZON = (*together.AMAZON, "Cell_Phones_and_Accessories", "Patio_Lawn_and_Garden")
SETS = (*SHOPS, *AMAZON)
SEEDS = (1, 2, 3)
SIX = 6  # settings of BM25 that are fitted anew each day to choose by
BEST = 0  # in the place of a setting: the best sellers of the 14 days before the period or, at Amazon, the request
SETTINGS = sh.load(HERE)[1].BM25 | own_lists.WIDER  # K, K1 and B of implicit's BM25, a K of None for every neighbour


class Case(NamedTuple):
    rows: list  # every event, (user, item, time), by time
    starts: list  # where the periods of 28 days begin, the first of which only chooses BM25's setting
    basket: bool  # a request for each customer at a period's start, or one for each event


def case(name, data, work):
    if (given := work / name / "starts.json").exists():  # a shop that another program wrote, as keep_case does
        return Case(again.kept_lines(work / name / "lines.csv.gz"), json.loads(given.read_text()), True)
    if name in FILES:
        rows = again.kept_lines(work / name / "lines.csv.gz")
        end = (max(t for *_, t in rows) // fresh.DAY + 1) * fresh.DAY  # the end of the file's last day
        return Case(sh.load(HERE)[0].inputs(rows, end, 1), [end - k * SPAN for k in (3, 2, 1)], True)
    if name in ba.SHOPS:
        c = ba.case(name, None, HERE, work)
        return Case(c.rows, [c.starts[0] - SPAN, *c.starts], True)
    rows, _, starts, _ = ba.of_category(data, name)
    return Case(rows, [starts[0] - SPAN, *starts], False)


def keep_case(name, work, rows, starts):
    """Writes a shop's orders as case reads them, in time order, and where its periods begin."""
    again.keep_lines(work / name / "lines.csv.gz", rows)
    (work / name / "starts.new").write_text(json.dumps(list(map(int, starts))))
    (work / name / "starts.new").rename(work / name / "starts.json")


def periods_of(a):
    return len(case(*a).starts)


def lines_of(a):
    """Writes the lines of a shop."""
    name, data, work = a
    if (kept := work / name / "lines.csv.gz").exists():
        return
    if name in ba.SHOPS:
        rows = sh.lines(sh.load(HERE)[0], work, name)
    elif name in X5:
        rows = again.cards(data / again.X5_FILE, X5.index(name))
        again.keep_lines(kept, rows)
    else:
        together.grocery(data)
        rows = [r for s in ("train", "test") for r in build.read_split(data, s, name)]
        again.keep_lines(kept, rows)
    print(name, f"{len(rows):,} lines of {len({u for u, *_ in rows}):,} customers", flush=True)


# BM25 by the rule


def tried(a):
    """How many items of implicit's BM25 with each of some settings, and with BEST of the best sellers, are right in a period, for each request; WORK keeps them."""
    name, at, settings, data, work = a
    paths = {n: work / "rival" / name / f"{at}-{n}.npy" for n in settings}
    if all(path.exists() for path in paths.values()):
        return
    c = case(name, data, work)
    lists = of_shop(c, at) if c.basket else of_category(c, at)
    for n, path in paths.items():
        if path.exists():
            continue
        began, right = time.time(), lists(n)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path.with_suffix(".new.npy"), right)
        path.with_suffix(".new.npy").rename(path)
        print(name, at, own_lists.named(SETTINGS[n]) if n != BEST else "best sellers", f"{len(right)} requests, {right.mean():.4f}, {time.time() - began:.0f} s", flush=True)


def fitted(rows, T, users, had, fill=None):
    """What gives the lists that own_lists.unseen makes with a setting, from one reading of the rows, all before T; with fill, {customer: items}, the places left empty get these in place of the best sellers before T, and with an empty one nothing."""
    shops, theirs = sh.load(HERE)
    x = shops.Input(None, T, rows, users)
    who, items = ({k: n for n, k in enumerate(sorted({r[j] for r in rows}))} for j in (0, 1))
    m = sp.csr_matrix((np.ones(len(rows), np.float32), ([who[u] for u, *_ in rows], [items[i] for _, i, _ in rows])), shape=(len(who), len(items)))
    m.sum_duplicates()
    of, sellers, names = np.array([who[u] for u in users]), theirs.best_sellers(x) if fill is None else None, list(items)

    def lists(n):
        ids, scores = own_lists.bm25(m, *SETTINGS[n]).recommend(of, m[of], N=sh.K, filter_already_liked_items=True) if n != BEST else np.zeros((2, len(of), 0))
        out = []
        for u, row, score in zip(users, ids, scores):
            shown = [names[i] for i, s in zip(row, score) if i >= 0 and np.isfinite(s) and s > 0 and names[i] not in had[u]]
            rest = (i for i in (sellers if fill is None else fill.get(u, ())) if i not in had[u] and i not in shown)
            out.append(shown + list(itertools.islice(rest, sh.K - len(shown))))  # as filled does, which reads every seller
        return out
    return lists


def of_shop(c, at):
    """The right items of these lists for each customer of a shop's period."""
    T = c.starts[at]
    asked = own_lists.Asked([r for r in c.rows if r[2] < T + SPAN], T)
    lists = fitted([r for r in c.rows if r[2] < T], T, asked.users, asked.had)
    return lambda n: asked.right(lists(n)).sum(1)


def refitted(a):
    """BM25's right items where each customer of a shop's period is asked for at their own first moment in it. It is fitted anew each day on the rows before that day, and its empty places get the best sellers of so many days until the moment. The length is that of sellers_rival, and the setting the one with the most right items in the period before for customers asked for in the same way, of equals the first: of the SIX that find the most there with the pairs of that period's start each is fitted anew each day too. Given both, as another shop chose them, none is chosen."""
    name, at, data, work, *given = a
    path = work / "rival" / name / f"{at}-moment.npz"
    if path.exists():
        return
    began, c = time.time(), case(name, data, work)
    n, days = given or (None, sellers_rival(name, at, work)[0])
    rows = sorted(c.rows, key=lambda r: (r[2], r[0], r[1]))
    e = new_lists.Events(rows, c.starts[1:])

    def customers(k):
        """The customers of the k-th period, what each had and buys, their first moments in it, and the best sellers at these."""
        T = c.starts[k]
        asked, place = own_lists.Asked([r for r in rows if r[2] < T + SPAN], T), {}
        for q in range(*np.searchsorted(e.t, [T, T + SPAN]).tolist()):
            place.setdefault(rows[q][0], q)
        by_time = sorted(asked.users, key=lambda u: place[u])
        sellers = new_lists.best_sellers(e, np.array([place[u] for u in by_time]), None, days)
        raw = np.unique([r[1] for r in rows])
        return asked, {u: rows[place[u]][2] for u in asked.users}, {u: raw[x[x >= 0]].tolist() for u, x in zip(by_time, sellers)}

    def each_day(k, settings):
        """The right items of the settings for the customers of the k-th period, and how many places are filled, each fitted anew each day."""
        (asked, moment, fill), T = customers(k), c.starts[k]
        right, filled = {n: np.zeros(len(asked.users)) for n in settings}, dict.fromkeys(settings, 0)
        for day in range(T, T + SPAN, fresh.DAY):
            if places_ := [r for r, u in enumerate(asked.users) if day <= moment[u] < day + fresh.DAY]:
                users = [asked.users[r] for r in places_]
                lists = fitted([r for r in rows if r[2] < day], day, users, asked.had, {})
                for n in settings:
                    shown = lists(n)
                    whole = [x + list(itertools.islice((i for i in fill[u] if i not in x), sh.K - len(x))) for u, x in zip(users, shown)]
                    right[n][places_] = [len(asked.bought[u].intersection(x)) for u, x in zip(users, whole)]
                    filled[n] += sum(sh.K - len(x) for x in shown)
        return right, filled
    if n is None:
        (asked, _, fill), T = customers(at - 1), c.starts[at - 1]
        lists = fitted([r for r in rows if r[2] < T], T, asked.users, asked.had, fill)
        found = {n: sum(len(asked.bought[u].intersection(x)) for u, x in zip(asked.users, lists(n))) for n in SETTINGS}
        six = sorted(found, key=lambda n: -found[n])[:SIX]
        found = {n: x.sum() for n, x in each_day(at - 1, sorted(six))[0].items()}
        n = own_lists.picked(found, list(found))
    right, filled = (x[n] for x in each_day(at, [n]))
    together.save(path, right=right, setting=n, days=days, filled=filled / (sh.K * len(right)))
    print("moment", name, at, own_lists.named(SETTINGS[n]), f"{days} days, {len(right)} requests, {right.mean():.4f}, {filled / (sh.K * len(right)):.0%} filled, {time.time() - began:.0f} s", flush=True)


def moment_rival(name, at, work):
    with np.load(work / "rival" / name / f"{at}-moment.npz") as d:
        return int(d["setting"]), int(d["days"]), float(d["filled"]), d["right"]


def of_category(c, at):
    """Which of the lists that new_lists.near makes with a setting for a category's period hold their event's item."""
    e = new_lists.Events(c.rows, c.starts[1:])
    asked, among = e.requests(at), np.zeros(int(e.i.max()) + 1, bool)
    among[e.i[e.export(at)]] = True
    sellers = new_lists.best_sellers(e, asked, among)
    return lambda n: ((new_lists.filled(new_lists.near(e, at, asked, n), sellers) if n != BEST else sellers) == e.i[asked][:, None]).any(1).astype(float)


def settings_of(name):
    return SETTINGS if name in SHOPS else new_lists.SETTINGS


def rival(name, at, work):
    """THE RULE: the setting of BM25 with the most right items in the period before at, of equals the first, and its right items in the period at."""
    found = {n: np.load(work / "rival" / name / f"{at - 1}-{n}.npy").sum() for n in settings_of(name)}
    n = own_lists.picked(found, list(found))
    path = work / "rival" / name / f"{at}-{n}.npy"
    return n, np.load(path) if path.exists() else None


# Tables of partners


class How(NamedTuple):
    """How a table counts the items that go together."""

    of: str = "customer"  # items of one customer, of one "order", or at most build.COOC_WINDOW "places" apart in a customer's sequence
    k1: float = 0  # of BM25's weight of an item, as b; the two at 0 count each pair of a customer and an item once
    b: float = 0
    weighed: bool = True  # a customer counts for less the more they bought, as in BM25
    most: int | None = None  # partners that an item keeps, None for all
    half: float | None = None  # what a request reads of it: the days after which a line of its history counts half, None for never
    sold: bool = False  # and whether the sum is times the root of 1 + the sales of the last 7 days
    whole: bool = False  # and whether it reads those of a history too that Side.reads leaves out


def weighed(rows, ix, how):
    """How much a customer, or an order, of the rows says of each item, a row: x of the table x @ x.T."""
    who, n = {}, len(ix)
    at = np.array([(who.setdefault(u if how.of != "order" else (u, t), len(who)), ix[i] - 1) for u, i, t in rows])
    x = sp.csr_matrix((np.ones(len(at), np.float32), (at[:, 0], at[:, 1])), shape=(len(who), n))
    x.sum_duplicates()
    x = x.T.tocsr()
    bought, lines = np.asarray(x.sum(1)).ravel(), np.bincount(x.indices, minlength=len(who))  # of each item, and different items of each customer
    x.data *= (how.k1 + 1) / (how.k1 * (1 - how.b + how.b * np.repeat(bought / bought.mean(), np.diff(x.indptr))) + x.data)
    if how.weighed:
        x.data *= (np.log(n) - np.log1p(lines))[x.indices]
    return x.astype(np.float32)


def table(rows, ix, how):
    """What each item, a row, says of the others, by internal ID: implicit's BM25 between items but for the item itself, which implicit keeps among its K."""
    if how.of == "places":
        s = together.positions(rows, ix, defaultdict(lambda: 1))
        return s if how.most is None else together.cut(s, how.most)[0].tocsr()
    x, n = weighed(rows, ix, how), len(ix)
    s = (x @ x.T).tocsr()
    s.setdiag(0)
    s.eliminate_zeros()
    s = sp.csr_matrix((s.data, s.indices + 1, np.append(0, s.indptr)), shape=(n + 1, n + 1))
    return s if how.most is None else together.cut(s, how.most)[0].tocsr()


class Pairs:
    """The rows of table's matrix with every partner, each made when it is read: of a large category all of them take more memory than a machine has."""

    def __init__(self, rows, ix, how):
        self.x = weighed(rows, ix, how)
        self.by_customer = self.x.T.tocsr()

    def __getitem__(self, items):
        s = (self.x[items - 1] @ self.by_customer).tocsr()
        kept = (s.indices != np.repeat(items - 1, np.diff(s.indptr))) & (s.data != 0)
        return sp.csr_matrix((s.data[kept], s.indices[kept] + 1, np.append(0, np.cumsum(kept))[s.indptr]), shape=(len(items), self.x.shape[0] + 1))


def most_of(m, k, rows=2000):
    """together.cut's first matrix, the k highest of each row and of equals the lower ID, a few rows at a time, for the memory."""
    out = []
    for a in range(0, m.shape[0], rows):
        some = m[a : a + rows].tocoo()
        by = np.lexsort((some.col, -some.data, some.row))
        row = some.row[by]
        by = by[(np.arange(len(by)) - np.searchsorted(row, row) < k) & (some.data[by] > 0)]
        out.append(sp.csr_matrix((some.data[by], (some.row[by], some.col[by])), shape=some.shape))
    return sp.vstack(out).tocsr()


def tables_of(rows, ix, hows):
    """The tables that Side reads, {name: (how, matrix)}, each count made once."""
    def kind(how, **more):
        return how._replace(half=None, sold=False, **more)
    whole, cut = {}, {}
    for how in hows.values():
        if (k := kind(how, most=None)) not in whole:
            whole[k] = table(rows, ix, k)
        if kind(how) not in cut:
            cut[kind(how)] = whole[k] if how.most is None else most_of(whole[k], how.most)
    return {n: (how, cut[kind(how)]) for n, how in hows.items()}


# Older purchases that count for less, times what sells now: a simple way of an independent reader


HALVES, POWERS, SOLD = (None, 240, 120, 60, 30, 15), (0, .25, .5, 1, 2), (3, 7, 14, 28, 56)
SIMPLE = [(h, d, q) for h in HALVES for d in SOLD for q in POWERS]  # half-life of a line in days, days of the sales, and their power
STEPS = ({30: 15}, {7: 3, 28: 56}, {1: 2})  # the ends of D252's list of 60, and the step beyond each, which a period reads when it takes the end


class Sales:
    """How often each item sold in the days before a time that only goes on, and the best sellers by that."""

    def __init__(self, state, days):
        self.ts, self.item, self.span = state.ev_ts, state.ev_item, days * fresh.DAY
        self.n, self.lo, self.hi = np.zeros(state.n, int), 0, 0
        self.pool, self.least = np.zeros(0, int), np.inf  # holds every item that sold least times, and some that did not

    def to(self, ts):
        lo, hi = np.searchsorted(self.ts, (ts - self.span, ts)).tolist()
        come = self.item[max(self.hi, lo) : hi]
        np.add.at(self.n, come, 1)
        np.subtract.at(self.n, self.item[self.lo : min(self.hi, lo)], 1)
        self.lo, self.hi, self.sorted = lo, hi, None
        if len(come := come[self.n[come] >= self.least]):
            self.pool = np.union1d(self.pool, come)

    def best(self, most):
        """The most items that sold most, or a few more, of equals the lower ID first."""
        if self.least > 1 and (self.n[self.pool] >= self.least).sum() < most:
            wide = min(4 * most, len(self.n))
            self.least = max(np.partition(self.n, len(self.n) - wide)[len(self.n) - wide], 1)
            self.pool, self.sorted = np.flatnonzero(self.n >= self.least), None
        if self.sorted is None:
            by = self.pool[np.lexsort((self.pool, -self.n[self.pool]))]
            self.sorted = by[self.n[by] >= self.least].tolist()
        return self.sorted


def simple_right(c, at, rows, ix, live, reads=None):
    """The requests of a period, and the right items of each of SIMPLE for each: BM25 with K1 1.2, B 0 and every neighbour, summed over all that the customer had bought, a line counting half after each half-life, times (1 + the sales of the last days) to a power; the places left empty get the best sellers of those days. The pairs are those before the period, as a bundle's are, and the sales those before the request. A shop's customers are asked for at the start and at their own moment, for which the pairs too are counted anew each day, with the items first sold since. reads, if given, says of a history's items and a time which of them a list is made of."""
    T = c.starts[at]
    asked, state, lines = Asked(c, at, rows, ix, live), fresh.State(rows, ix), defaultdict(list)
    for u, i, t in sorted(set(rows), key=lambda r: r[2]):
        lines[u].append((t, ix.get(i, 0)))
    sales, mark = [Sales(state, d) for d in SOLD], np.zeros(len(ix) + 1, bool)
    powers = np.arange(1., 2 + np.bincount(state.ev_item).max())[None] ** np.array(POWERS)[:, None]  # of 1 + each number of sales
    fitted_at, now, right = None, None, np.zeros((len(asked.users), len(SIMPLE)), np.int8)
    for r in sorted(range(len(asked.users)), key=lambda r: asked.ts[r]):
        ts = asked.ts[r]
        if (day := T + (ts - T) // fresh.DAY * fresh.DAY if live else T) != fitted_at:
            s, fitted_at = Pairs([q for q in rows if q[2] < day], ix, How("customer", 1.2, 0)), day
        if ts != now:
            now = ts
            for x in sales:
                x.to(ts)
        past = [(t, i) for t, i in lines[asked.users[r]] if t < ts and i]
        read = [q for q, ok in zip(past, reads(np.array([i for _, i in past], int), ts)) if ok] if reads else past
        right[r] = simply(read, {i for _, i in past}, ts, s, sales, powers, mark, asked.wanted[r])
    return asked, right


def simple(a):
    """simple_right for a period of a set, which WORK keeps."""
    name, at, data, work = a
    out = work / "simple" / name / f"{at}.npz"
    if out.exists():
        return
    began, c = time.time(), case(name, data, work)
    T = c.starts[at]
    known, rows = ([r for r in c.rows if T - ba.EXPORT <= r[2] < end] for end in (T, T + SPAN))
    got = {}
    for live in (False, True) if c.basket else (False,):
        ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in (rows if live else known)}), 1)}
        asked, got["moment" if live else "start"] = simple_right(c, at, rows, ix, live)
    together.save(out, users=np.array(asked.users), **got)
    k = SIMPLE.index((120, 7, .5))
    print("simple", name, at, f"{len(asked.users)} requests, {[(how, *(x.mean(0)[j].round(4).item() for j in (0, k, x.sum(0).argmax()))) for how, x in got.items()]}, {time.time() - began:.0f} s", flush=True)


def simply(past, had, ts, s, sales, powers, mark, wanted):
    """How many of the items wanted each of SIMPLE shows a customer who bought had, of which it reads past, (time, item), given the pairs s, the Sales of each of SOLD, and the powers of 1 + a number of sales. mark is for scratch, all False."""
    if not wanted:
        return 0
    if not past:
        return [len(wanted.intersection(itertools.islice((j for j in sales[SOLD.index(d)].best(len(had) + sh.K) if j not in had), sh.K))) for _, d, _ in SIMPLE]
    t, i = map(np.array, zip(*past))
    seen, of = np.unique(i, return_inverse=True)
    age = (ts - t) / fresh.DAY
    weights = np.stack([np.bincount(of, np.ones(len(t)) if h is None else .5 ** (age / h)) for h in HALVES])
    said = s[seen]
    mark[said.indices] = True
    cols = np.flatnonzero(mark)
    mark[cols] = False
    mark[list(had)] = True
    own = mark[cols]
    mark[list(had)] = False
    said = sp.csr_matrix((said.data.astype(float), np.searchsorted(cols, said.indices), said.indptr), shape=(len(seen), len(cols)))
    scores = (said.T @ weights.T).T  # half-lives x items
    scores[:, own] = 0
    boost = np.concatenate([powers[:, x.n[cols]] for x in sales])
    every, right = (scores[:, None] * boost[None]).reshape(len(SIMPLE), -1), []
    top = np.argpartition(-every, sh.K, axis=1)[:, : sh.K] if every.shape[1] > sh.K else np.tile(np.arange(every.shape[1]), (len(SIMPLE), 1))
    for k, places in enumerate(top.tolist()):
        shown = {int(cols[j]) for j in places if every[k, j] > 0}
        if len(shown) < sh.K:
            best = sales[SOLD.index(SIMPLE[k][1])].best(len(had) + 2 * sh.K)
            shown |= set(itertools.islice((j for j in best if j not in shown and j not in had), sh.K - len(shown)))
        right.append(len(wanted.intersection(shown)))
    return right


SPANS = (1, 2, 3, 7, 14, 28)  # days of the best sellers, for a customer asked for at their own moment


def sellers_at(a):
    """The right items of the ten best sellers of each of SPANS days before the own moment of each customer of a shop's period, of all items sold until then but what the customer had."""
    name, at, data, work = a
    out = work / "sellers" / name / f"{at}.npz"
    if out.exists():
        return
    c = case(name, data, work)
    T, rows = c.starts[at], sorted(c.rows, key=lambda r: (r[2], r[0], r[1]))
    e, bought, first_row = new_lists.Events(rows, c.starts[1:]), defaultdict(set), {}
    for q in range(*np.searchsorted(e.t, [T, T + SPAN]).tolist()):
        if e.before[q] or int(e.u[q]) in first_row:
            bought[int(e.u[q])].add(int(e.i[q]))
            first_row.setdefault(int(e.u[q]), q)
    asked = np.array(sorted(first_row.values()))
    asked = asked[[e.t[e.past(q)[0]] < T for q in asked.tolist()]]  # who had bought before the period
    users = [int(e.u[q]) for q in asked]
    right = np.stack([[len(bought[u].intersection(x)) for u, x in zip(users, new_lists.best_sellers(e, asked, None, d).tolist())] for d in SPANS], 1)
    order = np.argsort(users)  # numbered by name, as the other lists stand
    together.save(out, users=np.unique([r[0] for r in rows])[np.array(users)[order]], right=right[order])
    print("sellers", name, at, f"{len(users)} requests, {right.mean(0).round(4).tolist()}", flush=True)


def named_simple(setting):
    half, days, power = setting
    return f"half-life {half or 'none'}, {days} days, power {power:g}"


def simple_pick(right):
    """The place in SIMPLE of the setting with the most right items, of equals the first. It is of D252's 60, and where one of its three values stands at an end of their list, of the longer list with the step beyond that end."""
    beyond = [set(ends.values()) for ends in STEPS]

    def taken():
        return max((k for k, setting in enumerate(SIMPLE) if not any(x in some for x, some in zip(setting, beyond))), key=lambda k: (right[k], -k))
    beyond = [some - {ends.get(x)} for x, some, ends in zip(SIMPLE[taken()], beyond, STEPS)]
    return taken()


def simple_rival(name, at, work, how="start"):
    """The setting that simple_pick takes by the period before at, asked for in the same way, and its right items in the period at."""
    with np.load(work / "simple" / name / f"{at - 1}.npz") as d:
        k = simple_pick(d[how].sum(0, dtype=int))
    with np.load(work / "simple" / name / f"{at}.npz") as d:
        return SIMPLE[k], d[how][:, k].astype(float)


def sellers_rival(name, at, work):
    """The same of SPANS, for customers asked for at their own moment."""
    before, here = (np.load(work / "sellers" / name / f"{k}.npz") for k in (at - 1, at))
    k = int(before["right"].sum(0).argmax())
    return SPANS[k], here["right"][:, k].astype(float)


# What a request reads


DAYS = (1, 2, 3, 7, 14, 28)  # of part 3


class Reading(NamedTuple):
    latest: int = build.MAX_SEQ_LEN  # lines of the history that the user vector is made of
    days: int = 14  # of the best sellers and of window_count
    lengths: tuple = ()  # more columns and candidates: the sales and the best sellers of so many days
    every: bool = False  # more columns: the two of the pairs, summed over every line of the history
    live: bool = False  # a shop's customer is asked for at their first moment in the period, with the events until then, and not at its start; right is the same


NEAR, PAIRS, SELLERS, FIRST_LENGTH, FIRST_TABLE = 1, 2, 4, 8, 256  # bits: which source names a candidate; those of the other lengths and of the tables follow theirs
NAMED = 200  # items that a table names
FEATURES = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES]


class Side:
    """A bundle asked where the gateway has the events of state: its vectors, and the tables {name: (how, matrix)} of the same rows."""

    def __init__(self, vecs, reg, state, tables, reading=Reading(), used=2**32 - 1):
        self.vecs, self.v, self.m, self.state = vecs, vecs.astype(np.float64), build.fold_in_matrix(vecs, reg), state
        self.norm, self.some = np.sqrt((self.v * self.v).sum(1)), np.any(vecs != 0, axis=1)
        self.used = used  # the bits of the sources that a way asks: the candidates of no other are kept
        self.tables, self.reading, self.at, self.read_at = tables, reading, None, None
        # Of every item, and all 0 between two requests, so that a request touches those that it names alone.
        self.sums, self.shares, self.more, self.more_shares = np.zeros((4, len(vecs)))
        self.said, self.places, self.bits = np.zeros((len(tables), len(vecs))), np.zeros((1 + len(reading.lengths), len(vecs))), np.zeros(len(vecs), np.uint32)
        self.best = [np.zeros(0, int)] * len(self.places)

    def now(self, ts):
        """The counts and the best sellers at ts."""
        if ts != self.at:
            days = (self.reading.days, *self.reading.lengths)
            counts = {d: self.state.counts(ts, d * fresh.DAY) for d in {*days, 7, build.RECENT // fresh.DAY}}
            self.counts, self.recent, self.week, self.at = counts[days[0]], counts[build.RECENT // fresh.DAY], counts[7], ts
            self.lengths = [counts[d] for d in days[1:]]
            for k, d in enumerate(days):  # popular_score, the best sellers' places
                self.places[k, self.best[k]] = 0
                self.best[k] = best_of(counts[d]) if k else self.sellers(ts)
                self.places[k, self.best[k]] = 1 / np.arange(1, len(self.best[k]) + 1)

    def sellers(self, ts):
        """The best sellers that are candidates, best first."""
        return best_of(self.counts)

    def reads(self, hist, ts):
        """Which lines of a history a list is made of."""
        return np.ones(len(hist), bool)

    def stranger(self, hist, ts, days):
        """What a customer gets of whose history no line is read."""
        return self.state.best_sellers(ts, days * fresh.DAY, sh.K)

    def partners(self, item, ts):
        """What the stream state says goes with an item; at the shops every request has one time."""
        if ts != self.read_at:
            self.read, self.read_at = {}, ts
        if item not in self.read:
            self.read[item] = self.state.partners(item, ts, build.COOC_TOP)
        return self.read[item]

    def vector(self, hist):
        return build.unit(build.fold_in(self.m, self.vecs, hist, self.reading.latest))

    def ask(self, some, batch=100):
        """For each request (history oldest first, time, the times of the history) its candidates by every source, best retrieval score first, the bits of the sources that name each, its features and the tables' columns; and the same features of the history's own items, by ID."""
        for a in range(0, len(some), batch):
            part = some[a : a + batch]
            kept = [self.reads(h, ts) for h, ts, _ in part]
            users, read = np.stack([self.vector(h[k]) for (h, *_), k in zip(part, kept)]).astype(np.float64), np.concatenate(kept)
            dots = users @ self.v.T
            flat, days = np.concatenate([h for h, *_ in part]), np.concatenate([(ts - np.asarray(t)) / fresh.DAY for _, ts, t in part])
            of, said = np.repeat(np.arange(len(part)), [len(h) for h, *_ in part]), []
            for how, partners in self.tables.values():
                counts = np.ones(len(flat)) if how.half is None else .5 ** (days / how.half)
                whole = sp.csr_matrix(((counts if how.whole else counts * read).astype(partners.dtype), (of, flat)), shape=(len(part), len(self.v)))
                whole.sum_duplicates()
                whole = (whole @ partners).tocsr()
                whole.sort_indices()
                said.append(whole)
            for r, (h, ts, _) in enumerate(part):
                yield self.one(h[kept[r]], np.unique(h), ts, dots[r] if users[r].any() else None, [(s.indices[s.indptr[r] : s.indptr[r + 1]], s.data[s.indptr[r] : s.indptr[r + 1]]) for s in said])

    def one(self, hist, seen, ts, dots, said):
        self.now(ts)
        said = [(i, v * np.sqrt(1 + self.week[i]) if how.sold else v) for (i, v), (how, _) in zip(said, self.tables.values())]
        latest = hist[::-1][: build.COOC_SEEDS]
        cooc, share, more, more_share, bits = self.sums, self.shares, self.more, self.more_shares, self.bits
        touched, named = [seen], [seen, *self.best]  # what is 0 again at the end
        for s, seed in enumerate(hist[::-1][: build.HISTORY if self.reading.every else build.COOC_SEEDS].tolist()):
            ids, counts = self.partners(seed, ts)
            if len(ids):
                c, near = counts / (s + 1) ** .5, s < build.COOC_SEEDS
                (cooc if near else more)[ids] += c
                (share if near else more_share)[ids] += c / counts.sum()
                touched.append(ids)
                if near:
                    bits[ids] |= PAIRS
                    named.append(ids)
        for best, bit in zip(self.best, (SELLERS, *(FIRST_LENGTH << k for k in range(len(self.lengths))))):
            bits[best] |= bit
        if dots is not None:
            pool = np.where(self.some, dots, -np.inf)
            pool[seen] = -np.inf
            named.append(first(pool, build.VECTOR_TOP))
            bits[named[-1]] |= NEAR
        for k, (ids, values) in enumerate(said):
            self.said[k, ids] = values
            new = (values > 0) & ~np.isin(ids, seen)
            named.append(ids[new][first(values[new], NAMED)])
            bits[named[-1]] |= FIRST_TABLE << k
        named = np.concatenate(named)
        bits[seen] = bits[0] = 0
        pop = self.places[0]

        def columns(ids):
            out = np.zeros((len(ids), len(FEATURES) + 2 * (len(said) + len(self.lengths) + self.reading.every)))
            if dots is not None:
                out[:, 0] = dots[ids]
            out[:, 1], out[:, 2], out[:, 3], out[:, 5] = np.log1p(cooc[ids]), pop[ids], self.norm[ids], np.log1p(len(hist))
            if len(latest):
                lengths = self.norm[ids][:, None] * self.norm[latest]
                cosines = np.divide(self.v[ids] @ self.v[latest].T, lengths, out=np.zeros(lengths.shape), where=lengths > 0)
                out[:, 4], out[:, 9] = cosines[:, 0], cosines.max(1)
            began = np.minimum(self.state.first_ts[ids], ts)
            out[:, 6], out[:, 7] = np.log1p(self.counts[ids]), np.where(began < ts, np.log1p((ts - began) / fresh.DAY), 0)
            out[:, 8], out[:, 10] = np.log1p(100 * share[ids]), np.log1p(self.recent[ids])
            for k, (_, values) in enumerate(said):
                x = np.maximum(self.said[k, ids], 0).astype(values.dtype)
                out[:, len(FEATURES) + 2 * k], out[:, len(FEATURES) + 2 * k + 1] = np.log1p(x), np.log1p(1000 * x / (values.sum() or 1))
            for k, counts in enumerate(self.lengths):
                at = len(FEATURES) + 2 * (len(said) + k)
                out[:, at], out[:, at + 1] = np.log1p(counts[ids]), self.places[k + 1, ids]
            if self.reading.every:
                out[:, -2], out[:, -1] = np.log1p(cooc[ids] + more[ids]), np.log1p(100 * (share[ids] + more_share[ids]))
            return out.astype(np.float32)
        ids = np.unique(named)
        ids = ids[bits[ids] & self.used > 0]
        by = dots[ids] if dots is not None else np.maximum(np.log1p(cooc[ids]), pop[ids])
        ids = ids[np.argsort(-by, kind="stable")]
        got = ids, bits[ids], columns(ids), seen, columns(seen)
        bits[named] = 0
        for ids in touched:
            cooc[ids] = share[ids] = more[ids] = more_share[ids] = 0
        for k, (ids, _) in enumerate(said):
            self.said[k, ids] = 0
        return got


def best_of(counts):
    """The best sellers by counts, ties to the lower ID, as many as the service names."""
    ids, most = np.flatnonzero(counts), build.POPULAR_CANDIDATES
    if len(ids) > most:
        ids = ids[counts[ids] >= np.partition(counts[ids], -most)[-most]]
    return ids[np.lexsort((ids, -counts[ids]))[:most]]


def first(score, most):
    """The IDs of the most highest scores that are finite, ties to the lower ID, in no order."""
    ids = np.flatnonzero(score > -np.inf)
    if len(ids) <= most:
        return ids
    ids = ids[score[ids] >= np.partition(score[ids], -most)[-most]]
    return ids[np.argsort(-score[ids], kind="stable")[:most]]


# Ways


def names(tables, reading=Reading()):
    """The names of Side's columns."""
    return [*FEATURES, *(f"{what} of {t}" for t in tables for what in ("sum", "share")), *(f"{what} of {d} days" for d in reading.lengths for what in ("sales", "place")), *(f"{f} of every line" for f in COUNTS * reading.every)]


class Way(NamedTuple):
    sources: int = NEAR | PAIRS | SELLERS
    more: tuple = ()  # columns that the ranker reads beside today's, by their names
    without: tuple = ()  # and those of today's that it does not read
    teach: tuple = ("moment",)  # whether those who teach are asked for at their first moment in the newest file, at its "start", or at both
    days: int = 14  # of the best sellers that a customer without a history in the retention gets
    by: str = ""  # in place of a ranker of its own: a column to order by, or the way whose ranker it takes

    def rows(self, bits):
        """The candidates of a request that the ranker sees."""
        return np.flatnonzero(bits & self.sources)[: build.RANKER_ROWS]

    def columns(self, every):
        return [every.index(f) for f in (*(f for f in FEATURES if f not in self.without), *self.more)]


VECTORS = ("vector_score", "item_norm", "last_item_cosine", "nearest_cosine")
COUNTS = ("cooc_count", "pair_share")
TODAY, BOTH, LENGTHS = "today", ("start", "moment"), tuple(d for d in DAYS if d != 14)


class Set(NamedTuple):
    """Ways that read the same tables."""

    tables: dict  # {name: how, of table}, or a function of the case's name and period to it
    ways: dict
    reading: Reading = Reading()
    auto: bool = False  # `own` "auto" too
    both: bool = False  # a shop's customers asked for at the start and, once more, at their own moment
    apart: bool = False  # and once more with `own` "auto" where the weights of the customer's own items do not read the ways' own columns

    def used(self):
        """The bits of the sources that its ways ask."""
        return functools.reduce(operator.or_, (way.sources for way in self.ways.values()), 0)


def of_rival(work, name, at):
    """The table of the BM25 that the rule takes for a period."""
    k, k1, b = SETTINGS[rival(name, at, work)[0]]
    return {"BM25": How("customer", k1, b, True, k and k - 1)}


WHOLE = How("customer", 1.2, .1, True, 50)  # the pairs in the whole of each customer's history, with the weights of BM25 that shops take
ALL = NEAR | PAIRS | SELLERS | FIRST_TABLE
APART = "auto, weighed apart"  # `own` "auto" where the weights of the customer's own items do not read a way's own columns
ASKED_AT = {False: "asked at the start", True: "asked at their moment"}
TAKEN = "a column from 50 partners, older lines counting for less"  # by D252
NARROW = {"20 partners": (20, 1.2, .1), "10 partners": (10, 1.2, .1), "10 partners, K1 0 and B 0": (10, 0, 0), "5 partners": (5, 1.2, .1), "5 partners, K1 0 and B 0": (5, 0, 0)}  # their number, K1 and B
WAYS = {
    # Part 1: what BM25's own score is worth to the ranker, as candidates and as a feature.
    "loss": Set(of_rival, {
        TODAY: Way(),
        "no vectors": Way(PAIRS | SELLERS, without=VECTORS),
        "no pairs": Way(NEAR | SELLERS, without=COUNTS),
        "BM25's 200 as candidates": Way(ALL),
        "BM25's score as a feature": Way(more=("sum of BM25",)),
        "both": Way(ALL, ("sum of BM25",)),
        "both, the share too": Way(ALL, ("sum of BM25", "share of BM25")),
        "both, the share alone": Way(ALL, ("share of BM25",)),
        "both, no pairs of today's": Way(NEAR | SELLERS | FIRST_TABLE, ("sum of BM25",), COUNTS),
        "BM25's 200 as candidates, today's ranker as it was taught": Way(ALL, by=TODAY),
        "today's candidates in the order of BM25's score": Way(by="sum of BM25"),
        "BM25's 200 in its order": Way(FIRST_TABLE, by="sum of BM25"),
        "both, no vectors": Way(PAIRS | SELLERS | FIRST_TABLE, ("sum of BM25",), VECTORS),
    }, auto=True),
    # Part 1: the moment at which a shop's customers are asked for and that at which they teach.
    **{f"{ASKED_AT[live]}, taught at {' and '.join(teach)}": Set(of_rival, {TODAY: Way(teach=teach), "BM25's score as a feature": Way(more=("sum of BM25",), teach=teach), "today's candidates in the order of BM25's score": Way(by="sum of BM25")}, Reading(live=live), True)
       for live, teach in ((False, ("moment",)), (True, ("moment",)), (False, ("start",)), (True, ("start",)), (False, ("start", "moment")), (True, ("start", "moment")))},
    # The ways of D252, and part 3's: the best sellers of other days than 14, as candidates and in popular_score and window_count.
    "ways": Set({"50": WHOLE, "200": WHOLE._replace(most=200), "fading": WHOLE._replace(half=120), "simple": How("customer", 1.2, 0, True, 200, 120, True)}, {
        TODAY: Way(),
        "today's pairs of every line": Way(more=tuple(f"{f} of every line" for f in COUNTS), without=COUNTS),
        "taught at two moments": Way(teach=BOTH),
        "a column from 50 partners": Way(more=("sum of 50",)),
        "a column from 50 partners, older lines counting for less": Way(more=("sum of fading",)),
        "a column from 200 partners": Way(more=("sum of 200",)),
        "a column from 50 partners, taught at two moments": Way(more=("sum of 50",), teach=BOTH),
        "that and yesterday's sales": Way(NEAR | PAIRS | SELLERS | FIRST_LENGTH, ("sum of 50", "sales of 1 days", "sales of 2 days"), teach=BOTH),
        "the simple way as a column and as candidates": Way(NEAR | PAIRS | SELLERS | FIRST_TABLE << 3, ("sum of simple",)),
        "50 partners in place of today's pairs": Way(NEAR | SELLERS | FIRST_TABLE, ("sum of 50",), COUNTS),
        **{f"{d} days": Way(NEAR | PAIRS | FIRST_LENGTH << k, (f"sales of {d} days", f"place of {d} days"), ("window_count", "popular_score"), days=d) for k, d in enumerate(LENGTHS)},
    }, Reading(lengths=LENGTHS, every=True), True, True),
    # The narrower tables of D256, each like the way that D252 took but for its number of partners and its weights.
    "narrow": Set({TAKEN: WHOLE._replace(half=120), **{w: WHOLE._replace(most=n, half=120, k1=k1, b=b) for w, (n, k1, b) in NARROW.items()}}, {TODAY: Way(), **{w: Way(more=(f"sum of {w}",)) for w in (TAKEN, *NARROW)}}, auto=True, both=True, apart=True),
}


@contextlib.contextmanager
def ranker_of(columns):
    """build.py's functions for a ranker over other columns than its own: the others never lower a score as they rise. In a linear ranker one that takes the place of a feature has its general weight, and one beside it 0."""
    known = dict(zip(FEATURES, build.GENERAL))
    known |= {c: known[f] for c in columns for f in [stands_for(c)] if f and f not in columns}
    kept = build.RANKER_FEATURES, build.RECENCY_FEATURES, build.RISING, build.GENERAL
    build.RANKER_FEATURES, build.RECENCY_FEATURES = list(columns), []
    build.RISING, build.GENERAL = build.RISING | {c for c in columns if c not in FEATURES}, [known.get(c, 0.) for c in columns]
    try:
        yield
    finally:
        build.RANKER_FEATURES, build.RECENCY_FEATURES, build.RISING, build.GENERAL = kept


def stands_for(column):
    """The feature whose place a column can take, None for a table's share."""
    what, _, of = column.partition(" of ")
    return column if column in FEATURES else what if of == "every line" else {"sales": "window_count", "place": "popular_score", "sum": "cooc_count"}.get(what)


class Lesson(NamedTuple):
    key: tuple  # the customer and the time
    when: set  # of "start" and "moment" those that this time is
    ids: np.ndarray
    bits: np.ndarray
    x: np.ndarray
    own_x: np.ndarray
    y: np.ndarray
    own_y: np.ndarray
    wanted: set


def lessons_of(side, users, history, begin, wanted, ways, auto=True):
    """The requests that teach, in the order in which build.ranker_queries draws them, until each way has as many as it learns from. begin gives for each customer the times at which they are asked for, {when: time}. Without auto those that want no candidate teach nothing and are not kept."""
    ways = {n: way for n, way in ways.items() if not way.by}
    enough, needed, out, asks = dict.fromkeys(ways, 0), {when for way in ways.values() for when in way.teach}, [], []
    for u in np.random.default_rng(build.SEED).permutation(users).tolist():
        asks += [(u, ts, {w for w in needed if begin[u][w] == ts}) for ts in sorted({begin[u][w] for w in needed})]
    for a in range(0, len(asks), 500):
        waiting = {w for n, way in ways.items() if enough[n] < build.MOST for w in way.teach}  # what no way needs any more is not kept
        some = [(u, ts, when, *history(u, ts)[:2]) for u, ts, when in asks[a : a + 500] if when & waiting]
        for (u, ts, when, h, _), (ids, bits, x, own, own_x) in zip(some, side.ask([(h, ts, t) for _, ts, _, h, t in some])):
            y = np.isin(ids, list(wanted[u]))
            if not auto and not y.any():
                continue
            out.append(Lesson((u, ts), when, ids, bits, x, np.column_stack([own_x, np.log1p(np.bincount(np.searchsorted(own, h)))]).astype(np.float32), y, np.isin(own, list(wanted[u])), wanted[u]))
            for n, way in ways.items():
                if when.intersection(way.teach):
                    at = y[way.rows(bits)]
                    enough[n] += bool(at.any() and not at.all())
        if min(enough.values()) >= build.MOST:
            break
    return out


class Trees:
    """The scores of a ranker of build.tree_ranker, quicker than by ONNX Runtime where a request has a few hundred rows (Lucchese et al., QuickScorer, 2015): for each feature a table says which leaves its value leaves open in every tree, and the first leaf that all leave open is the row's."""

    FIRST = np.array([0, *((k & -k).bit_length() - 1 for k in range(1, 256))])

    def __init__(self, graph):
        a = {x.name: list(x.ints or x.floats or x.strings) for x in graph.graph.node[0].attribute if x.name.startswith(("nodes", "target"))}
        nodes = {(t, n): k for k, (t, n) in enumerate(zip(a["nodes_treeids"], a["nodes_nodeids"]))}
        weights = dict(zip(zip(a["target_treeids"], a["target_nodeids"]), a["target_weights"]))
        self.size = max(a["nodes_treeids"]) + 1
        self.values, tests = np.zeros((self.size, 8)), []

        def walk(t, n, leaf):
            """Numbers the leaves below a node from left to right and returns the next number."""
            k = nodes[t, n]
            if a["nodes_modes"][k] == b"LEAF":
                self.values[t, leaf] = weights[t, n]
                return leaf + 1
            middle = walk(t, a["nodes_truenodeids"][k], leaf)
            tests.append((a["nodes_featureids"][k], np.float32(a["nodes_values"][k]), t, 255 & ~((1 << middle) - (1 << leaf))))  # above it none of those to the left is left open
            return walk(t, a["nodes_falsenodeids"][k], middle)
        roots = {}
        for t, n in nodes:
            roots[t] = min(n, roots.get(t, n))  # build.tree_ranker numbers a tree's root first
        for t, n in roots.items():
            assert walk(t, n, 0) <= 8
        self.tables = []
        for f in sorted({f for f, *_ in tests}):
            some = sorted(x[1:] for x in tests if x[0] == f)
            at = np.unique([x[0] for x in some])
            table_ = np.full((len(at) + 1, self.size), 255, np.uint8)
            for value, t, mask in some:
                table_[np.searchsorted(at, value) + 1, t] &= mask
            self.tables.append((f, at, np.bitwise_and.accumulate(table_, 0)))
        self.values = self.values.ravel()

    def __call__(self, x):
        open_ = np.full((len(x), self.size), 255, np.uint8)
        for f, at, table_ in self.tables:
            open_ &= table_[np.searchsorted(at, x[:, f])]
        return self.values[self.FIRST[open_] + np.arange(0, 8 * self.size, 8)].sum(1)


def scorer(graph):
    """What scores the rows of features by a ranker of build.train_ranker."""
    if graph.graph.node[0].domain:
        return Trees(graph)
    session = build.session(graph.SerializeToString())
    return lambda x: session.run(["score"], {"features": x})[0]


class Taught(NamedTuple):
    columns: list
    score: object
    own: np.ndarray | None
    apart: np.ndarray | None  # those that do not read the way's own columns
    model: str
    requests: int


def without(way, columns):
    """Of a way's columns and, last, how often the customer had bought the item, those that are today's."""
    return [*range(columns - len(way.more)), columns]


def taught(way, every, lessons, auto):
    """The ranker of a way as build.py teaches it, and with auto the weights of the customer's own items."""
    columns, asked, queries = way.columns(every), [], {}
    for q in lessons:
        if len(queries) == build.MOST:
            break
        if not q.when.intersection(way.teach):
            continue
        at = way.rows(q.bits)
        x, y = q.x[at][:, columns], q.y[at]
        if auto and len(q.own_x):  # a customer whose history is older than the retention teaches the ranker alone
            asked.append((x, y, q.ids[at], None, q.wanted, q.own_x[:, [*columns, -1]], q.own_y))
        if y.any() and not y.all():
            queries[q.key] = x, y
    with ranker_of([every[c] for c in columns]):
        trees = len(queries) >= build.LEAST
        graph, stats = build.train_ranker([q for _, q in sorted(queries.items())], len(columns), trees)
        own = apart = None
        if auto:
            unseen = build.unseen_scores(asked, len(columns), trees)
            own, apart = (build.own_weights([(*q[:-2], q[-2][:, some], q[-1]) for q in asked], unseen) for some in (slice(None), without(way, len(columns))))
    return Taught(columns, scorer(graph), own, apart, stats["model"], len(queries))


class Asked:
    """The requests of a period: each one's customer, time, what is right, the history that the gateway reads, and at how many moments the customer had bought."""

    def __init__(self, c, at, rows, ix, live=False):
        T, self.basket = c.starts[at], c.basket
        end = T + SPAN
        history = together.timed([r for r in rows if r[2] < (T if c.basket else end)], ix)
        if c.basket:
            before, bought, begin, none = defaultdict(set), defaultdict(set), {}, (np.zeros(0, int), np.zeros(0, int))
            for u, i, t in c.rows:
                if t < T:
                    before[u].add(t)
                elif t < end:
                    bought[u].add(ix.get(i, 0))
                    begin.setdefault(u, t)  # the rows are in time order
            self.users = sorted(set(before) & set(bought))
            self.ts, self.wanted = [begin[u] if live else T for u in self.users], [bought[u] - {0} for u in self.users]
            self.orders = np.array([len(before[u]) for u in self.users])
            self.hists, self.times = zip(*(history(u, T)[:2] if any(t >= T - YEAR for t in before[u]) else none for u in self.users))  # nothing is bought between T and a customer's first moment
        else:
            e = new_lists.Events(c.rows, c.starts[1:])
            asked = [c.rows[q] for q in e.requests(at).tolist()]
            self.users, self.ts, self.wanted = [u for u, *_ in asked], [t for *_, t in asked], [{ix[i]} if i in ix else set() for _, i, _ in asked]
            got = [history(u, t) for u, _, t in asked]
            self.hists, self.times, self.orders = [h for h, *_ in got], [t for _, t, *_ in got], np.array([len(np.unique(e.t[e.past(q)][e.t[e.past(q)] >= t - YEAR])) for q, t in zip(e.requests(at).tolist(), self.ts)])

    def only(self, k):
        """The requests k."""
        self.users, self.ts, self.wanted, self.hists, self.times, self.orders = ([x[r] for r in k] for x in (self.users, self.ts, self.wanted, self.hists, self.times, self.orders))
        return self


class Bundle:
    """The events of a bundle and the vectors that ALS makes of them, which WORK keeps."""

    def __init__(self, name, at, seed, data, work):
        self.kept = work / "vectors" / name / f"{seed}-{at}.npz"
        self.read(case(name, data, work), at)

    def read(self, c, at):
        self.case, T = c, c.starts[at]
        self.known = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
        self.rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + SPAN]
        _, second = split.cuts([t for *_, t in self.known])
        self.train, self.labels = self.known[:second], self.known[second:]
        self.ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in self.known}), 1)}

    def of(self, rows, at):
        """The same bundle where other things are bought in its period."""
        other = object.__new__(Bundle)
        other.kept = self.kept
        other.read(self.case._replace(rows=rows), at)
        assert other.known == self.known
        return other

    def vectors(self):
        """Of the two older files, and of all three."""
        if not self.kept.exists():
            together.save(self.kept, older=build.als_vectors(self.train, self.ix, build.BASELINE_ALS), every=build.als_vectors(self.known, self.ix, build.BASELINE_ALS))
        with np.load(self.kept) as d:
            return d["older"], d["every"]

    def side(self, tables, some, live):
        """What the requests of a set of ways read of the bundle, with the events of its period or without."""
        return Side(self.vectors()[1], build.BASELINE_ALS["regularization"], fresh.State(self.rows if live else self.known, self.ix, YEAR), tables, some.reading, some.used())


def ten(scores, ids):
    top = ids[np.lexsort((ids, -scores))[: sh.K]]
    return np.pad(top, (0, sh.K - len(top)))


def rankers_for(b, some, hows, every_column):
    """The rankers of a set of ways, taught by a request at each customer's first moment in the newest file, on vectors and tables of the other two."""
    history, begin, wanted = together.timed(b.train, b.ix), {}, defaultdict(set)
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted[u].add(b.ix[i])
    begin = {u: {"moment": t, "start": b.labels[0][2]} for u, t in begin.items()}
    side = Side(b.vectors()[0], build.BASELINE_ALS["regularization"], fresh.State(b.known, b.ix, YEAR), tables_of(b.train, b.ix, hows), some.reading, some.used())
    lessons = lessons_of(side, sorted(wanted.keys() & {u for u, *_ in b.train}), history, begin, wanted, some.ways, some.auto and b.case.basket)
    return {n: taught(way, every_column, lessons, some.auto and b.case.basket) for n, way in some.ways.items() if not way.by}


def lists(a):
    """The lists of the ways of a set for a period with a seed of ALS."""
    name, at, seed, which, data, work = a
    out = work / "lists" / which / name / f"{seed}-{at}.npz"
    if out.exists():
        return
    began, build.SEED = time.time(), seed
    some, b = WAYS[which], Bundle(name, at, seed, data, work)
    c, hows = b.case, some.tables(work, name, at) if callable(some.tables) else some.tables
    every_column = names(hows, some.reading)
    rankers, tables = rankers_for(b, some, hows, every_column), tables_of(b.known, b.ix, hows)
    shown, held = {}, []
    for live in (False, True) if some.both and c.basket else (some.reading.live,):
        asked = Asked(c, at, b.rows, b.ix, live)
        got, holds_ = answered(asked, b.side(tables, some, live or not c.basket), some, every_column, rankers)
        shown |= {f"{w}{', at their moment' * (live and some.both)}": x for w, x in got.items()}
        held.append(holds_)
    right = np.stack([[sum(i in w for i in set(row)) for w, row in zip(asked.wanted, x.tolist())] for x in shown.values()], 1)
    together.save(out, ways=np.array(list(shown)), right=right.astype(np.int8), shown=np.stack(list(shown.values()), 1), users=np.array(asked.users), orders=asked.orders,
                  held=held[0], model=np.array([k.model for k in rankers.values()]), requests=np.array([k.requests for k in rankers.values()]))
    print(which, name, seed, at, f"{len(asked.users)} requests, {sum(map(bool, map(len, asked.hists)))} with a history, {[k.requests for k in rankers.values()]} teach, " + ", ".join(f"{w} {x:.4f}" for w, x in zip(shown, right.mean(0))) + f", {time.time() - began:.0f} s", flush=True)


def later(a):
    """Holds that a list for a customer asked for at their own moment reads nothing from that moment on: at one day of a shop's period every purchase from the day's start on becomes one of another item, and a thousand strangers buy one item in its first millisecond. No list asked for until that millisecond may change. The same done to the day before has to change the lists of the day."""
    name, at, seed, data, work, *after = a
    build.SEED = seed
    some, b = Set({}, {TODAY: Way()}, Reading(live=True), True), Bundle(name, at, seed, data, work)
    rankers, T, rng = rankers_for(b, some, {}, names({})), b.case.starts[at], np.random.default_rng(7)
    day = T + (after[0] if after else 10) * fresh.DAY

    def shown(lo, hi):
        """The lists with the items of the purchases in [lo, hi) drawn anew."""
        items = sorted(b.ix)
        rows = [(u, items[rng.integers(len(items))], t) if lo <= t < hi else (u, i, t) for u, i, t in b.case.rows] + [(f"stranger {k}", items[0], lo) for k in range(1000) if hi > lo]
        other = b.of(sorted(rows, key=lambda r: r[2]), at)
        asked = Asked(other.case, at, other.rows, b.ix, True)
        k = [r for r, (u, ts) in enumerate(zip(asked.users, asked.ts)) if ts <= day and not u.startswith("stranger")]
        asked = asked.only(k)
        return asked, answered(asked, other.side({}, some, True), some, names({}), rankers)[0]
    (asked, true), (same, changed), (_, before) = (shown(*span) for span in ((0, 0), (day, T + SPAN), (day - fresh.DAY, day)))
    assert asked.users == same.users and asked.ts == same.ts
    differ = np.any([(true[w] != changed[w]).any(1) for w in true], 0)
    on, control = np.array(asked.ts) == max(asked.ts), np.any([(true[w] != before[w]).any(1) for w in true], 0)
    print("later", name, at, seed, f"{len(on)} customers asked for until day {(day - T) // fresh.DAY} of the period, {on.sum()} of them at the last moment before the change: {differ.sum()} lists differ; with the day before changed {control[on].sum()} of the {on.sum()} do", flush=True)
    return len(on), int(on.sum()), int(differ.sum()), int(control[on].sum())


def answered(asked, side, some, every_column, rankers):
    """The ten items that each way shows for each request, and what holds says of its candidates."""
    auto = some.auto and asked.basket
    asks = [r for r, h in enumerate(asked.hists) if side.reads(h, asked.ts[r]).any()]
    shown = {(n, how): np.zeros((len(asked.users), sh.K), np.int32) for n, way in some.ways.items() for how in ("new", *(("auto", *([APART] * some.apart)) if auto and not way.by else ()))}
    held = np.zeros((len(asked.users), len(HELD) + len(side.tables) * len(FIRST)), np.int32)
    for r in set(range(len(asked.users))) - set(asks):  # nothing within the retention, or nothing that is read: the best sellers, as a stranger gets them
        best = {d: np.pad(np.array(side.stranger(asked.hists[r], asked.ts[r], d), int), (0, sh.K))[: sh.K] for d in {way.days for way in some.ways.values()}}
        for (n, _), x in shown.items():
            x[r] = best[some.ways[n].days]
    for r, (ids, bits, x, own, own_x) in zip(asks, side.ask([(asked.hists[r], asked.ts[r], asked.times[r]) for r in asks])):
        want = np.isin(ids, list(asked.wanted[r]))
        held[r] = holds(bits, x, want, len(asked.wanted[r] - set(own.tolist())), len(side.tables))
        own_x = np.column_stack([own_x, np.log1p(np.bincount(np.searchsorted(own, asked.hists[r])))]).astype(np.float32)
        for n, way in some.ways.items():
            at_ = way.rows(bits)
            if way.by in every_column:
                shown[n, "new"][r] = ten(x[at_, every_column.index(way.by)], ids[at_])
                continue
            k = rankers[way.by or n]
            s = k.score(x[at_][:, k.columns])
            shown[n, "new"][r] = ten(s, ids[at_])
            if auto and not way.by:
                read = own_x[:, [*k.columns, -1]]
                for how, weights, some_ in ("auto", k.own, slice(None)), *([(APART, k.apart, without(way, len(k.columns)))] * some.apart):
                    mine = build.own_scores(weights, read[:, some_]) if weights is not None else np.zeros(0)  # nobody who taught this one bought again
                    shown[n, how][r] = ten(np.append(s, mine), np.append(ids[at_], own[: len(mine)]))
    return {f"{n}, {how}": x for (n, how), x in shown.items()}, held


# Tables alone: what part of the history they pair, and how much of it a request reads


def read_ten(times):
    """Of the lines of a history, oldest first: what each counts for when a request reads the ten latest, as recserve does."""
    back = np.arange(len(times))[::-1]
    return np.where(back < build.COOC_SEEDS, 1 / np.sqrt(back + 1), 0)


def read_orders(most):
    return lambda times: np.isin(times, np.unique(times)[-most:]).astype(float)


READS = {"the ten latest lines, the latest most": read_ten, "the ten latest lines": lambda times: (np.arange(len(times))[::-1] < build.COOC_SEEDS).astype(float),
         "the latest order": read_orders(1), "the latest three orders": read_orders(3), "all": lambda times: np.ones(len(times))}
LADDER = {
    "five places": How("places"), "an order": How("order", weighed=False), "all of a customer's": How(weighed=False),
    **{f"all of a customer's, weighed, K1 {k1:g}, B {b:g}": How("customer", k1, b) for k1, b in ((0, 0), (1.2, 0), (100, 0), (1.2, .1), (1.2, .2), (1.2, .5))},
    "all of a customer's, K1 1.2, B 0.1": How("customer", 1.2, .1, False), "an order, weighed, K1 1.2, B 0.1": How("order", 1.2, .1),
}
CUTS = (None, 200, 50, 9)  # partners that an item keeps


def ladder(a):
    """What a table alone finds for the requests of a shop's period: [request, reading and cut, (right of ten, wanted items among its first 200)]; the places left empty get the best sellers of 14 days that the customer had not."""
    name, at, how, data, work = a
    out = work / "ladder" / name / f"{at}-{list(LADDER).index(how)}.npz"
    if out.exists():
        return
    began, c = time.time(), case(name, data, work)
    T = c.starts[at]
    known = [r for r in c.rows if T - ba.EXPORT <= r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    asked, history = Asked(c, at, known, ix), together.timed(known, ix)
    asks = [r for r, h in enumerate(asked.hists) if len(h)]
    state = fresh.State(known, ix, YEAR)
    sellers, whole = np.array(state.best_sellers(T, sh.W, 1000)), table(known, ix, LADDER[how])
    tables = [whole if m is None else together.cut(whole, m)[0].tocsr() for m in CUTS]
    got, wanted = np.zeros((len(asked.users), len(READS) * len(CUTS), 2), np.int16), np.zeros(len(asked.users), int)
    for a_ in range(0, len(asks), 200):
        part = asks[a_ : a_ + 200]
        both = [history(asked.users[r], T)[:2] for r in part]
        of, flat = np.repeat(np.arange(len(part)), [len(h) for h, _ in both]), np.concatenate([h for h, _ in both])
        for j, read in enumerate(READS.values()):
            seeds = sp.csr_matrix((np.concatenate([read(t) for _, t in both]), (of, flat)), shape=(len(part), len(ix) + 1))
            seeds.sum_duplicates()
            for k, t in enumerate(tables):
                scores = (seeds @ t).toarray()
                for r, (h, _), s in zip(part, both, scores):
                    s[h] = 0
                    top = first(np.where(s > 0, s, -np.inf), NAMED)
                    top = top[np.lexsort((top, -s[top]))]
                    want = asked.wanted[r] - set(h.tolist())
                    ten_ = top[: sh.K].tolist()
                    ten_ += [i for i in sellers.tolist() if i not in set(h.tolist()) and i not in ten_][: sh.K - len(ten_)] if len(ten_) < sh.K else []
                    got[r, j * len(CUTS) + k] = len(want.intersection(ten_)), len(want.intersection(top.tolist()))
                    wanted[r] = len(want)
    together.save(out, got=got, wanted=wanted, users=np.array(asked.users), orders=asked.orders)
    print("ladder", name, at, how, f"{len(asked.users)} requests, {got[:, :, 0].mean(0).round(4).tolist()}, {time.time() - began:.0f} s", flush=True)


# Of the wanted new items of a request how many each source holds, and the first of a table's list.
HELD = ("wanted", "today's candidates", "of these the 512", "vectors", "pairs", "best sellers")
FIRST = (10, 50, 100, 200)


def holds(bits, x, want, wanted, tables):
    today = np.flatnonzero(bits & (NEAR | PAIRS | SELLERS))
    out = [wanted, want[today].sum(), want[today[: build.RANKER_ROWS]].sum(), *(want[(bits & b) > 0].sum() for b in (NEAR, PAIRS, SELLERS))]
    for k in range(tables):
        named = np.flatnonzero(bits & (FIRST_TABLE << k))
        by = named[np.argsort(-x[named, len(FEATURES) + 2 * k], kind="stable")]
        out += [want[by[:m]].sum() for m in FIRST]
    return out


# Part 3: how many days of sales the best sellers are counted over


def strangers(a):
    """The customers of a period without an order before it: each asked for at their first moment, right is what they buy then, among the ten best sellers of so many days that the bundle knows, as the gateway counts them."""
    name, at, data, work = a
    out = work / "strangers" / name / f"{at}.npz"
    if out.exists():
        return
    c = case(name, data, work)
    rows = sorted(c.rows, key=lambda r: (r[2], r[0], r[1]))
    e = new_lists.Events(rows, c.starts[1:])
    lo, hi = np.searchsorted(e.t, [e.starts[at], e.starts[at] + SPAN])
    first_rows = lo + np.flatnonzero(e.before[lo:hi] == 0)
    _, asked, of = np.unique(e.u[first_rows], return_index=True, return_inverse=True)
    order = np.argsort(asked)  # by time, as best_sellers wants them
    asked, of = first_rows[asked[order]], np.argsort(order)[of]
    among = np.zeros(int(e.i.max()) + 1, bool)
    among[e.i[e.export(at)]] = True
    right = np.zeros((len(asked), len(DAYS)))
    for k, d in enumerate(DAYS):
        shown = new_lists.best_sellers(e, asked, among, d)
        np.add.at(right[:, k], of, (shown[of] == e.i[first_rows][:, None]).any(1))
    together.save(out, right=right, users=e.u[asked])
    print("strangers", name, at, f"{len(asked)} requests, {right.mean(0).round(4).tolist()}", flush=True)


# What the runs found


class Found(NamedTuple):
    """The requests of a case over its judged periods: the right items of ten by way, a mean over the seeds, and what the sources hold."""

    users: np.ndarray
    orders: np.ndarray
    right: dict
    held: np.ndarray
    model: list


def found(work, which, name, ats):
    """The lists of a set of ways for the periods ats of a case, with those of BM25 by the rule."""
    some = []
    for at in ats:
        seeds = [np.load(f) for f in sorted((work / "lists" / which / name).glob(f"*-{at}.npz"))]
        assert seeds and all((d["users"] == seeds[0]["users"]).all() for d in seeds)
        right = {w: np.mean([d["right"][:, k] for d in seeds], 0) for k, w in enumerate(seeds[0]["ways"].tolist())}
        right["BM25"], right["best sellers"] = rival(name, at, work)[1], np.load(work / "rival" / name / f"{at}-{BEST}.npy")
        assert len(right["BM25"]) == len(seeds[0]["users"])
        some.append(Found(seeds[0]["users"], seeds[0]["orders"], right, np.mean([d["held"] for d in seeds], 0), [m for d in seeds for m in d["model"].tolist()]))
    return Found(*(np.concatenate([getattr(f, k) for f in some]) for k in ("users", "orders")), {w: np.concatenate([f.right[w] for f in some]) for w in some[0].right},
                 np.concatenate([f.held for f in some]), sum((f.model for f in some), []))


def change(a, b, users):
    """b over a less 1 with its 95% interval over the customers, as a cell."""
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(*ba.change_of(a, b, users))


LOSS = {"Ta-Feng": [2], "X5-1": [2], "uci": None}  # the periods of part 1, None for every judged one
PERIOD = {1: "the 28 days before the last", 2: "the last 28 days"}
MOMENTS = {"Ta-Feng": [1, 2], "X5-1": [1, 2]}  # and of its table of the moments


def sizes(a):
    """Of the requests of a shop's periods: the lines of the history, of its latest order and of its latest three, and the orders."""
    name, ats, data, work = a
    c, out = case(name, data, work), []
    for at in ats:
        known = [r for r in c.rows if c.starts[at] - ba.EXPORT <= r[2] < c.starts[at]]
        ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in known}), 1)}
        history = together.timed(known, ix)
        for u, h in zip((asked := Asked(c, at, known, ix)).users, asked.hists):
            t = history(u, c.starts[at])[1] if len(h) else np.zeros(0, int)
            out.append((len(t), *(np.isin(t, np.unique(t)[-k:]).sum() for k in (1, 3)), len(np.unique(t))))
    return np.array(out)


def by_days(a):
    """The right items of ten best sellers new to each customer, counted over 3 days to all before a shop's period."""
    name, at, data, work = a
    c = case(name, data, work)
    T = c.starts[at]
    known = [r for r in c.rows if r[2] < T]
    asked, ix = own_lists.Asked([r for r in c.rows if r[2] < T + SPAN], T), {i: n for n, i in enumerate(sorted({i for _, i, _ in known}), 1)}
    state, ids = fresh.State(known, ix), [None, *ix]
    out = []
    for d in (*DAYS, 56, 1000):
        sellers = [ids[i] for i in state.best_sellers(T, d * fresh.DAY, 5000)]
        out.append(asked.right([list(itertools.islice((i for i in sellers if i not in asked.had[u]), sh.K)) for u in asked.users]).sum(1).mean())
    return out


def loss_of(a):
    """A case's columns of the three tables of loss."""
    work, name, ats = a
    f = found(work, "loss", name, ats)
    wanted = f.held[:, 0].sum()
    tables = [f"{h.sum() / wanted:.1%}" for h in f.held.T[1:]]
    ways = {w: (f"{x.mean():.4f}", *(change(f.right[o], x, f.users) if w != o else "" for o in (f"{TODAY}, new", "BM25"))) for w, x in f.right.items() if not w.endswith(", auto")}
    rungs = {}
    for how in LADDER:
        some = [np.load(work / "ladder" / name / f"{at}-{list(LADDER).index(how)}.npz") for at in ats]
        got, need = np.concatenate([d["got"] for d in some]), sum(d["wanted"].sum() for d in some)
        rungs[how] = [f"{right:.4f}, {held / need:.0%}" for right, held in zip(got[:, :, 0].mean(0), got[:, :, 1].sum(0))]
    return len(f.users), tables, ways, rungs


def loss(data, work, out, ex):
    cases = {n: ats or list(range(1, periods_of((n, data, work)))) for n, ats in LOSS.items()}
    got = dict(zip(cases, ex.map(loss_of, [(work, n, ats) for n, ats in cases.items()])))
    head = [f"{n}, {g[0]:,} requests" for n, g in got.items()]
    text = ["# Where BM25's right new items are lost", "",
            f"`partners.py loss` at {sh.head()}, from what its steps `rival`, `ladder` and `lists --ways loss` computed. The requests, the bundles and what is right are in the program's head. X5-1 and Ta-Feng: the last 28 days of the file, whose figures `own-lists.md` has. `uci`: its 16 periods of 28 days before the validation cut. "
            f"Right items of ten new to the customer, a mean over {len(SEEDS)} seeds of ALS. 95% intervals over {sh.RESAMPLES:,} draws of the customers. BM25 has the setting that the rule of `own_lists.py wider` takes for each period from the 28 days before.", "",
            "## What the sources hold", "", "Of the new items that the customers go on to buy, the share that each source names:", "",
            f"| | {' | '.join(head)} |", "|---|" + "---:|" * len(got)]
    for k, what in enumerate(["today's candidates", "of these the 512 that the ranker sees", "the 200 nearest vectors", "the pairs", "the best sellers", *(f"the first {m} of BM25" for m in FIRST)]):
        text.append(f"| {what} | {' | '.join(g[1][k] for g in got.values())} |")
    text += ["", "## BM25 as candidates, as a feature and as the order", "", "Each way with a ranker taught on its own candidates and columns, but where it says otherwise. The changes are over today's and over BM25.", "", f"| | {' | '.join(head)} |", "|---|" + "---|" * len(got)]
    for w in next(iter(got.values()))[2]:
        text.append(f"| {w.removesuffix(', new')} | " + " | ".join("{}, {}, {}".format(*g[2][w]).replace(", , ", ", ").removesuffix(", ") for g in got.values()) + " |")
    text += ["", "## Tables alone", "", "A table that says how often two items go together, and how much of the history a request reads. Each cell: right items of ten, with the best sellers in the places left empty, and the share of the wanted items among the table's first 200. Unweighed tables count each pair once for an order or a customer.", ""]
    for n, g in got.items():
        text += [f"### {n}", "", "| the pairs | partners | " + " | ".join(READS) + " |", "|---|---:|" + "---:|" * len(READS)]
        for how, cells in g[3].items():
            text += [f"| {how} | {most or 'all'} | " + " | ".join(cells[k :: len(CUTS)]) + " |" for k, most in enumerate(CUTS)]
        text.append("")
    lines = {n: ex.submit(sizes, (n, ats, data, work)) for n, ats in cases.items()}
    text += ["## How much a request has to read", "", "The medians over the requests of a shop, of what the gateway reads: the latest 500 lines of 365 days. recserve's pairs read the ten latest lines and its user vector the 50 latest.", "",
             f"| | {' | '.join(head)} |", "|---|" + "---:|" * len(got)]
    for k, what in enumerate(("lines of the history", "of these in the latest order", "in the latest three orders", "orders")):
        text.append(f"| {what} | " + " | ".join(f"{np.median(x.result()[:, k]):.0f}" for x in lines.values()) + " |")
    text += ["", "## The best sellers of so many days", "", "Right items of ten that the customer had not bought, counted before the period's start.", "", f"| | {' | '.join(map(str, DAYS))} | 56 | all |", "|---|" + "---:|" * (len(DAYS) + 2)]
    for (n, at), cells in zip(both := [(n, at) for n, ats in MOMENTS.items() for at in ats], ex.map(by_days, [(n, at, data, work) for n, at in both])):
        text.append(f"| {n}, {PERIOD[at]} | " + " | ".join(f"{x:.4f}" for x in cells) + " |")
    cells = defaultdict(list)
    parts = {"neither": (None, 7, 0), "older purchases count half after 120 days": (120, 7, 0), "times the root of 1 + the sales of 7 days": (None, 7, .5), "both": (120, 7, .5)}
    text += ["", "## Older purchases that count for less, and what sells now", "", "A simple way of an independent reader, who found it on the two Amazon categories of D164 after a look at one of their periods: BM25 with K1 1.2, B 0 and every neighbour, each line of the history counting half after 120 days, times the root of 1 + the sales of the last 7 days. `partners.py simple` counts each part by itself, at the period's start and at the customer's own moment, with the sales until then. The rule's setting is the one of 60 with the most right items in the 28 days before: half-lives of none, 240, 120, 60 and 30 days, sales of 7, 14 and 28 days, to the power of 0, 0.25, 0.5 and 1. Where a value at an end of its list is taken the list goes on by one step, to 15 days, 3 or 56 days or the power 2, and the setting is chosen again.", "", f"| | asked for | {' | '.join(parts)} | the rule's setting | BM25 by its rule |", "|---|---|" + "---:|" * len(parts) + "---|---:|"]
    for n, at in [(n, at) for n in (*MOMENTS, "Cell_Phones_and_Accessories", "Patio_Lawn_and_Garden") for at in MOMENTS.get(n, range(1, periods_of((n, data, work)))) if n in MOMENTS or (work / "rival" / n).exists() and (work / "simple" / n).exists()]:
        with np.load(work / "simple" / n / f"{at}.npz") as d:
            for how in (h for h in ("start", "moment") if h in d.files):
                taken, right = simple_rival(n, at, work, how)
                bm25 = moment_rival(n, at, work)[-1] if how == "moment" else rival(n, at, work)[1]
                cells[n, how].append((d[how], right, bm25, taken)) if n not in MOMENTS else text.append(f"| {n}, {PERIOD[at]} | at {'their moment' if how == 'moment' else 'the start'} | " + " | ".join(f"{d[how][:, SIMPLE.index(k)].mean():.4f}" for k in parts.values()) + f" | {right.mean():.4f}, {named_simple(taken)} | {bm25.mean():.4f} |")
    for (n, _), some in cells.items():
        right, taken, bm25 = (np.concatenate([x[k] for x in some]) for k in range(3))
        text.append(f"| {n}, {len(some)} periods | at the event | " + " | ".join(f"{right[:, SIMPLE.index(k)].mean():.4f}" for k in parts.values()) + f" | {taken.mean():.4f} | {bm25.mean():.4f} |")
    text += ["", "## The moment of the request", "", "A shop's customers are asked for at the start of 28 days, and right is what they buy in these. Those who teach the ranker are asked for at their own first moment in the newest tenth of the events, right before they buy. Here the same customers with the same right items are asked for at their own first moment in the period, and the ranker is taught at the moment, at the start of the newest tenth, or at both. For the moment BM25 has a setting chosen on requests of the same kind, is fitted anew each day, and has the best sellers of a chosen number of days in its empty places; the ranker's bundle is that of the period's start, with the events since in the gateway. Seed 1 of ALS.", "",
             "| | asked for | taught | today's | with BM25's score as a feature | today's candidates by BM25's score | BM25 |", "|---|---|---|---|---|---:|---:|"]
    for n, at in both:
        for live, which in [(live, w) for live in (False, True) for w in WAYS if w.startswith(ASKED_AT[live])]:
            path = work / "lists" / which / n / f"1-{at}.npz"
            if not live and not path.exists() and which.endswith("taught at moment"):  # the same as part 1's first table
                path = work / "lists/loss" / n / f"1-{at}.npz"
            if not path.exists():
                continue
            with np.load(path) as d:
                right = dict(zip(d["ways"].tolist(), d["right"].T.astype(float)))
                bm25 = moment_rival(n, at, work)[-1] if live else rival(n, at, work)[1]
                cells = [f"{x.mean():.4f}, {change(bm25, x, d['users'])} over BM25" for x in (right[f"{TODAY}, new"], right["BM25's score as a feature, new"])]
                text.append(f"| {n}, {PERIOD[at]} | {ASKED_AT[live].removeprefix('asked ')} | {which.split('taught ')[1]} | {' | '.join(cells)} | {right["today's candidates in the order of BM25's score, new"].mean():.4f} | {bm25.mean():.4f} |")
    text += ["", "## The strongest simple lists at the customer's own moment", "", "The best sellers of so many days until that moment, of all items sold until then. The rule takes the length with the most right items in the 28 days before, asked for in the same way, and so for the simple way above. recserve is a mean over the seeds of ALS that are named. `partners.py later` holds that no list reads a purchase of its own moment or after it.", "",
             f"| | {' | '.join(f'{d} days' for d in SPANS)} | recserve, seeds | over the best sellers by the rule | over the simple way by the rule | over BM25 of the day |", "|---|" + "---:|" * len(SPANS) + "---|---|---|---|"]
    for n, at in both:
        files = sorted((work / "lists" / f"{ASKED_AT[True]}, taught at moment" / n).glob(f"*-{at}.npz"))
        with np.load(work / "sellers" / n / f"{at}.npz") as d:
            by_length, users = d["right"], d["users"]
        ours = np.mean([(x := np.load(f))["right"][:, x["ways"].tolist().index(f"{TODAY}, new")] for f in files], 0)
        assert (users == np.load(files[0])["users"]).all()
        length, sellers = sellers_rival(n, at, work)
        setting, right = simple_rival(n, at, work, "moment")
        bm25 = moment_rival(n, at, work)
        text.append(f"| {n}, {PERIOD[at]} | {' | '.join(f'{x:.4f}' for x in by_length.mean(0))} | {ours.mean():.4f}, {len(files)} | {length} days: {change(sellers, ours, users)} | {named_simple(setting)}, {right.mean():.4f}: {change(right, ours, users)} | {own_lists.named(SETTINGS[bm25[0]])}, {bm25[2]:.0%} of the places filled, {bm25[3].mean():.4f}: {change(bm25[3], ours, users)} |")
    sh.write(out, text)


# Part 2: the rule of D252, and part 3's

JUDGED = {"X5, the last 28 days": [(n, 2) for n in X5], "X5, the 28 before": [(n, 1) for n in X5], "Ta-Feng, the last 28 days": [("Ta-Feng", 2)], "Ta-Feng, the 28 before": [("Ta-Feng", 1)],
          **{n: [(n, None)] for n in (*ba.SHOPS, *AMAZON)}}  # the sets that a way may not lose at, None for every judged period
MEAN = {"X5": ("X5, the last 28 days", "X5, the 28 before"), "Ta-Feng": ("Ta-Feng, the last 28 days", "Ta-Feng, the 28 before"), **{n: (n,) for n in (*ba.SHOPS, *AMAZON)}}  # those that the mean gain gives one weight each
CODE = ("today's pairs of every line", "taught at two moments", "a column from 50 partners", "a column from 50 partners, older lines counting for less", "a column from 200 partners",
        "a column from 50 partners, taught at two moments", "that and yesterday's sales", "the simple way as a column and as candidates", "50 partners in place of today's pairs")  # the least first
ASKS = {"new": "without `own`", "auto": '`own` "auto"', "new, at their moment": "without `own`, at their moment", "auto, at their moment": '`own` "auto", at their moment'}
APARTS = {APART: '`own` "auto"', f"{APART}, at their moment": '`own` "auto", at their moment'}
RIVALS = ("BM25", "the simple way", "the best sellers")
POOLED = "a shop's periods together"
ALIKE, NOTHING = .003, -.005  # gains within so much are alike, and a loss for certain that is smaller puts no way out


def seeds_of(name, at):
    """The seeds of ALS of a period: three at the smaller shops, one at X5, whose five parts and two periods take them in turn, and at Amazon, whose bundles do."""
    if name in X5:
        return (SEEDS[(X5.index(name) + 5 * at) % 3],)
    return SEEDS if name in SHOPS else (SEEDS[(at - 1) % 3],)


def judged_of(name, periods):
    """The periods of a case that the ways are judged in: every one but the first, which only chooses for the rivals, and of the two largest categories every other one, for the time."""
    return range(1, periods, 2 if name in rankers.CATEGORIES else 1)


def period(a):
    """What the sets of ways some found for a period of a case: the customers, their orders, and {(way, asked how): right items}, a mean over the seeds; those of RIVALS too."""
    work, name, at, some = a
    right, users = {}, None
    for which in some:
        ds = [np.load(work / "lists" / which / name / f"{seed}-{at}.npz") for seed in seeds_of(name, at)]
        users, orders = ds[0]["users"], ds[0]["orders"]
        assert all((d["users"] == users).all() for d in ds)
        for k, way in enumerate(ds[0]["ways"].tolist()):
            n, how = next((way.removesuffix(f", {h}"), h) for h in sorted((*ASKS, *APARTS), key=len, reverse=True) if way.endswith(f", {h}"))
            got = np.mean([d["right"][:, k] for d in ds], 0)
            assert (right.setdefault((n, how), got) == got).all()  # what two sets have in common is today's recserve
    beside = {"new": (rival(name, at, work)[1], simple_rival(name, at, work)[1], np.load(work / "rival" / name / f"{at}-{BEST}.npy"))}
    if name in SHOPS:
        beside["new, at their moment"] = moment_rival(name, at, work)[-1], simple_rival(name, at, work, "moment")[1], sellers_rival(name, at, work)[1]
    right.update({(n, how): x for how, some in beside.items() for n, x in zip(RIVALS, some)})
    assert all(len(x) == len(users) for x in right.values())
    return np.array([f"{name} {u}" for u in users.tolist()]), orders, right


def gathered(work, some, periods, ex, read=period):
    """{set: read's three over all of its periods}."""
    jobs = [(which, (work, n, at, some)) for which, cases in JUDGED.items() for n, ats in cases for at in ([ats] if ats else judged_of(n, periods[n]))]
    done, out = list(ex.map(read, [j for _, j in jobs])), {}
    for which in JUDGED:
        parts = [d for (w, _), d in zip(jobs, done) if w == which]
        out[which] = np.concatenate([d[0] for d in parts]), np.concatenate([d[1] for d in parts]), {k: np.concatenate([d[2][k] for d in parts]) for k in parts[0][2]}
    return out


def pooled(found, sets):
    parts = [found[w] for w in sets]
    return np.concatenate([d[0] for d in parts]), np.concatenate([d[1] for d in parts]), {k: np.concatenate([d[2][k] for d in parts]) for k in parts[0][2]}


def spans(a):
    """The changes of some columns over others, each pair by its places in columns, with their 95% intervals over the customers."""
    users, columns, pairs = a
    drawn, mean = sh.resampled(columns, users), [x.mean() for x in columns]
    return [(mean[k] / mean[j] - 1, *np.percentile(drawn[:, k] / drawn[:, j] - 1, [2.5, 97.5])) if mean[j] else (0., 0., 0.) for j, k in pairs]


def verdict(gains, ends):
    """The rule of D252. gains: {way: the gain at each of MEAN}; ends: {way: {(set, how): the change and the upper end of its interval}}. Returns which ways are out and where, and the one taken, None if none is above 0."""
    out = {w: [k for k, (change_, high) in some.items() if high < 0 and change_ <= NOTHING] for w, some in ends.items()}
    left = {w: float(np.mean(list(gains[w].values()))) for w in CODE if not out[w]}
    left = {w: g for w, g in left.items() if g > 0}
    return out, next((w for w in CODE if w in left and left[w] >= max(left.values()) - ALIKE), None)


BEYOND = {"10 partners": "5 partners", "10 partners, K1 0 and B 0": "5 partners, K1 0 and B 0"}


def narrower_of(gains, ends):
    """The rule of D256, with gains and ends as verdict has them. Returns which are out and where, the one taken, and the ways that the rule read: those of 5 partners alone after one of 10."""
    out = {w: [k for k, (change_, high) in some.items() if high < 0 and change_ <= NOTHING] for w, some in ends.items()}
    gain = {w: float(np.mean(list(g.values()))) for w, g in gains.items()}

    def pick(some):
        left = [TAKEN, *(w for w in some if not out[w])]
        best = max(left, key=gain.get)
        if gain[best] > gain[TAKEN] + ALIKE:
            return best
        return min((w for w in left if gain[w] >= gain[best] - ALIKE), key=lambda w: (NARROW[w][0] if w in NARROW else WHOLE.most, -gain[w]))
    read = [w for w in NARROW if w not in BEYOND.values()]
    taken = pick(read)
    if taken in BEYOND:
        read.append(BEYOND[taken])
        taken = pick(read)
    return out, taken, read


def said(change_):
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(*change_)


def no_order(a):
    """What period gives, for the customers without an order before a period and the best sellers of each of DAYS."""
    work, name, at, _ = a
    with np.load(work / "strangers" / name / f"{at}.npz") as d:
        return np.array([f"{name} {u}" for u in d["users"].tolist()]), np.zeros(len(d["users"])), {(f"{days} days", "new"): x for days, x in zip(DAYS, d["right"].T)}


def over(found, base, some, ex):
    """{set: the changes of some over base, both keys of what was found, as spans gives them}."""
    return dict(zip(found, ex.map(spans, [(users, [right[k] for k in (base, *some)], [(0, j) for j in range(1, len(some) + 1)]) for users, _, right in found.values()])))


def gains_of(found, base, some):
    """{key of some: {set of MEAN: its right items over base's, less 1}}."""
    sums = {n: {k: sum(found[w][2][k].sum() for w in sets) for k in (base, *some)} for n, sets in MEAN.items()}
    return {k: {n: x[k] / x[base] - 1 for n, x in sums.items()} for k in some}


def table_of(found, base, some, changes, how):
    """Rows of a table: a set, its requests, base's right items and the changes of some."""
    head = [f"| | requests | {how} | {' | '.join(some)} |", "|---|---:|---:|" + "---|" * len(some)]
    return head + [f"| {n} | {len(found[n][0]):,} | {found[n][2][base].mean():.4f} | " + " | ".join(map(said, x)) + " |" for n, x in changes.items()]


def table_of_gains(gains):
    return [f"| | {' | '.join(MEAN)} | mean |", "|---|" + "---:|" * (len(MEAN) + 1), *(f"| {w} | " + " | ".join(f"{x:+.1%}" for x in (*g.values(), np.mean(list(g.values())))) + " |" for w, g in gains.items())]


def asked_in(found, how):
    """The sets whose customers are asked for so."""
    return {n: x for n, x in found.items() if (TODAY, how) in x[2]}


def judged(found, some, ex):
    """What D252 judges some ways by, over today's: {way: its gain at each of MEAN}, {way: {(set, how): the change and the upper end of its interval}}, and the changes for {how: sets} with, at the customer's moment, a shop's periods together under the key POOLED."""
    ends, changes = {w: {} for w in some}, {}
    for how in ASKS:
        sets = asked_in(found, how)
        changes[how] = sets, over(sets, (TODAY, how), [(w, how) for w in some], ex)
        judge = changes[how][1]
        if how == "new, at their moment":  # a shop's periods together
            shops = {n: pooled(found, w) for n, w in MEAN.items() if n in ("X5", *SHOPS)}
            changes[POOLED] = shops, (judge := over(shops, (TODAY, how), [(w, how) for w in some], ex))
        if how != "auto, at their moment":
            for n, x in judge.items():
                for w, (change_, _, high) in zip(some, x):
                    ends[w][n, how] = change_, high
    return {w: g for (w, _), g in gains_of(found, (TODAY, "new"), [(w, "new") for w in some]).items()}, ends, changes


def verdict_table(some, gains, ends, lost, words):
    """The rows of what a rule says: words are what it calls each way."""
    small = {w: [k for k, (change_, high) in ends[w].items() if high < 0 and change_ > NOTHING] for w in some}

    def places(w, keys):
        return "; ".join(f"{n}, {ASKS[how]}: {ends[w][n, how][0]:+.1%}" for n, how in keys) or "none"
    return ["| way | mean gain | a loss for certain at | one of less than 0.5% at | |", "|---|---:|---|---|---|",
            *(f"| {w} | {np.mean(list(gains[w].values())):+.1%} | {places(w, lost[w])} | {places(w, small[w])} | {words[w]} |" for w in some),
            "", "The gain without `own` at each set, of which the mean is taken:", "", *table_of_gains({w: gains[w] for w in some})]


def over_today(some, all_, changes):
    """The tables of some of the ways that judged was given as all_, over today's."""
    text = []
    for how in ASKS:
        for key in (how, *([POOLED] if how == "new, at their moment" else [])):
            sets, got = changes[key]
            text += ["", *([f"## Over today's, {ASKS[how]}"] if key == how else ["A shop's periods together, as the rule reads them:"]), "",
                     *table_of(sets, (TODAY, how), some, {n: [x[all_.index(w)] for w in some] for n, x in got.items()}, "today's")]
    return text


def beside_rivals(found, some, named, ex):
    """The ways beside the rivals: each over BM25, and today's and those named over each rival, by the customer's orders."""
    shown, hows = (TODAY, *named), ("new", "new, at their moment")
    lines = ["", "## Beside BM25, the simple way and the best sellers", "",
             "BM25 has the setting that the rule takes for each period from the 28 days before, and so has the simple way of an independent reader: older lines of the history that count for less, and sales of the last days. For customers asked for at their own moment BM25 is fitted anew each day and has a setting chosen on requests of the same kind, the simple way's pairs are counted anew each day, and the best sellers, also those in BM25's empty places, are of 1, 2, 3, 7, 14 or 28 days until the moment, whichever found the most in the 28 days before."]
    for how in hows:
        sets = asked_in(found, how)
        lines += ["", f"### Every way over BM25, {ASKS[how]}", "", *table_of(sets, ("BM25", how), (TODAY, *some), over(sets, ("BM25", how), [(w, how) for w in (TODAY, *some)], ex), "BM25")]
    jobs, parts = [(how, n, g) for how in hows for n in asked_in(found, how) for g in rankers.GROUPS], []
    for how, n, g in jobs:
        users, orders, right = found[n]
        k = (orders >= rankers.GROUPS[g][0]) & (orders <= rankers.GROUPS[g][1])
        parts.append((users[k], [right[w, how][k] for w in (*RIVALS, *shown)], [(j, len(RIVALS) + i) for i in range(len(shown)) for j in range(len(RIVALS))]))
    lines += ["", "### By the customer's orders", "", f"| | asked | customers with | requests | {' | '.join((*RIVALS, *shown))} | " + " | ".join(f"{n} over {r}" for n in shown for r in RIVALS) + " |", "|---|---|---|---:|" + "---:|" * (len(RIVALS) + len(shown)) + "---|" * len(RIVALS) * len(shown)]
    behind = {w: {r: [] for r in RIVALS} for w in shown}
    for (how, n, g), (users, columns, _), got in zip(jobs, parts, ex.map(spans, parts)):
        lines.append(f"| {n} | {ASKS[how]} | {g} | {len(users):,} | " + " | ".join(f"{x.mean():.4f}" for x in columns) + " | " + " | ".join(map(said, got)) + " |")
        if g == "all":
            for (w, r), x in zip(((w, r) for w in shown for r in RIVALS), got):
                if x[2] < 0:
                    behind[w][r].append(f"{n}, {ASKS[how]}: {said(x)}")
    return lines, ["", "## Where it stays behind for certain", "", "All customers of a set together:", "", f"| over | {' | '.join(shown)} |", "|---|" + "---|" * len(shown), *(f"| {r} | " + " | ".join("; ".join(behind[w][r]) or "nowhere" for w in shown) + " |" for r in RIVALS)]


def ways(data, work, out, ex, commit):
    periods = dict(zip(SETS, ex.map(periods_of, [(n, data, work) for n in SETS])))
    found = gathered(work, ("ways",), periods, ex)
    gains, ends, changes = judged(found, CODE, ex)
    lost, taken = verdict(gains, ends)
    sh.write(out, ["# Ways to find what BM25 between items finds", "", f"`partners.py ways` at {commit}, by the rule of D252, which was pushed before any of these ways was counted by it. Right items of ten, a request. All of these orders were read before, and most of them chose what stands today, so every figure flatters. 95% intervals over {sh.RESAMPLES:,} draws of the customers; they leave out the luck of a ranker's draw.", "",
                   "## What the rule says", "", *verdict_table(CODE, gains, ends, lost, {w: "taken" if w == taken else "out" if lost[w] else "" for w in CODE}), *over_today(CODE, CODE, changes), *beside_rivals(found, CODE, (taken,) if taken else (), ex)[0]])


def asked_why(work, name="X5-1", at=2):
    """What D256 starts from: a column from BM25's own table, which D251 tried, beside those of D252, with one seed and on the same requests."""
    right, seed = {}, seeds_of(name, at)[0]
    for which in ("loss", "ways"):
        with np.load(work / "lists" / which / name / f"{seed}-{at}.npz") as d:
            got = {w.removesuffix(", new"): d["right"][:, k] for k, w in enumerate(d["ways"].tolist()) if w.endswith(", new")}
            assert (right.setdefault(TODAY, got[TODAY]) == got[TODAY]).all()
            right.update(got)
            users = d["users"]
    cells = {f"BM25's own table, {own_lists.named(SETTINGS[rival(name, at, work)[0]])}": "BM25's score as a feature", **{f"{n} partners, K1 1.2 and B 0.1": f"a column from {n} partners" for n in (50, 200)}}
    return ["", "## Where the question comes from", "", f"{name}, {PERIOD[at]}, {len(users):,} requests without `own`, today's {right[TODAY].mean():.4f}. BM25's K counts the item itself.", "", "| a column from | over today's |", "|---|---|", *(f"| {n} | {change(right[TODAY], right[w], users)} |" for n, w in cells.items())]


def weighed_apart(found, some, ex):
    """Ways with weights of the customer's own items that do not read the way's column, over today's, beside the way as it was judged; and where they lose 0.5% or more for certain, at the start."""
    lines, lost = ["", "## The weights of the customer's own items do not read the column", "", "The ranker of new items reads it as before. This was added to D256 before the pass, and no choice reads it."], {w: [] for w in some}
    for how, apart in zip(("auto", "auto, at their moment"), APARTS):
        sets = asked_in(found, how)
        changes = over(sets, (TODAY, how), [(w, h) for w in some for h in (how, apart)], ex)
        lines += ["", f"### Over today's, {ASKS[how]}", "", f"| | requests | today's | {' | '.join(f'{w}: {x}' for w in some for x in ('they read it', 'they do not'))} |", "|---|---:|---:|" + "---|---|" * len(some),
                  *(f"| {n} | {len(sets[n][0]):,} | {sets[n][2][TODAY, how].mean():.4f} | {' | '.join(map(said, x))} |" for n, x in changes.items())]
        if how == "auto":
            for n, x in changes.items():
                for w, got in zip(some, x[1::2]):
                    if got[2] < 0 and got[0] <= NOTHING:
                        lost[w].append(f"{n}: {said(got)}")
    return [*lines, *(x for w in some for x in ("", f"{w}, at the start, 0.5% or more for certain below today's: {'; '.join(lost[w]) or 'nowhere'}."))]


def stepped(found, ten, five, ex):
    """The table of 5 partners over the one of 10 from which the rule took the step beyond."""
    got = {how: over(sets := asked_in(found, how), (ten, how), [(five, how)], ex) for how in ASKS}
    return ["", "## The step from 10 partners to 5", "", f"{five}, over {ten}, on the same requests. The rule took the step by the mean gain. This section, and what the other sections say of {ten} beside BM25, the simple way, the best sellers and with the other weights, was added after the tables of this page had been read. No choice reads it.", "",
            f"| | {' | '.join(ASKS.values())} |", "|---|" + "---|" * len(ASKS), *(f"| {n} | " + " | ".join(said(got[how][n][0]) if n in got[how] else "" for how in ASKS) + " |" for n in got["new"])]


def narrower(data, work, out, ex, commit):
    periods = dict(zip(SETS, ex.map(periods_of, [(n, data, work) for n in SETS])))
    found, some = gathered(work, ("ways", "narrow"), periods, ex), (TAKEN, *NARROW)
    gains, ends, changes = judged(found, some, ex)
    lost, taken, read = narrower_of(gains, ends)
    read = (TAKEN, *read)
    ten = [w for w, five in BEYOND.items() if five == taken]  # what the step beyond passed over
    lines, behind = beside_rivals(found, read, (taken, *ten), ex)
    sh.write(out, ["# A narrower table of partners", "", f"`partners.py narrower` at {commit}, by the rule of D256, which was pushed before any of these tables was counted by it, and after the table of D252's ways had been read, so that these figures flatter more than those. Each is a column like the one that D252 took, with fewer partners for an item. Right items of ten, a request. 95% intervals over {sh.RESAMPLES:,} draws of the customers; they leave out the luck of a ranker's draw.", "",
                   "## What the rule says", "", *verdict_table(read, gains, ends, lost, {w: "taken" if w == taken else "out" if lost[w] else "" for w in read}), *(x for w in ten for x in stepped(found, w, taken, ex)), *asked_why(work), *behind, *weighed_apart(found, (taken, *ten), ex), *over_today(read, some, changes), *lines])


def length_of(changes, gains):
    """D252's rule for the days of the best sellers: the length that finds more than 14 days at most sets and fewer for certain at none, of several the one with the highest mean gain, None without one. changes: {days: [spans' change at each set]}, gains as gains_of gives them."""
    fit = [d for d, some in changes.items() if sum(x > 0 for x, *_ in some) > len(some) / 2 and not any(high < 0 for *_, high in some)]
    return max(fit, key=lambda d: np.mean(list(gains[d].values())), default=None)


def lengths(data, work, out, ex, commit):
    periods = dict(zip(SETS, ex.map(periods_of, [(n, data, work) for n in SETS])))
    others = [f"{d} days" for d in LENGTHS]
    lines = ["# The best sellers of how many days", "", f"`partners.py lengths` at {commit}, by the rule of D252. A length is proposed if it finds more than 14 days at most of the 13 sets and fewer for certain at none; of several the one with the highest mean gain. All of these orders were read before. 95% intervals over {sh.RESAMPLES:,} draws of the customers."]
    for head, how, found, base in (
            ("Customers without an order", "new", gathered(work, None, periods, ex, no_order), "14 days"),
            ("In the ranker, for customers with an order, at the start", "new", both := gathered(work, ("ways",), periods, ex), TODAY),
            ("In the ranker, for customers with an order, at their own moment", "new, at their moment", {n: x for n, x in both.items() if (TODAY, "new, at their moment") in x[2]}, TODAY)):
        keys = [(d, how) for d in others]
        changes = over(found, (base, how), keys, ex)
        lines += ["", f"## {head}", "", {"14 days": "Each asked for at their first moment, right is what they buy then, among the ten best sellers of so many days that the bundle knows.",
                                         TODAY: "The best sellers of so many days stand in place of those of 14 as candidates, in `popular_score` and in `window_count`, with a ranker taught anew."}[base], ""]
        if len(found) == len(JUDGED):
            gains = {d: g for (d, _), g in gains_of(found, (base, how), keys).items()}
            pick = length_of({d: [x[k] for x in changes.values()] for k, d in enumerate(others)}, gains)
            lines += [f"The rule proposes {'none' if pick is None else pick.replace('1 days', '1 day')}.", "", *table_of_gains(gains), ""]
        lines += table_of(found, (base, how), others, changes, "14 days")
    sh.write(out, [x.replace("| 1 days", "| 1 day") for x in lines])


MADE_UP = [*build_time.SHOPS, (5_000_000, 200_000, 1_000_000, 5)]  # rows, customers, items, lines of an order
WIDTHS = 50, 20, 10, 5  # the partners of an item in a table that a bundle would hold


def held_by(rows, how):
    """The seconds that a build takes longer for a table, which it counts twice, on the older nine tenths of the rows to teach the ranker and on all of them to serve; the items; the partners that their rows hold; and the megabytes of the pairs before the cut."""
    took = 0
    for some in (sorted(rows, key=lambda r: r[2])[: len(rows) * 9 // 10], rows):
        ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in some}), 1)}
        began = time.perf_counter()
        whole = table(some, ix, how._replace(most=None, half=None, sold=False))
        cut = most_of(whole, how.most)
        took += time.perf_counter() - began
    return took, len(ix), cut.nnz, (whole.data.nbytes + whole.indices.nbytes) / 1e6


def cost(data, work, out):
    """What a table of partners costs a build and a bundle, alone on the machine."""
    cpu = next(line.split(":")[1].strip() for line in open("/proc/cpuinfo") if line.startswith("model name"))
    tables = [WHOLE._replace(most=n) for n in WIDTHS]
    lines = ["# What a table of partners costs", "", f"`partners.py cost` at {sh.head()}, {os.cpu_count()} vCPUs of {cpu}, one at a time. A build counts the table twice, on the older nine tenths of the rows to teach the ranker and on all to serve; both are in the seconds. The table holds a number of partners for each item, 0 in the places left empty, an int32 and a float32 each, as `cooc_ids.npy` would with int32. "
             "Made-up shops are those of `build_time.py`, whose build is README.md's.", "", "| shop | rows | items | a build today | " + " | ".join(f"{h.most} partners: longer by | bytes added | places filled | pairs before the cut" for h in tables) + " |", "|---|---:|---:|---:|" + "---:|" * 4 * len(tables)]
    for shop in ("X5-1", "Ta-Feng", *MADE_UP):
        if made := not isinstance(shop, str):
            rows = [(f"c{c}", f"i{i:07d}", t) for c, i, t in build_time.orders(*shop)]
        else:
            c = case(shop, data, work)
            rows = [r for r in c.rows if c.starts[-1] - ba.EXPORT <= r[2] < c.starts[-1]]
        got, today = [held_by(rows, how) for how in tables], ""
        if made and shop in build_time.SHOPS:
            with tempfile.TemporaryDirectory(dir=work) as at:
                with open(f"{at}/orders.csv", "w") as f:
                    f.write("customer_id,item_id,timestamp\n")
                    f.writelines(f"{u},{i},{t}\n" for u, i, t in rows)
                with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
                    split.main([f"{at}/orders.csv", f"{at}/split", "--category", "Shop"])
                done = subprocess.run([sys.executable, "-c", build_time.TIMED, str(HERE / "build.py"), f"{at}/split", f"{at}/bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", "14", "--recency", "--retention", "365"], capture_output=True, text=True, check=True)
                today = f"{float(done.stderr.splitlines()[-1].split()[0]):.0f} s"
        items = got[0][1]
        lines.append(f"| {'made up' if made else shop} | {len(rows):,} | {items:,} | {today} | " + " | ".join(f"{took:.1f} s | {(items + 1) * how.most * 8 / 1e6:.1f} MB | {held / items / how.most:.0%} | {pairs:.0f} MB" for how, (took, _, held, pairs) in zip(tables, got)) + " |")
        print(lines[-1], flush=True)
    lines += ["", "| items | " + " | ".join(f"{n} partners" for n in WIDTHS) + " | today's `cooc_ids.npy` and `cooc_counts.npy` |", "|---:|" + "---:|" * len(WIDTHS) + "---:|"]
    lines += [f"| {n:,} | " + " | ".join(f"{(n + 1) * most * 8 / 1e6:,.0f} MB" for most in WIDTHS) + f" | {(n + 1) * build.COOC_TOP * 12 / 1e6:,.0f} MB |" for n in (25_000, 1_000_000)]
    sh.write(out, lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Where new items are lost beside BM25 between items, and ways to find them.")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("lines", "rival", "moment", "ladder", "simple", "sellers", "later", "strangers", "lists"):
        s = sub.add_parser(step)
        s.add_argument("data", type=pathlib.Path)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        s.add_argument("--case", nargs="+", choices=SETS, default=list(SETS), metavar="NAME")
        if step != "lines":
            s.add_argument("--at", nargs="+", type=int)
        if step == "lists":
            s.add_argument("--ways", choices=WAYS, required=True, metavar="SET")
            s.add_argument("--seed", nargs="+", type=int, help="of ALS; those of seeds_of by default")
    for step in ("loss", "ways", "narrower", "lengths", "cost"):
        s = sub.add_parser(step)
        s.add_argument("data", type=pathlib.Path)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step in ("ways", "narrower", "lengths"):
            s.add_argument("--registered", required=True, metavar="COMMIT")
    a = p.parse_args()
    a.data, a.work = a.data.resolve(), a.work.resolve()
    if a.step == "cost":
        cost(a.data, a.work, a.out)
        sys.exit()
    with ProcessPoolExecutor(a.jobs) as ex:
        if a.step == "loss":
            loss(a.data, a.work, a.out, ex)
            sys.exit()
        if a.step in ("ways", "narrower", "lengths"):
            {"ways": ways, "narrower": narrower, "lengths": lengths}[a.step](a.data, a.work, a.out, ex, again.registered(a.registered))
            sys.exit()
        if a.step == "lines":
            list(ex.map(lines_of, [(n, a.data, a.work) for n in a.case if n in SHOPS]))
            sys.exit()
        periods = dict(zip(a.case, ex.map(periods_of, [(n, a.data, a.work) for n in a.case])))
        if a.step == "ladder":
            list(ex.map(ladder, [(n, at, how, a.data, a.work) for n in a.case for at in a.at or [periods[n] - 1] for how in LADDER]))
        elif a.step == "moment":
            list(ex.map(refitted, [(n, at, a.data, a.work) for n in a.case if n in SHOPS for at in a.at or range(1, periods[n])]))
        elif a.step in ("simple", "sellers"):
            list(ex.map({"simple": simple, "sellers": sellers_at}[a.step], [(n, at, a.data, a.work) for n in a.case for at in a.at or range(periods[n]) if a.step == "simple" or n in SHOPS]))
        elif a.step == "later":
            list(ex.map(later, [(n, at, 1, a.data, a.work, day) for n in a.case if n in SHOPS for at in a.at or range(1, periods[n]) for day in (3, 10, 20)]))
        elif a.step == "strangers":
            list(ex.map(strangers, [(n, at, a.data, a.work) for n in a.case for at in a.at or judged_of(n, periods[n])]))
        elif a.step == "rival":
            # Every setting on the periods that choose, then the one taken on each that is judged.
            list(ex.map(tried, [(n, at, list(settings_of(n))[j::4], a.data, a.work) for n in a.case for at in a.at or range(periods[n] - 1) for j in range(4)]))
            if not a.at:
                list(ex.map(tried, [(n, at, [rival(n, at, a.work)[0], BEST], a.data, a.work) for n in a.case for at in range(1, periods[n])]))
        else:
            list(ex.map(lists, [(n, at, seed, a.ways, a.data, a.work) for k in range(len(SEEDS)) for n in a.case for at in a.at or judged_of(n, periods[n]) for seed in (a.seed or seeds_of(n, at))[k : k + 1]]))
