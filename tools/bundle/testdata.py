"""Write the ONNX models and the ranker golden the Go tests use, and their SHA256SUMS.

usage: testdata.py DIR   (DIR is internal/onnx/onnxtest/testdata)

mean.onnx is build.py's mean encoder over 12 items of 2 dimensions, item i
being (cos i, sin i) / i (onnxtest.MeanVectors); zero.onnx is the same graph
over zero vectors, so its output is always zero. fold_in.onnx is build.py's
fold-in encoder over the same items with regularization FOLD_IN_REG
(onnxtest.FoldIn). slow.onnx applies Sin 300
times to a float32 vector x of any length, giving y; a run on a long vector
lasts long enough to be terminated.

The rankers take features float32 [C, 6]. linear_ranker.onnx is build.py's
linear ranker with LINEAR_W and LINEAR_B (onnxtest.LinearW, LinearB);
cross_row_ranker.onnx subtracts the mean score of all rows from each, so a
row's score depends on the others; next_row_ranker.onnx adds the next row's
score to each, which a change of row 0 alone does not show; count_ranker.onnx adds the number of
rows to each, which no change of rows shows; column_ranker.onnx outputs [C, 1];
slow_ranker.onnx applies Sin 300 times to the features and sums each row.

ranker_golden.jsonl is golden.jsonl for bundletest's bundle with a ranker:
its two cases, histories [1] and [2, 5], over mean.onnx's items, item 1
co-occurring with 3 then 2 and the popular items 3 then 1, with their
candidates and features as build.py computes them, for the service to
recompute.

stream_ranker.onnx is build.py's trees over features float32 [C, 11], the
six and the recency features, one tree for each with a leaf 0 and one of
STREAM_W, and
stream_golden.jsonl the same two cases for a bundle with a stream window
of STREAM_DAYS days (D060): their sources, features and stream inputs come
from fresh.State over STREAM_EVENTS at STREAM_TS, which differ from the
bundle's own tables. stream_retention_golden.jsonl holds the cases of the
users RETENTION_USERS at STREAM_TS, read as build.py --retention reads them
with RETENTION_DAYS days from RETENTION_EVENTS (D081, amended): their
histories and the state's pairs and rows within the retention.

partners.npy, partner_golden.jsonl and partner_ranker.onnx, stumps over 12
features, are of a bundle with a table of partners (D283) that a person can
recompute: PARTNER_EVENTS are of two customers and three of the 12 items, and
with K1 1 and B 0 a customer with n different items who bought an item c times
says 2c / (1 + c) · ln(12 / (1 + n)) of it, and a pair weighs the sum of the
products of what each customer says of both. Customer a says ln 4 of items 1
and 2, and b ln 3 of 1 and 3 and 4/3 · ln 3 of 2, bought twice. So 1 and 2 weigh
(ln 4)² + 4/3 · (ln 3)² = 3.5311, 1 and 3 (ln 3)² = 1.2069, and 2 and 3
4/3 · (ln 3)² = 1.6093. The case is a's at PARTNER_TS, 240 days after item 1 and
120 after item 2, which count 1/4 and 1/2, so item 3's partner_sum is
ln(1 + 1.2069 / 4 + 1.6093 / 2) = 0.7450. The same inputs give the same bytes.
"""

import hashlib
import io
import json
import os
import sys

import numpy as np
from onnx import TensorProto, helper, numpy_helper

import build
from build import (COOC_SEEDS, RANKER_FEATURES, fold_in_encoder, fold_in_matrix, linear_ranker, mean_encoder, mean_vector,
                   model, partner_table, ranker_input, retained, streamed, tables, top_k, tree_ranker, with_partners)
from fresh import DAY, State

MEAN_ITEMS = 12
FOLD_IN_REG = 0.5
SIN_NODES = 300
LINEAR_W = [1, 2, -1, 0.5, 0.25, -0.5]
LINEAR_B = 0.125
STREAM_W = LINEAR_W + [0.75, -0.25, 1.5, -0.75, 0.375]
STREAM_DAYS = 7
STREAM_TS = 10 * DAY
# (user, item, ts): events at the first and the last time of the window [STREAM_TS - 7 days, STREAM_TS), and one at
# STREAM_TS, which is not before it.
STREAM_EVENTS = [("a", "item1", DAY), ("a", "item3", 2 * DAY), ("a", "item2", 3 * DAY), ("b", "item3", 3 * DAY),
                 ("e", "item1", 4 * DAY), ("e", "item7", 4 * DAY + 1), ("b", "item1", 5 * DAY), ("c", "item4", 6 * DAY),
                 ("c", "item3", 9 * DAY + 7), ("f", "item8", STREAM_TS - 1), ("d", "item6", STREAM_TS)]
RETENTION_DAYS = 7
# a's event at 9 days pairs with a's events from 2 days on, not with item1 at 1 day; a's history at STREAM_TS holds
# its events from 3 days on, and b's row of item1 reads the pairs from 3 days on, without item3's at 2 days.
RETENTION_EVENTS = STREAM_EVENTS + [("a", "item5", 9 * DAY)]
RETENTION_USERS = ["a", "b"]
PARTNER_W = STREAM_W + [1.25]
PARTNER_TS = 400 * DAY
PARTNER_EVENTS = [("a", "item1", PARTNER_TS - 240 * DAY), ("a", "item2", PARTNER_TS - 120 * DAY),
                  ("b", "item1", DAY), ("b", "item2", 2 * DAY), ("b", "item3", 3 * DAY), ("b", "item2", 4 * DAY)]


IX = {f"item{k}": k for k in range(1, MEAN_ITEMS + 1)}


def mean_vectors():
    i = np.arange(1, MEAN_ITEMS + 1, dtype=np.float64)
    vecs = np.zeros((MEAN_ITEMS + 1, 2), dtype=np.float32)
    vecs[1:, 0] = np.cos(i) / i
    vecs[1:, 1] = np.sin(i) / i
    return vecs


def slow():
    names = ["x"] + [f"h{n}" for n in range(1, SIN_NODES)] + ["y"]
    nodes = [helper.make_node("Sin", [a], [b]) for a, b in zip(names, names[1:])]
    return model(helper.make_graph(
        nodes, "slow",
        [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["N"])],
        [helper.make_tensor_value_info("y", TensorProto.FLOAT, ["N"])]))


def with_nodes(m, name, nodes, out_shape, init=()):
    """m's graph with nodes appended after its output, which they consume as
    "linear" and replace with a new "score" of out_shape."""
    g = m.graph
    body = [helper.make_node(n.op_type, n.input, ["linear" if o == "score" else o for o in n.output], **{
        a.name: helper.get_attribute_value(a) for a in n.attribute}) for n in g.node]
    return model(helper.make_graph(
        body + nodes, name, list(g.input),
        [helper.make_tensor_value_info("score", TensorProto.FLOAT, out_shape)],
        list(g.initializer) + list(init)))


def cross_row_ranker():
    return with_nodes(linear_ranker(LINEAR_W, LINEAR_B), "cross_row_ranker", [
        helper.make_node("ReduceMean", ["linear"], ["mean"], axes=[0], keepdims=0),
        helper.make_node("Sub", ["linear", "mean"], ["score"]),
    ], ["C"])


def next_row_ranker():
    """Each row's score adds the next row's: changing row 0 alone moves no
    other row, so only a check that changes later rows sees it."""
    return with_nodes(linear_ranker(LINEAR_W, LINEAR_B), "next_row_ranker", [
        helper.make_node("Slice", ["linear", "one", "end"], ["next"]),
        helper.make_node("Pad", ["next", "pad"], ["padded"]),
        helper.make_node("Add", ["linear", "padded"], ["score"]),
    ], ["C"], [numpy_helper.from_array(np.array(v, dtype=np.int64), n)
               for n, v in (("one", [1]), ("end", [np.iinfo(np.int64).max]), ("pad", [0, 1]))])


def count_ranker():
    """Each row's score adds how many rows there are: only a check with fewer rows sees it."""
    return with_nodes(linear_ranker(LINEAR_W, LINEAR_B), "count_ranker", [
        helper.make_node("Shape", ["linear"], ["shape"]),
        helper.make_node("Cast", ["shape"], ["count"], to=TensorProto.FLOAT),
        helper.make_node("Add", ["linear", "count"], ["score"]),
    ], ["C"])


def column_ranker():
    return with_nodes(linear_ranker(LINEAR_W, LINEAR_B), "column_ranker", [
        helper.make_node("Unsqueeze", ["linear", "axis1"], ["score"]),
    ], ["C", 1], [numpy_helper.from_array(np.array([1], dtype=np.int64), "axis1")])


def slow_ranker():
    f = len(RANKER_FEATURES)
    names = ["features"] + [f"h{n}" for n in range(1, SIN_NODES + 1)]
    nodes = [helper.make_node("Sin", [a], [b]) for a, b in zip(names, names[1:])]
    nodes.append(helper.make_node("ReduceSum", [names[-1], "axis1"], ["score"], keepdims=0))
    return model(helper.make_graph(
        nodes, "slow_ranker",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, ["C", f])],
        [helper.make_tensor_value_info("score", TensorProto.FLOAT, ["C"])],
        [numpy_helper.from_array(np.array([1], dtype=np.int64), "axis1")]))


class Stumps:
    """A LightGBM model of a tree for each of the weights, which adds it where the feature is above a half."""

    def __init__(self, weights=STREAM_W):
        self.weights = weights

    def dump_model(self):
        trees = [{"tree_index": k, "tree_structure": {"split_feature": k, "threshold": 0.5, "left_child": {"leaf_value": 0.0}, "right_child": {"leaf_value": w}}}
                 for k, w in enumerate(self.weights)]
        return {"max_feature_idx": len(self.weights) - 1, "tree_info": trees}


def partners():
    """The table of partners.npy, two for each item."""
    kept = build.PARTNERS, build.PARTNERS_K1, build.PARTNERS_B
    build.PARTNERS, build.PARTNERS_K1, build.PARTNERS_B = 2, 1, 0
    try:
        return partner_table(PARTNER_EVENTS, IX)
    finally:
        build.PARTNERS, build.PARTNERS_K1, build.PARTNERS_B = kept


def ranker_golden(stream=False, retention=None, table=None):
    """The cases of ranker_golden.jsonl, or of stream_golden.jsonl with
    stream, or with a retention in ms of stream_retention_golden.jsonl, or
    with a table of partners of partner_golden.jsonl."""
    vecs = mean_vectors()
    cooc_ids = np.zeros((MEAN_ITEMS + 1, 50), dtype=np.int64)
    cooc_ids[1, :2] = [3, 2]
    cooc_counts = np.zeros(cooc_ids.shape, dtype=np.float32)
    cooc_counts[1, :2] = [5, 2]
    src = tables(cooc_ids, cooc_counts, [3, 1])
    hists, ts = ([1], [2, 5]), STREAM_TS if table is None else PARTNER_TS
    if stream:
        state = State(RETENTION_EVENTS if retention else STREAM_EVENTS if table is None else PARTNER_EVENTS, IX, retention)
        src = streamed(state, ts, STREAM_DAYS * DAY, recency=True)
        if retention:
            history = retained(RETENTION_EVENTS, IX, retention)
            hists = [history(u, ts) for u in RETENTION_USERS]
        if table is not None:
            hist, times = retained(PARTNER_EVENTS, IX)("a", ts, True)
            hists, src = [hist], with_partners(src, table, hist, times, ts)
    lines = []
    for hist in hists:
        uv = mean_vector(vecs, hist)
        ids, _, x = ranker_input(vecs, src, hist, uv)
        case = {"history": hist, "user_emb": uv.tolist(), "top10": top_k(vecs, uv, set(hist), 10),
                "candidates": ids.tolist(), "features": x.tolist()}
        if stream:
            rows = [src.row(i) for i in hist[::-1][:COOC_SEEDS]]
            case |= {"ts": ts, "cooc_rows": [i.tolist() for i, _ in rows], "cooc_counts": [c.tolist() for _, c in rows], "popular": src.popular,
                     "window_counts": src.recency.counts[ids].tolist(), "recent_counts": src.recency.recent[ids].tolist(),
                     "first_ts": [int(t) if t < ts else None for t in src.recency.first[ids]]}
        if table is not None:
            case["history_ts"] = times
        lines.append(json.dumps(case) + "\n")
    return "".join(lines).encode()


def main(d):
    models = {
        "mean.onnx": mean_encoder(mean_vectors()),
        "zero.onnx": mean_encoder(np.zeros((MEAN_ITEMS + 1, 2), dtype=np.float32)),
        "fold_in.onnx": fold_in_encoder(mean_vectors(), fold_in_matrix(mean_vectors(), FOLD_IN_REG)),
        "slow.onnx": slow(),
        "linear_ranker.onnx": linear_ranker(LINEAR_W, LINEAR_B),
        "cross_row_ranker.onnx": cross_row_ranker(),
        "next_row_ranker.onnx": next_row_ranker(),
        "count_ranker.onnx": count_ranker(),
        "column_ranker.onnx": column_ranker(),
        "slow_ranker.onnx": slow_ranker(),
        "stream_ranker.onnx": tree_ranker(Stumps()),
        "partner_ranker.onnx": tree_ranker(Stumps(PARTNER_W)),
    }
    npy = io.BytesIO()
    np.save(npy, partners())
    files = {name: m.SerializeToString() for name, m in models.items()} | {
        "ranker_golden.jsonl": ranker_golden(), "stream_golden.jsonl": ranker_golden(stream=True),
        "stream_retention_golden.jsonl": ranker_golden(stream=True, retention=RETENTION_DAYS * DAY),
        "partner_golden.jsonl": ranker_golden(stream=True, table=partners()), "partners.npy": npy.getvalue()}
    sums = []
    for name, data in files.items():
        with open(os.path.join(d, name), "wb") as f:
            f.write(data)
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
    with open(os.path.join(d, "SHA256SUMS"), "w") as f:
        f.writelines(sums)


if __name__ == "__main__":
    main(sys.argv[1])
