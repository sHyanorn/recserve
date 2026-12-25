"""Which ALS settings a shop's vectors should have, now that the ranker is trees,
and whether a build should try several (docs/DECISIONS.md, D199 to D203).

usage: als_shops.py lists WORK --data DATA --shops DIR --half 0|1 [--setting N...] [--case NAME...]
       als_shops.py small WORK --data DATA --shops DIR --setting N... [--of N]
       als_shops.py cost WORK [--setting N...] [--rounds N]
       als_shops.py choose WORK OUT [--setting N...]
       als_shops.py count WORK OUT --default N --tried N...
       als_shops.py smalls WORK OUT --default N --tried N...
       als_shops.py costs WORK OUT
       als_shops.py weights WORK OUT
       als_shops.py numbering WORK OUT --shops DIR

DATA, DIR, WORK and the cases are those of rankers.py. lists runs the path of
rankers.py, unchanged, once for each of SETTINGS: its bundles, its requests
and the ranker that build.py puts into a bundle, taught anew on the setting's
vectors. Beside the lists it keeps what a build that tries several settings
would judge them by: how many of the items that the customers of the newest
tenth bought are among the ten that a ranker shows which learned from the other
half of these customers. Half 0, every other bundle from the first with seed 1,
chooses, and half 1, the others with the seeds 1 to 3, is counted once after
that. choose and count write the tables of the halves and what D199's rule
makes of them. small draws shops as rankers.py small does and asks each
setting's bundle, smalls writes that down. cost times the build of a made-up
shop of 30,000 customers. weights writes down the general weights of the linear
ranker on each setting's vectors, which build.TRIED has. numbering gives the items
of one shop other IDs and writes which of build.TRIED's settings its builds then
keep. The same command goes on after a stop. OUT must not exist.
"""

import argparse
import contextlib
import functools
import itertools
import json
import os
import pathlib
import resource
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import build_time
import bundle_age as ba
import fresh
import rankers
import short_histories as sh
import split
import together

import numpy as np

# The registration's six (docs/registration/shop-comparison.md, section 6), the first being build.BASELINE_ALS, and the six that D199 added after bench-results/als/first-six.md.
SETTINGS = {n: {"factors": f, "regularization": r, "alpha": a, "iterations": 15} for n, (f, r, a) in {
    1: (64, .05, 1.), 2: (64, .01, 10.), 3: (64, .01, 40.), 4: (128, .01, 10.), 5: (128, .01, 40.), 6: (256, .01, 100.),
    7: (64, .01, 2.), 8: (64, .01, 4.), 9: (128, .01, 4.), 10: (128, .01, 20.), 11: (32, .01, 40.), 12: (128, .01, 100.)}.items()}
SEEDS = {0: (1,), 1: (1, 2, 3)}  # of ALS, by half
WORTH = .02  # the least that a build has to find by trying several settings, over the default and over one better default
THIRD = .01  # and by a third setting over two
BADLY = .1  # the share of small shops in which it may be certainly worse than the default
FEATURES = len(rankers.TREES.columns)
NEWEST = .9  # the cut of rankers.CUTS whose newer events teach the ranker
CASE = functools.lru_cache(1)(together.case)


def name_of(n):
    return "{}: {factors}, {regularization:g}, {alpha:g}".format(n, **SETTINGS[n])


def bundles(name, half, starts):
    return [at for at in range(starts) if at % 2 == half]


# One setting along the path of rankers.py


class Waits(Exception):
    """A bundle whose ranker is drawn to the general weights, before these are there."""


class Fits:
    """build.als_vectors, which notes the settings and the newest event of every fit."""

    def __init__(self):
        self.fit, self.made = build.als_vectors, []

    def __call__(self, rows, ix, als, matrix=None):
        self.made.append((als, max(t for *_, t in rows)))
        return self.fit(rows, ix, als, matrix)


def lessons_of(train, valid, ix, als, sources, most=float("inf")):
    """What teaches the ranker of a setting, as build.py asks it: the requests that teach, and those of everyone with a history who was looked at."""
    vecs, _, user_vector, *_ = build.als_model(train, ix, als, "onnx")
    lessons = {}
    asked = build.ranker_queries(vecs, sources, build.sequences(train, ix), valid, ix, user_vector, build.retained(train, ix, together.YEAR), most, lessons)
    return asked, lessons


def tried(lessons):
    """How many right items each customer of the lessons would be shown among ten by a ranker that learned from the other half of them."""
    scores = build.unseen_scores(list(lessons.values()), FEATURES) if lessons else []
    return np.array([y[np.lexsort((ids, -s))[: sh.K]].sum() for (_, y, ids, *_), s in zip(lessons.values(), scores)], int)


class Built(rankers.Built):
    """rankers.py's, which also keeps what a build would judge the setting by and, of the bundles that choose, the weights of the linear ranker."""

    def __init__(self, name, at, data, shops_dir, work, cuts):
        self.stem, self.to = f"{name}/{build.SEED}-{at}.npz", work
        super().__init__(name, at, data, shops_dir, work, cuts)

    def teachers(self, train, valid):
        asked, lessons = lessons_of(train, valid, self.ix, self.case.als, self.sources)
        x, y = (np.concatenate([q[k] for q in asked.values()]) for k in (0, 1))
        weights = rankers.softmax(x.astype(np.float64), y, np.array([len(q[1]) for q in asked.values()]))(np.eye(FEATURES))  # rankers.weights_of
        together.save(self.to / "weights" / self.stem, weights=weights)
        if len(asked) < build.LEAST and np.isnan(build.GENERAL).any():
            raise Waits
        together.save(self.to / "own" / self.stem, user=np.array(list(lessons)), right=tried(lessons), teach=len(asked), labels_from=min(t for *_, t in valid))
        return [(rankers.placed(x), y) for x, y, *_ in asked.values()]


def general(work, n, but=None):
    """The weights that the linear ranker is drawn to with a setting: the mean of those that the data sets, but one, teach on its own vectors, by the bundles that choose. No numbers before all of them are there."""
    means = []
    for name in together.CASES:
        some = [work / str(n) / "weights" / name / f"1-{at}.npz" for at in bundles(name, 0, STARTS[name])]
        if not all(f.exists() for f in some):
            return [np.nan] * FEATURES
        if name != but:
            means.append(np.mean([np.load(f)["weights"] for f in some], 0))
    return (np.round(np.mean(means, 0), 2) + 0).tolist()


def weights(work, out):
    """general's numbers with each setting, and what each data set teaches with those that build.py tries."""
    rows, every = [], {n: general(work, n) for n in SETTINGS}
    for als, _ in build.TRIED:
        n = next(n for n in SETTINGS if SETTINGS[n] == als)
        rows += ["", f"## Setting {name_of(n)}, by data set", "", HEAD]
        rows += [f"| {name} | " + " | ".join(f"{x:.2f}" for x in np.round(np.mean([np.load(work / str(n) / "weights" / name / f"1-{at}.npz")["weights"] for at in bundles(name, 0, STARTS[name])], 0), 2) + 0.) + " |" for name in together.CASES]
    sh.write(out, ["# The general weights of the linear ranker by ALS's setting", "", f"`als_shops.py weights` at {sh.head()}: what a linear ranker learns from the newest tenth of the orders, on vectors of factors, regularization, alpha, a mean over the seven data sets of the mean over the bundles that chose. build.py draws the ranker of a small shop to them.", "",
                   HEAD, *(f"| {name_of(n)} | " + " | ".join(f"{x:.2f}" for x in w) + " |" for n, w in every.items()), *rows])


HEAD = "| | " + " | ".join(build.RANKER_FEATURES + build.RECENCY_FEATURES) + " |\n|---|" + "---:|" * FEATURES
STARTS = {"Video_Games": 15, "Musical_Instruments": 15, "Baby_Products": 15, "Industrial_and_Scientific": 15, "uci": 16, "electronics": 6, "cosmetics": 2}  # bundles of a case


def lists(a):
    """rankers.path with the vectors of one setting, and whether it is done."""
    n, name, at, data, shops_dir, work, seed = a
    to, als, fits = work / str(n), SETTINGS[n], Fits()
    out = to / "path" / name / f"{seed}-{at}.npz"
    if out.exists():
        return True
    case = CASE(name, data, shops_dir, work)._replace(als=als)
    if len(case.starts) != STARTS[name]:
        sys.exit(f"{name} has {len(case.starts)} bundles, not {STARTS[name]}")
    with (mock.patch.object(together, "case", lambda *_: case), mock.patch.object(rankers, "Built", Built), mock.patch.object(build, "als_vectors", fits),
          mock.patch.object(build, "GENERAL", general(work, n)), mock.patch.dict(rankers.SETS, {"path": {"as built": rankers.SETS["path"]["as built"]}})):
        try:
            rankers.path((name, at, data, shops_dir, to, seed, False, "path"))
        except Waits:
            return False
    if wrong := misfits(fits.made, als, np.load(to / "own" / name / out.name)["labels_from"], case.starts[at]):
        out.unlink()
        sys.exit(f"setting {n}, {name} {seed}-{at}: {wrong}")
    return True


def misfits(made, als, labels_from, T):
    """What is wrong with the fits of one bundle: other settings than als, vectors that have seen the orders that teach the ranker, or any from the build's time T on. None if nothing is."""
    if any(other != als for other, _ in made):
        return "vectors of another setting"
    if len(made) != 2:
        return f"{len(made)} fits in place of 2"
    if not made[0][1] < labels_from < T:
        return "the vectors that teach the ranker have seen its labels"
    if not labels_from <= made[1][1] < T:
        return "the bundle's vectors end elsewhere than at the build"
    return None


def numbered(a):
    """lists for the shop of rankers.NUMBERED with its items under other IDs, and the general weights that build.py has for the setting."""
    n, draw, at, shops_dir, work = a
    shops, _ = sh.load(shops_dir)
    inputs, known = shops.inputs, next(w for als, w in build.TRIED if als == SETTINGS[n])
    with mock.patch.object(shops, "inputs", lambda rows, cut, _: inputs(rows, cut, int(draw))), mock.patch.dict(globals(), general=lambda *_: known):
        lists((n, rankers.NUMBERED, at, None, shops_dir, work / "numbering" / draw, 1))


def numbering(work, out, shops_dir):
    """Which setting the builds of that shop keep under each numbering, and what its customers find."""
    name, tried_, draws = rankers.NUMBERED, [n for als, _ in build.TRIED for n in SETTINGS if SETTINGS[n] == als], [d for d in rankers.DRAWS if d.isdigit()]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        jobs = [(n, draw, at, shops_dir, work) for draw in draws for at in range(STARTS[name]) for n in tried_]
        for some in (jobs[:: len(jobs) // len(draws)], jobs):  # the first of a draw writes its lines, which the others read
            list(ex.map(numbered, some))
    rows, every = [], []
    for draw in draws:
        found, kept = [], 0
        for at in range(STARTS[name]):
            own, some = ([dict(np.load(work / "numbering" / draw / str(n) / kind / name / f"1-{at}.npz")) for n in tried_] for kind in ("own", "path"))
            n = picked([int(o["right"].sum()) for o in own], tried_, tried_)
            kept += n != tried_[0]
            found.append((some[0]["user"], *(d["right"].sum((1, 2)).astype(float) for d in (some[0], some[tried_.index(n)]))))
        every.append((rankers.DRAWS[draw], STARTS[name], kept, *map(np.concatenate, zip(*found))))
    every.append(("all", sum(e[1] for e in every), sum(e[2] for e in every), *(np.concatenate([e[k] for e in every]) for k in (3, 4, 5))))
    for what, builds, kept, users, one, both in every:
        change, *end = ba.change_of(one, both, users)
        rows.append(f"| {what} | {kept} of {builds} | {one.sum():,.0f} | {both.sum():,.0f} | {change:+.2%} ({end[0]:+.2%} to {end[1]:+.2%}) |")
    sh.write(out, [f"# The settings that `{name}`'s builds keep with its items numbered otherwise", "", f"`als_shops.py numbering` at {sh.head()}: the same orders, the {STARTS[name]} bundles built every 28 days, ALS's seed 1, and the items under other IDs. An ID says from which numbers ALS starts and orders equals. "
                   f"Right items of ten in the 28 days after each build, with setting {name_of(tried_[0])}, `BASELINE_ALS`, and as the builds chose between it and {name_of(tried_[1])}, with the 95% interval of the change over {sh.RESAMPLES:,} draws of the customers.", "",
                   f"| | builds that kept {name_of(tried_[1])} | right with `BASELINE_ALS` | right as built | change |", "|---|---:|---:|---:|---:|", *rows])


# What the settings find


def asked(work, settings, name, half):
    """Of a half's bundles of a case: the right items [request, setting, seed], what is known of the requests, the lists {setting: [each bundle's]}, and the right items on the build's own newest orders {(seed, bundle): of each setting}."""
    seeds, ats = SEEDS[half], bundles(name, half, STARTS[name])
    right, about, shown, own = [], None, {n: [] for n in settings}, {}
    for seed in seeds:
        parts = []
        for at in ats:
            files = [work / str(n) / "path" / name / f"{seed}-{at}.npz" for n in settings]
            some = [dict(np.load(f)) for f in files]
            looked = [dict(np.load(work / str(n) / "own" / name / f.name)) for n, f in zip(settings, files)]
            for d, o in zip(some[1:], looked[1:]):  # each setting was asked the same
                if not (all(np.array_equal(d[k], some[0][k]) for k in ("user", "period", "orders", "wanted")) and np.array_equal(o["user"], looked[0]["user"])):
                    sys.exit(f"{name} {seed}-{at}: the settings were asked for different requests")
            parts.append((np.stack([d["right"].sum((1, 2)) for d in some], 1), some[0]))
            own[seed, at] = [int(o["right"].sum()) for o in looked]
            for n, d in zip(settings, some):
                shown[n].append(d["lists"][:, 0])
        right.append(np.concatenate([x for x, _ in parts]))
        about = {k: np.concatenate([d[k] for _, d in parts]) for k in ("user", "period", "orders")}
    return np.stack(right, 2).astype(float), about, shown, own


def picked(own, settings, subset):
    """The setting of subset that a build keeps: the most right items on its own newest orders, of equals the first."""
    return max(subset, key=lambda n: (own[settings.index(n)], -subset.index(n)))


def trying(right, about, own, settings, subset, half):
    """The right items [request, seed] of builds that try the settings of subset, and of each build the setting that it kept and how many more right items than the first setting's that found in its 28 days."""
    out, kept = np.zeros((right.shape[0], right.shape[2])), []
    for (seed, at), counts in own.items():
        n, rows, s = picked(counts, settings, subset), about["period"] == at, SEEDS[half].index(seed)
        out[rows, s] = right[rows, settings.index(n), s]
        kept.append((n, (out[rows, s] - right[rows, settings.index(subset[0]), s]).sum()))
    return out, kept


def drawn(x, users):
    """The change of each column against the first, and the same in each draw of the customers."""
    some = sh.resampled(list(x.T), users)
    return x.sum(0) / x[:, 0].sum() - 1, (some - some[:, :1]) / x[:, 0].mean()


def together_(by_case):
    """The mean over the data sets of the changes and of their draws, each set's draws in an order of its own."""
    rng = np.random.default_rng(sh.SEED)
    return np.mean([c for c, _ in by_case], 0), np.mean([d[rng.permutation(len(d))] for _, d in by_case], 0)


def ends(draws):
    return np.percentile(draws, [2.5, 97.5], axis=0).T


def cell(change, end):
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(change, *end)


GROUPS = {k: together.GROUPS[k] for k in ("all", "one order", "several orders")}
MEAN = "the mean of the seven"


def changes(a):
    """The change of builds that try the settings of each of subsets, in a case, against setting 1."""
    work, settings, subsets, name, half = a
    right, about, _, own = asked(work, settings, name, half)
    return [trying(right, about, own, settings, subset, half)[0].sum() / right[:, settings.index(1)].sum() - 1 for subset in subsets]


def found(a):
    """What each setting, and builds that try the settings of each of subsets, find in a case: {group: (requests, right items per 100, changes, draws)}, how alike the lists are, and what trying says of each build."""
    work, settings, subsets, name, half = a
    right, about, shown, own = asked(work, settings, name, half)
    columns, kept = [right.mean(2)], []
    for subset in subsets:
        x, k = trying(right, about, own, settings, subset, half)
        columns.append(x.mean(1)[:, None])
        kept.append(k)
    x, out = np.concatenate(columns, 1), {}
    for group, which in GROUPS.items():
        k = which(about)
        out[group] = int(k.sum()), x[k].mean(0) * 100, *drawn(x[k], about["user"][k])
    alike = [np.average([together.alike([l[l > 0]]) for l in some], axis=0, weights=[len(l) for l in some]) for some in shown.values()]
    return name, out, alike, kept


def tables(heads, rows, by):
    """For each group the right items and changes of the rows, and the mean over the data sets."""
    text = []
    for group in GROUPS:
        every = together_([(c, d) for _, out, *_ in by for c, d in [out[group][2:]]])
        text += [f"## {group[0].upper()}{group[1:]}", "", f"| | {MEAN} | " + " | ".join(heads) + " |", "|---|" + "---|" * (len(heads) + 1), "| requests | | " + " | ".join(f"{out[group][0]:,}" for _, out, *_ in by) + " |"]
        for j, row in enumerate(rows):
            cells = [f"{out[group][1][j]:.2f}" + (f", {cell(out[group][2][j], ends(out[group][3])[j])}" if j else "") for _, out, *_ in by]
            text.append(f"| {row} | " + (cell(every[0][j], ends(every[1])[j]) if j else "") + " | " + " | ".join(cells) + " |")
        text.append("")
    return text


def about_lists(settings, by):
    return ["## How alike the lists are", "", "The share of all places that the ten commonest items hold, and the number of items shown, a mean over the bundles.", "",
            "| | " + " | ".join(n for n, *_ in by) + " |", "|---|" + "---|" * len(by), *(f"| {name_of(n)} | " + " | ".join("{:.1%}, {:.0f}".format(*alike[j]) for _, _, alike, *_ in by) + " |" for j, n in enumerate(settings)), ""]


def named(subset):
    return "the build tries " + ", ".join(map(str, subset))


HOW = "factors, regularization, alpha. Right items of ten per 100 requests, and the change against setting 1, `BASELINE_ALS`, with its 95% interval over the customers. The mean gives each data set the same weight."


def choose(work, out, settings):
    """The half that chooses: the settings, D199's candidate for a default, and its candidate for a build that tries several."""
    subsets = [(1, *more) for k in (1, 2) for more in itertools.combinations([n for n in settings if n != 1], k)]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        several = dict(zip(subsets, np.mean(list(ex.map(changes, [(work, settings, subsets, name, 0) for name in together.CASES])), 0)))
        best = sorted(several, key=lambda s: -several[s])[:10]
        by = list(ex.map(found, [(work, settings, best, name, 0) for name in together.CASES]))
    change, draws = together_([(c, d) for _, o, *_ in by for c, d in [o["all"][2:]]])
    lost = {n: [name for name, o, *_ in by if ends(o["all"][3])[j][1] < 0] for j, n in enumerate(settings)}
    default = candidate({n: change[j] for j, n in enumerate(settings)}, lost)
    build_ = trial(several)
    sh.write(out, ["# ALS's settings with the ranker of trees: the bundles that choose", "", f"`als_shops.py choose` at {sh.head()}: every other of the bundles built every 28 days, from the first, seed 1 of ALS. A setting is {HOW}", "",
                   *tables([n for n, *_ in by], [name_of(n) for n in settings], by), *about_lists(settings, by),
                   "## Builds that try several settings", "", "Each keeps the setting with the most right items on its own newest orders, which taught the rankers. The ten best of all sets of setting 1 with one or two others, by the mean over the data sets.", "",
                   "| settings | the mean | " + " | ".join(n for n, *_ in by) + " |", "|---|---|" + "---:|" * len(by),
                   *(f"| {', '.join(map(str, s))} | {cell(several[s], ends(draws)[len(settings) + best.index(s)])} | " + " | ".join(f"{o['all'][2][len(settings) + best.index(s)]:+.1%}" for _, o, *_ in by) + " |" for s in best), "",
                   "## What D199's rule takes to the other half", "",
                   f"- As the default of every shop: {'setting ' + str(default) if default else 'none'}. " + ("" if all(not v for v in lost.values()) else "Out, for a data set whose interval lies wholly below 0: " + "; ".join(f"{n} ({', '.join(v)})" for n, v in lost.items() if v) + "."),
                   f"- For a build that tries several: {', '.join(map(str, build_)) if build_ else 'none'}."])


def candidate(change, lost):
    """D199's candidate for a default: of the settings that certainly lose on no data set the one with the highest mean, if it is above 0."""
    left = [n for n in change if n != 1 and not lost[n]]
    best = max(left, key=lambda n: change[n], default=None)
    return best if best and change[best] > 0 else None


def trial(change):
    """D199's candidate for a build that tries several: the best two settings, or the best three if they find THIRD more. None if they find nothing."""
    two, three = (max((s for s in change if len(s) == k), key=lambda s: change[s], default=None) for k in (2, 3))
    best = three if three and (1 + change[three]) / (1 + change[two]) - 1 >= THIRD else two
    return best if best and change[best] > 0 else None


def judged(mean, sets, small, least=0.):
    """The parts of D199's rule that a default and a build that tries several have in common, given the change with its interval of the mean, {data set: interval} and the interval in small shops."""
    change, (low, _) = mean
    parts = [("the interval of the mean lies above 0", low > 0)] + ([(f"the mean is {least:.0%} or more", change >= least)] if least else [])
    return parts + [(f"{name}: the interval does not lie wholly below 0", high >= 0) for name, (_, high) in sets.items()] + [("small shops: the interval does not lie wholly below 0", small[1] >= 0)]


def count(work, out, default, several):
    """The half that did not choose, once, with the small shops, and what D199's rule says."""
    settings = counted(work)
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        by = list(ex.map(found, [(work, settings, [several], name, 1) for name in together.CASES]))
    change, draws = together_([(c, d) for _, o, *_ in by for c, d in [o["all"][2:]]])
    small = small_changes(work, default, several)
    rows, text = [name_of(n) for n in settings], []
    holds = {}
    for what, j, tiny in ((f"setting {default}", settings.index(default), small["default"]), (named(several), len(settings), small["several"])):
        parts = judged((change[j], ends(draws)[j]), {n: ends(o["all"][3])[j] for n, o, *_ in by}, tiny[1], 0. if j < len(settings) else WORTH)
        if j == len(settings):
            parts.append((f"certainly worse than the default in at most {BADLY:.0%} of the small shops: {small['badly']:.1%}", small["badly"] <= BADLY))
        holds[what] = all(ok for _, ok in parts)
        text += [f"### {what[0].upper()}{what[1:]}", "", f"The mean over the seven: {cell(change[j], ends(draws)[j])}. Small shops: {cell(*tiny)}.", "", *(f"- {part}: **{'holds' if ok else 'does not hold'}**" for part, ok in parts), ""]
    a, b = holds.values()
    j = settings.index(default)
    over = (1 + change[-1]) / (1 + change[j]) - 1, ends((draws[:, -1] - draws[:, j]) / (1 + change[j]))
    answer = ("b" if over[0] >= WORTH and over[1][0] > 0 else "a") if a and b else "a" if a else "b" if b else "c"
    sh.write(out, ["# ALS's settings with the ranker of trees: the bundles that did not choose", "", f"`als_shops.py count` at {sh.head()}: the other bundles, a mean over the seeds 1 to 3 of ALS, counted once. A setting is {HOW}", "",
                   *tables([n for n, *_ in by], [*rows, named(several)], by), *about_lists(settings, by),
                   "## What the builds that try several kept", "", "| | " + " | ".join(n for n, *_ in by) + " |", "|---|" + "---|" * len(by),
                   *(f"| {name_of(n)} | " + " | ".join(f"{sum(k == n for k, _ in kept[0])} of {len(kept[0])}" for *_, kept in by) + " |" for n in several),
                   *(f"| {what} right items than setting 1 in its 28 days | " + " | ".join(str(sum(sign * more > 0 for _, more in kept[0])) for *_, kept in by) + " |" for what, sign in (("fewer", -1), ("more", 1))), "",
                   "## The rule of D199", "", *text, f"The build that tries several over setting {default}: {cell(*over)}.", "", f"The rule says **{answer}**."])


def counted(work):
    """The settings whose lists of the half that did not choose are all there."""
    return [n for n in SETTINGS if all((work / str(n) / "path" / name / f"{seed}-{at}.npz").exists() for name in together.CASES for at in bundles(name, 1, STARTS[name]) for seed in SEEDS[1])]


# Small shops


def small(a):
    """What the bundles of a shop of so many customers of a case find with each setting, for others' requests and for its own, and on the newest orders of the shop. The shops are those of rankers.small, at the bundles that did not choose."""
    name, m, k, data, shops_dir, work, settings = a
    out = work / "small" / "-".join(map(str, settings)) / name / f"{m}-{k}.npz"
    if out.exists():
        return
    c, began = CASE(name, data, shops_dir, work), time.time()
    build.SEED, at = k + 1, 2 * (k % (len(c.starts) // 2)) + 1
    T, end = c.starts[at], [*c.starts[1:], c.starts[-1] + ba.SPAN][at]
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < end]
    users, rng = sorted({u for u, _, t in rows if t < T}), np.random.default_rng((m, k))
    if m > len(users) / 2:
        return
    mine = set(rng.choice(users, m, replace=False).tolist())
    theirs = [r for r in rows if r[0] in mine]
    export = [r for r in theirs if r[2] < T]
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in export}), 1)}
    state, (train, valid) = fresh.State(theirs, ix, together.YEAR), rankers.slices(export)[rankers.CUTS.index(NEWEST)]
    history, had, requests, some = together.timed(rows, ix), {u for u, *_ in rows}, ba.requests(c, T, end), []
    requests = [requests[j] for j in rng.permutation(len(requests))]
    for whose in (True, False):
        some += itertools.islice(((whose, h, ts, {ix[i] for i in right if i in ix}) for u, ts, right in requests if (u in mine) == whose and u in had and len(h := history(u, ts)[0])), rankers.JUDGES)
    some.sort(key=lambda q: q[2])

    def sources(ts):
        return build.streamed(state, ts, sh.W, True)
    right, own, far, teach = np.zeros((len(some), len(settings)), np.int16), [], [], []
    for j, n in enumerate(settings):
        fits, then = Fits(), None
        with mock.patch.object(build, "GENERAL", general(work, n, name)), mock.patch.object(build, "als_vectors", fits):
            asked, lessons = lessons_of(train, valid, ix, SETTINGS[n], sources)
            own.append(int(tried(lessons).sum()))
            graph, _ = build.train_ranker(list(asked.values()), FEATURES)
            vecs, encoder, user_vector, *_ = build.als_model(export, ix, SETTINGS[n], "onnx")
        if wrong := misfits(fits.made, SETTINGS[n], min(t for *_, t in valid), T):
            sys.exit(f"setting {n}, {out}: {wrong}")
        ranker, encoder, vecs, diff = build.session(graph.SerializeToString()), build.session(encoder), vecs.astype(np.float64), 0.
        teach.append(len(asked))
        for q, (_, h, ts, want) in enumerate(some):
            if ts != then:
                src, then = sources(ts), ts
            uv = build.encode(encoder, h.tolist())
            diff = max(diff, float(np.abs(uv - user_vector(h)).max()))
            ids, _, x = build.ranker_input(vecs, src, h, uv if uv.any() else None)
            right[q, j] = len(want & set(rankers.ten(ranker.run(None, {"features": x})[0], ids).tolist())) if len(ids) else 0
        far.append(diff)
    together.save(out, right=right, mine=np.array([q[0] for q in some], bool), own=np.array(own), teach=np.array(teach), far=np.array(far), about=np.array([len(export), len(ix), at]))
    print(name, m, k, f"{teach} requests teach, {len(some)} asked, {time.time() - began:.0f} s", flush=True)


def shops_of(work, settings):
    """The small shops of each case, {case: [arrays]}, those whose newest tenth teaches the ranker by fewer than build.LEAST requests, since more is what the cases themselves have."""
    at = work / "small" / "-".join(map(str, settings))
    out = {name: [dict(np.load(f)) for f in sorted((at / name).glob("*.npz"))] for name in together.CASES}
    return {name: [d for d in some if d["teach"][0] < build.LEAST] for name, some in out.items()}


def small_columns(d, settings, default, several):
    """The right items [request, (setting 1, the default of the rule, the build that tries several)] of a shop."""
    j = [settings.index(1), settings.index(default), settings.index(picked(d["own"].tolist(), settings, several))]
    return d["right"][:, j].astype(float)


def small_changes(work, default, several):
    """In small shops, by others' requests: the change of the default and of the build that tries several against setting 1, a mean over the data sets, with its 95% interval over the shops, and the share of the shops where the latter is certainly worse."""
    settings, by, badly = sorted({1, default, *several}), [], []
    rng = np.random.default_rng(sh.SEED)
    for some in shops_of(work, settings).values():
        x = [small_columns(d, settings, default, several)[~d["mine"]] for d in some]
        sums = np.array([q.sum(0) for q in x])
        badly += [certainly(q[:, 2] - q[:, 0]) < 0 for q in x]
        some = sums[rng.integers(0, len(sums), (sh.RESAMPLES, len(sums)))].sum(1)
        by.append((sums.sum(0) / sums[:, 0].sum() - 1, some / some[:, :1] - 1))
    change, draws = np.mean([c for c, _ in by], 0), np.mean([d for _, d in by], 0)
    return {"default": (change[1], ends(draws)[1]), "several": (change[2], ends(draws)[2]), "badly": np.mean(badly)}


def certainly(d):
    """1 or -1 if the 95% interval of the mean difference lies wholly on that side of 0, else 0."""
    if not d.any():
        return 0
    half = 1.96 * d.std() / len(d) ** .5
    return int(d.mean() - half > 0) - int(d.mean() + half < 0)


def smalls(work, out, default, several):
    settings = sorted({1, default, *several})
    by, small = shops_of(work, settings), small_changes(work, default, several)
    classes = {k: v for k, v in rankers.CLASSES.items() if v[0] < build.LEAST}
    text = ["# ALS's settings in small shops", "", f"`als_shops.py smalls` at {sh.head()}: shops of {', '.join(map(str, rankers.SIZES))} customers, drawn from each data set's with all of their orders, as `rankers.py small` draws them, at the bundles that did not choose. "
            f"Those whose newest tenth teaches the ranker by {build.LEAST} requests or more are left out: they are as the data sets themselves. The ranker is build.py's, drawn to general weights that the six other data sets teach on the same setting's vectors.", "",
            f"Over all of them, by others' requests, the mean over the data sets of the change against setting 1 with its 95% interval over the shops: setting {default} {cell(*small['default'])}; {named(several)} {cell(*small['several'])}.", "",
            "## By the requests that teach", "", "The changes as above. How often the build that tries several kept another setting than 1, and then found fewer right items for others' requests than setting 1, more, certainly fewer and certainly more, of all shops of the class; the rest found as many.", "",
            f"| requests that teach | shops | setting {default} | {named(several)} | kept another | fewer | more | certainly fewer | certainly more | fewer, by the shop's own requests | more |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for title, (lo, hi) in {**classes, "all": (0, build.LEAST - 1)}.items():
        changes, tally = [], []
        for some in by.values():
            some = [d for d in some if lo <= d["teach"][0] <= hi]
            sums = [small_columns(d, settings, default, several) for d in some]
            if len(some) > 2 and (total := np.sum([x[~d["mine"]].sum(0) for x, d in zip(sums, some)], 0))[0]:
                changes.append(total / total[0] - 1)
            for x, d in zip(sums, some):
                other, own = x[~d["mine"]][:, 2] - x[~d["mine"]][:, 0], x[d["mine"]][:, 2] - x[d["mine"]][:, 0]
                tally.append((picked(d["own"].tolist(), settings, several) != 1, other.sum() < 0, other.sum() > 0, certainly(other) < 0, certainly(other) > 0, own.sum() < 0, own.sum() > 0))
        if tally:
            text.append(f"| {title} | {len(tally)} | " + " | ".join(f"{x:+.1%}" for x in np.mean(changes, 0)[1:]) + " | " + " | ".join(f"{x:.0%}" for x in np.mean(tally, 0)) + " |")
    text += ["", "## By data set", "", "| | shops | right items of 100 requests, setting 1 | " + f"setting {default} | {named(several)} |", "|---|---:|---:|---:|---:|"]
    for name, some in by.items():
        x = np.concatenate([small_columns(d, settings, default, several)[~d["mine"]] for d in some])
        text.append(f"| {name} | {len(some)} | {x[:, 0].mean() * 100:.2f} | " + " | ".join(f"{v / x[:, 0].sum() - 1:+.1%}" for v in x[:, 1:].sum(0)) + " |")
    far = np.array([d["far"] for some in by.values() for d in some])
    text += ["", "## Does the build end?", "", f"build.py ends without a bundle if the encoder's user vector in float32 is more than {build.PARITY:g} from the one worked out in float64, for one of its {build.GOLDEN_CASES} cases. The largest difference over all requests of a shop:", "",
             "| setting | the median shop | the worst | shops above |", "|---|---:|---:|---:|", *(f"| {name_of(n)} | {np.median(far[:, j]):.1e} | {far[:, j].max():.1e} | {(far[:, j] > build.PARITY).sum()} of {len(far)} |" for j, n in enumerate(settings))]
    sh.write(out, text)


# The time of a build


def timed(at, what, n):
    """In a process of its own: the whole build of the shop in at with a setting, or what trying one more setting adds to it."""
    began = time.time()
    if what == "build":
        with tempfile.TemporaryDirectory(dir=at) as d, open(os.devnull, "w") as f, contextlib.redirect_stdout(f), mock.patch.object(build, "TRIED", [(SETTINGS[n], None)]):
            build.main(str(at / "split"), d, "onnx", True, "Shop", stream_days=sh.SHOP["stream_days"], recency=True, retention_days=sh.SHOP["retention_days"])
            took, size = time.time() - began, sum(f.stat().st_size for f in pathlib.Path(d).glob("*/*"))
    else:
        train, valid, test = (build.read_split(at / "split", s, "Shop") for s in ("train", "valid", "test"))
        ix = {i: k for k, i in enumerate(sorted({i for _, i, _ in train + valid + test}), 1)}
        state, began = fresh.State(train + valid + test, ix, together.YEAR), time.time()
        _, lessons = lessons_of(train + valid, test, ix, SETTINGS[n], lambda ts: build.streamed(state, ts, sh.W, True), build.MOST)
        tried(lessons)
        took, size = time.time() - began, 0
    print(json.dumps([took, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, size / 1e6]))


def cost(work, settings, rounds):
    """Times the build of build_time.py's shop of 30,000 customers with each setting, one at a time, and what trying it adds."""
    at, shop = work / "cost", build_time.SHOPS[1]
    if not (at / "split").exists():
        at.mkdir(parents=True, exist_ok=True)
        with open(at / "orders.csv", "w") as f:
            f.write("customer_id,item_id,timestamp\n")
            f.writelines(f"{c},{i},{t}\n" for c, i, t in build_time.orders(*shop))
        with open(os.devnull, "w") as f, contextlib.redirect_stdout(f):
            split.main([str(at / "orders.csv"), str(at / "split"), "--category", "Shop"])
    for k, n, what in itertools.product(range(rounds), settings, ("build", "try")):
        if not (out := at / f"{what}-{n}-{k}.json").exists():
            done = subprocess.run([sys.executable, __file__, "timed", str(at), "--what", what, "--setting", str(n)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if done.returncode:
                sys.exit(done.stderr)
            out.write_text(done.stdout.splitlines()[-1])
            print(what, n, k, out.read_text(), flush=True)


def costs(work, out):
    at, shop = work / "cost", build_time.SHOPS[1]
    text = ["# The time of a build by ALS's setting", "", f"`als_shops.py cost`, written at {sh.head()}: README.md's build of build_time.py's made-up shop of {shop[1]:,} customers, {shop[2]:,} items and {shop[0]:,} rows over two years, {os.cpu_count()} vCPUs, one at a time, the median of the rounds. "
            "To try a setting is to fit its vectors to the two older files, to ask for the requests of the newest and to teach the two rankers that judge them, so a build that tries two takes the time of the one that it keeps and that of trying the other.", "",
            "| setting | rounds | build | memory | bundle | to try it |", "|---|---:|---:|---:|---:|---:|"]
    for n in SETTINGS:
        got = {what: np.array([json.loads(f.read_text()) for f in sorted(at.glob(f"{what}-{n}-*.json"))]) for what in ("build", "try")}
        if len(got["try"]):
            took, memory, size = np.median(got["build"], 0)
            text.append(f"| {name_of(n)} | {len(got['build'])} | {took:.0f} s | {memory:.1f} GB | {size:.1f} MB | {np.median(got['try'][:, 0]):.0f} s |")
    sh.write(out, text)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Which ALS settings a shop's vectors should have (D199 to D203).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("lists", "small", "cost", "timed", "choose", "count", "smalls", "costs", "weights", "numbering"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step in ("choose", "count", "smalls", "costs", "weights", "numbering"):
            s.add_argument("out", type=pathlib.Path)
        if step in ("count", "smalls"):
            s.add_argument("--default", type=int, choices=SETTINGS, required=True, metavar="N")
            s.add_argument("--tried", type=int, nargs="+", choices=SETTINGS, required=True, metavar="N")
        elif step not in ("costs", "weights", "numbering"):
            s.add_argument("--setting", type=int, nargs="+", choices=SETTINGS, default=list(SETTINGS), metavar="N")
        if step in ("lists", "small"):
            s.add_argument("--data", type=pathlib.Path, required=True)
        if step in ("lists", "small", "numbering"):
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
        if step == "lists":
            s.add_argument("--half", type=int, choices=(0, 1), required=True)
            s.add_argument("--case", nargs="+", choices=together.CASES, default=together.CASES)
        if step == "small":
            s.add_argument("--of", type=int, default=16, metavar="N", help="shops of each case and size")
        if step == "cost":
            s.add_argument("--rounds", type=int, default=3)
        if step == "timed":
            s.add_argument("--what", choices=("build", "try"), required=True)
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step in ("lists", "small"):
        a.data, a.shops = a.data.resolve(), a.shops.resolve()
        if a.step == "lists":
            todo = [(n, name, at, a.data, a.shops, a.work, seed) for name in a.case for seed in SEEDS[a.half] for at in bundles(name, a.half, STARTS[name]) for n in a.setting]
        else:
            todo = [(name, m, k, a.data, a.shops, a.work, sorted({1, *a.setting})) for name in together.CASES for m in rankers.SIZES for k in range(a.of)]
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            if a.step == "small":
                list(ex.map(small, todo))
            elif not all(list(ex.map(lists, todo))) and not all(list(ex.map(lists, todo))):  # once more, for those that waited for the general weights
                sys.exit("some bundles still wait for the general weights, which the bundles that choose give: run --half 0 for every case")
    if a.step == "timed":
        timed(a.work, a.what, *a.setting)
    if a.step == "cost":
        cost(a.work, a.setting, a.rounds)
    if a.step == "numbering":
        numbering(a.work, a.out, a.shops.resolve())
    if a.step in ("costs", "weights"):
        globals()[a.step](a.work, a.out)
    if a.step == "choose":
        choose(a.work, a.out, a.setting)
    if a.step in ("count", "smalls"):
        globals()[a.step](a.work, a.out, a.default, (1, *a.tried))
