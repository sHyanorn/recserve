"""Rules 10-3 and 11 (rules.md): the page of a product by steps, with a least number of customers in the fortnight. together() is step 1's table."""
import sys, json, pickle, numpy as np, numba as nb, scipy.sparse as sp; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import core
from core import DAY, _top, boot, show
from round2 import Set

def together(who, item, n, wanted, at_once=2000):
    """Of each wanted product the products that at least five customers bought too, in their whole history, while five bought it and not them: most customers first, equals to the lower number."""
    u = np.unique(who, return_inverse=True)[1]; k = np.unique(u.astype(np.int64) * n + item); x = sp.csr_matrix((np.ones(len(k), np.int32), (k // n, k % n)), shape=(int(u.max()) + 1, n)); people, t = np.asarray(x.sum(0)).ravel().astype(np.int64), x.T.tocsr(); I, J, C = [], [], []
    for a in range(0, len(wanted), at_once):
        m = (t[wanted[a:a + at_once]] @ x).tocoo(); i, j, c = wanted[a:a + at_once][m.row], m.col.astype(np.int64), m.data.astype(np.int64); ok = (i != j) & (c >= 5) & (people[i] - c >= 5); I.append(i[ok]); J.append(j[ok]); C.append(c[ok])
    i, j, c = (np.concatenate(v) if v else np.zeros(0, np.int64) for v in (I, J, C)); o = np.lexsort((j, -c, i)); i, j = i[o], j[o]; return np.searchsorted(i, np.arange(n + 1)), j

@nb.njit(cache=True)
def lists4(ptime, cptr, ctx, pcat, item_cat, cat_ptr, cat_items, alltime, bought, st, sp_, si, npair, n, rptr, rids, L, wc, vptr, vids, wv, one, fill_cat, least, window, K):
    """The rows from orders of the last L looked at (1 / its place / how long ago), wc x the ten of each one's category, wv x the rows from views of the last three that were bought, or of the page's product alone (one). Then steps 2 to 5. A best seller of the window counts with `least` customers."""
    P = len(ptime); out = np.full((P, K), -1); mult, now, key = np.zeros(npair, np.int64), np.zeros(n, np.int64), np.zeros(n, np.int64)
    for i in range(n):
        if bought[i]: key[i] = (alltime[i] << 20) + (n - i)
    lo = hi = 0; stamp, score, mark, every, buf, touched = np.full(n, -1), np.zeros(n), np.full(n, -1), np.flatnonzero(bought), np.zeros(K + 1, np.int64), np.zeros(n, np.int64)
    for p in range(P):
        t = ptime[p]
        while hi < len(st) and st[hi] < t:
            i = si[hi]
            if bought[i]:
                mult[sp_[hi]] += 1
                if mult[sp_[hi]] == 1:
                    now[i] += 1
                    if now[i] >= least: key[i] = (now[i] << 40) + (n - i)
            hi += 1
        while lo < hi and st[lo] < t - window:
            i = si[lo]
            if bought[i]:
                mult[sp_[lo]] -= 1
                if mult[sp_[lo]] == 0: now[i] -= 1; key[i] = (now[i] << 40) + (n - i) if now[i] >= least else (alltime[i] << 20) + (n - i)
            lo += 1
        for q in range(cptr[p], cptr[p + 1]): stamp[ctx[q]] = p
        m = 0
        for r in range(min(L, cptr[p + 1] - cptr[p])):
            i = ctx[cptr[p] + r]
            for x in range(rptr[i], rptr[i + 1]):
                j = rids[x]
                if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                score[j] += 1 / (x - rptr[i] + 1) / (r + 1)
            c = item_cat[i]
            if wc and c:
                for x in range(_top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p, 10, buf, 0)):
                    j = buf[x]
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wc / (x + 1) / (r + 1)
        if wv:
            r = 0
            for q in range(cptr[p], cptr[p] + 1 if one else cptr[p + 1]):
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
                if best < 0 or score[j] > score[best] * (1 + 1e-12) or (score[j] >= score[best] * (1 - 1e-12) and j < best): best = j
            if best < 0: break
            out[p, got] = best; got += 1; stamp[best] = p
        if got < K and fill_cat and pcat[p]:
            c = pcat[p]
            for x in range(_top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p, K - got, buf, 0)): out[p, got] = buf[x]; got += 1; stamp[buf[x]] = p
        if got < K:
            for x in range(_top(every, key, stamp, p, K - got, buf, 0)): out[p, got] = buf[x]; got += 1
    return out

def way(s, rows=None, L=0, wc=0, wv=0, one=False, fill_cat=True, least=5):
    return lists4(s.ptime, s.cptr, s.ctx, s.pcat, s.item_cat, s.cat_ptr, s.cat_items, s.alltime, s.bought, s.st, s.sp, s.si, s.npair, s.n, *(s.R[rows] if rows else s.none), L, float(wc), *(s.R["views alone"] if wv else s.none), float(wv), one, fill_cat, least, 14 * DAY, 10)
NEW, RIVAL, SHOP, D373 = dict(rows="together", L=1), dict(), dict(fill_cat=False), dict(least=1); G = lambda w: dict(NEW, wv=w, one=True); E, F = dict(rows="together", L=10, wc=.25, wv=1), dict(rows="together", L=10, wc=.25); E_OLD = dict(E, rows="orders")  # rule 10-3; E_OLD has the rows of rule 9
def found(s, out, k): a, b = core.hits(out, s.rptr, s.right, s.nxt, k); return np.bincount(s.pwho, a, minlength=s.asked) / s.per, np.bincount(s.pwho, b, minlength=s.asked) / s.per
