"""Rule 12 (rules.md) at the five sets, in the period: G and E with the rows from the views of 14, 28, 56 and all days, against NEW and against all days. argv: folder of r_*.pkl and w_*.pkl, out.tsv, sets."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
D = (14, 28, 56, 0); HEAD = ["set", "way", "days", "places", "of_100", "over_NEW", "low", "high", "part_of_all", "over_all_days", "low_all", "high_all", "pages_with_a_row", "lines", "visitors", "MB"]
def tell(f, x, k, C, V, has, size, better=None):
    """C[way, days] = change over NEW with its interval, V the same over all days."""
    for w in ("G", "E"):
        for d in D: c, v = C[w, d], V[w, d]; f.write("\t".join([x, w, str(d or "all"), str(k), f"{c[3]:.3f}", *(f"{100 * q:+.1f}" for q in c[:3]), f"{c[0] / C[w, 0][0]:.2f}", *(f"{100 * q:+.1f}" for q in v), f"{100 * has[d]:.1f}", *map(str, size[d][:2]), f"{size[d][2] / 1e6:.2f}", *(map(str, better[w, d]) if better else [])]) + "\n")
        print(f"   first {k:2d} {w}: " + " | ".join(f"{d or 'all'} {show(C[w, d][:3])} {C[w, d][0] / C[w, 0][0]:.0%} of all" for d in D), flush=True)
if __name__ == "__main__":
    folder, N = sys.argv[1], sys.argv[3:]; f = open(sys.argv[2], "w"); f.write("\t".join(HEAD) + "\n"); A = {}
    for x in N:
        s, W = Set(f"{folder}/r_{x}_0.pkl"), pickle.load(open(f"{folder}/w_{x}.pkl", "rb")); assert s.traits["back"] == 0 and np.array_equal(W[0][0][1], s.R["views alone"][1]); it = s.ctx[s.cptr[:-1]]; new, out, has, size = way(s, **NEW), {}, {}, {}
        for d in D:
            s.R["views alone"], size[d], _ = W[d]; has[d] = float((np.diff(W[d][0][0])[it] > 0).mean())
            for w, q in (("G", G(1)), ("E", E)): out[w, d] = way(s, **q)
        print(f"{x}: pages whose product has a row from views " + ", ".join(f"{d or 'all'} {has[d]:.1%} ({size[d][2] / 1e6:,.1f} MB)" for d in D), flush=True)
        for k in (4, 10):
            r = {q: found(s, o, k)[0] for q, o in out.items()}; n = found(s, new, k)[0]; C = {q: (*boot(v, n), v.mean() * 100 / k) for q, v in r.items()}; V = {q: boot(v, r[q[0], 0]) for q, v in r.items()}; tell(f, x, k, C, V, has, size); A.update({(x, k, *q): c[0] for q, c in C.items()})
    gm = lambda k, w, d: float(np.exp(np.mean([np.log1p(A[x, k, w, d]) for x in N])) - 1)
    print(f"geometric means of {len(N)} over NEW:")
    for w in ("G", "E"):
        for k in (4, 10): print(f"   {w} first {k}: " + " | ".join(f"{d or 'all'} {gm(k, w, d):+.1%}, {gm(k, w, d) / gm(k, w, 0):.0%} of all" for d in D))
