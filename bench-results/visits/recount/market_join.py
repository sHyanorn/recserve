"""The marketplace's months as one set, one visitor in eight as the study takes them (by the visitor's place among all, from 0). argv: folder of months, out.npz."""
import sys, numpy as np
src, out = sys.argv[1:]; M = ("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan", "2020-Feb", "2020-Mar", "2020-Apr")
get = lambda m, k: np.load(f"{src}/{m}.npz")[k]
users = np.zeros(0, np.int32); items = np.zeros(0, np.int32)
for m in M: users, items = np.union1d(users, get(m, "u")), np.union1d(items, get(m, "i"))
mine = users[::8]; parts, total = [], 0
for m in M:
    u = get(m, "u"); total += len(u); at = np.minimum(np.searchsorted(mine, u), len(mine) - 1); k = np.flatnonzero(mine[at] == u)
    parts.append((at[k].astype(np.int32), get(m, "t")[k], np.searchsorted(items, get(m, "i")[k]).astype(np.int32), get(m, "k")[k])); del u, at
u, t, i, k = (np.concatenate(x) for x in zip(*parts)); del parts
o = np.lexsort((t, u)); u, t, i, k = u[o], t[o], i[o], k[o]
li, lt, lc = (np.concatenate([get(m, x) for m in M]) for x in ("li", "lt", "lc"))
h = np.isin(li, items); li, lt, lc = li[h], lt[h], lc[h]; o = np.lexsort((lt, li)); li, lt, lc = li[o], lt[o], lc[o]; e = np.append(li[1:] != li[:-1], True)
end = (int(t.max()) // 86400 + 1) * 86400; assert end - 28 * 86400 == 1585872000, end
np.savez(out, u=u, t=t.astype(np.int64) * 1000, i=i, k=k, ct=lt[e].astype(np.int64) * 1000, ci=np.searchsorted(items, li[e]).astype(np.int32), cc=(np.unique(lc[e], return_inverse=True)[1] + 1).astype(np.int32), items=items)
print("marketplace", total, "events", len(users), "visitors", len(items), "products; of one in eight", len(u), "events", len(mine), "visitors; views, baskets, purchases", np.bincount(k))
