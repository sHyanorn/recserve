"""What fills the places of a category's page and of an item page: what it finds for a visitor without an order, what it tells of one buyer, and how many pages stay without a row (D440, D441).

usage, in tools/bundle: uv run --frozen python ../../bench-results/visits/fills.py WORK OUT    WORK as visits.py fetch left it

Everything is counted on the period that chooses, the 28 days before the last 28. A small shop has whole visitors of a set, by lot.
"""

import collections
import multiprocessing
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))
import build
import visits as v

NAMES, FIVE, SMALL, DRAWS, FOLDS, ROW, PAGE = ("events", "retailrocket", "cosmetics", "marketplace"), 5, 2000, 3, 20, 4, 10
WAYS = ["the category, five in 14 days", "the row, then the same", "0.6.0's item page", "the category, no number", "the category, five everywhere", "the row, then the category's 14 days alone"]
GROUPS = {"of a product with one buyer": lambda buyers, late: buyers == 1, "of what was bought in the last 14 days": lambda buyers, late: late, "all": lambda buyers, late: True}


class Sellers(v.Sellers):
    def first(self, without, of=None, now=1, ever=1):
        """The 20 first but those without: those that at least now customers bought in the 14 days, then those that at least ever bought before the period, each by these customers, equals by their number."""
        some = self.all if of is None else self.of.get(of, self.all[:0])
        sold, all_ = self.count[some], self.ever[some]
        sold, all_ = np.where(sold >= now, sold, 0), np.where(all_ >= ever, all_, 0)
        order = np.where(sold > 0, sold + self.most, all_)
        top = np.lexsort((some, -order))[: 20 + len(without)]
        return [i for i in self.items[some[top[order[top] > 0]]].tolist() if i not in without]


def rows(e, begin):
    """similar.npy of the purchases before begin, by product."""
    b = np.flatnonzero((np.asarray(e.k) == v.BUY) & (np.asarray(e.t) < begin))
    items = np.unique(e.i[b])
    table = build.similar_table(list(zip(e.u[b].tolist(), e.i[b].tolist(), e.t[b].tolist())), {i: n for n, i in enumerate(items.tolist(), 1)})
    return {i: items[r[r > 0] - 1].tolist() for i, r in zip(items.tolist(), table[1:]) if r[0]}


def shown(looked, of, table, s):
    """The ten products of each way on the page of the last one looked at, of the category of."""
    without = set(looked)
    row, shop = [x for x in table.get(looked[-1], []) if x not in without], s.first(without, now=FIVE)
    category = lambda now, ever: s.first(without, of, now, ever) if of >= 0 else []
    five, never = category(FIVE, 1) + shop, 1 << 40
    return [list(dict.fromkeys(x))[:PAGE] for x in (five, row + five, row + s.first(without), category(1, 1) + s.first(without), category(FIVE, FIVE) + shop, row + category(FIVE, never) + shop)]


def parts(e, begin, orders):
    """The events of each shop of about so many orders that the visitors make by lot, or the whole."""
    if not orders:
        return [e]
    b = (e.k == v.BUY) & (e.t < begin)
    n = max(1, len(np.unique(e.u[b].astype(np.int64) << 32 | e.t[b] // v.DAY)) // orders)
    part = np.random.default_rng(v.SEED).integers(0, n, int(e.u.max()) + 1)[e.u]
    order = np.argsort(part, kind="stable")
    return [v.Events(*(x[at] for x in e[:4]), e.c) for at in np.split(order, np.searchsorted(part[order], np.arange(1, n)))]


def found(args):
    """By visitor and way the right products among the first four and the ten, and whether the page's product has a row."""
    e, begin, end = args
    if not len(asked := v.pages(e, begin, end)):
        return np.empty((0, len(WAYS), 2)), []
    table, s, by = rows(e, begin), Sellers(e, begin), {}
    for p in asked:
        s.move(p.t)
        by.setdefault(p.u, []).append([[len(p.new.intersection(x[:ROW])), len(p.new.intersection(x))] for x in shown(p.looked, int(e.c[p.looked[-1]]), table, s)])
    return np.array([np.mean(by[u], 0) for u in sorted(by)]), [p.looked[-1] in table for p in asked]


def emptied(args):
    """The views of the period of products of the shop's categories, of those that have under four sold products, and none, with one buyer and with five."""
    e, begin, end = args
    b = (e.k == v.BUY) & (e.t < begin) & (e.c[e.i] >= 0)
    item, people = np.unique(np.unique(e.i[b].astype(np.int64) << 32 | e.u[b]) >> 32, return_counts=True)
    size = [np.bincount(e.c[item[people >= least]], minlength=int(e.c.max()) + 1) for least in (1, FIVE)]
    seen = (e.k == v.VIEW) & (e.t >= begin) & (e.t < end) & (e.c[e.i] >= 0)
    views = np.bincount(e.c[e.i[seen]], minlength=len(size[0])) * (size[0] > 0)
    return np.array([views.sum(), *(views[x < least].sum() for x in size for least in (ROW, 1))])


def pages(u, i, t, c, end, asked):
    """The products on the page of each item of asked, by way, at the moment end of a shop with these purchases."""
    order = np.argsort(t, kind="stable")
    e = v.Events(t[order], u[order], i[order], np.full(len(t), v.BUY, np.int8), c)
    table, s = rows(e, end), Sellers(e, end)
    s.move(end)
    return {x: [set(ids) for ids in shown([x], int(c[x]), table, s)] for x in asked}


def told(args):
    """Of a small shop's purchases, each asked as by somebody who knows of it: by way how many products on the item's page the buyer had that are not there without the orders of a FOLDS-th of the customers, the buyer among them; and the item's buyers, and whether it was bought in the last 14 days."""
    u, i, t, c, end, seed = args
    rng = np.random.default_rng([SMALL, seed, v.SEED])
    orders = np.bincount(np.unique(u.astype(np.int64) << 32 | t // v.DAY) >> 32)
    drawn = rng.permutation(np.flatnonzero(orders))
    kept = np.isin(u, drawn[: int(np.searchsorted(np.cumsum(orders[drawn]), SMALL)) + 1])
    u, i, t = u[kept], i[kept], t[kept]
    users, at = np.unique(u, return_inverse=True)
    fold, has, late = rng.permutation(len(users)) % FOLDS, collections.defaultdict(set), set()
    for a, x, y in zip(at.tolist(), i.tolist(), t.tolist()):
        has[a].add(x)
        if y >= end - 14 * v.DAY:
            late.add((a, x))
    buyers, out = collections.Counter(x for items in has.values() for x in items), []
    whole = pages(u, i, t, c, end, buyers)
    for f in range(FOLDS):
        mine = [(a, x) for a in np.flatnonzero(fold == f).tolist() for x in has[a]]
        less = fold[at] != f
        without = pages(u[less], i[less], t[less], c, end, {x for _, x in mine})
        out += [(buyers[x], (a, x) in late, *(len((ids - rest) & has[a]) for ids, rest in zip(whole[x], without[x]))) for a, x in mine]
    return np.array(out)


def table(head, lines, right):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * (len(head) - right) + "---:|" * right, *("| " + " | ".join(x) + " |" for x in lines), ""]


def main(work, out):
    finds, empty, tells = [], [], []
    with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork")) as ex:
        for name in NAMES:
            begin, end = v.periods(work, name)[:2]
            e = v.load(work, name, begin, end)
            e = v.Events(*(np.asarray(x) for x in e))
            for orders in (0, SMALL):
                shops = parts(e, begin, orders)
                got = list(ex.map(found, [(x, begin, end) for x in shops]))
                x, has = np.concatenate([g[0] for g in got]), np.concatenate([g[1] for g in got])
                called = [f"{name}{f', {len(shops)} small shops' if orders else ''}", f"{len(x):,}", f"{has.mean():.0%}"]
                for column, places in enumerate((ROW, PAGE)):
                    d = np.concatenate([x[:, :, column].mean(0)[None], v.draws(x[:, :, column])])
                    finds.append([*called, str(places), f"{100 * d[0, 0] / places:.3f}", *(v.said(v.over(d[:, w], d[:, 0])) for w in range(1, len(WAYS)))])
                views = sum(ex.map(emptied, [(x, begin, end) for x in shops]))
                empty.append([called[0], *(f"{x / views[0]:.0%}" for x in views[1:])])
            b = (e.k == v.BUY) & (e.t < begin)
            x = np.concatenate(list(ex.map(told, [(e.u[b], e.i[b], e.t[b], e.c, begin, seed) for seed in range(1, DRAWS + 1)])))
            for group, of in GROUPS.items():
                some = x[of(x[:, 0], x[:, 1] == 1) & np.ones(len(x), bool)][:, 2:]
                tells.append([name, group, f"{len(some):,}", *(f"{m:.2f}, {most}" for m, most in zip(some.mean(0), some.max(0)))])
            print(*finds[-4:], *empty[-2:], *tells[-3:], sep="\n", flush=True)
    v.sh.write(out, ["# What fills the places of a category's page and of an item page", "",
                     f"`fills.py` beside `visits.py` at {v.sh.head()}, on the 28 days before the last 28 of four sets. `marketplace` is one visitor in eight. A small shop has about {SMALL:,} orders before the period, of whole visitors by lot.", "",
                     "The ways. What they leave empty goes to the whole shop's best sellers, those that five customers bought in 14 days and then the others by all their customers. The third and the fourth are of 0.6.0, where one customer in the 14 days was enough:", "",
                     f"- **{WAYS[0]}:** the best sellers of the category of the page's product, those that at least five customers bought in the last 14 days, then the others by all their customers",
                     f"- **{WAYS[1]}:** before them what at least five customers bought with the product, while five bought it without (`similar.npy`, D415)",
                     f"- **{WAYS[2]}:** that row, then the whole shop's best sellers",
                     f"- **{WAYS[3]}:** as the first, but one customer in the 14 days is enough",
                     f"- **{WAYS[4]}:** as the first, but no product of the category that fewer than five customers ever bought",
                     f"- **{WAYS[5]}:** as the second, without the others of the category by all their customers", "",
                     "## What they find", "", "Of 100 products shown on the page of a product, those that a visitor without an order buys within seven days and had not looked at, as in [the last period](last.md). The changes are over the first way, with 95% intervals over the visitors.", "",
                     *table(["set", "visitors", "pages with a row", "places", *WAYS], finds, len(WAYS) + 3),
                     "## Pages of categories without a row of four", "", "Views of products in the period, by whether the category of the product has under four products that somebody had bought, and none. Then the same with five customers behind each. A shelf in WooCommerce shows a whole row or nothing.", "",
                     *table(["set", "under four", "none", "five everywhere: under four", "none"], empty, 4),
                     "## What a page tells of one buyer", "", f"Each purchase of {DRAWS} small shops is asked as by somebody who knows of it. Counted are the products among the ten on the item's page that the buyer had and that are not there without the orders of a twentieth of the customers, the buyer among them: the mean, and the most on one page.", "",
                     *table(["set", "pages", "asked", *WAYS], tells, len(WAYS) + 1)][:-1])


if __name__ == "__main__":
    main(*map(pathlib.Path, sys.argv[1:]))
