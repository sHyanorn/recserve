"""marketplace.npz with each product's latest category before both periods; market_join.py keeps the one before the last period alone. argv: folder of months, marketplace.npz, out.npz."""
import sys, numpy as np
src, old, out = sys.argv[1:]; M = ("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan", "2020-Feb", "2020-Mar", "2020-Apr")
z = np.load(old); items = z["items"]; li, lt, lc = (np.concatenate([np.load(f"{src}/{m}.npz")[x] for m in M]) for x in ("li", "lt", "lc"))
h = np.isin(li, items); li, lt, lc = li[h], lt[h].astype(np.int64), lc[h]; o = np.lexsort((lt, li)); li, lt, lc = li[o], lt[o], lc[o]; got = []
for start in (1585872000 - 28 * 86400, 1585872000):
    k = np.flatnonzero(lt < start); a = li[k]; got.append(k[np.append(a[1:] != a[:-1], True)])
k = np.concatenate(got); now = got[1]; ids = np.unique(lc)
assert np.array_equal(np.searchsorted(items, li[now]), z["ci"]) and np.array_equal(lt[now] * 1000, z["ct"]); print("products with a category before each period", [len(x) for x in got])
np.savez(out, **{x: z[x] for x in "utik"}, items=items, ct=lt[k] * 1000, ci=np.searchsorted(items, li[k]).astype(np.int32), cc=(np.searchsorted(ids, lc[k]) + 1).astype(np.int32))
