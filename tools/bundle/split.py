"""Write the three split files build.py reads from one CSV of a shop's events.

usage: split.py CSV DATA [--category C] [--for-sale FILE [--whole-list]] [--last DIR [--since MS]]
                [--user-column NAME] [--item-column NAME] [--time-column NAME]
                [--quantity-column NAME] [--time-format FORMAT] [--timezone ZONE]

CSV has a header and a row per event with a user, an item and a time, in any
columns: the usual names (NAMES) are found, others are named. Times are ISO
8601, epoch seconds or milliseconds, or in the FORMAT given, as strptime reads
it, all rows in one form; one without a zone is taken in ZONE, UTC by default. Left out, and counted, are rows without a
user, rows with a quantity of 0 or below, if there is a column of quantities, rows of
items that FILE, a CSV with the item column, does not list, and
rows that repeat another's user, item and time. A row whose quantity is no
number is kept, counted and named (D110). Blanks around IDs are dropped. The others go, by time, the
oldest 80% to DATA/C.train.csv.gz, the next 10% to C.valid.csv.gz and the
newest 10% to C.test.csv.gz, rows of one time to one file (D091). What FILE
left out is counted in C.left-out.json, for the build (D174), and what it lists
stands there for --since (D430). It prints
the commands that build a bundle from them and serve it, those of the images
if RECSERVE_IMAGES names them, as in the image of the bundle tools (D096).
It ends if FILE lacks a fifth of the items sold in the last 30 days, which is
right only with --whole-list, or if an item is several in one cell (D174).
Of each item that has a name, in FILE or in a column of CSV, it writes that to
C.names.tsv, for the report of weekly.sh (D302).
With --last DIR, which holds the three files of the last export, it counts how
many of their rows from this export's first on are here again, and ends if they
are under LEAST, or if a day lost half of its customers, or days together that
have too few: then this export lacks orders, or writes a customer, an item or a
time another way (D154, D174). It ends too if the last export had a FILE and this
one has none (D431).
C.exported holds the time at which the export ends and its zone, if that is
known, and the time at which its file was made. With --since, the first of these, CSV
holds the purchases that came as events, as ingest -purchases writes them, and the new
files are those of --last with these (D320), by the list of --last or by a new FILE (D430).

What it cannot read ends it with the file, the line, what was found and what
is expected, before it writes anything, and it never overwrites a file.
"""

import argparse
import codecs
import csv
import datetime
import errno
import gzip
import hashlib
import io
import itertools
import json
import math
import os
import re
import shlex
import shutil
import statistics
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from zoneinfo import ZoneInfo

COLUMNS = ["user_id", "parent_asin", "rating", "timestamp"]  # build.py's
GOLDEN_CASES, RANKED = 20, 10  # build.py's: the users it ranks items for, and the items for each
GUESTS = 0.05  # the share of the rows above which one user may stand for every guest; UCI Online Retail's largest has 2%
# The least share of the newest file's rows that repeat an item of their customer among the shops where "auto" had 1.10 times the right items of five
# places or more, down to a whole percent (D188, bench-results/again/repeats.md). One without that gain has 18.9%, so the share says little.
REPEATS = 0.05
BUYERS = 7  # recommend.Crowd: the users who must have bought an item, and another one, before /v1/recommend reads it of a history (D420)
READ = 0.1  # the share of the rows that are of such items below which "auto" finds less than a number (D423)
SOON = 20  # rows that repeat an item of their customer within an hour, from which on, if they are a tenth of all that repeat one, the split says so (D213)
RETENTION_DAYS, STREAM_DAYS = 365, 14  # of the commands printed
LEAST = 0.9  # the share of the last export's rows that must be here again, that of a swap's warning (D155)
CUSTOMERS = 20  # of a day in the last export, or of days together, from which on the loss of half of them ends the split (D174)
# The share of what sold in the last 30 days from which on a list for sale is taken for a part of one, here and in shopify.py: a whole one lacked 0% and
# 1%, three quarters of one 23% to 25%. Under SOLD things sold it decides nothing (D173, D174).
LACKS, SOLD = 0.2, 10
WEEKS, USUAL = 8, 10  # days without an order are named if the same weekdays of so many weeks before, or of as many as there are, have so many orders together (D300, D330)
# Days: whether an export broke off is asked if it ends so many before its file was made and goes back a year. Then the breaks that ended in the last HABIT
# days are the shop's own: a year, and 35 days by which Easter moves (D391).
SHORT, YEAR, HABIT = 3, 365, 400
# A round from events warns if under SENT of a usual week's order lines came in a week since the export, or since then if that is SOONEST days ago or more. A
# shop with under FEW_LINES in a usual week is not judged (D331).
SENT, SOONEST, FEW_LINES = 1 / 2, 3, 20
MINUTE, HOUR, DAY = 60_000, 3_600_000, 86_400_000

# The names a column is found by, compared without case, spaces and punctuation.
NAMES = {
    "user": ["user", "user_id", "customer", "customer_id", "client", "client_id", "visitor", "visitor_id", "buyer_id",
             "shopper_id", "member_id", "account_id"],
    "item": ["item", "item_id", "product", "product_id", "sku", "stock_code", "article", "article_id", "parent_asin", "asin"],
    "time": ["time", "timestamp", "ts", "date", "datetime", "event_time", "created_at", "order_date", "invoice_date",
             "purchase_date"],
    # Which a file may lack: a row with a quantity below 0 is a cancellation or a return, and one of 0 a line that went back whole.
    "quantity": ["quantity", "qty", "order_quantity", "quantity_ordered", "item_quantity", "units"],
}
# What WooCommerce's plugin Advanced Order Export calls the quantity with the returns taken off, in English and in the German, French, Spanish and Dutch of its
# published translations, which have no Italian for it (D491).
NET = ["Quantity (- Refund)", "Menge (- Rückerstattungen)", "Quantité (- Remboursement)", "Cantidad (- reembolso)", "Aantal (- terugbetaling)"]
# What a cell says of an order that its customer did not keep, in shopify.py's words and those of other shops: refunded in part is not among them (D226).
# Or that nobody has paid: pending alone is not among them, as a paid order's delivery is pending too (D452).
UNDONE = {pre + word for pre in ("", "wc-", "order ", "fully ", "fully_")
          for word in ("refunded", "refund", "returned", "return", "credit note", "chargeback", "declined", "voided", "expired", "cancelled", "canceled", "failed", "test",
                       "pending payment", "on hold", "on-hold", "unpaid")} | {"test order", "wc-pending"}
# The columns, by plain, in which one of YES says the same, and those in which a date does.
FLAGS, YES, CANCELLED = {"isrefunded", "refunded", "iscancelled", "iscanceled", "cancelled", "canceled", "istest", "test"}, {"true", "1", "yes", "y"}, {"cancelledat", "canceledat"}
# What a cell of a list for sale says of a product that customers do not see (D480).
UNSOLD = {"draft", "archived", "private", "unpublished", "inactive", "disabled", "hidden", "trash"}
# The columns that hold an item's name; one called name alone may hold a customer's or an order's in the export, and only the list's is taken (D302).
TITLES = {"description", "title", "itemname", "itemtitle", "itemdescription", "productname", "producttitle", "productdescription"}
# A column with fewer customers than FEW, each with OFTEN orders on the mean or more, or one with over half of the rows, may be a country's or a till's (D303).
FEW, OFTEN = 100, 50
LONG = 80  # characters of a name, enough to tell two products apart whose names begin alike
# A quantity, and one with a minus before it, U+2212 too, or after it, as SAP writes it, or in brackets, as accountants do.
NUMBER = r"[0-9.,]*[0-9][0-9.,]*"
MINUS = re.compile(rf"[-\u2212]\s*{NUMBER}|{NUMBER}\s*[-\u2212]|\(\s*{NUMBER}\s*\)")
# The sign by which a name of NET is told from 'Quantity Refund', the number of pieces that went back: a hyphen, a dash or a minus.
LESS = re.compile(r"\(\s*[-\u2010-\u2015\u2212]")
# What databases and data frames write for a missing value: no user, and no item.
NO_ID = {"", "null", "nan", "none", "na", r"\n"}
# A long number as a spreadsheet shows it, and saves it, in a column that is no text.
ROUNDED = re.compile(r"[0-9]([.,][0-9]+)?E\+[0-9]{2,}", re.IGNORECASE)
# The earliest time taken, 1990-01-01 in ms. Up to a day from now, no number is a time both in seconds and in
# milliseconds, and a date written as digits, as 20251231 or 202512312359, is neither.
FIRST = 631_152_000_000
EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.UTC)
SECONDS, MILLISECONDS = "epoch seconds", "epoch milliseconds"
TAKEN = ", taken as "  # ends the form of times without a zone, before the zone they are taken in


def now_ms():
    return int(time.time() * 1000)


def iso(ts):
    return (EPOCH + datetime.timedelta(milliseconds=ts)).strftime("%Y-%m-%d %H:%M:%S")


def plain(name):
    return re.sub(r"[\W_]", "", name).lower()


def rows_of(path):
    """The header of the CSV at path, then each row that is not blank, with the number of its last line."""
    try:
        with open(path, "rb") as f:
            start = f.read(4096)
    except OSError as e:
        sys.exit(f"{path}: {e.strerror.lower()}")
    if start.startswith((b"PK\x03\x04", b"\xd0\xcf\x11\xe0")):  # as .xlsx and .ods begin, and .xls
        sys.exit(f"{path} is a spreadsheet's own file, as .xlsx, and no CSV; open it and save it as CSV in UTF-8. If it is an archive, as .zip, unpack it first")
    if start[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) or b"\0" in start:
        sys.exit(f"{path} is in UTF-16; want UTF-8, as iconv -f utf-16 -t utf-8 makes")
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = csv.reader(f, strict=True)
        try:
            head = next(lines, [])
            if len(head) == 1 and (other := next((c for c in ";\t|" if c in head[0]), None)):
                sys.exit(f"{path} separates its columns with {other!r}; want commas")
            yield 1, head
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
                        sys.exit(f"{path} line {n}: byte {line[e.start]:#04x} is not UTF-8; want a file in UTF-8, "
                                 "as iconv -f cp1252 -t utf-8 makes from a spreadsheet's CSV")
            raise


def rounded(what, column, value):
    """What is wrong with the ID value of a user or an item, if a spreadsheet has rounded it, or None."""
    if ROUNDED.fullmatch(value.strip()):
        return (f"the {what}, {column!r}, is {value.strip()!r}, a number that a spreadsheet has rounded, so that different IDs become "
                "one; format the column as text and export again")


def bare(item):
    """An item without the number of pieces before it, as in '2x sku-07'."""
    return re.sub(r"^[0-9]+\s*[x×]\s+", "", item.strip(), flags=re.IGNORECASE)


def several(item, alone):
    """Whether item is two or more of alone, bare items, with nothing but marks and blanks between them. IDs hold -, _ and ., so one
    of these without a blank beside it parts nothing."""
    cuts = [m.span() for m in re.finditer(r"[\W_]+", item) if m[0].strip("-_.")]
    starts, ends = [0, *(end for _, end in cuts)], [*(start for start, _ in cuts), len(item)]
    most = {0: 0}  # the parts of item read so far, and the most items that they are
    for i, start in enumerate(starts):
        for j in range(i, len(ends)) if i in most else ():
            if not (part := bare(item[start:ends[j]])) or part in alone:
                most[j + 1] = max(most.get(j + 1, 0), most[i] + bool(part))
    return most.get(len(ends), 0) > 1


def taken_as(what, column, words):
    """That rows were taken as what, though column, which is not read, says otherwise in words, a count of each."""
    return (f"{words.total()} rows were taken as {what}, though {column!r}, a column that the split does not read, has "
            f"{', '.join(f'{word} ({n})' for word, n in words.most_common(3))}:")


def net(name):
    """Whether a column of this name is one of NET, also with qty for the quantity, in the plural or with full-width signs."""
    name = unicodedata.normalize("NFKC", name)
    return bool(LESS.search(name)) and re.sub("^qty", "quantity", plain(name)).removesuffix("s") in {plain(n).removesuffix("s") for n in NET}


def find_columns(path, head, named, option=True):
    """The index in head of each column of named, a dict from a key of NAMES to the name given or None: that of the
    quantity only if head has one. Without option the program has none to name a column with, as mail.py."""
    found, missing = {}, []
    for what, name in named.items():
        if name is not None:
            if name not in head:
                sys.exit(f"{path} line 1: no column {name!r} in {','.join(head)!r}")
            found[what] = head.index(name)
            continue
        usual = {plain(n) for n in NAMES[what]}
        at = [i for i, n in enumerate(head) if plain(n) in usual and i not in found.values()]
        if what == "quantity":  # the returns are taken off already, where another column beside it has them
            at = [i for i, n in enumerate(head) if net(n) and i not in found.values()] or at
        if len(at) > 1:
            sys.exit(f"{path} line 1: {' and '.join(repr(head[i]) for i in at)} could {'both' if len(at) == 2 else 'all'} "
                     f"be the {what}; " + (f"name one with --{what}-column, {what.upper()}_COLUMN of make split" if option else "give all but one of them another name"))
        if at:
            found[what] = at[0]
        elif what != "quantity":
            missing.append(what)
    if missing:
        what = [f"the {w}" for w in missing]
        sys.exit(f"{path} line 1: no column for {' and '.join([', '.join(what[:-1]), what[-1]] if what[1:] else what)} in "
                 f"{','.join(head)!r}; {'want one' if option else 'give the column a name'} such as {', '.join(n for w in missing for n in NAMES[w])}"
                 + (f", or name it with {' and '.join(f'--{w}-column' for w in missing)}, {' and '.join(f'{w.upper()}_COLUMN' for w in missing)} of make split" if option else ""))
    return found


def list_columns(path, head, item, option=True):
    """The places in head, that of a list for sale, of the item, its name, WooCommerce's Published, by whatever column the item is known (D480), and the categories,
    None for what it lacks. WooCommerce names the columns of its export of products in the shop's language, so in one of ID, Name, Published and Categories alone,
    or with Images behind them, they are known by their places. Five of which one has a usual name of the item are a shop's own."""
    names = [plain(name) for name in head]
    places = {name: i for i, name in enumerate(names)}
    if item is None and names[:1] == ["id"] and "published" not in places and (len(head) == 4 or len(head) == 5 and not {plain(name) for name in NAMES["item"]} & places.keys()):
        pictures = [row[4] for _, row in itertools.islice(rows_of(path), 1, None) if row[4:] and row[4].strip()]
        if 2 * sum("://" in cell for cell in pictures) < len(pictures):
            sys.exit(f"{path}: {head[4]!r}, the fifth column, holds no addresses of pictures. In WooCommerce choose ID, Name, Published, Categories and Images")
        return 0, 1, 2, 3
    woocommerce = item is None and names[:1] == ["id"] and "published" in places
    if item is None and names[:1] == ["id"] and not woocommerce and not {plain(name) for name in NAMES["item"]} & places.keys():
        sys.exit(f"{path} line 1: {','.join(head)!r} lacks the column 'Published'. In WooCommerce open Products, Export and choose the columns ID, Name, Published and "
                 "Categories, as docs/SHOPS.md says")
    at = 0 if woocommerce else find_columns(path, head, {"item": item}, option)["item"]
    title = next((i for i, name in enumerate(names) if name in TITLES | {"name"} and i != at), None)
    return at, title, places.get("published"), places.get("categories")


def on_sale(path, n, name, cell, product, first):
    """Whether cell, that of the column name, Published, at line n of the list at path, says that customers see the product. first holds what the first line of
    each product says, which stands for the blank ones of Shopify's later lines."""
    said = cell.strip()
    state = {"true": "1", "false": "0", "": first.get(product, "")}.get(said.lower(), said)
    first.setdefault(product, state)
    if state not in ("1", "0", "-1", "2"):
        sys.exit(f"{path} line {n}: {name!r} is {said!r}; want 1, 0, -1 or 2, as WooCommerce's export of products has in "
                 "Published, the third of its columns ID, Name, Published and Categories, or TRUE or FALSE. If the column says it another way, write 1 for a "
                 "product on sale and 0 for another")
    return state == "1"  # but 0 of a private product, -1 of a draft or 2 of one that waits


def unmarked(cell):
    """A cell of WooCommerce's export without the ' that it sets before what a spreadsheet would take for a formula."""
    return re.sub("^'(?=[=+@-])", "", cell)


def categories_of(cell):
    r"""The categories in a cell written as WooCommerce does, 'Clothing > Hoodies, Toys\, Games', and those above them."""
    paths = [[part.strip() for part in path.replace("\\,", ",").split(" > ")] for path in re.split(r"(?<!\\),", unmarked(cell))]
    return {" > ".join(path[: n + 1]) for path in paths for n in range(len(path))} - {""}


def read_time(text, last, fmt=None, zone=datetime.UTC):
    """The time text gives in ms, the form it is in and the date and time as written, or None if it
    cannot be read or is not between FIRST and last: a time in the strptime format fmt if one is given, else an
    epoch time or ISO 8601. A time without a zone is taken in zone, and its form says so."""
    text = text.strip()
    if fmt is None and re.fullmatch("[0-9]+", text):
        for form, unit in ((SECONDS, 1000), (MILLISECONDS, 1)):
            if FIRST <= int(text) * unit <= last:
                return int(text) * unit, form, EPOCH + datetime.timedelta(milliseconds=int(text) * unit)
        return None
    try:
        if fmt is None:
            t = datetime.datetime.fromisoformat(re.sub(" UTC$", "+00:00", text))
            form = "ISO 8601 with a zone" if t.tzinfo else "ISO 8601 without a zone"
        else:
            t, form = datetime.datetime.strptime(text, fmt), repr(fmt)
        if t.tzinfo is None:
            t, form = t.replace(tzinfo=zone), f"{form}{TAKEN}{zone}"
        ts = (t - EPOCH) // datetime.timedelta(milliseconds=1)
    except (ValueError, OverflowError):
        return None
    return (ts, form, t) if FIRST <= ts <= last else None


def readings(text):
    """What a date such as 12/1/2010 8:26 can mean, each with the format to name for it, or None for another text: day
    and month come in either order, and a file does not say in which."""
    text = text.strip()
    m = re.fullmatch(r"\d{1,2}([/.-])\d{1,2}\1(\d{4}|\d\d)(\s+\d{1,2}:\d\d(:\d\d)?((\s?)[AaPp][Mm])?)?", text)
    if not m:
        return None
    sep, year, clock, seconds, half, space = m.groups()
    rest = f"{sep}%{'Y' if len(year) == 4 else 'y'}"
    if clock:
        rest += f" %{'I' if half else 'H'}:%M" + (":%S" if seconds else "") + (space + "%p" if half else "")
    out = []
    for order, fmt in (("month first", f"%m{sep}%d{rest}"), ("day first", f"%d{sep}%m{rest}")):
        try:
            out.append(f"{order}, {datetime.datetime.strptime(text, fmt)}, with {fmt!r}")
        except ValueError:
            pass
    return ", or ".join(out) or None


def cuts(times):
    """The indices in times, sorted and of three or more values, at which the second and the third file start: each
    where the time changes, as near 80% and 90% of the rows as that allows."""
    ends = [k for k in range(1, len(times)) if times[k - 1] < times[k]]
    first = min(ends[:-1], key=lambda k: abs(k - 0.8 * len(times)))
    return first, min((k for k in ends if k > first), key=lambda k: abs(k - 0.9 * len(times)))


def bought_again(rows, newest):
    """The share of the rows newest whose item their customer had bought at an earlier time in rows, (time, user, item) by time."""
    first = {}
    for ts, user, item in rows:
        first.setdefault((user, item), ts)
    return sum(first[user, item] < ts for ts, user, item in newest) / len(newest)


def read_share(rows):
    """The share of rows, (time, user, item), that are of items which BUYERS users bought."""
    buyers = defaultdict(set)
    for _, user, item in rows:
        if len(buyers[item]) < BUYERS:  # so that it takes memory by the items and not by the rows
            buyers[item].add(user)
    return sum(len(buyers[item]) == BUYERS for _, _, item in rows) / len(rows)


def lines_of_one_order(rows):
    """How many of rows, (time, user, item) by time, hold an item that their user had bought before, and how many of these within an hour of it."""
    last, again, soon = {}, 0, 0
    for ts, user, item in rows:
        if (before := last.get((user, item))) is not None:
            again += 1
            soon += ts - before <= DAY // 24
        last[user, item] = ts
    return again, soon


def best_sellers_alone(rows):
    """What to say of the customers of whose purchases a gateway reads nothing, since none of these products has BUYERS customers behind it, counted as the gateway does:
    who bought it within five lines of another one, the later of the two in the last year and the earlier at most a year before (D420). rows are (time, user, item) in order."""
    year, lines, behind = RETENTION_DAYS * DAY, {}, {}
    for ts, user, item in rows:
        before = lines.setdefault(user, [])
        for t, other in before[-5:] if ts > rows[-1][0] - year else ():
            if other != item and t >= ts - year:
                behind.setdefault(item, set()).add(user)
                behind.setdefault(other, set()).add(user)
        before.append((ts, item))
    had = [items for user in lines if (items := {item for ts, item in lines[user] if ts > rows[-1][0] - year})]
    alone = sum(all(len(behind.get(item, ())) < BUYERS for item in items) for items in had)
    said = f"{alone} of the {len(had)} customers of the last {RETENTION_DAYS} days bought no product that {BUYERS} customers bought, so their lists without own are the best sellers"
    return f"note: {said}. That is most of them: for new products a shelf of best sellers does as well, until more buy the same ones" if 2 * alone > len(had) else said


def customers_elsewhere(path, head, at, others):
    """The column of others in the CSV at path that looks most like the customers', with how many values it has and three of them, or None: one with
    more values than the column at, a tenth of them at two times or more, and few in the rows of one time, where an order has one customer and many items."""
    first, back, together, rows_at = {i: {} for i in others}, {i: set() for i in others}, {i: set() for i in others}, Counter()
    lines, read = rows_of(path), set()
    next(lines)
    for _, row in lines:
        when = row[at["time"]]
        rows_at[when] += 1
        read.add(row[at["user"]])
        for i in others:
            if (value := row[i].strip()).lower() not in NO_ID:
                if first[i].setdefault(value, when) != when:
                    back[i].add(value)
                together[i].add((when, value))
    more = rows_at.total() - len(rows_at)  # the rows beside the first of each time
    found = [(len(first[i]), i) for i in others if len(first[i]) > 2 * len(read) and 10 * len(back[i]) >= len(first[i]) and 2 * (len(together[i]) - len(rows_at)) < more]
    if not found:
        return None
    n, i = max(found)
    return head[i], n, list(first[i])[:3]


def no_customers(path, head, at, others, rows):
    """What to say if the customers of rows, (time, user, item) in order, look like none, or None (D303)."""
    users, orders = Counter(user for _, user, _ in rows), sum(1 for _ in itertools.groupby(rows, key=lambda row: row[:2]))
    most, count = users.most_common(1)[0]
    if not (len(users) < FEW and orders >= OFTEN * len(users) or 2 * count > len(rows)):
        return None
    said = (f"the customer was read from {head[at['user']]!r}, which has {len(users)} values in {orders} orders, as "
            f"{', '.join(repr(user) for user, _ in users.most_common(3))}, and {most!r} has {count / len(rows):.1%} of the rows. Are these your customers?")
    if other := customers_elsewhere(path, head, at, others):
        name, n, some = other
        said += f" {name!r} looks more like them, with {n} values, as {', '.join(map(repr, some))}: if it holds them, split again with --user-column {shlex.quote(name)}"
    return said


def day_of(ts, zone):
    return (EPOCH + datetime.timedelta(milliseconds=ts)).astimezone(zone).toordinal()


def broke_off(times, made, zone):
    """The days between the newest of times, those of a file's orders, and the time made of the file, if they are SHORT or more, more than the shop was without
    an order in the last HABIT days, and the file goes back a YEAR, so that it has the days on which the shop closes each year. Else 0 (D391)."""
    days = sorted({day_of(quarter * 15 * MINUTE, zone) for quarter in {ts // (15 * MINUTE) for ts in times}})
    end = day_of(made, zone)
    rest = end - days[-1] - 1
    longest = max((b - a - 1 for a, b in itertools.pairwise(days) if b > end - HABIT), default=0)
    return rest if rest >= max(SHORT, longest + 1) and end - days[0] >= YEAR else 0


def gaps(orders, after, zone, now=None):
    """The gaps of days without one of orders, (time, user), that the shop usually has, each as its days and what these usually have, together USUAL or
    more: the median of the same weekday in the WEEKS before, or in as many whole ones as there are. Looked at are the days between that of the time after, or the 28th before the last, and
    the last, or with now that of now. Days that usually have none, as Sundays, neither end a gap nor add to it (D300)."""
    had = Counter(day_of(ts, zone) for ts, _ in orders)
    end = max(had) if now is None else day_of(now, zone)
    start = end - 28 if after is None else day_of(after, zone) + 1
    weeks = min(WEEKS, (start - min(had)) // 7)
    if weeks < 1:
        return []
    usual = [statistics.median(had[start + k - 7 * w] for w in range(1, weeks + 1)) for k in range(7)]
    found, gap = [], {}
    for d in range(start, end):
        if had[d]:
            gap = {}
        elif n := usual[(d - start) % 7]:
            if not gap:
                found.append(gap)
            gap[datetime.date.fromordinal(d)] = n
    return [gap for gap in found if sum(gap.values()) >= USUAL]


def split_files(data, category):
    return [f"{data}/{category}.{name}.csv.gz" for name in ("train", "valid", "test")]


def commands(data, category, images=None):
    """The commands that build a bundle from the files and serve it with all three in the histories: those of the
    repository, or of the images that images names, * standing for each."""
    q = shlex.quote
    preload = ",".join(split_files(data, category))
    if images:
        return f"""\
docker run --rm -v "$PWD:/data" {images.replace("*", "bundle")} build {q(data)} {q(data)}/bundle --category {q(category)} --encoder onnx --ranker --stream {STREAM_DAYS} --recency --retention {RETENTION_DAYS}
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 {images.replace("*", "gateway")} \\
  -admin-addr :8081 -bundle {q(data)}/bundle/<version> -history-retention {RETENTION_DAYS * 24}h \\
  -preload {q(preload)}
"""
    return f"""\
make bundle DATA={q(data)} CATEGORY={q(category)} ENCODER=onnx RANKER=1 STREAM={STREAM_DAYS} RECENCY=1 RETENTION={RETENTION_DAYS}
make build
bin/gateway -bundle {q(data)}/bundle/<version> -history-retention {RETENTION_DAYS * 24}h \\
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \\
  -preload {q(preload)}
"""


def next_export(data, category):
    """The requests with which a gateway that serves an earlier export takes this one."""
    def q(body):
        return shlex.quote(json.dumps(body, separators=(",", ":")))
    return f"""\
curl -s localhost:8081/v1/admin/preload -d {q({"files": split_files(data, category)})}
curl -s localhost:8081/v1/admin/swap -d {q({"bundle": f"{data}/bundle/<version>"})}
"""


def list_sum(data, category):
    """Where the next split finds the SHA-256 of this one's list for sale (D225)."""
    return f"{data}/{category}.for-sale.sha256"


def names_of(data, category):
    """Where weekly.sh finds the items' names (D302)."""
    return f"{data}/{category}.names.tsv"


def left_out(data, category):
    """Where the build finds the number of rows that the list for sale left out (D174), and a round without an export the list (D430)."""
    return f"{data}/{category}.left-out.json"


def categories_file(data, category):
    """Where the build finds the items of each category that the list for sale names (D308)."""
    return f"{data}/{category}.categories.json"


def exported(data, category):
    """Where a round finds the time at which the last export ends, the shop's zone, and the time at which its file was made (D321, D332, D437)."""
    return f"{data}/{category}.exported"


OF_A_LIST = left_out, list_sum, categories_file  # what a split leaves for a list alone


def had_list(data, category):
    """Whether the split into data had a list for sale, as far as its files tell."""
    return any(os.path.exists(path(data, category)) for path in OF_A_LIST)


def write(paths, files, away, left, listed, summed, shown, shown_in, names, named):
    """Writes the rows of each file, at left the dict away, what the build reads of the rows not for sale and the list, at summed the SHA-256 listed, both if
    there is a list, at shown_in the items shown in each category, if it has them, and at named the names, a dict by item, if there are any; if one fails, those
    written go too."""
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
        if away:
            with open(left, "x") as f:
                made.append(left)
                json.dump(away, f)
        if listed:
            with open(summed, "x") as f:
                made.append(summed)
                f.write(listed + "\n")
        if shown is not None:
            with open(shown_in, "x") as f:
                made.append(shown_in)
                json.dump({name: sorted(items) for name, items in sorted(shown.items())}, f)
        if names:
            with open(named, "x", encoding="utf-8") as f:
                made.append(named)
                f.writelines(f"{item}\t{name[:LONG].rstrip()}\n" for item, name in names.items())
    except BaseException:
        for path in made:
            os.remove(path)
        raise


def near(ts, times):
    """Whether one of times is within a minute of ts, as an export that gives no seconds has it."""
    return any(abs(ts - t) < MINUTE for t in times)


def rows_since(path, d, category, since, now, for_sale):
    """What rows_of gives of a CSV with the rows of the last round's files in d and, after them, the purchases that these lack. path has the purchases that
    came from a week before since on, the end of the last export. An event is a row of the files if it has its customer and item within a minute. One that came
    before the file of that export was made and is no row was cancelled before. One of an item
    that the list for sale does not have, for_sale or without one the last, is left out, since the shop may keep it out of its lists, and nothing tells it from
    a new one (D430). It ends the split if events do not hold what the export has in that week, or if none has come since (D321)."""
    if gone := [path for path in split_files(d, category) if not os.path.exists(path)]:
        sys.exit(f"{gone[0]} is gone, and a round without an export needs the orders of the last one that it holds. Run one round with a new export, as weekly.sh new-orders.csv "
                 "with --for-sale and your other options")
    listed = for_sale
    if listed is None and os.path.exists(left := left_out(d, category)):
        with open(left) as f:
            listed = set(json.load(f)["listed"])
    elif listed is None and had_list(d, category):
        sys.exit(f"{left} is gone, so nobody knows which items the last list for sale had. Name a list with --for-sale FILE")
    with open(exported(d, category)) as f:
        made = int(f.read().split()[2])
    yield 1, COLUMNS
    bought, week, known, month, first = {}, {}, set(), 0, since  # the times of a customer's item in the last 31 days and since, and in the export's last 7
    for name in split_files(d, category):
        with gzip.open(name, "rt", newline="") as f:
            for row in itertools.islice(csv.reader(f), 1, None):
                yield 0, row
                key, ts = (row[0], row[1]), int(row[3])
                if ts > since - 31 * DAY:
                    bought.setdefault(key, []).append(ts)
                if ts <= since:
                    first = min(first, ts)
                    known.add(row[1])
                    month += ts > since - 28 * DAY
                    if ts > since - 7 * DAY:
                        week.setdefault(key, []).append(ts)
    if os.path.exists(named := names_of(d, category)):
        with open(named, encoding="utf-8") as f:
            known.update(line.split("\t")[0] for line in f)  # the last list named them before they sold
    sent, came_since, came_in, odd, unlisted, new = {}, 0, Counter(), 0, Counter(), set()  # came_in: those of each week back from now
    cancelled = 0
    lines = rows_of(path)
    next(lines)
    for n, (came, user, item, ts) in lines:
        key, ts = (user.strip(), item.strip()), int(ts)
        if key in week:
            sent.setdefault(key, []).append(ts)
        if int(came) < made and (made != since or ts <= since):  # the second for a shop whose clock is ahead, which dates an order after its arrival
            cancelled += (int(came) >= since or ts > since) and (listed is None or key[1] in listed) and not near(ts, bought.get(key, ()))
            continue
        if (key[0].lower() in NO_ID or key[1].lower() in NO_ID or "\n" in key[1] or rounded("user", "", user) or rounded("item", "", item)
                or not since - 30 * DAY < ts <= now + HOUR):
            odd += 1
        elif listed is not None and key[1] not in listed:
            unlisted[key[1]] += 1
        else:
            times = bought.get(key, ())
            if not near(ts, (t for t in times if t <= since)):
                came_since += 1
                came_in[(now - int(came)) // (7 * DAY)] += 1
                if key[1] not in known:
                    new.add(key[1])
            if not near(ts, times):
                yield n, [*key, "1", str(ts)]

    if cancelled:
        print(f"left out: {cancelled} purchases came after the last order of the last export and before its file was made, at {iso(made)} UTC, and it does not have them, so they "
              "count as cancelled. If they are too many for that, the file was written long after the export, or the export broke off: make a new one")
    rows = sum(map(len, week.values()))
    found = sum(near(ts, sent.get(key, ())) for key, times in week.items() for ts in times)
    then = ("run one round with a new export, as bash weekly.sh new-orders.csv with --for-sale and your other options, of WooCommerce with the statuses Processing and Completed. "
            f"{d} is as it was")
    # Whether the export's times are of another zone: from its newest row back, since the clocks may have changed days before its end (D333). Zones differ by quarters
    # of an hour, up to 14 hours.
    shifts = Counter()
    for n, (ts, key) in enumerate(sorted(((ts, key) for key, times in week.items() for ts in times), reverse=True), 1):
        if key in sent and not near(ts, sent[key]):
            shifts.update(k for k in {round((ts - t) / (15 * MINUTE)) for t in sent[key]} if abs(k) <= 56 and near(ts - k * 15 * MINUTE, sent[key]))
        if shifts and n >= min(10, rows) and 2 * (top := shifts.most_common(1)[0])[1] > n:
            sys.exit(f"the last export gives its orders {abs(top[0]) / 4:g} hours {'later' if top[0] > 0 else 'earlier'} than your shop sent them, as with a wrong --timezone: "
                     f"purchases since its end would be missing or count twice. Name your shop's zone, as --timezone Australia/Melbourne, or if its settings have an "
                     f"offset, Etc/GMT-2 for UTC+2 and Asia/Kolkata for UTC+5:30. Add --last '' for this once, and {then}")
    if 2 * found < rows:
        sys.exit(f"of the {rows} order lines in the last 7 days of the last export only {found} came as events, and half is the least. The other {rows - found} may be of "
                 "days before your shop began to send its orders, or On hold, which nobody has paid and an export leaves out, or of another way to order, as by telephone, or "
                 f"Kafka lost its data, or the two write a customer or an item differently. If most of your orders never pass the web shop, go on with an export each week. Otherwise {then}")
    if not came_since and cancelled:
        sys.exit(f"no purchase has come since the last export was made, at {iso(made)} UTC, but {cancelled} that came before that are not in it, so they count as cancelled. If they "
                 f"are not, {then}")
    if not came_since:
        sys.exit(f"no purchase has come since the last export ended at {iso(since)} UTC. If your shop has sold since, it no longer sends its orders: look at its "
                 f"plugin. For the orders that are missing {then}")
    days = max((now - since) / DAY, 1)
    # A usual week, of what comes as events: the export's last one, or the mean of its last four if that is less, as after a holiday (D331).
    usual = min(rows, month / min(4, max((since - first) / DAY / 7, 1))) * found / rows
    ago = min(range(max(int(days // 7), 1)), key=lambda k: (came_in[k], k))  # the week in which the fewest came
    if days >= SOONEST and usual >= FEW_LINES and came_in[ago] * 7 / min(days, 7) < SENT * usual:
        print(f"warning: in the {min(days, 7):.0f} days up to {iso(now - 7 * ago * DAY)[:10]} {came_in[ago] or 'no'} purchases came, and your shop usually has {usual:.0f} a week. "
              "Either it sold less, as after a holiday, or it did not send all: look at its plugin. Make a new export: orders that are missing come with it alone")
    print(f"purchases: {came_since} came since the last export, which ended on {iso(since)[:10]}, {7 * came_since / days:.0f} a week. The export has {month / 4:.0f} "
          f"a week in its last 4, and {found} of the {rows} in its last came as events too. Events lack refunds, later changes of an order and what was sold elsewhere, and "
          + (f"{len(new)} items are new since, without a name or a category" if listed is None else
             f"{unlisted.total()} more, of {len(unlisted)} items that {'the last' if for_sale is None else 'this'} list for sale does not have"
             + (f" ({', '.join(item for item, _ in unlisted.most_common(5))}{f' and {len(unlisted) - 5} more' if len(unlisted) > 5 else ''})" if unlisted else "")
             + ", stay out until a new one")
          + f": make a new export by {iso(since + 28 * DAY)[:10]}")
    if odd:
        print(f"left out: {odd} purchases without a customer or an item, or with a time over 30 days before the last export's end or over an hour from now")


def compare_with_last(d, category, kept, unlisted, for_sale, since, listed=None, returns=frozenset()):
    """Ends the split if it has no list for sale and the last export had one, or may have had, since a file of it is gone (D431).
    Prints how many rows of the three files in d, from the time since on, are among this export's rows (time, user, item), those kept
    and those of items not for sale, which are gone and which new. Under LEAST it ends the split, and says which of the three is written
    another way: the one without which more than half of the rows gone are among the new ones up to the last export's end. Orders that are
    missing leave no new row there, whatever their customers buy again. It ends too if a day of CUSTOMERS or more lost half of them, or days that
    have as many together. The row of an item no longer for sale is here if its order has such an item: an export may write a deleted one
    another way. Last it names the items for sale by the list, the file listed, that are back: those of rows from before the last export's end that its
    files do not have, as with an old list or after an export without their orders (D225). Rounds without one leave new items out (D430). A row that came as an event has its seconds, and is here if this
    export has it within a minute, since one without seconds is common (D334). returns are
    the rows that this export has with a quantity of 0 or below, which the last one may have counted. It returns the time of the last export's newest row, or None if there was
    nothing to compare."""
    paths = [f"{d}/{category}.{name}.csv.gz" for name in ("train", "valid", "test")]
    missing = [p for p in paths if not os.path.exists(p)]
    if listed is None and (had_list(d, category) or missing):
        sys.exit(("the last export came with a list of the items for sale, and this one has none, so what that list left out would be recommended to everybody"
                  if had_list(d, category) else
                  f"there is no {missing[0]}, so nobody knows whether the last export came with a list of the items for sale. This one has none, and what such a list left out "
                  "would be recommended to everybody")
                 + f". Name the new list with --for-sale FILE. If every item is for sale now, add --last '' to this one run ({d})")
    if missing:
        print(f"note: not compared with the last export, since there is no {missing[0]}")
        return
    before, had_items, older = [], set(), []  # older: the times of the rows from before since
    for path in paths:
        with gzip.open(path, "rt", newline="") as f:
            for user, item, _, ts in itertools.islice(csv.reader(f), 1, None):
                had_items.add(item)
                if int(ts) >= since:
                    before.append((int(ts), user, item))
                else:
                    older.append(int(ts))
    if not before:
        print(f"note: not compared with the last export, since {d} has no row from {iso(since)} on")
        return
    here, deleted = kept | unlisted, {row[:2] for row in unlisted}
    lost = [row for row in before if row not in here and (row[:2] not in deleted or row[2] in for_sale)]
    seconds, ended = {}, max(before)[0]  # the times of the rows after the end of the last export that this one may have without seconds
    if os.path.exists(path := exported(d, category)):
        with open(path) as f:
            ended = int(f.read().split()[0])
        for ts, *key in lost:
            if ts > ended:
                seconds.setdefault(tuple(key), []).append(ts)
    same = {}
    for ts, *key in here if seconds else ():
        if near(ts, seconds.get(tuple(key), ())):
            same.setdefault(tuple(key), []).append(ts)
    if same:
        lost = [row for row in lost if not near(row[0], same.get(row[1:], ()))]
    share = 1 - len(lost) / len(before)
    found = f"{len(before) - len(lost)} of the last export's {len(before)} rows from {iso(since)} on, {math.floor(1000 * share) / 10}%, are in this one"
    had, away = (Counter(ts // DAY for ts, _, _ in rows) for rows in (before, lost))
    spans, whole = [], False  # the rows gone of each day, days one after another that lost all of theirs as one: rows, first and last day
    for day in sorted(had):
        before_whole, whole = whole, away[day] == had[day]
        if whole and before_whole:
            spans[-1] = spans[-1][0] + away[day], spans[-1][1], day
        elif away[day]:
            spans.append((away[day], day, day))
    spans.sort(key=lambda span: -span[0])
    gone = f"{len(lost)} rows of the last export are gone: " + ", ".join(
        [f"{n} of {iso(a * DAY)[:10]}" if a == b else f"all {n} of {iso(a * DAY)[:10]} to {iso(b * DAY)[:10]}" for n, a, b in spans[:3]]
        + [f"{sum(n for n, _, _ in spans[3:])} of other days"] * (len(spans) > 3))
    came, still = {}, {}  # the customers of each day in the last export, and in this one
    for rows, by_day in (before, came), (here, still):
        for ts, user, _ in rows:
            by_day.setdefault(ts // DAY, set()).add(user)
    thin, few = [], []  # the days that lost half of their customers, and those that wait for the next ones to have enough
    for day in sorted(came):
        these = [day] if len(came[day]) >= CUSTOMERS else [*few, day]
        then, now = (set().union(*(by_day.get(d, ()) for d in these)) for by_day in (came, still))
        if these != [day] or len(then) < CUSTOMERS:
            few = these if len(then) < CUSTOMERS else []
        if len(then) >= CUSTOMERS and 2 * len(then & now) <= len(then):
            thin.append((these, len(then & now), len(then)))
    if share >= LEAST and not thin:
        new = {row for row in kept.difference(before) if row[0] not in same.get(row[1:], ())}
        earlier = f". Its {len(older)} earlier rows, from {iso(min(older))[:10]} on, are not compared, since this one begins later" if older else ""
        print(f"{found} ({d}){earlier}", *[gone] * bool(lost), f"{len(new)} rows are new, the newest of {iso(max(new)[0])[:10]}" if new else
              "no row is new: is this the last export again?", sep="\n")
        first, end = min(before)[0], max(before)[0]
        back = Counter(item for ts, _, item in new if first <= ts <= min(end, ended) and item not in had_items)
        if listed and back:
            some = ", ".join(map(repr, sorted(back, key=lambda item: (-back[item], item))[:3]))
            print(f"note: {len(back)} items of {listed} had no rows in the last export's files and have some from that time now, as {some}: they were not for sale "
                  "then, or their orders were missing. If you do not sell them, this list is out of date")
        return end

    end = max(before)[0]
    other = [row for row in here.difference(before) if row[0] <= end]

    def but(row, k):
        return row[:k] + row[k + 1:]

    def found_without(k):
        """The rows gone that one of other is but for its k-th field."""
        rest = {but(row, k) for row in other}
        return [row for row in lost if but(row, k) in rest]

    def told(row):
        return f"customer {row[1]!r}, item {row[2]!r}, {iso(row[0])}" + (f".{row[0] % 1000:03d}" if row[0] % 1000 else "")
    want = f", and want {LEAST:.0%} or more: "
    k, again = max(((k, found_without(k)) for k in range(3)), key=lambda x: len(x[1]))
    both, look = None, ""  # a row as either export has it, if most of those gone are here written another way
    if 2 * len(again) > len(lost):
        row = again[0]
        this = min((r for r in other if but(r, k) == but(row, k)), key=lambda r: (abs(r[0] - row[0]), r))
        both = f"The last export had {told(row)}; this one has {told(this)}"
        if k == 1:
            look = ("Look that order up in your shop. If this export is right, the last one was wrong, as after somebody sorted one of its columns, and "
                    "docs/RUNNING.md, When the last export was wrong, says what to do. ")
    if share >= LEAST:
        want = ", but "
        these, left, of = thin[0]
        dates = [iso(day * DAY)[:10] for day in (these[0], these[-1])]
        why = (f"half of the customers or more are gone from {sum(len(days) for days, _, _ in thin)} of its days, as {' to '.join(sorted(set(dates)))}, "
               f"with {left} of {of} left. {gone}" + (f". Most of them are here with another customer. {both}" if look else ""))
    elif both:
        why = f"this one writes {('the time', 'the customer', 'the item')[k]} another way. {both}. Loaded, each such order would count twice or its customer be a stranger"
    else:
        why = gone if returns.intersection(lost) else f"this one lacks orders, as {told(lost[-1])}. {gone}"
    if n := len(returns.intersection(lost)):
        look += (f"{n} of the rows gone are in this one with a quantity of 0 or below, so they are purchases no more. For these that is right if you have just named the "
                 "column of the quantity or moved to this release. If not, look at the quantities in the export. ")
        if (rest := [row for row in lost if row not in returns]) and not both:
            look += f"{len(rest)} more are not in this one at all, as {told(rest[-1])}: orders are missing, unless they were cancelled since. "
    sys.exit(f"{found}{want}{why}. {look}{'If all of this is right' if n else 'If you left orders out or changed them on purpose'}, add --last '' to this one run ({d})")


def main(argv):
    p = argparse.ArgumentParser(description="Write the three split files build.py reads from one CSV of a shop's events.")
    p.add_argument("csv", metavar="CSV", help="the shop's orders, a row for each item: of WooCommerce those with the status Processing or Completed")
    p.add_argument("data", metavar="DATA", help="the directory of the three files, made if it is not there")
    p.add_argument("--since", type=int, metavar="MS", help="CSV holds what ingest -purchases wrote from a week before MS on, the end of the last export: "
                   "the new files are those of --last with these purchases")
    p.add_argument("--category", default="Shop", help="the name the three files start with, Shop by default")
    p.add_argument("--for-sale", metavar="FILE", help="a CSV with the item column, or WooCommerce's export of products: rows of items it does not list are left out; "
                   "a column categories names those of each item")
    p.add_argument("--whole-list", action="store_true", help="the --for-sale file is right, though it lacks a fifth or more of the items sold in the last 30 days")
    p.add_argument("--last", metavar="DIR", help="the directory of the last export's three files: ends if under 90%% of their rows are here again, or if a day lost half of its customers; '' compares with none")
    for what in NAMES:
        p.add_argument(f"--{what}-column", metavar="NAME", help=f"the column of the {what}, if it has none of the usual names")
    p.add_argument("--time-format", metavar="FORMAT", help="the times' format as strptime reads it, such as '%%m/%%d/%%Y %%H:%%M'")
    p.add_argument("--timezone", metavar="ZONE", help="the zone of times without one, such as Europe/London; UTC by default")
    a = p.parse_args(argv)

    if a.since is not None and not a.last:
        sys.exit("--since goes with --last DIR")
    if a.time_format is not None:
        try:
            datetime.datetime.strptime("", a.time_format)
        except ValueError as e:
            if "does not match format" not in str(e):  # which an empty time never does
                sys.exit(f"--time-format {a.time_format!r}: {e}")
    zone = datetime.UTC
    if a.timezone is not None:
        try:
            zone = ZoneInfo(a.timezone)
        except (KeyError, ValueError, OSError):  # ZoneInfoNotFoundError is a KeyError
            sys.exit(f"--timezone {a.timezone!r}: want a name of the IANA time zone database, as Europe/London")

    # make splits DATA at a blank, and the gateway -preload at a comma.
    for name, value, also in (("DATA", a.data, "/"), ("--category", a.category, "")):
        if not re.fullmatch(rf"[\w.+@{also}-]+", value):
            sys.exit(f"{name} {value!r}: want letters, digits and . _ + @ - {also}".rstrip() + ", as the commands printed hold it")

    paths = split_files(a.data, a.category)
    for path in (*paths, left_out(a.data, a.category), list_sum(a.data, a.category), categories_file(a.data, a.category), names_of(a.data, a.category),
                 exported(a.data, a.category)):
        if os.path.lexists(path):
            sys.exit(f"{path} exists; want a DATA without it, as nothing is overwritten")

    for_sale, for_sale_blanks, listed, shown, hidden = None, 0, None, None, set()  # hidden: the items that Published takes off the list
    names, listed_names = {}, {}  # by item, those of the export and of the list
    if a.for_sale == "":
        sys.exit("--for-sale names no file; leave it out if every item is still for sale")
    if a.for_sale is not None:
        rows = rows_of(a.for_sale)
        _, head = next(rows)
        at, title, published, categories = list_columns(a.for_sale, head, a.item_column if a.item_column in head else None)
        for_sale, shown, unsold = set(), None if categories is None else {}, {}
        product, first = next((i for i, name in enumerate(head) if plain(name) in ("handle", "urlhandle")), at), {}  # and Published of its first line, which stands for the blank ones of Shopify's later lines
        states = {i: Counter() for i in range(len(head)) if published is None}  # the columns that hold WooCommerce's numbers of Published alone: how many of each but 1
        for n, row in rows:
            if len(row) != len(head):
                sys.exit(f"{a.for_sale} line {n}: {len(row)} fields; want {len(head)}, as in line 1")
            if wrong := rounded("item", head[at], row[at]):
                sys.exit(f"{a.for_sale} line {n}: {wrong}")
            if published is not None and not on_sale(a.for_sale, n, head[published], row[published], row[product], first):
                hidden.add(row[at].strip())
                continue
            for i in set(range(len(head))) - {at, title, categories}:
                if (cell := row[i].strip()).lower() in UNSOLD:
                    unsold.setdefault(i, Counter())[repr(cell)] += 1
            for i in list(states):
                if (cell := row[i].strip()) not in ("1", "0", "-1", "2"):
                    del states[i]
                elif cell != "1":
                    states[i][repr(cell)] += 1
            for_sale.add(row[at].strip())
            for name in () if categories is None else categories_of(row[categories]):
                shown.setdefault(name, set()).add(row[at].strip())
            for_sale_blanks += row[at] != row[at].strip()
            if title is not None and (name := " ".join(row[title].split())):
                listed_names[row[at].strip()] = name
        # In WooCommerce's export, which begins with ID, Published stands before the other flags. Elsewhere 0 may say that none is in stock, and -1 alone is a draft's.
        i = min(states, default=None) if plain(head[0]) == "id" else next((i for i in states if "'-1'" in states[i]), None)
        if i is not None and states[i].keys() & {"'0'", "'-1'"}:
            unsold[i] = states[i]
        unsold = [taken_as("products for sale", head[i], words) for i, words in unsold.items()]
        with open(a.for_sale, "rb") as f:
            listed = hashlib.file_digest(f, "sha256").hexdigest()

    now = now_ms()
    if a.since is not None and os.path.exists(path := names_of(a.last, a.category)):
        with open(path, encoding="utf-8") as f:
            names = dict(line.rstrip("\n").split("\t", 1) for line in f)
    lines = rows_of(a.csv) if a.since is None else rows_since(a.csv, a.last, a.category, a.since, now, for_sale)
    _, head = next(lines)
    col = find_columns(a.csv, head, {"user": a.user_column, "item": a.item_column, "time": a.time_column, "quantity": a.quantity_column})
    quantity, numbers = col.get("quantity"), False
    others, undone = [i for i in range(len(head)) if i not in col.values()], {}  # the columns not read, and what they say of orders undone
    flags, dates = ({i for i in others if plain(head[i]) in called} for called in (FLAGS, CANCELLED))
    title = next((i for i in others if plain(head[i]) in TITLES), None)
    pieces = {i: (0, False) for i in others} if quantity is None else {}  # the columns not read that hold whole numbers alone: the rows of 0 or less, and whether one is less
    total = no_user = returned = repeats = blanks = last_day = 0
    days = 0  # the rows whose time is a day alone
    returns = set()  # the rows returned, as those of kept
    unread = []  # the lines kept whose quantity is no number, each with what it holds
    gone, form, kept, unlisted = [], None, set(), set()  # unlisted: the rows of items not for sale
    sold_first, end = {}, 0  # of the items not for sale, and the time of the newest row
    seen = {}  # each item, for sale or not, and its first line
    for n, row in lines:
        def refuse(msg):
            sys.exit(f"{a.csv} line {n}: {msg}")

        total += 1
        if len(row) != len(head):
            refuse(f"{len(row)} fields; want {len(head)}, as in line 1")
        user, item, when = (row[col[what]] for what in ("user", "item", "time"))
        if user.strip().lower() in NO_ID:
            no_user += 1
            continue
        if quantity is not None:
            minus = MINUS.fullmatch(count := row[quantity].strip())
            number = bool(minus or re.fullmatch(NUMBER, count))
            numbers = numbers or number
            if number and (minus or not re.search("[1-9]", count)):
                returned += 1
                if a.last and (got := read_time(when, now + DAY, a.time_format, zone)):
                    returns.add((got[0], user.strip(), item.strip()))
                continue
        if item.strip().lower() in NO_ID:
            refuse(f"the item, {head[col['item']]!r}, is {item!r}; want an item ID, under another name if this is one")
        if "\n" in item.strip():
            refuse(f"the item, {head[col['item']]!r}, is {item!r}, several items in one cell; want a row for each item, as WooCommerce's "
                   "Advanced Order Export writes with 'Add products as' at 'rows'")
        if wrong := rounded("user", head[col["user"]], user) or rounded("item", head[col["item"]], item):
            refuse(wrong)
        blanks += (user, item) != (user.strip(), item.strip())
        user, item = user.strip(), item.strip()
        seen.setdefault(item, n)
        if for_sale is not None and item not in for_sale:
            gone.append(item)
            if got := read_time(when, now + DAY, a.time_format, zone):
                sold_first[item], end = min(got[0], sold_first.get(item, got[0])), max(end, got[0])
                unlisted.add((got[0], user, item))
            continue
        got = read_time(when, now + DAY, a.time_format, zone)
        if got is None:
            found = f"the time, {head[col['time']]!r}, is {when!r}"
            if a.time_format is not None:
                refuse(f"{found}; want {a.time_format!r}, as --time-format names, between 1990 and a day from now")
            if either := readings(when):
                refuse(f"{found}: {either}; name the format with --time-format, TIME_FORMAT of make split")
            refuse(f"{found}; want ISO 8601, as 2025-03-02T08:26:00Z, epoch seconds or milliseconds, or a format named with "
                   "--time-format, TIME_FORMAT of make split, between 1990 and a day from now")
        ts, this, written = got
        last_day, days = max(last_day, written.day), days + (written.time() == datetime.time())
        if a.timezone is not None and a.since is None and TAKEN not in this:
            refuse(f"the time {when!r} is {this}, which gives its own zone; leave out --timezone")
        if form not in (None, this):
            refuse(f"the time {when!r} is {this}, and the rows before it have {form}; want one form in the file")
        form = this
        if (ts, user, item) in kept:
            repeats += 1
        elif quantity is not None and not number:
            unread.append((n, count))
        kept.add((ts, user, item))
        if title is not None and (name := " ".join(row[title].split())):
            names[item] = name
        for i in others:
            if (word := (cell := row[i].strip()).lower()) in UNDONE or i in flags and word in YES:
                undone.setdefault(i, Counter())[repr(cell)] += 1
            elif i in dates and re.search("[1-9]", cell):
                undone.setdefault(i, Counter())["a date"] += 1
        for i, (under, below) in list(pieces.items()):
            minus = MINUS.fullmatch(cell := row[i].strip())
            if not (minus or re.fullmatch(NUMBER, cell)) or re.search("[.,]0*[1-9]", cell):
                del pieces[i]
            elif minus or not re.search("[1-9]", cell):
                pieces[i] = under + 1, below or bool(re.search("[1-9]", cell))

    alone = set(map(bare, seen))
    if cells := {item: n for item, n in seen.items() if item not in (for_sale or ()) and several(item, alone)}:
        # An export with a row for each item shows it by orders of several rows, and may hold a set that is no longer for sale.
        orders = Counter((ts, user) for ts, user, _ in itertools.chain(kept, unlisted))
        if sum(item in cells for _, _, item in itertools.chain(kept, unlisted)) > sum(rows > 1 for rows in orders.values()):
            item, n = next(iter(cells.items()))
            sys.exit(f"{a.csv} line {n}: the item, {head[col['item']]!r}, is {item!r}, several items in one cell, since other rows have each of them alone; "
                     "want a row for each item, as WooCommerce's Advanced Order Export writes with 'Add products as' at 'rows'. If it is one item, as a "
                     "set, list it in the file of --for-sale")
    if not kept:
        sys.exit(f"{a.csv}: no row is left of {total}: {no_user} have no user, {returned} a quantity of 0 or below and {len(gone)} an item that is not for sale"
                 + (f". The first of these is {gone[0]!r}, and {a.for_sale} lists {', '.join(map(repr, sorted(for_sale - {''})[:1])) or 'none'}; "
                    "want the IDs written one way in both" if gone else ""))
    rows = sorted(kept)
    times = [ts for ts, _, _ in rows]
    end = max(end, times[-1])
    lacks = Counter(item for ts, _, item in unlisted if ts > end - 30 * DAY)
    sells = len(lacks) + len({item for ts, _, item in rows if ts > end - 30 * DAY})
    short = (f"{a.for_sale} lacks {len(lacks)} of the {sells} items that sold in the last 30 days of {a.csv}, as "
             f"{', '.join(map(repr, sorted(lacks, key=lambda item: (-lacks[item], item))[:3]))}, {len(lacks) / sells:.0%}"
             + (f" ({drafts} of them are in it and not published)" if (drafts := len(hidden & lacks.keys())) else "") + ", and ")
    if sells >= SOLD and len(lacks) / sells >= LACKS and not a.whole_list:
        sys.exit(short + "the bundle would not hold them. The list may be only a part, as one page of an export, or write its IDs another way. If it is "
                 "whole, as in a shop whose items sell out in days, add --whole-list, WHOLE_LIST=1 of make split")
    if len(set(times)) < 3:
        sys.exit(f"{a.csv}: the rows left have {len(set(times))} different times; want 3 or more, one for each file")
    first, second = cuts(times)
    files = [rows[:first], rows[first:second], rows[second:]]
    # What the build reads of the oldest file for its golden cases, with the retention of the commands below.
    last = files[1][-1][0]
    returning = {user for ts, user, _ in files[0] if ts > last - RETENTION_DAYS * DAY}
    newest = [user for _, user, _ in files[2] if user in returning]
    known = set(newest)
    unlike = None if a.last else no_customers(a.csv, head, col, others, rows)
    if len(known) < GOLDEN_CASES:
        between, orders = (last - files[1][0][0]) // DAY, len({row[:2] for row in rows})
        sys.exit(f"{a.csv}: {len(known)} users of the newest 10% have events in the oldest 80% within the {RETENTION_DAYS} days "
                 f"up to {iso(last)}; the build needs {GOLDEN_CASES}"
                 + (f". Look at the column first: {unlike}" if unlike else f". The rows between them span {between} days: export fewer years" if between > RETENTION_DAYS // 2 else
                    f". Nobody came back in {orders:,} orders, so look whether each has its own customer. If one column was sorted by itself, export again"
                    if not known and orders >= 1000 else
                    f". The export has too few orders: these are {orders:,} from {iso(times[0])[:10]} on, and with customers who come back as often it takes "
                    # A quarter more than in proportion, since half of the shops with just so many are refused too (D228).
                    f"about {math.ceil(orders * 1.25 * GOLDEN_CASES / len(known) / 100) * 100 if known else 1000:,}. If there are older ones, export the last two or "
                    "three years. If not, show the best sellers until then, and to a customer who comes back what they bought most often")
                 + f". {best_sellers_alone(rows).removeprefix('note: ')}")

    # The build ranks items for GOLDEN_CASES of them, each with RANKED items or more that the user has in none of the files,
    # or with --cutoff in neither of the first two.
    has = {}
    for ts, user, item in rows:
        if ts > last - RETENTION_DAYS * DAY and user in known:
            has.setdefault(user, set()).add(item)
    sold = {item for _, _, item in rows}
    items = len(sold)
    leave = sum(items - len(h) >= RANKED for h in has.values())
    if leave < GOLDEN_CASES:
        need = sorted(map(len, has.values()))[GOLDEN_CASES - 1] + RANKED
        sys.exit(f"{a.csv}: {leave} of the {len(has)} returning users leave {RANKED} of the {items} items for the build to rank; "
                 f"it needs {GOLDEN_CASES} of them, so {need} items or more")

    print(f"{a.csv}: {total} rows; " + ", ".join(f"{what} in {head[at]!r}" for what, at in col.items() if what != "quantity"))
    print(f"times read as {form}")
    if TAKEN in form and a.timezone is None:
        print("note: --timezone, TIMEZONE of make split, names the shop's zone if it is another")
    if blanks or for_sale_blanks:
        print(f"blanks around IDs dropped: in {blanks} rows" + (f", and in {for_sale_blanks} rows of {a.for_sale}" if for_sale_blanks else ""))
    print(f"left out: {no_user} rows without a user")
    if quantity is not None and not numbers:
        print(f"note: {head[quantity]!r} holds no number, so it was not read as the quantity and no row is left out by it; "
              "--quantity-column, QUANTITY_COLUMN of make split, names another column; if it is the quantity, as '-2 pcs', write its returns as -1 "
              "and split again")
    elif quantity is not None:
        print(f"left out: {returned} rows with a quantity of 0 or below in {head[quantity]!r}, as cancellations and returns have")
        if unread:
            print(f"note: {len(unread)} rows kept hold no number in {head[quantity]!r}, as {', '.join(f'line {n} {text!r}' for n, text in unread[:3])}: "
                  "each counts as a purchase, since the customer of one left out would be offered it again; if they are returns, write them as -1 and "
                  f"split again; if {head[quantity]!r} is not the quantity, name its column with --quantity-column, QUANTITY_COLUMN of make split")
    for i, words in undone.items():
        print("note: " + taken_as("purchases", head[i], words), "leave out orders not paid yet, refunded, voided, expired, cancelled or failed and test orders in the "
              "shop's admin, with all their lines, and export and split again")
    # A quantity has -1 for a return and 1 or more in most rows. A discount or a tax has 0 or less in most, and a stock count none below 0 (D477).
    for i, (under, below) in pieces.items():
        if below and 2 * under < len(kept) + repeats:
            print("warning: " + taken_as("purchases", head[i], Counter({"0 or less": under})), "if it is the quantity, name it with --quantity-column, "
                  "QUANTITY_COLUMN of make split, and split again. If not, all is well")
    if for_sale is None and a.since is None:
        print("note: there is no list of the items for sale, so every item in the file can be recommended, also one that you no longer sell. --for-sale, FOR_SALE of make split, names one")
    elif for_sale is not None:
        print(f"left out: {len(gone)} rows of {len(set(gone))} items that {a.for_sale} does not list")
        for told in unsold:
            print(f"warning: {told} take out of {a.for_sale} what customers must not see, and repeat this. A column called Published is read, if it has WooCommerce's "
                  "numbers, 1 for a product on sale and 0 or -1 for another, or TRUE and FALSE")
        if not shown:
            print(f"note: no category was read in {a.for_sale}, so a request for one gets a 404, and an item page goes on with the best sellers of the whole shop. "
                  "A column called categories names those of each item")
    if shown is not None:
        have = {name: len(its & sold) for name, its in shown.items()}
        largest = sorted(have, key=lambda name: (-have[name], name))[:3]
        print(f"categories: {len(have)} in {a.for_sale}" + (f", as {', '.join(f'{name!r} ({have[name]} items)' for name in largest)}" if have else ""))
    print(f"left out: {repeats} rows that repeat another row's user, item and time")
    if 2 * days > (read := len(kept) + repeats):
        print(f"note: {days / read:.0%} of the times in {a.csv} have no hour, so two orders of one customer for the same item on one day count as one. Export the orders with the time of day, as {iso(times[0])[:10]} 14:30:00")
    users = {u for _, u, _ in rows}
    print(f"kept: {len(rows)} rows of {len(users)} users and {items} items, "
          f"{iso(times[0])} to {iso(times[-1])} UTC")
    if a.since is None and end > now + 5 * MINUTE:  # which this machine's clock may be behind
        print(f"warning: the newest order in {a.csv} is of {iso(end)} UTC, later than now, {iso(now)} UTC. Most likely --timezone is missing or names another zone than the "
              "shop's. A purchase that the shop also sends as it happens then counts twice")
    # An item that the list for sale writes another way has no row left, so those of the file and of the list count, where both have the item.
    small, on_list = ({i.lower() for i in ids} for ids in (seen, for_sale or seen))
    items_here = {i for i in {*seen, *(for_sale or ())} if i.lower() in small & on_list}
    for ids, many, one, really, where in ((users, "users", "a user", "person", "here"), (items_here, "items", "an item", "item", "here, in the list for sale")):
        if double := sum(n > 1 for n in Counter(i.lower() for i in ids).values()):
            print(f"note: {double} {many} are here under two IDs or more that differ in capital letters alone, and each ID counts as {one} of its own; "
                  f"if each is one {really}, write the IDs in small letters, {where} and in the requests"
                  + (f". {lost} rows are left out, since the list for sale has their items in the other way alone"
                     if many == "items" and (lost := sum(i.lower() in on_list for i in gone)) else ""))
        if floats := sorted(i for i in ids if re.fullmatch(r"[0-9]+\.0", i)):
            print(f"warning: {len(floats)} of the {len(ids)} {many} have an ID that ends in .0, as {floats[0]!r}. pandas writes a column of numbers so if one cell is "
                  f"empty. A request for {floats[0][:-2]!r} would not find {one} of that name: read the column as text, with dtype=str, and export again, or write the "
                  ".0 in each request too. If your shop writes its IDs so, all is well")
    before = a.since
    if a.last and a.since is None:
        before = compare_with_last(a.last, a.category, kept, unlisted, for_sale or (), times[0], a.for_sale, returns)
    if a.last and (a.since is None or a.for_sale):
        if listed and os.path.exists(path := list_sum(a.last, a.category)) and open(path).read().strip() == listed:
            print(f"note: {a.for_sale} is the file of the last export, letter for letter. If you have added or taken off items since, export the list again and "
                  "repeat this")
        if os.path.exists(path := categories_file(a.last, a.category)):
            with open(path) as f:
                last = json.load(f)
            if 2 * len(lost := sorted(set(last) - set(shown or ()))) > len(last):  # as without the column, with an empty one, or in another language
                print(f"warning: {len(lost)} of the {len(last)} categories of the last export are not in {a.for_sale or 'this one'}, as "
                      f"{', '.join(map(repr, lost[:3]))}: once this bundle is served, a request for one of them gets a 404. If you have not renamed them, tick "
                      "Categories in WooCommerce's export of products, or bring back the column categories, and repeat this")
    since = min(before or end, end - 28 * DAY) - (7 * WEEKS + 60) * DAY  # what gaps reads, and more, in case the shop was closed for weeks
    recent = {row[:2] for row in itertools.chain(kept, unlisted) if row[0] > since}
    if away := gaps(recent, before, zone, a.since and now):
        some = ", and ".join(f"{'on' if len(gap) == 1 else f'from {min(gap)} to'} {max(gap)}, where the shop usually has {sum(gap.values()):.0f}" for gap in away[:3])
        print(f"warning: {a.csv if a.since is None else 'Kafka'} has no order with a customer {some}. If the shop was closed then, all is well. If not, export again and repeat this")
        # With events, days without an order up to now may mean that the shop sends none, and the old orders alone give no new lists (D322).
        if a.since is not None and (quiet := (now - times[-1]) // DAY) >= 7 and (EPOCH + datetime.timedelta(milliseconds=times[-1])).astimezone(zone).date() < min(away[-1]):
            sys.exit(f"no purchase has come for {quiet} days, and your shop usually has {sum(away[-1].values()):.0f} orders in such a time. If it was open, it no "
                     "longer sends them: look at its plugin, and run one round with a new export, as bash weekly.sh new-orders.csv with --for-sale and your other options")
    made = min(now, int(os.path.getmtime(a.csv) * 1000))
    rest = 0 if a.since is not None else broke_off((row[0] for row in itertools.chain(kept, unlisted)), made, zone)
    missing = rest and gaps(recent, end, zone, made)
    if missing and now - end < STREAM_DAYS * DAY:
        print(f"warning: the newest order in {a.csv} is of {iso(end)[:10]}, and the file was made on {iso(made)[:10]}. On the {rest} days between, your shop usually has "
              f"{sum(missing[0].values()):.0f} orders, and in the year before it was never without one for so long. If it was closed, or the export was to end there, all is well. If not, the "
              "file broke off: export again and repeat this")
    new = sum(ts > end - 7 * DAY for ts in sold_first.values())
    if new and 10 * len(lacks) < sells:
        # A list left from the export before takes every new item out of the bundle. An item that has sold out since looks the same.
        print(f"note: {new} items that first sold in the last 7 days of {a.csv} are not in {a.for_sale}, so the bundle will not hold them: "
              "is that list as new as the export?")
    if for_sale is not None and (unsold := for_sale - sold - {""}):
        print(f"note: {len(unsold)} of the {len(for_sale - {''})} items that {a.for_sale} lists have no row here, so they cannot be "
              "recommended: they are new, or never sold, or the two files write their IDs differently")
    again, read = bought_again(rows, files[2]), read_share(rows)
    print(best_sellers_alone(rows))
    print(f"bought again: {again:.0%} of the newest file's rows are an item that their customer had bought before; "
          + (f'only {read:.1%} of all rows are of items that {BUYERS} users bought, so to show such items send as many own as the shelf has places, as "k":10,"own":10 in a request'
             if read < READ else
             '"own":"auto" in a request gives places to such items, and is worth trying: offline, customers with several orders bought 1.2 to 1.5 times '
             "as many of ten items with it as with five places for those, at a wholesaler, a supermarket, a grocery and a cosmetics shop with 5.5% to 45%, "
             "and 1.04 times at an electronics shop with 19%" if again >= REPEATS else
             '"own":"auto" in a request gives places to such items, and was measured only at shops with 5.5% or more'))
    repeating, soon = lines_of_one_order(rows)
    if soon >= SOON and 10 * soon >= repeating:
        print(f"note: {soon} of the {repeating} rows with an item that their customer had bought before came within an hour of that purchase, and recserve counts "
              "each as bought again; if they are lines of one order, give all its lines the order's one time, here and in /v1/events, and split again")
    most, count = Counter(user for _, user, _ in rows).most_common(1)[0]
    if count > GUESTS * len(rows) and not (unlike and len(users) < FEW):
        print(f"note: customer {most!r} has {count} of the {len(rows)} rows kept, {count / len(rows):.1%}; if that is what your shop writes "
              "for guests, take those rows out first, since guests under one ID count as one customer")
    if a.time_format is not None and {"%d", "%m"} <= set(re.findall("%.", a.time_format)) and last_day <= 12:
        print("note: no day is above 12, so --time-format may have day and month exchanged: read as "
              f"{iso(times[0])[:10]} to {iso(times[-1])[:10]}")
    request = {"user_id": newest[-1], "k": 10}
    if (age := (now - times[-1]) // DAY) >= STREAM_DAYS:
        request["ts"] = times[-1] + 1
        print(f"note: the newest event is {age} days old, and a request at today's time reads what sold in the last {STREAM_DAYS} "
              f"days and its user's last {RETENTION_DAYS}; export again, or give each request a \"ts\" just after that event, as below; an event at today's "
              f"time deletes the events from more than {RETENTION_DAYS} days before it{', here all of them' if age >= RETENTION_DAYS else ''}: "
              "every user's with the gateway alone, that event's user's with Valkey")

    away = None
    if for_sale is not None:
        was = {}
        if a.since is not None and os.path.exists(path := left_out(a.last, a.category)):  # what the last lists left out is in no file, and in the export all the same
            with open(path) as f:
                was = json.load(f)
        away = {"events": was.get("events", 0) + len(unlisted), "items": was.get("items", 0) + len({item for _, _, item in unlisted}),
                "oldest": min([*([was["oldest"]] if was else []), *(ts for ts, _, _ in unlisted)], default=rows[0][0]), "listed": sorted(for_sale)}
    os.makedirs(a.data, exist_ok=True)
    write(paths, files, away, left_out(a.data, a.category), listed, list_sum(a.data, a.category), shown, categories_file(a.data, a.category),
          {**names, **listed_names}, names_of(a.data, a.category))
    if a.since is not None:
        for file in OF_A_LIST:
            if for_sale is None and os.path.exists(path := file(a.last, a.category)):
                shutil.copyfile(path, file(a.data, a.category))
        end = a.since
        with open(exported(a.last, a.category)) as f:
            made = int(f.read().split()[2])
    else:
        if missing or made < end - DAY:  # what came after the last order is then new, as the file's time does not say when the export was made. A till may be hours fast
            made = end
        if a.last and os.path.exists(path := exported(a.last, a.category)):
            with open(path) as f:
                was, _, *before = f.read().split()
            if before and end <= int(was):  # with no later order than the last export this may be its file, or an older one, copied anew: the copy's time says nothing
                made = min(made, int(before[0])) if end == int(was) else end
    # An export that ends after the clock, or whose zone nobody named, does not say from when on events are new to it (D321).
    if (TAKEN not in form or a.timezone is not None) and end <= now + HOUR:
        with open(exported(a.data, a.category), "x") as f:
            f.write(f"{end} {a.timezone or 'UTC'} {made}\n")
    print()
    for path, part, which in zip(paths, files, ("oldest", "next", "newest")):
        print(f"{path}: {len(part)} rows, the {which} {len(part) / len(rows):.1%}, to {iso(part[-1][0])}")
    images, newest = os.environ.get("RECSERVE_IMAGES"), files[2][0][0]
    print(f"To compare two bundles on the newest file, build both with --cutoff {newest}{'' if images else f', which is CUTOFF={newest} for make bundle'}, "
          "so that neither has seen it.")
    print(f"\nBuild the bundle, serve it with <version>, the last line that {'the build' if images else 'make bundle'} prints, and ask for a "
          "returning customer:\n")
    print(commands(a.data, a.category, images), end="")
    print("curl -s localhost:8080/v1/recommend -d " + shlex.quote(json.dumps(request, separators=(",", ":"))))
    print("\nIf a gateway already serves an earlier export, leave it running: build the bundle, load the files into its histories and "
          "swap to the bundle:\n")
    print(next_export(a.data, a.category), end="")
    if 10 * len(lacks) >= sells:
        # The last line, and with the words by which weekly.sh finds what it shows at its end.
        print(f"\n{'note' if a.whole_list else 'warning'}: {short}{new} of them first sold in the last 7 days. The bundle does not hold them, so nobody "
              "is shown them" + ("" if a.whole_list else ". Is the list whole, and as new as the export? If so, add --whole-list"))
    if unlike:
        print(f"\nwarning: {unlike}")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except OSError as e:
        if e.errno != errno.ENOSPC:
            raise
        sys.exit("the disk is full: the split files do not fit. Make room, as by deleting old directories week-<time>, and split again (docs/RUNNING.md, "
                 "When the disk is full)")
