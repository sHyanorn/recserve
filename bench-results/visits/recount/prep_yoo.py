"""Build once, keep what the counts need. argv: yoo.npz, out.pkl, last day's offset in days (0 = the registered period, 28 = the 28 days before it)."""
import sys, pickle, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import core
from core import DAY
from shop import Shop
z = np.load(sys.argv[1]); g = {k: z[k] for k in z.files}; back = int(sys.argv[3])
last = int(max(g["ct"].max(), g["bt"].max())); start = int((last // DAY - 27 - back) * DAY); end = start + 28 * DAY if back else None
s = Shop(g["cs"], g["ct"], g["ci"], g["cc"], g["bs"], g["bt"], g["bi"], len(g["items"]), start, end); del g
print("period", np.datetime64(start, "ms"), "to", np.datetime64(end or last, "ms"), "build clicks", (s.ct < start).sum(), "purchases", (s.bt < start).sum())
c32 = lambda x: tuple(v.astype(np.int32) for v in x)
R = {}
v = s.view_pairs(); R["views"] = c32(v)
if not back:
    v = s.view_pairs(filter_first=False); R["views_filter_after"] = c32(v)
del v
R["orders_times"] = c32(s.order_pairs()); R["orders_sessions"] = c32(s.order_pairs(by_person=True)); R["orders_once"] = c32(s.order_pairs(by_person=True, once=True))
# the clicks of the build are not needed any more
k = s.ct >= start
s.cs, s.ct, s.ci, s.cc, s.visit = s.cs[k], s.ct[k], s.ci[k], s.cc[k], s.visit[k]
s.build_buys = (s.bs[s.bt < start].astype(np.int32), s.bt[s.bt < start], s.bi[s.bt < start])
pickle.dump((s, R), open(sys.argv[2], "wb"), protocol=5)
print({k: len(v[0]) for k, v in R.items()}, "pairs with 5 sessions", (R["views"][2] >= 5).mean())
