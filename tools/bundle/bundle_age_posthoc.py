"""What was asked of D146's run after its result (docs/DECISIONS.md, D147):
where a bundle that is kept loses on the items that were new when it was
built, and what a new bundle does in an older gateway.

usage: bundle_age_posthoc.py DATA WORK OUT --old TREE

DATA, WORK and TREE are those of bundle_age.py confirm, whose answers in WORK
it reads. It replays the requests for those items on the kept bundles, holds
the replay against the gateways' answers, and asks the gateway of TREE again
with this tree's bundles of seed 1. The same command goes on after a stop.
"""

import argparse
import json
import multiprocessing
import os
import pathlib
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as b
import own
import short_histories as sh

import numpy as np

CATEGORIES, SEEDS = b.CATEGORIES, b.SEEDS
KINDS = ("in the oldest file", "since the oldest file", "not in the bundle")
SHOWN = ("before D140", "length 1 alone", "no rerank alone", "both, D140", b.CHOSEN)


class Run:
    """A category of D146's run: its events and requests, and the files of its bundles."""

    def __init__(self, data, work, c):
        self.c, self.at = c, work / c
        self.rows, first, self.starts, had = b.of_category(data, c)
        self.events, self.had = self.rows[first:], had
        self.files = [self.at / str(k) / "split" for k in range(len(self.starts))]
        self.asked = [e for e, h in zip(self.events, had) if h]
        self.period = np.searchsorted(self.starts, [t for _, _, t in self.asked], side="right") - 1
        self.users = np.array([f"{c} {u}" for u, _, _ in self.asked])
        self.oldest, self.held = ([{i for s in splits for _, i, _ in build.read_split(f, s, "Shop")} for f in self.files] for splits in (("train",), ("train", "valid", "test")))

    def kind(self, anew):
        """The place in KINDS of each request's item, for bundles built anew or for the first."""
        return np.array([0 if i in self.oldest[k] else 1 if i in self.held[k] else 2 for (_, i, _), k in zip(self.asked, self.period if anew else np.zeros_like(self.period))])

    def right(self, name, seed, anew):
        got = json.loads((self.at / f"{name}-{seed}-0.json").read_text())
        if anew:
            got = got[: int((self.period == 0).sum())] + [a for k in range(1, len(self.starts)) for a in json.loads((self.at / f"{name}-{seed}-{k}.json").read_text())]
        return np.array([i in top for (_, i, _), top in zip(self.asked, got, strict=True)], float)

    def mean(self, name, anew):
        return np.mean([self.right(name, seed, anew) for seed in SEEDS], 0)


def replayed(run, work):
    """The right items of the replay for the requests whose item was first sold since the oldest file of the kept bundle, {system: a value for each}, a mean over the seeds."""
    case = b.Case(run.rows, run.starts, False, build.BASELINE_ALS, kept=(0,))
    wanted = {r for r, k in zip(run.asked, run.kind(False)) if k == 1}
    b.case = lambda *_: case  # the workers are forked, so they have these two
    b.requests = lambda c, start, end: [(u, t, {i}) for u, i, t in c.rows if start <= t < end and (u, i, t) in wanted]
    jobs = [(run.c, 0, seed, None, None, work / "replay", which) for seed in SEEDS for which in ("80", "100")]
    with ProcessPoolExecutor(3, multiprocessing.get_context("fork")) as ex:
        list(ex.map(b.built, jobs))
        list(ex.map(b.scored, [work / "replay" / run.c / str(seed) / "0.80.npz" for seed in SEEDS]))
    of = [np.load(work / "replay" / run.c / str(seed) / "0.right.npz") for seed in SEEDS]
    systems = of[0]["systems"].tolist()
    return {s: np.mean([d["right"][:, systems.index(s)].sum(1) for d in of], 0) for s in SHOWN}, of[0]["user"]


def wanted(run):
    """Of the items that the requests want, those of the kept bundle's oldest file and those first sold since, each as often as it is
    wanted: the medians of the vector's length, of the buyers at the build and of those after it."""
    rows = [r for s in ("train", "valid", "test") for r in build.read_split(run.files[0], s, "Shop")]
    ix = {i: n for n, i in enumerate(sorted(run.held[0]), 1)}
    build.SEED = SEEDS[0]
    norm = np.linalg.norm(build.als_vectors(rows, ix, build.BASELINE_ALS), axis=1)
    then, after = (np.bincount([ix[i] for _, i in {(u, i) for u, i, _ in some if i in ix}], minlength=len(norm)) for some in (rows, run.events))
    kind = run.kind(False)
    items = [np.array([ix[i] for (_, i, _), k in zip(run.asked, kind) if k == j]) for j in (0, 1)]
    return [[np.median(x[at]) for x in (norm, then, after)] for at in items]


def worth(run, work, seed):
    """What the vector of a wanted item that was first sold since the oldest file does in the ranker of D140, where the item is a candidate
    without it and with it: the mean change of its score, that of the tenth score of the same requests, and the ranker's weights
    of vector_score, item_norm and last_item_cosine."""
    build.SEED = seed
    without, with_ = (np.load(work / "replay" / run.c / str(seed) / f"0.{which}.npz") for which in ("80", "100"))
    ends = np.concatenate([[0], np.cumsum(without["tn"])])
    x, y = without["tx"], without["ty"]
    w, _ = b.fitted([(x[i:j], y[i:j], n) for i, j, n in zip(ends, ends[1:], without["tlength"])], b.unit)
    scores = []
    for d in (without, with_):
        n, of = d["n"], {}
        score = b.unit(d["x"].astype(np.float64), np.repeat(d["length"], n)) @ w
        for q, (i, j) in enumerate(zip(np.cumsum(n) - n, np.cumsum(n))):
            if (right := d["right"][i:j]).any() and j - i >= sh.K:
                of[q] = score[i:j][right][0], np.partition(score[i:j], -sh.K)[-sh.K]
        scores.append(of)
    both = sorted(set(scores[0]) & set(scores[1]))
    own_, tenth = (np.array([scores[1][q] for q in both]) - np.array([scores[0][q] for q in both])).mean(0)
    return own_, tenth, w[b.V], w[b.N], w[b.L]


def in_the_old_gateway(runs, work, old):
    """This tree's bundles of seed 1 in the gateway of old, asked as confirm asks."""
    def one(job):
        run, k = job
        path = run.at / f"new-in-old-{SEEDS[0]}-{k}.json"
        if path.exists():
            return
        times = [t for _, _, t in run.events]
        here = slice(np.searchsorted(times, run.starts[k]), len(times) if k in (0, len(run.starts) - 1) else np.searchsorted(times, run.starts[k + 1]))
        with tempfile.TemporaryDirectory(dir=work) as d:
            at = pathlib.Path(d)
            version = sh.bundle(sh.ROOT, run.files[k], at / "bundle", "Shop", SEEDS[0], **sh.SHOP)
            got = b.replayed(old, at, version, own.preloads(run.files[k]), run.events[here], run.had[here])
        path.with_suffix(".new").write_text(json.dumps(got))
        path.with_suffix(".new").rename(path)
        print(run.c, path.name, version, flush=True)
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(one, [(run, k) for k in range(max(len(r.starts) for r in runs)) for run in runs if k < len(run.starts)]))


def row(name, before, after, users):
    share, low, high = b.change_of(before, after, users)
    return f"| {name} | {len(users):,} | {len(set(users)):,} | {before.mean():.4f} | {after.mean():.4f} | {share:+.1%} | {low:+.1%} to {high:+.1%} |"


def main(data, work, out, old):
    runs, commit = [Run(data, work, c) for c in CATEGORIES], sh.head()
    head = ["| | requests | customers | before | after | change | 95% |", "|---|---:|---:|---:|---:|---:|---|"]
    text = ["# What was asked of D146's run after its result", "",
            f"`bundle_age_posthoc.py` at {commit} against {sh.head(old)}, on the answers of `confirm.md`. Post hoc: these questions came from the result and from its review, and confirm nothing. "
            f"95% intervals over {sh.RESAMPLES:,} draws of the customers, seed {sh.SEED}."]
    for anew in (False, True):
        text += ["", f"## By category and by when the item was first sold, a bundle {'built anew every 28 days' if anew else 'kept from the first day on'}, a mean over three seeds", "", *head]
        for run in runs:
            kind, before, after = run.kind(anew), run.mean("old", anew), run.mean("new", anew)
            text += [row(f"{run.c}, items {KINDS[j]}", before[kind == j], after[kind == j], run.users[kind == j]) for j in (0, 1)]
    text += ["", "## The halves, for the items first sold since the oldest file, with a kept bundle", "",
             "The replay of `bundle_age.py`, right items per 100 requests, a mean over three seeds. Requests of customers whose items the bundle does not hold are left out: every system gives them the same best sellers.", "",
             "| | requests | " + " | ".join(SHOWN) + " | gateways, before | after |", "|---|---:|" + "---:|" * (len(SHOWN) + 2)]
    for run in runs:
        right, users = replayed(run, work)
        history = b.histories(run.rows, {i: n for n, i in enumerate(sorted(run.held[0]), 1)}, 365 * b.DAY)
        same = [q for q in np.flatnonzero(run.kind(False) == 1) if history(run.asked[q][0], run.asked[q][2])]
        if [run.asked[q][0] for q in same] != users.tolist():
            sys.exit(f"{run.c}: the replay's requests are not the gateways'")
        text.append(f"| {run.c} | {len(users):,} | " + " | ".join(f"{r.mean() * 100:.2f}" for r in right.values())
                    + f" | {run.mean('old', False)[same].mean() * 100:.2f} | {run.mean('new', False)[same].mean() * 100:.2f} |")
    text += ["", "## The items that the requests want, with the kept bundle of seed 1", "", "Medians over the requests.", "", "| | length of the vector | buyers up to the build | after it |", "|---|---:|---:|---:|"]
    for run in runs:
        text += [f"| {run.c}, items {what} | {length:.3f} | {then:.0f} | {after:.0f} |" for what, (length, then, after) in zip(KINDS, wanted(run))]
    text += ["", "## What its vector is worth to a wanted item first sold since the oldest file", "",
             "In the ranker's score, with a kept bundle, by D145's vectors against none, a mean over the requests that have the item among their candidates both ways. It rises in the list where its score rises by more than the tenth.", "",
             "| | seed | its score | the tenth score | weight of vector_score | of item_norm | of last_item_cosine |", "|---|---:|---:|---:|---:|---:|---:|"]
    for run in runs:
        text += [f"| {run.c} | {seed} | " + " | ".join(f"{v:+.2f}" for v in worth(run, work, seed)) + " |" for seed in SEEDS]
    in_the_old_gateway(runs, work, old)
    text += ["", f"## A new bundle in the gateway of {sh.head(old)}, seed 1", "", "Before is that gateway with its own builder's bundles, after the same gateway with this tree's.", "", *head]
    for anew in (False, True):
        before, mixed, after = (np.concatenate([run.right(name, SEEDS[0], anew) for run in runs]) for name in ("old", "new-in-old", "new"))
        users, how = np.concatenate([run.users for run in runs]), "built anew" if anew else "kept"
        text += [row(f"{how}, new bundle in the old gateway", before, mixed, users), row(f"{how}, both new", before, after, users)]
    sh.write(out, text)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What was asked of D146's run after its result.")
    p.add_argument("data", type=pathlib.Path)
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    main(a.data.resolve(), a.work.resolve(), a.out, a.old.resolve())
