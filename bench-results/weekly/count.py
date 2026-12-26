"""Counts the tables of report.md, beside this file.

usage: count.py days WORK      how often the split names days without an order, 2 minutes
       count.py shares WORK    how far the share of the first ten places moves, 40 minutes
       count.py sorted         what the round after an export with its customers sorted says, 1 minute

Run it in tools/bundle, on 4 CPUs: uv run --with openpyxl==3.1.5 python ../../bench-results/weekly/count.py days WORK

WORK is a directory outside the repository. shops.py downloads the shops' orders into it, 550 MB, from the addresses in its SHOPS, and
refuses a file without the SHA-256 that stands there. sorted makes its shops up.
"""

import collections
import concurrent.futures
import contextlib
import csv
import datetime
import io
import itertools
import json
import math
import pathlib
import random
import subprocess
import sys
import tempfile

TOOLS = pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"
sys.path.insert(0, str(TOOLS))
import shops  # noqa: E402
import split  # noqa: E402

DAY = split.DAY
UTC = datetime.UTC


def drawn(rows, size, seed, weeks):
    """The rows of customers drawn, each with all of their orders, until these are size a week."""
    orders = collections.defaultdict(set)
    for user, _, ts in rows:
        orders[user].add(ts)
    users, keep, n = sorted(orders), set(), 0
    random.Random(seed).shuffle(users)
    for user in itertools.takewhile(lambda _: n < size * weeks, users):
        keep.add(user)
        n += len(orders[user])
    return [row for row in rows if row[0] in keep]


def days_of(job):
    """A line of the first table: the rule on an export at the end of each week, as it is and with one to three days taken out."""
    work, name, size, draws = job
    rows = shops.lines(pathlib.Path(work), name, math.inf)
    first, last = (which(ts for _, _, ts in rows) // DAY for which in (min, max))
    open_ = {ts // DAY for _, _, ts in rows}
    weeks = without = closed = 0
    found, of = collections.Counter(), collections.Counter()
    for seed in range(draws):
        by = collections.defaultdict(set)
        for user, _, ts in drawn(rows, size, seed, (last - first + 1) / 7) if size else rows:
            by[ts // DAY].add((ts, user))
        for end in range(min(by) + 63, last + 1, 7):
            # The 8 weeks and the one before the last export's end, and an order long before, so that the rule has all that it reads.
            near = [order for d in range(end - 64, end + 1) for order in by.get(d, ())]
            had = {ts // DAY for ts, _ in near}
            before = max((d for d in had if d <= end - 7), default=None)
            if before is None or max(had) == before:
                continue
            near.append((min(by) * DAY, "x"))

            def named(orders, after=(before + 1) * DAY - 1):
                return {(day - datetime.date(1970, 1, 1)).days for gap in split.gaps(orders, after, UTC) for day in gap}
            weeks += 1
            if says := named(near):
                closed, without = closed + (not says <= open_), without + (says <= open_)
            for n in (1, 2, 3):
                for a in range(before + 1, max(had) - n + 1):
                    if {a, a + n - 1} <= had:
                        of[n] += 1
                        found[n] += a in named([order for order in near if not a <= order[0] // DAY < a + n])
    return f"| {name} | {size or 'whole'} | {draws} | {weeks:,} | {without} ({without / weeks:.1%}) | {closed} | " + " | ".join(f"{found[n] / of[n]:.0%}" for n in (1, 2, 3)) + " |"


def made_up():
    """The line of a made-up shop of 5 orders a day at any minute, 100 of them."""
    weeks = without = 0
    for seed in range(100):
        rng = random.Random(seed)
        orders = {(int(DAY * 100 + rng.random() * 365 * DAY), str(rng.randrange(40))) for _ in range(1825)}
        for end in range(164, 465, 7):
            near = [order for order in orders if order[0] // DAY <= end]
            weeks += 1
            without += bool(split.gaps(near, max(ts for ts, _ in near if ts // DAY <= end - 7), UTC))
    return f"| made up | 35 | 100 | {weeks:,} | {without} | – | – | – | – |"


def tool(name, *args):
    return subprocess.run([sys.executable, TOOLS / name, *map(str, args)], capture_output=True, text=True)


def share(rows, end):
    """The held_out of the bundle of an export of rows before end, by README.md's commands, or None if the split refuses it."""
    with tempfile.TemporaryDirectory() as d:
        with open(f"{d}/orders.csv", "w", newline="") as f:
            csv.writer(f).writerows([("customer_id", "sku", "created_at"), *(row for row in rows if row[2] < end)])
        if tool("split.py", f"{d}/orders.csv", f"{d}/shop").returncode:
            return None
        r = tool("build.py", f"{d}/shop", f"{d}/bundle", *"--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365".split())
        r.check_returncode()
        return json.loads(pathlib.Path(d, "bundle", r.stdout.split()[-1], "manifest.json").read_text())["build"]["ranker"]["held_out"]


def shares(work):
    print("| shop | orders a week | draw | customers | pairs of weeks | share | largest fall | over a fifth | over a third |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, first, last, sizes in (("uci", "2010-12-05", "2011-12-11", (0, 100)), ("cosmetics", "2019-12-08", "2020-03-01", (0, 1000)),
                                     ("electronics", "2020-06-07", "2020-11-22", (0, 1000, 100))):
        rows = shops.lines(pathlib.Path(work), name, math.inf)
        times = [ts for _, _, ts in rows]
        for size, seed in [(size, seed) for size in sizes for seed in ((1, 2) if size else (0,))]:
            some = drawn(rows, size, seed, (max(times) - min(times)) / (7 * DAY)) if size else rows
            with concurrent.futures.ThreadPoolExecutor(3) as ex:
                held = list(ex.map(lambda end, some=some: share(some, end), range(shops.ms(first), shops.ms(last) + 1, 7 * DAY)))
            # The same export twice is a week without an order.
            pairs = [(a["ranker"], b["ranker"]) for a, b in itertools.pairwise(held) if a and b and a["ranker"] and b["ranker"] is not None and a != b]
            falls = [1 - b / a for a, b in pairs]
            held = [h for h in held if h]
            print(f"| {name} | {size or 'whole'} | {seed or ''} | {min(h['requests'] for h in held):,} to {max(h['requests'] for h in held):,} | {len(pairs)} | "
                  f"{min(h['ranker'] for h in held):.1%} to {max(h['ranker'] for h in held):.1%} | {max(falls):.0%} | {sum(f > 1 / 5 for f in falls)} | {sum(f > 1 / 3 for f in falls)} |", flush=True)


def sorted_customers(job):
    """How the split ends on a right export a week after one whose newest week had its customers sorted by themselves."""
    a_day, seed = job
    rng, end, rows = random.Random(seed), shops.ms("2026-12-26"), []
    for ago in range(400, 0, -1):
        for _ in range(a_day):
            customer, ts = rng.randrange(12 * a_day), end - ago * DAY + rng.randrange(DAY // 1000) * 1000
            # Four of five items are of the 12 that customers of one kind buy, of 20 kinds.
            rows += [(ts, f"c{customer}", f"i{i}") for i in {12 * (customer % 20) + rng.randrange(12) if rng.random() < .8 else rng.randrange(240) for _ in range(rng.randint(1, 4))}]
    rows.sort()
    last = [row for row in rows if row[0] < end - 7 * DAY]
    k = sum(ts < end - 14 * DAY for ts, _, _ in last)
    wrong = last[:k] + [(ts, customer, item) for (ts, _, item), customer in zip(last[k:], sorted(customer for _, customer, _ in last[k:]))]
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        for name, those, options in (("wrong", wrong, ()), ("right", rows, ("--last", f"{d}/wrong"))):
            with open(f"{d}/{name}.csv", "w", newline="") as f:
                csv.writer(f).writerows([("customer_id", "sku", "created_at"), *((customer, item, ts) for ts, customer, item in those)])
            try:
                split.main([f"{d}/{name}.csv", f"{d}/{name}", *options])
            except SystemExit as e:
                assert name == "right" and "half of the customers or more are gone" in str(e), e
                return a_day, True
    return a_day, False


def main(what, *work):
    if what == "shares":
        return shares(*work)
    with concurrent.futures.ProcessPoolExecutor(4) as ex:
        if what == "days":
            print("| shop | orders a week | draws | weeks | without cause | closed | one day found | two days | three days |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
            jobs = [("electronics", 100, 20), ("cosmetics", 100, 20), ("uci", 100, 20), ("uci", 0, 1), ("electronics", 1000, 3), ("cosmetics", 1000, 5),
                    ("cosmetics", 0, 1), ("electronics", 0, 1)]
            print(*ex.map(days_of, [(*work, *job) for job in jobs]), made_up(), sep="\n")
        elif what == "sorted":
            stops = collections.Counter()
            for a_day, stopped in ex.map(sorted_customers, [(a_day, seed) for a_day in (2, 3, 4, 5, 7, 8, 9, 10, 15, 30) for seed in range(1, 11)]):
                stops[a_day] += stopped
            print("| orders a day | shops | the next round stops at |\n|---:|---:|---:|", *(f"| {a_day} | 10 | {n} |" for a_day, n in sorted(stops.items())), sep="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
