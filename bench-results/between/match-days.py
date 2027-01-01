"""A reader's figures of what a bundle finds on each day after its export (docs/DECISIONS.md, D463), by the replay of tools/bundle/between.py: four products a
customer, new ones, without `own`, bought in the week from that day on.

usage: uv run --project tools/bundle --locked --with openpyxl==3.1.5 python -I match-days.py TOOLS WORK

TOOLS and WORK are match.py's. A line is a day of a shop, over its exports together: right of 100 shown as asked that day, as asked at the export, and
of the four products that the most customers bought in the 14 days before that day.
"""
import pathlib
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, sys.argv[1])
import between as B
import shops

W, B.K, B.ASKED = pathlib.Path(sys.argv[2]), 4, 1 << 30
DAYS, EXPORTS = (0, 2, 4, 6, 8, 10, 11, 12, 13, 14), {"uci": 3, "electronics": 2}


def rows_of(name):
    first = shops.ms(shops.SHOPS[name].test)
    return sorted(shops.lines(W, name, first + 5 * B.WEEK), key=lambda r: r[2]), first


def one(a):
    name, i = a
    rows, first = rows_of(name)
    end = first + i * B.WEEK
    known, out = [r for r in rows if end - B.ba.EXPORT <= r[2] < end], []
    b, shop = B.Bundle(known).ready(known), B.Shop(known, rows, rows, end, set())
    old = B.Live(b, b.state, end)
    for day in DAYS:
        ts = end + day * B.DAY
        m, live = B.moment(shop, ts, 1), B.Live(b, b.state, ts)
        past = B.histories(known, b.ix, set(m.users))
        new = lambda live, t: sum(B.right(m, u, B.listed(b, live, *past(u, t), t)[0], b.raw)[0] for u in m.users)
        sold = Counter(i for _, i in {(u, i) for u, i, t in rows if ts - 14 * B.DAY <= t < ts})
        best = set(sorted(sold, key=lambda i: (-sold[i], i))[:4])
        out.append((4 * len(m.users), new(live, ts), new(old, end), sum(len(best & m.wanted[u] - m.had[u]) for u in m.users)))
    return out


if __name__ == "__main__":
    for name in EXPORTS:
        rows_of(name)
    jobs = [(name, i) for name, n in EXPORTS.items() for i in range(n)]
    with ProcessPoolExecutor(4) as ex:
        got = dict(zip(jobs, ex.map(one, jobs)))
    for name, n in EXPORTS.items():
        for k, day in enumerate(DAYS):
            shown, *right = (sum(x) for x in zip(*(got[name, i][k] for i in range(n))))
            print(f"{name} {day}: {' / '.join(f'{100 * x / shown:.3f}' for x in right)}", flush=True)
