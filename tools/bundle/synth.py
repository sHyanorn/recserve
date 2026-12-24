"""Generate a synthetic catalogue for the scale stage (D072): split files and a bundle (docs/SPEC.md §8).

usage: synth.py OUT --items N [--seed S] [--vector-seed V] [--ranker | --ranker-from DIR]

Writes OUT/Synth.{train,valid,test}.csv.gz, in the format of scripts/data.sh,
and OUT/bundle/<version>/, and prints the version. A split file already in
OUT must equal the one generated, byte for byte, so the bundles of one OUT
share their splits.

The catalogue has N items, each with a cluster of CLUSTERS, a vector (its
cluster's centre plus Gaussian noise, L2-normalized, as D008's synthetic
set) and a popularity weight drawn from ETUDE's fit to bol.com's item
popularity. USERS users each have a home cluster and MIN_EVENTS plus a
geometric number of events, EVENTS events in all on average, as
Video_Games' 5-core split has; an event's item is drawn by weight inside
the user's home cluster with probability HOME, from the whole catalogue
otherwise, and its time uniformly over DAYS days. The users, their event
counts, home clusters and times come from the seed alone, so catalogues of
any size share them; the items and the draws from the seed and N; the
vectors from the vector seed and the items' clusters, so two vector seeds
give two bundles over the same items and events. The splits cut the events
in time order at Video_Games' shares.

The bundle follows build.py: a mean user encoder, co-occurrence and
popularity tables from the train split, 20 golden cases and, with
--ranker, a logistic-regression ranker trained on the valid split, or with
--ranker-from the ranker of the bundle in DIR.
"""

import argparse
import gzip
import json
import os
import resource
import sys
import tempfile

import build  # first: it limits BLAS to one thread before numpy loads

import numpy as np
import scipy
from scipy import stats

USERS = 94_800  # Video_Games 5-core: 94.8K users (Amazon Reviews 2023 statistics page)
SPLIT_EVENTS = (736_827, 34_510, 43_249)  # Video_Games' train, valid and test events (docs/registration/m8-freshness.md)
EVENTS = sum(SPLIT_EVENTS)
MIN_EVENTS = 5
DAYS = 365
START_MS = 1_640_995_200_000  # 2022-01-01T00:00:00Z
CLUSTERS = 1000
DIM = 64
NOISE = 0.1
HOME = 0.8  # a chosen value; no measured source (D072)
# ETUDE's fit of bol.com's item popularity, scipy.stats.powerlaw per item
# (bkersbergen/etudelib synthetic.py, Apache-2.0; ETUDE, ICDE 2024, Algorithm 1).
ETUDE = {"a": 0.040690006010909816, "loc": 1, "scale": 2335}
CATEGORY = "Synth"
TOP_SHARE = 0.01  # the top 1% of items of the distribution check
TOL = {"events_per_user": 0.01, "home_share": 0.01, "top_share": 0.01}


class Catalogue:
    """The generated catalogue: per item its cluster, weight and vector;
    per event its user, internal item ID (from 1) and time; per user the
    home cluster."""

    def __init__(self, n_items, seed, vector_seed, n_users=USERS):
        users = np.random.default_rng([seed, 0])
        self.n_users = n_users
        self.home = users.integers(0, CLUSTERS, size=n_users)
        extra = users.geometric(1 / (1 + EVENTS / USERS - MIN_EVENTS), size=n_users) - 1
        self.user = np.repeat(np.arange(n_users), MIN_EVENTS + extra)
        self.ts = users.integers(START_MS, START_MS + DAYS * 86_400_000, size=len(self.user))

        items = np.random.default_rng([seed, 1, n_items])
        self.cluster = items.integers(0, CLUSTERS, size=n_items)
        self.weight = stats.powerlaw.rvs(ETUDE["a"], loc=ETUDE["loc"], scale=ETUDE["scale"], size=n_items, random_state=items)
        draws = np.random.default_rng([seed, 2, n_items])
        self.item = draw_items(self.cluster, self.weight, self.home[self.user], draws.random(len(self.user)) < HOME,
                               draws.random(len(self.user))) + 1

        vectors = np.random.default_rng([vector_seed, 3])
        centres = normalize(vectors.standard_normal((CLUSTERS, DIM), dtype=np.float32))
        self.vecs = np.zeros((n_items + 1, DIM), dtype=np.float32)
        for lo in range(0, n_items, 1 << 16):  # in chunks, so the float32 noise is never a second full copy
            hi = min(lo + (1 << 16), n_items)
            noise = NOISE * vectors.standard_normal((hi - lo, DIM), dtype=np.float32)
            self.vecs[1 + lo:1 + hi] = normalize(centres[self.cluster[lo:hi]] + noise)


def normalize(x):
    return (x / np.linalg.norm(x, axis=1, keepdims=True)).astype(np.float32)


def draw_items(cluster, weight, home, at_home, u):
    """Each event's item index: by weight among the items of its user's
    home cluster where at_home and the cluster has items, among all items
    otherwise; u holds a uniform draw in [0, 1) per event."""
    order = np.argsort(cluster, kind="stable")
    cum = np.cumsum(weight[order])
    start = np.searchsorted(cluster[order], np.arange(CLUSTERS), side="left")
    end = np.searchsorted(cluster[order], np.arange(CLUSTERS), side="right")
    lo = np.where(start > 0, cum[np.maximum(start - 1, 0)], 0.0)
    hi = np.where(end > 0, cum[np.maximum(end - 1, 0)], 0.0)
    local = at_home & (end[home] > start[home])
    a = np.where(local, lo[home], 0.0)
    b = np.where(local, hi[home], cum[-1])
    k = np.searchsorted(cum, a + u * (b - a), side="right")
    # a + u (b - a) can round up to b; the draw stays inside its range.
    k = np.minimum(k, np.where(local, end[home], len(cum)) - 1)
    return order[k]


def splits(c):
    """The events cut in time order at Video_Games' shares: each split as
    (user, item, ts) arrays, ordered by time, user and item."""
    order = np.lexsort((c.item, c.user, c.ts))
    ts = c.ts[order]
    n_train = round(len(ts) * SPLIT_EVENTS[0] / EVENTS)
    n_valid = round(len(ts) * SPLIT_EVENTS[1] / EVENTS)
    t1, t2 = ts[n_train], ts[n_train + n_valid]
    out = []
    for lo, hi in ((ts[0], t1), (t1, t2), (t2, ts[-1] + 1)):
        k = order[(c.ts[order] >= lo) & (c.ts[order] < hi)]
        out.append((c.user[k], c.item[k], c.ts[k]))
    return out


def check_splits(train, valid, test):
    """Fails unless every train event precedes every valid one, and every valid one every test one."""
    if not (train[2].max() < valid[2].min() and valid[2].max() < test[2].min()):
        sys.exit("the splits are not train < valid < test in time")


def distribution(c):
    """The generated events against the generator's settings: events per
    user; the share of events in their user's home cluster, beside its
    probability (HOME, less where a home cluster has no items, plus the
    draws from the whole catalogue that land there); and the share of events
    on the top TOP_SHARE of items by their probability of being drawn,
    beside that probability."""
    per_user = np.bincount(c.user, minlength=c.n_users)
    events_home = np.bincount(c.home[c.user], minlength=CLUSTERS).astype(np.float64)
    in_cluster = np.bincount(c.cluster, weights=c.weight, minlength=CLUSTERS)
    n = len(c.user)
    # Events whose home cluster has no items are drawn from the whole catalogue.
    empty = in_cluster == 0
    local = HOME * events_home / n
    local[empty] = 0
    p = local[c.cluster] * c.weight / np.where(empty, 1, in_cluster)[c.cluster]
    p += (1 - HOME + HOME * events_home[empty].sum() / n) * c.weight / c.weight.sum()
    at_home = np.where(empty, 0, HOME)
    home_expected = (at_home + (1 - at_home) * in_cluster / c.weight.sum()) @ events_home / n
    top = np.argsort(-p, kind="stable")[: max(1, int(len(p) * TOP_SHARE))]
    observed = np.isin(c.item - 1, top).sum() / n
    return {"events": int(n), "events_per_user": float(per_user.mean()), "min_events": int(per_user.min()),
            "home_share": float(np.mean(c.cluster[c.item - 1] == c.home[c.user])), "home_share_expected": float(home_expected),
            "top_share": float(observed), "top_share_expected": float(p[top].sum())}


def check_distribution(d):
    """Fails unless d, distribution's, is within TOL of the settings."""
    want = EVENTS / USERS
    problems = []
    if abs(d["events_per_user"] - want) > TOL["events_per_user"] * want or d["min_events"] < MIN_EVENTS:
        problems.append(f"events per user: mean {d['events_per_user']:.4f}, minimum {d['min_events']}; want {want:.4f} within 1%, minimum {MIN_EVENTS}")
    if abs(d["home_share"] - d["home_share_expected"]) > TOL["home_share"]:
        problems.append(f"home share {d['home_share']:.4f}, want {d['home_share_expected']:.4f} ± {TOL['home_share']}")
    if abs(d["top_share"] - d["top_share_expected"]) > TOL["top_share"]:
        problems.append(f"top-1% share {d['top_share']:.4f}, want {d['top_share_expected']:.4f} ± {TOL['top_share']}")
    if problems:
        sys.exit("distribution check: " + "; ".join(problems))


def cooc_table(train, n):
    """build.cooc_table over the train events, in numpy: the same pairs,
    each item's sequence ordered by time then item ID, and the same top
    COOC_TOP partners, ties to the lower ID."""
    user, item, ts = train
    order = np.lexsort((item, ts, user))
    u, it = user[order], item[order].astype(np.int64)
    xs, ys = [], []
    for d in range(1, build.COOC_WINDOW + 1):
        pair = (u[d:] == u[:-d]) & (it[d:] != it[:-d])
        a, b = it[:-d][pair], it[d:][pair]
        xs += [a, b]
        ys += [b, a]
    ids = np.zeros((n, build.COOC_TOP), dtype=np.int64)
    counts = np.zeros((n, build.COOC_TOP), dtype=np.float32)
    if not xs or sum(len(x) for x in xs) == 0:
        return ids, counts
    keys, count = np.unique(np.concatenate(xs) * n + np.concatenate(ys), return_counts=True)
    x, y = keys // n, keys % n
    order = np.lexsort((y, -count, x))
    x, y, count = x[order], y[order], count[order]
    rank = np.arange(len(x)) - np.searchsorted(x, x, side="left")
    keep = rank < build.COOC_TOP
    ids[x[keep], rank[keep]] = y[keep]
    counts[x[keep], rank[keep]] = count[keep]
    return ids, counts


def popular_list(train):
    """build.py's popular.npy: the POPULAR_TOP items with the most train
    events in the POPULAR_DAYS before the last, ties to the lower ID."""
    _, item, ts = train
    recent = item[ts > ts.max() - build.POPULAR_DAYS * 86_400_000]
    count = np.bincount(recent)
    ids = np.flatnonzero(count)
    return ids[np.lexsort((ids, -count[ids]))][: build.POPULAR_TOP].astype(np.int64)


def write_split(path, rows, users, items):
    """A split file as scripts/data.sh writes them, the same bytes for the
    same rows: no time or name in the gzip header."""
    user, item, ts = rows
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as z:
        z.write(b"user_id,parent_asin,rating,timestamp\n")
        z.write("".join(f"{users[u]},{items[i - 1]},5.0,{t}\n" for u, i, t in zip(user.tolist(), item.tolist(), ts.tolist())).encode())


def rows_of(split, users, items):
    user, item, ts = split
    return [(users[u], items[i - 1], t) for u, i, t in zip(user.tolist(), item.tolist(), ts.tolist())]


def main(out, n_items, seed=1, vector_seed=1, ranker=False, ranker_from=None, n_users=USERS):
    c = Catalogue(n_items, seed, vector_seed, n_users)
    d = distribution(c)
    check_distribution(d)
    train, valid, test = splits(c)
    check_splits(train, valid, test)
    users = [f"u{u:05d}" for u in range(n_users)]
    items = [f"i{i:07d}" for i in range(n_items)]

    os.makedirs(out, exist_ok=True)
    for name, rows in (("train", train), ("valid", valid), ("test", test)):
        path = f"{out}/{CATEGORY}.{name}.csv.gz"
        tmp = path + ".new"
        write_split(tmp, rows, users, items)
        if os.path.exists(path):
            if build.sha256(tmp) != build.sha256(path):
                os.remove(tmp)
                sys.exit(f"{path} exists and differs from the split generated with seed {seed} and {n_items} items")
            os.remove(tmp)
        else:
            os.rename(tmp, path)

    n = n_items + 1
    vecs = c.vecs
    cooc_ids, cooc_counts = cooc_table(train, n)
    popular = popular_list(train)
    cutoff = int(train[2].max())
    item_ix = {name: k + 1 for k, name in enumerate(items)}
    train_rows = rows_of(train, users, items)
    seqs = build.sequences(train_rows, item_ix)
    del train_rows

    rank, ranker_stats = None, None
    if ranker_from:
        with open(f"{ranker_from}/manifest.json") as f:
            src = json.load(f)
        if (src.get("ranker_features") != build.RANKER_FEATURES or src.get("stream")
                or build.sha256(f"{ranker_from}/ranker.onnx") != src["sha256"].get("ranker.onnx")):
            sys.exit(f"{ranker_from} has no ranker over {build.RANKER_FEATURES} without a stream window that matches its manifest")
        with open(f"{ranker_from}/ranker.onnx", "rb") as f:
            rank = f.read()
        cutoff = max(cutoff, src["train_cutoff_ts"])
        ranker_stats = {"from": src["model_version"]}
    elif ranker:
        def sources(ts):
            return build.tables(cooc_ids, cooc_counts, popular)
        w, b, ranker_stats, _ = build.train_ranker(vecs, sources, seqs, rows_of(valid, users, items), item_ix,
                                                   lambda h: build.mean_vector(vecs, h))
        rank = build.linear_ranker(w, b).SerializeToString()
        cutoff = int(valid[2].max())  # the labels' events were used in training too
    if rank and (msg := build.check_ranker(build.session(rank), len(build.RANKER_FEATURES))):
        sys.exit(f"ranker: {msg}")

    # Golden cases as build.py picks them: half from the test users with the longest histories.
    golden_src = build.tables(cooc_ids, cooc_counts, popular)
    rng = np.random.default_rng(build.SEED)
    test_users = sorted({users[u] for u in np.unique(test[0]).tolist()} & set(seqs))
    longest = sorted(test_users, key=lambda u: (-len(seqs[u]), u))[: build.GOLDEN_CASES // 2]
    rest = sorted(set(test_users) - set(longest))
    golden = []
    for u in longest + list(rng.choice(rest, size=build.GOLDEN_CASES - len(longest), replace=False)):
        hist = seqs[str(u)]
        uv = build.mean_vector(vecs, hist)
        case = {"history": hist, "user_emb": uv.tolist(), "top10": build.top_k(vecs, uv, set(hist), 10)}
        if rank:
            ids, _, x = build.ranker_input(vecs, golden_src, hist, uv if np.any(uv) else None)
            case |= {"candidates": ids.tolist(), "features": x.tolist()}
        golden.append(case)

    bundles = f"{out}/bundle"
    os.makedirs(bundles, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=bundles)
    with open(f"{tmp}/items.ids", "w") as f:
        f.writelines(i + "\n" for i in items)
    np.save(f"{tmp}/items.npy", vecs)
    np.save(f"{tmp}/cooc_ids.npy", cooc_ids)
    np.save(f"{tmp}/cooc_counts.npy", cooc_counts)
    np.save(f"{tmp}/popular.npy", popular)
    if rank:
        with open(f"{tmp}/ranker.onnx", "wb") as f:
            f.write(rank)
    with open(f"{tmp}/golden.jsonl", "w") as f:
        f.writelines(json.dumps(g, allow_nan=False) + "\n" for g in golden)
    sums = {name: build.sha256(f"{tmp}/{name}") for name in sorted(os.listdir(tmp))}
    version = build.version_of(sums)
    gen = {"seed": seed, "vector_seed": vector_seed, "users": n_users, "events_per_user": EVENTS / USERS,
           "min_events": MIN_EVENTS, "days": DAYS, "start_ms": START_MS, "clusters": CLUSTERS, "noise": NOISE,
           "home": HOME, "popularity": {"scipy.stats.powerlaw": ETUDE}, "split_events": list(SPLIT_EVENTS),
           "numpy": np.__version__, "scipy": scipy.__version__, "check": d}
    params = {"seed": build.SEED, "synthetic": gen, "cooc_window": build.COOC_WINDOW, "popular_days": build.POPULAR_DAYS}
    if rank:
        params["ranker"] = {"model": "logistic_regression", "scikit_learn": build.sklearn.__version__, **build.RANKER, **ranker_stats}
    manifest = {
        "format_version": 1,
        "model_version": version,
        "dataset": f"synthetic-{n_items}-seed{seed}-vectors{vector_seed}",
        "train_cutoff_ts": cutoff,
        "item_count": n_items,
        "dim": DIM,
        "metric": "dot",
        "normalized": True,
        "max_seq_len": build.MAX_SEQ_LEN,
        "pad_id": 0,
        "user_encoder": "mean",
        **({"ranker_features": build.RANKER_FEATURES} if rank else {}),
        "build": params,
        "sha256": sums,
    }
    with open(f"{tmp}/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    final = os.path.join(bundles, version)
    if os.path.exists(final):
        sys.exit(f"{final} exists")
    os.chmod(tmp, 0o755)
    os.rename(tmp, final)
    print(f"peak resident memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024} MiB; {json.dumps(d)}", file=sys.stderr)
    print(version)
    return version


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Generate a synthetic catalogue: splits and a bundle.")
    p.add_argument("out")
    p.add_argument("--items", type=int, required=True, help="items in the catalogue")
    p.add_argument("--seed", type=int, default=1, help="seed of the users, items and events")
    p.add_argument("--vector-seed", type=int, default=1, help="seed of the item vectors")
    r = p.add_mutually_exclusive_group()
    r.add_argument("--ranker", action="store_true", help="train and add a logistic-regression ranker")
    r.add_argument("--ranker-from", metavar="DIR", help="add the ranker of the bundle in DIR")
    p.add_argument("--users", type=int, default=USERS, help="users, for small test catalogues; their events per user stay Video_Games'")
    a = p.parse_args()
    if a.items < CLUSTERS:
        p.error(f"--items must be at least {CLUSTERS}")
    main(a.out, a.items, a.seed, a.vector_seed, a.ranker, a.ranker_from, a.users)
