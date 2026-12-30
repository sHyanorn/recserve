"""What the length of a user vector and the rerank for diversity cost
customers, above all those with one order (docs/DECISIONS.md, D140 to D142).

usage: short_histories.py periods WORK OUT --old TREE --shops DIR [--shop NAME...]
       short_histories.py cause WORK OUT --shops DIR
       short_histories.py sequence WORK OUT --shops DIR --export DIR
       short_histories.py amazon DATA WORK OUT --old TREE [--stop]

TREE is a worktree of this repository at a0093b9, the commit before D140, with
bin/gateway built in it, as here. DIR is tools/bundle of a worktree at aeedcf5,
whose shops.py downloads and cuts the orders of three shops. WORK keeps the
inputs, the bundles' answers and the replays, and none of it enters the
repository; the same command goes on after a stop. OUT must not exist.

periods asks a gateway for each customer who buys in an earlier period of a
shop, at its start, and counts the right items of ten: bought in its 28 days
and never before. It crosses the builder and the gateway of TREE and of here,
so each half of D140 stands alone too. No line at or after the validation cut
of shops.py is kept. cause replays the requests of the periods D in this
process, the same lists as the gateway of TREE, and changes one thing at a
time. sequence serves an export of seqrec-lab for the period of SEQUENCE with
its user vectors as they are and at length 1. amazon is the confirmation that
D141 registered; with --stop it ends before it counts anything.
"""

import argparse
import contextlib
import csv
import gzip
import http.client
import json
import os
import pathlib
import pickle
import signal
import socket
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import a0
import fresh
import logistic
import own
import split

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
K, RESAMPLES, SEED = 10, 10_000, 42
ALS = build.BASELINE_ALS
SHOP = dict(stream_days=14, recency=True, retention_days=365)  # README.md's command for a shop
R, W = SHOP["retention_days"] * fresh.DAY, SHOP["stream_days"] * fresh.DAY
# D found the cause, T tried the change and F was read once, after it. Chosen by the number of customers with one order alone.
PERIODS = {
    "uci": {"D": ["2011-09-02", "2011-07-08", "2011-05-13", "2011-03-18", "2010-11-26", "2010-10-01"],
            "T": ["2011-08-05", "2011-06-10", "2011-04-15", "2010-10-29", "2010-08-06"],
            "F": ["2010-09-03", "2010-07-09", "2011-02-18", "2011-01-21"]},
    "electronics": {"D": ["2020-08-29"], "T": ["2020-07-04"], "F": ["2020-08-01"]},
    "cosmetics": {"D": ["2019-12-07"], "F": ["2019-11-09"]},
}
SEQUENCE = "2010-10-29"  # of uci's T, that with the most customers with one order
GROUPS = {1: "one order", 2: "several orders"}


# Bundles and answers

BUILDER = """
import json, sys
a = json.loads(sys.argv[1])
sys.path.insert(0, a["tools"])
import build
build.SEED = a["seed"]
for name, value in a["set"].items():
    getattr(build, name)  # one that this builder lacks ends the run, so that no side is built as another
    setattr(build, name, value)
if a["raw"]:
    build.unit, build.unit_encoder = (lambda u: u), (lambda encoder: encoder)
build.main(a["data"], a["out"], "onnx", True, a["category"], **a["more"])
"""


def bundle(tree, data, out, category, seed=1, raw=False, sets={}, **more):
    """The version of the bundle that the builder of tree makes of the three files in data; raw leaves the user vectors as long as they are, and sets gives constants of build.py other values. What the builder said is in out's said.txt."""
    a = {"tools": str(tree / "tools/bundle"), "data": str(data), "out": str(out), "category": category, "seed": seed, "raw": raw, "set": sets, "more": more}
    done = subprocess.run(own.tied([sys.executable, "-c", BUILDER, json.dumps(a)]), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if done.returncode == -signal.SIGKILL:
        raise own.Killed(f"the builder: {a}")
    if done.returncode:
        sys.exit(f"{a}: {done.stderr}")
    pathlib.Path(out, "said.new").write_text(done.stderr)
    pathlib.Path(out, "said.new").rename(pathlib.Path(out, "said.txt"))
    return done.stdout.split()[-1]


def answers(tree, work, version, files, asked, flags=()):
    """The items that the gateway of tree answers with the bundle for asked, (customer, time) each, in full or the run ends."""
    def part(c, some):
        c = http.client.HTTPConnection(c.host, c.port)
        return [[i["id"] for i in own.ask(c, version, "/v1/recommend", user_id=u or "nobody has this ID", k=K, ts=ts)] for u, ts in some]
    n = os.cpu_count()
    with own.gateway(work, version, files, (free_port(), free_port()), flags, tree / "bin/gateway") as c, ThreadPoolExecutor(n) as ex:
        parts = list(ex.map(lambda j: part(c, asked[j::n]), range(n)))
    out = [None] * len(asked)
    for j, p in enumerate(parts):
        out[j::n] = p
    return out


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# Intervals


def resampled(columns, customers):
    """The means of the columns, one value a request, over RESAMPLES draws of
    as many customers with replacement, each with all of their requests."""
    _, at = np.unique(customers, return_inverse=True)
    m = np.zeros((at.max() + 1, len(columns) + 1))
    np.add.at(m, at, np.stack([*columns, np.ones(len(customers))], 1))
    rng = np.random.default_rng(SEED)
    drawn = np.array([m[rng.integers(0, len(m), len(m))].sum(0) for _ in range(RESAMPLES)])
    return drawn[:, :-1] / drawn[:, -1:]


def ends_of_change(before, after):
    """The 95% interval of after over before less 1 from the means that
    resampled draws of both. Each draw has a before of its own: with that of
    the whole sample in its place a large change gets too narrow an interval
    (D267)."""
    return np.percentile(after / before - 1, [2.5, 97.5], axis=0)


def table(columns, customers, first="system"):
    """A row for each of columns, {name: right items of each request}: the
    mean and that less the first one's, each with its 95% interval."""
    names = list(columns)
    drawn = resampled(list(columns.values()), customers)
    out = [f"| {first} | right of {K} | 95% | less the first | 95% |", "|---|---:|---|---:|---|"]
    for j, name in enumerate(names):
        a, b = np.percentile(drawn[:, j], [2.5, 97.5]), np.percentile(drawn[:, j] - drawn[:, 0], [2.5, 97.5])
        mean = columns[name].mean()
        less = f"{mean - columns[names[0]].mean():+.4f} | {b[0]:+.4f} to {b[1]:+.4f}" if j else " | "
        out.append(f"| {name} | {mean:.4f} | {a[0]:.4f} to {a[1]:.4f} | {less} |")
    return out


# Earlier periods of the three shops


def lines(shops, work, name):
    """The shop's order lines before the validation cut. A later one is dropped as it is read and is in no file of WORK but the download."""
    shop, at = shops.SHOPS[name], work / name
    path, kept = at / shop.file, at / "lines.csv.gz"
    if not kept.exists():
        at.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            shops.urllib.request.urlretrieve(shop.url, path)
        if (got := shops.sha256(path)) != shop.sha256:
            sys.exit(f"{path} has SHA-256 {got}, want {shop.sha256}")
        with gzip.open(kept.with_suffix(".new"), "wt", newline="") as f:
            csv.writer(f).writerows(dict.fromkeys(r for r in shop.lines(path) if r[2] < shops.ms(shop.valid)))
        kept.with_suffix(".new").rename(kept)
    with gzip.open(kept, "rt", newline="") as f:
        return [(u, i, int(t)) for u, i, t in csv.reader(f)]


def period(shops, work, name, date, rows):
    """The directory of a period, written as shops.py writes its own."""
    at, cut = work / name / f"{date}-1", shops.ms(date)
    end = cut + shops.DAYS * shops.DAY
    if end > shops.ms(shops.SHOPS[name].valid):
        sys.exit(f"{name} {date} runs past the validation cut")
    if not (at / "period.json").exists():
        orders, bought = shops.inputs(rows, cut, 1), shops.outcomes(rows, cut, end, 1)
        shops.check(orders, bought, cut, end)
        at.mkdir(parents=True, exist_ok=True)
        shops.write(at / "orders.csv", orders)
        shops.write(at / "bought.csv", bought)
        (at / "asked.txt").write_text("".join(u + "\n" for u in sorted({u for u, _, _ in bought})))
        (at / "period.json").write_text(json.dumps({"shop": name, "period": date, "order": 1, "cut": cut, "end": end, "orders": shops.sha256(at / "orders.csv")}))
    return at


def three_files(at):
    """The directory of the three files that split.py makes of the period's orders."""
    if not (at / "split/Shop.test.csv.gz").exists():
        with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
            split.main([str(at / "orders.csv"), str(at / "split"), "--category", "Shop"])
    return at / "split"


def kept(at, tag, make):
    """The answers make gives, {customer: items}, kept in the period's directory."""
    path = at / "answers" / f"{tag}.json"
    if not path.exists():
        got = make()
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(got))
        print(at.parent.name, at.name, tag, flush=True)
    return json.loads(path.read_text())


def served(shops, at, builder, gateway, **more):
    """recserve's answers from the bundle of one tree in the gateway of another."""
    x, data = shops.given(at), three_files(at)
    asked = [*x.asked, shops.STRANGER]
    with tempfile.TemporaryDirectory(dir=at) as d:
        work = pathlib.Path(d)
        version = bundle(builder, data, work / "bundle", "Shop", **SHOP, **more)
        return dict(zip(asked, answers(gateway, work, version, [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], [(u, x.cut) for u in asked])))


SYSTEMS = ["recserve before D140", "user vector at length 1 alone", "no rerank alone", "both, D140", "best sellers", "implicit BM25, setting 1", "implicit ALS, setting 2"]


def systems(a):
    """Each system's answers of one period, {system: {customer: items}}."""
    at, old, shops_dir = a
    shops, theirs = load(shops_dir)
    x = shops.given(at)
    runs = {"old-old": (old, old), "new-old": (ROOT, old), "old-new": (old, ROOT), "new-new": (ROOT, ROOT)}
    got = [kept(at, tag, lambda t=trees: served(shops, at, *t)) for tag, trees in runs.items()]
    return dict(zip(SYSTEMS, got + [kept(at, tag, lambda f=f, n=n: f(x, n, 1, None, False)[n]) for tag, f, n in
                                    (("best", theirs.best, 1), ("bm25", theirs.bm25, 1), ("als", theirs.als, 2))]))


def load(shops_dir):
    if str(shops_dir) not in sys.path:
        sys.path.append(str(shops_dir))
    import shops
    import shops_systems

    return shops, shops_systems


def right(shops, at, by_system):
    """The period's customers with their group, and each system's right items."""
    o = shops.outcome(at)
    return o.users, o.group.tolist(), {name: shops.hits(o, got).tolist() for name, got in by_system.items()}


def periods(work, out, old, shops_dir, names):
    shops, _ = load(shops_dir)
    text = ["# Right items of ten in earlier periods of three shops", "",
            f"`short_histories.py periods` at {head()}, against {head(old)}. A request for each customer who buys in the 28 days from a period's start. "
            f"Right is an item bought in them and never before. 95% intervals over {RESAMPLES:,} draws of the customers, each with all of their periods, seed {SEED}. "
            "D found the cause, T tried the change, F was read once after it."]
    for name in names:
        rows = lines(shops, work, name)
        ats = {part: [period(shops, work, name, d, rows) for d in dates] for part, dates in PERIODS[name].items()}
        with ProcessPoolExecutor(2) as ex:
            got = {part: list(ex.map(systems, [(at, old, shops_dir) for at in some])) for part, some in ats.items()}
        scored = {part: [right(shops, at, g) for at, g in zip(ats[part], got[part])] for part in ats}
        text += ["", f"## `{name}`"]
        for parts in (["D"], ["T"] if "T" in ats else [], ["F"], list(ats)[1:] if len(ats) > 2 else []):
            these = [s for part in parts for s in scored[part]]
            if not these:
                continue
            users, group = np.array([u for s in these for u in s[0]]), np.array([g for s in these for g in s[1]])
            for g, what in GROUPS.items():
                k = group == g
                text += ["", f"{' and '.join(parts)}, {len(these)} period{'s' if len(these) > 1 else ''}, customers with {what}: {k.sum():,} requests of {len(set(users[k])):,} customers", ""]
                text += table({s: np.array([h for one in these for h in one[2][s]])[k] for s in SYSTEMS}, users[k])
    write(out, text)


# The cause, in this process


def replay(a):
    """What the requests of a period read, training and served, with the user vectors as long as ALS makes them."""
    at, shops_dir = a
    path = at / "replay.pkl"
    if not path.exists():
        shops, _ = load(shops_dir)
        x, data = shops.given(at), three_files(at)
        train, valid, test = (build.read_split(data, s, "Shop") for s in ("train", "valid", "test"))
        events = train + valid + test
        items = sorted({i for _, i, _ in events})
        ix = {i: n + 1 for n, i in enumerate(items)}
        vecs = build.als_vectors(train, ix, ALS)
        m = build.fold_in_matrix(vecs, ALS["regularization"])
        sess = build.session(build.fold_in_encoder(vecs, m).SerializeToString())
        state, seqs = fresh.State(events, ix, R), build.sequences(train, ix)
        before, now = build.retained(train, ix, R), build.retained(events, ix, R)
        first, times = {}, defaultdict(set)
        for u, _, t in valid:
            first[u] = min(t, first.get(u, t))
        for u, _, t in train:
            times[u].add(t)
        # A request is its features, candidates and labels, the length of its user vector and the customer's orders within the retention.
        asked = [(x_, y, ids, np.linalg.norm(build.fold_in(m, vecs, before(u, first[u]))), sum(first[u] - R <= t for t in times[u]))
                 for u, (x_, y, ids, _, _) in build.ranker_queries(vecs, lambda ts: build.streamed(state, ts, W, True), seqs, valid, ix,
                                                                  lambda h: build.fold_in(m, vecs, h), before).items()]
        src, requests, latest = build.streamed(state, x.cut, W, True), {}, {}
        for u, _, t in events:
            latest[u] = max(t, latest.get(u, 0))
        for u in x.asked:
            if h := now(u, x.cut):
                uv = build.encode(sess, h)
                ids, _, x_ = build.ranker_input(vecs, src, h, uv if uv.any() else None)
                requests[u] = x_, ids, np.linalg.norm(uv), len(h), (x.cut - latest[u]) / fresh.DAY
        with open(path, "wb") as f:
            pickle.dump({"items": [None, *items], "vecs": vecs, "asked": asked, "requests": requests,
                         "best": state.best_sellers(x.cut, W, K)}, f)
    with open(path, "rb") as f:
        return pickle.load(f)


V, C, P, N, L, H, S, A = range(8)  # the columns of build.RANKER_FEATURES and RECENCY_FEATURES


def as_is(x, length):
    return x


def at_length_1(x, length):
    x = x.astype(np.float64)
    x[:, V] /= length or 1
    return x


def z_score(x, length):
    x = x.astype(np.float64)
    x[:, V] = (x[:, V] - x[:, V].mean()) / (x[:, V].std() or 1)
    return x


def products(x, length):
    return np.column_stack([x, x[:, V] * x[:, H], x[:, S] * x[:, H]])


def ranker(asked, change=as_is, columns=None, among=lambda orders: True, weight=lambda y, orders: 1):
    """the logistic ranker's fit on the requests asked among those with so many
    orders, on some columns of the changed features, each request's rows with
    a weight: a scorer of (features, length)."""
    q = [(change(x, length), y, weight(y, orders)) for x, y, _, length, orders in asked if among(orders)]
    q = [(x if columns is None else x[:, columns], y, w) for x, y, w in q]
    held = set(np.random.default_rng(build.SEED).choice(len(q), size=int(len(q) * logistic.RANKER["held_out_share"]), replace=False).tolist())
    q = [r for k, r in enumerate(q) if k not in held]
    if len({w for _, _, w in q}) == 1:
        w, b = logistic.fit_ranker(q)
    else:
        x = np.concatenate([r[0] for r in q]).astype(np.float64)
        mean, std = x.mean(axis=0), x.std(axis=0)
        std[std == 0] = 1
        heavy = np.concatenate([np.full(len(y), g) for _, y, g in q])
        w, b = logistic.LogisticRegression(C=logistic.RANKER["C"], max_iter=1000).fit(
            (x - mean) / std, np.concatenate([r[1] for r in q]), sample_weight=heavy / heavy.mean()).coef_[0] / std, 0

    def score(x, length):
        x = change(x, length)
        return (x if columns is None else x[:, columns]).astype(np.float32) @ np.float32(w) + np.float32(b)
    return score


def variants(asked):
    """What was tried on the periods D: {name: (scorer, weight of relevance in the rerank)}."""
    today, unit = ranker(asked), ranker(asked, at_length_1)
    without = [c for c in range(8) if c != S], [c for c in range(8) if c != V]

    def of_length(to):
        def score(x, length):
            x = x.copy()
            x[:, V] *= to / (length or 1)
            return today(x, length)
        return score
    order = {
        "recserve before D140": today,
        "u · v alone": lambda x, _: x[:, V], "cooc_score alone": lambda x, _: x[:, C], "window_count alone": lambda x, _: x[:, S], "last_item_cosine alone": lambda x, _: x[:, L],
        "ranker without window_count": ranker(asked, columns=without[0]), "ranker without vector_score": ranker(asked, columns=without[1]),
        "ranker taught by customers with one order": ranker(asked, among=lambda n: n <= 1), "ranker taught by those with several": ranker(asked, among=lambda n: n >= 2),
        "requests with one order weigh three times": ranker(asked, weight=lambda y, n: 3 if n <= 1 else 1), "each request weighs the same": ranker(asked, weight=lambda y, n: 1 / y.sum()),
        "u · v as a z-score": ranker(asked, z_score), "products of u · v and window_count with the length": ranker(asked, products),
        **{f"the same ranker, user vectors of length {n}": of_length(n) for n in (.4, .87, 1.63, 2.5, 4)},
        "user vector at length 1": unit,
        "length 1, one order weighs three times": ranker(asked, at_length_1, weight=lambda y, n: 3 if n <= 1 else 1),
        "length 1, taught by one order": ranker(asked, at_length_1, among=lambda n: n <= 1),
    }
    out = {name: (f, a0.MMR_LAMBDA) for name, f in order.items()}
    return out | {f"{name}, relevance weighs {n}": (f, n) for name, f in (("before D140", today), ("length 1", unit)) for n in (.8, .9, 1.)}


def tried(a):
    """A period's customers, groups, the lines of their history and each variant's right items; the way of implicit's right items; who teaches the ranker."""
    at, shops_dir = a
    shops, _ = load(shops_dir)
    d, o = replay(a), shops.outcome(at)
    ix = {i: n for n, i in enumerate(d["items"])}
    gateway, als = (json.loads((at / "answers" / f"{t}.json").read_text()) for t in ("old-old", "als"))
    hits, same, way = defaultdict(list), 0, []
    scorers = variants(d["asked"])
    for u, group, new in zip(o.users, o.group.tolist(), o.new):
        new = {ix.get(i, -1) for i in new}
        for name, (score, relevance) in scorers.items():
            if u not in d["requests"]:  # no order, or none within the retention
                top = d["best"]
            else:
                x, ids, length, *_ = d["requests"][u]
                top = a0.mmr(d["vecs"], ids, score(x, length).astype(np.float64), K, relevance).tolist()
                if name == "recserve before D140":
                    same += [d["items"][i] for i in top] == gateway[u]
                    if group == 1:
                        place = {i: p for p, i in enumerate(ids[np.lexsort((ids, -score(x, length)))].tolist(), 1)}
                        way += [(ids.tolist().index(i) + 1, place[i]) if i in place else None for i in new & {ix[i] for i in als[u]}]
            hits[name].append(len(new & set(top)))
    served_ = [d["requests"].get(u, (0,) * 5)[2:] for u in o.users]
    return o.users, o.group.tolist(), served_, dict(hits), (same, len(d["requests"])), way, [(n, bool(y.any())) for _, y, _, _, n in d["asked"]]


def cause(work, out, shops_dir):
    ats = [work / "uci" / f"{d}-1" for d in PERIODS["uci"]["D"]]
    if not all((at / "answers/old-old.json").exists() for at in ats):
        sys.exit("run periods first: the replay is checked against the gateway's answers")
    with ProcessPoolExecutor(3) as ex:
        got = list(ex.map(tried, [(at, shops_dir) for at in ats]))
    users, group = np.array([u for g in got for u in g[0]]), np.array([x for g in got for x in g[1]])
    length, n, age = np.array([x for g in got for x in g[2]]).T
    hits = {name: np.array([h for g in got for h in g[3][name]]) for name in got[0][3]}
    way = [w for g in got for w in g[5]]
    there = np.array([w for w in way if w])
    orders = np.array([o for g in got for o, _ in g[6]])
    text = ["# Why customers with one order got worse lists", "",
            f"`short_histories.py cause` at {head()}, on the {len(ats)} periods D of `uci`, replayed in one process. {sum(g[4][0] for g in got):,} of {sum(g[4][1] for g in got):,} lists "
            "are those of the gateway before D140, item by item.", "",
            f"- Of the {len(way)} items that implicit's ALS gets right for customers with one order, {len(there)} are candidates of recserve. Their median place is {np.median(there[:, 0]):.0f} by u · v "
            f"and {np.median(there[:, 1]):.0f} by the ranker.",
            "- The median user vector has the length " + " and ".join(f"{np.median(length[(group == g) & (n > 0)]):.2f} for customers with {what} ({np.median(n[(group == g) & (n > 0)]):.0f} lines)" for g, what in GROUPS.items()) + ".",
            f"- Of the {len(orders):,} requests that teach the ranker, {np.mean(orders == 1):.0%} are of customers with one order."]
    for g, what in GROUPS.items():
        k = group == g
        text += ["", f"## Customers with {what}, {k.sum():,} requests", "", *table({name: h[k] for name, h in hits.items()}, users[k], "tried")]
    text += ["", "## User vector at length 1, by the lines of the history and the age of the one order", "", "| customers with | | requests | before | at length 1 |", "|---|---|---:|---:|---:|"]
    parts = [(g, f"{lo} to {hi - 1} lines", (n >= lo) & (n < hi)) for g in GROUPS for lo, hi in ((1, 6), (6, 20), (20, 50), (50, 200), (200, 501))]
    for g, what, k in parts + [(1, f"{lo} to {hi} days old", (n > 0) & (age >= lo) & (age < hi)) for lo, hi in ((0, 30), (30, 60), (60, 120), (120, 240), (240, 366))]:
        k = k & (group == g)
        if k.sum() >= 50:
            text.append(f"| {GROUPS[g]} | {what} | {k.sum()} | {hits['recserve before D140'][k].mean():.4f} | {hits['user vector at length 1'][k].mean():.4f} |")
    write(out, text)


# A sequence model's user vectors


def sequence(work, out, shops_dir, export):
    shops, _ = load(shops_dir)
    at = period(shops, work, "uci", SEQUENCE, lines(shops, work, "uci"))
    made = json.loads((export / "manifest.json").read_text())
    runs = {"ALS": {}, "ALS, user vectors as they are": {"raw": True}, "sequence model": {"vectors_from": str(export)},
            "sequence model, user vectors as they are": {"vectors_from": str(export), "raw": True}}
    with ThreadPoolExecutor(2) as ex:
        got = dict(zip(runs, ex.map(lambda k: kept(at, f"{made['model_version'] if 'vectors_from' in runs[k] else 'als'}-{'raw' if 'raw' in runs[k] else 'unit'}",
                                                  lambda: served(shops, at, ROOT, ROOT, **runs[k])), runs)))
    users, group, hits = right(shops, at, got)
    users, group = np.array(users), np.array(group)
    text = ["# An exported sequence model with its user vectors at length 1", "",
            f"`short_histories.py sequence` at {head()}, on `uci`'s period from {SEQUENCE}. The model is {made['model_version']} of seqrec-lab, {made['build'].get('loss', made['build'].get('arm', ''))}, "
            f"trained on the train file alone. No rerank in any row."]
    for names in (["sequence model, user vectors as they are", "sequence model"], ["ALS, user vectors as they are", "ALS"]):
        for g, what in GROUPS.items():
            k = group == g
            text += ["", f"Customers with {what}, {k.sum()}", "", *table({s: np.array(hits[s], float)[k] for s in names}, users[k])]
    write(out, text)


# The confirmation of D141


CATEGORIES, SEEDS = ("Video_Games", "Musical_Instruments"), (1, 2, 3)
MARGIN = -0.03  # of the old right items: the interval of the difference must lie above it


def amazon(data, work, out, old, stop):
    work.mkdir(parents=True, exist_ok=True)
    columns, customers, category, lines_ = {"before D140": [], "D140": []}, [], [], []
    for c in CATEGORIES:
        rows = {s: build.read_split(data, s, c) for s in ("train", "valid", "test")}
        times = defaultdict(list)
        for u, _, ts in rows["train"] + rows["valid"] + rows["test"]:
            times[u].append(ts)
        test = [(u, ts) for u, _, ts in rows["test"] if min(times[u]) < ts]
        files = [data / f"{c}.{s}.csv.gz" for s in rows]

        def run(a):
            name, tree, seed = a
            path = work / f"{c}-{name}-{seed}.json"
            if not path.exists():
                with tempfile.TemporaryDirectory(dir=work) as d:
                    at = pathlib.Path(d)
                    version = bundle(tree, data, at / "bundle", c, seed, stream_days=SHOP["stream_days"], recency=True)
                    got = answers(tree, at, version, files, test, ("-history-retention", "0"))
                path.with_suffix(".new").write_text(json.dumps(got))
                path.with_suffix(".new").rename(path)
                print(path.name, version, flush=True)
            return path
        with ThreadPoolExecutor(3) as ex:
            paths = list(ex.map(run, [(name, tree, seed) for seed in SEEDS for name, tree in (("old", old), ("new", ROOT))]))
        if stop:
            continue
        item = [i for u, i, ts in rows["test"] if min(times[u]) < ts]
        for name, column in zip(("old", "new"), columns.values()):
            column.append(np.mean([[i in top for i, top in zip(item, json.loads(p.read_text()), strict=True)] for p in paths if f"-{name}-" in p.name], axis=0))
        customers += [f"{c} {u}" for u, _ in test]
        category += [c] * len(test)
        lines_ += [sum(t < ts for t in times[u]) for u, ts in test]
    if stop:
        return
    customers, category, lines_ = np.array(customers), np.array(category), np.array(lines_)
    columns = {name: np.concatenate(parts) for name, parts in columns.items()}

    def against(k):
        a, b = (columns[name][k] for name in columns)
        drawn = resampled([a, b], customers[k])
        share, d = (b.sum() - a.sum()) / a.sum(), ends_of_change(drawn[:, 0], drawn[:, 1])
        return a, b, share, d
    text = ["# D140 on two Amazon categories", "",
            f"The confirmation of D141, `short_histories.py amazon` at {head()} against {head(old)}. A request for each event of the test split whose customer had one before, k = {K}, at its time. "
            f"Right if its item is among the ten. A mean over ALS's seeds {', '.join(map(str, SEEDS))}, 95% intervals over {RESAMPLES:,} draws of the customers, seed {SEED}.", "",
            "| requests | number | customers | before | D140 | change | 95% |", "|---|---:|---:|---:|---:|---:|---|"]
    alone = []
    groups = [("both categories", np.ones(len(customers), bool)), *((c, category == c) for c in CATEGORIES),
              *((f"of {what} in the history", k) for what, k in (("1 line", lines_ == 1), ("2 to 5 lines", (lines_ > 1) & (lines_ < 6)), ("6 to 20 lines", (lines_ > 5) & (lines_ < 21)), ("more", lines_ > 20)))]
    for name, k in groups:
        if not k.any():
            continue
        a, b, share, d = against(k)
        alone.append(d)
        text.append(f"| {name} | {k.sum():,} | {len(set(customers[k])):,} | {a.mean():.4f} | {b.mean():.4f} | {share:+.1%} | {d[0]:+.1%} to {d[1]:+.1%} |")
    passed = alone[0][0] >= MARGIN and all(d[1] >= 0 for d in alone[1:3])
    text += ["", f"The registered rule: the interval of both categories lies above {MARGIN:.0%} and that of neither category lies below 0. It {'holds' if passed else 'does not hold'}."]
    write(out, text)


def head(tree=ROOT):
    """The commit of tree, which must have no change in what decides the answers."""
    def git(*args):
        return subprocess.run(["git", "-C", tree, *args], check=True, stdout=subprocess.PIPE, text=True).stdout.strip()
    if changed := git("status", "--porcelain", "--", "tools/bundle", "internal", "cmd"):
        print(f"{tree} is not as committed: {changed.split()}", file=sys.stderr)
        return git("rev-parse", "--short", "HEAD") + " with changes"
    return git("rev-parse", "--short", "HEAD")


def write(out, text):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print(out.read_text(), end="")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What the length of a user vector and the rerank for diversity cost customers (D140 to D142).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("periods", "cause", "sequence", "amazon"):
        s = sub.add_parser(step)
        if step == "amazon":
            s.add_argument("data", type=pathlib.Path, help="the directory of the two categories' files, as make data writes them")
            s.add_argument("--stop", action="store_true", help="ask for every answer and count nothing")
        else:
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
        if step in ("periods", "amazon"):
            s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
        if step == "periods":
            s.add_argument("--shop", nargs="+", choices=PERIODS, default=list(PERIODS))
        if step == "sequence":
            s.add_argument("--export", type=pathlib.Path, required=True, metavar="DIR")
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "periods":
        periods(a.work, a.out, a.old.resolve(), a.shops.resolve(), a.shop)
    elif a.step == "cause":
        cause(a.work, a.out, a.shops.resolve())
    elif a.step == "sequence":
        sequence(a.work, a.out, a.shops.resolve(), a.export.resolve())
    else:
        amazon(a.data.resolve(), a.work, a.out, a.old.resolve(), a.stop)
