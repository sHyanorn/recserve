"""What was asked of D141's run after its result: where D140 lost on the two
Amazon categories. It reads the answers that short_histories.py amazon left in
WORK and asks no gateway.

usage: short_histories_posthoc.py DATA WORK OUT
"""

import json
import pathlib
import sys
from collections import defaultdict

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
from short_histories import CATEGORIES, SEEDS, resampled, write

import numpy as np


def main(data, work, out):
    text = ["# Where D140 lost on two Amazon categories, asked after D141's result", "",
            "From the answers of D141's run, a mean over its three seeds. Post hoc: these questions came from the result and confirm nothing. The bundle's vectors end about 340 days "
            "before the test split begins, and no bundle is built in its 14 months."]
    for c in CATEGORIES:
        rows = {s: build.read_split(data, s, c) for s in ("train", "valid", "test")}
        times = defaultdict(list)
        for r in rows.values():
            for u, _, ts in r:
                times[u].append(ts)
        test, sold, end = [r for r in rows["test"] if min(times[r[0]]) < r[2]], {i for _, i, _ in rows["train"]}, max(ts for _, _, ts in rows["valid"])
        hits = {name: np.array([[i in top for (_, i, _), top in zip(test, json.loads((work / f"{c}-{name}-{s}.json").read_text()), strict=True)] for s in SEEDS], float)
                for name in ("old", "new")}
        a, b, customers = hits["old"].mean(0), hits["new"].mean(0), np.array([u for u, _, _ in test])
        lines, known = np.array([sum(t < ts for t in times[u]) for u, _, ts in test]), np.array([i in sold for _, i, _ in test])
        days = np.array([(ts - end) / fresh.DAY for _, _, ts in test])
        text += ["", f"## {c}", "", "By seed, before and after: " + ", ".join(f"{x.mean():.4f} and {y.mean():.4f}" for x, y in zip(hits["old"], hits["new"])) + ".", "",
                 "| requests | number | item without a train event | before | D140 | change | 95% |", "|---|---:|---:|---:|---:|---:|---|"]
        for name, k in (("item with a train event", known), ("item without one, so without a vector", ~known),
                        *((f"{lo} to {hi - 1} lines in the history", (lines >= lo) & (lines < hi)) for lo, hi in ((1, 2), (2, 6), (6, 21), (21, 501))),
                        *((f"day {lo} to {hi} of the test split", (days >= lo) & (days < hi)) for lo, hi in ((0, 28), (28, 91), (91, 182), (182, 500)))):
            drawn = resampled([a[k], b[k]], customers[k])
            low, high = np.percentile((drawn[:, 1] - drawn[:, 0]) / a[k].mean(), [2.5, 97.5])
            text.append(f"| {name} | {k.sum():,} | {1 - known[k].mean():.0%} | {a[k].mean():.4f} | {b[k].mean():.4f} | {b[k].mean() / a[k].mean() - 1:+.1%} | {low:+.1%} to {high:+.1%} |")
    write(out, text)


if __name__ == "__main__":
    if len(sys.argv) != 4 or pathlib.Path(sys.argv[3]).exists():
        sys.exit(__doc__.split("usage: ")[1].strip() + ", OUT a new file")
    main(*map(pathlib.Path, sys.argv[1:]))
