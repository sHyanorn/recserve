"""One shop, its build before `start` and the pages asked after it, from the text of D375."""
import numpy as np, core
from core import DAY

class Shop:
    """clicks (cs, ct, ci, cc) by session and time, purchases (bs, bt, bi) by session, time and product, products 0..n-1."""
    def __init__(s, cs, ct, ci, cc, bs, bt, bi, n, start, end=None, cats=13, keep=False, cat=None):
        """keep: the persons are customers, so those who came before the period are asked too, if they had not bought. cat: (ct, ci, cc) of the products where the clicks name none."""
        s.n, s.start = n, start
        if end is not None:
            k = ct < end; cs, ct, ci, cc = cs[k], ct[k], ci[k], cc[k]
            k = bt < end; bs, bt, bi = bs[k], bt[k], bi[k]
        u, inv = np.unique(np.concatenate([cs, bs]), return_inverse=True)
        cs, bs = inv[:len(cs)], inv[len(cs):]
        s.S = len(u)
        first = np.full(s.S, np.iinfo(np.int64).max); np.minimum.at(first, cs, ct); np.minimum.at(first, bs, bt)
        before = first < start
        if keep:
            before = np.zeros(s.S, bool); before[bs[bt < start]] = True  # who has bought is not asked
        k = np.ones(len(ct), bool) if keep else (ct < start) | ~before[cs]  # what a session of the build does in the period is left out
        cs, ct, ci, cc = cs[k], ct[k], ci[k], cc[k]
        k = np.ones(len(bt), bool) if keep else (bt < start) | ~before[bs]
        bs, bt, bi = bs[k], bt[k], bi[k]
        s.cs, s.ct, s.ci, s.cc, s.bs, s.bt, s.bi, s.before = cs, ct, ci, cc, bs, bt, bi, before
        s.visit = core.visits(cs, ct)
        # the build
        b = bt < start
        s.alltime = np.bincount(np.unique(bs[b].astype(np.int64) * n + bi[b]) % n, minlength=n)
        s.bought = s.alltime > 0
        s.item_cat = np.zeros(n, np.int64)
        xt, xi, xc = (ct, ci, cc) if cat is None else cat
        k = np.flatnonzero((xt < start) & (xc > 0)); k = k[np.argsort(xt[k], kind="stable")]
        s.item_cat[xi[k]] = xc[k]  # the latest stands
        have = np.flatnonzero(s.bought); o = have[np.argsort(s.item_cat[have], kind="stable")]
        s.cat_items, s.cat_ptr = o, np.searchsorted(s.item_cat[o], np.arange(cats + 1))
        # best sellers: purchases by time
        o = np.argsort(bt, kind="stable")
        _, pair = np.unique(bs.astype(np.int64) * n + bi, return_inverse=True)
        s.st, s.sp, s.si, s.npair = bt[o], pair[o], bi[o].astype(np.int64), int(pair.max()) + 1

    def view_pairs(s, filter_first=True, who=None, days=None):
        k = (s.ct < s.start) & (s.ct >= (s.start - days * DAY if days else 0))
        if filter_first: k = k & s.bought[s.ci]
        v, w, i = s.visit[k], s.cs[k] if who is None else who[k], s.ci[k]
        one = core.firsts(v, i, s.n); v, w, i = v[one], w[one], i[one]
        a, b, c = core.pairs(v, w, i, s.n)
        if not filter_first: m = s.bought[a] & s.bought[b]; a, b, c = a[m], b[m], c[m]
        people = np.bincount(np.unique(w.astype(np.int64) * s.n + i) % s.n, minlength=s.n)
        return a, b, c, people

    def order_pairs(s, by_person=False, once=False, who=None, days=None):
        k = (s.bt < s.start) & (s.bt >= (s.start - days * DAY if days else 0))
        w, t, i = s.bs[k] if who is None else who[k], s.bt[k], s.bi[k]
        o = np.lexsort((i, t, w)); w, i = w[o], i[o]
        if once: m = core.firsts(w, i, s.n); w, i = w[m], i[m]
        a, b, c = core.pairs(w, w, i, s.n, by_person=by_person)
        people = np.bincount(np.unique(w.astype(np.int64) * s.n + i) % s.n, minlength=s.n)
        return a, b, c, people

    def pages(s, sessions=20_000, each=5, days=7, seed=42, last_look=True, lot='mine', buys_too=False, kinds=None):
        """Ask: draw sessions that have a page, then pages."""
        rng = np.random.default_rng(seed)
        fp = np.full(s.S, np.iinfo(np.int64).max); np.minimum.at(fp, s.bs, s.bt)
        fp[s.before] = np.iinfo(np.int64).max
        k = fp[s.cs] < np.iinfo(np.int64).max  # all looks of who is asked, those before the period too
        idx = np.flatnonzero(k & (s.ct >= s.start)); f = fp[s.cs[idx]]
        idx = idx[(s.ct[idx] < f) & (s.ct[idx] >= f - days * DAY)]
        # the first look at the product in its visit; visits run over all clicks of the session
        lo = np.flatnonzero(k); one = np.zeros(len(s.ct), bool); one[lo[core.firsts(s.visit[lo], s.ci[lo], s.n)]] = True
        idx = idx[one[idx]]
        if kinds: idx = idx[np.isin(s.kind[idx], kinds)]
        if lot == "study": who, idx = s._study_lot(fp, idx, sessions, each)
        else: who = np.unique(s.cs[idx])
        s.could = len(who); s.buyers = int((fp < np.iinfo(np.int64).max).sum())
        if lot != 'study' and sessions and len(who) > sessions: who = np.sort(rng.choice(who, sessions, replace=False))
        idx = idx[np.isin(s.cs[idx], who)]
        if lot == "study": each = 1 << 30
        r = rng.random(len(idx)); o = np.lexsort((r, s.cs[idx])); idx = idx[o]
        place = np.arange(len(idx)) - np.searchsorted(s.cs[idx], s.cs[idx])
        idx = idx[place < each]
        idx = idx[np.argsort(s.ct[idx], kind="stable")]
        s.page, s.ptime = idx, s.ct[idx]
        who = np.unique(s.cs[idx])  # who has no page is not counted
        s.pwho = np.searchsorted(who, s.cs[idx]); s.asked = len(who)
        s.cptr, s.ctx = core._context(idx, s.cs, s.ct, s.ci, s.visit, last_look)
        s.pcat = s.item_cat[s.ci[idx]]
        bptr = np.searchsorted(s.bs, np.arange(s.S + 1))
        s.rptr, s.right, s.nxt = core._right(idx, s.cs, s.ct, s.ci, s.visit, bptr, s.bt, s.bi, days, buys_too)
        s.per = np.bincount(s.pwho, minlength=s.asked)

    def _study_lot(s, fp, idx, sessions, each):
        """The lots of visits.py `pages`, read there and written anew: the same sessions and pages."""
        rng = np.random.default_rng(42)
        who = np.sort(rng.permutation(np.flatnonzero(fp < np.iinfo(np.int64).max))[:sessions])
        lo, hi, keep = np.searchsorted(s.cs[idx], who), np.searchsorted(s.cs[idx], who, "right"), []
        for a, b in zip(lo.tolist(), hi.tolist()): keep.append(a + np.sort(rng.permutation(b - a)[:each]))
        return who, idx[np.concatenate(keep)]

    def way(s, rows=None, L=0, skip=False, wr=0., wc=0., depth=50, ws=0., fill_cat=True, window=14 * DAY, decay=None, K=10, ties_all=True, unseen_first=False):
        rp, ri = rows if rows is not None else (np.zeros(s.n + 1, np.int64), np.zeros(1, np.int64))
        decay = 1 / np.arange(1., L + 2) if decay is None else decay
        return core.lists(s.ptime, s.cptr, s.ctx, s.pcat, s.item_cat, s.cat_ptr, s.cat_items, s.alltime, s.bought, s.st, s.sp, s.si, s.npair, s.n,
                          rp, ri, L, skip, float(wr), float(wc), depth, float(ws), fill_cat, window, decay, K, ties_all, unseen_first)

    def mean(s, x): return np.bincount(s.pwho, x, minlength=s.asked) / s.per

    def found(s, out, k=10):
        a, b = core.hits(out, s.rptr, s.right, s.nxt, k)
        return s.mean(a), s.mean(b)
