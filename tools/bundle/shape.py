"""The shape of orders that nobody here has read, before the first day on which
lists are judged: whether shops cut from them have few customers who buy an item
again (docs/DECISIONS.md, D261).

usage: shape.py fetch WORK [NAME...]
       shape.py look WORK OUT [--jobs N]
       shape.py orders WORK OUT
       shape.py shared WORK OUT

NAME is one of SETS. fetch downloads a set and keeps of its lines the customer,
the item and the time, and none at or after the first judged day; `marketplace`
is read as a stream and is never on the disk. look counts what D261 names and
writes nothing else. It makes no list, fits no vector and judges nothing. WORK
is that of small_shops.py; the lines of `electronics` and `cosmetics` in it are
compared by their IDs. orders counts at the shops that were read how many lines
repeat an item of their customer within one order, and what the builder and the
split make of them (D263). shared asks whether `marketplace` is one of the two
shops of its vendor that were read, or has customers or items of theirs. `megamarket` needs pyarrow: uv run --with pyarrow==22.0.0.
OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import array
import csv
import datetime
import gzip
import io
import json
import os
import subprocess
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_auto as oa
import shops
import short_histories as sh
import small_shops as ss

import numpy as np

SPAN = ba.SPAN
SIZES, OF = (200, 400, 800, 1600, 3200, 6400), 12  # customers of a small shop, and how many shops of each size
MONTHS = "https://data.rees46.com/datasets/marketplace/{}.csv.gz"
EVENTS = "event_time,event_type,product_id,category_id,category_code,brand,price,user_id,user_session"


def marketplace(at, keep, months=("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan")):
    """The purchases of the months, by default those before the first judged day, one stream a month, whose first line must be EVENTS."""
    def month(name):
        out = at / f"{name}.csv"
        if not out.exists():
            pipe = f"""set -o pipefail; curl -fsS --retry 3 "$1" | tee >(sha256sum > "$2.sha256") | gzip -dc | awk -F, 'NR == 1 && $0 != "{EVENTS}" {{ print $0 > "/dev/stderr"; exit 1 }} $2 == "purchase" {{ print $8 "," $3 "," $1 }}' > "$2.new" """
            subprocess.run(["bash", "-c", pipe, "bash", MONTHS.format(name), str(out)], check=True)
            out.with_suffix(".csv.new").rename(out)
        return out
    for name in months:
        with open(month(name), newline="") as f:
            for u, i, t in csv.reader(f):
                keep(u, i, shops.ms(t.removesuffix(" UTC")))


def files_of(at, names):
    """The files of the set's one zip, which must be names, as text."""
    z = zipfile.ZipFile(at / "set.zip")
    return [csv.reader(io.TextIOWrapper(z.open(name), "utf-8", errors="replace", newline="")) for name in names]


def columns(head, *names):
    if missing := [n for n in names if n not in head]:
        sys.exit(f"no column {missing}: {head}")
    return [head.index(n) for n in names]


def events(at, keep):
    rows, = files_of(at, ["events.csv"])
    kind, u, i, t = columns(next(rows), "event_type", "user_id", "product_id", "event_time")
    for r in rows:
        if r[kind] == "purchase":
            keep(r[u], r[i], shops.ms(r[t].removesuffix(" UTC")))


def jewelry(at, keep):
    """The file has an empty line for a head: the time, the order, the item, the quantity, the category, its name, the brand, the price, the customer and four of the item's properties. The 5,352 lines of 11 values lack the category's name and the brand, so the customer is the seventh."""
    rows, = files_of(at, ["jewelry.csv"])
    assert next(rows) == []
    for r in rows:
        keep(r[{13: 8, 11: 6}[len(r)]], r[2], shops.ms(r[0].removesuffix(" UTC")))


def olist(at, keep):
    customers, orders, lines = files_of(at, ["olist_customers_dataset.csv", "olist_orders_dataset.csv", "olist_order_items_dataset.csv"])
    a, b = columns(next(customers), "customer_id", "customer_unique_id")
    person = {r[a]: r[b] for r in customers}
    a, b, t = columns(next(orders), "order_id", "customer_id", "order_purchase_timestamp")
    order = {r[a]: (person[r[b]], shops.ms(r[t])) for r in orders}
    a, i = columns(next(lines), "order_id", "product_id")
    for r in lines:
        u, when = order[r[a]]
        keep(u, r[i], when)


def pakistan(at, keep):
    """Its times are days."""
    rows, = files_of(at, ["Pakistan Largest Ecommerce Dataset.csv"])
    u, i, t, n = columns([h.strip() for h in next(rows)], "Customer ID", "sku", "created_at", "qty_ordered")
    for r in rows:
        if len(r) > u and r[t] and float(r[n] or 0) > 0:
            keep(r[u].removesuffix(".0"), r[i].strip(), int(datetime.datetime.strptime(r[t], "%m/%d/%Y").replace(tzinfo=datetime.UTC).timestamp() * 1000))


def megamarket(at, keep):
    """The orders alone, event 0."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    if not (at / "megamarket.parquet").exists():
        with zipfile.ZipFile(at / "set.zip") as f:
            f.extract("megamarket.parquet", at)
    p = pq.ParquetFile(at / "megamarket.parquet")
    for batch in p.iter_batches(1 << 20, columns=["user_id", "item_id", "datetime", "event"]):
        some = batch.filter(pc.equal(batch["event"], 0))
        when = some["datetime"].cast("timestamp[ms]").cast("int64")
        for u, i, t in zip(some["user_id"].to_pylist(), some["item_id"].to_pylist(), when.to_pylist()):
            keep(str(u), str(i), t)


class Set(NamedTuple):
    kaggle: str | None
    lines: Callable  # calls keep(customer, item, time in ms) for each line
    periods: int  # of 28 days that are judged, the last ones of the file
    first: str | None = None  # the first judged day where the file's end does not say it


SETS = {
    "marketplace": Set(None, marketplace, 3, "2020-02-01"),
    "megamarket": Set("alexxl/megamarket", megamarket, 2),
    "jewelry": Set("mkechinov/ecommerce-purchase-history-from-jewelry-store", jewelry, 6),
    "events": Set("mkechinov/ecommerce-events-history-in-electronics-store", events, 2),
    "olist": Set("olistbr/brazilian-ecommerce", olist, 6),
    "pakistan": Set("zusmani/pakistans-largest-ecommerce-dataset", pakistan, 6),
}


def download(at, s):
    at.mkdir(parents=True, exist_ok=True)
    if s.kaggle and not (at / "set.zip").exists():
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", at / "set.new", shops.KAGGLE + s.kaggle], check=True)
        (at / "set.new").rename(at / "set.zip")


def whole_set(name, data):
    """The lines of a set with the judged days, a customer's day as one order (by_day), and where the judged periods begin. For a registered run alone."""
    at, s, columns = data / name, SETS[name], Columns()
    download(at, s)
    if s.first:
        s.lines(at, columns.add, ("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan", "2020-Feb", "2020-Mar", "2020-Apr"))
    else:
        s.lines(at, columns.add)
    x = by_day(columns.lines())[0]
    T = shops.ms(s.first) if s.first else (int(x.t.max()) // fresh.DAY + 1) * fresh.DAY - s.periods * SPAN
    return x, [T + k * SPAN for k in range(s.periods)]


def fetch(name, work):
    """Keeps the lines before the first judged day in lines.csv.gz, one for a customer, an item and a moment, and in read.json how many there were. A file's own end is the only thing that is taken from the judged days."""
    at, s = work / "unread" / name, SETS[name]
    if (at / "lines.csv.gz").exists():
        return
    download(at, s)
    last = [0]
    if not s.first:
        s.lines(at, lambda u, i, t: last.__setitem__(0, max(last[0], t)))
    T = shops.ms(s.first) if s.first else (last[0] // fresh.DAY + 1) * fresh.DAY - s.periods * SPAN
    rows, n = {}, Counter()

    def keep(u, i, t):
        if t < T:
            n["read"] += 1
            if u and i:
                rows[u, i, t] = None
            else:
                n["without a customer or an item"] += 1
    s.lines(at, keep)
    (at / "read.json").write_text(json.dumps({"T": T, **n, "kept": len(rows)} | ({"sha256": shops.sha256(at / "set.zip")} if s.kaggle else {p.stem: p.read_text().split()[0] for p in sorted(at.glob("*.sha256"))})))
    again.keep_lines(at / "lines.csv.gz", rows)
    print(name, (at / "read.json").read_text(), flush=True)


# The shape


def day(t):
    return str(np.datetime64(int(t), "ms").astype("datetime64[D]"))


class Lines(NamedTuple):
    """The lines of a set in columns: of each the place of its customer in users and of its item in items, both sorted by name, and its time."""

    u: np.ndarray
    i: np.ndarray
    t: np.ndarray
    users: np.ndarray
    items: np.ndarray


class Columns:
    """Gathers lines one by one. Those without a customer or an item are left out."""

    def __init__(self):
        self.codes, self.columns = ({}, {}), (array.array("i"), array.array("i"), array.array("q"))

    def add(self, u, i, t):
        if u and i:
            for code, column, x in zip(self.codes, self.columns, (u, i)):
                column.append(code.setdefault(x, len(code)))
            self.columns[2].append(int(t))

    def lines(self):
        out, names = [], [np.array(list(c)) for c in self.codes]
        for column, some in zip(self.columns, names):
            place = np.empty(len(some), np.int64)
            place[np.argsort(some)] = np.arange(len(some))
            out.append(place[np.frombuffer(column, np.int32)])
        return Lines(*out, np.frombuffer(self.columns[2], np.int64), *map(np.sort, names))


def lines_of(rows):
    columns = Columns()
    for r in rows:
        columns.add(*r)
    return columns.lines()


def by_day(x):
    """The lines x with those that a customer has on one day at the time of the first of them, each item once (D262), and which share of the lines that repeat an item of their customer repeat it on the same day."""
    pair = x.u * len(x.items) + x.i
    order = np.lexsort((x.t, pair))
    same = pair[order][1:] == pair[order][:-1]
    days = x.t[order] // fresh.DAY
    today = (days[1:] == days[:-1])[same].mean() if same.any() else 0.
    whose, of = np.unique(x.u * (x.t.max() // fresh.DAY + 1) + x.t // fresh.DAY, return_inverse=True)
    t = first_of(of, x.t, len(whose))[of]
    order = np.lexsort((t, pair))
    keep = order[np.append(True, (np.diff(pair[order]) != 0) | (np.diff(t[order]) != 0))]
    keep.sort()
    return x._replace(u=x.u[keep], i=x.i[keep], t=t[keep]), float(today)


def first_of(key, t, n):
    """The earliest time of each of n keys."""
    out = np.full(n, np.iinfo(np.int64).max)
    np.minimum.at(out, key, t)
    return out


def whole(x, T):
    """What D261's points 1 to 3 name of the lines x before T, and of each 28 days before it the share of customers who had bought before and of lines on items that had sold before."""
    first, sold = first_of(x.u, x.t, len(x.users)), first_of(x.i, x.t, len(x.items))
    pairs, pair = np.unique(x.u * len(x.items) + x.i, return_inverse=True)
    begun = first_of(pair, x.t, len(pairs))
    moments, moment = np.unique(x.t, return_inverse=True)
    orders, of = np.unique(x.u * len(moments) + moment, return_inverse=True)
    whose = orders // len(moments)
    late = moments[orders % len(moments)] > first[whose]
    with_own = np.bincount(of, x.t > begun[pair], len(orders)) > 0
    periods, start = [], T - SPAN
    while start > first.min():
        now = (x.t >= start) & (x.t < start + SPAN)
        users = np.unique(x.u[now])
        periods.append((day(start), int(now.sum()), len(users), float((first[users] < start).mean()) if len(users) else 0., float((sold[x.i[now]] < start).mean()) if len(users) else 0.))
        start -= SPAN
    return {"lines": len(x.t), "orders": len(orders), "customers": len(x.users), "items": len(x.items), "from": day(first.min()), "several": float((np.bincount(whose) > 1).mean()),
            "again": float((np.bincount(pair[x.t > begun[pair]], minlength=len(pairs)) > 0).mean()), "own": float(with_own[late].mean()), "largest": np.bincount(x.u).max() / len(x.t), "periods": periods}


def teachers(export):
    """How many customers build.ranker_queries teaches the own items' weights by, those of the newest file with a purchase in the year before their first one in it, and how many of these bought an own item again in the file."""
    at, had, late = ss.split_at(export), defaultdict(list), defaultdict(list)
    for u, i, t in export:
        (had if t < at else late)[u].append((t, i))
    n = again_ = 0
    for u, theirs in late.items():
        begins = min(t for t, _ in theirs)
        own = {i for _, i in sorted(x for x in had.get(u, ()) if x[0] >= begins - fresh.DAY * ss.split.RETENTION_DAYS)[-build.HISTORY :]}
        n, again_ = n + bool(own), again_ + bool(own & {i for _, i in theirs})
    return n, again_


def cut(x, n, k, T):
    """The small shop k of n customers, drawn as D214's are: its orders, whether the split takes it, who teaches, and of the last 28 days the customers who came back and the orders that hold an item of theirs."""
    late = x.t >= T - ba.EXPORT
    users = np.unique(x.u[late])
    if n > len(users) / 2:
        return None
    mine = np.zeros(len(x.users), bool)
    mine[np.random.default_rng((n, k, 14)).choice(users, n, replace=False)] = True
    late &= mine[x.u]
    export = list(zip(x.u[late].tolist(), x.i[late].tolist(), x.t[late].tolist()))
    baskets = defaultdict(lambda: defaultdict(set))
    for u, i, t in export:
        baskets[u][t].add(i)
    back = own = 0
    for days in baskets.values():
        had = {i for t, items in days.items() if t < T - SPAN for i in items}
        last = sorted(t for t in days if t >= T - SPAN)
        back += bool(had and last)
        for t in last:
            own += bool(days[t] & had)
            had |= days[t]
    teach, again_ = teachers(export)
    return {"n": n, "orders": sum(map(len, baskets.values())), "items": len({i for _, i, _ in export}), "takes": ss.known_customers(export) >= build.GOLDEN_CASES, "teach": teach, "again": again_, "back": back, "own": own}


def fits(whole_, cuts):
    """What a set fails of the rule of D261, points 2 to 4."""
    _, _, _, back, known = whole_["periods"][0]
    taken = [ss.group_of(x["again"]) for x in cuts if x["takes"]]
    few, others = taken.count("1 to 9"), taken.count("0") + taken.count("10 to 49")
    own = sum(x["own"] for x in cuts if x["again"] < 10)
    return [f"{back:.1%} of the last customers had bought before"] * (back < .05) + [f"{known:.0%} of the last lines are on items that had sold before"] * (known < .5) + [f"{few} shops with 1 to 9"] * (few < 12) + [f"{others} with 0 or 10 to 49"] * (others < 12) + [f"{own} orders with an own item"] * (own < 100)


def rows_of(path):
    with gzip.open(path, "rt", newline="") as f:
        yield from csv.reader(f)


def look(work, out, jobs):
    names = [n for n in SETS if (work / "unread" / n / "lines.csv.gz").exists()]
    ids = {n: lines_of(rows_of(work / n / "lines.csv.gz"))[3:] for n in ("electronics", "cosmetics")}
    first, second, third, verdict = [], [], [], []
    for name in names:
        lines, read = lines_of(rows_of(work / "unread" / name / "lines.csv.gz")), json.loads((work / "unread" / name / "read.json").read_text())
        T = read["T"]
        assert lines.t.max() < T
        lines, today = by_day(lines)
        x = whole(lines, T)
        with ThreadPoolExecutor(jobs) as ex:
            cuts = [c for c in ex.map(lambda a: cut(lines, *a, T), [(n, k) for n in SIZES for k in range(OF)]) if c]
        shared = [f"{np.isin(mine, theirs[c]).mean():.0%}" for theirs in ids.values() for c, mine in enumerate((lines.users, lines.items))]
        first.append(f"| {name} | {x['from']} | {day(T)} | {x['lines']:,} | {read.get('without a customer or an item', 0):,} | {x['orders']:,} | {x['customers']:,} | {x['items']:,} | {x['lines'] / x['items']:.1f} | {x['orders'] / x['customers']:.2f} | {x['several']:.1%} | {x['again']:.1%} | {x['own']:.1%} | {today:.0%} | {x['largest']:.2%} | {' | '.join(shared)} |")
        second += [f"| {name} | {when} | {n:,} | {users:,} | {back:.1%} | {on:.0%} |" for when, n, users, back, on in reversed(x["periods"])]
        for n in SIZES:
            some = [c for c in cuts if c["n"] == n]
            if some:
                groups = Counter(ss.group_of(c["again"]) for c in some)
                third.append(f"| {name} | {n:,} | {len(some)} | {np.median([c['orders'] for c in some]):,.0f} | {np.median([c['orders'] / c['items'] for c in some]):.1f} | {sum(c['takes'] for c in some)} | {sum(c['takes'] and not c['again'] for c in some)} | {np.median([c['teach'] for c in some]):.0f} | " + " | ".join(f"{groups[ss.group_of(lo)]}" for lo, _ in ss.GROUPS) + f" | {np.mean([c['back'] for c in some]):.0f} | {np.mean([c['own'] for c in some]):.1f} |")
        fails = fits(x, cuts)
        verdict.append(f"- `{name}` " + ("**fits**" if not fails else "does not fit: " + "; ".join(fails)))
    sh.write(out, ["# The shape of unread orders, before the first judged day", "", f"`shape.py look` at {sh.head()}, by docs/DECISIONS.md, D261, which was pushed before the first download. No line at or after the first judged day is in it, no list was made, and nothing was judged.", "", *verdict, "", "## The whole sets", "",
                   "A line is a customer, an item and a moment, once, and all that a customer buys on one UTC day has the moment of the first of it (D262), but for the column of the lines that repeat an item, which is counted before that. Lines without a customer or an item are left out. The last four columns: which of its customers and items have an ID that `electronics` and `cosmetics` have too.", "",
                   "| set | from | first judged day | lines | without a customer | orders | customers | items | lines of an item | orders of a customer | customers with several orders | of a customer's items bought again | later orders with an own item | of the lines that repeat an item, on the same day | the largest customer's lines | customers in `electronics` | items | customers in `cosmetics` | items |", "|---|---|---|" + "---:|" * 16, *first, "",
                   "## Small shops", "", f"{OF} of each size at the first judged day, customers drawn with all of their orders. The columns from the eighth on: who teaches the own items' weights, at the median; the shops by how many of these bought an own item again; the customers of a shop who came back in the last 28 days, on the mean, and the orders in them that hold an item of theirs.", "",
                   "| set | customers | shops | orders | orders of an item | the split takes | of these with nobody who bought again | who teach | 0 | 1 to 9 | 10 to 49 | 50 or more | came back | with an own item |", "|---|" + "---:|" * 13, *third, "", "## Whether the IDs last", "", "Of each 28 days the share of customers who had bought before, and of lines on items that had sold before.", "", "| set | from | lines | customers | had bought before | lines on items sold before |", "|---|---|" + "---:|" * 4, *second, "", "## The downloads", "",
                   *(f"- `{n}`: " + ", ".join(f"{k} {v}" for k, v in json.loads((work / 'unread' / n / 'read.json').read_text()).items() if k not in ("T", "read", "kept", "without a customer or an item")) for n in names)])


# Lines of one order that have times of their own


SOON = (("a minute", 60_000), ("an hour", 3_600_000))


def repeats(x):
    """Of the lines x, each once: how many repeat an item that their customer had bought at an earlier time, and of these the shares that do so within each of SOON of the last time and on the same UTC day."""
    pair = x.u * len(x.items) + x.i
    order = np.lexsort((x.t, pair))
    same, gap = np.diff(pair[order]) == 0, np.diff(x.t[order])
    later = gap[same]
    return int(same.sum()), [float((later <= ms).mean()) for _, ms in SOON] + [float((np.diff(x.t[order] // fresh.DAY)[same] == 0).mean())]


def taught_by(x):
    """What the builder and the split make of the lines x: the customers who teach the own items' weights and how many of them bought one again, the shop's mean share of customers who buy an item again (build.bought_again), and the split's share of the newest file's rows that are bought again."""
    export = list(zip(x.u.tolist(), x.i.tolist(), x.t.tolist()))
    at = ss.split_at(export)
    rows = sorted((t, u, i) for u, i, t in export)
    share = np.exp(build.bought_again(export, {i: i + 1 for i in range(len(x.items))})[0])
    return *teachers(export), float(share), ss.split.bought_again(rows, [r for r in rows if r[0] >= at])


def orders(work, out):
    first, second = [], []
    for name in ("uci", "electronics", "cosmetics", "X5-0"):
        c = oa.case(name, work)
        x = lines_of(r for r in c.rows if c.starts[-1] - ba.EXPORT <= r[2] < c.starts[-1])
        n, soon = repeats(x)
        first.append(f"| {name} | {len(x.t):,} | {n:,} | {n / len(x.t):.1%} | " + " | ".join(f"{share:.2%}" for share in soon) + " |")
        for what, y in (("as it is", x), ("a day is one order", by_day(x)[0])):
            teach, again_, share, hint = taught_by(y)
            second.append(f"| {name} | {what} | {teach:,} | {again_:,} | {share:.2%} | {hint:.1%} |")
    sh.write(out, ["# Lines of one order with times of their own, at the shops that were read", "", f"`shape.py orders` at {sh.head()}, on what a bundle at the start of each shop's last period is made of. X5-0 is one customer in twenty of X5.", "",
                   "The builder and the gateway take a customer, an item and a time as one purchase. Where a file gives the lines of one order different seconds, an item that comes twice in the order counts as bought again.", "",
                   "| shop | lines | that repeat an item of their customer | of all | of these within a minute of the last time | within an hour | on the same day |", "|---|---:|---:|---:|---:|---:|---:|", *first, "",
                   "| shop | lines | customers who teach the own items' weights | who bought one again | the shop's repurchase share | the split's \"bought again\" |", "|---|---|---:|---:|---:|---:|", *second])


# Whether two shops of one vendor are one


HOUR = 3_600_000
SHIFTS, WEEKS = [h / 2 for h in range(-28, 29)], (-7, 7, 14)  # hours, and days


def shared(work, out):
    """The customers, the items and the purchases, a customer, an item and a time to the second, that `marketplace` before its first judged day has in common with each of the two. IDs may have been given anew for one of two files of one shop, so it compares the seconds too at which either sells anything: those of one shop would be the same. Their clocks may differ, so it moves them by SHIFTS too, and holds each to the same moved by whole weeks besides, which has the day's curve and the week's but no purchase in common."""
    def digits(x):
        return f"{min(n := list(map(len, x.tolist())))} to {max(n)}"
    ours = lines_of(rows_of(work / "unread/marketplace/lines.csv.gz"))
    seconds = np.unique(ours.t)

    def met(t, days, hours=0):
        """Of the moments t, moved so far, how many are moments of ours, of those that lie in ours' days."""
        t = t + int(days * fresh.DAY + hours * HOUR)
        t = t[(t >= seconds[0]) & (t <= seconds[-1])]
        return (seconds[np.searchsorted(seconds, t)] == t).mean()
    rows = [f"| marketplace | {day(ours.t.min())} to {day(ours.t.max())} | {len(ours.users):,} | {len(ours.items):,} | {digits(ours.users)} | {digits(ours.items)} | | | | | | |"]
    moved = []
    for name in ("cosmetics", "electronics"):
        x = lines_of(rows_of(work / name / "lines.csv.gz"))
        users, items = np.isin(x.users, ours.users), np.isin(x.items, ours.items)
        both = users[x.u] & items[x.i]
        theirs = {(u, i, t) for u, i, t in zip(x.users[x.u[both]].tolist(), x.items[x.i[both]].tolist(), x.t[both].tolist())}
        k = np.isin(ours.users, x.users)[ours.u] & np.isin(ours.items, x.items)[ours.i]
        same = sum(r in theirs for r in zip(ours.users[ours.u[k]].tolist(), ours.items[ours.i[k]].tolist(), ours.t[k].tolist()))
        moments = {(u, t) for u, t in zip(x.users[x.u[users[x.u]]].tolist(), x.t[users[x.u]].tolist())}
        k = np.isin(ours.users, x.users)[ours.u]
        at = sum(r in moments for r in set(zip(ours.users[ours.u[k]].tolist(), ours.t[k].tolist())))
        t = np.unique(x.t)
        rows.append(f"| {name} | {day(x.t.min())} to {day(x.t.max())} | {len(x.users):,} | {len(x.items):,} | {digits(x.users)} | {digits(x.items)} | {users.sum():,} | {items.sum():,} | {at:,} | {same:,} | {met(t, 0):.1%} | {min(chance := [met(t, by) for by in WEEKS]):.1%} to {max(chance):.1%} |")
        shares = np.array([[met(t, by, hours) for by in (0, *WEEKS)] for hours in SHIFTS])
        over = shares[:, 0] - shares[:, 1:].max(1)
        moved.append(f"| {name} | {shares[:, 0].min():.1%} to {shares[:, 0].max():.1%} | {SHIFTS[int(shares[:, 0].argmax())]:+g} | {over.max():+.1%} | {SHIFTS[int(over.argmax())]:+g} | {(over > 0).sum()} of {len(SHIFTS)} | {np.ptp(shares[:, 1:], 1).max():.1%} |")
    sh.write(out, ["# Whether `marketplace` is a shop that was read", "", f"`shape.py shared` at {sh.head()}. All three are of one vendor, [REES46](https://rees46.com). `marketplace`, which is [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store), before its first judged day, the other two before their validation cuts. IDs are compared as they are written.", "",
                   "| shop | from, to | customers | items | digits of a customer's ID | of an item's | its customers that `marketplace` has | its items that `marketplace` has | moments at which one customer buys in both | purchases that are in both | of its moments, those at which `marketplace` sells | the same moments moved by one week back, one on and two on |", "|---|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|", *rows, "",
                   "## With clocks that differ", "", f"The same moments moved by {SHIFTS[0]:g} to {SHIFTS[-1]:g} hours, half an hour at a time, each beside the same shift moved by one week back, one on and two on besides. Two files of one shop would meet at one shift in nearly all of their moments, far above the same shift in other weeks. A shift that stands above all three weeks by no more than these differ from one another says nothing: of {len(SHIFTS)} shifts about one in four does so by chance.", "",
                   "| shop | the share at which `marketplace` sells, over the shifts | highest at, hours | most above the highest of the three weeks | at, hours | shifts above all three weeks | the most that the three weeks differ at one shift |", "|---|---|---:|---:|---:|---:|---:|", *moved])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The shape of unread orders before the first judged day (D261).")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("fetch")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("names", nargs="*", metavar="NAME")
    s = sub.add_parser("look")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s.add_argument("--jobs", type=int, default=os.cpu_count())
    s = sub.add_parser("orders")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    s = sub.add_parser("shared")
    s.add_argument("work", type=pathlib.Path)
    s.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    if a.step == "fetch":
        for name in a.names or SETS:
            fetch(name, a.work.resolve())
    elif a.out.exists():
        sys.exit(f"{a.out} exists")
    elif a.step == "shared":
        shared(a.work.resolve(), a.out)
    elif a.step == "orders":
        orders(a.work.resolve(), a.out)
    else:
        look(a.work.resolve(), a.out, a.jobs)
