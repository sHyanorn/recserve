"""For the gate alone, equal scores parted by the last bit of the float as the study's sums part them (round2.py gives them to the lower number). The lists of rule 7 (rules.md). lists2 is core.lists with a second table of rows and a time of its own for the best sellers."""
import sys, pickle, numpy as np, numba as nb; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import core
from core import DAY, boot, show
from core import _top

@nb.njit(cache=True)
def lists2(ptime, cptr, ctx, pcat, item_cat, cat_ptr, cat_items, alltime, bought, st, sp, si, npair, n, rptr, rids, L, wr, wc, ws, vptr, vids, wv, fill_cat, window, K):
    """Scores: wr x the rows from orders and wc x the category's best ten of the last L looked at, ws x the shop's best ten, wv x the rows from views of the last three that were bought."""
    P = len(ptime); out = np.full((P, K), -1); mult, now = np.zeros(npair, np.int64), np.zeros(n, np.int64); key = np.zeros(n, np.int64)
    for i in range(n):
        if bought[i]: key[i] = alltime[i] * (1 << 20) + (n - i)
    lo = hi = 0; stamp, score, mark = np.full(n, -1), np.zeros(n), np.full(n, -1); everything = np.flatnonzero(bought); buf, touched = np.zeros(K + 1, np.int64), np.zeros(n, np.int64)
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
        m = 0
        for r in range(min(L, cptr[p + 1] - cptr[p])):
            i = ctx[cptr[p] + r]; w = 1 / (r + 1)
            if wr:
                for x in range(rptr[i], rptr[i + 1]):
                    j = rids[x]
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wr / (x - rptr[i] + 1) / (r + 1)
            c = item_cat[i]
            if wc and c:
                for x in range(_top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p, 10, buf, 0)):
                    j = buf[x]
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wc / (x + 1) / (r + 1)
        if ws:
            for x in range(_top(everything, key, stamp, p, 10, buf, 0)):
                j = buf[x]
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
                    score[j] += wv / (x - vptr[i] + 1) / r
        got = 0
        while got < K:
            best = -1
            for x in range(m):
                j = touched[x]
                if stamp[j] == p or not bought[j]: continue
                if best < 0 or score[j] > score[best] or (score[j] == score[best] and j < best): best = j
            if best < 0: break
            out[p, got] = best; got += 1; stamp[best] = p
        if got < K and fill_cat and pcat[p]:
            c = pcat[p]
            for x in range(_top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p, K - got, buf, 0)): out[p, got] = buf[x]; got += 1; stamp[buf[x]] = p
        if got < K:
            for x in range(_top(everything, key, stamp, p, K - got, buf, 0)): out[p, got] = buf[x]; got += 1
    return out

EMPTY = np.zeros(1, np.int64)
class Set:
    def __init__(s, path):
        d, s.R = pickle.load(open(path, "rb")); s.__dict__.update(d); s.none = np.zeros(s.n + 1, np.int64), EMPTY
    def shown(s, L=0, wc=0, ws=0, days=14, views=None, wv=0, orders="orders", fill_cat=True, nightly=False):
        a, v = s.R[orders], s.R[views] if views else s.none
        return lists2(s.ptime // DAY * DAY if nightly else s.ptime, s.cptr, s.ctx, s.pcat, s.item_cat, s.cat_ptr, s.cat_items, s.alltime, s.bought, s.st, s.sp, s.si, s.npair, s.n,
                      *a, L, float(L > 0), float(wc), float(ws), *v, float(wv), fill_cat, int(days * DAY), 10)
    def found(s, k=10, **way):
        a, b = core.hits(s.shown(**way), s.rptr, s.right, s.nxt, k); return np.bincount(s.pwho, a, minlength=s.asked) / s.per, np.bincount(s.pwho, b, minlength=s.asked) / s.per
    def value(s, **way): return float(s.found(**way)[0].mean() * 10)
FIRST = 1e6  # the rows first, the empty places to the mix
