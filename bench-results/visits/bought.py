"""What rows from views are worth if the bundle knows only products that somebody has bought, as today's does (D374).

usage, in tools/bundle: python ../../bench-results/visits/bought.py WORK OUT    WORK as visits.py left it, with its counts
"""

import pathlib
import sys
import time
import tracemalloc

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))
import visits as v


def counted(work, name, period):
    """Of 100 products shown by each way, the right new ones; the pages whose product was bought before; what the counting of the rows takes."""
    begin, end = v.periods(work, name)[period : period + 2]
    e = v.load(work, name, end)
    asked, sellers, fill = v.pages(e, begin, end), v.Sellers(e, begin), []
    for p in asked:
        sellers.move(p.t)
        of = int(e.c[p.looked[-1]])
        fill.append(list(dict.fromkeys([*(sellers.best(set(p.looked), of) if of >= 0 else []), *sellers.best(set(p.looked))])))
    n, rows = len(e.c), int(np.searchsorted(e.t, begin))
    t, u, i, k = (np.asarray(x[:rows]) for x in (e.t, e.u, e.i, e.k))
    bought = np.zeros(n, bool)
    bought[i[k == v.BUY]] = True
    order = np.argsort(u, kind="stable")
    t, i = t[order], i[order]
    visit = v.visits(u[order], t)
    first = np.sort(np.unique(visit * n + i, return_index=True)[1])
    known = first[bought[i[first]]]
    start = time.time()
    every = v.close(visit[known], i[known], n, np.ones(n, bool))
    took = time.time() - start
    tracemalloc.start()  # numpy's arrays too; it slows, so on a second run
    v.close(visit[known], i[known], n, np.ones(n, bool))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    wanted = np.zeros(n, bool)
    wanted[[x for p in asked for x in p.looked]] = True
    whole, recent = v.close(visit[first], i[first], n, wanted), known[t[known] >= begin - 28 * v.DAY]
    ways = [(whole, False), ({a: (b[bought[b]], c) for a, (b, c) in whole.items()}, False), (every, True), (v.close(visit[recent], i[recent], n, wanted), True)]
    by = {}
    for p, rest in zip(asked, fill):
        got = [v.join(table, None, None, [x for x in p.looked if bought[x]] if alone else p.looked, 3, "place") for table, alone in ways]
        by.setdefault(p.u, []).append([len(p.new.intersection([x for x in dict.fromkeys([*own, *rest]) if x not in p.looked][: v.K])) for own in got] + [bought[p.looked[-1]]])
    mean = np.mean([np.mean(x, 0) for x in by.values()], 0)
    today = v.by_visitor(work, name, period)[0][:, : len(v.TODAY), 0].mean(0).max()
    return [100 * today / v.K, *(100 * mean[:-1] / v.K)], mean[-1], len(known), took, peak, int(bought.sum())


def main(work, out):
    text = ["# Rows from views without the products that nobody has bought", "",
            f"`bought.py` beside `visits.py` at {v.sh.head()}. Of 100 products shown, those that a visitor without an order buys within seven days and had not looked at before, as in [the last period](last.md). The rows are those of the setting chosen there: products of one visit, joined for the last three looked at, by place, and what they leave empty goes to the best sellers. Both periods had been looked at before. `marketplace` and `otto` are one visitor in eight.", "",
            "| set | period | today's best request | rows of all products | of all, but only bought ones shown | of bought ones alone | the same, 28 days | pages whose product was bought before |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    size = []
    for name in ("cosmetics", "events", "retailrocket", "marketplace", "otto"):
        for period in (0, 1):
            got, page, events, took, peak, products = counted(work, name, period)
            text.append(f"| {name} | {('earlier', 'last')[period]} | " + " | ".join(f"{x:.3f}" for x in got) + f" | {page:.1%} |")
        size.append(f"| {name} | {events:,} | {products:,} | {200 * (products + 1) / 1e6:.0f} | {took:.0f} | {peak / 1e9:.1f} |")
        print(text[-1], flush=True)
    v.sh.write(out, [*text, "", "What the rows of bought products take before the last period: 50 numbers of four bytes for each product, counted by numpy on one core of four. Reading a shop's file is not in the time.", "",
                     "| set | products looked at, each once in a visit | products bought before | megabytes | seconds | gigabytes of memory at the peak |", "|---|---:|---:|---:|---:|---:|", *size])


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
