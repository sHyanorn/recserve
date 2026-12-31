"""The choice of rule 7 (rules.md) as choose2.py makes it, by the quick lists of table2.py. argv: r_SET_28.pkl, chosen_SET.json."""
import sys, json; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from table2 import *
s = Set(sys.argv[1]); assert s.traits["back"] == 28; n = s.n; T = {}
def look(d):
    if d not in T: T[d] = best_sellers(s.ptime, s.cptr, s.ctx, s.item_cat, s.cat_ptr, s.cat_items, s.alltime, s.bought, s.st, s.sp, s.si, s.npair, n, int(d * DAY), 20)
    return T[d]
def value(L, wc, ws, days, views=None, wv=0.):
    out = lists3(s.cptr, s.ctx, s.bought, n, *look(days), *s.R["orders"], L, float(wc), float(ws), *(s.R[views] if views else s.none), float(wv)); return float((np.bincount(s.pwho, core.hits(out, s.rptr, s.right, s.nxt, 10)[0], minlength=s.asked) / s.per).mean() * 10)
def pick(ways, f):
    got = [f(w) for w in ways]; k = int(np.argmax(got)); return ways[k], got[k]
def edge(w, v, f):
    for at, more in ((1, .5), (28, 56)):
        if w["days"] == at and (x := f(dict(w, days=more))) > v: return dict(w, days=more), x
    return w, v
D, out = (1, 2, 3, 7, 14, 28), {}; f = lambda w: value(**w); by = {d: pick([dict(L=L, wc=c, ws=w, days=d) for L, c, w in GRID], f) for d in D}
top = max(v for _, v in by.values()); rank = {(L, c, w, d): i for i, (L, c, w, d) in enumerate((L, c, w, d) for L, c, w in GRID for d in D)}
w, v = min((x for x in by.values() if x[1] == top), key=lambda x: rank[tuple(x[0].values())]); w, v = edge(w, v, f); out["mix"] = w, v; print(s.traits["set"], "mix", w, round(v, 4), {d: round(x[1], 4) for d, x in by.items()}, flush=True)
for k in ("views alone", "views and baskets", "all events"):
    if k in s.R: out[k] = pick([dict(w, views=k, wv=x) for x in (FIRST, .5, 1, 2, 4, 8)], f); print("   joined,", k, out[k][0]["wv"], round(out[k][1], 4), flush=True)
g = lambda w: s.value(**w)
for nightly in (True, False):
    for cat in (False, True): out[f"sellers {'nightly' if nightly else 'live'} {'category' if cat else 'shop'}"] = x = edge(*pick([dict(fill_cat=cat, nightly=nightly, days=d) for d in D], g), g); print("   best sellers", nightly, cat, x[0]["days"], round(x[1], 4), flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
