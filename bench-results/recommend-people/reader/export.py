"""An export as seqrec-lab's for --vectors-from, learned from the oldest of the three files alone. Its vectors are ALS's, made with the builder's own functions.

usage: export.py DATA OUT"""

import json
import os
import sys

import numpy as np

from common import tools

sys.path.insert(0, str(tools("new")))
import build

data, out = sys.argv[1:]
rows = build.read_split(data, "train", "Shop")
items = sorted({i for _, i, _ in rows})
number = {i: n + 1 for n, i in enumerate(items)}
vectors = build.als_vectors(rows, number, build.BASELINE_ALS)
matrix = build.fold_in_matrix(vectors, build.BASELINE_ALS["regularization"])
encoder = build.fold_in_encoder(np.vstack([vectors, 0 * vectors[:1]]), matrix).SerializeToString()
session = build.session(encoder)
os.makedirs(out)
with open(f"{out}/user_encoder.onnx", "wb") as f:
    f.write(encoder)
np.save(f"{out}/items.npy", vectors)
with open(f"{out}/items.ids", "w") as f:
    f.write("".join(i + "\n" for i in items))
history = build.retained(rows, number)
with open(f"{out}/golden.jsonl", "w") as f:
    for u in sorted({u for u, *_ in rows}, key=lambda u: -len(history(u, 1 << 60)))[:20]:
        last = history(u, 1 << 60)[-50:]
        f.write(json.dumps({"history_raw": [items[i - 1] for i in last], "user_emb": build.encode(session, last).tolist()}) + "\n")
with open(f"{out}/manifest.json", "w") as f:
    json.dump({"model_version": "als-export", "train_cutoff_ts": max(t for *_, t in rows), "max_seq_len": 50, "dim": vectors.shape[1],
               "sha256": {n: build.sha256(f"{out}/{n}") for n in ("golden.jsonl", "items.ids", "items.npy", "user_encoder.onnx")}}, f)
