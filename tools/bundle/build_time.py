"""How long README.md's build takes on made-up shops, by the builder of another
tree and by this one, each alone on the machine (docs/DECISIONS.md, D147).

usage: build_time.py WORK OUT --old TREE
"""

import argparse
import json
import os
import pathlib
import platform
import subprocess
import sys

import build  # first: it limits BLAS to one thread before numpy loads
import short_histories as sh
import split

import numpy as np

# Rows, customers and items, as in D096: two years of orders.
SHOPS = [(400_000, 7_730, 4_000), (400_000, 31_572, 4_000), (1_000_000, 17_206, 5_000)]
END, DAYS = 1_766_000_000_000, 730
TIMED = "import resource, runpy, sys, time; t = time.time(); sys.argv = sys.argv[1:]; sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])\ntry: runpy.run_path(sys.argv[0], run_name='__main__')\nfinally: print(time.time() - t, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, file=sys.stderr)"


def orders(rows, customers, items):
    """Lines of customers who each buy more from one of 20 ranges, items sold unevenly, any item from a day of its own on."""
    rng = np.random.default_rng(5)
    share = 1 / (np.arange(items) + 25)
    c, i = rng.integers(customers, size=2 * rows), rng.choice(items, 2 * rows, p=share / share.sum())
    keep = (c % 20 == i % 20) | (rng.random(2 * rows) < .45)
    c, i = c[keep][:rows], i[keep][:rows]
    first = np.where(np.arange(items) % 3 == 0, rng.integers(DAYS, size=items), 0)[i]
    t = END - ((DAYS - first) * rng.random(len(c)) * 86_400).astype(np.int64) * 1000
    return zip(c.tolist(), i.tolist(), t.tolist())


def main(work, out, old):
    cpu = next(line.split(":")[1].strip() for line in open("/proc/cpuinfo") if line.startswith("model name"))
    text = ["# The time of a build", "", f"`build_time.py` at {sh.head()}, before by {sh.head(old)}: README.md's build of made-up shops of two years, {os.cpu_count()} vCPUs of {cpu}, one build at a time, Python {platform.python_version()}.", "",
            "| rows | customers | items | before | after | memory before | after |", "|---:|---:|---:|---:|---:|---:|---:|"]
    for n, shop in enumerate(SHOPS):
        at = work / str(n)
        if not at.exists():
            at.mkdir(parents=True)
            with open(at / "orders.csv", "w") as f:
                f.write("customer_id,item_id,timestamp\n")
                f.writelines(f"{c},{i},{t}\n" for c, i, t in orders(*shop))
            with open(os.devnull, "w") as f, sh.contextlib.redirect_stdout(f):
                split.main([str(at / "orders.csv"), str(at / "split"), "--category", "Shop"])
        got = []
        for tree in (old, sh.ROOT):
            done = subprocess.run([sys.executable, "-c", TIMED, str(tree / "tools/bundle/build.py"), str(at / "split"), str(at / f"bundle-{sh.head(tree)}"), "--category", "Shop",
                                   "--encoder", "onnx", "--ranker", "--stream", "14", "--recency", "--retention", "365"], capture_output=True, text=True)
            if done.returncode:
                sys.exit(done.stderr)
            got.append([float(x) for x in done.stderr.split("\n")[-2].split()])
        kept = sum(len(build.read_split(at / "split", s, "Shop")) for s in ("train", "valid", "test"))
        text.append(f"| {kept:,} | {shop[1]:,} | {shop[2]:,} | {got[0][0]:.0f} s | {got[1][0]:.0f} s | {got[0][1]:.1f} GB | {got[1][1]:.1f} GB |")
        print(json.dumps([shop, got]), flush=True)
    sh.write(out, text)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The time of a build, before and after.")
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    main(a.work.resolve(), a.out, a.old.resolve())
