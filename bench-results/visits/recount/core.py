"""The parts of the count, written from the text of docs/DECISIONS.md, D375, alone. Numbers of sessions and products are dense; a lower number is a lower ID."""
import numpy as np, numba as nb
DAY = 86_400_000
MIN = 60_000

def visits(sess, ts, pause=30 * MIN):
    """The number of each click's visit: a pause of more than `pause` ends one."""
    new = np.ones(len(sess), bool)
    new[1:] = (sess[1:] != sess[:-1]) | (ts[1:] - ts[:-1] > pause)
    return np.cumsum(new) - 1

def firsts(group, item, n):
    """Mask of the lines that are the first of their product in their group. Lines in order."""
    order = np.argsort(group.astype(np.int64) * n + item, kind="stable")
    k = (group.astype(np.int64) * n + item)[order]
    m = np.ones(len(k), bool); m[1:] = k[1:] != k[:-1]
    out = np.zeros(len(k), bool); out[order[m]] = True
    return out

def pairs(seq, who, item, n, window=5, by_person=True, at_once=1 << 25):
    """Of each ordered pair of products within `window` places of one another in a sequence: how many different `who` (or how often). Some products at a time, for the memory."""
    lo = np.concatenate([np.minimum(item[:-d], item[d:])[(seq[d:] == seq[:-d]) & (item[d:] != item[:-d])] for d in range(1, window + 1)])
    size = np.cumsum(np.bincount(lo, minlength=n)); del lo
    edge = np.unique(np.concatenate([[0], np.searchsorted(size, np.arange(at_once, size[-1], at_once)), [n]])); keys, counts = [], []
    for x, y in zip(edge[:-1], edge[1:]):
        key, w = [], []
        for d in range(1, window + 1):
            l, h = np.minimum(item[:-d], item[d:]), np.maximum(item[:-d], item[d:])
            ok = np.flatnonzero((seq[d:] == seq[:-d]) & (l != h) & (l >= x) & (l < y))
            key.append(l[ok].astype(np.int64) * n + h[ok]); w.append(who[d:][ok])
        key, w = np.concatenate(key), np.concatenate(w)
        if by_person:
            o = np.lexsort((w, key)); key, w = key[o], w[o]
            m = np.ones(len(key), bool); m[1:] = (key[1:] != key[:-1]) | (w[1:] != w[:-1]); key = key[m]
        else: key = np.sort(key)
        m = np.flatnonzero(np.append(True, key[1:] != key[:-1])) if len(key) else np.zeros(0, np.int64)
        keys.append(key[m]); counts.append(np.diff(np.append(m, len(key))))
    key, count = np.concatenate(keys), np.concatenate(counts); l, h = key // n, key % n
    return np.concatenate([l, h]), np.concatenate([h, l]), np.concatenate([count, count])

def rows(i, j, count, people, n, least=1, others=0, top=50, cut_first=True):
    """The rows: each product's `top` most frequent partners, ties to the lower number, of which those stay that `least` people had with it
    while `others` had the first and not the other. As pointers and partners in their order."""
    if not cut_first:
        k = (count >= least) & ((people[i] - count >= others) if others else True); i, j, count = i[k], j[k], count[k]
    o = np.lexsort((j, -count, i)); i, j, count = i[o], j[o], count[o]
    place = np.arange(len(i)) - np.searchsorted(i, i)
    k = place < top
    if cut_first: k &= (count >= least) & ((people[i] - count >= others) if others else True)  # counts of times can pass the number of people, so without others nothing is asked
    i, j = i[k], j[k]
    return np.searchsorted(i, np.arange(n + 1)), j.astype(np.int64)

@nb.njit(cache=True)
def _context(page, sess, ts, item, visit, last_look):
    """Of each page: the different products of its visit so far, latest first."""
    ptr, out = [0], []
    for p in page:
        got = []
        q = p
        while q >= 0 and visit[q] == visit[p]:
            if item[q] not in got: got.append(item[q])
            elif not last_look:  # by the first look: a product seen again moves back to where it was first
                got.remove(item[q]); got.append(item[q])
            q -= 1
        if not last_look and item[p] != got[0]:
            got.remove(item[p]); got.insert(0, item[p])
        out.extend(got); ptr.append(len(out))
    return np.array(ptr), np.array(out)

@nb.njit(cache=True)
def _right(page, sess, ts, item, visit, bptr, bt, bi, days, buys_too=False):
    """Of each page: what its session buys in `days` after it and had not looked at, and the product that it comes to next."""
    ptr, out, nxt = [0], [], np.full(len(page), -1)
    n = len(sess)
    for k, p in enumerate(page):
        s = sess[p]
        got = []
        for q in range(bptr[s], bptr[s + 1]):
            if bt[q] < ts[p] or bt[q] >= ts[p] + days * 86_400_000: continue
            if bi[q] in got: continue
            seen, r = False, p
            while r >= 0 and sess[r] == s:
                if item[r] == bi[q]: seen = True; break
                r -= 1
            if not seen: got.append(bi[q])
        out.extend(got); ptr.append(len(out))
        q = p + 1
        while q < n and visit[q] == visit[p]:
            if item[q] != item[p]: nxt[k] = item[q]; break
            q += 1
        if buys_too:  # the first other product that the visit looks at or buys; a pause of 30 minutes ends it
            q, r, now = p + 1, bptr[s], ts[p]
            while r < bptr[s + 1] and bt[r] < ts[p]: r += 1
            nxt[k] = -1
            while True:
                a = ts[q] if q < n and sess[q] == s else 1 << 62
                b = bt[r] if r < bptr[s + 1] else 1 << 62
                e = min(a, b)
                if e - now > 1_800_000: break
                if a <= b: x = item[q]; q += 1
                else: x = bi[r]; r += 1
                now = e
                if x != item[p]: nxt[k] = x; break
    return np.array(ptr), np.array(out), nxt

@nb.njit(cache=True)
def _top(items, key, stamp, now, most, out, m):
    """Append to out the `most` items of highest key that do not have the stamp."""
    base = m
    for i in items:
        if key[i] <= 0 or stamp[i] == now: continue
        if m - base == most and key[i] <= key[out[m - 1]]: continue
        if m - base < most: m += 1
        q = m - 1
        while q > base and key[out[q - 1]] < key[i]:
            out[q] = out[q - 1]; q -= 1
        out[q] = i
    return m

@nb.njit(cache=True)
def lists(ptime, cptr, ctx, pcat, item_cat, cat_ptr, cat_items, alltime, bought, st, sp, si, npair, n,
          rptr, rids, L, skip, wr, wc, depth, ws, fill_cat, window, decay, K, ties_all=True, unseen_first=False):
    """The K products each way shows at each page (pages in the order of time), and how many it fills by itself.
    st, sp, si: purchases by time, the pair (session, product) of each and its product."""
    P = len(ptime)
    out, own = np.full((P, K), -1), np.zeros(P, np.int64)
    mult, c14 = np.zeros(npair, np.int64), np.zeros(n, np.int64)
    key = np.zeros(n, np.int64)
    for i in range(n):
        if bought[i]: key[i] = alltime[i] * (1 << 20) + (n - i)
    lo = hi = 0
    stamp, taken, score, mark = np.full(n, -1), np.full(n, -1), np.zeros(n), np.full(n, -1)
    everything = np.flatnonzero(bought)
    buf, touched = np.zeros(max(depth, K) + 1, np.int64), np.zeros(n, np.int64)
    for p in range(P):
        t = ptime[p]
        while hi < len(st) and st[hi] < t:
            if bought[si[hi]]:
                mult[sp[hi]] += 1
                if mult[sp[hi]] == 1:
                    i = si[hi]; c14[i] += 1; key[i] = (c14[i] << 40) + (alltime[i] * (1 << 20) if ties_all else 0) + (n - i)
            hi += 1
        while lo < hi and st[lo] < t - window:
            if bought[si[lo]]:
                mult[sp[lo]] -= 1
                if mult[sp[lo]] == 0:
                    i = si[lo]; c14[i] -= 1; key[i] = (c14[i] << 40) + (alltime[i] * (1 << 20) if ties_all or c14[i] == 0 else 0) + (n - i)
            lo += 1
        for q in range(cptr[p], cptr[p + 1]): stamp[ctx[q]] = p  # products of this visit
        m, r = 0, 0
        for q in range(cptr[p], cptr[p + 1]):
            if r == L: break
            i = ctx[q]
            if skip and not bought[i]: continue
            w = decay[r]
            r += 1
            if wr:
                for x in range(rptr[i], rptr[i + 1]):
                    j = rids[x]
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wr * w / (x - rptr[i] + 1)
            c = item_cat[i]
            if wc and c:
                d = _top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p if unseen_first else -2, depth, buf, 0)
                for x in range(d):
                    j = buf[x]
                    if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                    score[j] += wc * w / (x + 1)
        if ws:
            d = _top(everything, key, stamp, p if unseen_first else -2, depth, buf, 0)
            for x in range(d):
                j = buf[x]
                if mark[j] != p: mark[j] = p; score[j] = 0; touched[m] = j; m += 1
                score[j] += ws / (x + 1)
        got = 0
        while got < K:
            best = -1
            for x in range(m):
                j = touched[x]
                if stamp[j] == p or not bought[j]: continue
                if best < 0 or score[j] > score[best] + 1e-12 or (abs(score[j] - score[best]) <= 1e-12 and j < best): best = j
            if best < 0: break
            out[p, got] = best; got += 1; stamp[best] = p
        own[p] = got
        if got < K and fill_cat and pcat[p]:
            c = pcat[p]
            d = _top(cat_items[cat_ptr[c]:cat_ptr[c + 1]], key, stamp, p, K - got, buf, 0)
            for x in range(d): out[p, got] = buf[x]; got += 1; stamp[buf[x]] = p
            own[p] = own[p] if m else (d if not (wr or wc or ws) else 0)
        if got < K:
            d = _top(everything, key, stamp, p, K - got, buf, 0)
            for x in range(d): out[p, got] = buf[x]; got += 1
    return out, own

@nb.njit(cache=True)
def hits(out, rptr, right, nxt, k):
    """Right products of each page among the first k, and those without the product that comes next."""
    a, b = np.zeros(len(out)), np.zeros(len(out))
    for p in range(len(out)):
        for x in out[p, :k]:
            if x < 0: break
            for q in range(rptr[p], rptr[p + 1]):
                if right[q] == x:
                    a[p] += 1
                    if x != nxt[p]: b[p] += 1
    return a, b

@nb.njit(cache=True)
def _draw(num, den, draws, seed):
    np.random.seed(seed)
    n, out = len(num), np.empty(draws)
    for d in range(draws):
        x = y = 0.
        for _ in range(n):
            k = int(np.random.random() * n); x += num[k]; y += den[k]
        out[d] = x / y - 1
    return out

def boot(num, den, draws=10_000, seed=42):
    """num and den by session: the change of the sums and its 95% interval. draws=0: by the ratio's own variance, for the many tables beside."""
    r = num.sum() / den.sum()
    if not draws:
        e = 1.96 * np.std(num - r * den) / np.sqrt(len(num)) / den.mean()
        return r - 1, r - 1 - e, r - 1 + e
    return r - 1, *np.quantile(_draw(num, den, draws, seed), [.025, .975])

def show(x): return f"{x[0]:+.1%} ({x[1]:+.1%} to {x[2]:+.1%})"
