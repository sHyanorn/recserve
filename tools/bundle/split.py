"""Write the three split files build.py reads from one CSV of a shop's events.

usage: split.py CSV DATA [--category C] [--for-sale FILE]
                [--user-column NAME] [--item-column NAME] [--time-column NAME]

CSV has a header and a row per event with a user, an item and a time, in any
columns: the usual names (NAMES) are found, others are named. Times are ISO
8601, with a zone or without one, then taken as UTC, or epoch seconds or
milliseconds, all rows in one form. Left out, and counted, are rows without a
user, rows of items that FILE, a CSV with the item column, does not list, and
rows that repeat another's user, item and time. The others go, by time, the
oldest 80% to DATA/C.train.csv.gz, the next 10% to C.valid.csv.gz and the
newest 10% to C.test.csv.gz, rows of one time to one file (D091). It prints
the commands that build a bundle from them and serve it.

What it cannot read ends it with the file, the line, what was found and what
is expected, before it writes anything, and it never overwrites a file.
"""

import argparse
import csv
import datetime
import gzip
import io
import json
import os
import re
import shlex
import sys
import time

COLUMNS = ["user_id", "parent_asin", "rating", "timestamp"]  # build.py's
GOLDEN_CASES = 20  # build.py's: the users of the newest file it needs in the oldest too
RETENTION_DAYS, STREAM_DAYS = 365, 14  # of the commands printed
DAY = 86_400_000

# The names a column is found by, compared without case, spaces and punctuation.
NAMES = {
    "user": ["user", "user_id", "customer", "customer_id", "client", "client_id", "visitor", "visitor_id", "buyer_id",
             "shopper_id", "member_id", "account_id"],
    "item": ["item", "item_id", "product", "product_id", "sku", "stock_code", "article", "article_id", "parent_asin", "asin"],
    "time": ["time", "timestamp", "ts", "date", "datetime", "event_time", "created_at", "order_date", "invoice_date",
             "purchase_date"],
}
# What databases and data frames write for a missing user.
NO_USER = {"", "null", "nan", "none", r"\n"}
# The earliest time taken, 1990-01-01 in ms. Up to a day from now, no number is a time both in seconds and in
# milliseconds, and a date written as digits, as 20251231 or 202512312359, is neither.
FIRST = 631_152_000_000
EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.UTC)
SECONDS, MILLISECONDS = "epoch seconds", "epoch milliseconds"
ZONE, NO_ZONE = "ISO 8601 with a zone", "ISO 8601 without a zone, taken as UTC"


def now_ms():
    return int(time.time() * 1000)


def iso(ts):
    return (EPOCH + datetime.timedelta(milliseconds=ts)).strftime("%Y-%m-%d %H:%M:%S")


def plain(name):
    return re.sub(r"[\W_]", "", name).lower()


def rows_of(path):
    """The header of the CSV at path, then each row that is not blank, with the number of its last line."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = csv.reader(f, strict=True)
        try:
            yield 1, next(lines, [])
            for row in lines:
                if row:
                    yield lines.line_num, row
        except csv.Error as e:
            sys.exit(f"{path} line {lines.line_num}: {e}; want CSV")
        except UnicodeDecodeError:
            with open(path, "rb") as raw:
                for n, line in enumerate(raw, 1):
                    try:
                        line.decode("utf-8")
                    except UnicodeDecodeError as e:
                        sys.exit(f"{path} line {n}: byte {line[e.start]:#04x} is not UTF-8; want a file in UTF-8")
            raise


def find_columns(path, head, named):
    """The index in head of each column of named, a dict from user, item or time to the name given or None."""
    found, missing = {}, []
    for what, name in named.items():
        if name is not None:
            if name not in head:
                sys.exit(f"{path} line 1: no column {name!r} in {','.join(head)!r}")
            found[what] = head.index(name)
            continue
        usual = {plain(n) for n in NAMES[what]}
        at = [i for i, n in enumerate(head) if plain(n) in usual]
        if len(at) > 1:
            sys.exit(f"{path} line 1: {' and '.join(repr(head[i]) for i in at)} could {'both' if len(at) == 2 else 'all'} "
                     f"be the {what}; name one with --{what}-column, {what.upper()}_COLUMN of make split")
        if at:
            found[what] = at[0]
        else:
            missing.append(what)
    if missing:
        what = [f"the {w}" for w in missing]
        sys.exit(f"{path} line 1: no column for {' and '.join([', '.join(what[:-1]), what[-1]] if what[1:] else what)} in "
                 f"{','.join(head)!r}; want one such as {', '.join(n for w in missing for n in NAMES[w])}, or name it with "
                 f"{' and '.join(f'--{w}-column' for w in missing)}, {' and '.join(f'{w.upper()}_COLUMN' for w in missing)} of make split")
    return found


def read_time(text, last):
    """The time text gives in ms and the form it is in, or None if it is in none or not between FIRST and last."""
    text = text.strip()
    if re.fullmatch("[0-9]+", text):
        for form, unit in ((SECONDS, 1000), (MILLISECONDS, 1)):
            if FIRST <= int(text) * unit <= last:
                return int(text) * unit, form
        return None
    try:
        t = datetime.datetime.fromisoformat(re.sub(" UTC$", "+00:00", text))
        form = ZONE if t.tzinfo else NO_ZONE
        ts = (t if t.tzinfo else t.replace(tzinfo=datetime.UTC)) - EPOCH
    except (ValueError, OverflowError):
        return None
    ts //= datetime.timedelta(milliseconds=1)
    return (ts, form) if FIRST <= ts <= last else None


def cuts(times):
    """The indices in times, sorted and of three or more values, at which the second and the third file start: each
    where the time changes, as near 80% and 90% of the rows as that allows."""
    ends = [k for k in range(1, len(times)) if times[k - 1] < times[k]]
    first = min(ends[:-1], key=lambda k: abs(k - 0.8 * len(times)))
    return first, min((k for k in ends if k > first), key=lambda k: abs(k - 0.9 * len(times)))


def commands(data, category):
    """The commands that build a bundle from the files and serve it with all three in the histories."""
    q = shlex.quote
    preload = ",".join(f"{data}/{category}.{name}.csv.gz" for name in ("train", "valid", "test"))
    return f"""\
make bundle DATA={q(data)} CATEGORY={q(category)} ENCODER=onnx RANKER=1 STREAM={STREAM_DAYS} RECENCY=1 RETENTION={RETENTION_DAYS}
make build
bin/gateway -bundle {q(data)}/bundle/<version> -history-retention {RETENTION_DAYS * 24}h \\
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \\
  -preload {q(preload)}
"""


def write(paths, files):
    """Writes the rows of each file; if one fails, those written go too."""
    made = []
    try:
        for path, rows in zip(paths, files):
            with open(path, "xb") as raw:
                made.append(path)
                with (gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as z,
                      io.TextIOWrapper(z, encoding="utf-8", newline="") as f):
                    w = csv.writer(f, lineterminator="\n")
                    w.writerow(COLUMNS)
                    w.writerows((user, item, 1, ts) for ts, user, item in rows)
    except BaseException:
        for path in made:
            os.remove(path)
        raise


def main(argv):
    p = argparse.ArgumentParser(description="Write the three split files build.py reads from one CSV of a shop's events.")
    p.add_argument("csv", metavar="CSV")
    p.add_argument("data", metavar="DATA", help="the directory of the three files, made if it is not there")
    p.add_argument("--category", default="Shop", help="the name the three files start with, Shop by default")
    p.add_argument("--for-sale", metavar="FILE", help="a CSV with the item column: rows of items it does not list are left out")
    for what in NAMES:
        p.add_argument(f"--{what}-column", metavar="NAME", help=f"the column of the {what}, if it has none of the usual names")
    a = p.parse_args(argv)

    names = ["train", "valid", "test"]
    paths = [f"{a.data}/{a.category}.{name}.csv.gz" for name in names]
    for path in paths:
        if os.path.lexists(path):
            sys.exit(f"{path} exists; want a DATA without it, as nothing is overwritten")

    for_sale = None
    if a.for_sale:
        rows = rows_of(a.for_sale)
        _, head = next(rows)
        at = find_columns(a.for_sale, head, {"item": a.item_column if a.item_column in head else None})["item"]
        for_sale = set()
        for n, row in rows:
            if len(row) != len(head):
                sys.exit(f"{a.for_sale} line {n}: {len(row)} fields; want {len(head)}, as in line 1")
            for_sale.add(row[at])

    now = now_ms()
    lines = rows_of(a.csv)
    _, head = next(lines)
    col = find_columns(a.csv, head, {"user": a.user_column, "item": a.item_column, "time": a.time_column})
    total = no_user = repeats = 0
    gone, form, kept = [], None, set()
    for n, row in lines:
        def refuse(msg):
            sys.exit(f"{a.csv} line {n}: {msg}")

        total += 1
        if len(row) != len(head):
            refuse(f"{len(row)} fields; want {len(head)}, as in line 1")
        user, item, when = (row[col[what]] for what in ("user", "item", "time"))
        if user.strip().lower() in NO_USER:
            no_user += 1
            continue
        if not item.strip():
            refuse(f"the item, {head[col['item']]!r}, is {item!r}; want an item ID")
        if for_sale is not None and item not in for_sale:
            gone.append(item)
            continue
        got = read_time(when, now + DAY)
        if got is None:
            refuse(f"the time, {head[col['time']]!r}, is {when!r}; want ISO 8601, as 2025-03-02T08:26:00Z, or epoch seconds or "
                   "milliseconds, between 1990 and a day from now")
        ts, this = got
        if form not in (None, this):
            refuse(f"the time {when!r} is {this}, and the rows before it have {form}; want one form in the file")
        form = this
        if (ts, user, item) in kept:
            repeats += 1
        kept.add((ts, user, item))

    if not kept:
        sys.exit(f"{a.csv}: no row is left of {total}: {no_user} have no user and {len(gone)} an item that is not for sale")
    rows = sorted(kept)
    times = [ts for ts, _, _ in rows]
    if len(set(times)) < 3:
        sys.exit(f"{a.csv}: the rows left have {len(set(times))} different times; want 3 or more, one for each file")
    first, second = cuts(times)
    files = [rows[:first], rows[first:second], rows[second:]]
    # What the build reads of the oldest file for its golden cases, with the retention of the commands below.
    last = files[1][-1][0]
    returning = {user for ts, user, _ in files[0] if ts > last - RETENTION_DAYS * DAY}
    known = [user for _, user, _ in files[2] if user in returning]
    if len(set(known)) < GOLDEN_CASES:
        between = (last - files[1][0][0]) // DAY
        sys.exit(f"{a.csv}: {len(set(known))} users of the newest 10% have events in the oldest 80% within the {RETENTION_DAYS} days "
                 f"up to {iso(last)}; the build needs {GOLDEN_CASES}"
                 + (f". The rows between them span {between} days: export fewer years" if between > RETENTION_DAYS // 2 else ""))

    print(f"{a.csv}: {total} rows; " + ", ".join(f"{what} in {head[col[what]]!r}" for what in NAMES))
    print(f"times read as {form}")
    print(f"left out: {no_user} rows without a user")
    if for_sale is None:
        print("left out: no rows by item: without --for-sale, FOR_SALE of make split, every item in the file can be recommended")
    else:
        print(f"left out: {len(gone)} rows of {len(set(gone))} items that {a.for_sale} does not list")
    print(f"left out: {repeats} rows that repeat another row's user, item and time")
    print(f"kept: {len(rows)} rows of {len({u for _, u, _ in rows})} users and {len({i for _, _, i in rows})} items, "
          f"{iso(times[0])} to {iso(times[-1])} UTC")
    if (age := (now - times[-1]) // DAY) >= STREAM_DAYS:
        print(f"note: the newest event is {age} days old, and a request at today's time reads what sold in the last {STREAM_DAYS} "
              f"days and its user's last {RETENTION_DAYS}; export again, or give each request a \"ts\" just after that event")

    os.makedirs(a.data, exist_ok=True)
    write(paths, files)
    print()
    for path, part, which in zip(paths, files, ("oldest", "next", "newest")):
        print(f"{path}: {len(part)} rows, the {which} {len(part) / len(rows):.1%}, to {iso(part[-1][0])}")
    print("\nBuild the bundle, serve it with <version>, the last line that make bundle prints, and ask for a returning customer:\n")
    print(commands(a.data, a.category), end="")
    print("curl -s localhost:8080/v1/recommend -d " + shlex.quote(json.dumps({"user_id": known[-1], "k": 10}, separators=(",", ":"))))


if __name__ == "__main__":
    main(sys.argv[1:])
