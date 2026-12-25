"""How many orders a shop needs before split.py takes them (D228): made-up shops, counted by the split's own cut and its 365 days.

usage: python3 experiments/small-shops/orders.py > bench-results/small-shops/orders.md

A shop's customers come at any time in two years, order once at least, and again at rates that differ (a gamma's of shape 0.6). It is refused
if under 20 customers of the newest tenth had bought in the oldest 80%.
"""

import pathlib
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "tools/bundle"))
import split

SHOPS, DAYS = 300, 730


def orders(seed, customers, n):
    rng = random.Random(f"{seed}/{customers}/{n}")
    first = [rng.random() for _ in range(customers)]
    again = rng.choices(range(customers), [rng.gammavariate(0.6, 1) * (1 - f) for f in first], k=n - customers)
    at = [(f, c) for c, f in enumerate(first)] + [(first[c] + (1 - first[c]) * rng.random(), c) for c in again]
    return sorted((int(f * DAYS * split.DAY), c) for f, c in at)


def known(rows):
    second, third = split.cuts([ts for ts, _ in rows])
    since = rows[third - 1][0] - split.RETENTION_DAYS * split.DAY
    return len({c for _, c in rows[third:]} & {c for ts, c in rows[:second] if ts > since})


def cell(job):
    each, n = job
    found = [known(orders(seed, round(n / each), n)) for seed in range(SHOPS)]
    return f"{sum(k < split.GOLDEN_CASES for k in found) / SHOPS:.0%}, {statistics.median_low(found)}"


if __name__ == "__main__":
    sizes, per = (300, 400, 600, 800, 1000, 1500, 2000), (1.5, 2, 2.67, 4)
    with ProcessPoolExecutor() as pool:
        cells = iter(list(pool.map(cell, [(each, n) for n in sizes for each in per])))
    print(f"# Orders that a small shop needs\n\n`experiments/small-shops/orders.py`: the share of {SHOPS} made-up shops that the split refuses, and the median of their customers "
          f"of the newest tenth who had bought before, of which it takes {split.GOLDEN_CASES}.\n")
    print("| Orders | " + " | ".join(f"{each} orders a customer" for each in per) + " |\n|---:|" + "---:|" * len(per))
    for n in sizes:
        print(f"| {n:,} | " + " | ".join(next(cells) for _ in per) + " |")
