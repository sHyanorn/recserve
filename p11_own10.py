""""own":10 for a shop with fewer than about 10 order lines per item (D423): does it find more than "auto"? Shops cut from public orders by whole customers. Built and served from the orders before the last 28 days,
each customer who has some there and buys in the 28 days is asked once at that moment. Counted: right items among ten, all and those they had not bought before.
usage: p11_own10.py SHOP:ORDERS SEED TREE     Appends one line of JSON to WORK/p11/SHOP_ORDERS.jsonl"""
import sys; sys.path.insert(0, "/tmp/claude-0/s/786738954646/scratchpad/prog")
from lib import *
import shutil
name, seed, tree = sys.argv[1], int(sys.argv[2]), sys.argv[3]; base, orders = name.split(":"); r = random.Random(f"p11{name}{seed}")
rows = [(u, i, int(t)) for u, i, t in csv.reader(gzip.open(S / f"data/shops/{base}/lines.csv.gz", "rt", newline=""))]; T = max(t for *_, t in rows) - 28 * DAY
moments, mine, n = defaultdict(set), set(), 0
for u, _, t in rows:
    if t < T: moments[u].add(t)
for u in r.sample(sorted(moments), len(moments)):
    if n >= int(orders): break
    mine.add(u); n += len(moments[u])
rows = [x for x in rows if x[0] in mine]; past = [x for x in rows if x[2] < T]; year = T - 365 * DAY
had, then, buyers = defaultdict(Counter), defaultdict(set), defaultdict(set)
for u, i, t in past: buyers[i].add(u); had[u][i] += t >= year
for u, i, t in rows:
    if t >= T and i in buyers: then[u].add(i)
asked = [u for u in sorted(then) if +had[u]]; sold = Counter(i for u, i in {(u, i) for u, i, t in past if t >= T - 14 * DAY}); best = sorted(buyers, key=lambda i: (-sold[i], -len(buyers[i]), i))
again = len({u for u in had for i, c in had[u].items() if c > 1})
out = {"shop": name, "seed": seed, "customers": len(had), "items": len(buyers), "lines per item": len(past) / len(buyers), "seven": sum(len(buyers[i]) >= 7 for _, i, _ in past) / len(past), "asked": len(asked),
       "bought again, of right": sum(len(then[u] & (+had[u]).keys()) for u in asked) / max(1, sum(len(then[u]) for u in asked)), "lists": {}}
def add(what, lists):
    out["lists"][what] = [[len(set(x) & then[u]), len(set(x) & then[u] - (+had[u]).keys())] for u, x in zip(asked, lists)]
add("list a", [list(dict.fromkeys([i for i, c in sorted((+had[u]).items(), key=lambda x: (-x[1], -sold[x[0]], x[0]))] + best[:60]))[:10] for u in asked])
for which, asks in ((tree, {"none": {}, "own 5": {"own": 5}, "own 10": {"own": 10}, "auto": {"own": "auto"}}), ("old", {"0.6.0 none": {}, "0.6.0 auto": {"own": "auto"}})):
    d = write(str(S / f"work/p11-{name.replace(':', '_')}-{seed}-{which}"), past)
    try: g = Gateway(build(d, which), files(d), which)
    except SystemExit as e: out["refused"] = str(e).strip().splitlines()[-1][:200]; shutil.rmtree(d); break
    for what, more in asks.items(): add(what, [[i["id"] for i in g.ask(u, k=10, ts=T, **more)["items"]] for u in asked])
    g.stop(); shutil.rmtree(d)
(S / "work/p11").mkdir(exist_ok=True); open(S / f"work/p11/{name.replace(':', '_')}.jsonl", "a").write(json.dumps(out) + "\n")
print({k: v for k, v in out.items() if k != "lists"}, {k: round(sum(x[0] for x in v) / max(1, len(v)), 4) for k, v in out["lists"].items()}, flush=True)
