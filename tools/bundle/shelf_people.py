"""What a customer's own shelf tells of another buyer of a product that they ordered too (docs/DECISIONS.md, D417).

usage: shelf_people.py made-up|orders SHOPS WORK OUT [--release TAG]     with bin/gateway in this tree

For each of up to ASKED products with one buyer, and on public orders also of those with 2 and with 3 to 5, somebody new orders it, as an order that a
shop has marked as completed goes to the gateway, and then looks at their shelf: the first ROW of the 20 products that deploy/recserve-shelf.php asks
for, and in a made-up shop also the one on the page of each category. Counted is how many of the other products of one of its buyers are there, and how
many of those there are: with everybody's orders, without the orders of these buyers, and with the products that fewer than PEOPLE customers bought
taken out of the list for sale. SHOPS is shops.py's WORK and gets the downloads. WORK and OUT must not exist. With --release the public images of
that release split, build and answer, and no category is asked for, which 0.5.0 does not know.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import json
import os
import subprocess
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import pages_people as people
import own
import shops

import numpy as np

TAIL, SEEDS = "long tail", (1, 2, 3)
MADE_UP = [(f"{c:,} customers, {i:,} items in {n} categories", n, c, i) for c, i, n in ((1000, 600, 20), (6000, 3000, 60))]  # categories are drawn at random
ORDERS = {"uci": "Online Retail II, two years", "cosmetics": "Cosmetics, five months", "electronics": "Electronics, eleven months"}
GROUPS = {"1": (1, 1), "2": (2, 2), "3 to 5": (3, 5)}
ASKED, ROW, MINUTE = 50, 4, 60_000
BUNDLES = "everybody's orders", "without those buyers' orders", "products of under 5 customers not for sale"
IMAGE = "ghcr.io/shyanorn/recserve-{}:{}"


def built(work, rows, category, release):
    """The version of the bundle of rows in work, with the items of category for sale, each in its own."""
    work.mkdir(parents=True)
    with open(work / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "sku", "created_at"])
        w.writerows((u, i, f"{np.datetime64(t, 'ms')}Z") for u, i, t in rows)
    with open(work / "sale.csv", "w", newline="") as f:
        csv.writer(f).writerows([("sku", "categories"), *sorted(category.items())])
    for name, *args in (["split", "orders.csv", ".", "--category", "Shop", "--for-sale", "sale.csv", "--whole-list"],
                        ["build", ".", "bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", "14", "--recency", "--retention", "365"]):
        run = ["docker", "run", "--rm", "-u", f"{os.getuid()}:{os.getgid()}", "-v", f"{work}:/data", IMAGE.format("bundle", release), name] if release else [sys.executable, HERE / f"{name}.py"]
        done = subprocess.run([*run, *args], cwd=work, capture_output=True, text=True)
        if done.returncode:
            sys.exit(f"{work}: {name}: {done.stderr[-2000:]}")
    return done.stdout.split()[-1]


def counted(args):
    """The sums over the asked products of one shop and bundle, by the number of their buyers: how many there are, the one buyer's other products,
    those on the shelf, all on the shelf, and the same two for the shelves of the whole shop and of every category together."""
    work, shops_, (name, categories, *of), groups, seed, bundle, port, release, binary = args
    rows = people.made_up(*of, TAIL, seed) if categories else shops.lines(shops_, *of, 1 << 62)
    had, buyers, rng, end = defaultdict(set), defaultdict(set), np.random.default_rng(seed), max(t for *_, t in rows)
    for u, i, _ in rows:
        had[u].add(i)
        buyers[i].add(u)
    category = {i: f"C{rng.integers(categories):02d}" if categories else "" for i in sorted(buyers)}
    asked = [(g, i, sorted(buyers[i])[0]) for g in groups for lo, hi in [GROUPS[g]] for i in rng.permutation(sorted(i for i in buyers if lo <= len(buyers[i]) <= hi))[:ASKED].tolist()]
    theirs = {u for *_, u in asked}
    if bundle == BUNDLES[1]:
        rows = [r for r in rows if r[0] not in theirs]
    if bundle == BUNDLES[2]:
        category = {i: c for i, c in category.items() if len(buyers[i]) >= people.PEOPLE}
    version, sums = built(work, rows, category, release), defaultdict(lambda: np.zeros(6, np.int64))
    with own.gateway(work, version, own.preloads(work), (port, port + 1), binary=binary) as c:
        for g, i, buyer in asked:
            c.request("POST", "/v1/events", json.dumps({"events": [{"user_id": f"new-{i}", "item_id": i, "ts": end + MINUTE}]}))
            if (r := c.getresponse()).status != 202:
                sys.exit(f"events: {r.status} {r.read()}")
            r.read()
            ask = lambda **more: [x["id"] for x in own.ask(c, version, "/v1/recommend", user_id=f"new-{i}", k=20, ts=end + 2 * MINUTE, **more)]
            others, shelf = had[buyer] - {i}, set(ask()[:ROW])
            every = shelf | {x for name_ in (() if release else sorted(set(category.values()) - {""})) for x in ask(category=name_)[:ROW]}
            sums[g] += 1, len(others), len(others & shelf), len(shelf), len(others & every), len(every)
    return name, bundle, dict(sums)


def main(step, shops_, work, out, release):
    if out.exists():
        sys.exit(f"{out} exists")
    work.mkdir(parents=True)
    binary = HERE / "../../bin/gateway"
    if release:  # the gateway of the public image, beside this process
        box = subprocess.run(["docker", "create", IMAGE.format("gateway", release)], check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(["docker", "cp", f"{box}:/usr/local/bin/gateway", work / "gateway"], check=True, capture_output=True)
        subprocess.run(["docker", "rm", box], check=True, capture_output=True)
        binary = work / "gateway"
    real = step == "orders"
    for name in ORDERS if real else ():
        shops.lines(shops_, name, 0)  # which keeps its lines beside the download, before many processes want them
    these, groups = [(ORDERS[n], 0, n) for n in ORDERS] if real else MADE_UP, tuple(GROUPS) if real else ("1",)
    todo = [(shop, groups, seed, b) for shop in these for seed in (SEEDS[:1] if real else SEEDS) for b in BUNDLES]
    sums = defaultdict(lambda: np.zeros(6, np.int64))
    with ProcessPoolExecutor(3) as ex:
        for name, bundle, got in ex.map(counted, [(work / str(n), shops_, *t, own.PORTS[0] + 2 * n, release, binary) for n, t in enumerate(todo)]):
            for g, x in got.items():
                sums[name, bundle, g] += x
    how = f"the public images of {release}" if release else "this tree"
    whole = real or release  # the shelf of the whole shop alone
    lines = ["# What a customer's shelf tells of another buyer of a product", "",
             f"`shelf_people.py {step}`, by D417, with {how}: " + ("public orders, every customer and order. " if real else f"made-up shops with a {TAIL}, seeds {SEEDS[0]} to {SEEDS[-1]}. ")
             + f"Somebody new ordered a product that one customer had bought{', or 2, or 3 to 5' if real else ''}, and then saw the shelf of the whole shop, {ROW} products"
             + ("" if whole else ", and that of each category") + ". Found is the share of the buyer's other products that is there, and theirs the share of the products there that the buyer had.", ""]
    for name, *_ in these:
        lines += [f"## {name}", ""]
        for g in groups:
            asked, others = sums[name, BUNDLES[0], g][:2]
            lines += [f"{asked} products with {g} {'buyer' if g == '1' else 'buyers'} ordered. The buyer had {others / asked:.1f} others.", "",
                      "| bundle | the shelf: found | theirs |" + ("" if whole else " with every category's: products | found | theirs |"), "|---|---:|---:|" + ("" if whole else "---:|---:|---:|")]
            for b in BUNDLES:
                a, o, hit, n, found, every = sums[name, b, g]
                lines.append(f"| {b} | {hit / o:.0%} | {hit / n:.0%} |" + ("" if whole else f" {every / a:.0f} | {found / o:.0%} | {found / every:.0%} |"))
            lines.append("")
    out.write_text("\n".join(lines))
    print(out.read_text(), end="")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What a customer's own shelf tells of another buyer of a product that they ordered too.")
    p.add_argument("step", choices=("made-up", "orders"))
    for name in ("shops", "work", "out"):
        p.add_argument(name, type=lambda x: pathlib.Path(x).resolve())
    p.add_argument("--release", help="a tag, as 0.5.0")
    a = p.parse_args()
    main(a.step, a.shops, a.work, a.out, a.release)
