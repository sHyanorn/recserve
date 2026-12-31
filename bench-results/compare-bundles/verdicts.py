"""Counts how often compare-bundles gives a wrong word on two lists that are equally good, and how often each of the rules that could mend it gives the
right one on two that are not. The line that decides was written before (docs/DECISIONS.md D390).

usage: verdicts.py count OUT    43 minutes on 4 CPUs
       verdicts.py tables OUT   the tables of verdicts.md from it, and the files that the line does not cover, 1 minute

Run it in tools/bundle: uv run python ../../bench-results/compare-bundles/verdicts.py count verdicts.json

pairs.json, beside this file, says how many customers of shops cut from real orders got so many right items from one list and so many from another
(pairs.py). A made-up file draws its customers from these. Lists are made equally good in three ways:

swapped   each customer's two numbers change places with a chance of a half
apart     a customer's two numbers are drawn each by itself from what both lists found together, so that the lists share nothing
tilted    the customers' weights move as little as it takes for both means to be the same, which keeps that one list finds few items for many customers
          and the other many for few

By the tilt one list also gets 1.2, 1.5 and 2 times the right items of the other, each list once.
"""

import concurrent.futures
import json
import pathlib
import sys

import numpy as np
from scipy import optimize, stats

HERE = pathlib.Path(__file__).resolve().parent
SIZES = (8, 12, 20, 40, 80, 200, 1000)
FILES, FEWER = 10_000, 2_000  # made-up files of a cell where the lists are equally good, and where they are not
RATIOS = (1.2, 1.5, 2)
MOST = 40  # the largest FEWEST that is tried


def tilted(pairs, weights, ratio=1.0, more=0.0):
    """The weights that give the first list ratio times the right items of the second and more besides, with the least change by relative entropy."""
    x = pairs[:, 0] - ratio * pairs[:, 1] - more

    def at(k):
        w = weights * np.exp(k * x - max(k * x.min(), k * x.max()))
        return w / w.sum()
    return at(optimize.brentq(lambda k: at(k) @ x, -20, 20))


def ways(pairs, weights):
    """The three ways to make the lists equally good, each as its pairs and their weights."""
    both = np.bincount(pairs.ravel(), np.repeat(weights, 2) / 2)
    a, b = np.indices((len(both), len(both))).reshape(2, -1)
    return {"swapped": (np.vstack([pairs, pairs[:, ::-1]]), np.tile(weights / 2, 2)), "apart": (np.stack([a, b], 1), both[a] * both[b]),
            "tilted": (pairs, tilted(pairs, weights))}


def percentiles(counts, values, rng):
    """The interval of compare-bundles before D390: the 2.5th and the 97.5th percentile of the mean difference over 10,000 draws of the customers."""
    n = counts.sum()
    return np.percentile(rng.multinomial(n, counts / n, 10_000) @ values / n, [2.5, 97.5])


def said(pairs, weights, n, files, rng, twins=0):
    """What the rules say of so many files of n customers, or with twins of n kinds of customers with so many of each: how many customers differ, and 1, 0 or -1 for the first list better, no word and worse by
    the interval of before, by the t interval and by the exact test of signs."""
    d = pairs[:, 0] - pairs[:, 1]
    values, at = np.unique(d, return_inverse=True)
    counts = rng.multinomial(n, np.bincount(at, weights) / weights.sum(), files) * (twins or 1)
    n *= twins or 1
    differ = counts[:, values != 0].sum(1)
    mean = counts @ values / n
    half = stats.t.ppf(0.975, n - 1) * np.sqrt(np.maximum(counts @ values**2 / n - mean**2, 0) / (n - 1))
    more = counts[:, values > 0].sum(1)
    known, today = {}, np.zeros(files, int)
    for k in np.flatnonzero(differ >= 6) if not twins else ():
        if (key := counts[k].tobytes()) not in known:
            low, high = percentiles(counts[k], values, rng)
            known[key] = int(low > 0) - int(high < 0)
        today[k] = known[key]
    sign = np.where(2 * stats.binom.cdf(np.minimum(more, differ - more), differ, 0.5) <= 0.05, np.sign(2 * more - differ), 0)
    return differ, {"today": today, "t": (mean - half > 0).astype(int) - (mean + half < 0), "sign": sign}


def cell(job):
    pool, way, ratio, n, seed = job
    pairs, weights = np.array([p[:2] for p in POOLS[pool]]), np.array([p[2] for p in POOLS[pool]], float)
    weights /= weights.sum()
    pairs, weights = ways(pairs, weights)[way] if ratio == 1 else (pairs, tilted(pairs, weights, ratio))
    files = FILES if ratio == 1 else FEWER
    differ, words = said(pairs, weights, n, files, np.random.default_rng(seed))
    # By the least number of customers who must differ, the share of files with a word for the first list, and for the second.
    return *job[:4], {rule: [[float(np.mean((word == side) & (differ >= k))) for k in range(MOST + 1)] for side in (1, -1)] for rule, word in words.items()}


POOLS = json.loads((HERE / "pairs.json").read_text())
POOL_AT = {pool: n for n, pool in enumerate(POOLS)}


def count(out):
    cells = [(way, 1) for way in ("swapped", "apart", "tilted")] + [("tilted", r) for x in RATIOS for r in (x, 1 / x)]
    jobs = [(pool, way, ratio, n) for pool in POOLS for way, ratio in cells for n in SIZES]
    with concurrent.futures.ProcessPoolExecutor(4) as ex:
        got = list(ex.map(cell, [(*job, seed) for seed, job in enumerate(jobs)]))
    pathlib.Path(out).write_text("\n".join(["[", ",\n".join(json.dumps(g) for g in got), "]"]) + "\n")


def tables(out):
    """What verdicts.md shows: for each rule the wrong words, and the right ones by how much better one list is."""
    wrong, right = {}, {}
    for pool, way, ratio, n, by_rule in json.loads(pathlib.Path(out).read_text()):
        for rule, (first, second) in by_rule.items():
            for k in range(MOST + 1):
                if ratio == 1:
                    wrong[rule, k, way, n, pool] = first[k] + second[k]
                else:
                    right.setdefault((rule, k, round(max(ratio, 1 / ratio), 1), n), []).append((first if ratio > 1 else second)[k])
    names, head = {"today": "the interval before", "t": "the t interval", "sign": "the test of signs"}, "".join(f" {n:,} |" for n in SIZES) + "\n|---|---|" + "---:|" * len(SIZES)

    def of(rule, k, *ways):
        return [(share, key) for key, share in wrong.items() if key[:2] == (rule, k) and key[2] in ways]
    print(f"| rule, six customers who differ | equally good |{head}")
    for rule, name in names.items():
        for way in ("swapped", "apart", "tilted"):
            by_size = [[share for share, key in of(rule, 6, way) if key[3] == n] for n in SIZES]
            print(f"| {name} | {way} |" + "".join(f" {np.mean(x):.1%}, {max(x):.1%} |" for x in by_size))
    print("\n| customers who must differ | " + " | ".join(f"{names[rule]}: cells over 5.5%, the largest" for rule in ("today", "t")) + " |\n|---:|---:|---:|")
    for k in (6, 8, 10, 15, 20, 30, 40):
        print(f"| {k} |" + "".join(f" {sum(x[0] > 0.055 for x in some)} of {len(some)}, {max(some)[0]:.1%} |" for some in (of(rule, k, "swapped", "apart", "tilted") for rule in ("today", "t"))))
    print(f"\n| rule | the better list finds |{head}")
    for rule, name in names.items():
        for ratio in RATIOS:
            print(f"| {name} | {ratio} times |" + "".join(f" {np.mean(right[rule, 6, ratio, n]):.1%} |" for n in SIZES))
    print()
    for rule, k in ([(rule, 6) for rule in names] + [("today", 40)]):
        print(f"{names[rule]}, {k} who differ: {np.mean([np.mean(x) for key, x in right.items() if key[:2] == (rule, k)]):.1%} right words over all")
    for share, (_, _, way, n, pool) in of("t", 6, "swapped", "apart", "tilted"):
        if share > 0.055:
            pairs, weights = np.array([p[:2] for p in POOLS[pool]]), np.array([p[2] for p in POOLS[pool]], float)
            pairs, weights = ways(pairs, weights / weights.sum())[way]
            values, at = np.unique(pairs[:, 0] - pairs[:, 1], return_inverse=True)
            counts = np.random.default_rng(1).multinomial(n, np.bincount(at, weights), 400_000)
            mean = counts @ values / n
            half = stats.t.ppf(0.975, n - 1) * np.sqrt((counts @ values**2 / n - mean**2) / (n - 1))
            print(f"{pool}, {way}, {n} customers: {share:.2%}, and of 400,000 new files {np.mean(abs(mean) > half):.2%}")
    print(f"\n| the t interval, the better list finds 2 times | |{head}")
    for pool in POOLS:
        by_size = {key[3]: np.mean(x[2 * POOL_AT[pool] : 2 * POOL_AT[pool] + 2]) for key, x in right.items() if key[:3] == ("t", 6, 2)}
        print(f"| {pool} | |" + "".join(f" {by_size[n]:.1%} |" for n in SIZES))
    print(f"\n| the t interval, equally good | |{head}")
    rng = np.random.default_rng(2)
    for name, pairs, weights, twins in harder():
        cells = [said(pairs, weights, n // twins, 40_000, rng, twins) for n in SIZES]
        print(f"| {name} | |" + "".join(f" {np.mean((words['t'] != 0) & (differ >= 6)):.1%} |" for differ, words in cells))


def harder():
    """Files that the line of D390 does not cover: a few wholesalers among the customers of a retailer, for whom the list that is better for the others is
    worse, and customers who buy alike in twos, as those of one household or office."""
    for against in ("new items, the best sellers", "all items, the simple list"):
        (retail, some), (trade, few) = ((np.array([p[:2] for p in pool]), np.array([p[2] for p in pool], float)) for pool in
                                        (POOLS[f"cosmetics, whole: {against}"], POOLS[f"uci, whole: {against}"]))
        for share, ratio in ((0.01, 1.1), (0.02, 1.1), (0.02, 1.2), (0.05, 1.2)):
            better = tilted(retail, some, ratio)
            worse = tilted(trade, few, 1, -(1 - share) / share * (better @ (retail[:, 0] - retail[:, 1])))
            yield (f"{against}: {share:.0%} wholesalers, and {ratio} times the right items for the others", np.vstack([retail, trade]),
                   np.concatenate([(1 - share) * better, share * worse]), 1)
        for name, pairs, weights in (("retailer", retail, some), ("wholesaler", trade, few)):
            yield f"{against}: a {name}'s customers in twos who buy the same", pairs, tilted(pairs, weights), 2


if __name__ == "__main__":
    {"count": count, "tables": tables}[sys.argv[1]](sys.argv[2])
