"""A bundle as build.py makes it for README.md's Your own data, with other ALS
settings, another seed, or the item vectors and the user encoder of an
exported sequence model in place of ALS's
(docs/registration/shop-comparison.md).

usage: shops_bundle.py DATA OUT --als JSON [--seed N] [--slot DIR]

DIR is what seqrec export-model writes (docs/EXPORT.md of seqrec-lab): of it
items.ids, items.npy, user_encoder.onnx and train_cutoff_ts are read. The
counts and the best sellers are build.py's, and so is the ranker, trained on
the vectors it will serve and on histories in the order in which the gateway
gives them to the encoder. Its labels are the newest file's, and items have
other IDs in each period, so an export of anything but the oldest file is
refused (suits).
"""

import argparse
import bisect
import json
import pathlib
from collections import defaultdict

import build  # first: it sets one BLAS thread and turns off ONNX Runtime's telemetry before they load
import fresh
import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

OWN = "slot/"  # before the names of the exported graph
HISTORY = 500  # events of a customer that the gateway reads (D081), and an export's golden cases with it


def translated(encoder, table):
    """The exported encoder for the bundle's item IDs: each is looked up in
    table, the export's ID or 0 for an item it does not know, and the known
    ones are moved to the right in their order, as the export pads."""
    enc = onnx.compose.add_prefix(encoder, OWN)
    [seq], [out] = enc.graph.input, enc.graph.output
    length = seq.type.tensor_type.shape.dim[1].dim_value
    if length <= 0:
        raise SystemExit("the export's user_encoder.onnx must fix the length of its input")
    nodes = [
        helper.make_node("Gather", ["table", "item_seq"], ["ids"], axis=0),
        helper.make_node("Greater", ["ids", "zero"], ["known"]),
        helper.make_node("Cast", ["known"], ["known_int"], to=TensorProto.INT64),
        helper.make_node("Mul", ["known_int", "seq_len"], ["behind"]),
        helper.make_node("Add", ["behind", "places"], ["key"]),
        helper.make_node("TopK", ["key", "k"], ["sorted", "order"], axis=1, largest=0, sorted=1),
        helper.make_node("GatherElements", ["ids", "order"], [seq.name], axis=1),
    ]
    init = [numpy_helper.from_array(table.astype(np.int64), "table"), numpy_helper.from_array(np.array(0, np.int64), "zero"),
            numpy_helper.from_array(np.array(length, np.int64), "seq_len"), numpy_helper.from_array(np.arange(length, dtype=np.int64)[None], "places"),
            numpy_helper.from_array(np.array([length], np.int64), "k")]
    graph = helper.make_graph(
        [*nodes, *enc.graph.node, helper.make_node("Identity", [out.name], ["user_emb"])], "translated",
        [helper.make_tensor_value_info("item_seq", TensorProto.INT64, [1, length])],
        [helper.make_tensor_value_info("user_emb", TensorProto.FLOAT, [1, out.type.tensor_type.shape.dim[1].dim_value])],
        [*init, *enc.graph.initializer], value_info=enc.graph.value_info)
    return length, helper.make_model(graph, opset_imports=enc.opset_import, ir_version=enc.ir_version, producer_name="recserve-bundle")


def retained(rows, item_ix, retention):
    """build.retained with the events of one time by event ID, as the gateway
    reads a history. ALS's user vector is a sum and a sequence model's reads
    the order."""
    by_user = defaultdict(list)
    for user, item, ts in rows:
        by_user[user].append((ts, fresh.event_id(user, item, ts), item_ix[item]))
    for v in by_user.values():
        v.sort()

    def history(user, ts, times=False):
        v = by_user.get(user, [])
        v = v[bisect.bisect_left(v, (ts - retention,)) : bisect.bisect_left(v, (ts,))]
        return ([i for *_, i in v], [t for t, *_ in v]) if times else [i for *_, i in v]
    return history


def item_ids(slot):
    with open(f"{slot}/items.ids") as f:
        return f.read().split("\n")[:-1]


def suits(slot, data):
    """Ends the run unless the export was trained on DATA's oldest file: its
    cut-off is that file's last event, and each of its golden histories is
    what a customer of the file has, by the same IDs. A later cut-off has
    seen the ranker's labels, and an export of another period or order of
    lines names other items by these IDs."""
    slot = pathlib.Path(slot)
    if missing := [f for f in ("items.ids", "items.npy", "user_encoder.onnx", "golden.jsonl", "manifest.json") if not (slot / f).exists()]:
        raise SystemExit(f"no export in {slot}: {', '.join(missing)}")
    manifest, rows = json.loads((slot / "manifest.json").read_text()), build.read_split(data, "train", "Shop")
    if manifest["train_cutoff_ts"] != (last := max(ts for _, _, ts in rows)):
        raise SystemExit(f"{slot} is trained on events up to {manifest['train_cutoff_ts']}, and the oldest file ends at {last}")
    known, by_user = set(item_ids(slot)), defaultdict(list)
    for user, item, ts in rows:
        by_user[user].append((ts, fresh.event_id(user, item, ts), item))
    there = {tuple(i for _, _, i in sorted(v)[-HISTORY:] if i in known) for v in by_user.values()}
    golden = [tuple(json.loads(line)["history_raw"]) for line in (slot / "golden.jsonl").read_text().splitlines()]
    if not golden or (strange := sum(h not in there for h in golden)):
        raise SystemExit(f"{slot} is trained on other data: {strange if golden else 'all'} of its {len(golden)} golden histories are no customer's of the oldest file")


def fill(slot, data):
    """Puts the export's vectors and encoder where build.py makes its own."""
    suits(slot, data)
    ids = item_ids(slot)
    exported = np.load(f"{slot}/items.npy").astype(np.float32)
    encoder = onnx.load(f"{slot}/user_encoder.onnx")
    made = {}

    def vectors(train, item_ix, als):
        table = np.zeros(len(item_ix) + 1, np.int64)
        for n, item in enumerate(ids, 1):
            if item in item_ix:
                table[item_ix[item]] = n
        length, graph = translated(encoder, table)
        build.MAX_SEQ_LEN = length
        made["graph"], made["session"] = graph, build.session(graph.SerializeToString())
        vecs = exported[table]
        vecs[table == 0] = 0  # an item that the model does not know is found by the counts alone, as one without orders in ALS's
        made["known"] = table != 0
        return vecs

    def histories(rows, item_ix, retention):
        """build.main asks twice: for the ranker's requests, and for the
        golden cases, which need a user vector and so a customer with an item
        that has one, among the events that the encoder reads."""
        history = retained(rows, item_ix, retention)
        if not made.setdefault("asked", False):
            made["asked"] = True
            return history

        def golden(user, ts, times=False):
            h = history(user, ts)
            return history(user, ts, times) if made["known"][h[-build.MAX_SEQ_LEN:]].any() else []
        return golden

    build.als_vectors = vectors
    build.fold_in_matrix = lambda vecs, reg: None
    build.fold_in_encoder = lambda vecs, m: made["graph"]
    build.fold_in = lambda m, vecs, history: build.encode(made["session"], history, build.MAX_SEQ_LEN)
    encode = build.encode
    build.encode = lambda sess, history, max_len=None: encode(sess, history, build.MAX_SEQ_LEN)
    build.retained = histories


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="README.md's bundle with other vectors.")
    p.add_argument("data")
    p.add_argument("out")
    p.add_argument("--als", type=json.loads, required=True, help="build.py's ALS settings; with --slot they only name the export in the manifest")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--slot", metavar="DIR")
    a = p.parse_args()
    build.ALS["Shop"], build.SEED = a.als, a.seed
    if a.slot:
        fill(a.slot, a.data)
    build.main(a.data, a.out, "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
