"""What a bundle's age costs the items it has a vector for and those it has
none for, and the check of the change that came of it (docs/DECISIONS.md,
D145 to D147).

usage: bundle_age.py make WORK --data DATA --shops DIR [--case NAME...] [--seed N...]
       bundle_age.py table WORK OUT --data DATA --shops DIR
       bundle_age.py confirm DATA WORK OUT --old TREE [--category C...] [--stop]

DATA holds the files of make data. DIR is tools/bundle of a worktree at
aeedcf5, whose shops.py downloads and cuts the orders of three shops; no line
at or after a shop's validation cut is kept. TREE is a worktree at a0093b9, the
commit before D140, with bin/gateway built in it, as here. WORK keeps what the
steps compute, none of which enters the repository, and the same command goes
on after a stop. OUT must not exist.

make replays in this process what a gateway's ranker reads. For each case and
each of its times T it builds what README.md's Your own data makes of the
events of the three years before T, and asks it for the requests of the 28
days from T, and of the later ones where the bundle is kept. The cases that
end in -D141 are D141's own: the files of make data as they are, whose items
include those first sold after the bundle was built. table counts what the
systems show. confirm runs the builder and the gateway of TREE and of here on
two categories, as README.md says, and applies the rule that D146 registered;
with --stop it ends before it counts anything.
"""

import argparse
import bisect
import contextlib
import csv
import json
import math
import os
import pathlib
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import a0
import fresh
import logistic
import own
import short_histories as sh
import split

import numpy as np

DAY, SPAN = fresh.DAY, 28 * fresh.DAY
EXPORT = 3 * 365 * DAY  # README.md: the events of the last two or three years
TEST = 1658002729837  # the start of the Amazon files' test split
AMAZON = ("Video_Games", "Musical_Instruments")
SHOPS = {"uci": ("2010-07-09", "2011-09-02"), "electronics": ("2020-04-11", "2020-08-29"), "cosmetics": ("2019-11-09", "2019-12-07")}
CASES = [*AMAZON, *SHOPS, *(f"{c}-D141" for c in AMAZON)]
V, C, P, N, L, H, S, A = range(8)  # the columns of the ranker's features


class Case(NamedTuple):
    rows: list  # every event, (user, item, time)
    starts: list  # the times at which a bundle is built
    basket: bool  # a request for each customer at a period's start, right for all they buy in it; or one for each event
    als: dict
    files: list | None = None  # the three files, where README.md's split does not make them
    retention: int | None = 365 * DAY
    kept: tuple = ()  # the bundles, by their place in starts, asked for every later period


def case(name, data, shops_dir, work):
    if name in AMAZON or name.endswith("-D141"):
        c = name.removesuffix("-D141")
        files = [build.read_split(data, s, c) for s in ("train", "valid", "test")]
        rows = sorted(set(sum(files, [])), key=lambda r: (r[2], r[0], r[1]))
        starts = list(range(TEST, rows[-1][2] + 1, SPAN))
        if name != c:
            return Case(rows, starts, False, build.ALS[c], files, None, (0,))
        return Case(rows, starts, False, build.BASELINE_ALS, kept=(0,))
    shops, _ = sh.load(shops_dir)
    first, last = map(shops.ms, SHOPS[name])
    if last + SPAN > shops.ms(shops.SHOPS[name].valid):
        sys.exit(f"{name} runs past the validation cut")
    rows = shops.inputs(sh.lines(shops, work, name), last + SPAN, 1)
    starts = list(range(first, last + 1, SPAN))
    return Case(rows, starts, True, build.BASELINE_ALS, kept=tuple(range(len(starts))))


class Reader:
    """A bundle's vectors with what a request at a time reads of them and of the state: build.ranker_input, without its work for each request on what stays."""

    def __init__(self, vecs, reg):
        self.vecs, self.m, self.v = vecs, build.fold_in_matrix(vecs, reg), vecs.astype(np.float64)
        self.norm, self.some = np.sqrt((self.v * self.v).sum(1)), np.any(vecs != 0, axis=1)

    def ask(self, src, hist):
        """The candidates, their features with the user vector as long as ALS makes it, and its length."""
        uv = build.fold_in(self.m, self.vecs, hist)
        cooc, pop, _ = build.source_scores(src, hist, len(self.vecs))
        ids, seen, dots = set(np.flatnonzero(cooc + pop).tolist()), set(hist), None
        length = float(np.linalg.norm(uv.astype(np.float64)))
        if length:
            dots = self.v @ uv.astype(np.float64)
            pool = np.where(self.some, dots, -np.inf)
            pool[list(seen)] = -np.inf
            top = np.argpartition(-pool, build.VECTOR_TOP + 50)[: build.VECTOR_TOP + 50] if len(pool) > build.VECTOR_TOP + 50 else np.arange(len(pool))
            top = top[np.isfinite(pool[top])]
            ids |= set(top[np.lexsort((top, -pool[top]))[: build.VECTOR_TOP]].tolist())
        ids = np.array(sorted(ids - seen - {0}), dtype=np.int64)
        score = dots[ids] if length else np.maximum(cooc, pop)[ids]
        ids = ids[np.lexsort((ids, -score))[: build.RANKER_ROWS]]
        x = np.zeros((len(ids), 8))
        if length:
            x[:, V] = dots[ids]
        x[:, C], x[:, P] = cooc[ids], pop[ids]
        x[:, N] = self.norm[ids]
        last = hist[-1]
        if self.norm[last]:
            ok = self.norm[ids] > 0
            x[ok, L] = (self.v[ids[ok]] @ self.v[last]) / (self.norm[ids[ok]] * self.norm[last])
        x[:, H] = np.log1p(len(hist))
        now = src.recency
        f = np.minimum(now.first[ids], now.ts)
        x[:, S], x[:, A] = np.log1p(now.counts[ids]), np.where(f < now.ts, np.log1p((now.ts - f) / DAY), 0)
        return ids, x.astype(np.float32), length


def histories(rows, ix, retention):
    """history(user, ts) as a gateway reads it: build.retained, but an item that the bundle does not know counts among the latest and is left out."""
    names = {i: i for _, i, _ in rows}
    raw = build.retained(rows, names, retention)
    return lambda u, ts: [ix[i] for i in raw(u, ts) if i in ix]


def taught(reader, state, train, valid, ix, retention):
    """build.ranker_queries: (features, labels, length of the user vector) of each request that teaches the ranker."""
    history = build.retained(train, ix, retention)
    known, relevant, first = {u for u, _, _ in train}, {}, {}
    for u, i, t in valid:
        relevant.setdefault(u, set()).add(ix[i])
        first[u] = min(t, first.get(u, t))
    out = []
    for u in sorted(u for u in relevant if u in known):
        h = history(u, first[u])
        src = build.streamed(state, first[u], sh.W, True)
        ids, x, length = reader.ask(src, h) if h else stranger(reader, src)
        y = np.isin(ids, list(relevant[u]))
        if y.any():
            out.append((x, y, length))
    return out


def stranger(reader, src):
    """A user whose history is older than the retention still teaches the ranker."""
    ids, _, x = build.ranker_input(reader.vecs, src, [], None)
    return ids, x, 0.


def fitted(asked, change):
    """the logistic ranker's fit, on the features as change makes them."""
    held = set(np.random.default_rng(build.SEED).choice(len(asked), size=int(len(asked) * logistic.RANKER["held_out_share"]), replace=False).tolist())
    return logistic.fit_ranker([(change(x, length), y) for k, (x, y, length) in enumerate(asked) if k not in held])


def unit(x, length):
    x = x.copy()
    x[:, V] /= np.where(length, length, 1)
    return x


def requests(c, start, end):
    """(user, time, the items that are right) of the period [start, end)."""
    if not c.basket:
        return [(u, t, {i}) for u, i, t in c.rows if start <= t < end]
    had, new = set(), {}
    for u, i, t in c.rows:
        if t < start:
            had.add((u, i))
        elif t < end:
            new.setdefault(u, set()).add(i)
    return [(u, start, {i for i in items if (u, i) not in had}) for u, items in sorted(new.items())]


def built(a):
    """Writes what the requests of a case ask of the bundle built at one of its times, with the vectors of the oldest file, as build.py's, and what teaches its ranker."""
    name, at, seed, data, shops_dir, work, which = a
    out = work / name / str(seed) / f"{at}.{which}.npz"
    if out.exists():
        return
    began = time.time()
    build.SEED = seed
    c = case(name, data, shops_dir, work)
    T = c.starts[at]
    if c.files:
        train, valid, test = c.files
        rows = c.rows
    else:
        rows = [r for r in c.rows if r[2] >= T - EXPORT]
        known = [r for r in rows if r[2] < T]
        first, second = split.cuts([t for _, _, t in known])
        train, valid, test = known[:first], known[first:second], known[second:]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in train + valid + test}), 1)}
    reader = Reader(build.als_vectors({"80": train, "90": train + valid, "100": train + valid + test}[which], ix, c.als), c.als["regularization"])
    arrays = {"has": reader.some, "about": np.array([T, max(t for _, _, t in train)])}
    if which == "80":
        asked = taught(reader, fresh.State(train + valid, ix, c.retention), train, valid, ix, c.retention)
        arrays |= {"tx": np.concatenate([x for x, _, _ in asked]), "ty": np.concatenate([y for _, y, _ in asked]), "tn": np.array([len(y) for _, y, _ in asked]), "tlength": np.array([l for *_, l in asked])}
        mmr = [(change, *fitted(asked, change)) for change in (lambda x, length: x, unit)]
    state, history = fresh.State(rows, ix, c.retention), histories(rows, ix, c.retention)
    ends, first_sold = [*c.starts[1:], c.starts[-1] + SPAN], {i: t for _, i, t in reversed(c.rows)}  # rows are in time order
    rec = {k: [] for k in ("n", "x", "ids", "right", "length", "lists", "user", "period", "wanted", "sold")}
    for j in range(at, len(c.starts) if at in c.kept else at + 1):
        src_at = None
        for u, ts, right in requests(c, c.starts[j], ends[j]):
            h = history(u, ts)
            if not h:  # a stranger, who gets the same best sellers from every system
                continue
            if ts != src_at:
                src, src_at = build.streamed(state, ts, sh.W, True), ts
            want = {ix[i] for i in right if i in ix}
            ids, x, length = reader.ask(src, h)
            rec["n"].append(len(ids))
            rec["x"].append(x)
            rec["ids"].append(ids.astype(np.int32))
            rec["right"].append(np.isin(ids, list(want)))
            rec["length"].append(length)
            if which == "80":  # the lists of the rerank, which reads the vectors
                rec["lists"].append(np.stack([np.pad(a0.mmr(reader.vecs, ids, change(x, length).astype(np.float64) @ w + b, sh.K, a0.MMR_LAMBDA), (0, sh.K))[: sh.K] for change, w, b in mmr]).astype(np.int32))
            for k, v in (("user", u), ("period", j), ("wanted", len(right)), ("sold", sum(i in ix and first_sold[i] < T for i in right))):
                rec[k].append(v)
    out.parent.mkdir(parents=True, exist_ok=True)
    arrays |= {k: np.concatenate(v) if k in ("x", "ids", "right") and v else np.array(v) for k, v in rec.items()}
    with open(out.with_suffix(".new"), "wb") as f:
        np.savez(f, **arrays)
    out.with_suffix(".new").rename(out)
    print(name, seed, at, which, f"{len(rec['n'])} requests, {time.time() - began:.0f} s", flush=True)


def make(a):
    todo = [(name, at, seed, a.data, a.shops, a.work, which) for seed in a.seed for name in a.case for which in ("80", "90", "100")
            if which != "100" or not name.endswith("-D141")  # whose newest file is the test period
            for at in range(1 if name.endswith("-D141") else len(case(name, a.data, a.shops, a.work).starts))]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(built, todo))


# What the systems show


def own_weights(change):
    """The features with those of an item without a vector once more, so that one fit gives such items weights of their own."""
    def twice(x, length):
        x = change(x, length)
        without = (x[:, N] == 0)[:, None]
        return np.column_stack([x, without, x * without])
    return twice


def as_is(x, length):
    return x


# Each system's features and the files whose events its vectors are of, in percent of the export; the first two are the rerank's lists.
SYSTEMS = {
    "before D140": 0, "length 1 alone": 1, "no rerank alone": (as_is, "80"), "both, D140": (unit, "80"),
    "no rerank, own weights": (own_weights(as_is), "80"), "D140, own weights": (own_weights(unit), "80"),
    "D140, vectors of 90%": (unit, "90"), "D140, vectors of 90%, own weights": (own_weights(unit), "90"),
    "no rerank, vectors of 100%": (as_is, "100"), "D140, vectors of 100%": (unit, "100"),
}
CHOSEN = "D140, vectors of 100%"
# D146: what is told apart of a kept bundle, the first EARLY days and those after, and the least that an interval's lower end may be.
EARLY = 168
MARGINS = {"built anew": -0.04, "kept, the first 168 days": -0.05, "kept, after them": -0.08}
TESTS = 43.2 + 42.6, 99.5 + 70.9  # thousand events in the test files of the two categories read and of D146's two, by the page D146 names


def best(scores, ids, sizes):
    """The rows of each request's ten best candidates, ties to the lower ID, -1 for a place left empty."""
    out, at = np.full((len(sizes), sh.K), -1), 0
    for r, n in enumerate(sizes):
        s, i = scores[at : at + n], ids[at : at + n]
        c = np.flatnonzero(s >= np.partition(s, n - sh.K)[n - sh.K]) if n > sh.K else np.arange(n)
        top = c[np.lexsort((i[c], -s[c]))[: sh.K]]
        out[r, : len(top)] = top + at
        at += n
    return out


def scored(path):
    """The right items with a vector in the oldest file's model and those without, of each request and system, of one of make's files."""
    at, _, _ = path.name.split(".")
    out = path.with_name(f"{at}.right.npz")
    if out.exists():
        return
    build.SEED = int(path.parent.name)
    of = {which: dict(np.load(f)) for which in ("80", "90", "100") if (f := path.with_name(f"{at}.{which}.npz")).exists()}
    d, right, fits = of["80"], {}, {}
    n, has, ends = len(d["n"]), d["has"], np.concatenate([[0], np.cumsum(d["n"])])
    taught_ = [(d["tx"][a:b], d["ty"][a:b], length) for a, b, length in zip(*(np.concatenate([[0], np.cumsum(d["tn"])])[k:] for k in (0, 1)), d["tlength"])]
    for name, how in SYSTEMS.items():
        r = right[name] = np.zeros((n, 2), np.int16)
        if isinstance(how, int):
            for q in range(n):
                rows = slice(ends[q], ends[q + 1])
                got = np.intersect1d(d["ids"][rows][d["right"][rows]], d["lists"][q, how])
                r[q] = has[got].sum(), (~has[got]).sum()
            continue
        change, which = how
        if which not in of:
            del right[name]
            continue
        w, _ = fits.setdefault(name, fitted(taught_, change))
        e = of[which]
        to = np.concatenate([[0], np.cumsum(e["n"])])
        for a in range(0, n, 4000):  # in parts, for the memory
            b = min(n, a + 4000)
            rows, sizes = slice(to[a], to[b]), e["n"][a:b]
            top = best(change(e["x"][rows].astype(np.float64), np.repeat(e["length"][a:b], sizes)) @ w, e["ids"][rows], sizes)
            got, old = e["right"][rows][top] & (top >= 0), has[e["ids"][rows][top]]
            r[a:b] = np.stack([(got & old).sum(1), (got & ~old).sum(1)], 1)
    np.savez(out, systems=list(right), right=np.stack(list(right.values()), 1), **{k: d[k] for k in ("user", "period", "wanted", "sold")})


def orders_before(c, users, periods):
    """How many orders each customer had at the start of the period."""
    times = {}
    for u, _, t in c.rows:
        times.setdefault(u, set()).add(t)
    times = {u: sorted(t) for u, t in times.items()}
    return np.array([bisect.bisect_left(times[u], c.starts[j]) for u, j in zip(users.tolist(), periods.tolist())])


AGES = {"built anew": None, "kept, day 0 to 28": (0, 0), "28 to 84": (1, 2), "84 to 168": (3, 5), "168 on": (6, 99)}


def gathered(work, name):
    """The mean over the seeds of a case's right items: (systems, right items, customer, period, age in periods, the rest), and whether a row is of the bundle built for its period."""
    seeds = sorted(p for p in (work / name).iterdir() if p.is_dir())
    parts = []
    for path in sorted(seeds[0].glob("*.right.npz"), key=lambda p: int(p.name.split(".")[0])):
        of = [np.load(s / path.name) for s in seeds]
        parts.append((int(path.name.split(".")[0]), np.mean([d["right"] for d in of], 0), of[0]))
    systems = parts[0][2]["systems"].tolist()
    at = np.concatenate([np.full(len(r), k) for k, r, _ in parts])
    right, d = np.concatenate([r for _, r, _ in parts]), {k: np.concatenate([d[k] for *_, d in parts]) for k in ("user", "period", "wanted", "sold")}
    return len(seeds), systems, right, d | {"age": d["period"] - at, "bundle": at}


def change_of(a, b, users):
    """b over a less 1, with its 95% interval over the customers."""
    drawn = sh.resampled([a, b], users)
    return b.sum() / a.sum() - 1, *np.percentile((drawn[:, 1] - drawn[:, 0]) / a.mean(), [2.5, 97.5])


def table(work, out, data, shops_dir):
    names = [n for n in CASES if (work / n).exists()]
    with ProcessPoolExecutor(2) as ex:
        list(ex.map(scored, [p for n in names for p in sorted((work / n).glob("*/*.80.npz"))]))
    text = ["# What a bundle's age costs, and what was tried", "",
            f"`bundle_age.py table` at {sh.head()}, from the replays of `make`. Right items per 100 requests: those with a vector in ALS's model of the oldest file + those without one, so first sold after it. "
            "A request at Amazon is an event whose customer had one in the 365 days before, right if its item is among the ten. At a shop it is a customer who buys in 28 days, asked for at their start, "
            "right for each item bought in them and never before. A mean over ALS's seeds."]
    changes = ["", "## The changes against before D140, with 95% intervals over the customers", "",
               "| case | bundle | requests | no rerank alone | both, D140 | " + CHOSEN + " |", "|---|---|---:|---|---|---|"]
    for name in names:
        seeds, systems, right, d = gathered(work, name)
        c = case(name, data, shops_dir, work)
        kept = np.isin(d["bundle"], c.kept)
        groups = {what: (d["age"] == 0 if span is None else kept & (d["age"] >= span[0]) & (d["age"] <= span[1])) for what, span in AGES.items()}
        if name.endswith("-D141"):
            del groups["built anew"]
        if c.basket:
            orders = orders_before(c, d["user"], d["period"])
            groups |= {f"{what}, {how}": k & (orders == 1 if what == "one order" else orders > 1) for what in ("one order", "several orders")
                       for how, k in (("anew", d["age"] == 0), ("kept from day 28", kept & (d["age"] > 0)))}
        groups = {what: k for what, k in groups.items() if k.any()}
        behind = [(T - end) / DAY for T, end in (np.load(p)["about"][:2].tolist() for p in (work / name / "1").glob("*.80.npz"))]
        text += ["", f"## {name}, {seeds} seed{'s' if seeds > 1 else ''}", "",
                 f"The oldest file ends {np.median(behind):.0f} days before the build at the median of {len(behind)} bundle{'s' if len(behind) > 1 else ''}, {min(behind):.0f} to {max(behind):.0f}.", "", "| | " + " | ".join(groups) + " |", "|---|" + "---:|" * len(groups),
                 "| requests | " + " | ".join(f"{k.sum():,}" for k in groups.values()) + " |",
                 "| wanted items that nobody had bought before the build | " + " | ".join(f"{1 - d['sold'][k].sum() / d['wanted'][k].sum():.0%}" for k in groups.values()) + " |"]
        for j, system in enumerate(systems):
            text.append(f"| {system} | " + " | ".join("{:.2f} + {:.2f}".format(*(right[k, j].sum(0) / k.sum() * 100)) for k in groups.values()) + " |")
        total = right.sum(2)
        for what, k in (("built anew", d["age"] == 0), ("kept", kept)):
            if what == "built anew" and name.endswith("-D141"):
                continue
            cells = ["{:+.1%} ({:+.1%} to {:+.1%})".format(*change_of(total[k, 0], total[k, systems.index(s)], d["user"][k])) if s in systems else ""
                     for s in ("no rerank alone", "both, D140", CHOSEN)]
            changes.append(f"| {name} | {what} | {k.sum():,} | " + " | ".join(cells) + " |")
    sh.write(out, text + changes + widths(work))


def widths(work):
    """How wide D146's intervals will be, from those of the same change on the two Amazon categories that were read, and how often a change that costs nothing passes each part of its rule."""
    parts = [gathered(work, name) for name in AMAZON]
    a, b = (np.concatenate([right[:, systems.index(s)] for _, systems, right, _ in parts]) for s in ("before D140", CHOSEN))
    users, age, bundle, period = (np.concatenate([d[k] for *_, d in parts]) for k in ("user", "age", "bundle", "period"))
    c = np.repeat(AMAZON, [len(d["user"]) for *_, d in parts])
    users, anew, kept = np.char.add(c, users), age == 0, bundle == 0
    rows = [("built anew, both categories", anew, slice(None), MARGINS["built anew"]), *((f"built anew, one category: {name}", anew & (c == name), slice(None), None) for name in AMAZON),
            ("built anew, items first sold since the oldest file", anew, slice(1, 2), None),
            ("kept, the first 168 days", kept & (period < EARLY / 28), slice(None), MARGINS["kept, the first 168 days"]), ("kept, after them", kept & (period >= EARLY / 28), slice(None), MARGINS["kept, after them"])]
    text = ["", "## How wide the intervals of D146 will be", "",
            f"The half-width of the change of `{CHOSEN}` on Video_Games and Musical_Instruments, and that times the root of {TESTS[0]:.1f} / {TESTS[1]:.1f}, the events of the test files in thousands. "
            "The last column is how often a change that costs nothing passes that part of the rule, if the estimate is normal with that width.", "",
            "| part | here | expected | the rule | passes |", "|---|---:|---:|---|---:|"]
    for what, k, items, margin in rows:
        _, low, high = change_of(a[k][:, items].sum(1), b[k][:, items].sum(1), users[k])
        here = (high - low) / 2
        then = here * (TESTS[0] / TESTS[1]) ** 0.5
        # The interval is the estimate plus and less 1.96 standard errors: its lower end must lie above the margin, or its upper end not below 0.
        z = 1.96 * (-margin / then - 1) if margin else 1.96
        text.append(f"| {what} | {here:.1%} | {then:.1%} | {f'lower end above {margin:.0%}' if margin else 'upper end not below 0'} | {(1 + math.erf(z / 2 ** 0.5)) / 2:.0%} |")
    return text


# The confirmation of D146


CATEGORIES, SEEDS = ("Baby_Products", "Industrial_and_Scientific"), (1, 2, 3)


def replayed(tree, work, version, files, events, asked):
    """The ten items that the gateway of tree answers each of the events that asked marks, at its time and before the gateway gets it, as a shop's requests and orders come."""
    out = []
    with own.gateway(work, version, files, (sh.free_port(), sh.free_port()), (), tree / "bin/gateway") as c:
        for (u, i, ts), ask in zip(events, asked):
            if ask:
                out.append([x["id"] for x in own.ask(c, version, "/v1/recommend", user_id=u, k=sh.K, ts=ts)])
            c.request("POST", "/v1/events", json.dumps({"events": [{"user_id": u, "item_id": i, "ts": ts, "kind": "rating"}]}))
            r = c.getresponse()
            if (body := r.read()) and r.status >= 300:
                sys.exit(f"/v1/events: {r.status} {body}")
    return out


def of_category(data, c):
    """The category's events in time order, the times of its bundles, and for each event from the first of them on whether its customer had one in the 365 days before."""
    rows = sorted({r for s in ("train", "valid", "test") for r in build.read_split(data, s, c)}, key=lambda r: (r[2], r[0], r[1]))
    start, latest, had = min(t for _, _, t in build.read_split(data, "test", c)), {}, []
    before = {}
    for u, _, t in rows:
        if latest.get(u, (0,))[-1] != t:  # events of one moment do not see each other
            before[u], latest[u] = latest.get(u, (0,))[-1], (t,)
        had.append(before[u] >= t - 365 * DAY)
    first = next(k for k, r in enumerate(rows) if r[2] >= start)
    return rows, first, list(range(start, rows[-1][2] + 1, SPAN)), np.array(had[first:])


def split_of(at, rows, T):
    """The directory in at of the three files that split.py makes of the events of the three years before T, which is there only once they are whole."""
    if not (at / "split").exists():
        at.mkdir(parents=True, exist_ok=True)
        with open(at / "orders.csv", "w", newline="") as f:
            csv.writer(f).writerows([["customer_id", "item_id", "timestamp"], *(r for r in rows if T - EXPORT <= r[2] < T)])
        shutil.rmtree(at / "split.new", ignore_errors=True)
        with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
            split.main([str(at / "orders.csv"), str(at / "split.new"), "--category", "Shop"])
        (at / "split.new").rename(at / "split")
    return at / "split"


def exports(work, c, rows, starts):
    """The three files of README.md's split for each bundle."""
    return [split_of(work / c / f"{k}", rows, T) for k, T in enumerate(starts)]


def confirm(data, work, categories, old):
    """Asks the gateways, and returns what compared needs beside their answers. Bundle 0 of each tree and seed is kept to the end, and is the one built anew for the first 28 days; the others serve 28 days each."""
    jobs, about = [], {}
    for c in categories:
        rows, first, starts, had = of_category(data, c)
        files, events = exports(work, c, rows, starts), rows[first:]
        times = np.array([t for _, _, t in events])
        about[c] = events, starts, had, files, times
        jobs += [(c, name, tree, seed, k) for k in range(len(starts)) for seed in SEEDS for name, tree in (("old", old), ("new", sh.ROOT))]

    def run(job):
        c, name, tree, seed, k = job
        events, starts, had, files, times = about[c]
        path = work / c / f"{name}-{seed}-{k}.json"
        if not path.exists():
            here = slice(np.searchsorted(times, starts[k]), len(times) if k in (0, len(starts) - 1) else np.searchsorted(times, starts[k + 1]))
            with tempfile.TemporaryDirectory(dir=work) as d:
                at = pathlib.Path(d)
                version = sh.bundle(tree, files[k], at / "bundle", "Shop", seed, **sh.SHOP)
                got = replayed(tree, at, version, own.preloads(files[k]), events[here], had[here])
            path.with_suffix(".new").write_text(json.dumps(got))
            path.with_suffix(".new").rename(path)
            print(path.parent.name, path.name, version, flush=True)
        return path
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(run, jobs))
    return about


def compared(work, out, old, categories, about, title, rule):
    """Writes the tables of the answers and what rule says of them, given {what: {group: the interval's ends}}: a line and whether it holds, for each of its parts, or None where the data confirm nothing."""
    parts = {what: [] for what in ("built anew", "kept")}
    for c in categories:
        events, starts, had, files, times = about[c]
        asked = [e for e, h in zip(events, had) if h]
        t = times[had]
        period = np.searchsorted(starts, t, side="right") - 1
        lines, seen = {}, []
        for r in build.read_split(files[0], "train", "Shop") + build.read_split(files[0], "valid", "Shop") + build.read_split(files[0], "test", "Shop"):
            lines.setdefault(r[0], []).append(r[2])
        for u, _, ts in events:
            seen.append(sum(ts - 365 * DAY <= x < ts for x in lines.get(u, ())))
            lines.setdefault(u, []).append(ts)
        seen = np.array(seen)[had]
        held = [[{i for _, i, _ in build.read_split(f, s, "Shop")} for s in ("train", "valid", "test")] for f in files]
        for what in parts:
            hits = {}
            for name in ("old", "new"):
                by_seed = []
                for seed in SEEDS:
                    got = json.loads((work / c / f"{name}-{seed}-0.json").read_text())
                    if what == "built anew":
                        got = got[: int((period == 0).sum())] + [a for k in range(1, len(starts)) for a in json.loads((work / c / f"{name}-{seed}-{k}.json").read_text())]
                    by_seed.append([i in top for (_, i, _), top in zip(asked, got, strict=True)])
                hits[name] = np.mean(by_seed, 0)
            of = period if what == "built anew" else np.zeros_like(period)
            kind = np.array([0 if i in held[k][0] else 1 if i in held[k][1] or i in held[k][2] else 2 for (_, i, _), k in zip(asked, of)])
            parts[what].append((hits["old"], hits["new"], np.array([f"{c} {u}" for u, _, _ in asked]), np.full(len(asked), c), kind, seen, (t - starts[0]) / DAY))
    text, intervals = [], {}
    for what, some in parts.items():
        a, b, users, category, kind, seen, day = map(np.concatenate, zip(*some))
        groups = {"both categories": np.ones(len(a), bool), **{c: category == c for c in categories}}
        if what == "kept":
            groups |= {"both, the first 168 days": day < EARLY, "both, after them": day >= EARLY}
        groups |= {"items first sold before the middle file": kind == 0, "items first sold since the oldest file": kind == 1, "items that the bundle does not hold": kind == 2,
                   **{f"{lo} line in the history" if lo == hi else f"{lo} to {hi} lines" if hi < 500 else f"{lo} lines or more": (seen >= lo) & (seen <= hi) for lo, hi in ((1, 1), (2, 5), (6, 20), (21, 10**9))},
                   **{f"day {lo} to {hi}": (day >= lo) & (day < hi) for lo, hi in ((0, 28), (28, 84), (84, 168), (168, 336), (336, 500))}}
        text += ["", f"## A bundle {what}" + (" every 28 days" if what == "built anew" else " from the first day on"), "", "| requests | number | customers | before | after | change | 95% |", "|---|---:|---:|---:|---:|---:|---|"]
        ends = {}
        for g, k in groups.items():
            if not k.any() or not a[k].any():
                if k.any():
                    text.append(f"| {g} | {k.sum():,} | {len(set(users[k])):,} | {a[k].mean():.4f} | {b[k].mean():.4f} | | |")
                continue
            share, low, high = change_of(a[k], b[k], users[k])
            ends[g] = low, high
            text.append(f"| {g} | {k.sum():,} | {len(set(users[k])):,} | {a[k].mean():.4f} | {b[k].mean():.4f} | {share:+.1%} | {low:+.1%} to {high:+.1%} |")
        intervals[what] = ends
    judged, new = rule(intervals)
    sh.write(out, [f"# {title} on {' and '.join(categories)}", "", *([] if new else ["A rehearsal of the program on data that had a part in the choice of the change, so it confirms nothing.", ""]),
                   f"`{pathlib.Path(sys.argv[0]).name} confirm` at {sh.head()} against {sh.head(old)}. A request for each event from the first of the test file on whose customer had one in the 365 days before, "
                   f"k = {sh.K}, at its time; then the gateway gets the event. Right if its item is among the ten. A mean over ALS's seeds {', '.join(map(str, SEEDS))}, 95% intervals over {sh.RESAMPLES:,} draws of the customers, seed {sh.SEED}.",
                   *text, "", "## The rule", "", *(f"- {'holds' if ok else '**does not hold**'}: {what}" for what, ok in judged), *(["", f"The change is {'confirmed' if all(ok for _, ok in judged) else 'not confirmed'}."] if new else [])])


def d146(categories):
    """The rule of D146: whether each part holds, and whether these are its categories."""
    def rule(ends):
        anew, kept = ends["built anew"], ends["kept"]
        return [(f"built anew, both categories: the interval lies above {MARGINS['built anew']:.0%}", anew["both categories"][0] > MARGINS["built anew"]),
                *((f"built anew, {g}: the interval does not lie wholly below 0", anew[g][1] >= 0) for g in (*categories, "items first sold since the oldest file")),
                *((f"{m}: the interval lies above {MARGINS[m]:.0%}", kept[g][0] > MARGINS[m]) for g, m in (("both, the first 168 days", "kept, the first 168 days"), ("both, after them", "kept, after them")))
                ], tuple(categories) == CATEGORIES
    return rule


def make(a):
    todo = [(name, at, seed, a.data, a.shops, a.work, which) for seed in a.seed for name in a.case for which in ("80", "90", "100")
            if which != "100" or not name.endswith("-D141")  # whose newest file is the test period
            for at in range(1 if name.endswith("-D141") else len(case(name, a.data, a.shops, a.work).starts))]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(built, todo))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What a bundle's age costs, and the check of the change that came of it (D145 to D147).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("make", "table"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step == "table":
            s.add_argument("out", type=pathlib.Path)
        else:
            s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
            s.add_argument("--seed", nargs="+", type=int, default=[1, 2, 3])
        s.add_argument("--data", type=pathlib.Path, required=True)
        s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
    s = sub.add_parser("confirm")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--category", nargs="+", default=list(CATEGORIES))
    s.add_argument("--stop", action="store_true", help="ask for every answer and count nothing")
    a = p.parse_args()
    if a.step != "make" and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "make":
        make(a)
    elif a.step == "table":
        table(a.work, a.out, a.data, a.shops.resolve())
    else:
        a.work.mkdir(parents=True, exist_ok=True)
        about = confirm(a.data.resolve(), a.work, a.category, a.old.resolve())
        if not a.stop:
            compared(a.work, a.out, a.old.resolve(), a.category, about, "The change of D146", d146(a.category))
