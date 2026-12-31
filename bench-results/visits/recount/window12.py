"""Rule 12 (rules.md): rows from the views of the last d days before the build, for d in 14, 28, 56 and all (0), and the size of such a file. The table of all days must be the one of rule 10-3; some rows of each are read plainly in Python. argv: npz, r_SET_0.pkl, out.pkl."""
import sys, pickle, bisect, numpy as np; from collections import defaultdict; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import core
from core import DAY
D = (14, 28, 56, 0)
def table(u, t, i, bought, n):
    """Five visitors both, five the first alone, the first fifty: as prep2.py makes "views alone". Lines by visitor and time."""
    v = core.visits(u, t); f = core.firsts(v, i, n) & bought[i]; w, j = u[f].astype(np.int64), i[f]; p = np.bincount(np.unique(w * n + j) % n, minlength=n); return core.rows(*core.pairs(v[f], w, j, n), p, n, 5, 5)
def size(u, i, digits): who = np.unique(u, return_inverse=True)[1] + 1; return len(u), int(who.max()), int((np.floor(np.log10(who)) + 1).sum() + digits[i].sum() + 23 * len(u))
def plain(u, t, i, o, by, bought, a):
    who, people = defaultdict(set), set()
    for c in np.unique(u[o[np.searchsorted(by, a):np.searchsorted(by, a, "right")]]).tolist():
        lo, hi = np.searchsorted(u, c), np.searchsorted(u, c, "right"); out, last = [], None
        for x, j in zip(t[lo:hi].tolist(), i[lo:hi].tolist()):
            if last is None or x - last > 1_800_000: out.append([])
            last = x
            if bought[j] and j not in out[-1]: out[-1].append(j)
        for seq in out:
            if a in seq:
                people.add(c); p = seq.index(a)
                for q in range(max(0, p - 5), min(len(seq), p + 6)):
                    if q != p: who[seq[q]].add(c)
    return [j for j in sorted(who, key=lambda j: (-len(who[j]), j))[:50] if len(who[j]) >= 5 and len(people) - len(who[j]) >= 5]
if __name__ == "__main__":
    z = np.load(sys.argv[1]); d, R = pickle.load(open(sys.argv[2], "rb")); assert d["traits"]["back"] == 0; name, n, start, bought = d["traits"]["set"], d["n"], d["start"], d["bought"]; old, yoo, items = R["views alone"], "cs" in z.files, z["items"]; del R
    u, t, i = (z[k] for k in (("cs", "ct", "ci") if yoo else "uti")); t = t if yoo else t // 1000 * 1000; m = t < start
    if not yoo: m &= z["k"] == 0
    u, t, i = u[m].astype(np.int64), t[m], i[m].astype(np.int64); del m, z; digits = np.char.str_len(items.astype(str)).astype(np.int64); page = d["ctx"][d["cptr"][:-1]]; out, rng = {}, np.random.default_rng(12); assert (np.diff(u) >= 0).all()
    for days in D:
        m = t >= start - days * DAY if days else np.ones(len(t), bool); U, T, I = u[m], t[m], i[m]; r = table(U, T, I, bought, n); out[days] = r, size(U, I, digits), float((T.max() - T.min()) / DAY); has = np.diff(r[0]) > 0
        if not days: assert np.array_equal(r[0], old[0]) and np.array_equal(r[1], old[1]), "all days: not the table of rule10-3"
        o = np.argsort(I, kind="stable"); by = I[o]; many = np.bincount(I, minlength=n); some = np.concatenate([rng.choice(np.flatnonzero(x & (many < 20_000)), 60, replace=False) for x in (has, ~has & bought & (many > 9))]); same = sum(plain(U, T, I, o, by, bought, a) == r[1][r[0][a]:r[0][a + 1]].tolist() for a in some.tolist())
        print(f"{name} {days or 'all'} days: {out[days][1][0]:,} lines, {out[days][1][1]:,} visitors, {out[days][1][2] / 1e6:,.1f} MB, spans {out[days][2]:.1f} days; products with a row {has.sum():,}, pages {has[page].mean():.1%}; read plainly {same} of {len(some)} the same" + ("; the table of rule10-3" if not days else ""), flush=True)
    pickle.dump(out, open(sys.argv[3], "wb"), protocol=5)
