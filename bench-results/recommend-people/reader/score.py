"""What does the `score` of "auto" tell of the one other customer of a product? I have it, and one other had it before me.

usage: score.py tastes|uci|cosmetics|electronics SEED    after fetch.py for a public shop. uci:10000 is whole customers of it with 10,000 orders

I ask on the page of a small category of eight products, with `own` and `category`, where every product of mine is listed, and for the whole shop, where only the likely ones are.

(a) At once: the customer buys the product again, or somebody new buys it, or nobody does. My score of it, its place, and the same with `own` 5.
(b) When did they first buy it? Two looks a week apart, and a product that I alone have, whose first day I know.
(c) After the next round, from an export with that purchase: does the score say whether that customer or a new one bought it?
(d) A product on that page that I do not have and that one customer bought: does its score move when they buy it again?"""

import math
import random
import shutil
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import DAY, WORK, Gateway, build, files, histories, orders, shop, write

name, seed = sys.argv[1], int(sys.argv[2])
base, _, size = name.partition(":")
r = random.Random(seed)
if base == "tastes":
    rows = [(u, i, t // 1000 * 1000) for u, i, t in shop(seed + 11000, 1500, 2500, 25, 9)[0]]
else:
    rows = orders(base)
if size:
    moments, keep, n = defaultdict(set), set(), 0
    for u, _, t in rows:
        moments[u].add(t)
    for u in r.sample(sorted(moments), len(moments)):
        if n >= int(size):
            break
        keep.add(u)
        n += len(moments[u])
    rows = [x for x in rows if x[0] in keep]
now = max(t for *_, t in rows) + 3_600_000
T = now - 1_800_000
had, buyers = histories(rows)
first = {}
for _, i, t in rows:
    first[i] = min(t, first.get(i, t))
only = lambda i: next(iter(buyers[i]))
lone = [i for i in sorted(buyers) if len(buyers[i]) == 1 and first[i] < now - 40 * DAY and len(had[only(i)]) >= 4]
xs = r.sample(lone, min(40, len(lone) // 2))  # the products that I have too
m = len(xs)
ys = r.sample([i for i in lone if i not in set(xs)], m)  # and those of another customer, for (d)
big = sorted(buyers, key=lambda i: -len(buyers[i]))[:60]
me, mine_alone = (lambda n: f"me{n:02d}"), (lambda n: f"only-mine{n:02d}")
# I bought the product some time after them, and four popular ones, and one that nobody else has.
mine, start = [], {}
for n, x in enumerate(xs):
    start[n] = now - r.randrange(100, 300) * DAY
    mine += [(me(n), x, max(first[x] + DAY, now - 30 * DAY)), (me(n), mine_alone(n), start[n])]
    mine += [(me(n), i, now - (31 + k) * DAY) for k, i in enumerate(r.sample(big, 4))]
every = rows + mine
rest = r.sample([i for i in sorted(buyers) if i not in set(xs) | set(ys)], min(5 * m, len(buyers) - 2 * m))
page = {f"s{n:02d}": sorted([x, mine_alone(n), ys[n], *rest[5 * n : 5 * n + 5]]) for n, x in enumerate(xs)}
bought = {"nobody": [], "the same": [(only(x), x, T) for x in xs], "new": [(f"new{n:02d}", x, T) for n, x in enumerate(xs)], "other": [(only(y), y, T) for y in ys]}


def serve(what, some):
    d = write(str(WORK / f"score-{base}-{seed}-{what.replace(' ', '')}"), some, page)
    return Gateway(build(d), files(d)), d


def look(g, n, ts, own="auto", small=True):
    """My score of the product and of mine alone, the product's place by score and as listed, and the score of the other customer's product."""
    got = g.ask(me(n), own=own, ts=ts, **({"category": f"s{n:02d}"} if small else {}))["items"]
    listed, by_score = [i["id"] for i in got], [i["id"] for i in sorted(got, key=lambda i: -i["score"])]
    score = {i["id"]: i["score"] for i in got if i.get("own")}
    x = xs[n]
    return (score.get(x), score.get(mine_alone(n)), by_score.index(x) if x in by_score else None, listed.index(x) if x in listed else None,
            next((i["score"] for i in got if i["id"] == ys[n] and not i.get("own")), None))


with ThreadPoolExecutor(2) as ex:
    served = dict(zip(bought, ex.map(lambda w: serve("live " + w, every), bought)))
for w, (g, _) in served.items():
    if bought[w]:
        g.events(bought[w])
time.sleep(2)
live = {w: [look(g, n, now) for n in range(m)] for w, (g, _) in served.items()}
whole = {w: [look(g, n, now, small=False) for n in range(m)] for w, (g, _) in served.items()}
five = {w: [look(g, n, now, 5) for n in range(m)] for w, (g, _) in served.items()}
other = lambda a, b, at=0, looks=live: sum(p[at] != q[at] for p, q in zip(looks[a], looks[b]))
seen = lambda looks, at=0: sum(x[at] is not None for x in looks)
rose = [q[0] - p[0] for p, q in zip(live["nobody"], live["the same"]) if None not in (p[0], q[0])]
print(f"{name} {seed}, {len(rows)} rows, {m} products with one other customer; the score of it on the small category's page: {seen(live['nobody'])}, of mine alone {seen(live['nobody'], 1)}")
print(f"(a) my score is another after their purchase: {other('nobody', 'the same')} of {m}, by {min(rose):.3f} to {max(rose):.3f}; another after a new customer's: {other('nobody', 'new')}; the two differ: {other('the same', 'new')}")
print(f"    place on that page is another: {other('nobody', 'the same', 3)}, by score {other('nobody', 'the same', 2)}. Of the whole shop, shown among my ten: {seen(whole['nobody'])}, after it {seen(whole['the same'])}; "
      f"its place among them by score is another: {other('nobody', 'the same', 2, whole)}; with own 5 the score is another: {other('nobody', 'the same', 0, five)}, the place: {other('nobody', 'the same', 2, five)}")
print(f"(d) their score is another after its one customer bought it again: {other('nobody', 'other', 4)} of {seen(live['nobody'], 4)}")

# (b) From the 20th day from now on nothing of the last 14 days or of the last three is left in either score.
g, off = served["nobody"][0], []
aged = lambda ts, since: math.log1p((ts - since) / DAY)
one, two = now + 20 * DAY, now + 27 * DAY
for n in range(m):
    a, b = look(g, n, one), look(g, n, two)
    if None in a[:2] + b[:2]:
        continue
    weight = (b[1] - a[1]) / (aged(two, start[n]) - aged(one, start[n]))
    rise = (b[0] - a[0]) / weight
    lo, hi = 0.0, 3000.0  # the product's age at the first look, by halving: the older, the less it rises
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if math.log1p(mid + 7) - math.log1p(mid) > rise else (lo, mid)
    off.append(abs((one - first[xs[n]]) / DAY - lo))
off.sort()
print(f"(b) the day of their first purchase from two looks a week apart: {len(off)} of {m}, off by {off[len(off) // 2]:.3f} days in the middle, {sum(o < 1 for o in off)} by less than a day" if off else "(b) none")

later = now + 30 * DAY
before = [look(g, n, later) for n in range(m)]
for g, d in served.values():
    g.stop()
    shutil.rmtree(d)
del bought["other"]
after = {}
with ThreadPoolExecutor(2) as ex:
    for w, (g, d) in zip(bought, ex.map(lambda w: serve("next " + w, every + bought[w]), bought)):
        after[w] = [look(g, n, later) for n in range(m)]
        g.stop()
        shutil.rmtree(d)
rise = {w: [(b[0] - b[1]) - (a[0] - a[1]) for a, b in zip(before, looks) if None not in a[:2] + b[:2]] for w, looks in after.items()}
over = lambda p, q: f"{sum((x > y) + (x == y) / 2 for x in rise[p] for y in rise[q]) / len(rise[p]) / len(rise[q]):.0%}"
print("(c) my score of it less that of the product that is mine alone, after the round and before it, 30 days on:",
      {w: f"{np.quantile(v, .1):.3f} / {np.median(v):.3f} / {np.quantile(v, .9):.3f}" for w, v in rise.items()},
      f"| the same customer over a new one in {over('the same', 'new')} of pairs, over nobody {over('the same', 'nobody')}, new over nobody {over('new', 'nobody')}")
