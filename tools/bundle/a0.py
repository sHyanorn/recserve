"""Gate A0 (D065, D066): the new-item layer and the frozen-table features
against S3 on the second half of each category's valid split.

  python a0.py grid   DATA BUNDLE CODES OUT --category C          choices on P (D066 point 4)
  python a0.py parity DATA BUNDLE CODES OUT --category C --grid G rankers on P, 2,000 P requests for the Go check
  python a0.py read   DATA BUNDLE CODES OUT --category C --grid G --parity DIR --commit SHA --log LOG --ranks DIR
                                                                  the rows on E, read once (D065 point 8)
  python a0.py decide OUT_VG OUT_MI                               the rule of D065 point 7

Only the train and valid split files are opened; the bundle's items.ids
gives the catalog.
"""

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass

import numpy as np
from sklearn.linear_model import LogisticRegression

import als_grid
import build
import fresh
import itemlayer as il

SPLITS = ("train", "valid")
K = 20
MMR_LAMBDA = 0.7
WINDOW_DAYS = {"Video_Games": 14, "Musical_Instruments": 30}  # M8's choices (registration, section 6.2)
PARITY_REQUESTS = 2000
FROZEN_FEATURES = ["frozen_cooc_score", "frozen_popular_score"]


def read(data, category, split):
    """A split file's rows; A0 opens train and valid only (D065 point 9)."""
    if split not in SPLITS:
        raise ValueError(f"A0 reads the train and valid splits only, not {split!r}")
    return build.read_split(data, split, category)


@dataclass(frozen=True)
class Row:
    name: str
    stream: bool  # sources from the stream state, with the recency features
    layer: bool  # D066's layer
    frozen: bool  # the frozen tables' two scores appended as features


ROWS = [Row("F0", False, False, False), Row("S3", True, False, False), Row("S3+L", True, True, False),
        Row("S3+F", True, False, True), Row("S3+L+F", True, True, True)]


class World:
    """A category's bundle, events, histories, stream state and P/E split."""

    def __init__(self, data, bundle, codes_path, category, drop_e=False):
        with open(f"{bundle}/items.ids", encoding="utf-8") as f:
            ids = f.read().split("\n")
        if ids[-1] == "":
            ids.pop()
        self.item_ix = {raw: n + 1 for n, raw in enumerate(ids)}
        with open(f"{bundle}/manifest.json") as f:
            self.manifest = json.load(f)
        self.vecs = np.load(f"{bundle}/items.npy")
        self.frozen = build.tables(*(np.load(f"{bundle}/{name}.npy") for name in ("cooc_ids", "cooc_counts", "popular")))
        with open(f"{bundle}/user_encoder.onnx", "rb") as f:
            self.encoder = build.session(f.read())
        self.codes = np.load(codes_path)
        self.category = category
        self.train, self.valid = read(data, category, "train"), read(data, category, "valid")
        times = sorted(ts for _, _, ts in self.valid)
        self.v = times[len(times) // 2]
        if drop_e:  # the isolation check of D065 point 12: E's events removed
            self.valid = [r for r in self.valid if r[2] < self.v]
        self.rows = self.train + self.valid
        self.p = sorted((r for r in self.valid if r[2] < self.v), key=lambda r: (r[2], r[0], r[1]))
        self.e = sorted((r for r in self.valid if r[2] >= self.v), key=lambda r: (r[2], r[0], r[1]))
        self.hist = il.Histories(self.rows, self.item_ix)
        self.trained = np.any(self.vecs != 0, axis=1)
        self.window = WINDOW_DAYS[category] * fresh.DAY
        self.state = None

    def stream(self):
        if self.state is None:
            self.state = fresh.State(self.rows, self.item_ix)
        return self.state

    def user_vector(self, hist):
        """B1's encoder through ONNX Runtime, as the service runs it; None for none."""
        if not hist:
            return None
        uv = build.encode(self.encoder, hist)
        return uv if np.any(uv) else None

    def layer(self, kind, strength, scale, users=None):
        """D066's layer for one setting; users, if given, maps a train user to
        its row of U for the diagnostic of D066 point 4."""
        als = build.ALS.get(self.category, build.BASELINE_ALS)
        g, alpha = self.gram(), als["alpha"]
        lam = scale * np.trace(g) / g.shape[0]
        w, b = il.ridge(self.codes, self.vecs, self.trained, strength)
        prior = self.codes.astype(np.float64) @ w + b
        firsts = il.first_events(self.rows, self.item_ix, il.layer_items(self.vecs))
        y = self.vecs.astype(np.float64)
        gram_y = y.T @ y + als["regularization"] * np.eye(y.shape[1])
        m = np.linalg.inv(gram_y)
        cache = {}

        def user_vec(user, t):
            if (user, t) not in cache:
                if users is not None and user in users:
                    cache[user, t] = users[user].astype(np.float64)
                elif kind == "encoder":
                    cache[user, t] = il.encoder_vector(m, self.vecs, self.hist.before(user, t))
                else:
                    cache[user, t] = il.exact_vector(gram_y, self.vecs, self.hist.before(user, t), alpha)
            return cache[user, t]

        base = np.linalg.inv(g + lam * np.eye(g.shape[0]))
        return il.build_layer(firsts, user_vec, base, alpha, lam, prior)

    def gram(self):
        """G = UᵀU, U the exact implicit ALS user step against B1's item
        vectors over each train user's distinct train items (D066 point 3,
        amended 2026-11-29)."""
        if not hasattr(self, "_gram"):
            als = build.ALS.get(self.category, build.BASELINE_ALS)
            self._u = il.user_step(self.train, self.item_ix, self.vecs, als["alpha"], als["regularization"])
            u = np.array([self._u[name] for name in sorted(self._u)])
            self._gram = u.T @ u
            np.linalg.cholesky(self._gram)  # raises unless G is positive definite, which s = 0 needs
        return self._gram


def ranks_vector_only(world, events, layer):
    """Each event's rank, from 1, by the exact dot product over the active
    rows at its time (the bundle's non-zero vectors, and the layer's items
    with an entry before it), the history's items left out, ties to the
    lower ID; 0 outside the top K, for an inactive or seen target and
    without a user vector."""
    va = il.VectorsAt(world.vecs, layer)
    ids = np.arange(len(world.vecs))
    out = np.zeros(len(events), dtype=np.int32)
    for n, (user, raw, ts) in enumerate(events):
        va.advance(ts)
        hist = world.hist.before(user, ts)
        uv = world.user_vector(hist)
        t = world.item_ix[raw]
        if uv is None or not va.active[t] or t in set(hist):
            continue
        s = va.m64 @ uv.astype(np.float64)
        s[~va.active] = -np.inf
        s[0] = -np.inf
        s[hist] = -np.inf
        r = 1 + int((s > s[t]).sum()) + int(((s == s[t]) & (ids < t)).sum())
        out[n] = r if r <= K else 0
    return out


def grid(world):
    """D066 point 4: every setting's recall@10 and NDCG@10 on P; the chosen
    one; and, for it, the figure with U's rows for train users."""
    rows, ranks = [], {}
    for kind in il.KINDS:
        for strength in il.RIDGE:
            for scale in il.SCALES:
                r = ranks[kind, strength, scale] = ranks_vector_only(world, world.p, world.layer(kind, strength, scale))
                rows.append({"kind": kind, "ridge": strength, "scale": scale, **{k: float(v) for k, v in als_grid.metrics(r).items()}})
                print(json.dumps(rows[-1]), file=sys.stderr, flush=True)
    order = {(k, s, c): n for n, (k, s, c) in enumerate((k, s, c) for k in il.KINDS for s in il.RIDGE for c in il.SCALES)}
    best = min(rows, key=lambda r: (-round(r["recall@10"], 4), -r["ndcg@10"], order[r["kind"], r["ridge"], r["scale"]]))
    eig = np.linalg.eigvalsh(world.gram())
    u_rows = ranks_vector_only(world, world.p, world.layer(best["kind"], best["ridge"], best["scale"], users=world._u))
    none = ranks_vector_only(world, world.p, None)
    return {"settings": rows, "chosen": best, "chosen_with_u_rows": {k: float(v) for k, v in als_grid.metrics(u_rows).items()},
            "without_layer": {k: float(v) for k, v in als_grid.metrics(none).items()},
            "gram_eigenvalues": {"min": float(eig[0]), "max": float(eig[-1])},
            "new_item_targets": new_item_targets(world, ranks[best["kind"], best["ridge"], best["scale"]]),
            "item_step_against_items_npy": item_step_check(world), "window_on_p": window_on_p(world)}


def new_item_targets(world, ranks):
    """D066's stop check (amended 2026-11-29): on the P events whose target
    has no train event, the chosen setting's vector recall@10 (ranks, one
    per P event; an event whose user has no history is a miss) beside the
    stream popular source's at the category's window, the history's items
    left out, on the same events."""
    layer = il.layer_items(world.vecs)
    pick = [n for n, (_, raw, _) in enumerate(world.p) if world.item_ix[raw] in layer]
    if not pick:
        raise ValueError("no P event has a target without train events")
    st = world.stream()
    pop = np.array([fresh.popularity_rank(st, world.item_ix[raw], ts, world.window, set(world.hist.before(u, ts)))
                    for u, raw, ts in (world.p[n] for n in pick)])
    vec = ranks[pick]
    return {"events": len(pick), "vector_recall@10": float(((vec >= 1) & (vec <= 10)).mean()),
            "stream_popular_recall@10": float(((pop >= 1) & (pop <= 10)).mean())}


def item_step_check(world, n=500):
    """D066 point 4: the exact item step from U's rows over each train
    item's train users, ALS's λ, no prior, against items.npy, as relative
    differences; and the same with confidence 1 + α."""
    als = build.ALS.get(world.category, build.BASELINE_ALS)
    g, alpha, lam = world.gram(), als["alpha"], als["regularization"]
    users = defaultdict(set)
    for u, raw, _ in world.train:
        users[world.item_ix[raw]].add(u)
    items = np.random.default_rng(build.SEED).choice(np.flatnonzero(world.trained), size=n, replace=False)
    out = {}
    for name, c in (("alpha", alpha), ("one_plus_alpha", 1 + alpha)):
        rel = []
        for i in items:
            uj = np.array([world._u[u] for u in sorted(users[i])], dtype=np.float64)
            v = np.linalg.solve(g + lam * np.eye(len(g)) + (c - 1) * uj.T @ uj, c * uj.sum(axis=0))
            y = world.vecs[i].astype(np.float64)
            rel.append(np.linalg.norm(v - y) / np.linalg.norm(y))
        out[name] = {"median": float(np.median(rel)), "max": float(np.max(rel))}
    return out


def window_on_p(world):
    """D065 point 3: the registration's window rule (section 6.2) on P alone."""
    st = world.stream()
    scores = []
    for d in (1, 3, 7, 14, 30):
        r = np.array([fresh.popularity_rank(st, world.item_ix[raw], ts, d * fresh.DAY, set(world.hist.before(u, ts)))
                      for u, raw, ts in world.p])
        hit = (r >= 1) & (r <= 10)
        scores.append((d, hit.mean(), np.where(hit, 1 / np.log2(r + 1.0), 0).mean()))
    return {"recall@10": {d: float(h) for d, h, _ in scores}, "selected_days": fresh.select_window(scores)}


def candidates(world, row, m32, m64, active, ts, hist, uv):
    """The service's ranker input for one request of row (SPEC §8, D060,
    D066 point 5): candidates best first, their retrieval scores and features."""
    if row.stream:
        src = build.streamed(world.stream(), ts, world.window, recency=True)
    else:
        src = world.frozen
    cooc, pop = build.source_scores(src, hist)
    seen = set(hist)
    ids = set(cooc) | set(pop)
    if uv is not None:
        dots = m64 @ uv.astype(np.float64)
        ids |= set(il.top_union(dots, active, seen, build.VECTOR_TOP).tolist())
    ids = np.array(sorted(ids - seen - {0}), dtype=np.int64)
    if uv is not None:
        score = dots[ids]
    else:
        score = np.array([max(cooc.get(i, 0.0), pop.get(i, 0.0)) for i in ids.tolist()])
    order = np.lexsort((ids, -score))[: build.RANKER_ROWS]
    ids, score = ids[order], score[order]
    x = build.features(m32, cooc, pop, hist, uv, ids, src.recency)
    if row.frozen:
        fc, fp = build.source_scores(world.frozen, hist)
        extra = np.array([[fc.get(i, 0.0), fp.get(i, 0.0)] for i in ids.tolist()], dtype=np.float64).reshape(len(ids), 2)
        x = np.hstack([x.astype(np.float64), extra]).astype(np.float32)
    return ids, score, x


def mmr(m32, ids, scores, k=K, lam=MMR_LAMBDA):
    """recommend.mmr: relevance the scores scaled to [0, 1], redundancy the
    highest cosine to a picked item (0 before any), ties to the lower ID."""
    if len(ids) == 0:
        return ids
    lo, hi = scores.min(), scores.max()
    rel = np.ones(len(ids)) if hi == lo else (scores - lo) / (hi - lo)
    v = m32[ids]
    norm = np.sqrt((v.astype(np.float64) ** 2).sum(axis=1))
    inv = np.where(norm > 0, 1 / np.where(norm > 0, norm, 1), 0).astype(np.float32)
    red = np.zeros(len(ids))
    free = np.ones(len(ids), dtype=bool)
    out = []
    for _ in range(min(k, len(ids))):
        val = np.where(free, lam * rel - (1 - lam) * red, -np.inf)
        tied = np.flatnonzero(val == val.max())
        p = tied[np.argmin(ids[tied])]
        out.append(p)
        free[p] = False
        cos = ((v @ v[p]).astype(np.float32) * inv * inv[p]).astype(np.float64)
        red = np.maximum(red, cos)
    return ids[out]


class Ranker:
    def __init__(self, w, b):
        self.model = build.linear_ranker(w, b).SerializeToString()
        self.sess = build.session(self.model)
        self.n = len(w)

    def __call__(self, x):
        pad = np.zeros((build.RANKER_ROWS, self.n), dtype=np.float32)
        pad[: len(x)] = x
        return self.sess.run(["score"], {"features": pad})[0][: len(x)].astype(np.float64)


def layer_for(world, row, chosen):
    return world.layer(chosen["kind"], chosen["ridge"], chosen["scale"]) if row.layer else None


def train_ranker(world, row, layer):
    """D065 point 5: a request at each P user's first P event, for users with
    train events, labelled with the user's P items; fit as build.train_ranker."""
    labels, first = defaultdict(set), {}
    for user, raw, ts in world.p:
        labels[user].add(world.item_ix[raw])
        first[user] = min(ts, first.get(user, ts))
    va = il.VectorsAt(world.vecs, layer)
    queries = {}
    for user in sorted(first, key=lambda u: (first[u], u)):
        hist = world.hist.before(user, first[user])
        if not hist:
            continue
        m32 = va.advance(first[user])
        uv = world.user_vector(hist)
        ids, _, x = candidates(world, row, m32, va.m64, va.active, first[user], hist, uv)
        y = np.isin(ids, list(labels[user]))
        if y.any():
            queries[user] = (x, y)
    q = [queries[u] for u in sorted(queries)]
    held = set(np.random.default_rng(build.SEED).choice(len(q), size=int(len(q) * build.RANKER["held_out_share"]), replace=False).tolist())
    fit = [x for k, x in enumerate(q) if k not in held]
    x = np.concatenate([f[0] for f in fit]).astype(np.float64)
    y = np.concatenate([f[1] for f in fit])
    mean, std = x.mean(axis=0), x.std(axis=0)
    std[std == 0] = 1
    lr = LogisticRegression(C=build.RANKER["C"], max_iter=1000).fit((x - mean) / std, y)
    w = lr.coef_[0] / std
    b = float(lr.intercept_[0] - np.sum(lr.coef_[0] * mean / std))
    return Ranker(w, b), {"users": len(q), "held_out_users": len(held), "rows": len(y), "positives": int(y.sum()),
                          "weights": w.tolist(), "bias": b}


def respond(world, row, ranker, m32, m64, active, ts, hist):
    uv = world.user_vector(hist)
    ids, _, x = candidates(world, row, m32, m64, active, ts, hist, uv)
    if len(ids) == 0:
        return ids
    return mmr(m32, ids, ranker(x))


def rank_in(items, target):
    k = np.flatnonzero(items == target)
    return int(k[0]) + 1 if len(k) else 0


def run_rows(world, events, rankers, layers):
    """Each row's rank of each event's item in its response, 0 if absent."""
    out = {}
    for row in ROWS:
        va = il.VectorsAt(world.vecs, layers.get(row.name))
        r = np.zeros(len(events), dtype=np.int32)
        for n, (user, raw, ts) in enumerate(events):
            m32 = va.advance(ts)
            items = respond(world, row, rankers[row.name], m32, va.m64, va.active, ts, world.hist.before(user, ts))
            r[n] = rank_in(items, world.item_ix[raw])
        out[row.name] = r
        print(row.name, "done", file=sys.stderr, flush=True)
    return out


def summary(ranks, events, world):
    users = np.array([u for u, _, _ in events])
    trained = np.array([world.trained[world.item_ix[raw]] for _, raw, _ in events])
    hit = {name: ((r >= 1) & (r <= 10)).astype(np.float64) for name, r in ranks.items()}
    levels = {}
    for name, r in ranks.items():
        m = als_grid.metrics(r)
        levels[name] = {**{k: float(v) for k, v in m.items()},
                        "recall@10_trained": float(hit[name][trained].mean()), "recall@10_untrained": float(hit[name][~trained].mean())}
    diffs = {}
    for a, b in (("S3+L", "S3"), ("S3+F", "S3"), ("S3+L", "S3+F"), ("S3+L+F", "S3"), ("S3", "F0")):
        mean, lo, hi = als_grid.user_bootstrap(hit[a] - hit[b], users)
        diffs[f"{a} - {b}"] = {"mean": float(mean), "lo": float(lo), "hi": float(hi)}
    d = hit["S3"][trained] - hit["F0"][trained]
    mean, lo, hi = als_grid.user_bootstrap(d, users[trained])
    diffs["S3 - F0, items with train events"] = {"mean": float(mean), "lo": float(lo), "hi": float(hi)}
    return {"events": len(events), "untrained_share": float((~trained).mean()), "levels": levels, "diffs": diffs}


def passes(d):
    """D065 point 7's rule for one difference over two categories."""
    return all(x["mean"] > 0 for x in d) and any(x["lo"] > 0 for x in d)


def decide(results):
    dl = [r["diffs"]["S3+L - S3"] for r in results]
    df = [r["diffs"]["S3+F - S3"] for r in results]
    dlf = [r["diffs"]["S3+L - S3+F"] for r in results]
    layer, frozen = passes(dl), passes(df)
    frozen_wins = frozen and all(x["mean"] < 0 for x in dlf) and any(x["hi"] < 0 for x in dlf)
    if frozen_wins or (frozen and not layer):  # the table's rows 1 and 4
        outcome = "stage 2 registers S3+F in the layer's place"
    elif layer and frozen:
        outcome = "stage 2 registers S3+L as its primary condition, S3+F as a secondary row"
    elif layer:
        outcome = "stage 2 registers S3+L as its primary condition"
    else:
        outcome = "option A stops and the work moves to option B"
    return {"layer_passes": layer, "frozen_passes": frozen, "frozen_wins": frozen_wins, "outcome": outcome}


def parity_responses(world, rankers):
    """D065 point 10: F0's and S3's responses to the first PARITY_REQUESTS of
    every ⌊|P| / PARITY_REQUESTS⌋-th P event in time order."""
    vecs64 = world.vecs.astype(np.float64)
    sample = world.p[:: max(1, len(world.p) // PARITY_REQUESTS)][:PARITY_REQUESTS]
    out = []
    for row in ROWS[:2]:
        for user, _, ts in sample:
            items = respond(world, row, rankers[row.name], world.vecs, vecs64, world.trained, ts, world.hist.before(user, ts))
            out.append({"row": row.name, "user": user, "ts": ts, "items": [int(i) for i in items]})
    return out


def isolation(world, chosen, rankers, responses, args):
    """D065 point 12: without E's events, the rankers, the chosen setting's P
    figure and the parity responses must be the same."""
    data, bundle, codes, _ = args
    noe = World(data, bundle, codes, world.category, drop_e=True)
    noe._gram, noe._u = world.gram(), world._u
    checks, retrained = {}, {}
    for row in ROWS:
        retrained[row.name], _ = train_ranker(noe, row, layer_for(noe, row, chosen))
        checks[f"ranker {row.name}"] = retrained[row.name].model == rankers[row.name].model
    fig = [als_grid.metrics(ranks_vector_only(w, w.p, w.layer(chosen["kind"], chosen["ridge"], chosen["scale"]))) for w in (world, noe)]
    checks["chosen P figure"] = fig[0] == fig[1]
    checks["parity responses"] = parity_responses(noe, retrained) == responses
    return {"passed": all(checks.values()), "checks": checks}


def pre_checks(parity, category):
    """D065 point 8: the tests pass, and the parity and isolation checks of
    the category passed, before anything is computed on E."""
    here = os.path.dirname(os.path.abspath(__file__))
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", "test_itemlayer.py", "test_a0.py"], cwd=here, capture_output=True, text=True)
    if t.returncode != 0:
        raise SystemExit(f"tests fail:\n{t.stdout[-2000:]}")
    with open(f"{parity}/requests.jsonl") as f:
        n = sum(1 for _ in f)
    mism = f"{parity}/mismatches.jsonl"
    if n != 2 * PARITY_REQUESTS or not os.path.exists(mism) or os.path.getsize(mism) != 0:
        raise SystemExit(f"{category}: the parity check has not passed ({n} requests, {mism})")
    with open(f"{parity}/isolation.json") as f:
        if not json.load(f)["passed"]:
            raise SystemExit(f"{category}: the isolation check failed")


def settings_hash(world, chosen, rankers, layer):
    """The SHA-256 of what a read's rows depend on (D065 point 8)."""
    h = hashlib.sha256()
    for t, i, v in layer.entries():
        h.update(np.int64(t).tobytes() + np.int64(i).tobytes() + v.tobytes())
    s = json.dumps({"rows": [asdict(r) for r in ROWS], "chosen": {k: chosen[k] for k in ("kind", "ridge", "scale")},
                    "v": world.v, "window": world.window, "bundle": world.manifest["model_version"], "layer": h.hexdigest(),
                    "rankers": {n: hashlib.sha256(r.model).hexdigest() for n, r in sorted(rankers.items())}}, sort_keys=True)
    return hashlib.sha256(s.encode()).hexdigest()


def open_read(log, category, commit, digest, rerun=None):
    """D065 point 8: one line per category, both from one commit; a second
    line only after a run that stopped before any figure, given a committed
    note that quotes the first line."""
    lines = []
    if os.path.exists(log):
        with open(log) as f:
            lines = [ln.rstrip("\n") for ln in f if ln.strip()]
    mine = [ln for ln in lines if ln.split()[2] == category]
    others = [ln for ln in lines if ln.split()[2] != category]
    if any(ln.split()[1] != commit for ln in others):
        raise SystemExit(f"{log}: the other category was read from another commit")
    note = ""
    if mine:
        if rerun is None or len(mine) > 1:
            raise SystemExit(f"{log} already holds {category}'s read")
        with open(rerun, "rb") as f:
            text = f.read()
        if mine[0].encode() not in text:
            raise SystemExit(f"{rerun} does not quote {category}'s first line")
        note = " rerun " + hashlib.sha256(text).hexdigest()
    os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
    with open(log, "a") as f:
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        f.write(f"{now} {commit} {category} {digest}{note}\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["grid", "parity", "read", "decide"])
    p.add_argument("args", nargs="+")
    p.add_argument("--category", default="Video_Games")
    p.add_argument("--grid", help="the grid step's output, for parity and read")
    p.add_argument("--commit")
    p.add_argument("--log")
    p.add_argument("--ranks")
    p.add_argument("--parity", help="the category's parity directory, for read: its checks must have passed")
    p.add_argument("--rerun", help="a committed note quoting the first line of a read that stopped before any figure")
    a = p.parse_args()
    if a.step == "decide":
        results = []
        for path in a.args:
            with open(path) as f:
                results.append(json.load(f))
        print(json.dumps(decide(results), indent=1))
        return
    data, bundle, codes, out = a.args
    world = World(data, bundle, codes, a.category)
    if a.step == "grid":
        res = grid(world)
        with open(out, "w") as f:
            json.dump({"category": a.category, "v": world.v, "p": len(world.p), "e": len(world.e), **res}, f, indent=1)
        return
    with open(a.grid) as f:
        g = json.load(f)
    if g["category"] != a.category:
        raise SystemExit(f"{a.grid} holds {g['category']}'s choices, not {a.category}'s")
    t = g["new_item_targets"]
    if a.step == "read" and not t["vector_recall@10"] > t["stream_popular_recall@10"]:  # D066's stop check, unrounded
        raise SystemExit(f"{a.grid}: on {t['events']} P events with targets without train events, the layer's vector recall@10 "
                         f"{t['vector_recall@10']} is not above the stream popular source's {t['stream_popular_recall@10']}: "
                         "E is not read; the PM decides (D066, amended 2026-11-29)")
    chosen = g["chosen"]
    layers = {r.name: layer_for(world, r, chosen) for r in ROWS}
    rankers, stats = {}, {}
    for row in ROWS:
        rankers[row.name], stats[row.name] = train_ranker(world, row, layers[row.name])
    if a.step == "parity":
        os.makedirs(out, exist_ok=True)
        if os.path.exists(f"{out}/mismatches.jsonl"):  # an earlier Go check's result must not pass these requests
            os.remove(f"{out}/mismatches.jsonl")
        responses = parity_responses(world, rankers)
        with open(f"{out}/requests.jsonl", "w") as f:
            for r in responses:
                f.write(json.dumps(r) + "\n")
        for row in ROWS:
            with open(f"{out}/ranker-{row.name}.onnx", "wb") as g:
                g.write(rankers[row.name].model)
        with open(f"{out}/isolation.json", "w") as f:
            json.dump(isolation(world, chosen, rankers, responses, a.args), f, indent=1)
        return
    pre_checks(a.parity, a.category)
    digest = settings_hash(world, chosen, rankers, layers["S3+L"])
    open_read(a.log, a.category, a.commit, digest, a.rerun)
    ranks = run_rows(world, world.e, rankers, layers)
    ranks["vector"] = ranks_vector_only(world, world.e, None)
    ranks["vector+L"] = ranks_vector_only(world, world.e, layers["S3+L"])
    os.makedirs(a.ranks, exist_ok=True)
    rank_sha = {}
    for name, r in ranks.items():
        path = f"{a.ranks}/{a.category}-{name}.txt"
        with open(path, "w") as f:
            f.write("\n".join(map(str, r.tolist())) + "\n")
        with open(path, "rb") as f:
            rank_sha[name] = hashlib.sha256(f.read()).hexdigest()
    res = summary({k: v for k, v in ranks.items() if not k.startswith("vector")}, world.e, world)
    res["levels"].update({k: {m: float(x) for m, x in als_grid.metrics(ranks[k]).items()} for k in ("vector", "vector+L")})
    with open(out, "w") as f:
        json.dump({"category": a.category, "commit": a.commit, "settings_hash": digest, "v": world.v, "chosen": chosen,
                   "rankers": stats, "rank_sha256": rank_sha, **res}, f, indent=1)


if __name__ == "__main__":
    main()
