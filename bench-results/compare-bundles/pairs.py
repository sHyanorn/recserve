"""How many right items two lists hold for each customer of shops cut from real orders, as pairs.json beside this file has them for verdicts.py.

usage: pairs.py WORK GATEWAY OUT    8 minutes on 4 CPUs

Run it in tools/bundle: uv run --with openpyxl==3.1.5 python ../../bench-results/compare-bundles/pairs.py WORK GATEWAY ../../bench-results/compare-bundles/pairs.json

WORK is a directory outside the repository, into which shops.py downloads the orders, and GATEWAY the program that go build ./cmd/gateway makes. A small shop
is a whole one with customers drawn, each with all of their orders, until it has 100 orders a week. Each shop's orders are split and built with --cutoff, by
README.md's options, once with these and once with the other ALS settings of tools/bundle/README.md, and compare_bundles.py asks both. The simple list is what a
customer bought most often, of equals what sold more in the last 14 days, and then the best sellers. It is set against "own":"auto", all items counted, for
3,000 customers at most. The rest is what compare-bundles counts: items new to the customer. OUT has the number of customers with so many right items from the
first list and so many from the second, and no customer.
"""

import bisect
import collections
import concurrent.futures
import csv
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / "tools/bundle"
sys.path[:0] = [str(HERE.parent / "weekly"), str(TOOLS)]
import build  # noqa: E402
import compare_bundles  # noqa: E402
import count  # noqa: E402
import fresh  # noqa: E402

JOBS = [(shop, 100, seed) for seed in range(1, 7) for shop in ("uci", "cosmetics")] + [("uci", 0, 0), ("cosmetics", 0, 0)]


def tool(name, *args):
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "2"}
    return subprocess.run([sys.executable, TOOLS / name, *map(str, args)], check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env).stdout


def simple(data, at):
    """The right items, all counted, of "own":"auto" and of the simple list."""
    sold, had, bought, asked = collections.defaultdict(list), collections.defaultdict(collections.Counter), collections.defaultdict(set), {}
    for split in ("train", "valid", "test"):
        for user, item, ts in build.read_split(data, split, "Shop"):
            sold[item].append(ts)
            if split == "test":
                asked[user] = min(ts, asked.get(user, ts))
                bought[user].add(item)
            else:
                had[user][item] += 1
    for times in sold.values():
        times.sort()
    drawn = set(np.random.default_rng(1).permutation(len(asked))[:3000].tolist())
    asked = {user: ts for n, (user, ts) in enumerate(asked.items()) if n in drawn}
    auto, best = compare_bundles.ask(at, asked, own="auto")[0], compare_bundles.ask(at, asked, stranger="nobody", had=had)[0]
    for user in auto.keys() & best.keys():
        def order(item, ts=asked[user], times=had[user]):
            return -times[item], bisect.bisect_left(sold[item], ts - 14 * fresh.DAY) - bisect.bisect_left(sold[item], ts), item
        own = [*sorted(had[user], key=order), *(i["id"] for i in best[user]["items"])][:10]
        yield len({i["id"] for i in auto[user]["items"]} & bought[user]), len(set(own) & bought[user])


def pairs(job):
    work, program, k, (shop, size, seed) = job
    rows = count.shops.lines(pathlib.Path(work), shop, float("inf"))
    times = [ts for _, _, ts in rows]
    rows = count.drawn(rows, size, seed, (max(times) - min(times)) / (7 * count.DAY)) if size else rows
    with tempfile.TemporaryDirectory() as d:
        with open(f"{d}/orders.csv", "w", newline="") as f:
            csv.writer(f).writerows([("customer_id", "sku", "created_at"), *rows])
        cutoff = tool("split.py", f"{d}/orders.csv", f"{d}/shop").split("--cutoff ")[1].split()[0].rstrip(",")
        files = [f"{d}/shop/Shop.{name}.csv.gz" for name in ("train", "valid", "test")]
        for file in files:
            os.link(file, file.replace("Shop.", "Video_Games."))
        gateways, found = [], []
        for n, category in enumerate(("Shop", "Video_Games")):
            version = tool("build.py", f"{d}/shop", f"{d}/shop/bundle", *f"--category {category} --dataset Shop --encoder onnx --ranker --stream 14 --recency".split(),
                           "--retention", 365, "--cutoff", cutoff).split()[-1]
            gateways.append(subprocess.Popen(
                [program, "-addr", f"127.0.0.1:{9200 + 2 * k + n}", "-admin-addr", f"127.0.0.1:{9300 + 2 * k + n}", "-bundle", f"{d}/shop/bundle/{version}",
                 "-history-retention", "8760h", "-ort-lib", next(TOOLS.glob(".venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.*")),
                 "-preload", ",".join(files), "-test-split", files[2], *(f"-budget-{part}=0" for part in ("history", "encoder", "retrieval", "shard", "ranker"))],
                stderr=subprocess.DEVNULL))
        figures = compare_bundles.figures
        compare_bundles.figures = lambda theirs, ours: found.append((ours, theirs)) or figures(theirs, ours)
        try:
            a, b = (f"127.0.0.1:{9200 + 2 * k + n}" for n in (0, 1))
            compare_bundles.main(f"{d}/shop", a, b, "Shop")
            own = np.array(list(simple(f"{d}/shop", a))).T
        finally:
            compare_bundles.figures = figures
            for g in gateways:
                g.terminate()
                g.wait()
    # The first call is B against A over all customers, and the next two of as many customers are A and B against the best sellers.
    best = next(pair for pair in found[1:] if len(pair[0]) == len(found[0][0]))
    return shop, size, {"new items, two bundles": found[0], "new items, the best sellers": best, "all items, the simple list": own}


def main(work, program, out):
    pools = collections.defaultdict(collections.Counter)
    with concurrent.futures.ProcessPoolExecutor(3) as ex:
        for shop, size, got in ex.map(pairs, [(work, os.path.abspath(program), k, job) for k, job in enumerate(JOBS)]):
            for against, (ours, theirs) in got.items():
                pools[f"{shop}, {size or 'whole'}: {against}"].update(zip(map(int, ours), map(int, theirs)))
    text = ",\n".join(f"{json.dumps(name)}: {json.dumps(sorted([*pair, n] for pair, n in pool.items()))}" for name, pool in sorted(pools.items()))
    pathlib.Path(out).write_text("{\n" + text + "\n}\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
