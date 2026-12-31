"""Whether POST /v1/shelf, which is told what a customer bought, answers as /v1/recommend, which reads it from its store (D405), and
what somebody learns there of another customer (D411).

usage, from the repository: go build -o bin/gateway ./cmd/gateway && uv run --project tools/bundle python bench-results/shelf/same.py > bench-results/shelf/same.md

A made-up shop of 3,000 customers and 300 products, once with orders of 1 to 5 lines at one second and once with each line at a second
of its own. Each is split, built and served, and 1,500 customers are asked for both ways. Then the first shop's histories lack
each customer's last order, and the new products of that order are counted in both lists.

Last a shop of 1,000 customers and 3,000 products in 60 categories, many of which one customer alone bought. Each customer has a taste: four
of five lines are of one group of 25 products. For 60 of the products with one buyer the shelf is asked as if somebody had bought that one and
nothing else, once for the whole shop and once for each category, with the shop's signature and with another.
"""

import collections
import contextlib
import csv
import datetime
import hashlib
import hmac
import itertools
import json
import pathlib
import random
import subprocess
import sys
import tempfile
import time
import urllib.request

import onnxruntime

TOOLS = pathlib.Path(__file__).parents[2] / "tools/bundle"
ORT = next(pathlib.Path(onnxruntime.__file__).parent.glob("capi/libonnxruntime.so.*"))
DAY, KEY = 86_400, "a-key"


def bought(apart):
    """Each customer's lines as (ms, product)."""
    r, end, lines = random.Random(7), int(time.time()) - 3600, collections.defaultdict(list)
    for c in range(3000):
        who, taste, taken = hashlib.sha256(f"c{c}@example.com".encode()).hexdigest(), r.randrange(10), set()
        for _ in range(min(60, 1 + int(r.expovariate(1 / 5)))):
            at = end - int(r.random() ** 1.5 * 500 * DAY)
            for _ in range(r.choice([1, 1, 2, 3, 5])):
                n = (taste * 30 + int(r.paretovariate(1.1)) - 1) % 300 if r.random() < 0.8 else int(r.paretovariate(1.0)) % 300
                while apart and at in taken:
                    at -= 1
                taken.add(at)
                lines[who].append((at * 1000, f"thing-{n:03d}"))
    return lines


def rare():
    """Those of the shop with many products that one customer alone bought."""
    r, end, lines = random.Random(3), int(time.time()) - 3600, collections.defaultdict(list)
    order, often = r.sample(range(3000), 3000), [(n + 1) ** -0.7 for n in range(3000)]
    every, groups = list(itertools.accumulate(often)), [(order[g::120], often[g::120]) for g in range(120)]
    for c in range(1000):
        who, taste = hashlib.sha256(f"t{c}@example.com".encode()).hexdigest(), r.choice(groups)
        for _ in range(1 + int(r.expovariate(1 / 3))):
            at = end - r.randrange(500 * DAY)
            for _ in range(r.choice([1, 1, 2, 3])):
                n = (r.choices(*taste) if r.random() < 0.8 else r.choices(order, cum_weights=every))[0]
                lines[who].append((at * 1000, f"thing-{n:03d}"))
    return lines


def build(d, lines):
    (d / "key").write_text(KEY)
    with open(d / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "item_id", "created_at"])
        w.writerows([who, item, datetime.datetime.fromtimestamp(ts / 1000, datetime.UTC).strftime("%Y-%m-%d %H:%M:%S")]
                    for ts, who, item in sorted((ts, who, item) for who, ls in lines.items() for ts, item in ls))
    (d / "for-sale.csv").write_text("item_id,categories\n" + "".join(f"thing-{n:03d},C{n % 60}\n" for n in range(3000)))
    for step in (["split.py", d / "orders.csv", d, "--for-sale", d / "for-sale.csv"],
                 ["build.py", d, d / "bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", "14", "--recency", "--retention", "365"]):
        subprocess.run([sys.executable, TOOLS / step[0], *step[1:]], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ask(port, path, body):
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode())) as f:
        return json.load(f)


@contextlib.contextmanager
def gateway(d, *more):
    args = ["bin/gateway", "-addr=127.0.0.1:18080", "-admin-addr=", "-shelf-addr=127.0.0.1:18082", f"-bundle={next((d / 'bundle').iterdir())}",
            "-history-retention=8760h", f"-ort-lib={ORT}", f"-shelf-key-file={d / 'key'}", *more]
    with subprocess.Popen(args, stderr=subprocess.PIPE, text=True) as p:
        try:
            while '"serving"' not in p.stderr.readline():
                pass
            yield
        finally:
            p.terminate()


def shelf(lines, key=KEY, **category):
    text = " ".join(f"{item}:{ts // 1000}" for ts, item in random.sample(lines, len(lines)))
    return ask(18082, "/v1/shelf", {"bought": text, "signature": hmac.new(key.encode(), text.encode(), hashlib.sha256).hexdigest(), **category})["items"]


def both(who, lines):
    return ([i["id"] for i in ask(18080, "/v1/recommend", {"user_id": who, "k": 20})["items"]],
            shelf(lines))


def histories(d):
    return "-preload=" + ",".join(str(d / f"Shop.{s}.csv.gz") for s in ("train", "valid", "test"))


def main():
    print("# The shelf's list from the request and from the store (D405)\n\nMade by [same.py](same.py), which says how.\n")
    print("| The lines of an order | Customers | The same 20 products in the same order | Where they differ, shared of the 20 | and of the first 4 |\n|---|---|---|---|---|")
    for apart in (True, False):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            lines = bought(apart)
            build(d, lines)
            with gateway(d, histories(d)):
                lists = [both(who, lines[who]) for who in random.Random(1).sample(sorted(lines), 1500)]
            differ = [(a, b) for a, b in lists if a != b]
            shared = [f"{sum(len({*a[:k]} & {*b[:k]}) for a, b in differ) / len(differ):.2f}" if differ else "" for k in (20, 4)]
            print(f"| {'a second apart' if apart else 'at one second'} | {len(lists):,} | {len(lists) - len(differ):,} | {' | '.join(shared)} |")
            if apart:
                continue
            last = {who: max(ts for ts, _ in ls) for who, ls in lines.items()}
            old = {who: [x for x in ls if x[0] < last[who]] for who, ls in lines.items()}
            new = {who: {item for ts, item in ls if ts == last[who]} - {item for _, item in old[who]} for who, ls in lines.items()}
            hits, asked = collections.Counter(), [who for who in lines if old[who] and new[who]]
            with gateway(d):
                events = [{"user_id": who, "item_id": item, "ts": ts} for who, ls in old.items() for ts, item in ls]
                for n in range(0, len(events), 1000):
                    ask(18080, "/v1/events", {"events": events[n : n + 1000]})
                for who in asked:
                    for way, items in zip(("the store", "the request"), both(who, old[who])):
                        hits.update({(way, k): len(new[who] & {*items[:k]}) for k in (4, 10, 20)})
    print(f"\nWith each customer's last order kept back, the products new to them in it that the lists hold, for {len(asked):,} customers. "
          "The bundle has seen these orders, so the counts say which way is better and not how good either is.\n")
    print("| The purchases come from | first 4 | first 10 | all 20 |\n|---|---|---|---|")
    for way in ("the store", "the request"):
        print(f"| {way} | " + " | ".join(f"{hits[way, k]:,}" for k in (4, 10, 20)) + " |")
    with tempfile.TemporaryDirectory() as t:
        d, lines, buyers = pathlib.Path(t), rare(), collections.defaultdict(set)
        build(d, lines)
        for who, ls in lines.items():
            for _, item in ls:
                buyers[item].add(who)
        with gateway(d, histories(d)):
            now, told = int(time.time()) * 1000, collections.Counter()
            alone = [item for item, who in sorted(buyers.items()) if len(who) == 1]
            asked = random.Random(5).sample(alone, 60)
            hows = "the row, four products", "all twenty that the gateway names", "the first five for each category"
            for item in asked:
                theirs = {other for _, other in lines[next(iter(buyers[item]))]} - {item}
                told["theirs"] += len(theirs)
                for way, key in (("the shop's", KEY), ("another", "another")):
                    named = shelf([(now, item)], key)
                    each = {i for c in range(60) for i in shelf([(now, item)], key, category=f"C{c}")[:5]}
                    for how, items in zip(hows, ({*named[:4]}, {*named}, each)):
                        told.update({(way, how, "named"): len(items), (way, how, "theirs"): len(items & theirs)})
    print(f"\nWhat the shelf tells of the one customer who bought a product, for 60 of the {len(alone)} products of another shop that one alone bought. "
          f"These customers bought {told['theirs']} others.\n")
    print("| Somebody names the product and sees | with the signature | products named | of these bought by the one customer | of all that they bought |\n|---|---|---|---|---|")
    for way in ("the shop's", "another"):
        for how in hows:
            n, of = told[way, how, "theirs"], told[way, how, "named"]
            print(f"| {how} | {way} | {of:,} | {n:,} ({n / of:.0%}) | {n / told['theirs']:.0%} |")


if __name__ == "__main__":
    main()
