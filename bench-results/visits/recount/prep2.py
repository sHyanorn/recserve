"""For rule 7 (rules.md) and those after it: one set, one period, made small. argv: set (or yoochoose), npz (or pkl of prep_yoo.py), out.pkl, back in days (0 the last 28 days, 28 those before)."""
import sys, pickle, numpy as np; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import core
from core import DAY
from shop import Shop
name, src, out, back = *sys.argv[1:4], int(sys.argv[4])
class Small: pass
def orders(w, t, d, n, people):
    """0.6.0's rows from orders: a customer's day is an order; pairs of five customers, with five who bought the first alone."""
    q = t // DAY; w, d = w.astype(np.int64), d.astype(np.int64); o = np.lexsort((d, q, w)); w, q, d = w[o], q[o], d[o]
    m = np.ones(len(w), bool); m[1:] = (w[1:] != w[:-1]) | (q[1:] != q[:-1]) | (d[1:] != d[:-1]); w, q, d = w[m], q[m], d[m]
    a, c, x = core.pairs(w, w, d, n, by_person=False); y = core.pairs(w, w, d, n)[2]; ok = (y >= 5) & (people[a] - y >= 5)
    size = np.unique(np.stack([w, q]), axis=1, return_counts=True)[1]
    return core.rows(a[ok], c[ok], x[ok], people, n), core.rows(a, c, x, people, n), size
R = {}
if name == "yoochoose":
    s, old = pickle.load(open(src, "rb")); n = s.n
    R["views alone"] = core.rows(*(np.asarray(x).astype(np.int64) for x in old["views"]), n, 5, 5); del old
    s.pages(lot="study", buys_too=True); R["orders"], R["orders any"], size = orders(*s.build_buys, n, s.alltime); looks = {}
else:
    z = np.load(src); g = {k: z[k] for k in z.files}; n, cats = len(g["items"]), int(g["cc"].max()) + 1
    t = g["t"] // 1000 * 1000; start = int((t.max() // DAY - 27 - back) * DAY); end = start + 28 * DAY; keep = t < end
    u, t, i, k = g["u"][keep].astype(np.int64), t[keep], g["i"][keep], g["k"][keep]; b = k == 2; bs, bt, bi = u[b], t[b], i[b]; o = np.lexsort((bi, bt, bs))
    s = Shop(u, t, i, np.zeros(len(u), np.int8), bs[o], bt[o], bi[o], n, start, cats=cats, keep=True, cat=(g["ct"] // 1000 * 1000, g["ci"], g["cc"])); del u, i, g, bs, bt, bi, o
    s.kind = k; e = s.bt < start; R["orders"], R["orders any"], size = orders(s.bs[e], s.bt[e], s.bi[e], n, s.alltime)
    for called, kinds in (("views alone", (0,)), ("views and baskets", (0, 1)), ("all events", (0, 1, 2))):
        m = (s.ct < start) & np.isin(k, kinds); w, x, y = s.cs[m], s.ct[m], s.ci[m]
        v = core.visits(w, x); one = core.firsts(v, y, n) & s.bought[y]; v, w, y = v[one], w[one], y[one]
        p = np.bincount(np.unique(w.astype(np.int64) * n + y) % n, minlength=n); a, c, q = core.pairs(v, w, y, n); R[called] = core.rows(a, c, q, p, n, 5, 5); del a, c, q, v, w, x, y
    looks = {x: int(((s.ct < start) & (k == j)).sum()) for j, x in enumerate(("views", "baskets", "purchases"))}
    s.pages(lot="study", buys_too=True, kinds=(0,))
it = s.ci[s.page]; have = s.item_cat[s.bought]; c = np.bincount(have, minlength=2)[1:]; c = c[c > 0]; row = lambda r: float((np.diff(r[0])[it] > 0).mean()); days = (s.start - s.st.min()) / DAY
near = [s.item_cat[j] == s.pcat[p] and s.pcat[p] > 0 for p in range(len(it)) for j in s.right[s.rptr[p]:s.rptr[p + 1]] if s.bought[j]]
s.traits = dict(set=name, back=back, start=str(np.datetime64(s.start, "ms"))[:10], persons=s.asked, pages=len(it), looks=looks, bought=int(s.bought.sum()), categories=len(c), products_in_a_category=float(np.median(c)), products_in_the_pages_category=float(np.median(np.bincount(have, minlength=int(s.item_cat.max()) + 1)[s.pcat[s.pcat > 0]])),
    looked_in_visit=float(np.diff(s.cptr).mean()), to_find=float(np.diff(s.rptr).mean()), page_with_something_to_find=float((np.diff(s.rptr) > 0).mean()), found_products_known=float(s.bought[s.right].mean()), in_the_pages_category=float(np.mean(near)),
    products_in_an_order=float(size.mean()), orders_with_two=float((size > 1).mean()), orders_a_day=len(size) / days, row_from_orders=row(R["orders"]), rows={x: row(r) for x, r in R.items()})
a = Small(); m = s.st >= s.start - 62 * DAY; _, a.sp = np.unique(s.sp[m], return_inverse=True); a.st, a.si, a.npair = s.st[m], s.si[m], int(a.sp.max()) + 1
for x in "n start ptime cptr ctx pcat item_cat cat_ptr cat_items alltime bought rptr right nxt pwho per asked traits".split(): setattr(a, x, getattr(s, x))
pickle.dump((a.__dict__, R), open(out, "wb"), protocol=5); print(s.traits, flush=True)
