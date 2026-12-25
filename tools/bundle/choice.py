"""How often a build keeps the worse of build.TRIED's two settings of ALS, and
whether a more careful choice finds more (docs/DECISIONS.md, D220 and D222).

usage: choice.py read WORK --data DATA --shops DIR --half 0|1 [--small]
       choice.py teach WORK --half 0|1 [--small] [--ranker NAME]
       choice.py try WORK --half 0|1 [--small] [--ranker NAME...]
       choice.py choose WORK OUT [--ranker NAME] [--by NAME]
       choice.py count WORK OUT --way WAY [--ranker NAME] [--by NAME]

DATA, DIR, WORK, the bundles, the halves and the names of rankers are those of
draws.py. read keeps, for each of the two settings, what teaches a bundle's
ranker and the requests of its 28 days, and with --small the same of small
shops at the bundles of the half. teach makes the bundle's rankers on either
setting and counts what they find in the 28 days. try repeats a build's choice
between the two, its first draw as the build itself makes it: what each
customer of the newest orders would be shown right on either, by rankers that
learned from the other half of them. choose and count write what each way of
D220 to choose finds with these counts. The rankers of the 28 days are those of
--ranker, and --by is D219's way for the rankers that choose. The same command
goes on after a stop. OUT must not exist.
"""

import argparse
import hashlib
import math
import os
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import build  # first: it limits BLAS to one thread before numpy loads
import als_shops
import draws
import rankers
import short_histories as sh
import together

import numpy as np

# D220's ways: whether a build keeps the other setting, given how many more right items it shows each customer and how many requests teach the ranker of BASELINE_ALS.
WAYS = {
    "today": lambda lead, teach: lead.sum() > 0,
    **{f"from {n} requests": lambda lead, teach, n=n: lead.sum() > 0 and teach >= n for n in (30, 100)},
    **{f"a lead of {c} standard errors": lambda lead, teach, c=c: lead.sum() > c * math.sqrt((lead**2).sum()) for c in (1, 2)},
}
NEXT = 100  # between the seeds of two draws of a choice, more than any seed of a bundle


def at(work, n, small, half):
    """Where the files of a setting are, for draws.py: those of the bundles, or of a half's small shops."""
    return work / "both" / (f"{n}-small-{half}" if small else str(n))


def draws_of(name, small):
    return range(1, 4 if small else draws.DRAWS[name] + 1)


# What teaches either setting, and what it is asked


def read(a):
    name, stem, half, small, data, shops_dir, work = a
    out = [at(work, n, small, half) / "read" / name / f"{stem}.npz" for n in (0, 1)]
    if out[1].exists():
        return
    first, second = map(int, stem.split("-"))
    if small:
        build.SEED, generals = second + 1, draws.generals_but(name)
        b = draws.shop_of(name, first, second, half, data, shops_dir, work)
    else:
        build.SEED, generals = first, [general for _, general in build.TRIED]
        b = draws.bundle_of(name, second, data, shops_dir, work)
    if not b:
        return
    began, (models, seqs, had, could) = time.time(), draws.models_of(b)
    asked = build.queries_by_model(models, b.sources, seqs, b.valid, b.ix, had)
    teach = [len(queries) for queries, _ in asked]
    if small and teach[0] >= build.LEAST:  # as the data sets themselves
        return
    if max(teach) > build.MOST:
        sys.exit(f"{name} {stem}: a build would draw from {max(teach)} requests")
    for n, (queries, lessons) in enumerate(asked):
        if any(y.all() for _, y, *_ in lessons.values()):
            sys.exit(f"{name} {stem}: a customer whose candidates are all right")
        answers = draws.answered(b, build.TRIED[n][0])
        draws.keep(out[n], b, (n, len(could), np.searchsorted(could, list(queries)), list(queries.values())), generals[n], [q for q in answers if q[3].any()],
                   tids=np.concatenate([np.zeros(0, int), *(q[2] for q in queries.values())]), looked=np.searchsorted(could, sorted(lessons)), all=np.array([q[0] for q in answers]), hit=np.array([q[3].any() for q in answers], bool))
    print(name, stem, f"{teach} teach, {len(answers)} asked, {time.time() - began:.0f} s", flush=True)


# The choice


def lessons_in(d, seed):
    """The lessons of build.queries_by_model with a setting, in the order in which a build with this seed asks the customers. One without a right candidate has a single one in place of all, which is wrong: it teaches nothing and no setting finds anything."""
    ends = np.cumsum(d["tn"])
    rows = {u: slice(end - n, end) for u, n, end in zip(d["who"].tolist(), d["tn"], ends)}
    looked, none = set(d["looked"].tolist()), (np.zeros((1, draws.FEATURES), np.float32), np.zeros(1, bool), np.zeros(1, int))
    order = [u for u in np.random.default_rng(seed).permutation(int(d["could"])).tolist() if u in looked]
    return order, [(d["tx"][rows[u]], d["ty"][rows[u]], d["tids"][rows[u]]) if u in rows else none for u in order]


def own_of(work, name, stem, system, draw, small, half):
    return work / "both" / f"own-{half}{'-small' if small else ''}" / system.replace(" ", "-") / name / f"{stem}-{draw}.npz"


def attempt(a):
    """A build's choice by the rankers of a way, once for each draw: the right items of each customer with either setting."""
    work, name, stem, system, half, small = a
    first, second = map(int, stem.split("-"))
    todo = [k for k in draws_of(name, small) if not own_of(work, name, stem, system, k, small, half).exists()]
    if not todo:
        return
    both = [dict(np.load(at(work, n, small, half) / "read" / name / f"{stem}.npz")) for n in (0, 1)]
    for k in todo:
        build.SEED = (second + 1 if small else first) + NEXT * (k - 1)
        by, lessons, scores = [], [], []
        with mock.patch.object(build, "train_ranker", draws.trainer(draws.way_of(system))):
            for d in both:
                order, some = lessons_in(d, build.SEED)
                lessons.append(some)
                scores.append(build.unseen_scores(some, draws.FEATURES, d["general"].tolist()))
                by.append([y[np.lexsort((ids, -s))[: build.RANKED]].sum() for (_, y, ids), s in zip(some, scores[-1])])
        kept, _, right = build.most_right(lessons, scores)
        if [sum(x) for x in by] != right:
            sys.exit(f"{name} {stem}: the customers' right items are not those that a build counts")
        together.save(own_of(work, name, stem, system, k, small, half), right=np.array(by, np.int8).reshape(2, -1).T, kept=kept, teach=len(both[0]["tn"]), scores=hashlib.sha256(b"".join(s.tobytes() for some in scores for s in some)).hexdigest())


# What the ways find


def outcomes(work, name, stem, system, half, small):
    """The customers of a bundle's requests, and the right items with either setting [setting][request, draw]."""
    some = []
    for n in (0, 1):
        where = at(work, n, small, half)
        with np.load(where / "read" / name / f"{stem}.npz") as d:
            users, hit = d["all"], d["hit"]
        some.append(draws.whole(draws.found(where, name, system, [stem], draws_of(name, small)).right, hit))
    return users, some


def choices(work, name, stem, half, small, by):
    """The setting that each way keeps, by draw [draw, way]. by are the rankers of D219's way, or None."""
    out = []
    for system in ("today", *([by] if by else [])):
        own = [dict(np.load(own_of(work, name, stem, system, k, small, half))) for k in draws_of(name, small)]
        if not small and len({str(d["scores"]) for d in own}) < len(own):
            sys.exit(f"{name} {stem}: two draws of the choice are the same")
        out.append(own)
    both = [np.load(at(work, n, small, half) / "read" / name / f"{stem}.npz") for n in (0, 1)]
    trees = any(np.isin(d["who"], d["looked"]).sum() >= build.LEAST for d in both)  # with fewer requests of customers with a history the rankers that choose are linear, and the way changes nothing in them
    if by and trees and any(str(a["scores"]) == str(b["scores"]) for a, b in zip(*out)):
        sys.exit(f"{name} {stem}: {by} was not in effect")
    if not small and int(out[0][0]["kept"]) != int(np.load(work / "read" / name / f"{stem}.npz")["kept"]):
        sys.exit(f"{name} {stem}: the first draw does not choose as the build does")
    leads = [[(d["right"][:, 1].astype(int) - d["right"][:, 0], int(d["teach"])) for d in own] for own in out]
    return np.array([[int(way(*lead)) for way in WAYS.values()] + [int(WAYS["today"](*other)) for other in more] for lead, *more in zip(*leads)])


def names_of(by):
    return [*WAYS, *([f"by {by}"] if by else [])]


def bundle(a):
    """Of a bundle or a shop: the customers, the right items of each way and, last, of BASELINE_ALS always [request, way], a mean over the draws, their sums [draw, way], the setting that each way kept, the sums of either setting, how many requests teach, and, but for shops, what draws.twice has of the change of each column against the first and against the last."""
    work, name, stem, system, half, small, by = a
    users, (default, other) = outcomes(work, name, stem, system, half, small)
    kept = choices(work, name, stem, half, small, by)
    x = np.stack([*(np.where(kept[:, j], other, default) for j in range(kept.shape[1])), default], 2)  # [request, draw, way]
    with np.load(at(work, 0, small, half) / "read" / name / f"{stem}.npz") as d:
        teach = len(d["tn"])
    twice = None if small else np.array([[draws.twice(x[:, :, j] - x[:, :, k], users, np.zeros(len(users), int))[0] for j in range(x.shape[2])] for k in (0, -1)])
    return users, x.mean(1), x.sum(0), kept, np.array([default.sum(), other.sum()]) / kept.shape[0], teach, twice


def stems(work, name, half, small):
    return sorted(f.stem for f in (at(work, 1, True, half) / "read" / name).glob("*.npz")) if small else draws.stems(name, half)


def kept_wrong(some, lo=0, hi=math.inf):
    """Of the bundles of some with lo to hi requests that teach: how many choices there are, and for each way the share that keep the other setting, the share that keep the one that finds fewer, and how far what they find stays behind the better one of each bundle."""
    some = [(kept, sums, total) for _, _, sums, kept, total, teach, *_ in some if lo <= teach <= hi]
    kept = np.concatenate([k for k, *_ in some])
    worse = np.concatenate([np.repeat([np.where(t[0] == t[1], -1, np.argmin(t))], len(k), 0) for k, _, t in some])
    weight = np.concatenate([np.full(len(k), 1 / len(k)) for k, *_ in some])
    better = sum(t.max() for *_, t in some)
    return len(some), np.average(kept, axis=0, weights=weight), np.average(kept == worse[:, None], axis=0, weights=weight), sum(s.mean(0)[: kept.shape[1]] for _, s, _ in some) / max(better, 1) - 1


def against(some, order):
    """The changes of columns of a data set's bundles against the first of them, and their draws, with the luck of the draws as D220 has it and with what differs from customer to customer in it once."""
    x, users, sums = np.concatenate([b[1] for b in some])[:, order], np.concatenate([b[0] for b in some]), [b[2][:, order] for b in some]
    change, alone = als_shops.drawn(x, users)
    var = sum((s - s[:, :1]).var(0, ddof=1) / len(s) for s in sums)
    once = np.maximum(0, var - sum(b[6][min(order[0], 0)][order] / len(b[2]) for b in some))
    return change, *(alone + np.random.default_rng(sh.SEED).normal(size=alone.shape) * np.sqrt(v) / x[:, 0].sum() for v in (var, once))


def of_set(a):
    """A data set's bundles: requests, right items per 100 of each way, changes against today's choice, their draws, what against has of them and of those against BASELINE_ALS always, which comes first, and kept_wrong."""
    work, name, system, half, by = a
    some = [bundle((work, name, stem, system, half, False, by)) for stem in stems(work, name, half, False)]
    x, ways = np.concatenate([b[1] for b in some]), range(some[0][1].shape[1] - 1)
    today = against(some, [*ways])
    return name, len(x), x.mean(0) * 100, *today[:2], (today, against(some, [-1, *ways])), kept_wrong(some)


def of_shops(a):
    """A data set's small shops: how many requests teach each, the sums of each way [shop, way], and the shops."""
    work, name, system, half, by = a
    some = [bundle((work, name, stem, system, half, True, by)) for stem in stems(work, name, half, True)]
    return np.array([b[5] for b in some]), np.array([b[1].sum(0) for b in some]), some


class Table:
    """What the ways find on a half: over the seven sets and over their small shops."""

    def __init__(self, work, half, system, by):
        self.ways, self.first, asked = names_of(by), [-1, *range(len(names_of(by)))], [(work, name, system, half, by) for name in together.CASES]
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            self.sets, self.shops = list(ex.map(of_set, asked)), list(ex.map(of_shops, asked))
        self.large = als_shops.together_([(c, d) for _, _, _, c, d, *_ in self.sets])
        self.small = als_shops.together_([draws.over_shops(sums[:, :-1]) for _, sums, _ in self.shops])

    def lost(self, j, once=False):
        """Where a way certainly loses."""
        mean, *sets = [d for _, d in self.once(0)] if once else [self.large[1], *(w[4] for w in self.sets)]
        some = {"the mean of the seven": mean, "the small shops": self.small[1], **{w[0]: d for w, d in zip(self.sets, sets)}}
        return [where for where, d in some.items() if als_shops.ends(d)[j][1] < 0]

    def rows(self):
        def cell(change, drawn, j):
            return als_shops.cell(change[j], als_shops.ends(drawn)[j])
        text = ["| | the mean of the seven | small shops | " + " | ".join(name for name, *_ in self.sets) + " |", "|---|" + "---|" * (len(self.sets) + 2),
                f"| requests; draws | | {sum(len(teach) for teach, *_ in self.shops)} shops; 3 | " + " | ".join(f"{n:,}; {draws.DRAWS[name]}" for name, n, *_ in self.sets) + " |"]
        for j, way in enumerate(self.ways):
            text.append(f"| {way} | " + (f"{cell(*self.large, j)} | {cell(*self.small, j)}" if j else " | ") + " | " + " | ".join(f"{x[j]:.2f}" + (f", {cell(c, d, j)}" if j else "") for _, _, x, c, d, *_ in self.sets) + " |")
        text += ["", "## What the builds keep", "", "Of all choices: the share that keep the other setting, 64, 0.01, 40; the share that keep the one that finds fewer in the 28 days; and how far the right items stay behind those of a build that always kept the better one. The better one is that by the same rankers, so the last is a little too large.", "",
                 "| | " + " | ".join(name for name, *_ in self.sets) + " |", "|---|" + "---|" * len(self.sets), "| bundles | " + " | ".join(str(w[0]) for *_, w in self.sets) + " |",
                 *(f"| {way} | " + " | ".join(f"{w[1][j]:.0%}, {w[2][j]:.0%}, {w[3][j]:.2%}" for *_, w in self.sets) + " |" for j, way in enumerate(self.ways)), "",
                 "The same in small shops, by the requests that teach the ranker of `BASELINE_ALS`, with the change against today's choice, a mean over the data sets with more than two such shops.", "", "| | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
        cells = {k: self.of_class(*v) for k, v in CLASSES.items()}
        text.append("| shops | " + " | ".join(str(c[0][0]) if c else "0" for c in cells.values()) + " |")
        for j, way in enumerate(self.ways):
            text.append(f"| {way} | " + " | ".join(f"{c[0][1][j]:.0%}, {c[0][2][j]:.0%}, {c[0][3][j]:.2%}" + (f"; {cell(*c[1], j)}" if j else "") if c else "" for c in cells.values()) + " |")
        default = [als_shops.together_([w[5][1][:2] for w in self.sets]), als_shops.together_([draws.over_shops(sums[:, self.first]) for _, sums, _ in self.shops]), *(w[5][1][:2] for w in self.sets)]
        text += ["", "## Against a build that always keeps `BASELINE_ALS`", "", "In no part of the rule: since D164's result the product has this one setting. In bold where the interval lies wholly below 0.", "",
                 "| | the mean of the seven | small shops | " + " | ".join(name for name, *_ in self.sets) + " | " + " | ".join(f"small, {k} teach" for k in CLASSES) + " |", "|---|" + "---|" * (len(self.sets) + 2 + len(CLASSES))]
        for j, way in enumerate(self.ways, 1):
            text.append(f"| {way} | " + " | ".join(("**{}**" if als_shops.ends(pair[1])[j][1] < 0 else "{}").format(cell(*pair, j)) if pair else "" for pair in (*default, *(c and c[2] for c in cells.values()))) + " |")
        text += ["", "## The same intervals without what they count twice", "", "Added 2026-12-25, in no part of the rule. What a draw changes from customer to customer is in the draws of the customers and, above, in the luck as well. Here it counts once. The intervals over the shops never had it twice.", "",
                 "| | the mean of the seven | " + " | ".join(name for name, *_ in self.sets) + " |", "|---|" + "---|" * (len(self.sets) + 1)]
        for k, what in enumerate(("today's choice", "`BASELINE_ALS` always")):
            some = self.once(k)
            text += [f"| {way}, against {what} | " + " | ".join(cell(*pair, j + k) for pair in some) + " |" for j, way in enumerate(self.ways) if j + k]
        return text

    def once(self, k):
        """The mean of the sets and each of them, against today's choice or, if k, against BASELINE_ALS always, with nothing twice in the intervals."""
        some = [(w[5][k][0], w[5][k][2]) for w in self.sets]
        return [als_shops.together_(some), *some]

    def of_class(self, lo, hi):
        sums = [s for teach, all_, _ in self.shops for s in [all_[(teach >= lo) & (teach <= hi)]] if len(s) > 2 and s[:, 0].sum()]
        return (kept_wrong([b for *_, some in self.shops for b in some], lo, hi), als_shops.together_([draws.over_shops(s[:, :-1]) for s in sums]), als_shops.together_([draws.over_shops(s[:, self.first]) for s in sums])) if sums else None


CLASSES = {k: v for k, v in rankers.CLASSES.items() if 0 < v[0] < build.LEAST}
NEAR = .002  # between the sums of the mean gains of two ways: nearer, the one with less code goes on
WORTH = .003  # the least mean gain that is worth the code


def goes_on(gain, lost, free):
    """D220's way for the other half: of those that gain and certainly lose nowhere, those NEAR the best, and of these the first by the code they take. free says that D219's way is in the product already."""
    order = sorted(gain, key=lambda way: not way.startswith("by ")) if free else list(gain)
    left = [way for way in order if gain[way] > 0 and not lost[way]]
    return next((way for way in left if gain[way] >= max(gain[w] for w in left) - NEAR), None)


HOW = f"right items of ten per 100 requests in the 28 days after a build, and the change against today's choice between `BASELINE_ALS` and 64, 0.01, 40, with its 95% interval, over {sh.RESAMPLES:,} draws of the customers and with the luck of the draws, for small shops over the shops. A mean over the draws of the choice and of the ranker."


def choose(work, out, system, by):
    table = Table(work, 0, system, by)
    gain = {way: table.large[0][j] + table.small[0][j] for j, way in enumerate(table.ways) if j}
    lost, once = ({way: table.lost(j, once) for j, way in enumerate(table.ways) if j} for once in (False, True))
    sh.write(out, ["# Ways to choose between two settings of ALS: the bundles that choose", "", f"`choice.py choose` at {sh.head()}: {HOW} Every other bundle from the first, seed 1 of ALS. The rankers of the 28 days are {system}'s.", "", *table.rows(), "", "## What D220's rule makes of it", "",
                   *(f"- {way}: the two mean gains together {gain[way]:+.2%}" + (f", and it certainly loses at {', '.join(lost[way])}" if lost[way] else "") for way in gain), f"- To the other half goes: **{goes_on(gain, lost, by is not None and by == system) or 'none'}**",
                   f"- By the intervals that count nothing twice it would be {goes_on(gain, once, by is not None and by == system) or 'none'}" + "".join(f"; {way} certainly loses at {', '.join(v)}" for way, v in once.items() if v)])


def verdict(table, j, once=False):
    """The parts of D220's rule, and whether each holds, by its intervals or by those that count nothing twice."""
    gains = {"the seven sets": table.once(0)[0] if once else table.large, "the small shops": table.small}
    worth = ["{} {:+.2%} ({:+.2%} to {:+.2%})".format(where, c[j], *als_shops.ends(d)[j]) for where, (c, d) in gains.items()]
    return [(f"one of the two mean gains is {WORTH:.1%} or more and its interval lies above 0: {'; '.join(worth)}", any(c[j] >= WORTH and als_shops.ends(d)[j][0] > 0 for c, d in gains.values())), ("no interval lies wholly below 0" + "".join(f", but that of {w}" for w in table.lost(j, once)), not table.lost(j, once))]


def count(work, out, way, system, by):
    table = Table(work, 1, system, by)
    parts = verdict(table, table.ways.index(way))
    sh.write(out, ["# Ways to choose between two settings of ALS: the bundles that did not choose", "", f"`choice.py count` at {sh.head()}, once: {HOW} The other bundles, seeds 1 to 3 of ALS. The rankers of the 28 days are {system}'s. The rule judges **{way}** alone; the others stand beside it.", "", *table.rows(), "", "## The rule of D220", "",
                   *(f"- {part}: **{'holds' if ok else 'does not hold'}**" for part, ok in parts), "", f"The rule says **{way if all(ok for _, ok in parts) else 'today'}**. By the intervals that count nothing twice it would say {way if all(ok for _, ok in verdict(table, table.ways.index(way), True)) else 'today'}."])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="How often a build keeps the worse of two settings of ALS, and whether a more careful choice finds more (D220 and D222).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("read", "teach", "try", "choose", "count"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step in ("choose", "count"):
            s.add_argument("out", type=pathlib.Path)
            s.add_argument("--by", metavar="NAME", type=lambda name: draws.way_of(name) and name)
        else:
            s.add_argument("--half", type=int, choices=(0, 1), required=True)
            s.add_argument("--small", action="store_true")
        if step == "read":
            s.add_argument("--data", type=pathlib.Path, required=True)
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="DIR")
            s.add_argument("--of", type=int, default=16, metavar="N", help="small shops of each case and size")
        else:
            s.add_argument("--ranker", default="today", metavar="NAME", type=lambda name: draws.way_of(name) and name)
        if step == "count":
            s.add_argument("--way", required=True)
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "choose":
        choose(a.work, a.out, a.ranker, a.by)
    if a.step == "count":
        if a.way not in names_of(a.by)[1:]:
            sys.exit(f"{a.way} is none of {names_of(a.by)[1:]}")
        count(a.work, a.out, a.way, a.ranker, a.by)
    if a.step in ("read", "teach", "try"):
        if a.step == "read":
            todo = [(name, stem, a.half, a.small, a.data.resolve(), a.shops.resolve(), a.work) for name in together.CASES for stem in ([f"{m}-{k}" for m in rankers.SIZES for k in range(a.of)] if a.small else draws.stems(name, a.half))]
        if a.step == "teach":
            todo = [(at(a.work, n, a.small, a.half), name, stem, [a.ranker], draws_of(name, a.small), "all") for name in together.CASES for stem in stems(a.work, name, a.half, a.small) for n in (0, 1)]
        if a.step == "try":
            todo = [(a.work, name, stem, a.ranker, a.half, a.small) for name in together.CASES for stem in stems(a.work, name, a.half, a.small)]
        with ProcessPoolExecutor(os.cpu_count()) as ex:
            list(ex.map({"read": read, "teach": draws.teach, "try": attempt}[a.step], todo))
