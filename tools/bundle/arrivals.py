"""Items that nobody, or hardly anybody, has bought yet: how much of what
customers buy goes to them, and ways to show them (docs/DECISIONS.md, D360 and
D361).

usage: arrivals.py orders WORK [NAME...]
       arrivals.py ceiling WORK OUT
       arrivals.py ask WORK choose|check|widths [--jobs N]
       arrivals.py widths|choose WORK OUT
       arrivals.py check WORK WAY OUT
       arrivals.py early WORK [--jobs N]
       arrivals.py texts WORK OUT
       arrivals.py limit WORK OUT [--jobs N]

NAME is one of SETS. orders downloads a set and keeps the customer, the item
and the time of each purchase in WORK, and what the set says of each item, and
cuts the shops of Amazon's categories.

ceiling builds nothing: from the middle of a set on, a year at most, it takes
each week and counts how many of its purchases go to items that nobody had
bought before the week, and to those with 1 to FEW purchases, for all purchases
and for those of an item that the customer had not had. Of `jewelry` and
`pakistan` it takes no day on which D261 may judge lists, and of X5 no customer
whose ID leaves 15 to 19 (D263). A review of Amazon stands for a purchase, so the
second table says what the first makes of a shop's orders if one purchase in so
many is known, and the third how long Amazon's items had been there before their
first review.

ask replays the builder and the gateway by partners.py, with each of WAYS, for
the bundles of the half that chooses, of the one that checks, or of those by
which widths says how much the check will be able to tell, and keeps in WORK what
is right; it goes on where it was. At MARKED it asks a text model too. choose and
check write the table of their half and apply D361's rule. early asks two shops
for a month of 2018, with the texts of 2023 and with those of 2018, and texts
writes what that changes. limit counts how many right items the column's
candidates push out of those that the ranker sees.

It needs three packages more: uv run --with pyarrow==22.0.0
--with openpyxl==3.1.5 --with orjson==3.11.4. None of what WORK holds enters the
repository.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import bisect
import contextlib
import datetime
import functools
import hashlib
import html
import itertools
import json
import csv as text_csv
import io
import re
import shutil
import subprocess
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own
import partners as p
import shape
import short_histories as sh
import shops
import small_column as sc
import split
import together

import numpy as np
import scipy.sparse as sp

with contextlib.suppress(ImportError):  # not in uv.lock: the counts, which the tests hold, do without
    import orjson
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.csv as csv
    import pyarrow.parquet as pq

    SCHEMA = pa.schema([("item", pa.string()), ("name", pa.string()), ("category", pa.string()), ("brand", pa.string()), ("price", pa.float64()), ("there", pa.int64())])

WEEK, FEW = 7 * fresh.DAY, 4
AMAZON = "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/"
CATEGORIES = ("Clothing_Shoes_and_Jewelry", "Amazon_Fashion", "Handmade_Products", "Books", "CDs_and_Vinyl", "Beauty_and_Personal_Care")  # nobody here has judged them; every review, not the 5-core, which leaves out items by reviews still to come
END = shops.ms("2023-01-01")  # of the reviews: in 2023 the crawl has fewer from month to month
READ = range(15)  # the remainders of X5's customers that may be read
KEPT = (1, .2, .05)  # the share of the purchases that is known, as reviews are of Amazon's
SHOPS = ("uci", "electronics", "cosmetics", "X5", "jewelry", "pakistan", "olist")
SETS = (*SHOPS, *CATEGORIES)


def cards(path):
    """X5's purchases of the customers that may be read: customers, items, moments."""
    kept, mine = [], {}
    options = csv.ConvertOptions(include_columns=["client_id", "product_id", "transaction_datetime", "product_quantity"], column_types={"transaction_datetime": pa.timestamp("ms"), "product_quantity": pa.float64()})
    with zipfile.ZipFile(path) as z:
        name, = [n for n in z.namelist() if n.split("/")[-1] == "purchases.csv"]
        with z.open(name) as f:
            for batch in csv.open_csv(f, read_options=csv.ReadOptions(block_size=1 << 26), convert_options=options):
                who = batch["client_id"].dictionary_encode()
                for c in who.dictionary.to_pylist():
                    if c not in mine:
                        mine[c] = int(hashlib.sha256(c.encode()).hexdigest(), 16) % again.PART in READ
                may = pa.array([mine[c] for c in who.dictionary.to_pylist()]).take(who.indices)
                kept.append(batch.filter(pc.and_(may, pc.greater(batch["product_quantity"], 0))))
    return pa.Table.from_batches(kept).columns[:3]


def orders(name, work):
    """Writes the purchases of a set by time, once: each customer, item and moment once, with numbers for the customers and items, and the items' own names."""
    path = work / name / "orders.npz"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if name in CATEGORIES:
        file = downloaded(work / name, AMAZON + f"benchmark/0core/rating_only/{name}.csv.gz")
        u, i, t = csv.read_csv(file, convert_options=csv.ConvertOptions(include_columns=["user_id", "parent_asin", "timestamp"])).columns
    elif name == "X5":
        u, i, t = cards(downloaded(work / name, again.X5_URL))
    else:
        if name in shape.SETS:
            shape.fetch(name, work)
            rows = again.kept_lines(work / "unread" / name / "lines.csv.gz")
        else:
            rows = shops.lines(work, name, float("inf"))
        u, i, t = (pa.chunked_array([c]) for c in zip(*rows))
    (_, u), (names, i) = (coded(c) for c in (u, i))
    t = t.cast(pa.int64()).to_numpy()
    by = np.lexsort((i, u, t))
    by = by[np.append(True, (np.diff(t[by]) != 0) | (np.diff(u[by]) != 0) | (np.diff(i[by]) != 0))]
    np.savez(path.with_suffix(".new.npz"), u=u[by], i=i[by], t=t[by], names=np.array(names))
    path.with_suffix(".new.npz").rename(path)
    print(name, f"{len(by):,} purchases, {len(names):,} items", flush=True)


def downloaded(at, url):
    path = at / url.rsplit("/", 1)[1]
    if not path.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "5", "-o", path.with_suffix(".part"), url], check=True)
        path.with_suffix(".part").rename(path)
    return path


def texts(name, work):
    """Writes what Amazon's metadata say of the items of a category: name, categories, brand, price, and the day from which the item was there, all as the crawl of 2023 had them."""
    path = work / name / "texts.parquet"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pipe = subprocess.Popen(["bash", "-c", 'set -o pipefail; curl -fsSL --retry 5 "$1" | gzip -dc', "bash", AMAZON + f"raw/meta_categories/meta_{name}.jsonl.gz"], stdout=subprocess.PIPE)
    with pq.ParquetWriter(path.with_suffix(".new"), SCHEMA) as f:
        while lines := list(itertools.islice(pipe.stdout, 100_000)):
            rows = [(r["parent_asin"], r["title"], " > ".join(r["categories"]), r["store"], r["price"] if isinstance(r["price"], (int, float)) else None, there(r["details"])) for r in map(orjson.loads, lines)]
            f.write_table(pa.table([pa.array(c, t) for c, t in zip(zip(*rows), SCHEMA.types)], schema=SCHEMA))
    if pipe.wait():
        sys.exit(f"{name}: the metadata did not come whole")
    path.with_suffix(".new").rename(path)
    print(name, "texts", flush=True)


def there(details):
    """The moment from which an item was there, by the date Amazon had it first, or of a book by that of its publisher; None without one."""
    details = details if isinstance(details, dict) else orjson.loads(details)
    for key in ("Date First Available", "Publisher", "Publication date"):
        if day := re.search(r"([A-Z][a-z]+ [0-9]{1,2}, [0-9]{4})\)?$", str(details.get(key, "")).strip()):
            with contextlib.suppress(ValueError):
                return int(datetime.datetime.strptime(day[1], "%B %d, %Y").replace(tzinfo=datetime.UTC).timestamp() * 1000)
    return None


def coded(column):
    """The different strings of a column, and the number of each line's."""
    d = column.combine_chunks().dictionary_encode()
    d = d.combine_chunks() if isinstance(d, pa.ChunkedArray) else d
    return d.dictionary.to_pylist(), d.indices.to_numpy().astype(np.int32)


# The ceiling


def weeks(t, end=None):
    """Where the weeks begin that are counted: from the middle of the orders on, a year at most."""
    end = end or (int(t[-1]) // fresh.DAY + 1) * fresh.DAY
    n = min(52, (end - int(t[0])) // 2 // WEEK)
    return [end - k * WEEK for k in range(n, 0, -1)]


def before(i, at, items):
    """How many purchases of each item come before each of the moments at, which are places in the order of time, for the purchases from one such place to the next."""
    sold, out = np.bincount(i[:at[0]], minlength=items), []
    for a, b in zip(at[:-1], at[1:]):
        out.append(sold[i[a:b]])
        sold += np.bincount(i[a:b], minlength=items)
    return out


def counted(u, i, t, starts):
    """Of each week the purchases, and how many of them are of items without a purchase before the week, with 1 to FEW before it, without one before the day, and the first of their item: of all, and of those of an item that its customer had not had before the week, by customers who had bought before it."""
    items, at = int(i.max()) + 1, np.searchsorted(t, [*starts, starts[-1] + WEEK])
    _, first, which = np.unique(u.astype(np.int64) * items + i, return_index=True, return_inverse=True)  # by time, so a pair's first place is its first purchase
    came, sold_first = (np.zeros(int(x.max()) + 1, np.int64) for x in (u, i))
    for places, x in ((came, u), (sold_first, i)):
        places[x[::-1]] = np.arange(len(x))[::-1]  # the last that is written is the first in time
    out = []
    for T, a, b, n in zip(starts, at[:-1], at[1:], before(i, at, items)):
        place, day = np.arange(a, b), t[a:b] // fresh.DAY * fresh.DAY
        kinds = n == 0, (n > 0) & (n <= FEW), t[sold_first[i[a:b]]] >= day, sold_first[i[a:b]] == place
        new = (first[which[a:b]] >= a) & (came[u[a:b]] < a)
        out.append([f.sum() for m in (np.ones(b - a, bool), new) for f in (m, *(k & m for k in kinds))])
    return np.array(out)


def load(work, name):
    with np.load(work / name / "orders.npz") as d:
        return d["u"], d["i"], d["t"]


def shares(x):
    """The shares of counted's kinds over the weeks, and the least and the most of the first kind in four weeks on end."""
    n, *kinds = x.T
    fours = [kinds[0][k:k + 4].sum() / n[k:k + 4].sum() for k in range(len(n) - 3)]
    none, *rest = (k.sum() / n.sum() for k in kinds)
    return " | ".join([f"{none:.1%} ({min(fours):.1%} to {max(fours):.1%})", *(f"{x:.1%}" for x in rest)])


def ceiling_of(a):
    """A set's line in the table, and those of its shares where fewer of its purchases are known."""
    name, work = a
    u, i, t = load(work, name)
    starts = weeks(t, END if name in CATEGORIES else None)
    x = counted(u, i, t, starts)
    a, b = np.searchsorted(t, [starts[0], starts[-1] + WEEK])
    sold = len(np.unique(((t[a:b] - starts[0]) // WEEK) * (int(i.max()) + 1) + i[a:b])) / len(starts)
    line = f"| {name} | {len(starts)} | {(starts[0] - int(t[0])) // fresh.DAY:,} | {x[:, 0].mean():,.0f} | {sold:,.0f} | {shares(x[:, :3])} | {shares(x[:, 5:])} |"
    known = []
    for part in KEPT if name in SHOPS and name != "olist" else ():  # of olist two are left
        y = np.random.default_rng(1).random(len(u)) < part
        known.append(f"| {name} | {part:.0%} | {shares(counted(u[y], i[y], t[y], starts)[:, 5:])} |")
    return line, known


AGES = (30, 90, 365)


def ages_of(a):
    """How long the items had been there whose first review of all falls into a week, by Amazon's own date, and how many items were there without a review at the start of a week, of those that ever got one."""
    name, work = a
    u, i, t = load(work, name)
    with np.load(work / name / "orders.npz") as d:
        names = pa.array(d["names"])
    x = pq.read_table(work / name / "texts.parquet", columns=["item", "there"])
    there = x["there"].combine_chunks().take(pc.index_in(names, x["item"].combine_chunks())).to_numpy(zero_copy_only=False)  # NaN without a date
    first = np.full(len(names), np.iinfo(np.int64).max)
    np.minimum.at(first, i, t)
    starts = weeks(t, END)
    new = (first >= starts[0]) & (first < END)
    old = (starts[0] + (first[new] - starts[0]) // WEEK * WEEK - there[new]) / fresh.DAY  # at the start of its week
    waiting = np.mean([((there <= T) & (first >= T)).sum() for T in starts])
    parts = [(old < 0).mean(), *(((old >= a) & (old < b)).mean() for a, b in zip((0, *AGES), (*AGES, np.inf))), np.isnan(old).mean()]
    return f"| {name} | {new.sum() / len(starts):,.0f} | " + " | ".join(f"{x:.0%}" for x in parts) + f" | {waiting:,.0f} |"


def ceiling(work, out):
    with ProcessPoolExecutor(3) as pool:
        lines, known = zip(*pool.map(ceiling_of, [(n, work) for n in SETS]))
        ages = list(pool.map(ages_of, [(n, work) for n in CATEGORIES]))
    sh.write(out, ["# How much of what customers buy goes to items that nobody, or hardly anybody, had bought", "", f"`arrivals.py ceiling` at {sh.head()}.", "",
                   "| Set | Weeks | Days of orders before the first | Purchases a week | Items sold in a week | All: without a purchase before the week (least and most in four weeks) | with 1 to 4 | New to a customer who had bought before: without one before the week | with 1 to 4 | without one before the day | the first of all |", "|---" * 11 + "|", *lines,
                   "", "## If one purchase in so many is known, as reviews are", "", "New to a customer who had bought before, as above.", "", "| Set | Known | Without a purchase before the week | with 1 to 4 | without one before the day | the first of all |", "|---" * 6 + "|", *(x for y in known for x in y),
                   "", "## How long Amazon's items had been there at the start of the week of their first review", "", "| Category | First reviews a week | not yet | under 30 days | 30 to 89 | 90 to 364 | 365 or more | no date | There without a review, of those that got one later |", "|---" * 9 + "|", *ages])


# Shops of one kind of goods, cut from Amazon's categories


GOODS, SIZE = {"Clothing_Shoes_and_Jewelry": (3, 3), "Books": (1, 1), "CDs_and_Vinyl": (0, 1)}, (900_000, 2_000_000)  # how many shops of each choose and check; and the reviews of a shop in the three years before its year


def joined(column):
    return pa.concat_arrays([c.cast(pa.large_string()) for c in column.chunks])


def cut(name, work):
    """Cuts the shops of a category: every review of the items at one place of its tree of categories. The places are those with SIZE reviews in the three years before 2022 of which no place above is one, or the root of a category that has fewer; the hash of the place draws them, and the first choose."""
    u, i, t = load(work, name)
    with np.load(work / name / "orders.npz") as d:
        names = pa.array(d["names"].astype(object), pa.large_string())
    x = pq.read_table(work / name / "texts.parquet")
    x = x.take(pc.index_in(names, joined(x["item"])))
    trees = joined(x["category"]).dictionary_encode()
    paths, of = trees.dictionary.to_pylist(), trees.indices.fill_null(-1).to_numpy()
    lo, hi = np.searchsorted(t, [weeks(t, END)[0] - ba.EXPORT, weeks(t, END)[0]])
    lines = np.bincount(of[i[lo:hi]] + 1, minlength=len(paths) + 1)[1:]
    size = defaultdict(int)
    for path, n in zip(paths, lines.tolist()):
        levels = path.split(" > ")
        for k in range(1, len(levels) + 1):
            size[tuple(levels[:k])] += n
    fit = {place for place, n in size.items() if SIZE[0] <= n <= SIZE[1]} or {place for place in size if len(place) == 1}
    fit = sorted((place for place in fit if not any(place[:k] in fit for k in range(1, len(place)))), key=lambda place: hashlib.sha256(" > ".join(place).encode()).hexdigest())
    for n, place in enumerate(fit[: sum(GOODS[name])]):
        mine = np.array([tuple(path.split(" > ")[: len(place)]) == place for path in paths] + [False])[of]
        k = mine[i]
        numbers = np.cumsum(mine) - 1
        at = work / f"{('choose', 'check')[n >= GOODS[name][0]]} {' - '.join(place[-2:])}"
        at.mkdir(exist_ok=True)
        pq.write_table(x.filter(pa.array(mine)), at / "texts.parquet")
        np.savez(at / "new.npz", u=np.unique(u[k], return_inverse=True)[1].astype(np.int32), i=numbers[i[k]].astype(np.int32), t=t[k], names=np.asarray(names)[mine].astype(str))
        (at / "new.npz").rename(at / "orders.npz")
        print(at.name, f"{size[place]:,} reviews in three years, {mine.sum():,} items", flush=True)


# The ways


fresh.event_id = functools.cache(fresh.event_id)  # each way reads the same rows
NEAREST, COMMON, AHEAD = 10, .1, 91 * fresh.DAY  # the items that a new one is likened to; the share of the items from which on a word says nothing; and how far ahead a shop's items are for sale before their first purchase
PARTNERS = sc.set_of((build.PARTNERS,)).tables[str(build.PARTNERS)]
TODAY, KNOWN, VECTOR, COLUMN, MODEL, LAST = "0.7.0", "in the bundle", "a borrowed vector", "a column of likeness", "the column by a text model", "0.7.0, the last place by likeness"
WAYS = TODAY, KNOWN, VECTOR, COLUMN, LAST


def described(name, work):
    """What the file of a shop says of each item at its first line, as texts does of Amazon's."""
    path = work / name / "texts.parquet"
    if path.exists():
        return
    said = {}
    if name == "uci":
        for sheet in ("Year 2009-2010", "Year 2010-2011"):
            for _, code, words, _, _, price, *_ in own.sheet(work / name, sheet):
                if words:
                    said.setdefault(str(code), (str(words), "", "", price))
    elif name in ("electronics", "cosmetics"):
        with zipfile.ZipFile(work / name / shops.SHOPS[name].file) as z:
            for month in sorted(z.namelist(), key=lambda n: datetime.datetime.strptime(n, "%Y-%b.csv") if n[:2] == "20" else n):
                for r in text_csv.DictReader(io.TextIOWrapper(z.open(month), "utf-8")):
                    if r.get("event_type", "purchase") == "purchase":
                        said.setdefault(r["product_id"], ("", ".".join(filter(None, (r["category_code"], r["category_id"]))).replace(".", " > "), r["brand"], float(r["price"] or 0)))
    elif name == "X5":
        with zipfile.ZipFile(work / name / again.X5_FILE) as z:
            for r in text_csv.DictReader(io.TextIOWrapper(z.open("data/products.csv"), "utf-8")):
                said[r["product_id"]] = "", " > ".join(r[f"level_{k}"] for k in range(1, 5)), r["brand_id"], None
    elif name == "jewelry":
        rows, = shape.files_of(work / "unread" / name, ["jewelry.csv"])
        next(rows)
        for r in rows:  # as shape.jewelry says, some lines lack the category's name and the brand
            alias, brand, price = (r[5], r[6], r[7]) if len(r) == 13 else ("", "", r[5])
            said.setdefault(r[2], (" ".join(r[-4:]), " > ".join(filter(None, (alias.replace(".", " > "), r[4]))), brand, float(price or 0)))
    elif name == "pakistan":
        rows, = shape.files_of(work / "unread" / name, ["Pakistan Largest Ecommerce Dataset.csv"])
        i, price, category = shape.columns([h.strip() for h in next(rows)], "sku", "price", "category_name_1")
        for r in rows:
            if len(r) > i:
                said.setdefault(r[i].strip(), (r[i].strip(), r[category], "", float(r[price].replace(",", "") or 0)))
    rows = [(i, *x, None) for i, x in said.items()]
    pq.write_table(pa.table([pa.array(c, t) for c, t in zip(zip(*rows), SCHEMA.types)], schema=SCHEMA), path)


def words(name, category, brand, price):
    """The words of an item: those of its name, each level of its category, its brand, and its price to the half of a doubling."""
    levels = (category or "").split(" > ")
    return [*re.findall(r"[^\W_]+", (name or "").lower()), *(f"category {' > '.join(levels[:k + 1])}" for k in range(len(levels)) if levels[k]),
            *([f"brand {brand}"] if brand else []), *([f"price {round(2 * np.log2(price))}"] if price and price > 0 else [])]


def weighed(bags):
    """A row of length 1 for each bag of words: each word by 1 + ln of how often it is there, times the ln of the items over those that have it, but for words of a COMMON share of the items."""
    vocabulary, rows, cols = {}, [], []
    for k, bag in enumerate(bags):
        rows += [k] * len(bag)
        cols += [vocabulary.setdefault(w, len(vocabulary)) for w in bag]
    x = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(len(bags), max(len(vocabulary), 1)))
    x.sum_duplicates()
    has = np.bincount(x.indices, minlength=x.shape[1])
    x.data = (1 + np.log(x.data)) * (np.log(len(bags) / np.maximum(has, 1)) * (has <= max(COMMON * len(bags), 1)))[x.indices]
    x.eliminate_zeros()
    return sp.diags(1 / np.maximum(np.sqrt(np.asarray(x.multiply(x).sum(1)).ravel()), 1e-9)).dot(x).tocsr().astype(np.float32)


def likened(x, *solds):
    """For each of solds, how often every item sold in a year, a table whose row i and column n say how like n is to i, 0 but where i is one of the NEAREST that sold then; of those that differ by less than a thousandth the one that sold more. x has a row for each internal ID."""
    known, found_ = np.flatnonzero(np.any([sold > 0 for sold in solds], 0)), [([], [], []) for _ in solds]
    others, taken = x[known].T.tocsr() if sp.issparse(x) else x[known].T, []
    for sold in solds:
        back = np.full(len(known), 2, np.float32)  # more than any likeness, for those that did not sell
        by = np.argsort(-sold[known], kind="stable")[: np.count_nonzero(sold)]
        back[by] = np.linspace(0, 1e-3, len(by))
        taken.append(back)
    for a in range(0, x.shape[0], 500):
        s = x[a : a + 500] @ others
        for n in range(a, min(a + 500, x.shape[0])):
            of, values = (s.indices[s.indptr[n - a] : s.indptr[n - a + 1]], s.data[s.indptr[n - a] : s.indptr[n - a + 1]]) if sp.issparse(s) else (np.arange(len(known)), s[n - a])
            for back, (rows, cols, data) in zip(taken, found_):
                v = values - back[of]
                v[known[of] == n] = 0
                top = np.argpartition(-v, NEAREST - 1)[:NEAREST] if len(v) > NEAREST else np.arange(len(v))
                top = top[v[top] > 0]
                rows.append(known[of[top]])
                cols.append(np.full(len(top), n))
                data.append(v[top])
    return [sp.csr_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))), shape=(x.shape[0],) * 2, dtype=np.float32) for rows, cols, data in found_]


class Bundle(NamedTuple):
    """What a bundle built at T is made of, with the events of the week after it."""

    T: int
    seed: int
    known: list  # the rows (customer, item, time) before it, by time, and those of the week
    week: list
    ix: dict  # the internal IDs
    names: list  # the item of each ID, by its number in the shop's file

    def files(self):
        """The two older files, which the ranker's vectors and counts are of, and the newest, which teaches it."""
        second = split.cuts([t for *_, t in self.known])[1]
        return self.known[:second], self.known[second:]

    def sold(self, rows, days=ba.EXPORT // fresh.DAY):
        """How often the rows have each item in the last days before T."""
        return np.bincount([self.ix[i] for _, i, t in rows if t >= self.T - days * fresh.DAY], minlength=len(self.ix) + 1)


def bundle(name, work, T, seed, new):
    """The bundle of a shop at T, with the items for sale that nobody had bought if new says so."""
    u, i, t = load(work, name)
    first = np.full(int(i.max()) + 1, np.iinfo(np.int64).max)
    first[i[::-1]] = t[::-1]
    k = slice(*np.searchsorted(t, [T - ba.EXPORT, T + span(name)]))
    code = [f"{c:07d}" for c in np.random.default_rng(1).permutation(len(first)).tolist()]  # so that no ID says when an item came in
    rows = [(str(who), code[item], when) for who, item, when in zip(*(x[k].tolist() for x in (u, i, t)))]
    before = bisect.bisect_left(rows, T, key=lambda r: r[2])
    there = np.unique(i[k][:before])
    if new:
        there = np.append(there, np.flatnonzero((first >= T) & for_sale(name, work, T, first)))
    named = [(code[item], item) for item in there.tolist()]
    if new and not of_reviews(name):
        named += never_bought(np.flatnonzero((first >= T - AHEAD) & (first < T)), (T + AHEAD - int(t[-1])) / AHEAD, seed)
    named.sort()
    return Bundle(T, seed, rows[:before], rows[before:], {c: n for n, (c, _) in enumerate(named, 1)}, [-1, *(item for _, item in named)])


def never_bought(came, missing, seed):
    """Items for sale that nobody will ever buy, (ID, the item whose words it has), for the days that the file lacks: for a share missing of the days AHEAD that share of the items that came in as many days before."""
    rng = np.random.default_rng([seed, 2])
    drawn = rng.choice(came, round(max(missing, 0) * len(came))) if len(came) else came
    return [(f"{c:07d}x", item) for c, item in zip(rng.permutation(10**6)[: len(drawn)].tolist(), drawn.tolist())]


def of_reviews(name):
    return name.startswith(("choose ", "check ")) or name in CATEGORIES


def span(name):
    """How long a bundle serves, in which a customer is asked for once: a week at a shop. Few of Amazon's customers write twice, and there it is 28 days."""
    return ba.SPAN if of_reviews(name) else WEEK


def for_sale(name, work, T, first):
    """Which items were for sale at T: at a shop those first bought less than AHEAD later, of which the export of the day may have held fewer; at Amazon those that were there, by its own date."""
    if not of_reviews(name):
        return first < T + AHEAD
    return pc.less_equal(pq.read_table(work / name / "texts.parquet", columns=["there"])["there"], T).fill_null(False).to_numpy()


def vectors(name, work, b):
    """The vectors of the two older files and of all three; an item without an order there has none."""
    path = work / name / "vectors" / f"{b.T}-{b.seed}-{len(b.ix)}.npz"
    if not path.exists():
        build.SEED = b.seed
        together.save(path, older=build.als_vectors(b.files()[0], b.ix, build.BASELINE_ALS), every=build.als_vectors(b.known, b.ix, build.BASELINE_ALS))
    with np.load(path) as d:
        return d["older"], d["every"]


def borrowed(vecs, table, sold):
    """The vectors, those of items with FEW purchases at most drawn to the mean of the items that they are like, the more the fewer they have."""
    of = table.T.tocsr()
    of = sp.diags((sold <= FEW) / (1 + sold) / np.maximum(np.asarray(of.sum(1)).ravel(), 1e-9)).dot(of)
    return (vecs + of @ vecs).astype(np.float32)


def answers(b, vecs, tables, ways, kind=p.Side, served=None):
    """The requests of the week, one for each customer who had bought before it, at their first moment in it, the ten items that each of the ways shows each, the rankers that the build teaches them, and the requests that teach. served is the kind of side that answers, if it is another than the one that teaches."""
    build.SEED, (train, labels), hows = b.seed, b.files(), {n: how for n, (how, _, _) in tables.items()}
    some, every = p.Set(hows, ways, p.Reading(live=True)), p.names(hows)

    def side(k, rows):
        return (k and served or kind)(vecs[k], build.BASELINE_ALS["regularization"], fresh.State(rows, b.ix, p.YEAR), {n: (x[0], x[1 + k]) for n, x in tables.items()}, some.reading, some.used())
    history, begin, wanted = together.timed(train, b.ix), {}, defaultdict(set)
    for u, i, t in labels:
        begin.setdefault(u, {"moment": t})
        wanted[u].add(b.ix[i])
    lessons = p.lessons_of(side(0, b.known), sorted(wanted.keys() & {u for u, *_ in train}), history, begin, wanted, some.ways, False)
    rankers = {n: p.taught(way, every, lessons, False) for n, way in ways.items() if not way.by}
    for n, ranker in rankers.items():
        if ranker.requests < build.FEW:
            rankers[n] = ranker._replace(score=p.scorer(build.linear_ranker(np.array([*build.OF_SMALL, *[0.] * len(ways[n].more[1:])]), 0)))
    x = p.Asked(p.Case(b.known + b.week, [b.T], True), 0, b.known + b.week, b.ix, True)
    if served:  # a gateway keeps a history for a year before the request, where Asked has it for a year before the bundle
        x.hists, x.times = zip(*((h[k], t[k]) for h, t, ts in zip(x.hists, x.times, x.ts) for k in [t >= ts - p.YEAR]))
    shown, _ = p.answered(x, side(1, b.known + b.week), some, every, rankers)
    return x, {n: shown[f"{n}, new"] for n in ways}, rankers, lessons


def asked(b, vecs, tables, way, served=None):
    """The same of one way: the requests, its lists and its ranker."""
    x, shown, rankers, _ = answers(b, vecs, tables, {"way": way}, served=served)
    return x, shown["way"], rankers["way"]


def tables(b, x=None):
    """The tables that a bundle's requests read, {name: (how, that of the two older files, that of all three)}: the partners, and with x, a row of words for each internal ID, the likeness."""
    parts = b.files()[0], b.known
    out = {"10": (PARTNERS, *(p.tables_of(rows, b.ix, {"10": PARTNERS})["10"][1] for rows in parts))}
    if x is not None:
        out["likeness"] = p.How(half=build.HALF_LIFE, whole=True), *likened(x, *(b.sold(rows, 365) for rows in parts))
    return out


def last_place(b, x, shown, table):
    """The lists with, in the last place, the item without a purchase that is likest to what the customer bought, where there is one."""
    never, out = b.sold(b.known) == 0, shown.copy()
    for r, (hist, times) in enumerate(zip(x.hists, x.times)):
        if len(hist):
            said = (.5 ** ((x.ts[r] - times) / fresh.DAY / build.HALF_LIFE)) @ table[hist] * never
            if said.max() > 0 and said.argmax() not in out[r]:
                out[r, -1] = said.argmax()
    return out


COUNTED = "never", f"1 to {FEW}", "more"  # how often an item had been bought before the bundle


COLUMNS = p.Way(more=("sum of 10",))  # 0.7.0's
LIKENESS = p.Way(p.NEAR | p.PAIRS | p.SELLERS | p.FIRST_TABLE << 1, ("sum of 10", "sum of likeness"))


def shown_by(ways, old, b, vecs, x):
    """{way: (the requests, the ten items that it shows each, by the IDs of b, and its ranker)}. old is the bundle that knows the items with a purchase alone, and x the words of b's items."""
    both, parts = tables(b, x), (b.files()[0], b.known)
    as_old = np.array([0, *(b.ix[c] for c in sorted(old.ix, key=old.ix.get))])  # the IDs of b, by those of old: ALS sees the same orders in the same order
    alone, out = {"10": both["10"]}, {}
    for way in ways:
        if way == TODAY:
            y, shown, ranker = asked(old, [v[as_old] for v in vecs], tables(old), COLUMNS)
            out[way] = y, as_old[shown], ranker
        elif way == KNOWN:
            out[way] = asked(b, vecs, alone, COLUMNS)
        elif way == VECTOR:
            out[way] = asked(b, [borrowed(v, table, b.sold(rows)) for v, table, rows in zip(vecs, both["likeness"][1:], parts)], alone, COLUMNS)
        elif way == LAST:
            out[way] = out[KNOWN][0], last_place(b, out[KNOWN][0], out[TODAY][1], both["likeness"][2]), out[TODAY][2]
        else:
            out[way] = asked(b, vecs, both, LIKENESS)
    return out


def said_of(name, work, b):
    """What the set says of the items of a bundle, by their IDs."""
    x = pq.read_table(work / name / "texts.parquet", columns=["item", "name", "category", "brand", "price"])
    with np.load(work / name / "orders.npz") as d:
        return x.take(pc.index_in(pa.array(d["names"][b.names[1:]].astype(object), pa.large_string()), joined(x["item"]))).to_pylist()


def words_of(said):
    """The words of these items, a row for each internal ID."""
    return weighed([[], *(words(r["name"], r["category"], r["brand"], r["price"]) for r in said)])


def kinds_of(b):
    """What counts how many of an answer's items had never been bought before a bundle, 1 to FEW times, and more often."""
    count = b.sold(b.known)
    kind = np.where(count == 0, 0, np.where(count <= FEW, 1, 2))
    kind[0] = 3  # an empty place
    return lambda rows: np.array([np.bincount(kind[list(row)], minlength=4)[:3] for row in rows])


def compared(a):
    """What each way shows the customers of a bundle that is right, by how often the item had been bought before it; WORK keeps it."""
    name, k, seed, work = a
    path = work / name / "lists" / f"{k}.npz"
    if path.exists():
        return
    began, T, p.SPAN = time.time(), starts_of(name, work)[k], span(name)
    old, b = (bundle(name, work, T, seed, new) for new in (False, True))
    got = shown_by(WAYS, old, b, vectors(name, work, b), words_of(said_of(name, work, b)))
    kinds, out = kinds_of(b), {}
    (y, *_), users = got[KNOWN], got[TODAY][0].users
    assert users == y.users
    for n, (_, shown, _) in enumerate(got.values()):
        out[f"right-{n}"], out[f"places-{n}"] = kinds(want & set(row) for row, want in zip(shown.tolist(), y.wanted)), kinds(shown)
    together.save(path, ways=np.array(list(got)), users=np.array(users), orders=y.orders, wanted=kinds(want - set(hist.tolist()) for hist, want in zip(y.hists, y.wanted)), requests=np.array([r.requests for *_, r in got.values()]), **out)
    print(name, k, f"{len(b.known):,} purchases, {len(old.ix):,} items and {len(b.ix) - len(old.ix):,} without one, {len(users):,} requests, {out['right-0'].sum()} right, {[r.requests for *_, r in got.values()]} teach, {time.time() - began:.0f} s", flush=True)


MARKED = "uci", "choose Books - Children's Books"  # where the model is asked too
MINILM = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"


def codes_of(name, work, bundles):
    """Writes what the model makes of the name, the last level of the category and the brand of each item that the bundles know, a row for each number of an item in the shop's file."""
    import content

    path = work / name / "codes.npy"
    if path.exists():
        return
    at = work / "minilm"
    (at / "onnx").mkdir(parents=True, exist_ok=True)
    for file in ("onnx/model.onnx", "tokenizer.json"):
        if not (at / file).exists():
            subprocess.run(["curl", "-fsSL", "--retry", "5", "-o", at / file, MINILM + file], check=True)
    texts_ = {}
    for k in bundles:
        b = bundle(name, work, starts_of(name, work)[k], 1, True)
        texts_ |= {i: " ".join(filter(None, (r["name"], (r["category"] or "").rsplit(" > ", 1)[-1], r["brand"]))) for i, r in zip(b.names[1:], said_of(name, work, b))}
    np.save(work / name / "new.npy", content.codes(texts_, max(texts_) + 1, content.Encoder(at, 4)))
    (work / name / "new.npy").rename(path)


def marked(a):
    """The column of likeness by the model in place of the words, for the same requests as compared's: right, by the same three kinds."""
    name, k, seed, work = a
    path = work / name / "lists" / f"{k}-model.npz"
    if path.exists():
        return
    began, T, p.SPAN = time.time(), starts_of(name, work)[k], span(name)
    b = bundle(name, work, T, seed, True)
    x = np.load(work / name / "codes.npy")[b.names]
    x[0] = 0
    y, shown, _ = asked(b, vectors(name, work, b), tables(b, x), LIKENESS)
    together.save(path, right=kinds_of(b)(want & set(row) for row, want in zip(shown.tolist(), y.wanted)), users=np.array(y.users))
    print(name, k, f"by the model, {time.time() - began:.0f} s", flush=True)


ASKED = 1000  # at most so many customers without an order at each bundle


def sellers(a):
    """The ten best sellers of 14 days at the request's moment: what of them is right for the customers of compared, and for those without an order, whom recserve shows them, if the bundle knows the items with a purchase and if it knows those for sale."""
    name, k, seed, work = a
    path = work / name / "lists" / f"{k}-sellers.npz"
    if path.exists():
        return
    T, p.SPAN = starts_of(name, work)[k], span(name)
    old, b = (bundle(name, work, T, seed, new) for new in (False, True))
    kinds, rows, before, begin, wanted = kinds_of(b), b.known + b.week, defaultdict(set), {}, defaultdict(set)
    for u, i, t in rows:
        if t < T:
            before[u].add(b.ix[i])
        elif i in b.ix:
            begin.setdefault(u, t)
            wanted[u].add(b.ix[i])
    came = sorted(begin.keys() - before.keys())
    came = [came[n] for n in sorted(np.random.default_rng(seed).permutation(len(came))[:ASKED])]
    as_old, states = [0, *(b.ix[c] for c in sorted(old.ix, key=old.ix.get))], [fresh.State(rows, x.ix) for x in (old, b)]

    def shown(who, n):
        """The first ten that the customer had not."""
        for u in who:
            best = states[n].best_sellers(begin[u], 14 * fresh.DAY, 100)
            yield list(itertools.islice((i for i in ([as_old[i] for i in best] if n == 0 else best) if i not in before[u]), sh.K))
    known = sorted(begin.keys() & before.keys())
    out = {f"{what}-{n}": kinds(wanted[u] & set(row) for u, row in zip(who, shown(who, n))) for what, who, n in (("known", known, 0), ("came", came, 0), ("came", came, 1))}
    together.save(path, users=np.array(known), strangers=np.array(came), **out)
    print(name, k, "best sellers", flush=True)


# What the texts of 2023 know of the future


CRAWLED = {"choose Women - Accessories": "Clothing_Shoes_and_Jewelry", "choose Books - Children's Books": "Books"}  # the shops that are asked with the texts of 2018 too, and where these stand
EARLY = shops.ms("2018-08-01")  # the last whole month but one of that crawl's reviews


def texts_of_2018(name, work):
    """What the crawl of 2018 says of a shop's items: name, category, brand and price, for those that it has."""
    path = work / name / "texts-2018.json"
    if path.exists():
        return
    x = pq.read_table(work / name / "texts.parquet", columns=["item", "category"]).to_pydict()
    mine, places, out = set(x["item"]), {tuple(c.split(" > ")[:k]) for c in x["category"] for k in range(1, c.count(" > ") + 2)}, {}
    pipe = subprocess.Popen(["bash", "-c", 'set -o pipefail; curl -fsSL --retry 5 "$1" | gzip -dc', "bash", AMAZON.replace("_2023", "_v2") + f"metaFiles2/meta_{CRAWLED[name]}.json.gz"], stdout=subprocess.PIPE)
    for line in pipe.stdout:
        if (at := line.find(b'"asin": "')) >= 0 and line[at + 9 : at + 19].decode() in mine:
            r = orjson.loads(line)
            levels = [html.unescape(c) for c in r.get("category") or ()]
            depth = max((k for k in range(1, len(levels) + 1) if tuple(levels[:k]) in places), default=0)  # what follows are lines of the description
            price = re.fullmatch(r"\$([0-9.,]+)", r.get("price") or "")
            out[r["asin"]] = {"name": html.unescape(r.get("title") or ""), "category": " > ".join(levels[:depth]), "brand": r.get("brand"), "price": float(price[1].replace(",", "")) if price else None}
    if pipe.wait():
        sys.exit(f"{name}: the metadata did not come whole")
    path.write_text(json.dumps(out))
    print(name, f"{len(out):,} of {len(mine):,} items stand in the crawl of 2018", flush=True)


def early(a):
    """The ways with the texts of 2023 and with those of 2018, for 28 days of 2018 and the items that both crawls have; the others have no words in either."""
    name, year, work = a
    path = work / name / "lists" / f"in-2018-by-{year}.npz"
    if path.exists():
        return
    began, p.SPAN = time.time(), span(name)
    old, b = (bundle(name, work, EARLY, 1, new) for new in (False, True))
    with np.load(work / name / "orders.npz") as d:
        ids = d["names"][b.names[1:]].tolist()
    crawled = json.loads((work / name / "texts-2018.json").read_text())
    now = said_of(name, work, b)
    nothing = {"name": "", "category": "", "brand": "", "price": None}
    said = [(r if year == "2023" else crawled[i]) if i in crawled else nothing for i, r in zip(ids, now)]
    got, kinds = shown_by(WAYS, old, b, vectors(name, work, b), words_of(said)), kinds_of(b)
    y = got[KNOWN][0]
    never = np.append(0, [i in crawled for i in ids]) * (b.sold(b.known) == 0)
    together.save(path, ways=np.array(list(got)), users=np.array(y.users), alike=np.mean([r["name"] == crawled[i]["name"] for i, r in zip(ids, now) if i in crawled]),
                  covered=np.mean([i in crawled for i in ids]), never=never.sum(), **{f"right-{n}": kinds(want & set(row) for row, want in zip(shown.tolist(), y.wanted)) for n, (_, shown, _) in enumerate(got.values())})
    print(name, "in 2018 by", year, f"{len(y.users):,} requests, {time.time() - began:.0f} s", flush=True)


def starts_of(name, work):
    """Where the bundles of a shop begin to serve: each week, and at Amazon's four times in the year."""
    t = load(work, name)[2]
    return weeks(t, END)[4::13] if of_reviews(name) else weeks(t)


def half(work, which):
    """The shops that choose, or those that check, or those by which widths says how much the check can tell, and which of their bundles."""
    amazon = {at.name: range(4) for at in sorted(work.glob(f"{which} *"))}
    if which == "choose":
        return {"uci": [0, 1, *range(3, 26)], "electronics": range(11), **amazon}  # nobody buys at uci from 25 to 31 December 2010
    if which == "widths":
        return {"electronics": range(11), "pakistan": range(20, 44), "jewelry": range(28, 52)}
    return {"uci": range(26, 52), "electronics": range(11, 22), "cosmetics": range(10), **{name: [2 * n] for n, name in enumerate(PARTS)}, **dict(zip(LATE, (range(4, 52), range(28, 52)))), **amazon}


PARTS = tuple(f"X5, a fifteenth, {n}" for n in range(1, 5))
LATE = {f"{name} to its end": name for name in ("jewelry", "pakistan")}


def opened(work):
    """The orders that only the check reads: four parts of X5's customers, and `jewelry` and `pakistan` with the last 168 days of each, what a customer buys on one day as one order (D262)."""
    for name, n in {**{name: n for n, name in enumerate(PARTS)}, **LATE}.items():
        at, of = work / name, "X5" if name in PARTS else n
        if (at / "orders.npz").exists():
            continue
        if name in PARTS:
            with np.load(work / "X5/orders.npz") as d:
                k = d["u"] % len(READ) == n
                x = {"u": d["u"][k], "i": d["i"][k], "t": d["t"][k], "names": d["names"]}
        else:
            lines, _ = shape.whole_set(of, work / "unread")
            by = np.lexsort((lines.i, lines.u, lines.t))
            x = {"u": lines.u[by], "i": lines.i[by], "t": lines.t[by], "names": lines.items}
        at.mkdir(exist_ok=True)
        shutil.copy(work / of / "texts.parquet", at)
        np.savez(at / "new.npz", **x)
        (at / "new.npz").rename(at / "orders.npz")


def ask(work, which, jobs):
    """Amazon's first, which take longest."""
    if which == "check":
        opened(work)
    todo = [(name, k, k % 3 + 1, work) for name, ks in reversed(half(work, which).items()) for k in ks]
    with ProcessPoolExecutor(jobs, max_tasks_per_child=1) as pool:
        list(pool.map(compared, todo))
        list(pool.map(sellers, todo))
    if which != "choose":
        return
    for name in MARKED:
        codes_of(name, work, half(work, which)[name])
    with ProcessPoolExecutor(jobs, max_tasks_per_child=1) as pool:
        list(pool.map(marked, [a for a in todo if a[0] in MARKED]))


# The choice


class Found(NamedTuple):
    """What the ways found at a shop: the right items of each request, [request, way, how often the item had been bought], and as many draws of their sums over the customers."""

    right: np.ndarray
    places: np.ndarray
    wanted: np.ndarray
    orders: np.ndarray
    users: np.ndarray
    draws: np.ndarray | None = None

    def drawn(self):
        draws = sh.resampled(list(self.right.reshape(len(self.right), -1).T.astype(float)), self.users.tolist())
        return self._replace(draws=draws.reshape(len(draws), len(WAYS), -1))


def found(work, name, ks):
    parts = []
    for k in ks:
        with np.load(work / name / "lists" / f"{k}.npz") as d:
            assert tuple(d["ways"]) == WAYS
            parts.append((*(np.stack([d[f"{what}-{n}"] for n in range(len(WAYS))], 1) for what in ("right", "places")), d["wanted"], d["orders"], d["users"]))
    return Found(*(np.concatenate(c) for c in zip(*parts))).drawn()


def change(x, way, kinds=slice(None)):
    """The change of a way's right items over 0.7.0's, over all of these: its value and draws of it."""
    def of(sums):
        return (sums[..., WAYS.index(way), kinds].sum(-1) - sums[..., 0, kinds].sum(-1)) / sums[..., 0, :].sum(-1)
    return of(x.right.sum(0)), of(x.draws)


def said(value, draws):
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return f"{value:+.1%} ({lo:+.1%} to {hi:+.1%})"


def shop_table(shops_):
    """A line for each shop and way."""
    out = ["| Shop | Requests | Way | Right of 100 requests | never bought | " + f"1 to {FEW} times | more often | Change of all over 0.7.0 | of those bought more often, over all | Places in 100 for the never bought |", "|---" * 10 + "|"]
    for name, x in shops_.items():
        for n, way in enumerate(WAYS):
            r = x.right[:, n].sum(0) * 100 / len(x.right)
            more = [said(*change(x, way)), said(*change(x, way, slice(2, None)))] if n else ["", ""]
            out.append(f"| {name} | {len(x.right):,} | {way} | {r.sum():.2f} | " + " | ".join(f"{v:.3f}" for v in r[:2]) + f" | {r[2]:.2f} | {more[0]} | {more[1]} | {x.places[:, n, 0].sum() / len(x.right) * 10:.1f} |")
    return out


def beside(work, x, which):
    """What stands beside the ways and in no rule: the best sellers, for the customers of the ways and for those without an order, and the model in place of the words."""
    out = ["", "## The best sellers of 14 days, and customers without an order, who are shown them", "", "| Shop | Right of 100 requests, of customers who had bought | Requests without an order | Right of 100, as 0.7.0 | if the bundle knows the items for sale | Change |", "|---" * 6 + "|"]
    for name, ks in half(work, which).items():
        parts = [np.load(work / name / "lists" / f"{k}-sellers.npz") for k in ks]
        known, before, after = (np.concatenate([d[what] for d in parts]).sum(1) for what in ("known-0", "came-0", "came-1"))
        drawn = sh.resampled([before.astype(float), after.astype(float)], [u for d in parts for u in d["strangers"].tolist()])
        out.append(f"| {name} | {known.mean() * 100:.2f} | {len(before):,} | {before.mean() * 100:.2f} | {after.mean() * 100:.2f} | {said(after.sum() / before.sum() - 1, drawn[:, 1] / drawn[:, 0] - 1)} |")
    if which == "choose":
        out += ["", f"## The column by all-MiniLM-L6-v2 in place of the words", "", "| Shop | Right of 100 requests, by words | by the model | never bought, by words | by the model | The model over the words, all right items |", "|---" * 6 + "|"]
        for name in MARKED:
            right = np.concatenate([np.load(work / name / "lists" / f"{k}-model.npz")["right"] for k in half(work, which)[name]])
            words_, n = x[name].right[:, WAYS.index(COLUMN)], len(right)
            drawn = sh.resampled([words_.sum(1).astype(float), right.sum(1).astype(float)], x[name].users.tolist())
            out.append(f"| {name} | {words_.sum() * 100 / n:.2f} | {right.sum() * 100 / n:.2f} | {words_[:, 0].sum() * 100 / n:.3f} | {right[:, 0].sum() * 100 / n:.3f} | {said(right.sum() / words_.sum() - 1, drawn[:, 1] / drawn[:, 0] - 1)} |")
    return out


def texts_apart(work, out):
    """What the ways find in August 2018 by the texts of that year and by those of 2023."""
    text = ["# What the texts of 2023 know of the future", "", f"`arrivals.py texts` at {sh.head()}: 28 days from 2018-08-01 at two of the shops that choose. Items that the crawl of 2018 lacks have no words in either.", "",
            "| Shop | Requests | Items with words | whose name is the same in both | Way | Change of the right items over 0.7.0, by the texts of 2018 | by those of 2023 | Never bought items right, by 2018 | by 2023 |", "|---" * 9 + "|"]
    for name in CRAWLED:
        a, b = (dict(np.load(work / name / "lists" / f"in-2018-by-{year}.npz")) for year in ("2018", "2023"))
        for n, way in enumerate(WAYS):
            changes = []
            for d in (a, b):
                x, y = (d[f"right-{m}"].sum(1).astype(float) for m in (0, n))
                drawn = sh.resampled([x, y], d["users"].tolist())
                changes.append(said(y.sum() / x.sum() - 1, drawn[:, 1] / drawn[:, 0] - 1) if n else "")
            text.append(f"| {name} | {len(a['users']):,} | {a['covered']:.0%} | {a['alike']:.0%} | {way} | {' | '.join(changes)} | {a[f'right-{n}'][:, 0].sum()} | {b[f'right-{n}'][:, 0].sum()} |")
    sh.write(out, text)


def choose(work, out):
    """D361's choice."""
    x = {name: found(work, name, ks) for name, ks in half(work, "choose").items()}
    text = ["# Ways to show items that nobody has bought: the half that chooses", "", f"`arrivals.py choose` at {sh.head()}.", "", *shop_table(x), "", "| Way | " + " | ".join(("`uci`", "`electronics`", "Amazon's, the mean", "The mean of the three", "never bought items right, for 100 requests, the mean of the three")) + " | |", "|---" * 7 + "|"]
    amazon, gains = [n for n in x if n not in SHOPS], {}
    for n, way in enumerate(WAYS[1:], 1):
        one = {name: change(v, way) for name, v in x.items()}
        three = [one["uci"], one["electronics"], tuple(np.mean([one[a][j] for a in amazon], 0) for j in (0, 1))]
        mean = tuple(np.mean([c[j] for c in three], 0) for j in (0, 1))
        never = np.mean([x["uci"].right[:, n, 0].mean(), x["electronics"].right[:, n, 0].mean(), np.mean([x[a].right[:, n, 0].mean() for a in amazon])]) * 100
        refused = any(np.percentile(d, 97.5) < 0 for _, d in three)
        if way != LAST and not refused:
            gains[way] = mean[0]
        text.append(f"| {way} | " + " | ".join(said(*c) for c in (*three, mean)) + f" | {never:.3f} | {'the simple method' if way == LAST else 'refused' if refused else ''} |")
    taken = next((way for way in WAYS if way in gains and gains[way] >= max(gains.values()) - .005), None)
    sh.write(out, [*text, "", f"**Taken: {taken or 'none'}.**", *beside(work, x, "choose")])


# The check


SIZE_OF = .01  # a gain and a loss that count
TO_WIN, APART = ("electronics", "jewelry to its end"), "pakistan to its end"  # where D360 finds over 2% to win, and a shop of another kind, most of whose items are sold once or twice


def of_customers(x, k):
    """What was found for the requests k alone."""
    return x._replace(right=x.right[k], places=x.places[k], wanted=x.wanted[k], orders=x.orders[k], users=x.users[k]).drawn()


def check(work, way, out):
    """D361's check of the way that choose took."""
    x = {name: found(work, name, ks) for name, ks in half(work, "check").items()}
    x["X5"] = Found(*map(np.concatenate, zip(*(x.pop(name)[:-1] for name in PARTS)))).drawn()  # one shop
    n, amazon = WAYS.index(way), [name for name in x if of_reviews(name)]
    groups = {"all": slice(None), "with one order": 1, "with several": 2}
    changes = {}
    for name, v in x.items():
        for who, orders_ in groups.items():
            some = v if who == "all" else of_customers(v, v.orders == 1 if orders_ == 1 else v.orders > 1)
            changes[name, who] = change(some, way)
        changes[name, "items bought more often"] = change(v, way, slice(2, None))
    upper = 100 - 10 / len(changes)  # they share one chance in ten
    lost = {key: c for key, c in changes.items() if c[0] <= -SIZE_OF and np.percentile(c[1], upper) < 0}
    held = []
    for names in (TO_WIN, (APART,)):
        gain = tuple(np.mean([changes[name, "all"][j] for name in names], 0) for j in (0, 1))
        held.append((f"the {'mean ' * (len(names) > 1)}change at {' and '.join(names)}{', by itself' * (len(names) == 1)}", said(*gain), gain[0] >= SIZE_OF and np.percentile(gain[1], 2.5) > 0))
    held.append((f"fewer right items for certain, of {len(changes)} changes", "; ".join(f"{name}, {who}: {said(*c)}" for (name, who), c in lost.items()) or "none", not lost))
    for other in (LAST, *((KNOWN,) if way in (VECTOR, COLUMN) else ())):
        for what, names in (("the shops", [name for name in x if name not in (*amazon, APART)]), ("Amazon's", amazon)):
            m = WAYS.index(other)
            draws = np.mean([x[name].draws[:, n, 0] - x[name].draws[:, m, 0] for name in names], 0) * 100
            lo, hi = np.percentile(draws, [2.5, 97.5])
            value = np.mean([(x[name].right[:, n, 0] - x[name].right[:, m, 0]).mean() for name in names]) * 100
            held.append((f"never bought items right for 100 requests, less those of \"{other}\", the mean of {what}", f"{value:+.3f} ({lo:+.3f} to {hi:+.3f})", lo > 0))
    sh.write(out, ["# Ways to show items that nobody has bought: the check", "", f"`arrivals.py check` at {sh.head()}, of the way \"{way}\".", "", "| Line | | holds |", "|---" * 3 + "|", *(f"| {what} | {value} | {'yes' if ok else '**no**'} |" for what, value, ok in held),
                   "", *shop_table(x), "", "## By how often the customer had bought", "", "| Shop | " + " | ".join(groups) + " |", "|---" * 4 + "|", *(f"| {name} | " + " | ".join(said(*changes[name, who]) for who in groups) + " |" for name in x), *beside(work, x, "check")])


MIDDLE = {"uci": 38, "electronics": 16, "cosmetics": 5, PARTS[0]: 0, "jewelry to its end": 40, "pakistan to its end": 40}  # a bundle of each shop that checks


def crowded(a):
    """For the customers of a bundle, by 0.7.0's sources and by the column's: how many candidates they have, how many right items are among these, and how many among those that the ranker sees. No ranker is taught."""
    (name, k), work = a
    p.SPAN = span(name)
    b = bundle(name, work, starts_of(name, work)[k], k % 3 + 1, True)
    rows, both, out = b.known + b.week, tables(b, words_of(said_of(name, work, b))), []
    side = p.Side(vectors(name, work, b)[1], build.BASELINE_ALS["regularization"], fresh.State(rows, b.ix, p.YEAR), {n: (how, table) for n, (how, _, table) in both.items()}, used=LIKENESS.sources)
    x = p.Asked(p.Case(rows, [b.T], True), 0, rows, b.ix, True)
    asks = [r for r, hist in enumerate(x.hists) if len(hist)]
    for r, (ids, bits, *_) in zip(asks, side.ask([(x.hists[r], x.ts[r], x.times[r]) for r in asks])):
        want = np.isin(ids, list(x.wanted[r]))
        out.append([n for way in (COLUMNS, LIKENESS) for n in ((bits & way.sources > 0).sum(), want[bits & way.sources > 0].sum(), want[way.rows(bits)].sum())])
    return name, len(out), np.mean(out, 0)


def limit(work, out, jobs):
    """Why the column loses where it does."""
    with ProcessPoolExecutor(jobs, max_tasks_per_child=1) as pool:
        lines = [f"| {name} | {n:,} | {x[0]:.0f} | {x[3]:.0f} | " + " | ".join(f"{100 * v:.1f}" for v in x[[1, 4, 2, 5]]) + f" | {x[5] / x[2] - 1:+.1%} |" for name, n, x in pool.map(crowded, [(at, work) for at in MIDDLE.items()])]
    sh.write(out, ["# What the likest items push out of the ranker's candidates", "", f"`arrivals.py limit` at {sh.head()}: one bundle of each shop that checks, counted after the check to say why the column loses there. The ranker sees {build.RANKER_ROWS} candidates at most. Right items are those of 100 requests.", "",
                   "| Shop | Requests | Candidates of a request, 0.7.0 | with the likest 200 | Right among all, 0.7.0 | with the likest 200 | Right among those that the ranker sees, 0.7.0 | with the likest 200 | Change of these |", "|---" * 9 + "|", *lines])


def widths(work, out):
    """How wide the intervals of the check's first lines will be, before anything of it is read, by weeks that were read before: those of `electronics` that choose, and the last 24 of `jewelry` and `pakistan` before the days that are unread. The check has twice as many of `jewelry`. It says how many right items 0.7.0 has there and half the width of each way's interval, and no change of any way."""
    x = {name: found(work, name, ks) for name, ks in half(work, "widths").items()}

    def half_width(name, way):
        draws = change(x[name], way)[1]
        return (np.percentile(draws, 97.5) - np.percentile(draws, 2.5)) / 2 / (2 ** .5 if name == "jewelry" else 1)
    lines = [f"| {name} | {len(v.right):,} | {v.right[:, 0].sum():,} | " + " | ".join(f"{half_width(name, way):.1%}" for way in WAYS[1:]) + " |" for name, v in x.items()]
    both = [f"{np.hypot(*(half_width(name, way) for name in ('electronics', 'jewelry'))) / 2:.1%}" for way in WAYS[1:]]
    sh.write(out, ["# How wide the intervals of the check will be", "", f"`arrivals.py widths` at {sh.head()}: half the width of the 95% interval of the change of the right items over 0.7.0's, on weeks that were read before. The check has as many weeks of electronics and pakistan and twice as many of jewelry, whose width is divided by the root of 2 here.", "",
                   "| Shop | Requests | Right items of 0.7.0 | " + " | ".join(WAYS[1:]) + " |", "|---" * (len(WAYS) + 2) + "|", *lines, "| the mean of electronics and jewelry | | | " + " | ".join(both) + " |"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=("orders", "ceiling", "ask", "choose", "check", "early", "texts", "widths", "limit"))
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("rest", nargs="*")
    p.add_argument("--jobs", type=int, default=3)
    a = p.parse_args()
    if a.step == "orders":
        for name in a.rest or SETS:
            orders(name, a.work)
            if name != "olist":  # whose customers do not come back, so nobody there can be asked for
                (texts if name in CATEGORIES else described)(name, a.work)
            if name in GOODS:
                cut(name, a.work)
    elif a.step == "ceiling":
        ceiling(a.work, pathlib.Path(*a.rest))
    elif a.step == "ask":
        ask(a.work, *a.rest, a.jobs)
    elif a.step == "early":
        for name in CRAWLED:
            texts_of_2018(name, a.work)
        with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as pool:
            list(pool.map(early, [(name, year, a.work) for name in CRAWLED for year in ("2018", "2023")]))
    elif a.step == "check":
        check(a.work, a.rest[0], pathlib.Path(a.rest[1]))
    elif a.step == "texts":
        texts_apart(a.work, pathlib.Path(*a.rest))
    elif a.step == "widths":
        widths(a.work, pathlib.Path(*a.rest))
    elif a.step == "limit":
        limit(a.work, pathlib.Path(*a.rest), a.jobs)
    else:
        choose(a.work, pathlib.Path(*a.rest))


if __name__ == "__main__":
    main()
