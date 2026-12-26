"""The confirmation of the candidate for 0.6.0 on orders that nobody here has
read (docs/registration/candidate-060.md, docs/DECISIONS.md, D263 to D278).

usage: candidate.py orders WORK (--registered COMMIT | --rehearse READ)
       candidate.py ask WORK --old TREE [--jobs N]
       candidate.py table WORK OUT
       candidate.py draws READ OUT [--jobs N]

orders downloads the sets of the registration, takes from X5's file the
remainders of FULL alone, and cuts the small shops. It refuses to start unless
COMMIT is on origin and holds this program, the builder and the gateway as they
stand. --rehearse takes orders that were read before, from READ, the WORK of
own_auto.py and small_shops.py: X5-0 and `uci` for the full shops, and small
shops of `electronics` and `cosmetics`. ask builds every bundle and asks for
every list. OLD's tree is that of 0.5.0, a worktree at its commit with
bin/gateway built in it, as here. A run that stops goes on where it was. table
applies LINES, the rule, and writes everything at once, or nothing where the
run is not whole or a program did not do what it says. draws says how often
LINES catch a harm of the size that they name and let a change without harm
pass, by draws from orders that were read before. None of what WORK holds
enters the repository. OUT must not exist.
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
import re
import shutil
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
import together

import numpy as np

OLD = "12c7fd84644e"  # what 0.5.0 is made of
REGISTRATION, DRAFT = "docs/registration/candidate-060.md", "**A draft."
SPAN, SEEDS = ba.SPAN, again.SEEDS
FULL = {"X5": tuple(f"X5-{rest}" for rest in range(5, 15)), "Iowa": ("Iowa",)}  # the remainders 15 to 19 stay unread
IOWA = "https://idh-be.iowa.gov/api/v1/datasets/1261/rows.csv"
SMALL = {"marketplace": ((400, 84), (800, 150), (3200, 14)), "megamarket": ((200, 120), (800, 225), (3200, 20))}  # the customers of a shop, and how many shops of the size in each period, by shape.md
REHEARSED = {"X5": ("X5-0",), "Iowa": ("uci",)}, {"electronics": ((1600, 3), (3200, 3)), "cosmetics": ((800, 3), (1600, 3)), "uci": ((400, 2),)}  # of the last nearly every shop has 50 or more who bought again
JUDGES = oa.JUDGES
OURS, THEIRS = "the candidate", "0.5.0"
LISTS = ("list a", "list b", "list c", "BM25", "best sellers")
SOURCES = ("`marketplace` is [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), "
           "`megamarket` [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket) (CC BY 4.0), and Iowa [Iowa Liquor Sales, 2024](https://catalog.data.gov/dataset/iowa-liquor-sales-2024) (CC BY 4.0).")


# The rule


NEW = "new items"  # the right items that are new to the customer


class Line(NamedTuple):
    """What the rule asks of the change of the right items over 0.5.0's: that its interval lies wholly above size where a gain is asked for, and wholly above -size where a loss may not be so large. With for_each a larger loss of new items can be paid for: the interval may lie as low as -floor if the right items found in all, beyond for_each for each new one lost, have an interval wholly above 0."""

    of: str  # the shop, or the group of small shops
    who: str
    size: float
    gain: bool = False
    for_each: int | None = None
    floor: float | None = None

    def holds(self, x):
        """x is the change with the ends of its interval, and for a line with for_each the lower end of what is found beyond it."""
        return bool(x[1] > (self.size if self.gain else -self.size) or self.for_each is not None and x[1] > -self.floor and x[3] > 0)

    def __str__(self):
        return f"{self.of}, {self.who}: the interval lies above {self.size if self.gain else -self.size:+.1%}" + (f", or above {-self.floor:+.0%} with {self.for_each} right items more in all for each one lost" if self.for_each else "")


LINES = (
    Line("X5", "all", .005, gain=True), Line("X5", "one order", .01), Line("X5", "several orders", .005), Line("X5", NEW, .05),
    Line("Iowa", "all", .02), Line("Iowa", NEW, .15),
    Line("1 to 9", "others", 0., gain=True), Line("1 to 9", "its own", 0., gain=True), Line("10 to 49", "others", .02), Line("10 to 49", "its own", .02),
    Line("50 or more", "others", .02), Line("50 or more", "its own", .02),
    *(Line(group, NEW, ss.LESS, for_each=ss.FOR_EACH, floor=.15) for group in ("1 to 9", "10 to 49", "50 or more")),
)  # A further change's lines go here, what their failure takes out goes into outcome, and draws counts them with these.
FEW = "1 to 9", "10 to 49"  # the shops that get the general weights
BOTH, LARGE, NEITHER = "The share and the general weights go in", "The share goes in where 50 or more customers bought an item again, and every other shop gets 0.5.0's weights (build.py's FEW_ARE_DRAWN is False)", "Neither goes in"


def judged(changes, short=()):
    """Of each line whether it holds, by changes, {(of, who): what holds takes}. One without its customers or shops does not, and none on the full shops short, of which a bundle was taught by fewer than ENOUGH who bought an item again: it would not judge the share alone."""
    return {line: line.of not in short and (line.of, line.who) in changes and line.holds(changes[line.of, line.who]) for line in LINES}


def outcome(held):
    """What goes in by judged's held, read from the top as in section 8 of the registration."""
    if all(held.values()):
        return BOTH
    return LARGE if all(ok for line, ok in held.items() if line.of not in FEW) else NEITHER


def redrawn(rng, x, draws):
    """The sums over the rows of x in each of so many draws of as many rows, with replacement."""
    n = len(x)
    times = np.bincount((rng.integers(0, n, (draws, n)) + n * np.arange(draws)[:, None]).ravel(), minlength=draws * n).reshape(draws, n)
    return (times.astype(float) @ x.reshape(n, -1)).reshape(draws, *x.shape[1:])


def news(rng, cells, for_each, draws):
    """The change of a group's right new items with its 95% interval over draws of each cell's shops, the lower end of such an interval of the right items more in all less for_each for each new one lost, and how many more there are for each. In a cell others and own customers weigh alike, and what is found more in all is told by 0.5.0's right new items there; of the cells' figures it is the mean, so that a set whose customers buy more has no more say. A cell has for each shop and each kind of customers, in WHO's order, the right own items and new ones by 0.5.0 and by the candidate, and the requests."""
    def of(x):  # the last two axes are the kinds and the columns
        own_before, new_before, own_after, new_after = np.moveaxis((x[..., :4] / np.maximum(x[..., 4:], 1)).mean(-2), -1, 0)
        return np.stack([new_after / new_before - 1, (own_after + new_after - own_before - new_before) / new_before])
    (change, more), (changes, mores) = (sum(some) / len(cells) for some in ([of(x.sum(0)) for x in cells], [of(redrawn(rng, x, draws)) for x in cells]))
    return change, *np.percentile(changes, [2.5, 97.5]), np.percentile(mores + for_each * changes, 2.5), -more / change if change < 0 else math.inf


def pairs_of(cell):
    """A cell of small_shops.Counted as news takes it."""
    return np.array([[[*x.who[w][THEIRS][:2], *x.who[w][OURS][:2], x.who[w][OURS][3]] if w in x.who else [0] * 5 for w in ss.WHO] for x in cell], float)


# The steps


def begun(work, step):
    """Notes that a step of the run starts, once more where it was broken off. After an error of the run itself, such as a degraded answer, none does: what comes next is an amendment."""
    if (work / "stopped.txt").exists():
        sys.exit(f"An answer or a program of this run failed ({work / 'stopped.txt'}), so nothing is decided and no figure is written.")
    if step:
        with open(work / "starts.txt", "a") as f:
            f.write(f"{step} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")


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
        begun(work, "orders")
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
    begun(work, "orders")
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
    data = ba.split_of(work / "full" / name, rows, T)
    assert max(t for *_, t in build.read_split(data, "test", "Shop")) < T, "a side would learn from a judged day"  # the newest of the three files


def bundled(to, tree, data, seed):
    """The version of the bundle in to that the builder of tree makes of the three files in data."""
    there = sorted((to / "bundle").glob("*/manifest.json"))
    return there[0].parent.name if there else sh.bundle(tree, data, to / "bundle", "Shop", seed, **sh.SHOP)


def taught_by(to):
    """How many customers who bought an item again taught the bundle in to, as its builder said."""
    n, = re.findall(r"^build: (\w+) of \d+ customers who came back in the newest orders bought an item again", (to / "bundle/said.txt").read_text(), re.M)
    return 0 if n == "none" else int(n)


def gateway(to, tree, version, data):
    return own.gateway(to, version, [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (sh.free_port(), sh.free_port()), (), tree / "bin/gateway")


def asked(a):
    """A full shop's answers by 0.5.0 and by the candidate on their own builder's bundles, one seed of ALS: without own, with 5 and with "auto"."""
    name, seed, trees, work = a
    to, began = work / "full" / name / str(seed), time.time()
    if (to / "answers.json").exists():
        return
    rows, T = case(name, work)
    users, data, got = oa.customers_of(rows, T), work / "full" / name / "split", {}
    for side, tree in trees.items():
        version = bundled(to / side, tree, data, seed)
        with gateway(to / side, tree, version, data) as g:
            got[side] = {how: [[(i["id"], i["score"], i.get("own", False)) for i in own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, **({} if places is None else {"own": places}))] for u in users] for how, places in again.ASKED.items()}
    (to / "answers.new").write_text(json.dumps({"users": users, "sides": got, "again": taught_by(to / OURS)}))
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
    together.save(out, users=np.array(asked_.users), orders=asked_.orders, **right)


def given(to):
    """Of a small shop that cut wrote: the start of its period, its orders before it, and who is asked, others and its own, with all orders of theirs."""
    with gzip.open(to / "orders.json.gz", "rt") as f:
        d = json.load(f)
    T, mine, judges = d["T"], set(d["mine"]), set(d["judges"])
    ours, theirs = ([tuple(r) for r in d["rows"] if r[0] in some] for some in (mine, judges))
    export = [r for r in ours if r[2] < T]
    assert max(t for *_, t in export) < T, "a side would learn from a judged day"
    return T, export, {w: x for w, x in (("asked", (sorted(judges), theirs)), ("inside", (oa.customers_of(ours, T), ours))) if x[0]}


def found(asked_, lists):
    """Of lists as a gateway gives them, [(item, whether own)...] for each customer, the right items that the customer had, the right new ones and the own items shown."""
    return np.column_stack([counted(asked_, [[i for i, _ in x] for x in lists]), [sum(own_ for _, own_ in x) for x in lists]])


def small(a):
    """A small shop's right items by 0.5.0's lists, the candidate's and the simple ones, for others and for its own customers. Those of the two sides are counted on the very lists that each side's builder and gateway have to give its own customers."""
    to, trees = a
    out, began = to / "right.npz", time.time()
    if out.exists():
        return
    (T, export, who), seed, kept = given(to), int(to.name.split("-")[1]) + 1, to / "kept.npz"
    if not kept.exists():
        ss.keep(kept, seed, ba.Case([], [], True, build.BASELINE_ALS), T, export, who)
    again_, row = gr.study(kept)
    with np.load(kept) as f:
        save = {k.replace(" list/", "/list "): f[k] for k in f.files if k.endswith((" list/a", " list/b", " list/c"))}
        rows, orders_ = {THEIRS: np.insert(f["own_npy"], -1, 0) if len(f["own_npy"]) else None, OURS: row}, int(f["orders"])  # 0.5.0's has no weight for the share
    same, data, items = dict.fromkeys(trees, np.zeros(3, int)), ba.split_of(to, export, T), [None, *sorted({i for _, i, _ in export})]
    for w, (users, theirs) in who.items():
        r, asked_ = oa.Requests(kept, w), ol.Asked(theirs, T)
        assert asked_.users == users
        for side, tree in trees.items():
            lists = gr.listed(r, rows[side], items)
            save[f"{w}/{side}"] = found(asked_, lists)
            if w == "inside":
                same[side] = served(to / side, tree, data, seed, users, T, lists)
        if w == "inside":
            save |= {f"inside/{how}": x for how, x in rivals(theirs, T, *tuned(theirs, T))[1].items() if how in ("BM25", "best sellers")}
    together.save(out, again=again_, orders=orders_, same=[same[THEIRS], same[OURS]], **save)
    for side in trees:  # the bundles, five sixths of what a shop takes on the disk
        shutil.rmtree(to / side, ignore_errors=True)
    print(to.parent.name, to.name, f"{again_} bought again, {time.time() - began:.0f} s", flush=True)


def served(to, tree, data, seed, users, T, lists):
    """Of the lists that the builder and the gateway of tree give a small shop's customers: how many there are, how many hold the items of lists, and how many in the same order."""
    version, same = bundled(to, tree, data, seed), np.zeros(3, int)
    with gateway(to, tree, version, data) as g:
        for u, counted_ in zip(users, lists, strict=True):
            got = [(i["id"], i.get("own", False)) for i in own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, own="auto")]
            same += 1, sorted(got) == sorted(counted_), got == counted_
    return same


def small_dirs(work):
    return sorted(p.parent for p in (work / "small").glob("*/*/orders.json.gz"))


def ask(work, old, jobs):
    if not (at := sh.head(old)).startswith(OLD[: len(at)]) or " " in at:
        sys.exit(f"{old} is at {at}, want {OLD}")
    subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=sh.ROOT, check=True)
    begun(work, "ask")
    try:
        answered(work, old, jobs)
    except SystemExit as end:  # an error, as a degraded answer is; a run that is broken off leaves none
        (work / "stopped.txt").write_text(f"{end}\n")
        raise


def answered(work, old, jobs):
    trees, names = {THEIRS: old, OURS: sh.ROOT}, sorted(p.name.removesuffix(".csv.gz") for p in (work / "orders").glob("*.csv.gz"))
    firsts = [n for n in names if any(n == some[0] for some in (*FULL.values(), *REHEARSED[0].values()))]
    with ProcessPoolExecutor(jobs, max_tasks_per_child=4) as ex:
        list(ex.map(split, [(n, work) for n in names]))
        list(ex.map(asked, [(n, seed, trees, work) for seed in SEEDS for n in names]))
        list(ex.map(small, [(to, trees) for to in small_dirs(work)]))
        for some in (firsts, [n for n in names if n not in firsts]):
            list(ex.map(beside, [(n, work) for n in some]))


# The table


def missing(work, full, small_):
    """What a whole run has written and this one has not."""
    wanted = [work / "small" / name / "cut.json" for name in small_] + [to / "right.npz" for to in small_dirs(work)]
    for name in (n for names in full.values() for n in names):
        wanted += [work / "full" / name / "rivals.npz", *(work / "full" / name / str(seed) / "answers.json" for seed in SEEDS)]
    return [str(p.relative_to(work)) for p in wanted if not p.exists()]


def full_of(work, names):
    """A full shop's requests: whose they are, their orders before, and by each list the right items, a mean over the seeds; how many of the answers without own and with 5 are 0.5.0's; and the fewest customers who bought an item again and taught one of the bundles."""
    parts, same, least = [], Counter(), math.inf
    for name in names:
        rows, T = case(name, work)
        asked_, by = ol.Asked([r for r in rows if r[2] < T + SPAN], T), {}
        for seed in SEEDS:
            d = json.loads((work / "full" / name / str(seed) / "answers.json").read_text())
            assert d["users"] == asked_.users
            least = min(least, d["again"])
            for side in (THEIRS, OURS):
                by.setdefault(side, []).append(asked_.right([[i for i, *_ in items] for items in d["sides"][side]["own auto"]]))
            for how in ("without own", "own 5"):
                same["the same"] += sum(x == y for x, y in zip(d["sides"][THEIRS][how], d["sides"][OURS][how], strict=True))
                same["of"] += len(asked_.users)
        with np.load(work / "full" / name / "rivals.npz") as f:
            by = {side: np.mean(x, 0) for side, x in by.items()} | {how: f[how] for how in LISTS}
        parts.append((np.char.add(f"{name} ", asked_.users), asked_.orders, by))
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), {k: np.concatenate([p[2][k] for p in parts]) for k in parts[0][2]}, same, least


def full_changes(users, orders_, by):
    """{who: the change of the candidate's right items over 0.5.0's, with its interval}, for all, by the orders before, and of the new items alone."""
    a, b = by[THEIRS], by[OURS]
    out = {who: ba.change_of(a[k].sum(1), b[k].sum(1), users[k]) for who, (lo, hi) in oa.GROUPS.items() if (k := (orders_ >= lo) & (orders_ <= hi)).any()}
    return out | {NEW: ba.change_of(a[:, 1], b[:, 1], users)}


def shop_of(to):
    with np.load(to / "right.npz") as f:
        who = {w: {k.split("/")[1]: np.append(f[k].sum(0), [0] * (3 - f[k].shape[1]) + [len(f[k])]) for k in f.files if k.startswith(f"{w}/")} for w in ss.WHO}
        return ss.Counted(to.parent.name, ss.group_of(int(f["again"])), 0, int(f["orders"]), True, {w: x for w, x in who.items() if x}, {"same": f["same"]})


def small_changes(shops_, against=THEIRS):
    """{(group, who): the mean over the group's cells of the candidate's change over another list, with its interval over draws of the cells' shops}, and against 0.5.0 as news gives it that of the new items."""
    cells, out = ss.cells_of(shops_), {}
    for g in map(ss.group_of, (lo for lo, _ in ss.GROUPS)):
        some = [cell for (_, h), cell in cells.items() if h == g]
        out |= {(g, title): ss.over_shops(theirs, w, OURS, against) for w, title in ss.WHO.items() if (theirs := [cell for cell in some if any(w in x.who for x in cell)])}
        if some and against == THEIRS:
            out[g, NEW] = news(np.random.default_rng(sh.SEED), list(map(pairs_of, some)), ss.FOR_EACH, sh.RESAMPLES)
    return out


def table(work, out):
    begun(work, None)
    made = json.loads((work / "made-of.json").read_text())
    rehearsal = "rehearsal" in made
    full, small_ = REHEARSED if rehearsal else (FULL, SMALL)
    if holes := missing(work, full, small_):
        sys.exit(f"The run is not whole, so nothing is decided and no figure is written: {', '.join(holes)}")
    found, shops_ = {shop: full_of(work, names) for shop, names in full.items()}, [shop_of(to) for to in small_dirs(work)]
    same, lists = sum((alike for *_, alike, _ in found.values()), Counter()), np.sum([x.size["same"] for x in shops_], 0)
    programs = {"X5 and Iowa: without `own` and with 5 every answer is 0.5.0's, item by item, scores included": 0 < same["of"] == same["the same"],
                "small shops: the lists of either side's gateway hold the items that are counted, but for one in a thousand": all(0 < .999 * n <= items for n, items, _ in lists)}
    if broken := [what for what, ok in programs.items() if not ok]:
        sys.exit(f"This line does not hold, so nothing is decided and no figure is written: {'; '.join(broken)}")
    changes, rows, beside_ = small_changes(shops_), [], []
    for shop, (users, orders_, by, *_) in found.items():
        some = full_changes(users, orders_, by)
        changes |= {(shop, who): x for who, x in some.items()}
        for who, x in some.items():
            lo, hi = oa.GROUPS.get(who, (1, 10**9))
            k = (orders_ >= lo) & (orders_ <= hi)
            rows.append(f"| {shop} | {who} | {k.sum():,} | " + " | ".join("{:.4f} + {:.4f}".format(*by[side][k].mean(0)) for side in (THEIRS, OURS)) + f" | {finer(x)} |")
        for how in LISTS:
            beside_.append(f"| {shop} | {len(users):,} | {how} | " + "{:.4f} + {:.4f}".format(*by[how].mean(0)) + f" | {finer(ba.change_of(by[how].sum(1), by[OURS].sum(1), users))} |")
    short = {shop: least for shop, (*_, least) in found.items() if least < build.ENOUGH}
    held, few = judged(changes, short), {how: small_changes(shops_, how) for how in LISTS[:3]}
    by_set = []
    for (source, group), cell in sorted(ss.cells_of(shops_, 1).items(), key=lambda x: (x[0][0], [ss.group_of(lo) for lo, _ in ss.GROUPS].index(x[0][1]))):
        for w, title in ss.WHO.items():
            if have := [x for x in cell if w in x.who]:
                by_set.append(f"| {source} | {group} | {len(cell)} | {np.median([x.orders for x in cell]):,.0f} | {title} | {sum(x.who[w][OURS][3] for x in have):,.0f} | " + " | ".join("" if k not in have[0].who[w] else (ss.cell_text if k not in LISTS else "{0[0]:.4f} + {0[1]:.4f}".format)(ss.per_request(have, w, k)) for k in (THEIRS, OURS, *LISTS)) + " |")
    text = ["# The candidate for 0.6.0 on unread orders", "", f"`candidate.py table` at {sh.head()}, " + ("**a rehearsal on orders that were read before.** It shows that the program runs, and decides nothing." if rehearsal else f"registered at {made['registered']} (docs/registration/candidate-060.md)."), "",
            f"**{'If it decided: ' if rehearsal else ''}{outcome(held)}.**", "", "## The rule", "", "| line | the change over 0.5.0 | |", "|---|---|---|",
            *(f"| {line} | {finer(changes[line.of, line.who]) if (line.of, line.who) in changes else 'nobody to count'} | {'holds' if ok else '**does not hold**' + (', since too few bought again' if line.of in short else '')} |" for line, ok in held.items()),
            *(f"| {shop}: 50 or more customers who bought an item again teach each bundle | {least} at the least | {'**does not hold**' if shop in short else 'holds'} |" for shop, (*_, least) in found.items()), *(f"| {what} | | holds |" for what in programs), "",
            "## Full shops", "", f"Right items of ten with `own` \"auto\", bought before + new, a mean over {len(SEEDS)} seeds of ALS, by each side's own builder and gateway. 95% intervals over {sh.RESAMPLES:,} draws of the customers.", "", "| shop | customers | requests | 0.5.0 | the candidate | change |", "|---|---|---:|---|---|---|", *rows, "",
            "## Small shops", "", "The candidate's change: the mean over the group's sets, with a 95% interval over draws of each set's shops.", "", "| customers who bought an own item again | asked | over 0.5.0 | " + " | ".join(f"over {how}" for how in few) + " |", "|---|---|" + "---|" * 4,
            *(f"| {g} | {w} | {oa.span(x[:3])} | " + " | ".join(oa.span(some[g, w]) if (g, w) in some else "" for some in few.values()) + " |" for (g, w), x in changes.items() if g not in full), "", "How many more right items in all it finds for each new one that it loses: " + ("; ".join(f"{g}: {x[4]:.1f}" for (g, w), x in changes.items() if g not in full and w == NEW and x[4] < math.inf) or "it loses none") + ".", "",
            "By set, right items of ten, bought before + new, and of the two sides the own items shown:", "", "| set | who bought an own item again | shops | orders | asked | requests | " + " | ".join((THEIRS, OURS, *LISTS)) + " |", "|---|---|---:|---:|---|---:|" + "---|" * (2 + len(LISTS)), *by_set, "",
            "## Beside it, in no line of the rule", "", "| shop | requests | list | right of ten | the candidate over it |", "|---|---:|---|---|---|", *beside_, "", "## The orders", "", *([] if rehearsal else [SOURCES, ""]),
            "- Started: " + ", ".join(f"`{step}` {n} time{'s' * (n > 1)}" for step, n in Counter(x.split()[0] for x in (work / "starts.txt").read_text().splitlines()).items()),
            *(f"- `{p.parent.name}`: " + ", ".join(f"{n} {what}" for what, n in json.loads(p.read_text()).items()) for p in sorted((work / "small").glob("*/cut.json"))), *(f"- Of {n:,} lists of the gateway of {side} in small shops {items:,} hold the items that are counted, {order:,} in the same order" for side, (n, items, order) in zip((THEIRS, OURS), lists))]
    sh.write(out, text)


# How often the rule is right


DRAWS, RESAMPLED = 1000, 500  # registrations drawn, and of each the draws of its shops for an interval
COMING_BACK = {"1 to 9": 43, "10 to 49": 88, "50 or more": 354}  # the least that shape.md has of a shop's own customers in 28 days, at the sizes of SMALL
EXPECTED = {"1 to 9": 150, "10 to 49": 440, "50 or more": 38}  # small shops of a set, the fewer of the two, that shape.md lets expect of SMALL
TRIED = (10, 20, 38, 60, 80, 100, 125, 150, 200, 300, 440)  # small shops of a set in a group
OFTEN = .99  # how often a line on small shops has to let a change without harm pass, and one that asks for a gain the change as it was
STORES = 1500  # Iowa's shops that order in 28 days, whose number nobody here has read; its catalogue speaks of all that sell liquor
DRIFT = .02  # how much a change of the new items may differ from one set and its periods to the next, as a standard deviation
PAID = .11, 4.4  # what D248's change lost of the new items where 1 to 9 bought again, and found in all for each
WORTH = {"as it was": lambda line: None, "worth nothing": lambda line: 0., "half the size lost": lambda line: -line.size / 2, "the size lost": lambda line: -line.size}
MOVED = {"worth nothing": 0., "5% lost": -.05, "10% lost": -.1, "15% lost": -.15, "as it was": None, "11% lost, 4.4 more in all for each": PAID}  # what the lines on new items are asked with DRIFT and without


def read_full(a):
    """Of a period of a full shop that was read, a mean over the seeds: the orders before, and the right items, own and new, of `own` "auto" of 0.5.0 and with the share."""
    read, name, at = a
    some = []
    for seed in SEEDS:
        path = read / "read" / name / f"{seed}-{at}.npz"
        r = oa.Requests(path)
        some.append(np.concatenate([ss.by_050(r)[:, :2], ss.shown_by(r, oa.Numbers(r, r.file["items"]), ss.row_by(None, ss.lessons_of(path), None), *ss.lessons_of(path)[2:])[:, :2]], 1))
    return r.d["orders"], np.mean(some, 0)


def read_small(a):
    """Of a small shop that was read its source, its group, whether the split takes it, and by who is asked for of each request the right items, own and new, by 0.5.0's weights and by the candidate's, these with the general weights of the other full shops."""
    path, general = a
    taught, who = ss.lessons_of(path), {}
    again_ = ss.again_of(taught)
    for w in ss.WHO:
        if f"{w}/user" in np.load(path).files:
            r = oa.Requests(path, w)
            who[w] = np.concatenate([ss.by_050(r)[:, :2], ss.shown_by(r, oa.Numbers(r, r.file["items"]), ss.row_by(gr.WAY if again_ < build.ENOUGH else None, taught, general), *taught[2:])[:, :2]], 1).astype(float)
    return ss.source_of(path.parent.name), ss.group_of(again_), int(np.load(path)["known"]) >= build.GOLDEN_CASES, who, int(path.stem.split("-")[1])


def general_of(source):
    """The mean of the weights that the other four shops teach, by the table that ends check.md (D248)."""
    return np.mean([w for shop, w in gr.of_the_record().items() if shop != source], 0)


class Cell:
    """The small shops of a source and a group that were read, to draw others from: shops with replacement, and in each as many of its own customers, with replacement too, as a shop of the registration is asked for. Its others it keeps."""

    def __init__(self, shops_, back):
        """shops_ are the who of read_small."""
        self.back, own_ = back, [x.get("inside", np.zeros((0, 4))) for x in shops_]
        self.others = np.array([[*x["asked"].sum(0), len(x["asked"])] for x in shops_], float)
        self.own, self.size = np.concatenate(own_), np.array(list(map(len, own_)))
        self.start = np.cumsum(self.size) - self.size
        each = [x.mean(0) for x in own_ if len(x)]
        self.all = np.stack([self.others.sum(0), back * np.append(np.sum(each, 0), len(each))])  # what drawn gives if it takes every shop once, whose own customers weigh alike then

    def drawn(self, rng, n):
        """n shops as news takes a cell's."""
        k = rng.integers(0, len(self.size), n)
        at = self.start[k][:, None] + (rng.random((n, self.back)) * self.size[k][:, None]).astype(int)
        own_ = np.column_stack([self.own[np.minimum(at, len(self.own) - 1)].sum(1), np.full(n, self.back)])
        return np.stack([self.others[k], own_ * (self.size[k] > 0)[:, None]], 1)  # a shop to which nobody came back has none of its own

    def scaled(self, x, who, worth):
        """Shops x with the candidate's right items scaled so that over all shops that were read the change of those that who names is worth so much, or as it was for None. A worth of the new items leaves the own ones as they were with 0.5.0, or, given with a number, adds so many own items that there are as many more in all for each new one lost."""
        if worth is None:
            return x
        lost, each = worth if isinstance(worth, tuple) else (-worth, None)
        by, (own_before, new_before, own_after, new_after, _) = np.ones((2, 5)), self.all.T
        if who == NEW:
            by[:, 2], by[:, 3] = (own_before + (each + 1) * lost * new_before if each else own_before) / own_after, new_before * (1 - lost) / new_after
        else:
            by[:, 2:4] = ((own_before + new_before) * (1 + worth) / (own_after + new_after))[:, None]
        return x * by


def interval(a, b, worth, scale):
    """The change of b over a with its 95% interval over the customers, where b is scaled so that over all orders read its change is worth."""
    b = b * (1 + worth) / scale
    change = b.mean() / a.mean() - 1
    half = 1.96 * (b - (1 + change) * a).std() / math.sqrt(len(a)) / a.mean()
    return change, change - half, change + half


def shops_interval(rng, cells):
    """over_shops' interval by RESAMPLED draws: the mean over cells, each [(right items before, after)...]."""
    drawn = change = 0.
    for x in cells:
        some = redrawn(rng, x, RESAMPLED)
        drawn, change = drawn + (some[:, 1] / np.maximum(some[:, 0], 1) - 1) / len(cells), change + (x[:, 1].sum() / max(x[:, 0].sum(), 1) - 1) / len(cells)
    return change, *np.percentile(drawn, [2.5, 97.5])


def of_line(rng, line, cells):
    """What a line on small shops takes of cells of shops, each as news takes it."""
    if line.who == NEW:
        return news(rng, cells, line.for_each, RESAMPLED)
    w = list(ss.WHO.values()).index(line.who)
    return shops_interval(rng, [np.stack([x[:, w, :2].sum(1), x[:, w, 2:4].sum(1)], 1) for x in cells])


def one_draw(a):
    """For one registration drawn from the orders read: of each line and each of WORTH whether it holds, on small shops for each number of shops of a set in TRIED. Given chosen, the number for each group, of each line on their new items and each of MOVED, with DRIFT and without."""
    seed, full, small_, chosen = a
    rng, out = np.random.default_rng((60, seed)), {}
    for shop, (orders_, x, n) in full.items():
        at = rng.integers(0, len(x), n)
        for line in (line for line in LINES if line.of == shop):
            lo, hi = oa.GROUPS.get(line.who, (1, 10**9))
            before, after = (x[:, [1, 3]] if line.who == NEW else np.stack([x[:, :2].sum(1), x[:, 2:].sum(1)], 1)).T
            all_ = (orders_ >= lo) & (orders_ <= hi)
            was, k = after[all_].sum() / before[all_].sum() - 1, at[all_[at]]
            out |= {(line, what, None): line.holds(interval(before[k], after[k], was if worth(line) is None else worth(line), 1 + was)) for what, worth in WORTH.items()}
    for group, cells in small_.items():
        shops_ = [cell.drawn(rng, TRIED[-1]) for cell in cells]
        for line in (line for line in LINES if line.of == group):
            def holds(n, worth, drift=0.):
                moved = [np.array([1, 1, 1, 1 + drift * z, 1]) for z in rng.standard_normal(len(cells))]
                return line.holds(of_line(rng, line, [cell.scaled(x[:n], line.who, worth) * by for cell, x, by in zip(cells, shops_, moved)]))
            if not chosen:
                out |= {(line, what, n): holds(n, worth(line)) for n in TRIED for what, worth in WORTH.items()}
            elif line.who == NEW:
                out |= {(line, what, drift): holds(chosen[group], worth, drift) for what, worth in MOVED.items() for drift in (0., DRIFT)}
    return out


def draws(read, out, jobs):
    full, small_, about = {}, {}, []
    with ProcessPoolExecutor(jobs) as ex:
        for shop, cases, n in (("X5", [(name, 1) for name in oa.X5], None), ("Iowa", [("uci", at) for at in range(len(oa.case("uci", read).starts))], STORES)):
            some = list(ex.map(read_full, [(read, *c) for c in cases]))
            x = np.concatenate([x for _, x in some])
            full[shop] = np.concatenate([o for o, _ in some]), x, n or len(x) * len(FULL["X5"]) // len(oa.X5)
        shops_ = list(ex.map(read_small, [(p, general_of(ss.source_of(p.parent.name))) for p in ss.kept(read)]))
        periods = {source: len(oa.case(source, read).starts) for source in ("electronics", "cosmetics")}
        for group, back in COMING_BACK.items():
            small_[group] = []
            for source in periods:
                some = [x for x in shops_ if x[:3] == (source, group, True)]
                cell = Cell([who for *_, who, _ in some], back)
                small_[group].append(cell)
                by_period = [Cell(some_, back) for at in range(periods[source]) if (some_ := [who for *_, who, k in some if k % periods[source] == at])]
                new = [f"{x:+.1%}" for x in (np.mean((c.all[:, 3] / c.all[:, 4])) / np.mean((c.all[:, 1] / c.all[:, 4])) - 1 for c in by_period)]
                for (w, title), sums in zip(ss.WHO.items(), cell.all):
                    about.append(f"| {source} | {group} | {title} | {len(some)} | {sums[4] / len(some):,.0f} | {sums[2:4].sum() / sums[:2].sum() - 1:+.1%} | {sums[3] / sums[1] - 1:+.1%} | {', '.join(new) if w == 'asked' else ''} |")
        first = list(ex.map(one_draw, [(seed, full, small_, None) for seed in range(DRAWS)], chunksize=10))

        def often(lines, what, n=None, of=first):
            return np.mean([all(x[line, what, n[line.of] if n and line.of in n else None] for line in lines) for x in of])

        on_small, harmless = [line for line in LINES if line.of in COMING_BACK], [line for line in LINES if not line.gain]
        needs = {line: ("as it was",) if line.gain else ("worth nothing", "as it was") if line.who == NEW else ("worth nothing",) for line in on_small}
        needed = {group: next((n for n in TRIED if all(often([line], what, {group: n}) >= OFTEN for line in on_small if line.of == group for what in needs[line])), None) for group in COMING_BACK}
        n = EXPECTED
        moved = list(ex.map(one_draw, [(seed, {}, small_, n) for seed in range(DRAWS)], chunksize=10))
    counts = Counter(x[1:3] for x in shops_)
    sh.write(out, ["# How often the rule of 0.6.0's registration is right", "", f"`candidate.py draws` at {sh.head()}: {DRAWS:,} registrations drawn from orders that were read before. The right items of the change are scaled so that over all of these orders it is worth what the column says over 0.5.0, and as many customers and shops are drawn, with replacement, as the registration would have. In a small shop its own customers are drawn anew too. The scatter from customer to customer and from shop to shop stays what it was, and the lines on one group of shops judge the same ones.", "",
                   f"- A change that harms nobody, worth nothing in each line that asks for no loss, passes all {len(harmless)} of these together in **{often(harmless, 'worth nothing', n):.1%}** of the draws", f"- The change as it was on these orders passes all {len(LINES)} lines together in **{often(LINES, 'as it was', n):.1%}**", f"- A change that loses its size in one line is caught there in **{1 - max(often([line], 'the size lost', n) for line in harmless):.1%}** or more", "",
                   "## Line by line: how often it holds", "", f"With as many shops of each set as the registration should have at the least: {', '.join(f'{k} with {group}' for group, k in n.items())}. For a line that asks for a gain, worth nothing means that a change without effect gets through it by chance.", "", "| line | the change on the orders read | " + " | ".join(WORTH) + " |", "|---|---:|" + "---:|" * len(WORTH),
                   *(f"| {line} | {was_of(line, full, small_):+.2%} | " + " | ".join(f"{often([line], what, n):.1%}" if not line.gain or what in ("as it was", "worth nothing") else "" for what in WORTH) + " |" for line in LINES), "",
                   "## If a change of the new items differs from period to period", "", f"The lines on the new items of small shops, where the change is as the row says over many periods and sets and differs by a standard deviation of {DRIFT:.0%} from one set to the next, beside the same without it. The last row is what the general weights did on read orders over the share alone where 1 to 9 bought again (D248).", "",
                   "| the change of the new items | " + " | ".join(f"{line.of}, {how}" for line in on_small if line.who == NEW for how in ("no drift", "with it")) + " |", "|---|" + "---:|" * 2 * len(COMING_BACK), *(f"| {what} | " + " | ".join(f"{np.mean([x[line, what, drift] for x in moved]):.1%}" for line in on_small if line.who == NEW for drift in (0., DRIFT)) + " |" for what in MOVED), "",
                   "## How many small shops", "", f"Of each set and group so many that every line on the group lets the change pass in {OFTEN:.0%} of the draws: one that asks for a gain the change as it was, one that asks for no loss a change worth nothing, and one on the new items both. A loss of the size is caught by any number, since the whole interval has to lie above it; fewer shops refuse more changes that do no harm. " + "; ".join(f"**{group}: {k or 'none is enough'}**" for group, k in needed.items()) + ".", "",
                   "| shops of a set in each group | a harmless change passes every line | " + " | ".join(f"{line.of}, {line.who}: {what}" for line in on_small for what in needs[line]) + " |", "|---:|---:|" + "---:|" * sum(map(len, needs.values())), *(f"| {k} | {often(harmless, 'worth nothing', dict.fromkeys(COMING_BACK, k)):.1%} | " + " | ".join(f"{often([line], what, {line.of: k}):.1%}" for line in on_small for what in needs[line]) + " |" for k in TRIED), "",
                   "## What was drawn from", "", f"X5: the last 28 days of the remainders 0 to 4, {len(full['X5'][1]):,} requests, of which {full['X5'][2]:,} are drawn, as many as ten remainders would have. Iowa: nobody has read how many shops order there in 28 days. {STORES:,} requests are drawn of the {len(full['Iowa'][1]):,} in every period of `uci`, whose customers are mostly traders too.", "",
                   "| small shops of | who bought an own item again | asked | read, and taken by the split | requests of a shop | the change of all right items | of the new ones | of the new ones by period, others and own alike |", "|---|---|---|---:|---:|---:|---:|---|", *about, "", f"They stand for the two sets of the registration. Of a shop's own customers {' and '.join(f'{k} ({group})' for group, k in COMING_BACK.items())} are drawn, as many as came back in 28 days to the smaller of the shops that are to be cut ([shape.md](shape.md)). The general weights are here the mean of the other full shops, as an unread shop would have them.", "",
                   "Of all small shops that were read, how many the split takes, by how many of their customers taught by an own item bought again: " + ", ".join(f"{g}: {counts[g, True]} of {counts[g, True] + counts[g, False]}" for g in ("0", "1 to 9", "10 to 49", "50 or more")) + "."])


def was_of(line, full, small_):
    """The change of a line on the orders read."""
    if line.of in full:
        orders_, x, _ = full[line.of]
        lo, hi = oa.GROUPS.get(line.who, (1, 10**9))
        x = x[(orders_ >= lo) & (orders_ <= hi)]
        return x[:, 3].sum() / x[:, 1].sum() - 1 if line.who == NEW else x[:, 2:].sum() / x[:, :2].sum() - 1
    return of_line(np.random.default_rng(0), line, [cell.all[None] for cell in small_[line.of]])[0]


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
        ask(a.work, a.old.resolve(), a.jobs)
    if a.step == "table":
        table(a.work, a.out)
    if a.step == "draws":
        draws(a.work, a.out, a.jobs)
