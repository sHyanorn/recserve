"""Somebody new orders one product. How many of the first four and ten that they are shown are other products of one of its buyers, by the real builder
and gateway, in three worlds: with everybody's orders, without that buyer's, and with another customer in the buyer's place, who had as many products and
not this one.

usage: newcomer.py SHOP new|old SEED N JOBS    SHOP: uci, cosmetics, electronics, one of them cut to so many orders (uci:2000), or made up (tastes:customers:items)

N products of each group of buyers. Each world is a build and a gateway, JOBS of them at a time. One line for each product and world goes to
WORK/newcomer/SHOP.VERSION.SEED.jsonl, which newcomer_tables.py sums up. A world that is there already is not run again."""

import bisect
import json
import random
import shutil
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from common import WORK, Gateway, build, files, histories, orders, shop, write

GROUPS = {"1": (1, 1), "2": (2, 2), "3-5": (3, 5), "5": (5, 5), "6-10": (6, 10), "11-20": (11, 20)}


def load(name, seed, r):
    base, *more = name.split(":")
    if base == "tastes":
        return shop(seed + 700, int(more[0]), int(more[1]), max(6, int(more[1]) // 60), 9)[0]
    rows = orders(base)
    if more:  # whole customers, drawn one after another until there are so many orders
        moments = defaultdict(set)
        for u, _, t in rows:
            moments[u].add(t)
        users, mine, n = sorted(moments), set(), 0
        for u in r.sample(users, len(users)):
            if n >= int(more[0]):
                break
            mine.add(u)
            n += len(moments[u])
        rows = [x for x in rows if x[0] in mine]
    return rows


def count(kind, name, which, seed, jobs, r, rows, had, buyers, asks):
    """asks: (group, how the buyer was picked, the products that somebody new orders, the buyer looked for). had and buyers are of the shop's own orders."""
    out = WORK / kind / f"{name.replace(':', '_')}.{which}.{seed}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    end = max(t for *_, t in rows)
    # the buyers looked for, in parts of a twentieth of the customers at most
    looked = list(dict.fromkeys(v for *_, v in asks))
    r.shuffle(looked)
    size = max(1, len(had) // 20)
    parts = [set(looked[a:a + size]) for a in range(0, len(looked), size)]
    order = sorted(had, key=lambda u: len(had[u]))
    sizes = [len(had[u]) for u in order]

    def stand_in(part):
        """In the place of each buyer another customer with as many products, who has not bought these."""
        extra, taken = [], Counter()
        for v, items in dict.fromkeys((v, items) for _, _, items, v in asks if v in part):
            at, wide = bisect.bisect_left(sizes, len(had[v]) - 1), 15
            while True:
                near = [u for u in order[max(0, at - wide):at + wide] if u not in part and not set(items) & had[u].keys() and taken[u] < 2]
                if near:
                    break
                wide *= 4
            u = r.choice(near)
            taken[u] += 1
            extra += [(u, i, had[v][i]) for i in items]
        return extra

    worlds = [("all", None, rows)]
    for n, part in enumerate(parts):
        rest = [x for x in rows if x[0] not in part]
        worlds += [(f"without{n}", part, rest), (f"swapped{n}", part, rest + stand_in(part))]
    done = {json.loads(line)["world"] for line in open(out)} if out.exists() else set()

    def run(world):
        world, part, rows = world
        if world in done:
            return
        d = write(str(WORK / f"{kind}-{name.replace(':', '_')}-{which}-{seed}-{world}"), rows)
        g = Gateway(build(d, which), files(d), which)
        mine = [(n, a) for n, a in enumerate(asks) if part is None or a[3] in part]
        # The newcomers order one ask's products each, and nobody else has ordered since the build.
        wanted = list(dict.fromkeys(items for _, (_, _, items, _) in mine))
        g.events([(f"new-{'+'.join(items)}", i, end + 60_000 + m) for items in wanted for m, i in enumerate(items)])
        got = {items: g.ask(f"new-{'+'.join(items)}", ts=end + 120_000) for items in wanted}
        lines = []
        for n, (group, pick, items, v) in mine:
            theirs = had[v].keys() - set(items)
            ids = [x["id"] for x in got[items]["items"]]
            lines.append(json.dumps({"world": world, "ask": n, "group": group, "pick": pick, "v": v, "others": len(theirs), "buyers": min(len(buyers[i]) for i in items),
                                     "read": got[items]["ranking"] == "ranker", "four": sum(x in theirs for x in ids[:4]), "ten": sum(x in theirs for x in ids), "shown": len(ids)}))
        g.stop()
        shutil.rmtree(d)
        with open(out, "a") as f:
            f.write("\n".join(lines) + "\n")
        print(world, len(mine), flush=True)

    print(name, which, len(rows), "rows", len(had), "customers", len(asks), "asks", len(parts), "parts", flush=True)
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(run, worlds))


def main(name, which, seed, n, jobs):
    r = random.Random(f"{name}{seed}")
    rows = load(name, seed, r)
    had, buyers = histories(rows)
    asks = []
    for group, (least, most) in GROUPS.items():
        some = sorted(i for i, b in buyers.items() if least <= len(b) <= most)
        for i in r.sample(some, min(n, len(some))):
            asks.append((group, "any", (i,), r.choice(sorted(buyers[i]))))
            if most > 5:
                asks.append((group, "most", (i,), max(sorted(buyers[i]), key=lambda u: len(had[u]))))
    count("newcomer", name, which, seed, jobs, r, rows, had, buyers, asks)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]))
