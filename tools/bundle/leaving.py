"""When a build should leave its default setting of ALS (docs/DECISIONS.md,
D233 and after).

usage: leaving.py seen DATA WORK OUT [--set NAME...] [--jobs N] [--stop]

seen makes the bundles of D164's last run again, those that tried two settings:
X5's and Ta-Feng's with three seeds each and those of the two categories. It
notes what every customer of the newest orders would have been shown right on
either setting, so by how many standard errors the other one led. DATA holds the
files of `rankers.py confirm` and WORK what the step computes; the same command
goes on after a stop, and with --stop it ends before it counts. OUT must not
exist.
"""

import argparse
import contextlib
import csv
import json
import os
import pathlib
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import rankers
import short_histories as sh
import together

import numpy as np

CATEGORIES, SHOPS = ("Cell_Phones_and_Accessories", "Patio_Lawn_and_Garden"), again.CONFIRM  # D164's
REPORT = sh.ROOT / "bench-results/rankers/confirm-posthoc.tsv"  # what D164's run says of each bundle


def error(lead):
    """The standard error of the sum of the customers' leads, as D220 has it: the root of the sum of the squares."""
    return float(np.sqrt((np.asarray(lead, float) ** 2).sum()))


def right_of(lessons, scores):
    """The right items that every customer whom each setting looked at gets among the first ten [customer, setting]."""
    n = min(map(len, lessons))
    return np.array([[int(y[np.lexsort((ids, -s))[: build.RANKED]].sum()) for (_, y, ids, *_), s in zip(some[:n], by)] for some, by in zip(lessons, scores)], int).reshape(len(lessons), -1).T


def seen(a):
    """Builds a bundle of D164's run again as README.md has it, and keeps the choice between the two settings."""
    split, seed, out = a
    if out.exists():
        return
    began, kept, was, build.SEED = time.time(), {}, build.most_right, seed

    def noted(lessons, scores):
        got = was(lessons, scores)
        right = right_of(lessons, scores)
        if right.sum(0).tolist() != got[2]:
            sys.exit(f"{out}: the customers' right items are not those that the build counts")
        kept.update(kept=got[0], right=right, teach=[sum(y.any() and not y.all() for _, y, *_ in some) for some in lessons])
        return got
    with tempfile.TemporaryDirectory(dir=split.parent) as d, open(os.devnull, "w") as f, contextlib.redirect_stdout(f), mock.patch.object(build, "most_right", noted):
        build.main(str(split), d, "onnx", True, "Shop", **sh.SHOP)
        (made,) = pathlib.Path(d).iterdir()
        about = json.loads((made / "manifest.json").read_text())["build"]
    if about["als"] != build.TRIED[kept["kept"]][0]:
        sys.exit(f"{out}: the bundle has another setting than the choice")
    together.save(out, **kept, version=made.name, ranker=about["ranker"]["requests"])
    lead = kept["right"][:, 1] - kept["right"][:, 0]
    print(*out.parts[-2:], f"{len(lead)} customers, lead {lead.sum()}, error {error(lead):.1f}, kept {kept['kept']}, {time.time() - began:.0f} s", flush=True)


def splits(a):
    """Writes the three files of each of a category's bundles."""
    data, work, c = a
    rows, _, starts, _ = ba.of_category(data, c)
    return [(ba.split_of(work / c / str(k), rows, T), again.SEEDS[k % len(again.SEEDS)], work / "seen" / c / f"{k}.npz") for k, T in enumerate(starts)]


def reported():
    """What D164's run says of its bundles that tried two settings and of those that did not: {(data, bundle, seed): {side: row}}."""
    out = {}
    with open(REPORT, newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out.setdefault((r["data"], r["bundle"], int(r["seed"])), {})[r["builder"]] = r
    return out


def seen_table(work, out, names):
    """What each build saw, and what came of it."""
    said, rows, leads = reported(), [], {}
    for name in names:
        for f in sorted((work / "seen" / name).glob("*.npz"), key=lambda f: int(f.stem)):
            d = dict(np.load(f))
            shop, k = name in SHOPS, int(f.stem)
            seed = k if shop else again.SEEDS[k % len(again.SEEDS)]
            before, tried = (said[name, "last 28 days" if shop else str(k), seed][side] for side in ("e0b7800", "1baf05a"))
            if tried["ALS: factors, regularization, alpha"] != "{factors}, {regularization}, {alpha:g}".format(**build.TRIED[int(d["kept"])][0]):
                sys.exit(f"{name} {k}: D164's build kept another setting")
            if int(tried["requests that taught"]) != int(d["ranker"]) or shop and tried["model_version (the run kept none; empty where the bundle was not built again)"] != str(d["version"]):
                sys.exit(f"{name} {k}: this is not D164's bundle")
            lead = d["right"][:, 1] - d["right"][:, 0]
            leads.setdefault(name, []).append(lead.sum() / error(lead))
            was, now = (int(r["right, without own"]) for r in (before, tried))
            auto = [int(r["right, own auto (shops alone)"]) for r in (before, tried)] if shop else None
            rows.append(f"| {name} | {'' if shop else k} | {seed} | {len(lead):,} | {int(d['teach'][0]):,} | {d['right'][:, 0].sum():,} | {d['right'][:, 1].sum():,} | {lead.sum():+,} | {error(lead):.1f} | **{leads[name][-1]:+.1f}** | {'the other' if d['kept'] else 'the default'} | "
                        + (f"{now / was - 1:+.1%}" if was else "") + " | " + (f"{auto[1] / auto[0] - 1:+.1%}" if auto else "") + " |")
    sh.write(out, ["# What the builds of D164 saw when they chose", "", f"`leaving.py seen` at {sh.head()}: the bundles of D164's run that tried two settings of ALS, made again. A build shows each customer of its newest orders ten items by either setting, from rankers that learned from other customers, and D164's kept the setting with more right ones. "
                   "The lead is how many more the other setting, 64, 0.01, 40, shows them, and its standard error the root of the sum of the squares of the customers' leads. Every build keeps the setting that it kept in D164, X5's and Ta-Feng's have the same `model_version`, and the last two columns are that run's, with the setting kept against the default.", "",
                   "| data | bundle | seed | customers who choose | requests that teach | right with the default | with the other | lead | standard error | lead in standard errors | kept | right items in the 28 days, without `own` | with `\"auto\"` |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|", *rows, "",
                   "| data | builds | least lead in standard errors | median | largest |", "|---|---:|---:|---:|---:|", *(f"| {name} | {len(x)} | {min(x):+.1f} | {np.median(x):+.1f} | {max(x):+.1f} |" for name, x in leads.items())])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="When a build should leave its default setting of ALS (D233 and after).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("seen")
    s.add_argument("data", type=pathlib.Path)
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--set", nargs="+", choices=(*SHOPS, *CATEGORIES), default=(*SHOPS, *CATEGORIES))
    s.add_argument("--jobs", type=int, default=3)
    s.add_argument("--stop", action="store_true")
    a = p.parse_args()
    a.work = a.work.resolve()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "seen":
        again.orders_of_sets(a.data, a.work, rankers.REST)
        jobs = [(again.written(a.work, rankers.HERE, name, 1)[0] / "split", seed, a.work / "seen" / name / f"{seed}.npz") for name in SHOPS if name in a.set for seed in again.SEEDS]
        with ProcessPoolExecutor(a.jobs) as ex:
            some = [ex.submit(seen, job) for job in jobs]
            for done in ex.map(splits, [(a.data, a.work, c) for c in CATEGORIES if c in a.set]):
                some += [ex.submit(seen, job) for job in done]
            for f in some:
                f.result()
        if not a.stop:
            seen_table(a.work, a.out, a.set)
