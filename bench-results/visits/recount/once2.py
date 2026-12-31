"""Rule 7 (rules.md), the period, once, with what choose2.py or choose3.py chose before it. argv: r_SET_0.pkl, chosen_SET.json."""
import sys, json; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round2 import *
s = Set(sys.argv[1]); C = {k: v[0] for k, v in json.load(open(sys.argv[2])).items()}; assert s.traits["back"] == 0; m = C["mix"]
ROW = "row of the page's product, then category"
W = {"mix": m, "registered mix, 14 days": dict(L=10, wc=.5), "category, 14 days (0.7.0 shows it)": dict(), ROW: dict(L=1)}
src = [k for k in ("views and baskets", "views alone", "all events") if k in s.R]
for k in src: W |= {f"{k}: rows, 14 days": dict(views=k, wv=1), f"{k}: rows, chosen window": dict(views=k, wv=1, days=m["days"]), f"{k}: joined": C[k]}
for k, w in C.items():
    if k.startswith("sellers"): W |= {k: w, k + " base": dict(w, days=30 if w["nightly"] else 14)}
r = {k: s.found(**w) for k, w in W.items()}; f = {k: s.found(4, **w)[0] for k, w in W.items() if "sellers" not in k}
print("==", s.traits["set"], s.asked, "persons", len(s.ptime), "pages; the mix chosen before:", m)
for k in W:
    if "sellers" in k: continue
    print(f"{k:42s} {r[k][0].mean()*10:.3f} | over the mix {show(boot(r[k][0], r['mix'][0]))} | w/o next {show(boot(r[k][1], r['mix'][1], 0))} | first four {show(boot(f[k], f['mix'], 0))}", flush=True)
for k in src: print(f"{k}: joined {('rows first' if C[k]['wv'] == FIRST else 'weight ' + str(C[k]['wv']))} | over the registered mix {show(boot(r[k + ': joined'][0], r['registered mix, 14 days'][0], 0))} | over the category's list {show(boot(r[k + ': joined'][0], r['category, 14 days (0.7.0 shows it)'][0], 0))} | over the row and category {show(boot(r[k + ': joined'][0], r[ROW][0], 0))}", flush=True)
for k, w in C.items():
    if k.startswith("sellers"): print(f"{k:26s} {w['days']} days {r[k][0].mean()*10:.3f} against {r[k + ' base'][0].mean()*10:.3f} of {30 if w['nightly'] else 14} days: {show(boot(r[k][0], r[k + ' base'][0]))}", flush=True)
