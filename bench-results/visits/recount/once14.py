"""Rule 14 (rules.md) at the five sets, in the period: G with the rows from all views up to 0, 1, 7 and 28 days before the build, against NEW, by the lists of rule 13. argv: folder of r_*.pkl and v_*.pkl, out.tsv, sets."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from once13 import *
from prep14 import OLD
HEAD14 = ["set", "way", "days_old", "places", "of_100", "over_NEW", "low", "high", "part_left", "over_0_days_old", "low_0", "high_0", "pages_with_a_row"]
def tell(f, x, k, C, V, has, better=None):
    for d in OLD: c, v = C[d], V[d]; f.write("\t".join([x, "G", str(d), str(k), f"{c[3]:.3f}", *(f"{100 * q:+.1f}" for q in c[:3]), f"{c[0] / C[0][0]:.2f}", *(f"{100 * q:+.1f}" for q in v), f"{100 * has[d]:.1f}", *(map(str, better[d]) if better else [])]) + "\n")
    print(f"   first {k:2d}: " + " | ".join(f"{d} days old {show(C[d][:3])}, {C[d][0] / C[0][0]:.0%} left" for d in OLD), flush=True)
if __name__ == "__main__":
    folder, N = sys.argv[1], sys.argv[3:]; f = open(sys.argv[2], "w"); f.write("\t".join(HEAD14) + "\n"); A = {}
    for x in N:
        s, W = Set(f"{folder}/r_{x}_0.pkl"), pickle.load(open(f"{folder}/v_{x}.pkl", "rb")); assert s.traits["back"] == 0 and np.array_equal(W[0][1], s.R["views alone"][1]); it = s.ctx[s.cptr[:-1]]; a = alone(s); new, out = way(a, **NEW), {}
        for d in OLD: a.R["views alone"] = W[d]; out[d] = way(a, **G(1))
        has = {d: float((np.diff(W[d][0])[it] > 0).mean()) for d in OLD}; print(x, "pages with a row from views", {d: f"{h:.1%}" for d, h in has.items()}, flush=True)
        for k in (4, 10):
            n, r = found(s, new, k)[0], {d: found(s, o, k)[0] for d, o in out.items()}; C = {d: (*boot(v, n), v.mean() * 100 / k) for d, v in r.items()}; V = {d: boot(v, r[0]) for d, v in r.items()}; tell(f, x, k, C, V, has); A.update({(x, k, d): c[0] for d, c in C.items()})
    gm = lambda k, d: float(np.exp(np.mean([np.log1p(A[x, k, d]) for x in N])) - 1)
    for k in (4, 10): print(f"geometric mean of {len(N)}, first {k}: " + " | ".join(f"{d} days old {gm(k, d):+.1%}, {gm(k, d) / gm(k, 0):.0%} left" for d in OLD))
