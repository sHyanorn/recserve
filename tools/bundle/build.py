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
vectors. With --ranker the bundle also carries ranker.onnx, trees over the
features of SPEC §8 that learn from the newest split, or a linear score where
that has few requests (D160), and each golden case carries its candidates and
their features, which the service recomputes. The ranker learns first, on
vectors of the splits before it, and the bundle is then made of the events of
all three, so that an item first sold in the newest has a vector too (D145). With
--ranker-from DIR it carries the ranker
of the bundle in DIR instead, and its stream window if it names one. With
--cutoff T every event before T, of any split, takes the train split's
place: a bundle rebuilt at T; with --ranker the bundle is made of those, and
the newest split with events before T teaches the ranker. With --stream DAYS and --ranker the bundle
names a stream window of DAYS days (D060): the ranker is trained on
candidates and features from the stream state (fresh.State) at each
request's time, and with --recency also on RECENCY_FEATURES; each
golden case carries the stream inputs of its features. A bundle whose
ranker takes item_age also carries first_ts.npy, each item's first event
time up to the cutoff, which the service's item_age reads with the stream
state's, and partners.npy, the items that go with each item in the whole
histories of the customers, which the ranker's last feature reads for every
line of a request's history (partner_table, D283). With --retention DAYS the ranker's requests and the golden cases
read as a gateway with -history-retention of DAYS days does, whose value
the manifest records: a request's history holds the latest HISTORY events
from its time less DAYS days, and the stream state pairs and reads as
fresh.State with that retention does (D081).
"""

import argparse
import bisect
import csv
import errno
import functools
import gzip
import hashlib
import itertools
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
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, NamedTuple

import implicit
import lightgbm
import numpy as np
import onnx
import onnxruntime as ort
import scipy.optimize
import scipy.sparse as sp
from onnx import TensorProto, helper, numpy_helper
from scipy.optimize import brentq
from scipy.special import expit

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
PEOPLE = 5  # customers behind a pair that an item page shows, and buyers of the asked item without it, the least of either (D415)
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
# The ranker's trees (D160): ROUNDS of them, taught to order each request's wanted candidates before OTHERS more of it.
# One thread and row-wise histograms give the same trees each time.
TREES = {"objective": "rank_xendcg", "num_leaves": 7, "learning_rate": 0.05, "min_data_in_leaf": 500, "lambda_l2": 1.0,
         "num_threads": 1, "deterministic": True, "force_row_wise": True, "verbose": -1}
ROUNDS, OTHERS = 300, 100
# The linear ranker's: the mean of the weights that seven data sets teach (bench-results/rankers/small.md), with 0 for partner_sum, which came
# after them, and how strongly a shop's are drawn to them.
GENERAL, PULL = [1.18, 0.38, 0.06, 0.16, 0.22, 0.0, 0.54, -0.15, 0.28, 0.86, 0.3, 0.0], 10
# With fewer requests than FEW it has these as they are: the mean of the weights that the small shops of four sources teach where fewer teach the
# ranker (D349), learned(READ)["new", 10] of small_lists.py to nine digits. With six a list in a hundred holds another item, by a tie.
OF_SMALL, FEW = [1.428485567, 0.183693327, -0.360588070, 1.599876634, 0.040298799, 0.0,
                 0.673218361, 0.169113323, 0.067938117, 0.128646192, 0.065793481, 0.072380355], 10
# The own items': the mean of the weights that five shops teach (bench-results/small-shops/check.md), the last two those of the times bought and
# of bought_again. A shop's are drawn to them, as strongly, where fewer than ENOUGH of the customers who teach bought an own item again (D250).
# A column's spread counts as LEAST_SPREAD at least, since a weight on one that hardly varies would cost nothing.
OWN_GENERAL, ENOUGH, LEAST_SPREAD = [0.366, 0.010, -0.083, -0.596, 0.261, -0.217, 0.155, -0.193, 0.097, 0.381, 0.336, 1.984, 0.466], 50, .1
FLATTEST = .1  # logits for a point of the ranker's score, the least that own.npy is taken back along
# How many others an item keeps in partners.npy (D257, D341). With 0 a bundle has neither the table nor the column of the ranker that reads it, and
# is the one of before, byte for byte (D284).
PARTNERS = 10
HALF_LIFE = 120  # days after which a line of a history counts half in partner_sum (bundle.HalfLife)
AT_MEAN = 10  # customers at the shop's mean that an item's own are joined by, when it is counted how many buy it again (D214)
LEAST, MOST = 500, 5000  # requests: with fewer the ranker is linear, and no more teach it, so that a large shop's build ends in time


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
            rows.append((sys.intern(user), sys.intern(item), int(ts)))  # one string for all rows of a user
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
    model = implicit.cpu.als.AlternatingLeastSquares(**als, random_state=SEED, num_threads=1)  # on every core customers wait longer (D196)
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
    each event once (SPEC §8). history(user, ts, True) gives their times too."""
    by_user = defaultdict(list)
    for row in rows:
        by_user[row[0]].append(row)

    @functools.cache  # few users are asked for
    def events(user):
        return sorted({(ts, fresh.event_id(user, item, ts), item_ix[item]) for _, item, ts in by_user.get(user, ())})

    def history(user, ts, times=False):
        v = events(user)
        start, end = bisect.bisect_left(v, (ts - retention,)) if retention else 0, bisect.bisect_left(v, (ts,))
        v = v[max(start, end - latest) : end]
        return ([i for *_, i in v], [t for t, *_ in v]) if times else [i for *_, i in v]
    return history


def cooc_table(seqs, n):
    """cooc_ids.npy and cooc_counts.npy of n rows from the sequences seqs:
    each item's COOC_TOP partners by the number of times they lie within
    COOC_WINDOW positions of it in a sequence, ties to the lower ID."""
    item = np.fromiter(itertools.chain.from_iterable(seqs.values()), np.int64)
    user = np.repeat(np.arange(len(seqs)), np.fromiter(map(len, seqs.values()), np.int64))
    by_item = np.argsort(item, kind="stable")
    start = np.searchsorted(item[by_item], np.arange(n + 1))
    cooc_ids = np.zeros((n, COOC_TOP), dtype=np.int64)
    cooc_counts = np.zeros((n, COOC_TOP), dtype=np.float32)
    # Some items at a time, those of a million events, since each event has ten pairs.
    for lo, hi in itertools.pairwise(np.unique(np.append(item[by_item[::1 << 20]], n))):
        a, b = fresh.near(user, by_item[start[lo] : start[hi]], COOC_WINDOW)
        kept = item[a] != item[b]
        pairs, count = np.unique(item[a[kept]] * n + item[b[kept]], return_counts=True)
        i, j = np.divmod(pairs, n)
        order = np.lexsort((-count, i))  # stable, so ties stay by ID
        i, j, count = i[order], j[order], count[order]
        place = np.arange(len(i)) - np.searchsorted(i, i)
        top = place < COOC_TOP
        cooc_ids[i[top], place[top]], cooc_counts[i[top], place[top]] = j[top], count[top]
    return cooc_ids, cooc_counts


def bought_again(rows, item_ix):
    """again.npy: of each internal ID the logarithm of the share of the item's customers in rows who bought it at a second time, so that two
    lines of one order are one purchase. AT_MEAN customers at the shop's mean are added to an item's own, so an item without a customer has the
    mean, as row 0 does (D214)."""
    users, n = {}, len(item_ix) + 1
    pair = np.fromiter((users.setdefault(u, len(users)) * n + item_ix[i] for u, i, _ in rows), np.int64, len(rows))
    ts = np.fromiter((t for *_, t in rows), np.int64, len(rows))
    order = np.lexsort((ts, pair))
    pair, ts = pair[order], ts[order]
    start = np.flatnonzero(np.append(True, pair[1:] != pair[:-1]))  # of the lines of one customer and item
    again = ts[np.append(start[1:], len(ts)) - 1] != ts[start]
    customers, repeaters = np.bincount(pair[start] % n, minlength=n), np.bincount(pair[start] % n, again, n)
    mean = max(repeaters.sum(), .5) / len(start)
    return np.log((repeaters + AT_MEAN * mean) / (customers + AT_MEAN)).astype(np.float32)


PARTNER = np.dtype([("id", "<i4"), ("weight", "<f4")])  # of partners.npy


def customers_items(rows, item_ix):
    """Which items, from internal ID 1 in row 0, each customer of rows had, a column each: a matrix with 1 for each that they did."""
    users = {u: k for k, u in enumerate(sorted({u for u, *_ in rows}))}  # in an order that is not the rows'
    x = sp.csr_matrix((np.ones(len(rows)), ([item_ix[i] - 1 for _, i, _ in rows], [users[u] for u, *_ in rows])), shape=(len(item_ix), len(users)))
    x.sum_duplicates()
    x.data[:] = 1
    return x


def behind(rows, item_ix):
    """behind.npy: of each internal ID how many customers of rows bought the item and another one. A gateway reads no item of a history that few of them did: its
    vector and its partners say what these few had besides (D420)."""
    x = customers_items(rows, item_ix).tocoo()
    several = np.bincount(x.col) > 1
    return np.bincount(x.row[several[x.col]] + 1, minlength=len(item_ix) + 1).astype(np.float32)


def together(x, at_once):
    """The pairs of different rows of x, customers_items' with any numbers, that a customer had both of, and the sum of their products over these
    customers: those of some rows at a time, which are at_once pairs of lines, for the memory."""
    n, items, by_customer = x.shape[0], np.bincount(x.indices, minlength=x.shape[1]), x.T.tocsr()
    pairs = np.cumsum(np.bincount(np.repeat(np.arange(n), np.diff(x.indptr)), items[x.indices], n))
    for a, b in itertools.pairwise(np.unique([0, *np.searchsorted(pairs, np.arange(at_once, pairs[-1], at_once)), n])):
        s = (x[a:b] @ by_customer).tocoo()
        i, kept = s.row + a, s.row + a != s.col
        yield i[kept], s.col[kept], s.data[kept]


def foremost(i, j, by, most):
    """Which of the pairs i, j are among the at most so many of their i with the highest by, ties to the lower j, and their places there."""
    order = np.lexsort((j, -by, i))
    place = np.arange(len(i)) - np.searchsorted(i[order], i[order])
    return order[place < most], place[place < most]


def partner_table(rows, item_ix, at_once=1 << 24):
    """partners.npy: of each internal ID the PARTNERS others that go with it best in the whole histories of the customers of rows, best first,
    ties to the lower ID, and what each weighs, 0-padded: the sum of ln(n / (1 + items))² over the customers of both, items being how many
    different ones the customer bought (D256). How often they did, and how well an item sells, says nothing."""
    x, out = customers_items(rows, item_ix), np.zeros((len(item_ix) + 1, PARTNERS), PARTNER)
    x.data = (np.log(len(item_ix)) - np.log1p(np.bincount(x.indices, minlength=x.shape[1])))[x.indices]
    for i, j, weight in together(x, at_once):
        weight = weight.astype(np.float32)
        top, place = foremost(i, j, weight, PARTNERS)
        top, place = top[weight[top] > 0], place[weight[top] > 0]  # a customer of all items but one weighs nothing
        out["id"][i[top] + 1, place], out["weight"][i[top] + 1, place] = j[top] + 1, weight[top]
    return out


def similar_table(rows, item_ix, at_once=1 << 24):
    """similar.npy: of each internal ID the at most COOC_TOP others that an item page may show with it, 0-padded: those that at least PEOPLE
    customers of rows bought too, while at least PEOPLE bought it without them, the one that the most did first, ties to the lower ID (D415)."""
    x, out = customers_items(rows, item_ix), np.zeros((len(item_ix) + 1, COOC_TOP), np.int64)
    buyers = np.diff(x.indptr)
    for i, j, both in together(x, at_once):
        kept = (both >= PEOPLE) & (buyers[i] - both >= PEOPLE)
        i, j, both = i[kept], j[kept], both[kept]
        top, place = foremost(i, j, both, COOC_TOP)
        out[i[top] + 1, place] = j[top] + 1
    return out


def partner_sums(table, hist, times, ts):
    """partner_sum of each internal ID for a request at ts whose history is the items hist at times: ln(1 + what the rows of all of its lines in
    table, partner_table's, weigh the item), a line counting half for every HALF_LIFE days of its age (SPEC §8)."""
    rows, counts = table[hist], .5 ** (np.maximum(ts - np.array(times, np.int64), 0) / (HALF_LIFE * fresh.DAY))
    sums = np.bincount(rows["id"].ravel(), (rows["weight"] * counts[:, None]).ravel(), len(table))
    sums[0] = 0  # the empty places of a row
    return np.log1p(sums)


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
    trees = [helper.make_opsetid("ai.onnx.ml", 3)] if any(node.domain for node in graph.node) else []
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", OPSET), *trees], producer_name="recserve-bundle")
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
# The features that may follow them with a stream window (D060, D160).
RECENCY_FEATURES = ["window_count", "item_age", "pair_share", "nearest_cosine", "recent_count"]
PARTNER_SUM = "partner_sum"  # follows both where the bundle has partners.npy (D283); an older gateway refuses it as it does the next one
BOUGHT_AGAIN = "bought_again"  # follows them in the manifest where own.npy weighs again.npy too; an older gateway refuses the bundle by it and says what to do (D245)
RECENT = 3 * fresh.DAY  # the span before a request that recent_count counts (bundle.RecentSpan)
# The features whose rise never lowers a score of the trees.
RISING = {"vector_score", "cooc_count", "popular_score", "last_item_cosine", "window_count", "pair_share", "nearest_cosine", "recent_count", "partner_sum"}
# The most candidates of a request that the service ranks (bundle.RankerRows).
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


def tree_ranker(trees):
    """A ranker as a graph: the sum of the leaves that a row of features
    float32 [C, F] falls into in each of a LightGBM model's trees, output
    score float32 [C]."""
    nodes, leaves = [], []

    def walk(tree, node):
        """Adds node and those below it, and returns its number."""
        n = len(nodes)
        if "leaf_value" in node:
            nodes.append((tree, n, "LEAF", 0, 0.0, 0, 0))
            leaves.append((tree, n, 0, float(node["leaf_value"])))  # of a tree that did not split, an integer
        else:
            nodes.append(None)
            at = np.float32(node["threshold"])
            if float(at) > node["threshold"]:  # rounded down, it parts all float32 as the float64 does
                at = np.nextafter(at, np.float32(-np.inf))
            nodes[n] = (tree, n, "BRANCH_LEQ", node["split_feature"], float(at), walk(tree, node["left_child"]), walk(tree, node["right_child"]))
        return n
    model_ = trees.dump_model()
    for tree in model_["tree_info"]:
        walk(tree["tree_index"], tree["tree_structure"])
    attributes = dict(zip(("nodes_treeids", "nodes_nodeids", "nodes_modes", "nodes_featureids", "nodes_values", "nodes_truenodeids", "nodes_falsenodeids"), map(list, zip(*nodes))))
    attributes |= zip(("target_treeids", "target_nodeids", "target_ids", "target_weights"), map(list, zip(*leaves)))
    return model(helper.make_graph(
        [helper.make_node("TreeEnsembleRegressor", ["features"], ["sums"], domain="ai.onnx.ml", n_targets=1, **attributes),
         helper.make_node("Squeeze", ["sums", "axis1"], ["score"])],
        "tree_ranker",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, ["C", model_["max_feature_idx"] + 1])],
        [helper.make_tensor_value_info("score", TensorProto.FLOAT, ["C"])],
        [numpy_helper.from_array(np.array([1], dtype=np.int64), "axis1")]))


# The rows the load check changes, one set at a time from all-zero rows;
# the other rows' scores must not move.
CHECK_ROWS = [[0], [1, RANKER_ROWS // 2, RANKER_ROWS - 1]]


def check_ranker(sess, n_features):
    """Run the service's load check on a ranker: RANKER_ROWS rows of zeros,
    then the same with each set of CHECK_ROWS given fixed values; the scores
    must be finite, one per row, and the rows outside the set must not
    change, bit for bit, nor the set's first row, but for rounding, with half
    the rows. Returns an error message or None."""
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
        if (d := abs(float(score(x[: RANKER_ROWS // 2])[rows[0]]) - float(got[rows[0]]))) > 1e-5:
            return f"the ranker's score of row {rows[0]} changes by {d} with half the rows"
    return None


class Recency(NamedTuple):
    """What the recency features read of every item at the time ts: its count
    in the window, that in RECENT and its first event time, fresh.NONE for none;
    and for a ranker that reads it, partner_sums for the request's history."""

    ts: int
    counts: np.ndarray
    recent: np.ndarray
    first: np.ndarray
    partners: np.ndarray | None = None


class Sources(NamedTuple):
    """What a request's candidates and features read: an item's co-occurring
    items, best first, and their counts (row), the popular list, best first,
    and what the recency features read, None without them."""

    row: Callable[[int], tuple]
    popular: list
    recency: Recency | None = None


def tables(cooc_ids, cooc_counts, popular):
    """The sources of cooc_ids.npy and cooc_counts.npy, padded with 0, and popular.npy."""
    def row(i):
        n = np.count_nonzero(cooc_ids[i])
        return cooc_ids[i, :n], cooc_counts[i, :n]
    return Sources(row, [int(i) for i in popular])


def streamed(state, ts, w, recency=False):
    """The sources of the stream state at ts with window w (D059, D060)."""
    rec = Recency(ts, state.counts(ts, w), state.counts(ts, RECENT), state.first_ts) if recency else None
    return Sources(lambda i: state.partners(i, ts, COOC_TOP), state.popular(ts, w, POPULAR_CANDIDATES), rec)


def with_partners(src, table, *lines):
    """The sources src, and what the table of partner_table, if it is not None, says of a request's lines, the arguments of partner_sums after the first."""
    return src if table is None else src._replace(recency=src.recency._replace(partners=partner_sums(table, *lines)))


def source_scores(src, hist, n):
    """The co-occurrence and popularity scores for hist, oldest first, and the
    pair_share of each of n internal IDs (SPEC §8)."""
    cooc, share, pop = np.zeros((3, n))
    for s, seed in enumerate(hist[::-1][:COOC_SEEDS]):
        ids, counts = src.row(seed)
        c = counts / math.sqrt(s + 1)
        cooc[ids] += c
        share[ids] += c / counts.sum()
    for r, i in reversed(list(enumerate(src.popular[:POPULAR_CANDIDATES]))):
        pop[i] = 1 / (r + 1)
    return np.log1p(cooc), pop, np.log1p(100 * share)


def features(vecs, scores, hist, uv, ids, recency=None):
    """The ranker's input for the candidates ids (SPEC §8, in the order of
    RANKER_FEATURES, then RECENCY_FEATURES given recency, a Sources', and
    PARTNER_SUM if that has it), computed in float64 and rounded to float32; scores are source_scores',
    and uv is the user vector or None."""
    v, (cooc, pop, share) = vecs[ids].astype(np.float64), scores
    norm = np.sqrt((v * v).sum(axis=1))
    out = np.zeros((len(ids), len(RANKER_FEATURES) + (len(RECENCY_FEATURES) + (recency.partners is not None) if recency else 0)))
    if uv is not None:
        out[:, 0] = v @ uv.astype(np.float64)
    out[:, 1], out[:, 2], out[:, 3], out[:, 5] = cooc[ids], pop[ids], norm, np.log1p(len(hist))
    seeds = vecs[hist[::-1][:COOC_SEEDS]].astype(np.float64) if len(hist) else np.zeros((1, v.shape[1]))
    lengths = norm[:, None] * np.sqrt((seeds * seeds).sum(axis=1))
    cosines = np.divide(v @ seeds.T, lengths, out=np.zeros(lengths.shape), where=lengths > 0)
    out[:, 4] = cosines[:, 0]
    if recency:
        f = np.minimum(recency.first[ids], recency.ts)
        out[:, 6], out[:, 7] = np.log1p(recency.counts[ids]), np.where(f < recency.ts, np.log1p((recency.ts - f) / fresh.DAY), 0)
        out[:, 8], out[:, 9], out[:, 10] = share[ids], cosines.max(axis=1), np.log1p(recency.recent[ids])
        if recency.partners is not None:
            out[:, 11] = recency.partners[ids]
    return out.astype(np.float32)


def ranker_input(vecs, src, hist, uv):
    """The service's ranker candidates for hist, best first, with their
    retrieval scores and features, given the sources src: the union of the
    vector top VECTOR_TOP (zero vectors left out, D028), the co-occurring
    and the popular items, without the history's items; the RANKER_ROWS
    best by u · v, or without a user vector by the best source score, ties
    to the lower ID."""
    scores = source_scores(src, hist, len(vecs))
    score, seen = np.maximum(*scores[:2]), [0, *hist]
    named = score > 0
    if uv is not None:
        score = vecs.astype(np.float64, copy=False) @ uv.astype(np.float64)
        pool, none = score.copy(), np.flatnonzero(score == 0)
        pool[none[~vecs[none].any(axis=1)]] = -np.inf
        pool[seen] = -np.inf
        near = np.flatnonzero(pool > -np.inf)
        if len(near) > VECTOR_TOP:
            near = np.flatnonzero(pool >= np.partition(pool, -VECTOR_TOP)[-VECTOR_TOP])
            near = near[np.argsort(-pool[near], kind="stable")[:VECTOR_TOP]]
        named[near] = True
    named[seen] = False
    ids = np.flatnonzero(named)
    ids = ids[np.argsort(-score[ids], kind="stable")[:RANKER_ROWS]]
    return ids, score[ids], features(vecs, scores, hist, uv, ids, src.recency)


def own_input(vecs, src, hist, uv, again=None):
    """The items of hist, by ID, and what their weights read of each: the
    ranker's features but for PARTNER_SUM, since the orders of those who teach
    the weights are in the table themselves (D283), then ln(1 + its events in
    hist) (D191), and given bought_again's again the item's value there (D214)."""
    ids, events = np.unique(hist, return_counts=True)
    x = features(vecs, source_scores(src, hist, len(vecs)), hist, uv, ids, src.recency and src.recency._replace(partners=None))
    return ids, np.column_stack([x, np.log1p(events).astype(np.float32), *([] if again is None else [again[ids]])])


def ranker_queries(vecs, sources, seqs, valid, item_ix, user_vector, history=None, most=math.inf, lessons=None, again=None, partners=None):
    """The ranker's training requests on the later split valid, by user: a request
    at each valid user's first valid event, whose history is the user's
    train events, or history(user, ts) if given, labels its candidates 1 if
    the user has a valid event on them. sources(ts) gives the sources of a
    request at ts: tables built from the train split, which ends before the
    valid split starts, or the stream state before ts. user_vector(history)
    is the bundle's user vector. Users whose candidates are all wanted, or
    none, teach a ranker nothing and are left out, and of more than most
    others so many are drawn. Each request is (features, labels, candidates,
    retrieval scores, valid items). lessons, a dict, gets the same of every
    user with a history that was looked at, and by own_input, given again, the
    features and the labels of the history's items. Given partners, the table of
    partner_table, the features end with PARTNER_SUM; history then gives times too."""
    relevant, first = defaultdict(set), {}
    for user, item, ts in valid:
        relevant[user].add(item_ix[item])
        first[user] = min(ts, first.get(user, ts))
    queries, vecs = {}, vecs.astype(np.float64)
    for user in np.random.default_rng(SEED).permutation(sorted(relevant.keys() & seqs.keys())).tolist():
        if len(queries) == most:
            break
        hist = seqs[user] if history is None else history(user, first[user])
        uv = user_vector(hist) if hist else None
        src, uv = sources(first[user]), uv if np.any(uv) else None
        src = src._replace(row=functools.cache(src.row))  # read once for the candidates and once for the history's items
        if partners is not None:
            src = with_partners(src, partners, *history(user, first[user], True), first[user])
        ids, retrieval, x = ranker_input(vecs, src, hist, uv)
        y = np.isin(ids, list(relevant[user]))
        asked = x, y, ids, retrieval, relevant[user]
        if hist and lessons is not None:
            own, own_x = own_input(vecs, src, hist, uv, again)
            lessons[user] = *asked, own_x, np.isin(own, list(relevant[user]))
        if y.any() and not y.all():
            queries[user] = asked
    return dict(sorted(queries.items()))


def fit_linear(x, y, sizes, general):
    """The weights, for the raw features x, of the linear ranker under which
    the wanted candidates y are the likeliest draws from those of their
    requests, each of so many rows (conditional logit), drawn to the weights
    general, on standardized features, by an L2 penalty of PULL."""
    std = x.std(axis=0)
    std[std == 0] = 1
    base, z, start = x @ general, x / std, np.cumsum(sizes) - sizes
    of, wanted = np.repeat(np.arange(len(sizes)), sizes), np.add.reduceat(y.astype(float), start)

    def loss(w):
        s = base + z @ w
        s -= np.maximum.reduceat(s, start)[of]
        e = np.exp(s)
        total = np.add.reduceat(e, start)
        return wanted @ np.log(total) - s[y].sum() + PULL * (w @ w) / 2, (e * (wanted / total)[of]) @ z - z[y].sum(axis=0) + PULL * w
    return general + scipy.optimize.minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B").x / std


def fit_logistic(x, y, base=0, pull=1, least=0):
    """The weights, for the raw columns x, and the bias of a logistic
    regression, on standardized columns, with an L2 penalty of pull, beside
    the logits base. A column's spread counts as least at least."""
    x, mean, std = x.astype(np.float64), x.mean(axis=0, dtype=np.float64), np.maximum(x.std(axis=0, dtype=np.float64), least)
    std[std == 0] = 1
    z = (x - mean) / std

    def loss(w):
        s = base + z @ w[1:] + w[0]
        wrong = expit(s) - y
        return np.logaddexp(0, s).sum() - s[y].sum() + pull * (w[1:] @ w[1:]) / 2, np.append(wrong.sum(), wrong @ z + pull * w[1:])
    b, *w = scipy.optimize.minimize(loss, np.zeros(z.shape[1] + 1), jac=True, method="L-BFGS-B").x
    return w / std, b - w @ (mean / std)


def train_ranker(queries, n_features, trees=None):
    """The ranker over n_features features that learns from the requests
    queries (ranker_queries) to put a request's wanted candidates first, as a
    graph, and what the manifest says of it: trees, or from fewer than LEAST
    requests, on which trees do worse, a linear score (D160), and from fewer
    than FEW one that small shops taught and these do not move (D349).
    trees, if given, says which of the first two, and with no requests at
    all the linear score then has the GENERAL weights."""
    stats = {"requests": len(queries), "wanted": int(sum(q[1].sum() for q in queries))}
    few = trees is None and len(queries) < FEW
    w = np.array((OF_SMALL if few else GENERAL)[:n_features])
    if queries:
        x, y, sizes = np.concatenate([q[0] for q in queries]).astype(np.float64), np.concatenate([q[1] for q in queries]), np.array([len(q[1]) for q in queries])
    if few or not queries or not (len(queries) >= LEAST if trees is None else trees):
        if queries and not few:
            w = fit_linear(x, y, sizes, w)
        return linear_ranker(w, 0), {"model": "conditional_logit", "weights": w.tolist(), **stats}
    # The wanted candidates of each request and OTHERS of the rest, drawn at random.
    of = np.repeat(np.arange(len(sizes)), sizes)
    order = np.lexsort((np.where(y, -1, np.random.default_rng(SEED).random(len(y))), of))
    place = np.empty(len(y), dtype=np.int64)
    place[order] = np.arange(len(y)) - np.repeat(np.cumsum(sizes) - sizes, sizes)
    rows = place < OTHERS + np.bincount(of, y)[of]
    data = lightgbm.Dataset(x[rows], y[rows].astype(int), group=np.bincount(of[rows]))
    rising = [int(name in RISING) for name in (RANKER_FEATURES + RECENCY_FEATURES + [PARTNER_SUM])[:n_features]]
    fitted = lightgbm.train({**TREES, "monotone_constraints": rising, "seed": SEED}, data, ROUNDS)
    return tree_ranker(fitted), {"model": "lightgbm", "lightgbm": lightgbm.__version__, **TREES, "rounds": ROUNDS, "others": OTHERS, **stats}


def unseen_scores(lessons, n_features, trees):
    """The score of each candidate of the requests lessons (ranker_queries) by
    a ranker that learned from the other half of them. trees says of which
    kind, that of the ranker which all requests teach, None where they are
    fewer than FEW: the lessons leave out those of customers without a
    history, and a half is fewer than all, so their number does not tell."""
    teach = [y.any() and not y.all() for _, y, *_ in lessons]
    scores = [None] * len(lessons)

    def by_the_other(half):
        graph, _ = train_ranker([q for q, t in zip(lessons[1 - half :: 2], teach[1 - half :: 2]) if t], n_features, trees)
        sess = session(graph.SerializeToString())
        # A customer who has bought all that is sold has no candidate, and ONNX Runtime multiplies no empty matrix.
        return [sess.run(["score"], {"features": x})[0] if len(x) else np.zeros(0, np.float32) for x, *_ in lessons[half::2]]
    with ThreadPoolExecutor() as ex:
        scores[::2], scores[1::2] = ex.map(by_the_other, (0, 1))
    return scores


def recalls(lessons, scores):
    """Of the valid items of the requests that teach the ranker, the share
    among the RANKED candidates with the highest scores, and with the highest
    retrieval scores, and how many requests those are."""
    found = [[y[np.lexsort((ids, -by))[:RANKED]].sum() / len(wanted) for by in (s, retrieval)]
             for (_, y, ids, retrieval, wanted, *_), s in zip(lessons, scores) if y.any() and not y.all()]
    ranker, retrieval = np.mean(found, axis=0).round(4).tolist() if found else (None, None)
    return {"requests": len(found), "ranker": ranker, "retrieval": retrieval}


def own_scores(own, x):
    """The scores that own.npy gives the rows of own_input."""
    return x.astype(np.float64) @ own[:-1].astype(np.float64) + float(own[-1])


def level(scores, labels):
    """What to add to scores, as logits, for them to expect half a positive
    more than labels has, or less where it has no other."""
    return brentq(lambda a: expit(scores + a).sum() - min(labels.sum() + .5, len(labels) - .5), -99 - scores.max(), 99 - scores.min())


def line(scores, labels):
    """The slope and the bias of a line through scores that gives the logits
    of labels, by a logistic regression, but no slope below FLATTEST."""
    slope = max(fit_logistic(scores[:, None], labels)[0][0], FLATTEST)
    return slope, level(slope * scores, labels)


def own_again(lessons):
    """How many customers of the lessons bought an item of their history again."""
    return sum(bool(q[-1].any()) for q in lessons)


def own_weights(lessons, scores, general=None):
    """own.npy: the weights and, last, the bias that score a customer's own
    items on the scale of the ranker, which gives the lessons' candidates the
    scores scores, so that of two items the one with the higher score is the
    likelier to be bought, or None if nobody in the lessons bought an item
    again or has a candidate. A logistic regression says how likely an own item is, as a logit.
    Given general, a weight for each column of own_input, fewer than ENOUGH
    who bought an own item again draw these to their orders by a penalty of
    PULL in place of teaching weights of their own, and none at all leave
    them as they are (D250, D259).
    The ranker's scores order the candidates of one request and are no
    logits, so a line through them says how likely the RANKED best of every
    request are, those that own items compete with, and the own items' logits
    are taken back along it (D191)."""
    x, y = (np.concatenate([q[k] for q in lessons]) if lessons else np.zeros(0, bool) for k in (-2, -1))
    few, taught = general is not None and own_again(lessons) < ENOUGH, y.any() and not y.all()
    if not any(map(len, scores)) or not few and not taught:
        return None
    if few:
        w = np.array(general)
        if taught:
            w = w + fit_logistic(x, y, x @ w, PULL, LEAST_SPREAD)[0]
        b = level(x @ w, y)
    else:
        w, b = fit_logistic(x, y)
    best = [np.argsort(-s, kind="stable")[:RANKED] for s in scores]
    s, y = (np.concatenate([v[k] for v, k in zip(some, best)]) for some in (scores, [q[1] for q in lessons]))
    slope, bias = line(s, y)
    return (np.append(w, b - bias) / slope).astype(np.float32)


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


def learned_by(m, rows):
    """Those of rows from which the export with the manifest m has its vectors. seqrec-lab leaves out the customers with fewer than its --core different
    items and the items with fewer customers, over and over until all that are left have so many."""
    made = m.get("build", {})
    core, newest = made.get("core", 5), made.get("newest_ts", m["train_cutoff_ts"])
    left, kept = None, {(u, i) for u, i, ts in rows if ts <= newest}
    while kept != left:
        left, items, customers = kept, Counter(i for _, i in kept), Counter(u for u, _ in kept)
        kept = {(u, i) for u, i in left if items[i] >= core and customers[u] >= core}
    return [r for r in rows if r[:2] in kept]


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
    """What the build says of the ranker with the figures stats of train_ranker and recalls: what it is, who taught it, and what it finds."""
    n, a, b = stats["held_out"].values()
    if few := (w := stats.get("weights")) is not None and w == OF_SMALL[: len(w)]:
        said = [f"the ranker has the weights that other small shops taught, since {stats['requests'] or 'none'} of your customers in the newest orders could teach it, and it takes {FEW}" + (", so what it is worth here is not known" if not n else "")]
    else:
        what = f"{stats['rounds']} trees" if stats["model"] == "lightgbm" else f"a linear score, drawn to general weights since under {LEAST} requests teach it"
        said = [f"the ranker is {what}; it learned from {stats['requests']} requests of the newest orders"]
    if n:
        said.append(f"of the items that {n} customers bought next, the first ten places hold {a:.1%} with {'the ranker' if few else 'a ranker that learned from other customers'} and {b:.1%} without it")
        if a < b:
            said.append("the ranker does worse than none on these customers, by chance if they are few: with 200 or more, "
                        "compare the bundle with its ranker and without it before you leave the ranker out")
    return said


def own_worth(lessons, own):
    """What the build says of the weights own that own_weights learned of the lessons."""
    n = own_again(lessons)
    said = f"{n or 'none'} of {len(lessons)} customers who came back in the newest orders bought an item again"
    if own is None:
        return "nothing in the newest orders tells how to weigh what a customer bought before, so `own` \"auto\" shows none of it"
    if n < ENOUGH:
        return f"{said}; under {ENOUGH} say too little of what people buy again here, so `own` \"auto\" leans on what five other shops taught"
    return f"{said}, enough for `own` \"auto\" to learn from your orders alone what people buy again here"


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
            return exported_model(vectors_from, events, item_ix, f"{data}/{category}.train.csv.gz", oldest_end, min(ts for _, _, ts in labels) if ranker else None)
        step(f"fitting the vectors of {len(items)} items to {len(rows)} events")
        return als_model(rows, item_ix, BASELINE_ALS if baseline else ALS.get(category, BASELINE_ALS), encoder)

    def tables_of(rows):
        step("counting what is bought together")
        bought = Counter(item_ix[i] for i in sold((u, i) for u, i, _ in rows))  # of the whole export: in a small shop a month is of few customers (D421)
        popular = np.array(sorted(bought, key=lambda i: (-bought[i], i))[:POPULAR_TOP], dtype=np.int64)
        return *cooc_table(sequences(rows, item_ix), n), popular

    if vectors_from:
        encoder = "onnx"
    oldest_end = max(ts for _, _, ts in train)
    if ranker:
        # The newest file teaches the ranker, on a model of the files before it: the newest with events before the cutoff.
        end = math.inf if cutoff_at is None else cutoff_at
        train, labels = (train + valid, test) if min(ts for _, _, ts in test) < end else (train, valid)
        labels = [r for r in labels if r[2] < end]
        if not labels:
            sys.exit(f"the ranker learns from the events after {data}/{category}.train.csv.gz, and --cutoff {cutoff_at} leaves none")
        if not max(ts for _, _, ts in train) < min(ts for _, _, ts in labels):
            sys.exit("the ranker learns from the newest file, so each of its events must come after those of the other files")
    elif cutoff_at is not None:
        train = used
    model = model_of(train)
    cutoff = max(ts for _, _, ts in train)
    if vectors_from:
        cutoff = max(cutoff, model[-1]["vectors"]["train_cutoff_ts"])

    rank = None
    stream = {"popular_window_ms": stream_days * fresh.DAY} if stream_days else None
    if stream and retention_days:
        stream["history_retention_ms"] = retention_days * fresh.DAY
    names = RANKER_FEATURES + (RECENCY_FEATURES + [PARTNER_SUM] * (PARTNERS > 0) if recency else [])
    own = again = partners = None
    weighed = {"partners": PARTNERS, "half_life_days": HALF_LIFE}
    retention = None  # that of a gateway serving the ranker, in ms (D081)
    if ranker_from:
        # Another bundle's ranker and stream window, checked against its manifest; its labels' events count as used.
        with open(f"{ranker_from}/manifest.json") as f:
            src = json.load(f)
        names, stream = [n for n in src.get("ranker_features") or [] if n != BOUGHT_AGAIN], src.get("stream")
        full = RANKER_FEATURES + RECENCY_FEATURES
        if (names not in (RANKER_FEATURES, full, full + [PARTNER_SUM] * (PARTNERS > 0)) or (names != RANKER_FEATURES and not stream)
                or sha256(f"{ranker_from}/ranker.onnx") != src["sha256"].get("ranker.onnx")):
            sys.exit(f"{ranker_from} has no ranker over {RANKER_FEATURES}, or those and {RECENCY_FEATURES} with a stream window, that matches its manifest")
        if (theirs := src.get("build", {}).get("vectors", {}).get("from")) != (ours := model[-1].get("vectors", {}).get("from")):
            sys.exit(f"the ranker of {ranker_from} learned on the vectors of {theirs or 'ALS'}, and these are of {ours or 'ALS'}; train one with --ranker")
        if src.get("build", {}).get("user_vector_length") != model[-1].get("user_vector_length"):
            sys.exit(f"the ranker of {ranker_from} learned on user vectors of another length, as those of recserve 0.3.0 and before; train one with --ranker")
        if PARTNER_SUM in names and (theirs := src["build"].get("partners")) != weighed:
            sys.exit(f"the ranker of {ranker_from} learned on a table of partners made with {theirs}, and this one is made with {weighed}; train one with --ranker")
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
    if ranker:
        # The ranker had to learn on vectors that had not seen its labels. The bundle is made of every event, so that an item
        # first sold since the oldest file has a vector too, but for an export's, which stay as they are (D145).
        older, train, cutoff = train, used, max(ts for _, _, ts in used)
    # The ranker's requests and the golden cases read both up to their own time.
    history = retained(train, item_ix, retention)
    if stream and (rank or ranker):
        state = fresh.State([r for r in events if r[2] <= cutoff], item_ix, retention)
    if ranker:
        step("training the ranker")
        if stream:
            def sources(ts):
                return streamed(state, ts, stream["popular_window_ms"], recency)
        else:
            counted = tables(*tables_of(older))

            def sources(ts):
                return counted
        lessons = {}
        if PARTNER_SUM in names:
            step("weighing which items go together")
            partners = partner_table(older, item_ix)
        queries = ranker_queries(model[0], sources, dict.fromkeys(u for u, _, _ in older), labels, item_ix, model[2], history, MOST, lessons,
                                 bought_again(older, item_ix), partners)  # neither of the orders that teach, in which a customer would buy again what they are asked about
        lessons, trees = list(lessons.values()), len(queries) >= LEAST if len(queries) >= FEW or vectors_from else None  # the weights of small shops were taught on ALS's vectors
        with ThreadPoolExecutor() as ex:
            scores = ex.submit(unseen_scores, lessons, len(names), trees)
            graph, ranker_stats = train_ranker(list(queries.values()), len(names), trees)
        rank, scores = graph.SerializeToString(), scores.result()
        ranker_stats["held_out"], own = recalls(lessons, scores), own_weights(lessons, scores, OWN_GENERAL[:-2][: len(names)] + OWN_GENERAL[-2:])
        if msg := check_ranker(session(rank), len(names)):
            sys.exit(f"ranker: {msg}")
        if not vectors_from:
            model = model_of(train)
    cooc_ids, cooc_counts, popular = tables_of(train)
    if own is not None and len(own) > len(names) - (PARTNER_SUM in names) + 2:  # not another bundle's from before D214
        again = bought_again(train, item_ix)
    if PARTNER_SUM in names:
        partners = partner_table(train, item_ix)
    vecs, enc, user_vector, max_len, about = model
    step("computing the cases that check the bundle where it is loaded, and writing it")
    golden_ts = cutoff + 1  # the golden cases read what the bundle used, just after the last event of it
    if rank and stream:
        w = stream["popular_window_ms"]
        stream_src = streamed(state, golden_ts, w, len(names) > len(RANKER_FEATURES))
        golden_counts = {"window_counts": state.counts(golden_ts, w), "recent_counts": state.counts(golden_ts, RECENT)}
    elif rank:
        stream_src = tables(cooc_ids, cooc_counts, popular)

    # The golden histories: the events of train of each user of test that a request at the cases' time reads, if they give a user vector.
    hists = {u: h for u in {u for u, _, _ in test} if (h := history(u, golden_ts)) and vecs[h[-max_len:]].any()}
    rng = np.random.default_rng(SEED)
    test_users = sorted(hists)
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
            golden_src = stream_src if partners is None else with_partners(stream_src, partners, *(lines := history(str(u), golden_ts, True)), golden_ts)
            ids, _, x = ranker_input(vecs, golden_src, hist, uv if np.any(uv) else None)
            if own is not None:  # the history's items after the candidates
                mine, own_x = own_input(vecs, golden_src, hist, uv if np.any(uv) else None, again)
                read = [] if partners is None else [golden_src.recency.partners[mine].astype(np.float32)]  # by the ranker alone
                ids, x = np.append(ids, mine), np.concatenate([x, np.column_stack([own_x[:, : len(names) - len(read)], *read])])
                case["own_scores"] = own_scores(own, own_x).tolist()
            case |= {"candidates": ids.tolist(), "features": x.tolist()}
            if stream:
                rows = [golden_src.row(i) for i in hist[::-1][:COOC_SEEDS]]
                case |= {"ts": golden_ts, "cooc_rows": [i.tolist() for i, _ in rows], "cooc_counts": [c.tolist() for _, c in rows],
                         "popular": golden_src.popular, **{k: v[ids].tolist() for k, v in golden_counts.items()},
                         "first_ts": [int(t) if t < golden_ts else None for t in state.first_ts[ids]]}
            if partners is not None:
                case["history_ts"] = lines[1]
        golden.append(case)

    os.makedirs(out, exist_ok=True)
    d = tempfile.mkdtemp(dir=out)
    with open(f"{d}/items.ids", "w") as f:
        f.writelines(i + "\n" for i in items)
    np.save(f"{d}/items.npy", vecs)
    np.save(f"{d}/cooc_ids.npy", cooc_ids)
    np.save(f"{d}/cooc_counts.npy", cooc_counts)
    np.save(f"{d}/popular.npy", popular)
    np.save(f"{d}/similar.npy", similar_table(train, item_ix))
    np.save(f"{d}/behind.npy", behind(learned_by(read_export(vectors_from)[0], train) if vectors_from else train, item_ix))
    if rank and stream and len(names) > len(RANKER_FEATURES):
        # item_age's first events from the data the bundle used, which a gateway's state may no longer hold (D081).
        np.save(f"{d}/first_ts.npy", state.first_ts)
    if own is not None:
        np.save(f"{d}/own.npy", own)
    if again is not None:
        np.save(f"{d}/again.npy", again)
    if partners is not None:
        np.save(f"{d}/partners.npy", partners)
    if os.path.exists(path := f"{data}/{category}.categories.json"):
        # Of each category the items that the most customers bought come first, which popular.npy says of POPULAR_TOP items alone (D308).
        bought = Counter(item_ix[i] for i in sold((u, i) for u, i, _ in used))
        with open(path) as f, open(f"{d}/categories.json", "w") as to:
            json.dump({name: sorted((item_ix[i] for i in its if i in item_ix), key=lambda i: (-bought[i], i)) for name, its in json.load(f).items()}, to)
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
    build = {"seed": SEED, **about, "cooc_window": COOC_WINDOW}
    if rank:
        build["ranker"] = ranker_stats
    if partners is not None:
        build["partners"] = weighed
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
        **({"ranker_features": names + [BOUGHT_AGAIN] * (again is not None)} if rank else {}),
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
        for line in [*ranker_worth(ranker_stats), own_worth(lessons, own)]:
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
    r.add_argument("--ranker", action="store_true", help="train and add a ranker")
    r.add_argument("--ranker-from", metavar="DIR", help="add the ranker of the bundle in DIR")
    p.add_argument("--cutoff", type=int, metavar="T", help="build from every event before T (ms), of any split; with --ranker, which otherwise builds from all of them, after the first of the valid split")
    p.add_argument("--stream", type=int, metavar="DAYS", help="with --ranker: a stream window of DAYS days, the ranker trained on the stream state")
    p.add_argument("--recency", action="store_true", help="with --stream: the ranker also takes the features of RECENCY_FEATURES")
    p.add_argument("--retention", type=int, metavar="DAYS", help="with --stream: the -history-retention, in days, of the gateways that serve the bundle")
    a = p.parse_args()
    if a.stream is not None and (not a.ranker or a.stream <= 0):
        p.error("--stream takes a number of days above 0, and --ranker")
    if a.recency and not a.stream:
        p.error("--recency needs --stream")
    if a.retention is not None and (not a.stream or a.retention < a.stream):
        p.error("--retention takes a number of days at least --stream's, which it needs")
    try:
        main(a.data, a.out, a.encoder, a.ranker, a.category, a.baseline, a.cutoff, a.ranker_from, a.stream, a.recency, a.dataset,
             a.retention, a.vectors_from)
    except OSError as e:
        if e.errno != errno.ENOSPC and "requested and" not in str(e):  # numpy's words for a part written, without a number
            raise
        sys.exit(f"the disk is full: the bundle does not fit into {a.out}. Make room, as by deleting old directories week-<time>, and build again "
                 "(docs/RUNNING.md, When the disk is full)")
