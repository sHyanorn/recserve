"""Rule 10-3 (rules.md): G, E and F against NEW. argv: choose | once, folder of r_*.pkl, g.json, out.tsv."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
N = ("events", "retailrocket", "cosmetics", "marketplace", "yoochoose"); step, folder, chosen = sys.argv[1:4]; gm = lambda v: float(np.exp(np.mean(np.log(v))))
if step == "choose":
    S = [Set(f"{folder}/r_{x}_28.pkl") for x in N]; assert all(s.traits["back"] == 28 for s in S); ten = lambda s, **w: float(found(s, way(s, **w), 10)[0].mean() * 10); got = {w: [ten(s, **G(w)) for s in S] for w in (.5, 1, 2, 4, 8)}
    print("NEW", [round(ten(s, **NEW), 4) for s in S]); w = max(got, key=lambda k: gm(got[k]))
    for k, v in got.items(): print("w", k, [round(x, 4) for x in v], "geometric mean", round(gm(v), 5), flush=True)
    json.dump({"w": w, "before": {str(k): v for k, v in got.items()}}, open(chosen, "w")); print("chosen w", w)
else:
    w = json.load(open(chosen))["w"]; f = open(sys.argv[4], "w"); f.write("\t".join(["set", "way", "against", "places", "next", "of_100", "of_100_against", "change", "low", "high"]) + "\n"); R = {}; W = {"NEW": NEW, "G": G(w), "E": E, "F": F, "E, the rows of rule9": E_OLD}
    for x in N:
        s = Set(f"{folder}/r_{x}_0.pkl"); assert s.traits["back"] == 0; it = s.ctx[s.cptr[:-1]]; a, v = np.diff(s.R["together"][0])[it] > 0, np.diff(s.R["views alone"][0])[it] > 0; out = {k: way(s, **q) for k, q in W.items()}
        print(f"{x}: pages whose product has a row of step 1 {a.mean():.1%}, from views {v.mean():.1%}, from views and none of step 1 {(v & ~a).mean():.1%}", flush=True)
        for k in (4, 10):
            r = {m: found(s, o, k) for m, o in out.items()}
            for c, called in ((0, "with"), (1, "without")):
                f.write("\t".join([x, "NEW", "-", str(k), called, f"{r['NEW'][c].mean() * 100 / k:.3f}", *["-"] * 4]) + "\n")
                for m in list(W)[1:]: b = boot(r[m][c], r["NEW"][c]); R[x, m, k, called] = b; f.write("\t".join([x, m, "NEW", str(k), called, f"{r[m][c].mean() * 100 / k:.3f}", f"{r['NEW'][c].mean() * 100 / k:.3f}", *(f"{100 * q:+.1f}" for q in b)]) + "\n")
                print(f"   first {k:2d} {called:7s} the next product: NEW {r['NEW'][c].mean() * 100 / k:.3f} of 100 | " + " | ".join(f"{m} {show(R[x, m, k, called])}" for m in list(W)[1:]), flush=True)
    for called in ("with", "without"): print(f"geometric means over NEW, {called} the next product:", {m: {k: f"{np.exp(np.mean([np.log1p(R[x, m, k, called][0]) for x in N])) - 1:+.1%}" for k in (4, 10)} for m in list(W)[1:]})
