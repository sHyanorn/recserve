"""A bundle as build.py makes it for README.md's Your own data, with other ALS
settings, another seed, or the item vectors and the user encoder of an
exported sequence model in place of ALS's
(docs/registration/shop-comparison.md).

usage: shops_bundle.py DATA OUT --als JSON [--seed N] [--slot DIR]

DIR is what seqrec export-model writes (docs/EXPORT.md of seqrec-lab): of it
items.ids, items.npy, user_encoder.onnx and train_cutoff_ts are read. The
counts and the best sellers are build.py's, and so is the ranker, trained on
the vectors it will serve and on histories in the order in which the gateway
gives them to the encoder. Its labels are the middle file's, so a model that
has seen an event of that file is refused: its scores would be right there
and nowhere else.
"""

import argparse
import bisect
import json
from collections import defaultdict

import build  # first: it sets one BLAS thread and turns off ONNX Runtime's telemetry before they load
import fresh
import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

OWN = "slot/"  # before the names of the exported graph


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
        helper.make_node("Mul", ["known_int", "length"], ["behind"]),
        helper.make_node("Add", ["behind", "places"], ["key"]),
        helper.make_node("TopK", ["key", "k"], ["sorted", "order"], axis=1, largest=0, sorted=1),
        helper.make_node("GatherElements", ["ids", "order"], [seq.name], axis=1),
    ]
    init = [numpy_helper.from_array(table.astype(np.int64), "table"), numpy_helper.from_array(np.array(0, np.int64), "zero"),
            numpy_helper.from_array(np.array(length, np.int64), "length"), numpy_helper.from_array(np.arange(length, dtype=np.int64)[None], "places"),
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

    def history(user, ts):
        v = by_user.get(user, [])
        return [i for _, _, i in v[bisect.bisect_left(v, (ts - retention,)) : bisect.bisect_left(v, (ts,))]]
    return history


def fill(slot, data):
    """Puts the export's vectors and encoder where build.py makes its own."""
    with open(f"{slot}/manifest.json") as f:
        cutoff = json.load(f)["train_cutoff_ts"]
    first = min(ts for _, _, ts in build.read_split(data, "valid", "Shop"))
    if not cutoff < first:
        raise SystemExit(f"{slot} has seen events up to {cutoff}, and the ranker learns from those after {first}")
    with open(f"{slot}/items.ids") as f:
        ids = f.read().split("\n")[:-1]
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
        return vecs

    build.als_vectors = vectors
    build.fold_in_matrix = lambda vecs, reg: None
    build.fold_in_encoder = lambda vecs, m: made["graph"]
    build.fold_in = lambda m, vecs, history: build.encode(made["session"], history, build.MAX_SEQ_LEN)
    encode, top_k = build.encode, build.top_k
    build.encode = lambda sess, history, max_len=None: encode(sess, history, build.MAX_SEQ_LEN)
    # The replicas hold no zero vector, so a golden top 10 must not name one, though its score, 0, is above a negative one.
    build.top_k = lambda vecs, uv, exclude, k: top_k(vecs, uv, set(exclude) | set(np.flatnonzero(~vecs.any(axis=1)).tolist()), k)
    build.retained = retained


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
