"""recserve beside the open methods for shops whose customers buy again: TIFU-KNN
(Hu et al., SIGIR 2020) and UP-CF (Faggioli et al., UMAP 2020), both written
from the papers (docs/DECISIONS.md, D380 ff.).

usage: baskets.py published DIR OUT
       baskets.py lines DATA WORK
       baskets.py full WORK [--jobs N]
       baskets.py small WORK MARKET [--jobs N]
       baskets.py table WORK OUT --registered COMMIT
       baskets.py ways WORK MARKET [--jobs N]
       baskets.py ways-table WORK OUT
       baskets.py shelf WORK MARKET [--jobs N]
       baskets.py shelf-table WORK OUT --registered COMMIT

published counts both on the authors' own split of Ta-Feng, in DIR, the
directory data of their repository, beside the figures that they printed.

The others are D382's. lines downloads the orders of the large shops into DATA
and keeps them in WORK. full asks 0.7.0, the rivals and the simple lists for the
customers of the large shops, and small for those of small shops, cut from them
and, in MARKET, by small_lists.py cut. table applies the rule. It runs only if
COMMIT is on origin and holds this program as it stands here. ways asks at the
same shops, 28 days earlier, what recserve finds with the neighbours of the
better rival in its ranker, its candidates and its weights, and ways-table
applies the rule to that. shelf and shelf-table are D383's: the five own items
that come first, by other orders than the times bought. The same command goes on
after a stop. No row of DATA, WORK or MARKET enters the repository, and OUT must
not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import functools
import itertools
import json
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_auto as oa
import own_lists as ol
import partners as p
import shops
import short_histories as sh
import small_column as sc
import small_lists as sl
import small_shops as ss
import together

import numpy as np
import scipy.sparse as sp

AT_ONCE = 500  # customers that are scored at a time, for the memory


class Orders:
    """The orders of customers, each a set of items: of every line its customer, the place of its order among the customer's, the oldest at 0, and its item; and of every customer the orders."""

    def __init__(self, of, place, item, customers, items):
        self.of, self.place, self.item = np.unique(np.stack([of, place, item]), axis=1)
        self.shape = customers, items
        self.n = np.zeros(customers, int)
        np.maximum.at(self.n, self.of, self.place + 1)

    def matrix(self, values):
        """Customers and items, with the sum of the lines' values."""
        return sp.csr_matrix((values, (self.of, self.item)), shape=self.shape)


class Tifu(NamedTuple):
    """TIFU-KNN's settings, the first five by the names of the paper's Table 3."""

    k: int  # neighbours
    alpha: float  # of the customer's own vector; the rest is the neighbours'
    m: int  # groups that a customer's orders are parted into
    within: float  # r_b, what an order is worth beside the one after it
    between: float  # r_g, and a group beside the one after it
    worded: bool = False  # whether an order counts by its place in its group, as the paper words it, or among all of the customer's, as the authors' program counts


class Upcf(NamedTuple):
    """UP-CF's."""

    r: int  # the latest orders of a customer that count, 0 for all
    q: float  # how much more the customers count who are more alike
    alpha: float  # how much the asked customer's number of items takes from the likeness, against the other's


def vectors(o, m, within, between, worded):
    """TIFU-KNN's vectors of the customers: the mean of the means of their groups of orders, the groups that hold an order more last. As the authors' program makes them an order counts within to the power of all orders after it, and a group between to the power of the groups after it, of m even where a customer has fewer orders; as the paper words it, to the power of the orders after it in its group and of the groups that there are."""
    n = o.n[o.of]
    base, more = n // m, n % m
    first_ = (m - more) * base
    late = o.place >= first_
    group = np.where(n < m, o.place, np.where(late, m - more + (o.place - first_) // (base + 1), o.place // np.maximum(base, 1)))
    size, groups = np.where(n < m, 1, base + late), np.minimum(n, m)
    end = np.where(n < m, o.place, np.where(late, n - 1 - (m - 1 - group) * (base + 1), (group + 1) * base - 1))  # the last order of the group
    after, behind = (end - o.place, groups - 1 - group) if worded else (n - 1 - o.place, m - 1 - group)
    return o.matrix(float(within) ** after * float(between) ** behind / size / groups)


def popularity(o, r):
    """UWPop@r: of the latest r orders of each customer the share that holds an item."""
    n = o.n[o.of]
    r = r or int(o.n.max())
    return o.matrix(np.where(o.place >= n - r, 1 / np.minimum(n, r), 0.))


def nearest(apart, k):
    """The places of the k least values of each row, the least first, of equals the first."""
    some = np.sort(np.argpartition(apart, k - 1, 1)[:, :k], 1) if k < apart.shape[1] else np.tile(np.arange(k), (len(apart), 1))
    return np.take_along_axis(some, np.argsort(np.take_along_axis(apart, some, 1), 1, kind="stable"), 1)


def by_tifu(o, asked, settings, among):
    """For some of the customers asked at a time and each of the settings: which these are, the setting, and the score of every item for them. The neighbours are of the customers among, and nobody is their own."""
    for kind in dict.fromkeys(s[2:] for s in settings):
        v = vectors(o, *kind)
        near, some = v[among], [s for s in settings if s[2:] == kind]
        length, most = np.asarray(near.multiply(near).sum(1)).ravel(), max(s.k for s in some)
        for a in range(0, len(asked), AT_ONCE):
            who = asked[a : a + AT_ONCE]
            own = v[who].toarray()
            apart = length - 2 * (near @ own.T).T  # and the customer's own square, the same for all of a row
            apart[np.equal.outer(who, among)] = np.inf
            rows = nearest(apart, min(most, len(among) - np.isin(who, among).any()))
            for k in sorted({s.k for s in some}):
                of = rows[:, :k]
                theirs_ = (sp.csr_matrix((np.full(of.size, 1 / of.shape[1]), of.ravel(), np.arange(len(of) + 1) * of.shape[1]), shape=(len(of), len(among))) @ near).toarray()
                for s in some:
                    if s.k == k:
                        yield slice(a, a + len(who)), s, s.alpha * own + (1 - s.alpha) * theirs_


def by_upcf(o, asked, settings, among):
    """The same for UP-CF, whose sum has the customer too, who is as alike as can be."""
    ones = o.matrix(np.ones(len(o.of)))
    ones.data[:] = 1
    pops = {r: popularity(o, r) for r in {s.r for s in settings}}
    turned = {r: x[among].T.tocsr() for r, x in pops.items()}
    size = np.maximum(np.asarray(ones.sum(1)).ravel(), 1)
    for a in range(0, len(asked), AT_ONCE):
        who = asked[a : a + AT_ONCE]
        both = (ones[among] @ ones[who].toarray().T).T
        both[np.equal.outer(who, among)] = 0
        for q, alpha in dict.fromkeys(s[1:] for s in settings):
            alike = (both / size[who][:, None] ** alpha / size[among] ** (1 - alpha)) ** q
            for s in settings:
                if s[1:] == (q, alpha):
                    yield slice(a, a + len(who)), s, (turned[s.r] @ alike.T).T + pops[s.r][who].toarray()


def first(scores, most):
    """The places of the most highest scores of each row, the highest first, of equals the first, and -1 where fewer are above minus infinity."""
    some = np.sort(np.argpartition(-scores, most - 1, 1)[:, :most], 1)
    got = np.take_along_axis(scores, some, 1)
    least = got.min(1)[:, None]
    for r in np.flatnonzero((scores == least).sum(1) > (got == least).sum(1)):  # equals at the border, of which argpartition keeps any
        some[r] = np.sort(np.lexsort((np.arange(scores.shape[1]), -scores[r]))[:most])
    some = np.take_along_axis(some, np.argsort(-np.take_along_axis(scores, some, 1), 1, kind="stable"), 1)
    return np.where(np.take_along_axis(scores, some, 1) > -np.inf, some, -1)


# The authors' own figures


FOLDS, KS = 5, (10, 20)
TABLE_3 = Tifu(300, .7, 7, .9, .7)  # theirs for Ta-Feng
LI = [Upcf(r, q, a) for r in (1, 5, 10, 50) for q in (1, 20, 50, 100) for a in (0, .25, .5, .75, 1)]  # what Li et al. choose UP-CF's r, q and alpha from
PRINTED = {  # recall and NDCG at 10, then at 20
    "TIFU-KNN": ("Hu et al., Table 4", (.1301, .1011, .1810, .1206)), "TIFU-KNN, an order's weight as the paper words it": ("", ()), "TIFU-KNN, the neighbours alone": ("Hu et al., Table 5", (.0904, .0766)), "TIFU-KNN, the customer's own vector alone": ("Hu et al., Table 5", (.0921, .0891)),
    "UP-CF": ("Li et al., Table 4", (.1249, .1104, .1694, .1280)), "what each bought most": ("Li et al., Table 4", (.1069, .0955, .1395, .1096)), "the same, then what sold most": ("Li et al., Table 4", (.1211, .1015, .1693, .1208)), "what sold most": ("Li et al., Table 4", (.0831, .0864, .1114, .0961)),
}


def theirs(path):
    """The lines of one of the authors' files, (customer, number of the order, item)."""
    with open(path / "TaFang_history_NB.csv", newline="") as f, open(path / "TaFang_future_NB.csv", newline="") as g:
        return [[tuple(map(int, (r["CUSTOMER_ID"], r["ORDER_NUMBER"], r["MATERIAL_NUMBER"]))) for r in csv.DictReader(x)] for x in (f, g)]


def measured(shown, wanted):
    """Recall and NDCG at each of KS of the lists shown, a row for each customer, against the sets wanted, NDCG as Li et al. have it: over the best that a list of so many can have."""
    right = np.array([[i in w for i in row] for row, w in zip(shown.tolist(), wanted)], float)
    size, gain = np.array([len(w) for w in wanted]), 1 / np.log2(np.arange(max(KS)) + 2)
    best = np.cumsum(gain)[np.minimum(size[:, None], KS) - 1]
    return np.concatenate([[(right[:, :k].sum(1) / size).mean(), (right[:, :k] @ gain[:k] / best[:, j]).mean()] for j, k in enumerate(KS)])


def of_fold(a):
    """What each list of PRINTED measures for the customers test, the neighbours and the best sellers from those of train alone. UP-CF has the setting of LI with the highest recall at 10 for the customers valid, who are none of either."""
    o, wanted, train, valid, test = a

    def each(method, asked, settings):
        shown = {s: np.zeros((len(asked), max(KS)), int) for s in settings}
        for at, s, scores in method(o, asked, settings, train):
            shown[s][at] = first(np.where(scores > 0, scores, -np.inf), max(KS))
        return {s: measured(x, [wanted[u] for u in asked]) for s, x in shown.items()}
    out = dict(zip(PRINTED, each(by_tifu, test, [TABLE_3, TABLE_3._replace(worded=True), TABLE_3._replace(alpha=0), TABLE_3._replace(alpha=1)]).values()))
    found = each(by_upcf, valid, LI)
    setting = max(LI, key=lambda s: found[s][0])
    out["UP-CF"], = each(by_upcf, test, [setting]).values()
    times = o.matrix(np.ones(len(o.of)))
    sold = np.asarray(times[train].sum(0)).ravel()
    sold, mine = sold / (sold.max() + 1), times[test].toarray()
    for name, scores in (("what each bought most", mine), ("the same, then what sold most", np.where(mine > 0, mine, sold)), ("what sold most", np.tile(sold, (len(test), 1)))):
        out[name] = measured(first(np.where(scores > 0, scores, -np.inf), max(KS)), [wanted[u] for u in test])
    return out, setting


def published(path, out):
    history, future = theirs(path)
    of, names = {}, sorted({i for *_, i in history + future})
    items = dict(zip(names, np.random.default_rng(sh.SEED).permutation(len(names)).tolist()))  # so that the order among equals says nothing
    orders, wanted = defaultdict(set), defaultdict(set)
    for u, n, _ in history:
        orders[u].add(n)
    for u, _, i in future:
        wanted[u].add(items[i])
    for u in wanted:  # in the order of the file, by which the authors' program parts them
        if len(orders[u]) > 1:
            of[u] = len(of)
    place = {(u, n): k for u in of for k, n in enumerate(sorted(orders[u]))}
    lines = [(of[u], place[u, n], items[i]) for u, n, i in history if u in of]
    o, bought = Orders(*np.array(lines).T, len(of), len(items)), [wanted[u] for u in of]
    n, drawn = len(of), np.random.default_rng(sh.SEED).permutation(len(of))
    parts = [(np.arange(int(n * .72)), np.arange(int(n * .72), int(n * .8)), np.arange(int(n * .8), n))]  # their program's
    for k in range(FOLDS):
        rest, test = np.concatenate([x for j, x in enumerate(np.array_split(drawn, FOLDS)) if j != k]), np.array_split(drawn, FOLDS)[k]
        parts.append((rest[: int(len(rest) * .9)], rest[int(len(rest) * .9) :], test))
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        found = list(ex.map(of_fold, [(o, bought, *part) for part in parts]))
    rows = []
    for name, (where, printed) in PRINTED.items():
        x = np.array([f[name] for f, _ in found])
        printed = [f"{v:.4f}" for v in printed] + [""] * (4 - len(printed))
        rows.append(f"| {name} | {where} | " + " | ".join(f"{p} | {a:.4f} | {m:.4f} ({lo:.4f} to {hi:.4f})" for p, a, m, lo, hi in zip(printed, x[0], x[1:].mean(0), x[1:].min(0), x[1:].max(0))) + " |")
    heads = [f"{what} at {k}{of}" for k in KS for what in ("recall", "NDCG") for of in (", printed", ", their program's part", ", five parts")]
    sh.write(out, ["# TIFU-KNN and UP-CF, written from their papers, beside the figures that were printed", "", f"`baskets.py published` at {sh.head()}, on the files of Ta-Feng in [the repository of TIFU-KNN's authors](https://github.com/HaojiHu/tifuknn), {n:,} customers and {len(items):,} items. A customer's last order is what a list should hold, and the orders before it are the history. "
                   f"The authors' program asks for the last fifth of the customers in the order of the file and takes neighbours from the first 72%; that is their program's part here. The five parts are drawn at random, each asked for once, with the neighbours from nine tenths of the others: the mean, and the lowest to the highest. TIFU-KNN has the settings of the paper's Table 3. UP-CF has the one of {len(LI)} settings, those of Li et al., that finds most for the tenth that is left: {'; '.join(f'r {s.r}, q {s.q}, alpha {s.alpha}' for _, s in found)}.", "",
                   "Hu et al. is [arXiv:2006.00556](https://arxiv.org/abs/2006.00556), whose program parts the customers as above. Li et al. is [arXiv:2109.14233](https://arxiv.org/abs/2109.14233), with 13,858 customers and five random parts of their own. NDCG is over the best that a list of so many can have, as Li et al. count it; Hu et al.'s program divides by the best of a list as long as the order, which is lower.", "",
                   "| list | printed by | " + " | ".join(heads) + " |", "|---|---|" + "---:|" * len(heads), *rows])


# The shops


SPAN, GROCERY = ba.SPAN, together.GROCERY
X5 = tuple(f"X5-{rest}" for rest in range(15))  # the remainders 15 to 19 stay unread
FULL = {"X5": X5[5:], GROCERY: (GROCERY,), **{name: (name,) for name in ba.SHOPS}}  # judged on the last 28 days of the file, and the last three on both periods from their validation cut
SIZES = {300: 60, 1000: 60, 3000: 30}  # customers of a small shop, and how many are cut from each of FULL's
SHELF = 5  # own items on the shelf to buy again
CHOOSE = 2000  # customers of the 28 days before a period by whom the settings are chosen, at the most
COUNTS = {"all": slice(0, 2), "new": slice(2, 3), "own": slice(3, 4)}  # the columns of rights
SEEDS = again.SEEDS


def lines(data, work):
    """Writes the orders of FULL's shops, of the three shops until the end of the period from their test cut. Nothing of X5's remainders 15 to 19 is kept."""
    def write(name, rows):
        again.keep_lines(work / "orders" / f"{name}.csv.gz", rows)
        print(name, f"{len(rows):,} lines", flush=True)
    for name in ba.SHOPS:
        write(name, shops.lines(data, name, shops.ms(shops.SHOPS[name].test) + SPAN))
    together.grocery(data)
    write(GROCERY, [r for part in ("train", "test") for r in build.read_split(data, part, GROCERY)])
    for rest, rows in oa.x5_rows(data / again.X5_FILE, range(len(X5))).items():
        write(f"X5-{rest}", rows)


def case(name, work):
    """A full shop's orders and where its judged periods begin."""
    rows = again.kept_lines(work / "orders" / f"{name}.csv.gz")
    end = (max(t for *_, t in rows) // fresh.DAY + 1) * fresh.DAY
    starts = [shops.ms(shops.SHOPS[name].valid), shops.ms(shops.SHOPS[name].test)] if name in ba.SHOPS else [end - SPAN]
    return ba.Case(shops.inputs(rows, np.inf, 1), starts, True, build.BASELINE_ALS)


def orders_of(rows):
    """The customers and the items of rows, by name, each line's customer, item and day, and Orders. What a customer buys on one day is one order."""
    who, what, when = zip(*rows)
    (names, of), (items, item), day = np.unique(who, return_inverse=True), np.unique(what, return_inverse=True), np.array(when) // fresh.DAY
    orders, order = np.unique(of * (day.max() + 1) + day, return_inverse=True)
    return names.tolist(), items, of, item, day, Orders(of, order - np.searchsorted(orders, np.arange(len(names)) * (day.max() + 1))[of], item, len(names), len(items))


class Period:
    """The orders of a shop in the three years before T, and the customers among them who buy in the 28 days from T, all or so many drawn."""

    def __init__(self, rows, T, most=None):
        rows = [r for r in rows if T - ba.EXPORT <= r[2] < T + SPAN]
        self.rows, self.T, self.asked = rows, T, ol.Asked(rows, T)
        self.users = self.asked.users
        if most and len(self.users) > most:
            self.users = sorted(np.random.default_rng(sh.SEED).choice(self.users, most, replace=False).tolist())
        names, self.items, self.of, self.item, self.day, self.orders = orders_of([r for r in rows if r[2] < T])
        at, code = {u: k for k, u in enumerate(names)}, {i: k for k, i in enumerate(self.items.tolist())}
        self.who, self.everyone = np.array([at[u] for u in self.users], int), np.arange(len(names))
        self.had = self.orders.matrix(np.ones(len(self.orders.of)))[self.who]
        pairs = np.array([(r, code[i]) for r, u in enumerate(self.users) for i in self.asked.bought[u] if i in code], int).reshape(-1, 2)
        self.want = sp.csr_matrix((np.ones(len(pairs)), pairs.T), shape=self.had.shape)
        self.read = None

    def dense(self, at):
        """Which items the customers at some places had, which they buy, and the places and items of the former; kept for the next setting."""
        if self.read is None or self.read[0] != at:
            had = self.had[at].toarray() > 0
            self.read = at, had, self.want[at].toarray() > 0, np.nonzero(had)
        return self.read[1:]

    def rights(self, at, scores, fills, counts):
        """What the lists by scores find for the customers at some places: right own items and right new ones of ten items of any kind, right ones of ten that are new to the customer, and of the SHELF own items that come first. An item with a score of 0 is no part of a list, but for the shelf; the places left get the best sellers, by fills."""
        (had, want, (row, col)), rows, out = self.dense(at), np.arange(len(scores))[:, None], np.zeros((len(scores), 4), np.int8)
        for count in counts:
            if count == "own":
                order = np.lexsort((col, -scores[row, col], row))
                r, c = row[order], col[order]
                k = np.arange(len(r)) - np.searchsorted(r, r) < SHELF
                out[:, 3] = np.bincount(r[k], want[r[k], c[k]], len(scores))
                continue
            x = np.where(scores > 0, scores, fills[count])
            if count == "new":
                x[had] = -np.inf
            top = first(x, sh.K)
            good, own = want[rows, top] & (top >= 0), had[rows, top]
            if count == "all":
                out[:, 0], out[:, 1] = (good & own).sum(1), (good & ~own).sum(1)
            else:
                out[:, 2] = good.sum(1)
        return out

    def sellers(self, days):
        """What the places left get: minus the place of an item among the best sellers of so many days, by the customers who bought it, of equals the first, and minus infinity where nobody did."""
        k = self.day >= (self.T - days * fresh.DAY) // fresh.DAY
        sold = np.bincount(np.unique(self.of[k] * len(self.items) + self.item[k]) % len(self.items), minlength=len(self.items))
        out = np.full(len(self.items), -np.inf)
        by = np.lexsort((np.arange(len(sold)), -sold))[: (sold > 0).sum()]
        out[by] = -np.arange(1., len(by) + 1)
        return out


# The rivals and their settings


class Sold(NamedTuple):
    """The best sellers'."""

    days: int


NONE = -np.inf
METHODS = {  # of each setting's parts the values that are tried first, and the one beyond either end, None for none
    "best sellers": (Sold, None, (((1, 2, 3, 7, 14, 28), None, 56),)),
    "TIFU-KNN": (Tifu, by_tifu, (((100, 300, 900), 30, 2700), ((.1, .3, .5, .7, .9), 0, 1), ((3, 7, 15), 1, 31), ((.9, 1), .8, None), ((.5, .7, .9), .3, 1), ((False, True), None, None))),
    "UP-CF": (Upcf, by_upcf, (((1, 5, 25, 0), None, None), ((1, 5, 20, 100), .5, 500), ((0, .25, .5, .75, 1), None, None))),
}
MIDDLE = .5  # the customer's own vector takes no part in which new items come first, so TIFU-KNN has this weight of it there


def counted(p, method, wanted, fills):
    """{setting: rights of the customers of p} for wanted, {setting: the counts that ask for it}."""
    of, scores_of, _ = METHODS[method]
    out = {s: np.zeros((len(p.who), 4), np.int8) for s in wanted}
    if of is Sold:
        for s, counts in wanted.items():
            order = p.sellers(s.days)
            for a in range(0, len(p.who), AT_ONCE):
                at = slice(a, a + AT_ONCE)
                n = len(p.who[at])
                out[s][at] = p.rights(at, np.tile(np.where(order > NONE, -1 / order, 0), (n, 1)), dict.fromkeys(COUNTS, NONE), counts)
        return out
    for at, s, scores in scores_of(p.orders, p.who, list(wanted), p.everyone):
        out[s][at] = p.rights(at, scores, fills, wanted[s])
    return out


def settings_of(method, axes, count):
    of = METHODS[method][0]
    if of is Tifu and count == "new":
        axes = (axes[0], (MIDDLE,), *axes[2:])
    return [of(*values) for values in itertools.product(*axes)]


def chosen(p, method, fills):
    """THE RULE for the settings, on the 28 days before a judged period: of each count the setting with the most right items, of equals the first, and where a value of it stands at an end of those tried first, once more with the value beyond that end among them. And {setting: the right items of all four columns} of those tried first."""
    parts = METHODS[method][2]
    axes, sums, took = {count: [part[0] for part in parts] for count in COUNTS}, {}, {}
    for again_ in (False, True):
        if again_:
            for count, s in took.items():
                axes[count] = [first_ + tuple(v for v, end in ((low, first_[0]), (high, first_[-1])) if value == end and v is not None) for (first_, low, high), value in zip(parts, s)]
        wanted = defaultdict(list)
        for count in COUNTS:
            for s in settings_of(method, axes[count], count):
                if (count, s) not in sums:
                    wanted[s].append(count)
        for s, x in counted(p, method, wanted, fills).items():
            sums |= {(count, s): x[:, COUNTS[count]].sum(dtype=int) for count in wanted[s]}
        took = {count: max(settings_of(method, axes[count], count), key=lambda s: sums[count, s]) for count in COUNTS}
        if not again_:
            tried = dict(sums)
    return took, tried


def rivals(rows, T, given=None):
    """What the best sellers, TIFU-KNN and UP-CF find for the customers who come back in the 28 days from T, by the settings that the 28 days before choose, {method: rights}, the settings, and the sums of those tried first. With given, {method: {count: setting}}, these are counted too, as "method, one setting"."""
    before, now = Period(rows, T - SPAN, CHOOSE), Period(rows, T)
    fills, right, took, tried = {}, {}, {}, {}
    for method in METHODS:
        took[method], tried[method] = chosen(before, method, {c: before.sellers(s.days) for c, s in fills.items()})
        fills = fills or took[method]  # those that the best sellers, which come first, take
        for name, some in ((method, took[method]), *([(f"{method}, one setting", given[method])] if given and method in given else [])):
            wanted = defaultdict(list)
            for count, s in some.items():
                wanted[s].append(count)
            found = counted(now, method, wanted, {c: now.sellers(s.days) for c, s in fills.items()})
            right[name] = np.concatenate([found[some[count]][:, k] for count, k in COUNTS.items()], 1)
    return now, right, took, tried


# recserve


@functools.cache
def weights_of(source):
    """The general weights of own items and those of small shops that the sources but this one taught (check.md, choice.md), as a shop that taught none has them."""
    record, rows = (sh.ROOT / "bench-results/small-shops/choice.md").read_text(), {}
    for name in sl.SIZES:
        found, = (line for line in record.splitlines() if line.startswith(f"| new items, below {build.FEW}, {name} |"))
        rows[name] = [float(x) for x in found.split("|")[2:-1]]
    return sc.others_of(source), np.array(build.OF_SMALL) if source not in rows else np.mean([w for name, w in rows.items() if name != source], 0)


# What of theirs may go in (D382, point 3)


class Near:
    """Stands in a partners.Side where a table of partners does, and gives each request, in the order of users, what a method scores the items by for that customer: from the orders rows, by item ID of ix, and 0 for what the customer had. new says of which settings: those of new items, or, for own items alone, those of any kind."""

    dtype = np.dtype(float)

    def __init__(self, rows, ix, users, method, setting, new=True):
        names, items, *_, self.orders = orders_of(rows)
        at = {u: k for k, u in enumerate(names)}
        self.who, self.everyone, self.code, self.size = np.array([at[u] for u in users], int), np.arange(len(names)), np.array([ix[i] for i in items.tolist()]), len(ix) + 1
        self.had, self.method, self.setting, self.new, self.at = self.orders.matrix(np.ones(len(self.orders.of))), method, setting, new, 0

    def __rmatmul__(self, histories):
        return self.of_next(histories.shape[0])

    def of_next(self, n):
        """The scores of the next n of the users."""
        who, out = self.who[self.at : self.at + n], []
        self.at += n
        for at, _, scores in METHODS[self.method][1](self.orders, who, [self.setting], self.everyone):
            had = self.had[who[at]].toarray() > 0
            out.append(sp.csr_matrix(np.where(had != self.new, scores, 0)))
        out = sp.vstack(out).tocsr()
        return sp.csr_matrix((out.data, self.code[out.indices], out.indptr), shape=(len(who), self.size))


def on_shelf(rows, ix, users, method, setting):
    """What gives, for the place of one of users and items by ID of ix that this customer had, ln(1 + 1000 times the share of these in the scores of all the customer had)."""
    near = Near(rows, ix, users, method, setting, new=False)
    of = near.of_next(len(users))
    return lambda r, ids: np.log1p(1000 * of[r, ids].toarray().ravel() / (of[r].sum() or 1)).astype(np.float32)


COLUMN, CANDIDATES, WEIGHT, LIST = "the neighbours' score as a column", "that and their 100 best as candidates", "an own item's score as a weight", "the rival's list of new items below 10 requests"
BEST = 100  # items that the neighbours name as candidates
WAYS = {p.TODAY: sl.WAY, COLUMN: sl.WAY._replace(more=(*sl.WAY.more, "share of near")), CANDIDATES: sl.WAY._replace(sources=sl.WAY.sources | p.FIRST_TABLE << len(sl.SOME.tables), more=(*sl.WAY.more, "share of near"))}


def own_input(own_x, hist, mine, ids, share):
    """What the weights of own items read of mine, the items of hist: own_x, the times bought and the share of ids."""
    return sc.with_share(ids, np.column_stack([own_x, np.log1p(np.bincount(np.searchsorted(mine, hist)))]).astype(np.float32), share)


def learned(before, seed, source, near=None):
    """The shop before, the ways, side, which makes a bundle of it that can be asked, {way: columns, score, {way: weights of own items and how many columns these read}}, and how many teach the ranker and how many of those who teach bought an own item again."""
    build.SEED, p.NAMED = seed, BEST  # no way of small_lists.py asks for candidates by a table
    b, (general, small_), ways = sc.Shop(before), weights_of(source), WAYS if near else {p.TODAY: sl.WAY}
    some = p.Set(sl.SOME.tables | ({"near": p.How()} if near else {}), ways)
    names, share = p.names(some.tables, some.reading), build.bought_again(b.train, b.ix)

    def side(vecs, lines, users, of):
        """A bundle of lines that is asked for users in turn."""
        tables = {n: (how, sc.table_of(lines, b.ix, how.most)) for n, how in sl.SOME.tables.items()}
        if near:
            tables["near"] = p.How(), Near(lines, b.ix, users, near[0], near[1]["new"])
        return of(vecs, build.BASELINE_ALS["regularization"], b.state, tables, some.reading, some.used())
    history, begin, wanted = together.timed(b.train, b.ix), {}, defaultdict(set)
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted[u].add(b.ix[i])
    users = sorted(wanted.keys() & {u for u, *_ in b.train})
    drawn = np.random.default_rng(build.SEED).permutation(users).tolist()  # in which order lessons_of asks for them
    lessons = p.lessons_of(side(b.older, b.train, drawn, p.Side), users, history, {u: {"moment": t} for u, t in begin.items()}, wanted, ways)
    own_xs = [own_input(q.own_x[:, :-1], h := history(*q.key)[0], mine := np.unique(h), mine, share) for q in lessons]
    if near:
        shelf = on_shelf(b.train, b.ix, [q.key[0] for q in lessons], near[0], near[1]["all"])
        own_xs = [np.column_stack([x, shelf(r, np.unique(history(*q.key)[0]))]) for r, (q, x) in enumerate(zip(lessons, own_xs))]
    taught = {}
    for n, way in ways.items():
        columns, teach, queries = way.columns(names), [], {}
        for q, own_x in zip(lessons, own_xs):
            if len(queries) == build.MOST:
                break
            at = way.rows(q.bits)
            x, y = q.x[at][:, columns], q.y[at]
            if len(own_x):  # a customer whose history is older than the retention teaches the ranker alone
                teach.append((x, y, q.ids[at], None, q.wanted, own_x, q.own_y))
            if y.any() and not y.all():
                queries[q.key] = x, y
        trees = len(queries) >= build.LEAST if len(queries) >= build.FEW else None
        with p.ranker_of([names[c] for c in columns]), mock.patch.object(build, "OF_SMALL", [*small_, 0]):
            score = p.scorer(build.train_ranker([q for _, q in sorted(queries.items())], len(columns), trees)[0])
            scores = build.unseen_scores(teach, len(columns), trees)
        read = len(sl.OWN_FEATURES)
        weights = {n: (build.own_weights([(*q[:-2], q[-2][:, :read], q[-1]) for q in teach], scores, general), read)}
        if near and n == p.TODAY:
            weights[WEIGHT] = build.own_weights(teach, scores, np.append(general, 0)), read + 1
        taught[n] = columns, score, weights
        if n == p.TODAY:
            counts = len(queries), build.own_again(teach)
    return b, ways, side, taught, counts


def ours(rows, T, seed, source, near=None):
    """{way: rights} for the customers who come back, how many teach the ranker, and how many bought an own item again: by the lists of the product, `own` "auto", without own, and `own` 5, as today's way. The replay is small_lists.py's, held to the builder and the gateway by D352. With near, a method and its {count: setting}, so by each other of WAYS and by WEIGHT too, which put the five own items first that their weights do. Whoever teaches is scored by the orders before the newest file, as the bundle that asks them is made of."""
    rows = [r for r in rows if T - ba.EXPORT <= r[2] < T + SPAN]
    before, asked = [r for r in rows if r[2] < T], ol.Asked(rows, T)
    b, ways, side, taught, counts = learned(before, seed, source, near)
    history, share = together.timed(before, b.ix), build.bought_again(before, b.ix)
    latest, stranger = {(u, b.ix[i]): t for u, i, t in sorted(before, key=lambda r: r[2])}, b.state.best_sellers(T, sh.W, sh.K)
    past = [(r, *history(u, T)[:2]) for r, u in enumerate(asked.users)]
    past = [x for x in past if len(x[1])]
    known = [asked.users[r] for r, *_ in past]
    shelf = near and on_shelf(before, b.ix, known, near[0], near[1]["all"])
    lists = {w: [(stranger, stranger, [])] * len(asked.users) for w in (*ways, *([WEIGHT] if near else []))}
    for k, ((r, h, _), (ids, bits, x, mine, own_x)) in enumerate(zip(past, side(b.every, before, known, sc.Served).ask([(h, T, t) for _, h, t in past]))):
        own_x, last = own_input(own_x, h, mine, mine, share), -np.array([latest[asked.users[r], i] for i in mine.tolist()], float)
        own_x = np.column_stack([own_x, shelf(k, mine)]) if near else own_x
        for n, (columns, score, weights) in taught.items():
            at = ways[n].rows(bits)
            marks = score(x[at][:, columns]) if len(at) else np.zeros(0)
            new, both = p.ten(marks, ids[at]).tolist(), np.append(ids[at], mine)
            for w, (own, read) in weights.items():
                own_marks = build.own_scores(own, own_x[:, :read]) if own is not None else np.full(len(mine), NONE)
                order = np.lexsort((both, np.append(np.full(len(at), NONE), last), -np.append(marks, own_marks)))[: sh.K]
                first_ = own_x[:, sl.TIMES] if w == p.TODAY else own_marks
                lists[w][r] = both[order].tolist(), new, mine[np.lexsort((mine, last, -first_))][:SHELF].tolist()
    out = {w: np.zeros((len(asked.users), 4), np.int8) for w in lists}
    for r, u in enumerate(asked.users):
        want, had = ({b.ix.get(i) for i in some_[u]} for some_ in (asked.bought, asked.had))
        for w, x in out.items():
            auto, new, shelf_ = lists[w][r]
            good = want.intersection(auto)
            x[r] = len(good & had), len(good - had), len(want.intersection(new) - had), len(want.intersection(shelf_))
    return asked, out, *counts


# The shelf to buy again in another order (D383)


SEVEN = 7  # customers behind an item whose numbers an order reads (D420)
ORDERS = (p.TODAY, "a", *ol.GRID)  # the times bought, the score of "auto", and list c by a half-life and a power, the longest and the lowest first


def behind(rows, ix):
    """Of each internal ID how many customers of rows bought the item and another one."""
    bought = defaultdict(set)
    for u, i, _ in rows:
        bought[u].add(ix[i])
    return np.bincount([i for some in bought.values() if len(some) > 1 for i in some], minlength=len(ix) + 1)


def shelves(rows, T, seed, source):
    """The customers who come back in the 28 days from T, how many of their SHELF own items that come first by each of ORDERS they buy, {least: a row for each customer}, and how many teach the ranker and how many of these bought an own item again. An order reads the numbers of an item that least customers stand behind, and of the others the shop's mean share, no sales and 0 for every feature."""
    rows = [r for r in rows if T - ba.EXPORT <= r[2] < T + SPAN]
    before, asked = [r for r in rows if r[2] < T], ol.Asked(rows, T)
    b, _, side, taught, counts = learned(before, seed, source)
    (own, read), history, share = taught[p.TODAY][2][p.TODAY], together.timed(before, b.ix), build.bought_again(before, b.ix)
    lines, stand = np.bincount([b.ix[i] for _, i, t in before if t >= T - sh.W], minlength=len(b.ix) + 1), behind([r for r in before if r[2] >= T - p.YEAR], b.ix)
    past, out = [x for r, u in enumerate(asked.users) if len((x := (r, *history(u, T)[:2]))[1])], {}
    for least in (SEVEN, 0):
        reads = [(h[stand[h] >= least], t[stand[h] >= least]) for _, h, t in past]
        answers = side(b.every, before, [], sc.Served).ask([(h, T, t) for h, t in reads if len(h)])
        out[least] = np.zeros((len(asked.users), len(ORDERS)), np.int8)
        for (r, h, t), (some, _) in zip(past, reads):
            mine, at, times = np.unique(h, return_inverse=True, return_counts=True)
            ids, x, last = np.where(stand[mine] >= least, mine, 0), np.zeros((len(mine), len(p.FEATURES)), np.float32), np.zeros(len(mine))
            x[:, p.FEATURES.index("log_history_len")] = np.log1p(len(some))
            if len(some):
                x[ids > 0] = next(answers)[4][:, : len(p.FEATURES)]
            np.maximum.at(last, at, t)
            faded = {half: np.bincount(at, .5 ** ((T - t) / fresh.DAY / half)) for half in ol.HALF_LIVES}
            by_a = build.own_scores(own, own_input(x, h, mine, ids, share)[:, :read]) if own is not None else times
            scores = np.array([times, by_a, *(faded[half] * np.exp(share[ids]) * (1. + lines[ids]) ** power for half, power in ol.GRID)])
            order = np.lexsort(np.broadcast_arrays(mine, -last, -scores))[:, :SHELF]
            out[least][r] = np.isin(mine, [b.ix.get(i, 0) for i in asked.bought[asked.users[r]]])[order].sum(1)
    return asked, out, *counts


def simple(rows, T):
    """rights by the lists of own_lists.py that a customer's own items begin: what they bought most, then the best sellers (GP-TopFreq of Li et al.), list a and list c, whose half-life and power the 28 days before choose."""
    rows = [r for r in rows if T - ba.EXPORT <= r[2] < T + SPAN]
    own, asked, out = ol.Own(rows, T), ol.Asked(rows, T), {}
    for name, how in (("GP-TopFreq", "most"), ("list a", "a"), ("list c", ol.chosen(rows, T)[1])):
        right = np.zeros((len(asked.users), 4), np.int8)
        for r, (u, items) in enumerate(zip(asked.users, own.lists(how, asked.users))):
            good = asked.bought[u].intersection(items)
            right[r] = len(good & asked.had[u]), len(good - asked.had[u]), 0, len(asked.bought[u] & asked.had[u].intersection(items[:SHELF]))
        out[name] = right
    return out


# The steps


RIVALS = ("TIFU-KNN", "UP-CF")
ADDED = ", one setting"  # after a rival's name: by the setting that is best at the other sources


def kept(path, make):
    """What make gives, {name: array}, from the file where it is there."""
    if not path.exists():
        together.save(path, **make())
    with np.load(path) as f:
        return {k: f[k] for k in f.files}


def full_rivals(a):
    """The rivals and the simple lists at one judged period of a full shop; WORK keeps what they find and the sums by which the settings were chosen."""
    name, at, work = a

    def make():
        c = case(name, work)
        now, right, took, tried = rivals(c.rows, c.starts[at])
        settings = {"took": {m: {n: list(s) for n, s in some.items()} for m, some in took.items()}, "tried": {m: [[n, list(s), int(x)] for (n, s), x in some.items()] for m, some in tried.items()}}
        return {"users": np.array(now.users), "settings": json.dumps(settings)} | right | simple(c.rows, c.starts[at])
    kept(work / "full" / f"{name}-{at}-rivals.npz", make)


def full_ours(a):
    name, at, seed, work = a

    def make():
        c = case(name, work)
        asked, right, teach, again_ = ours(c.rows, c.starts[at], seed, "X5" if name in X5 else name)
        return {"users": np.array(asked.users), "recserve": right[p.TODAY], "teach": teach, "again": again_}
    kept(work / "full" / f"{name}-{at}-{seed}.npz", make)


def seeds_of(name):
    """X5's shops take the seeds in turn, the others have all three."""
    return [SEEDS[X5.index(name) % len(SEEDS)]] if name in X5 else list(SEEDS)


def periods():
    return [(source, name, at) for source, names in FULL.items() for name in names for at in range(2 if name in ba.SHOPS else 1)]


def called(a):
    run, given = a
    run(given)


def full(work, jobs):
    todo = [(full_ours, (name, at, seed, work)) for _, name, at in periods() for seed in seeds_of(name)] + [(full_rivals, (name, at, work)) for _, name, at in periods()]
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(called, todo))


def one_setting(work):
    """{source: {method: {count: the setting that is best on the mean of the other large shops}}}, by the right items in the 28 days before their judged periods, those of each source over its best; None has all five sources."""
    sums = defaultdict(lambda: defaultdict(int))  # {(method, count, source): {setting: right items}}
    for source, name, at in periods():
        with np.load(work / "full" / f"{name}-{at}-rivals.npz") as f:
            for method, some in json.loads(str(f["settings"]))["tried"].items():
                for count, s, x in some:
                    sums[method, count, source][tuple(s)] += x
    return {source: {method: {count: METHODS[method][0](*max(sums[method, count, "X5"], key=lambda s: np.mean([some[s] / max(some.values()) for some in (sums[method, count, other] for other in FULL if other != source)]))) for count in COUNTS} for method in METHODS if method != "best sellers"} for source in (*FULL, None)}


def small_shops_(work, market):
    """The small shops: of FULL's sources the source, the customers and the number, and of the marketplaces the directory in which candidate.cut left one."""
    cut = sorted(((source, n, k) for source in FULL for n, many in SIZES.items() for k in range(many)), key=lambda x: (x[0], x[2] % len(FULL[x[0]])))  # those of one file together, which a worker keeps
    return cut + [(d.parent.name, d, int(d.name.split("-")[1])) for name in sl.SETS for d in sorted((market / "small" / name).glob("*-*-*"))]


kept_case = functools.lru_cache(1)(case)


def shop_of(source, n, k, work):
    """A small shop: when its judged period begins, its orders before it, and all orders of its own customers; or None where the source has too few customers, the split refuses the shop or nobody comes back."""
    if isinstance(n, int):
        if (shop := ss.shop_of(FULL[source][k % len(FULL[source])], n, k, work, kept_case)) is None:
            return None
        _, T, export, who = shop
    else:
        T, export, who = sl.c.given(n)
    if ss.known_customers(export) < build.GOLDEN_CASES or "inside" not in who:
        return None
    return T, export, who["inside"][1]


def small(a):
    """What every list finds for the own customers of a small shop, summed over them."""
    source, n, k, work, given = a
    path = work / "small" / source / (f"{n}-{k}.npz" if isinstance(n, int) else f"{n.name}.npz")

    def make():
        if (shop := shop_of(source, n, k, work)) is None:
            return {"none": True}
        T, export, rows = shop
        asked, right, teach, again_ = ours(rows, T, k + 1, source)
        now, others, *_ = rivals(rows, T, given[source if source in given else None])
        assert now.users == asked.users
        lists = {"recserve": right[p.TODAY]} | others | simple(rows, T)
        return {name: np.append(x.sum(0, dtype=int), len(x)) for name, x in lists.items()} | {"teach": teach, "again": again_, "customers": len({u for u, *_ in export}), "orders": len({(u, t) for u, _, t in export})}
    kept(path, make)


def small_ones(work, market, jobs):
    given = one_setting(work)
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(small, [(*shop, work, given) for shop in small_shops_(work, market)], chunksize=5))


def theirs_first(work):
    """The rival that finds more new items in the 28 days before the judged ones, by the setting that finds most there, on the mean of the large sources."""
    best = defaultdict(lambda: defaultdict(int))
    for source, name, at in periods():
        with np.load(work / "full" / f"{name}-{at}-rivals.npz") as f:
            for method in RIVALS:
                best[source][method] += max(x for count, _, x in json.loads(str(f["settings"]))["tried"][method] if count == "new")
    return max(RIVALS, key=lambda m: np.mean([x[m] / max(x.values()) for x in best.values()]))


def ways(a):
    """What each of WAYS and WEIGHT finds in the 28 days before a judged period, for a large shop, or summed for a small one, where LIST stands beside them. The setting is the one that the other large sources take."""
    source, n, k, work, near = a
    large = k is None
    if large:
        name, at = n
        path = work / "ways" / "full" / f"{name}-{at}.npz"
    else:
        path = work / "ways" / source / (f"{n}-{k}.npz" if isinstance(n, int) else f"{n.name}.npz")

    def make():
        if large:
            c = kept_case(name, work)
            asked, right, *_ = ours(c.rows, c.starts[at] - SPAN, seeds_of(name)[0], source, near)
            return {"users": np.array(asked.users)} | right
        if (shop := shop_of(source, n, k, work)) is None:
            return {"none": True}
        T, _, rows = shop
        T, before = T - SPAN, [r for r in rows if r[2] < T - SPAN]
        if not before or ss.known_customers(before) < build.GOLDEN_CASES or not ol.Asked(rows, T).users:
            return {"none": True}
        _, right, teach, again_ = ours(rows, T, k + 1, source, near)
        if teach < build.FEW:
            now = Period(rows, T)
            theirs_ = counted(now, near[0], {near[1]["new"]: ["new"]}, {"new": now.sellers(sh.W // fresh.DAY)})[near[1]["new"]]
            right[LIST] = np.where(np.arange(4) == COUNTS["new"].start, theirs_, right[p.TODAY])
        else:
            right[LIST] = right[p.TODAY]
        return {name: np.append(x.sum(0, dtype=int), len(x)) for name, x in right.items()} | {"teach": teach, "again": again_}
    kept(path, make)


def ways_everywhere(work, market, jobs):
    given, method = one_setting(work), theirs_first(work)
    print("the rival is", method, flush=True)
    todo = [(source, (name, at), None) for source, name, at in periods()] + small_shops_(work, market)
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(ways, [(*x, work, (method, given[x[0] if x[0] in given else None][method])) for x in todo], chunksize=1))


def shelf(a):
    """What shelves gives on the judged days of a large shop, or summed for a small one, and on the 28 days before a source's first judged ones."""
    source, n, k, work = a
    path = work / "shelf" / ("full" if k is None else source) / ("{}-{}.npz".format(*n) if k is None else f"{n}-{k}.npz" if isinstance(n, int) else f"{n.name}.npz")

    def make():
        if k is None:
            c = kept_case(n[0], work)
            T, rows, seed, first_ = c.starts[n[1]], c.rows, seeds_of(n[0])[0], n[1] == 0
        elif (shop := shop_of(source, n, k, work)) is None:
            return {"none": True}
        else:
            (T, _, rows), seed, first_ = shop, k + 1, not isinstance(n, int) and n.name.endswith("-0")
        out = {}
        for when, at in (("judged", T), ("before", T - SPAN))[: 1 + first_]:
            old = [r for r in rows if r[2] < at]
            if not old or ss.known_customers(old) < build.GOLDEN_CASES or not ol.Asked(rows, at).users:
                continue
            asked, right, *_ = shelves(rows, at, seed, source)
            out |= {f"{when} {least}": x if k is None else np.append(x.sum(0, dtype=int), len(x)) for least, x in right.items()} | ({f"{when} users": np.array(asked.users)} if k is None else {})
        return out
    kept(path, make)


def shelf_everywhere(work, market, jobs):
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(shelf, [(*x, work) for x in [(source, (name, at), None) for source, name, at in periods()] + small_shops_(work, market)], chunksize=1))


# The table


LEAST = {"all": .01, "new": .02, "own": .01}  # from what size on fewer for certain counts
BESIDE = ("GP-TopFreq", "list a", "list c", "best sellers")  # in no rule
NAMES = {"all": "ten of any kind", "new": "ten new ones", "own": "the first five own ones"}
CELLS = tuple(ss.group_of(lo) for lo, _ in ss.GROUPS if lo)
WHOLE, ALL = "the whole shop", "all small shops"


def of_customers(work, source):
    """{list: rights} of all customers of a large source, a mean over the seeds, and who they are."""
    found, users = defaultdict(list), []
    for s, name, at in periods():
        if s != source:
            continue
        with np.load(work / "full" / f"{name}-{at}-rivals.npz") as f:
            some = {k: f[k].astype(float) for k in f.files if k not in ("users", "settings")}
            who = f["users"]
        seeds = []
        for seed in seeds_of(name):
            with np.load(work / "full" / f"{name}-{at}-{seed}.npz") as f:
                assert (f["users"] == who).all()
                seeds.append(f["recserve"])
        for k, x in (some | {"recserve": np.mean(seeds, 0)}).items():
            found[k].append(x)
        users.append(np.char.add(f"{name} ", who))
    return {k: np.concatenate(x) for k, x in found.items()}, np.concatenate(users)


def drawn_of(cell, count, names):
    """The right items of recserve and of the lists names in a cell, on the mean of its customers, and the same in each of RESAMPLES draws, of its customers or, where they come as sums, of its shops."""
    lists, users = cell
    x = np.stack([lists[n][:, COUNTS[count]].sum(1) for n in ("recserve", *names)], 1).astype(float)
    if users is not None:
        return x.mean(0), sh.resampled(list(x.T), users)
    n = np.append(x, lists["recserve"][:, 4:5], 1).astype(float)
    drawn = np.random.default_rng(sh.SEED).multinomial(len(n), np.full(len(n), 1 / len(n)), sh.RESAMPLES) @ n
    return n[:, :-1].sum(0) / n[:, -1].sum(), drawn[:, :-1] / drawn[:, -1:]


def small_cells(at, also=None):
    """{(source, group): ({list: its sums, a row for each shop}, None)} of the small shops kept at a directory, of cells of sl.LEAST shops or more, and how many of each source gave nothing. With also, a directory of the same shops, what that keeps of them stands beside, and all shops of a marketplace are a cell too."""
    shops_, none, cells = defaultdict(list), defaultdict(int), {}
    for path in sorted(at.glob("*/*.npz")):
        with np.load(path) as f:
            if "none" in f.files:
                none[path.parent.name] += 1
            elif "again" in f.files:
                some = {k: f[k] for k in f.files} | (kept(also / path.relative_to(at), None) if also else {})
                for group in (ss.group_of(int(f["again"])), *([ALL] if also and path.parent.name in sl.SETS else [])):
                    shops_[path.parent.name, group].append(some)
    for cell in itertools.product((*FULL, *sl.SETS), (*CELLS, ALL)):
        if len(some := shops_[cell]) >= sl.LEAST:
            cells[cell] = {k: np.stack([x[k] for x in some]) for k in some[0] if some[0][k].ndim and all(k in x for x in some)}, None
    return cells, none


def table(work, out, protocol):
    small_, none = small_cells(work / "small")
    cells = {(source, WHOLE): of_customers(work, source) for source in FULL} | small_
    text, ahead = [], defaultdict(list)
    pairs = {cell: [r + more for r in RIVALS for more in ("", ADDED) if r + more in cells[cell][0]] for cell in cells}
    for count in COUNTS:
        compared = sum(map(len, pairs.values()))
        text += [f"## {NAMES[count]}", "", f"The upper end that leaves out {sl.LUCK / compared:.2%} of the draws decides, for {compared} changes.", "",
                 "| orders of | who bought an own item again | shops | requests | recserve | " + " | ".join(f"{r}{more} | recserve over it" for r in RIVALS for more in ("", ADDED)) + " | " + " | ".join(BESIDE) + " |", "|---|---|" + "---:|" * 3 + "---:|---|" * 4 + "---:|" * len(BESIDE)]
        for cell, names in pairs.items():
            lists, users = cells[cell]
            beside = [n for n in BESIDE if count != "new" or n == "best sellers"]
            mean, drawn = drawn_of(cells[cell], count, [*names, *beside])
            row = {}
            for k, name in enumerate(names, 1):
                change, some = mean[0] / mean[k] - 1, drawn[:, 0] / np.maximum(drawn[:, k], 1e-9) - 1
                less = bool(np.percentile(some, 100 * (1 - sl.LUCK / compared)) < 0 and change <= -LEAST[count])
                row[name] = f"{mean[k]:.4f} | " + "**" * less + oa.span((change, *np.percentile(some, [2.5, 97.5]))) + "**" * less
                if less:
                    ahead[count].append(f"{cell[0]}, {cell[1]}: {name}, {change:+.1%}")
            tail, large = dict(zip(beside, mean[len(names) + 1 :])), users is not None
            shops_in, asked = (len(FULL[cell[0]]), len(users)) if large else (len(lists["recserve"]), lists["recserve"][:, 4].sum())
            text.append(f"| {cell[0]} | {cell[1]} | {shops_in:,} | {asked:,} | {mean[0]:.4f} | " + " | ".join(row.get(r + more, " | ") for r in RIVALS for more in ("", ADDED)) + " | " + " | ".join(f"{tail[n]:.4f}" if n in tail else "" for n in BESIDE) + " |")
        text += ["", "Fewer for certain: " + ("; ".join(ahead[count]) if ahead[count] else "in no cell") + ".", ""]
    took = ["| shop, judged period | count | " + " | ".join(METHODS) + " |", "|---|---|" + "---|" * len(METHODS)]
    for _, name, at in periods():
        with np.load(work / "full" / f"{name}-{at}-rivals.npz") as f:
            some = json.loads(str(f["settings"]))["took"]
        took += [f"| {name}, {at + 1} | {NAMES[count]} | " + " | ".join(", ".join(f"{part} {v}" for part, v in zip(METHODS[m][0]._fields, some[m][count])) for m in METHODS) + " |" for count in COUNTS]
    given = one_setting(work)
    took += [f"| small shops of {source or 'the marketplaces'} | {NAMES[count]} | | " + " | ".join(", ".join(f"{part} {v}" for part, v in given[source][m][count]._asdict().items()) for m in RIVALS) + " |" for source in given for count in COUNTS]
    holds = not ahead["all"] and not ahead["new"]
    sh.write(out, ["# recserve beside TIFU-KNN and UP-CF", "", f"`baskets.py table` at {sh.head()}, by the rule of docs/DECISIONS.md, D382, which was pushed at {protocol} before anything was counted. Right items of ten, or of five, for each customer who came back; recserve is 0.7.0. 95% intervals over {sh.RESAMPLES:,} draws of the customers of a large shop and of the shops of a small cell. In bold: recserve finds fewer for certain. All of these days had been read before. recserve is here without the rule of seven customers (D420, D422), which came into 0.7.0 later, so ten of any kind and ten new ones differ somewhat from what the released 0.7.0 finds.", "",
                   f"**By the rule recserve {'holds' if holds else 'does not hold'}.**", "", *text, "## The settings that the 28 days before chose", "", *took, "", "Small shops that the split refused, or where nobody came back, or that the source has too few customers for: " + ", ".join(f"{n} of {k}" for k, n in none.items()) + "."])


COUNTED = {COLUMN: "new", CANDIDATES: "new", LIST: "new", WEIGHT: "all"}  # in what a way has to gain


def ways_table(work, out):
    """Each way over today's in the 28 days before the judged ones, and what the rule says of it."""
    cells = {}
    for source in FULL:
        found, users = defaultdict(list), []
        for _, name, at in (x for x in periods() if x[0] == source):
            with np.load(work / "ways" / "full" / f"{name}-{at}.npz") as f:
                for w in f.files:
                    if w != "users":
                        found["recserve" if w == p.TODAY else w].append(f[w])
                users.append(np.char.add(f"{name} ", f["users"]))
        cells[source, WHOLE] = {w: np.concatenate(x) for w, x in found.items()}, np.concatenate(users)
    small_, none = small_cells(work / "ways")
    cells |= {cell: ({"recserve" if w == p.TODAY else w: y for w, y in x.items()}, None) for cell, (x, _) in small_.items()}
    text, why = [], defaultdict(list)
    pairs = {(cell, w): ("new", "all") for cell, (x, _) in cells.items() for w in COUNTED if w in x and (w != LIST or (x[w] != x["recserve"]).any())}
    compared = 2 * len(pairs)
    for w in COUNTED:
        text += [f"## {w}", "", "| orders of | who bought an own item again | today, new | the way, new | over today | today, all | the way, all | over today |", "|---|---|" + "---:|---:|---|" * 2]
        means = []
        for cell in (c for c, v in pairs if v == w):
            row = []
            for count in pairs[cell, w]:
                mean, drawn = drawn_of(cells[cell], count, [w])
                change, some = mean[1] / mean[0] - 1, drawn[:, 1] / np.maximum(drawn[:, 0], 1e-9) - 1
                less = bool(np.percentile(some, 100 * (1 - sl.LUCK / compared)) < 0 and change <= -LEAST[count])
                row.append(f"{mean[0]:.4f} | {mean[1]:.4f} | " + "**" * less + oa.span((change, *np.percentile(some, [2.5, 97.5]))) + "**" * less)
                if less:
                    why[w].append(f"{cell[0]}, {cell[1]}, {NAMES[count]}: {change:+.1%}")
                if count == COUNTED[w] and (w == LIST or cell[1] == WHOLE):
                    means.append((change, some))
            text.append(f"| {cell[0]} | {cell[1]} | " + " | ".join(row) + " |")
        if not means:
            text += ["", "It acts in no cell.", ""]
            continue
        change, some = np.mean([x for x, _ in means]), np.mean([y for _, y in means], 0)
        gain = change, *np.percentile(some, [2.5, 97.5])
        if change < .01 or gain[1] <= 0:
            why[w].append(f"the mean gain is {oa.span(gain)}")
        text += ["", f"The mean of {'these cells' if w == LIST else 'the large sources'}, {NAMES[COUNTED[w]]}: {oa.span(gain)}. " + ("**It passes**, but for its cost." if not why[w] else f"**It is out:** {'; '.join(why[w])}."), ""]
    given, method = one_setting(work), theirs_first(work)
    sh.write(out, ["# What of theirs could go into recserve, in the 28 days before the judged ones", "", f"`baskets.py ways-table` at {sh.head()}, by the third point of the rule of docs/DECISIONS.md, D382. The neighbours are {method}'s, which finds more new items in these days, by the setting that the other large sources take. Right items of ten, over today's 0.7.0 on the same days. An upper end that leaves out {sl.LUCK / compared:.2%} of the draws decides, for {compared} changes.", "",
                   "**Today's lists and the ways are both without the rule of seven customers (D420, D422),** so a gain here is one without it. A neighbours' score is made of what single other customers bought, and some of it would have to pass that rule first: the items by which a customer finds neighbours, since one that few have finds just those few, and the purchases of the neighbours that make an item's score. The rule for items alone does not close this. A customer whose items are all common can still have one neighbour far nearer than all others, and then the score names what that one bought. So a score would need a least number of neighbours behind each item too, and none of that is counted here.", "", *text,
                   "The settings: " + "; ".join(f"{source or 'the marketplaces'}, {NAMES[count]}, " + ", ".join(f"{k} {v}" for k, v in given[source][method][count]._asdict().items()) for source in given for count in ("new", "all")) + "."])


def shelf_table(work, out, protocol):
    """D383's choice and its rule."""
    sums = {source: np.zeros(len(ORDERS) + 1) for source in (*FULL, *sl.SETS)}  # in the 28 days before a source's first judged ones: the right items by each of ORDERS, and the customers
    for source, name, at in periods():
        if at == 0:
            x = kept(work / "shelf/full" / f"{name}-0.npz", None)[f"before {SEVEN}"]
            sums[source] += np.append(x.sum(0), len(x))
    for source in sl.SETS:
        for path in sorted((work / "shelf" / source).glob("*.npz")):
            sums[source] += kept(path, None).get(f"before {SEVEN}", 0)
    mean = {source: x[:-1] / x[-1] for source, x in sums.items()}
    gains = {source: x / x[0] - 1 for source, x in mean.items()}
    pair = {source: 2 + int(np.argmax(np.mean([gains[o][2:] for o in gains if o != source], 0))) for source in (*gains, None)}
    a, b = np.mean([x[1] for x in gains.values()]), np.mean([x[pair[source]] for source, x in gains.items()])
    taken = "b" if b - a >= .01 else "a"

    def pair_of(source):
        half, power = ORDERS[pair[source]]
        return f"{'never' if half == np.inf else f'{half} days'}, {power:g}"
    text = ["## The choice, in the 28 days before the first judged ones", "", "| source | requests | today | (a) | over today | (b)'s h and p, by the other six | (b) | over today |", "|---|---:|---:|---:|---|---|---:|---|"]
    text += [f"| {source} | {sums[source][-1]:,.0f} | {x[0]:.4f} | {x[1]:.4f} | {gains[source][1]:+.1%} | {pair_of(source)} | {x[pair[source]]:.4f} | {gains[source][pair[source]]:+.1%} |" for source, x in mean.items()]
    text += ["", f"The mean gain is {a:+.2%} by (a) and {b:+.2%} by (b), so **({taken}) is taken**.", ""]

    def dressed(lists, x, source):
        """lists with those of the shelf, the one taken as recserve's."""
        def own(right):
            y = lists["recserve"].astype(float)
            y[:, COUNTS["own"]] = right[:, None]
            return y
        by = {"a": 1, "b": pair[source]}
        assert (x[SEVEN][:, 0] == lists["recserve"][:, COUNTS["own"]].sum(1)).all(), "today's shelf is another one"
        return {k: v for k, v in lists.items() if k.startswith(RIVALS)} | {"recserve": own(x[SEVEN][:, by[taken]]), "today": own(x[SEVEN][:, 0]), "every": own(x[0][:, by[taken]]), "other": own(x[SEVEN][:, by["ab".replace(taken, "")]])}
    cells = {}
    for source in FULL:
        lists, users = of_customers(work, source)
        some = [kept(work / "shelf/full" / f"{name}-{at}.npz", None) for s, name, at in periods() if s == source]
        assert len(users) == sum(len(x["judged users"]) for x in some) and all(u.endswith(f" {v}") for u, v in zip(users.tolist(), itertools.chain(*(x["judged users"].tolist() for x in some))))
        cells[source, WHOLE] = dressed(lists, {least: np.concatenate([x[f"judged {least}"] for x in some]) for least in (SEVEN, 0)}, source), users
    for (source, group), (x, _) in small_cells(work / "small", work / "shelf")[0].items():
        assert (x[f"judged {SEVEN}"][:, -1] == x["recserve"][:, 4]).all()
        cells[source, group] = dressed(x, {least: x[f"judged {least}"][:, :-1] for least in (SEVEN, 0)}, source), None
    compared, fewer, means, rows = sum(group != ALL for _, group in cells), [], [], []
    for (source, group), cell in cells.items():
        names = ["today", "every", "other", *(r + more for r in RIVALS for more in ("", ADDED) if r + more in cell[0])]
        found, drawn = drawn_of(cell, "own", names)
        over = {name: (found[0] / found[k] - 1, drawn[:, 0] / np.maximum(drawn[:, k], 1e-9) - 1) for k, name in enumerate(names, 1)}
        change, some = over["today"]
        less = group != ALL and bool(np.percentile(some, 100 * (1 - sl.LUCK / compared)) < 0 and change <= -LEAST["own"])
        if less:
            fewer.append(f"{source}, {group}: {change:+.1%}")
        if group in (WHOLE, ALL):
            means.append((change, some))
        right, asked = dict(zip(names, found[1:])), len(cell[1]) if cell[1] is not None else int(cell[0]["recserve"][:, 4].sum())
        rows.append(f"| {source} | {group} | {asked:,} | {right['today']:.4f} | {found[0]:.4f} | " + "**" * less + oa.span((change, *np.percentile(some, [2.5, 97.5]))) + "**" * less + f" | {right['every']:.4f} | {right['other']:.4f} | "
                    + " | ".join(f"{right[r]:.4f} | {oa.span((over[r][0], *np.percentile(over[r][1], [2.5, 97.5])))}" if r in right else " | " for r in (r + more for r in RIVALS for more in ("", ADDED))) + " |")
    gain = np.mean([x for x, _ in means]), *np.percentile(np.mean([y for _, y in means], 0), [2.5, 97.5])
    why = [f"the mean gain is {oa.span(gain)}"] * int(gain[0] < .03 or gain[1] <= 0) + fewer
    other = "ab".replace(taken, "")
    text += ["## The judged days", "", f"| orders of | who bought an own item again | requests | today | ({taken}) | over today | ({taken}), every item read | ({other}) | " + " | ".join(f"{r}{more} | ({taken}) over it" for r in RIVALS for more in ("", ADDED)) + " |", "|---|---|" + "---:|" * 3 + "---|---:|---:|" + "---:|---|" * 4, *rows, "",
             f"The mean of the seven sources, the five whole shops and all small shops of each marketplace: {oa.span(gain)}. In bold: ({taken}) finds fewer than today for certain, by the upper end that leaves out {sl.LUCK / compared:.2%} of the draws, for {compared} cells. " + ("**It passes**, but for its cost." if not why else f"**It is out:** {'; '.join(why)}."), "",
             f"The pair of (b) that all seven sources take on the days of the choice: {pair_of(None)}. Those of the judged days are of the other six."]
    sh.write(out, ["# The shelf to buy again in another order", "", f"`baskets.py shelf-table` at {sh.head()}, by the rule of docs/DECISIONS.md, D383, which was pushed with this program at {protocol} before anything was counted. Right items among the first five own ones of each customer who came back. Today they go by the times bought, (a) by the score of `\"own\":\"auto\"`, and (b) by the purchases that fade × the share bought again × (1 + the lines of 14 days) to a power. Both read an item only if {SEVEN} customers stand behind it. 95% intervals over {sh.RESAMPLES:,} draws of the customers of a large shop and of the small shops of a cell. All of these days had been read before.", "", *text])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="recserve beside TIFU-KNN and UP-CF.")
    sub = a.add_subparsers(dest="step", required=True)
    for step, names in {"published": ("dir", "out"), "lines": ("data", "work"), "full": ("work",), "small": ("work", "market"), "ways": ("work", "market"), "shelf": ("work", "market"), "table": ("work", "out"), "ways-table": ("work", "out"), "shelf-table": ("work", "out")}.items():
        s = sub.add_parser(step)
        for name in names:
            s.add_argument(name, type=pathlib.Path)
        if step in ("full", "small", "ways", "shelf"):
            s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step in ("table", "shelf-table"):
            s.add_argument("--registered", required=True, metavar="COMMIT")
    a = a.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "published":
        published(a.dir, a.out)
    if a.step == "lines":
        lines(a.data, a.work)
    if a.step == "full":
        full(a.work, a.jobs)
    if a.step == "small":
        small_ones(a.work, a.market, a.jobs)
    if a.step == "ways":
        ways_everywhere(a.work, a.market, a.jobs)
    if a.step == "ways-table":
        ways_table(a.work, a.out)
    if a.step == "table":
        table(a.work, a.out, again.registered(a.registered))
    if a.step == "shelf":
        shelf_everywhere(a.work, a.market, a.jobs)
    if a.step == "shelf-table":
        shelf_table(a.work, a.out, again.registered(a.registered))
