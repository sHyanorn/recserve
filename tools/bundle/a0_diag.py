"""Why the layer changes no P figure for the encoder kind, and none at all in
Musical_Instruments (gate A0, after the grid; no ranker).

usage: a0_diag.py DATA BUNDLE CODES OUT --category C

The category is loaded without E's events (as D065 point 12's isolation
check loads it), so every value comes from the train events and P's. For
each kind at s = 0 (the prior out, so the ridge strength has no effect): the
norms of the u_j at every first event of a user on a layer item, of G's rows
U, of the bundle's trained item vectors and of the layer's last entries;
and, on the P events whose target has no train event, the target's full
rank among the active rows (no top-K cut), with why an event has none.
"""

import argparse
import json

import numpy as np

import a0
import itemlayer as il


def q(x):
    x = np.asarray(x, dtype=np.float64)
    return {"n": int(x.size), **({} if x.size == 0 else {"p10": float(np.percentile(x, 10)), "median": float(np.median(x)), "p90": float(np.percentile(x, 90))})}


def full_ranks(world, events, layer):
    va = il.VectorsAt(world.vecs, layer)
    ids = np.arange(len(world.vecs))
    out, why = [], {"no_user_vector": 0, "inactive": 0, "seen": 0}
    for user, raw, ts in events:
        va.advance(ts)
        hist = world.hist.before(user, ts)
        uv = world.user_vector(hist)
        t = world.item_ix[raw]
        if uv is None:  # no history, or one of zero-vector items only
            why["no_user_vector"] += 1
            continue
        if not va.active[t]:
            why["inactive"] += 1
            continue
        if t in set(hist):
            why["seen"] += 1
            continue
        s = va.m64 @ uv.astype(np.float64)
        s[~va.active] = -np.inf
        s[0] = -np.inf
        s[hist] = -np.inf
        out.append(1 + int((s > s[t]).sum()) + int(((s == s[t]) & (ids < t)).sum()))
    return out, why


def main():
    p = argparse.ArgumentParser()
    p.add_argument("data"), p.add_argument("bundle"), p.add_argument("codes"), p.add_argument("out")
    p.add_argument("--category", required=True)
    a = p.parse_args()
    world = a0.World(a.data, a.bundle, a.codes, a.category, drop_e=True)
    world.gram()
    layer_ix = il.layer_items(world.vecs)
    targets = [e for e in world.p if world.item_ix[e[1]] in layer_ix]
    firsts = il.first_events(world.rows, world.item_ix, layer_ix)
    als = a0.build.ALS.get(world.category, a0.build.BASELINE_ALS)
    y = world.vecs.astype(np.float64)
    gram_y = y.T @ y + als["regularization"] * np.eye(y.shape[1])
    m = np.linalg.inv(gram_y)
    pairs = [(u, t) for evs in firsts.values() for t, _, u in evs]
    assert all(ts < world.v for _, _, ts in world.rows)  # no E event was loaded
    out = {"category": a.category, "target_events": len(targets),
           "norm_U_rows": q(np.linalg.norm(np.array(list(world._u.values())), axis=1)),
           "norm_trained_items": q(np.linalg.norm(y[world.trained], axis=1))}
    for kind in il.KINDS:
        if kind == "encoder":
            us = [il.encoder_vector(m, world.vecs, world.hist.before(u, t)) for u, t in pairs]
        else:
            us = [il.exact_vector(gram_y, world.vecs, world.hist.before(u, t), als["alpha"]) for u, t in pairs]
        layer = world.layer(kind, 0.1, 0.0)
        last = [v[-1] for v in layer.vectors.values()]
        ranks, why = full_ranks(world, targets, layer)
        r = np.array(ranks)
        out[kind] = {"norm_u_j_with_history": q([np.linalg.norm(u) for u in us if np.any(u)]),
                     "norm_layer_last_entries_nonzero": q([np.linalg.norm(v) for v in last if np.any(v)]),
                     "layer_items": len(last), "layer_items_last_entry_zero": int(sum(not np.any(v) for v in last)),
                     "target_rank": q(r), "target_rank_le": {str(k): int((r <= k).sum()) for k in (10, 100, 1000)}, "no_rank": why}
        print(json.dumps(out[kind]), flush=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
