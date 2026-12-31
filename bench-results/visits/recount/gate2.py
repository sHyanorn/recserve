"""Second gate: some hundred pages read plainly in Python from the raw events, part by part: the row from orders, the row from views, the category's best sellers, the shop's, and the joined lists. No function of core.py or shop.py makes the plain side.
argv: npz, r_*.pkl, pages, seed."""
import sys, json, bisect; from collections import Counter, defaultdict; from fractions import Fraction; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round2 import *
npz, path, many, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); s = Set(path); name = s.traits["set"]; z = np.load(npz); DAYMS, start = 86_400_000, int(s.start)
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
def joined(looked, seen, now, L, wc, ws, days, wv):
    score = defaultdict(Fraction)
    for r, a in enumerate(looked[:L], 1):
        for place, j in enumerate(rows_o(a), 1): score[j] += Fraction(1, place * r)
        if wc and s.item_cat[a]:
            for place, j in enumerate(sellers(now, days, int(s.item_cat[a]), seen), 1): score[j] += Fraction(wc) / (place * r)
    if ws:
        for place, j in enumerate(sellers(now, days, None, seen), 1): score[j] += Fraction(str(ws)) / place
    for r, a in enumerate([a for a in looked if a in known][:3], 1):
        for place, j in enumerate(rows_v(a), 1): score[j] += Fraction(wv) / (place * r)
    out = [j for j in sorted(score, key=lambda j: (-score[j], j)) if j not in seen][:10]
    for more in ([sellers(now, days, int(s.item_cat[looked[0]]), seen)] if s.item_cat[looked[0]] else []) + [sellers(now, days, None, seen)]:
        for j in more:
            if len(out) < 10 and j not in out: out.append(j)
    return out
table = lambda key: lambda a: s.R[key][1][s.R[key][0][a]:s.R[key][0][a + 1]].tolist()
rows_o, rows_v = table("orders"), table("views alone"); C = json.load(open(__file__.rsplit("/", 2)[0] + f"/out/chosen_{name}.json")); w = C["views alone"][0]
shown = {"category": s.shown(), "shop": s.shown(fill_cat=False), "E of rule9": s.shown(L=10, wc=.25, days=14, views="views alone", wv=1), "joined by the shop's own setting": s.shown(**w)}
pages = np.sort(np.random.default_rng(seed).choice(len(s.ptime), min(many, len(s.ptime)), replace=False)); good, bad, cache = Counter(), Counter(), {}
def check(what, p, mine, plain):
    (good if mine == plain else bad)[what] += 1
    if mine != plain and bad[what] < 4: print("   DIFFERS", name, what, "page", p, "\n     program", mine[:12], "\n     plain  ", plain[:12], flush=True)
for p in pages.tolist():
    looked = s.ctx[s.cptr[p]:s.cptr[p + 1]].tolist(); a, now, seen = looked[0], int(s.ptime[p]), set(looked)
    if a not in cache: cache[a] = order_row(a), view_row(a)
    check("row from orders", p, rows_o(a), cache[a][0]); check("row from views", p, rows_v(a), cache[a][1])
    shop = sellers(now, 14, None, seen); cat = sellers(now, 14, int(s.item_cat[a]), seen) if s.item_cat[a] else []; check("the shop's best sellers", p, shown["shop"][p].tolist(), shop); check("the category's, then the shop's", p, shown["category"][p].tolist(), (cat + [j for j in shop if j not in cat])[:10])
    check("E of rule9", p, shown["E of rule9"][p].tolist(), joined(looked, seen, now, 10, Fraction(1, 4), 0, 14, 1)); check("joined by the shop's own setting", p, shown["joined by the shop's own setting"][p].tolist(), joined(looked, seen, now, w["L"], Fraction(str(w["wc"])), w["ws"], w["days"], Fraction(str(w["wv"]))))
have = np.flatnonzero(np.diff(s.R["orders"][0]) > 0); more = np.random.default_rng(seed + 1).choice(have, min(150, len(have)), replace=False).tolist()  # rows are rare on the pages of some shops
for a in more: check("row from orders, of any product that has one", a, rows_o(a), order_row(a))
print(name, "back", s.traits["back"], len(pages), "pages,", len(cache), "products, with a row from orders", sum(bool(x[0]) for x in cache.values()), "from views", sum(bool(x[1]) for x in cache.values()), "| the same", dict(good), "| different", dict(bad), flush=True)
