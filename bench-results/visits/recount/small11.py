"""Small shops by rule 11 (rules.md), or with a w by rule 10-3. The customers of a set are dealt by lot into shops of about 2,000 orders (a customer's day) before the period, none in two. Each shop's rows, categories' best sellers and least numbers are of its own customers and visitors. argv: npz, shops at most, processes, out.tsv, name, and w of G for rule 10-3."""
import sys, multiprocessing as mp; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
from shop import Shop
z = np.load(sys.argv[1]); g = {k: z[k] for k in z.files}; n, cats = len(g["items"]), int(g["cc"].max()) + 1; t = g["t"] // 1000 * 1000; start = int((t.max() // DAY - 27) * DAY); u, i, k = g["u"], g["i"], g["k"]; w10 = float(sys.argv[6]) if len(sys.argv) > 6 else None; digits = np.char.str_len(g["items"].astype(str)).astype(np.int64)
b = (k == 2) & (t < start); orders = len(np.unique(u[b].astype(np.int64) * 100_000 + t[b] // DAY)); N = round(orders / 2000); of = np.random.default_rng(8).integers(0, N, int(u.max()) + 1)
WAYS = {"NEW": NEW, "RIVAL": RIVAL, "SHOP": SHOP, "D373": D373} if w10 is None else {"NEW": NEW, "G": G(w10), "E": E, "F": F}; PAIRS = (("NEW", "RIVAL"), ("NEW", "SHOP"), ("RIVAL", "SHOP"), ("NEW", "D373")) if w10 is None else (("G", "NEW"), ("E", "NEW"), ("F", "NEW"))
def one(x):
    m = np.flatnonzero(of[u] == x); U, T, I, K = u[m].astype(np.int64), t[m], i[m], k[m]; b = K == 2; o = np.lexsort((I[b], T[b], U[b]))
    s = Shop(U, T, I, np.zeros(len(U), np.int8), U[b][o], T[b][o], I[b][o], n, start, cats=cats, keep=True, cat=(g["ct"] // 1000 * 1000, g["ci"], g["cc"])); s.kind = K; s.pages(lot="study", buys_too=True, kinds=(0,))
    r = Set.__new__(Set); r.__dict__.update(s.__dict__); r.none = np.zeros(n + 1, np.int64), np.zeros(1, np.int64); e = s.bt < start; wanted = np.unique(s.ctx); r.R = {"together": together(s.bs[e], s.bi[e], n, wanted[s.bought[wanted]])}; it = s.ci[s.page]; m = (s.ct < start) & (K == 0); vw, vt, vi = s.cs[m], s.ct[m], s.ci[m]; seen = 0
    if w10 is not None:
        seq = core.visits(vw, vt); f = core.firsts(seq, vi, n) & s.bought[vi]; pw, pi = vw[f].astype(np.int64), vi[f]; people = np.bincount(np.unique(pw * n + pi) % n, minlength=n); r.R["views alone"] = core.rows(*core.pairs(seq[f], pw, pi, n), people, n, 5, 5); seen = float((np.diff(r.R["views alone"][0])[it] > 0).sum())
    who = np.unique(vw, return_inverse=True)[1] + 1; size = int((np.floor(np.log10(who)) + 1).sum() + digits[vi].sum() + 23 * len(vw)); out = [len(np.unique(s.bs[e].astype(np.int64) * 100_000 + s.bt[e] // DAY)), s.asked, len(it), float((np.diff(r.R["together"][0])[it] > 0).sum()), seen, len(vw), size, int(who.max())]
    lists = [way(r, **w) for w in WAYS.values()]
    for p in (4, 10):
        got = [found(r, l, p) for l in lists]
        for c in (0, 1): out += [float(h[c].sum()) for h in got]
    return out
if __name__ == "__main__":
    many, name, H = min(N, int(sys.argv[2])), sys.argv[5], list(WAYS)
    with mp.get_context("fork").Pool(int(sys.argv[3])) as pool: x = np.array(pool.map(one, range(many), chunksize=1))
    print(f"{name}: {many} of {N} shops, orders {x[:, 0].min():.0f} to {x[:, 0].max():.0f}, persons asked {x[:, 1].sum():.0f}; pages whose product has a row of step 1 {x[:, 3].sum() / x[:, 2].sum():.1%}" + (f", a row from views {x[:, 4].sum() / x[:, 2].sum():.1%}" if w10 is not None else "") + f" | the file of a shop, medians: lines {np.median(x[:, 5]):,.0f}, MB {np.median(x[:, 6]) / 1e6:.2f}, visitors {np.median(x[:, 7]):,.0f}; lines a visitor {x[:, 5].sum() / x[:, 7].sum():.1f}", flush=True)
    draw = np.random.default_rng(42).integers(0, many, (10_000, many)); f = open(sys.argv[4], "a"); c0 = 8
    for p in (4, 10):
        for called in ("with", "without"):
            line = []
            for a, b in PAIRS:
                y, v = x[:, c0 + H.index(a)], x[:, c0 + H.index(b)]; c = y.sum() / v.sum() - 1; lo, hi = np.quantile(y[draw].sum(1) / v[draw].sum(1) - 1, [.025, .975]); more, less = int((y > v + 1e-9).sum()), int((y < v - 1e-9).sum()); q = x[:, 1].sum() * p / 100
                line.append(f"{a} over {b} {show((c, lo, hi))} [{more} better, {many - more - less} same, {less} worse]"); f.write("\t".join([f"small shops of {name}", a, b, str(p), called, f"{y.sum() / q:.3f}", f"{v.sum() / q:.3f}", *(f"{100 * h:+.1f}" for h in (c, lo, hi)), str(more), str(many - more - less), str(less)]) + "\n")
            print(f"   first {p:2d} {called:7s} the next product: " + " | ".join(line), flush=True); c0 += len(H)
