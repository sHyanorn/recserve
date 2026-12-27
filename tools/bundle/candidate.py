"""The confirmation of the candidate for 0.6.0 on orders that nobody here has
read (docs/registration/candidate-060.md, docs/DECISIONS.md, D263 to D296).

usage: candidate.py orders WORK --part PART (--registered COMMIT | --rehearse READ)
       candidate.py ask WORK --old TREE [--jobs N]
       candidate.py figures WORK FILE [--first EARLIER]
       candidate.py table OUT FILE FILE FILE FILE
       candidate.py draws READ OUT [--jobs N]

The run goes in the four PARTS, each with sets of its own and a WORK of its own,
on as many machines. orders downloads the sets of a part, takes from X5's file
the remainders of FULL alone, and cuts the small shops. It refuses to start
unless COMMIT is on origin and holds this program, the builder and the gateway
as they stand, and so do the steps after it. --rehearse takes orders that were
read before, from READ, the WORK of own_auto.py: X5-0 and `uci` for the full
shops, small shops of `electronics`, `cosmetics` and `uci`, and two categories,
whose files are in READ/data. ask builds the bundles of every side and asks for
every list. Of X5 it asks first with the column of either width, by which WIDER
takes one for what follows there; the other parts do not wait for it and ask
with either. OLD's tree is that of 0.5.0, a worktree at its commit with
bin/gateway built in it, as here. A step that is broken off, or killed, goes on
where it was with the same command. Where orders or ask is still at work in WORK
a second one of either says so and ends, and has touched nothing (WORK/lock).

figures reads WORK alone and may run at any time, beside ask too, since a result
is there only once it is whole. It writes what a part has found to one FILE:
means, changes and intervals, and of a small shop its sums. It holds no
customer, no item and no order, so it may leave the machine. Before the part is
whole it writes a digest of each result that is there. Where a machine is lost
with its WORK the part begins anew, and --first takes the last FILE of before:
each result that it had must come out the same, or the run ends. table takes the
FILEs of all parts, which must be of one commit and hold every set once, applies
RULE, step W first, then A's lines, then C's beside the ranker that these leave,
and writes everything at once, or nothing where a part is not there or a program
did not do what it says. The width that WIDER leaves out is dropped before any
line of A or C is counted.

draws says how often the lines catch a harm of the size that they name and let a
change without harm pass, by draws from what small_column.py's ask and full
keep in READ. None of what WORK holds enters the repository. OUT and FILE must
not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import bisect
import contextlib
import csv
import fcntl
import functools
import gzip
import hashlib
import io
import json
import math
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from multiprocessing.context import SpawnContext
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own
import own_auto as oa
import new_lists
import own_lists as ol
import partners as p
import shape
import shops
import short_histories as sh
import small_column as sc
import small_shops as ss
import together

import numpy as np

OLD = "12c7fd84644e"  # what 0.5.0 is made of
REGISTRATION, DRAFT = "docs/registration/candidate-060.md", "**A draft."
SPAN, SEEDS = ba.SPAN, again.SEEDS
FULL = {"X5": tuple(f"X5-{rest}" for rest in range(5, 15)), "Iowa": ("Iowa",)}  # the remainders 15 to 19 stay unread
IOWA = "https://idh-be.iowa.gov/api/v1/datasets/1261/rows.csv"
AMAZON = "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/benchmark/5core/timestamp/"
CATEGORIES = ("Grocery_and_Gourmet_Food", "Sports_and_Outdoors", "Pet_Supplies", "Health_and_Household")  # by D146's rule once more (D291)
EVERY = 2  # of a category's 28 days one in so many is judged, from the first on, for the time
SMALL = {"marketplace": ((400, 84), (800, 150), (3200, 14)), "megamarket": ((200, 120), (800, 225), (3200, 20))}  # the customers of a shop, and how many shops of the size in each period, by shape.md
PARTS = {  # full shops, small ones and categories that one machine asks for, and what a rehearsal has in their place
    "x5": ({"X5": FULL["X5"]}, {}, ()),
    "small": ({"Iowa": FULL["Iowa"]}, SMALL, ()),
    "health": ({}, {}, ("Health_and_Household", "Sports_and_Outdoors")),
    "pet": ({}, {}, ("Pet_Supplies", "Grocery_and_Gourmet_Food")),
}
REHEARSED = {
    "x5": ({"X5": ("X5-0",)}, {}, ()),
    "small": ({"Iowa": ("uci",)}, {"electronics": ((1600, 3), (3200, 3)), "cosmetics": ((800, 3), (1600, 3)), "uci": ((400, 2),)}, ()),  # of the last nearly every shop has 50 or more who bought again
    "health": ({}, {}, ("Video_Games",)),
    "pet": ({}, {}, ("Musical_Instruments",)),
}
KNOWN = {  # the SHA-256 of files that were read before, by again/confirm.md and small-shops/shape.md
    again.X5_FILE: "866ace4ff511aa3ad548efba204b61c48048f020ba327616fafc2939c1e00362",
    "2019-Oct.csv": "8ebca1ad741295297368f2cf0315e3f36853a1a11768fb16babf8c9b83838147",
    "2019-Nov.csv": "7d9932fdf2667f3d800655f55a623d7f71b22ff8d606da55bf93cfc307ebf213",
    "2019-Dec.csv": "da6710fe2ee8a5034ae3d442c6da1b1c5c0b355505eb3a9af14b60774b376dc2",
    "2020-Jan.csv": "5fa680c3c1951ab323b521392fa8413ac5440a21e629cc6df54d1889dd54d951",
    "megamarket.zip": "f6bbc5909c5999ee1009dcb06c0486562520eb71306af40339f0fcbd372f5782",
}
MONTHS = tuple(f"{month}.csv" for month in ("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan", "2020-Feb", "2020-Mar", "2020-Apr"))  # marketplace's files, with the judged days
JUDGES = oa.JUDGES
THEIRS, OURS, ALONE, WITHOUT = "0.5.0", "the candidate", "the column alone", "without the column"  # the sides of the run
LISTS = ("list a", "list b", "list c", "BM25", "best sellers")
SOURCES = ("`marketplace` is [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), "
           "`megamarket` [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket) (CC BY 4.0), and Iowa [Iowa Liquor Sales, 2024](https://catalog.data.gov/dataset/iowa-liquor-sales-2024) (CC BY 4.0). The categories are of [Amazon Reviews 2023](https://amazon-reviews-2023.github.io), 5-core.")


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


WIDTHS = sc.WIDTHS  # the partners of an item that step W chooses between: the first unless the other finds more
WIDER = Line("X5", f"{WIDTHS[1]} partners over {WIDTHS[0]}", 0., gain=True)
START, MOMENT, AUTO, MEAN = "at the start", "at their own moment", "with `own` \"auto\"", "the mean"  # how and of whom the lines on the column ask
GROUPS = ("1 to 9", "10 to 49", "50 or more")
COLUMN = (
    Line("X5", START, .01, gain=True), Line("X5", "one order", .02), Line("X5", MOMENT, 0., gain=True),
    Line("Iowa", START, .05),
    Line("Amazon", MEAN, 0., gain=True), *(Line("Amazon", name, .04) for name in CATEGORIES),
    Line("1 to 9", START, .05), Line("10 to 49", START, .03), Line("50 or more", START, .03),
    Line("X5", AUTO, .005), Line("Iowa", AUTO, .02), *(Line(group, AUTO, .02) for group in GROUPS),
)
LINES = (
    Line("X5", "all", .005, gain=True), Line("X5", "one order", .01), Line("X5", "several orders", .005), Line("X5", NEW, .05),
    Line("Iowa", "all", .02), Line("Iowa", NEW, .15),
    Line("1 to 9", "others", 0., gain=True), Line("1 to 9", "its own", 0., gain=True), Line("10 to 49", "others", .02), Line("10 to 49", "its own", .02),
    Line("50 or more", "others", .02), Line("50 or more", "its own", .02),
    *(Line(group, NEW, ss.LESS, for_each=ss.FOR_EACH, floor=.15) for group in GROUPS),
)
# What nothing above asks, by a reader's counterexamples (D293): "auto" is what a shop asks for, and there the column alone moves the new items, and the losses that the one step and the other allow add up. The sizes are those of LINES, but for Iowa's new items: they are few, and a ranker taught anew moves them by 5%, so that a change that does nothing would pass at 15% in two of three draws alone.
ALONE_TOO = (Line("X5", "one order", .02), Line("X5", NEW, .05), Line("Iowa", NEW, .3), *(Line(group, NEW, .05) for group in GROUPS))
WHOLE = tuple(line._replace(size=.3) if (line.of, line.who) == ("Iowa", NEW) else line for line in LINES if not line.gain)
A_AUTO, C_WHOLE = "A, with auto", "C, over 0.5.0"
RULE = {"W": (WIDER,), "A": COLUMN, A_AUTO: ALONE_TOO, "C": LINES, C_WHOLE: WHOLE}  # a step holds by all of its lines, and A_AUTO is A's and C_WHOLE C's
FEW = "1 to 9", "10 to 49"  # the shops that get the general weights
BOTH, LARGE, NEITHER = "The share and the general weights go in", "The share goes in where 50 or more customers bought an item again, and every other shop gets 0.5.0's weights", "Neither the share nor the general weights go in"


class Form(NamedTuple):
    """What a bundle has of the candidate, and as what build.py is set for it."""

    partners: int  # of an item in the table that the column reads, 0 for none
    share: str = BOTH

    def sets(self):
        return {"PARTNERS": self.partners} | {BOTH: {}, LARGE: {"FEW_ARE_DRAWN": False}, NEITHER: {"FEW_ARE_DRAWN": False, "ENOUGH": math.inf}}[self.share]

    def __str__(self):
        return f"{f'The column goes in, from {self.partners} partners' if self.partners else 'The column does not go in'}. {self.share}"


# The luck of rankers taught anew in a change, as a standard deviation: of the right new items of X5's ten shops with three seeds each, of Iowa with three, and of a category with a ranker for each period, and of all right items with "auto" (draws.md).
LUCK = {"X5": .002, "Iowa": .01, "Amazon": .011, ("X5", AUTO): .0001, ("Iowa", AUTO): .0011,
        ("X5", AUTO, "one order"): .001, ("X5", AUTO, "several orders"): .0002, ("X5", AUTO, NEW): .005, ("Iowa", AUTO, "all"): .002, ("Iowa", AUTO, NEW): .05}  # the last for ALONE_TOO and WHOLE


def forms(width):
    """The sides that the registered commit builds, with the column from width partners; 0.5.0 has a builder of its own."""
    return {OURS: Form(width), ALONE: Form(width, NEITHER), WITHOUT: Form(0)}


ASKS = {THEIRS: ("without own", "own 5", "own auto"), OURS: ("without own", "own auto"), ALONE: ("own auto",), WITHOUT: ("without own", "own 5", "own auto")}


ONCE = {THEIRS: ("own 5",), WITHOUT: ("without own", "own 5")}  # what the full shops are asked for with the first seed alone: it shows that without the column nothing changes, and is counted for nothing else


def named(side, width):
    """A side as it stands in WORK and in a part's file, where the sides with the column are there once for each width."""
    return f"{side}, {width} partners" if side in (OURS, ALONE) else side


def sides_at(widths):
    """{named's name: (side, width)} of all sides, those with the column by each of the widths."""
    return {named(side, n): (side, n) for side in ASKS for n in (widths if side in (OURS, ALONE) else widths[:1])}


def judged_by(x, width):
    """What a part's file says as if the other width had never been asked for: the names lose the one that step W has taken, and what stands under the other is gone."""
    if not isinstance(x, dict):
        return x
    others = tuple(f", {n} partners" for n in WIDTHS if n != width)
    return {k.removesuffix(f", {width} partners"): judged_by(y, width) for k, y in x.items() if not k.endswith(others)}


def compared_by(column):
    """The two sides whose lists step C compares: with the column if step A has taken it, so that the lines judge the share and the general weights alone."""
    return (ALONE, OURS) if column else (THEIRS, WITHOUT)


def judged(step, changes, short=()):
    """Of each line of a step of RULE whether it holds, by changes, {(of, who): what holds takes}. One without its customers or shops does not, and of C none on the full shops short, of which a bundle was taught by fewer than ENOUGH who bought an item again: it would not judge the share alone."""
    return {line: line.of not in short and (line.of, line.who) in changes and line.holds(changes[line.of, line.who]) for line in RULE[step]}


def width_by(held):
    """The width that step W takes, by judged's held of it."""
    return WIDTHS[all(held.values())]


def outcome(held):
    """What goes in by judged's held of each step, as in section 8 of the registration."""
    c = [*held["C"].items(), *held[C_WHOLE].items()]
    return Form(width_by(held["W"]) if all(held["A"].values()) and all(held[A_AUTO].values()) else 0, BOTH if all(ok for _, ok in c) else LARGE if all(ok for line, ok in c if line.of not in FEW) else NEITHER)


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


def pairs_of(cell, before, after):
    """A cell of small_shops.Counted as news takes it, of two lists by their names."""
    return np.array([[[*x.who[w][before][:2], *x.who[w][after][:2], x.who[w][after][3]] if w in x.who else [0] * 5 for w in ss.WHO] for x in cell], float)


def of_all(x):
    """Such a cell with every right item in the place of the new ones, so that news gives the change of all."""
    before, after = x[..., :2].sum(-1), x[..., 2:4].sum(-1)
    return np.stack([0 * before, before, 0 * after, after, x[..., 4]], -1)


# The steps


TAG = "RECSERVE_CANDIDATE_WORK"  # in the environment of every process that a step starts, by which the next one finds those that are left


@contextlib.contextmanager
def alone(work, step):
    """Holds WORK for a step that writes to it. A second one, orders or ask, ends here and has touched nothing. A step that was killed leaves the lock to the next one. The kernel kills the workers, builders and gateways that it had started (own.tie), and the next one kills what is left, a download for one, and goes on when nothing is."""
    with open(work / "lock", "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            f.seek(0)
            sys.exit(f"{work} is held by {f.read().strip() or 'another step'}. Nothing was touched")
        f.truncate(0)
        f.write(f"process {os.getpid()}, `{step}` since {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        f.flush()
        until = time.time() + PATIENCE
        while left := left_in(work):
            if time.time() > until:
                sys.exit(f"Processes of a step before do not end in {work}: {', '.join(map(str, left))}. Nothing was touched")
            for pid in left:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
            time.sleep(.1)
        os.environ[TAG] = str(work)
        try:
            yield
        finally:
            del os.environ[TAG]


PATIENCE = 60  # seconds that a step gives the processes of a killed one to end


def left_in(work):
    """The processes that a step before this one started for WORK, by their environment."""
    out, mine = [], f"{TAG}={work}".encode()
    for q in pathlib.Path("/proc").glob("[0-9]*"):
        with contextlib.suppress(OSError):  # it has ended, or is another user's
            if mine in (q / "environ").read_bytes().split(b"\0") and f"PPid:\t{os.getpid()}\n" not in (q / "status").read_text():
                out.append(int(q.name))
    return sorted(out)


class Kept(SpawnContext):
    """Starts processes as a pool does, and keeps them, to see how each has ended."""

    def __init__(self):
        super().__init__()
        self.all = []

    def Process(self, *args, **more):
        self.all.append(started := super().Process(*args, **more))
        return started


@contextlib.contextmanager
def workers(jobs):
    """A pool of processes that end with this one, a new one for each task, which gives its memory back. With two tasks or more for each the pool of Python 3.13.14 and before starts no other when all have ended, and waits forever. Where one of them was killed it says so, and not that the pool is broken, as it does where one ended by itself. The pool ends the others by SIGTERM then."""
    how = Kept()
    try:
        with ProcessPoolExecutor(jobs, how, max_tasks_per_child=1, initializer=own.tie, initargs=(os.getpid(),)) as ex:
            yield ex
    except BrokenProcessPool as end:
        ended = {x.exitcode for x in how.all} - {0, None}
        if -signal.SIGKILL in ended and ended <= {-signal.SIGKILL, -signal.SIGTERM}:
            raise own.Killed("a worker") from end
        raise


def stop(work, what):
    """Writes down the error that ends a run, after which no step starts: the first one, and whole."""
    if not (work / "stopped.txt").exists():
        (new := work / f"stopped-{os.getpid()}.new").write_text(f"{what}\n")
        new.rename(work / "stopped.txt")


def guarded(f, work, a):
    """f's work on a in a process of the pool. It writes an error down itself, where it happens. The main process hears of it only when the tasks beside it have ended, which takes hours, and may be killed by then, and the next start would go on as if nothing had been."""
    try:
        return f(a)
    except own.Killed:
        raise
    except (SystemExit, Exception) as end:
        stop(work, f"{type(end).__name__}: {end}")
        raise


def begun(work, step):
    """Notes that a step of the run starts, once more where it was broken off. After an error of the run itself, such as a degraded answer, none does: what comes next is an amendment. Every step is of the program that orders began with."""
    if (work / "stopped.txt").exists():
        sys.exit(f"An answer or a program of this run failed ({work / 'stopped.txt'}), so nothing is decided and no figure is written.")
    held_here(json.loads((work / "made-of.json").read_text()))
    if step:
        at_time(work, f"{step} begins")


def at_time(work, what):
    with open(work / "starts.txt", "a") as f:
        f.write(f"{what} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")


def held_here(made):
    """Ends the step unless this program is the one that a part was begun with."""
    if "registered" in made:
        again.registered(made["registered"])
    elif (at := sh.head()) != made["rehearsal"]:
        sys.exit(f"It was begun at {made['rehearsal']}, and this program is at {at}")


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


def orders(work, part, commit, read):
    if not read:
        commit = again.registered(commit)
        if DRAFT in subprocess.run(["git", "-C", sh.ROOT, "show", f"{commit}:{REGISTRATION}"], check=True, stdout=subprocess.PIPE, text=True).stdout:
            sys.exit(f"{REGISTRATION} is still a draft at {commit}")
    again.held_to(work, {"rehearsal": sh.head(), "read": str(read), "part": part} if read else {"registered": commit, "part": part})
    with alone(work, "orders"):
        begun(work, "orders")
        (work / "data").mkdir(parents=True, exist_ok=True)
        if read:
            read_before(work, read, *REHEARSED[part])
        else:
            downloaded(work, *PARTS[part])
        at_time(work, "orders ends")


def read_before(work, read, full, small_, categories):
    """The orders of a rehearsal, from READ."""
    data = work / "data"
    for name in files_of(categories):
        if not (data / name).exists():
            shutil.copy(read / "data" / name, data / "copy")
            (data / "copy").rename(data / name)
        noted(work, name, build.sha256(data / name))
    for name in sorted({n for some in full.values() for n in some} | small_.keys()):
        noted(work, f"{name}/lines.csv.gz", build.sha256(read / name / "lines.csv.gz"))
    for name in (n for some in full.values() for n in some):
        if not (work / "orders" / f"{name}.csv.gz").exists():
            write_lines(work, name, again.kept_lines(read / name / "lines.csv.gz"))
    for name in small_:
        if not (work / "small" / name / "cut.json").exists():
            c = again.case(name, HERE, read)
            cut(work, name, shape.lines_of(c.rows), c.starts[-2:], small_[name])


def downloaded(work, full, small_, categories):
    """The orders of a registered run, each from where it is published."""
    data = work / "data"
    wanted = [n for n in full.get("X5", ()) if not (work / "orders" / f"{n}.csv.gz").exists()]
    if wanted:
        fetched(work, again.X5_FILE, again.X5_URL)
        for rest, rows in oa.x5_rows(data / again.X5_FILE, [int(n.split("-")[1]) for n in wanted]).items():
            write_lines(work, f"X5-{rest}", rows)
        (data / again.X5_FILE).unlink()
    if "Iowa" in full and not (work / "orders/Iowa.csv.gz").exists():
        fetched(work, "iowa.zip", IOWA, held_by)
        write_lines(work, "Iowa", iowa(data / "iowa.zip"))
    for name, sizes in small_.items():
        if not (work / "small" / name / "cut.json").exists():
            lines, starts = shape.whole_set(name, data)
            for q in sorted((data / name).glob("*.sha256")):
                noted(work, q.stem, q.read_text().split()[0])
            if (data / name / "set.zip").exists():
                noted(work, f"{name}.zip", build.sha256(data / name / "set.zip"))
            cut(work, name, lines, starts, sizes)
    for name in files_of(categories):
        fetched(work, name, AMAZON + name)


def files_of(categories):
    return [f"{c}.{part}.csv.gz" for c in categories for part in ("train", "valid", "test")]


def downloads_of(part, rehearsal):
    """The files that orders takes for a part."""
    full, small_, categories = (REHEARSED if rehearsal else PARTS)[part]
    if rehearsal:
        return {*files_of(categories), *(f"{name}/lines.csv.gz" for name in small_), *(f"{n}/lines.csv.gz" for some in full.values() for n in some)}
    return {*files_of(categories), *([again.X5_FILE] if "X5" in full else []), *(["iowa.zip"] if "Iowa" in full else []), *(MONTHS if "marketplace" in small_ else []), *(["megamarket.zip"] if "megamarket" in small_ else [])}


def fetched(work, name, url, sha=build.sha256):
    path = work / "data" / name
    got = path if path.exists() else path.with_suffix(".part")
    if got != path:
        urllib.request.urlretrieve(url, got)
    noted(work, name, sha(got))
    got.rename(path)


def held_by(path):
    """The SHA-256 of what the parts of a zip hold, one after the other. Iowa's server names no length and keeps no copy, so it seems to make its zip anew for each request, and a zip has the time in it."""
    h = hashlib.sha256()
    with zipfile.ZipFile(path) as z:
        for part in sorted(z.namelist()):
            with z.open(part) as f:
                while some := f.read(1 << 20):
                    h.update(some)
    return h.hexdigest()


def noted(work, name, sha):
    """Keeps the SHA-256 of a file that the part is made of. One that was read before, or taken for this part before, must be the same file still."""
    path = work / "downloads.json"
    there = json.loads(path.read_text()) if path.exists() else {}
    if sha != there.get(name, KNOWN.get(name, sha)):
        sys.exit(f"{name} has SHA-256 {sha}, and had {there.get(name, KNOWN.get(name))}")
    kept_answers(path, there | {name: sha})
    print(f"{name} has SHA-256 {sha}", flush=True)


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
    kept_answers(work / "small" / name / "cut.json", n_of)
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


def bundled(to, tree, data, seed, side, width):
    """The version of the bundle in to that a side's builder, that of tree, makes of the three files in data, with the column from width partners where the side has one."""
    if (to / "bundle/said.txt").exists():  # which comes last
        there, = (to / "bundle").glob("*/manifest.json")
        return there.parent.name
    shutil.rmtree(to / "bundle", ignore_errors=True)  # of a step that was broken off
    return sh.bundle(tree, data, to / "bundle", "Shop", seed, sets=forms(width)[side].sets() if side != THEIRS else {}, **sh.SHOP)


def taught_by(to):
    """How many customers who bought an item again taught the bundle in to, as its builder said."""
    n, = re.findall(r"^build: (\w+) of \d+ customers who came back in the newest orders bought an item again", (to / "bundle/said.txt").read_text(), re.M)
    return 0 if n == "none" else int(n)


def gateway(to, tree, version, data):
    return own.gateway(to, version, [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], (sh.free_port(), sh.free_port()), (), tree / "bin/gateway")


NOBODY = "nobody has this ID"


def answered_by(side, width, to, tree, seed, data, rows, T):
    """A full shop's answers by a side on its own builder's bundle, as ASKS has it, for each customer and for one without an order, at the period's start; and by 0.5.0 and the candidate, without own, at each customer's own first moment in the period, before which the gateway gets every order until then. Of the candidate how many who bought an item again taught the bundle."""
    users, version = oa.customers_of(rows, T), bundled(to, tree, data, seed, side, width)
    with gateway(to, tree, version, data) as g:
        got = {how: [[(i["id"], i["score"], i.get("own", False)) for i in own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, **places_of(how))] for u in (*users, NOBODY)] for how in ASKS[side] if seed == SEEDS[0] or how not in ONCE.get(side, ())}
        if side in (THEIRS, OURS):
            got[MOMENT] = at_moments(g, version, [r for r in rows if T <= r[2] < T + SPAN], users)
    said = {"answers": got} | ({"again": taught_by(to)} if side == OURS else {})
    shutil.rmtree(to, ignore_errors=True)
    return said


def kept_answers(path, d):
    path.with_suffix(".new").write_text(json.dumps(d))
    path.with_suffix(".new").rename(path)


def widths(a):
    """The candidate's answers with the column of either width, for a shop of X5 and one seed of ALS."""
    name, seed, trees, work = a
    to, began = work / "full" / name / str(seed), time.time()
    if (to / "widths.json").exists():
        return
    to.mkdir(parents=True, exist_ok=True)
    rows, T = case(name, work)
    kept_answers(to / "widths.json", {n: answered_by(OURS, n, to / f"partners-{n}", trees[False], seed, work / "full" / name / "split", rows, T) for n in WIDTHS})
    print(name, seed, "either width", f"{time.time() - began:.0f} s", flush=True)


def widths_of(work, names):
    """Of X5's customers whose they are and, by (how, width), the right new items without own, a mean over the seeds, a list with one array for each of names."""
    users, right = [], {}
    for name in names:
        rows, T = case(name, work)
        asked_ = ol.Asked([r for r in rows if r[2] < T + SPAN], T)
        users.append(np.char.add(f"{name} ", asked_.users))
        some = [json.loads((work / "full" / name / str(seed) / "widths.json").read_text()) for seed in SEEDS]
        for n in WIDTHS:
            for how in ("without own", MOMENT):
                right.setdefault((how, n), []).append(np.mean([asked_.right(x if how == MOMENT else ids_of(x))[:, 1] for d in some for x in [d[str(n)]["answers"][how]]], 0))
    return users, right


def width_change(work, names):
    """What step W's line takes: over X5's customers the change of the right new items without own at the start from the one width to the other."""
    users, right = widths_of(work, names)
    return widened(ba.change_of(*(np.concatenate(right["without own", n]) for n in WIDTHS), np.concatenate(users)), LUCK["X5"])


def ids_of(answers):
    """The items of a side's answers, but for the last, which is that of a customer without an order."""
    return [[i for i, *_ in items] for items in answers[:-1]]


def width_of(work, names):
    """The width that step W takes, which is kept."""
    if not (path := work / "width.json").exists():
        kept_answers(path, width_by(judged("W", {(WIDER.of, WIDER.who): width_change(work, names)})))
    return json.loads(path.read_text())


def asked(a):
    """A full shop's answers by each side, one seed of ALS, those with the column by each of the widths; of X5 the candidate's were asked for by widths."""
    name, seed, wide, trees, work = a
    to, began = work / "full" / name / str(seed), time.time()
    if (to / "answers.json").exists():
        return
    to.mkdir(parents=True, exist_ok=True)
    (rows, T), data = case(name, work), work / "full" / name / "split"
    either = json.loads(path.read_text()) if (path := to / "widths.json").exists() else {}
    sides = sides_at(wide) | ({named(OURS, n): (OURS, n) for n in WIDTHS} if either else {})
    got = {key: either[str(n)] if side == OURS and either else answered_by(side, n, to / key.replace(" ", "-"), trees[side == THEIRS], seed, data, rows, T) for key, (side, n) in sides.items()}
    kept_answers(to / "answers.json", {"users": oa.customers_of(rows, T), "sides": {key: x["answers"] for key, x in got.items()}, "again": min(x["again"] for x in got.values() if "again" in x)})
    print(name, seed, f"{len(oa.customers_of(rows, T))} requests, {time.time() - began:.0f} s", flush=True)


def places_of(how):
    """What a request says of the customer's own items."""
    return {} if again.ASKED[how] is None else {"own": again.ASKED[how]}


def at_moments(g, version, rows, users):
    """The items that a gateway answers each of users without own at the time of their first of rows, the orders of the period in time order. It has every order before that time and none of that time or later."""
    first, out, sent = {}, {}, 0
    for u, _, t in rows:
        first.setdefault(u, t)
    times = [t for *_, t in rows]
    for u in sorted(users, key=lambda u: (first[u], u)):
        upto = bisect.bisect_left(times, first[u])
        for k in range(sent, upto, 1000):
            g.request("POST", "/v1/events", json.dumps({"events": [{"user_id": v, "item_id": i, "ts": t, "kind": "rating"} for v, i, t in rows[k : min(k + 1000, upto)]]}))
            r = g.getresponse()
            if (body := r.read()) and r.status >= 300:
                sys.exit(f"/v1/events: {r.status} {body}")
        sent = upto
        out[u] = [i["id"] for i in own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=first[u])]
    return [out[u] for u in users]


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
    first = first_of(name)
    chosen = work / "full" / first / "tuned.json"
    if not chosen.exists():
        kept_answers(chosen, tuned(*case(first, work)))
    rows, T = case(name, work)
    asked_, right = rivals(rows, T, *json.loads(chosen.read_text()))
    together.save(out, users=np.array(asked_.users), orders=asked_.orders, **right)


NEW_LISTS = ("BM25", "the simple way", "the best sellers")  # of items that are new to the customer, D252's rivals


def first_of(name):
    """The shop whose 28 days before choose a rival's settings for name: X5's remainders are one shop, so the first of them does for all."""
    return next(some[0] for full, *_ in (*PARTS.values(), *REHEARSED.values()) for some in full.values() if name in some)


def tried(a):
    """The new items that one part of BM25's settings finds in the 28 days before the period of a shop that chooses."""
    name, part, work = a
    p.tried((name, 0, list(p.SETTINGS)[part::4], None, work / "beside"))


def chosen_new(rows, starts, name, work):
    """Of D252's rivals the settings that find the most new items in the 28 days before a shop's period, asked for at its start: BM25's, the simple way's and the best sellers' days. p.tried and p.simple have run there."""
    found = {n: np.load(work / "rival" / name / f"0-{n}.npy").sum() for n in p.SETTINGS}
    asked_ = ol.Asked([r for r in rows if r[2] < starts[1]], starts[0])
    (days,), _ = ol.windows(lambda d: [counted(asked_, ol.bestsellers(rows, starts[0], asked_, d)).sum() if asked_.users else 0])
    with np.load(work / "simple" / name / "0.npz") as d:
        return {"BM25": ol.picked(found, list(found)), "the simple way": p.simple_pick(d["start"].sum(0, dtype=int)), "the best sellers": days}


def found_new(rows, T, name, work, chosen):
    """The right new items of D252's rivals for the customers of a shop's period, asked for at its start, with the settings chosen."""
    p.tried((name, 1, [chosen["BM25"]], None, work))
    p.simple((name, 1, None, work))
    asked_ = ol.Asked([r for r in rows if r[2] < T + SPAN], T)
    with np.load(work / "simple" / name / "1.npz") as d:
        assert d["users"].tolist() == asked_.users
        return asked_, {"BM25": np.load(work / "rival" / name / f"1-{chosen['BM25']}.npy"), "the simple way": d["start"][:, chosen["the simple way"]], "the best sellers": counted(asked_, ol.bestsellers(rows, T, asked_, chosen["the best sellers"]))[:, 1]}


def beside_new(a):
    """A full shop's new items by D252's rivals, at the period's start and at each customer's own moment, for which BM25 and the simple way count the pairs anew each day."""
    name, work = a
    out, at = work / "full" / name / "new.npz", work / "beside"
    if out.exists():
        return
    began, first, (rows, T) = time.time(), first_of(name), case(name, work)
    if not (settings := work / "full" / first / "new.json").exists():  # it is the first
        p.simple((name, 0, None, at))
        for k in (0, 1):
            p.sellers_at((name, k, None, at))
        p.refitted((name, 1, None, at))
        with np.load(at / "simple" / name / "0.npz") as d:
            live = p.simple_pick(d["moment"].sum(0, dtype=int))
        setting, days, *_ = p.moment_rival(name, 1, at)
        kept_answers(settings, {START: chosen_new(rows, [T - SPAN, T], name, at), MOMENT: {"BM25": setting, "the simple way": live, "the best sellers": days}})
    chosen = json.loads(settings.read_text())
    asked_, right = found_new(rows, T, name, at, chosen[START])
    live = chosen[MOMENT]
    p.sellers_at((name, 1, None, at))
    p.refitted((name, 1, None, at, live["BM25"], live["the best sellers"]))
    with np.load(at / "simple" / name / "1.npz") as d, np.load(at / "sellers" / name / "1.npz") as e:
        moment = {"BM25": p.moment_rival(name, 1, at)[-1], "the simple way": d["moment"][:, live["the simple way"]], "the best sellers": e["right"][:, p.SPANS.index(live["the best sellers"])]}
        assert e["users"].tolist() == asked_.users
    together.save(out, users=np.array(asked_.users), **{f"{how}/{n}": x for how, some in ((START, right), (MOMENT, moment)) for n, x in some.items()})
    print(name, "new items by simple lists", f"{time.time() - began:.0f} s", flush=True)


def given(to):
    """Of a small shop that cut wrote: the start of its period, its orders before it, and who is asked, others and its own, with all orders of theirs."""
    with gzip.open(to / "orders.json.gz", "rt") as f:
        d = json.load(f)
    T, mine, judges = d["T"], set(d["mine"]), set(d["judges"])
    ours, theirs = ([tuple(r) for r in d["rows"] if r[0] in some] for some in (mine, judges))
    export = [r for r in ours if r[2] < T]
    assert max(t for *_, t in export) < T, "a side would learn from a judged day"
    return T, export, {w: x for w, x in (("asked", (sorted(judges), theirs)), ("inside", (oa.customers_of(ours, T), ours))) if x[0]}


def replayed(width):
    """small_column.py's names of the sides; the weights of own items do not read the column (D290)."""
    return {THEIRS: sc.TODAY, WITHOUT: f"{sc.TODAY}, the share", ALONE: sc.column(width), OURS: f"{sc.column(width)}, the share"}


def small(a):
    """A small shop's right items by each side's lists, for others and for its own customers, and by the simple ones for its own. Those of the sides are counted on the very lists that each side's builder and gateway have to give its own customers."""
    to, trees = a
    out, began, sides = to / "right.npz", time.time(), sides_at(WIDTHS)
    if out.exists():
        return
    (T, export, who), seed, same, save = given(to), int(to.name.split("-")[1]) + 1, dict.fromkeys(sides, np.zeros(3, int)), {}
    build.SEED = seed
    shop = sc.Shop(export)
    rankers, own_, again_, *_ = sc.taught(shop)
    data = ba.split_of(to, export, T)
    for w, (users, theirs) in who.items():
        asked_ = ol.Asked(theirs, T)
        assert asked_.users == users
        got = sc.lists(shop, [r for r in theirs if r[2] < T], [(u, T) for u in users], rankers, own_)
        lists = {key: {"own auto": got[sc.AUTO, name], "without own": got[sc.NEW, sc.sides_of()[name].ranker]} for key, (side, n) in sides.items() for name in [replayed(n)[side]]}
        save |= {f"{w}/{how}/{side}": counted(asked_, x) for side, some in lists.items() for how, x in some.items()}
        if w == "inside":
            for key, (side, n) in sides.items():
                same[key] = served(its := to / key.replace(" ", "-"), trees[side == THEIRS], data, seed, side, n, users, T, lists[key])
                shutil.rmtree(its, ignore_errors=True)  # five sixths of what a shop takes on the disk
            save |= {f"inside/own auto/{how}": x for how, x in rivals(theirs, T, *tuned(theirs, T))[1].items()}
            with tempfile.TemporaryDirectory(dir=to) as at:
                p.keep_case("shop", pathlib.Path(at), theirs, [T - SPAN, T])
                for run in (p.tried, p.simple):
                    run(("shop", 0, *([list(p.SETTINGS)] if run is p.tried else []), None, pathlib.Path(at)))
                right = found_new(theirs, T, "shop", pathlib.Path(at), chosen_new(theirs, [T - SPAN, T], "shop", pathlib.Path(at)))[1]
            save |= {f"inside/without own/{how}": np.column_stack([np.zeros(len(users)), x]) for how, x in right.items()}
    together.save(out, again=again_, orders=len({(u, t) for u, _, t in export}), same=np.stack([*same.values()]), **save)
    print(to.parent.name, to.name, f"{again_} bought again, {time.time() - began:.0f} s", flush=True)


def served(to, tree, data, seed, side, width, users, T, lists):
    """Of the lists that a side's builder and gateway give a small shop's customers, as ASKS has it: how many there are, how many hold the items of lists, and how many in the same order."""
    version, same = bundled(to, tree, data, seed, side, width), np.zeros(3, int)
    with gateway(to, tree, version, data) as g:
        for how in (how for how in ASKS[side] if how in lists):
            for u, items in zip(users, lists[how], strict=True):
                got = [i["id"] for i in own.ask(g, version, "/v1/recommend", user_id=u, k=sh.K, ts=T, **places_of(how))]
                same += 1, sorted(got) == sorted(items), got == items
    return same


# The categories


def events_of(a):
    """The right new items of 0.5.0 and of the candidate at each event of a category's period whose customer had one in the 365 days before, asked for at its time, before the gateway gets it; and of D252's rivals, with the settings that the 28 days before take."""
    name, at, trees, work = a
    to, began = work / "amazon" / name / str(at), time.time()
    if (to / "right.npz").exists():
        return
    rows, first, starts, had = ba.of_category(work / "data", name)
    T, seed = starts[at], SEEDS[at // EVERY % len(SEEDS)]
    lo, hi = np.searchsorted([t for *_, t in rows], [T, T + SPAN])
    events, asks, data, right = rows[lo:hi], had[lo - first : hi - first], ba.split_of(to, rows, T), {}
    assert max(t for *_, t in build.read_split(data, "test", "Shop")) < T, "a side would learn from a judged day"
    for key, (side, n) in sides_at(WIDTHS).items():
        if side not in (THEIRS, OURS):
            continue
        its, tree = to / key.replace(" ", "-"), trees[side == THEIRS]
        shown = ba.replayed(tree, its, bundled(its, tree, data, seed, side, n), [data / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], events, asks)
        right[key] = np.array([i in x for (_, i, _), x in zip((e for e, ask in zip(events, asks) if ask), shown, strict=True)])
        shutil.rmtree(its, ignore_errors=True)
    beside_ = work / "beside"
    for run, k in ((p.simple, at), (p.simple, at + 1)):  # its places count the 28 days before the first bundle as 0
        run((name, k, work / "data", beside_))
    p.tried((name, at, list(new_lists.SETTINGS), work / "data", beside_))
    n, _ = p.rival(name, at + 1, beside_)
    p.tried((name, at + 1, [n], work / "data", beside_))
    e = new_lists.Events(rows, starts)

    def sellers(k, days):
        asked_ = e.requests(k)
        return (new_lists.best_sellers(e, asked_, None, days) == e.i[asked_][:, None]).any(1)
    days = max(p.SPANS, key=lambda d: sellers(at, d).sum())
    right |= {"BM25": p.rival(name, at + 1, beside_)[1], "the simple way": p.simple_rival(name, at + 1, beside_)[1], "the best sellers": sellers(at + 1, days)}
    together.save(to / "right.npz", users=np.array([u for (u, *_), ask in zip(events, asks) if ask]), **{k: np.asarray(x, float) for k, x in right.items()})
    print(name, at, f"{int(asks.sum())} requests, {time.time() - began:.0f} s", flush=True)


def periods_of(work, name):
    """The periods of a category that are judged."""
    return range(0, len(ba.of_category(work / "data", name)[2]), EVERY)


TAKES, SPARE = 60, 2.5e9  # bytes of memory: of a category's period for each byte of its three files, by the read ones (D295), and what is left to all else


def fitting(f, needs, room, jobs):
    """Runs f on each of needs, {what it is given: the memory that it takes}, up to jobs at once in a process of its own each, the largest first and beside it those that fit in room with it. One that fits in none runs alone."""
    waiting, running = sorted(needs, key=needs.get, reverse=True), {}
    with workers(jobs) as ex:
        while waiting or running:
            for x in list(waiting):
                if not running or len(running) < jobs and sum(running.values()) + needs[x] <= room:
                    waiting.remove(x)
                    running[ex.submit(f, x)] = needs[x]
            for done in wait(running, return_when=FIRST_COMPLETED).done:
                del running[done]
                done.result()


def small_dirs(work):
    return sorted(p.parent for p in (work / "small").glob("*/*/orders.json.gz"))


def ask(work, old, jobs):
    if not (at := sh.head(old)).startswith(OLD[: len(at)]) or " " in at:
        sys.exit(f"{old} is at {at}, want {OLD}")
    with alone(work, "ask"):
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=sh.ROOT, check=True)
        begun(work, "ask")
        try:
            answered(work, old, jobs)
            at_time(work, "ask ends")
        except own.Killed:  # a run that is broken off leaves nothing behind
            raise
        except (SystemExit, Exception) as end:  # an error, as a degraded answer is, or a worker's own end
            stop(work, f"{type(end).__name__}: {end}")
            raise


def answered(work, old, jobs):
    trees, names, (full, _, categories) = (sh.ROOT, old), sorted(q.name.removesuffix(".csv.gz") for q in (work / "orders").glob("*.csv.gz")), sets_of(work)
    firsts = [n for n in names if first_of(n) == n]

    def safe(f):
        return functools.partial(guarded, f, work)
    with workers(jobs) as ex:
        list(ex.map(safe(split), [(n, work) for n in names]))
        list(ex.map(safe(kept_case), [(n, work) for n in names]))
        choosing = [ex.submit(safe(rivals_of), (n, work)) for n in firsts]  # beside the sides, since it takes hours in one process
        list(ex.map(safe(widths), [(n, seed, trees, work) for seed in SEEDS for n in full.get("X5", ())]))
        wide = (width_of(work, full["X5"]),) if "X5" in full else WIDTHS
        list(ex.map(safe(asked), [(n, seed, wide, trees, work) for seed in SEEDS for n in names]))
        list(ex.map(safe(small), [(to, trees) for to in small_dirs(work)]))
        size = {c: sum(q.stat().st_size for q in (work / "data").glob(f"{c}.*.csv.gz")) for c in categories}
        fitting(safe(events_of), {(c, at, trees, work): size[c] * TAKES for c in categories for at in periods_of(work, c)}, os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") - SPARE, jobs)
        for x in choosing:
            x.result()
        list(ex.map(safe(rivals_of), [(n, work) for n in names if n not in firsts]))


def rivals_of(a):
    """Both kinds of a full shop's rivals. The first of X5's chooses their settings for all."""
    name, work = a
    if first_of(name) == name:
        for part in range(4):
            tried((name, part, work))
    beside(a)
    beside_new(a)


def kept_case(a):
    """Writes a full shop's orders for partners.py, with the period and the 28 days before it."""
    name, work = a
    if not (work / "beside" / name / "starts.json").exists():
        rows, T = case(name, work)
        p.keep_case(name, work / "beside", rows, [T - SPAN, T])


# The table


def sets_of(work):
    """The full shops, the small ones and the categories of the part in WORK: the registration's, or a rehearsal's."""
    made = json.loads((work / "made-of.json").read_text())
    return (REHEARSED if "rehearsal" in made else PARTS)[made["part"]]


def results(work, full, small_, categories):
    """The files that a whole part has written."""
    wanted = [work / "small" / name / "cut.json" for name in small_] + [to / "right.npz" for to in small_dirs(work)]
    for name in (n for names in full.values() for n in names):
        wanted += [*(work / "full" / name / f"{what}.npz" for what in ("rivals", "new")), *(work / "full" / name / str(seed) / "answers.json" for seed in SEEDS)]
    wanted += [work / "full" / name / str(seed) / "widths.json" for name in full.get("X5", ()) for seed in SEEDS]
    for name in categories:
        have = all((work / "data" / f).exists() for f in files_of([name]))
        wanted += [work / "amazon" / name / str(at) / "right.npz" for at in (periods_of(work, name) if have else (0,))]
    return wanted


def digest(path):
    """The SHA-256 of what a result says, which the zip of an .npz would mix with the time."""
    if path.suffix != ".npz":
        return build.sha256(path)
    h = hashlib.sha256()
    with np.load(path) as f:
        for k in sorted(f.files):
            h.update(f"{k} {f[k].dtype} {f[k].shape} ".encode() + f[k].tobytes())
    return h.hexdigest()


class Full(NamedTuple):
    """A full shop's requests: whose they are, their orders before, and by (how, list) the right items that the customer had and the new ones, a mean over the seeds; how many of the first seed's answers without own and with 5 are 0.5.0's without the column; and the fewest customers who bought an item again and taught one of the candidate's bundles."""

    users: np.ndarray
    orders: np.ndarray
    right: dict
    same: Counter
    least: float


def full_of(work, names):
    parts, same, least = [], Counter(), math.inf
    for name in names:
        rows, T = case(name, work)
        asked_, by = ol.Asked([r for r in rows if r[2] < T + SPAN], T), {}
        for seed in SEEDS:
            d = json.loads((work / "full" / name / str(seed) / "answers.json").read_text())
            assert d["users"] == asked_.users
            least = min(least, d["again"])
            for side, answers in d["sides"].items():
                for how in {"without own", "own auto", MOMENT} & answers.keys() - set(ONCE.get(side, ())):
                    lists = answers[how] if how == MOMENT else ids_of(answers[how])
                    by.setdefault((how, side), []).append(asked_.right(lists))
            for how in ("without own", "own 5") if seed == SEEDS[0] else ():
                same["the same"] += sum(x == y for x, y in zip(d["sides"][THEIRS][how], d["sides"][WITHOUT][how], strict=True))
                same["of"] += len(asked_.users) + 1
        by = {key: np.mean(x, 0) for key, x in by.items()}
        with np.load(work / "full" / name / "rivals.npz") as f, np.load(work / "full" / name / "new.npz") as g:
            by |= {("own auto", how): f[how] for how in LISTS}
            by |= {(at, how): np.column_stack([np.zeros(len(asked_.users)), g[f"{key}/{how}"]]) for at, key in (("without own", START), (MOMENT, MOMENT)) for how in NEW_LISTS}
        parts.append((np.char.add(f"{name} ", asked_.users), asked_.orders, by))
    return Full(np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts]), {k: np.concatenate([q[2][k] for q in parts]) for k in parts[0][2]}, same, least)


def of_orders(orders_, who):
    lo, hi = oa.GROUPS.get(who, (1, 10**9))
    return (orders_ >= lo) & (orders_ <= hi)


def changes_among(columns, users):
    """{group: {before: {after: the change from the one to the other, with its 95% interval}}} for columns, {(group, name): one value for each request}, all by the same draws of the customers, and those draws' means by column. A change is to the bit what bundle_age.change_of gives for the two alone."""
    drawn, out = dict(zip(columns, sh.resampled([*columns.values()], users).T)), {}
    with np.errstate(divide="ignore", invalid="ignore"):  # of a list that finds nothing, which no line reads
        for (group, before), a in columns.items():
            out.setdefault(group, {})[before] = {after: [float(b.sum() / a.sum() - 1), *map(float, np.percentile(drawn[group, after] / drawn[group, before] - 1, [2.5, 97.5]))] for (of, after), b in columns.items() if of == group}
    return out, drawn


def told(full):
    """What a part's file says of a full shop, by the customers' orders before: how many are asked, the right items of each list, those that they had and the new ones, and the changes between any two lists of one way to ask, of the new items and with "auto" of all."""
    asked_ = {}
    for who in oa.GROUPS:
        if not (k := of_orders(full.orders, who)).any():
            continue
        right = {key: x[k] for key, x in full.right.items()}
        changes, _ = changes_among({((how, "new"), n): x[:, 1].copy() for (how, n), x in right.items()} | {((how, "all"), n): x.sum(1) for (how, n), x in right.items() if how == "own auto"}, full.users[k])
        of = {"requests": int(k.sum()), "right": {}, "new": {}, "changes": {}}
        for (how, n), x in right.items():
            of["right"].setdefault(how, {})[n], of["new"].setdefault(how, {})[n] = [*map(float, x.mean(0))], float(x[:, 1].copy().mean())
        for (how, kind), some in changes.items():
            of["changes"].setdefault(how, {})[kind] = some
        asked_[who] = of
    return {"least": full.least, "same": dict(full.same), "asked": asked_}


def change_in(x, how, before, after, who="all", kind="new"):
    return tuple(x["asked"][who]["changes"][how][kind][before][after])


def told_category(users, right):
    """What a part's file says of a category: its requests, how often each list holds the event's item, the changes between any two, and of the candidate over 0.5.0 each draw of the customers, for the mean of the categories."""
    changes, drawn = changes_among({("", n): x for n, x in right.items()}, users)
    return {"requests": len(users), "new": {n: float(x.mean()) for n, x in right.items()}, "changes": changes[""], "drawn": {n: (drawn["", n] / drawn["", THEIRS] - 1).tolist() for n in right if n not in (THEIRS, *NEW_LISTS)}}


def auto_changes(x, before, after):
    """{who: the change of all right items of `own` "auto" from one side to another, with its interval}, for all, by the orders before, and of the new items alone."""
    return {who: change_in(x, "own auto", before, after, who, "all") for who in x["asked"]} | {NEW: change_in(x, "own auto", before, after)}


def widened(x, luck):
    """A change with an interval that has the luck of rankers taught anew in it, as the root of the sum of the two squares."""
    return x[0], x[0] - math.hypot(x[0] - x[1], 1.96 * luck), x[0] + math.hypot(x[2] - x[0], 1.96 * luck)


def column_changes(found, categories, shops_):
    """What the lines of step A take: the change of the right new items by the column, without own, and with "auto" that of all right items by the column alone, each with its interval. found and categories are what told and told_category say of each, and the mean of the categories is over draws of each. In small shops others and own customers weigh alike."""
    out = {}
    for shop, x in found.items():
        for who, group, how in ((START, "all", "without own"), ("one order", "one order", "without own"), (MOMENT, "all", MOMENT)):
            if group in x["asked"]:
                out[shop, who] = widened(change_in(x, how, THEIRS, OURS, group), LUCK[shop])
        out[shop, AUTO] = widened(change_in(x, "own auto", THEIRS, ALONE, kind="all"), LUCK[shop, AUTO])
    drawn = []
    for name, x in categories.items():
        drawn.append((x["changes"][THEIRS][OURS][0], np.array(x["drawn"][OURS])))
        out["Amazon", name] = widened(x["changes"][THEIRS][OURS], LUCK["Amazon"])
    if drawn:
        change, all_ = (sum(some) / len(drawn) for some in zip(*drawn))
        out["Amazon", MEAN] = widened((change, *np.percentile(all_, [2.5, 97.5])), LUCK["Amazon"] / math.sqrt(len(drawn)))
    for g, some in by_group(shops_):
        for how, pairs in ((START, [pairs_of(cell, f"without own/{THEIRS}", f"without own/{OURS}") for cell in some]), (AUTO, [of_all(pairs_of(cell, f"own auto/{THEIRS}", f"own auto/{ALONE}")) for cell in some])):
            out[g, how] = news(np.random.default_rng(sh.SEED), pairs, ss.FOR_EACH, sh.RESAMPLES)[:3]
    return out


def over_released(found, shops_, after):
    """What the lines of ALONE_TOO and WHOLE take: the change with "auto" from 0.5.0 to the side after, of a full shop with the luck of rankers taught anew in it where the two sides have different ones."""
    full = {(shop, who): x for shop, full_ in found.items() for who, x in auto_changes(full_, THEIRS, after).items()}
    return {key: widened(x, LUCK.get((key[0], AUTO, key[1]), 0) if after != WITHOUT else 0) for key, x in full.items()} | small_changes(shops_, THEIRS, after)


def shop_of(to):
    with np.load(to / "right.npz") as f:
        who = {w: {k.removeprefix(f"{w}/"): np.append(f[k].sum(0), [0, len(f[k])]) for k in f.files if k.startswith(f"{w}/")} for w in ss.WHO}
        return ss.Counted(to.parent.name, ss.group_of(int(f["again"])), 0, int(f["orders"]), True, {w: x for w, x in who.items() if x}, {"same": dict(zip(sides_at(WIDTHS), f["same"]))})


def by_group(shops_):
    """Of each group with a set of three shops or more those sets' shops."""
    cells = ss.cells_of(shops_)
    return [(g, some) for g in map(ss.group_of, (lo for lo, _ in ss.GROUPS)) if (some := [cell for (_, h), cell in cells.items() if h == g])]


def small_changes(shops_, before, after, new=True):
    """{(group, who): the mean over the group's sets of the change of all right items of `own` "auto" from one list to another, with its interval over draws of the sets' shops}, and with new as news gives it that of the new items."""
    out, (before, after) = {}, (f"own auto/{side}" for side in (before, after))
    for g, some in by_group(shops_):
        out |= {(g, title): ss.over_shops(theirs, w, after, before) for w, title in ss.WHO.items() if (theirs := [cell for cell in some if any(w in x.who and before in x.who[w] for x in cell)])}
        if new:
            out[g, NEW] = news(np.random.default_rng(sh.SEED), [pairs_of(cell, before, after) for cell in some], ss.FOR_EACH, sh.RESAMPLES)
    return out


def built_of(form, group=None):
    """The side whose lists a release has for a group of small shops, or for the full ones: LARGE leaves out the smaller."""
    share = form.share == BOTH or form.share == LARGE and group not in FEW
    return {(True, True): OURS, (True, False): ALONE, (False, True): WITHOUT, (False, False): THEIRS}[form.partners > 0, share]


def finer(x):
    return "{:+.2%} ({:+.2%} to {:+.2%})".format(*x)


def lines_table(held, changes, short=()):
    return ["| line | the change | |", "|---|---|---|", *(f"| {line} | {finer(changes[line.of, line.who]) if (line.of, line.who) in changes else 'nobody to count'} | {'holds' if ok else '**does not hold**' + (', since too few bought again' if line.of in short else '')} |" for line, ok in held.items())]


def read_part(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def figures(work, out, first=None):
    """Writes what a part has found to one file: a digest of each result that is there, and once the part is whole the figures, with no customer, no item and no order. With first, the file of the same part on a machine that was lost, each result there must have come out the same."""
    begun(work, None)
    made, (full, small_, categories) = json.loads((work / "made-of.json").read_text()), sets_of(work)
    wanted = results(work, full, small_, categories)
    d = {"made of": {k: made[k] for k in ("registered", "rehearsal", "part") if k in made}, "program at": sh.head(), "steps": (work / "starts.txt").read_text().splitlines(), "before": [],
         "downloads": json.loads((work / "downloads.json").read_text()), "results": {str(q.relative_to(work)): digest(q) for q in wanted if q.exists()}}
    if first:
        there = read_part(first)
        if there["made of"] != d["made of"]:
            sys.exit(f"{first.name} is of {there['made of']}, and this part of {d['made of']}")
        if other := [name for kind in ("downloads", "results") for name, sha in there[kind].items() if d[kind].get(name, sha) != sha]:
            stop(work, f"not as on the machine before: {', '.join(other)}")
            sys.exit(f"These are not as on the machine before, so nothing is decided and no figure is written: {', '.join(other)}")
        d["before"] = [*there["before"], {"steps": there["steps"], "results": len(there["results"])}]
    if len(d["results"]) == len(wanted):
        shops_ = [{"set": x.source, "group": x.group, "orders": x.orders, "same": {side: n.tolist() for side, n in x.size["same"].items()}, "who": {w: {k: y.tolist() for k, y in some.items()} for w, some in x.who.items()}} for x in map(shop_of, small_dirs(work))]
        d |= {"full": {shop: told(full_of(work, names)) for shop, names in full.items()}, "cut": {name: json.loads((work / "small" / name / "cut.json").read_text()) for name in small_}, "small": shops_, "categories": {name: told_category(*category_of(work, name)) for name in categories}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(gzip.compress(json.dumps(d).encode(), mtime=0))
    print(f"{out.name}: {'the part is whole' if 'full' in d else 'the part is not whole'}, {len(d['results']):,} of {len(wanted):,} results are there. {out.stat().st_size:,} bytes, SHA-256 {build.sha256(out)}", flush=True)


def whole(files):
    """The parts of a run, {part: what its file says} in the order of PARTS, and what they are made of. It ends unless there is each part once, whole and all of one commit, which is this program's, each with every set and file of its own."""
    nothing, some = "so nothing is decided and no figure is written", [read_part(q) for q in files]
    names, made = Counter(d["made of"]["part"] for d in some), sorted({json.dumps({k: x for k, x in d["made of"].items() if k != "part"}) for d in some})
    if wrong := [f"{part} is there {names[part]} times" for part in (*PARTS, *sorted(names.keys() - PARTS.keys())) if names[part] != 1]:
        sys.exit(f"The run is not whole, {nothing}: {', '.join(wrong)}")
    if len(made) > 1:
        sys.exit(f"The parts are not of one commit, {nothing}: {', '.join(made)}")
    held_here(of := json.loads(made[0]))
    parts = {part: d for part in PARTS for d in some if d["made of"]["part"] == part}
    for part, d in parts.items():
        full, small_, categories = (REHEARSED if "rehearsal" in of else PARTS)[part]
        times = [x.split()[-1] for x in d["steps"]]
        if "full" not in d or d["steps"][-1].split()[:2] != ["ask", "ends"] or times != sorted(times):
            sys.exit(f"{part} is not whole, {nothing}")
        if (d["full"].keys(), d["cut"].keys(), d["categories"].keys()) != (full.keys(), small_.keys(), set(categories)) or d["downloads"].keys() != downloads_of(part, "rehearsal" in of) or any(KNOWN.get(name, sha) != sha for name, sha in d["downloads"].items()):
            sys.exit(f"{part} has not its own sets and files, {nothing}")
    return parts, of


def story(d):
    """When the steps of a part were started and when the last ended, and on how many machines before."""
    def times(steps):
        n = Counter(x.split()[0] for x in steps if x.split()[1] == "begins")
        return ", ".join(f"`{step}` {k} time{'s' * (k > 1)}" for step, k in n.items()) + f", from {steps[0].split()[-1]} to {steps[-1].split()[-1]}"
    return "started " + times(d["steps"]) + "".join(f"; begun before on a machine that was lost, {times(x['steps'])}, whose {x['results']:,} results came out the same" for x in d["before"])


def table(out, files):
    parts, made = whole(files)
    rehearsal, wide = "rehearsal" in made, parts["x5"]["full"]["X5"]
    either = {(WIDER.of, WIDER.who): widened(change_in(wide, "without own", *(named(OURS, n) for n in WIDTHS)), LUCK["X5"])}
    width = width_by(judged("W", either))
    of = {kind: {name: judged_by(x, width) for d in parts.values() for name, x in d[kind].items()} for kind in ("full", "categories")}
    found, events = of["full"], of["categories"]
    shops_ = [ss.Counted(x["set"], x["group"], 0, x["orders"], True, {w: {k: np.array(y) for k, y in some.items()} for w, some in x["who"].items()}, x["same"]) for d in parts.values() for y in d["small"] for x in [judged_by(y, width)]]
    same, lists = sum((Counter(x["same"]) for x in found.values()), Counter()), np.sum([[x.size[side] for side in ASKS] for x in shops_], 0)
    programs = {"X5 and Iowa: with the column turned off every answer without `own` and with 5, those to a customer without an order among them, is 0.5.0's, item by item, scores included": 0 < same["of"] == same["the same"],
                "small shops: the lists of each side's gateway hold the items that are counted, but for one in a thousand": all(0 < .999 * n <= items for n, items, _ in lists),
                "the width that was built is the one that step W takes": ALONE in found["X5"]["asked"]["all"]["right"]["own auto"]}
    if broken := [what for what, ok in programs.items() if not ok]:
        sys.exit(f"This line does not hold, so nothing is decided and no figure is written: {'; '.join(broken)}")
    changes = {"W": either, "A": column_changes(found, events, shops_), A_AUTO: over_released(found, shops_, ALONE)}
    held = {step: judged(step, some) for step, some in changes.items()}
    before, after = compared_by(all(ok for step in ("A", A_AUTO) for ok in held[step].values()))
    changes["C"] = {(shop, who): x for shop, full_ in found.items() for who, x in auto_changes(full_, before, after).items()} | small_changes(shops_, before, after)
    short = {shop: x["least"] for shop, x in found.items() if x["least"] < build.ENOUGH}
    changes[C_WHOLE] = over_released(found, shops_, after)
    held |= {step: judged(step, changes[step], short) for step in ("C", C_WHOLE)}
    form, behind = outcome(held), []
    beside_lines = [f"| {shop} | {who} | {finer(x)} |" for (shop, who), x in ({(shop, who): x for shop, full_ in found.items() for who, x in auto_changes(full_, THEIRS, OURS).items()} | small_changes(shops_, THEIRS, OURS)).items()]

    def right(x):
        return "{:.4f} + {:.4f}".format(*x)

    def beside(where, how, rival, x):
        """A cell for the candidate over a simple list, and where it stays behind for certain."""
        if x[2] < 0:
            behind.append(f"{where}, {how}, {rival}: {finer(x)}")
        return finer(x)
    new, auto = [], []
    for shop, x in found.items():
        for how, title in (("without own", START), (MOMENT, MOMENT)):
            for who, y in x["asked"].items():
                new.append(f"| {shop} | {title} | {who} | {y['requests']:,} | {y['new'][how][THEIRS]:.4f} | {y['new'][how][OURS]:.4f} | {finer(change_in(x, how, THEIRS, OURS, who))} | "
                           + " | ".join(f"{y['new'][how][n]:.4f}, " + beside(shop, f"{title}, {who}", n, change_in(x, how, n, OURS, who)) for n in NEW_LISTS) + " |")
        for who, y in x["asked"].items():
            auto.append(f"| {shop} | {who} | {y['requests']:,} | " + " | ".join(right(y["right"]["own auto"][side]) for side in ASKS) + f" | {finer(change_in(x, 'own auto', THEIRS, built_of(form), who, 'all'))} |")
        for n in LISTS:
            y = x["asked"]["all"]
            auto.append(f"| {shop} | beside it: {n} | {y['requests']:,} | {right(y['right']['own auto'][n])} | | | | {beside(shop, AUTO, n, change_in(x, 'own auto', n, built_of(form), kind='all'))} |")
    for name, x in events.items():
        new.append(f"| {name} | at each event | all | {x['requests']:,} | {x['new'][THEIRS]:.4f} | {x['new'][OURS]:.4f} | {finer(x['changes'][THEIRS][OURS])} | " + " | ".join(f"{x['new'][n]:.4f}, " + beside(name, "at each event", n, x["changes"][n][OURS]) for n in NEW_LISTS) + " |")
    small_rows = []
    for g, some in by_group(shops_):
        released = small_changes([z for cell in some for z in cell], THEIRS, built_of(form, g), False)
        simple = {n: small_changes([z for cell in some for z in cell], n, built_of(form, g), False) for n in LISTS}
        for w, title in ss.WHO.items():
            if (g, title) in released:
                small_rows.append(f"| {g} | {title} | {finer(released[g, title])} | " + " | ".join(beside(f"small shops, {g}", AUTO, n, x[g, title]) if (g, title) in x else "" for n, x in simple.items()) + " |")
        theirs = [[z for z in cell if "inside" in z.who] for cell in some]
        of_new = {n: sc.over_new(theirs, "inside", f"without own/{OURS}", f"without own/{n}") for n in (THEIRS, *NEW_LISTS)}
        new.append(f"| small shops, {g} | {START} | its own | {sum(z.who['inside'][f'without own/{OURS}'][3] for cell in theirs for z in cell):,.0f} | | | {finer(of_new[THEIRS])} | " + " | ".join(beside(f"small shops, {g}", START, n, of_new[n]) for n in NEW_LISTS) + " |")
    by_set = []
    for (source, group), cell in sorted(ss.cells_of(shops_, 1).items(), key=lambda x: (x[0][0], [ss.group_of(lo) for lo, _ in ss.GROUPS].index(x[0][1]))):
        for w, title in ss.WHO.items():
            if have := [x for x in cell if w in x.who]:
                by_set.append(f"| {source} | {group} | {len(cell)} | {np.median([x.orders for x in cell]):,.0f} | {title} | {sum(x.who[w][f'own auto/{OURS}'][3] for x in have):,.0f} | " + " | ".join(f"{ss.per_request(have, w, f'without own/{side}')[1]:.4f}" for side in (THEIRS, OURS)) + " | " + " | ".join(right(ss.per_request(have, w, k)) if (k := f"own auto/{n}") in have[0].who[w] else "" for n in (*ASKS, *LISTS)) + " |")
    text = ["# The candidate for 0.6.0 on unread orders", "", f"`candidate.py table` at {sh.head()}, " + ("**a rehearsal on orders that were read before.** It shows that the program runs, and decides nothing." if rehearsal else f"registered at {made['registered']} (docs/registration/candidate-060.md)."), "",
            f"**{'If it decided: ' if rehearsal else ''}{form}.** build.py is set as {form.sets()}.", "",
            "## Step W: how many partners", "", "New items of X5's customers without `own`, asked for at the start.", "", *lines_table(held["W"], either), "", *widths_table(wide), "",
            "## Step A: the column", "", f"The column from {width} partners. New items without `own`, the candidate over 0.5.0. The intervals have the luck of rankers taught anew in them.", "", *lines_table(held["A"], changes["A"]), "",
            "With `own` \"auto\", the column alone over 0.5.0:", "", *lines_table(held[A_AUTO], changes[A_AUTO]), "",
            "## Step C: the share and the general weights", "", f"`own` \"auto\", {after} over {before}.", "", *lines_table(held["C"], changes["C"], short),
            *(f"| {shop}: 50 or more customers who bought an item again teach each bundle | {x['least']} at the least | {'**does not hold**' if shop in short else 'holds'} |" for shop, x in found.items()), "",
            f"The whole of what C is to put in, {after}, over 0.5.0" + (", with the luck of rankers taught anew in the intervals:" if after == OURS else ":"), "", *lines_table(held[C_WHOLE], changes[C_WHOLE], short), "",
            "Beside the lines, the whole candidate over 0.5.0 with `own` \"auto\":", "", "| shop | customers | the change |", "|---|---|---|", *beside_lines, "",
            "The run itself: " + "; ".join(f"{what}: holds" for what in programs) + ". Begun anew after a machine was lost, and held by `--first` to what had been found on it: " + (", ".join(f"**`{part}`, {sum(x['results'] for x in d['before']):,} results**" for part, d in parts.items() if d["before"]) or "no part") + ".", "",
            "## New items, beside the strongest simple lists", "", f"Right new items of ten without `own`, a mean over {len(SEEDS)} seeds of ALS at X5 and Iowa. After each simple list's figure stands the candidate over it. Each has the setting that the 28 days before take. 95% intervals over {sh.RESAMPLES:,} draws of the customers, or of the small shops of each set.", "",
            "| shop | asked | customers | requests | 0.5.0 | the candidate | change | " + " | ".join(NEW_LISTS) + " |", "|---|---|---|---:|---:|---:|---|" + "---|" * len(NEW_LISTS), *new, "",
            "## Full shops with `own` \"auto\"", "", "Right items of ten, bought before + new. The last column is what goes in over 0.5.0, or over the simple list of the row.", "", "| shop | customers | requests | " + " | ".join(ASKS) + " | what goes in |", "|---|---|---:|" + "---|" * (len(ASKS) + 1), *auto, "",
            "## Small shops with `own` \"auto\"", "", "What goes in: the mean over the group's sets, with a 95% interval over draws of each set's shops.", "", "| customers who bought an own item again | asked | over 0.5.0 | " + " | ".join(f"over {how}" for how in LISTS) + " |", "|---|---|---|" + "---|" * len(LISTS), *small_rows, "",
            "By set, right items of ten: the new ones without `own` by 0.5.0 and with the column, and with `own` \"auto\" bought before + new:", "", "| set | who bought an own item again | shops | orders | asked | requests | 0.5.0, new | the column, new | " + " | ".join((*ASKS, *LISTS)) + " |", "|---|---|---:|---:|---|---:|---:|---:|" + "---|" * (len(ASKS) + len(LISTS)), *by_set, "",
            "## Where a simple list is ahead for certain", "", *([f"- {x}" for x in behind] or ["Nowhere."]), "", "## The orders", "", *([] if rehearsal else [SOURCES, ""]),
            *(f"- `{part}`, at {d['program at']}: {story(d)}. It read " + ", ".join(f"{name} ({sha})" for name, sha in sorted(d["downloads"].items())) for part, d in parts.items()),
            *(f"- `{name}`: " + ", ".join(f"{n} {what}" for what, n in x.items()) for name, x in sorted((name, x) for d in parts.values() for name, x in d["cut"].items())),
            *(f"- Of {n:,} lists of the gateway of {side} in small shops {items:,} hold the items that are counted, {order:,} in the same order" for side, (n, items, order) in zip(ASKS, lists))]
    sh.write(out, text)


def widths_table(x):
    """X5's right new items without own by the column of either width, at the start and at each customer's own moment, by the orders before. The one that step W leaves out stands nowhere else."""
    rows, wide = [], [named(OURS, n) for n in WIDTHS]
    for how, title in (("without own", START), (MOMENT, MOMENT)):
        for who, y in x["asked"].items():
            rows.append(f"| {title} | {who} | {y['requests']:,} | {y['new'][how][THEIRS]:.4f} | " + " | ".join(f"{y['new'][how][n]:.4f}, {finer(change_in(x, how, THEIRS, n, who))}" for n in wide) + f" | {finer(change_in(x, how, *wide, who))} |")
    return ["| asked | customers | requests | 0.5.0 | " + " | ".join(f"{n} partners, over 0.5.0" for n in WIDTHS) + " | " + WIDER.who + " |", "|---|---|---:|---:|---|---|---|", *rows]


def category_of(work, name):
    """A category's requests over its judged periods: whose they are, and by side and rival whether the event's item was among the ten."""
    some = [np.load(work / "amazon" / name / str(at) / "right.npz") for at in periods_of(work, name)]
    return np.concatenate([f["users"] for f in some]), {k: np.concatenate([f[k] for f in some]) for k in some[0].files if k != "users"}


# How often the rule is right


DRAWS, RESAMPLED = 1000, 500  # registrations drawn, and of each the draws of its shops for an interval
COMING_BACK = {"1 to 9": 43, "10 to 49": 88, "50 or more": 354}  # the least that shape.md has of a shop's own customers in 28 days, at the sizes of SMALL
EXPECTED = {"1 to 9": 150, "10 to 49": 440, "50 or more": 38}  # small shops of a set, the fewer of the two, that shape.md lets expect of SMALL
STORES = 1500  # Iowa's shops that order in 28 days, whose number nobody here has read; its catalogue speaks of all that sell liquor
DRIFT = .02  # how much a change of the new items may differ from one set and its periods to the next, as a standard deviation
PAID = .11, 4.4  # what D248's change lost of the new items where 1 to 9 bought again, and found in all for each
AS_IT_WAS, HALF = "as it was", "half of that"  # on the orders read
WORTH = {AS_IT_WAS: lambda line: AS_IT_WAS, HALF: lambda line: HALF, "worth nothing": lambda line: 0., **{f"{part:.0%} of the size lost": lambda line, part=part: -part * line.size for part in (.5, .6, .7, .8, .9, 1.)}}  # what a change is worth in the draws, by its line
MOVED = {"worth nothing": 0., "5% lost": -.05, "10% lost": -.1, "15% lost": -.15, AS_IT_WAS: AS_IT_WAS, HALF: HALF, "11% lost, 4.4 more in all for each": PAID}  # what the lines on new items are asked with DRIFT and without
# Of the six categories read (bench-results/partners/narrower.md) the requests, and by width the change and the half of its interval's width.
READ = {"Video_Games": (33_814, {5: (.046, .02), 10: (.037, .02)}), "Musical_Instruments": (34_940, {5: (.078, .031), 10: (.069, .0335)}), "Baby_Products": (85_517, {5: (.07, .0215), 10: (.064, .0225)}),
        "Industrial_and_Scientific": (60_495, {5: (.023, .0145), 10: (.017, .016)}), "Cell_Phones_and_Accessories": (123_748, {5: (.044, .013), 10: (.035, .013)}), "Patio_Lawn_and_Garden": (209_001, {5: (.116, .021), 10: (.121, .022)})}
# The requests to expect of the four in every other 28 days: of the published ratings of the newest file .41, the least that a category read had.
EVENTS = {"Grocery_and_Gourmet_Food": 179_000, "Sports_and_Outdoors": 141_000, "Pet_Supplies": 241_000, "Health_and_Household": 375_000}


def read_full(a):
    """Of a period of a full shop that small_column.py kept, a mean over the seeds: the orders before, and the right items, own and new, by each list."""
    work, name, at = a
    some = [np.load(work / "full-column" / sc.ROUND / name / f"{seed}-{at}.npz") for seed in SEEDS]
    return some[0]["orders"], {k: np.mean([f[k] for f in some], 0) for k in some[0].files if "/" in k}


def luck_of(work, name, ats, key, before, after, new=True):
    """The variance of the change of a shop's right items, or of the new ones, from one list to another among builds that differ in the seed alone, a mean over the shop's periods."""
    each = []
    for at in ats:
        changes = []
        for seed in SEEDS:
            with np.load(work / "full-column" / sc.ROUND / name / f"{seed}-{at}.npz") as f:
                a, b = (f[f"{key}/{side}"][:, int(new) :].sum() for side in (before, after))
            changes.append(b / a - 1)
        each.append(np.var(changes, ddof=1))
    return float(np.mean(each))


class Cell:
    """The small shops of a source and a group that were read, to draw others from: shops with replacement, and in each as many of its own customers, with replacement too, as a shop of the registration is asked for. Its others it keeps."""

    def __init__(self, shops_, back):
        """Of each of shops_ by who is asked the right own items and new ones of each request by one list and by another."""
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

    def was(self, who):
        """The change of what who names over all shops that were read, own customers weighing as drawn has them."""
        own_before, new_before, own_after, new_after, n = self.all.T
        if who == NEW:
            return (new_after / n).sum() / (new_before / n).sum() - 1
        k = slice(None) if who == AUTO else [list(ss.WHO.values()).index(who)]
        return ((own_after + new_after) / n)[k].sum() / ((own_before + new_before) / n)[k].sum() - 1

    def scaled(self, x, who, worth):
        """Shops x with the candidate's right items scaled so that over all shops that were read the change of those that who names is worth so much. HALF moves own and new items half as far as they were moved. Another worth of the new items leaves the own ones as they were with 0.5.0, or, given with a number, adds so many own items that there are as many more in all for each new one lost."""
        if worth == AS_IT_WAS:
            return x
        by, (own_before, new_before, own_after, new_after, _) = np.ones((2, 5)), self.all.T
        if worth == HALF:
            by[:, 2], by[:, 3] = (1 + own_before / np.maximum(own_after, 1)) / 2, (1 + new_before / new_after) / 2
            return x * by
        lost, each = worth if isinstance(worth, tuple) else (-worth, None)
        if who == NEW:
            by[:, 2], by[:, 3] = (own_before + (each + 1) * lost * new_before if each else own_before) / np.maximum(own_after, 1), new_before * (1 - lost) / new_after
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
    if line.who == AUTO:
        cells = list(map(of_all, cells))
    if line.who in (NEW, START, AUTO):
        return news(rng, cells, line.for_each or ss.FOR_EACH, RESAMPLED)
    w = list(ss.WHO.values()).index(line.who)
    return shops_interval(rng, [np.stack([x[:, w, :2].sum(1), x[:, w, 2:4].sum(1)], 1) for x in cells])


class View(NamedTuple):
    """What some lines of a step of the rule draw from, by the two lists that they compare."""

    step: str
    lines: tuple
    full: dict  # of X5 and Iowa for each way to ask the orders before, the right items by the two lists, how many customers are drawn, and the luck of the rankers in the change of all right items and in that of the new ones
    small: dict  # of each group a Cell for each of two sources
    new: bool  # whether the lines are on the new items alone
    width: int = WIDTHS[0]  # of the column that the categories were read with


def one_draw(a):
    """For one registration drawn from the orders read: of each step and line of the views and each of WORTH whether it holds, and of each on the new items of small shops for each of MOVED, with DRIFT and without. Every view has the same customers and shops, so that it can be said how often two steps hold together."""
    seed, views = a
    out = {}
    for view in views:
        for shop, hows in view.full.items():
            rng = np.random.default_rng((60, seed, ("X5", "Iowa").index(shop)))
            size = next(iter(hows.values()))
            at, lucky = rng.integers(0, len(size[1]), size[2]), rng.standard_normal()
            for line in (line for line in view.lines if line.of == shop):
                orders_, x, _, lucks = hows.get(line.who, hows[START])
                luck = lucks[view.new or line.who == NEW]
                before, after = (x[:, [1, 3]] if view.new or line.who == NEW else np.stack([x[:, :2].sum(1), x[:, 2:].sum(1)], 1)).T
                all_ = of_orders(orders_, line.who)
                was, k = after[all_].sum() / before[all_].sum() - 1, at[all_[at]]
                known = 0 if view.step == "C" else LUCK[shop, AUTO, line.who] if view.step in (A_AUTO, C_WHOLE) else LUCK[(shop, AUTO) if line.who == AUTO else shop]
                for what, worth in WORTH.items():
                    out[view.step, line, what, None] = line.holds(widened(interval(before[k], after[k] * (1 + luck * lucky), {AS_IT_WAS: was, HALF: was / 2}.get(worth(line), worth(line)), 1 + was), known))
        if any(line.of == "Amazon" for line in view.lines):
            out |= {(view.step, *key): ok for key, ok in category_draw(np.random.default_rng((60, seed, 2)), view.width).items()}
        for group, cells in view.small.items():
            rng = np.random.default_rng((60, seed, 3 + GROUPS.index(group)))
            shops_ = [cell.drawn(rng, EXPECTED[group]) for cell in cells]
            for line in (line for line in view.lines if line.of == group):
                new = view.new or line.who == NEW
                who = NEW if new else line.who

                def holds(worth, drift=0.):
                    moved = [np.array([1, 1, 1, 1 + drift * z, 1]) for z in rng.standard_normal(len(cells))]
                    return line.holds(of_line(rng, line, [cell.scaled(x, who, worth) * by for cell, x, by in zip(cells, shops_, moved)]))
                out |= {(view.step, line, what, None): holds(worth(line)) for what, worth in WORTH.items()}
                if new:
                    out |= {(view.step, line, what, drift): holds(worth, drift) for what, worth in MOVED.items() for drift in (0., DRIFT)}
    return out


def category_draw(rng, width):
    """The lines on the four categories with the column from width partners: each has the scatter of one of READ for its own number of requests, and the luck of its rankers. The mean is worth what each is."""
    out, names = {}, [line for line in COLUMN if line.of == "Amazon" and line.who != MEAN]
    scatter = [READ[name][1][width][1] / 1.96 * math.sqrt(READ[name][0] / EVENTS[line.who]) for line, name in zip(names, rng.choice(list(READ), len(names)))]
    z, lucky, was = rng.standard_normal(len(names)), rng.standard_normal(len(names)), np.array([READ[name][1][width][0] for name in rng.choice(list(READ), len(names))])
    mean, = (line for line in COLUMN if (line.of, line.who) == ("Amazon", MEAN))
    for what, worth in WORTH.items():
        got = [{AS_IT_WAS: was[k], HALF: was[k] / 2}.get(worth(line), worth(line)) + scatter[k] * z[k] + LUCK["Amazon"] * lucky[k] for k, line in enumerate(names)]
        for k, line in enumerate(names):
            out[line, what, None] = line.holds(widened((got[k], got[k] - 1.96 * scatter[k], got[k] + 1.96 * scatter[k]), LUCK["Amazon"]))
        change, half = np.mean(got), 1.96 * math.hypot(*scatter) / len(names)
        out[mean, what, None] = mean.holds(widened((change, change - half, change + half), LUCK["Amazon"] / math.sqrt(len(names))))
    return out


def read_small(path):
    """Of a small shop that small_column.py kept its source, its group, whether the split takes it, which period it is of, and by who is asked the right items of each request by each list."""
    with np.load(path) as f:
        who = {w: {k.removeprefix(f"{w}/"): f[k].astype(float) for k in f.files if k.startswith(f"{w}/")} for w in ss.WHO}
        return ss.source_of(path.parent.name), ss.group_of(int(f["again"])), int(f["known"]) >= build.GOLDEN_CASES, {w: x for w, x in who.items() if x}, int(path.stem.split("-")[1])


PERIODS = {"in the last 28 days": 1, "in the 28 days before": 0}  # of X5 that were read, by their place in own_auto.py's


def view_of(read, step, lines, lists, new=False, at=1, width=WIDTHS[0]):
    """What some lines of a step draw from, by the two lists of small_column.py that they compare: X5's period at, the periods of `uci` for Iowa, and the small shops of `electronics` and `cosmetics`. The luck is that of what the registration has of a shop."""
    def full(names, n, shops_):
        out = {}
        for how, at_ in ((START, "start"), *([(MOMENT, "moment")] if new else [])):
            parts = [read_full((read, name, k)) for name, ats in names.items() for k in ats]
            x = np.concatenate([np.concatenate([right[f"{at_}/{k}"] for k in lists], 1) for _, right in parts])
            lucks = {of_new: math.sqrt(np.mean([luck_of(read, name, ats, at_, *lists, of_new) for name, ats in names.items()]) / shops_ / len(SEEDS)) for of_new in {new, True}}
            out[how] = np.concatenate([o for o, _ in parts]), x, n or len(x) * len(FULL["X5"]) // len(oa.X5), lucks
        return out
    of = {line.of for line in lines}
    big = {shop: full(*some) for shop, some in {"X5": (dict.fromkeys(oa.X5, (at,)), None, len(FULL["X5"])), "Iowa": ({"uci": range(len(oa.case("uci", read).starts))}, STORES, 1)}.items() if shop in of}
    shops_ = [read_small(q) for q in sorted((read / "small-column" / sc.ROUND).glob("*/*.npz"))] if of & set(GROUPS) else []
    small_ = {group: [Cell([{w: np.concatenate([x[k] for k in lists], 1) for w, x in who.items()} for source, g, takes, who, _ in shops_ if (source, g, takes) == (name, group, True)], back) for name in ("electronics", "cosmetics")] for group, back in COMING_BACK.items() if group in of}
    return View(step, lines, big, small_, new, width)


def views_of(read):
    """{(a step, as X5 was in one of PERIODS, the width of the column or 0 without it): what its lines draw from}: W, A for either width, and C after each end of the two. Beside 0.5.0's ranker the lines of C_WHOLE ask what C's do."""
    def auto(width, *sides):
        return tuple(f"{sc.AUTO}/{replayed(width)[side]}" for side in sides)
    out = {}
    for title, at in PERIODS.items():
        out["W", title, None] = [view_of(read, "W", (WIDER,), tuple(f"{sc.NEW}/{sc.column(n)}" for n in WIDTHS), True, at)]
        for n in WIDTHS:
            out["A", title, n] = [view_of(read, "A", tuple(line for line in COLUMN if line.who != AUTO), (f"{sc.NEW}/{sc.TODAY}", f"{sc.NEW}/{sc.column(n)}"), True, at, n), view_of(read, "A", tuple(line for line in COLUMN if line.who == AUTO), auto(n, THEIRS, ALONE), at=at),
                                  view_of(read, A_AUTO, ALONE_TOO, auto(n, THEIRS, ALONE), at=at)]
        for n in (*WIDTHS, 0):
            out["C", title, n] = [view_of(read, "C", LINES, auto(n or WIDTHS[0], *compared_by(n > 0)), at=at), *([view_of(read, C_WHOLE, WHOLE, auto(n, THEIRS, OURS), at=at)] if n else [])]
    return out


def draws(read, out, jobs):
    views, some = views_of(read), {}
    for key, theirs in views.items():
        with ProcessPoolExecutor(jobs) as ex:
            some[key] = list(ex.map(one_draw, [(seed, theirs) for seed in range(DRAWS)], chunksize=10))

    def asks(key, steps=None):
        """The (step, line) that a key of views asks, or those of steps alone."""
        return [(view.step, line) for view in views[key] for line in view.lines if steps is None or view.step in steps]

    def held(key, lines, what, how=None):
        """Of each registration drawn whether all of lines hold, each with its step; with how for those on the new items of small shops."""
        return np.array([all(x[step, line, what, how if (step, line) in moving else None] for step, line in lines) for x in some[key]])

    def caught(key, of):
        """The least loss that a line catches in 95% of the draws, of the parts of its size that were tried."""
        return next((f"{part * of[1].size:.1%}" for part in (.5, .6, .7, .8, .9, 1.) if held(key, [of], f"{part:.0%} of the size lost").mean() <= .05), f"more than {of[1].size:.1%}")

    def rate(x):
        return f"{x.mean():.1%}"
    moving = {(step, line) for step in RULE for line in RULE[step] if line.of in GROUPS and (line.who == NEW or step == "A" and line.who == START)}
    first, before, last = [], [], next(iter(PERIODS))
    for title in PERIODS:
        five, ten = (views["W", title, None][0].full["X5"][START][1][:, k].sum() for k in (1, 3))
        for what in (AS_IT_WAS, HALF):
            wide = held(("W", title, None), [("W", WIDER)], what)

            def took(step, how=None, steps=None, what=what, title=title, wide=wide):
                """Whether a step holds with the width that W takes."""
                return np.where(wide, *(held((step, title, n), asks((step, title, n), steps), what, how) for n in WIDTHS[::-1]))
            a, c, a_moved, c_moved = (took(step, how) for how in (None, DRIFT) for step in "AC")
            first.append(f"| {title} | {what} | " + " | ".join(rate(held(("A", title, n), asks(("A", title, n)), what)) for n in WIDTHS) + f" | {wide.sum():,} | {(wide != (ten > five)).sum():,} | " + " | ".join(map(rate, (a, c, a & c, a_moved, c_moved, a_moved & c_moved))) + " |")
            a, c = took("A", steps=("A",)), took("C", steps=("C",))
            before.append(f"| {title} | {what} | " + " | ".join(map(rate, (a, c, a & c))) + " |")

    def harmless(key):
        return rate(held(key, [(step, line) for step, line in asks(key) if not line.gain], "worth nothing"))
    nothing, drifting = [held(("W", title, None), [("W", WIDER)], "worth nothing").sum() for title in PERIODS], f"the new items of small shops change otherwise by {DRIFT:.0%} from set to set"
    text = ["## The steps together", "", f"X5's customers are drawn from either period that was read; all else is the same. Step W's choice is wrong where it takes the width that finds fewer on the orders drawn from. Where the two are worth the same it takes {WIDTHS[1]} in {' and '.join(f'{n:,}' for n in nothing)} of {DRAWS:,} draws. A and C pass with the width that W takes, C beside the ranker with the column.", "",
            "| X5 as it was | the changes | " + " | ".join(f"{n} partners pass A" for n in WIDTHS) + f" | draws in which W takes {WIDTHS[1]} | in which it is wrong | A passes | C passes | both do | A, where {drifting} | C | both |", "|---|---|" + "---:|" * 10, *first, "",
            "The same without the lines that ask for the whole candidate and for new items with `own` \"auto\", A18 to A23 and C19 to C30:", "", "| X5 as it was | the changes | A passes | C passes | both do |", "|---|---|---:|---:|---:|", *before, "",
            "A change that harms nobody passes every line of A that asks for no loss, in the last 28 days: " + ", ".join(f"{harmless(('A', last, n))} with {n} partners" for n in WIDTHS) + ". A is to ask for a gain, so that a change without one need not pass it.", "",
            "## Step C", "", "| beside the ranker | X5 as it was | the change as it was on these orders passes every line | half of it does | a change that harms nobody passes every line that asks for no loss |", "|---|---|---:|---:|---:|",
            *(f"| {f'with the column from {n} partners' if n else 'of 0.5.0'} | {title} | " + " | ".join(rate(held(("C", title, n), asks(("C", title, n)), what)) for what in (AS_IT_WAS, HALF)) + f" | {harmless(('C', title, n))} |" for n in (*WIDTHS, 0) for title in PERIODS)]
    shown, group = (AS_IT_WAS, HALF, "worth nothing", "50% of the size lost", "100% of the size lost"), {A_AUTO: "the column alone with `own` \"auto\": ", C_WHOLE: "the whole over 0.5.0: "}
    for (step, title, n), theirs in views.items():
        if step == "W":
            continue
        key, of = (step, title, n), {(view.step, line): view for view in theirs for line in view.lines}
        lines = [x for x in of if title == last or x[1].of == "X5"]
        moved = [x for x in lines if x in moving]
        text += ["", f"## Step {step}, {f'the column from {n} partners' if n else 'without the column'}, X5 as {title}", "", "| line | the change on the orders read | " + " | ".join(shown) + " | a loss that it catches in 95% of the draws |", "|---|---:|" + "---:|" * (len(shown) + 1),
                 *(f"| {group.get(x[0], '')}{x[1]} | {was_of(x[1], of[x])} | " + " | ".join(rate(held(key, [x], what)) if not x[1].gain or "lost" not in what else "" for what in shown) + f" | {'any' if x[1].gain else caught(key, x)} |" for x in lines), "",
                 "The luck of the rankers in the change, a standard deviation: " + ", ".join(f"{group.get(view.step, '')}{shop} {luck:.2%} {how}, {'the new items' if of_new else 'all items'}" for view in theirs for shop, hows in view.full.items() if title == last or shop == "X5" for how, (*_, lucks) in hows.items() for of_new, luck in lucks.items()) + "."]
        if moved:
            text += ["", f"The new items of small shops where the change differs by a standard deviation of {DRIFT:.0%} from one set to the next, beside the same without it:", "", "| the change of the new items | " + " | ".join(f"{group.get(k, '')}{line.of}, {how}" for k, line in moved for how in ("no drift", "with it")) + " |", "|---|" + "---:|" * 2 * len(moved),
                     *(f"| {what} | " + " | ".join(rate(held(key, [x], what, drift)) for x in moved for drift in (0., DRIFT)) + " |" for what in MOVED)]
    sh.write(out, ["# How often the rule of 0.6.0's registration is right", "", f"`candidate.py draws` at {sh.head()}: {DRAWS:,} registrations drawn from orders that were read before. The right items of the change are scaled so that over all of these orders it is worth what the column says, and as many customers and shops are drawn, with replacement, as the registration would have. In a small shop its own customers are drawn anew too. A ranker that is taught anew moves the right items of a full shop and of a category, and the draws have that beside the scatter of the customers.", "", *text, "",
                   "## What was drawn from", "", f"X5: the remainders 0 to 4, as many customers as ten remainders would have. Iowa: nobody has read how many shops order there in 28 days. {STORES:,} requests are drawn of every period of `uci`, whose customers are mostly traders too. The categories: the change and the scatter of one of the six read, for {', '.join(f'{n:,} requests of {name}' for name, n in EVENTS.items())}. Small shops: those of `electronics` and `cosmetics` that the split takes, by `small_column.py ask`, whose general weights are the mean of the other full shops', as an unread shop would have them; of each set {', '.join(f'{n} with {group}' for group, n in EXPECTED.items())}."])


def was_of(line, view):
    """The change of a line on the orders read."""
    if line.of == "Amazon":
        return f"{np.mean([x[view.width][0] for _, x in READ.values()]):+.2%}"
    if line.of in view.full:
        orders_, x, *_ = view.full[line.of].get(line.who, view.full[line.of][START])
        x = x[of_orders(orders_, line.who)]
        return f"{x[:, 3].sum() / x[:, 1].sum() - 1 if view.new or line.who == NEW else x[:, 2:].sum() / x[:, :2].sum() - 1:+.2%}"
    return f"{np.mean([cell.was(NEW if view.new or line.who == NEW else line.who) for cell in view.small[line.of]]):+.2%}"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The confirmation of the candidate for 0.6.0 (docs/registration/candidate-060.md).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("orders")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--part", required=True, choices=PARTS)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--registered", metavar="COMMIT")
    g.add_argument("--rehearse", type=pathlib.Path, metavar="READ")
    s = sub.add_parser("ask")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    s.add_argument("--jobs", type=int, default=3)
    s = sub.add_parser("figures")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path, metavar="FILE")
    s.add_argument("--first", type=pathlib.Path, metavar="EARLIER")
    s = sub.add_parser("table")
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("files", type=pathlib.Path, nargs="+", metavar="FILE")
    s = sub.add_parser("draws")
    s.add_argument("work", type=pathlib.Path, metavar="READ")
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=3)
    a = p.parse_args()
    if "work" in a:
        a.work = a.work.resolve()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    if a.step == "orders":
        orders(a.work, a.part, a.registered, a.rehearse and a.rehearse.resolve())
    if a.step == "ask":
        ask(a.work, a.old.resolve(), a.jobs)
    if a.step == "figures":
        figures(a.work, a.out, a.first)
    if a.step == "table":
        table(a.out, a.files)
    if a.step == "draws":
        draws(a.work, a.out, a.jobs)
