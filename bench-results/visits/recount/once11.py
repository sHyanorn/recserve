"""Rule 11 (rules.md): NEW against RIVAL, both against SHOP, NEW against D373. argv: back (28 = the days before, to compare with fills.md alone; 0 = the period, once), folder of r_*.pkl, out.tsv, sets."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
back, folder, N = int(sys.argv[1]), sys.argv[2], sys.argv[4:]; f = open(sys.argv[3], "w"); f.write("\t".join(["set", "way", "against", "places", "next", "of_100", "of_100_against", "change", "low", "high"]) + "\n"); G_ = {}; W = {"NEW": NEW, "RIVAL": RIVAL, "SHOP": SHOP, "D373": D373}; PAIRS = (("NEW", "RIVAL"), ("NEW", "SHOP"), ("RIVAL", "SHOP"), ("NEW", "D373"))
for x in N:
    s = Set(f"{folder}/r_{x}_{back}.pkl"); assert s.traits["back"] == back; it = s.ctx[s.cptr[:-1]]; out = {k: way(s, **w) for k, w in W.items()}; print(f"{x}: persons {s.asked} pages {len(it)} | page's product has a row of step 1 {(np.diff(s.R['together'][0])[it] > 0).mean():.1%}", flush=True)
    for k in (4, 10):
        r = {m: found(s, o, k) for m, o in out.items()}
        for c, called in ((0, "with"), (1, "without")):
            for a, b in PAIRS: v = boot(r[a][c], r[b][c]); G_[x, a, b, k, called] = v; f.write("\t".join([x, a, b, str(k), called, f"{r[a][c].mean() * 100 / k:.3f}", f"{r[b][c].mean() * 100 / k:.3f}", *(f"{100 * q:+.1f}" for q in v)]) + "\n")
            print(f"   first {k:2d} {called:7s} the next product: " + " | ".join(f"{a} over {b} {show(G_[x, a, b, k, called])}" for a, b in PAIRS), flush=True)
mean = lambda a, b, k, c: np.exp(np.mean([np.log1p(G_[x, a, b, k, c][0]) for x in N])) - 1
for c in ("with", "without"): print(f"geometric means of {len(N)}, {c} the next product:", {f"{a} over {b}": {k: f"{mean(a, b, k, c):+.1%}" for k in (4, 10)} for a, b in PAIRS})
if not back: print("the line of rule8:", "passed" if all(mean("NEW", "RIVAL", k, "with") >= .1 and all(G_[x, "NEW", "RIVAL", k, "with"][2] >= 0 for x in N) for k in (4, 10)) else "NOT passed")
