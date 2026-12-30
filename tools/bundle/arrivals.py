"""Items that nobody, or hardly anybody, has bought yet: how much of what
customers buy goes to them (docs/DECISIONS.md, D360).

usage: arrivals.py orders WORK [NAME...]
       arrivals.py ceiling WORK OUT

NAME is one of SETS. orders downloads a set and keeps the customer, the item
and the time of each purchase in WORK, and of Amazon's items the texts. ceiling builds nothing: from the middle
of a set on, a year at most, it takes each week and counts how many of its
purchases go to items that nobody had bought before the week, and to those with
1 to FEW purchases, for all purchases and for those of an item that the
customer had not had. Of `jewelry` and `pakistan` it takes no day on which D261
may judge lists, and of X5 no customer whose ID leaves 15 to 19 (D263). A review
of Amazon stands for a purchase, so the second table says what the first makes
of a shop's orders if one purchase in so many is known, and the third how long
Amazon's items had been there before their first review. OUT must not exist. It
needs three packages more: uv run --with pyarrow==22.0.0 --with openpyxl==3.1.5
--with orjson==3.11.4. None of what WORK holds enters the repository.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import contextlib
import datetime
import hashlib
import itertools
import re
import subprocess
import zipfile
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import again
import fresh
import shape
import short_histories as sh
import shops

import numpy as np

with contextlib.suppress(ImportError):  # not in uv.lock: the counts, which the tests hold, do without
    import orjson
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.csv as csv
    import pyarrow.parquet as pq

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
    schema = pa.schema([("item", pa.string()), ("name", pa.string()), ("category", pa.string()), ("brand", pa.string()), ("price", pa.float64()), ("there", pa.int64())])
    with pq.ParquetWriter(path.with_suffix(".new"), schema) as f:
        while lines := list(itertools.islice(pipe.stdout, 100_000)):
            rows = [(r["parent_asin"], r["title"], " > ".join(r["categories"]), r["store"], r["price"] if isinstance(r["price"], (int, float)) else None, there(r["details"])) for r in map(orjson.loads, lines)]
            f.write_table(pa.table([pa.array(c, t) for c, t in zip(zip(*rows), schema.types)], schema=schema))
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
    fours = [kinds[0][k:k + 4].sum() / n[k:k + 4].sum() for k in range(len(n) % 4, len(n), 4)]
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


def main():
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=("orders", "ceiling"))
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("rest", nargs="*")
    a = p.parse_args()
    if a.step == "orders":
        for name in a.rest or SETS:
            orders(name, a.work)
            if name in CATEGORIES:
                texts(name, a.work)
    else:
        ceiling(a.work, pathlib.Path(*a.rest))


if __name__ == "__main__":
    main()
