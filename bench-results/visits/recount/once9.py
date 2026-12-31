"""Rule 9 (rules.md): one fixed setting for every shop, the mix of the last ten (category 1/4, 14 days) with the rows from views alone x w. argv: choose | once, folder of r_*.pkl, fixed.json, out.tsv."""
import sys, json; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round2 import *
N = ("events", "retailrocket", "cosmetics", "marketplace", "yoochoose"); step, folder, fixed = sys.argv[1:4]; F = dict(L=10, wc=.25, ws=0, days=14); E = lambda w: dict(F, views="views alone", wv=w); gm = lambda v: float(np.exp(np.mean(np.log(v))))
if step == "choose":
    S = [Set(f"{folder}/r_{x}_28.pkl") for x in N]; assert all(s.traits["back"] == 28 for s in S); got = {}
    for w in (.5, 1, 2, 4, 8): got[w] = [s.value(**E(w)) for s in S]; print("w", w, [round(v, 4) for v in got[w]], "geometric mean", round(gm(got[w]), 5), flush=True)
    print("without the rows", [round(s.value(**F), 4) for s in S]); w = max(got, key=lambda k: gm(got[k])); json.dump({"w": w, "before": {str(k): v for k, v in got.items()}}, open(fixed, "w")); print("chosen w", w)
else:
    w = json.load(open(fixed))["w"]; f = open(sys.argv[4], "w"); f.write("\t".join(["set", "places", "next", "E_of_100", "own_mix_of_100", "fixed_mix_of_100", "over_own_mix", "low", "high", "over_fixed_mix", "low", "high"]) + "\n"); G = {}
    out = __file__.rsplit("/", 2)[0] + "/out/"
    for x in N:
        s = Set(f"{folder}/r_{x}_0.pkl"); assert s.traits["back"] == 0; own = json.load(open(f"{out}chosen_{x}.json"))["mix"][0]
        for k in (4, 10):
            e, m, d = s.found(k, **E(w)), s.found(k, **own), s.found(k, **F)
            for c, called in ((0, "with"), (1, "without")):
                a, b = boot(e[c], m[c]), boot(e[c], d[c]); G[x, k, called] = a[0], b[0]; f.write("\t".join([x, str(k), called, *(f"{v[c].mean() * 100 / k:.3f}" for v in (e, m, d)), *(f"{100 * v:+.1f}" for v in (*a, *b))]) + "\n")
                print(f"{x:13s} first {k:2d} {called:7s} the next product: over the shop's own mix {show(a)} | over the fixed mix {show(b)}", flush=True)
    for k in (4, 10):
        for called in ("with", "without"): print(f"geometric mean, first {k}, {called} the next product: over own {np.exp(np.mean([np.log1p(G[x, k, called][0]) for x in N])) - 1:+.1%}, over the fixed {np.exp(np.mean([np.log1p(G[x, k, called][1]) for x in N])) - 1:+.1%}")
