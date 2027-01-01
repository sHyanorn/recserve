"""Of the first ten products of a category that a visitor is shown, how many are there because of one buyer (D440)? By a count of the lists from the orders
alone. There are four: that of 0.6.0, that of this version, and two that no version had, each with one of the two changes between them (D421). check holds the
first two against both versions' builders and gateways.

usage: category.py SHOP SEED [check]    SHOP: cosmetics, cosmetics:56, which ends 56 days before the last order as the period of fills.py does, or tastes, made up
       category.py table SHOP           the sums over the seeds that were counted

A small shop is whole customers, drawn until they have about 2,000 orders. Each customer and product they bought is one ask: the first ten of the product's
category without the product itself, as on its page. Counted are that customer's products there that are not there without this customer's orders ("one"),
or without a twentieth of the customers, this one among them ("fold", as fills.py has it). What a short list lacks stays empty, as in /v1/recommend, or the
shop's best sellers fill it, as in fills.py. Writes WORK/category/SHOP.SEED.json."""

import json
import random
import shutil
import sys
from collections import Counter, defaultdict

import numpy as np

from common import DAY, WORK, Gateway, build, files, orders, shop, write

ORDERS, FOLDS = 2000, 20
# The customers that a product of the last 14 days needs, and whether the best sellers of 30 days come before those of the whole export.
LISTS = {"0.6.0": (1, True), "0.6.0 without the 30 days": (1, False), "0.6.0 with five customers": (5, True), "new": (5, False)}


class Shop:
    def __init__(self, rows, category):
        self.rows, self.end = rows, max(t for *_, t in rows) + 1
        self.items = sorted({i for _, i, _ in rows})
        number = {i: n for n, i in enumerate(self.items)}
        self.had, last14, last30 = defaultdict(set), defaultdict(set), defaultdict(set)
        for u, i, t in rows:
            self.had[u].add(number[i])
            if t >= self.end - 14 * DAY:
                last14[u].add(number[i])
            if t > self.end - 1 - 30 * DAY:
                last30[u].add(number[i])
        self.last14, self.histories = last14, (last14, last30, self.had)
        self.category = [category.get(i) for i in self.items]
        of = defaultdict(list)
        for n, c in enumerate(self.category):
            if c:
                of[c].append(n)
        self.of = {c: np.array(v) for c, v in of.items()}
        self.buyers = [np.zeros(len(self.items), np.int64) for _ in self.histories]
        for n, h in zip(self.buyers, self.histories):
            for v in h.values():
                n[list(v)] += 1

    def without(self, gone):
        """The lists of the shop without these customers."""
        counts = [n.copy() for n in self.buyers]
        for n, h in zip(counts, self.histories):
            for u in gone:
                n[list(h.get(u, ()))] -= 1
        return Lists(self, *counts)


class Lists:
    """The best sellers from the customers of each product in the last 14 days, in the export's last 30 and in the whole export."""

    def __init__(self, shop, last14, last30, ever):
        self.shop, self.last14, self.ever = shop, last14, ever
        every = np.arange(len(ever))
        top = every[last30 > 0]
        top = top[np.lexsort((top, -last30[top]))][:500]
        self.last30 = np.zeros(len(ever), np.int64)  # 0.6.0 has the first 500 of these 30 days behind the 14
        self.last30[top] = last30[top]
        self.whole = {version: self.order(every, version)[:40] for version in LISTS}
        self.kept = {}

    def order(self, some, version):
        least, thirty = LISTS[version]
        now = self.last14[some] * (self.last14[some] >= least)
        month = self.last30[some] if thirty else 0 * now
        ever = self.ever[some]
        tier = np.where(now > 0, 0, np.where(month > 0, 1, 2))
        at = np.lexsort((some, -np.where(now > 0, now, np.where(month > 0, month, ever)), tier))
        return some[at[ever[at] > 0]].tolist()

    def ten(self, category, version, but=None, fill=False):
        if (category, version) not in self.kept:
            self.kept[category, version] = self.order(self.shop.of[category], version)[:11]
        out = [i for i in self.kept[category, version] if i != but][:10]
        return out + [i for i in self.whole[version] if i not in out and i != but][:10 - len(out)] if fill else out


def check(s, seed, r, users, name):
    """How many lists the gateways give, and how many differ, in the shop and without each of four customers with orders of the last 14 days."""
    some = [None] + r.sample([u for u in users if s.last14[u]], 4)
    categories = {c: [s.items[n] for n in v] for c, v in s.of.items()}
    got = Counter()
    for version, tree in (("0.6.0", "old"), ("new", "new")):
        for u in some:
            d = write(str(WORK / f"category-{name}-{seed}-{tree}"), [x for x in s.rows if x[0] != u], categories)
            g = Gateway(build(d, tree), files(d), tree)
            lists = s.without([u] if u else [])
            for c in [c for c, v in s.of.items() if lists.ever[v].any()]:  # a category that nobody else bought from is unknown without them
                for but in (None, int(r.choice(s.of[c]))):
                    more = {} if but is None else {"exclude": [s.items[but]]}
                    shown = [i["id"] for i in g.ask("visitor", ts=s.end, category=c, **more)["items"]]
                    got[f"{version}, asked"] += 1
                    got[f"{version}, differ"] += shown != [s.items[n] for n in lists.ten(c, version, but)]
            g.stop()
            shutil.rmtree(d)
    return got


def main(name, seed, checked):
    r = random.Random(f"p9{name}{seed}")  # p9 only keeps the draw that the figures have
    base, _, early = name.partition(":")
    if base == "tastes":
        rows, categories = shop(seed + 9000, 1500, 1500, 25, 9)
        category = {i: c for c, v in categories.items() for i in v}
    else:
        rows = orders(base)
        with open(WORK / f"shops/{base}/categories.json") as f:
            category = json.load(f)
    until = max(t for *_, t in rows) - int(early or 0) * DAY
    moments = defaultdict(set)
    for u, _, t in rows:
        if t <= until:
            moments[u].add(t)
    mine, n = set(), 0
    for u in r.sample(sorted(moments), len(moments)):
        if n >= ORDERS:
            break
        mine.add(u)
        n += len(moments[u])
    s = Shop([x for x in rows if x[0] in mine and x[2] <= until], category)
    del rows
    whole = s.without([])
    users = sorted(s.had)
    r.shuffle(users)
    folds = [s.without(users[f::FOLDS]) for f in range(FOLDS)]
    total = defaultdict(lambda: [0, 0, 0])  # asks, products, the most
    for at, u in enumerate(users):
        worlds = {"one": s.without([u]), "fold": folds[at % FOLDS]}
        for x in s.had[u]:
            if not (c := s.category[x]):
                continue
            groups = ["every purchase"] + ["a product with one buyer"] * int(s.buyers[2][x] == 1) + ["bought in the last 14 days"] * (x in s.last14[u])
            for version in LISTS:
                for fill in (False, True):
                    shown = set(whole.ten(c, version, x, fill)) & s.had[u]
                    for way, lists in worlds.items():
                        n = len(shown - set(lists.ten(c, version, x, fill)))
                        for group in groups:
                            z = total[f"{group} | {'the shop fills' if fill else 'the category alone'} | {way} | {version}"]
                            z[:] = z[0] + 1, z[1] + n, max(z[2], n)
    said = {"orders": len({(u, t) for u, _, t in s.rows}), "customers": len(s.had), "products": len(s.items), "categories": len(s.of), "total": total,
            "check": check(s, seed, r, users, base) if checked else {}}
    out = WORK / f"category/{name.replace(':', '_')}.{seed}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(said))
    print(name, seed, {k: v for k, v in said.items() if k != "total"}, flush=True)


def table(name):
    shops = [json.loads(f.read_text()) for f in sorted(WORK.glob(f"category/{name.replace(':', '_')}.*.json"))]
    total, checked = defaultdict(lambda: [0, 0, 0]), Counter()
    for s in shops:
        checked.update(s["check"])
        for k, (asked, n, most) in s["total"].items():
            z = total[k]
            z[:] = z[0] + asked, z[1] + n, max(z[2], most)
    print(f"{name}, {len(shops)} shops, on average", ", ".join(f"{sum(s[k] for s in shops) / len(shops):.0f} {k}" for k in ("orders", "customers", "products", "categories")))
    print("lists of the gateways:", dict(checked))
    for k in sorted(total):
        asked, n, most = total[k]
        print(f"{k:92} {asked:7} asked, {n / asked:.2f} on average, {most} at most")


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(sys.argv[2])
    else:
        main(sys.argv[1], int(sys.argv[2]), sys.argv[3:] == ["check"])
