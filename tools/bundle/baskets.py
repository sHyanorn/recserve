"""recserve beside the open methods for shops whose customers buy again: TIFU-KNN
(Hu et al., SIGIR 2020) and UP-CF (Faggioli et al., UMAP 2020), both written
from the papers (docs/DECISIONS.md, D380 ff.).

usage: baskets.py published DIR OUT

published counts both on the authors' own split of Ta-Feng, in DIR, the
directory data of their repository, beside the figures that they printed. None
of its rows enters the repository. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import itertools
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import short_histories as sh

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
    """The places of the most highest scores above 0 of each row, the highest first, of equals the first, and -1 where there are fewer."""
    some = np.sort(np.argpartition(-scores, most - 1, 1)[:, :most], 1)
    least = np.take_along_axis(scores, some, 1).min(1)
    for r in np.flatnonzero((scores == least[:, None]).sum(1) > (np.take_along_axis(scores, some, 1) == least[:, None]).sum(1)):  # equals at the border, of which argpartition keeps any
        some[r] = np.sort(np.lexsort((np.arange(scores.shape[1]), -scores[r]))[:most])
    order = np.argsort(-np.take_along_axis(scores, some, 1), 1, kind="stable")
    some = np.take_along_axis(some, order, 1)
    return np.where(np.take_along_axis(scores, some, 1) > 0, some, -1)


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
            shown[s][at] = first(scores, max(KS))
        return {s: measured(x, [wanted[u] for u in asked]) for s, x in shown.items()}
    out = dict(zip(PRINTED, each(by_tifu, test, [TABLE_3, TABLE_3._replace(worded=True), TABLE_3._replace(alpha=0), TABLE_3._replace(alpha=1)]).values()))
    found = each(by_upcf, valid, LI)
    setting = max(LI, key=lambda s: found[s][0])
    out["UP-CF"], = each(by_upcf, test, [setting]).values()
    times = o.matrix(np.ones(len(o.of)))
    sold = np.asarray(times[train].sum(0)).ravel()
    sold, mine = sold / (sold.max() + 1), times[test].toarray()
    for name, scores in (("what each bought most", mine), ("the same, then what sold most", np.where(mine > 0, mine, sold)), ("what sold most", np.tile(sold, (len(test), 1)))):
        out[name] = measured(first(scores, max(KS)), [wanted[u] for u in test])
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


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="recserve beside TIFU-KNN and UP-CF.")
    sub = a.add_subparsers(dest="step", required=True)
    s = sub.add_parser("published")
    s.add_argument("dir", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    a = a.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    published(a.dir, a.out)
