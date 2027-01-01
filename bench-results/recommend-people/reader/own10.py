"""Does `own` 10 find more than "auto" in a small shop (D423)?

usage: own10.py SHOP:ORDERS SEED [FILE]    SHOP: uci | cosmetics | electronics, after fetch.py

A small shop is whole customers of the public one, drawn until they have ORDERS orders before the last 28 days. It is built and served from these. Each customer who has bought in the year before and buys in the 28
days something that the shop had sold is asked for once, at their start. Counted are the right items among ten, all of them and those that the customer had not bought in that year. It adds a line to FILE,
WORK/own10-shops.csv if none is named, with the columns of own10-shops.csv here, which own10_table.py sums up."""

import csv
import random
import shutil
import sys
from collections import Counter, defaultdict

from common import DAY, WORK, YEAR, Gateway, build, files, orders, write

name, seed = sys.argv[1], int(sys.argv[2])
base, size = name.split(":")
out = sys.argv[3] if len(sys.argv) > 3 else WORK / "own10-shops.csv"
r = random.Random(f"p11{name}{seed}")
rows = orders(base)
T = max(t for *_, t in rows) - 28 * DAY
moments = defaultdict(set)
for u, _, t in rows:
    if t < T:
        moments[u].add(t)
mine, n = set(), 0
for u in r.sample(sorted(moments), len(moments)):
    if n >= int(size):
        break
    mine.add(u)
    n += len(moments[u])
rows = [x for x in rows if x[0] in mine]
past = [x for x in rows if x[2] < T]
had, then, buyers = defaultdict(Counter), defaultdict(set), defaultdict(set)
for u, i, t in past:
    buyers[i].add(u)
    had[u][i] += t >= T - YEAR
for u, i, t in rows:
    if t >= T and i in buyers:
        then[u].add(i)
asked = [u for u in sorted(then) if +had[u]]
right = {}


def add(what, lists):
    right[what] = [(len(set(x) & then[u]), len(set(x) & then[u] - (+had[u]).keys())) for u, x in zip(asked, lists)]


# List a: what the customer bought most often, of equals what sold more in the last 14 days, then the best sellers.
sold = Counter(i for _, i in {(u, i) for u, i, t in past if t >= T - 14 * DAY})
best = sorted(buyers, key=lambda i: (-sold[i], -len(buyers[i]), i))
add("list a", [list(dict.fromkeys([i for i, _ in sorted((+had[u]).items(), key=lambda x: (-x[1], -sold[x[0]], x[0]))] + best[:60]))[:10] for u in asked])
for which, asks in (("new", {"own 10": 10, "auto": "auto"}), ("old", {"0.6.0 auto": "auto"})):
    d = write(str(WORK / f"own10-{base}-{size}-{seed}-{which}"), past)
    try:
        g = Gateway(build(d, which), files(d), which)
    except SystemExit as e:
        print("refused:", str(e).strip().splitlines()[-1][:200])
        shutil.rmtree(d)
        break
    for what, own in asks.items():
        add(what, [[i["id"] for i in g.ask(u, ts=T, own=own)["items"]] for u in asked])
    g.stop()
    shutil.rmtree(d)
total = {what: [sum(x[c] for x in some) for c in (0, 1)] for what, some in right.items()}
row = [name, seed, f"{len(past) / len(buyers):.1f}", f"{sum(len(buyers[i]) >= 7 for _, i, _ in past) / len(past):.2%}", len(asked)]
if "0.6.0 auto" in total:
    ten, auto = total["own 10"], total["auto"]
    row += [ten[0], auto[0], f"{ten[0] / auto[0] - 1:+.0%}" if auto[0] else "", total["0.6.0 auto"][0], total["list a"][0], ten[1], auto[1]]
else:
    row += ["refused", "", "", "", "", "", ""]
with open(out, "a", newline="") as f:
    csv.writer(f, lineterminator="\n").writerow(row)
print(*row, sep=",")
