"""What the limit of build.RANKER_ROWS candidates for a request leaves out, and
whether more of them, or others, give better lists (docs/DECISIONS.md, D201).

usage: cap.py count WORK OUT --data DATA --shops DIR
       cap.py lists WORK --data DATA --shops DIR --half 0|1 [--way WAY...]
       cap.py table WORK OUT --half 0|1 [--way WAY...]
       cap.py time WORK OUT --data DATA --shops DIR

DATA, DIR, WORK, the bundles and the halves are those of als_shops.py, with
BASELINE_ALS. count says how many requests have more candidates than the limit
and how many of those left out the customer went on to buy. lists runs
als_shops.py's lists for each of WAYS, which take effect where the ranker
learns and where it is asked alike, so each way's ranker is taught on the
candidates that it will be asked for. table sets them against the limit as it
is. time says how many more rows the ranker scores with 768, and how much longer
that takes; nothing else may run meanwhile. The same command goes on after a stop. OUT must not exist.
"""

import argparse
import os
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import bundle_age as ba
import fresh
import rankers
import short_histories as sh
import together

import numpy as np

TODAY, MORE, COUNTS_FIRST = 1, "768 rows", "pairs and best sellers first"  # TODAY is als_shops.py's setting 1
WAYS = {TODAY: {}, MORE: {"RANKER_ROWS": 768}, COUNTS_FIRST: {"ranker_input": lambda *a: counts_first(*a)}}
LIMIT = build.RANKER_ROWS  # as it is
NEAR = .005  # between the mean gains of the two ways: nearer, COUNTS_FIRST goes on, whose lists cost the ranker no more
SHARE = .05  # of a data set's requests: fewer above the limit everywhere, and nothing more is measured
RANKER_INPUT = build.ranker_input


def everyone(vecs, src, hist, uv, scores=None):
    """build.ranker_input without its limit."""
    with mock.patch.object(build, "RANKER_ROWS", len(vecs)):
        return RANKER_INPUT(vecs, src, hist, uv, scores)


def counts_first(vecs, src, hist, uv, scores=None):
    """build.ranker_input, but above the limit the co-occurring and the popular items stay before those that the vectors alone name, each kind by its retrieval score; the order of those that stay is as before."""
    ids, score, x = everyone(vecs, src, hist, uv, scores)
    if len(ids) > build.RANKER_ROWS:
        cooc, pop, _ = scores or build.source_scores(src, hist, len(vecs))
        stay = np.sort(np.argsort(~(np.maximum(cooc, pop)[ids] > 0), kind="stable")[: build.RANKER_ROWS])
        ids, score, x = ids[stay], score[stay], x[stay]
    return ids, score, x


def left_out(a):
    """Of each request of a bundle's 28 days: its candidates, those beyond the limit, the wanted ones among both, and the wanted ones that counts_first would keep of those beyond it."""
    name, at, data, shops_dir, work = a
    out = work / "cap" / name / f"{at}.npz"
    if out.exists():
        return
    c, build.SEED, began = als_shops.CASE(name, data, shops_dir, work), 1, time.time()
    T, end = c.starts[at], [*c.starts[1:], c.starts[-1] + ba.SPAN][at]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < end]
    export = [r for r in rows if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state, history, then, rec = fresh.State(rows, ix, together.YEAR), together.timed(rows, ix), None, []
    vecs, _, user_vector, *_ = build.als_model(export, ix, c.als, "onnx")
    vecs = vecs.astype(np.float64)
    for u, ts, right in ba.requests(c, T, end):
        h = history(u, ts)[0]
        if not len(h):
            continue
        if ts != then:
            src, then = build.streamed(state, ts, sh.W, True), ts
        uv = user_vector(h)
        uv = uv if uv.any() else None
        want, ids = [ix[i] for i in right if i in ix], everyone(vecs, src, h, uv)[0]
        beyond = ids[build.RANKER_ROWS :]
        kept = np.intersect1d(beyond, counts_first(vecs, src, h, uv)[0]) if len(beyond) else beyond
        rec.append((len(ids), len(beyond), np.isin(ids, want).sum(), np.isin(beyond, want).sum(), np.isin(kept, want).sum()))
    together.save(out, asked=np.array(rec, np.int32).reshape(-1, 5))
    print(name, at, f"{len(rec)} requests, {time.time() - began:.0f} s", flush=True)


def count(work, out):
    rows, over = [], []
    for name in together.CASES:
        n, beyond, wanted, lost, kept = np.concatenate([np.load(work / "cap" / name / f"{at}.npz")["asked"] for at in range(als_shops.STARTS[name])]).T
        k = beyond > 0
        over.append(k.mean())
        rows.append(f"| {name} | {len(n):,} | {np.median(n):.0f}, {n.max()} | {k.mean():.1%} | {beyond.sum():,} | {lost.sum():,} ({lost.sum() / max(beyond.sum(), 1):.3%}) | {(wanted.sum() - lost.sum()) / (n.sum() - beyond.sum()):.3%} | {lost.sum() / wanted.sum():.1%} | {kept.sum():,} |")
    sh.write(out, ["# What the limit of candidates leaves out", "", f"`cap.py count` at {sh.head()}: the requests of all bundles built every 28 days, seed 1 of ALS, `BASELINE_ALS`. A request whose sources name more than {build.RANKER_ROWS} candidates keeps those with the highest retrieval score.", "",
                   "| | requests | candidates, the median and the most | requests above the limit | candidates left out | of these bought | of those kept bought | of all bought candidates left out | that pairs and best sellers first would keep |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|", *rows, "",
                   f"Under {SHARE:.0%} of the requests are above the limit on every data set, so nothing more is measured." if max(over) < SHARE else f"On {sum(x >= SHARE for x in over)} of the seven {SHARE:.0%} of the requests or more are above the limit, so the two ways are measured."])


ASKED = 2000  # requests of a data set whose ranking is timed


def timed(name, data, shops_dir, work):
    """The rows of ASKED requests of the first bundle of a case with the limit as it is and with 768, and how long ONNX Runtime takes for either, on one thread as in the gateway, the median of five in turn, in ms. One ranker, taught with 768, scores both."""
    c, build.SEED, rows = als_shops.CASE(name, data, shops_dir, work), 1, WAYS[MORE]["RANKER_ROWS"]
    T, end, out = c.starts[0], [*c.starts[1:], c.starts[-1] + ba.SPAN][0], []
    seen = [r for r in c.rows if T - ba.EXPORT <= r[2] < end]
    export = [r for r in seen if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state, history, (train, valid) = fresh.State(seen, ix, together.YEAR), together.timed(seen, ix), rankers.slices(export)[rankers.CUTS.index(als_shops.NEWEST)]

    def sources(ts):
        return build.streamed(state, ts, sh.W, True)
    with mock.patch.object(build, "RANKER_ROWS", rows):
        asked, _ = als_shops.lessons_of(train, valid, ix, c.als, sources)
        sess = build.session(build.train_ranker(list(asked.values()), als_shops.FEATURES)[0].SerializeToString())
        vecs, _, user_vector, *_ = build.als_model(export, ix, c.als, "onnx")
        requests = [(h, ts) for u, ts, _ in ba.requests(c, T, end) if len(h := history(u, ts)[0])]
        for k in np.random.default_rng(1).permutation(len(requests))[:ASKED]:
            h, ts = requests[k]
            uv = user_vector(h)
            x = build.ranker_input(vecs.astype(np.float64), sources(ts), h, uv if uv.any() else None)[2]
            took = np.empty((5, 2))
            for r in range(5):
                for j, some in enumerate((x[: LIMIT], x)):
                    began = time.perf_counter()
                    sess.run(["score"], {"features": some})
                    took[r, j] = (time.perf_counter() - began) * 1000
            out.append((min(len(x), LIMIT), len(x), *np.median(took, 0)))
    return np.array(out)


def times(work, out, data, shops_dir):
    rows = []
    for name in together.CASES:
        x = timed(name, data, shops_dir, work)
        over = x[x[:, 1] > LIMIT]
        cells = [f"{len(some):,} | {some[:, 0].mean():.0f} | {some[:, 1].sum() / some[:, 0].sum():.2f} | {some[:, 2].mean():.2f} ms | {some[:, 3].sum() / some[:, 2].sum() - 1:+.0%}" if len(some) else "0 | | | |" for some in (x, over)]
        rows.append(f"| {name} | " + " | ".join(cells) + " |")
        print(rows[-1], flush=True)
    sh.write(out, ["# What the ranker does for more rows", "", f"`cap.py time` at {sh.head()}: up to {ASKED:,} requests of each data set's first bundle, drawn at random. ONNX Runtime scores the rows of each on one thread, as in the gateway, once up to the {LIMIT} of today and once up to 768, the median of five runs in turn. What the gateway does before, to find the candidates and their features, is not in it.", "",
                   "| | requests | rows today, the mean | times as many with 768 | time today, the mean | longer with 768 | requests above the limit | rows today | times as many | time today | longer |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|", *rows])


def lists(a):
    """als_shops.lists of a way, in effect from the requests that teach on. rankers.py cuts what its rankers learn from and rank to a number of rows of their own, which is the way's here."""
    way, *_ = a
    path = rankers.SETS["path"]
    rows = WAYS[way].get("RANKER_ROWS", build.RANKER_ROWS)
    with (mock.patch.multiple(build, **{"RANKER_ROWS": rows, **WAYS[way]}),
          mock.patch.dict(rankers.SETS, {"path": path | {"as built": path["as built"]._replace(most=rows)}})):
        return als_shops.lists(a)


def apart(a):
    """The right items of a case with each way, a mean over the seeds, by whether the request has more candidates than the limit, with seed 1 of ALS and the settings of today: the others are asked about the same candidates by each way, so what changes there is the ranker."""
    work, ways, name, half = a
    right = als_shops.asked(work, ways, name, half)[0].mean(2)
    n = np.concatenate([np.load(work / "cap" / name / f"{at}.npz")["asked"][:, 0] for at in als_shops.bundles(name, half, als_shops.STARTS[name])])
    if len(n) != len(right):
        sys.exit(f"{name}: count and lists have other requests")
    return [(right[k].sum(0), k.mean()) for k in (n <= LIMIT, n > LIMIT)]


def table(work, out, half, ways):
    ways = [TODAY, *ways]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = list(ex.map(als_shops.found, [(work, ways, [], name, half) for name in together.CASES]))
        split = list(ex.map(apart, [(work, ways, name, half) for name in together.CASES]))
    change, draws = als_shops.together_([(c, d) for _, o, *_ in by for c, d in [o["all"][2:]]])
    for j, w in enumerate(ways):
        if j and not draws[:, j].any():
            sys.exit(f"{w}: no list differs from those of today, so the way was not in effect")
    parts = {w: judged(change[j], als_shops.ends(draws)[j], {n: als_shops.ends(o["all"][3])[j] for n, o, *_ in by}, half) for j, w in enumerate(ways) if j}
    sh.write(out, [f"# Other candidates for the ranker: the bundles that {('choose', 'did not choose')[half]}", "", f"`cap.py table` at {sh.head()}. Right items of ten per 100 requests, and the change against the limit of {build.RANKER_ROWS} as it is, with its 95% interval over the customers. Each way's ranker is taught on its own candidates.", "",
                   *als_shops.tables([n for n, *_ in by], ["as it is", *ways[1:]], by),
                   "## Requests whose candidates stay the same, and those above the limit", "", "Right items with the limit as it is and the change with each way. Up to the limit a request has the same candidates with every way, so there the change is the ranker's, which other rows taught.", "",
                   "| | " + " | ".join(n for n, *_ in by) + " |", "|---|" + "---:|" * len(by),
                   *(row for k, what in enumerate(("up to the limit", "above it")) for row in (f"| {what}: the share of the requests | " + " | ".join(f"{s[k][1]:.1%}" for s in split) + " |", "| as it is | " + " | ".join(f"{s[k][0][0]:.0f}" for s in split) + " |",
                                                                                          *(f"| {w} | " + " | ".join(f"{s[k][0][j] / s[k][0][0] - 1:+.1%}" for s in split) + " |" for j, w in enumerate(ways) if j))), "",
                   "## The rule of D201", "", *(f"- {w}: " + "; ".join(f"{what} **{'holds' if ok else 'does not hold'}**" for what, ok in p) for w, p in parts.items()),
                   *([] if half else [f"- To the other half goes: {goes_on({w: change[j] for j, w in enumerate(ways) if j}, {w for w, p in parts.items() if all(ok for _, ok in p)}) or 'none'}."])])


def judged(change, end, sets, half):
    """D201: a gain on the mean, certain on the half that did not choose, and no data set that certainly loses."""
    return [("the interval of the mean lies above 0", end[0] > 0) if half else ("the mean is above 0", change > 0), ("no data set's interval lies wholly below 0", all(high >= 0 for _, high in sets.values()))]


def goes_on(change, fit):
    """D201's way for the half that did not choose: of those that fit the one with the higher mean gain, but COUNTS_FIRST if it is NEAR the other's. None if none fits."""
    if COUNTS_FIRST in fit and all(change[COUNTS_FIRST] >= change[w] - NEAR for w in fit):
        return COUNTS_FIRST
    return max(fit, key=change.get, default=None)


als_shops.SETTINGS |= {w: als_shops.SETTINGS[TODAY] for w in WAYS}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What the limit of candidates leaves out (D201).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("count", "lists", "table", "time"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step != "lists":
            s.add_argument("out", type=pathlib.Path)
        if step != "table":
            s.add_argument("--data", type=pathlib.Path, required=True)
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        if step in ("lists", "table"):
            s.add_argument("--half", type=int, choices=(0, 1), required=True)
        if step in ("lists", "table"):
            s.add_argument("--way", nargs="+", choices=[MORE, COUNTS_FIRST], default=[MORE, COUNTS_FIRST])
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "table":
        sys.exit(table(a.work, a.out, a.half, a.way))
    a.data, a.shops = a.data.resolve(), a.shops.resolve()
    if a.step == "time":
        sys.exit(times(a.work, a.out, a.data, a.shops))
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        if a.step == "count":
            list(ex.map(left_out, [(name, at, a.data, a.shops, a.work) for name in together.CASES for at in range(als_shops.STARTS[name])]))
        else:
            todo = [(w, name, at, a.data, a.shops, a.work, seed) for name in together.CASES for seed in als_shops.SEEDS[a.half] for at in als_shops.bundles(name, a.half, als_shops.STARTS[name]) for w in a.way]
            if not all(list(ex.map(lists, todo))) and not all(list(ex.map(lists, todo))):
                sys.exit("some bundles still wait for the general weights: run --half 0 first")
    if a.step == "count":
        count(a.work, a.out)
