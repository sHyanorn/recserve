"""Counts the tables of early.md, beside this file: how often a rule says that an export ends too early (docs/DECISIONS.md D391), where nothing is missing and
where the last days are.

usage: early.py WORK [SHOP...]    all of them or those named, 4 minutes on 4 CPUs

Run it in tools/bundle: uv run --with openpyxl==3.1.5 python ../../bench-results/weekly/early.py WORK

WORK is that of count.py, which downloads the orders of the shops into it. The reviews are the last three years of a category of Amazon Reviews 2023, taken as
orders: scripts/data.sh WORK/amazon Video_Games brings them.
"""

import collections
import concurrent.futures
import pathlib
import random
import sys

import build
import count
import split

DAY = split.DAY
AT = 4 * split.HOUR + 17 * split.MINUTE  # the time of day at which each export is made
LOST = (2, 4, 7)
RULES = ("usual orders alone", "and the longest break", "and 3 days or more", "and a year of orders", "the longest break of the last 400 days")
KINDS = ("open each day", "closed at weekends", "closed on Sundays and holidays", "closed for weeks")
GROWING = {"grows from 1 order a day to 9": 1, "grows from 0.5 to 9": 0.5}
REAL = [(shop, size, seed) for shop in ("uci", "electronics", "cosmetics") for size, draws in ((0, 1), (1000, 3), (100, 10)) for seed in range(draws)
        if (shop, size) != ("uci", 1000)]  # it has 349
REAL += [("reviews", size, seed) for size, draws in ((0, 1), (1000, 3), (100, 10)) for seed in range(draws)]
MADE = [(kind, size, seed) for kind in KINDS for size in (5, 20, 100) for seed in range(5)] + [(kind, 9, seed) for kind in GROWING for seed in range(50)]


def made_up(kind, size, seed):
    """Two years of orders, (time, customer), from a Monday on."""
    rng = random.Random(f"{kind} {size} {seed}")
    holidays = set(rng.sample(range(364), 8))
    for d in range(728):
        week, year = d % 7, d % 364
        closed = {"open each day": False, "closed at weekends": week > 4, "closed on Sundays and holidays": week == 6 or year in holidays,
                  "closed for weeks": 210 <= year < 224 or 355 <= year < 362}.get(kind, False)
        mean = size if kind in KINDS else GROWING[kind] + (size - GROWING[kind]) * d / 727
        for _ in range(0 if closed else sum(rng.random() < mean / 1000 for _ in range(1000))):
            yield (4 + d) * DAY + rng.randrange(DAY), str(rng.randrange(20 * size))


def says(by, days, at, k):
    """Which rules speak of an export made on the day at that ends with the k-th of days, those with an order."""
    rest = at - days[k] - 1
    if rest < 1:
        return (False,) * 5
    near = [order for day in range(days[k] - 63, days[k] + 1) for order in by.get(day, ())]
    usual = bool(split.gaps(near, days[k] * DAY, count.UTC, at * DAY + AT))
    breaks = [(b, b - a - 1) for a, b in zip(days[:k], days[1 : k + 1])]
    longest, late = (usual and rest > max((n for b, n in breaks if b > since), default=0) for since in (0, at - 400))
    year = rest >= 3 and at - days[0] >= 365
    return usual, longest, longest and rest >= 3, longest and year, late and year


def counted(job):
    """The days looked at, how often each rule speaks with nothing missing, and how often with the orders of the last days gone."""
    work, name, size, seed = job
    if name in (*KINDS, *GROWING):
        orders = set(made_up(name, size, seed))
    else:
        if name == "reviews":
            rows = [row for part in ("train", "valid", "test") for row in build.read_split(f"{work}/amazon", part, "Video_Games")]
            newest = max(ts for _, _, ts in rows)
            rows = [row for row in rows if row[2] > newest - 1095 * DAY]
        else:
            rows = count.shops.lines(pathlib.Path(work), name, float("inf"))
        times = [ts for _, _, ts in rows]
        orders = {(ts, user) for user, _, ts in (count.drawn(rows, size, seed, (max(times) - min(times)) / (7 * DAY)) if size else rows)}
    by = collections.defaultdict(set)
    for ts, user in orders:
        by[ts // DAY].add((ts, user))
    looked, found = collections.Counter(), collections.Counter()
    first, last = min(by), max(by)
    for at in range(first + 14, last + 1):
        early = {(ts, user) for ts, user in by.get(at, ()) if ts < at * DAY + AT}
        for lost in (0, *LOST):
            # What the export holds: the orders up to its making, or up to lost days before.
            some = {day: its for day, its in by.items() if day < at - lost} | ({at: early} if early and not lost else {})
            days = sorted(some)
            looked[lost] += 1
            found.update((lost, rule) for rule, yes in zip(RULES, says(some, days, at, len(days) - 1)) if yes)
    return name, size, looked, found


def main(work, *shops):
    with concurrent.futures.ProcessPoolExecutor(4) as ex:
        got = list(ex.map(counted, [(work, *job) for job in REAL + MADE if job[0] in (shops or job)], chunksize=1))
    for lost in (0, *LOST):
        print(f"\n{lost} days missing\n\n| shop | orders | exports |" + "".join(f" {rule} |" for rule in RULES) + "\n|---|---:|---:|" + "---:|" * len(RULES))
        for name in dict.fromkeys(name for name, *_ in got):
            sizes = [*dict.fromkeys(size for of, size, *_ in got if of == name), None]
            for size in sizes:
                some = [(looked, found) for of, n, looked, found in got if of == name and size in (None, n)]
                n = sum(looked[lost] for looked, _ in some)
                print(f"| {name} | {'all sizes' if size is None else size or 'whole'} | {n:,} |" + "".join(f" {sum(found[lost, rule] for _, found in some) / n:.2%} |" for rule in RULES))


if __name__ == "__main__":
    main(*sys.argv[1:])
