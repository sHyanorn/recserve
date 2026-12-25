"""By how much 64, 0.01, 40 has to lead on a build's own newest orders before
the build leaves BASELINE_ALS for it (docs/DECISIONS.md, D223).

usage: leads.py WORK OUT [--seen | --beside | --rows]

WORK is what the steps of bench-results/rankers/luck-steps.md leave. It holds,
for every bundle and small shop of either half and every draw, the right items
that each customer of the newest orders would be shown on either setting of
ALS, by which a build chooses, and those of every request of the 28 days after
by the ranker of either setting, by which a way is judged. Nothing is taught
here, so this needs no builder that tries two settings. The sums are those of
draws.py, choice.py and als_shops.py at 8c27326, and it ends if a way that
D222's tables have too comes out otherwise. With --seen it says how far a
lead moves with the luck of a build, and how often the other setting finds more
in the 28 days after, by the lead that a build saw. With --beside it counts the
ways of BESIDE and LUCKS, which the rule does not judge. With --rows OUT is a TSV with a
line for each bundle and small shop, of counts alone. OUT must not exist.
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
    errors: float = 0  # standard errors, over the customers, that the lead has to be above
    share: float = 0  # part of the right items on BASELINE_ALS that the lead has to reach
    least: int = 0  # requests that have to teach the ranker of BASELINE_ALS
    luck: float = 0  # part of the right items on BASELINE_ALS that a lead moves by chance from build to build, which the standard error has too
    draws: int = 1  # of the choice, whose mean lead decides

    def keeps(self, saw, teach):
        """Whether a build leaves BASELINE_ALS in each draw of its choice, given what it saw in each [draw, seen] and how many requests teach. A mean is over a draw and those next to it, the first coming after the last."""
        lead, default, error = np.mean([np.roll(saw, -k, 0) for k in range(self.draws)], 0).T
        return (teach >= self.least) & (lead > self.errors * np.hypot(error, self.luck * default)) & (lead >= self.share * default)

    def code(self):
        return (self.errors > 0) + (self.share > 0) + (self.least > 0)


def seen(right):
    """The lead of the other setting, the right items on BASELINE_ALS, and the standard error of the lead over the customers."""
    lead = right[:, 1].astype(int) - right[:, 0]
    return lead.sum(), right[:, 0].sum(dtype=int), math.sqrt((lead**2).sum())


LEADS = {"any lead": Way(), **{f"{c} standard errors": Way(errors=c) for c in (1, 2, 3)}, **{f"{p}%": Way(share=p / 100) for p in (2, 3, 5)}, "2 standard errors and 3%": Way(2, .03)}
WAYS = {name + (f", from {least} requests" if least else ""): way._replace(least=least) for name, way in LEADS.items() for least in (0, 30)}
BESIDE = {**{f"{c} standard errors with a luck of 1.4%": Way(errors=c, luck=.014) for c in (1, 2)}, **{f"{p}% by the mean of three draws": Way(share=p / 100, draws=3) for p in (2, 3)}}
LUCKS = {f"1 standard errors with a luck of {100 * luck:g}%" + (f", from {least} requests" if least else ""): Way(1, 0, least, luck) for luck in (.014, .02, .025, .03) for least in (0, 30) if luck > .014 or least}
CLASSES = {"1 to 9 teach": (1, 9), "10 to 29 teach": (10, 29), "30 or more teach": (30, math.inf)}
NEAR = .003  # between the gains of two ways: nearer, the one with less code comes first
MEAN, SMALL = "the mean of the seven", "small shops"


# What a way finds


class Bundle(NamedTuple):
    users: np.ndarray  # of each request
    x: np.ndarray  # right items [request, draw, way], BASELINE_ALS always before the ways
    teach: int
    seen: np.ndarray = None  # what the build saw [draw, seen]
    found: np.ndarray = None  # the right items of the 28 days on either setting, a mean over the draws


def load(work, name, stem, half, small, ways):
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
    saw, teach = np.array([seen(d["right"]) for d in some], float), int(some[0]["teach"])
    return Bundle(users, np.stack([right[0], *(np.where(way.keeps(saw, teach), right[1], right[0]) for way in ways.values())], 2), teach, saw, np.array([x.sum() / len(draws) for x in right]))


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


def bundles(work, name, half, ways=WAYS):
    """The bundles of a data set's half and its small shops, by name."""
    stems = {small: sorted(f.stem for f in (work / "both" / (f"1-small-{half}" if small else "1") / "read" / name).glob("*.npz")) for small in (False, True)}
    seeds = ("1-",) if half == 0 else ("1-", "2-", "3-")  # of ALS, and every other bundle from the first or from the second
    return {stem: load(work, name, stem, half, False, ways) for stem in stems[False] if stem.startswith(seeds) and int(stem.split("-")[1]) % 2 == half}, {stem: load(work, name, stem, half, True, ways) for stem in stems[True]}


def of_set(a):
    """A data set's changes and their draws, and of its small shops how many requests teach and what each column finds."""
    some, shops = bundles(*a)
    return against(list(some.values())), np.array([s.teach for s in shops.values()]), np.array([s.x.mean(1).sum(0) for s in shops.values()])


def columns(work, half, ways=WAYS):
    """{column of the table: (changes, their draws)}, by way with BASELINE_ALS always before them."""
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = list(ex.map(of_set, [(work, name, half, ways) for name in together.CASES]))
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


SAME = {"any lead": "today", "any lead, from 30 requests": "from 30 requests", **{f"{c} standard errors": f"a lead of {c} standard errors" for c in (1, 2)}}  # D222's names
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


def table(by, ways=WAYS):
    def cell(column, j):
        if not column:
            return ""
        text = "{:+.1%} ({:+.1%} to {:+.1%})".format(column[0][j], *ends(column[1])[j])
        return f"**{text}**" if lost(column, j) else text
    return ["| | " + " | ".join(by) + " |", "|---|" + "---|" * len(by), *(f"| {way} | " + " | ".join(cell(column, j) for column in by.values()) + " |" for j, way in enumerate(ways, 1))]


def beside(work, out):
    """The ways that no rule judges."""
    halves = {half: [(columns(work, half, ways), ways) for ways in (BESIDE, LUCKS)] for half in (0, 1)}
    sh.write(out, ["# More ways to ask for a lead", "", f"`leads.py --beside` at {sh.head()}: as [the table of D223's list](leads-wider.md), of ways that its rule does not judge. They were added after that table had been read.", "",
                   "- With a luck of 1.4%, and so on: the standard error is the root of the square of that over the customers and of the square of 1.4% of the right items on `BASELINE_ALS`. 1.4% is the standard deviation of the lead between X5's three builds, and at the seven data sets here it is 2.3% to 5.9% ([table](lead-seen.md)). The other values are there for a study that has yet to measure the one it takes (pm-rs-a10).",
                   "- By the mean of three draws: a build repeats its choice with three draws on the same vectors, and their mean lead decides. Where three draws are at hand they all follow the one decision, so **the intervals do not hold the luck of that decision and are too narrow**. `electronics` has 8 draws and `cosmetics` 24, and there each draw goes with the two after it.", "",
                   *itertools.chain(*(["## Half " + title, "", *table(*halves[half][0]), *table(*halves[half][1])[2:], ""] for half, title in ((0, "0: every other bundle from the first, seed 1 of ALS"), (1, "1: the other bundles, seeds 1 to 3 of ALS")))),
                   "The mean of the seven, a mean over the halves: " + "; ".join(f"{way} {np.mean([some[k][0][MEAN][0][j] for some in halves.values()]):+.2%}" for k, ways in enumerate((BESIDE, LUCKS)) for j, way in enumerate(ways, 1)) + "."])


def main(work, out):
    halves = {half: columns(work, half) for half in (0, 1)}
    if wrong := list(itertools.chain(*(misses((sh.ROOT / "bench-results/als" / TABLES[half]).read_text(), by) for half, by in halves.items()))):
        sys.exit("\n".join(wrong))
    judged = [MEAN, SMALL, *together.CASES]
    gain = {way: np.mean([by[MEAN][0][j] for by in halves.values()]) for j, way in enumerate(WAYS, 1)}
    gone = {way: [f"{column}, half {half}" for half, by in halves.items() for column in judged if lost(by[column], j)] for j, way in enumerate(WAYS, 1)}
    order = listed(gain, gone)
    nearest = {way: min((ends(by[column][1])[j][1], f"{column}, half {half}") for half, by in halves.items() for column in judged) for j, way in enumerate(WAYS, 1)}
    sh.write(out, ["# By how much the other setting of ALS has to lead", "", f"`leads.py` at {sh.head()}: a build keeps 64, 0.01, 40 in place of `BASELINE_ALS` if it shows the customers of its newest orders more right items: by more than so many standard errors over these customers, by so many percent at least of what `BASELINE_ALS` shows them, or by both; and, where it says so, if 30 requests at least teach the ranker of `BASELINE_ALS`. The change of the right items of ten in the 28 days after against a build that always keeps `BASELINE_ALS`, without `own`, a mean over the draws of the choice and of the ranker. "
                   f"The 95% intervals are over {sh.RESAMPLES:,} draws of the customers and hold the luck of the draws once (D221), those of small shops over the shops. The means give each data set the same weight. In bold where the interval lies wholly below 0.", "",
                   f"**These figures flatter the ways.** Both halves had been read before, by D222 and by the first list of D223. And {len(WAYS)} ways are set against each other here, so the best of them owes a part of its place to chance.", "",
                   "Lists with `own` \"auto\" are not here: of the 28 days WORK holds what the new items' ranker reads, and not the customers' own items.", "",
                   "## Half 0: every other bundle from the first, seed 1 of ALS", "", *table(halves[0]), "", "## Half 1: the other bundles, seeds 1 to 3 of ALS", "", *table(halves[1]), "",
                   "## What D223's rule makes of it", "", "| | the mean of the seven, a mean over the halves | an interval lies wholly below 0 at | the lowest upper end of an interval |", "|---|---:|---|---|", *(f"| {way} | {gain[way]:+.2%} | {'; '.join(gone[way])} | {nearest[way][0]:+.2%}, {nearest[way][1]} |" for way in WAYS), "",
                   f"The list, the first one first: {'; '.join(f'**{way}**' for way in order) or '**none**'}."])


# What a build sees


BINS = {"0% or less": (-math.inf, 0), "to 1%": (0, .01), "1% to 2%": (.01, .02), "2% to 3%": (.02, .03), "3% to 5%": (.03, .05), "more than 5%": (.05, math.inf)}
TEACH = {"up to 1,000 teach": (0, 1000), "to 1,500": (1000, 1500), "to 2,000": (1500, 2000), "more than 2,000": (2000, math.inf)}


def spread(some):
    """Of bundles of the half with three seeds of ALS, {stem: Bundle}: for each time how many requests teach, and of the lead as a part of the right items on BASELINE_ALS the variance between the seeds, as the build itself draws the rest, and that between the draws of one seed, the square of its standard error over the customers, and whether the builds of the seeds keep the same setting [time, figure]."""
    times = {}
    for stem, b in some.items():
        times.setdefault(stem.split("-")[1], []).append(b)
    out = []
    for by in times.values():
        lead = [b.seen[:, 0] / b.seen[:, 1] for b in by]
        first = np.array([x[0] for x in lead])
        out.append((np.mean([b.teach for b in by]), first.var(ddof=1), np.mean([x.var(ddof=1) for x in lead]), np.mean([(b.seen[:, 2] / b.seen[:, 1])**2 for b in by]), len(set(first > 0)) == 1))
    return np.array(out, float)


def later(some):
    """Of bundles or shops: by BINS of the lead that the build saw, how many of them, a draw counting its part, the share of these where the other setting finds more in the 28 days, and by how much more it finds on the mean."""
    out = {}
    for title, (lo, hi) in BINS.items():
        rows = [(1 / len(b.seen), b.found[1] > b.found[0], b.found[1] / b.found[0] - 1) for b in some if b.found[0] for lead, default, _ in b.seen if lo < (lead / default if default else math.copysign(math.inf, lead) if lead else 0) <= hi]
        weight = sum(w for w, *_ in rows)
        out[title] = (weight, *(sum(row[0] * row[k] for row in rows) / weight for k in (1, 2))) if rows else None
    return out


def looked(a):
    work, name = a
    halves = [bundles(work, name, half) for half in (0, 1)]
    return spread(halves[1][0]), [b for some, _ in halves for b in some.values()], [b for _, shops in halves for b in shops.values()]


def lines(a):
    """Of a data set's bundles and small shops: the counts, one line each."""
    work, name = a
    out = []
    for half in (0, 1):
        for kind, some in zip(("bundle", "small shop"), bundles(work, name, half)):
            for stem, b in some.items():
                (lead, default, error), first = b.seen.mean(0), b.seen[0]
                out.append((name, half, kind, stem, b.teach, len(b.seen), f"{first[1]:.0f}", f"{first[1] + first[0]:.0f}", f"{first[2]:.3f}", f"{default:.3f}", f"{default + lead:.3f}", f"{error:.3f}", len(b.users), *(f"{x:.3f}" for x in b.found)))
    return out


LINE = ("data_set", "half", "kind", "stem", "teach", "draws", "saw_default_draw_1", "saw_other_draw_1", "saw_error_draw_1", "saw_default_mean", "saw_other_mean", "saw_error_mean", "requests", "found_default_mean", "found_other_mean")


def rows(work, out):
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        some = itertools.chain(*ex.map(lines, [(work, name) for name in together.CASES]))
        out.write_text("".join("\t".join(map(str, line)) + "\n" for line in (LINE, *some)))


def what_builds_see(work, out):
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = dict(zip(together.CASES, ex.map(looked, [(work, name) for name in together.CASES])))
    every, rows = np.concatenate([t for t, *_ in by.values()]), {name: t for name, (t, *_) in by.items()}
    rows |= {title: every[(every[:, 0] > lo) & (every[:, 0] <= hi)] for title, (lo, hi) in TEACH.items()} | {"all": every}
    shops = [b for *_, some in by.values() for b in some]
    seen_ = {"the seven data sets": later([b for _, some, _ in by.values() for b in some]), **{name: later(some) for name, (_, some, _) in by.items()},
             **{f"small shops, {title}": later([b for b in shops if lo <= b.teach < hi]) for title, (lo, hi) in {"1 to 29 teach": (1, 30), "30 or more": (30, math.inf)}.items()}}
    ranks = [np.argsort(np.argsort(column)) for column in (every[:, 0], every[:, 1])]

    def cell(found):
        return "{:.1f}; {:.0%}; {:+.1%}".format(*found) if found else ""
    sh.write(out, ["# What a build sees of the other setting's lead", "", f"`leads.py --seen` at {sh.head()}, beside D223's rule and in no part of it. A build shows the customers of its newest orders lists on `BASELINE_ALS` and on 64, 0.01, 40. The lead is how many more right items the second has, here as a part of those that the first has.", "",
                   "## How far the lead moves with a build's luck", "", "The bundles that three seeds of ALS made, half 1. The first standard deviation is that between the builds of the three seeds, which differ in all that a build draws: the numbers from which ALS starts, the order of the requests, the halves, the others and LightGBM's seeds. The second is that between draws of the choice on the vectors of one seed. "
                   "The third is the standard error that D220 asks for a multiple of, which knows the customers alone. Each is the root of the mean of the squares over the bundles. The luck and the standard error share a part, what a draw changes from customer to customer (D221), so they do not simply add up.", "",
                   "| | bundles | requests that teach, the median | between the builds of three seeds | between draws on one seed's vectors | the standard error over the customers | bundles whose three builds keep the same setting |", "|---|---:|---:|---:|---:|---:|---:|",
                   *(f"| {title} | {len(t)} | {np.median(t[:, 0]):,.0f} | " + " | ".join(f"{math.sqrt(t[:, k].mean()):.2%}" for k in (1, 2, 3)) + f" | {t[:, 4].sum():.0f} of {len(t)} |" for title, t in rows.items() if len(t)), "",
                   f"The rank correlation of the requests that teach with the first standard deviation of each bundle, which three builds give, is {np.corrcoef(*ranks)[0, 1]:+.2f}.", "",
                   "## How often the other setting is the better one, by the lead that a build saw", "", "Both halves and all draws of the choice, a draw counting its part of a bundle. In each cell: how many bundles or shops; in how many of them 64, 0.01, 40 finds more right items in the 28 days after, by the mean over the rankers' draws; and by how much more it finds, a mean over them. "
                   "Bundles of one data set share customers and orders, and those of half 1 are there with three seeds, so these are shares that were counted and have no interval.", "",
                   "| the lead | " + " | ".join(seen_) + " |", "|---|" + "---|" * len(seen_), *(f"| {title} | " + " | ".join(cell(some[title]) for some in seen_.values()) + " |" for title in BINS)])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="By how much the other setting of ALS has to lead before a build leaves BASELINE_ALS for it (D223).")
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    which = p.add_mutually_exclusive_group()
    which.add_argument("--seen", dest="do", action="store_const", const=what_builds_see, default=main, help="what a build sees of the lead, in place of the list")
    which.add_argument("--beside", dest="do", action="store_const", const=beside, help="the ways that the rule does not judge")
    which.add_argument("--rows", dest="do", action="store_const", const=rows, help="the counts of each bundle and small shop, as a TSV")
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    a.do(a.work.resolve(), a.out)
