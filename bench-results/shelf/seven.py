"""What a shelf tells of a buyer of a product since a history is read by what seven customers bought alone (D420), counted as same.py counted it before.

usage, from the repository: go build -o bin/gateway ./cmd/gateway && uv run --project tools/bundle python bench-results/shelf/seven.py > bench-results/shelf/seven.md

The second shop of same.py. For up to 60 products each with 1, 2 to 5, 6, 7 and 8 to 20 buyers somebody new buys one, and nothing else, and one of its buyers
is looked for: by POST /v1/shelf with the shop's signature, by POST /v1/recommend after the order came as an event, and by the shelf without purchases, which is
the best sellers. Then the same shop has six customers more for each product with one buyer, who each bought it and one product that is the same for all.

Last each customer of a year opens the page of a product drawn at random, and a page without one, and a visitor opens the first (D432).
"""

import collections
import hashlib
import pathlib
import random
import tempfile
import time

from same import DAY, ask, build, gateway, histories, rare, shelf

GROUPS = {"1": (1, 1), "2 to 5": (2, 5), "6": (6, 6), "7": (7, 7), "8 to 20": (8, 20)}
WAYS = "the shelf, signed by the shop", "/v1/recommend after the order", "the shelf without purchases"
ROWS = "theirs", "theirs on a page without a product", "a visitor's"


def buyers_of(lines):
    buyers = collections.defaultdict(set)
    for who, ls in lines.items():
        for _, item in ls:
            buyers[item].add(who)
    return buyers


def told(lines, asked):
    """Of each way how many of the first four and of all twenty the buyers looked for had, and how many other products these had."""
    out, now = collections.Counter(), int(time.time()) * 1000
    for item, one in asked:
        theirs = {other for _, other in lines[one]} - {item}
        out["theirs"] += len(theirs)
        ask(18080, "/v1/events", {"events": [{"user_id": f"new-{item}", "item_id": item, "ts": now}]})
        got = shelf([(now, item)]), [i["id"] for i in ask(18080, "/v1/recommend", {"user_id": f"new-{item}", "k": 20})["items"]], ask(18082, "/v1/shelf", {})["items"]
        for way, items in zip(WAYS, got):
            out.update({(way, k): len(theirs & {*items[:k]}) for k in (4, 20)})
    return out


def table(name, n, out):
    for way in WAYS:
        print(f"| {name} | {way} | {4 * n} | {out[way, 4]} ({out[way, 4] / 4 / n:.0%}) | {out[way, 20] / out['theirs']:.0%} |")


def main():
    lines = rare()
    buyers, draw = buyers_of(lines), random.Random(5)
    asked = {name: draw.sample(its, min(60, len(its))) for name, (lo, hi) in GROUPS.items() for its in [sorted(i for i, who in buyers.items() if lo <= len(who) <= hi)]}
    asked = {name: [(item, draw.choice(sorted(buyers[item]))) for item in its] for name, its in asked.items()}
    head = "| buyers | asked by | products in the rows of four | of these bought by the buyer looked for | the twenty hold of all that they bought |\n|---|---|---:|---:|---:|"
    print("# What a shelf tells of a buyer of a product, with the rule of seven\n\nMade by [seven.py](seven.py), which says how.\n")
    print(f"A made-up shop of 1,000 customers and 3,000 products. Somebody new bought one product, and nothing else.\n\n{head}")
    with tempfile.TemporaryDirectory() as t:
        d = pathlib.Path(t)
        build(d, lines)
        with gateway(d, histories(d)):
            for name, its in asked.items():
                table(name, len(its), told(lines, its))
    with tempfile.TemporaryDirectory() as t:
        d, more, end = pathlib.Path(t), dict(lines), int(time.time()) - 3600
        for item, _ in asked["1"]:
            for k in range(6):
                at = (end - draw.randrange(300 * DAY)) * 1000
                more[hashlib.sha256(f"{item}-{k}".encode()).hexdigest()] = [(at, item), (at, "thing-000")]
        build(d, more)
        with gateway(d, histories(d)):
            print(f"\nThe same products with one buyer, once six made-up customers more have bought each of them and `thing-000`.\n\n{head}")
            table("1, and six made up", len(asked["1"]), told(lines, asked["1"]))
    with tempfile.TemporaryDirectory() as t:
        d = pathlib.Path(t)
        build(d, lines)
        with gateway(d, histories(d)):
            year, sold, out = end - 364 * DAY, sorted(buyers), collections.Counter()
            for who, ls in lines.items():
                if not (ls := [(ts, i) for ts, i in ls if ts > year * 1000]):
                    continue
                item, read = draw.choice(sold), ask(18080, "/v1/recommend", {"user_id": who, "k": 20})["coverage"]
                kind = "something is read" if read else "nothing is read"
                out[kind, "customers"] += 1
                for row, items in zip(ROWS, (shelf(ls, item=item), shelf(ls), ask(18082, "/v1/shelf", {"item": item})["items"])):
                    out[kind, row] += sum(int(i[6:]) % 60 == int(item[6:]) % 60 for i in [i for i in items if i != item][:4])
    print("\nThe page of a product drawn at random, for each customer who bought in the last year: how many of the first four products are of its category.\n")
    print(f"| of their purchases | customers | products in the rows of four | {' | '.join(ROWS)} |\n|---|---:|---:|---:|---:|---:|")
    for kind in ("something is read", "nothing is read"):
        print(f"| {kind} | {out[kind, 'customers']:,} | {4 * out[kind, 'customers']:,} | " + " | ".join(f"{out[kind, row]:,}" for row in ROWS) + " |")


main()
