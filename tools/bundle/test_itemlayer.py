"""Properties of the new-item layer (D066 point 7), each also run against a
broken variant that must fail."""

import bisect

import numpy as np
import pytest

import itemlayer as il

D = 6
ALPHA = 40.0


def stream(seed, users=14, items=9, events=160, span=6):
    """Random rows (user, raw item, ts) with many events at one time."""
    rng = np.random.default_rng(seed)
    return [(f"u{rng.integers(users)}", f"i{rng.integers(items)}", int(rng.integers(span))) for _ in range(events)]


def setup(seed):
    rng = np.random.default_rng(seed)
    rows = stream(seed)
    item_ix = {f"i{k}": k + 1 for k in range(9)}
    vecs = rng.normal(size=(10, D)).astype(np.float32)
    vecs[0] = 0
    vecs[[3, 5, 7]] = 0  # items without train events: the layer
    layer = {3, 5, 7}
    hist = il.Histories(rows, item_ix)
    m = np.linalg.inv(vecs.astype(np.float64).T @ vecs + 0.1 * np.eye(D))
    gram = rng.normal(size=(30, D)).T @ rng.normal(size=(30, D))
    gram = gram @ gram.T / 30
    prior = {i: rng.normal(size=D) for i in layer}
    return rows, item_ix, vecs, layer, hist, m, gram, prior


def user_vec_of(hist, m, vecs, before=None):
    before = before or hist.before
    return lambda user, t: il.encoder_vector(m, vecs, before(user, t))


def layer_mismatches(seed, at=None, firsts_of=None, prior_scale=1.0, lam=0.7):
    """Reads of the layer at every event time, and one past the last, that
    differ from the direct solve from the events before that time."""
    rows, item_ix, vecs, layer, hist, m, gram, prior = setup(seed)
    uv = user_vec_of(hist, m, vecs)
    firsts = (firsts_of or il.first_events)(rows, item_ix, layer)
    base = np.linalg.inv(gram + lam * np.eye(D))
    lay = il.build_layer(firsts, uv, base, ALPHA, lam, {i: prior_scale * p for i, p in prior.items()})
    bad = 0
    all_evs = il.first_events(rows, item_ix, layer)
    for i in layer:
        for ts in sorted({t for _, _, t in rows}) + [99]:
            want = il.direct(all_evs.get(i, []), ts, uv, gram, ALPHA, lam, prior[i])
            got = lay.at(i, ts) if at is None else at(lay, i, ts)
            if (want is None) != (got is None):
                bad += 1
            elif want is not None and not np.max(np.abs(got - want)) <= 1e-5 * max(1.0, np.max(np.abs(want))):  # NaN counts
                bad += 1
    return bad


@pytest.mark.parametrize("seed", range(8))
def test_layer_reads_only_events_before_ts(seed):
    assert layer_mismatches(seed) == 0


def test_layer_reading_events_at_ts_fails():
    def at_or_before(lay, item, ts):
        t = lay.times.get(item)
        k = bisect.bisect_right(t, ts) if t else 0
        return None if k == 0 else lay.vectors[item][k - 1]
    assert sum(layer_mismatches(s, at=at_or_before) for s in range(8)) > 0


def test_layer_entry_from_time_zero_fails():
    def from_zero(lay, item, ts):  # broken variant: a prior-only vector before the first event
        v = lay.at(item, ts)
        return np.ones(D, dtype=np.float32) if v is None else v
    assert sum(layer_mismatches(s, at=from_zero) for s in range(8)) > 0


def test_items_with_train_events_never_enter():
    rows, item_ix, vecs, layer, hist, m, gram, prior = setup(2)
    assert il.layer_items(vecs) == layer
    assert set(il.first_events(rows, item_ix, il.layer_items(vecs))) <= layer
    every = set(range(1, len(vecs)))  # broken variant: every item enters
    assert not set(il.first_events(rows, item_ix, every)) <= layer


def test_repeated_user_counted_twice_fails():
    def all_events(rows, item_ix, layer):
        out = {}
        for u, raw, ts in rows:
            i = item_ix.get(raw)
            if i in layer:
                out.setdefault(i, []).append((ts, il.fresh.event_id(u, raw, ts), u))
        return {i: sorted(e) for i, e in out.items()}
    assert sum(layer_mismatches(s, firsts_of=all_events) for s in range(8)) > 0


def test_prior_left_out_fails():
    assert sum(layer_mismatches(s, prior_scale=0.0) for s in range(8)) > 0


@pytest.mark.parametrize("seed", range(8))
def test_scale_zero_drops_the_prior(seed):  # s = 0, λ_c = 0 (D066, amended 2026-11-29)
    assert layer_mismatches(seed, lam=0.0) == 0
    assert layer_mismatches(seed, lam=0.0, prior_scale=0.0) == 0
    assert il.SCALES[0] == 0 and list(il.SCALES) == sorted(il.SCALES)


def test_sequential_updates_equal_direct_solve_to_1e9():
    rows, item_ix, vecs, layer, hist, m, gram, prior = setup(3)
    uv = user_vec_of(hist, m, vecs)
    firsts = il.first_events(rows, item_ix, layer)
    lam = 0.7
    base = np.linalg.inv(gram + lam * np.eye(D))
    # Unrounded: the same updates, keeping float64 vectors.
    for i, evs in firsts.items():
        inv, b = base.copy(), np.zeros(D)
        for t, _, user in evs:
            u = uv(user, t)
            au = inv @ u
            inv -= (ALPHA - 1) * np.outer(au, au) / (1 + (ALPHA - 1) * (u @ au))
            b += ALPHA * u
        got = inv @ (b + lam * prior[i])
        want = il.direct(evs, 10**9, uv, gram, ALPHA, lam, prior[i])
        assert np.max(np.abs(got - want)) <= 1e-9 * np.max(np.abs(want))


def test_user_vector_uses_events_strictly_before():
    rows, item_ix, vecs, layer, hist, m, gram, prior = setup(5)

    def naive(user, t):
        evs = sorted((ts, il.fresh.event_id(u, r, ts), item_ix[r]) for u, r, ts in set(rows) if u == user and ts < t)
        return [e[2] for e in evs]

    def at_or_before(user, t):
        ts = hist.ts.get(user, [])
        return hist.items.get(user, [])[: bisect.bisect_right(ts, t)]

    users = sorted({u for u, _, _ in rows})
    times = range(-1, 8)
    assert all(hist.before(u, t) == naive(u, t) for u in users for t in times)
    assert any(at_or_before(u, t) != naive(u, t) for u in users for t in times)


def test_ridge_ignores_items_without_train_events():
    rng = np.random.default_rng(1)
    codes, vecs = rng.normal(size=(40, 5)), rng.normal(size=(40, 3)).astype(np.float32)
    trained = np.ones(40, dtype=bool)
    trained[[0, 7, 11, 30]] = False
    vecs[~trained] = 0
    w, b = il.ridge(codes, vecs, trained, 1.0)
    codes2 = codes.copy()
    codes2[~trained] = rng.normal(size=(4, 5)) * 100
    w2, b2 = il.ridge(codes2, vecs, trained, 1.0)
    assert np.array_equal(w, w2) and np.array_equal(b, b2)
    everyone = np.ones(40, dtype=bool)
    w3, _ = il.ridge(codes2, vecs, everyone, 1.0)  # broken variant: fitted on every item
    assert not np.allclose(w, w3)


def test_union_top_equals_merge_of_tops():
    rng = np.random.default_rng(2)
    for _ in range(50):
        n = 300
        scores = np.round(rng.normal(size=n), 1)  # many ties
        trained = rng.random(n) < 0.7
        layer = ~trained & (rng.random(n) < 0.5)
        seen = set(rng.integers(1, n, 20).tolist())
        active = trained | layer
        union = il.top_union(scores, active, seen, n=40)
        a = il.top_union(scores, trained, seen, n=40)
        b = il.top_union(scores, layer, seen, n=40)
        assert np.array_equal(union, il.merge_tops(a, b, scores, n=40))
        appended = np.concatenate([a, b])[:40]  # broken variant: the layer's after the vectors'
        if not np.array_equal(appended, union):
            break
    else:
        pytest.fail("appending the layer's hits never differed from the union")


def test_vectors_at_applies_entries_before_ts():
    vecs = np.zeros((4, 2), dtype=np.float32)
    vecs[1] = 1
    def v(x):
        return np.array([x, x], np.float32)
    lay = il.Layer({2: [5, 9], 3: [9]}, {2: [v(2), v(3)], 3: [v(4)]})
    va = il.VectorsAt(vecs, lay)
    assert va.advance(5)[2].tolist() == [0, 0] and not va.active[2]
    assert va.advance(6)[2].tolist() == [2, 2] and va.active[2] and not va.active[3]
    m = va.advance(10)
    assert m[2].tolist() == [3, 3] and m[3].tolist() == [4, 4] and va.active[3]
    zero = il.VectorsAt(vecs, il.Layer({2: [5, 9]}, {2: [v(0), v(2)]}))  # a zero entry stays inactive until a non-zero one
    assert not zero.advance(6)[2].any() and not zero.active[2]
    assert zero.advance(10)[2].tolist() == [2, 2] and zero.active[2]


def test_user_step_solves_the_implicit_user_equation():
    rng = np.random.default_rng(6)
    vecs = rng.normal(size=(8, D)).astype(np.float32)
    vecs[0] = 0
    item_ix = {f"i{k}": k for k in range(1, 8)}
    train = [("a", "i1", 1), ("a", "i3", 2), ("a", "i3", 5), ("b", "i2", 1)]
    u = il.user_step(train, item_ix, vecs, ALPHA, 0.1)
    y = vecs.astype(np.float64)
    h = y[[1, 3]]  # a's distinct items; the repeated event counts once
    want = np.linalg.solve(y.T @ y + 0.1 * np.eye(D) + (ALPHA - 1) * h.T @ h, ALPHA * h.sum(axis=0))
    assert np.allclose(u["a"], want, rtol=1e-10, atol=1e-12)
    h3 = y[[1, 3, 3]]  # broken variant: the repeated event counted twice
    twice = np.linalg.solve(y.T @ y + 0.1 * np.eye(D) + (ALPHA - 1) * h3.T @ h3, ALPHA * h3.sum(axis=0))
    assert not np.allclose(u["a"], twice)
