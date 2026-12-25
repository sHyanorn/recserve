"""What was asked of D164's run after its result (docs/DECISIONS.md, D164). It
is in no rule and confirms nothing.

usage: rankers_posthoc.py DATA WORK OUT --old TREE --middle TREE --tried TREE [--at N...]

DATA and WORK are those of rankers.py confirm, whose answers in WORK it reads,
and the trees hold the three builders that it asked, the last at the commit that
registered the run. OUT.tsv gets a line for each bundle of each builder: the
requests, the right items, what the bundle says of itself and its
model_version. The run kept no bundle, so these are built again: each shop's by
every builder, a category's of --at by the middle one alone. OUT.md says whether
the builder of here gives the same bundles as the middle one, what X5's bundles
did one by one, and what two simple lists show the shops' customers, beside the
middle one's own "auto". The same command goes on after a stop.
"""

import argparse
import json
import pathlib
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import rankers
import short_histories as sh

import numpy as np

HERE, WITHOUT, AUTO = rankers.HERE, rankers.WITHOUT, rankers.AUTO


def version(a):
    """The model_version of the bundle that a tree's builder makes of the three files in split."""
    tree, split, seed, out = a
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as d:
            made = sh.bundle(tree, split, d, "Shop", seed, **sh.SHOP)
        out.write_text(made)
        print(*out.parts[-2:], made, flush=True)
    return out.read_text()


def bought_most(rows, T, sellers, filled):
    """Ten items for each customer: those that they bought most often before T, of equals the latest, then the lower ID, and in the places left the best sellers."""
    n, last, of = Counter(), {}, defaultdict(set)
    for u, i, t in rows:
        if t < T:
            n[u, i] += 1
            last[u, i] = max(t, last.get((u, i), t))
            of[u].add(i)
    return {u: filled(sorted(items, key=lambda i: (-n[u, i], -last[u, i], i))[: sh.K], sellers, ()) for u, items in of.items()}


def simple(work, name):
    """The right items of each request by BM25, with the setting that did best in the 28 days before, and by what each customer bought most."""
    to, T, users, had, bought, _ = again.written(work, HERE, name, 1)
    setting = int(np.load(work / "bm25" / name / "0.npz")["right"][:, :, :2].sum((1, 2)).argmax()) + 1  # as again.of_set
    shops, theirs = sh.load(HERE)
    known = [r for r in again.case(name, HERE, work).rows if r[2] < T]
    most = bought_most(known, T, theirs.best_sellers(shops.Input(None, T, known, [])), theirs.filled)
    return {f"BM25, setting {setting}": again.bm25(work, name, 1, np.array(users), setting)[:, :2].sum(1), "what each bought most": np.array([len(set(most[u]) & bought[u]) for u in users], float)}


def main(a):
    trees = {sh.head(tree): tree.resolve() for tree in (a.old, a.middle, a.tried)}
    (old, middle, tried), here = trees, sh.head()
    assert (old, middle) == tuple(rankers.SIDES.values()) and json.loads((a.work / "made-of.json").read_text())["new"].startswith(tried)
    sides = dict(zip(("old", "middle", "new"), trees))
    splits = {(name, "last 28 days", seed): a.work / "gateway" / name / "1/split" for name in again.CONFIRM for seed in again.SEEDS}
    splits |= {(c, k, again.SEEDS[k % len(again.SEEDS)]): a.work / c / str(k) / "split" for c in rankers.CATEGORIES for k in a.at}
    asked = [(head, *job) for job in splits for head in [*trees, here] if head in (middle, here) or job[0] in again.CONFIRM]
    with ProcessPoolExecutor(3) as ex:
        bm25 = [ex.submit(again.rival, (name, at, HERE, a.work)) for name in again.CONFIRM for at in (0, 1)]
        built = {job: ex.submit(version, (trees.get(job[0], sh.ROOT), splits[job[1:]], job[3], a.work / "versions" / job[0] / "{}-{}-{}".format(*job[1:]).replace(" ", "-"))) for job in asked}
        built = {job: f.result() for job, f in built.items()}
        for f in bm25:
            f.result()

    lines = ["data\tbundle\tseed\tbuilder\trequests\tright, without own\tright, own 5 (shops alone)\tright, own auto (shops alone)\tranker\trequests that taught\tALS: factors, regularization, alpha\tmodel_version (the run kept none; empty where the bundle was not built again)"]

    def line(name, k, seed, tag, n, right, about):
        model, taught, als = about
        lines.append("\t".join(map(str, (name, k, seed, sides[tag], n, *right, model, taught, als, built.get((sides[tag], name, k, seed), "")))))
    for c in rankers.CATEGORIES:
        some = rankers.periods(a.data, a.work, c)
        of = np.repeat(np.arange(len(some)), [sum(had) for *_, had in some])
        got = rankers.of_category(a.work, c, some, sides)
        for k in range(len(some)):
            for tag in sides:
                line(c, k, again.SEEDS[k % len(again.SEEDS)], tag, int((of == k).sum()), (int((of[got.right[WITHOUT][tag][0]] == k).sum()), "", ""), got.rankers[tag][k])
    one, text = [], []
    for name in again.CONFIRM:
        to, _, users, had, bought, _ = again.written(a.work, HERE, name, 1)
        for seed in again.SEEDS:
            d = json.loads((to / f"{seed}.json").read_text())
            right = {(tag, how): again.right_of(d[f"{tag}, {how}"], users, had, bought)[:, :2].sum(1) for tag in sides for how in again.ASKED}
            for tag in sides:
                line(name, "last 28 days", seed, tag, len(users), [int(right[tag, how].sum()) for how in again.ASKED], d[f"{tag}, ranker"])
            cells = ["{:+.1%} ({:+.1%} to {:+.1%})".format(*ba.change_of(right["middle", how], right["new", how], np.array(users))) for how in (WITHOUT, AUTO)]
            one.append(f"| {name} | {seed} | {d['new, ranker'][2]} | " + " | ".join(cells) + " |")
        got = rankers.of_shop(a.work, name, sides)
        auto = {tag: np.bincount(got.right[AUTO][tag][0], minlength=len(users)) / got.seeds for tag in ("old", "middle")}
        for what, x in simple(a.work, name).items():
            for g, (lo, hi) in rankers.GROUPS.items():
                k = (got.orders >= lo) & (got.orders <= hi)
                text.append(f"| {name} | {what} | {'one order or more' if g == 'all' else g} | {k.sum():,} | {x[k].mean():.4f} | {auto['old'][k].mean():.4f} | {auto['middle'][k].mean():.4f} | " + "{:+.1%} ({:+.1%} to {:+.1%}) |".format(*ba.change_of(x[k], auto["middle"][k], got.users[k])))
    pairs = [(job, built[(middle, *job)], built[(here, *job)]) for job in splits]
    a.out.with_suffix(".tsv").write_text("\n".join(lines) + "\n")
    sh.write(a.out.with_suffix(".md"), [
        "# Asked after D164's result", "", f"`rankers_posthoc.py` at {here}, from the answers of the run that `confirm.md` tells of. Nothing here was registered, is in a rule or confirms anything. `{a.out.with_suffix('.tsv').name}` has a line for each bundle.", "",
        f"## The bundles of {middle} and of here", "", f"`model_version` hangs on every file of a bundle but the manifest. {sum(x == y for _, x, y in pairs)} of {len(pairs)} are the same.", "",
        f"| data | bundle | seed | {middle} | {here} |", "|---|---|---:|---|---|", *(f"| {' | '.join(map(str, job))} | {x} | {y} |" for job, x, y in pairs), "",
        "## The settings of ALS that a build tried, bundle by bundle", "", f"The right items of {tried}'s bundle against {middle}'s of the same seed, all customers, with the 95% interval over {sh.RESAMPLES:,} draws of the customers. A bundle that kept 64, 0.05, 1 is {middle}'s.", "",
        "| shop | seed | kept | without own | `own` \"auto\" |", "|---|---:|---|---:|---:|", *one, "",
        "## Beside two simple lists", "", f"Right items of ten, bought before or not, for the requests of `confirm.md`: `own` \"auto\" by the builder and the gateway of {old} and of {middle}, a mean over {len(again.SEEDS)} seeds of ALS; implicit's BM25 without its filter as D194 asked it, with the setting of six that did best in the 28 days before; "
        "and the ten items that each customer had bought most often, of equals the latest. Both fill their empty places with the best sellers of 14 days.", "",
        f"| shop | list | customers with | requests | the list | \"auto\", {old} | \"auto\", {middle} | {middle} over the list |", "|---|---|---|---:|---:|---:|---:|---:|", *text])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What was asked of D164's run after its result.")
    p.add_argument("data", type=pathlib.Path)
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path, help="the two files' name without an ending")
    for tree in ("old", "middle", "tried"):
        p.add_argument(f"--{tree}", type=pathlib.Path, required=True, metavar="TREE")
    p.add_argument("--at", nargs="+", type=int, default=[0, 7, 14], metavar="N", help="the bundles of each category that are built again")
    a = p.parse_args()
    a.data, a.work = a.data.resolve(), a.work.resolve()
    main(a)
