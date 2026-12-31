"""What does "own":"auto" tell of the one other customer of a product? I have it, one other had it before me. usage: p10_own.py SHOP SEED     SHOP: tastes | uci | cosmetics | electronics, or uci:10000 for so many orders
Asked on the page of a small category of eight products, as docs/SHOPS.md asks with own and category, where every product of mine is listed; and without a category, where only the likely ones are.
(a) Live: they buy it again, or somebody new buys it, or nobody does: my score of it, its place, and the same with "own":5.
(b) When did they first buy it? Two looks at the scores some days apart, and a product of mine that nobody else has, whose first day I know.
(d) Of a product on that page that I do not have and that one customer bought: does my score of it move when they buy it again?
(c) After the next round, by an export with that purchase: can the score say whether the earlier customer or a new one bought?"""
import sys; sys.path.insert(0, "/tmp/claude-0/s/786738954646/scratchpad/prog")
from lib import *
import math, shutil, numpy as np
from concurrent.futures import ThreadPoolExecutor
name, seed = sys.argv[1], int(sys.argv[2]); r = random.Random(seed); N = 40; TREE = sys.argv[3] if len(sys.argv) > 3 else "r4"; of_, _, some = name.partition(":")
if of_ == "tastes": rows = [(u, i, t // 1000 * 1000) for u, i, t in shop(seed + 11000, 1500, 2500, 25, 9)[0]]
else: rows = [(u, i, int(t)) for u, i, t in csv.reader(gzip.open(S / f"data/shops/{of_}/lines.csv.gz", "rt", newline=""))]
if some:
    moments, keep, n = defaultdict(set), set(), 0
    for u, _, t in rows: moments[u].add(t)
    for u in r.sample(sorted(moments), len(moments)):
        if n >= int(some): break
        keep.add(u); n += len(moments[u])
    rows = [x for x in rows if x[0] in keep]
now = max(t for *_, t in rows) + 3_600_000
buyers, had, first = defaultdict(set), defaultdict(set), {}
for u, i, t in rows: buyers[i].add(u); had[u].add(i); first[i] = min(t, first.get(i, t))
lone = [i for i in sorted(buyers) if len(buyers[i]) == 1 and first[i] < now - 40 * DAY and len(had[next(iter(buyers[i]))]) >= 4]; xs = r.sample(lone, min(N, len(lone) // 2)); m = len(xs); ys = r.sample([i for i in lone if i not in set(xs)], m)
big = sorted(buyers, key=lambda i: -len(buyers[i]))[:60]; me = lambda n: f"me{n:02d}"; ctl = lambda n: f"only-mine{n:02d}"
mine, start = [], {}
for n, x in enumerate(xs):     # I bought it some time after them, and four popular ones and one that is mine alone
    start[n] = now - r.randrange(100, 300) * DAY
    mine += [(me(n), x, max(first[x] + DAY, now - 30 * DAY)), (me(n), ctl(n), start[n])] + [(me(n), i, now - (31 + k) * DAY) for k, i in enumerate(r.sample(big, 4))]
base = rows + mine; T = now - 1_800_000
shelf = {}; rest = r.sample([i for i in sorted(buyers) if i not in set(xs) | set(ys)], min(5 * m, len(buyers) - 2 * m))     # a small category each: the product, mine alone, another customer's, five others
for n, x in enumerate(xs): shelf[f"s{n:02d}"] = sorted([x, ctl(n), ys[n], *rest[5 * n:5 * n + 5]])
events = {"nobody": [], "the same": [(next(iter(buyers[x])), x, T) for x in xs], "new": [(f"new{n:02d}", x, T) for n, x in enumerate(xs)], "other": [(next(iter(buyers[y])), y, T) for y in ys]}
def serve(what, rs):
    d = write(str(S / f"work/p10-{of_}-{seed}-{what.replace(' ', '')}"), rs, shelf); return Gateway(build(d, TREE), files(d), TREE), d
def look(g, n, ts, own="auto", k=10, page=True):
    got = g.ask(me(n), k=k, own=own, ts=ts, **({"category": f"s{n:02d}"} if page else {}))["items"]; by_score = sorted(got, key=lambda i: -i["score"]); ids = [i["id"] for i in by_score]; as_is = [i["id"] for i in got]
    s = {i["id"]: i["score"] for i in got if i.get("own")}; x = xs[n]; return s.get(x), s.get(ctl(n)), ids.index(x) if x in ids else None, as_is.index(x) if x in as_is else None, next((i["score"] for i in got if i["id"] == ys[n] and not i.get("own")), None)
gs = {}
with ThreadPoolExecutor(2) as ex:
    for w, g in zip(events, ex.map(lambda w: serve("live " + w, base), events)): gs[w] = g
for w, (g, _) in gs.items():
    if events[w]: g.events(events[w])
time.sleep(2); live = {w: [look(g, n, now) for n in range(m)] for w, (g, _) in gs.items()}; ten = {w: [look(g, n, now, page=False) for n in range(m)] for w, (g, _) in gs.items()}; five = {w: [look(g, n, now, 5) for n in range(m)] for w, (g, _) in gs.items()}
pairs = lambda a, b, at=0, z=live: sum(p[at] != q[at] for p, q in zip(z[a], z[b]))
up = [q[0] - p[0] for p, q in zip(live["nobody"], live["the same"]) if None not in (p[0], q[0])]
print(f"{name} {seed}, {len(rows)} rows, {m} products with one other customer; the score of it on the small category's page: {sum(a[0] is not None for a in live['nobody'])}, of mine alone {sum(a[1] is not None for a in live['nobody'])}")
print(f"(a) my score is another after their purchase: {pairs('nobody', 'the same')} of {m}, by {min(up):.3f} to {max(up):.3f}; another after a new customer's: {pairs('nobody', 'new')}; the two differ: {pairs('the same', 'new')}")
print(f"    place on that page is another: {pairs('nobody', 'the same', 3)}, by score {pairs('nobody', 'the same', 2)}. Of the whole shop, shown among my ten: {sum(z[0] is not None for z in ten['nobody'])}, after it {sum(z[0] is not None for z in ten['the same'])}; its place among them by score is another: {pairs('nobody', 'the same', 2, ten)}; with own 5 the score is another: {pairs('nobody', 'the same', 0, five)}, the place: {pairs('nobody', 'the same', 2, five)}")
print(f"(d) their score is another after its one customer bought it again: {pairs('nobody', 'other', 4)} of {sum(a[4] is not None for a in live['nobody'])}")
g = gs["nobody"][0]; off = []; when = 20
for n in range(m):     # (b) both older than 14 days, from the 20th day from now on nothing of the window or the three days is left
    a, b = look(g, n, now + when * DAY), look(g, n, now + (when + 7) * DAY)
    if None in a[:2] + b[:2]: continue
    lg = lambda t, f: math.log1p((t - f) / DAY); w = (b[1] - a[1]) / (lg(now + (when + 7) * DAY, start[n]) - lg(now + when * DAY, start[n])); d = (b[0] - a[0]) / w
    lo, hi = 0.0, 3000.0     # the age at the first look, by halving: the rise falls with the age
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if math.log1p(mid + 7) - math.log1p(mid) > d else (lo, mid)
    off.append(abs((now + when * DAY - first[xs[n]]) / DAY - lo))
off.sort(); print(f"(b) the day of their first purchase from two looks a week apart: {len(off)} of {m}, off by {off[len(off) // 2]:.3f} days in the middle, {sum(o < 1 for o in off)} by less than a day" if off else "(b) none")
own = np.load(sorted(pathlib.Path(gs["nobody"][1]).glob("bundle-*/*/own.npy"))[-1]); print("    weights: window", round(float(own[6]), 3), "age", round(float(own[7]), 3), "3 days", round(float(own[10]), 3), "events", round(float(own[-3]), 3), "bought again", round(float(own[-2]), 3))
old = [look(g, n, now + 30 * DAY) for n in range(m)]
for g, d in gs.values(): g.stop(); shutil.rmtree(d)
after = {}
with ThreadPoolExecutor(2) as ex:
    del events["other"]
    for w, (g, d) in zip(events, ex.map(lambda w: serve("next " + w, base + events[w]), events)): after[w] = [look(g, n, now + 30 * DAY) for n in range(m)]; g.stop(); shutil.rmtree(d)
rise = {w: [(b[0] - b[1]) - (a[0] - a[1]) for a, b in zip(old, z) if None not in a[:2] + b[:2]] for w, z in after.items()}
auc = lambda p, q: sum((x > y) + (x == y) / 2 for x in p for y in q) / len(p) / len(q)
print("(c) my score of it less that of the product that is mine alone, after the round and before it, 30 days on:", {w: f"{np.quantile(v, .1):.3f} / {np.median(v):.3f} / {np.quantile(v, .9):.3f}" for w, v in rise.items()}, f"| the same customer over a new one in {auc(rise['the same'], rise['new']):.0%} of pairs, over nobody {auc(rise['the same'], rise['nobody']):.0%}, new over nobody {auc(rise['new'], rise['nobody']):.0%}")
