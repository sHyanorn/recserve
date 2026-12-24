"""What a retention costs a stream ranker (D081): build.py's ranker for a
bundle with a stream window, trained and scored without a retention and with
one, on one population of held-out users of the valid split.

usage: retention.py DATA [--category C] [--encoder mean|onnx] [--stream DAYS] [--recency] [--retention DAYS]

The users are those with train events and a valid item, whom ranker_queries
reads. A share RANKER["held_out_share"] of them, drawn with build.SEED before
either ranker is trained, is held out of both. Each ranker is trained as
build.py --ranker --stream trains it, on the requests of its setting's other
users, read as a gateway without -history-retention and with it reads them.
A held-out user none of whose valid items is among a setting's candidates
scores recall 0 in that setting. It prints how many held-out users read a
shorter and an empty history with the retention, how many have a valid item
among each setting's candidates, the mean recall@10 before MMR of each ranker
and of retrieval order, and the mean of each user's ranker recall@10 with the
retention minus without, with a 95% interval from BOOTSTRAP resamples of the
held-out users, drawn with build.SEED. It reads the train and valid splits,
and the test split for its item IDs only, as build.py does.
"""

import argparse

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import logistic

import numpy as np

BOOTSTRAP = 10_000


def recall_at_10(scores, ids, relevant):
    top = ids[np.lexsort((ids, -scores))[:10]]
    return len(relevant & set(top.tolist())) / len(relevant)


def compare(data, category, encoder, stream_days, recency, retention_days):
    """The users, those held out, each held-out user's train events and
    those the retention keeps at their first valid event, and by setting,
    "without" and "with", its requests (build.ranker_queries) and each
    held-out user's recall@10 of its ranker and of retrieval order."""
    train, valid, test = (build.read_split(data, split, category) for split in ("train", "valid", "test"))
    items = sorted({i for rows in (train, valid, test) for _, i, _ in rows})
    item_ix = {item: n + 1 for n, item in enumerate(items)}
    als = build.ALS.get(category, build.BASELINE_ALS)
    vecs = build.als_vectors(train, item_ix, als)
    seqs = build.sequences(train, item_ix)
    if encoder == "onnx":
        m = build.fold_in_matrix(vecs, als["regularization"])

        def user_vector(h):
            return build.unit(build.fold_in(m, vecs, h))
    else:
        def user_vector(h):
            return build.mean_vector(vecs, h)
    first = {}
    for u, _, ts in valid:
        first[u] = min(ts, first.get(u, ts))
    users = sorted(u for u in first if u in seqs)
    held = sorted(np.random.default_rng(build.SEED).choice(users, size=int(len(users) * logistic.RANKER["held_out_share"]), replace=False).tolist())
    out = set(held)
    window, retention = stream_days * fresh.DAY, retention_days * fresh.DAY
    kept = build.retained(train, item_ix, retention)
    got = {"users": users, "held": held, "train_events": [len(seqs[u]) for u in held], "kept": [len(kept(u, first[u])) for u in held]}
    for name, r in (("without", None), ("with", retention)):
        state = fresh.State(train + valid, item_ix, r)
        history = build.retained(train, item_ix, r) if r else None
        q = build.ranker_queries(vecs, lambda ts: build.streamed(state, ts, window, recency), seqs, valid, item_ix, user_vector, history)
        w, b = logistic.fit_ranker([q[u] for u in q if u not in out])
        recall = {"ranker": [], "retrieval": []}
        for u in held:
            if u in q:
                x, _, ids, retrieval, rel = q[u]
                recall["ranker"].append(recall_at_10(x.astype(np.float64) @ w + b, ids, rel))
                recall["retrieval"].append(recall_at_10(retrieval, ids, rel))
            else:
                recall["ranker"].append(0.0)
                recall["retrieval"].append(0.0)
        got[name] = {"queries": q, **{k: np.array(v) for k, v in recall.items()}}
    return got


def interval(d, resamples=BOOTSTRAP):
    """The 2.5th and 97.5th percentiles of the mean of d over resamples of
    its entries with replacement, drawn with build.SEED."""
    rng = np.random.default_rng(build.SEED)
    means = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(resamples)])
    return np.percentile(means, [2.5, 97.5])


def main(data, category, encoder, stream_days, recency, retention_days):
    got = compare(data, category, encoder, stream_days, recency, retention_days)
    held, n = got["held"], len(got["held"])
    shorter = sum(k < t for k, t in zip(got["kept"], got["train_events"]))
    empty = sum(k == 0 for k in got["kept"])
    print(f"{category}, a stream window of {stream_days} days{', recency features' if recency else ''}, encoder {encoder}, "
          f"retention {retention_days} days")
    print(f"users with train events and a valid item: {len(got['users'])}; {n} held out of both rankers, drawn with seed {build.SEED}, "
          f"of whom {shorter} ({shorter / n:.1%}) read a shorter history with the retention and {empty} ({empty / n:.1%}) an empty one")
    for name in ("without", "with"):
        g = got[name]
        print(f"{name} the retention: {sum(u in g['queries'] for u in held)} held-out users with a valid item among the candidates; "
              f"ranker recall@10 {g['ranker'].mean():.4f}, retrieval order recall@10 {g['retrieval'].mean():.4f}")
    d = got["with"]["ranker"] - got["without"]["ranker"]
    lo, hi = interval(d)
    print(f"ranker recall@10 with the retention minus without, by user: mean {d.mean():+.4f}, "
          f"95% interval {lo:+.4f} to {hi:+.4f} ({BOOTSTRAP} resamples of the held-out users, seed {build.SEED})")
    return got


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="A stream ranker's quality without and with a retention, on one population of held-out users.")
    p.add_argument("data")
    p.add_argument("--category", default="Video_Games")
    p.add_argument("--encoder", choices=["mean", "onnx"], default="onnx")
    p.add_argument("--stream", type=int, default=14, metavar="DAYS")
    p.add_argument("--recency", action="store_true")
    p.add_argument("--retention", type=int, default=365, metavar="DAYS")
    a = p.parse_args()
    main(a.data, a.category, a.encoder, a.stream, a.recency, a.retention)
