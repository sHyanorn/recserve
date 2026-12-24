"""How long README.md's build takes on made-up shops, by the builder of another
tree and by this one, each alone on the machine (docs/DECISIONS.md, D147), and
what their bundles weigh and how long the gateways of the two trees take to
start on them and to answer (D150). Both trees need bin/gateway.

usage: build_time.py WORK OUT --old TREE
"""

import argparse
import contextlib
import json
import os
import pathlib
import platform
import subprocess
import sys
import time

import build  # first: it limits BLAS to one thread before numpy loads
import own
import short_histories as sh
import split

import numpy as np

# Rows, customers, items and lines of an order: the first three as in D096, two years of orders.
SHOPS = [(400_000, 7_730, 4_000, 1), (400_000, 31_572, 4_000, 1), (1_000_000, 17_206, 5_000, 1), (400_000, 3_000, 4_000, 30)]
ASKED = 5_000  # requests, each customer at most once, so that none finds its answer in the cache
END, DAYS = 1_766_000_000_000, 730
TIMED = "import resource, runpy, sys, time; t = time.time(); sys.argv = sys.argv[1:]; sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])\ntry: runpy.run_path(sys.argv[0], run_name='__main__')\nfinally: print(time.time() - t, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, file=sys.stderr)"


def orders(rows, customers, items, lines):
    """Lines of customers who each buy more from one of 20 ranges, items sold unevenly, any item from a day of its own on."""
    rng = np.random.default_rng(5)
    share = 1 / (np.arange(items) + 25)
    c, i = rng.integers(customers, size=2 * rows), rng.choice(items, 2 * rows, p=share / share.sum())
    keep = (c % 20 == i % 20) | (rng.random(2 * rows) < .45)
    c, i = c[keep][:rows], i[keep][:rows]
    first = np.where(np.arange(items) % 3 == 0, rng.integers(DAYS, size=items), 0)[i]
    t = END - ((DAYS - first) * rng.random(len(c)) * 86_400).astype(np.int64) * 1000
    if lines > 1:  # so many of a customer's lines, one after the other in time, have the time of the last
        by = np.lexsort((t, c))
        place = np.arange(len(c)) - np.searchsorted(c[by], c[by])
        last = np.minimum(np.arange(len(c)) + lines - 1 - place % lines, np.searchsorted(c[by], c[by], "right") - 1)
        t[by] = t[by][last]
    return zip(c.tolist(), i.tolist(), t.tolist())


def answered(at, trees, files):
    """How long the gateway of each tree takes to be ready on its bundle, in s, and the median and the 99th percentile of its answers in ms, the two asked in turn over one connection each."""
    rng = np.random.default_rng(6)
    customers = sorted({u for u, *_ in build.read_split(files, "test", "Shop") + build.read_split(files, "valid", "Shop")})
    customers = rng.permutation(customers)[:ASKED].tolist()
    start, took = [], [[], []]
    with contextlib.ExitStack() as stack:
        asks = []
        for tree in trees:
            home = at / sh.head(tree)
            version = next((home / "bundle").iterdir()).name
            began = time.time()
            asks.append((stack.enter_context(own.gateway(home, version, own.preloads(files), (sh.free_port(), sh.free_port()), (), tree / "bin/gateway")), version))
            start.append(time.time() - began)
        for u in customers:
            for k, (c, version) in enumerate(asks):
                began = time.perf_counter()
                own.ask(c, version, "/v1/recommend", user_id=u, k=10, ts=END)
                took[k].append((time.perf_counter() - began) * 1000)
    return len(customers), start, [np.percentile(x, [50, 99]) for x in took]


def main(work, out, old):
    cpu = next(line.split(":")[1].strip() for line in open("/proc/cpuinfo") if line.startswith("model name"))
    text = ["# The time of a build", "", f"`build_time.py` at {sh.head()}, before by {sh.head(old)}: README.md's build of made-up shops of two years, {os.cpu_count()} vCPUs of {cpu}, one build at a time, Python {platform.python_version()}.", "",
            "| rows | customers | items | lines an order | before | after | memory before | after |", "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    serving = ["", "The bundles of the same shops, and the gateways on them with the three files preloaded, one request at a time and to each in turn, ten items, the stages' budgets off, the time as the client sees it.", "",
               "| rows | customers | lines an order | bundle before | after | ready before | after | requests | p50, p99 before | after |", "|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for n, shop in enumerate(SHOPS):
        at = work / str(n)
        if not at.exists():
            at.mkdir(parents=True)
            with open(at / "orders.csv", "w") as f:
                f.write("customer_id,item_id,timestamp\n")
                f.writelines(f"{c},{i},{t}\n" for c, i, t in orders(*shop))
            with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
                split.main([str(at / "orders.csv"), str(at / "split"), "--category", "Shop"])
        got = []
        for tree in (old, sh.ROOT):
            done = subprocess.run([sys.executable, "-c", TIMED, str(tree / "tools/bundle/build.py"), str(at / "split"), str(at / sh.head(tree) / "bundle"), "--category", "Shop",
                                   "--encoder", "onnx", "--ranker", "--stream", "14", "--recency", "--retention", "365"], capture_output=True, text=True)
            if done.returncode:
                sys.exit(done.stderr)
            got.append([float(x) for x in done.stderr.split("\n")[-2].split()])
        kept = sum(len(build.read_split(at / "split", s, "Shop")) for s in ("train", "valid", "test"))
        text.append(f"| {kept:,} | {shop[1]:,} | {shop[2]:,} | {shop[3]} | {got[0][0]:.0f} s | {got[1][0]:.0f} s | {got[0][1]:.1f} GB | {got[1][1]:.1f} GB |")
        print(json.dumps([shop, got]), flush=True)
        size = [sum(f.stat().st_size for f in (at / sh.head(tree) / "bundle").glob("*/*")) / 1e6 for tree in (old, sh.ROOT)]
        asked, start, took = answered(at, (old, sh.ROOT), at / "split")
        serving.append(f"| {kept:,} | {shop[1]:,} | {shop[3]} | " + " | ".join(f"{x:.1f} MB" for x in size) + " | " + " | ".join(f"{x:.1f} s" for x in start) + f" | {asked:,} | "
                       + " | ".join("{:.2f} ms, {:.2f} ms".format(*x) for x in took) + " |")
    sh.write(out, text + serving)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The time of a build, before and after.")
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    main(a.work.resolve(), a.out, a.old.resolve())
