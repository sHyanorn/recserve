"""Rule 12 (rules.md) at the small shops, dealt as small11.py deals them, the rows from views of each shop's own visitors. argv: npz, shops at most, processes, out.tsv, name."""
import sys, multiprocessing as mp; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from once12 import *
from window12 import table, size
from shop import Shop
z = np.load(sys.argv[1]); g = {k: z[k] for k in z.files}; n, cats = len(g["items"]), int(g["cc"].max()) + 1; t = g["t"] // 1000 * 1000; start = int((t.max() // DAY - 27) * DAY); u, i, k = g["u"], g["i"], g["k"]; digits = np.char.str_len(g["items"].astype(str)).astype(np.int64)
b = (k == 2) & (t < start); orders = len(np.unique(u[b].astype(np.int64) * 100_000 + t[b] // DAY)); N = round(orders / 2000); of = np.random.default_rng(8).integers(0, N, int(u.max()) + 1); H = [("NEW", 0)] + [(w, d) for w in "GE" for d in D]
def one(x):
    m = np.flatnonzero(of[u] == x); U, T, I, K = u[m].astype(np.int64), t[m], i[m], k[m]; b = K == 2; o = np.lexsort((I[b], T[b], U[b]))
    s = Shop(U, T, I, np.zeros(len(U), np.int8), U[b][o], T[b][o], I[b][o], n, start, cats=cats, keep=True, cat=(g["ct"] // 1000 * 1000, g["ci"], g["cc"])); s.kind = K; s.pages(lot="study", buys_too=True, kinds=(0,))
    r = Set.__new__(Set); r.__dict__.update(s.__dict__); r.none = np.zeros(n + 1, np.int64), np.zeros(1, np.int64); e = s.bt < start; wanted = np.unique(s.ctx); r.R = {"together": together(s.bs[e], s.bi[e], n, wanted[s.bought[wanted]])}; it = s.ci[s.page]; m = (s.ct < start) & (K == 0); vw, vt, vi = s.cs[m].astype(np.int64), s.ct[m], s.ci[m]; out, lists = [s.asked, len(it)], [way(r, **NEW)]
    for d in D: m = vt >= start - d * DAY if d else np.ones(len(vt), bool); R = table(vw[m], vt[m], vi[m], s.bought, n); out += [float((np.diff(R[0])[it] > 0).sum()), *size(vw[m], vi[m], digits)]; r.R[d] = R
    for q in (G(1), E):
        for d in D: r.R["views alone"] = r.R[d]; lists.append(way(r, **q))
    return out + [float(found(r, l, p)[0].sum()) for p in (4, 10) for l in lists]
if __name__ == "__main__":
    many, name = min(N, int(sys.argv[2])), sys.argv[5]
    with mp.get_context("fork").Pool(int(sys.argv[3])) as pool: x = np.array(pool.map(one, range(many), chunksize=1))
    has = {d: x[:, 2 + 4 * j].sum() / x[:, 1].sum() for j, d in enumerate(D)}; sizes = {d: tuple(int(np.median(x[:, 3 + 4 * j + a])) for a in range(3)) for j, d in enumerate(D)}
    print(f"{name}: {many} of {N} shops, persons asked {x[:, 0].sum():.0f}; pages whose product has a row from views " + ", ".join(f"{d or 'all'} {has[d]:.1%} (median {sizes[d][0]:,} lines, {sizes[d][2] / 1e6:.2f} MB)" for d in D), flush=True)
    draw = np.random.default_rng(42).integers(0, many, (10_000, many)); f = open(sys.argv[4], "a"); c0 = 18
    if not f.tell(): f.write("\t".join([*HEAD, "better", "same", "worse"]) + "\n")
    change = lambda y, v: (y.sum() / v.sum() - 1, *np.quantile(y[draw].sum(1) / v[draw].sum(1) - 1, [.025, .975]))
    for p in (4, 10):
        r = {q: x[:, c0 + j] for j, q in enumerate(H)}; c0 += len(H); new = r.pop(("NEW", 0)); C = {q: (*change(y, new), y.sum() / x[:, 0].sum() * 100 / p) for q, y in r.items()}; V = {q: change(y, r[q[0], 0]) for q, y in r.items()}; more = {q: (a := int((y > new + 1e-9).sum()), many - a - (c := int((y < new - 1e-9).sum())), c) for q, y in r.items()}; tell(f, f"small shops of {name}", p, C, V, has, sizes, more)
