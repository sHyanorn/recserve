"""Third gate, for rules 10-3 and 11 (rules.md): step 1, the steps' best sellers and the whole lists read plainly in Python from the raw events. The plain side takes nothing from round4.py but the two older tables, which gate2.py has read.
argv: npz, r_*.pkl, pages, seed, and anything more for the lists of rule 13, of which the page's own product alone is taken out."""
import sys, json, bisect; from collections import Counter, defaultdict; from fractions import Fraction; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round4 import *
npz, path, many, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); s = Set(path); name = s.traits["set"]; z = np.load(npz); DAYMS, start = 86_400_000, int(s.start)
if len(sys.argv) > 5: s.ctx = s.ctx[s.cptr[:-1]]; s.cptr = np.arange(len(s.ctx) + 1)  # rule 13: the page knows its own product alone
if "cs" in z.files:  # YOOCHOOSE: a session is a person, and one that began before the period is left out of it
    vu, vt, vi, bu, bt, bi = (z[x] for x in ("cs", "ct", "ci", "bs", "bt", "bi")); end = start + 28 * DAYMS; m = vt < end; vu, vt, vi = vu[m], vt[m], vi[m]; m = bt < end; bu, bt, bi = bu[m], bt[m], bi[m]
    first = {}; f = np.full(int(max(vu.max(), bu.max())) + 1, 1 << 62); np.minimum.at(f, vu, vt); np.minimum.at(f, bu, bt); m = (bt < start) | (f[bu] >= start); bu, bt, bi = bu[m], bt[m], bi[m]; m = vt < start; vu, vt, vi = vu[m], vt[m], vi[m]
else:
    u, t, i, k = z["u"], z["t"] // 1000 * 1000, z["i"], z["k"]; end = start + 28 * DAYMS; m = (k == 2) & (t < end); bu, bt, bi = u[m], t[m], i[m]; m = (k == 0) & (t < start); vu, vt, vi = u[m], t[m], i[m]
order = np.argsort(bt, kind="stable"); byt, byu, byi = bt[order], bu[order], bi[order]; known = set(np.unique(bi[bt < start]).tolist())
orders_of, buyers = defaultdict(set), defaultdict(set)
for a, d, j in zip(bu[bt < start].tolist(), (bt[bt < start] // DAYMS).tolist(), bi[bt < start].tolist()): orders_of[a].add((d, j)); buyers[j].add(a)
ever = {j: len(x) for j, x in buyers.items()}; vstart = np.flatnonzero(np.r_[True, vu[1:] != vu[:-1]]); vwho = vu[vstart]; vend = np.r_[vstart[1:], len(vu)]; o = np.argsort(vi, kind="stable"); vsorted = vi[o]
def visits(a):
    n = bisect.bisect_left(vwho, a); lo, hi = vstart[n], vend[n]; out, last = [], None
    for tt, j in zip(vt[lo:hi].tolist(), vi[lo:hi].tolist()):
        if last is None or tt - last > 1_800_000: out.append([])
        last = tt
        if j in known and j not in out[-1]: out[-1].append(j)
    return out
def order_row(a):
    times, who = Counter(), defaultdict(set)
    for c in buyers.get(a, ()):
        seq = [j for _, j in sorted(orders_of[c])]
        for p, j in enumerate(seq):
            if j == a:
                for q in range(max(0, p - 5), min(len(seq), p + 6)):
                    if seq[q] != a: times[seq[q]] += 1; who[seq[q]].add(c)
    ok = [j for j in times if len(who[j]) >= 5 and len(buyers[a]) - len(who[j]) >= 5]; return sorted(ok, key=lambda j: (-times[j], j))[:50]
def view_row(a):
    if a not in known: return []
    who, people = defaultdict(set), set()
    for c in np.unique(vu[o[np.searchsorted(vsorted, a):np.searchsorted(vsorted, a, "right")]]).tolist():
        for seq in visits(c):
            if a in seq:
                people.add(c); p = seq.index(a)
                for q in range(max(0, p - 5), min(len(seq), p + 6)):
                    if q != p: who[seq[q]].add(c)
    top = sorted(who, key=lambda j: (-len(who[j]), j))[:50]; return [j for j in top if len(who[j]) >= 5 and len(people) - len(who[j]) >= 5]
window = {}
def sellers(now, days, cat, seen):
    if (now, days) not in window:
        if len(window) > 3: window.clear()
        lo, hi = np.searchsorted(byt, now - days * DAYMS), np.searchsorted(byt, now); window[now, days] = Counter(j for _, j in set(zip(byu[lo:hi].tolist(), byi[lo:hi].tolist())) if j in known)
    c = window[now, days]
    some = [j for j in (known if cat is None else members[cat]) if j not in seen]; return sorted(some, key=lambda j: (0, -c[j], j) if c[j] else (1, -ever[j], j))[:10]
members = defaultdict(list)
for j in known: members[int(s.item_cat[j])].append(j)
def together_row(a):
    who = Counter(j for c in buyers.get(a, ()) for j in {j for _, j in orders_of[c]} if j != a); return sorted((j for j in who if who[j] >= 5 and len(buyers[a]) - who[j] >= 5), key=lambda j: (-who[j], j))
def steps(now, cat, seen, least=5):
    sellers(now, 14, None, ()) if (now, 14) not in window else None; c = window[now, 14]; some = [j for j in (known if cat is None else members[cat]) if j not in seen]
    first = sorted((j for j in some if c[j] >= least), key=lambda j: (-c[j], j)); taken = set(first); return first + sorted((j for j in some if j not in taken), key=lambda j: (-ever[j], j))
def filled(out, looked, now, seen, least=5, cat=True):
    out = list(out)[:10]
    for more in ([steps(now, int(s.item_cat[looked[0]]), seen, least)] if cat and s.item_cat[looked[0]] else []) + [steps(now, None, seen, least)]:
        for j in more:
            if len(out) == 10: return out
            if j not in out: out.append(j)
    return out
def scored(score, seen): return [j for j in sorted(score, key=lambda j: (-score[j], j)) if j not in seen]
table = lambda key: lambda a: s.R[key][1][s.R[key][0][a]:s.R[key][0][a + 1]].tolist(); rows_o, rows_v, rows_t = table("orders"), table("views alone"), table("together")
held = {}
def cached(a):
    if a not in held: held[a] = together_row(a)
    return held[a]
def older(looked, seen, now, wv, rows):
    score = defaultdict(Fraction)
    for r, a in enumerate(looked[:10], 1):
        for place, j in enumerate(rows(a), 1): score[j] += Fraction(1, place * r)
        if s.item_cat[a]:
            for place, j in enumerate(steps(now, int(s.item_cat[a]), seen)[:10], 1): score[j] += Fraction(1, 4 * place * r)
    if wv:
        for r, a in enumerate([a for a in looked if a in known][:3], 1):
            for place, j in enumerate(rows_v(a), 1): score[j] += Fraction(1, place * r)
    return filled(scored(score, seen), looked, now, seen)
def page_alone(a, seen, w):
    score = defaultdict(Fraction)
    for place, j in enumerate(together_row(a), 1): score[j] += Fraction(1, place)
    for place, j in enumerate(rows_v(a), 1): score[j] += Fraction(w) / place
    return scored(score, seen)
shown = {"NEW": way(s, **NEW), "RIVAL": way(s, **RIVAL), "SHOP": way(s, **SHOP), "D373": way(s, **D373), "G, w 2": way(s, **G(2)), "G, w 1/2": way(s, **G(.5)), "G, w 1": way(s, **G(1)), "E": way(s, **E), "F": way(s, **F), "E, the rows of rule9": way(s, **E_OLD)}
pages = np.sort(np.random.default_rng(seed).choice(len(s.ptime), min(many, len(s.ptime)), replace=False)); good, bad = Counter(), Counter()
def check(what, p, mine, plain):
    (good if mine == plain else bad)[what] += 1
    if mine != plain and bad[what] < 4: print("   DIFFERS", name, what, "page", p, "\n     program", mine[:12], "\n     plain  ", plain[:12], flush=True)
for p in pages.tolist():
    looked = s.ctx[s.cptr[p]:s.cptr[p + 1]].tolist(); a, now, seen = looked[0], int(s.ptime[p]), set(looked); row = together_row(a); check("step 1", p, rows_t(a), row); kept = [j for j in row if j not in seen]
    plain = {"NEW": filled(kept, looked, now, seen), "RIVAL": filled([], looked, now, seen), "SHOP": filled([], looked, now, seen, cat=False), "D373": filled([], looked, now, seen, least=1), "G, w 2": filled(page_alone(a, seen, 2), looked, now, seen), "G, w 1/2": filled(page_alone(a, seen, Fraction(1, 2)), looked, now, seen), "G, w 1": filled(page_alone(a, seen, 1), looked, now, seen), "E": older(looked, seen, now, 1, cached), "F": older(looked, seen, now, 0, cached), "E, the rows of rule9": older(looked, seen, now, 1, rows_o)}
    for k in plain: check(k, p, shown[k][p].tolist(), plain[k])
have = np.flatnonzero(np.diff(s.R["together"][0]) > 0)
for a in np.random.default_rng(seed + 1).choice(have, min(150, len(have)), replace=False).tolist(): check("step 1, of any product that has a row", a, rows_t(a), together_row(a))
print(name, "back", s.traits["back"], len(pages), "pages | the same", dict(good), "| different", dict(bad), flush=True)
