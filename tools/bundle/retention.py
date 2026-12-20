"""What a retention costs a stream ranker (D081): build.py's ranker for a
bundle with a stream window, trained and scored without a retention and with
one, on the same held-out users of the valid split.

usage: retention.py DATA [--category C] [--encoder mean|onnx] [--stream DAYS] [--recency] [--retention DAYS]

Each ranker is trained as build.py --ranker --stream trains it, on requests
read as a gateway without -history-retention and with it reads them, but
both hold out the same users: a share RANKER["held_out_share"] of the users
with a request in both, a valid item among their candidates. It prints the
held-out users' mean recall@10 and AUC before MMR, of each ranker and of
retrieval order, and how many of their requests read a shorter or an empty
history with the retention. It reads the train and valid splits, and the
test split for its item IDs only, as build.py does.
"""

import argparse

import build  # first: it limits BLAS to one thread before numpy loads
import fresh

import numpy as np


def main(data, category, encoder, stream_days, recency, retention_days):
    train, valid, test = (build.read_split(data, split, category) for split in ("train", "valid", "test"))
    items = sorted({i for rows in (train, valid, test) for _, i, _ in rows})
    item_ix = {item: n + 1 for n, item in enumerate(items)}
    als = build.ALS.get(category, build.BASELINE_ALS)
    vecs = build.als_vectors(train, item_ix, als)
    seqs = build.sequences(train, item_ix)
    if encoder == "onnx":
        m = build.fold_in_matrix(vecs, als["regularization"])

        def user_vector(h):
            return build.fold_in(m, vecs, h)
    else:
        def user_vector(h):
            return build.mean_vector(vecs, h)
    window, retention = stream_days * fresh.DAY, retention_days * fresh.DAY
    queries = {}
    for name, r in (("without", None), ("with", retention)):
        state = fresh.State(train + valid, item_ix, r)
        history = build.retained(train, item_ix, r) if r else None
        queries[name] = build.ranker_queries(vecs, lambda ts: build.streamed(state, ts, window, recency), seqs, valid,
                                             item_ix, user_vector, history)
    both = sorted(queries["without"].keys() & queries["with"].keys())
    held = sorted(np.random.default_rng(build.SEED).choice(both, size=int(len(both) * build.RANKER["held_out_share"]), replace=False).tolist())
    first = {}
    for u, _, ts in valid:
        first[u] = min(ts, first.get(u, ts))
    kept = build.retained(train, item_ix, retention)
    read = [len(kept(u, first[u])) for u in held]
    print(f"{category}, a stream window of {stream_days} days{', recency features' if recency else ''}, encoder {encoder}, "
          f"retention {retention_days} days")
    print(f"users with a request: {len(queries['without'])} without the retention, {len(queries['with'])} with it, {len(both)} both; "
          f"{len(held)} of those held out, of whom {sum(n < len(seqs[u]) for n, u in zip(read, held))} read a shorter history "
          f"with the retention and {sum(n == 0 for n in read)} an empty one")
    out = set(held)
    for name, q in queries.items():
        w, b = build.fit_ranker([q[u] for u in q if u not in out])
        s = build.held_out_scores([q[u] for u in held], w, b)
        print(f"{name} the retention: ranker recall@10 {s['ranker']['recall_at_10']:.4f} AUC {s['ranker']['auc']:.4f}; "
              f"retrieval order recall@10 {s['retrieval']['recall_at_10']:.4f} AUC {s['retrieval']['auc']:.4f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="A stream ranker's quality without and with a retention, on the same held-out users.")
    p.add_argument("data")
    p.add_argument("--category", default="Video_Games")
    p.add_argument("--encoder", choices=["mean", "onnx"], default="onnx")
    p.add_argument("--stream", type=int, default=14, metavar="DAYS")
    p.add_argument("--recency", action="store_true")
    p.add_argument("--retention", type=int, default=365, metavar="DAYS")
    a = p.parse_args()
    main(a.data, a.category, a.encoder, a.stream, a.recency, a.retention)
