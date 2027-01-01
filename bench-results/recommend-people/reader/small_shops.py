"""How many of the best sellers of a shop of a few hundred orders have a customer or two in all, by a count of D421's list from the orders alone.

usage: small_shops.py cosmetics|electronics ORDERS SHOPS    after fetch.py with categories

A small shop is whole customers of the public one, drawn until they have ORDERS orders. A shelf is the first four of a category that has four to show."""

import json
import random
import sys
from collections import Counter, defaultdict

from common import DAY, WORK, orders

name, size, shops = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
base = orders(name)
moments = defaultdict(set)
for u, _, t in base:
    moments[u].add(t)
with open(WORK / f"shops/{name}/categories.json") as f:
    category = json.load(f)


def lists(rows, ts):
    """The first ten of the shop, the first four of each category, and the customers of each product."""
    lately, ever = defaultdict(set), defaultdict(set)
    for u, i, t in rows:
        ever[i].add(u)
        if t >= ts - 14 * DAY:
            lately[i].add(u)
    first = sorted((i for i in lately if len(lately[i]) >= 5), key=lambda i: (-len(lately[i]), i))
    every = list(dict.fromkeys(first + sorted(ever, key=lambda i: (-len(ever[i]), i))))
    of = defaultdict(list)
    for i in every:
        if category.get(i) and len(of[category[i]]) < 4:
            of[category[i]].append(i)
    return every[:10], of, ever


total = Counter()
for seed in range(shops):
    r = random.Random(f"{name}{size}{seed}")
    mine, n = set(), 0
    for u in r.sample(sorted(moments), len(moments)):
        if n >= size:
            break
        mine.add(u)
        n += len(moments[u])
    rows = [x for x in base if x[0] in mine]
    ten, of, ever = lists(rows, max(t for *_, t in rows) + 1)
    shelves = [v for v in of.values() if len(v) == 4]
    total["customers"] += len(mine)
    total["shelves"] += len(shelves)
    total["categories"] += len(of)
    for few in (1, 2, 4):
        total["ten", few] += sum(len(ever[i]) <= few for i in ten)
        total["shelf", few] += sum(len(ever[i]) <= few for v in shelves for i in v)
ones = lambda what, of: ", ".join(f"{total[what, few] / of:.0%} with {few} at most" for few in (1, 2, 4))
print(f"{name}, {shops} shops of {size} orders, {total['customers'] / shops:.0f} customers each. Products by the customers who ever bought them")
print(f"  the ten best sellers of the shop: {ones('ten', 10 * shops)}")
print(f"  the shelves, {total['shelves'] / shops:.0f} of {total['categories'] / shops:.0f} categories: {ones('shelf', 4 * total['shelves'])}")
