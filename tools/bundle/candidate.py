"""The confirmation of the candidate for 0.6.0 on orders that nobody here has
read (docs/registration/candidate-060.md, docs/DECISIONS.md, D263 to D266).

usage: candidate.py orders WORK (--registered COMMIT | --rehearse READ)
       candidate.py ask WORK --old TREE --before TREE [--jobs N]
       candidate.py table WORK OUT
       candidate.py draws READ OUT [--jobs N]

orders downloads the sets of the registration, takes from X5's file the
remainders of FULL alone, and cuts the small shops. It refuses to start unless
COMMIT is on origin and holds this program, the builder and the gateway as they
stand. --rehearse takes orders that were read before, from READ, the WORK of
own_auto.py and small_shops.py: X5-0 and `uci` for the full shops, and small
shops of `electronics` and `cosmetics`. ask builds every bundle and asks for
every list. OLD's tree is that of 0.5.0, BEFORE's the candidate's without the
general weights, each a worktree at its commit with bin/gateway built in it, as
here. A run that stops goes on where it was. table applies LINES, the rule, and
writes everything at once. draws says how often LINES catch a harm of the size
that they name and let a change without harm pass, by draws from orders that
were read before. None of what WORK holds enters the repository. OUT must not
exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import gzip
import io
import json
import math
import os
import subprocess
import time
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import general_row as gr
import own
import own_auto as oa
import own_lists as ol
import shape
import shops
import short_histories as sh
import small_shops as ss

import numpy as np

OLD, BEFORE = "12c7fd84644e", "4c061005d0b3"  # what 0.5.0 is made of, and the candidate without the general weights
REGISTRATION, DRAFT = "docs/registration/candidate-060.md", "**A draft."
SPAN, SEEDS = ba.SPAN, again.SEEDS
FULL = {"X5": tuple(f"X5-{rest}" for rest in range(5, 15)), "Iowa": ("Iowa",)}  # the remainders 15 to 19 stay unread
IOWA = "https://idh-be.iowa.gov/api/v1/datasets/1261/rows.csv"
SMALL = {"marketplace": ((400, 84), (800, 48)), "megamarket": ((200, 120), (800, 72))}  # the customers of a shop, and how many shops of the size in each period, by shape.md
REHEARSED = {"X5": ("X5-0",), "Iowa": ("uci",)}, {"electronics": ((1600, 3), (3200, 3)), "cosmetics": ((800, 3), (1600, 3))}
JUDGES = oa.JUDGES
OURS, THEIRS, NONE = "the candidate", "0.5.0", "without the general weights"
LISTS = ("list a", "list b", "list c", "BM25", "best sellers")


# The rule


class Line(NamedTuple):
    """What the rule asks of an interval of a change in right items: of a gain that it lies wholly above size, of what may not be harmed that it lies wholly above -size."""

    of: str  # the part
    who: str
    gain: bool
    size: float

    def holds(self, change):
        return change[1] > (self.size if self.gain else -self.size)

    def __str__(self):
        return f"{self.of}, {self.who}: the interval lies above {self.size if self.gain else -self.size:+.1%}"


LINES = (
    Line("X5", "all", True, .005), Line("X5", "one order", False, .01), Line("X5", "several orders", False, .005), Line("Iowa", "all", False, .02),
    Line("X5", "new items", False, .05),
    Line("1 to 9", "others", True, 0.), Line("1 to 9", "its own", True, 0.), Line("10 to 49", "others", False, .02), Line("10 to 49", "its own", False, .02),
)


class Kept(NamedTuple):
    """What the rule asks of the right items that are new to the customers of a group's small shops, others and own alike: that their interval lies above -size, or, if the general weights take more, that by an interval above 0 they bring more than for_each right items in all for each new one lost."""

    of: str
    size: float = ss.LESS
    for_each: float = ss.FOR_EACH
    who: str = "new items"
    gain: bool = False

    def holds(self, x):
        return x[0] > -self.size or x[1] > 0

    def __str__(self):
        return f"{self.of}, {self.who}: the interval lies above {-self.size:+.1%}, or {self.for_each} right items more in all for each one lost"


NEW = Kept("1 to 9"), Kept("10 to 49")


def news(rng, cells, for_each, draws):
    """The lower ends of two 95% intervals over draws of each cell's shops: the relative change of the right new items, and the right items more in all less for_each for each new one lost, both on the means over the cells. A cell has for each shop and each kind of customers, in WHO's order, the right own items and new ones without the general weights and with them, and the requests."""
    total = np.zeros((draws, 4))
    for x in cells:
        some = x[rng.integers(0, len(x), (draws, len(x)))].sum(1)
        total += (some[:, :, :4] / np.maximum(some[:, :, 4:], 1)).mean(1) / len(cells)
    lost = total[:, 1] - total[:, 3]
    return np.percentile(-lost / total[:, 1], 2.5), np.percentile(total[:, 2] - total[:, 0] - (1 + for_each) * lost, 2.5)


def pairs_of(cell):
    """A cell of small_shops.Counted as news takes it."""
    return np.array([[[*x.who[w][NONE][:2], *x.who[w][OURS][:2], x.who[w][OURS][3]] if w in x.who else [0] * 5 for w in ss.WHO] for x in cell], float)


# The orders


def write_lines(work, name, rows):
    again.keep_lines(work / "orders" / f"{name}.csv.gz", rows)


def lines_of(work, name):
    return again.kept_lines(work / "orders" / f"{name}.csv.gz")


def iowa(path):
    """A line for a shop that orders a product on a day, without those of no bottle. The answer is a zip of parts, each with the names of its columns in its first line."""
    rows = {}
    with zipfile.ZipFile(path) as z:
        for part in sorted(z.namelist()):
            with z.open(part) as f:
                lines = csv.reader(io.TextIOWrapper(f, "utf-8-sig", newline=""))
                u, i, t, n = shape.columns(next(lines), "store_no", "item_no", "ordered_on", "sales_bottles")
                rows |= dict.fromkeys((r[u], r[i], shops.ms(r[t][:10])) for r in lines if r[u] and r[i] and float(r[n] or 0) > 0)
    return rows


def orders(work, commit, read):
    data = work / "data"
    if read:
        again.held_to(work, {"rehearsal": sh.head(), "read": str(read)})
        full, small = REHEARSED
        for name in (n for some in full.values() for n in some):
            if not (work / "orders" / f"{name}.csv.gz").exists():
                write_lines(work, name, again.kept_lines(read / name / "lines.csv.gz"))
        for name in small:
            if not (work / "small" / name / "cut.json").exists():
                c = again.case(name, HERE, read)
                cut(work, name, shape.lines_of(c.rows), c.starts[-2:], small[name])
        return
    commit = again.registered(commit)
    if DRAFT in subprocess.run(["git", "-C", sh.ROOT, "show", f"{commit}:{REGISTRATION}"], check=True, stdout=subprocess.PIPE, text=True).stdout:
        sys.exit(f"{REGISTRATION} is still a draft at {commit}")
    again.held_to(work, {"registered": commit})
    data.mkdir(parents=True, exist_ok=True)
    wanted = [n for n in FULL["X5"] if not (work / "orders" / f"{n}.csv.gz").exists()]
    if wanted:
        fetched(data / again.X5_FILE, again.X5_URL)
        for rest, rows in oa.x5_rows(data / again.X5_FILE, [int(n.split("-")[1]) for n in wanted]).items():
            write_lines(work, f"X5-{rest}", rows)
        (data / again.X5_FILE).unlink()
    if not (work / "orders/Iowa.csv.gz").exists():
        fetched(data / "iowa.zip", IOWA)
        write_lines(work, "Iowa", iowa(data / "iowa.zip"))
    for name, sizes in SMALL.items():
        if not (work / "small" / name / "cut.json").exists():
            lines, starts = shape.whole_set(name, data)
            cut(work, name, lines, starts, sizes)


def fetched(path, url):
    if not path.exists():
        urllib.request.urlretrieve(url, path.with_suffix(".part"))
        path.with_suffix(".part").rename(path)
    print(f"{path.name} has SHA-256 {build.sha256(path)}", flush=True)


def cut(work, name, x, starts, sizes):
    """Cuts the small shops of a set's lines x, in columns, for the periods that begin at starts, and writes of each what its job needs. The set's customers are parted among the periods, and in one no customer stands in two shops. A shop has all of its customers' orders of the three years before the period and is asked for its own customers and for up to JUDGES others of its period who stand in no shop. The split has to take it, or it is left out and counted."""
    part = np.random.default_rng(60).permutation(len(x.users)) % len(starts)
    n_of = Counter()
    for at, T in enumerate(starts):
        k = (part[x.u] == at) & (x.t >= T - ba.EXPORT) & (x.t < T + SPAN)
        u, i, t = x.u[k], x.i[k], x.t[k]
        before = np.zeros(len(x.users), bool)
        before[u[t < T]] = True
        after = np.zeros(len(x.users), bool)
        after[u[t >= T]] = True
        customers = np.random.default_rng((60, at)).permutation(np.flatnonzero(before))
        by = np.argsort(u, kind="stable")
        starts_, ends = (np.searchsorted(u[by], np.arange(len(x.users)), side) for side in ("left", "right"))

        def rows(some):
            at_ = np.concatenate([by[starts_[c] : ends[c]] for c in some]) if len(some) else np.zeros(0, int)
            return [(str(x.users[a]), str(x.items[b]), int(c)) for a, b, c in zip(u[at_], i[at_], t[at_])]
        taken = 0
        shops_ = []
        for n, many in sizes:
            for k in range(many):
                shops_.append((n, k, customers[taken : taken + n]))
                taken += n
        if taken > len(customers) / 2:
            sys.exit(f"{name}: {taken} customers stand in the shops of the period from {shape.day(T)}, over half of its {len(customers)}")
        rest = customers[taken:]
        rest = rest[after[rest]]
        for n, k, mine in shops_:
            to = work / "small" / name / f"{n}-{k}-{at}"
            judges = np.random.default_rng((60, at, n, k)).permutation(rest)[:JUDGES]
            all_ = shops.inputs(rows(np.concatenate([mine, judges])), math.inf, 1)
            own_ = set(map(str, x.users[mine]))
            export = [r for r in all_ if r[0] in own_ and r[2] < T]
            n_of["cut"] += 1
            if ss.known_customers(export) < build.GOLDEN_CASES:
                n_of["refused by the split"] += 1
                continue
            to.mkdir(parents=True, exist_ok=True)
            with gzip.open(to / "orders.new", "wt") as f:
                json.dump({"T": int(T), "mine": sorted(own_), "judges": sorted(map(str, x.users[judges])), "rows": all_}, f)
            (to / "orders.new").rename(to / "orders.json.gz")
    (work / "small" / name).mkdir(parents=True, exist_ok=True)
    (work / "small" / name / "cut.json").write_text(json.dumps(n_of))
    print(name, dict(n_of), flush=True)


# The lists


def case(name, work):
    """A full shop with its last two periods of 28 days, the last one judged and the one before it for what the rivals choose."""
    rows = lines_of(work, name)
    end = (max(t for *_, t in rows) // fresh.DAY + 1) * fresh.DAY
    return shops.inputs(rows, end, 1), end - SPAN


def split(a):
    name, work = a
    rows, T = case(name, work)
    ba.split_of(work / "full" / name, rows, T)


def asked(a):
    """A full shop's answers by 0.5.0 and by the candidate on their own builder's bundles, one seed of ALS: without own, with 5 and with "auto". With the first seed also which files the general weights change."""
    name, seed, trees, work = a
    to, began = work / "full" / name / str(seed), time.time()
    if (to / "answers.json").exists():
        return
    rows, T = case(name, work)
    users, data, got, differ = oa.customers_of(rows, T), work / "full" / name / "split", {}, None
    files = [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
    for side, tree in ((THEIRS, trees[THEIRS]), (OURS, sh.ROOT)):
        there = sorted((to / side / "bundle").glob("*/manifest.json"))
        version = there[0].parent.name if there else sh.bundle(tree, data, to / side / "bundle", "Shop", seed, **sh.SHOP)
        with own.gateway(to / side, version, files, (sh.free_port(), sh.free_port()), (), tree / "bin/gateway") as g:
            got[side] = {how: [[(i["id"], i["score"], i.get("own", False)) for i in own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, **({} if places is None else {"own": places}))] for u in users] for how, places in again.ASKED.items()}
    if seed == SEEDS[0]:
        if not (to / "new").exists():
            (to / "new").symlink_to(OURS)
        _, differ = gr.pair(to, data, seed, trees[NONE])
    (to / "answers.new").write_text(json.dumps({"users": users, "sides": got, "differ": differ}))
    (to / "answers.new").rename(to / "answers.json")
    print(name, seed, f"{len(users)} requests, {time.time() - began:.0f} s", flush=True)


def counted(asked_, lists):
    """The right items of lists that may be shorter than ten, as a small shop's best sellers are: the ones that the customer had, and the new."""
    return np.array([(len(good & asked_.had[u]), len(good - asked_.had[u])) for u, items in zip(asked_.users, lists, strict=True) for good in [asked_.bought[u].intersection(items)]], float).reshape(-1, 2)


def tuned(rows, T):
    """The setting of BM25 and the days of the best sellers that have the most right items on the 28 days before T, bought items allowed (own_lists.py's wider and THE RULE for the days)."""
    rows, start = [r for r in rows if r[2] < T], T - SPAN
    asked_ = ol.Asked(rows, start)
    settings = sh.load(HERE)[1].BM25 | ol.WIDER
    sums = {n: counted(asked_, ol.unseen(rows, start, asked_, n, True)).sum() for n in settings} if asked_.users else dict.fromkeys(settings, 0)
    (days,), _ = ol.windows(lambda d: [counted(asked_, ol.bestsellers([r for r in rows if r[2] < start], start, asked_, d, True)).sum()])
    return ol.picked(sums, settings), days


def rivals(rows, T, setting, days):
    """The right items of each of LISTS for the customers who buy in the 28 days from T and had bought before."""
    asked_, theirs, c = ol.Asked([r for r in rows if r[2] < T + SPAN], T), ol.Own(rows, T), ol.chosen(rows, T)[1]
    before = [r for r in rows if r[2] < T]
    lists = {**{f"list {how}": theirs.lists(how if how != "c" else c, asked_.users) for how in "abc"}, "BM25": ol.unseen(before, T, asked_, setting, True), "best sellers": ol.bestsellers(before, T, asked_, days, True)}
    return asked_, {how: counted(asked_, x) for how, x in lists.items()}


def beside(a):
    """A full shop's rivals. X5's remainders are one shop, so the first of them chooses for all."""
    name, work = a
    out = work / "full" / name / "rivals.npz"
    if out.exists():
        return
    first = next(some[0] for some in (*FULL.values(), *REHEARSED[0].values()) if name in some)
    chosen = work / "full" / first / "tuned.json"
    if not chosen.exists():
        chosen.write_text(json.dumps(tuned(*case(first, work))))
    rows, T = case(name, work)
    asked_, right = rivals(rows, T, *json.loads(chosen.read_text()))
    np.savez(out, users=np.array(asked_.users), orders=asked_.orders, **right)


def small(a):
    """A small shop's right items by each row of weights and by the simple lists, for others and for its own customers; its bundle by both builders, and the gateway's lists for its own customers beside those that are counted."""
    to, trees = a
    out, began = to / "right.npz", time.time()
    if out.exists():
        return
    with gzip.open(to / "orders.json.gz", "rt") as f:
        d = json.load(f)
    T, rows, mine, judges = d["T"], [tuple(r) for r in d["rows"]], set(d["mine"]), set(d["judges"])
    ours, theirs = ([r for r in rows if r[0] in some] for some in (mine, judges))
    export, seed = [r for r in ours if r[2] < T], int(to.name.split("-")[1]) + 1
    c = ba.Case([], [], True, build.BASELINE_ALS)
    who = {w: x for w, x in (("asked", (sorted(judges), theirs)), ("inside", (oa.customers_of(ours, T), ours))) if x[0]}
    kept = to / "kept.npz"
    if not kept.exists():
        ss.keep(kept, seed, c, T, export, who)
    taught, save = ss.lessons_of(kept), {}
    again_ = ss.again_of(taught)
    rows_ = {NONE: ss.row_by(None, taught, gr.GENERAL), OURS: ss.row_by(gr.WAY if again_ < build.ENOUGH else None, taught, gr.GENERAL)}
    with np.load(kept) as f:
        lists = {k: f[k] for k in f.files if " list/" in k}
        orders_ = int(f["orders"])
    for w in who:
        r = oa.Requests(kept, w)
        numbers = oa.Numbers(r, r.file["items"])
        for side, row in rows_.items():
            save[f"{w}/{side}"] = ss.shown_by(r, numbers, row, *taught[2:])
        auto, none = r.auto(), not len(r.file["own_npy"])
        places = np.zeros(r.size, int) if none else r.places(auto)
        save[f"{w}/{THEIRS}"] = np.column_stack([r.right(r.place(np.zeros(len(r.of)) if none else auto), places), np.minimum(places, r.d["n_own"])])
        save |= {f"{w}/list {how}": lists[f"{w} list/{how}"] for how in "abc"}
    if "inside" in who:
        asked_, right = rivals(ours, T, *tuned(ours, T))
        assert asked_.users == who["inside"][0]
        save |= {f"inside/{how}": right[how] for how in ("BM25", "best sellers")}
    data = ba.split_of(to, export, T)
    (_, new), differ = gr.pair(to, data, seed, trees[NONE])
    _, row = gr.study(kept)
    same = gr.alike(to, new, data, who["inside"][0], T, gr.listed(oa.Requests(kept, "inside"), row, [None, *sorted({i for _, i, _ in export})])) if "inside" in who else [0] * 4
    np.savez(out, again=again_, orders=orders_, differ=np.array(differ, "U16"), same=same, off=float(np.abs(np.load(new / "own.npy") - row).max() / np.abs(row).max()), **save)
    print(to.parent.name, to.name, f"{again_} bought again, {time.time() - began:.0f} s", flush=True)


def small_dirs(work):
    return sorted(p.parent for p in (work / "small").glob("*/*/orders.json.gz"))


def ask(work, old, before, jobs):
    for tree, commit in ((old, OLD), (before, BEFORE)):
        if not (at := sh.head(tree)).startswith(commit[: len(at)]) or " " in at:
            sys.exit(f"{tree} is at {at}, want {commit}")
    subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=sh.ROOT, check=True)
    trees, names = {THEIRS: old, NONE: before}, sorted(p.name.removesuffix(".csv.gz") for p in (work / "orders").glob("*.csv.gz"))
    firsts = [n for n in names if any(n == some[0] for some in (*FULL.values(), *REHEARSED[0].values()))]
    with ProcessPoolExecutor(jobs, max_tasks_per_child=4) as ex:
        list(ex.map(split, [(n, work) for n in names]))
        list(ex.map(asked, [(n, seed, trees, work) for seed in SEEDS for n in names]))
        list(ex.map(small, [(to, trees) for to in small_dirs(work)]))
        for some in (firsts, [n for n in names if n not in firsts]):
            list(ex.map(beside, [(n, work) for n in some]))


# The table


def full_of(work, shop, names):
    """A full shop's requests: whose they are, their orders before, and by each list the right items, a mean over the seeds; how many of the answers without own and with 5 are 0.5.0's; the files that the general weights change."""
    parts, same, differ = [], Counter(), {}
    for name in names:
        rows, T = case(name, work)
        asked_, by = ol.Asked([r for r in rows if r[2] < T + SPAN], T), {}
        for seed in SEEDS:
            d = json.loads((work / "full" / name / str(seed) / "answers.json").read_text())
            assert d["users"] == asked_.users
            for side in (THEIRS, OURS):
                by.setdefault(side, []).append(asked_.right([[i for i, *_ in items] for items in d["sides"][side]["own auto"]]))
            for how in ("without own", "own 5"):
                same[how] += sum(x == y for x, y in zip(d["sides"][THEIRS][how], d["sides"][OURS][how]))
                same[f"{how}, of"] += len(asked_.users)
            if d["differ"] is not None:
                differ[name] = d["differ"]
        with np.load(work / "full" / name / "rivals.npz") as f:
            by = {side: np.mean(x, 0) for side, x in by.items()} | {how: f[how] for how in LISTS}
        parts.append((np.char.add(f"{name} ", asked_.users), asked_.orders, by))
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), {k: np.concatenate([p[2][k] for p in parts]) for k in parts[0][2]}, same, differ


def full_changes(users, orders_, by):
    """{who: the change of the candidate's right items over 0.5.0's, with its interval}, for all, by the orders before, and of the new items alone."""
    a, b = by[THEIRS], by[OURS]
    out = {who: ba.change_of(a[k].sum(1), b[k].sum(1), users[k]) for who, (lo, hi) in oa.GROUPS.items() if (k := (orders_ >= lo) & (orders_ <= hi)).any()}
    return out | {"new items": ba.change_of(a[:, 1], b[:, 1], users)}


def shop_of(to):
    with np.load(to / "right.npz") as f:
        who = {w: {k.split("/")[1]: np.append(f[k].sum(0), [0] * (3 - f[k].shape[1]) + [len(f[k])]) for k in f.files if k.startswith(f"{w}/")} for w in ss.WHO}
        facts = {k: f[k] for k in ("again", "same", "off", "differ")}
        return ss.Counted(to.parent.name, ss.group_of(int(f["again"])), 0, int(f["orders"]), True, {w: x for w, x in who.items() if x}, facts)


def small_changes(shops_, way=OURS, against=NONE):
    """{(group, who): the mean over the group's cells of the change, with its interval over draws of the cells' shops}."""
    cells = ss.cells_of(shops_)
    return {(g, title): ss.over_shops(some, w, way, against) for g in ("0", "1 to 9", "10 to 49", "50 or more") for w, title in ss.WHO.items() if (some := [cell for (_, h), cell in cells.items() if h == g and any(w in x.who for x in cell)])}


def judged(changes, facts):
    """Each line of the rule and whether it holds. changes is {(of, who): an interval}, facts {what: whether it holds}."""
    return [(str(line), line.holds(changes[line.of, line.who]) if (line.of, line.who) in changes else False) for line in LINES] + list(facts.items())


def table(work, out):
    made = json.loads((work / "made-of.json").read_text())
    rehearsal = "rehearsal" in made
    full, changes, facts, text = REHEARSED[0] if rehearsal else FULL, {}, {}, []
    rows, beside_, kinds, same = [], [], [], Counter()
    for shop, names in full.items():
        users, orders_, by, alike, differ = full_of(work, shop, names)
        same += alike
        some = full_changes(users, orders_, by)
        changes |= {(shop, who): x for who, x in some.items()}
        facts[f"{shop}: the general weights change no file"] = not any(differ.values())
        for who, x in some.items():
            lo, hi = oa.GROUPS.get(who, (1, 10**9))
            k = (orders_ >= lo) & (orders_ <= hi)
            rows.append(f"| {shop} | {who} | {k.sum():,} | " + " | ".join("{:.4f} + {:.4f}".format(*by[side][k].mean(0)) for side in (THEIRS, OURS)) + f" | {finer(x)} |")
        for how in LISTS:
            beside_.append(f"| {shop} | all | {len(users):,} | {how} | " + "{:.4f} + {:.4f}".format(*by[how].mean(0)) + f" | {finer(ba.change_of(by[how].sum(1), by[OURS].sum(1), users))} |")
    facts |= {f"{how}: every answer is 0.5.0's": same[how] == same[f"{how}, of"] for how in ("without own", "own 5")}
    shops_ = [shop_of(to) for to in small_dirs(work)]
    found = small_changes(shops_)
    changes |= found
    few = [x for x in shops_ if x.group != "50 or more"]
    for group, (change, each) in ss_news(few).items():
        kinds.append(f"| {group} | {change:+.1%} | {each:.1f} |".replace("inf", ""))
    for line in NEW:
        cells = [pairs_of(cell) for (_, g), cell in ss.cells_of(shops_).items() if g == line.of]
        facts[str(line)] = bool(cells) and bool(line.holds(news(np.random.default_rng(sh.SEED), cells, line.for_each, sh.RESAMPLES)))
    facts["small shops with 50 or more: the general weights change no file"] = all(not x.size["differ"].size for x in shops_ if x.group == "50 or more")
    lists = np.sum([x.size["same"] for x in shops_], 0)
    facts["the gateway's lists are those that are counted, but for one in a thousand"] = lists[1] >= .999 * lists[0]
    lines = judged(changes, facts)
    cells = ss.cells_of(shops_, 1)
    small_rows = []
    for (source, group), cell in sorted(cells.items(), key=lambda x: (x[0][0], [ss.group_of(lo) for lo, _ in ss.GROUPS].index(x[0][1]))):
        for w, title in ss.WHO.items():
            if any(w in x.who for x in cell):
                have = [x for x in cell if w in x.who]
                small_rows.append(f"| {source} | {group} | {len(cell)} | {np.median([x.orders for x in cell]):,.0f} | {title} | {sum(x.who[w][OURS][3] for x in have):,.0f} | " + " | ".join("" if k not in have[0].who[w] else (ss.cell_text if k not in LISTS else "{0[0]:.4f} + {0[1]:.4f}".format)(ss.per_request(have, w, k)) for k in (THEIRS, NONE, OURS, *LISTS)) + " |")
    text = ["# The candidate for 0.6.0 on unread orders", "", f"`candidate.py table` at {sh.head()}, " + ("**a rehearsal on orders that were read before.** It shows that the program runs, and decides nothing." if rehearsal else f"registered at {made['registered']} (docs/registration/candidate-060.md)."), "",
            *([] if rehearsal else [f"**The rule {'holds' if all(ok for _, ok in lines) else 'does not hold'}.**", ""]), "## The rule", "", *(f"- {what}: **{'holds' if ok else 'does not hold'}**" for what, ok in lines), "",
            "## Full shops", "", f"Right items of ten with `own` \"auto\", bought before + new, a mean over {len(SEEDS)} seeds of ALS, by each side's own builder and gateway. 95% intervals over {sh.RESAMPLES:,} draws of the customers.", "", "| shop | customers | requests | 0.5.0 | the candidate | change |", "|---|---|---:|---|---|---|", *rows, "",
            "## Small shops", "", "The change by the general weights: the mean over the group's sets, with a 95% interval over draws of each set's shops.", "", "| customers who bought an own item again | asked | over the candidate without them | over 0.5.0 | " + " | ".join(f"over {how}" for how in LISTS[:3]) + " | the share alone over 0.5.0 |", "|---|---|" + "---|" * 6,
            *(f"| {g} | {w} | " + " | ".join(oa.span(small_changes(shops_, way, other)[g, w]) for way, other in (*((OURS, other) for other in (NONE, THEIRS, *LISTS[:3])), (NONE, THEIRS))) + " |" for g, w in found), "", "What it does to the right items that are new to the customer, and how many more it finds in all for each that it loses:", "", "| customers who bought an own item again | right new items | more in all for each lost |", "|---|---:|---:|", *kinds, "",
            "By set, right items of ten, bought before + new, and of the three sides the own items shown:", "", "| set | who bought an own item again | shops | orders | asked | requests | " + " | ".join((THEIRS, NONE, OURS, *LISTS)) + " |", "|---|---|---:|---:|---|---:|" + "---|" * (3 + len(LISTS)), *small_rows, "",
            "## Beside it, in no line of the rule", "", "| shop | customers | requests | list | right of ten | the candidate over it |", "|---|---|---:|---|---|---|", *beside_, "", "## The orders", "",
            *(f"- `{p.parent.name}`: " + ", ".join(f"{n} {what}" for what, n in json.loads(p.read_text()).items()) for p in sorted((work / "small").glob("*/cut.json"))), f"- Of {lists[0]:,} lists of the gateway in small shops {lists[1]:,} hold the items that are counted, {lists[2]:,} in the same order"]
    sh.write(out, text)


# How often the rule is right


DRAWS, RESAMPLED = 1000, 500  # registrations drawn, and of each the draws of its shops for an interval
COMING_BACK = {"1 to 9": 43, "10 to 49": 88}  # the least that shape.md has of a shop's own customers in 28 days, at the sizes of SMALL
TRIED = (10, 20, 30, 40, 60, 80, 100, 125, 150, 200)  # small shops of a set in a group
OFTEN = .99  # how often a line on small shops has to let a change without harm pass, and one that asks for a gain the change as it was
STORES = 1500  # Iowa's shops that order in 28 days, whose number nobody here has read; its catalogue speaks of all that sell liquor
WORTH = {"as it was": lambda line, was: was, "nothing": lambda line, was: 0., "half the size lost": lambda line, was: -line.size / 2, "the size lost": lambda line, was: -line.size}


def read_full(a):
    """Of a period of a full shop that was read, a mean over the seeds: the orders before, and the right items, own and new, of `own` "auto" of 0.5.0 and with the share."""
    read, name, at = a
    some = []
    for seed in SEEDS:
        path = read / "read" / name / f"{seed}-{at}.npz"
        r = oa.Requests(path)
        auto = r.right(r.place(r.auto()), r.places(r.auto()))
        some.append(np.concatenate([auto, ss.shown_by(r, oa.Numbers(r, r.file["items"]), ss.row_by(None, ss.lessons_of(path), None), *ss.lessons_of(path)[2:])[:, :2]], 1))
    return r.d["orders"], np.mean(some, 0)


def read_small(a):
    """Of a small shop that was read, as shop_of gives it, by the general weights of the other full shops. Of its own customers it keeps as many at random as a shop of the registration is asked for."""
    path, general = a
    taught, who = ss.lessons_of(path), {}
    group = ss.group_of(ss.again_of(taught))
    for w in ss.WHO:
        if f"{w}/user" in np.load(path).files:
            r = oa.Requests(path, w)
            numbers = oa.Numbers(r, r.file["items"])
            k = np.random.default_rng(int(path.stem.replace("-", ""))).permutation(r.size)[: COMING_BACK.get(group, r.size) if w == "inside" else r.size]
            who[w] = {side: np.append(ss.shown_by(r, numbers, ss.row_by(way, taught, general), *taught[2:])[k].sum(0), len(k)) for side, way in ((NONE, None), (OURS, gr.WAY))}
    with np.load(path) as d:
        return ss.Counted(ss.source_of(path.parent.name), group, 0, int(d["orders"]), int(d["known"]) >= build.GOLDEN_CASES, who)


def general_of(source):
    """The mean of the weights that the other four shops teach, by the table that ends check.md (D248)."""
    return np.mean([w for shop, w in gr.of_the_record().items() if shop != source], 0)


def interval(a, b, worth, scale):
    """The change of b over a with its 95% interval over the customers, where b is scaled so that over all orders read its change is worth."""
    d = b * (1 + worth) / scale - a
    return d.mean() / a.mean(), *((d.mean() + side * 1.96 * d.std() / math.sqrt(len(d))) / a.mean() for side in (-1, 1))


def shops_interval(rng, cells, worth):
    """over_shops' interval by RESAMPLED draws: the mean over cells, each [(right items before, after)...] and the cell's change over all that was read, with after scaled so that this is worth, or as it was for None."""
    drawn = change = 0.
    for x, was in cells:
        x = x * [1, (1 + worth) / (1 + was)] if worth is not None else x
        some = x[rng.integers(0, len(x), (RESAMPLED, len(x)))].sum(1)
        drawn, change = drawn + (some[:, 1] / np.maximum(some[:, 0], 1) - 1) / len(cells), change + (x[:, 1].sum() / max(x[:, 0].sum(), 1) - 1) / len(cells)
    return change, *np.percentile(drawn, [2.5, 97.5])


def one_draw(a):
    """For one registration drawn from the orders read: of each line on full shops and each of WORTH whether it holds, and of each on small ones for each number of shops of a set in TRIED."""
    seed, full, small_, new_ = a
    rng, out = np.random.default_rng((60, seed)), {}
    for shop, (orders_, x, n) in full.items():
        at = rng.integers(0, len(x), n)
        for line in LINES:
            if line.of != shop:
                continue
            lo, hi = oa.GROUPS.get(line.who, (1, 10**9))
            before, after = (x[:, [1, 3]] if line.who == "new items" else np.stack([x[:, :2].sum(1), x[:, 2:].sum(1)], 1)).T
            all_ = (orders_ >= lo) & (orders_ <= hi)
            was, k = after[all_].sum() / before[all_].sum() - 1, at[all_[at]]
            out |= {(line, what, None): line.holds(interval(before[k], after[k], worth(line, was), 1 + was)) for what, worth in WORTH.items()}
    for (group, w), cells in small_.items():
        line = next(x for x in LINES if (x.of, x.who) == (group, ss.WHO[w]))
        for n in TRIED:
            some = [(x[rng.integers(0, len(x), n)], x[:, 1].sum() / x[:, 0].sum() - 1) for x in cells]
            out |= {(line, what, n): line.holds(shops_interval(rng, some, None if what == "as it was" else worth(line, 0.))) for what, worth in WORTH.items()}
    for line in NEW:
        for n in TRIED:
            some = [(x[rng.integers(0, len(x), n)], x) for x in new_[line.of]]
            out |= {(line, what, n): bool(line.holds(news(rng, [y if what == "as it was" else worth_news(y, x, worth(line, 0.)) for y, x in some], line.for_each, RESAMPLED))) for what, worth in WORTH.items()}
    return out


def worth_news(some, x, worth):
    """The shops some of a cell x with the general weights scaled so that over all of x they change nothing in the own items and are worth so much in the new ones."""
    own_before, new_before, own_after, new_after, _ = x.sum(0).T
    by = np.ones((x.shape[1], 5))
    by[:, 2], by[:, 3] = own_before / own_after, new_before * (1 + worth) / new_after
    return some * by


def draws(read, out, jobs):
    full, small_, new_, about = {}, {}, {}, []
    with ProcessPoolExecutor(jobs) as ex:
        for shop, cases, n in (("X5", [(name, 1) for name in oa.X5], None), ("Iowa", [("uci", at) for at in range(len(oa.case("uci", read).starts))], STORES)):
            some = list(ex.map(read_full, [(read, *c) for c in cases]))
            x = np.concatenate([x for _, x in some])
            full[shop] = np.concatenate([o for o, _ in some]), x, n or len(x) * len(FULL["X5"]) // len(oa.X5)
        shops_ = list(ex.map(read_small, [(p, general_of(ss.source_of(p.parent.name))) for p in ss.kept(read)]))
        for group in COMING_BACK:
            new_[group] = [pairs_of([x for x in shops_ if (x.source, x.group, x.let_in) == (source, group, True)]) for source in ("electronics", "cosmetics")]
            for w, title in ss.WHO.items():
                small_[group, w] = []
                for source in ("electronics", "cosmetics"):
                    cell = [x for x in shops_ if (x.source, x.group, x.let_in) == (source, group, True) and w in x.who]
                    x = np.array([[y.who[w][side][:2].sum() for side in (NONE, OURS)] for y in cell])
                    small_[group, w].append(x)
                    about.append(f"| {source} | {group} | {title} | {len(cell)} | {np.mean([y.who[w][OURS][3] for y in cell]):,.0f} | {x[:, 1].sum() / x[:, 0].sum() - 1:+.1%} |")
        found = list(ex.map(one_draw, [(seed, full, small_, new_) for seed in range(DRAWS)], chunksize=10))
    every, needs = LINES + NEW, {}
    on_small = [line for line in every if line.of in COMING_BACK]

    def often(lines, what, n=None):
        return np.mean([all(x[line, what, n[line.of] if line.of in COMING_BACK else None] for line in lines) for x in found])

    for line in on_small:
        needs[line] = ("as it was",) if line.gain else ("nothing", "as it was") if line in NEW else ("nothing",)
    needed = {group: next((n for n in TRIED if all(often([line], what, {group: n}) >= OFTEN for line in on_small if line.of == group for what in needs[line])), None) for group in COMING_BACK}
    if None in needed.values():
        print(f"no number of TRIED is enough: {needed}", file=sys.stderr)
    n = {group: k or TRIED[-1] for group, k in needed.items()}
    harmless = [line for line in every if not line.gain]
    counts = Counter((x.group, x.let_in) for x in shops_)
    sh.write(out, ["# How often the rule of 0.6.0's registration is right", "", f"`candidate.py draws` at {sh.head()}: {DRAWS:,} registrations drawn from orders that were read before. The right items of `own` \"auto\" with the change are scaled so that over all of these orders the change is worth what the column says, and as many customers and shops are drawn, with replacement, as the registration would have. The scatter from customer to customer and from shop to shop stays what it was.", "",
                   f"- A change that harms nobody, worth nothing in each line that asks for no loss, passes all {len(harmless)} of these together in **{often(harmless, 'nothing', n):.1%}** of the draws", f"- The change as it was on these orders passes all {len(every)} lines together in **{often(every, 'as it was', n):.1%}**", f"- A change that loses its size in one line is caught there in **{1 - max(often([line], 'the size lost', n) for line in harmless):.1%}** or more", "",
                   "## Line by line: how often it holds", "", "| line | the change on the orders read | as it was | worth nothing | half the size lost | the size lost |", "|---|---:|---:|---:|---:|---:|",
                   *(f"| {line} | {was_of(line, full, small_, new_):+.2%} | " + " | ".join(f"{often([line], what, n):.1%}" if not line.gain or what in ("as it was", "nothing") else "" for what in WORTH) + " |" for line in every), "",
                   "For a line that asks for a gain, worth nothing means that a change without effect gets through it by chance.", "", "## How many small shops", "", f"Of each set and group so many that every line on the group lets the change pass in {OFTEN:.0%} of the draws: one that asks for a gain the change as it was, one that asks for no loss a change worth nothing, and one on the new items both. A loss of the size is caught by any number, since the whole interval has to lie above it; fewer shops refuse more changes that do no harm. " + "; ".join(f"**{group}: {k or 'none is enough'}**" for group, k in needed.items()) + ".", "",
                   "| shops of a set | " + " | ".join(f"{line.of}, {line.who}: {what}" for line in on_small for what in needs[line]) + " |", "|---:|" + "---:|" * sum(map(len, needs.values())), *(f"| {k} | " + " | ".join(f"{often([line], what, {line.of: k}):.1%}" for line in on_small for what in needs[line]) + " |" for k in TRIED), "",
                   "## What was drawn from", "", f"X5: the last 28 days of the remainders 0 to 4, {len(full['X5'][1]):,} requests, of which {full['X5'][2]:,} are drawn, as many as ten remainders would have. Iowa: nobody has read how many shops order there in 28 days. {STORES:,} requests are drawn of the {len(full['Iowa'][1]):,} in every period of `uci`, whose customers are mostly traders too.", "",
                   "| small shops of | who bought an own item again | asked | read, and taken by the split | requests of a shop | the change |", "|---|---|---|---:|---:|---:|", *about, "", f"They stand for the two sets of the registration. Of a shop's own customers {' and '.join(f'{k} ({group})' for group, k in COMING_BACK.items())} at most are kept, as many as came back in 28 days to the smaller of the shops that are to be cut ([shape.md](shape.md)). The general weights are here the mean of the other full shops, as an unread shop would have them.", "",
                   "Of all small shops that were read, how many the split takes, by how many of their customers taught by an own item bought again: " + ", ".join(f"{g}: {counts[g, True]} of {counts[g, True] + counts[g, False]}" for g in ("0", "1 to 9", "10 to 49", "50 or more")) + "."])


def was_of(line, full, small_, new_):
    """The change of a line on the orders read."""
    if line in NEW:
        before, after = np.mean([(x[:, :, [1, 3]].sum(0) / x[:, :, 4:].sum(0)).mean(0) for x in new_[line.of]], 0)
        return after / before - 1
    if line.of in full:
        orders_, x, _ = full[line.of]
        lo, hi = oa.GROUPS.get(line.who, (1, 10**9))
        x = x[(orders_ >= lo) & (orders_ <= hi)]
        return x[:, 3].sum() / x[:, 1].sum() - 1 if line.who == "new items" else x[:, 2:].sum() / x[:, :2].sum() - 1
    w = next(w for w, title in ss.WHO.items() if title == line.who)
    return np.mean([x[:, 1].sum() / x[:, 0].sum() - 1 for x in small_[line.of, w]])


def ss_news(shops_):
    """small_shops.news with the general weights and without."""
    named = [x._replace(who={w: {ss.TODAY: d[NONE], OURS: d[OURS]} for w, d in x.who.items()}) for x in shops_]
    return ss.news(named, OURS)


def finer(x):
    return "{:+.2%} ({:+.2%} to {:+.2%})".format(*x)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The confirmation of the candidate for 0.6.0 (docs/registration/candidate-060.md).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("orders")
    s.add_argument("work", type=pathlib.Path)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--registered", metavar="COMMIT")
    g.add_argument("--rehearse", type=pathlib.Path, metavar="READ")
    s = sub.add_parser("ask")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--before", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--jobs", type=int, default=3)
    s = sub.add_parser("table")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s = sub.add_parser("draws")
    s.add_argument("work", type=pathlib.Path, metavar="READ")
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=3)
    a = p.parse_args()
    a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "orders":
        orders(a.work, a.registered, a.rehearse and a.rehearse.resolve())
    if a.step == "ask":
        ask(a.work, a.old.resolve(), a.before.resolve(), a.jobs)
    if a.step == "table":
        table(a.work, a.out)
    if a.step == "draws":
        draws(a.work, a.out, a.jobs)
