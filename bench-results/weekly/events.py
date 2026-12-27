"""Counts the tables of events.md, beside this file: four weekly rounds from events alone against four from exports.

usage: events.py rounds WORK SHOP...    a shop is uci, 8 minutes, or X5-0 to X5-4, 10 to 15 minutes each on 4 CPUs
       events.py long WORK              one round of uci from events, 4, 13 and 26 weeks after the last export, 3 minutes
       events.py unsent WORK            the same after 4 weeks in which 10%, 25%, 50% and 75% of the orders never came as events, 4 minutes
       events.py half WORK SHOP...      the same with 40% and 50%, two draws each, beside the bundle of the week before, 5 minutes for uci and 20 for a part of X5

Run it in tools/bundle after make build: uv run --with openpyxl==3.1.5 python ../../bench-results/weekly/events.py rounds WORK uci

WORK is a directory outside the repository. shops.py and again.py download the orders into it. In the shop's last five weeks the export
before them stands for the last one, each week ends with a round from events and with one from an export, and the week after a round is what
its lists are held against.
"""

import concurrent.futures
import contextlib
import csv
import gzip
import io
import math
import pathlib
import random
import shutil
import subprocess
import sys

TOOLS = pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"
sys.path.insert(0, str(TOOLS))
import again  # noqa: E402
import own  # noqa: E402
import own_auto  # noqa: E402
import shops  # noqa: E402
import split  # noqa: E402

DAY, NAMES = split.DAY, ("train", "valid", "test")
ASKED = 1000  # customers at most, for each pair of bundles


def lines(work, shop):
    """The shop's (customer, item, time), each once."""
    if shop == "uci":
        return shops.lines(work, shop, math.inf)
    if not (work / "X5-4.csv.gz").exists():
        again.fetched(work / "x5", False)
        for rest, rows in own_auto.x5_rows(work / "x5" / again.X5_FILE, range(5)).items():
            with gzip.open(work / f"X5-{rest}.csv.gz", "wt", newline="", compresslevel=1) as f:
                csv.writer(f).writerows(rows)
    with gzip.open(work / f"{shop}.csv.gz", "rt", newline="") as f:
        return [(u, i, int(t)) for u, i, t in csv.reader(f)]


def round_(d, name, rows, now, last=None, since=None):
    """split.py at the time now on an export of rows, or with since on the purchases in rows, after the round last. It returns what it says."""
    said = io.StringIO()
    path = d / f"{name}.csv"
    with open(path, "w", newline="") as f:
        if since is None:
            csv.writer(f).writerows([("customer_id", "sku", "created_at"), *rows])
        else:
            csv.writer(f).writerows([("came", "user_id", "item_id", "ts"), *((ts + 2000, u, i, ts) for u, i, ts in rows)])
    split.now_ms = lambda: now
    with contextlib.redirect_stdout(said):
        split.main([str(path), str(d / name), *(("--last", str(d / last)) if last else ()), *(("--since", str(since)) if since else ())])
    path.unlink()
    return said.getvalue()


def rounds(job):
    """The files of the rounds of a shop whose customers sent a share of their orders back, which the exports lack and the events have, in WORK/shop-share."""
    work, shop, share = job
    d = work / f"{shop}-{share:g}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    rows = sorted(lines(work, shop), key=lambda row: row[2])
    end = rows[-1][2] + 1
    cut = [end - 7 * DAY * (5 - k) for k in range(6)]
    orders = sorted({(u, ts) for u, _, ts in rows})
    back = set(random.Random(1).sample(orders, round(share * len(orders))))

    def export(k):
        return [row for row in rows if row[2] < cut[k] and (row[0], row[2]) not in back]
    round_(d, "export-0", export(0), cut[0])
    since = int((d / "export-0" / "Shop.exported").read_text().split()[0])

    def sent(k):
        return [row for row in rows if since - 7 * DAY <= row[2] < cut[k]]
    if share == .1:  # whether an export that lacks them is taken after four weeks of events, and no more
        round_(d, "events-4", sent(4), cut[4], "export-0", since)
        round_(d, "export-4", export(4), cut[4], "events-4")
        return shop, share, cut, None
    said = ""
    for k in range(1, 5):
        round_(d, f"export-{k}", export(k), cut[k], f"export-{k - 1}")
        said = round_(d, f"events-{k}", sent(k), cut[k], f"events-{k - 1}" if k > 1 else "export-0", since)
    round_(d, "after", export(4), cut[4], "events-4")
    same = [all((d / f"export-{k}" / f"Shop.{n}.csv.gz").read_bytes() == (d / f"events-{k}" / f"Shop.{n}.csv.gz").read_bytes() for n in NAMES) for k in range(1, 5)]
    return shop, share, cut, (same, said.split("\n")[0])


def built(at):
    """The version of the bundle of the files in at, by README.md's options."""
    r = subprocess.run([sys.executable, TOOLS / "build.py", at, at / "bundle", *"--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365".split()],
                       capture_output=True, text=True)
    r.check_returncode()
    return at, r.stdout.split()[-1]


def lists(at, version, users, ts):
    """The first ten items of each of users at ts."""
    with own.gateway(at, version, [at / f"Shop.{n}.csv.gz" for n in NAMES]) as c:
        return [[x["id"] for x in own.ask(c, version, "/v1/recommend", user_id=u, k=10, ts=ts)] for u in users]


def alike(x, y):
    return sum(len(set(p) & set(q)) for p, q in zip(x, y)) / len(x)


def right(x, users, bought):
    return sum(len(set(p) & bought[u]) for p, u in zip(x, users)) / len(users)


def next_week(rows, at):
    """What the customers who had bought before at bought in the week from then on, and a draw of them."""
    had, bought = {u for u, _, ts in rows if ts < at}, {}
    for u, i, ts in rows:
        if at <= ts < at + 7 * DAY and u in had:
            bought.setdefault(u, set()).add(i)
    return bought, random.Random(1).sample(sorted(bought), min(ASKED, len(bought)))


def late(job):
    """The files of one round from events, weeks after the last export, and of one from an export, both a week before the shop's end. 2% of the orders were sent
    back, and a share of the others was unsent."""
    work, weeks, unsent, *more = job
    shop, seed = more or ("uci", 2)
    d = work / f"long-{shop}-{weeks}-{unsent:g}-{seed}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    rows = sorted(lines(work, shop), key=lambda row: row[2])
    at = rows[-1][2] + 1 - 7 * DAY
    orders = sorted({(u, ts) for u, _, ts in rows})
    back = set(random.Random(1).sample(orders, round(.02 * len(orders))))
    kept = [row for row in rows if (row[0], row[2]) not in back]
    round_(d, "last", [row for row in kept if row[2] < at - 7 * weeks * DAY], at - 7 * weeks * DAY)
    since = int((d / "last" / "Shop.exported").read_text().split()[0])
    lost = set(random.Random(seed).sample(orders, round(unsent * len(orders)))) if unsent else set()
    # What came before the last export's end is whole, so that the split goes on where it would stop.
    round_(d, "events", [row for row in rows if since - 7 * DAY <= row[2] < at and (row[2] <= since or (row[0], row[2]) not in lost)], at, "last", since)
    round_(d, "export", [row for row in kept if row[2] < at], at, "events" if unsent < 0.4 else None)
    round_(d, "before", [row for row in kept if row[2] < at - 7 * DAY], at - 7 * DAY)
    known, week = {i for _, i, ts in kept if ts <= since}, [i for _, i, ts in kept if at - 7 * DAY <= ts < at]
    return d, at, sum(i not in known for i in week) / len(week)


def long(work, *cases):
    work = pathlib.Path(work).resolve()
    rows = lines(work, "uci")
    with concurrent.futures.ProcessPoolExecutor(3) as ex:
        found = list(ex.map(late, [(work, *case) for case in cases]))
        version = dict(ex.map(built, [d / how for d, _, _ in found for how in ("export", "events")]))
    print("| weeks since the last export | orders that never came | same items of ten | right items of ten: export | events | purchases of the last week whose item is new since |\n|---:|---:|---:|---:|---:|---:|")
    for (weeks, unsent), (d, at, new) in zip(cases, found):
        bought, users = next_week(rows, at)
        a, b = (lists(d / how, version[d / how], users, at) for how in ("export", "events"))
        print(f"| {weeks} | {unsent:.0%} | {alike(a, b):.2f} | {right(a, users, bought):.3f} | {right(b, users, bought):.3f} | {new:.1%} |", flush=True)


def half(work, *names):
    work = pathlib.Path(work).resolve()
    print("| shop | orders that never came | draw | same items of ten as the export | right items of ten |\n|---|---:|---:|---:|---:|")
    for shop in names:
        rows, cases = lines(work, shop), [(share, seed) for share in (0.4, 0.5) for seed in (2, 3)]
        with concurrent.futures.ThreadPoolExecutor(3) as ex, concurrent.futures.ProcessPoolExecutor(2) as split_:
            found = [(d, at) for d, at, _ in split_.map(late, [(work, 4, share, shop, seed) for share, seed in cases])]
            one, at = found[0]
            version = dict(ex.map(built, [one / "export", one / "before", *(d / "events" for d, _ in found)]))
        bought, users = next_week(rows, at)
        want = lists(one / "export", version[one / "export"], users, at)
        for what, draw, d in (("none, the export", "", one / "export"), ("none, the export of a week before", "", one / "before"),
                              *((f"{share:.0%}", seed, d / "events") for (share, seed), (d, _) in zip(cases, found))):
            got = lists(d, version[d], users, at)
            print(f"| {shop} | {what} | {draw} | {alike(want, got):.2f} | {right(got, users, bought):.3f} |", flush=True)


def main(work, *names):
    work = pathlib.Path(work).resolve()
    for shop in names:
        lines(work, shop)
    with concurrent.futures.ProcessPoolExecutor(3) as ex:
        found = {(shop, share): (cut, more) for shop, share, cut, more in ex.map(rounds, [(work, shop, share) for shop in names for share in (0, .02, .1)])}
    weeks = {shop: range(1, 5) if shop == "uci" else (4,) for shop in names}
    todo = [work / f"{shop}-{share:g}" / f"{how}-{k}" for shop in names for share in (0, .02) for k in weeks[shop] for how in ("export", "events")]
    todo += [work / f"{shop}-0.02" / f"export-{k - 1}" for shop in names for k in weeks[shop] if k - 1 not in weeks[shop]]
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        version = dict(ex.map(built, todo))

    print("| shop | round | files the same | bundle from the export | bundle from events |\n|---|---:|---|---|---|")
    for shop in names:
        cut, (same, _) = found[shop, 0]
        for k in range(1, 5):
            at = [version.get(work / f"{shop}-0" / f"{how}-{k}", "–") for how in ("export", "events")]
            print(f"| {shop} | {k} | {'yes' if same[k - 1] else 'no'} | {at[0]} | {at[1]} |")
    print("\n| shop | round | customers | same items of ten: events against the export | the export against that of a week before | right items of ten: export | events | a week before |\n"
          "|---|---:|---:|---:|---:|---:|---:|---:|")
    for shop in names:
        cut, (_, said) = found[shop, .02]
        d, rows = work / f"{shop}-0.02", lines(work, shop)
        for k in weeks[shop]:
            bought, users = next_week(rows, cut[k])
            a, b, c = (lists(d / name, version[d / name], users, cut[k]) for name in (f"export-{k}", f"events-{k}", f"export-{k - 1}"))
            print(f"| {shop} | {k} | {len(users):,} | {alike(a, b):.2f} | {alike(a, c):.2f} | "
                  + " | ".join(f"{right(x, users, bought):.3f}" for x in (a, b, c)) + " |", flush=True)
        print(f"\n{shop}: {said}\n", file=sys.stderr)


if __name__ == "__main__":
    what, *rest = sys.argv[1:]
    if what == "rounds":
        main(*rest)
    elif what == "half":
        half(*rest)
    else:
        long(*rest, *([(4, 0), (13, 0), (26, 0)] if what == "long" else [(4, .1), (4, .25), (4, .5), (4, .75)]))
