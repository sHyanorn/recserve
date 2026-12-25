"""What a history of more than a customer's latest 500 lines finds of what they
buy again, and what it costs (docs/DECISIONS.md, D229 to D232).

usage: long_histories.py lines WORK [--x5 ZIP] [--case NAME...]
       long_histories.py lengths WORK OUT
       long_histories.py read WORK [--case NAME...] [--at N...] [--seed N...] [--jobs N]
       long_histories.py choose|judge|touched WORK OUT
       long_histories.py gateway WORK OUT [--jobs N]

A study: nothing of the product is changed or read by the product. The cases
are those of D204: the three shops' periods of 28 days before their validation
cuts and, of X5's customers, those whose ID has a SHA-256 that leaves 2, 3 or
4 when divided by 20, each remainder a shop of its own with its last two
periods. ZIP is X5's file as D194 names it. WORK keeps what the steps compute,
none of which enters the repository, and the same command goes on after a stop.

lines writes the orders of the cases. lengths counts which customers and
requests have more lines in a year than a request reads. read replays what the
builder and the gateway do, once for each of LIMITS and for OVER_ALL, on the
same requests, and keeps what each list shows. choose compares them on the half
that chooses and judge applies the registered rule to the other half. touched
says what else the limit changes. gateway builds the builder and the gateway
with other limits, in worktrees in WORK, and holds the replay against their
answers. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import contextlib
import functools
import hashlib
import inspect
import json
import math
import os
import subprocess
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own
import short_histories as sh
import together

import numpy as np

YEAR, K = together.YEAR, sh.K
SHOPS = tuple(ba.SHOPS)
RESTS = (2, 3, 4)  # of X5's customers by again.PART; 0 and 1 were read before, 5 and up are for a confirmation
X5 = tuple(f"X5-{rest}" for rest in RESTS)
CASES = (*SHOPS, *X5)
SEEDS = (1, 2, 3)
TODAY, NONE, OVER_ALL = "500", "none", "500, bought over all"
LIMITS = {TODAY: 500, "1,000": 1000, "2,000": 2000, "5,000": 5000, NONE: math.inf}  # the latest lines of the 365 days that a request reads
SYSTEMS = (*LIMITS, OVER_ALL)  # what is compared, in the order in which one that is alike goes before another


def case(name, work):
    if name in X5:
        return again.case("X5", HERE, work / "x5" / name.split("-")[1])
    return again.case(name, HERE, work)


def lines(work, x5, names):
    """The orders of the cases, as again.py and D194 read and clean them."""
    if some := [n for n in names if n in X5 and not orders_file(work, n).exists()]:
        if not x5:
            sys.exit("--x5 names X5's file")
        with ProcessPoolExecutor(len(some)) as ex:
            list(ex.map(cards, [(x5, work, n) for n in some]))
    for name in names:
        c = case(name, work)
        days = [str(np.datetime64(t, "ms").astype("datetime64[D]")) for t in c.starts]
        print(name, f"{len(c.rows):,} lines of {len({u for u, *_ in c.rows}):,} customers, {len(days)} periods from {days[0]} to {days[-1]}", flush=True)


def orders_file(work, name):
    return work / "x5" / name.split("-")[1] / "X5/lines.csv.gz" if name in X5 else work / name / "lines.csv.gz"


def cards(a):
    path, work, name = a
    again.keep_lines(orders_file(work, name), again.cards(path, int(name.split("-")[1])))


# Who has more lines than a request reads


OVER = (500, 1000, 2000, 5000)


def lengths_of(a):
    """Of a case the lines in the year before each period, of every customer with one and of those who buy in the period and so are asked for, with whose they are and the period."""
    name, work = a
    c, times = case(name, work), defaultdict(list)
    for u, _, t in c.rows:
        times[u].append(t)
    names, by, had, asked = sorted(times), {u: np.sort(t) for u, t in times.items()}, [], []
    for at, T in enumerate(c.starts):
        for k, u in enumerate(names):
            old, a, b = np.searchsorted(by[u], [T - YEAR, T, T + ba.SPAN])
            if a > old:
                had.append((at, k, a - old))
            if a and b > a:
                asked.append((at, k, a - old))
    return name, np.array(had), np.array(asked), (c.starts[-1] - c.rows[0][2]) / fresh.DAY


def lengths(work, out):
    with ProcessPoolExecutor(3) as ex:
        got = {name: x for name, *x in ex.map(lengths_of, [(n, work) for n in CASES])}
    head = " | ".join(f"over {n:,}" for n in OVER)
    text = ["# Who has more lines than a request reads", "", f"`long_histories.py lengths` at {sh.head()}. A line is a customer's purchase of an item at a moment, one event of their history. Counted are the lines of the 365 days before a period of 28 days: "
            "of every customer with one, before the set's last period, and of the requests of all its periods, one for each customer who buys in a period and had bought before it. No list was made for this.", "",
            f"| | days of orders before the last period | customers | the longest | {head} | requests | {head} | of so many customers |", "|---|---:|---:|---:|" + "---:|" * (2 * len(OVER) + 2)]
    cells, spans = {}, []
    for name, (had, asked, days) in got.items():
        last = had[had[:, 0] == had[:, 0].max()]

        def share(x):
            return [f"{(x[:, 2] > n).sum():,} ({(x[:, 2] > n).mean():.2%})" for n in OVER]
        more = asked[asked[:, 2] > OVER[0]]
        cells[name] = more
        text.append(f"| `{name}` | {days:.0f} | {len(last):,} | {had[:, 2].max():,} | " + " | ".join(share(last)) + f" | {len(asked):,} | " + " | ".join(share(asked)) + f" | {len(set(more[:, 1])):,} |")
        if days < 365:
            spans.append(f"`{name}` {(last[:, 2] > OVER[0] * days / 365).mean():.2%}")
    text += ["", f"X5's file holds {got[X5[0]][2]:.0f} days before its last period and so no whole year. Customers with more than {OVER[0]} lines a year at the rate of those days, before the last period: " + ", ".join(s for s in spans if "X5" in s) + ".", "",
             "## `uci`'s requests with more than 500 lines, by the halves of D229", "", "| half | requests | over 500 lines | of so many customers | over 1,000 | of so many | over 2,000 | of so many |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    c, asked = case("uci", work), got["uci"][1]
    names = sorted({u for u, *_ in c.rows})
    halves = np.array([half_of("uci", at, names[k]) for at, k, _ in asked.tolist()])
    for half, what in ((0, "chooses"), (1, "judges"), (-1, "neither")):
        x = asked[halves == half]
        text.append(f"| {what} | {len(x):,} | " + " | ".join(f"{(x[:, 2] > n).sum():,} | {len(set(x[x[:, 2] > n][:, 1])):,}" for n in OVER[:3]) + " |")
    sh.write(out, text)


def odd(user):
    """Whether a customer is of the half that judges, by their ID alone."""
    return int(hashlib.sha256(user.encode()).hexdigest(), 16) % 2


def half_of(name, at, user):
    """0 for the requests on which a limit is chosen, 1 for those on which it is judged, -1 for neither. No customer is in both: of a shop, the even periods' requests of one half of the customers and the odd periods' of the other; X5's remainders share none."""
    if name in X5:
        return int(name != X5[0])
    return at % 2 if at % 2 == odd(user) else -1


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Longer histories than 500 lines (D229 to D232).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("lines")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("--x5", type=pathlib.Path, metavar="ZIP")
    s.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    for step in ("lengths",):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        s.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    a.work = a.work.resolve()
    if a.step == "lines":
        lines(a.work, a.x5, a.case)
    if a.step == "lengths":
        lengths(a.work, a.out)
