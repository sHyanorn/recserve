"""What a visitor who has no order yet goes on to buy, and what the products
that they looked at before say of it (docs/DECISIONS.md, D370).

usage: visits.py fetch WORK [SET...]
       visits.py ceiling WORK OUT

SET is one of SETS. fetch downloads a set into WORK and keeps of each event the
time, the visitor, the product, whether it is a view, an addition to the basket
or a purchase, and the products' categories with their times. It needs pyarrow: uv run --with
pyarrow==22.0.0. ceiling counts how many orders are of visitors without an
earlier one, and what they had looked at before. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import datetime
import gzip
import itertools
import json
import multiprocessing
import os
import shutil
import subprocess
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import own
import shape
import shops
import short_histories as sh

import numpy as np

VIEW, CART, BUY = 0, 1, 2
DAY = 86_400  # times are in seconds here
GAP = 1_800  # without an event ends a visit
CHOSEN = HERE / "../../bench-results/visits/chosen.json"
K = 10  # products shown
VISITORS, PAGES, RESAMPLES, SEED = 20_000, 5, 10_000, 42


def tables(file, columns, types):
    """The columns of a CSV as numpy arrays, some rows at a time."""
    import pyarrow.csv as pc

    options = pc.ConvertOptions(include_columns=columns, column_types=types)
    with pc.open_csv(file, pc.ReadOptions(block_size=1 << 26), convert_options=options) as reader:
        for batch in reader:
            yield [batch[c] for c in columns]


def numbers(column):
    return column.fill_null(-1).to_numpy(zero_copy_only=False).astype(np.int64)


def kinds(column, names):
    """0, 1 and 2 for the names of a view, an addition and a purchase, and -1 for any other."""
    import pyarrow as pa
    import pyarrow.compute as pc

    return pc.fill_null(pc.index_in(column, pa.array(names)), -1).to_numpy(zero_copy_only=False).astype(np.int8)


def rees46(file):
    import pyarrow as pa

    for t, k, i, c, u in tables(file, ["event_time", "event_type", "product_id", "category_id", "user_id"],
                                {"event_time": pa.string(), "event_type": pa.string(), "product_id": pa.int64(), "category_id": pa.int64(), "user_id": pa.int64()}):
        when = np.array(t.to_numpy(zero_copy_only=False), dtype="U19").astype("datetime64[s]").astype(np.int64)
        yield when, numbers(u), numbers(i), kinds(k, ["view", "cart", "purchase"]), numbers(c)


def zipped(at):
    with zipfile.ZipFile(at / "set.zip") as z:
        for name in z.namelist():
            with z.open(name) as f:
                yield from rees46(f)


def marketplace(at):
    for month in ("2019-Oct", "2019-Nov", "2019-Dec", "2020-Jan", "2020-Feb", "2020-Mar", "2020-Apr"):
        file = at / f"{month}.csv.gz"
        subprocess.run(["curl", "-fsS", "--retry", "9", "--retry-all-errors", "-C", "-", "-o", file, shape.MONTHS.format(month)], check=True)
        with gzip.open(file) as f:
            yield from rees46(f)
        file.unlink()


def retailrocket(at):
    """The files of properties name a product's category at a time of their own. These rows are no events."""
    import pyarrow as pa
    import pyarrow.compute as pc

    with zipfile.ZipFile(at / "set.zip") as z:
        for name in ("item_properties_part1.csv", "item_properties_part2.csv"):
            with z.open(name) as f:
                for t, i, p, v in tables(f, ["timestamp", "itemid", "property", "value"], {"timestamp": pa.int64(), "itemid": pa.int64(), "property": pa.string(), "value": pa.string()}):
                    some = pc.equal(p, "categoryid")
                    none = np.full(pc.sum(some).as_py() or 0, -1)
                    yield numbers(t.filter(some)) // 1000, none, numbers(i.filter(some)), none, numbers(v.filter(some).cast(pa.int64()))
        with z.open("events.csv") as f:
            for t, u, k, i in tables(f, ["timestamp", "visitorid", "event", "itemid"], {"timestamp": pa.int64(), "visitorid": pa.int64(), "event": pa.string(), "itemid": pa.int64()}):
                yield numbers(t) // 1000, numbers(u), numbers(i), kinds(k, ["view", "addtocart", "transaction"]), np.full(len(t), -1)


def megamarket(at):
    import pyarrow.parquet as pq

    if not (at / "megamarket.parquet").exists():
        with zipfile.ZipFile(at / "set.zip") as z:
            z.extract("megamarket.parquet", at)
    kind = np.array([BUY, -1, VIEW, CART], np.int8)  # order, favourite, view, basket
    for batch in pq.ParquetFile(at / "megamarket.parquet").iter_batches(1 << 22, columns=["user_id", "item_id", "datetime", "event", "category_id"]):
        yield batch["datetime"].cast("timestamp[ms]").cast("int64").to_numpy(zero_copy_only=False) // 1000, numbers(batch["user_id"]), numbers(batch["item_id"]), kind[numbers(batch["event"])], numbers(batch["category_id"])


def otto(at):
    """Its products have no category. A session is what one browser did in the four weeks of the first file or in the week of the second."""
    import pyarrow.json as pj

    kind = ["clicks", "carts", "orders"]
    with zipfile.ZipFile(at / "set.zip") as z:
        for after, name in enumerate(("otto-recsys-train.jsonl", "otto-recsys-test.jsonl")):
            with z.open(name) as f, pj.open_json(f, pj.ReadOptions(block_size=1 << 26)) as reader:
                for batch in reader:
                    lists, events = batch["events"], batch["events"].flatten()
                    sizes = np.diff(lists.offsets.to_numpy())
                    u = np.repeat(numbers(batch["session"]), sizes) + (after << 40)
                    t, i, k = (events.field(n) for n in ("ts", "aid", "type"))
                    yield numbers(t) // 1000, u, numbers(i), kinds(k, kind), np.full(len(u), -1)


class Set(NamedTuple):
    kaggle: str | None
    events: Callable  # yields arrays of times in s, visitors, products, kinds and categories
    part: int = 1  # one visitor in so many is taken, with all that they did


SETS = {
    "cosmetics": Set("mkechinov/ecommerce-events-history-in-cosmetics-shop", zipped),
    "events": Set("mkechinov/ecommerce-events-history-in-electronics-store", zipped),
    "retailrocket": Set("retailrocket/ecommerce-dataset", retailrocket),
    "marketplace": Set(None, marketplace, 8),
    "megamarket": Set("alexxl/megamarket", megamarket, 8),
    "otto": Set("otto/recsys-dataset", otto, 8),
}
COLUMNS = {"t": np.int32, "u": np.int32, "i": np.int32, "k": np.int8}


def fetch(work, name):
    """The set's events in time order, as t, u, i and k of numbers from 0 on, and as c each product's categories: the product, since when and which, one after another, the first of each product -1 for none."""
    at = work / name
    shape.download(at, SETS[name])
    parts, users, items, named = [], np.empty(0, np.int64), np.empty(0, np.int64), []
    for n, (t, u, i, k, c) in enumerate(SETS[name].events(at)):
        dated = t > 365 * DAY  # some REES46 rows are of 1970, whose time was lost
        named.append(changes(*(x[dated & (i >= 0) & (c >= 0)] for x in (i, t, c))))
        good = dated & (k >= 0) & (u >= 0) & (i >= 0)
        t, u, i, k = t[good], u[good], i[good], k[good]
        users, items = np.union1d(users, u), np.union1d(items, i)
        parts.append(at / f"part-{n}.npz")
        np.savez(parts[-1], t=t, u=u, i=i, k=k)
    size = [len(np.load(p)["t"]) for p in parts]
    out, start = {c: np.lib.format.open_memmap(at / f"{c}.new.npy", "w+", d, (sum(size),)) for c, d in COLUMNS.items()}, 0
    for p, n in zip(parts, size):
        with np.load(p) as f:
            out["t"][start : start + n], out["k"][start : start + n] = f["t"], f["k"]
            out["u"][start : start + n], out["i"][start : start + n] = np.searchsorted(users, f["u"]), np.searchsorted(items, f["i"])
        start += n
        p.unlink()
    order = np.argsort(out["t"], kind="stable") if np.any(np.diff(out["t"]) < 0) else slice(None)
    for c in COLUMNS:
        np.save(at / f"{c}.npy", out[c][order])
        (at / f"{c}.new.npy").unlink()
    i, t, c = np.concatenate(named, axis=1)
    here = np.isin(i, items)
    i, t, c = np.searchsorted(items, i[here]), t[here], np.unique(c[here], return_inverse=True)[1]
    none = np.arange(len(items)), np.zeros(len(items), int), np.full(len(items), -1)
    np.save(at / "c.npy", changes(*np.concatenate([none, (i, t, c)], axis=1)))
    print(name, sum(size), "events", len(users), "visitors", len(items), "products", flush=True)


def changes(i, t, c):
    """Of rows that name a product's category at a time those that change it, by product and time."""
    order = np.lexsort((t, i))
    i, t, c = i[order], t[order], c[order]
    return np.stack([i, t, c])[:, np.r_[True, (i[1:] != i[:-1]) | (c[1:] != c[:-1])][: len(i)]]


class Events(NamedTuple):
    """A set's events in time order, and the category of each product."""

    t: np.ndarray
    u: np.ndarray
    i: np.ndarray
    k: np.ndarray
    c: np.ndarray


def load(work, name, begin, end):
    """The events before end of the set's part of the visitors, and each product's latest category before begin, when the build is made."""
    e = Events(*(np.load(work / name / f"{c}.npy", mmap_mode="r") for c in Events._fields))
    n, (i, t, c) = int(np.searchsorted(e.t, end)), e.c
    of = np.full(int(i[-1]) + 1, -1)
    of[i[t < begin]] = c[t < begin]  # of several the last is kept
    some = slice(None) if SETS[name].part == 1 else np.flatnonzero(e.u[:n] % SETS[name].part == 0)
    return Events(*(x[:n][some] for x in e[:4]), of)


def periods(work, name):
    """The first moments of the period that chooses and of the last one, and the end, whole UTC days of the file."""
    t = np.load(work / name / "t.npy", mmap_mode="r")
    days = 7 if name == "otto" else 28  # OTTO's file has five weeks
    end = (int(t[-1]) // DAY + 1) * DAY
    return end - 2 * days * DAY, end - days * DAY, end


def first_orders(e):
    """The moment of each visitor's first purchase, the largest int32 for those without one."""
    first, buys = np.full(int(e.u.max()) + 1, np.iinfo(np.int32).max, np.int32), np.flatnonzero(e.k == BUY)
    who, at = np.unique(e.u[buys], return_index=True)
    first[who] = e.t[buys[at]]
    return first


def visits(u, t):
    """The number of each event's visit, of events in the order of visitor and time."""
    return np.cumsum(np.r_[True, (u[1:] != u[:-1]) | (np.diff(t) > GAP)])


def ceiling_of(e, begin):
    """What the first orders from begin on are, and what was looked at before them."""
    first, DONE = first_orders(e), np.iinfo(np.int32).max
    buys = np.flatnonzero((e.k == BUY) & (e.t >= begin))
    orders = np.unique(np.stack([e.u[buys], e.t[buys] // DAY]), axis=1)  # a visitor's day
    new = (first >= begin) & (first < DONE)
    lines = np.unique(np.stack([e.u[buys], e.i[buys], e.t[buys] // DAY]), axis=1)
    is_first = lambda who, day: new[who] & (day == first[who] // DAY)
    out = {"days before": (begin - int(e.t[0])) // DAY, "orders": orders.shape[1], "first": is_first(*orders).mean(), "lines first": is_first(lines[0], lines[2]).mean()}

    some = np.flatnonzero(new[e.u])
    some = some[np.argsort(e.u[some], kind="stable")]
    u, i, t, k = e.u[some], e.i[some], e.t[some], e.k[some]
    visit, at = visits(u, t), np.arange(len(u))
    who, start = np.unique(u, return_index=True)
    end = np.r_[start[1:], len(u)]
    buying = {int(w): int(at[a:b][(k[a:b] == BUY)][0]) for w, a, b in zip(who, start, end)}
    seen, kinds, open_, more = [], np.zeros(3), [], []
    for w, a, b in zip(who.tolist(), start.tolist(), end.tolist()):
        x = buying[w]
        before = {}
        for n in range(a, x):
            before.setdefault(int(i[n]), n)
        bought = set(i[x:b][(k[x:b] == BUY) & (t[x:b] // DAY == t[x] // DAY)].tolist())
        inside = {int(p) for p in i[a:x][visit[a:x] == visit[x]]}
        seen.append(len(inside))
        for p in bought:
            kinds[0 if p in inside else 1 if p in before else 2] += 1
        last = max(before.get(p, b) for p in bought)
        pages, had = [], set()
        for n in range(a, x):  # each product's first page in a visit is a moment
            if k[n] == VIEW and t[n] >= t[x] - 7 * DAY and (visit[n], i[n]) not in had:
                had.add((visit[n], i[n]))
                pages.append(last > n)
        if pages:
            open_.append(np.mean(pages))
        more.append(len(bought))
    seen = np.array(seen)
    return out | {"buyers": len(who), "bought": np.mean(more), "median": np.median(seen), "none": (seen == 0).mean(), "one": (seen == 1).mean(), "two": ((seen > 1) & (seen < 5)).mean(), "five": (seen >= 5).mean(),
                  "inside": kinds[0] / kinds.sum(), "earlier": kinds[1] / kinds.sum(), "never": kinds[2] / kinds.sum(), "asked": len(open_) / len(who), "open": np.mean(open_)}


def by_visitor(work, name, period):
    """The mean over each visitor's pages: right products by way and count, and of the line `last`."""
    with np.load(work / name / f"counted-{period}.npz") as f:
        _, at, size = np.unique(f["u"], return_inverse=True, return_counts=True)
        mean = lambda x: np.stack([np.bincount(at, c) for c in x.reshape(len(at), -1).T.astype(float)], 1).reshape(len(size), *x.shape[1:]) / size.reshape(-1, *[1] * (x.ndim - 1))
        return mean(f["got"]), mean(f["last"]), len(at)


def draws(x):
    """The means of x over RESAMPLES draws of its rows with replacement."""
    rng, n = np.random.default_rng(SEED), len(x)
    return np.concatenate([rng.multinomial(n, np.full(n, 1 / n), 100) @ x / n for _ in range(RESAMPLES // 100)])


def over(x, base):
    """How much more x has than base, with the 95% interval of the draws, each over its own base."""
    low, high = np.percentile(x[1:] / base[1:] - 1, [2.5, 97.5])
    return x[0] / base[0] - 1, low, high


def said(change):
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(*change)


def named(way):
    match way:
        case "sellers",:
            return "best sellers of 14 days"
        case "category",:
            return "best sellers of the page's category"
        case "similar",:
            return "`/v1/similar` of the page's product"
        case "history",:
            return "the visit as the history"
        case "mixed", last, weight:
            return f"mixed: last {last}, a category's place counts {weight}"
        case "orders", last, by:
            return f"orders: last {last}, by {by}"
        case "views", last, by, pair, days:
            return f"views: last {last}, by {by}, {'looked at together' if pair == 'seen' else 'looked at, then bought'}, {f'{days} days' if days else 'all days'}"
        case "visits", m, k, weight:
            return f"visits: newest {m}, nearest {k}, a bought product counts {weight}"


def choose(work, out):
    """The setting of each family with the highest geometric mean over the sets of right new products, or the first of those within 1% of it."""
    names = [name for name in SETS if (work / name / "counted-0.npz").exists()]
    got = np.array([by_visitor(work, name, 0)[0][:, :, 0].mean(0) for name in names])
    mean, chosen = np.exp(np.log(got).mean(0)), {}
    for family, ways in FAMILIES.items():
        of = [WAYS.index(w) for w in ways]
        chosen[family] = next(WAYS[n] for n in of if mean[n] >= 0.99 * mean[of].max())
    CHOSEN.write_text(json.dumps(chosen) + "\n")
    rows = [f"| {'**' + named(w) + '**' if w in chosen.values() else named(w)} | " + " | ".join(f"{100 * x / K:.3f}" for x in got[:, n]) + f" | {100 * mean[n] / K:.3f} |" for n, w in enumerate(WAYS)]
    sh.write(out, ["# What a visitor without an order is shown: the choice", "", f"`visits.py choose` at {sh.head()}, by the rule of docs/DECISIONS.md, D371, on the 28 days before the last 28, at `otto` the week before the last. Of 100 products shown, those that the visitor buys within seven days and had not looked at before; the last column is the geometric mean. In bold what is chosen. The mixed ways were added after the first look at the last period (D372), and one is chosen here by the same rule.", "",
                   "| way | " + " | ".join(names) + " | mean |", "|---|" + "---:|" * (len(names) + 1), *rows])


def last(work, out):
    """The chosen settings beside what the gateway gives today, at the last period."""
    chosen = {family: tuple(way) for family, way in json.loads(CHOSEN.read_text()).items()}
    ways, tables = [*TODAY, ("history",), *chosen.values()], ([], [], [], [])
    names = [name for name in SETS if (work / name / "counted-1.npz").exists()]
    mix = ways.index(chosen["mixed"])
    for name in names:
        x, seen, asked = by_visitor(work, name, 1)
        drawn = np.concatenate([x.mean(0)[None], draws(x.reshape(len(x), -1)).reshape(RESAMPLES, *x.shape[1:])])
        new, four, later = drawn[:, :, 0], drawn[:, :, 1], drawn[:, :, 4]
        today = int(new[0, : len(TODAY)].argmax())
        orders = max((ways.index(("history",)), ways.index(chosen["orders"])), key=lambda n: new[0, n])
        for n, way in enumerate(ways):
            tables[0].append(f"| {name} | {named(way)}{' (today)' if n == today else ''} | {100 * new[0, n] / K:.3f} | {'' if n == today else said(over(new[:, n], new[:, today]))} | {'' if n == mix else said(over(new[:, n], new[:, mix]))} | {said(over(new[:, n], new[:, orders])) if way in (chosen['views'], chosen['visits']) else ''} | {100 * four[0, n] / 4:.3f} | {'' if n == mix else said(over(four[:, n], four[:, mix]))} | {x[:, n, 3].mean():.1f} |")
            tables[2].append(f"| {name} | {named(way)} | {100 * later[0, n] / K:.3f} | {'' if n == today else said(over(later[:, n], later[:, today]))} | {'' if n == mix else said(over(later[:, n], later[:, mix]))} |")
        with np.load(work / name / "counted-1.npz") as f:
            bought = f["last"][:, 4].sum() / f["last"][:, 1].sum()
        tables[1].append(f"| {name} | {len(x):,} | {asked:,} | {seen[:, 1].mean():.2f} | {bought:.1%} | {seen[:, 2].mean():.2f} | {100 * seen[:, 0].mean() / K:.2f} | {seen[:, 3].mean():.0%} | " + " | ".join(f"{100 * x[:, n, 2].mean() / K:.3f}" for n in range(len(ways))) + " |")
        tables[3].extend(wide(work, name))
    sh.write(out, ["# What a visitor without an order is shown: the last period", "", f"`visits.py last` at {sh.head()}, by the rule of docs/DECISIONS.md, D371, with the settings of [the choice](choice.md), on the last 28 days, at `otto` the last week. 95% intervals over {RESAMPLES:,} draws of the visitors, each draw over its own base. A category is the product's latest before the period. `otto` names none, so its best sellers of a category are those of the shop.", "",
                   "## Products not looked at before", "", "Of 100 products shown, those that the visitor buys within seven days and had not looked at before. Today is the best of the gateway's three answers at the set, and orders the better of the two ways that take nothing but orders. **The mix was added after the first look at this period:** the rows from orders and the best sellers of the category of the last products looked at, joined. Nothing of it needs views in the build.", "",
                   "| set | way | right of 100 | over today | over the mix | over orders | right of 100, the first four | over the mix | places of ten that the way fills |", "|---|---|---:|---|---|---|---:|---|---:|", *tables[0], "",
                   "## Products looked at before", "", "What the visitor buys within seven days, and how much of what they had looked at a shelf shows. The ways leave out the products of this visit, so they can show one of an earlier visit alone. The last ones looked at are a list of the ten that this visit looked at last before the page's own, and it is empty on the first page of a visit. A place of the ten that stays empty counts as wrong.", "",
                   "| set | visitors | pages | bought, not looked at | of these, bought before by anybody | bought, looked at | right of 100 places by the last ones looked at | pages where they are none | " + " | ".join(named(w) for w in ways) + " |", "|---|" + "---:|" * (7 + len(ways)), *tables[1], "",
                   "## Without the product that the visitor comes to next", "", "Added after the first look. The first table's count without the next other product that this visit looks at, puts into the basket or buys, which the visitor finds without the shelf.", "",
                   "| set | way | right of 100 | over today | over the mix |", "|---|---|---:|---|---|", *tables[2], "",
                   "## Large categories", "", "Added after the first look. Both periods together, by how many of the products that anybody had bought are in the category of the page's product.", "",
                   "| set | products of the category, of all bought | pages | products to find that are in it | places | right of 100 by the best sellers of 14 days | by those of the page's category | over those of 14 days |", "|---|---|---:|---:|---:|---:|---:|---|", *tables[3]])


def wide(work, name):
    """The best sellers of the page's category and of the shop at pages of small and of large categories, a visitor by the mean over their pages of the kind."""
    files = [np.load(work / name / f"counted-{n}.npz") for n in (0, 1)]
    held, got, last = (np.concatenate(x) for x in zip(*((f["held"], f["got"][:, :2], f["last"]) for f in files)))
    u = np.concatenate([f["u"] + (n << 40) for n, f in enumerate(files)])  # nobody's first order is in both
    for called, some in ("under 1%", (held > 0) & (held < 0.01)), ("1% or more", held >= 0.01):
        if some.any():
            at = np.unique(u[some], return_inverse=True)[1]
            for column, places in (0, K), (1, 4):
                x = np.stack([np.bincount(at, c) for c in got[some, :, column].T], 1) / np.bincount(at)[:, None] / places
                both = np.concatenate([x.mean(0)[None], draws(x)])
                yield f"| {name} | {called} | {some.sum():,} | {last[some, 5].sum() / last[some, 1].sum():.0%} | {places} | {100 * both[0, 0]:.3f} | {100 * both[0, 1]:.3f} | {said(over(both[:, 1], both[:, 0]))} |"


def known(e, begin, end):
    """Of the products to find at the pages, those that anybody bought before the period, those that anybody looked at, and those of a category that the visit looked at."""
    before, asked = e.t < begin, pages(e, begin, end)
    bought, looked = np.zeros((2, len(e.c)), bool)
    bought[e.i[before & (e.k == BUY)]], looked[e.i[before]] = True, True
    new = [i for p in asked for i in p.new]
    return {"known": bought[new].mean(), "viewed": looked[new].mean(), "alike": np.mean([e.c[i] >= 0 and e.c[i] in e.c[p.looked] for p in asked for i in p.new])}


def ceiling(work, out):
    got = {}
    for name in SETS:
        if (work / name / "c.npy").exists():
            begin, end, _ = periods(work, name)
            e = load(work, name, begin, end)
            got[name] = ceiling_of(e, begin) | known(e, begin, end)
    day = lambda s: datetime.datetime.fromtimestamp(s, datetime.UTC).date()
    table = lambda head, row: ["| set | " + " | ".join(head) + " |", "|---|" + "---:|" * len(head), *(f"| {n} | " + " | ".join(row(n, x)) + " |" for n, x in got.items()), ""]
    sh.write(out, ["# What a visitor without an order looks at before the first one", "", f"`visits.py ceiling` at {sh.head()}. Counted are the orders of the period that chooses, the 28 days before the last 28 of the file, at `otto` the week before the last. The last period is not read. An order is all that a visitor buys on one UTC day, and the first one is the first in the file: a customer from before the file begins counts as new here, so the shares of first orders are too high. A visit ends after 30 minutes without an event. Of `marketplace`, `megamarket` and `otto` one visitor in eight is taken, with all that they did.", "",
                   "## How many orders are first orders", "",
                   *table(["period", "days of the file before it", "orders", "first orders", "products in first orders, of all bought"],
                          lambda n, x: [f"{day(periods(work, n)[0])} to {day(periods(work, n)[1] - 1)}", f"{x['days before']}", f"{x['orders']:,}", f"{x['first']:.1%}", f"{x['lines first']:.1%}"]),
                   "## What was looked at in the visit before the first order", "", "Products viewed or put into the basket in the visit of the first order, up to its first purchase, each once. The bought ones are among them.", "",
                   *table(["visitors", "products bought", "looked at, median", "none", "1", "2 to 4", "5 or more"],
                          lambda n, x: [f"{x['buyers']:,}", f"{x['bought']:.2f}", f"{x['median']:.0f}", *(f"{x[c]:.1%}" for c in ("none", "one", "two", "five"))]),
                   "## What of it could still be found", "", "Of the products in first orders, those looked at in the same visit before, those looked at in an earlier visit alone, and those never. A page is a product's page opened for the first time in a visit, in the seven days before the first order. The last column is the ceiling: the share of these pages, the mean over the visitors who opened one, at which a product of the order had not been looked at yet.", "",
                   *table(["looked at in the visit", "in an earlier visit alone", "never", "visitors who opened a page", "pages with a product to find"],
                          lambda n, x: [f"{x[c]:.1%}" for c in ("inside", "earlier", "never", "asked", "open")]),
                   "## Who knows the products to find", "", "Of the products to find at these pages, up to five pages of a visitor: those that anybody had bought before the period, which is all that a build from orders can show, those that anybody had looked at, and those of a category that the visit had looked at. `otto` names no categories.", "",
                   *table(["bought before by anybody", "looked at before by anybody", "of a category looked at"], lambda n, x: [f"{x[c]:.1%}" for c in ("known", "viewed", "alike")])][:-1])


class Page(NamedTuple):
    """A product's page that a visitor without an order opens, and what they buy in the seven days after it."""

    u: int
    t: int
    looked: list  # the products looked at in this visit, each once, by the last time, so that the page's own is the last
    new: set  # of those bought, the ones not looked at before
    seen: set  # and the others
    then: int | None  # the next other product that this visit looks at or buys


def pages(e, begin, end):
    """Of up to VISITORS visitors, drawn by lot, whose first order lies in the period, up to PAGES pages each that they opened in the period and in the seven days before the order, drawn by lot."""
    first, rng = first_orders(e), np.random.default_rng(SEED)
    who = np.flatnonzero((first >= begin) & (first < end))
    who = np.sort(rng.permutation(who)[:VISITORS])
    asked = np.zeros(len(first), bool)
    asked[who] = True
    some = np.flatnonzero(asked[e.u])
    some = some[np.argsort(e.u[some], kind="stable")]
    u, t, i, k = (x[some].tolist() for x in (e.u, e.t, e.i, e.k))
    visit = visits(*(x[some] for x in (e.u, e.t))).tolist()
    out = []
    for a, b in itertools.pairwise(np.r_[np.unique(u, return_index=True)[1], len(u)].tolist()):
        buys, mine, before, looked = [n for n in range(a, b) if k[n] == BUY], [], set(), {}
        for n in range(a, buys[0]):
            if n > a and visit[n] != visit[n - 1]:
                looked = {}
            opened = k[n] == VIEW and i[n] not in looked
            looked.pop(i[n], None)
            looked[i[n]] = None
            before.add(i[n])
            if opened and t[n] >= begin and t[n] >= t[buys[0]] - 7 * DAY:
                bought = {i[m] for m in buys if t[m] <= t[n] + 7 * DAY}
                then = next((i[m] for m in itertools.takewhile(lambda m: visit[m] == visit[n], range(n + 1, b)) if i[m] != i[n]), None)
                mine.append(Page(u[n], t[n], list(looked), bought - before, bought & before, then))
        out += [mine[n] for n in sorted(rng.permutation(len(mine))[:PAGES])]
    return sorted(out, key=lambda p: p.t)


class Sellers:
    """The products by the customers who bought them in the 14 days before a moment, as the gateway counts them (D107), then the others by all who bought them before the period; equals by their number. A product first bought in the period is in no bundle, so it is in no list."""

    def __init__(self, e, begin):
        known = np.zeros(len(e.c), bool)
        known[e.i[(e.k == BUY) & (e.t < begin)]] = True
        buys = np.flatnonzero((e.k == BUY) & known[e.i])
        self.t, self.u, self.i = (x[buys].tolist() for x in (e.t, e.u, e.i))
        self.items = np.unique(e.i[buys])
        self.at = {i: n for n, i in enumerate(self.items.tolist())}
        self.count, self.held, self.next, self.oldest = np.zeros(len(self.items)), Counter(), 0, 0
        pairs = np.unique(np.stack([e.i[buys], e.u[buys]])[:, e.t[buys] < begin], axis=1)[0]
        self.ever = np.bincount(np.searchsorted(self.items, pairs), minlength=len(self.items))
        self.all, self.most = np.arange(len(self.items)), int(self.ever.max())
        self.of = defaultdict(list)
        for n, c in enumerate(e.c[self.items].tolist()):
            self.of[c].append(n)
        self.of = {c: np.array(v) for c, v in self.of.items()}

    def move(self, t):
        """To the moment t: a purchase counts from its second's end on, for 14 days."""
        while self.next < len(self.t) and self.t[self.next] < t:
            self.add(self.next, 1)
            self.next += 1
        while self.oldest < self.next and self.t[self.oldest] < t - 14 * DAY:
            self.add(self.oldest, -1)
            self.oldest += 1

    def add(self, n, d):
        pair = self.u[n], self.i[n]
        self.held[pair] += d
        if self.held[pair] == (d > 0):  # the first in, or the last out
            self.count[self.at[self.i[n]]] += d
        if not self.held[pair]:
            del self.held[pair]

    def best(self, without, of=None):
        """The K first, of a category if one is named, but those without. One of a category that nobody ever bought is left out."""
        if of is not None and of not in self.of:
            return []
        some = self.all if of is None else self.of[of]
        sold, ever, n = self.count[some], self.ever[some], min(K + len(without), len(some))
        order = np.where(sold > 0, sold + self.most, ever) * len(self.items) - some  # no two alike
        top = np.argpartition(-order, n - 1)[:n]
        top = top[np.argsort(-order[top])]
        return [i for i in self.items[some[top[sold[top] + ever[top] > 0]]].tolist() if i not in without][:K]


def partners(a, b, n, wanted):
    """Of pairs of products (a, b), those with a wanted: each a's TOP most frequent b as {a: (products, counts)}, ties to the lower number."""
    kept = wanted[a] & (a != b)
    pairs, count = np.unique(a[kept].astype(np.int64) * n + b[kept], return_counts=True)
    a, b = np.divmod(pairs, n)
    order = np.lexsort((-count, a))  # stable
    a, b, count = a[order], b[order], count[order]
    who, start = np.unique(a, return_index=True)
    return {w: (b[x : min(x + build.COOC_TOP, y)], count[x : min(x + build.COOC_TOP, y)]) for w, x, y in zip(who.tolist(), start.tolist(), np.r_[start[1:], len(a)].tolist())}


def close(who, item, n, wanted):
    """The pairs that build.cooc_table counts, of the items of each who within COOC_WINDOW places of one another."""
    at = np.flatnonzero(wanted[item])
    at, out = at[np.argsort(item[at], kind="stable")], {}
    for x, y in itertools.pairwise(np.unique(np.searchsorted(item[at], np.r_[item[at[:: 1 << 21]], n])).tolist()):  # some items at a time, whole
        out |= partners(*(item[z] for z in fresh.near(who, at[x:y], build.COOC_WINDOW)), n, wanted)
    return out


def looked_then_bought(visit, item, bought, n, wanted):
    """The pairs of each product of a visit with each one bought in it. The events are in the order of the visits."""
    buys = np.flatnonzero(bought)
    start, end = np.searchsorted(visit, visit[buys]), np.searchsorted(visit, visit[buys], "right")
    size = end - start
    a = np.repeat(start - np.r_[0, np.cumsum(size)[:-1]], size) + np.arange(size.sum())
    return partners(item[a], np.repeat(item[buys], size), n, wanted)


def join(table, held, sold, looked, last, by):
    """The products beside the last ones looked at, the best first. A product
    looked at r places before the page's own counts 1 / (r + 1). by says what a
    pair counts: `place`, 1 over its place in the row, as the gateway scores a
    row; `share`, the pairs over the times the row's product is held; `cosine`,
    the same over the root of both products'."""
    ids, scores = [], []
    for r, s in enumerate(reversed(looked[-last:])):
        if s in table:
            j, count = table[s]
            each = 1 / np.arange(1, len(j) + 1) if by == "place" else count / held[s] if by == "share" else count / np.sqrt(held[s] * np.maximum(sold[j], 1))
            ids.append(j), scores.append(each / (r + 1))
    return best_of(ids, scores, looked)


def mixed(table, best, looked, last, weight):
    """The rows from orders of the last ones looked at, as join takes them by place, and weight times as much the best sellers of their categories, best naming those of the last product first."""
    ids, scores = [], []
    for r, (s, sold) in enumerate(zip(reversed(looked[-last:]), best)):
        for j, each in ((table[s][0] if s in table else [], 1), (sold, weight)):
            ids.append(np.array(j, int)), scores.append(each / np.arange(1, len(j) + 1) / (r + 1))
    return best_of(ids, scores, looked)


def best_of(ids, scores, looked):
    if not ids:
        return []
    ids, at = np.unique(np.concatenate(ids), return_inverse=True)
    score = np.bincount(at, np.concatenate(scores))
    top = np.lexsort((ids, -score))[: K + len(looked)]
    return [i for i in ids[top[score[top] > 0]].tolist() if i not in looked][:K]


class Neighbours:
    """VMIS-kNN (Kersbergen, Sprangers and Schelter, SIGMOD 2022): of the
    visits that hold a product looked at, the newest for each, those that share
    the most with this one, and what else they hold. With weight every bought
    product of a visit counts so many times as one that was looked at."""

    def __init__(self, visit, t, item, bought, n):
        """The events in the order of the visits, each product of a visit once."""
        self.start = np.r_[np.unique(visit, return_index=True)[1], len(visit)]
        at = np.repeat(np.arange(len(self.start) - 1), np.diff(self.start))
        self.last, self.item, self.bought = np.maximum.reduceat(t, self.start[:-1]), item, bought
        order = np.lexsort((at, self.last[at], item))
        self.visits, self.of = at[order], np.searchsorted(item[order], np.arange(n + 1))
        self.idf = np.log(len(self.last) / np.maximum(np.diff(self.of), 1))

    def best(self, looked, m, k, weight):
        found, scores, place = [], [], []
        for r, s in enumerate(reversed(looked[-10:])):
            some = self.visits[max(self.of[s], self.of[s + 1] - m) : self.of[s + 1]]
            found.append(some), scores.append(np.full(len(some), 1 - r / min(len(looked), 10))), place.append(np.full(len(some), r))
        at, first, index = np.unique(np.concatenate(found), return_index=True, return_inverse=True)
        if not len(at):
            return []
        near = np.bincount(index, np.concatenate(scores)) * (1 - 0.1 * np.concatenate(place)[first])  # the first is its latest shared product
        top = np.lexsort((-self.last[at], -np.bincount(index, np.concatenate(scores))))[:k]
        size = np.diff(self.start)[at[top]]
        rows = np.repeat(self.start[at[top]] - np.r_[0, np.cumsum(size)[:-1]], size) + np.arange(size.sum())
        ids = self.item[rows]
        return best_of([ids], [np.repeat(near[top], size) * self.idf[ids] * np.where(self.bought[rows], weight, 1)], looked)


ORDERS = [("orders", last, by) for last in (1, 3, 10) for by in ("place", "share", "cosine")]
VIEWS = [("views", last, by, pair, days) for pair in ("seen", "bought") for days in (28, 0) for last in (1, 3, 10) for by in ("place", "share", "cosine")]  # 0 is all days
VISITS = [("visits", m, k, weight) for m in (500, 2500) for k in (100, 500) for weight in (1, 5)]
TODAY = [("sellers",), ("category",), ("similar",)]
MIXED = [("mixed", last, weight) for last in (1, 3, 10) for weight in (0.5, 1, 2)]  # added after the first look at the last period (D372)
FAMILIES = {"mixed": MIXED, "orders": ORDERS, "views": VIEWS, "visits": VISITS}
WAYS = [*TODAY, ("history",), *MIXED, *ORDERS, *VIEWS, *VISITS]


class Learned:
    """What a build at the moment begin takes from the purchases and the visits before it, for the products of wanted."""

    def __init__(self, e, begin, wanted):
        n, rows = len(e.c), int(np.searchsorted(e.t, begin))
        t, u, i, k = (np.asarray(x[:rows]) for x in (e.t, e.u, e.i, e.k))
        buys = k == BUY
        who, _, item = np.unique(np.stack([u[buys], t[buys] // DAY, i[buys]]), axis=1)  # a customer's day is one order, as in a shop's export
        self.sold = np.bincount(item, minlength=n)
        self.tables, self.held = {("orders",): close(who, item, n, wanted)}, {("orders",): self.sold}
        order = np.argsort(u, kind="stable")
        t, i, k = t[order], i[order], k[order]
        visit = visits(u[order], t)
        key, first, index = np.unique(visit * n + i, return_index=True, return_inverse=True)  # each product of a visit once, where it was first looked at
        bought = np.bincount(index, k == BUY) > 0
        for days in (28, 0):
            some = t[first] >= begin - days * DAY if days else np.ones(len(first), bool)
            by_time = np.sort(first[some])
            self.held["views", days] = np.bincount(i[by_time], minlength=n)
            self.tables["seen", days] = close(visit[by_time], i[by_time], n, wanted)
            self.tables["bought", days] = looked_then_bought(visit[first[some]], i[first[some]], bought[some], n, wanted)
        self.neighbours = Neighbours(visit[first], t[first], i[first], bought, n)

    def best(self, way, looked):
        match way:
            case "orders", last, by:
                return join(self.tables["orders",], self.held["orders",], self.sold, looked, last, by)
            case "views", last, by, pair, days:
                held = self.held["views", days]
                return join(self.tables[pair, days], held, held if pair == "seen" else self.sold, looked, last, by)
            case "visits", m, k, weight:
                return self.neighbours.best(looked, m, k, weight)


def served(work, e, begin, asked, binary, ports):
    """What gateways answer at each page, in the order of asked: the best
    sellers, what goes with the page's product, or the best sellers where the
    bundle does not hold it, and, from binary, whose gateway reads `recent` as
    the history of a customer who has none (bench-results/visits/recent.patch),
    the whole path of a customer who bought what this visit looked at."""
    shutil.rmtree(work, ignore_errors=True)
    day, export, live, start = {}, {}, [], datetime.datetime.fromtimestamp(begin, datetime.UTC)
    buys = np.flatnonzero(e.k == BUY)
    for t, u, i in zip(*(x[buys].tolist() for x in (e.t, e.u, e.i))):
        if t < begin:  # what a customer buys on one day is one order, as in a shop's export (D262)
            export[f"u{u}", f"i{i:09d}", day.setdefault((u, t // DAY), t)] = None
        else:
            live.append((f"u{u}", f"i{i:09d}", 5, t * 1000))
    version = own.build(work, [(u, i, datetime.datetime.fromtimestamp(t, datetime.UTC)) for u, i, t in export], start)
    with gzip.open(work / "live.csv.gz", "wt", newline="") as f:
        csv.writer(f).writerows([("user_id", "parent_asin", "rating", "timestamp"), *live])
    files = [*own.preloads(work), work / "live.csv.gz"]
    out = {way: [] for way in (("sellers",), ("similar",), ("history",))}
    names = [[f"i{i:09d}" for i in p.looked] for p in asked]
    ids = lambda items: [int(i["id"][1:]) for i in items]
    with own.gateway(work, version, files, ports) as c:
        for p, looked in zip(asked, names):
            out["sellers",].append(ids(own.ask(c, version, "/v1/recommend", user_id="nobody", k=K, ts=p.t * 1000, exclude=looked)))
            c.request("POST", "/v1/similar", json.dumps({"item_id": looked[-1], "k": K, "ts": p.t * 1000, "exclude": looked}))
            r = c.getresponse()
            a = json.loads(r.read())
            if r.status not in (200, 404) or r.status == 200 and (a["degraded"] or a["model_version"] != version):
                sys.exit(f"/v1/similar: {r.status} {a}")
            out["similar",].append(ids(a["items"]) if r.status == 200 else out["sellers",][-1])
    with own.gateway(work, version, files, ports, binary=binary) as c:
        for p, looked in zip(asked, names):
            out["history",].append(ids(own.ask(c, version, "/v1/recommend", user_id="nobody", k=K, ts=p.t * 1000, exclude=looked, recent=looked)))
    return out


def counted(of):
    """For the pages of one part of the asked: by way the right products among the K shown and among the first four, those not looked at before and those of an earlier visit, the places that the way fills by itself, and the right new ones without the product that the visit comes to next."""
    out = np.zeros((len(of), len(RUN.ways), 5), np.int8)
    for n, at in enumerate(of):
        p = RUN.asked[at]
        for w, way in enumerate(RUN.ways):
            match way:
                case "mixed", last, weight:
                    own_ = mixed(RUN.learned.tables["orders",], RUN.lists["by category",][at], p.looked, last, weight)
                case _:
                    own_ = RUN.lists[way][at] if way in RUN.lists else RUN.learned.best(way, p.looked)
            shown = list(dict.fromkeys([*own_, *RUN.lists["category",][at]]))[:K]
            out[n, w] = len(p.new.intersection(shown)), len(p.new.intersection(shown[:4])), len(p.seen.intersection(shown)), len(own_), len((p.new - {p.then}).intersection(shown))
    return out


class Run(NamedTuple):
    asked: list
    ways: list
    lists: dict
    learned: Learned


def ask(work, name, period, ways, binary):
    """The counts of the ways at the pages of a set's period, kept in WORK."""
    global RUN
    begin, end = periods(work, name)[period : period + 2]
    e = load(work, name, begin, end)
    asked, sellers, lists = pages(e, begin, end), Sellers(e, begin), {("sellers",): [], ("category",): [], ("by category",): []}
    for p in asked:
        sellers.move(p.t)
        every, best = sellers.best(set(p.looked)), {of: sellers.best(set(p.looked), of) if of >= 0 else [] for of in e.c[p.looked[-10:]].tolist()}
        lists["sellers",].append(every)
        lists["by category",].append([best[of] for of in e.c[p.looked[:-11:-1]].tolist()])  # of the last product first
        lists["category",].append(list(dict.fromkeys([*best[int(e.c[p.looked[-1]])], *every]))[:K])
    from_gateway = served(work / name / "served", e, begin, asked, binary, [18_100 + 2 * [*SETS].index(name) + n for n in (0, 1)])  # sets may run side by side
    alike = np.mean([a == b for a, b in zip(from_gateway["sellers",], lists["sellers",])])
    lists |= from_gateway
    wanted = np.zeros(len(e.c), bool)
    wanted[[i for p in asked for i in p.looked]] = True
    RUN = Run(asked, ways, lists, Learned(e, begin, wanted))
    with ProcessPoolExecutor(os.cpu_count(), mp_context=multiprocessing.get_context("fork")) as ex:
        got = np.concatenate(list(ex.map(counted, np.array_split(np.arange(len(asked)), 64))))
    held = np.array([len(sellers.of[of]) / len(sellers.items) if (of := int(e.c[p.looked[-1]])) in sellers.of else 0 for p in asked])
    last = [[len(p.seen.intersection(p.looked[-K - 1 : -1])), len(p.new), len(p.seen), len(p.looked) == 1, sum(i in sellers.at for i in p.new), sum(e.c[i] >= 0 and e.c[i] == e.c[p.looked[-1]] for i in p.new)] for p in asked]
    np.savez(work / name / f"counted-{period}.npz", got=got, u=np.array([p.u for p in asked]), last=np.array(last), held=held)
    print(name, len(asked), "pages", f"{alike:.1%} of the gateway's best sellers are this program's", flush=True)


def main():
    p = argparse.ArgumentParser(description="What a visitor without an order is shown from the products that they looked at (D370, D371).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("fetch", "ceiling", "ask", "choose", "last"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step == "fetch":
            s.add_argument("sets", nargs="*", metavar="SET")
        elif step == "ask":
            s.add_argument("set")
            s.add_argument("period", type=int, choices=(0, 1), help="0 for the one that chooses, 1 for the last")
            s.add_argument("binary", type=pathlib.Path, help="the gateway with bench-results/visits/recent.patch")
        else:
            s.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    if "out" in a and a.out.exists():
        sys.exit(f"{a.out} exists")
    match a.step:
        case "fetch":
            for name in a.sets or SETS:
                fetch(a.work, name)
        case "ask":
            chosen = json.loads(CHOSEN.read_text()) if a.period else None
            ask(a.work, a.set, a.period, [*TODAY, ("history",), *map(tuple, chosen.values())] if a.period else WAYS, a.binary)
        case step:
            globals()[step](a.work, a.out)


if __name__ == "__main__":
    main()
