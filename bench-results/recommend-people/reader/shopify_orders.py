"""What the six orders that open a product to the rule have to cost, on the whole way of a Shopify shop by docs/SHOPS.md: orders_export.csv, shopify.py,
split.py, build.py and the gateway. In a made-up shop six customers each order a product that has one buyer and one same popular one, and these orders
have one Financial Status or another. The last line is WooCommerce's way: the orders go to the gateway as events and are cancelled before an export.

usage: shopify_orders.py SEED"""

import csv
import datetime
import hashlib
import random
import shutil
import subprocess
import sys
import time
from collections import defaultdict

from common import DAY, WORK, Gateway, build, files, histories, shop, tools

seed = int(sys.argv[1])
r = random.Random(seed)
rows, _ = shop(seed + 1700, 1500, 2500, 20, 9)
now = int(time.time()) * 1000
rows = [(u, i, t // 1000 * 1000) for u, i, t in rows]
had, buyers = histories(rows)
targets, used = [], set()  # a product with one buyer, and the buyer
for i in r.sample(sorted(buyers), len(buyers)):
    if len(buyers[i]) == 1 and (v := next(iter(buyers[i]))) not in used and len(had[v]) >= 6:
        targets.append((i, v))
        used.add(v)
targets = targets[:40]
popular = sorted(buyers, key=lambda i: -len(buyers[i]))[:40]
made_up = [(f"a{n}-{k}", i, now - 3 * DAY + k * 60_000) for n, (x, _) in enumerate(targets) for k in range(6) for i in (x, popular[n])]


def date(t):
    return datetime.datetime.fromtimestamp(t / 1000, datetime.UTC).strftime("%Y-%m-%d %H:%M:%S +0000")


def customer(u):
    return hashlib.sha256(f"{u}@example.com".encode()).hexdigest()


def export(name, status, cancelled=""):
    """The directory with the three files of a shop whose six orders for each target have this status. Without one they are not in the export."""
    d = WORK / f"shopify-{seed}-{name}"
    d.mkdir(parents=True)
    orders = defaultdict(list)
    for u, i, t in rows:
        orders[u, t, "paid", ""].append(i)
    if status:
        for u, i, t in made_up:
            orders[u, t, status, cancelled].append(i)
    with open(d / "orders_export.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Name", "Email", "Financial Status", "Cancelled at", "Payment Method", "Created at", "Lineitem quantity", "Lineitem name", "Lineitem sku"])
        for n, ((u, t, *state), items) in enumerate(orders.items(), 1001):
            for k, i in enumerate(items):
                w.writerow([f"#{n}", f"{u}@example.com", *([*state, "Cash on Delivery (COD)"] if not k else ["", "", ""]), date(t), 1, i, i])
    with open(d / "products_export.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["URL handle", "Title", "Status", "Option1 value", "SKU", "Published on online store", "Type", "Tags"])
        w.writerows([i, i, "active", "", i, "true", "x", ""] for i in sorted(buyers))
    for command in (["shopify.py", "orders_export.csv", "products_export.csv", "day"], ["split.py", "day/orders.csv", "day", "--for-sale", "day/for-sale.csv", "--whole-list"]):
        got = subprocess.run([sys.executable, str(tools("new") / command[0]), *command[1:]], cwd=d, capture_output=True, text=True)
        assert got.returncode == 0, got.stderr
    return d


def look(what, d, events=()):
    day = str(d / "day")
    g = Gateway(build(day), files(day))
    g.events([(customer(u), i, t) for u, i, t in events] + [(f"r{n}", x, now - DAY) for n, (x, _) in enumerate(targets)])
    four = ten = read = another = 0
    for n, (x, v) in enumerate(targets):
        theirs, others = had[v].keys() - {x}, had[targets[n - 1][1]].keys()
        got = g.ask(f"r{n}", ts=now + 1000)
        ids = [i["id"] for i in got["items"]]
        read += got["ranking"] == "ranker"
        four += len(theirs & set(ids[:4])) / 4
        ten += len(theirs & set(ids)) / 10
        another += len(others & set(ids[:4])) / 4
    g.stop()
    shutil.rmtree(d)
    m = len(targets)
    print(f"{seed} | {what:78} | read {read}/{m} | of four {four / m:.0%} (another's {another / m:.0%}), of ten {ten / m:.0%}", flush=True)


look("paid", export("paid", "paid"))
look("cash on delivery, not paid (pending)", export("pending", "pending"))
look("the product sent back and the popular one kept (partially_refunded)", export("part", "partially_refunded"))
look("all sent back (refunded), the round after", export("refunded", "refunded"))
look("cancelled before they were paid, the round after", export("cancelled", "pending", date(now - 2 * DAY)))
look("cancelled before any export, but sent to the gateway as they came", export("events", ""), made_up)
