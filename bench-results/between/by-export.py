"""Each export of the whole shops by itself (docs/DECISIONS.md, D464): what moving the 14 days alone gives there, and how much of what sold best before the
export still sells best in the week that is asked for.

usage: uv run --project tools/bundle --locked python -I by-export.py TOOLS WORK

TOOLS is tools/bundle, and WORK the directory in which between.py rules has counted. Sums of a file each, no drawing.
"""
import datetime
import pathlib
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, sys.argv[1])
import between as B
import numpy as np
W, BEST = pathlib.Path(sys.argv[2]), 50


def best(rows, lo, hi):
    """The items that the most customers bought in this time."""
    n = Counter(i for i, _ in {(i, u) for u, i, t in rows if lo <= t < hi})
    return {i for i, _ in sorted(n.items(), key=lambda x: (-x[1], x[0]))[:BEST]}


def one(name):
    d, shop = np.load(W / "rules" / f"{name}.npz"), B.shop_of(W, name)
    right = lambda system, ages: np.mean([100 / B.K * d[f"{a}/{system}"][:, 0].mean() for a in ages])
    before, cells = best(shop.every, shop.end - 2 * B.WEEK, shop.end), []
    for ages in ((1, 3, 5, 7), (14,)):
        ages = [a for a in ages if f"{a}/0.7.0" in d.files]  # Online Retail II is closed after 2010-12-23, and nobody buys in the week from the first days on
        old, new = right("0.7.0", ages), right("window", ages)
        still = np.mean([len(before & best(shop.every, ts, ts + B.WEEK)) for ts in (shop.end + a * B.DAY for a in ages)])
        cells += [f"{old:.2f}", f"{new:.2f}", f"{right('sent, 0.7.0', ages):.2f}", f"{new / old - 1:+.0%}", f"{still:.0f}"]
    return f"| {name.partition('@')[0]} | {datetime.datetime.fromtimestamp(shop.end / 1000, datetime.timezone.utc):%Y-%m-%d} | " + " | ".join(cells) + " |"


if __name__ == "__main__":
    print("| shop | export | 1 to 7 days, nothing sent | `window` | all sent | `window` over nothing sent | still among the 50 best | 14 days, nothing sent | `window` | all sent | `window` over nothing sent | still among the 50 best |")
    print("|---|---|" + "---:|" * 10)
    with ProcessPoolExecutor(2) as pool:
        print(*pool.map(one, [s for s in B.SHOPS if "small" not in s]), sep="\n")
