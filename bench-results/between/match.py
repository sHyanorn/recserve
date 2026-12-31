"""A reader's table of what a bundle some days old finds (docs/DECISIONS.md, D463), by the replay of tools/bundle/between.py: four products a customer, new
ones, without `own`, asked at four moments a week apart.

usage: uv run --project tools/bundle --locked --with openpyxl==3.1.5 python -I match.py TOOLS WORK

TOOLS is tools/bundle, and WORK a directory of shops.py, which downloads the orders into it. A line gives for each day of asking, 0 to 3, how many were asked
for and their right products: by the bundle as asked that day, as asked at its export, and the best sellers of that day as it knows them.
"""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, sys.argv[1])
import between as B
import shops
W = pathlib.Path(sys.argv[2]); B.K = 4

def rows_of(name):
    first = shops.ms(shops.SHOPS[name].test)
    return sorted(shops.lines(W, name, first + 4 * B.WEEK), key=lambda r: r[2]), first

def one(a):
    name, i = a
    rows, first = rows_of(name); end = first + i * B.WEEK
    known = [r for r in rows if end - B.ba.EXPORT <= r[2] < end]
    b = B.Bundle(known).ready(known); out = {}
    for j in range(i, 4):
        ts = first + j * B.WEEK
        shop = B.Shop(known, rows, rows, end, set()); B.ASKED = 1 << 30
        m = B.moment(shop, ts, 1)
        past = B.histories(known, b.ix, set(m.users))
        live = B.Live(b, b.state, ts); at_export = B.Live(b, b.state, end)
        def new(l, t): return sum(B.right(m, u, B.listed(b, l, *past(u, t), t)[0], b.raw)[0] for u in m.users)
        out[j] = len(m.users), new(live, ts), new(at_export, end), sum(B.right(m, u, live.best[:4], b.raw)[0] for u in m.users)
    print(name, i, out, flush=True)
    return name, i, out

if __name__ == "__main__":
    for n in ("uci", "electronics"): rows_of(n)
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(one, [(n, i) for n in ("uci", "electronics") for i in range(4)]))
    got = {(n, i): o for n, i, o in res}
    for n in ("uci", "electronics"):
        for d in (1, 2, 3):
            js = range(d, 4); N = sum(got[n, j][j][0] for j in js)
            f = lambda x: 100 * x / (4 * N)
            print(n, 7 * d, len(js), N, "of the day %.3f, old as asked today %.3f, old as asked at the export %.3f, best sellers of the day %.3f" % (
                f(sum(got[n, j][j][1] for j in js)), f(sum(got[n, j - d][j][1] for j in js)), f(sum(got[n, j - d][j][2] for j in js)), f(sum(got[n, j][j][3] for j in js))))
