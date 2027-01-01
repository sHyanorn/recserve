"""What somebody is shown who orders a product with one buyer, at a made-up shop, while six more customers buy it after the build: with this version's
bundle, with 0.6.0's under this version's gateway, and with 0.6.0 whole. Of the first four and ten the share that are other products of that buyer, and
beside it the share that are another customer's (D422).

usage: old_bundle.py SEED"""

import random
import shutil
import sys
import time

from common import DAY, WORK, Gateway, build, files, histories, shop, write

seed = int(sys.argv[1])
r = random.Random(seed)
rows, categories = shop(seed + 200, 1500, 2500, 12, 9)
had, buyers = histories(rows)
now = int(time.time() * 1000)
common = [i for i, b in buyers.items() if len(b) >= 12]
some = [i for i in sorted(buyers) if len(buyers[i]) == 1 and len(had[next(iter(buyers[i]))]) >= 6]
targets, used = [], set()  # a product with one buyer, and the buyer
for x in r.sample(some, len(some)):
    v = next(iter(buyers[x]))
    if v not in used:
        used.add(v)
        targets.append((x, v))
targets = targets[:60]
d = write(str(WORK / f"old-bundle-{seed}"), rows, categories)
new, old = build(d, "new"), build(d, "old")


def shown(g, ts):
    four = ten = another_four = another_ten = read = 0
    for n, (x, v) in enumerate(targets):
        got = g.ask(f"only{n}", ts=ts)
        ids = [i["id"] for i in got["items"]]
        theirs, others = had[v].keys() - {x}, had[targets[(n + 1) % len(targets)][1]].keys() - {x}
        four += len(theirs & set(ids[:4])) / 4
        ten += len(theirs & set(ids)) / 10
        another_four += len(others & set(ids[:4])) / 4
        another_ten += len(others & set(ids)) / 10
        read += got["ranking"] == "ranker"
    m = len(targets)
    return f"read {read}/{m}, of four {four / m:.0%} (another's {another_four / m:.0%}), of ten {ten / m:.0%} ({another_ten / m:.0%})"


T = now - 5 * DAY
# One customer orders the product and a common one, and the one who asks orders the product alone.
first = [(f"h{n}", x, T + n) for n, (x, _) in enumerate(targets)] + [(f"h{n}", common[n % len(common)], T + n + 1) for n in range(len(targets))]
first += [(f"only{n}", x, T + n) for n, (x, _) in enumerate(targets)]
more = [[(f"k{k}-{n}", i, T + 60_000 * k + j) for n, (x, _) in enumerate(targets) for j, i in enumerate((x, r.choice(common)))] for k in range(6)]
for what, bundle, which in (("this version", new, "new"), ("0.6.0's bundle, this version's gateway", old, "new"), ("0.6.0", old, "old")):
    g = Gateway(bundle, files(d), which)
    g.events(first)
    print(f"{seed} | {what} | one customer more since the build | {shown(g, now + 1000)}", flush=True)
    for k in range(6):
        g.events(more[k])
        if k > 2 and which == "new":
            print(f"{seed} | {what} | {k + 2} customers more since the build | {shown(g, now + 2000 + k)}", flush=True)
    g.stop()
shutil.rmtree(d)
