"""What a customer's own shelf tells of the one other buyer of a product that they ordered too (docs/DECISIONS.md, D417).

usage: shelf_people.py WORK OUT     with bin/gateway in this tree

For each of up to ASKED products that one customer bought, somebody new orders it, as an order that a shop has marked as completed goes to the
gateway, and then looks at their shelf, the first ROW of the 20 products that deploy/recserve-shelf.php asks for, and at the one on the page of each
category. Counted is how many of the other products of that one buyer are there, and how many of those there are: with everybody's orders, without
the orders of these buyers, and with the products that fewer than PEOPLE customers bought taken out of the list for sale. WORK and OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import csv
import json
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import pages_people as people
import own

import numpy as np

SHOPS, TAIL, SEEDS = ((1000, 600, 20), (6000, 3000, 60)), "long tail", (1, 2, 3)  # customers, items and categories, which are drawn at random
ASKED, ROW, MINUTE = 50, 4, 60_000
BUNDLES = "everybody's orders", "without those buyers' orders", "products of under 5 customers not for sale"


def built(work, rows, category):
    """The version of the bundle of rows in work, with the items of category for sale, each in its own."""
    work.mkdir(parents=True)
    with open(work / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "sku", "created_at"])
        w.writerows((u, i, f"{np.datetime64(t, 'ms')}Z") for u, i, t in rows)
    with open(work / "sale.csv", "w", newline="") as f:
        csv.writer(f).writerows([("sku", "categories"), *sorted(category.items())])
    for args in (["split.py", work / "orders.csv", work, "--category", "Shop", "--for-sale", work / "sale.csv", "--whole-list"],
                 ["build.py", work, work / "bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", 14, "--recency", "--retention", 365]):
        out = subprocess.run([sys.executable, *map(str, args)], cwd=HERE, check=True, capture_output=True, text=True).stdout
    return out.split()[-1]


def counted(args):
    """The sums over the asked products of one shop and bundle: how many there are, the one buyer's other products, those on the shelf, all on the
    shelf, and the same two for the shelves of the whole shop and of every category together."""
    work, shop, seed, bundle, port = args
    customers, items, categories = shop
    rows, had, buyers = people.made_up(customers, items, TAIL, seed), defaultdict(set), defaultdict(set)
    for u, i, _ in rows:
        had[u].add(i)
        buyers[i].add(u)
    rng, end = np.random.default_rng(seed), max(t for *_, t in rows)
    category = {i: f"C{rng.integers(categories):02d}" for i in sorted(buyers)}
    one = sorted(i for i in buyers if len(buyers[i]) == 1)
    one = rng.permutation(one)[:ASKED].tolist()
    theirs = {next(iter(buyers[i])) for i in one}
    if bundle == BUNDLES[1]:
        rows = [r for r in rows if r[0] not in theirs]
    if bundle == BUNDLES[2]:
        category = {i: c for i, c in category.items() if len(buyers[i]) >= people.PEOPLE}
    version, sums = built(work, rows, category), np.zeros(5, np.int64)
    with own.gateway(work, version, own.preloads(work), (port, port + 1)) as c:
        for i in one:
            c.request("POST", "/v1/events", json.dumps({"events": [{"user_id": f"new-{i}", "item_id": i, "ts": end + MINUTE}]}))
            if (r := c.getresponse()).status != 202:
                sys.exit(f"events: {r.status} {r.read()}")
            r.read()
            ask = lambda **more: [x["id"] for x in own.ask(c, version, "/v1/recommend", user_id=f"new-{i}", k=20, ts=end + 2 * MINUTE, **more)]
            others, shelf = had[next(iter(buyers[i]))] - {i}, set(ask()[:ROW])
            all_ = shelf | {x for name in sorted(set(category.values())) for x in ask(category=name)[:ROW]}
            sums += len(others), len(others & shelf), len(shelf), len(others & all_), len(all_)
    return shop, bundle, np.array([len(one), *sums])


def main(work, out):
    if out.exists():
        sys.exit(f"{out} exists")
    todo = [(shop, seed, b) for shop in SHOPS for seed in SEEDS for b in BUNDLES]
    sums = defaultdict(lambda: np.zeros(6, np.int64))
    with ThreadPoolExecutor(3) as ex:
        for shop, bundle, got in ex.map(counted, [(work / str(n), *t, own.PORTS[0] + 2 * n) for n, t in enumerate(todo)]):
            sums[shop, bundle] += got
    lines = ["# What a customer's shelf tells of the one other buyer of a product", "",
             f"`shelf_people.py`, by D417: made-up shops with a {TAIL}, seeds {SEEDS[0]} to {SEEDS[-1]}. Somebody new ordered a product that one customer had bought, and then saw the shelf of the whole shop, "
             f"{ROW} products, and that of each category. Found is the share of the buyer's other products that is there, and theirs the share of the products there that the buyer had.", ""]
    for shop in SHOPS:
        asked, others = sums[shop, BUNDLES[0]][:2]
        lines += ["## {:,} customers, {:,} items in {} categories".format(*shop), "", f"{asked} products ordered, whose buyers had {others / asked:.1f} others.", "",
                  "| bundle | the shelf: found | theirs | with every category's: products | found | theirs |", "|---|---:|---:|---:|---:|---:|"]
        lines += [f"| {b} | {hit / o:.0%} | {hit / n:.0%} | {every / a:.0f} | {found / o:.0%} | {found / every:.0%} |" for b in BUNDLES for a, o, hit, n, found, every in [sums[shop, b]]] + [""]
    out.write_text("\n".join(lines))
    print(out.read_text(), end="")


if __name__ == "__main__":
    main(*(pathlib.Path(a).resolve() for a in sys.argv[1:]))
