"""The new-item layer of D066: vectors at request time for the items without
train events, from a content prior and the item step of implicit ALS.

v_i(ts) = (G + λ_c I + (α − 1) Σ_j u_j u_jᵀ)⁻¹ (α Σ_j u_j + λ_c W c_i), over
the distinct users j with an event on i before ts, u_j being j's vector at
its earliest event on i, from j's events strictly before that time. G = UᵀU
from the ALS fit whose item factors are the bundle's. Offline only (stage 1).
"""

import bisect
from collections import defaultdict

import implicit
import numpy as np
import scipy.linalg
import scipy.sparse as sp

import build
import fresh

KINDS = ("encoder", "exact")  # u_j's kind (D066 point 3), in the order D066 point 4 lists them
RIDGE = (0.1, 1.0, 10.0, 100.0)
SCALES = (0.01, 0.1, 1.0, 10.0, 100.0)  # λ_c = s · tr(G) / D


def als_factors(train, item_ix, als):
    """build.als_vectors's item vectors, and the user factors of the same fit."""
    users = sorted({u for u, _, _ in train})
    user_ix = {u: n for n, u in enumerate(users)}
    train_items = sorted({item_ix[i] for _, i, _ in train})
    col = {iid: n for n, iid in enumerate(train_items)}
    rows = np.array([user_ix[u] for u, _, _ in train])
    cols = np.array([col[item_ix[i]] for _, i, _ in train])
    ui = sp.csr_matrix((np.ones(len(train), dtype=np.float32), (rows, cols)), shape=(len(users), len(train_items)))
    ui.sum_duplicates()
    ui.data[:] = 1.0
    model = implicit.cpu.als.AlternatingLeastSquares(**als, random_state=build.SEED, num_threads=1)
    model.fit(ui, show_progress=False)
    vecs = np.zeros((len(item_ix) + 1, als["factors"]), dtype=np.float32)
    vecs[train_items] = model.item_factors
    return vecs, np.asarray(model.user_factors), user_ix


def ridge(codes, vecs, trained, strength):
    """W and intercept b of a ridge regression from codes to vecs over the
    rows where trained is True only (D066 point 2), in float64."""
    x, y = codes[trained].astype(np.float64), vecs[trained].astype(np.float64)
    xm, ym = x.mean(axis=0), y.mean(axis=0)
    xc, yc = x - xm, y - ym
    w = np.linalg.solve(xc.T @ xc + strength * np.eye(x.shape[1]), xc.T @ yc)
    return w, ym - xm @ w


class Histories:
    """Each user's events, deduplicated by event ID, ordered by time, then
    event ID, as history.Store keeps them; only items item_ix knows."""

    def __init__(self, rows, item_ix):
        by_user = defaultdict(set)
        for u, raw, ts in rows:
            if raw in item_ix:
                by_user[u].add((ts, fresh.event_id(u, raw, ts), item_ix[raw]))
        self.ts, self.items = {}, {}
        for u, evs in by_user.items():
            evs = sorted(evs)
            self.ts[u] = [e[0] for e in evs]
            self.items[u] = [e[2] for e in evs]

    def before(self, user, t):
        """user's items of the events strictly before t, oldest first."""
        ts = self.ts.get(user)
        return [] if ts is None else self.items[user][: bisect.bisect_left(ts, t)]


def encoder_vector(m, vecs, hist):
    """The service's fold-in user vector (D058), in float64; zero without history."""
    if not hist:
        return np.zeros(vecs.shape[1])
    return build.fold_in(m, vecs, hist).astype(np.float64)


def exact_vector(gram_y, vecs, hist, alpha):
    """The exact implicit ALS user solve over hist's last MAX_SEQ_LEN items
    (als_grid.exact_vectors for one request), in float64."""
    h = hist[-build.MAX_SEQ_LEN :]
    if not h:
        return np.zeros(vecs.shape[1])
    ids, counts = np.unique(h, return_counts=True)
    y, c = vecs[ids].astype(np.float64), alpha * counts.astype(np.float64)
    b = c @ y
    if not np.any(b):
        return np.zeros(vecs.shape[1])
    return scipy.linalg.cho_solve(scipy.linalg.cho_factor(gram_y + (y.T * (c - 1)) @ y), b)


def layer_items(vecs):
    """The internal IDs that may enter the layer: zero rows of vecs, no
    train event (D066 point 1), padding row 0 left out."""
    return set(np.flatnonzero(~np.any(vecs != 0, axis=1)).tolist()) - {0}


def first_events(rows, item_ix, layer):
    """For each internal ID in layer, its distinct users' earliest events, as
    (time, event ID, user), sorted; a user's later events on it are dropped."""
    first = {}
    for u, raw, ts in rows:
        i = item_ix.get(raw)
        if i not in layer:
            continue
        e = (ts, fresh.event_id(u, raw, ts), u)
        if (i, u) not in first or e < first[i, u]:
            first[i, u] = e
    out = defaultdict(list)
    for (i, _), e in first.items():
        out[i].append(e)
    return {i: sorted(evs) for i, evs in out.items()}


class Layer:
    """Each layer item's vector after each time at which it has events:
    times[i] ascending, vectors[i] the float32 rows. v(i, ts) is the entry
    of the last time before ts, None before the item's first event."""

    def __init__(self, times, vectors):
        self.times, self.vectors = times, vectors

    def at(self, item, ts):
        t = self.times.get(item)
        if t is None:
            return None
        k = bisect.bisect_left(t, ts)
        return None if k == 0 else self.vectors[item][k - 1]

    def entries(self):
        """Every entry as (time, item, vector), sorted by time, then item."""
        return sorted(((t, i, v) for i in self.times for t, v in zip(self.times[i], self.vectors[i])), key=lambda e: (e[0], e[1]))


def build_layer(firsts, user_vec, base_inv, alpha, lam, prior):
    """The Layer of firsts (first_events, by internal ID), user_vec(user, t)
    giving u_j in float64, base_inv = (G + lam I)⁻¹, prior[i] = W c_i: one
    Sherman–Morrison update per distinct user in time order, the vector
    taken after the last event at each time (D066 point 6)."""
    times, vectors = {}, {}
    for item, evs in firsts.items():
        inv, b = base_inv.copy(), np.zeros(base_inv.shape[0])
        ts_list, vs = [], []
        for k, (t, _, user) in enumerate(evs):
            u = user_vec(user, t)
            if alpha != 1 and np.any(u):
                au = inv @ u
                inv -= (alpha - 1) * np.outer(au, au) / (1 + (alpha - 1) * (u @ au))
            b += alpha * u
            if k + 1 == len(evs) or evs[k + 1][0] != t:
                ts_list.append(t)
                vs.append((inv @ (b + lam * prior[item])).astype(np.float32))
        times[item], vectors[item] = ts_list, vs
    return Layer(times, vectors)


def direct(evs, ts, user_vec, gram, alpha, lam, prior_i):
    """v_i(ts) solved from scratch from the events of evs strictly before ts:
    the reference of the property tests; None without such an event."""
    seen, us = set(), []
    for t, _, user in sorted(evs):
        if t < ts and user not in seen:
            seen.add(user)
            us.append(user_vec(user, t))
    if not us:
        return None
    u = np.array(us)
    a = gram + lam * np.eye(gram.shape[0]) + (alpha - 1) * u.T @ u
    return np.linalg.solve(a, alpha * u.sum(axis=0) + lam * prior_i)


class VectorsAt:
    """The item vectors at a moving time: the bundle's rows, and the layer's
    entries before ts applied in time order. active marks the rows vector
    retrieval may return: items with a train vector, and layer items with
    an entry before ts. advance takes non-decreasing times."""

    def __init__(self, vecs, layer):
        self.m = vecs.copy()
        self.m64 = vecs.astype(np.float64)  # the same rows in float64, for the dot products
        self.active = np.any(vecs != 0, axis=1)
        self.entries = layer.entries() if layer is not None else []
        self.k = 0

    def advance(self, ts):
        while self.k < len(self.entries) and self.entries[self.k][0] < ts:
            _, i, v = self.entries[self.k]
            self.m[i] = v
            self.m64[i] = v
            self.active[i] = True
            self.k += 1
        return self.m


def top_union(scores, active, seen, n=200):
    """The n best rows of scores among active rows not in seen and not 0,
    ties to the lower ID: one exact search over the bundle's vectors and the
    layer together, equal to merging each one's n best (property 6)."""
    pool = np.flatnonzero(active)
    pool = pool[(pool != 0) & ~np.isin(pool, list(seen))]
    return pool[np.lexsort((pool, -scores[pool]))[:n]]


def merge_tops(a, b, scores, n=200):
    """Merge two lists of hits, each sorted by score then ID, into the n best."""
    both = np.array(sorted(set(a.tolist()) | set(b.tolist())), dtype=np.int64)
    return both[np.lexsort((both, -scores[both]))[:n]]
