"""Counts how often compare-bundles gives a wrong word on two lists that are equally good, and how often each of the rules that could mend it gives the
right one on two that are not. The line that decides was written before (docs/DECISIONS.md D390).

usage: verdicts.py OUT    25 minutes on 4 CPUs

Run it in tools/bundle: uv run python ../../bench-results/compare-bundles/verdicts.py ../../bench-results/compare-bundles/verdicts.json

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
sys.path.insert(0, str(HERE.parents[1] / "tools/bundle"))
import hits  # noqa: E402

SIZES = (8, 12, 20, 40, 80, 200, 1000)
FILES, FEWER = 10_000, 2_000  # made-up files of a cell where the lists are equally good, and where they are not
RATIOS = (1.2, 1.5, 2)
MOST = 40  # the largest FEWEST that is tried


def tilted(pairs, weights, ratio=1.0):
    """The weights that give the first list ratio times the right items of the second, with the least change by relative entropy."""
    x = pairs[:, 0] - ratio * pairs[:, 1]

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
    """The interval of hits.contrast: the 2.5th and the 97.5th percentile of the mean difference over its RESAMPLES draws of the customers."""
    n = counts.sum()
    return np.percentile(rng.multinomial(n, counts / n, hits.RESAMPLES) @ values / n, [2.5, 97.5])


def said(pairs, weights, n, files, rng):
    """What the rules say of so many files of n customers: how many customers differ, and 1, 0 or -1 for the first list better, no word and worse by
    today's interval, by the t interval and by the exact test of signs."""
    d = pairs[:, 0] - pairs[:, 1]
    values, at = np.unique(d, return_inverse=True)
    counts = rng.multinomial(n, np.bincount(at, weights) / weights.sum(), files)
    differ = counts[:, values != 0].sum(1)
    mean = counts @ values / n
    half = stats.t.ppf(0.975, n - 1) * np.sqrt(np.maximum(counts @ values**2 / n - mean**2, 0) / (n - 1))
    more = counts[:, values > 0].sum(1)
    known, today = {}, np.zeros(files, int)
    for k in np.flatnonzero(differ >= 6):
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


def main(out):
    cells = [(way, 1) for way in ("swapped", "apart", "tilted")] + [("tilted", r) for x in RATIOS for r in (x, 1 / x)]
    jobs = [(pool, way, ratio, n) for pool in POOLS for way, ratio in cells for n in SIZES]
    with concurrent.futures.ProcessPoolExecutor(4) as ex:
        got = list(ex.map(cell, [(*job, seed) for seed, job in enumerate(jobs)]))
    pathlib.Path(out).write_text("\n".join(["[", ",\n".join(json.dumps(g) for g in got), "]"]) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
