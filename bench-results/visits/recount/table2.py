"""The whole table of the choice (rule 7 of rules.md), on the days before the period alone: choose2.py prints its best lines. The best sellers of a page are looked up once for a window, so it takes minutes less; the values must be those of choose2.py.
argv: out.tsv, then r_SET_28.pkl and chosen_SET.json of each set."""
import sys, json, itertools; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from round2 import *
from core import _top
DAYS = (.5, 1, 2, 3, 7, 14, 28, 56); GRID = list(itertools.product((1, 3, 10, 20), (0, .25, .5, 1, 2), (0, .1, .25, .5)))

@nb.njit(cache=True)
def best_sellers(ptime, cptr, ctx, item_cat, cat_ptr, cat_items, alltime, bought, st, sp, si, npair, n, window, most):
    """Of each page the shop's ten, and those of the category of each of the last `most` looked at."""
    P = len(ptime); shop, cat = np.full((P, 10), -1, np.int32), np.full((P, most, 10), -1, np.int32); mult, now, key = np.zeros(npair, np.int64), np.zeros(n, np.int64), np.zeros(n, np.int64)
    for i in range(n):
        if bought[i]: key[i] = alltime[i] * (1 << 20) + (n - i)
    lo = hi = 0; stamp, every, buf, at, seen = np.full(n, -1), np.flatnonzero(bought), np.zeros(11, np.int64), np.zeros(len(cat_ptr), np.int64), np.full(len(cat_ptr), -1)
    for p in range(P):
        t = ptime[p]
        while hi < len(st) and st[hi] < t:
            i = si[hi]
            if bought[i]:
                mult[sp[hi]] += 1
                if mult[sp[hi]] == 1: now[i] += 1; key[i] = (now[i] << 40) + (n - i)
            hi += 1
        while lo < hi and st[lo] < t - window:
            i = si[lo]
            if bought[i]:
                mult[sp[lo]] -= 1
                if mult[sp[lo]] == 0: now[i] -= 1; key[i] = (now[i] << 40) + (0 if now[i] else alltime[i] * (1 << 20)) + (n - i)
            lo += 1
        for q in range(cptr[p], cptr[p + 1]): stamp[ctx[q]] = p
        for x in range(_top(every, key, stamp, p, 10, buf, 0)): shop[p, x] = buf[x]
        for r in range(min(most, cptr[p + 1] - cptr[p])):
            c = item_cat[ctx[cptr[p] + r]]
            if not c: continue
            if seen[c] == p: cat[p, r] = cat[p, at[c]]; continue
            seen[c] = p; at[c] = r
            for x in range(_top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p, 10, buf, 0)): cat[p, r, x] = buf[x]
    return shop, cat

@nb.njit(cache=True)
def lists3(cptr, ctx, bought, n, shop, cat, rptr, rids, L, wc, ws, vptr, vids, wv):
    P = len(cptr) - 1; out = np.full((P, 10), -1); stamp, score, mark, touched = np.full(n, -1), np.zeros(n), np.full(n, -1), np.zeros(n, np.int64)
    for p in range(P):
        for q in range(cptr[p], cptr[p + 1]): stamp[ctx[q]] = p
        m = 0
        for r in range(min(L, cptr[p + 1] - cptr[p])):
            i = ctx[cptr[p] + r]; w = 1 / (r + 1)
            for x in range(rptr[i], rptr[i + 1]):
                j = rids[x]
                if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                score[j] += w / (x - rptr[i] + 1)
            if wc:
                for x in range(10):
                    j = cat[p, r, x]
                    if j < 0: break
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wc * w / (x + 1)
        if ws:
            for x in range(10):
                j = shop[p, x]
                if j < 0: break
                if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                score[j] += ws / (x + 1)
        if wv:
            r = 0
            for q in range(cptr[p], cptr[p + 1]):
                i = ctx[q]
                if not bought[i]: continue
                if r == 3: break
                r += 1
                for x in range(vptr[i], vptr[i + 1]):
                    j = vids[x]
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wv / r / (x - vptr[i] + 1)
        got = 0
        while got < 10:
            best = -1
            for x in range(m):
                j = touched[x]
                if stamp[j] == p or not bought[j]: continue
                if best < 0 or score[j] > score[best] * (1 + 1e-12) or (score[j] >= score[best] * (1 - 1e-12) and j < best): best = j
            if best < 0: break
            out[p, got] = best; got += 1; stamp[best] = p
        for some in (cat[p, 0], shop[p]):  # the page's own product is the last looked at
            for x in range(10):
                j = some[x]
                if got == 10 or j < 0: break
                if stamp[j] != p: out[p, got] = j; got += 1; stamp[j] = p
    return out

def main():
    names, got = [], {}
    for path, chosen in zip(sys.argv[2::2], sys.argv[3::2]):
        s = Set(path); assert s.traits["back"] == 28; C = json.load(open(chosen)); name = s.traits["set"]; names.append(name); value = lambda out: float((np.bincount(s.pwho, core.hits(out, s.rptr, s.right, s.nxt, 10)[0], minlength=s.asked) / s.per).mean() * 10)
        put = lambda what, v: got.setdefault(what, {}).__setitem__(name, v); (m, mv), n = C["mix"], s.n
        look = lambda d: best_sellers(s.ptime, s.cptr, s.ctx, s.item_cat, s.cat_ptr, s.cat_items, s.alltime, s.bought, s.st, s.sp, s.si, s.npair, n, int(d * DAY), 20)
        for d in (1, 2, 3, 7, 14, 28):
            shop, cat = look(d)
            for L, wc, ws in GRID: put(("mix", L, wc, ws, d, "-", "-"), value(lists3(s.cptr, s.ctx, s.bought, n, shop, cat, *s.R["orders"], L, float(wc), float(ws), *s.none, 0.)))
        mine = {k: v[name] for k, v in got.items() if k[0] == "mix"}; top = max(mine.values())
        if m["days"] in DAYS[1:7]: assert abs(mine["mix", m["L"], m["wc"], m["ws"], m["days"], "-", "-"] - mv) < 1e-9 and abs(top - mv) < 1e-9, (name, top, mv)
        shop, cat = look(m["days"])
        for k in ("views alone", "views and baskets", "all events"):
            if k not in s.R: continue
            for w in (FIRST, .5, 1, 2, 4, 8): put(("joined", "chosen", "chosen", "chosen", "chosen", k, "first" if w == FIRST else w), value(lists3(s.cptr, s.ctx, s.bought, n, shop, cat, *s.R["orders"], m["L"], float(m["wc"]), float(m["ws"]), *s.R[k], float(w))))
            assert abs(max(v[name] for q, v in got.items() if q[0] == "joined" and q[5] == k) - C[k][1]) < 1e-9
        for nightly, base in ((True, 30), (False, 14)):
            for c in (False, True):
                what = f"best sellers {'nightly' if nightly else 'live'}, {'category then shop' if c else 'shop'}"; w, v = C[f"sellers {'nightly' if nightly else 'live'} {'category' if c else 'shop'}"]
                for d in sorted({1, 2, 3, 7, 14, 28, base, w["days"]}): put((what, "-", "-", "-", d, "-", "-"), s.value(fill_cat=c, nightly=nightly, days=d))
                assert abs(got[what, "-", "-", "-", w["days"], "-", "-"][name] - v) < 1e-9
        print(name, "as choose2.py", m, round(mv, 4), flush=True)
    with open(sys.argv[1], "w") as f:
        f.write("\t".join(["way", "last", "category", "shop", "days", "views", "weight", *names]) + "\n")
        for k, v in got.items(): f.write("\t".join([*map(str, k), *(f"{v[x]:.4f}" if x in v else "-" for x in names)]) + "\n")
if __name__ == "__main__": main()
