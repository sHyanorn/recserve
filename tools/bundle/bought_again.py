"""How often an item is bought again, as one more number for a customer's own
items: is it the study's, how strongly is it drawn to the shop's mean, and does
it hold on orders that nobody has read (docs/DECISIONS.md, D214).

usage: bought_again.py lines WORK [--x5 ZIP] [--case NAME...]
       bought_again.py ask WORK --side before|after [--old TREE] [--case NAME...] [--seed N...] [--jobs N]
       bought_again.py replay WORK --study TREE [--case NAME...] [--seed N...] [--jobs N]
       bought_again.py strength WORK OUT --study TREE [--case NAME...]
       bought_again.py outlook WORK OUT --study TREE
       bought_again.py held WORK OUT --study TREE [--case NAME...]
       bought_again.py small WORK OUT
       bought_again.py time WORK OUT --old TREE
       bought_again.py made-up DATA
       bought_again.py confirm DATA WORK OUT --old TREE --registered COMMIT | --made-up [--jobs N] [--stop]

Before is the builder and the gateway of TREE, a worktree at baf2def with
bin/gateway built in it, and after those of here. WORK keeps what the steps
compute, none of which enters the repository, and the same command goes on after
a stop. OUT must not exist.

The first steps read what was read before: again.py's periods of the three shops
before their validation cuts, and of X5's customers those whose ID has a SHA-256
that leaves 2, 3 or 4 when divided by 20, each remainder a shop of its own with
its last two periods of 28 days, as the study of own_rankers.py had them. lines
writes their orders; ZIP is X5's file as D194 names it. ask builds the bundle of
each period and asks its gateway. replay is the study's: own_rankers.py of
TREE, a worktree at cd79f2a, reads the requests with the builder of here and the
settings of ALS that the bundle has. strength counts the right items of the
study's row of weights with the share alone, drawn to the shop's mean by more or
fewer customers, outlook does so on X5 by period, and held sets the lists of the
replay against the gateway's. small sets the row with the share against the one
without it in small shops. time asks the two gateways with bin/loadgen, with
nothing beside it.

confirm was never run, since outlook says that the number would miss the 2% that
were asked of it. It applies the rule that D214 gives to orders that had no part
in the choice, which it downloads into DATA: X5's customers of the 15 other remainders,
the orders of Iowa's licensed shops in 2024 and Ta-Feng. It runs only if COMMIT
is on origin and holds the program, the builder and the gateway as they stand
here; with --stop it ends before it counts. made-up writes files with the names
and columns of those sets and orders that a program made up, on which confirm
--made-up runs from end to end.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import datetime
import functools
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own
import short_histories as sh
import together

import numpy as np

SHOPS = tuple(ba.SHOPS)
READ = tuple(f"X5-{rest}" for rest in (2, 3, 4))  # the study's; 0 and 1 were read by D194 and D164
DECIDES = tuple(f"X5-{rest}" for rest in range(5, again.PART))
IOWA, GROCERY = REFUSE = "Iowa", together.GROCERY
SETS = {"X5": DECIDES, IOWA: (IOWA,), GROCERY: (GROCERY,)}  # X5's remainders are shops of their own, read as one set
SIDES = ("before", "after")
BEFORE, STUDY = "baf2def", "cd79f2a"  # the commits of the two worktrees
SEEDS = again.SEEDS
GAIN = .02  # X5's, the least that the rule asks for
WITHOUT, AUTO = "without own", "own auto"
GROUPS = {"all customers": (1, 10**9), "one order": (1, 1), "several orders": (2, 10**9)}  # before the period

IOWA_URL = "https://idh-be.iowa.gov/api/v1/datasets/1261/rows.csv"  # a zip of parts, for all its name
IOWA_FILE, IOWA_LINES = "iowa-liquor-sales-2024.zip", 2_590_975  # numRows of the dataset's description
# The file, where it is, and the SHA-256 that D194 found; Iowa's is packed anew for each download.
FILES = {"X5": (again.X5_FILE, again.X5_URL, "866ace4ff511aa3ad548efba204b61c48048f020ba327616fafc2939c1e00362"), IOWA: (IOWA_FILE, IOWA_URL, None),
         GROCERY: ("ta-feng.zip", together.GROCERY_URL, "aacd37a048aa6e5b814d7c5301a27ad6fad7a478c6116b6e24eaeb6ac618516a")}


# The orders


def lines_of(work, name):
    return work / name / "lines.csv.gz"


def case(name, work):
    """again.py's periods of a shop, and of another set the last 28 days of its file, or the last two periods of those that the study read."""
    if name in SHOPS:
        return again.case(name, HERE, work)
    rows = again.kept_lines(lines_of(work, name))
    end = (max(t for *_, t in rows) // fresh.DAY + 1) * fresh.DAY  # the end of the file's last day
    return ba.Case(sh.load(HERE)[0].inputs(rows, end, 1), [end - n * ba.SPAN for n in ((2, 1) if name in READ else (1,))], True, build.BASELINE_ALS)


def cards(a):
    """Writes the lines of one remainder of X5's customers, read and cleaned as D194 has it."""
    path, work, name = a
    if not lines_of(work, name).exists():
        rows = again.cards(path, int(name.split("-")[1]))
        again.keep_lines(lines_of(work, name), rows)
        print(name, f"{len(rows):,} lines of {len({u for u, *_ in rows}):,} customers", flush=True)


def liquor(path):
    """The lines of Iowa's file, (shop, product, day), each once, without those of no bottle or fewer, and how many the file has. The day's first millisecond in UTC is the time, so that what a shop orders on one day is one order."""
    rows, n = {}, 0
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if n.endswith(".csv")):
            with z.open(name) as f:
                lines = csv.reader(io.TextIOWrapper(f, "utf-8-sig", newline=""))
                head = next(lines)
                shop, item, day, bottles = (head.index(c) for c in ("store_no", "item_no", "ordered_on", "sales_bottles"))
                for row in lines:
                    n += 1
                    if row[shop] and row[item] and float(row[bottles]) > 0:
                        rows[row[shop], row[item], int(datetime.datetime.fromisoformat(row[day]).replace(tzinfo=datetime.UTC).timestamp() * 1000)] = None
    return rows, n


def orders_of_sets(data, work, jobs):
    """Writes the lines of D214's sets into WORK, from the files in DATA."""
    with ProcessPoolExecutor(jobs) as ex:
        list(ex.map(cards, [(data / again.X5_FILE, work, name) for name in DECIDES]))
    for name in REFUSE:
        if lines_of(work, name).exists():
            continue
        if name == IOWA:
            rows, n = liquor(data / IOWA_FILE)
            print(name, f"{n:,} lines in the file", flush=True)
            (work / "iowa-lines.json").write_text(json.dumps(n))
        else:
            together.grocery(data)
            rows = [r for s in ("train", "test") for r in build.read_split(data, s, name)]
        again.keep_lines(lines_of(work, name), rows)
        print(name, f"{len(rows):,} lines of {len({u for u, *_ in rows}):,} customers", flush=True)


# Through the builder and the gateway


def prepared(a):
    """Writes the three files that split.py makes of what is known at a period's start, and who is asked for at it: the customers with an order before it who buy in it, how many orders they had, and what they buy, the items that they had before first."""
    name, at, work = a
    to = work / "asked" / name / str(at)
    if (to / "requests.json").exists():
        return
    c = case(name, work)
    T, times, had, bought = c.starts[at], {}, {}, {}
    for u, i, t in c.rows:
        if t < T:
            times.setdefault(u, set()).add(t)
            had.setdefault(u, set()).add(i)
        elif t < T + ba.SPAN:
            bought.setdefault(u, set()).add(i)
    ba.split_of(to, c.rows, T)
    users = sorted(times.keys() & bought.keys())
    (to / "requests.new").write_text(json.dumps({"T": T, "users": users, "orders": [len(times[u]) for u in users], "again": [sorted(bought[u] & had[u]) for u in users], "new": [sorted(bought[u] - had[u]) for u in users]}))
    (to / "requests.new").rename(to / "requests.json")


def answers(work, name, at, tag, seed):
    return work / "asked" / name / str(at) / f"{tag}-{seed}.json"


def ask(a):
    """Builds the bundle of one period with the builder of a tree, asks its gateway for each customer, and keeps the answers and what the bundle says of its ranker and its vectors."""
    name, at, seed, tag, tree, work = a
    out = answers(work, name, at, tag, seed)
    if out.exists():
        return
    began, asked = time.time(), json.loads((out.parent / "requests.json").read_text())
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        d = pathlib.Path(d)
        version = sh.bundle(tree, out.parent / "split", d / "bundle", "Shop", seed, **sh.SHOP)
        built = time.time() - began
        made = json.loads((d / "bundle" / version / "manifest.json").read_text())["build"]
        weights = d / "bundle" / version / "own.npy"
        got = {"als": made["als"], "model": made["ranker"]["model"], "teach": made["ranker"]["requests"], "own.npy": np.load(weights).tolist() if weights.exists() else None}
        with own.gateway(d, version, own.preloads(out.parent / "split"), (sh.free_port(), sh.free_port()), (), tree / "bin/gateway") as c:
            for how in (WITHOUT, AUTO):
                got[how] = [[(i["id"], i["score"], i.get("own", False)) for i in own.ask(c, version, "/v1/recommend", user_id=u, k=sh.K, ts=asked["T"], **({"own": "auto"} if how == AUTO else {}))] for u in asked["users"]]
    out.with_suffix(".new").write_text(json.dumps(got))
    out.with_suffix(".new").rename(out)
    print(name, at, tag, seed, f"{got['model']} of {got['teach']:,} requests, built in {built:.0f} s, {len(asked['users']):,} asked, {time.time() - began:.0f} s", flush=True)


# The study's replay


@functools.cache
def study(tree):
    """own_rankers.py of the study's worktree, on the builder and the modules of here."""
    if sh.head(tree) != STUDY:
        sys.exit(f"{tree} is at {sh.head(tree)}, and the study is {STUDY}")
    spec, path = importlib.util.spec_from_file_location("own_rankers", tree / "tools/bundle/own_rankers.py"), list(sys.path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.path[:] = path
    assert module.build is build and module.again is again
    return module


def replay(a):
    """The study's read of one period, with the settings of ALS that the bundle of the period took."""
    name, at, seed, tree, work = a
    als = json.loads(answers(work, name, at, "before", seed).read_text())["als"]
    build.GENERAL, = [general for some, general in build.TRIED if some == als]
    module, c = study(tree), case(name, work)._replace(als=als)
    module.case = lambda *_: c
    module.read((name, at, seed, HERE, work))


STRENGTHS = (0, 1, 3, 10, 30, 100, 300)
ALIKE = .001  # of the right items: as good as the best is a strength within this of it


def lists(module, path, strength):
    """The study's Asked, and the scores of own and new items by its row of weights with the share alone, drawn to the shop's mean by so many customers; None for today's."""
    r = module.Asked(path)
    if strength is None:
        return r, *r.today_auto()
    module.PRIOR = max(strength, 1e-3)  # an item that nobody bought again has no logarithm of its own
    own_, new = module.matrices(r)
    system = module.System(module.own_weights, (*module.NOW, module.COLUMNS.index("again_share")))
    return r, *module.scored(system, module.Taught(path), r, own_, new, None)[:2]


def counted(a):
    """Of one replay the customers and the right items of each request, by each strength, None for today's list."""
    path, tree, strengths = a
    module = study(tree)
    return module.Asked(path).d["user"], {s: (lambda r, x, y: r.right(x, y)[:, :2].sum(1))(*lists(module, path, s)) for s in strengths}


def span(x):
    return "{:+.2%} ({:+.2%} to {:+.2%})".format(*x)


def strength(work, out, tree, names):
    """How many customers at the shop's mean are to join an item's own."""
    found = {n: sorted((work / "read" / n).glob("*-*.npz")) for n in names}
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        got = dict(zip([p for v in found.values() for p in v], ex.map(counted, [(p, tree, (None, *STRENGTHS)) for v in found.values() for p in v])))
    sets = {**{n: [n] for n in names if n in SHOPS}, **({"X5": x5} if (x5 := [n for n in names if n in READ]) else {})}
    todo = []
    for some in sets.values():
        paths = [p for n in some for p in found[n]]
        users, now = np.concatenate([got[p][0] for p in paths]), np.concatenate([got[p][1][None] for p in paths]).astype(float)
        todo += [(now, np.concatenate([got[p][1][s] for p in paths]).astype(float), users) for s in STRENGTHS]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        done = list(ex.map(ba.change_of, *zip(*todo)))
    gains, cells = ({s: [f(x) for x in done[k :: len(STRENGTHS)]] for k, s in enumerate(STRENGTHS)} for f in (lambda x: x[0], span))
    mean = {s: float(np.mean(v)) for s, v in gains.items()}
    alike = [s for s in STRENGTHS if mean[s] >= max(mean.values()) - ALIKE]
    kept = again.PRIOR if again.PRIOR in alike else min(alike, key=lambda s: abs(np.log((s or .5) / again.PRIOR)))
    sh.write(out, ["# How strongly an item's share is drawn to the shop's mean", "", f"`bought_again.py strength` at {sh.head()}, on the replay that own_rankers.py of {STUDY} makes with the builder of here. Right items among ten with `own` \"auto\" by the row of weights with the share of the item's customers who bought it again, "
                   f"against the row without it, all periods and seeds of `replay`, with the 95% interval over {sh.RESAMPLES:,} draws of the customers. Joined by 0 customers is by 0.001, since a share of 0 has no logarithm.", "",
                   "| customers at the shop's mean | " + " | ".join(f"`{n}`" for n in sets) + " | mean |", "|---:|" + "---|" * len(sets) + "---:|", *(f"| {s} | " + " | ".join(cells[s]) + f" | {mean[s]:+.2%} |" for s in STRENGTHS), "",
                   f"Within {ALIKE:.1%} of the best mean: {', '.join(map(str, alike))}. Taken is the study's {again.PRIOR} if it is among them, or the nearest of them: **{kept}**."])


def outlook(work, out, tree):
    """What the confirmation may expect on X5: the gain of the share, drawn as the builder draws it, on the study's customers by period, of which the last is the one that D214 asks for."""
    paths = {(n, at): sorted((work / "read" / n).glob(f"*-{at}.npz")) for at in (0, 1) for n in READ}
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        got = dict(zip([p for v in paths.values() for p in v], ex.map(counted, [(p, tree, (None, build.AT_MEAN)) for v in paths.values() for p in v])))
        orders = {k: np.load(v[0])["orders"] for k, v in paths.items()}
        right = {k: [np.mean([got[p][1][s] for p in v], 0) for s in (None, build.AT_MEAN)] for k, v in paths.items()}
        users = {k: got[v[0]][0] for k, v in paths.items()}
        parts = {(at, n, "all customers"): ([(n, at)], GROUPS["all customers"]) for at in (0, 1) for n in READ} | {(at, "the three", g): ([(n, at) for n in READ], span_) for at in (0, 1) for g, span_ in GROUPS.items()}
        todo = []
        for keys, (lo, hi) in parts.values():
            k = np.concatenate([(orders[x] >= lo) & (orders[x] <= hi) for x in keys])
            todo.append((*(np.concatenate([right[x][j] for x in keys])[k] for j in (0, 1)), np.concatenate([users[x] for x in keys])[k]))
        done = list(ex.map(ba.change_of, *zip(*todo)))
    seeds = sorted({p.stem.split("-")[0] for v in paths.values() for p in v})
    when = ("the 28 days before the last 28", "the last 28 days, which D214 asks for")
    sh.write(out, ["# What the confirmation may expect on X5", "", f"`bought_again.py outlook` at {sh.head()}, on the study's replay with the builder of here: right items among ten with `own` \"auto\" without the share and with it, for X5's customers of the remainders 2, 3 and 4, seeds {', '.join(seeds)} of ALS, "
                   f"with the 95% interval over {sh.RESAMPLES:,} draws of the customers.", "", "| period | remainder | customers | requests | without | with | change |", "|---|---|---|---:|---:|---:|---|",
                   *(f"| {when[at]} | {n} | {g} | {len(u):,} | {x.mean():.4f} | {y.mean():.4f} | {span(c)} |" for (at, n, g), (x, y, u), c in zip(parts, todo, done))])


def held(a):
    """Of one period and seed: the requests, and with own "auto" and without own how many answers hold the replay's items in its places, each marked own or not, and the largest difference of a score; the right items of the answers before and after; and how many answers without own are the same on both sides."""
    name, at, seed, tree, work = a
    module, asked = study(tree), json.loads((work / "asked" / name / str(at) / "requests.json").read_text())
    got = {tag: json.loads(answers(work, name, at, tag, seed).read_text()) for tag in SIDES}
    ids = [None, *sorted({i for s in ("train", "valid", "test") for _, i, _ in build.read_split(work / "asked" / name / str(at) / "split", s, "Shop")})]
    path, out = work / "read" / name / f"{seed}-{at}.npz", []
    for tag, how, by in (("after", AUTO, build.AT_MEAN), ("before", AUTO, None), ("after", WITHOUT, None)):
        r, mine, new = lists(module, path, by)
        assert r.d["user"].tolist() == asked["users"]
        if how == WITHOUT:
            mine = np.full(len(mine), -np.inf)
        items, scores, m, of = np.concatenate([r.d["own"], r.d["new"]]), np.concatenate([mine, new]), len(r.of), np.concatenate([r.of, r.new_of])
        top = r.top(mine, new)
        top = top[np.isfinite(scores[top])]
        top = top[np.lexsort((np.arange(len(top)), top >= m, of[top]))]  # own items first, as the answer has them
        same, apart = 0, 0.
        for answer, some, known in zip(got[tag][how], np.split(top, np.cumsum(np.bincount(of[top], minlength=r.size))[:-1]), r.d["n_hist"]):
            if [(i, mark) for i, _, mark in answer][: len(some)] == [(ids[items[j]], bool(j < m)) for j in some]:
                same += 1
                if known:  # a stranger's scores are places
                    apart = max(apart, max((abs(s - scores[j]) for (_, s, _), j in zip(answer, some)), default=0.))
        out.append((same, apart))
    note = "" if out[0][0] == r.size else apart_by_ties(module, path, got["after"]["own.npy"], f"`{name}`, period {at}, seed {seed}: {r.size - out[0][0]:,}")
    wanted = [{*a_, *b} for a_, b in zip(asked["again"], asked["new"])]
    right = {tag: np.array([sum(i in w for i, *_ in items) for w, items in zip(wanted, got[tag][AUTO])], float) for tag in SIDES}
    return name, len(asked["users"]), out, right, sum(x == y for x, y in zip(got["before"][WITHOUT], got["after"][WITHOUT])), np.char.add(f"{name} ", asked["users"]), note


def apart_by_ties(module, path, weights, what):
    """Why answers of a period differ from the replay's: how many lessons have one score at the last of the best new items and the one after, and the slope of the line through these that the replay and the bundle have."""
    t = module.Taught(path)
    of, score = t.r.new_of, t.r.d["score"]
    by = np.lexsort((-score, of))
    place = np.arange(len(by)) - np.searchsorted(of[by], of[by])
    last, after = (score[by][place == k] for k in (build.RANKED - 1, build.RANKED))
    has = np.isin(of[by][place == build.RANKED - 1], of[by][place == build.RANKED])
    w, _ = build.fit_logistic(t.own[:, [*module.NOW, module.COLUMNS.index("again_share")]], t.r.y)
    return f"- {what} answers. {int((last[has] == after).sum())} of its lessons have one score at the {build.RANKED}th new item and the next. The study takes the lower ID there and the builder the one that was found first, and the line through the best {build.RANKED} (D191) has the slope {t.slope:.6f} in the replay and {np.median(w / np.array(weights)[:-1]):.6f} in the bundle"


def held_table(work, out, tree, names):
    jobs = [(n, int(p.stem.split("-")[1]), int(p.stem.split("-")[0]), tree, work) for n in names for p in sorted((work / "read" / n).glob("*-*.npz"))]
    jobs = [j for j in jobs if answers(work, j[0], j[1], "after", j[2]).exists()]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        done = list(ex.map(held, jobs))
    text = ["# The builder and the gateway against the study's replay", "", f"`bought_again.py held` at {sh.head()}: the answers of the builder and the gateway themselves, against the lists that own_rankers.py of {STUDY} makes of the same orders with its own counts of who bought an item again. "
            "An answer is the same if it holds the same items in the same places, each marked `own` or not.", "",
            "| orders | periods and seeds | requests | `own` \"auto\" with the share, the same | the largest difference of a score | `own` \"auto\" before, the same | the largest difference | without `own`, the same as the replay | without `own`, the same as before, scores and all |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    more = ["## What it brings there", "", f"Right items among ten with `own` \"auto\", the answers of the gateways, over those periods and seeds. These orders chose the number, so the figures flatter it.", "", "| orders | before | after | change, 95% over the customers |", "|---|---:|---:|---|"]
    for n in names:
        some = [d for d in done if d[0] == n]
        if not some:
            continue
        (auto, a1), (was, a2), (none, _) = ((sum(d[2][k][0] for d in some), max(d[2][k][1] for d in some)) for k in range(3))
        text.append(f"| `{n}` | {len(some)} | {sum(d[1] for d in some):,} | {auto:,} | {a1:.1e} | {was:,} | {a2:.1e} | {none:,} | {sum(d[4] for d in some):,} |")
        x, y = (np.concatenate([d[3][tag] for d in some]) for tag in SIDES)
        more.append(f"| `{n}` | {x.mean():.4f} | {y.mean():.4f} | {span(ba.change_of(x, y, np.concatenate([d[5] for d in some])))} |")
    if notes := [d[6] for d in done if d[6]]:
        text += ["", "The answers with the share that differ:", "", *notes]
    sh.write(out, [*text, "", *more])


# Small shops


SIZES, OF, JUDGES = (200, 400, 800, 1600), 12, 1000  # customers of a small shop, how many shops of each size, and the most customers who judge one


def small(a):
    """The right items of "auto" without the share and with it, by the bundle of a shop of n customers drawn from a shop with all of their orders, for other customers of it who buy in the 28 days from the build."""
    name, n, k, work = a
    out = work / "small" / name / f"{n}-{k}.npz"
    if out.exists():
        return
    build.SEED, c, rng = k + 1, case(name, work), np.random.default_rng((n, k, 14))
    T = c.starts[k % len(c.starts)]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + ba.SPAN]
    users = sorted({u for u, _, t in rows if t < T})
    if n > len(users) / 2:
        return
    mine = set(rng.choice(users, n, replace=False).tolist())
    export = [r for r in rows if r[0] in mine and r[2] < T]
    ix = {i: j for j, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    _, cut = ba.split.cuts([t for *_, t in export])
    older, labels, state, names = export[:cut], export[cut:], fresh.State(export, ix, c.retention), len(again.FEATURES)

    def sources(ts):
        return build.streamed(state, ts, sh.W, True)
    asked = build.queries_by_model([build.als_model(older, ix, als, "onnx")[:3:2] for als, _ in build.TRIED], sources, dict.fromkeys(u for u, *_ in older), labels, ix, build.retained(older, ix, c.retention), build.MOST, build.bought_again(older, ix))
    lessons = [list(some.values()) for _, some in asked]
    scores = [build.unseen_scores(some, names, len(queries) >= build.LEAST, general) for some, (queries, _), (_, general) in zip(lessons, asked, build.TRIED)]
    kept, *_ = build.most_right(lessons, scores)
    own_ = [build.own_weights([(*q[:-2], q[-2][:, :width], q[-1]) for q in lessons[kept]], scores[kept]) for width in (names + 1, names + 2)]
    graph, stats = build.train_ranker(list(asked[kept][0].values()), names, None, build.TRIED[kept][1])
    if own_[0] is None:
        return  # nobody bought again: "auto" shows no own item on either side
    ranker, share = build.session(graph.SerializeToString()), build.bought_again(export, ix)
    vecs, _, user_vector, *_ = build.als_model(export, ix, build.TRIED[kept][0], "onnx")
    vecs, history, src, had, wanted, rec = vecs.astype(np.float64), together.timed(rows, ix), sources(T), set(), {}, []
    for u, i, t in rows:
        if t < T:
            had.add(u)
        else:
            wanted.setdefault(u, set()).add(ix.get(i, 0))
    for u in rng.permutation(sorted(had & wanted.keys() - mine))[:JUDGES].tolist():
        if not (h := history(u, T)[0].tolist()):
            continue
        uv = user_vector(h)
        uv = uv if uv.any() else None
        ids, _, x = build.ranker_input(vecs, src, h, uv)
        bought, mine_x = build.own_input(vecs, src, h, uv, None, share)
        right, new = np.isin(np.concatenate([ids, bought]), list(wanted[u] - {0})), ranker.run(["score"], {"features": x})[0]
        rec.append([right[np.argsort(-np.concatenate([new, build.own_scores(w, mine_x[:, : len(w) - 1])]), kind="stable")[: sh.K]].sum() for w in own_])
    again_ = sum(q[-1].any() for q in lessons[kept])
    together.save(out, right=np.array(rec, np.int16), taught=stats["requests"], again=again_)
    print(name, n, k, f"{stats['model']}, {stats['requests']} requests teach, in {again_} an own item was bought again", np.mean(rec, 0).round(3), flush=True)


AGAIN = {"1 to 9": (1, 9), "10 to 49": (10, 49), "50 and more": (50, 10**9)}


def small_table(work, out):
    rows = ["| shops drawn from | teaching customers who bought an own item again | shops | without the share | with it | change | 95%, over the shops |", "|---|---|---:|---:|---:|---:|---|"]
    of = {name: [np.load(f) for f in sorted((work / "small" / name).glob("*.npz"))] for name in SHOPS}
    parts = {**{(name, "all"): some for name, some in of.items()}, **{("all three", what): [d for some in of.values() for d in some if lo <= d["again"] <= hi] for what, (lo, hi) in AGAIN.items()}}
    for (name, what), some in parts.items():
        if some:
            right = np.array([d["right"].astype(float).sum(0) for d in some])
            share, low, high = ba.change_of(right[:, 0], right[:, 1], np.arange(len(some)))
            rows.append(f"| {name} | {what} | {len(some)} | " + " | ".join(f"{x:.4f}" for x in right.sum(0) / sum(len(d["right"]) for d in some)) + f" | {share:+.2%} | {low:+.2%} to {high:+.2%} |")
    sh.write(out, ["# The share in small shops", "", f"`bought_again.py small` at {sh.head()}: shops of {', '.join(map(str, SIZES))} customers drawn from the three shops with all of their orders, {OF} of each size at most, as `rankers.py small-auto` has them. Right items among ten with `own` \"auto\" "
                   f"for up to {JUDGES:,} customers of the same shop who are not in the small one, asked at the start of 28 days in which they buy, by the small shop's bundle and events and their own histories, without the share and with it in the row of weights, worked out in one process. A shop in which nobody who teaches bought an own item again is left out, since `\"auto\"` shows none there. "
                   f"95% intervals over {sh.RESAMPLES:,} draws of the shops.", "", *rows])


# What a request takes


RATE, WARMUP, SECONDS, ROUNDS, BUILDS = 200, "3s", "15s", 5, 3


def timed(work, out, old):
    """The latencies of the two gateways with own "auto" on a shop's last period, a request for each line that the customers buy in it, at its time, by bin/loadgen on one CPU and the gateway on the others."""
    cpus = os.cpu_count()
    text = ["# What the number takes at a request", "", f"`bought_again.py time` at {sh.head()}, beside {sh.head(old)}. bin/loadgen at {RATE} requests a second for {SECONDS} after {WARMUP}, `k` 10 and `own` \"auto\", on CPU 0, a gateway on the other {cpus - 1}. "
            f"A request for each line of the shop's last period, at its time, on the bundle of its start, with the histories in the process and no result cache. In milliseconds, the median of {ROUNDS} rounds, and the lowest to the highest. The gateways take turns. A build is the whole of build.py on the shop's three files, in seconds, over {BUILDS} rounds.", "", "| shop | gateway | p50 | p99 | bytes of the bundle | a build |", "|---|---|---:|---:|---:|---:|"]
    trees = {"before": old, "after": sh.ROOT}
    for name in SHOPS:
        c = case(name, work)
        at = len(c.starts) - 1
        prepared((name, at, work))
        to, found, built, size = work / "asked" / name / str(at), {tag: [] for tag in trees}, {tag: [] for tag in trees}, {}
        with tempfile.TemporaryDirectory(dir=to) as d:
            d, versions = pathlib.Path(d), {}
            with build.gzip.open(d / "asked.csv.gz", "wt", newline="") as f:
                csv.writer(f).writerows([build.COLUMNS, *((u, i, 1, t) for u, i, t in c.rows if c.starts[at] <= t < c.starts[at] + ba.SPAN)])
            os.sched_setaffinity(0, range(cpus))
            for turn in range(BUILDS):
                for tag in list(trees)[:: 1 if turn % 2 else -1]:
                    began = time.perf_counter()
                    versions[tag] = sh.bundle(trees[tag], to / "split", d / tag / f"{turn}", "Shop", **sh.SHOP)
                    built[tag].append(time.perf_counter() - began)
            for tag in trees:
                (d / tag / "0").rename(d / tag / "bundle")
                size[tag] = sum(f.stat().st_size for f in (d / tag / "bundle" / versions[tag]).iterdir())
            os.sched_setaffinity(0, range(1, cpus))  # the gateways', which inherit it
            for turn in range(ROUNDS):
                for tag in list(trees)[:: 1 if turn % 2 else -1]:
                    port, report = sh.free_port(), d / "report.json"
                    with own.gateway(d / tag, versions[tag], own.preloads(to / "split"), (port, sh.free_port()), ("-cache-size", "0"), trees[tag] / "bin/gateway"):
                        subprocess.run(["taskset", "-c", "0", sh.ROOT / "bin/loadgen", "-addr", f"127.0.0.1:{port}", "-split", d / "asked.csv.gz", "-rate", str(RATE), "-warmup", WARMUP,
                                        "-duration", SECONDS, "-k", str(sh.K), "-own", "auto", "-out", report], check=True, stdout=subprocess.PIPE)
                    r = json.loads(report.read_text())
                    if not r["valid"] or set(r["outcomes"]) != {"recommend_ok"}:
                        sys.exit(f"{name} {tag}: {r['outcomes']} {r.get('problems')}")
                    found[tag].append(r["latency_us"]["reply"])
        for tag, got in found.items():
            cells = ["{:.2f} ({:.2f} to {:.2f})".format(*(np.array([np.median(x), min(x), max(x)]) / 1000)) for x in ([g[p] for g in got] for p in ("p50", "p99"))]
            text.append(f"| `{name}` | {tag} | " + " | ".join(cells) + f" | {size[tag]:,} | " + "{:.0f} ({:.0f} to {:.0f}) |".format(np.median(built[tag]), min(built[tag]), max(built[tag])))
        print(name, flush=True)
    sh.write(out, text)


# The confirmation


def fetched(data, made_up):
    """The SHA-256 of the files of D214's sets in DATA, each downloaded if it is not there and not to be made up. Ends the run if one is not the file that D214 names."""
    sums = {}
    for name, (file, url, want) in FILES.items():
        path = data / file
        if not path.exists():
            if made_up:
                sys.exit(f"{path} is not there: bought_again.py made-up writes it")
            data.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(url, path.with_suffix(".part"))
            path.with_suffix(".part").rename(path)
        sums[name] = build.sha256(path)
        if want and not made_up and sums[name] != want:
            sys.exit(f"{path} has SHA-256 {sums[name]}, and D214 names {want}")
    return sums


def made_up_liquor(path):
    """A file with the names and columns of Iowa's, in two parts: shops that order every few days some of what they keep in stock."""
    rng = np.random.default_rng(14)
    head = ("invoice_id,ordered_on,store_no,store_name,store_address,store_city,store_zip_code,county_fips_code,county_name,category_code,category_name,vendor_number,vendor_name,"
            "item_no,im_desc,pack,bottle_volume_ml,state_bottle_cost,state_bottle_retail,sales_bottles,sales_dollars,sales_liters,sales_gallons").split(",")
    parts = [[], []]
    for shop in range(400):
        stock = rng.choice(900, int(rng.integers(5, 60)), replace=False)
        for day in range(int(rng.integers(14)), 366, int(rng.integers(5, 15))):
            when = datetime.date(2024, 1, 1) + datetime.timedelta(days=day)
            for item in stock[rng.random(len(stock)) < .4]:
                row = dict.fromkeys(head, "x") | {"ordered_on": f"{when}", "store_no": f"{2000 + shop}", "item_no": f"{item + 10000}", "sales_bottles": -1 if rng.random() < .01 else int(rng.integers(1, 13))}
                parts[day >= 183].append([row[c] for c in head])
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, rows in enumerate(parts, 1):
            text = io.StringIO()
            csv.writer(text).writerows([head, *rows])
            z.writestr(f"iowa_liquor_sales_2024_1261_rows_part_{n:04d}.csv", text.getvalue())
    print(f"wrote {path}")


def of_shop(a):
    """Of one shop's requests: the customers, their orders before, by side the right items had before, the right new ones and the own items of each list of "auto", a mean over the seeds; how many answers without own there are and how many are the same on both sides; and what the bundles are."""
    work, name = a
    at = work / "asked" / name / "0"
    asked, sums, same, made = json.loads((at / "requests.json").read_text()), dict.fromkeys(SIDES, 0.), [0, 0], []
    before, new = ([set(x) for x in asked[k]] for k in ("again", "new"))
    for seed in SEEDS:
        got = {tag: json.loads(answers(work, name, 0, tag, seed).read_text()) for tag in SIDES}
        for tag, d in got.items():
            sums[tag] = sums[tag] + np.array([[sum(i in b for i, *_ in items), sum(i in n for i, *_ in items), sum(mark for *_, mark in items)] for b, n, items in zip(before, new, d[AUTO], strict=True)], float) / len(SEEDS)
        same[0] += len(asked["users"])
        same[1] += sum(x == y for x, y in zip(got["before"][WITHOUT], got["after"][WITHOUT], strict=True))
        made.append({tag: (d["model"], d["teach"], build.settings_text(d["als"]), d["own.npy"] and len(d["own.npy"])) for tag, d in got.items()})
    return np.char.add(f"{name} ", asked["users"]), np.array(asked["orders"]), sums, same, made, asked["T"]


def change(before, after, users):
    """after over before less 1 with its 95% interval over the customers; no change where before has nothing right, since a list cannot lose what it lacks."""
    return tuple(map(float, ba.change_of(before, after, users))) if before.any() else (0., 0., 0.)


def rule(changes, same):
    """The rule of D214, as lines that hold or do not. changes are {(set, group): (change, low, high)} of the groups that have customers, same is {set: (answers without own, those that are the same on both sides)}."""
    share, low, _ = changes["X5", "all customers"]
    return [("X5, all customers: the interval of the change lies above 0", low > 0), (f"X5, all customers: the gain is {GAIN:.0%} or more", share >= GAIN),
            *((f"{name}, {group if group == 'all customers' else 'customers with ' + group}: the interval does not lie wholly below 0", high >= 0) for (name, group), (*_, high) in changes.items() if (name, group) != ("X5", "all customers")),
            *((f"{name}, without `own`: every answer is the same as before, item by item", n == alike) for name, (n, alike) in same.items())]


def confirm(a):
    commit, data, old = None if a.made_up else again.registered(a.registered), a.data.resolve(), a.old.resolve()
    if sh.head(old) != BEFORE:
        sys.exit(f"{old} is at {sh.head(old)}, and D214 asks for {BEFORE}")
    trees = {"before": old, "after": sh.ROOT}
    for tree in trees.values():
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=tree, check=True)
    began, files = time.time(), fetched(data, a.made_up)
    again.held_to(a.work, {"before": BEFORE, "after": commit or f"{sh.head()}, on made-up files", "files": files})
    orders_of_sets(data, a.work, a.jobs)
    names = [n for some in SETS.values() for n in some]
    with ProcessPoolExecutor(a.jobs) as ex:
        list(ex.map(prepared, [(n, 0, a.work) for n in names]))
        list(ex.map(ask, [(n, 0, seed, tag, tree, a.work) for seed in SEEDS for n in names for tag, tree in trees.items()]))
    if a.stop:
        return
    with ProcessPoolExecutor(a.jobs) as ex:
        got = dict(zip(names, ex.map(of_shop, [(a.work, n) for n in names])))
    changes, same, rows, kinds, about = {}, {}, [], [], []
    for name, some in SETS.items():
        parts = [got[n] for n in some]
        users, orders = (np.concatenate([p[k] for p in parts]) for k in (0, 1))
        found, same[name] = {tag: np.concatenate([p[2][tag] for p in parts]) for tag in SIDES}, tuple(np.sum([p[3] for p in parts], 0).tolist())
        for group, (lo, hi) in GROUPS.items():
            if not (k := (orders >= lo) & (orders <= hi)).any():
                continue
            x, y = (found[tag][k] for tag in SIDES)
            changes[name, group] = change(x[:, :2].sum(1), y[:, :2].sum(1), users[k])
            rows.append(f"| {name} | {group} | {k.sum():,} | {x[:, :2].sum(1).mean():.4f} | {y[:, :2].sum(1).mean():.4f} | {span(changes[name, group])} |")
            kinds.append(f"| {name} | {group} | " + " | ".join("{:.4f} + {:.4f}, {:.2f}".format(*z.mean(0)) for z in (x, y)) + " |")
        bundles = [m["after"] for p in parts for m in p[4]]
        models, teach, als, weights = zip(*bundles)
        about.append(f"- {name}: {len(some)} shop{'s' if len(some) > 1 else ''}, {len(users):,} customers asked for on {datetime.datetime.fromtimestamp(parts[0][5] / 1000, datetime.UTC):%Y-%m-%d}; of {len(bundles)} bundles " + ", ".join(f"{models.count(m)} {m}" for m in dict.fromkeys(models))
                     + f", taught by {min(teach):,} to {max(teach):,} requests; " + ", ".join(f"{als.count(x)} on {x}" for x in dict.fromkeys(als)) + "; own.npy has " + ", ".join(f"{x or 'no'} numbers {weights.count(x)} times" for x in dict.fromkeys(weights)) + f"; the file has SHA-256 `{files[name]}`")
    if (n := json.loads((a.work / "iowa-lines.json").read_text())) != IOWA_LINES:
        about.append(f"- {IOWA}'s file has {n:,} lines, and its description {IOWA_LINES:,}")
    judged = rule(changes, same)
    head = f"at {sh.head()}, on made-up files: a rehearsal, which shows that the program runs and confirms nothing" if a.made_up else f"as registered at {commit}"
    sh.write(a.out, ["# How often an item is bought again, on orders that had no part in the choice", "", f"`bought_again.py confirm` {head}. The rule is D214's. Before is {BEFORE}. Right items among ten with `own` \"auto\", bought before or not, for each customer who buys in the last 28 days of the file and had bought before them, asked for at their start: "
                     f"the builder and the gateway of each side, a mean over {len(SEEDS)} seeds of ALS. The change over before with its 95% interval over {sh.RESAMPLES:,} draws of the customers.", "",
                     "| orders | customers | requests | before | after | change |", "|---|---|---:|---:|---:|---|", *rows, "", "## The rule", "", *(f"- {what}: **{'holds' if ok else 'does not hold'}**" for what, ok in judged), "",
                     "On made-up files the rule decides nothing." if a.made_up else f"The number is **{'confirmed' if all(ok for _, ok in judged) else 'not confirmed'}**.", "", "## Described, in no rule", "",
                     "Of the right items those bought before + the new ones, and how many own items a list holds:", "", "| orders | customers | before | after |", "|---|---|---|---|", *kinds, "",
                     "Answers without `own`, and those that are the same on both sides: " + "; ".join(f"{name} {n:,}, {alike:,}" for name, (n, alike) in same.items()) + ".", "", "## The data", "", *about])
    print(f"{time.time() - began:.0f} s since this start", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="How often an item is bought again, for a customer's own items (D214).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("lines", "ask", "replay", "strength", "outlook", "held", "small", "time"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step in ("strength", "outlook", "held", "small", "time"):
            s.add_argument("out", type=pathlib.Path)
        if step not in ("outlook", "small", "time"):
            s.add_argument("--case", nargs="+", choices=[*SHOPS, *READ], default=SHOPS)
        if step in ("ask", "replay"):
            s.add_argument("--seed", nargs="+", type=int, default=SEEDS)
            s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step in ("ask", "time"):
            s.add_argument("--old", type=pathlib.Path, metavar="TREE", required=step == "time")
        if step in ("replay", "strength", "outlook", "held"):
            s.add_argument("--study", type=pathlib.Path, required=True, metavar="TREE")
        if step == "lines":
            s.add_argument("--x5", type=pathlib.Path, metavar="ZIP")
        if step == "ask":
            s.add_argument("--side", choices=SIDES, required=True)
    s = sub.add_parser("made-up")
    s.add_argument("data", type=pathlib.Path)
    s = sub.add_parser("confirm")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    which = s.add_mutually_exclusive_group(required=True)
    which.add_argument("--registered", metavar="COMMIT", help="the commit that registers the rule and this program")
    which.add_argument("--made-up", action="store_true", help="on the files of made-up, which DATA must hold")
    s.add_argument("--jobs", type=int, default=3, help="how many bundles are built at a time")
    s.add_argument("--stop", action="store_true", help="ask for every answer and count nothing")
    a = p.parse_args()
    if a.step == "made-up":
        again.made_up(a.data)
        sys.exit(made_up_liquor(a.data / IOWA_FILE))
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "confirm":
        sys.exit(confirm(a))
    if a.step == "time":
        sys.exit(timed(a.work, a.out, a.old.resolve()))
    if a.step == "small":
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map(small, [(name, n, k, a.work) for name in SHOPS for k in range(OF) for n in SIZES]))
        sys.exit(small_table(a.work, a.out))
    if a.step == "lines":
        if (some := [n for n in a.case if n in READ]) and not a.x5:
            sys.exit("--x5 names X5's file")
        with ProcessPoolExecutor(max(len(some), 1)) as ex:
            list(ex.map(cards, [(a.x5.resolve(), a.work, n) for n in some]))
    periods = [(n, at) for n in a.case for at in range(len(case(n, a.work).starts))] if a.step in ("lines", "ask", "replay") else []
    if a.step == "lines":
        print({n: sum(m == n for m, _ in periods) for n in a.case})
    if a.step == "ask":
        tree = sh.ROOT if a.side == "after" else a.old.resolve()
        if a.side == "before" and sh.head(tree) != BEFORE:
            sys.exit(f"{tree} is at {sh.head(tree)}, want {BEFORE}")
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=tree, check=True)
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(prepared, [(n, at, a.work) for n, at in periods]))
            list(ex.map(ask, [(n, at, seed, a.side, tree, a.work) for seed in a.seed for n, at in periods]))
    if a.step == "replay":
        with ProcessPoolExecutor(a.jobs) as ex:
            list(ex.map(replay, [(n, at, seed, a.study.resolve(), a.work) for seed in a.seed for n, at in periods]))
    if a.step == "strength":
        strength(a.work, a.out, a.study.resolve(), a.case)
    if a.step == "outlook":
        outlook(a.work, a.out, a.study.resolve())
    if a.step == "held":
        held_table(a.work, a.out, a.study.resolve(), a.case)
