"""How far the difference of two lists moves from one export to the next, beyond what the draw of the customers explains, and how often compare-bundles then
names a better list though both are equally good over the year (docs/DECISIONS.md D390).

usage: months.py count WORK GATEWAY OUT    13 exports of UCI Online Retail II, one at the start of each month, 5 minutes on 4 CPUs
       months.py tables OUT                the tables of months.md from it, 1 minute

Run it in tools/bundle: uv run --with openpyxl==3.1.5 python ../../bench-results/compare-bundles/months.py count WORK GATEWAY ../../bench-results/compare-bundles/months.json

WORK and GATEWAY are those of pairs.py. OUT has for each export the day on which its newest file begins, and how many customers had so many right items more from
the bundle than from the best sellers, and with "own":"auto" than from the simple list.
"""

import collections
import concurrent.futures
import csv
import datetime
import itertools
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
from scipy import stats

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / "tools/bundle"
MONTHS = [f"{2010 + m // 12}-{m % 12 + 1:02d}-01" for m in range(11, 24)]
SIZES, FILES = (40, 200, 1000), 40_000


def month(job):
    work, program, k, day = job
    sys.path[:0] = [str(HERE), str(HERE.parent / "weekly"), str(TOOLS)]
    import compare_bundles
    import pairs

    rows = [row for row in pairs.count.shops.lines(pathlib.Path(work), "uci", float("inf")) if row[2] < pairs.count.shops.ms(day)]
    with tempfile.TemporaryDirectory() as d:
        with open(f"{d}/orders.csv", "w", newline="") as f:
            csv.writer(f).writerows([("customer_id", "sku", "created_at"), *rows])
        cutoff = pairs.tool("split.py", f"{d}/orders.csv", f"{d}/shop").split("--cutoff ")[1].split()[0].rstrip(",")
        version = pairs.tool("build.py", f"{d}/shop", f"{d}/shop/bundle", *"--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365".split(),
                             "--cutoff", cutoff).split()[-1]
        files, found = [f"{d}/shop/Shop.{name}.csv.gz" for name in ("train", "valid", "test")], []
        gateway = subprocess.Popen(
            [program, "-addr", f"127.0.0.1:{9400 + k}", "-admin-addr", f"127.0.0.1:{9450 + k}", "-bundle", f"{d}/shop/bundle/{version}", "-history-retention", "8760h",
             "-ort-lib", next(TOOLS.glob(".venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.*")), "-preload", ",".join(files), "-test-split", files[2],
             *(f"-budget-{part}=0" for part in ("history", "encoder", "retrieval", "shard", "ranker"))], stderr=subprocess.DEVNULL)
        figures = compare_bundles.figures
        compare_bundles.figures = lambda theirs, ours: found.append(ours - theirs) or figures(theirs, ours)
        try:
            compare_bundles.main(f"{d}/shop", f"127.0.0.1:{9400 + k}", None, "Shop")
        finally:
            gateway.terminate()
            gateway.wait()
    # All customers and those of several orders, against the best sellers and then against the simple list.
    return day, str(datetime.date.fromtimestamp(int(cutoff) / 1000)), [sorted(collections.Counter(map(int, found[n])).items()) for n in (0, 2)]


def count(work, program, out):
    with concurrent.futures.ProcessPoolExecutor(3) as ex:
        got = list(ex.map(month, [(work, os.path.abspath(program), k, day) for k, day in enumerate(MONTHS)]))
    pathlib.Path(out).write_text("[\n" + ",\n".join(json.dumps(g) for g in got) + "\n]\n")


def tables(out):
    got, rng = json.loads(pathlib.Path(out).read_text()), np.random.default_rng(1)
    for n, name in enumerate(("new items, the best sellers", "all items, the simple list")):
        cells = [np.array(c[n], float).T for _, _, c in got]  # the differences, and the customers with each
        size = np.array([w.sum() for _, w in cells])
        mean = np.array([d @ w for d, w in cells]) / size
        error = np.array([np.sqrt((d - m) ** 2 @ w / (s - 1) / s) for (d, w), m, s in zip(cells, mean, size)])
        beyond = max(mean.var(ddof=1) - (error**2).mean(), 0) ** 0.5
        print(f"\n{name}: over the 13 exports {mean.mean():+.3f}, their standard deviation {mean.std(ddof=1):.3f}, that of the draw of the customers {np.sqrt((error**2).mean()):.3f}, "
              f"beyond it {beyond:.3f}\n\n| export up to | its newest file from | customers | difference, 95% interval |\n|---|---|---:|---:|")
        for (day, begins, _), m, e, s in zip(got, mean, error, size):
            print(f"| {day} | {begins} | {s:,.0f} | {m:+.3f} ({m - 1.96 * e:+.3f} to {m + 1.96 * e:+.3f}) |")
        # From each export the next whose newest file begins after this one ends, and so on.
        after = [next((j for j in range(k, len(got)) if got[j][1] >= got[k][0]), None) for k in range(len(got))]
        two = [(k, j) for k, j in enumerate(after) if j]
        three = [(k, j, after[j]) for k, j in two if after[j]]
        theirs = np.array(json.loads((HERE / "pairs.json").read_text())[f"uci, whole: {name}"], float)
        theirs = theirs[:, 1] @ theirs[:, 2] / theirs[:, 2].sum()
        print(f"\nEach share is of the runs, or pairs or threes of runs, that all say that the bundle beats the other. Without a shared order there are {len(two)} pairs and "
              f"{len(three)} threes.\n\n| over the year the bundle finds | customers | one run | two exports a month apart | two without a shared order | three | two of months drawn at random | three |"
              "\n|---|---:|---:|---:|---:|---:|---:|---:|")
        for ratio, n_ in itertools.product((1, 1.2, 1.5), SIZES):
            # Each month's own difference, drawn in to what is beyond the customers' draw, around the mean that the ratio gives.
            off = (mean - mean.mean()) * beyond / mean.std(ddof=1) + (ratio - 1) * theirs
            beats = np.zeros((len(cells), FILES), bool)
            for k, ((d, w), m) in enumerate(zip(cells, mean)):
                counts = rng.multinomial(n_, w / w.sum(), FILES)
                x = d - m + off[k]
                its = counts @ x / n_
                half = stats.t.ppf(0.975, n_ - 1) * np.sqrt((counts @ x**2 / n_ - its**2) / (n_ - 1))
                beats[k] = (its > half) & (counts[:, d != 0].sum(1) >= 6)
            row = [beats.mean(), *(np.mean([np.logical_and.reduce(beats[list(runs)]) for runs in some]) for some in (itertools.pairwise(range(len(cells))), two, three)),
                   beats.mean() ** 2, beats.mean() ** 3]
            print(f"| {'as much' if ratio == 1 else f'{ratio} times'} | {n_:,} |" + "".join(f" {share:.1%} |" for share in row))


if __name__ == "__main__":
    {"count": count, "tables": tables}[sys.argv[1]](*sys.argv[2:])
