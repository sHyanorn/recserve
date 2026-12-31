"""Rule 13 (rules.md) at the five sets, in the period: a page that knows its own product alone, so that what the visit has looked at stays in the lists. argv: folder of r_*.pkl, out.tsv, sets."""
import sys, copy; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
WAYS = {"NEW": NEW, "RIVAL": RIVAL, "G": G(1)}; HEAD = ["set", "way", "against", "places", "next", "of_100", "of_100_against", "change", "low", "high"]
PAIRS = (("G", "NEW"), ("NEW", "RIVAL"), *((w, w + ", seen taken out") for w in WAYS))
def alone(s): a = copy.copy(s); a.ctx = s.ctx[s.cptr[:-1]]; a.cptr = np.arange(len(a.ctx) + 1); return a
def lists(s): a = alone(s); return {**{w: way(a, **q) for w, q in WAYS.items()}, **{w + ", seen taken out": way(s, **q) for w, q in WAYS.items()}}
if __name__ == "__main__":
    folder, N = sys.argv[1], sys.argv[3:]; f = open(sys.argv[2], "w"); f.write("\t".join(HEAD) + "\n"); A = {}
    for x in N:
        s = Set(f"{folder}/r_{x}_0.pkl"); assert s.traits["back"] == 0; out = lists(s); print(x, flush=True)
        for k in (4, 10):
            r = {w: found(s, o, k) for w, o in out.items()}
            for c, called in ((0, "with"), (1, "without")):
                for a, b in PAIRS: v = A[x, a, b, k, called] = boot(r[a][c], r[b][c]); f.write("\t".join([x, a, b, str(k), called, f"{r[a][c].mean() * 100 / k:.3f}", f"{r[b][c].mean() * 100 / k:.3f}", *(f"{100 * q:+.1f}" for q in v)]) + "\n")
                print(f"   first {k:2d} {called:7s} the next product: " + " | ".join(f"{a} over {b} {show(A[x, a, b, k, called])}" for a, b in PAIRS), flush=True)
    mean = lambda a, b, k, c: np.exp(np.mean([np.log1p(A[x, a, b, k, c][0]) for x in N])) - 1
    for c in ("with", "without"): print(f"geometric means of {len(N)}, {c} the next product:", {f"{a} over {b}": {k: f"{mean(a, b, k, c):+.1%}" for k in (4, 10)} for a, b in PAIRS})
    print("NEW over RIVAL by the line of rule 11:", "holds" if all(mean("NEW", "RIVAL", k, "with") >= .1 and all(A[x, "NEW", "RIVAL", k, "with"][2] >= 0 for x in N) for k in (4, 10)) else "DOES NOT HOLD")
