"""First gate: every way of the study's tables that is made of the parts used here, before and in the period, against choice.md, last.md and bought.md as printed there, the intervals by the study's own draws.
argv: folder of the study's tables, folder of r_*.pkl, npz of the set, set, and anything more for the study's own floating sums (round2f.py)."""
import sys, re; sys.path.insert(0, __file__.rsplit("/", 1)[0])
if len(sys.argv) > 5: from round2f import *
else: from round2 import *
md, folder, npz, name = sys.argv[1:5]; cells = lambda f: [[c.strip().strip("*") for c in l.strip().strip("|").split("|")] for l in open(f"{md}/{f}") if l.startswith("|")]
same = off = 0
def check(what, mine, theirs):
    global same, off
    if mine == theirs: same += 1
    else: off += 1; print("   DIFFERS", name, what, "| mine", mine, "| the study's", theirs, flush=True)
def drawn(x):
    rng, n = np.random.default_rng(42), len(x); return np.concatenate([rng.multinomial(n, np.full(n, 1 / n), 100) @ x / n for _ in range(100)])
def said(a, b, da, db): lo, hi = np.percentile(da / db - 1, [2.5, 97.5]); return f"{a / b - 1:+.1%} ({lo:+.1%} to {hi:+.1%})"
MIX = {(L, w): f"mixed: last {L}, a category's place counts {w:g}" for L in (1, 3, 10) for w in (.5, 1, 2)}; ORD = {L: f"orders: last {L}, by place" for L in (1, 3, 10)}
S0, S28 = Set(f"{folder}/r_{name}_0.pkl"), Set(f"{folder}/r_{name}_28.pkl"); T = cells("choice.md"); col = T[0].index(name); Q = {r[0]: r[col] for r in T}
f = lambda s, **w: s.value(orders="orders any", **w)
check("choice: best sellers", f"{S28.value(fill_cat=False):.3f}", Q["best sellers of 14 days"]); check("choice: category", f"{S28.value():.3f}", Q["best sellers of the page's category"])
for (L, w), k in MIX.items(): check("choice: " + k, f"{f(S28, L=L, wc=w):.3f}", Q[k])
for L, k in ORD.items(): check("choice: " + k, f"{f(S28, L=L):.3f}", Q[k])
P = {re.sub(r" \(today\)$", "", r[1]): r for r in cells("last.md") if r[0] == name and len(r) > 8 and re.match(r"\d\.\d{3}$", r[2])}
for k, w in (("best sellers of 14 days", dict(fill_cat=False)), ("best sellers of the page's category", {}), (MIX[10, .5], dict(L=10, wc=.5)), (ORD[10], dict(L=10))):
    check("last: ten, " + k, f"{f(S0, **w):.3f}", P[k][2]); check("last: four, " + k, f"{S0.found(4, orders='orders any', **w)[0].mean() * 25:.3f}", P[k][6])
# the rows from views of all events, by the least number of visitors, as bought.md has them
z = np.load(npz); t = z["t"] // 1000 * 1000; u, i, k = z["u"].astype(np.int64), z["i"], z["k"]
B = [r for r in cells("bought.md") if r[0] == name]; first = {r[1]: r for r in B if re.match(r"\d\.\d{3}$", r[2])}; second = {(r[1], r[2]): r for r in B if r[2] in ("all", "28")}
for s, called in ((S28, "earlier"), (S0, "last")):
    m = t < s.start; U, T_, I = u[m], t[m], i[m]; v = core.visits(U, T_); one = core.firsts(v, I, s.n) & s.bought[I]; v, U, T_, I = v[one], U[one], T_[one], I[one]; mix = s.found(L=10, wc=.5, orders="orders any")[0]
    for days in ("all", "28"):
        d = T_ >= s.start - 28 * DAY if days == "28" else np.ones(len(T_), bool); w = U[d]; people = np.bincount(np.unique(w * s.n + I[d]) % s.n, minlength=s.n); a, b, c = core.pairs(v[d], w, I[d], s.n); page = s.ctx[s.cptr[:-1]]; X, ways = [mix], ((1, 0), (2, 0), (3, 0), (5, 0), (10, 0), (5, 5)); has = []
        for least, others in ways: r = core.rows(a, b, c, people, s.n, least, others); s.R["test"] = r; X.append(s.found(views="test", wv=1)[0]); has.append(np.bincount(s.pwho, np.diff(r[0])[page] > 0, minlength=s.asked) / s.per)
        X = np.stack(X, 1); D = drawn(X)
        for n, (least, others) in enumerate(ways): check(f"bought: {called}, {days} days, {least} and {others}", f"{said(X[:, n + 1].mean(), X[:, 0].mean(), D[:, n + 1], D[:, 0])}, {has[n].mean():.0%}", second[called, days][3 + n])
        if days == "all":
            a, b, c = core.pairs(v, U, I, s.n, by_person=False); s.R["test"] = core.rows(a, b, c, people, s.n); check(f"bought: {called}, rows of bought ones alone, by times", f"{s.value(views='test', wv=1):.3f}", first[called][6])
    check(f"bought: {called}, the mix", f"{mix.mean() * 10:.3f}", first[called][3])
print(name, "by the float" if len(sys.argv) > 5 else "by the number", "the same as printed:", same, "| different:", off, flush=True)
