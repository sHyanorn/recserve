"""Counts the tables of quiet.md, beside this file: how often a round says or stops something though no order is missing.

usage: quiet.py young WORK    the days without an order that a shop of 1 to 8 weeks is told of (D330), 3 minutes on 4 CPUs
       quiet.py fewer WORK    the rounds from events that are warned of fewer purchases (D331), 1 minute
       quiet.py twice WORK    the rounds from exports that say purchases count twice (D336), 4 minutes
       quiet.py stops WORK    the rounds from events that stop at a shop that sends all of its orders or six in ten (D337), 3 minutes
       quiet.py made OLD      2,600 made-up shops, a round from an export and four from events each, by this split.py and by the one at OLD, 8 minutes

Run it in tools/bundle: uv run --with openpyxl==3.1.5 python ../../bench-results/weekly/quiet.py young WORK

WORK is that of events.py and count.py, which download the orders of the shops into it. A smaller shop is one of these with customers drawn, each with all of
their orders, until it has so many orders a week.
"""

import bisect
import collections
import concurrent.futures
import contextlib
import csv
import datetime
import importlib.util
import io
import itertools
import pathlib
import random
import re
import sys
import tempfile
import zoneinfo

import numpy as np

import count
import events
import split

DAY = split.DAY
SHOPS = {"uci": ("uci",), "electronics": ("electronics",), "cosmetics": ("cosmetics",), "X5": tuple(f"X5-{n}" for n in range(5))}
JOBS = [(shop, part, size, seed) for shop, parts in SHOPS.items() for part in parts
        for size, draws in ((0, 1), (1000, 5 // len(parts)), (100, 20 // len(parts))) for seed in range(draws) if (shop, size) != ("uci", 1000)]  # it has 349


def rows_of(work, part, size, seed):
    """The whole shop's rows, (customer, item, time), and those of the customers drawn."""
    rows = count.shops.lines(work, part, float("inf")) if part in count.shops.SHOPS else events.lines(work, part)
    times = [ts for _, _, ts in rows]
    return rows, count.drawn(rows, size, seed, (max(times) - min(times)) / (7 * DAY)) if size else rows


def young(job):
    """For 1 to 8 weeks of history before the last export's end: the weeks looked at, and those in which a day is named on which the whole shop had an order."""
    work, shop, part, size, seed = job
    rows, some = rows_of(work, part, size, seed)
    open_, by = {ts // DAY for _, _, ts in rows}, collections.defaultdict(set)
    for user, _, ts in some:
        by[ts // DAY].add((ts, user))
    looked, said = collections.Counter(), collections.Counter()
    for weeks in range(1, 9):
        for start in range(min(open_) + 7 * weeks, max(open_) - 6, 7):  # the first day after the last export
            near = [order for d in range(start - 7 * weeks, start + 7) for order in by.get(d, ())]
            if not near or min(ts for ts, _ in near) // DAY != start - 7 * weeks:
                continue  # the history of such a shop would be shorter
            looked[weeks] += 1
            named = {(day - count.datetime.date(1970, 1, 1)).days for gap in split.gaps(near, start * DAY - 1, count.UTC, (start + 7) * DAY) for day in gap}
            said[weeks] += bool(named & open_)
    return shop, size, looked, said


def fewer(job):
    """For a round some days after an export: the rounds judged, and what came in the last 7 days, and in the least of the weeks since, as a share of what is usual."""
    work, shop, part, size, seed = job
    times = np.sort(np.array([ts for _, _, ts in rows_of(work, part, size, seed)[1]]))
    first, last, found = times[0], times[-1] // DAY, collections.defaultdict(list)

    def between(a, b):
        return int(np.searchsorted(times, b, "right") - np.searchsorted(times, a, "right"))
    for day in range(first // DAY + 28, last - 6, 7):
        since = times[np.searchsorted(times, day * DAY) - 1]
        usual = min(between(since - 7 * DAY, since), between(since - 28 * DAY, since) / min(4, max((since - first) / DAY / 7, 1)))
        for after in (1, 2, 3, 4, 5, 6, 7, 14, 21, 28):
            if usual < split.FEW_LINES or day + after > last:
                continue
            now = (day + after) * DAY
            days = max((now - since) / DAY, 1)
            weeks = [between(max(since, now - 7 * (k + 1) * DAY), now - 7 * k * DAY) * 7 / min(days, 7) / usual for k in range(max(int(days // 7), 1))]
            found[after].append((weeks[0], min(weeks)))
    return shop, size, found


KINDS = ("with seconds", "the clocks go back", "the busiest hour comes twice", "without seconds", "an hour off")
SENT = (1, 0.5, 0.1)


def twice(job):
    """What deploy/weekly.sh says of an export at the end of each week from the fifth on, for a share of the orders sent: the rounds by how many of the
    newest rows stand at another time than the shop sent, and how many at their own. A week ends with a Sunday. An hour that comes twice, 2 to 3 of that Sunday or the
    busiest of it, has all of its orders in the second pass, and the export gives them an hour early."""
    work, shop, part, size, seed = job
    rows, rng = rows_of(work, part, size, seed)[1], random.Random(seed)
    # UCI's times have no seconds.
    second = {order: rng.randrange(60) * 1000 * (part == "uci") for order in sorted({(u, ts) for u, _, ts in rows})}
    rows = sorted((ts + second[u, ts], u, i) for u, i, ts in rows)
    draw = {order: rng.random() for order in sorted({row[:2] for row in rows})}
    times, first, found = [ts for ts, _, _ in rows], rows[0][0] // DAY, collections.Counter()
    for day in range(first + 28 + (4 - first) % 7, times[-1] // DAY - 6, 7):  # 1970-01-05 was a Monday
        a, b = (bisect.bisect_left(times, d * DAY) for d in (day, day + 7))
        if a == b:
            continue
        hours = collections.Counter(ts // (DAY // 24) for ts in times[a:b] if ts >= (day + 6) * DAY)
        twice_ = {KINDS[1]: (day + 6) * 24 + 2, KINDS[2]: hours.most_common(1)[0][0] if hours else 0}
        for kind in KINDS:
            def shown(ts, kind=kind):
                early = kind == KINDS[4] or ts // (DAY // 24) == twice_.get(kind)
                return ts - ts % 60_000 if kind == KINDS[3] else ts - DAY // 24 * early
            since = max(map(shown, times[bisect.bisect_left(times, times[a - 1] - DAY):a]))
            newest = [row for row in sorted((shown(ts), u, i) for ts, u, i in rows[a:b]) if row[0] > since][-200:]
            for sent in SENT:
                took = collections.defaultdict(set)
                for ts, u, i in rows[a:b]:
                    if draw[ts, u] < sent and ts > since:
                        took[u, i].add(ts)
                own = [ts in took[u, i] for ts, u, i in newest if took[u, i]]
                found[kind, sent, len(own) - sum(own), sum(own)] += 1
    return shop, size, found


KEPT = ("all", "6 in 10 orders", "6 in 10 customers")
WHY = {"half is the least": "half", "no purchase has come": "none"}  # what split.py says as it stops


def stops(job):
    """The rounds from events 7, 14, 21 and 28 days after an export at the end of each week from the fifth on: how many, and how many split.py stops and why, by its
    two rules counted here. In the first draw of a small shop split.py itself runs every so often, and must say the same."""
    work, shop, part, size, seed = job
    rows = sorted(rows_of(work, part, size, seed)[1], key=lambda row: row[2])
    times, rng, found = [ts for _, _, ts in rows], random.Random(seed), collections.Counter()
    order, customer = ({x: rng.random() < 0.6 for x in sorted(xs)} for xs in ({(u, ts) for u, _, ts in rows}, {u for u, _, _ in rows}))
    first, last = times[0] // DAY, times[-1] // DAY
    ways = {KEPT[0]: lambda u, ts: True, KEPT[1]: lambda u, ts: order[u, ts], KEPT[2]: lambda u, ts: customer[u]}
    rounds = [(day, after, kind) for day in range(first + 35, last + 1, 7) for after in (7, 14, 21, 28) if day + after <= last for kind in KEPT]
    run = set(random.Random(1).sample(rounds, min(40, len(rounds)))) if size == 100 and seed == 0 else ()
    for day, after, kind in rounds:
        at, now, comes = bisect.bisect_left(times, day * DAY), (day + after) * DAY, ways[kind]
        since = times[at - 1]
        week = [comes(u, ts) for u, _, ts in rows[bisect.bisect_right(times, since - 7 * DAY):at]]
        came = [row for row in rows[at:bisect.bisect_left(times, now)] if comes(row[0], row[2])]
        why = "half" if 2 * sum(week) < len(week) else "none" if not came else None
        if not why and (now - came[-1][2]) // DAY >= 7:
            near = {(ts, u) for u, _, ts in rows[bisect.bisect_left(times, since - 120 * DAY):at] + came}
            away = split.gaps(near, since, count.UTC, now)
            why = "none" if away and datetime.datetime.fromtimestamp(came[-1][2] / 1000, count.UTC).date() < min(away[-1]) else None
        found[kind] += 1
        found[kind, why] += 1
        if (day, after, kind) in run:
            with tempfile.TemporaryDirectory() as d:
                sent = [row for row in rows if since - 7 * DAY <= row[2] < now and comes(row[0], row[2])]
                with contextlib.suppress(SystemExit):  # a young shop has too few customers who came back for a first export
                    events.round_(pathlib.Path(d), "last", rows[:at], day * DAY)
                if not (pathlib.Path(d) / "last").exists():
                    continue
                try:
                    events.round_(pathlib.Path(d), "next", sent, now, "last", since)
                    said = None
                except SystemExit as e:
                    said = next((reason for says, reason in WHY.items() if says in str(e)), str(e))
            found["run"] += 1
            assert said == why, (part, day, after, kind, why, said)
    return shop, size, found


NOW = 1_798_329_600_000  # 2026-12-27
ZONES = ("UTC", "Europe/Berlin", "Europe/London", "America/New_York", "America/Los_Angeles", "Asia/Tokyo", "Australia/Melbourne", "Asia/Kolkata")
LOST = ("a young shop stops", "one in ten comes", "a day of its own is gone", "an offset and a city")


def made(job):
    """How the rounds of a made-up shop end by the split at old and by this one: a round from an export, then one from events after each of four weeks, or up to the
    first that stops. In a shop of LOST orders are missing, or the zones differ. In any other each order comes, though some are paid days later, refunded, typed in
    by hand, or have no seconds in the export."""
    old, seed, lost = job
    rng = random.Random(seed)
    a_day, days, closed = rng.choice((8, 15, 30, 60)), rng.choice((50, 80, 120, 250)), rng.choice(((), (6,), (5, 6)))
    zone, now = rng.choice(ZONES), NOW - rng.randrange(365) * DAY
    phone, back, minutes = rng.choice((0, 0, 0.1, 0.3)), rng.choice((0, 0.02, 0.05)), rng.random() < 0.3
    if lost == LOST[0]:
        a_day, days = 50, 46
    elif lost == LOST[2]:
        a_day, days, closed, zone = 40, 120, (), rng.choice(ZONES[3:7])
    elif lost == LOST[3]:
        a_day, days, closed, minutes, phone = 30, 120, (), False, 0
        # The clocks of Berlin change two days before the export ends.
        now = int(datetime.datetime.fromisoformat(rng.choice(("2026-03-29", "2026-10-25"))).replace(tzinfo=datetime.UTC).timestamp() * 1000) + 3 * DAY + 28 * DAY
    shop = zoneinfo.ZoneInfo({LOST[3]: "Etc/GMT-1" if datetime.datetime.fromtimestamp(now / 1000, datetime.UTC).month == 4 else "Etc/GMT-2"}.get(lost, zone))
    zone = "Europe/Berlin" if lost == LOST[3] else zone

    def local(ts):
        return datetime.datetime.fromtimestamp(ts / 1000, shop)
    orders, first_end = [], now - 28 * DAY
    for ago in range(days + 28, 0, -1):
        for _ in range(a_day):
            ts = now - ago * DAY + rng.randrange(DAY // 1000) * 1000
            if local(ts).weekday() not in closed:
                items = rng.sample(range(80), rng.randint(1, 3))
                orders.append((ts, f"c{rng.randrange(25 * a_day)}", items, ts + (rng.randrange(1, 4) * DAY if rng.random() < 0.1 else 2000), rng.random() < phone, rng.random() < back))
    gone = local(first_end + 3 * DAY).date()
    ends = []
    with tempfile.TemporaryDirectory() as d:
        for name, path in (("old", old), ("new", count.TOOLS / "split.py")):
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            end = []
            for k in range(5):
                at, out, csv_ = first_end + 7 * k * DAY, f"{d}/{name}{k}", f"{d}/{name}{k}.csv"
                module.now_ms = lambda at=at: at
                with open(csv_, "w", newline="") as f:
                    if k == 0:
                        shown = "%Y-%m-%d %H:%M" if minutes else "%Y-%m-%d %H:%M:%S"
                        rows = [(u, f"i{i}", local(ts).strftime(shown)) for ts, u, items, came, _, refunded in orders if came < at and not refunded for i in items]
                        csv.writer(f).writerows([("customer_id", "item_id", "created_at"), *rows])
                        options = ("--timezone", zone)
                    else:
                        since, *its = pathlib.Path(f"{d}/{name}0/Shop.exported").read_text().split()

                        def comes(ts, came):
                            return not (lost == LOST[0] and came > first_end + 2 * DAY or lost == LOST[1] and came > first_end and random.Random(ts).random() > 0.1
                                        or lost == LOST[2] and local(ts).date() == gone)
                        rows = [(came, u, f"i{i}", ts) for ts, u, items, came, typed, _ in orders if int(since) - 7 * DAY <= came < at and not typed and comes(ts, came) for i in items]
                        csv.writer(f).writerows([("came", "user_id", "item_id", "ts"), *rows])
                        options = ("--last", f"{d}/{name}{k - 1}", "--since", since, *(("--timezone", *its) if its else ()))
                said = io.StringIO()
                try:
                    with contextlib.redirect_stdout(said):
                        module.main([csv_, out, *options])
                except SystemExit as e:
                    end.append(str(e).replace(f"{d}/{name}", "round "))
                    break
                files = {p.name: p.read_bytes() for p in sorted(pathlib.Path(out).iterdir())}
                files["Shop.exported"] = files["Shop.exported"].split()[0]
                end.append((files, "has no order with a customer" in said.getvalue() or "your shop usually has" in said.getvalue()))
            ends.append(end)
    return lost, ends


def compare(old):
    """The table of the made-up shops: how many end the same by both, and what each says of those that lost orders."""
    jobs = [(old, seed, None) for seed in range(2600)] + [(old, 10_000 + seed, lost) for lost in LOST for seed in range(50)]
    rows = collections.defaultdict(collections.Counter)
    with concurrent.futures.ProcessPoolExecutor(4) as ex:
        for lost, (a, b) in ex.map(made, jobs, chunksize=5):
            row = rows[lost or "nothing is lost"]
            row["shops"] += 1
            row["rounds"] += len(b)
            row["same"] += [x if isinstance(x, str) else x[0] for x in a] == [x if isinstance(x, str) else x[0] for x in b]
            for name, end in (("before", a), ("after", b)):
                row[name + " stopped"] += isinstance(end[-1], str)
                row[name + " named"] += not isinstance(end[-1], str) and any(named for _, named in end)
                if isinstance(end[-1], str):
                    print(lost, name, len(end), re.sub(r"\d+", "N", end[-1])[:110], file=sys.stderr)
    print("| | shops | rounds | the same files and ends | stopped before | stopped now | named before | named now |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    for name, row in rows.items():
        print(f"| {name} | " + " | ".join(f"{row[k]:,}" for k in ("shops", "rounds", "same", "before stopped", "after stopped", "before named", "after named")) + " |")


def shares(by_shop):
    """The mean of the shops' shares, each (those counted, of so many)."""
    return sum(n / of for n, of in by_shop) / len(by_shop)


def main(what, work):
    jobs = [(pathlib.Path(work).resolve(), *job) for job in JOBS]
    with concurrent.futures.ProcessPoolExecutor(4) as ex:
        got = list(ex.map({"young": young, "fewer": fewer, "twice": twice, "stops": stops}[what], jobs))
    sizes = [(shop, size) for shop in SHOPS for size in (0, 1000, 100) if (shop, size) != ("uci", 1000)]
    if what == "twice":
        n = {shop: sum((found for name, _, found in got if name == shop), collections.Counter()) for shop in SHOPS}

        def warned(shop, kind, sent, times):
            """The rounds that are warned if the rows at another time are five or more, and more than that many times those at their own, of those with five rows of both."""
            some = [(key[2], key[3], rounds) for key, rounds in n[shop].items() if key[:2] == (kind, sent)]
            return sum(k for off, own, k in some if off >= 5 and off > times * own), sum(k for off, own, k in some if off + own >= 5)
        print("| the export | orders sent |" + "".join(f" {shop} | before |" for shop in SHOPS) + "\n|---|---:|" + "---:|" * 8)
        for kind, sent in itertools.product(KINDS, SENT):
            print(f"| {kind} | {sent:.0%} |" + "".join(" {:,} of {:,} |".format(*warned(shop, kind, sent, 3)) + f" {warned(shop, kind, sent, 200)[0]:,} |" for shop in SHOPS))
        print("\n| more than | the export | orders sent |" + "".join(f" {shop} |" for shop in SHOPS) + "\n|---:|---|---:|" + "---:|" * 4)
        for (kind, sent), times in itertools.product(((KINDS[0], 0.1), (KINDS[3], 1)), (1, 2, 3, 4, 9)):
            print(f"| {times} times | {kind} | {sent:.0%} |" + "".join(" {:.1%} |".format(a / b) for a, b in (warned(shop, kind, sent, times) for shop in SHOPS)))
        return
    if what == "stops":
        print("| shop | orders a week | rounds |" + "".join(f" {kind}: under half | none came |" for kind in KEPT) + "\n|---|---:|---:|" + "---:|" * 6)
        for shop, size in sizes:
            n = sum((found for name, of_size, found in got if (name, of_size) == (shop, size)), collections.Counter())
            print(f"| {shop} | {size or 'whole'} | {n[KEPT[0]]:,} |" + "".join(f" {n[kind, why] / n[kind]:.1%} |" for kind in KEPT for why in ("half", "none")))
        print(sum(found["run"] for _, _, found in got), "of them through split.py")
        return
    if what == "young":
        def of(weeks, shop, size=None):
            some = [(said[weeks], looked[weeks]) for name, n, looked, said in got if name == shop and size in (None, n)]
            return tuple(map(sum, zip(*some)))
        print("| shop | orders a week |" + "".join(f" {w} |" for w in range(1, 9)) + "\n|---|---:|" + "---:|" * 8)
        for shop, size in sizes:
            print(f"| {shop} | {size or 'whole'} |" + "".join(f" {n} of {m} |" for n, m in (of(w, shop, size) for w in range(1, 9))))
        print("| mean of the shops | |" + "".join(f" {shares([of(w, shop) for shop in SHOPS]):.2%} |" for w in range(1, 9)))
        return
    levels = (1 / 2, 1 / 3, 1 / 4)

    def of(shop, afters, level, size=None, least=0):
        """How many rounds have a share under level in the last 7 days, or with least 1 in the least of the weeks, of so many, and in how many nothing came, which D322 stops."""
        some = [x for name, n, found in got if name == shop and size in (None, n) for after in afters for x in found[after]]
        return sum(0 < x[least] < level for x in some), len(some), sum(x[0] == 0 for x in some)
    weekly = (7, 14, 21, 28)
    print("| shop | orders a week | rounds | none at all | under 1/2 | under 1/3 | under 1/4 |\n|---|---:|---:|---:|---:|---:|---:|")
    for shop, size in sizes:
        some = [of(shop, weekly, level, size) for level in levels]
        print(f"| {shop} | {size or 'whole'} | {some[0][1]:,} | {some[0][2]} | " + " | ".join(f"{n} ({n / m:.1%})" for n, m, _ in some) + " |")
    for shop in SHOPS:
        print(f"| {shop} | all sizes | | | " + " | ".join(f"{shares([of(shop, weekly, level)[:2]]):.2%}" for level in levels) + " |")
    print("\n| days after the export |" + "".join(f" {shop} |" for shop in SHOPS) + "\n|---:|" + "---:|" * len(SHOPS))
    for after in (1, 2, 3, 4, 5, 6, *weekly):
        print(f"| {after} |" + "".join(f" {shares([of(shop, (after,), split.SENT, least=1)[:2]]):.1%} |" for shop in SHOPS))
    print("\n| share of the orders that comes | rounds warned or stopped |\n|---:|---:|")
    for share in (0.1, 0.2, 0.3, 0.5, 0.7):
        some = [of(shop, weekly, split.SENT / share) for shop in SHOPS]
        print(f"| {share:.0%} | {shares([(n + none, m) for n, m, none in some]):.0%} |")


if __name__ == "__main__":
    compare(sys.argv[2]) if sys.argv[1] == "made" else main(*sys.argv[1:])
