"""Rule 8 (rules.md), the period, once: the row from orders of the page's product before or with the category's best sellers, against the category's alone. argv: out.tsv, r_SET_0.pkl of each set."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round2 import *
WAYS = {"category": dict(), "A": dict(L=1), "B": dict(L=1, wc=.25), "C": dict(L=3, wc=.25), "D": dict(L=10, wc=.25)}; got, names = {}, []
f = open(sys.argv[1], "w"); f.write("\t".join(["set", "way", "places", "next", "of_100", "change", "low", "high"]) + "\n")
for path in sys.argv[2:]:
    s = Set(path); assert s.traits["back"] == 0; name = s.traits["set"]; names.append(name); a = s.R["orders"]; own = np.zeros(len(s.ptime))
    for p in range(len(own)):
        i = s.ctx[s.cptr[p]]; own[p] = min(4, len(np.setdiff1d(a[1][a[0][i]:a[0][i + 1]], s.ctx[s.cptr[p]:s.cptr[p + 1]])))
    print(f"{name}: persons {s.asked} pages {len(own)} | page's product has a row from orders {s.traits['row_from_orders']:.1%} | of the first four of A from the row {own.mean():.2f}, where there is a row {own[own > 0].mean():.2f}", flush=True)
    for k in (4, 10):
        r = {w: s.found(k, **v) for w, v in WAYS.items()}
        for x, called in ((0, "with"), (1, "without")):
            for w in WAYS:
                c = boot(r[w][x], r["category"][x]) if w != "category" else (0, 0, 0); got[name, w, k, called] = c
                f.write("\t".join([name, w, str(k), called, f"{r[w][x].mean() * 100 / k:.3f}", *(f"{100 * v:+.1f}" for v in c)]) + "\n")
            print(f"   first {k:2d}, {called:7s} the next product:", " | ".join(f"{w} {show(got[name, w, k, called])}" for w in "ABCD"), flush=True)
mean = lambda w, k, c: np.exp(np.mean([np.log1p(got[n, w, k, c][0]) for n in names])) - 1
for c in ("with", "without"): print(f"geometric means, {c} the next product:", {w: {k: f"{mean(w, k, c):+.1%}" for k in (4, 10)} for w in "ABCD"})
worth = {w: all(mean(w, k, "with") >= .1 and all(got[n, w, k, "with"][2] >= 0 for n in names) for k in (4, 10)) for w in "AB"}
print("worth building:", worth, "| B over A in the first four, points:", round(100 * (mean("B", 4, "with") - mean("A", 4, "with")), 2))
