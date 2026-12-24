"""The stream state of internal/fresh in Python (docs/DECISIONS.md D059), for
training a ranker on its features (D060) and for the popularity reference.

Every read takes a request time ts and uses only events before it. An event
of user u on item i at time t is paired with the items of u's at most
PAIR_SPAN latest events before it, except those on i, in both items' rows, at
time t; a user's events at one time, as the lines of one order, are ordered by
event ID (event_id). With
a retention R, as a gateway with -history-retention R keeps it (D081), an
event pairs only with events at most R before it, and a co-occurrence row at
ts reads the pairs from ts - R.

usage: fresh.py DATA ITEMS_IDS OUT [--category C] [--days 1,3,7,14,30]

writes OUT/popularity_<d>d.npy, the rank of each valid event's item under the
popularity reference with a window of d days (every item ranked by its events
in [ts - d days, ts), ties to the lower internal ID, the history's items left
out, 0 for an item in the history), and prints each window's metrics and the
SHA-256 of its ranks, then the window selected by the registration's rule
(docs/registration/m8-freshness.md, 6.2). It reads the train and valid
splits only.
"""

import argparse
import csv
import functools
import gzip
import hashlib
import os
from collections import defaultdict

import numpy as np

PAIR_SPAN = 5
DAY = 86_400_000
NONE = np.iinfo(np.int64).max  # State.first_ts of an item without events


def event_id(user, item, ts):
    """history.EventID: the first 8 bytes, little-endian, of the SHA-256 of the
    three fields and the word "rating", each after its length as a
    little-endian uint32."""
    fields = [s.encode() for s in (user, item, str(ts), "rating")]
    return int.from_bytes(hashlib.sha256(b"".join(len(b).to_bytes(4, "little") + b for b in fields)).digest()[:8], "little")


def in_order(rows):
    """The events of rows, (user, item, ts), each once, in the order in which a gateway reads them, by user, time and event ID: the numbers
    of their users and items and their times, and the items that the numbers stand for."""
    users, items = {}, {}
    user = np.fromiter((users.setdefault(u, len(users)) for u, _, _ in rows), np.int64)
    item = np.fromiter((items.setdefault(i, len(items)) for _, i, _ in rows), np.int64)
    ts = np.fromiter((t for _, _, t in rows), np.int64)
    order = np.lexsort((item, ts, user))
    user, item, ts = user[order], item[order], ts[order]
    same = (user[1:] == user[:-1]) & (ts[1:] == ts[:-1])
    once = np.append(True, ~same | (item[1:] != item[:-1]))[: len(user)]
    user, item, ts, same = user[once], item[once], ts[once], same[once[1:]]
    # Only events of one user and time need their IDs, which take the longest.
    tied = np.flatnonzero(np.append(same, False)[: len(user)] | np.append(False, same)[: len(user)])
    users, items = list(users), list(items)
    ids = np.fromiter((event_id(users[u], items[i], t) for u, i, t in zip(*(x[tied].tolist() for x in (user, item, ts)))), np.uint64)
    item[tied] = item[tied][np.lexsort((ids, ts[tied], user[tied]))]
    return user, item, ts, items


def near(user, at, span):
    """Each event of at with each of the span events before it and after it of its user, as two arrays of places in user, the events'
    users one after another."""
    a, b = np.repeat(at, 2 * span), (at[:, None] + np.r_[-span:0, 1 : span + 1]).ravel()
    there = (b >= 0) & (b < len(user))
    a, b = a[there], b[there]
    its = user[a] == user[b]
    return a[its], b[its]


class State:
    """The state of rows (user, raw item, ts) in the internal IDs of item_ix,
    with a retention in ms, None for none. Rows, and previous items, that
    item_ix does not know are left out, as fresh.Events leaves them out; a
    row given twice is one event, as the history store keeps it."""

    def __init__(self, rows, item_ix, retention=None):
        self.n = len(item_ix) + 1
        self.retention = retention
        self.user, raw, self.ts, items = in_order(rows)
        self.item = np.array([item_ix.get(i, 0) for i in items], np.int64)[raw]  # 0 for one that item_ix does not know
        self.by_item = np.argsort(self.item, kind="stable")
        self.start = np.searchsorted(self.item[self.by_item], np.arange(self.n + 1))
        self.start[0] = self.start[1]
        self.first_ts = np.full(self.n, NONE, dtype=np.int64)  # each item's first event time
        np.minimum.at(self.first_ts, self.item, self.ts)
        self.first_ts[0] = NONE
        by_time = np.argsort(self.ts, kind="stable")
        by_time = by_time[self.item[by_time] > 0]
        self.ev_ts, self.ev_item, self.ev_user = self.ts[by_time], self.item[by_time], self.user[by_time]
        self.pairs = functools.cache(self.pairs)  # those of few items are read, each often

    def of(self, item):
        """The places of item's events."""
        return self.by_item[self.start[item] : self.start[item + 1]]

    def pairs(self, item):
        """item's pairs, None without one: their times, the distinct partners, and each pair's place among those."""
        a, b = near(self.user, self.of(item), PAIR_SPAN)
        ts, other = np.maximum(self.ts[a], self.ts[b]), self.item[b]
        kept = (other > 0) & (other != item)
        if self.retention is not None:
            kept &= abs(self.ts[a] - self.ts[b]) <= self.retention
        order = np.argsort(ts[kept], kind="stable")
        return (ts[kept][order], *np.unique(other[kept][order], return_inverse=True)) if len(order) else None

    def count(self, item, lo, hi):
        """item's events in [lo, hi)."""
        t = self.ts[self.of(item)]
        return int(((lo <= t) & (t < hi)).sum())

    def first(self, item, ts):
        """The time of item's first event before ts, None without one."""
        return int(self.first_ts[item]) if self.first_ts[item] < ts else None

    def counts(self, ts, w):
        """Every item's events in [ts - w, ts), by internal ID."""
        a, b = np.searchsorted(self.ev_ts, ts - w), np.searchsorted(self.ev_ts, ts)
        return np.bincount(self.ev_item[a:b], minlength=self.n)

    def popular(self, ts, w, n=100):
        """The at most n items with the most events in [ts - w, ts), at least
        one each, ties to the lower ID."""
        c = self.counts(ts, w)
        ids = np.flatnonzero(c)
        return ids[np.lexsort((ids, -c[ids]))[:n]].tolist()

    def best_sellers(self, ts, w, n=100):
        """The at most n items on which the most users have events in
        [ts - w, ts), ties to the lower ID."""
        a, b = np.searchsorted(self.ev_ts, ts - w), np.searchsorted(self.ev_ts, ts)
        once = np.unique(np.stack([self.ev_item[a:b], self.ev_user[a:b]]), axis=1)[0]
        ids, c = np.unique(once, return_counts=True)
        return ids[np.lexsort((ids, -c))[:n]].tolist()

    def partners(self, item, ts, n=50):
        """The at most n items paired with item most often before ts, and
        from ts less the retention, ties to the lower ID, and how often."""
        p = self.pairs(item)
        if p is None:
            return np.zeros((2, 0), np.int64)
        lo = 0 if self.retention is None else np.searchsorted(p[0], ts - self.retention)
        c = np.bincount(p[2][lo : np.searchsorted(p[0], ts)])
        at = np.flatnonzero(c)  # in the order of the IDs, as the partners are
        at = at[np.argsort(-c[at], kind="stable")[:n]]
        return p[1][at], c[at]

    def row(self, item, ts, n=50):
        """partners as a dict from each item to how often."""
        return dict(zip(*(x.tolist() for x in self.partners(item, ts, n))))


def popularity_rank(state, item, ts, w, history):
    """The rank, from 1, of item among all items by their events in
    [ts - w, ts), ties to the lower ID, the history's items left out; 0 for
    an item in the history."""
    if item in history:
        return 0
    c = state.counts(ts, w).astype(np.int64)
    c[0] = -1
    c[list(history)] = -1
    return int(1 + (c > c[item]).sum() + ((c == c[item]) & (np.arange(len(c)) < item)).sum())


def read_split(data, category, split):
    with gzip.open(f"{data}/{category}.{split}.csv.gz", "rt", newline="") as f:
        return [(r["user_id"], r["parent_asin"], int(r["timestamp"])) for r in csv.DictReader(f)]


def main(data, ids_path, out, category, days):
    with open(ids_path) as f:
        item_ix = {raw: n + 1 for n, raw in enumerate(f.read().split("\n")[:-1])}
    train, valid = read_split(data, category, "train"), read_split(data, category, "valid")
    state = State(train + valid, item_ix)
    seen = defaultdict(list)  # each user's (ts, internal ID), for histories
    for u, raw, ts in train + valid:
        seen[u].append((ts, item_ix[raw]))
    for evs in seen.values():
        evs.sort()
    os.makedirs(out, exist_ok=True)
    scores = []
    for d in days:
        ranks = np.zeros(len(valid), dtype=np.int64)
        for k, (u, raw, ts) in enumerate(valid):
            history = {i for t, i in seen[u] if t < ts}
            ranks[k] = popularity_rank(state, item_ix[raw], ts, d * DAY, history)
        path = f"{out}/popularity_{d}d.npy"
        np.save(path, ranks)
        hit = (ranks >= 1) & (ranks <= 10)
        r20 = ((ranks >= 1) & (ranks <= 20)).mean()
        ndcg = np.where(hit, 1 / np.log2(ranks + 1.0), 0).mean()
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        print(f"{d}d: recall@10 {hit.mean():.4f} recall@20 {r20:.4f} NDCG@10 {ndcg:.4f} sha256 {digest}")
        scores.append((d, hit.mean(), ndcg))
    print(f"selected: {select_window(scores)}d")


def select_window(scores):
    """The window of (days, recall@10, NDCG@10) with the highest recall@10
    to four decimals, then the highest NDCG@10, then the fewest days."""
    return min(scores, key=lambda s: (-round(s[1], 4), -s[2], s[0]))[0]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The popularity reference on the valid split.")
    p.add_argument("data")
    p.add_argument("items_ids")
    p.add_argument("out")
    p.add_argument("--category", default="Video_Games")
    p.add_argument("--days", default="1,3,7,14,30")
    a = p.parse_args()
    main(a.data, a.items_ids, a.out, a.category, [int(x) for x in a.days.split(",")])
