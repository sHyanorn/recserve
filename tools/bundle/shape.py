"""The shape of orders that nobody here has read, before the first day on which
lists are judged: whether shops cut from them have few customers who buy an item
again (docs/DECISIONS.md, D261).

usage: shape.py fetch WORK [NAME...]
       shape.py look WORK OUT [--jobs N]

NAME is one of SETS. fetch downloads a set and keeps of its lines the customer,
the item and the time, and none at or after the first judged day; `marketplace`
is read as a stream and is never on the disk. look counts what D261 names and
writes nothing else. It makes no list, fits no vector and judges nothing. WORK
is that of small_shops.py; the lines of `electronics` and `cosmetics` in it are
compared by their IDs. `megamarket` needs pyarrow: uv run --with pyarrow==22.0.0.
OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import bisect
import csv
import datetime
import io
import json
import os
import subprocess
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import shops
import short_histories as sh
import small_shops as ss

import numpy as np

SPAN = ba.SPAN
SIZES, OF = (200, 400, 800, 1600, 3200, 6400), 12  # customers of a small shop, and how many shops of each size
MONTHS = "https://data.rees46.com/datasets/marketplace/{}.csv.gz"
EVENTS = "event_time,event_type,product_id,category_id,category_code,brand,price,user_id,user_session"


def marketplace(at, keep):
    """The purchases of the months before the first judged day, one stream a month, whose first line must be EVENTS."""
    def month(name):
        out = at / f"{name}.csv"
        if not out.exists():
            pipe = f"""set -o pipefail; curl -fsS --retry 3 "$1" | tee >(sha256sum > "$2.sha256") | gzip -dc | awk -F, 'NR == 1 && $0 != "{EVENTS}" {{ print $0 > "/dev/stderr"; exit 1 }} $2 == "purchase" {{ print $8 "," $3 "," $1 }}' > "$2.new" """
            subprocess.run(["bash", "-c", pipe, "bash", MONTHS.format(name), str(out)], check=True)
            out.with_suffix(".csv.new").rename(out)
        return out
    for name in ("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan"):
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


def fetch(name, work):
    """Keeps the lines before the first judged day in lines.csv.gz, one for a customer, an item and a moment, and in read.json how many there were. A file's own end is the only thing that is taken from the judged days."""
    at, s = work / "unread" / name, SETS[name]
    if (at / "lines.csv.gz").exists():
        return
    at.mkdir(parents=True, exist_ok=True)
    if s.kaggle and not (at / "set.zip").exists():
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", at / "set.new", shops.KAGGLE + s.kaggle], check=True)
        (at / "set.new").rename(at / "set.zip")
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
    return str(np.datetime64(t, "ms").astype("datetime64[D]"))


def whole(rows, T):
    """What D261's points 1 to 3 name of the lines before T, and of each 28 days before it the share of customers who had bought before and of lines on items that had sold before."""
    moments, first_item, of_item = defaultdict(set), {}, defaultdict(set)
    for u, i, t in rows:
        moments[u].add(t)
        of_item[u, i].add(t)
        first_item[i] = min(t, first_item.get(i, t))
    first = {u: min(ts) for u, ts in moments.items()}
    lines = Counter(u for u, *_ in rows)
    periods, start = [], T - SPAN
    while start > min(first.values()):
        some = [r for r in rows if start <= r[2] < start + SPAN]
        users = {u for u, *_ in some}
        periods.append((day(start), len(some), len(users), sum(first[u] < start for u in users) / max(len(users), 1), sum(first_item[i] < start for _, i, _ in some) / max(len(some), 1)))
        start -= SPAN
    n, with_own, _ = ss.orders_again(rows)
    return {"lines": len(rows), "orders": sum(map(len, moments.values())), "customers": len(moments), "items": len(first_item), "from": day(min(first.values())), "several": sum(len(ts) > 1 for ts in moments.values()) / len(moments),
            "again": sum(len(ts) > 1 for ts in of_item.values()) / len(of_item), "own": with_own / max(n, 1), "largest": max(lines.values()) / len(rows), "periods": periods}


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


def cut(a):
    """The small shop k of n customers, drawn as D214's are: its orders, whether the split takes it, who teaches, and of the last 28 days the customers who came back and the orders that hold an item of theirs."""
    rows, n, k, T = a
    users = sorted({u for u, *_ in rows})
    if n > len(users) / 2:
        return None
    mine = set(np.random.default_rng((n, k, 14)).choice(users, n, replace=False).tolist())
    export = [r for r in rows if r[0] in mine and r[2] >= T - ba.EXPORT]
    baskets = defaultdict(lambda: defaultdict(set))
    for u, i, t in export:
        baskets[u][t].add(i)
    back = own = 0
    for days in baskets.values():
        had = {i for t, items in days.items() if t < T - SPAN for i in items}
        late = sorted(t for t in days if t >= T - SPAN)
        back += bool(had and late)
        for t in late:
            own += bool(days[t] & had)
            had |= days[t]
    teach, again_ = teachers(export)
    return {"n": n, "orders": sum(map(len, baskets.values())), "items": len({i for _, i, _ in export}), "takes": ss.known_customers(export) >= build.GOLDEN_CASES, "teach": teach, "again": again_, "back": back, "own": own}


ROWS = {}


def cut_of(a):
    name, n, k, T = a
    return cut((ROWS[name], n, k, T))


def fits(whole_, cuts):
    """What a set fails of the rule of D261, points 2 to 4."""
    _, _, _, back, known = whole_["periods"][0]
    taken = [ss.group_of(x["again"]) for x in cuts if x["takes"]]
    few, others = taken.count("1 to 9"), taken.count("0") + taken.count("10 to 49")
    own = sum(x["own"] for x in cuts if x["again"] < 10)
    return [f"{back:.1%} of the last customers had bought before"] * (back < .05) + [f"{known:.0%} of the last lines are on items that had sold before"] * (known < .5) + [f"{few} shops with 1 to 9"] * (few < 12) + [f"{others} with 0 or 10 to 49"] * (others < 12) + [f"{own} orders with an own item"] * (own < 100)


def look(work, out, jobs):
    names = [n for n in SETS if (work / "unread" / n / "lines.csv.gz").exists()]
    known = {n: again.kept_lines(work / n / "lines.csv.gz") for n in ("electronics", "cosmetics")}
    ids = {n: [{r[c] for r in rows} for c in (0, 1)] for n, rows in known.items()}
    first, second, third, verdict = [], [], [], []
    for name in names:
        rows, read = again.kept_lines(work / "unread" / name / "lines.csv.gz"), json.loads((work / "unread" / name / "read.json").read_text())
        T = read["T"]
        assert max(t for *_, t in rows) < T
        x = whole(rows, T)
        ROWS[name] = rows
        with ProcessPoolExecutor(jobs) as ex:  # the workers have the rows by the fork
            cuts = [c for c in ex.map(cut_of, [(name, n, k, T) for n in SIZES for k in range(OF)]) if c]
        shared = [f"{len(mine & theirs[c]) / len(mine):.0%}" for theirs in ids.values() for c, mine in enumerate(({r[0] for r in rows}, {r[1] for r in rows}))]
        first.append(f"| {name} | {x['from']} | {day(T)} | {x['lines']:,} | {read.get('without a customer or an item', 0):,} | {x['orders']:,} | {x['customers']:,} | {x['items']:,} | {x['lines'] / x['items']:.1f} | {x['orders'] / x['customers']:.2f} | {x['several']:.1%} | {x['again']:.1%} | {x['own']:.1%} | {x['largest']:.2%} | {' | '.join(shared)} |")
        second += [f"| {name} | {when} | {n:,} | {users:,} | {back:.1%} | {on:.0%} |" for when, n, users, back, on in reversed(x["periods"])]
        for n in SIZES:
            some = [c for c in cuts if c["n"] == n]
            if some:
                groups = Counter(ss.group_of(c["again"]) for c in some)
                third.append(f"| {name} | {n:,} | {len(some)} | {np.median([c['orders'] for c in some]):,.0f} | {np.median([c['orders'] / c['items'] for c in some]):.1f} | {sum(c['takes'] for c in some)} | {np.median([c['teach'] for c in some]):.0f} | " + " | ".join(f"{groups[ss.group_of(lo)]}" for lo, _ in ss.GROUPS) + f" | {np.mean([c['back'] for c in some]):.0f} | {np.mean([c['own'] for c in some]):.1f} |")
        fails = fits(x, cuts)
        verdict.append(f"- `{name}` " + ("**fits**" if not fails else "does not fit: " + "; ".join(fails)))
    sh.write(out, ["# The shape of unread orders, before the first judged day", "", f"`shape.py look` at {sh.head()}, by docs/DECISIONS.md, D261, which was pushed before the first download. No line at or after the first judged day is in it, no list was made, and nothing was judged.", "", *verdict, "", "## The whole sets", "",
                   "A line is a customer, an item and a moment, once. Lines without a customer or an item are left out. The last four columns: which of its customers and items have an ID that `electronics` and `cosmetics` have too.", "",
                   "| set | from | first judged day | lines | without a customer | orders | customers | items | lines of an item | orders of a customer | customers with several orders | of a customer's items bought again | later orders with an own item | the largest customer's lines | customers in `electronics` | items | customers in `cosmetics` | items |", "|---|---|---|" + "---:|" * 15, *first, "",
                   "## Small shops", "", f"{OF} of each size at the first judged day, customers drawn with all of their orders. The columns from the seventh on: who teaches the own items' weights, at the median; the shops by how many of these bought an own item again; the customers of a shop who came back in the last 28 days, on the mean, and the orders in them that hold an item of theirs.", "",
                   "| set | customers | shops | orders | orders of an item | the split takes | who teach | 0 | 1 to 9 | 10 to 49 | 50 or more | came back | with an own item |", "|---|" + "---:|" * 12, *third, "", "## Whether the IDs last", "", "Of each 28 days the share of customers who had bought before, and of lines on items that had sold before.", "", "| set | from | lines | customers | had bought before | lines on items sold before |", "|---|---|" + "---:|" * 4, *second, "", "## The downloads", "",
                   *(f"- `{n}`: " + ", ".join(f"{k} {v}" for k, v in json.loads((work / 'unread' / n / 'read.json').read_text()).items() if k not in ("T", "read", "kept", "without a customer or an item")) for n in names)])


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
    a = p.parse_args()
    if a.step == "fetch":
        for name in a.names or SETS:
            fetch(name, a.work.resolve())
    elif a.out.exists():
        sys.exit(f"{a.out} exists")
    else:
        look(a.work.resolve(), a.out, a.jobs)
