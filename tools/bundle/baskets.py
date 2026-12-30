"""recserve beside the open methods for shops whose customers buy again: TIFU-KNN
(Hu et al., SIGIR 2020) and UP-CF (Faggioli et al., UMAP 2020), both written
from the papers (docs/DECISIONS.md, D380 ff.).

usage: baskets.py published DIR OUT
       baskets.py lines DATA WORK
       baskets.py full WORK [--jobs N]
       baskets.py small WORK MARKET [--jobs N]
       baskets.py table WORK OUT --registered COMMIT

published counts both on the authors' own split of Ta-Feng, in DIR, the
directory data of their repository, beside the figures that they printed.

The others are D382's. lines downloads the orders of the large shops into DATA
and keeps them in WORK. full asks 0.7.0, the rivals and the simple lists for the
customers of the large shops, and small for those of small shops, cut from them
and, in MARKET, by small_lists.py cut. table applies the rule. It runs only if
COMMIT is on origin and holds this program as it stands here. The same command
goes on after a stop. No row of DATA, WORK or MARKET enters the repository, and
OUT must not exist.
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


class Period:
    """The orders of a shop in the three years before T, and the customers among them who buy in the 28 days from T, all or so many drawn. What a customer buys on one day is one order."""

    def __init__(self, rows, T, most=None):
        rows = [r for r in rows if T - ba.EXPORT <= r[2] < T + SPAN]
        self.rows, self.T, self.asked = rows, T, ol.Asked(rows, T)
        self.users = self.asked.users
        if most and len(self.users) > most:
            self.users = sorted(np.random.default_rng(sh.SEED).choice(self.users, most, replace=False).tolist())
        who, what, when = zip(*(r for r in rows if r[2] < T))
        (names, of), (self.items, item), day = np.unique(who, return_inverse=True), np.unique(what, return_inverse=True), np.array(when) // fresh.DAY
        orders, order = np.unique(of * (day.max() + 1) + day, return_inverse=True)
        first_ = np.searchsorted(orders, np.arange(len(names)) * (day.max() + 1))
        self.orders = Orders(of, order - first_[of], item, len(names), len(self.items))
        self.day, self.of, self.item = day, of, item
        at, code = {u: k for k, u in enumerate(names.tolist())}, {i: k for k, i in enumerate(self.items.tolist())}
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


def ours(rows, T, seed, source):
    """rights for the customers who come back, by the lists of the product: `own` "auto", without own, and `own` 5; and how many teach the ranker, and bought an own item again. The replay is small_lists.py's, held to the builder and the gateway by D352."""
    rows = [r for r in rows if T - ba.EXPORT <= r[2] < T + SPAN]
    before, asked, build.SEED = [r for r in rows if r[2] < T], ol.Asked(rows, T), seed
    b, (general, small) = sc.Shop(before), weights_of(source)
    queries, taught = sl.lessons(b)
    trees = len(queries) >= build.LEAST if len(queries) >= build.FEW else None
    with mock.patch.object(build, "OF_SMALL", small.tolist()):
        score = p.scorer(build.train_ranker(queries, len(sl.FEATURES), trees)[0])
        own = build.own_weights(taught, build.unseen_scores(taught, len(sl.FEATURES), trees), general)
    latest, stranger = {(u, b.ix[i]): t for u, i, t in sorted(before, key=lambda r: r[2])}, b.state.best_sellers(T, sh.W, sh.K)
    lists = [(stranger, stranger, []) for _ in asked.users]
    for r, ids, x, mine, own_x in sl.requests(b, before, asked.users, T):
        marks, last = score(x) if len(ids) else np.zeros(0), -np.array([latest[asked.users[r], i] for i in mine.tolist()], float)
        both, own_marks = np.append(ids, mine), build.own_scores(own, own_x) if own is not None else np.full(len(mine), NONE)
        order = np.lexsort((both, np.append(np.full(len(ids), NONE), last), -np.append(marks, own_marks)))[: sh.K]
        lists[r] = both[order].tolist(), p.ten(marks, ids).tolist(), mine[np.lexsort((mine, last, -own_x[:, sl.TIMES]))][:SHELF].tolist()
    out = np.zeros((len(lists), 4), np.int8)
    for r, (u, (auto, new, shelf)) in enumerate(zip(asked.users, lists)):
        want, had = ({b.ix.get(i) for i in some[u]} for some in (asked.bought, asked.had))
        good = want.intersection(auto)
        out[r] = len(good & had), len(good - had), len(want.intersection(new) - had), len(want.intersection(shelf))
    return asked, out, len(queries), build.own_again(taught)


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
        return {"users": np.array(asked.users), "recserve": right, "teach": teach, "again": again_}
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


def small(a):
    """What every list finds for the own customers of a small shop, summed over them."""
    source, n, k, work, given = a
    path = work / "small" / source / (f"{n}-{k}.npz" if isinstance(n, int) else f"{n.name}.npz")

    def make():
        if isinstance(n, int):
            name = FULL[source][k % len(FULL[source])]
            shop = ss.shop_of(name, n, k, work, kept_case)
            if shop is None:
                return {"none": True}
            _, T, export, who = shop
        else:
            T, export, who = sl.c.given(n)
        if ss.known_customers(export) < build.GOLDEN_CASES or "inside" not in who:
            return {"none": True}
        rows = who["inside"][1]
        asked, right, teach, again_ = ours(rows, T, k + 1, source)
        now, others, *_ = rivals(rows, T, given[source if source in given else None])
        assert now.users == asked.users
        lists = {"recserve": right} | others | simple(rows, T)
        return {name: np.append(x.sum(0, dtype=int), len(x)) for name, x in lists.items()} | {"teach": teach, "again": again_, "customers": len({u for u, *_ in export}), "orders": len({(u, t) for u, _, t in export})}
    kept(path, make)


def small_ones(work, market, jobs):
    given = one_setting(work)
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(small, [(*shop, work, given) for shop in small_shops_(work, market)], chunksize=5))


# The table


LEAST = {"all": .01, "new": .02, "own": .01}  # from what size on fewer for certain counts
RIVALS = ("TIFU-KNN", "UP-CF")
BESIDE = ("GP-TopFreq", "list a", "list c", "best sellers")  # in no rule
NAMES = {"all": "ten of any kind", "new": "ten new ones", "own": "the first five own ones"}
CELLS = tuple(ss.group_of(lo) for lo, _ in ss.GROUPS if lo)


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


def table(work, out, protocol):
    cells = {(source, "the whole shop"): of_customers(work, source) for source in FULL}
    shops_, none = defaultdict(list), defaultdict(int)
    for path in sorted((work / "small").glob("*/*.npz")):
        with np.load(path) as f:
            if "none" in f.files:
                none[path.parent.name] += 1
            else:
                shops_[path.parent.name, ss.group_of(int(f["again"]))].append({k: f[k] for k in f.files})
    for source in (*FULL, *sl.SETS):
        for group in CELLS:
            if len(some := shops_[source, group]) >= sl.LEAST:
                cells[source, group] = {k: np.stack([x[k] for x in some]) for k in some[0] if some[0][k].ndim}, None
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
    sh.write(out, ["# recserve beside TIFU-KNN and UP-CF", "", f"`baskets.py table` at {sh.head()}, by the rule of docs/DECISIONS.md, D382, which was pushed at {protocol} before anything was counted. Right items of ten, or of five, for each customer who came back; recserve is 0.7.0. 95% intervals over {sh.RESAMPLES:,} draws of the customers of a large shop and of the shops of a small cell. In bold: recserve finds fewer for certain. All of these days had been read before.", "",
                   f"**By the rule recserve {'holds' if holds else 'does not hold'}.**", "", *text, "## The settings that the 28 days before chose", "", *took, "", "Small shops that the split refused, or where nobody came back, or that the source has too few customers for: " + ", ".join(f"{n} of {k}" for k, n in none.items()) + "."])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="recserve beside TIFU-KNN and UP-CF.")
    sub = a.add_subparsers(dest="step", required=True)
    for step, names in {"published": ("dir", "out"), "lines": ("data", "work"), "full": ("work",), "small": ("work", "market"), "table": ("work", "out")}.items():
        s = sub.add_parser(step)
        for name in names:
            s.add_argument(name, type=pathlib.Path)
        if step in ("full", "small"):
            s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step == "table":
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
    if a.step == "table":
        table(a.work, a.out, again.registered(a.registered))
