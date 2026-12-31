"""Rule 14 (rules.md): the rows from all views up to 0, 1, 7 and 28 days before the build. Those up to the build must be the ones of rule 10-3; some rows of each are read plainly in Python. argv: npz, r_SET_0.pkl, out.pkl."""
import sys, pickle, numpy as np; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from window12 import table, plain, DAY
OLD = (0, 1, 7, 28)
if __name__ == "__main__":
    z = np.load(sys.argv[1]); d, R = pickle.load(open(sys.argv[2], "rb")); assert d["traits"]["back"] == 0; name, n, start, bought = d["traits"]["set"], d["n"], d["start"], d["bought"]; first, yoo = R["views alone"], "cs" in z.files; del R
    u, t, i = (z[k] for k in (("cs", "ct", "ci") if yoo else "uti")); t = t if yoo else t // 1000 * 1000; m = t < start
    if not yoo: m &= z["k"] == 0
    u, t, i = u[m].astype(np.int64), t[m], i[m].astype(np.int64); del m, z; out, rng = {}, np.random.default_rng(14); assert (np.diff(u) >= 0).all(); after = (d["ptime"] - start) / DAY
    print(f"{name}: a page is opened {after.mean():.1f} days after the build at the mean, {np.median(after):.1f} at the median, {after.min():.1f} to {after.max():.1f}", flush=True)
    for old in OLD:
        m = t < start - old * DAY; U, T, I = u[m], t[m], i[m]; r = out[old] = table(U, T, I, bought, n); has = np.diff(r[0]) > 0
        if not old: assert np.array_equal(r[0], first[0]) and np.array_equal(r[1], first[1]), "not the table of rule 10-3"
        o = np.argsort(I, kind="stable"); by = I[o]; many = np.bincount(I, minlength=n); some = np.concatenate([rng.choice(np.flatnonzero(x & (many < 20_000)), 40, replace=False) for x in (has, ~has & bought & (many > 9))]); same = sum(plain(U, T, I, o, by, bought, a) == r[1][r[0][a]:r[0][a + 1]].tolist() for a in some.tolist())
        print(f"{name} {old} days old: {len(U):,} views, products with a row {has.sum():,}; read plainly {same} of {len(some)} the same" + ("; the table of rule 10-3" if not old else ""), flush=True)
    pickle.dump(out, open(sys.argv[3], "wb"), protocol=5)
