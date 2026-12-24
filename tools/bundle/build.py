"""Build a baseline bundle (docs/SPEC.md §8) from a time split of user events.

usage: build.py DATA OUT [--encoder mean|onnx] [--ranker | --ranker-from DIR] [--category C]
                [--dataset NAME] [--baseline] [--cutoff T] [--stream DAYS [--recency] [--retention DAYS]]

DATA holds C.train.csv.gz, C.valid.csv.gz and C.test.csv.gz for the
category C, any name, Video_Games by default; scripts/data.sh downloads
them for an Amazon Reviews 2023 category, and README.md gives their format.
The manifest names the dataset NAME, C by default. Writes OUT/<version>/
with item vectors from implicit-feedback ALS trained on the train split,
with the category's settings in ALS or, with --baseline or for a category
not there, BASELINE_ALS; a co-occurrence table, a popularity list, golden
cases and manifest.json, and prints the version. With --encoder onnx the bundle
carries user_encoder.onnx, which gives the last MAX_SEQ_LEN history items
the user vector ALS would fit for them, at length 1 (fold_in, unit, D058,
D140), and the golden user vectors come from running it with ONNX Runtime. With --encoder mean (the
default) it has no encoder, and the service takes the mean of those items'
vectors. With --ranker the bundle also carries ranker.onnx, a logistic
regression over the six features of SPEC §8 trained on the valid split
(D027), and each golden case carries its candidates and their features,
which the service recomputes. The ranker learns first, on vectors of the train
split, and the bundle is then made of the events of all three splits, so that
an item first sold after the train split has a vector too (D145). With
--ranker-from DIR it carries the ranker
of the bundle in DIR instead, and its stream window if it names one. With
--cutoff T every event before T, of any split, takes the train split's
place: a bundle rebuilt at T; with --ranker the bundle is made of those, and T
must come after the valid split. With --stream DAYS and --ranker the bundle
names a stream window of DAYS days (D060): the ranker is trained on
candidates and features from the stream state (fresh.State) at each
request's time, and with --recency also on window_count and item_age; each
golden case carries the stream inputs of its features. A bundle whose
ranker takes item_age also carries first_ts.npy, each item's first event
time up to the cutoff, which the service's item_age reads with the stream
state's. With --retention DAYS the ranker's requests and the golden cases
read as a gateway with -history-retention of DAYS days does, whose value
the manifest records: a request's history holds the latest HISTORY events
from its time less DAYS days, and the stream state pairs and reads as
fresh.State with that retention does (D081).
"""

import argparse
import bisect
import csv
import functools
import gzip
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time

# One BLAS thread, as implicit recommends; set before numpy loads.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
# ONNX Runtime sends telemetry to Microsoft unless this is set when it loads (D096).
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
from collections import Counter, defaultdict
from typing import Callable, NamedTuple

import implicit
import numpy as np
import onnx
import onnxruntime as ort
import scipy.sparse as sp
import sklearn
from onnx import TensorProto, helper, numpy_helper
from scipy.optimize import brentq
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

import fresh

SEED = 1  # the only source of randomness: ALS initialization and golden sampling
# The ALS settings of the baseline bundle, b7ff0634dd7b (B0).
BASELINE_ALS = {"factors": 64, "regularization": 0.05, "alpha": 1.0, "iterations": 15}
# Each category's ALS settings, selected on its valid split by als_grid.py
# (D058); a category not listed is built with BASELINE_ALS.
ALS = {
    "Video_Games": {"factors": 256, "regularization": 0.01, "alpha": 100.0, "iterations": 15},
    "Musical_Instruments": {"factors": 128, "regularization": 0.01, "alpha": 40.0, "iterations": 15},
}
COOC_WINDOW = 5  # items within this many positions of each other in a user's sequence
COOC_TOP = 50
POPULAR_DAYS = 30
POPULAR_TOP = 500
MAX_SEQ_LEN = 50
HISTORY = 500  # a customer's latest events that a gateway reads for a request (recommend.MaxRecent)
GOLDEN_CASES = 20
RANKED = 10  # the items a golden case ranks, none of them in its history
OPSET, IR_VERSION = 17, 8  # IR version 8 is the one that goes with opset 17
PARITY = 1e-4  # largest accepted difference between the ONNX encoder and the float64 fold-in, as the service takes (SPEC §8)
# Retrieval as the service runs it (recommend.VectorTop, bundle.CoocSeeds, bundle.PopularTop).
VECTOR_TOP, COOC_SEEDS, POPULAR_CANDIDATES = 200, 10, 100
FEATURE_TOL = 1e-6  # largest accepted difference between the service's features and the golden's
RANKER = {"C": 1.0, "held_out_share": 0.2}  # inverse L2 strength, and the share of users held out


# The earliest time a split file may hold, 1e11 ms, in 1973. A time in seconds, 1.7e9 in 2023, is below it, and
# read as milliseconds it would make a 14-day window span 14,000 days.
MIN_TS = 100_000_000_000
# And how far after the clock the latest may lie, as /v1/events takes it: one wrong date years ahead would make every
# other event older than a gateway's retention.
MAX_LEAD = 86_400_000


# The first line of a split file.
COLUMNS = ["user_id", "parent_asin", "rating", "timestamp"]


def read_split(data, name, category="Video_Games"):
    """The rows (user, item, time in ms) of the split file C.name.csv.gz in
    DATA. A file with other columns, and a row without a user, an item or a
    time in milliseconds, end the build with the file, the line, what was
    found and what is expected."""
    path = f"{data}/{category}.{name}.csv.gz"
    rows, last = [], int(time.time() * 1000) + MAX_LEAD
    with gzip.open(path, "rt", newline="") as f:
        lines = csv.reader(f)

        def refuse(msg):
            sys.exit(f"{path} line {lines.line_num}: {msg}")

        head = next(lines, [])
        if head != COLUMNS:
            sys.exit(f"{path} line 1: the columns are {','.join(head)!r}; want {','.join(COLUMNS)!r}")
        for row in lines:
            if not row:  # a blank line
                continue
            if len(row) != len(COLUMNS):
                refuse(f"{len(row)} fields; want {len(COLUMNS)}: {','.join(COLUMNS)}")
            user, item, _, ts = row
            if not user:
                refuse("user_id is empty; want the user of the event, so leave out the rows of anonymous users")
            if not item:
                refuse("parent_asin is empty; want the item of the event")
            if not re.fullmatch("-?[0-9]+", ts):
                refuse(f"timestamp {ts!r} is not an integer; timestamp counts milliseconds since the Unix epoch, "
                       "1704067200000 for 2024-01-01T00:00:00Z")
            if int(ts) < MIN_TS:
                refuse(f"timestamp {ts} is before 1e11 ms, in 1973, so it looks like seconds; "
                       "timestamp counts milliseconds since the Unix epoch")
            if int(ts) > last:
                refuse(f"timestamp {ts} is more than a day after this machine's clock; timestamp counts milliseconds since the Unix epoch")
            rows.append((user, item, int(ts)))
    return rows


def als_vectors(train, item_ix, als):
    """Item vectors, a row per internal ID of item_ix and 0, from
    implicit-feedback ALS with the parameters als on the train rows. ALS sees
    only train users and items, so the valid and test splits cannot change
    the model; items without train events get zero vectors."""
    users = sorted({u for u, _, _ in train})
    user_ix = {u: n for n, u in enumerate(users)}
    train_items = sorted({item_ix[i] for _, i, _ in train})
    col = {iid: n for n, iid in enumerate(train_items)}
    rows = np.array([user_ix[u] for u, _, _ in train])
    cols = np.array([col[item_ix[i]] for _, i, _ in train])
    ui = sp.csr_matrix((np.ones(len(train), dtype=np.float32), (rows, cols)), shape=(len(users), len(train_items)))
    ui.sum_duplicates()
    ui.data[:] = 1.0
    model = implicit.cpu.als.AlternatingLeastSquares(**als, random_state=SEED, num_threads=1)
    model.fit(ui, show_progress=False)
    vecs = np.zeros((len(item_ix) + 1, als["factors"]), dtype=np.float32)
    vecs[train_items] = model.item_factors
    return vecs


def sequences(rows, item_ix):
    """Internal item IDs per user, in time order (ties by item ID)."""
    by_user = defaultdict(list)
    for user, item, ts in rows:
        by_user[user].append((ts, item_ix[item]))
    return {u: [i for _, i in sorted(v)] for u, v in by_user.items()}


def retained(rows, item_ix, retention=None, latest=HISTORY):
    """history(user, ts): the user's latest events of rows before ts, and
    with a retention from ts - retention on, as internal item IDs in the
    order in which a gateway reads a history, by time and then event ID,
    each event once (SPEC §8)."""
    by_user = defaultdict(set)
    for user, item, ts in rows:
        by_user[user].add((ts, fresh.event_id(user, item, ts), item_ix[item]))
    by_user = {u: sorted(v) for u, v in by_user.items()}

    def history(user, ts):
        v = by_user.get(user, [])
        start, end = bisect.bisect_left(v, (ts - retention,)) if retention else 0, bisect.bisect_left(v, (ts,))
        return [i for _, _, i in v[max(start, end - latest) : end]]
    return history


def cooc_table(seqs, n):
    """cooc_ids.npy and cooc_counts.npy of n rows from the sequences seqs:
    each item's COOC_TOP partners by the number of times they lie within
    COOC_WINDOW positions of it in a sequence, ties to the lower ID."""
    pair = defaultdict(Counter)
    for seq in seqs.values():
        for a in range(len(seq)):
            for b in range(a + 1, min(a + 1 + COOC_WINDOW, len(seq))):
                if seq[a] != seq[b]:
                    pair[seq[a]][seq[b]] += 1
                    pair[seq[b]][seq[a]] += 1
    cooc_ids = np.zeros((n, COOC_TOP), dtype=np.int64)
    cooc_counts = np.zeros((n, COOC_TOP), dtype=np.float32)
    for i, c in pair.items():
        top = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:COOC_TOP]
        cooc_ids[i, : len(top)] = [j for j, _ in top]
        cooc_counts[i, : len(top)] = [v for _, v in top]
    return cooc_ids, cooc_counts


def mean_vector(vecs, history, max_len=MAX_SEQ_LEN):
    h = history[-max_len:]
    return vecs[h].astype(np.float64).mean(axis=0).astype(np.float32)


def fold_in_matrix(vecs, reg):
    """M = (YᵀY + reg I)⁻¹ in float64, Y being vecs: with ALS's regularization
    reg, M times the sum of a user's item vectors is the user vector ALS's
    own user step fits for them, with alpha 1 and no item twice (D058)."""
    y = vecs.astype(np.float64)
    m = np.linalg.inv(y.T @ y + reg * np.eye(y.shape[1]))
    return (m + m.T) / 2


def fold_in(m, vecs, history, max_len=MAX_SEQ_LEN):
    """The fold-in user vector of the last max_len items of history."""
    h = history[-max_len:]
    return (m @ vecs[h].astype(np.float64).sum(axis=0)).astype(np.float32)


def unit(u):
    """The user vector u at length 1, or zeros as they are. The fold-in of a
    short history is short, and the ranker weighs u · v by one weight for
    all: without this a customer's first order counts for little (D140)."""
    u = np.asarray(u, dtype=np.float64)
    return (u / (np.linalg.norm(u) or 1)).astype(np.float32)


def model(graph):
    """A checked model of graph; the same graph always serializes to the same bytes."""
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", OPSET)], producer_name="recserve-bundle")
    m.ir_version = IR_VERSION
    onnx.checker.check_model(m, full_check=True)
    return m


def mean_encoder(vecs):
    """The user encoder of SPEC §8 as a graph: the mean of the rows of vecs
    named in item_seq int64 [B, L], padding (ID 0, a zero row) left out of the
    count; output user_emb float32 [B, D]. A row of only padding gives zeros."""
    nodes = [
        helper.make_node("Gather", ["items", "item_seq"], ["emb"], axis=0),
        helper.make_node("ReduceSum", ["emb", "axis1"], ["sum"], keepdims=0),
        helper.make_node("Greater", ["item_seq", "pad"], ["real"]),
        helper.make_node("Cast", ["real"], ["realf"], to=TensorProto.FLOAT),
        helper.make_node("ReduceSum", ["realf", "axis1"], ["count"], keepdims=1),
        helper.make_node("Max", ["count", "one"], ["divisor"]),
        helper.make_node("Div", ["sum", "divisor"], ["user_emb"]),
    ]
    init = [
        numpy_helper.from_array(vecs, "items"),
        numpy_helper.from_array(np.array([1], dtype=np.int64), "axis1"),
        numpy_helper.from_array(np.array(0, dtype=np.int64), "pad"),
        numpy_helper.from_array(np.array(1, dtype=np.float32), "one"),
    ]
    return model(helper.make_graph(
        nodes, "mean_encoder",
        [helper.make_tensor_value_info("item_seq", TensorProto.INT64, ["B", "L"])],
        [helper.make_tensor_value_info("user_emb", TensorProto.FLOAT, ["B", vecs.shape[1]])],
        init))


def fold_in_encoder(vecs, m):
    """The user encoder of SPEC §8 as a graph: the rows of vecs named in
    item_seq int64 [B, L] summed over L (padding, ID 0, is a zero row) and
    multiplied by m, fold_in_matrix's; output user_emb float32 [B, D]."""
    nodes = [
        helper.make_node("Gather", ["items", "item_seq"], ["emb"], axis=0),
        helper.make_node("ReduceSum", ["emb", "axis1"], ["sum"], keepdims=0),
        helper.make_node("MatMul", ["sum", "m"], ["user_emb"]),
    ]
    init = [
        numpy_helper.from_array(vecs, "items"),
        numpy_helper.from_array(np.array([1], dtype=np.int64), "axis1"),
        numpy_helper.from_array(m.astype(np.float32), "m"),
    ]
    return model(helper.make_graph(
        nodes, "fold_in_encoder",
        [helper.make_tensor_value_info("item_seq", TensorProto.INT64, ["B", "L"])],
        [helper.make_tensor_value_info("user_emb", TensorProto.FLOAT, ["B", vecs.shape[1]])],
        init))


def unit_encoder(encoder):
    """The user encoder with its user vector at length 1, as unit gives it."""
    graph = encoder.graph
    for node in graph.node:
        node.input[:] = ["any_emb" if name == "user_emb" else name for name in node.input]
        node.output[:] = ["any_emb" if name == "user_emb" else name for name in node.output]
    graph.node.extend([
        helper.make_node("ReduceL2", ["any_emb"], ["length"], axes=[1], keepdims=1),
        helper.make_node("Max", ["length", "tiny"], ["divisor"]),
        helper.make_node("Div", ["any_emb", "divisor"], ["user_emb"]),
    ])
    graph.initializer.append(numpy_helper.from_array(np.array(np.finfo(np.float32).tiny), "tiny"))
    onnx.checker.check_model(encoder, full_check=True)
    return encoder


# The ranker's input features, in column order (SPEC §8, Ranker features).
RANKER_FEATURES = ["vector_score", "cooc_count", "popular_score", "item_norm", "last_item_cosine", "log_history_len"]
# The features that may follow them with a stream window (D060).
RECENCY_FEATURES = ["window_count", "item_age"]
# Rows the service passes to the ranker; rows past the candidates are zero.
RANKER_ROWS = 512


def linear_ranker(w, b):
    """A ranker as a graph: score = features @ w + b, input features float32
    [C, F], output score float32 [C]."""
    w = np.asarray(w, dtype=np.float32)
    nodes = [
        helper.make_node("MatMul", ["features", "w"], ["wx"]),
        helper.make_node("Add", ["wx", "b"], ["score"]),
    ]
    init = [numpy_helper.from_array(w, "w"), numpy_helper.from_array(np.array(b, dtype=np.float32), "b")]
    return model(helper.make_graph(
        nodes, "linear_ranker",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, ["C", len(w)])],
        [helper.make_tensor_value_info("score", TensorProto.FLOAT, ["C"])],
        init))


# The rows the load check changes, one set at a time from all-zero rows;
# the other rows' scores must not move.
CHECK_ROWS = [[0], [1, RANKER_ROWS // 2, RANKER_ROWS - 1]]


def check_ranker(sess, n_features):
    """Run the service's load check on a ranker: RANKER_ROWS rows of zeros,
    then the same with each set of CHECK_ROWS given fixed values; the scores
    must be finite, one per row, and the rows outside the set must not
    change, bit for bit. Returns an error message or None."""
    def score(x):
        return sess.run(["score"], {"features": x})[0]

    zero = score(np.zeros((RANKER_ROWS, n_features), dtype=np.float32))
    for rows in CHECK_ROWS:
        x = np.zeros((RANKER_ROWS, n_features), dtype=np.float32)
        for k, r in enumerate(rows):
            x[r] = (np.arange(1, n_features + 1, dtype=np.float32) + k) / 4
        got = score(x)
        if zero.shape != (RANKER_ROWS,) or got.shape != (RANKER_ROWS,) or zero.dtype != np.float32:
            return f"ranker output {zero.dtype} {zero.shape}, want float32 ({RANKER_ROWS},)"
        if not (np.isfinite(zero).all() and np.isfinite(got).all()):
            return "ranker output is not finite"
        others = np.setdiff1d(np.arange(RANKER_ROWS), rows)
        if zero[others].tobytes() != got[others].tobytes():
            return f"ranker scores change with rows {rows}"
    return None


class Sources(NamedTuple):
    """What a request's candidates and features read: an item's co-occurring
    items, best first, with their counts (row), the popular list, best first,
    and, for the recency features, (ts, every item's window count, every item's
    first event time, fresh.NONE for none)."""

    row: Callable[[int], dict]
    popular: list
    recency: tuple | None = None


def tables(cooc_ids, cooc_counts, popular):
    """The sources of cooc_ids.npy and cooc_counts.npy, padded with 0, and popular.npy."""
    def row(i):
        n = np.count_nonzero(cooc_ids[i])
        return dict(zip(cooc_ids[i, :n].tolist(), cooc_counts[i, :n].tolist()))
    return Sources(row, [int(i) for i in popular])


def streamed(state, ts, w, recency=False):
    """The sources of the stream state at ts with window w (D059, D060)."""
    rec = (ts, state.counts(ts, w), state.first_ts) if recency else None
    return Sources(lambda i: state.row(i, ts, COOC_TOP), state.popular(ts, w, POPULAR_CANDIDATES), rec)


def source_scores(src, hist):
    """Each item's co-occurrence and popularity scores for hist, oldest first
    (SPEC §8), as dicts by internal ID."""
    sums = Counter()
    for s in range(min(COOC_SEEDS, len(hist))):
        for i, c in src.row(hist[-1 - s]).items():
            sums[i] += c / math.sqrt(s + 1)
    pop = {}
    for r, i in enumerate(src.popular[:POPULAR_CANDIDATES]):
        pop.setdefault(int(i), 1 / (r + 1))
    return {i: math.log1p(c) for i, c in sums.items()}, pop


def features(vecs, cooc, pop, hist, uv, ids, recency=None):
    """The ranker's input for the candidates ids (SPEC §8, in the order of
    RANKER_FEATURES, then RECENCY_FEATURES given recency, a Sources'),
    computed in float64 and rounded to float32; uv is the user vector or
    None."""
    v = vecs[ids].astype(np.float64)
    norm = np.sqrt((v * v).sum(axis=1))
    out = np.zeros((len(ids), len(RANKER_FEATURES) + (len(RECENCY_FEATURES) if recency else 0)))
    if uv is not None:
        out[:, 0] = v @ uv.astype(np.float64)
    out[:, 1] = [cooc.get(int(i), 0.0) for i in ids]
    out[:, 2] = [pop.get(int(i), 0.0) for i in ids]
    out[:, 3] = norm
    if len(hist):
        last = vecs[hist[-1]].astype(np.float64)
        last_norm = np.sqrt(last @ last)
        ok = (norm > 0) & (last_norm > 0)
        out[ok, 4] = (v[ok] @ last) / (norm[ok] * last_norm)
    out[:, 5] = np.log1p(len(hist))
    if recency:
        ts, counts, first = recency
        f = np.minimum(first[ids], ts)
        out[:, 6] = np.log1p(counts[ids])
        out[:, 7] = np.where(f < ts, np.log1p((ts - f) / fresh.DAY), 0)
    return out.astype(np.float32)


def ranker_input(vecs, src, hist, uv):
    """The service's ranker candidates for hist, best first, with their
    retrieval scores and features, given the sources src: the union of the
    vector top VECTOR_TOP (zero vectors left out, D028), the co-occurring
    and the popular items, without the history's items; the RANKER_ROWS
    best by u · v, or without a user vector by the best source score, ties
    to the lower ID."""
    cooc, pop = source_scores(src, hist)
    seen = set(hist)
    ids = set(cooc) | set(pop)
    if uv is not None:
        dots = vecs.astype(np.float64) @ uv.astype(np.float64)
        pool = np.flatnonzero(np.any(vecs != 0, axis=1) & ~np.isin(np.arange(len(vecs)), list(seen)))
        ids |= set(pool[np.lexsort((pool, -dots[pool]))[:VECTOR_TOP]].tolist())
    ids = np.array(sorted(ids - seen - {0}), dtype=np.int64)
    if uv is not None:
        score = dots[ids]
    else:
        score = np.array([max(cooc.get(i, 0.0), pop.get(i, 0.0)) for i in ids.tolist()])
    order = np.lexsort((ids, -score))[:RANKER_ROWS]
    return ids[order], score[order], features(vecs, cooc, pop, hist, uv, ids[order], src.recency)


def own_input(vecs, src, hist, uv):
    """The items of hist, by ID, and what their weights read of each: the
    ranker's features, then ln(1 + its events in hist) (D191)."""
    ids, events = np.unique(hist, return_counts=True)
    x = features(vecs, *source_scores(src, hist), hist, uv, ids, src.recency)
    return ids, np.column_stack([x, np.log1p(events).astype(np.float32)])


def recall_at_10(scores, ids, relevant):
    top = ids[np.lexsort((ids, -scores))[:10]]
    return len(relevant & set(top.tolist())) / len(relevant)


def ranker_queries(vecs, sources, seqs, valid, item_ix, user_vector, history=None, lessons=None):
    """The ranker's training requests on the valid split, by user: a request
    at each valid user's first valid event, whose history is the user's
    train events, or history(user, ts) if given, labels its candidates 1 if
    the user has a valid event on them. sources(ts) gives the sources of a
    request at ts: tables built from the train split, which ends before the
    valid split starts, or the stream state before ts. user_vector(history)
    is the bundle's user vector. Users none of whose valid items are
    candidates teach a ranker nothing and are left out. Each request is
    (features, labels, candidates, retrieval scores, valid items). lessons, a
    list, gets for every user with a history the features and labels of the
    candidates and, by own_input, of the history's items."""
    relevant, first = defaultdict(set), {}
    for user, item, ts in valid:
        relevant[user].add(item_ix[item])
        first[user] = min(ts, first.get(user, ts))
    queries = {}
    for user in sorted(u for u in relevant if u in seqs):
        hist = seqs[user] if history is None else history(user, first[user])
        uv = user_vector(hist) if hist else None
        src, uv = sources(first[user]), uv if np.any(uv) else None
        src = src._replace(row=functools.cache(src.row))  # read once for the candidates and once for the history's items
        ids, retrieval, x = ranker_input(vecs, src, hist, uv)
        y = np.isin(ids, list(relevant[user]))
        if hist and lessons is not None:
            own, own_x = own_input(vecs, src, hist, uv)
            lessons.append((x, y, own_x, np.isin(own, list(relevant[user]))))
        if y.any():
            queries[user] = (x, y, ids, retrieval, relevant[user])
    return queries


def fit_ranker(queries):
    """The weights and bias of a logistic regression on the raw features of
    the requests queries."""
    X = np.concatenate([q[0] for q in queries]).astype(np.float64)
    labels = np.concatenate([q[1] for q in queries])
    # Standardized for the solver; the scaling is folded into the weights.
    mean, std = X.mean(axis=0), X.std(axis=0)
    std[std == 0] = 1
    lr = LogisticRegression(C=RANKER["C"], max_iter=1000).fit((X - mean) / std, labels)
    w = lr.coef_[0] / std
    b = float(lr.intercept_[0] - np.sum(lr.coef_[0] * mean / std))
    return w, b


def own_scores(own, x):
    """The scores that own.npy gives the rows of own_input."""
    return x.astype(np.float64) @ own[:-1].astype(np.float64) + float(own[-1])


def level(scores, labels):
    """What to add to scores, as logits, for them to expect half a positive
    more than labels has, or less where it has no other."""
    return brentq(lambda a: expit(scores + a).sum() - min(labels.sum() + .5, len(labels) - .5), -99, 99)


def own_weights(lessons, w, b):
    """own.npy: the weights and, last, the bias that score a customer's own
    items on the scale of the ranker w, b, so that of two items the one with
    the higher score is the likelier to be bought, or None if nobody in the
    lessons bought an item again. A logistic regression as the ranker's gives
    them. The ranker learned from the requests that end in the purchase of a
    candidate alone and so expects too many: its scores are leveled on the
    RANKED best candidates of every request, those that own items compete
    with (D191)."""
    if not any(y.any() for *_, y in lessons) or all(y.all() for *_, y in lessons):
        return None
    own_w, own_b = fit_ranker([(x, y) for _, _, x, y in lessons])
    scores, labels = [], []
    for x, y, _, _ in lessons:
        s = x.astype(np.float64) @ w + b
        top = np.argsort(-s, kind="stable")[:RANKED]
        scores.append(s[top])
        labels.append(y[top])
    return np.append(own_w, own_b - level(np.concatenate(scores), np.concatenate(labels))).astype(np.float32)


def held_out_scores(queries, w, b):
    """The mean AUC and recall@10 over the requests queries of the ranker
    w, b and of retrieval order, to four decimals, without those of no
    request."""
    report = {"ranker": {"auc": [], "recall_at_10": []}, "retrieval": {"auc": [], "recall_at_10": []}}
    for x, y, ids, retrieval, rel in queries:
        for name, scores in (("ranker", x.astype(np.float64) @ w + b), ("retrieval", retrieval)):
            if not y.all():
                report[name]["auc"].append(roc_auc_score(y, scores))
            report[name]["recall_at_10"].append(recall_at_10(scores, ids, rel))
    # A figure of no request would be NaN, which is no JSON, and the gateway would refuse the manifest.
    return {name: {k: round(float(np.mean(v)), 4) for k, v in r.items() if v} for name, r in report.items()}


def train_ranker(vecs, sources, seqs, valid, item_ix, user_vector, history=None):
    """Fit the ranker on the requests of ranker_queries, a share of the
    users held out. Returns the weights and bias of a logistic regression on
    the raw features, what it scored on the users held out, and own_weights."""
    lessons = []
    queries = list(ranker_queries(vecs, sources, seqs, valid, item_ix, user_vector, history, lessons).values())
    if not queries:
        sys.exit("the ranker has nothing to learn: no user of the train split has a valid event on a candidate, an item new to them; "
                 "take a longer export or build without a ranker")
    held = set(np.random.default_rng(SEED).choice(len(queries), size=int(len(queries) * RANKER["held_out_share"]), replace=False).tolist())
    fit = [q for k, q in enumerate(queries) if k not in held]
    if all(q[1].all() for q in fit):
        sys.exit(f"the ranker has nothing to learn: its users have valid events on all of their candidates, with {len(vecs) - 1} items "
                 "in the files; it needs items they did not take")
    w, b = fit_ranker(fit)
    labels = np.concatenate([q[1] for q in fit])
    stats = {"users": len(queries), "held_out_users": len(held), "rows": len(labels), "positives": int(labels.sum()),
             "weights": [float(v) for v in w], "bias": b, "held_out": held_out_scores([queries[k] for k in sorted(held)], w, b)}
    return w, b, stats, own_weights(lessons, w, b)


def session(model_bytes):
    """An ONNX Runtime session with one intra-op thread, as the service runs it (D015)."""
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    return ort.InferenceSession(model_bytes, opts, providers=["CPUExecutionProvider"])


def encode(sess, history, max_len=MAX_SEQ_LEN):
    """Run a user encoder on the last max_len items of history, left-padded
    with 0 to max_len, as the service calls it (B = 1)."""
    h = history[-max_len:]
    seq = np.zeros((1, max_len), dtype=np.int64)
    seq[0, max_len - len(h):] = h
    return sess.run(["user_emb"], {"item_seq": seq})[0][0]


def als_model(train, item_ix, als, encoder):
    """The model that ALS with the settings als makes of the train rows: the
    item vectors, a row per internal ID; the user encoder, None for encoder
    mean; the user vector of a history; how many of its latest events that
    reads; and what the manifest's build says of the model."""
    vecs = als_vectors(train, item_ix, als)
    about = {"als": als, "implicit": implicit.__version__}
    if encoder == "mean":
        return vecs, None, lambda h: mean_vector(vecs, h), MAX_SEQ_LEN, about
    reg = als["regularization"]
    m = fold_in_matrix(vecs, reg)
    about["user_encoder"] = {"graph": "als_fold_in", "regularization": reg, "opset": OPSET, "onnx": onnx.__version__, "onnxruntime": ort.__version__}
    about["user_vector_length"] = 1
    return vecs, unit_encoder(fold_in_encoder(vecs, m)).SerializeToString(), lambda h: unit(fold_in(m, vecs, h)), MAX_SEQ_LEN, about


def read_export(d):
    """The manifest, the raw item IDs and the golden cases of the directory d
    that seqrec export-model wrote, every file as it wrote it."""
    whole = "name the directory <version> that seqrec export-model wrote, with all five files as it wrote them"
    try:
        with open(f"{d}/manifest.json") as f:
            m = json.load(f)
        for name in ("golden.jsonl", "items.ids", "items.npy", "user_encoder.onnx"):
            if sha256(f"{d}/{name}") != m["sha256"][name]:
                sys.exit(f"{d}/{name} has changed since the export was written: {whole}")
        with open(f"{d}/items.ids", newline="\n") as f:
            ids = f.read().removesuffix("\n").split("\n")
        with open(f"{d}/golden.jsonl") as f:
            golden = [(c["history_raw"], c["user_emb"]) for c in map(json.loads, f)]
        return m, ids, golden
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"{d} is no whole export ({type(e).__name__}: {e}): {whole}")


def find_histories(golden, events, item_ix, known):
    """How many of the ten longest of golden, histories of an export in raw
    item IDs, are a customer's of the rows events, and how many there are.
    The cases name no customer, so runs of a history, item after item
    without a gap, are looked for in each customer's items of known, those of
    the export. A run is enough with ten different items, or with a third of
    the history's events, at least four, on three different items, or on
    all if the history has fewer: the shop's own export has them after
    orders were deleted, weeks lost and items taken from the catalog, and
    two customers have not (D125)."""
    history = retained([r for r in events if r[1] in known], item_ix, latest=math.inf)
    theirs = np.array([i for u in {u for u, _, _ in events} for i in (0, *history(u, math.inf))])

    def found(raw):
        h = np.array([item_ix[i] for i in raw if i in item_ix])
        places = [np.flatnonzero(theirs == i) for i in h]
        # A run of n items ends at h[at] and at theirs[to], for each pair.
        at, to, n = np.repeat(np.arange(len(h)), [len(p) for p in places]), np.concatenate([*places, np.array([], int)]), 1
        while len(at):
            different = n >= 4 and max(len(set(h[e - n + 1 : e + 1])) for e in np.unique(at))
            if different >= 10 or different >= min(3, len(set(raw))) and n >= len(raw) / 3:
                return True
            more = (at >= n) & (theirs[to - n] == h[at - n])
            at, to, n = at[more], to[more], n + 1
        return False
    longest = sorted(golden, key=len)[-GOLDEN_CASES // 2 :]
    return sum(map(found, longest)), len(longest)


def translated(encoder, table):
    """The exported encoder for the bundle's internal IDs, each looked up in table first."""
    for node in encoder.graph.node:
        node.input[:] = ["export_seq" if name == "item_seq" else name for name in node.input]
    encoder.graph.node.insert(0, helper.make_node("Gather", ["export_ids", "item_seq"], ["export_seq"], axis=0))
    encoder.graph.initializer.append(numpy_helper.from_array(table, "export_ids"))
    return encoder


def exported_model(d, events, item_ix, train_file, train_end, labels_from):
    """The model in the directory d that seqrec export-model wrote
    (docs/EXPORT.md of seqrec-lab), as als_model gives one. An item that it
    does not hold has a zero vector, and the encoder passes over it. It must
    come from the shop of the rows events and must not have seen an event
    from labels_from on, the ranker's first label, None for no ranker.
    train_end is the last time in train_file."""
    def day(ts):
        return np.datetime64(ts, "ms").astype("datetime64[s]")

    m, ids, golden = read_export(d)
    cutoff = m["train_cutoff_ts"]
    again = f"train it on {train_file} alone, with seqrec compare and seqrec export-model"
    if labels_from is not None and cutoff >= labels_from:
        sys.exit(f"{d} has seen orders up to {day(cutoff)}, and the ranker learns from those after {day(labels_from)}, "
                 f"where the model's scores would be better than they are for new orders: {again}")
    place = {raw: i for i, raw in enumerate(ids, 1)}
    found, of = find_histories([raw for raw, _ in golden], events, item_ix, place)
    if 2 * found < of:
        sys.exit(f"{d} was trained on other orders: of the {of} longest histories in its golden.jsonl, {found} are a customer's "
                 f"in these files. Name this shop's export, or {again}")

    table = np.array([0, *(place.get(item, len(ids) + 1) for item in item_ix)])
    vecs = np.load(f"{d}/items.npy")
    vecs = np.vstack([vecs, np.zeros_like(vecs[:1])])[table]
    enc, max_len = unit_encoder(translated(onnx.load(f"{d}/user_encoder.onnx"), table)).SerializeToString(), m["max_seq_len"]
    sess = session(enc)

    def user_vector(h):
        return encode(sess, h, max_len)
    for raw, want in golden:
        if all(i in item_ix for i in raw) and not (diff := np.abs(user_vector([item_ix[i] for i in raw]) - unit(want)).max()) <= PARITY:
            sys.exit(f"{d}: the encoder's user vector differs from that of golden.jsonl by {diff}")
    without = int((table > len(ids)).sum())
    days = (train_end - cutoff) / fresh.DAY
    step(f"the model {m['model_version']} has seen orders up to {day(cutoff)}"
         + (f", {days:.1f} days less than {train_file}" if days > 0 else "")
         + f"; {without} of the {len(item_ix)} items have no vector and are found by the counts")
    return vecs, enc, user_vector, max_len, {
        "vectors": {"from": m["model_version"], "train_cutoff_ts": cutoff, "items_without": without}, "user_vector_length": 1}


def top_k(vecs, user_vec, exclude, k):
    """Exact dot-product top-k over internal IDs >= 1, excluding `exclude`; ties by ID."""
    scores = vecs.astype(np.float64) @ user_vec.astype(np.float64)
    scores[0] = -np.inf
    scores[list(exclude)] = -np.inf
    order = np.lexsort((np.arange(len(scores)), -scores))
    return [int(i) for i in order[:k]]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def version_of(sums):
    """The version of a bundle whose files have these checksums: it names every file."""
    return hashlib.sha256("".join(f"{name}{sums[name]}" for name in sorted(sums)).encode()).hexdigest()[:12]


def sold(pairs):
    """The items to count for popular.npy, given the (user, item) of each event: each once for a user, so that no one
    customer makes the list (D107)."""
    return (i for _, i in set(pairs))


def step(what):
    """Says on stderr what the build does next: a step takes up to half a minute on a million rows."""
    print(f"build: {what}", file=sys.stderr, flush=True)


def ranker_worth(stats):
    """What the build says of the ranker with the figures stats of train_ranker, one line or two."""
    if not stats["held_out_users"]:
        return ["too few customers to hold any out, so what the ranker is worth is not known"]
    a, b = (stats["held_out"][name]["recall_at_10"] for name in ("ranker", "retrieval"))
    said = [f"of the items that {stats['held_out_users']} customers held out from the ranker bought next, the first ten places hold "
            f"{a:.1%} with the ranker and {b:.1%} without it"]
    if a < b:
        said.append("the ranker does worse than none on these customers, by chance if they are few: before you serve this bundle, "
                    "ask compare-bundles whether it beats the best sellers")
    return said


def main(data, out, encoder, ranker, category="Video_Games", baseline=False, cutoff_at=None, ranker_from=None,
         stream_days=None, recency=False, dataset=None, retention_days=None, vectors_from=None):
    step("reading the three files")
    train = read_split(data, "train", category)
    test = read_split(data, "test", category)
    valid = read_split(data, "valid", category)
    events = train + valid + test
    items = sorted({i for rows in (train, valid, test) for _, i, _ in rows})
    item_ix = {item: n + 1 for n, item in enumerate(items)}  # 0 is padding
    n = len(items) + 1
    used = events if cutoff_at is None else [r for r in events if r[2] < cutoff_at]

    def model_of(rows):
        if vectors_from:
            step(f"taking the vectors of {vectors_from}")
            return exported_model(vectors_from, events, item_ix, f"{data}/{category}.train.csv.gz", max(ts for _, _, ts in train),
                                  min(ts for _, _, ts in valid) if ranker else None)
        step(f"fitting the vectors of {len(items)} items to {len(rows)} events")
        return als_model(rows, item_ix, BASELINE_ALS if baseline else ALS.get(category, BASELINE_ALS), encoder)

    def tables_of(rows):
        step("counting what is bought together")
        seqs, last = sequences(rows, item_ix), max(ts for _, _, ts in rows)
        recent = Counter(item_ix[i] for i in sold((u, i) for u, i, ts in rows if ts > last - POPULAR_DAYS * 86_400_000))
        popular = np.array([i for i, _ in sorted(recent.items(), key=lambda kv: (-kv[1], kv[0]))[:POPULAR_TOP]], dtype=np.int64)
        return seqs, *cooc_table(seqs, n), popular

    if vectors_from:
        encoder = "onnx"
    if cutoff_at is not None and not ranker:
        train = used
    model = model_of(train)
    seqs, cooc_ids, cooc_counts, popular = tables_of(train)
    cutoff = max(ts for _, _, ts in train)
    if vectors_from:
        cutoff = max(cutoff, model[-1]["vectors"]["train_cutoff_ts"])

    rank = None
    stream = {"popular_window_ms": stream_days * fresh.DAY} if stream_days else None
    if stream and retention_days:
        stream["history_retention_ms"] = retention_days * fresh.DAY
    names = RANKER_FEATURES + (RECENCY_FEATURES if recency else [])
    own = None
    retention = None  # that of a gateway serving the ranker, in ms (D081)
    if ranker_from:
        # Another bundle's ranker and stream window, checked against its manifest; its labels' events count as used.
        with open(f"{ranker_from}/manifest.json") as f:
            src = json.load(f)
        names, stream = src.get("ranker_features"), src.get("stream")
        if (names not in (RANKER_FEATURES, RANKER_FEATURES + RECENCY_FEATURES) or (names != RANKER_FEATURES and not stream)
                or sha256(f"{ranker_from}/ranker.onnx") != src["sha256"].get("ranker.onnx")):
            sys.exit(f"{ranker_from} has no ranker over {RANKER_FEATURES}, or those and {RECENCY_FEATURES} with a stream window, that matches its manifest")
        if (theirs := src.get("build", {}).get("vectors", {}).get("from")) != (ours := model[-1].get("vectors", {}).get("from")):
            sys.exit(f"the ranker of {ranker_from} learned on the vectors of {theirs or 'ALS'}, and these are of {ours or 'ALS'}; train one with --ranker")
        if src.get("build", {}).get("user_vector_length") != model[-1].get("user_vector_length"):
            sys.exit(f"the ranker of {ranker_from} learned on user vectors of another length, as those of recserve 0.3.0 and before; train one with --ranker")
        retention = stream and stream.get("history_retention_ms")
        with open(f"{ranker_from}/ranker.onnx", "rb") as f:
            rank = f.read()
        if msg := check_ranker(session(rank), len(names)):
            sys.exit(f"ranker: {msg}")
        if "own.npy" in src["sha256"]:
            own = np.load(f"{ranker_from}/own.npy")
        cutoff = max(cutoff, src["train_cutoff_ts"])
        ranker_stats = {"from": src["model_version"]}
    elif stream:
        retention = stream.get("history_retention_ms")
    history = retained(train, item_ix, retention)
    if ranker:
        step("training the ranker")
        # The labels must come after every event the features are built from.
        if not cutoff < min(ts for _, _, ts in valid):
            sys.exit("the valid split must start after the train split")
        labelled = max(ts for _, _, ts in valid)
        if cutoff_at is not None and cutoff_at <= labelled:
            sys.exit(f"the ranker learns from events up to {labelled}, and --cutoff {cutoff_at} is not after them")
        if stream:
            state = fresh.State(train + valid, item_ix, retention)

            def sources(ts):
                return streamed(state, ts, stream["popular_window_ms"], recency)
        else:
            def sources(ts):
                return tables(cooc_ids, cooc_counts, popular)
        w, b, ranker_stats, own = train_ranker(model[0], sources, seqs, valid, item_ix, model[2], history)
        rank = linear_ranker(w, b).SerializeToString()
        if msg := check_ranker(session(rank), len(names)):
            sys.exit(f"ranker: {msg}")
        # The ranker had to learn on vectors that had not seen its labels. The bundle is made of every event, so that an item
        # first sold since the oldest file has a vector too, but for an export's, which stay as they are (D145).
        train, cutoff = used, max(ts for _, _, ts in used)
        if not vectors_from:
            model = model_of(train)
        seqs, cooc_ids, cooc_counts, popular = tables_of(train)
        history = retained(train, item_ix, retention)
    vecs, enc, user_vector, max_len, about = model
    step("computing the cases that check the bundle where it is loaded, and writing it")
    golden_ts = cutoff + 1  # the golden cases read what the bundle used, just after the last event of it
    if rank and stream:
        w = stream["popular_window_ms"]
        golden_state = fresh.State([r for r in events if r[2] <= cutoff], item_ix, retention)
        golden_src = streamed(golden_state, golden_ts, w, len(names) > len(RANKER_FEATURES))
        golden_counts = golden_state.counts(golden_ts, w)
    elif rank:
        golden_src = tables(cooc_ids, cooc_counts, popular)

    # The golden histories: each user's events of train that a request at the cases' time reads, if they give a user vector.
    hists = {u: h for u in seqs if (h := history(u, golden_ts)) and vecs[h[-max_len:]].any()}
    rng = np.random.default_rng(SEED)
    test_users = sorted({u for u, _, _ in test if u in hists})
    if len(test_users) < GOLDEN_CASES:
        sys.exit(f"{len(test_users)} test users have train events{' in the retention' if retention else ''}"
                 f"{' on items with a vector' if vectors_from else ''}; the {GOLDEN_CASES} golden cases need as many")
    # A user who has nearly every item leaves none to rank, and is no golden case.
    left = {u: len(items) - len(set(hists[u])) for u in test_users}
    test_users = [u for u in test_users if left[u] >= RANKED]
    if len(test_users) < GOLDEN_CASES:
        need = len(items) + RANKED - sorted(left.values(), reverse=True)[GOLDEN_CASES - 1]
        sys.exit(f"{len(test_users)} test users leave {RANKED} of the {len(items)} items or more for a golden case to rank; "
                 f"the {GOLDEN_CASES} golden cases need as many, so {need} items or more")
    golden, sess = [], session(enc) if enc else None
    # Half the cases from users with the longest histories, so the window of the last max_len items is exercised.
    longest = sorted(test_users, key=lambda u: (-len(hists[u]), u))[: GOLDEN_CASES // 2]
    rest = sorted(set(test_users) - set(longest))
    for u in longest + list(rng.choice(rest, size=GOLDEN_CASES - len(longest), replace=False)):
        hist = hists[str(u)]
        uv = user_vector(hist)
        if sess:
            got = encode(sess, hist, max_len)
            diff = float(np.abs(got - uv).max())
            if not np.isfinite(got).all() or not diff <= PARITY:
                sys.exit(f"user encoder differs from the fold-in by {diff} for user {u}")
            uv = got
        case = {"history": hist, "user_emb": uv.tolist(), "top10": top_k(vecs, uv, set(hist), RANKED)}
        if rank:
            ids, _, x = ranker_input(vecs, golden_src, hist, uv if np.any(uv) else None)
            if own is not None:  # the history's items after the candidates
                mine, own_x = own_input(vecs, golden_src, hist, uv if np.any(uv) else None)
                ids, x = np.append(ids, mine), np.concatenate([x, own_x[:, :-1]])
                case["own_scores"] = own_scores(own, own_x).tolist()
            case |= {"candidates": ids.tolist(), "features": x.tolist()}
            if stream:
                rows = [golden_src.row(i) for i in hist[::-1][:COOC_SEEDS]]
                case |= {"ts": golden_ts, "cooc_rows": [list(r) for r in rows], "cooc_counts": [list(r.values()) for r in rows],
                         "popular": golden_src.popular, "window_counts": golden_counts[ids].tolist(),
                         "first_ts": [int(t) if t < golden_ts else None for t in golden_state.first_ts[ids]]}
        golden.append(case)

    os.makedirs(out, exist_ok=True)
    d = tempfile.mkdtemp(dir=out)
    with open(f"{d}/items.ids", "w") as f:
        f.writelines(i + "\n" for i in items)
    np.save(f"{d}/items.npy", vecs)
    np.save(f"{d}/cooc_ids.npy", cooc_ids)
    np.save(f"{d}/cooc_counts.npy", cooc_counts)
    np.save(f"{d}/popular.npy", popular)
    if rank and stream and len(names) > len(RANKER_FEATURES):
        # item_age's first events from the data the bundle used, which a gateway's state may no longer hold (D081).
        np.save(f"{d}/first_ts.npy", golden_state.first_ts)
    if own is not None:
        np.save(f"{d}/own.npy", own)
    if enc:
        with open(f"{d}/user_encoder.onnx", "wb") as f:
            f.write(enc)
    if rank:
        with open(f"{d}/ranker.onnx", "wb") as f:
            f.write(rank)
    with open(f"{d}/golden.jsonl", "w") as f:
        f.writelines(json.dumps(g, allow_nan=False) + "\n" for g in golden)
    files = sorted(os.listdir(d))
    sums = {name: sha256(f"{d}/{name}") for name in files}
    # A change of any setting changes a file, and so the version.
    version = version_of(sums)
    newest, oldest = (which(ts for _, _, ts in used) for which in (max, min))
    left = {"events": 0, "items": 0, "oldest": oldest}
    if cutoff_at is None and os.path.exists(path := f"{data}/{category}.left-out.json"):
        with open(path) as f:
            left = json.load(f)
    build = {"seed": SEED, **about, "cooc_window": COOC_WINDOW, "popular_days": POPULAR_DAYS}
    if rank:
        build["ranker"] = {"model": "logistic_regression", "scikit_learn": sklearn.__version__, **RANKER, **ranker_stats}
    if cutoff_at is not None:
        build["cutoff"] = cutoff_at
    manifest = {
        "format_version": 1,
        "model_version": version,
        "dataset": dataset or category,
        "train_cutoff_ts": cutoff,
        # For a gateway to compare with the events it holds (D095).
        "newest_event_ts": newest,
        "last_week_events": len({r for r in used if r[2] > newest - 7 * fresh.DAY}),
        # Of the whole export, for a gateway to compare with the bundle it replaces, and how many items its list for sale left out (D155, D174).
        "event_count": len(set(used)) + left["events"],
        "oldest_event_ts": min(oldest, left["oldest"]),
        "unlisted_items": left["items"],
        "item_count": len(items),
        "dim": vecs.shape[1],
        "metric": "dot",
        "normalized": False,
        "max_seq_len": max_len,
        "pad_id": 0,
        "user_encoder": encoder,
        **({"stream": stream} if rank and stream else {}),
        **({"ranker_features": names} if rank else {}),
        "build": build,
        "sha256": sums,
    }
    with open(f"{d}/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    final = os.path.join(out, version)
    if os.path.exists(final):
        sys.exit(f"{final} exists")
    os.chmod(d, 0o755)  # mkdtemp makes it 0700; services read bundles as another user
    os.rename(d, final)
    if ranker:
        for line in ranker_worth(ranker_stats):
            step(line)
    print(version)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Build a baseline bundle.")
    p.add_argument("data")
    p.add_argument("out")
    p.add_argument("--encoder", choices=["mean", "onnx"], default="mean")
    p.add_argument("--category", default="Video_Games", help="the name the three split files in DATA start with")
    p.add_argument("--dataset", metavar="NAME", help="the dataset the manifest names; the category by default")
    p.add_argument("--baseline", action="store_true", help="the baseline's ALS settings, BASELINE_ALS, whatever the category")
    p.add_argument("--vectors-from", metavar="DIR", help="the item vectors and the user encoder of the directory DIR that seqrec export-model "
                   "of seqrec-lab wrote, in place of ALS's; --encoder and --baseline then have no say")
    r = p.add_mutually_exclusive_group()
    r.add_argument("--ranker", action="store_true", help="train and add a logistic-regression ranker")
    r.add_argument("--ranker-from", metavar="DIR", help="add the ranker of the bundle in DIR")
    p.add_argument("--cutoff", type=int, metavar="T", help="build from every event before T (ms), of any split; with --ranker, which otherwise builds from all of them, after the valid split")
    p.add_argument("--stream", type=int, metavar="DAYS", help="with --ranker: a stream window of DAYS days, the ranker trained on the stream state")
    p.add_argument("--recency", action="store_true", help="with --stream: the ranker also takes window_count and item_age")
    p.add_argument("--retention", type=int, metavar="DAYS", help="with --stream: the -history-retention, in days, of the gateways that serve the bundle")
    a = p.parse_args()
    if a.stream is not None and (not a.ranker or a.stream <= 0):
        p.error("--stream takes a number of days above 0, and --ranker")
    if a.recency and not a.stream:
        p.error("--recency needs --stream")
    if a.retention is not None and (not a.stream or a.retention < a.stream):
        p.error("--retention takes a number of days at least --stream's, which it needs")
    main(a.data, a.out, a.encoder, a.ranker, a.category, a.baseline, a.cutoff, a.ranker_from, a.stream, a.recency, a.dataset,
         a.retention, a.vectors_from)
