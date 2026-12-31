"""What rows from views are worth if the bundle knows only products that somebody has bought, as today's does, and if several visitors must have looked at both products of a pair (D374).

usage, in tools/bundle: python ../../bench-results/visits/bought.py WORK OUT    WORK as visits.py left it, with its counts
"""

import itertools
import json
import pathlib
import sys
import time
import tracemalloc

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))
import visits as v

LEAST = 1, 2, 3, 5, 10


def by_people(visit, who, item, n, wanted):
    """The rows of v.close, each pair counted by its different visitors. A row is in the order of the count, so those with at least so many are its first."""
    at = np.flatnonzero(wanted[item])
    at, out = at[np.argsort(item[at], kind="stable")], {}
    for x, y in itertools.pairwise(np.unique(np.searchsorted(item[at], np.r_[item[at[:: 1 << 21]], n])).tolist()):  # some items at a time, whole
        a, b = v.fresh.near(visit, at[x:y], v.build.COOC_WINDOW)
        pair, index = np.unique(item[a].astype(np.int64) * n + item[b], return_inverse=True)
        once = np.unique(index * (int(who.max()) + 1) + who[a])  # a visitor counts once for a pair
        a, b = np.divmod(pair[once // (int(who.max()) + 1)], n)
        out |= v.partners(a, b, n, wanted)
    return out


def cut(rows, least, people=None):
    """The rows with the pairs that at least so many visitors have. With people, how many looked at each product, as many must have looked at the row's product and not beside it at the other."""
    keep = lambda a, c: (c >= least) & (people is None or people[a] - c >= least)
    return {a: (b[keep(a, c)], c[keep(a, c)]) for a, (b, c) in rows.items() if keep(a, c).any()}


def fill(e, begin, asked):
    """At each page the products that take the places a way leaves empty: the best sellers of the category of the page's product, then those of the shop."""
    sellers, out = v.Sellers(e, begin), []
    for p in asked:
        sellers.move(p.t)
        of = int(e.c[p.looked[-1]])
        out.append(list(dict.fromkeys([*(sellers.best(set(p.looked), of) if of >= 0 else []), *sellers.best(set(p.looked))])))
    return out


def counted(work, name, period):
    """By visitor and way the right new ones of ten shown and whether the page's product has a row; those of today's best request and of the mix; what the counting takes."""
    begin, end = v.periods(work, name)[period : period + 2]
    e = v.load(work, name, begin, end)
    asked = v.pages(e, begin, end)
    n, rows = len(e.c), int(np.searchsorted(e.t, begin))
    t, u, i, k = (np.asarray(x[:rows]) for x in (e.t, e.u, e.i, e.k))
    bought = np.zeros(n, bool)
    bought[i[k == v.BUY]] = True
    order = np.argsort(u, kind="stable")
    t, u, i = t[order], u[order], i[order]
    visit = v.visits(u, t)
    first = np.sort(np.unique(visit * n + i, return_index=True)[1])
    known, every = first[bought[i[first]]], np.ones(n, bool)
    start = time.time()
    by_people(visit[known], u[known], i[known], n, every)
    took = time.time() - start
    tracemalloc.start()  # numpy's arrays too; it slows, so on a second run
    by_people(visit[known], u[known], i[known], n, every)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    wanted = np.zeros(n, bool)
    wanted[[x for p in asked for x in p.looked]] = True
    whole, recent = v.close(visit[first], i[first], n, wanted), known[t[known] >= begin - 28 * v.DAY]
    ways = [(whole, False), ({a: (b[bought[b]], c) for a, (b, c) in whole.items()}, False), (v.close(visit[known], i[known], n, wanted), True)]
    for some in (known, recent):
        rows = by_people(visit[some], u[some], i[some], n, wanted)
        people = np.bincount(np.unique(i[some].astype(np.int64) * (int(u.max()) + 1) + u[some]) // (int(u.max()) + 1), minlength=n)
        ways += [*((cut(rows, least), True) for least in LEAST), (cut(rows, 5, people), True)]
    by = {}
    for p, rest in zip(asked, fill(e, begin, asked)):
        got = []
        for table, alone in ways:
            own = v.join(table, None, None, [x for x in p.looked if bought[x]] if alone else p.looked, 3, "place")
            got += [len(p.new.intersection([x for x in dict.fromkeys([*own, *rest]) if x not in p.looked][: v.K])), p.looked[-1] in table and len(table[p.looked[-1]][0]) > 0]
        by.setdefault(p.u, []).append(got)
    x = np.array([np.mean(by[u], 0) for u in sorted(by)]).reshape(len(by), len(ways), 2)
    got, mix = v.by_visitor(work, name, period)[0][:, :, 0], tuple(json.loads(v.CHOSEN.read_text())["mixed"])
    base = got[:, got[:, : len(v.TODAY)].mean(0).argmax()], got[:, len(v.TODAY) + 1 if period else v.WAYS.index(mix)]
    return x, np.stack(base, 1), (len(known), int(bought.sum()), took, peak)


def main(work, out):
    head, least = ["set", "period", "today's best request", "the mix"], [*(f"{n} or more" if n > 1 else "any" for n in LEAST), "5, and 5 with the one alone"]
    names, first, second, size = ("cosmetics", "events", "retailrocket", "marketplace", "otto"), [], [], []
    for name in names:
        for period, called in enumerate(("earlier", "last")):
            x, base, takes = counted(work, name, period)
            drawn = np.concatenate([np.c_[base, x[:, :, 0]].mean(0)[None], v.draws(np.c_[base, x[:, :, 0]])])
            first.append(f"| {name} | {called} | " + " | ".join(f"{100 * m / v.K:.3f}" for m in drawn[0, :5]) + " |")
            for days, start in (("all", 3), ("28", 3 + len(least))):
                second.append(f"| {name} | {called} | {days} | " + " | ".join(f"{v.said(v.over(drawn[:, 2 + start + n], drawn[:, 1]))}, {x[:, start + n, 1].mean():.0%}" for n in range(len(least))) + " |")
            print(first[-1], *second[-2:], sep="\n", flush=True)
        size.append(f"| {name} | {takes[0]:,} | {takes[1]:,} | {200 * (takes[1] + 1) / 1e6:.0f} | {takes[2]:.0f} | {takes[3] / 1e9:.1f} |")
    v.sh.write(out, ["# Rows from views without the products that nobody has bought, and by how many visitors a pair has", "",
                     f"`bought.py` beside `visits.py` at {v.sh.head()}. **Counted after [the last period](last.md) had been looked at, so it changes nothing in D371.** Of 100 products shown, those that a visitor without an order buys within seven days and had not looked at before. The rows are those of the setting chosen there: products of one visit, joined for the last three looked at, by place, and what they leave empty goes to the best sellers. `marketplace` and `otto` are one visitor in eight, so fewer visitors stand behind each of their pairs than in the whole shop.", "",
                     "## Without the products that nobody has bought", "",
                     "| " + " | ".join([*head, "rows of all products", "of all, but only bought ones shown", "of bought ones alone"]) + " |", "|---|---|" + "---:|" * 5, *first, "",
                     "## By the least number of visitors behind a pair", "", "The rows of bought products alone, a pair counted by its different visitors. In each cell the change over the mix of [the last period](last.md) with its 95% interval, and the share of pages whose product has a row. The last column asks for five visitors who looked at both products and five who looked at the page's product and not beside it at the other.", "",
                     "| set | period | days | " + " | ".join(least) + " |", "|---|---|---:|" + "---|" * len(least), *second, "",
                     "## What the rows take", "", "Those of bought products before the last period, all days: 50 numbers of four bytes for each product, counted by numpy on one core. Reading a shop's file is not in it.", "",
                     "| set | products looked at, each once in a visit | products bought before | megabytes | seconds | gigabytes of memory at the peak |", "|---|---:|---:|---:|---:|---:|", *size])


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
