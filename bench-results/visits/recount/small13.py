"""Rules 13 and 14 (rules.md) at the small shops, dealt as small11.py deals them, the rows of each shop's own customers and visitors. argv: npz, shops at most, processes, out of rule 13, out of rule 14, name."""
import sys, multiprocessing as mp; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from once14 import *
from window12 import table
from shop import Shop
z = np.load(sys.argv[1]); g = {k: z[k] for k in z.files}; n, cats = len(g["items"]), int(g["cc"].max()) + 1; t = g["t"] // 1000 * 1000; start = int((t.max() // DAY - 27) * DAY); u, i, k = g["u"], g["i"], g["k"]
b = (k == 2) & (t < start); orders = len(np.unique(u[b].astype(np.int64) * 100_000 + t[b] // DAY)); N = round(orders / 2000); of = np.random.default_rng(8).integers(0, N, int(u.max()) + 1); H = [*WAYS, *(w + ", seen taken out" for w in WAYS)]
def one(x):
    m = np.flatnonzero(of[u] == x); U, T, I, K = u[m].astype(np.int64), t[m], i[m], k[m]; b = K == 2; o = np.lexsort((I[b], T[b], U[b]))
    s = Shop(U, T, I, np.zeros(len(U), np.int8), U[b][o], T[b][o], I[b][o], n, start, cats=cats, keep=True, cat=(g["ct"] // 1000 * 1000, g["ci"], g["cc"])); s.kind = K; s.pages(lot="study", buys_too=True, kinds=(0,))
    r = Set.__new__(Set); r.__dict__.update(s.__dict__); r.none = np.zeros(n + 1, np.int64), np.zeros(1, np.int64); e = s.bt < start; wanted = np.unique(s.ctx); r.R = {"together": together(s.bs[e], s.bi[e], n, wanted[s.bought[wanted]])}; it = s.ci[s.page]; m = (s.ct < start) & (K == 0); vw, vt, vi = s.cs[m].astype(np.int64), s.ct[m], s.ci[m]; W = {}
    for d in OLD: m = vt < start - d * DAY; W[d] = table(vw[m], vt[m], vi[m], s.bought, n)
    r.R["views alone"] = W[0]; got = list(lists(r).values()); a = alone(r)
    for d in OLD[1:]: a.R["views alone"] = W[d]; got.append(way(a, **G(1)))
    r.R["views alone"] = W[0]; return [s.asked, len(it), *(float((np.diff(W[d][0])[it] > 0).sum()) for d in OLD), *(float(v.sum()) for p in (4, 10) for o in got for v in found(r, o, p))]
if __name__ == "__main__":
    many, name = min(N, int(sys.argv[2])), "small shops of " + sys.argv[6]
    with mp.get_context("fork").Pool(int(sys.argv[3])) as pool: x = np.array(pool.map(one, range(many), chunksize=1))
    draw = np.random.default_rng(42).integers(0, many, (10_000, many)); f, h = (open(p, "a") for p in sys.argv[4:6]); c0 = 2 + len(OLD); has = {d: x[:, 2 + j].sum() / x[:, 1].sum() for j, d in enumerate(OLD)}
    if not f.tell(): f.write("\t".join([*HEAD, "better", "same", "worse"]) + "\n"); h.write("\t".join([*HEAD14, "better", "same", "worse"]) + "\n")
    change = lambda y, v: (y.sum() / v.sum() - 1, *np.quantile(y[draw].sum(1) / v[draw].sum(1) - 1, [.025, .975])); count = lambda y, v: (int((y > v + 1e-9).sum()), many - int((y > v + 1e-9).sum()) - int((y < v - 1e-9).sum()), int((y < v - 1e-9).sum()))
    print(f"{name}: {many} of {N}, persons asked {x[:, 0].sum():.0f}; pages with a row from views", {d: f"{q:.1%}" for d, q in has.items()}, flush=True)
    for p in (4, 10):
        q = x[:, 0].sum() * p / 100; names = [*H, *OLD[1:]]; r = {(w, c): x[:, c0 + 2 * j + c] for j, w in enumerate(names) for c in (0, 1)}; c0 += 2 * len(names)
        for c, called in ((0, "with"), (1, "without")):
            line = []
            for a, b in PAIRS: y, v = r[a, c], r[b, c]; w = change(y, v); line.append(f"{a} over {b} {show(w)}"); f.write("\t".join([name, a, b, str(p), called, f"{y.sum() / q:.3f}", f"{v.sum() / q:.3f}", *(f"{100 * e:+.1f}" for e in w), *map(str, count(y, v))]) + "\n")
            print(f"   first {p:2d} {called:7s} the next product: " + " | ".join(line), flush=True)
        y = {d: r["G" if not d else d, 0] for d in OLD}; tell(h, name, p, {d: (*change(v, r["NEW", 0]), v.sum() / q) for d, v in y.items()}, {d: change(v, y[0]) for d, v in y.items()}, has, {d: count(v, r["NEW", 0]) for d, v in y.items()})
