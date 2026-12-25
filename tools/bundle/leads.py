"""By how much 64, 0.01, 40 has to lead on a build's own newest orders before
the build leaves BASELINE_ALS for it (docs/DECISIONS.md, D223).

usage: leads.py WORK OUT

WORK is what the steps of bench-results/rankers/luck-steps.md leave. It holds,
for every bundle and small shop of either half and every draw, the right items
that each customer of the newest orders would be shown on either setting of
ALS, by which a build chooses, and those of every request of the 28 days after
by the ranker of either setting, by which a way is judged. Nothing is taught
here, so this needs no builder that tries two settings. The sums are those of
draws.py, choice.py and als_shops.py at 8c27326, and it ends if a way that
D222's tables have too comes out otherwise. OUT must not exist.
"""

import argparse
import itertools
import math
import os
import pathlib
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import short_histories as sh
import together

import numpy as np


class Way(NamedTuple):
    lead: float  # standard errors by which the other setting has to lead
    least: int  # requests that have to teach the ranker of BASELINE_ALS

    def keeps(self, right, teach):
        """Whether a build leaves BASELINE_ALS, given the right items of each customer of its newest orders on it and on the other setting [customer, setting], and how many requests teach."""
        lead = right[:, 1].astype(int) - right[:, 0]
        return teach >= self.least and lead.sum() > self.lead * math.sqrt((lead**2).sum())

    def code(self):
        return (self.lead > 0) + (self.least > 0)


WAYS = {("any lead" if lead == 0 else f"{lead:g} standard errors") + (f", from {least} requests" if least else ""): Way(lead, least) for lead in (0, .5, 1, 1.5) for least in (0, 30)}
CLASSES = {"1 to 9 teach": (1, 9), "10 to 29 teach": (10, 29), "30 or more teach": (30, math.inf)}
NEAR = .003  # between the gains of two ways: nearer, the one with less code comes first
MEAN, SMALL = "the mean of the seven", "small shops"


# What a way finds


class Bundle(NamedTuple):
    users: np.ndarray  # of each request
    x: np.ndarray  # right items [request, draw, way], BASELINE_ALS always before the WAYS
    teach: int


def load(work, name, stem, half, small):
    both, tail = work / "both", f"-small-{half}" if small else ""
    own = sorted((both / f"own-{half}{'-small' if small else ''}/today" / name).glob(f"{stem}-*.npz"))
    draws, right = [f.stem.removeprefix(f"{stem}-") for f in own], []
    for n in (0, 1):
        with np.load(both / f"{n}{tail}" / "read" / name / f"{stem}.npz") as d:
            users, hit = d["all"], d["hit"]
        x = np.zeros((len(hit), len(draws)))
        x[hit] = np.stack([np.load(both / f"{n}{tail}" / "right/today,-all" / name / f"{stem}-{k}.npz")["right"] for k in draws], 1)
        right.append(x)
    some = [np.load(f) for f in own]
    kept = [[way.keeps(d["right"], int(d["teach"])) for way in WAYS.values()] for d in some]
    return Bundle(users, np.stack([right[0], *(np.where(column, right[1], right[0]) for column in np.array(kept).T)], 2), int(some[0]["teach"]))


def twice(x, users):
    """What an interval over the customers holds already of the variance of a bundle's sum over the draws (D221), for each column of [request, draw, column]."""
    of = np.unique(users, return_inverse=True)[1]
    by = np.zeros((of.max() + 1, *x.shape[1:]))
    np.add.at(by, of, x)
    return by.var(1, ddof=1).sum(0)


def against(bundles):
    """The changes of a data set's columns against the first, and their draws, over the customers and with the luck of the draws once."""
    x, users = np.concatenate([b.x.mean(1) for b in bundles]), np.concatenate([b.users for b in bundles])
    means, apart = sh.resampled(list(x.T), users), [b.x - b.x[:, :, :1] for b in bundles]
    luck = sum((d.sum(0).var(0, ddof=1) - twice(d, b.users)) / d.shape[1] for d, b in zip(apart, bundles))
    noise = np.random.default_rng(sh.SEED).normal(size=means.shape) * np.sqrt(np.maximum(0, luck)) / x[:, 0].sum()
    return x.sum(0) / x[:, 0].sum() - 1, (means - means[:, :1]) / x[:, 0].mean() + noise


def over_shops(sums):
    """The same of small shops [shop, column], over draws of the shops."""
    rng = np.random.default_rng(sh.SEED)
    some = sums[rng.integers(0, len(sums), (sh.RESAMPLES, len(sums)))].sum(1)
    return sums.sum(0) / sums[:, 0].sum() - 1, some / some[:, :1] - 1


def together_(by_case):
    """The mean over the data sets of the changes and of their draws, each set's draws in an order of its own."""
    rng = np.random.default_rng(sh.SEED)
    return np.mean([c for c, _ in by_case], 0), np.mean([d[rng.permutation(len(d))] for _, d in by_case], 0)


def of_set(a):
    """A data set's changes and their draws, and of its small shops how many requests teach and what each column finds."""
    work, name, half = a
    stems = {small: sorted(f.stem for f in (work / "both" / (f"1-small-{half}" if small else "1") / "read" / name).glob("*.npz")) for small in (False, True)}
    seeds = ("1-",) if half == 0 else ("1-", "2-", "3-")  # of ALS, and every other bundle from the first or from the second
    some = [load(work, name, stem, half, False) for stem in stems[False] if stem.startswith(seeds) and int(stem.split("-")[1]) % 2 == half]
    shops = [load(work, name, stem, half, True) for stem in stems[True]]
    return against(some), np.array([s.teach for s in shops]), np.array([s.x.mean(1).sum(0) for s in shops])


def columns(work, half):
    """{column of the table: (changes, their draws)}, by way with BASELINE_ALS always before them."""
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = list(ex.map(of_set, [(work, name, half) for name in together.CASES]))
    out = {MEAN: together_([c for c, *_ in by]), SMALL: together_([over_shops(sums) for *_, sums in by])} | {name: c for name, (c, *_) in zip(together.CASES, by)}
    for title, (lo, hi) in CLASSES.items():
        some = [s for _, teach, sums in by for s in [sums[(teach >= lo) & (teach <= hi)]] if len(s) > 2 and s[:, 0].sum()]
        out[title] = together_([over_shops(s) for s in some]) if some else None
    return out


# The rule


def ends(draws):
    return np.percentile(draws, [2.5, 97.5], axis=0).T


def lost(column, j):
    return ends(column[1])[j][1] < 0


def listed(gain, out):
    """D223's list: again and again, of the ways that are left those NEAR the one that gains most, and of these the one with the least code, of equals the one that gains more."""
    left, order = [way for way in gain if not out[way]], []
    while left:
        near = [way for way in left if gain[way] >= max(gain[w] for w in left) - NEAR]
        order.append(min(near, key=lambda way: (WAYS[way].code(), -gain[way])))
        left.remove(order[-1])
    return order


SAME = {"any lead": "today", "any lead, from 30 requests": "from 30 requests", "1 standard errors": "a lead of 1 standard errors"}  # D222's names
TABLES = {0: "choice-choosing.md", 1: "choice-counted.md"}


def misses(table, by):
    """Where the ways that a table of D222 has too come out otherwise: another change against BASELINE_ALS always, or an end of its interval more than 0.2 points away, which its draws of the luck may move."""
    large, small = table.split("## The same intervals without")[1].splitlines(), table.split("## Against a build that always")[1].splitlines()
    out = []
    for way, name in SAME.items():
        cells = next(line for line in large if line.startswith(f"| {name}, against `BASELINE_ALS` always |")).split("|")[2:-1]
        cells = dict(zip([MEAN, *together.CASES], cells, strict=True)) | {SMALL: next(line for line in small if line.startswith(f"| {name} |")).split("|")[3]}
        j = 1 + list(WAYS).index(way)
        for column, text in cells.items():
            change, low, high = (float(x) for x in re.findall(r"([+-][\d.]+)%", text))
            ours = [round(100 * x, 1) for x in (by[column][0][j], *ends(by[column][1])[j])]
            if ours[0] != change or max(abs(ours[1] - low), abs(ours[2] - high)) > .2 + 1e-9:
                out.append(f"{way}, {column}: {ours} where D222 has {[change, low, high]}")
    return out


def table(by):
    def cell(column, j):
        if not column:
            return ""
        text = "{:+.1%} ({:+.1%} to {:+.1%})".format(column[0][j], *ends(column[1])[j])
        return f"**{text}**" if lost(column, j) else text
    return ["| | " + " | ".join(by) + " |", "|---|" + "---|" * len(by), *(f"| {way} | " + " | ".join(cell(column, j) for column in by.values()) + " |" for j, way in enumerate(WAYS, 1))]


def main(work, out):
    halves = {half: columns(work, half) for half in (0, 1)}
    if wrong := list(itertools.chain(*(misses((sh.ROOT / "bench-results/als" / TABLES[half]).read_text(), by) for half, by in halves.items()))):
        sys.exit("\n".join(wrong))
    judged = [MEAN, SMALL, *together.CASES]
    gain = {way: np.mean([by[MEAN][0][j] for by in halves.values()]) for j, way in enumerate(WAYS, 1)}
    gone = {way: [f"{column}, half {half}" for half, by in halves.items() for column in judged if lost(by[column], j)] for j, way in enumerate(WAYS, 1)}
    order = listed(gain, gone)
    sh.write(out, ["# By how much the other setting of ALS has to lead", "", f"`leads.py` at {sh.head()}: a build keeps 64, 0.01, 40 in place of `BASELINE_ALS` if it shows the customers of its newest orders more right items by more than so many standard errors, and, where it says so, if 30 requests at least teach the ranker of `BASELINE_ALS`. The change of the right items of ten in the 28 days after against a build that always keeps `BASELINE_ALS`, without `own`, a mean over the draws of the choice and of the ranker. "
                   f"The 95% intervals are over {sh.RESAMPLES:,} draws of the customers and hold the luck of the draws once (D221), those of small shops over the shops. The means give each data set the same weight. In bold where the interval lies wholly below 0.", "",
                   "**These figures flatter the ways.** Both halves had been read before, and the lead of one standard error was read off them (D222). And eight ways are set against each other here, so the best of them owes a part of its place to chance.", "",
                   "Lists with `own` \"auto\" are not here: of the 28 days WORK holds what the new items' ranker reads, and not the customers' own items.", "",
                   "## Half 0: every other bundle from the first, seed 1 of ALS", "", *table(halves[0]), "", "## Half 1: the other bundles, seeds 1 to 3 of ALS", "", *table(halves[1]), "",
                   "## What D223's rule makes of it", "", "| | the mean of the seven, a mean over the halves | an interval lies wholly below 0 at |", "|---|---:|---|", *(f"| {way} | {gain[way]:+.2%} | {'; '.join(gone[way])} |" for way in WAYS), "",
                   f"The list, the first one first: {'; '.join(f'**{way}**' for way in order) or '**none**'}."])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="By how much the other setting of ALS has to lead before a build leaves BASELINE_ALS for it (D223).")
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    main(a.work.resolve(), a.out)
