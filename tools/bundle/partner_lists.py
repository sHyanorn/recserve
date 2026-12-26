"""The column from an item's partners (docs/DECISIONS.md, D283) through the builder and the gateway: beside the replay of the study that chose
it, and beside 0.5.0.

usage: partner_lists.py ask WORK --old TREE [--jobs N]
       partner_lists.py replay DATA WORK --study TREE [--jobs N]
       partner_lists.py together WORK --old TREE --valkey HOST:PORT
       partner_lists.py off WORK --before TREE [--jobs N]
       partner_lists.py table WORK OUT --old TREE

WORK holds the lines of BUNDLES' shops, as the step lines of the study's partners.py writes them. ask and together are share.py's, with 0.5.0, a
worktree at OLD with bin/gateway built in it, for what was before: ask builds each bundle with either builder and asks for every customer of the
period without `own`, with 5 places and with "auto", and together starts both gateways on one Valkey, which it empties before and after. replay
gives the lists of partners.py's replay in the worktree at STUDY for the same customers, with the repurchase share and the general weights, which the
study was made without, in the weights of the own items. off builds each bundle without the table, and with the builder of TREE, the last commit
without it, and ends if a byte differs. table holds the answers against each other and against the replay.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import fresh

import numpy as np

STUDY, BEFORE = "872ab2f1", "fb7b4f20"
BUNDLES = [("Ta-Feng", 0, 1), ("Ta-Feng", 1, 1), *(("uci", at, 1) for at in range(16))]  # and the seed of ALS
WITHOUT, AUTO = "without own", "own auto"


def shared():
    """share.py, which compares with 0.5.0 and asks BUNDLES."""
    import share
    share.OLD, share.BUNDLES, share.PAIR = "5a81f93f", BUNDLES, BUNDLES[-1]
    return share


def replayed(a):
    """Keeps the ten items of the replay for each customer of a period, {customer: {how: [[item, score, own]...]}}, best first."""
    (name, at, seed), study, data, work = a
    out = work / "replay" / name / f"{seed}-{at}.json"
    if out.exists():
        return
    sys.path.insert(0, str(study / "tools/bundle"))  # its other modules; build.py and fresh.py are those of here
    import partners as p

    build.SEED = seed
    how = p.How("customer", build.PARTNERS_K1, build.PARTNERS_B, True, build.PARTNERS, build.HALF_LIFE)
    way = p.Way(more=("sum of partners",))
    some, b = p.Set({"partners": how}, {"it": way}, auto=True), p.Bundle(name, at + 1, seed, data, work)  # its periods begin one earlier
    columns, history = way.columns(p.names(some.tables)), p.together.timed(b.train, b.ix)
    items = [None, *b.ix]

    # The ranker and the own items' weights, as rankers_for and taught have them.
    begin, wanted = {}, {}
    for u, i, t in b.labels:
        begin[u] = min(t, begin.get(u, t))
        wanted.setdefault(u, set()).add(b.ix[i])
    side = p.Side(b.vectors()[0], build.BASELINE_ALS["regularization"], fresh.State(b.known, b.ix, p.YEAR), p.tables_of(b.train, b.ix, some.tables), some.reading, some.used())
    lessons = p.lessons_of(side, sorted(wanted.keys() & {u for u, *_ in b.train}), history, {u: {"moment": t} for u, t in begin.items()}, wanted, some.ways)
    share, asked = build.bought_again(b.train, b.ix), []
    for q in lessons:
        x, y = q.x[way.rows(q.bits)][:, columns], q.y[way.rows(q.bits)]
        own = np.unique(history(*q.key)[0])
        if len(own):
            asked.append((x, y, None, None, None, np.column_stack([q.own_x[:, [*columns, -1]], share[own]]), q.own_y))
    k = p.taught(way, p.names(some.tables), lessons, False)
    trees = k.requests >= build.LEAST
    with p.ranker_of([p.names(some.tables)[c] for c in columns]):
        weights = build.own_weights(asked, build.unseen_scores(asked, len(columns), trees), build.OWN_GENERAL[:-2] + [0.] + build.OWN_GENERAL[-2:])

    # The requests.
    period, share, got = p.Asked(b.case, at + 1, b.rows, b.ix), build.bought_again(b.known, b.ix), {}
    side = b.side(p.tables_of(b.known, b.ix, some.tables), some, False)
    asks = [r for r, h in enumerate(period.hists) if len(h)]
    for r in set(range(len(period.users))) - set(asks):  # nothing within the retention: the best sellers, as a stranger gets them
        got[period.users[r]] = dict.fromkeys((WITHOUT, AUTO), [[items[i], None, False] for i in side.state.best_sellers(period.ts[r], 14 * fresh.DAY, p.sh.K)])
    for r, (ids, bits, x, own, own_x) in zip(asks, side.ask([(period.hists[r], period.ts[r], period.times[r]) for r in asks])):
        rows = way.rows(bits)
        s, ids = k.score(x[rows][:, columns]), ids[rows]
        said = np.column_stack([own_x[:, columns], np.log1p(np.bincount(np.searchsorted(own, period.hists[r]))), share[own]]).astype(np.float32)
        mine = build.own_scores(weights, said) if weights is not None else np.zeros(0)
        every = {WITHOUT: (s, ids, np.zeros(len(ids), bool)), AUTO: (np.append(s, mine), np.append(ids, own[: len(mine)]), np.append(np.zeros(len(ids), bool), np.ones(len(mine), bool)))}
        got[period.users[r]] = {w: [[items[i[j]], float(v[j]), bool(o[j])] for j in np.lexsort((i, -v))[: p.sh.K]] for w, (v, i, o) in every.items()}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".new").write_text(json.dumps(got))
    out.with_suffix(".new").rename(out)
    print("replay", name, at, seed, f"{len(got)} requests, {k.model} of {k.requests}", flush=True)


def built_off(a):
    """Builds a bundle with PARTNERS 0 and with the builder of before, and returns the names of the files that differ."""
    (name, at, seed), before, work = a
    import short_histories as sh
    to, made = work / "share" / name / f"{seed}-{at}", {}
    for whose, tree, sets in (("off", sh.ROOT, {"PARTNERS": 0}), ("before", before, {})):
        there = sorted((to / whose / "bundle").glob("*/manifest.json"))
        made[whose] = to / whose / "bundle" / (there[0].parent.name if there else sh.bundle(tree, to / "split", to / whose / "bundle", "Shop", seed, sets=sets, **sh.SHOP))
    a, b = ({f.name: f.read_bytes() for f in made[w].iterdir()} for w in made)
    return sorted(f for f in a.keys() | b.keys() if a.get(f) != b.get(f))


CLOSE = 1e-3  # between a score of the gateway's and one of the replay's


def compared(a):
    """Of a bundle how many answers of the gateway of now are those of 0.5.0's on its bundle, to the bit, and how each list of the bundle of now is beside the replay's."""
    (name, at, seed), work = a
    d = json.loads((work / "share" / name / f"{seed}-{at}" / "answers.json").read_text())
    side, theirs = d["sides"], json.loads((work / "replay" / name / f"{seed}-{at}.json").read_text())
    assert sorted(theirs) == d["users"]
    same = {how: sum(x == y for x, y in zip(side["before"][how], side["the bundle of before, the gateway of now"][how])) for how in side["before"]}
    kinds = {how: Counter(kind(got, theirs[u][how]) for u, got in zip(d["users"], side["now"][how])) for how in (WITHOUT, AUTO)}
    moved = sum([i for i, *_ in x] != [i for i, *_ in y] for x, y in zip(side["before"][WITHOUT], side["now"][WITHOUT]))
    return len(theirs), same, kinds, moved


def kind(got, want):
    """How a list of the gateway's is beside the replay's: its own items stand first, so with some the places are compared among each kind."""
    if {(i, o) for i, _, o in got} != {(i, o) for i, _, o in want}:
        last = min(s for _, s, _ in want if s is not None) if want[0][1] is not None else None
        off = {i for i, *_ in got} ^ {i for i, *_ in want}
        near = last is not None and all(abs(s - last) < CLOSE for i, s, _ in [*got, *want] if i in off)
        return "other items, whose scores are within 0.001 of the tenth's" if near else "other items"
    if [i for i, *_ in got] != [i for i, _, o in sorted(want, key=lambda x: -x[2])]:
        return "its items in other places"
    if any(b is not None and abs(a - b) >= CLOSE for (_, a, _), (_, b, _) in zip(got, sorted(want, key=lambda x: -x[2]))):
        return "its items in its places, a score off by 0.001 or more"
    return "the same"


def table(a):
    import short_histories as sh
    share = shared()
    share.trees(a.old)
    with ProcessPoolExecutor(a.jobs) as ex:
        found = list(ex.map(compared, [(b, a.work) for b in BUNDLES]))
    rows, every = [], {WITHOUT: Counter(), AUTO: Counter()}
    for (name, at, seed), (n, same, kinds, moved) in zip(BUNDLES, found):
        if set(same.values()) != {n}:
            sys.exit(f"{name} {at} {seed}: of {n} answers those of 0.5.0 are {same}")
        rows.append(f"| {name} | {at + 1} | {n:,} | {3 * n:,} | {kinds[WITHOUT]['the same']:,} | {kinds[AUTO]['the same']:,} | {moved:,} |")
        for how in every:
            every[how] += kinds[how]
    n = sum(f[0] for f in found)
    names = sorted({k for c in every.values() for k in c}, key=lambda k: -every[WITHOUT][k] - every[AUTO][k])
    t = json.loads((a.work / "share" / share.PAIR[0] / f"{share.PAIR[2]}-{share.PAIR[1]}" / "together.json").read_text().replace(str(a.work), "WORK"))
    sh.write(a.out, ["# The column from an item's partners through the builder and the gateway", "",
                     f"`partner_lists.py table` at {sh.head()}, beside the builder and the gateway of 0.5.0, {share.OLD}, and the replay of `partners.py` at {STUDY}, with {build.PARTNERS} partners, K1 {build.PARTNERS_K1:g} and B {build.PARTNERS_B:g}. Ten places, for every customer who buys in 28 days and had bought before, asked for at their start.", "",
                     "## Lists beside the replay's", "", f"| of {n:,} | without `own` | `own` \"auto\" |", "|---|---:|---:|", *(f"| {k} | {every[WITHOUT][k]:,} | {every[AUTO][k]:,} |" for k in names), "",
                     "The same means its items in its places with scores within 0.001. The gateway shows a customer's own items first.", "",
                     "## Shop by shop", "", "| shop | period | requests | a bundle of 0.5.0: answers of both gateways to the bit the same, without `own`, with 5 and with \"auto\" | the replay's lists, without `own` | with \"auto\" | lists without `own` that the column changes |", "|---|---:|---:|---:|---:|---:|---:|", *rows, "",
                     "## Two versions at once", "", f"The gateways of 0.5.0 and of here side by side on one Valkey, each with its own builder's bundle of the row {share.PAIR[0]}, {share.PAIR[1] + 1}:", "",
                     f"- Their {t['alike']:,} answers are those that each gives alone", f"- Of {t['events']:,} events, sent to either in turn, one for each customer, {t['seen']:,} of the {2 * t['events']:,} answers of both to `own` 100 show the item as bought, and the {t['full']:,} others hold 100 items that the customer bought more often", f"- {t['back'].capitalize()}, without a warning", "",
                     f"The gateway of 0.5.0, given the bundle of here, at a swap answers {t['swap'][0]} and goes on with its own:", "", "```", json.dumps(t["swap"][1], ensure_ascii=False), "```", "", "and at its start ends with:", "", "```", t["start"], "```"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The column from an item's partners through the builder and the gateway (D283).")
    sub = p.add_subparsers(dest="step", required=True)
    for step, tree in (("ask", "old"), ("replay", "study"), ("together", "old"), ("off", "before"), ("table", "old")):
        s = sub.add_parser(step)
        if step == "replay":
            s.add_argument("data", type=pathlib.Path)
        s.add_argument("work", type=pathlib.Path)
        if step == "table":
            s.add_argument("out", type=pathlib.Path)
        s.add_argument(f"--{tree}", type=pathlib.Path, required=True, metavar="TREE")
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step == "together":
            s.add_argument("--valkey", required=True, metavar="HOST:PORT")
    a = p.parse_args()
    a.work = a.work.resolve()
    if a.step == "together":
        shared().together(a)
    elif a.step == "table":
        if a.out.exists():
            sys.exit(f"{a.out} exists")
        table(a)
    else:
        with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
            if a.step == "ask":
                share = shared()
                list(ex.map(share.asked, [(b, share.trees(a.old.resolve()), a.work) for b in BUNDLES]))
            elif a.step == "replay":
                list(ex.map(replayed, [(b, a.study.resolve(), a.data.resolve(), a.work) for b in BUNDLES]))
            else:
                for b, differ in zip(BUNDLES, ex.map(built_off, [(b, a.before.resolve(), a.work) for b in BUNDLES])):
                    if differ:
                        sys.exit(f"{b}: without the table and of before differ: {differ}")
                print(f"{len(BUNDLES)} bundles without the table are those of before, byte for byte")
