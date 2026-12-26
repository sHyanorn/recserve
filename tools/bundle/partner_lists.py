"""The column from an item's partners (docs/DECISIONS.md, D283) through the builder and the gateway: beside the replay of the study that chose
it, and beside 0.5.0.

usage: partner_lists.py ask WORK --old TREE [--shops NAME...] [--at N...] [--jobs N]
       partner_lists.py replay DATA WORK --study TREE [--shops NAME...] [--at N...] [--jobs N]
       partner_lists.py together WORK --old TREE --valkey HOST:PORT
       partner_lists.py off WORK --before TREE [--shops NAME...] [--at N...] [--jobs N]
       partner_lists.py small WORK SMALL EVERY
       partner_lists.py table WORK OUT --old TREE [--shops NAME...] [--at N...]

WORK holds the lines of BUNDLES' shops, as the step lines of the study's partners.py writes them. small keeps one in EVERY customers of uci in
SMALL for the other steps: of one in 4 fewer than 500 teach, so that the ranker is linear, and of one in 32 fewer than 50 buy an own item again, so
that their weights are drawn to the general ones; the split refuses the earliest periods of these (--at). ask and together are share.py's, with 0.5.0, a
worktree at OLD with bin/gateway built in it, for what was before: ask builds each bundle with either builder and asks for every customer of the
period without `own`, with 5 places and with "auto", and then for every customer who had bought nothing before, at their first moment in it;
together starts both gateways on one Valkey, which it empties before and after. replay gives the lists of partners.py's replay in the worktree at
STUDY for the same customers. The study weighed own items by the column too; here they are weighed without it, as the product does, and with the
repurchase share and the general weights, which the study was made without. off builds each bundle without the table, and with the builder of TREE, the last commit
without it, and ends if a byte differs. table holds the answers against each other and against the replay.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import fresh

import numpy as np

STUDY, BEFORE = "872ab2f1", "fb7b4f20"
BUNDLES = [("Ta-Feng", 0, 1), ("Ta-Feng", 1, 1), *(("uci", at, 1) for at in range(16))]  # and the seed of ALS
SHOPS = ["Ta-Feng", "uci"]
WITHOUT, AUTO = "without own", "own auto"
REPLAYS = REPLAY, ROUNDED = "replay", "replay-rounded"


def shared():
    """share.py, which compares with 0.5.0 and asks BUNDLES."""
    import share
    share.OLD, share.BUNDLES, share.PAIR = "5a81f93f", BUNDLES, BUNDLES[-1]
    return share


def asked(a):
    """share.py's answers for a bundle's customers, and those of both sides for the customers who had bought nothing before the period: how many moments, and at how many both give the same list, scores included. Two weeks into the period the gateways, which have no event of it, answer from the bundle and say so."""
    share, ((name, at, seed), tree, work) = shared(), a
    share.asked(a)
    to = work / "share" / name / f"{seed}-{at}"
    if (to / "strangers.json").exists():
        return
    import own
    import own_auto as oa
    import short_histories as sh
    c, made = oa.case(name, work), json.loads((to / "answers.json").read_text())["bundles"]
    T, first = c.starts[at], {}
    for u, _, t in c.rows:
        first[u] = min(t, first.get(u, t))
    new = sorted((t, u) for u, t in first.items() if T <= t < T + oa.ba.SPAN)
    lists = {"old": [], "new": []}
    for whose in lists:
        with own.gateway(to / whose, made[whose], [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (sh.free_port(), sh.free_port()), (), tree[whose] / "bin/gateway") as g:
            for t, u in new:
                g.request("POST", "/v1/recommend", json.dumps({"user_id": u, "k": sh.K, "ts": t}))
                answer = json.loads(g.getresponse().read())
                lists[whose].append((answer["items"], answer["degraded"]))
    (to / "strangers.json").write_text(json.dumps([len(new), sum(x == y and len(x[0]) == sh.K for x, y in zip(lists["old"], lists["new"]))]))


def replayed(a):
    """Keeps the ten items of the replay for each customer of a period, {customer: {how: [[item, score, own]...]}}, best first. ROUNDED takes
    the column's values from the builder in place of the study's, which differ in the last digits of a float32 alone."""
    (name, at, seed), rounds, study, data, work = a
    out = work / rounds / name / f"{seed}-{at}.json"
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
    share, asked, table = build.bought_again(b.train, b.ix), [], build.partner_table(b.train, b.ix) if rounds == ROUNDED else None

    def rounded(x, ids, *lines):
        if table is not None:
            x[:, columns[-1]] = build.partner_sums(table, *lines)[ids]
    for q in lessons:
        h, t = history(*q.key)[:2]
        rounded(q.x, q.ids, h, t, q.key[1])
        x, y = q.x[way.rows(q.bits)][:, columns], q.y[way.rows(q.bits)]
        own = np.unique(h)
        if len(own):
            asked.append((x, y, None, None, None, np.column_stack([q.own_x[:, [*columns[:-1], -1]], share[own]]), q.own_y))
    k = p.taught(way, p.names(some.tables), lessons, False)
    trees = k.requests >= build.LEAST
    with p.ranker_of([p.names(some.tables)[c] for c in columns]):
        weights = build.own_weights(asked, build.unseen_scores(asked, len(columns), trees), build.OWN_GENERAL)

    # The requests.
    period, share, got = p.Asked(b.case, at + 1, b.rows, b.ix), build.bought_again(b.known, b.ix), {}
    table = build.partner_table(b.known, b.ix) if table is not None else None
    side = b.side(p.tables_of(b.known, b.ix, some.tables), some, False)
    asks = [r for r, h in enumerate(period.hists) if len(h)]
    for r in set(range(len(period.users))) - set(asks):  # nothing within the retention: the best sellers, as a stranger gets them
        got[period.users[r]] = dict.fromkeys((WITHOUT, AUTO), [[items[i], None, False] for i in side.state.best_sellers(period.ts[r], 14 * fresh.DAY, p.sh.K)])
    for r, (ids, bits, x, own, own_x) in zip(asks, side.ask([(period.hists[r], period.ts[r], period.times[r]) for r in asks])):
        rows, lines = way.rows(bits), (period.hists[r], period.times[r], period.ts[r])
        rounded(x, ids, *lines)
        s, ids = k.score(x[rows][:, columns]), ids[rows]
        said = np.column_stack([own_x[:, columns[:-1]], np.log1p(np.bincount(np.searchsorted(own, period.hists[r]))), share[own]]).astype(np.float32)
        mine = build.own_scores(weights, said) if weights is not None else np.zeros(0)
        every = {WITHOUT: (s, ids, np.zeros(len(ids), bool)), AUTO: (np.append(s, mine), np.append(ids, own[: len(mine)]), np.append(np.zeros(len(ids), bool), np.ones(len(mine), bool)))}
        got[period.users[r]] = {w: [[items[i[j]], float(v[j]), bool(o[j])] for j in np.lexsort((i, -v))[: p.sh.K]] for w, (v, i, o) in every.items()}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".new").write_text(json.dumps(got))
    out.with_suffix(".new").rename(out)
    print(rounds, name, at, seed, f"{len(got)} requests, {k.model} of {k.requests}", flush=True)


def small(work, to, every):
    import again
    rows = again.kept_lines(work / "uci/lines.csv.gz")
    kept = {u for u in {u for u, *_ in rows} if fresh.event_id(u, "", 0) % every == 0}
    again.keep_lines(to / "uci/lines.csv.gz", [r for r in rows if r[0] in kept])


def built_off(a):
    """Builds a bundle without the table, and with the builder of before, and returns the names of the files that differ."""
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
    """Of a bundle how many answers of the gateway of now are those of 0.5.0's on its bundle, to the bit, how each list of the bundle of now is
    beside each replay's, how many lists the column changes, and the right items of ten, all requests together: of 0.5.0, of now and of the replay."""
    (name, at, seed), work = a
    import own_auto as oa
    d, c = json.loads((work / "share" / name / f"{seed}-{at}" / "answers.json").read_text()), oa.case(name, work)
    side, bought, T = d["sides"], defaultdict(set), c.starts[at]
    for u, i, t in c.rows:
        if T <= t < T + oa.ba.SPAN:
            bought[u].add(i)
    theirs = {rounds: json.loads((work / rounds / name / f"{seed}-{at}.json").read_text()) for rounds in REPLAYS}
    assert all(sorted(x) == d["users"] for x in theirs.values())
    same = {how: sum(x == y for x, y in zip(side["before"][how], side["the bundle of before, the gateway of now"][how])) for how in side["before"]}
    kinds = {(rounds, how): Counter(kind(got, x[u][how]) for u, got in zip(d["users"], side["now"][how])) for rounds, x in theirs.items() for how in (WITHOUT, AUTO)}
    moved = sum([i for i, *_ in x] != [i for i, *_ in y] for x, y in zip(side["before"][WITHOUT], side["now"][WITHOUT]))

    def right(lists):
        return sum(len(bought[u].intersection(i for i, *_ in x)) for u, x in zip(d["users"], lists))
    found = {how: (right(side["before"][how]), right(side["now"][how]), right([theirs[REPLAY][u][how] for u in d["users"]])) for how in (WITHOUT, AUTO)}
    strangers = json.loads((work / "share" / name / f"{seed}-{at}" / "strangers.json").read_text())
    return len(d["users"]), same, kinds, moved, found, strangers


def kind(got, want):
    """How a list of the gateway's is beside the replay's: its own items stand first, so with some the places are compared among each kind."""
    if {(i, o) for i, _, o in got} != {(i, o) for i, _, o in want}:
        last = min(s for _, s, _ in want if s is not None) if want[0][1] is not None else None
        off = {(i, o) for i, _, o in got} ^ {(i, o) for i, _, o in want}
        near = last is not None and all(abs(s - last) < CLOSE for i, s, o in [*got, *want] if (i, o) in off)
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
    some = [b for b in BUNDLES if b[0] in a.shops and b[1] in a.at]
    with ProcessPoolExecutor(a.jobs) as ex:
        found = list(ex.map(compared, [(b, a.work) for b in some]))
    rows, every = [], defaultdict(Counter)
    for (name, at, seed), (n, same, kinds, moved, right, (strangers, alike)) in zip(some, found):
        if set(same.values()) != {n} or strangers != alike:
            sys.exit(f"{name} {at} {seed}: of {n} answers those of 0.5.0 are {same}, and of {strangers} to customers who had bought nothing {alike}")
        rows.append(f"| {name} | {at + 1} | {n:,} | {3 * n:,} | " + " | ".join(f"{kinds[key]['the same']:,}" for key in kinds) + f" | {moved:,} | {strangers:,} |")
        for key in kinds:
            every[key] += kinds[key]
    n = sum(f[0] for f in found)
    names = sorted({k for c in every.values() for k in c}, key=lambda k: -sum(c[k] for c in every.values()))
    right = {how: [f"{sum(f[4][how][k] for f in found) / n:.4f}" for k in range(3)] for how in (WITHOUT, AUTO)}
    beside = [f"{said}, {how}" for said in ("the replay", "the replay with the builder's column") for how in ("without `own`", "`own` \"auto\"")]
    kept, versions = a.work / "share" / share.PAIR[0] / f"{share.PAIR[2]}-{share.PAIR[1]}" / "together.json", []
    if kept.exists():
        t = json.loads(kept.read_text().replace(str(a.work), "WORK"))
        versions = ["", "## Two versions at once", "", f"The gateways of 0.5.0 and of here side by side on one Valkey, each with its own builder's bundle of the row {share.PAIR[0]}, {share.PAIR[1] + 1}:", "",
                    f"- Their {t['alike']:,} answers are those that each gives alone", f"- Of {t['events']:,} events, sent to either in turn, one for each customer, {t['seen']:,} of the {2 * t['events']:,} answers of both to `own` 100 show the item as bought, and the {t['full']:,} others hold 100 items that the customer bought more often", f"- {t['back'].capitalize()}, without a warning", "",
                    f"The gateway of 0.5.0, given the bundle of here, at a swap answers {t['swap'][0]} and goes on with its own:", "", "```", json.dumps(t["swap"][1], ensure_ascii=False), "```", "", "and at its start ends with:", "", "```", t["start"], "```"]
    sh.write(a.out, ["# The column from an item's partners through the builder and the gateway", "",
                     f"`partner_lists.py table` at {sh.head()}, beside the builder and the gateway of 0.5.0, {share.OLD}, and the replay of `partners.py` at {STUDY}, with {build.PARTNERS} partners, K1 {build.PARTNERS_K1:g} and B {build.PARTNERS_B:g}. Ten places, for every customer who buys in 28 days and had bought before, asked for at their start.{' ' * bool(a.note)}{a.note}", "",
                     "## Lists beside the replay's", "", f"| of {n:,} | " + " | ".join(beside) + " |", "|---|" + "---:|" * 4, *(f"| {k} | " + " | ".join(f"{c[k]:,}" for c in every.values()) + " |" for k in names), "",
                     "The same means its items in its places with scores within 0.001. The gateway shows a customer's own items first. The study adds the weights up in float32 and the builder in float64, so the column differs in its last digits, "
                     "and where a value lies on the edge of two of LightGBM's bins the trees that learn from it are others. The replay with the builder's column has the builder's values there and all else of its own.", "",
                     "| right items of ten, a request | 0.5.0 | the gateway | the replay |", "|---|---:|---:|---:|", *(f"| {said} | " + " | ".join(right[how]) + " |" for said, how in (("without `own`", WITHOUT), ("`own` \"auto\"", AUTO))), "",
                     "## Shop by shop", "", "| shop | period | requests | a bundle of 0.5.0: answers of both gateways to the bit the same, without `own`, with 5 and with \"auto\" | " + " | ".join(f"the lists of {x}" for x in beside) + " | lists without `own` that are not 0.5.0's | customers who had bought nothing, each with 0.5.0's list from the bundle of now |", "|---|" + "---:|" * 9, *rows, *versions])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The column from an item's partners through the builder and the gateway (D283).")
    sub = p.add_subparsers(dest="step", required=True)
    for step, tree in (("ask", "old"), ("replay", "study"), ("together", "old"), ("off", "before"), ("small", None), ("table", "old")):
        s = sub.add_parser(step)
        if step == "replay":
            s.add_argument("data", type=pathlib.Path)
        s.add_argument("work", type=pathlib.Path)
        if step in ("small", "table"):
            s.add_argument("out", type=pathlib.Path)
        if step == "table":
            s.add_argument("--note", default="", help="a sentence on the shops, for the table's head")
        if not tree:
            s.add_argument("every", type=int)
            continue
        s.add_argument("--shops", nargs="+", choices=SHOPS, default=SHOPS, metavar="NAME")
        s.add_argument("--at", nargs="+", type=int, default=range(16), help="the periods, the first 0")
        s.add_argument(f"--{tree}", type=pathlib.Path, required=True, metavar="TREE")
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step == "together":
            s.add_argument("--valkey", required=True, metavar="HOST:PORT")
    a = p.parse_args()
    a.work = a.work.resolve()
    if a.step == "small":
        small(a.work, a.out.resolve(), a.every)
        sys.exit()
    some = [b for b in BUNDLES if b[0] in a.shops and b[1] in a.at]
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
                list(ex.map(asked, [(b, share.trees(a.old.resolve()), a.work) for b in some]))
            elif a.step == "replay":
                list(ex.map(replayed, [(b, rounds, a.study.resolve(), a.data.resolve(), a.work) for rounds in REPLAYS for b in some]))
            else:
                for b, differ in zip(some, ex.map(built_off, [(b, a.before.resolve(), a.work) for b in some])):
                    if differ:
                        sys.exit(f"{b}: without the table and of before differ: {differ}")
                print(f"{len(some)} bundles without the table are those of before, byte for byte")
