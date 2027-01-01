"""split.py on small exports: the rows it leaves out and counts, the columns and times it reads, the cut by time, what
it refuses with nothing written, and its files built into a bundle that verify.py accepts."""

import csv
import datetime
import gzip
import json
import os
import pathlib
import random
import re
import runpy
import sys
import time

import build  # first: it limits BLAS to one thread before numpy loads
import split
import verify
from sample_orders import HOUR, iso, write_orders

import pytest

NOW = 1_767_225_600_000  # 2026-01-01T00:00:00Z
ROOT = pathlib.Path(__file__).parents[2]


def read(path):
    with gzip.open(path, "rt", newline="") as f:
        head, *rows = csv.reader(f)
    assert head == build.COLUMNS
    return [(u, i, int(ts)) for u, i, _, ts in rows]


def splits(d, category="Shop"):
    return [read(d / f"{category}.{name}.csv.gz") for name in ("train", "valid", "test")]


@pytest.fixture
def clock(monkeypatch):
    monkeypatch.setattr(split, "now_ms", lambda: NOW)


def test_an_export(tmp_path, capsys, clock, monkeypatch):
    """The output, word for word, and the files: every row but those left out, each once, the oldest first."""
    write_orders(tmp_path, NOW)
    monkeypatch.chdir(tmp_path)
    split.main(["orders.csv", "data/shop", "--for-sale", "for-sale.csv"])
    out = capsys.readouterr().out
    train, valid, test = splits(tmp_path / "data/shop")
    assert (len(train), len(valid), len(test)) == (482, 60, 60)
    again = sum(any(r[:2] == (u, i) and r[2] < ts for r in train + valid + test) for u, i, ts in test) / 60
    assert again > split.REPEATS
    assert out == f"""\
orders.csv: 632 rows; user in 'Customer ID', item in 'StockCode', time in 'InvoiceDate'
times read as ISO 8601 without a zone, taken as UTC
note: --timezone, TIMEZONE of make split, names the shop's zone if it is another
left out: 12 rows without a user
left out: 4 rows with a quantity of 0 or below in 'Quantity', as cancellations and returns have
left out: 9 rows of 3 items that for-sale.csv does not list
note: no category was read in for-sale.csv, so a request for one gets a 404, and an item page goes on with the best sellers of the whole shop. A column called categories names those of each item
left out: 5 rows that repeat another row's user, item and time
kept: 602 rows of 41 users and 30 items, {iso(train[0][2])} to {iso(test[-1][2])} UTC
note: 1 of the 31 items that for-sale.csv lists have no row here, so they cannot be recommended: they are new, or never sold, or the two files write their IDs differently
0 of the 41 customers of the last 365 days bought no product that 7 customers bought, so their lists without own are the best sellers
bought again: {again:.0%} of the newest file's rows are an item that their customer had bought before; "own":"auto" in a request gives places to such items, and is worth trying: offline, customers with several orders bought 1.2 to 1.5 times as many of ten items with it as with five places for those, at a wholesaler, a supermarket, a grocery and a cosmetics shop with 5.5% to 45%, and 1.04 times at an electronics shop with 19%

data/shop/Shop.train.csv.gz: 482 rows, the oldest 80.1%, to {iso(train[-1][2])}
data/shop/Shop.valid.csv.gz: 60 rows, the next 10.0%, to {iso(valid[-1][2])}
data/shop/Shop.test.csv.gz: 60 rows, the newest 10.0%, to {iso(test[-1][2])}
To compare two bundles on the newest file, build both with --cutoff {test[0][2]}, which is CUTOFF={test[0][2]} for make bundle, so that neither has seen it.

Build the bundle, serve it with <version>, the last line that make bundle prints, and ask for a returning customer:

make bundle DATA=data/shop CATEGORY=Shop ENCODER=onnx RANKER=1 STREAM=14 RECENCY=1 RETENTION=365
make build
bin/gateway -bundle data/shop/bundle/<version> -history-retention 8760h \\
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \\
  -preload data/shop/Shop.train.csv.gz,data/shop/Shop.valid.csv.gz,data/shop/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{{"user_id":"{test[-3][0]}","k":10}}'

If a gateway already serves an earlier export, leave it running: build the bundle, load the files into its histories and swap to the bundle:

curl -s localhost:8081/v1/admin/preload -d '{{"files":["data/shop/Shop.train.csv.gz","data/shop/Shop.valid.csv.gz","data/shop/Shop.test.csv.gz"]}}'
curl -s localhost:8081/v1/admin/swap -d '{{"bundle":"data/shop/bundle/<version>"}}'
"""
    with open("orders.csv", newline="") as f:
        want = {(r["Customer ID"], r["StockCode"], r["InvoiceDate"]) for r in csv.DictReader(f)
                if r["Customer ID"] and r["StockCode"].startswith("sku-") and r["Quantity"] == "1"}
    got = train + valid + test
    assert len(got) == len(want) and {(u, i, iso(ts)) for u, i, ts in got} == want
    assert [r[2] for r in got] == sorted(r[2] for r in got)


def test_the_files_build_a_bundle(tmp_path, capsys):
    """The build with the settings the command prints takes the files, and verify.py the bundle."""
    write_orders(tmp_path)
    split.main([str(tmp_path / "orders.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "for-sale.csv")])
    build.main(str(tmp_path / "d"), str(tmp_path / "out"), "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
    (d,) = (tmp_path / "out").iterdir()
    verify.main(str(d))
    m = json.loads((d / "manifest.json").read_text())
    assert m["item_count"] == 30 and m["stream"] == {"popular_window_ms": 14 * 24 * HOUR, "history_retention_ms": 365 * 24 * HOUR}
    assert (split.COLUMNS, split.GOLDEN_CASES) == (build.COLUMNS, build.GOLDEN_CASES)


def test_the_documents_commands(tmp_path, capsys, clock, monkeypatch):
    """README.md gives the commands that split.py prints in the image for the first export, and docs/RUNNING.md those for the
    next one and those that it prints from source."""
    first = (ROOT / "README.md").read_text().split("\n## Your own data\n")[1].split("\n### ")[0]
    after = (ROOT / "docs/RUNNING.md").read_text().split("\n## The next export by hand\n")[1].split("\n## ")[0]
    images = "ghcr.io/shyanorn/recserve-*:" + re.search(r"recserve-bundle:(\S+)", first)[1]
    assert split.commands("day1", "Shop", images) in first
    build_line = split.commands("day2", "Shop", images).split("\n")[0]
    assert f"{build_line}\n{split.next_export('day2', 'Shop')}" in after
    assert split.commands("data/shop", "Shop") in (ROOT / "docs/RUNNING.md").read_text()

    write_orders(tmp_path, NOW)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RECSERVE_IMAGES", images)
    split.main(["orders.csv", "day1", "--for-sale", "for-sale.csv"])
    out = capsys.readouterr().out
    assert split.commands("day1", "Shop", images) in out and "make bundle" not in out


def export(path, head=("user_id", "item_id", "timestamp"), when=str, n=300, extra=()):
    rows = [[f"u{k % 25}", f"i{k % 30}", when(NOW - (n - k) * HOUR)] for k in range(n)]
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([list(head)] + rows + [list(r) for r in extra])


@pytest.mark.parametrize("head", [
    ("user_id", "item_id", "timestamp"), ("Customer ID", "StockCode", "InvoiceDate"), ("customerId", "productId", "createdAt"),
    ("visitorid", "itemid", "event_time"), ("CLIENT", "SKU", "DATE"), ("user_id", "parent_asin", "timestamp"),
    ("\ufeffuser", "article-id", "order date"),
])
def test_common_columns(tmp_path, clock, head):
    export(tmp_path / "e.csv", head)
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert sum(map(len, splits(tmp_path / "d"))) == 300


def test_named_columns_and_category(tmp_path, clock):
    """A name given stands for one column, spelled as in the file, also where another column has a common name."""
    export(tmp_path / "e.csv", ("who", "what", "when"))
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--category", "Toys", "--user-column", "who", "--item-column", "what",
                "--time-column", "when"])
    assert splits(tmp_path / "d", "Toys")[0][0][:2] == ("u0", "i0")


@pytest.mark.parametrize("when, form", [
    (str, "epoch milliseconds"),
    (lambda ts: str(ts // 1000), "epoch seconds"),
    (iso, "ISO 8601 without a zone, taken as UTC"),
    (lambda ts: iso(ts).replace(" ", "T") + ".000", "ISO 8601 without a zone, taken as UTC"),
    (lambda ts: iso(ts).replace(" ", "T") + "Z", "ISO 8601 with a zone"),
    (lambda ts: iso(ts, " UTC"), "ISO 8601 with a zone"),
    (lambda ts: iso(ts + 2 * HOUR, "+02:00"), "ISO 8601 with a zone"),
])
def test_times(tmp_path, capsys, clock, when, form):
    """One moment in every form gives one time, and the output says which form was read."""
    export(tmp_path / "e.csv", when=when)
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    train, valid, test = splits(tmp_path / "d")
    assert [r[2] for r in train + valid + test] == [NOW - (300 - k) * HOUR for k in range(300)]
    assert f"times read as {form}\n" in capsys.readouterr().out


def dated(fmt, shift=0):
    """when for export: the moment less shift hours in UTC as fmt writes it, hours and days without a leading zero."""
    def when(ts):
        t = datetime.datetime.fromtimestamp(ts / 1000 - shift * 3600, datetime.UTC)
        return fmt.format(d=t.day, m=t.month, y=t.year, H=t.hour, M=t.minute, h=(t.hour + 11) % 12 + 1, p="AM" if t.hour < 12 else "PM")
    return when


@pytest.mark.parametrize("when, args, form", [
    (dated("{m}/{d}/{y} {H}:{M:02}"), ["--time-format", "%m/%d/%Y %H:%M"], "'%m/%d/%Y %H:%M', taken as UTC"),  # UCI Online Retail
    (dated("{d:02}.{m:02}.{y} {H:02}:{M:02}"), ["--time-format", "%d.%m.%Y %H:%M"], "'%d.%m.%Y %H:%M', taken as UTC"),
    (dated("{m}/{d}/{y} {h}:{M:02} {p}"), ["--time-format", "%m/%d/%Y %I:%M %p"], "'%m/%d/%Y %I:%M %p', taken as UTC"),
    (dated("{d}/{m}/{y} {H}:{M:02} +0000"), ["--time-format", "%d/%m/%Y %H:%M %z"], "'%d/%m/%Y %H:%M %z'"),
    (dated("{m}/{d}/{y} {H}:{M:02}", shift=5), ["--time-format", "%m/%d/%Y %H:%M", "--timezone", "America/New_York"],
     "'%m/%d/%Y %H:%M', taken as America/New_York"),
    (dated("{y}-{m:02}-{d:02} {H:02}:{M:02}", shift=-8), ["--timezone", "Asia/Shanghai"], "ISO 8601 without a zone, taken as Asia/Shanghai"),
])
def test_named_formats_and_the_shop_s_zone(tmp_path, capsys, clock, when, args, form):
    export(tmp_path / "e.csv", when=when)
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *args])
    train, valid, test = splits(tmp_path / "d")
    assert [r[2] for r in train + valid + test] == [NOW - (300 - k) * HOUR for k in range(300)]
    assert f"times read as {form}\n" in capsys.readouterr().out


def test_a_zone_s_summer_time():
    """A shop's clock is an hour ahead in summer, so one zone gives two offsets."""
    london = split.ZoneInfo("Europe/London")
    last = NOW + split.DAY
    assert [split.read_time(t, last, None, london)[0] for t in ("2025-01-15 12:00", "2025-07-15 12:00")] == \
        [split.read_time(t, last)[0] for t in ("2025-01-15T12:00Z", "2025-07-15T11:00Z")]


@pytest.mark.parametrize("text, readings", [
    ("12/1/2010 8:26", r"month first, 2010-12-01 08:26:00, with '%m/%d/%Y %H:%M', or day first, 2010-01-12 08:26:00, with '%d/%m/%Y %H:%M'"),
    ("1.12.2010 08:26:05", r"month first, 2010-01-12 08:26:05, with '%m.%d.%Y %H:%M:%S', or day first, 2010-12-01 08:26:05, with '%d.%m.%Y %H:%M:%S'"),
    ("12/1/10 8:26 PM", r"month first, 2010-12-01 20:26:00, with '%m/%d/%y %I:%M %p', or day first, 2010-01-12 20:26:00, with '%d/%m/%y %I:%M %p'"),
    ("12-01-2010", r"month first, 2010-12-01 00:00:00, with '%m-%d-%Y', or day first, 2010-01-12 00:00:00, with '%d-%m-%Y'"),
    ("13/12/2010 8:26", r"day first, 2010-12-13 08:26:00, with '%d/%m/%Y %H:%M'"),  # there is no month 13
])
def test_a_day_and_month_in_either_order_are_not_guessed(tmp_path, clock, text, readings):
    """The refusal shows each date the row could be, with the format to name for it."""
    export(tmp_path / "e.csv", extra=[("u1", "i1", text)])
    with pytest.raises(SystemExit) as e:
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert str(e.value).endswith(f"line 302: the time, 'timestamp', is {text!r}: {readings}; name the format with --time-format, "
                                 "TIME_FORMAT of make split")
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("args, extra, msg", [
    (["--time-format", "%m/%d/%Y"], [("u1", "i1", "13/12/2025")], r"line 302: .* is '13/12/2025'; want '%m/%d/%Y', as --time-format names, between"),
    (["--time-format", "%m/%d/%Y"], [("u1", "i1", "12/13/2025 8:26")], r"line 302: .* want '%m/%d/%Y'"),
    (["--time-format", "%m/%d/%Y"], [("u1", "i1", "2025-12-13")], r"line 302: .* want '%m/%d/%Y'"),
    (["--time-format", "%m/%d/%Y"], [("u1", "i1", "12/13/1910")], r"line 302: .* between 1990 and a day from now"),
    (["--time-format", "%m/%d/%Q"], [], r"^--time-format '%m/%d/%Q': 'Q' is a bad directive"),
    (["--timezone", "Londn"], [], r"^--timezone 'Londn': want a name of the IANA time zone database, as Europe/London"),
])
def test_refuses_against_the_format_named(tmp_path, clock, args, extra, msg):
    export(tmp_path / "e.csv", when=dated("{m}/{d}/{y}"), extra=extra)
    with pytest.raises(SystemExit, match=msg):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *args])
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("when", [str, lambda ts: iso(ts, "Z")])
def test_refuses_a_zone_the_times_do_not_need(tmp_path, clock, when):
    export(tmp_path / "e.csv", when=when)
    with pytest.raises(SystemExit, match=r"line 2: .* which gives its own zone; leave out --timezone"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--timezone", "Europe/London"])


T = str(NOW - HOUR)


@pytest.mark.parametrize("extra, msg", [
    ([("u1", "", T)], r"line 302: the item, 'item_id', is ''; want an item ID"),
    ([("u1", "i1", "2 March 2025")], r"line 302: the time, 'timestamp', is '2 March 2025'; want ISO 8601, as 2025-03-02T08:26:00Z, epoch .* "
                                     r"or a format named with --time-format, TIME_FORMAT of make split"),
    ([("u1", "i1", "")], r"line 302: the time, 'timestamp', is ''; want ISO 8601"),
    ([("u1", "i1", "20251231")], r"line 302: .* is '20251231'; want ISO 8601"),  # a date, which is no epoch time of a shop
    ([("u1", "i1", "202512312359")], r"line 302: .* is '202512312359'; want ISO 8601"),
    ([("u1", "i1", T + "000")], r"line 302: .*; want ISO 8601"),  # microseconds
    ([("u1", "i1", str(NOW + 25 * HOUR))], r"line 302: .* between 1990 and a day from now"),
    ([("u1", "i1", iso(NOW + 25 * HOUR, "Z"))], r"line 302: .* between 1990 and a day from now"),
    ([("u1", "i1", "1900-01-01")], r"line 302: .* between 1990 and a day from now"),
    ([("u1", "i1", iso(NOW - HOUR))], r"line 302: .* ISO 8601 without a zone, taken as UTC, and the rows before it have epoch milliseconds; want one"),
    ([("u1", "i1", str(NOW // 1000 - 60))], r"line 302: .* epoch seconds, and the rows before it have epoch milliseconds"),
    ([("u1", "i1")], r"line 302: 2 fields; want 3, as in line 1"),
])
def test_refuses_a_row(tmp_path, clock, extra, msg):
    """A row that cannot be read ends the command with the file, the line, what was found and what is expected, and
    nothing is written."""
    export(tmp_path / "e.csv", extra=extra)
    with pytest.raises(SystemExit, match=r"e\.csv " + msg):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("text, args, msg", [
    (b"", [], r"line 1: no column for the user, the item and the time in ''"),
    (b"user_id,name,timestamp\n", [], r"line 1: no column for the item in 'user_id,name,timestamp'; want one such as .*sku.*, or name it with --item-column"),
    (b"user_id,sku,product_id,timestamp\n", [], r"line 1: 'sku' and 'product_id' could both be the item; name one with --item-column"),
    (b"user_id,item_id,timestamp\n", ["--user-column", "buyer"], r"line 1: no column 'buyer' in 'user_id,item_id,timestamp'"),
    (b"user_id,item_id,timestamp\nu\xe9,i,1767000000\n", [], r"line 2: byte 0xe9 is not UTF-8; want a file in UTF-8, as iconv -f cp1252 -t utf-8 makes"),
    (b'user_id,item_id,timestamp\nu,"i,1767000000\n', [], r"line 2: .*; want CSV"),
    (b"user_id,item_id,timestamp\n,i,1767000000\n", [], r"no row is left"),
    (b"user_id,item_id,timestamp\nu,i,1767000000\nu,j,1767000000\nv,i,1767000060\n", [], r"the rows left have 2 different times; want 3 or more"),
])
def test_refuses_a_file(tmp_path, clock, text, args, msg):
    (tmp_path / "e.csv").write_bytes(text)
    with pytest.raises(SystemExit, match=r"e\.csv.*" + msg):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *args])
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("text, msg", [
    (None, r"e\.csv: no such file or directory$"),
    ("user_id,item_id,timestamp\nu,i,1\n".encode("utf-16"), r"e\.csv is in UTF-16; want UTF-8, as iconv -f utf-16 -t utf-8 makes$"),
    ("user_id,item_id,timestamp\nu,i,1\n".encode("utf-16-le"), r"e\.csv is in UTF-16; want UTF-8"),
    *((start + b"\0" * 9, r"e\.csv is a spreadsheet's own file, as \.xlsx, and no CSV; open it and save it as CSV in UTF-8\. If it is an archive, as \.zip, unpack it first") for start in (b"PK\x03\x04", b"\xd0\xcf\x11\xe0")),
    (b"user_id;item_id;timestamp\nu;i;1767000000\n", r"e\.csv separates its columns with ';'; want commas$"),
    (b"user_id\titem_id\ttimestamp\nu\ti\t1767000000\n", r"e\.csv separates its columns with '\\t'; want commas$"),
])
def test_names_a_file_of_another_kind(tmp_path, clock, text, msg):
    if text is not None:
        (tmp_path / "e.csv").write_bytes(text)
    export(tmp_path / "good.csv")
    for args in ([str(tmp_path / "e.csv")], [str(tmp_path / "good.csv"), "--for-sale", str(tmp_path / "e.csv")]):
        with pytest.raises(SystemExit, match=msg):
            split.main([args[0], str(tmp_path / "d"), *args[1:]])
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("data, category", [("my shop", "Shop"), ("shop's", "Shop"), ("a,b", "Shop"), ("d", "My Shop"), ("d", 'S"'), ("d", "a/b"), ("d", "")])
def test_refuses_a_name_the_commands_cannot_take(tmp_path, clock, monkeypatch, data, category):
    """make splits a DATA with a blank in it, and -preload one with a comma."""
    export(tmp_path / "e.csv")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="want letters, digits and"):
        split.main(["e.csv", data, "--category", category])
    assert [p.name for p in tmp_path.iterdir()] == ["e.csv"]


def few_items(path, items, bought):
    """25 customers with an order every ten days on the first bought of items, and the other items in the last order."""
    rows = [[f"u{u}", f"i{(u + n) % bought:02d}", str(NOW - (40 - n) * 240 * HOUR + u * 60_000)] for n in range(40) for u in range(25)]
    rows += [["u0", f"i{i:02d}", str(NOW - HOUR)] for i in range(bought, items)]
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([["user_id", "item_id", "timestamp"]] + rows)


def test_refuses_too_few_items(tmp_path, clock):
    """The build ranks 10 items that a customer does not have, for 20 customers: with fewer who leave 10 it says how
    many items it takes, and with that many the build has them."""
    few_items(tmp_path / "e.csv", 24, 17)
    with pytest.raises(SystemExit, match=r"e\.csv: 0 of the 25 returning users leave 10 of the 24 items for the build to rank; it needs "
                                         r"20 of them, so 27 items or more$"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert not (tmp_path / "d").exists()
    few_items(tmp_path / "e27.csv", 27, 17)
    split.main([str(tmp_path / "e27.csv"), str(tmp_path / "d")])
    build.main(str(tmp_path / "d"), str(tmp_path / "out"), "onnx", False, "Shop")


def shop(path, items, all_of_them, others=20, more=()):
    """An order a day of others customers for one of their 5 items, and of all_of_them more for every item in turn, over
    240 days; more are rows besides."""
    rows = [[f"u{u:02d}", f"i{(u + n) % 5:02d}", str(NOW - (240 - n) * 24 * HOUR + u * 60_000)] for n in range(240) for u in range(others)]
    rows += [[f"all{u}", f"i{n % items:02d}", str(NOW - (240 - n) * 24 * HOUR + (50 + u) * 60_000)] for n in range(240) for u in range(all_of_them)]
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([["user_id", "item_id", "timestamp"]] + list(more) + rows)


def test_a_few_customers_with_everything(tmp_path, clock):
    """Customers who have nearly every item are no golden cases, so a few of them stop neither the split nor the build,
    as long as 20 others leave 10 items."""
    shop(tmp_path / "e.csv", 24, 4)
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    build.main(str(tmp_path / "d"), str(tmp_path / "out"), "onnx", False, "Shop")
    (d,) = (tmp_path / "out").iterdir()
    verify.main(str(d))
    cases = [json.loads(line) for line in (d / "golden.jsonl").read_text().splitlines()]
    assert len(cases) == 20 and all(len(set(c["history"])) == 5 and len(c["top10"]) == 10 for c in cases)
    # Without the 20th the next customer has 17 items, so 10 more than that are enough, whatever the four have.
    mid = [["mid", f"i{i:02d}", str(NOW - (200 - i) * 24 * HOUR)] for i in range(17)] + [["mid", "i00", str(NOW - 2 * 24 * HOUR)]]
    shop(tmp_path / "e19.csv", 24, 4, others=19, more=mid)
    with pytest.raises(SystemExit, match="19 of the 24 returning users leave 10 of the 24 items for the build to rank; it needs 20 of "
                                         "them, so 27 items or more"):
        split.main([str(tmp_path / "e19.csv"), str(tmp_path / "d19")])


def test_items_before_the_retention_do_not_count(tmp_path, clock):
    """What a customer took more than the retention ago is in no history the build ranks for: every customer here took
    each of the 24 items then and 5 since, and one other in the newest file, from which the ranker learns."""
    old = [[f"u{u:02d}", f"i{i:02d}", str(NOW - 700 * 24 * HOUR + (u * 24 + i) * 60_000)] for u in range(20) for i in range(24)]
    new = [[f"u{u:02d}", f"i{5 + u % 8:02d}", str(NOW - 12 * 24 * HOUR + u)] for u in range(20)]
    shop(tmp_path / "e.csv", 24, 0, more=old + new)
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    build.main(str(tmp_path / "d"), str(tmp_path / "out"), "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)


@pytest.mark.parametrize("ident", ["5.90123E+12", "5,90123E+12", "6E+12", "5.90123412e+12"])
def test_refuses_an_id_a_spreadsheet_rounded(tmp_path, clock, ident):
    """Excel shows a long number as 5.90123E+12 and saves that, so different barcodes become one item."""
    for extra, what in (((" " + ident, "i1", T), "user"), (("u1", ident, T), "item")):
        export(tmp_path / "e.csv", extra=[extra])
        with pytest.raises(SystemExit) as e:
            split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
        assert str(e.value).endswith(f"line 302: the {what}, '{what}_id', is {ident!r}, a number that a spreadsheet has rounded, so that "
                                     "different IDs become one; format the column as text and export again")
    export(tmp_path / "e.csv")
    (tmp_path / "s.csv").write_text(f'sku\ni1\n"{ident}"\n')
    with pytest.raises(SystemExit, match=r"s\.csv line 3: the item, 'sku', is .* spreadsheet has rounded"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    export(tmp_path / "sku.csv", extra=[("u1", "12E10", T), ("1E5", "E+12", T)])  # IDs of a shop's own
    split.main([str(tmp_path / "sku.csv"), str(tmp_path / "d")])


@pytest.mark.parametrize("guests, share", [(15, None), (16, "16 of the 316 rows kept, 5.1%"), (100, "100 of the 400 rows kept, 25.0%")])
def test_guests_under_one_id(tmp_path, capsys, clock, guests, share):
    """A shop system may write one customer, as 0, for every guest: a customer with more than 5% of the rows is named."""
    export(tmp_path / "e.csv", extra=[("0", f"i{k % 30}", str(NOW - (300 - k) * HOUR + 1)) for k in range(guests)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    out = capsys.readouterr().out
    assert ("note: customer" in out) == (share is not None)
    if share:
        assert (f"note: customer '0' has {share}; if that is what your shop writes for guests, take those rows out first, since guests "
                "under one ID count as one customer\n") in out


@pytest.mark.parametrize("first, zone, noted", [
    (1, "UTC", True),  # the 1st to the 12th
    (2, "UTC", False),  # to the 13th
    (1, "America/New_York", True),  # to the 12th as written, the 13th in UTC
    (2, "Asia/Shanghai", False),  # to the 13th as written
])
def test_day_and_month_that_may_be_exchanged(tmp_path, capsys, clock, first, zone, noted):
    """No day above 12 in the whole file means the format may have the two the wrong way round: one line says so with
    the dates as read. A day above 12 leaves it out, and so does ISO 8601, which has one order."""
    start = datetime.datetime(2025, 12, first)
    at = [start + datetime.timedelta(minutes=57 * k) for k in range(300)]  # 11 days and 21 hours
    for name, write, args, want in (("a", "%d/%m/%Y %H:%M", ["--time-format", "%d/%m/%Y %H:%M"], noted), ("b", "%Y-%m-%d %H:%M", [], False)):
        with open(tmp_path / f"{name}.csv", "w", newline="") as f:
            csv.writer(f).writerows([["user_id", "item_id", "timestamp"]] + [[f"u{k % 25}", f"i{k % 30}", t.strftime(write)] for k, t in enumerate(at)])
        split.main([str(tmp_path / f"{name}.csv"), str(tmp_path / name), "--timezone", zone, *args])
        out = capsys.readouterr().out
        assert ("note: no day is above 12, so --time-format may have day and month exchanged: read as 2025-12-01 to 2025-12-1" in out) == want, out


def test_refuses_too_few_returning_customers(tmp_path, clock):
    """The build needs 20 customers of the newest file in the oldest too, so fewer are refused before it runs, with the orders that it takes
    and what to show until then."""
    rows = [[f"u{k % 19}", f"i{k % 30}", str(NOW - (400 - k) * HOUR)] for k in range(400)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["user_id", "item_id", "timestamp"]] + rows)
    with pytest.raises(SystemExit, match=r"e\.csv: 19 users of the newest 10% have events in the oldest 80% within the 365 days up to "
                                         r"\S+ \S+; the build needs 20\. The export has too few orders: these are 400 from 2025-\S+ on, and with customers who "
                                         r"come back as often it takes about 600\. If there are older ones, export the last two or three years\. If not, show the best sellers until then, and to "
                                         r"a customer who comes back what they bought most often\. 0 of the 19 customers of the last 365 days bought no product that 7 customers bought, so their lists without own are the best sellers$"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("others, apart, alone, of", [(7, 1, 1, 9), (6, 1, 8, 8), (7, 366, 9, 9)], ids=["seven", "six", "seven, one of whom bought the other over a year before"])
def test_customers_whose_lists_are_best_sellers_alone(others, apart, alone, of):
    """Seven customers stand behind item a, each by another item too, so a gateway reads it for them and for x, who has it alone, and nothing of z. With fewer
    it reads nothing of anybody, and the note says what to do (D420)."""
    assert split.BUYERS == int(re.search(r"\n\tCrowd +=\s(\d+) ", (ROOT / "internal/recommend/recommend.go").read_text())[1]) == 7
    rows = [(day(10) - (apart if n == 0 else 1) * split.DAY, f"c{n}", f"o{n}") for n in range(others)] + [(day(10), f"c{n}", "a") for n in range(others)]
    said = split.best_sellers_alone(sorted([*rows, (day(9), "x", "a"), (day(8), "z", "z")]))
    assert f"{alone} of the {of} customers of the last 365 days bought no product that 7 customers bought" in said
    assert said.startswith("note: ") == ("That is most of them: for new products a shelf of best sellers does as well" in said) == (alone == of)


def test_refuses_an_export_of_too_many_years(tmp_path, clock):
    """Over 20 years a tenth of the rows spans two, so no user's events in the oldest file are within the retention of
    the bundle's settings: the message says to export fewer."""
    rows = [[f"u{k % 25}", f"i{k % 30}", str(NOW - (400 - k) * 18 * 24 * HOUR)] for k in range(400)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["user_id", "item_id", "timestamp"]] + rows)
    with pytest.raises(SystemExit, match=r"0 users of the newest 10% .*; the build needs 20\. The rows between them span 702 days: "
                                         r"export fewer years"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("name", ["train.csv.gz", "valid.csv.gz", "test.csv.gz", "left-out.json"])
def test_never_overwrites(tmp_path, clock, name):
    export(tmp_path / "e.csv")
    (tmp_path / "d").mkdir()
    there = tmp_path / "d" / f"Shop.{name}"
    there.write_bytes(b"mine")
    with pytest.raises(SystemExit, match=f"Shop.{name} exists"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert there.read_bytes() == b"mine" and list((tmp_path / "d").iterdir()) == [there]


@pytest.mark.parametrize("module, name, nth", [(gzip, "GzipFile", 2), (json, "dump", 1)])
def test_a_failed_write_leaves_nothing(tmp_path, clock, monkeypatch, module, name, nth):
    """A disk that fills up while the second file is written, or the last, leaves none of the four, and one line says so."""
    export(tmp_path / "e.csv", extra=[("u1", "gone", T)])
    (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k}\n" for k in range(30)))
    whole = getattr(module, name)
    opened = []

    def full(*args, **kw):
        opened.append(kw)
        if len(opened) == nth:
            raise OSError(28, "No space left on device")
        return whole(*args, **kw)

    monkeypatch.setattr(module, name, full)
    monkeypatch.setattr(sys, "argv", ["split.py", str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    with pytest.raises(SystemExit, match="^the disk is full: the split files do not fit. Make room, "):
        runpy.run_path(split.__file__, run_name="__main__")
    assert list((tmp_path / "d").iterdir()) == []


@pytest.mark.parametrize("cell, names", [
    ("Clothing > Hoodies, Sale", {"Clothing", "Clothing > Hoodies", "Sale"}),
    (r"Toys\, Games > Balls, Toys", {"Toys, Games", "Toys, Games > Balls", "Toys"}),  # a comma in a name
    ("'-20%, 'Tis the season", {"-20%", "'Tis the season"}),  # what WooCommerce guards from a spreadsheet, and what it does not
    ("A>B,C", {"A>B", "C"}),
    ("", set()),
])
def test_the_categories_in_a_cell(cell, names):
    """As WC_CSV_Exporter writes them: ', ' between two, a comma in a name behind a backslash, ' > ' between a category and the one in it, and a ' before
    a cell that starts with =, +, - or @."""
    assert split.categories_of(cell) == names


@pytest.mark.parametrize("head, row", [
    ("item_id,categories", "{item},{names}"),
    # WooCommerce's four columns in a German shop, with its pictures behind them, and in an English one among others
    ("ID,Name,Veröffentlicht,Kategorien", '{item},"Thing, boxed",{published},{names}'),
    ("ID,Name,Veröffentlicht,Kategorien,Bilder", '{item},"Thing, boxed",{published},{names},"https://example.com/1.jpg, https://example.com/2.jpg"'),  # for mail.py
    ("ID,Type,SKU,Name,Published,Categories", "{item},simple,i9,Thing,{published},{names}"),
])
def test_the_categories_of_a_list_for_sale(tmp_path, capsys, clock, head, row):
    """Each category has all of its items, those without a row here too, since a round from events may bring one, and a product of WooCommerce's that is not
    published is not for sale."""
    export(tmp_path / "e.csv")
    names = {"i1": '"Clothing > Hoodies, Sale"', "i2": "Clothing", "new": "Hats"}
    lines = [row.format(item=item, published=1, names=names.get(item, "")) for item in [*(f"i{k}" for k in range(27)), "new"]]
    if "{published}" in row:
        lines += [row.format(item=f"i{27 + k}", published=state, names='"Clothing, Drafts"') for k, state in enumerate((-1, 0, 2))]
    (tmp_path / "s.csv").write_text("\n".join([head, *lines]) + "\n")
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    assert json.loads((tmp_path / "d/Shop.categories.json").read_text()) == {"Clothing": ["i1", "i2"], "Clothing > Hoodies": ["i1"], "Hats": ["new"], "Sale": ["i1"]}
    assert f"\ncategories: 4 in {tmp_path}/s.csv, as 'Clothing' (2 items), 'Clothing > Hoodies' (1 items), 'Sale' (1 items)\n" in capsys.readouterr().out
    assert {i for part in splits(tmp_path / "d") for _, i, _ in part} == {f"i{k}" for k in range(27)}
    if title := re.search("Thing(, boxed)?", row):
        assert sorted((tmp_path / "d/Shop.names.tsv").read_text().splitlines()) == sorted(f"{item}\t{title[0]}" for item in [*(f"i{k}" for k in range(27)), "new"])


@pytest.mark.parametrize("head, names, gone", [
    ("item_id", [], 4),  # the column is not there
    ("item_id,categories", ["", ""], 4),  # or empty
    ("item_id,categories", ["Kleidung > Pullover", "Sale"], 3),  # or in another language
    ("item_id,categories", ["Clothing", "Sale"], 0),  # two of four, which is no more than half
])
def test_most_categories_are_gone(tmp_path, capsys, clock, head, names, gone):
    """If more than half of the last export's categories are gone, the split says what a request for one will get, in a line that weekly.sh shows at its end."""
    export(tmp_path / "e.csv")

    def said(out, head, names, *more):
        (tmp_path / "s.csv").write_text("\n".join([head, *(f"i{k}{',' * head.count(',')}{names[k] if k < len(names) else ''}" for k in range(30))]) + "\n")
        split.main([str(tmp_path / "e.csv"), str(tmp_path / out), "--for-sale", str(tmp_path / "s.csv"), *more])
        return [line for line in capsys.readouterr().out.splitlines() if line.startswith("warning: ")]
    assert said("last", "item_id,categories", ["Clothing > Hoodies", "Sale", "Hats"]) == []
    lines = said("new", head, names, "--last", str(tmp_path / "last"))
    assert len(lines) == (gone > 0)
    if gone:
        assert lines[0].startswith(f"warning: {gone} of the 4 categories of the last export are not in {tmp_path}/s.csv, as 'Clothing', 'Clothing > Hoodies', 'Hats': once "
                                   "this bundle is served, a request for one of them gets a 404. ")
        assert "tick Categories in WooCommerce's export of products" in lines[0]
        assert re.search(re.search(r"^list=\$\(grep -E '([^']*)'", (ROOT / "deploy/weekly.sh").read_text(), re.M)[1], lines[0])


# Lists of 30 items of which 27 to 29 are not on sale, by the SKU, and lists with a flag of another meaning.
@pytest.mark.parametrize("head, row, kept, says", [
    ("ID,Type,SKU,Name,Published,Is featured?", "{n},simple,{item},Thing,{on},0", 27, None),
    ("SKU,Name,Published,Categories", "{item},Thing,{on},Toys", 27, None),
    ("ID,Tipo,SKU,Nombre,Publicado,¿Está destacado?", "9{n},simple,{item},Cosa,{on},0", 30, "3 rows were taken as products for sale, though 'Publicado', a column that the split does not read, has '0' (2), '-1' (1)"),
    ("SKU,Name,Status", "{item},Draft,{word}", 30, "3 rows were taken as products for sale, though 'Status', a column that the split does not read, has 'Archived' (2), 'draft' (1)"),
    ("SKU,Name,Stock,Position", "{item},Private,{n},1", 30, None),
    ("id,sku,name,price,category", "9{n},{item},Thing,9.90,Toys", 30, None), ("id,name,in_stock,sku,image", "9{n},Thing,1,{item},/{n}.jpg", 30, None),  # five columns of a shop's own
    ("ID,Typ,SKU,Name,Veröffentlicht,Ist hervorgehoben?", "9{n},simple,{item},Ding,{shown},0", 30, "3 rows were taken as products for sale, though 'Veröffentlicht', a column that the split does not read, has '0' (3)"),
    ("SKU,Destacado,Publicado", "{item},0,{on}", 30, "3 rows were taken as products for sale, though 'Publicado', a column that the split does not read, has '0' (2), '-1' (1)"),
    *((f"SKU,Name,{flag}", "{item},Thing,{flag}", 30, None) for flag in ("in_stock", "featured", "returnable")), ("SKU,Name,stock", "{item},Thing,{few}", 30, None),
], ids=["all columns", "SKU first", "Spanish", "a status", "neither", "its own five", "its own five with pictures", "German", "Spanish, by the SKU", "in_stock", "featured", "returnable", "a stock of 0 to 2"])
def test_products_that_are_not_on_sale(tmp_path, capsys, clock, head, row, kept, says):
    """Published is read by whatever column the items are known, and a draft or a private product is not for sale. Where another column says so, a warning names it (D480)."""
    export(tmp_path / "e.csv", ("user_id", "SKU", "timestamp"))
    (tmp_path / "s.csv").write_text("\n".join([head, *(row.format(n=k, item=f"i{k}", on=1 if k < 27 else -1 if k == 27 else 0, word="active" if k < 27 else "draft" if k == 27 else "Archived", shown=int(k < 27), flag=k % 2, few=k % 3)
                                                       for k in range(30))]) + "\n")
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *(["--item-column", "SKU"] if "SKU" in head else []), "--for-sale", str(tmp_path / "s.csv")])
    out = capsys.readouterr().out
    assert {i for part in splits(tmp_path / "d") for _, i, _ in part} == {f"i{k}" for k in range(kept)}
    assert [line.startswith(f"warning: {says}: take out of {tmp_path}/s.csv what customers must not see") for line in shown_at_the_end(out)] == [True] * bool(says)
    assert ("note: no category was read in " in out) == ("Categories" not in head)


@pytest.mark.parametrize("item", ["Handle", "Variant SKU"])
def test_published_as_shopify_writes_it(tmp_path, clock, item):
    """TRUE or FALSE in any case, on a product's first line alone. Later lines of a product that is not published are not for sale either, by the handle or the SKU."""
    export(tmp_path / "e.csv", ("user_id", item, "timestamp"))
    lines = [f"{f'i{k}' if item == 'Handle' else f'p{k // 2}'},{'' if k % 2 else ('TRUE', 'true', 'False')[(k >= 20) + (k >= 26)]},{f'i{k}' if item != 'Handle' else f'v{k}'}" for k in range(30)]
    if item == "Handle":  # two lines each
        lines = [line for k in range(30) for line in (f"i{k},{'TRUE' if k < 26 else 'FALSE'},a{k}", f"i{k},,b{k}")]

    def sold(out, lines):
        (tmp_path / "s.csv").write_text("\n".join(["Handle,Published,Variant SKU", *lines]) + "\n")
        split.main([str(tmp_path / "e.csv"), str(tmp_path / out), "--item-column", item, "--for-sale", str(tmp_path / "s.csv")])
        return {i for part in splits(tmp_path / out) for _, i, _ in part}
    assert sold("d", lines) == {f"i{k}" for k in range(26)}
    for cell in ("", "yes", "2026-12-01"):
        with pytest.raises(SystemExit, match=f"s.csv line {len(lines) + 2}: 'Published' is '{cell}'; want 1, 0, -1 or 2, .* or TRUE or FALSE. If the column says it another way, write 1 for a product on sale and 0"):
            sold("none", [*lines, f"another,{cell},i29"])


@pytest.mark.parametrize("text, says", [
    ("id,name,color,price\ni1,Shirt,red,3\n", "line 2: 'color' is 'red'; want 1, 0, -1 or 2, as WooCommerce's export of products has"),
    ("ID,Name,Categories\n1,Thing,Toys\n", "line 1: 'ID,Name,Categories' lacks the column 'Published'. In WooCommerce open Products, Export and choose the columns ID, Name, Published"),
], ids=["another file", "Published was not chosen"])
def test_a_list_that_is_not_woocommerce_s(tmp_path, clock, text, says):
    export(tmp_path / "e.csv")
    (tmp_path / "s.csv").write_text(text)
    with pytest.raises(SystemExit, match=f"s.csv {says}"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])


def test_the_items_for_sale(tmp_path, capsys, clock):
    """Without the file every item stays, and the output says so; a broken line of the file is refused."""
    export(tmp_path / "e.csv")
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "all")])
    assert "every item in the file can be recommended, " in capsys.readouterr().out
    (tmp_path / "s.csv").write_text("price,sku\n1,i3\n2\n")
    with pytest.raises(SystemExit, match=r"s\.csv line 3: 1 fields; want 2, as in line 1"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    # A list of nothing keeps no row, and neither it nor an empty name counts as no list.
    (tmp_path / "s.csv").write_text("price,sku\n")
    left = "no row is left of 300: 0 have no user, 0 a quantity of 0 or below and 300 an item that is not for sale. The first of these is 'i0', and .*s.csv lists "
    with pytest.raises(SystemExit, match=left + "none; want the IDs written one way in both$"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    with pytest.raises(SystemExit, match="^--for-sale names no file"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", ""])
    # The column named for the item is that of the list too, if the list has it.
    export(tmp_path / "named.csv", ("user_id", "code", "timestamp"))
    (tmp_path / "s.csv").write_text("sku,code\n" + "".join(f"x,i{k}\n" for k in range(30)))
    split.main([str(tmp_path / "named.csv"), str(tmp_path / "named"), "--item-column", "code", "--for-sale", str(tmp_path / "s.csv")])
    assert sum(map(len, splits(tmp_path / "named"))) == 300
    (tmp_path / "s.csv").write_text("price,sku\n1,\n1,I0\n1,I1\n")
    with pytest.raises(SystemExit, match=left + "'I0'; want"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])


@pytest.mark.parametrize("item", ["", " ", "NULL", "nan", "None", "NA", r"\N"])
def test_refuses_a_row_without_an_item(tmp_path, clock, item):
    """The words written for a missing value are no item either, where each became one that many customers had."""
    export(tmp_path / "e.csv", extra=[("u1", item, T)])
    with pytest.raises(SystemExit) as e:
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert str(e.value).endswith(f"line 302: the item, 'item_id', is {item!r}; want an item ID, under another name if this is one")


def test_refuses_several_items_in_one_cell(tmp_path, clock):
    """Each line of the bundle's list of items is one item, so a gateway did not start on a bundle with such an ID. It is refused
    also if a list for sale lacks it; a line's end after an ID is a blank."""
    (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k}\n" for k in range(30)))
    export(tmp_path / "e.csv", extra=[("u1", "i1\n", T), ("u1", "i1\ni2", T)])
    for more in [], ["--for-sale", str(tmp_path / "s.csv")]:
        with pytest.raises(SystemExit) as e:
            split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *more])
        assert str(e.value).endswith("line 305: the item, 'item_id', is 'i1\\ni2', several items in one cell; want a row for each item, as WooCommerce's "
                                     "Advanced Order Export writes with 'Add products as' at 'rows'")
    assert not (tmp_path / "d").exists()


@pytest.mark.parametrize("cell", ["i1|i2", "i1,i2", " i1 ; i2;", "2x i1, 1 X i2", "3 × i1|i1", "i1|a", "2x a|i1|1x b",
                                  "i1/i2", "i1 / 2x i2", "i1 + i2", "i1 & i2", "i1 i2", "i1 - i2", "SKU 7 SKU 8", "SKU 7/i1"])
def test_refuses_several_items_between_marks(tmp_path, clock, cell):
    """Each part of the cell is the item of another row, with the number of pieces before it or without. A list for sale, which has no such
    ID, does not come first: it would leave out these rows, and the message would send the reader to the list."""
    (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k}\n" for k in range(30)))
    export(tmp_path / "e.csv", extra=[("u1", cell, T), *(("u1", i, str(NOW - n)) for n, i in enumerate(("1x a", "4x b", "SKU 7", "SKU 8"), 1))])
    for more in [], ["--for-sale", str(tmp_path / "s.csv")]:
        with pytest.raises(SystemExit) as e:
            split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *more])
        assert str(e.value).endswith(f"line 302: the item, 'item_id', is {cell.strip()!r}, several items in one cell, since other rows have each of them alone; want a "
                                     "row for each item, as WooCommerce's Advanced Order Export writes with 'Add products as' at 'rows'. If it is one item, as a "
                                     "set, list it in the file of --for-sale")
    assert not (tmp_path / "d").exists()


def test_ids_that_hold_a_mark(tmp_path, clock):
    """A comma in a size, and a part that is no item: one ID. So are two items with a mark between them that IDs hold, and no blank beside it,
    and a set that the list for sale has under its own ID."""
    ids = ["10,5", "i1,blue", "i1|", "red;i2;", "2x i1", "red/blue", "salt & pepper", "i1 for i2", "SKU 7", "i1-i2", "i1_i2", "i1.i2"]
    export(tmp_path / "e.csv", extra=[("u1", i, str(NOW - n)) for n, i in enumerate(ids)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert set(ids) <= {i for part in splits(tmp_path / "d") for _, i, _ in part}
    export(tmp_path / "set.csv", extra=[("u1", "i1|i2", T)])
    (tmp_path / "s.csv").write_text("sku\ni1|i2\n" + "".join(f"i{k}\n" for k in range(30)))
    split.main([str(tmp_path / "set.csv"), str(tmp_path / "set"), "--for-sale", str(tmp_path / "s.csv")])
    assert "i1|i2" in {i for part in splits(tmp_path / "set") for _, i, _ in part}


@pytest.mark.parametrize("sold, refused", [(3, False), (4, True)])
def test_a_set_in_an_export_with_a_row_for_each_item(tmp_path, clock, sold, refused):
    """Salt, pepper, and salt & pepper, which the shop no longer sells. Three orders have several rows, which an export with an order
    in each cell has not. It is taken for one of these only if such names are in more rows than that."""
    extra = [(f"u{n}", i, str(NOW - n)) for n in range(3) for i in ("salt", "pepper", "i1")] + [("u9", "salt & pepper", str(NOW - 10 - n)) for n in range(sold)]
    export(tmp_path / "e.csv", extra=extra)
    (tmp_path / "s.csv").write_text("sku\nsalt\npepper\n" + "".join(f"i{k}\n" for k in range(30)))
    args = [str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")]
    if refused:
        with pytest.raises(SystemExit, match="is 'salt & pepper', several items in one cell"):
            split.main(args)
    else:
        split.main(args)


def test_users_that_differ_in_capitals(tmp_path, capsys, clock):
    """They stay as they are, and the output counts the people and not their IDs."""
    export(tmp_path / "e.csv", extra=[("U1", "i1", T), ("U2", "i1", T), ("x@Y.z", "i1", T), ("X@y.z", "i1", T), ("x@y.z", "i1", T), ("Only", "i1", T)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert "note: 3 users are here under two IDs or more that differ in capital letters alone, " in capsys.readouterr().out
    assert {"u1", "U1", "x@Y.z", "X@y.z", "x@y.z"} <= {u for part in splits(tmp_path / "d") for u, _, _ in part}
    export(tmp_path / "e2.csv", extra=[("Only", "i1", T)])
    split.main([str(tmp_path / "e2.csv"), str(tmp_path / "d2")])
    assert "capital" not in capsys.readouterr().out
    export(tmp_path / "e3.csv", extra=[("u1", "I1", T), ("u1", "I2", T)])
    split.main([str(tmp_path / "e3.csv"), str(tmp_path / "d3")])
    out = capsys.readouterr().out
    assert "note: 2 items are here under two IDs or more that differ in capital letters alone, and each ID counts as an item" in out and "in the other way alone" not in out


def test_items_that_the_list_for_sale_writes_in_one_way(tmp_path, capsys, clock):
    """I1 is an item of the list in other letters, so its rows are left out and count all the same. OLD and old are both no longer for sale."""
    export(tmp_path / "e.csv", extra=[("u1", "I1", T), ("u2", "I1", T), ("u1", "OLD", T), ("u1", "old", T)])
    (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k}\n" for k in range(30)))
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    out = capsys.readouterr().out
    assert "note: 1 items are here under two IDs" in out and "2 rows are left out, since the list for sale has their items in the other way alone\n" in out


@pytest.mark.parametrize("user, item, says", [
    ("16877.0", "i1", "warning: 1 of the 26 users have an ID that ends in .0, as '16877.0'."),
    ("u1", "22423.0", "warning: 1 of the 31 items have an ID that ends in .0, as '22423.0'."),
    ("16877", "v1.0", None),
])
def test_ids_that_pandas_wrote_as_numbers(tmp_path, capsys, clock, user, item, says):
    export(tmp_path / "e.csv", extra=[(user, item, T)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    out = capsys.readouterr().out
    assert says in out if says else "ends in .0" not in out


def test_blanks_around_ids(tmp_path, capsys, clock):
    """An ID with blanks around it is the ID without them, in the export and in the list of items for sale, and the
    output says so: a request for the customer 1001 would find a stranger where the file had '1001 '."""
    export(tmp_path / "e.csv", extra=[("u1 ", "i1", T), (" u1", " i2\t", T), ("u1", "i1 ", T)])
    (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k} \n" for k in range(30)))
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    rows = [r for part in splits(tmp_path / "d") for r in part]
    assert {u for u, _, _ in rows} == {f"u{k}" for k in range(25)} and {i for _, i, _ in rows} == {f"i{k}" for k in range(30)}
    out = capsys.readouterr().out
    assert f"blanks around IDs dropped: in 3 rows, and in 30 rows of {tmp_path}/s.csv\n" in out
    assert "left out: 1 rows that repeat" in out
    export(tmp_path / "e2.csv")
    split.main([str(tmp_path / "e2.csv"), str(tmp_path / "d2")])
    assert "blanks around" not in capsys.readouterr().out


@pytest.mark.parametrize("form, said", [("%Y-%m-%d", True), ("%Y-%m-%d 00:00:00", True), ("old", True), ("older", False), ("%d.%m.%Y", True), ("%Y-%m-%d %H:00", False)])
def test_times_of_a_day_alone(tmp_path, capsys, clock, form, said):
    """Customer u0 buys i0 in the morning and in the evening of a day. Without the hours the two are one row, and a line says so, also if an old file
    without them has a newer one with them behind it and is the larger part."""
    since = NOW - {"old": 100, "older": 200}.get(form, 0) * HOUR  # from when on the joined file has hours
    day_alone = {"old": "%Y-%m-%d 00:00", "older": "%Y-%m-%d 00:00"}.get(form, form)
    when = lambda ts: time.strftime("%Y-%m-%d %H:30" if ts >= since else day_alone, time.gmtime(ts / 1000))
    noon = NOW - 252 * HOUR  # NOW is midnight
    export(tmp_path / "e.csv", when=when, extra=[("u0", "i0", when(noon + h * HOUR)) for h in (-4, 7)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *(["--time-format", form] if "." in form else [])])
    out = capsys.readouterr().out
    assert (f" of the times in {tmp_path / 'e.csv'} have no hour, so two orders of one customer for the same item on one day count as one. Export the orders with the time of day, as " in out) is said
    assert sum(map(len, splits(tmp_path / "d"))) == 302 - ("%H" not in form)


@pytest.mark.parametrize("user", ["", " ", "NULL", "null", "NaN", "None", "NA", r"\N"])
def test_rows_without_a_user(tmp_path, capsys, clock, user):
    """An empty user and the words a database or a data frame writes for none are no user."""
    export(tmp_path / "e.csv", extra=[(user, "i1", T), (user, "i2", T)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert "left out: 2 rows without a user\n" in capsys.readouterr().out
    assert {u for rows in splits(tmp_path / "d") for u, _, _ in rows} == {f"u{k}" for k in range(25)}


@pytest.mark.parametrize("name", ["Quantity", "qty", "Order Quantity", "Quantity (- Refund)"])
def test_quantities_of_0_or_below(tmp_path, capsys, clock, name):
    """A row whose quantity is 0 or below is no purchase, even one without an item or a time; any other text is one, and
    the output counts the rows without a number and names the first three."""
    below = ["-1", " -2.50 ", "-1,000", "\u22121", "\u2212 1.5", "1-", "1,000.00 -", "(1)", " ( 2.50 ) ",
             "0", " 0 ", "0.00", "0,00", "-0.0", "\u22120", "0-", "(0)"]
    others = ["", "2-pack", "-", "()", "(1", "1-2", "0 pcs", "1,000", "1", "0.5", "10"]
    out = [("u1", "", "", "- 3")] + [("u1", f"x{k}", T, text) for k, text in enumerate(below)]
    kept = [(f"u{k}", f"y{k}", T, text) for k, text in enumerate(others)]
    export(tmp_path / "e.csv", ("user_id", "item_id", "timestamp"))
    with open(tmp_path / "e.csv", newline="") as f:
        head, *rows = csv.reader(f)
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([[*head, name], *([*r, 1] for r in rows), *out, *kept])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    text = 302 + len(out) + others.index("")  # the line of the first of them, after the head and 300 rows
    assert f"left out: {len(out)} rows with a quantity of 0 or below in {name!r}, as cancellations and returns have\n" + (
        f"note: 7 rows kept hold no number in {name!r}, as line {text} '', line {text + 1} '2-pack', line {text + 2} '-': each counts as a purchase, "
        "since the customer of one left out would be offered it again; if they are returns, write them as -1 and split again; if "
        f"{name!r} is not the quantity, name its column with --quantity-column, QUANTITY_COLUMN of make split\n") in capsys.readouterr().out
    got = {i for part in splits(tmp_path / "d") for _, i, _ in part}
    assert {i for i in got if i[0] in "xy"} == {i for _, i, _, _ in kept}


def test_no_quantities(tmp_path, capsys, clock):
    """Without a column of quantities nothing is said of it, and nor is one that names the item."""
    export(tmp_path / "e.csv", ("user_id", "units", "timestamp"))
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--item-column", "units"])
    assert "quantity" not in capsys.readouterr().out


def test_two_columns_of_quantities(tmp_path, capsys, clock):
    """Two columns with a usual name stop it until one is named, and a column without a number is not used."""
    export(tmp_path / "e.csv")
    with open(tmp_path / "e.csv", newline="") as f:
        head, *rows = csv.reader(f)
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([[*head, "Units", "Quantity"], *([*r, "pcs", 1] for r in rows), ("u1", "x1", T, "", "-1")])

    def run(out, *options):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / out), *options])
        return {i for part in splits(tmp_path / out) for _, i, _ in part}, capsys.readouterr().out
    with pytest.raises(SystemExit, match="line 1: 'Units' and 'Quantity' could both be the quantity; name one with --quantity-column, "
                                         "QUANTITY_COLUMN of make split$"):
        run("none")
    with pytest.raises(SystemExit, match="line 1: no column 'Stock' in "):
        run("none", "--quantity-column", "Stock")
    assert not (tmp_path / "none").exists()
    items, out = run("quantity", "--quantity-column", "Quantity")
    assert "x1" not in items and "left out: 1 rows with a quantity of 0 or below in 'Quantity'" in out
    assert "hold no number" not in out
    items, out = run("units", "--quantity-column", "Units")
    assert "x1" in items and "note: 'Units' holds no number, so it was not read as the quantity" in out and "below 0" not in out
    assert "if it is the quantity, as '-2 pcs', write its returns as -1 and split again" in out


@pytest.mark.parametrize("again, says", [
    (("i1", "i2", "i1"), '10% of the newest file\'s rows are an item that their customer had bought before; "own":"auto" in a request gives places to such items, and is worth'),
    (("i1", "o2", "o1"), '3% of the newest file\'s rows are an item that their customer had bought before; "own":"auto" in a request gives places to such items, and was measured only')])
def test_bought_again(tmp_path, capsys, clock, again, says):
    """The share counts an item at an earlier time only, and the shops' record says from where on own is worth trying."""
    # Of the 30 newest of 300 rows 3, or 1, repeat an item of their customer, and 2 one of another customer.
    rows = [(f"u{k % 25}", f"i{(k % 25 + k // 25) % 25}", NOW - (400 - k) * HOUR) for k in range(270)]
    rows += [("u1", again[0], NOW - 50 * HOUR), ("u2", again[1], NOW - 49 * HOUR), ("u1", again[2], NOW - 48 * HOUR)]
    rows += [("u3", "j", NOW - 47 * HOUR), ("u4", "j", NOW - 46 * HOUR)] + [(f"u{k % 25}", "n", NOW - (40 - k) * HOUR) for k in range(25)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([("user_id", "item_id", "timestamp"), *rows])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert len(splits(tmp_path / "d")[2]) == 30
    assert "bought again: " + says in capsys.readouterr().out


@pytest.mark.parametrize("read, says", [
    (69, 'only 9.0% of all rows are of items that 7 users bought, so to show such items send as many own as the shelf has places, as "k":10,"own":10 in a request\n'),
    (70, '"own":"auto" in a request gives places to such items, and is worth trying')])
def test_own_by_the_share_of_items_that_are_read(tmp_path, capsys, clock, read, says):
    """Of 700 rows 70 are of ten items with 7 users each, and the rest of items with 7 rows of 6 users. With one row fewer the tenth item has 6 users
    too, and under a tenth of the rows the split names a number in place of "auto" (D423)."""
    rows = [(f"u{k % 25}", f"p{k // 7}") for k in range(read)] + [(f"u{(3 * (k // 7) + k % 7 % 6) % 25}", f"x{k // 7}") for k in range(700 - read)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([("user_id", "item_id", "timestamp"), *((*row, NOW - (800 - k) * HOUR) for k, row in enumerate(rows))])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert "an item that their customer had bought before; " + says in capsys.readouterr().out


@pytest.mark.parametrize("again, soon", [
    ([(7_000, 20)], "20 of the 20"), ([(7_000, 19)], None), ([(7_000, 20), (72 * HOUR, 180)], "20 of the 200"), ([(7_000, 20), (72 * HOUR, 181)], None),
    ([(0, 300)], None), ([(72 * HOUR, 300)], None)],
    ids=["a second each", "19 rows", "a tenth", "under a tenth", "one time an order", "days later"])
def test_lines_of_one_order_with_times_of_their_own(tmp_path, capsys, clock, again, soon):
    """An item on two lines of an order looks bought again if each line has its own time. The note comes from 20 such rows on that are a tenth of all that repeat."""
    rows = [(f"u{k % 25}", f"i{k}", NOW - (1000 - k) * HOUR) for k in range(300)]
    rows += [(user, item, ts + later) for later, n in again for user, item, ts in rows[:n]]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([("user_id", "item_id", "timestamp"), *rows])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    out = capsys.readouterr().out
    assert ("within an hour" in out) == bool(soon)
    if soon:
        assert (f"\nnote: {soon} rows with an item that their customer had bought before came within an hour of that purchase, and recserve counts each as bought "
                "again; if they are lines of one order, give all its lines the order's one time, here and in /v1/events, and split again\n") in out


def test_a_stale_list_of_items_for_sale(tmp_path, capsys, clock):
    """Items first sold in the export's last 7 days that the list lacks are counted, since the list may be the old one. Others that it
    lacks are items no longer sold, and are not."""
    rows = [("u1", "new", NOW - 6 * 24 * HOUR), ("u2", "new", NOW - 3 * HOUR), ("u3", "newer", NOW - 2 * HOUR), ("u4", "gone", NOW - 280 * HOUR),
            ("u4", "gone", NOW - 2 * HOUR)]
    export(tmp_path / "e.csv", extra=rows)

    def said(out, *items):
        with open(tmp_path / "sale.csv", "w", newline="") as f:
            csv.writer(f).writerows([["item_id"], *([f"i{k}"] for k in range(30)), *([i] for i in items)])
        split.main([str(tmp_path / "e.csv"), str(tmp_path / out), "--for-sale", str(tmp_path / "sale.csv")])
        return [line for line in capsys.readouterr().out.splitlines() if "first sold in the last 7 days" in line]
    assert said("old") == [f"note: 2 items that first sold in the last 7 days of {tmp_path / 'e.csv'} are not in {tmp_path / 'sale.csv'}, so the "
                           "bundle will not hold them: is that list as new as the export?"]
    assert said("new", "new", "newer") == []


def test_a_list_that_lacks_what_sells(tmp_path, capsys, clock):
    """From a tenth of the items of the last 30 days on, the last line says what the list lacks, in the words by which weekly.sh ends with it.
    From a fifth on the split stops, unless told that the list is whole. Items that sold before the 30 days count for neither."""
    before = [(f"u{k % 25}", f"old{k}", NOW - HOUR - 30 * split.DAY - k * HOUR) for k in range(40)]
    export(tmp_path / "e.csv", extra=[*before, ("u1", "i29", NOW - 3 * 24 * HOUR), ("u1", "i28", NOW - 10 * 24 * HOUR), ("u2", "i28", NOW - 10 * 24 * HOUR)])
    mark = re.search(r"list=\$\(grep -E '(.*?)[|]", (ROOT / "deploy/weekly.sh").read_text())[1]

    def said(out, listed, *more, name="e.csv"):
        (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k}\n" for k in range(listed)))
        split.main([str(tmp_path / name), str(tmp_path / out), "--for-sale", str(tmp_path / "s.csv"), *more])
        *_, last = lines = capsys.readouterr().out.splitlines()
        assert len([line for line in lines if mark in line or "warning" in line]) == last.startswith(("warning: ", "note: "))
        return last

    def lacks(n, names):
        return f"{tmp_path}/s.csv lacks {n} of the 30 items that sold in the last 30 days of {tmp_path}/e.csv, as {names}, "
    assert said("two", 28).startswith("curl ")
    assert said("three", 27) == "warning: " + lacks(3, "'i28', 'i29', 'i27'") + ("10%, and 0 of them first sold in the last 7 days. The bundle does not hold them, so nobody "
                                                                               "is shown them. Is the list whole, and as new as the export? If so, add --whole-list")
    assert said("five", 25).startswith("warning: " + lacks(5, "'i28', 'i29', 'i25'") + "17%, ")
    with pytest.raises(SystemExit) as stopped:
        said("six", 24)
    assert str(stopped.value) == lacks(6, "'i28', 'i29', 'i24'") + ("20%, and the bundle would not hold them. The list may be only a part, as one page of an export, or write its "
                                                                     "IDs another way. If it is whole, as in a shop whose items sell out in days, add --whole-list, "
                                                                     "WHOLE_LIST=1 of make split")
    assert not (tmp_path / "six").exists()
    # Products that the list has and does not publish are no part that is missing, and it says how many they are.
    (tmp_path / "s.csv").write_text("sku,Published\n" + "".join(f"i{k},{1 if k < 24 else -1}\n" for k in range(28)))
    with pytest.raises(SystemExit, match="lacks 6 of the 30 items .*, 20% [(]4 of them are in it and not published[)], and the bundle would not hold them"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "six"), "--for-sale", str(tmp_path / "s.csv")])
    assert said("whole", 24, "--whole-list") == "note: " + lacks(6, "'i28', 'i29', 'i24'") + ("20%, and 0 of them first sold in the last 7 days. The bundle does not hold "
                                                                                              "them, so nobody is shown them")
    # Under ten items of the last 30 days decide nothing: the last line says it.
    with open(tmp_path / "few.csv", "w", newline="") as f:
        csv.writer(f).writerows([("user_id", "item_id", "timestamp"), *((f"u{k % 25}", f"i{k % 9}", NOW - (600 - k) * HOUR) for k in range(600)),
                                 *((f"u{k % 25}", f"i{k}", NOW - 40 * split.DAY) for k in range(9, 40))])
    (tmp_path / "s.csv").write_text("sku\n" + "".join(f"i{k}\n" for k in range(4, 40)))
    split.main([str(tmp_path / "few.csv"), str(tmp_path / "few"), "--for-sale", str(tmp_path / "s.csv")])
    assert "s.csv lacks 4 of the 9 items that sold" in capsys.readouterr().out.splitlines()[-1]


def shown_at_the_end(out):
    """The lines on rows taken, which weekly.sh shows again at its end."""
    words = re.search("^list=.*grep -E '([^']*)'", (ROOT / "deploy/weekly.sh").read_text(), re.MULTILINE)[1]
    lines = [line for line in out.splitlines() if " were taken as " in line]
    assert all(re.search(words, line) for line in lines)
    return lines


def order(value):
    """What Shopify writes on the first line of an order alone."""
    return lambda k, back: "" if k % 2 else value


# The columns of four exports beside the customer, the item and the time: a value, or what it is in row k, which went back or did not.
SHOPIFY = {"Name": lambda k, back: f"#{1000 + k // 2}", "Financial Status": order("paid"), "Shipping": order("0.00"), "Taxes": order("0.00"), "Total": order("19.90"),
           "Discount Amount": order("0.00"), "Lineitem quantity": lambda k, back: 1 + k % 2, "Lineitem price": "19.90", "Lineitem discount": "0.00",
           "Refunded Amount": lambda k, back: "" if k % 2 else "19.90" if back else "0.00", "Outstanding Balance": order("0.00"), "Id": order(5_500_000)}
WOOCOMMERCE = {"Order Number": lambda k, back: 1000 + k, "Order Status": "Completed", "Parent Order ID": 0, "Cart Discount Amount": 0, "Order Refund Amount": lambda k, back: 20 * back,
               "Order Total": lambda k, back: 20 * (k % 50 > 0), "Stock Quantity": lambda k, back: k % 9, "Item Cost": 20}
MAGENTO = {"order_id": lambda k, back: 1000 + k, "parent_item_id": "", "store_id": 1, "is_virtual": 0, "is_qty_decimal": 0, "qty_canceled": "0.0000", "price": "19.9500",
           "tax_amount": "0.0000", "discount_amount": "0.0000"}
PLAIN = {"discount": lambda k, back: 0 if k % 4 else -5, "tax": "0.00", "total": lambda k, back: "-19.90" if back else "19.90", "lat": lambda k, back: "52.52" if k % 4 else "-37.81"}


@pytest.mark.parametrize("item, columns, more, named", [
    ("Lineitem sku", SHOPIFY, {}, {}),
    ("SKU", WOOCOMMERCE, {"Quantity (- Refund)": lambda k, back: 1 - back}, {}),
    ("SKU", WOOCOMMERCE, {"Quantity less returns": lambda k, back: 1 - 2 * back}, {"Quantity less returns": 11}),
    ("sku", MAGENTO, {"qty_ordered": "1.0000", "qty_refunded": lambda k, back: f"{back:.4f}"}, {}),
    ("sku", MAGENTO, {"qty_ordered": lambda k, back: "-1.0000" if back else "2.0000"}, {"qty_ordered": 11}),
    ("sku", PLAIN, {"Menge": 1}, {}),
    ("sku", PLAIN, {"Menge": lambda k, back: "1-" if back else 1}, {"Menge": 11}),
    ("sku", PLAIN, {"Menge": lambda k, back: 0 if k == 7 else 1 - 2 * back, "Yen": lambda k, back: 1200 - 2400 * back}, {"Menge": 12, "Yen": 11}),
], ids=["Shopify", "WooCommerce", "WooCommerce, renamed", "Magento", "Magento with returns", "plain", "plain with returns", "plain in whole money"])
def test_returns_in_a_column_that_is_not_read(tmp_path, capsys, clock, item, columns, more, named):
    """Rows with -1 in a column of another name count as purchases, and a warning names it, which weekly.sh shows at its end. A discount, a tax, a free order, a stock count,
    a parent of 0 and a latitude bring none (D477)."""
    columns = {**columns, **more}
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["Customer", item, "Created at", *columns]] + [
            [f"u{k % 25}", f"i{k % 30}", NOW - (300 - k) * HOUR, *(cell(k, k % 27 == 5) if callable(cell) else cell for cell in columns.values())] for k in range(300)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--item-column", item])
    out = capsys.readouterr().out
    assert ("left out: 11 rows with a quantity of 0 or below" in out) == ("Quantity (- Refund)" in columns)
    warnings = shown_at_the_end(out)
    assert len(warnings) == len(named) and all(line.startswith(f"warning: {rows} rows were taken as purchases, though {name!r}, a column that the split does not read, has 0 or less "
                                               f"({rows}): if it is the quantity, name it with --quantity-column") for line, (name, rows) in zip(warnings, named.items()))


def test_a_quantity_beside_that_less_the_returns(tmp_path, capsys, clock):
    """Advanced Order Export can write both, and the second has the returns taken off already."""
    export(tmp_path / "e.csv")
    head, *rows = csv.reader(open(tmp_path / "e.csv", newline=""))
    with open(tmp_path / "s.csv", "w", newline="") as f:
        csv.writer(f).writerows([[*head, "Quantity", "Quantity (- Refund)"], *([*r, 1, k % 10 and 1] for k, r in enumerate(rows))])
    split.main([str(tmp_path / "s.csv"), str(tmp_path / "d")])
    assert "left out: 30 rows with a quantity of 0 or below in 'Quantity (- Refund)'" in capsys.readouterr().out and sum(map(len, splits(tmp_path / "d"))) == 270


@pytest.mark.parametrize("name, less", [("Quantity (\u2212 Refund)", True), ("quantity (\u2013refund)", True), ("Quantity Refund", False), ("quantity_refund", False), ("quantity-refund", False),
                                        ("Qty (- Refund)", True), ("Quantity (- Refunds)", True), ("Quantity\uff08\uff0d Refund\uff09", True), ("Quantity (\u2014 Refund)", True), ("Quantity (\u2011Refund)", True),
                                        ("Menge (- Rückerstattungen)", True), ("Quantité (- Remboursement)", True), ("Quantite\u0301 (- Remboursement)", True), ("Cantidad (- reembolso)", True),
                                        ("Aantal (- terugbetaling)", True), ("Qty Refunds", False), ("Quantity (Refunded)", False), ("Cantidad (reembolsada)", False)])
@pytest.mark.parametrize("beside", [["Quantity"], []], ids=["beside Quantity", "alone"])
def test_the_number_of_pieces_that_went_back(tmp_path, clock, name, less, beside):
    """It is 0 in most rows, those of purchases, so it is no quantity. Only a minus in the brackets makes it the quantity less the returns."""
    export(tmp_path / "e.csv")
    head, *rows = csv.reader(open(tmp_path / "e.csv", newline=""))
    with open(tmp_path / "s.csv", "w", newline="") as f:
        csv.writer(f).writerows([[*head, *beside, name], *([*r, *[1] * len(beside), int((k % 10 == 0) != less)] for k, r in enumerate(rows))])
    split.main([str(tmp_path / "s.csv"), str(tmp_path / "d")])
    assert sum(map(len, splits(tmp_path / "d"))) == (270 if less else 300)


def test_returns_that_the_last_export_counted(tmp_path, clock):
    """Once the column of the quantity is named, the returns are rows gone. The split stops, but says that they are here as returns, and not that orders are missing. --last '' takes it.
    Where orders are missing too it says both, also if they are fewer."""
    export(tmp_path / "e.csv", n=600)
    head, *rows = csv.reader(open(tmp_path / "e.csv", newline=""))

    def run(out, rows, *more):
        with open(tmp_path / "s.csv", "w", newline="") as f:
            csv.writer(f).writerows([[*head, "Menge"], *rows])
        split.main([str(tmp_path / "s.csv"), str(tmp_path / out), *more])
    rows = [[*r, -1 if k % 6 == 1 else 1] for k, r in enumerate(rows)]
    run("last", rows)
    named = "--quantity-column", "Menge", "--last"
    with pytest.raises(SystemExit) as stopped:
        run("next", rows, *named, str(tmp_path / "last"))
    assert "83.3%, are in this one, and want 90% or more: 100 rows of the last export are gone: " in str(stopped.value) and "lacks orders" not in str(stopped.value)
    assert ". 100 of the rows gone are in this one with a quantity of 0 or below, so they are purchases no more. For these that is right if you have just named the column of the quantity or " \
           "moved to this release. If not, look at the quantities in the export. If all of this is right, add --last '' to this one run" in str(stopped.value)
    for lost, here, more in ((120, 80, 120), (60, 90, 60)):
        with pytest.raises(SystemExit, match=f"{here} of the rows gone are in this one with a quantity of 0 or below, .* {more} more are not in this one at all, as customer 'u[0-9]+', item 'i[0-9]+', .*: "
                                             "orders are missing, unless they were cancelled since. If all of this is right, add"):
            run("next", [r for k, r in enumerate(rows) if not 200 <= k < 200 + lost], *named, str(tmp_path / "last"))
    run("next", rows, *named, "")
    assert sum(map(len, splits(tmp_path / "next"))) == 500


def test_orders_that_the_customer_did_not_keep(tmp_path, capsys, clock):
    """Rows whose status says refunded and the like are taken, and named with their column. A word within a text, and refunded in part, is none."""
    said = ["paid", "Refunded", "wc-cancelled", "partially_refunded", "refunded", "test", "a test tube", ""]
    rows = [[f"u{k % 25}", f"i{k % 30}", str(NOW - (300 - k) * HOUR), said[k % 8], "Voided" if k == 9 else "x"] for k in range(300)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["user_id", "item_id", "timestamp", "Financial Status", "note"]] + rows + [["", "i1", str(NOW), "refunded", "x"]])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    out = capsys.readouterr().out
    assert sum(map(len, splits(tmp_path / "d"))) == 300
    assert ("note: 150 rows were taken as purchases, though 'Financial Status', a column that the split does not read, has 'Refunded' (38), 'wc-cancelled' (38), "
            "'refunded' (37): leave out orders not paid yet, refunded, voided, expired, cancelled or failed and test orders in the shop's admin") in out
    assert "note: 1 rows were taken as purchases, though 'note', a column that the split does not read, has 'Voided' (1): " in out


@pytest.mark.parametrize("column, cell, has", [
    ("Cancelled at", "2026-12-01 08:00:00 -0500", "a date"), ("Canceled At", "0000-00-00", None), ("Paid at", "2026-12-01", None), ("is_refunded", "1", "'1'"), ("Refunded", "True", "'True'"),
    ("refunded", "0", None), ("refunded", "19.90", None), ("is_test", "yes", "'yes'"), ("test", "false", None), ("gift", "1", None),
    ("Type", "Return", "'Return'"), ("Type", "refund", "'refund'"), ("Type", "Credit note", "'Credit note'"), ("Status", "chargeback", "'chargeback'"), ("Status", "wc-returned", "'wc-returned'"),
    ("Status", "Declined", "'Declined'")])
def test_flags_and_other_words_of_orders_undone(tmp_path, capsys, clock, column, cell, has):
    export(tmp_path / "e.csv")
    head, *rows = csv.reader(open(tmp_path / "e.csv", newline=""))
    with open(tmp_path / "s.csv", "w", newline="") as f:
        csv.writer(f).writerows([[*head, column], *([*r, cell if k == 9 else ""] for k, r in enumerate(rows))])
    split.main([str(tmp_path / "s.csv"), str(tmp_path / "d")])
    assert [f"though {column!r}, a column that the split does not read, has {has} (1): leave out orders" in line for line in shown_at_the_end(capsys.readouterr().out)] == [True] * bool(has)


@pytest.mark.parametrize("word, noted", [("Pending payment", True), ("wc-pending", True), ("On hold", True), ("wc-on-hold", True), ("on-hold", True), ("unpaid", True),
                                         ("pending", False), ("paid", False)])
def test_orders_that_nobody_has_paid(tmp_path, capsys, clock, word, noted):
    """One row not paid yet is named, and stays. An export with everything paid gets no note, though a delivery is pending."""
    export(tmp_path / "e.csv")
    head, *rows = csv.reader(open(tmp_path / "e.csv", newline=""))
    with open(tmp_path / "s.csv", "w", newline="") as f:
        csv.writer(f).writerows([[*head, "Status"], *([*r, word if k == 9 else "paid"] for k, r in enumerate(rows))])
    split.main([str(tmp_path / "s.csv"), str(tmp_path / "d")])
    assert (f"note: 1 rows were taken as purchases, though 'Status', a column that the split does not read, has {word!r} (1): leave out orders not paid yet, "
            in capsys.readouterr().out) == noted and sum(map(len, splits(tmp_path / "d"))) == len(rows)


def test_an_old_export_is_named(tmp_path, capsys, clock):
    """Served at today's time, events older than the bundle's window and the retention are not read: the output says so."""
    export(tmp_path / "e.csv")
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "new")])
    assert "days old" not in capsys.readouterr().out
    export(tmp_path / "old.csv", when=lambda ts: str(ts - 400 * 24 * HOUR))
    split.main([str(tmp_path / "old.csv"), str(tmp_path / "old")])
    out = capsys.readouterr().out
    # The request printed is at the export's time, where the events are read.
    assert ("an event at today's time deletes the events from more than 365 days before it, here all of them: every user's with the "
            "gateway alone, that event's user's with Valkey\n") in out
    assert "the newest event is 400 days old" in out and f'"ts":{NOW - 400 * 24 * HOUR - HOUR + 1}}}' in out


def test_cut_by_time(tmp_path, clock):
    """Whatever the number of rows at one time, no time is in two files, every file holds rows, and the cuts lie as
    near 80% and 90% of the rows as whole times allow."""
    rng = random.Random(1)
    for case in range(200):
        times = sorted(rng.choices(range(rng.randint(3, 40)), k=rng.randint(30, 200)))
        if len(set(times)) < 3:
            continue
        a, b = split.cuts(times)
        assert 0 < a < b < len(times) and times[a - 1] < times[a] and times[b - 1] < times[b]
        ends = [k for k in range(1, len(times)) if times[k - 1] < times[k]]
        assert abs(a - 0.8 * len(times)) == min(abs(k - 0.8 * len(times)) for k in ends[:-1])
        assert abs(b - 0.9 * len(times)) == min(abs(k - 0.9 * len(times)) for k in ends if k > a)


def orders(rng, days, first=0):
    """Rows (customer, item, time) of a shop that sells 40 a day."""
    return [(f"c{rng.randrange(300)}", f"i{rng.randrange(80)}", NOW - (days - day) * split.DAY + rng.randrange(split.DAY // 1000) * 1000)
            for day in range(first, days) for _ in range(40)]


def written(d, name, rows, made=None):
    """The path of a CSV of rows in d, made at that time, or a minute after its last order."""
    with open(d / f"{name}.csv", "w", newline="") as f:
        csv.writer(f).writerows([("customer_id", "item_id", "timestamp"), *((u, i, iso(ts)) for u, i, ts in rows)])
    os.utime(d / f"{name}.csv", ((made or max(ts for _, _, ts in rows) + 60_000) / 1000,) * 2)
    return str(d / f"{name}.csv")


@pytest.fixture
def weeks(tmp_path, clock, capsys):
    """A shop's last export, split into last/, and the rows of the next one, a week later."""
    rows = orders(random.Random(8), 120)
    split.main([written(tmp_path, "last", [r for r in rows if r[2] < NOW - 7 * split.DAY]), str(tmp_path / "last")])
    capsys.readouterr()
    return tmp_path, rows


def cancelled(rows):
    """Without every twentieth row of the last two weeks, as a shop leaves that deletes cancelled orders."""
    recent = [r for r in rows if r[2] >= NOW - 14 * split.DAY]
    return [r for r in rows if r not in set(recent[::20])]


def day_and_month(row):
    d = datetime.datetime.fromtimestamp(row[2] / 1000, datetime.UTC)
    return (*row[:2], int(d.replace(day=d.month, month=d.day).timestamp() * 1000)) if d.day <= 12 and d.month <= 12 else row


@pytest.mark.parametrize("change, least", [(lambda rows: rows, 100), (cancelled, 99), (lambda rows: [r for r in rows if r[2] >= NOW - 90 * split.DAY], 100)],
                         ids=["the same", "cancelled orders deleted", "a later beginning"])
def test_an_export_that_holds_the_last_one(weeks, capsys, change, least):
    d, rows = weeks
    split.main([written(d, "next", change(rows)), str(d / "next"), "--last", str(d / "last")])
    share = float(re.search(r"of the last export's \d+ rows from .* on, ([0-9.]+)%, are in this one", capsys.readouterr().out)[1])
    assert least <= share <= 100 and (d / "next/Shop.test.csv.gz").exists()


@pytest.mark.parametrize("change, says", [
    (lambda rows: [("C-" + u, i, ts) for u, i, ts in rows], "writes the customer another way"),
    (lambda rows: [(u, "SKU-" + i, ts) for u, i, ts in rows], "writes the item another way"),
    (lambda rows: [(u, i, ts - 5 * HOUR) for u, i, ts in rows], "writes the time another way"),
    (lambda rows: [day_and_month(r) for r in rows], "writes the time another way"),
    (lambda rows: rows[: len(rows) // 2], "this one lacks orders, as customer"),
    (lambda rows: rows[::2], "this one lacks orders, as customer"),
])
def test_an_export_that_does_not(weeks, change, says):
    """It stops before it writes a file, names what differs and shows a row of each export; an empty --last, in that run alone, lets it pass."""
    d, rows = weeks
    csv_, at = written(d, "next", change(rows)), str(d / "next")
    with pytest.raises(SystemExit) as stopped:
        split.main([csv_, at, "--last", str(d / "last")])
    said = str(stopped.value)
    assert re.match(r"\d+ of the last export's \d+ rows from .* on, [0-8]?[0-9]\.?\d*%, are in this one, and want 90% or more: ", said) and says in said
    assert "add --last '' to this one run" in said and not (d / "next").exists()
    if "another way" in says:
        last, this = re.search(r"The last export had (.*?); this one has (.*?)\. Loaded", said).groups()
        differ = [a != b for a, b in zip(last.split(", "), this.split(", "))]
        assert differ == [what in says for what in ("customer", "item", "time")]
    split.main([csv_, at, "--last", str(d / "last"), "--last", ""])
    assert (d / "next/Shop.test.csv.gz").exists()


def regulars(days=365):
    """The rows of a shop whose 60 customers buy the same ten items over and over, 40 rows a day."""
    rng = random.Random(4)
    return [(user := f"c{rng.randrange(60)}", f"i{user}-{rng.randrange(10)}", day(ago) + rng.randrange(split.DAY // 1000) * 1000)
            for ago in range(days, 0, -1) for _ in range(40)]


def stopped_beside(d, rows, this):
    """What the split says of the export this, beside that of rows a week before."""
    split.main([written(d, "last", [r for r in rows if r[2] < day(7)]), str(d / "last")])
    with pytest.raises(SystemExit) as stopped:
        split.main([written(d, "next", this), str(d / "next"), "--last", str(d / "last")])
    return str(stopped.value)


@pytest.mark.parametrize("days, share", [(365, None), (365, 0.15), (60, 0.12)], ids=["four months", "15% of the orders", "12% of two months"])
def test_orders_that_regular_customers_make_again(tmp_path, clock, days, share):
    """A lost order has a twin, another of the same customer and item, and is lost all the same. So it is in a young shop, where the week that is new has
    many such rows. Days one after another without a row are named by the first and the last."""
    rows, rng = regulars(days), random.Random(1)
    lost = {r for r in rows if r[2] < day(7) and (rng.random() < share if share else day(240) <= r[2] < day(120))}
    said = stopped_beside(tmp_path, rows, [r for r in rows if r not in lost])
    gone = r"\d+ of [\d-]+, \d+ of [\d-]+, \d+ of [\d-]+, \d+ of other days" if share else f"all 4800 of {iso(day(240))[:10]} to {iso(day(121))[:10]}"
    assert re.search(rf"want 90% or more: this one lacks orders, as customer 'c\d+', item 'ic[\d-]+', [\d: -]+\. {len(lost)} rows of the last export are gone: {gone}\. If", said)


@pytest.mark.parametrize("change, what", [
    (lambda u, i, ts: (u, i, ts - HOUR), "time"), (lambda u, i, ts: (u, i, ts // 60_000 * 60_000), "time"), (lambda *r: day_and_month(r), "time"),
    (lambda u, i, ts: ("C-" + u, i, ts), "customer"), (lambda u, i, ts: (u, "SKU-" + i, ts), "item"),
], ids=["an hour", "no seconds", "day and month", "customer", "item"])
def test_what_regular_customers_buy_written_another_way(tmp_path, clock, change, what):
    rows = regulars()
    said = stopped_beside(tmp_path, rows, [change(*r) for r in rows])
    assert f"want 90% or more: this one writes the {what} another way. The last export had " in said


def test_items_no_longer_for_sale_are_not_missing(weeks, capsys):
    """The split leaves out their rows, and the export still has them."""
    d, rows = weeks
    (d / "sale.csv").write_text("item_id\n" + "".join(f"i{k}\n" for k in range(40)))
    split.main([written(d, "next", rows), str(d / "next"), "--for-sale", str(d / "sale.csv"), "--whole-list", "--last", str(d / "last")])
    out = capsys.readouterr().out
    assert "rows of 40 items that" in out and "100.0%, are in this one" in out
    # Nor are they new: the bundle does not get them.
    assert f"\n{sum(int(i[1:]) < 40 for _, i, _ in {r for r in rows if r[2] >= NOW - 7 * split.DAY})} rows are new, " in out


def day(ago):
    """The start of the day that many days before NOW, which is a midnight."""
    return NOW - ago * split.DAY


def test_what_differs_from_the_last_export(weeks, capsys):
    """How many rows are gone and of which days, how many are new and how far they go."""
    d, rows = weeks
    lost = {r for ago, n in ((50, 2), (30, 1), (20, 3), (12, 1), (10, 1)) for r in [r for r in rows if day(ago) <= r[2] < day(ago - 1)][:n]}
    split.main([written(d, "next", [r for r in rows if r not in lost]), str(d / "next"), "--last", str(d / "last")])
    new = len({r for r in rows if r[2] >= day(7)})
    assert f"""\
8 rows of the last export are gone: 3 of {iso(day(20))[:10]}, 2 of {iso(day(50))[:10]}, 1 of {iso(day(30))[:10]}, 2 of other days
{new} rows are new, the newest of {iso(day(1))[:10]}
""" in capsys.readouterr().out
    split.main([written(d, "again", [r for r in rows if r[2] < day(7)]), str(d / "again"), "--last", str(d / "last")])
    assert "%, are in this one (" + str(d / "last") + ")\nno row is new: is this the last export again?\n" in capsys.readouterr().out


def test_an_export_that_begins_later(weeks, capsys):
    """The rows from before it are in no share: a swap warns if they are many (D155), and the split says how many they are."""
    d, rows = weeks
    split.main([written(d, "next", [r for r in rows if r[2] >= day(60)]), str(d / "next"), "--last", str(d / "last")])
    older = {r[2] for r in rows if r[2] < day(60)}
    n = len({r for r in rows if r[2] < day(60)})
    assert f"100.0%, are in this one ({d}/last). Its {n} earlier rows, from {iso(min(older))[:10]} on, are not compared, since this one begins later\n" in capsys.readouterr().out


def test_items_that_an_old_list_brings_back(weeks, capsys):
    """The last export's list had left i70 to i79 out. The next one has two of them again and a new item, as a list from before that does. A list that
    is as it was brings nothing back, nor do orders from before the last export's first."""
    d, rows = weeks
    split.main([written(d, "older", [r for r in rows if day(100) <= r[2] < day(7)]), str(d / "older"), "--for-sale", listed(d, range(70))])
    rows = [*rows, *[(f"c{k}", "i99", day(3) + k * 1000) for k in range(30)], *[(f"c{k}", "i98", day(110) + k * 1000) for k in range(30)]]
    capsys.readouterr()
    for name, items, says in (("same", [*range(70), 98, 99], None), ("back", [*range(72), 98, 99], ("'i70'", "'i71'"))):
        split.main([written(d, name, rows), str(d / name), "--for-sale", listed(d, items), "--last", str(d / "older")])
        out = capsys.readouterr().out
        assert ("had no rows in the last export" in out) == bool(says) and "is the file of the last export" not in out
        if says:
            assert re.search(r"note: 2 items of \S+sale\.csv had no rows in the last export's files and have some from that time now, as 'i7[01]', 'i7[01]': they were not for "
                             r"sale then, or their orders were missing\. If you do not sell them, this list is out of date\n", out) and "recommends them" not in out


def test_the_list_of_the_last_export_again(weeks, capsys):
    """The same file week after week brings nothing back, so its checksum tells. One row more or an export split without a list, as by 0.4.0, says nothing."""
    d, rows = weeks
    for name, items, last, says in (("one", range(80), "last", False), ("two", range(80), "one", True), ("three", range(81), "two", False)):
        split.main([written(d, name, rows), str(d / name), "--for-sale", listed(d, items), "--last", str(d / last)])
        assert ("sale.csv is the file of the last export, letter for letter. If you have added or taken off items since" in capsys.readouterr().out) == says


def test_a_list_that_somebody_forgot(weeks, capsys):
    """After an export with a list one without it stops, since what the list left out would be back (D431). With --last '' it goes on, and after one without a list too."""
    d, rows = weeks
    split.main([written(d, "one", rows), str(d / "one"), "--for-sale", listed(d, range(75))])
    with pytest.raises(SystemExit, match="what that list left out would be recommended to everybody. Name the new list with --for-sale FILE"):
        split.main([written(d, "two", rows), str(d / "two"), "--last", str(d / "one")])
    assert not (d / "two").exists()
    split.main([str(d / "two.csv"), str(d / "two"), "--last", ""])
    split.main([str(d / "two.csv"), str(d / "three"), "--last", str(d / "two")])


@pytest.mark.parametrize("gone, says", [
    ("Shop.*", "there is no .*Shop.train.csv.gz, so nobody knows whether the last export came with a list of the items for sale"), ("Shop.valid.csv.gz", "the last export came with a list"),
    ("Shop.for-sale.sha256", "the last export came with a list"), ("Shop.left-out.json", "the last export came with a list")])
def test_a_forgotten_list_after_files_that_are_gone(weeks, capsys, gone, says):
    """Somebody deletes files of the last round to make room, and the next line forgets the list. Nothing else tells that there was one, so it stops as long as it is not known that there
    was none (D431). It goes on with the list, and with --last '', which the last lines then say."""
    d, rows = weeks
    split.main([written(d, "one", rows), str(d / "one"), "--for-sale", listed(d, range(75))])
    for path in list((d / "one").glob(gone)):
        path.unlink()
    with pytest.raises(SystemExit, match=says + ".*--for-sale FILE.*--last ''"):
        split.main([written(d, "two", rows), str(d / "two"), "--last", str(d / "one")])
    assert not (d / "two").exists()
    capsys.readouterr()
    split.main([str(d / "two.csv"), str(d / "two"), "--last", str(d / "one"), "--for-sale", str(d / "sale.csv")])
    with_list = capsys.readouterr().out
    assert "no list of the items for sale" not in with_list and ("note: not compared with the last export" in with_list) == gone.endswith(("*", ".gz"))
    split.main([str(d / "two.csv"), str(d / "three"), "--last", ""])
    assert "note: there is no list of the items for sale, so every item in the file can be recommended" in capsys.readouterr().out


def listed(d, items):
    """The path of a list of these items for sale."""
    (d / "sale.csv").write_text("item_id\n" + "".join(f"i{k}\n" for k in items))
    return str(d / "sale.csv")


def test_what_a_list_for_sale_leaves_out(weeks):
    """The build gets the number of these rows and of their items, and the time of the oldest, since the export still has them, and a round without an export
    the list. If it leaves out nothing the oldest is that of all, and without a list there is no such file."""
    d, rows = weeks
    (d / "sale.csv").write_text("item_id\n" + "".join(f"i{k}\n" for k in range(70)))
    split.main([written(d, "next", rows + rows[:3]), str(d / "next"), "--for-sale", str(d / "sale.csv")])
    out = {r for r in rows if int(r[1][1:]) >= 70}
    assert json.loads((d / "next/Shop.left-out.json").read_text()) == {"events": len(out), "items": 10, "oldest": min(ts for _, _, ts in out), "listed": sorted(f"i{k}" for k in range(70))}
    assert len({r for part in splits(d / "next") for r in part} | out) == len(set(rows))
    split.main([written(d, "whole", rows), str(d / "whole"), "--for-sale", listed(d, range(80))])
    whole = json.loads((d / "whole/Shop.left-out.json").read_text())
    assert [whole[k] for k in ("events", "items", "oldest")] == [0, 0, min(ts for _, _, ts in rows)] and len(whole["listed"]) == 80
    assert not (d / "last/Shop.left-out.json").exists()


@pytest.mark.parametrize("lost, status", [(0, None), (0.15, "lacks orders, as customer")])
def test_items_that_are_deleted(weeks, lost, status):
    """An export that writes the rows of deleted items under another name holds the last one's orders all the same. One that lacks orders besides does not."""
    d, rows = weeks
    (d / "sale.csv").write_text("item_id\n" + "".join(f"i{k}\n" for k in range(45)))
    kept = random.Random(1).sample(rows, round(len(rows) * (1 - lost)))
    args = [written(d, "next", [(u, i if int(i[1:]) < 45 else "0", ts) for u, i, ts in kept]), str(d / "next"), "--for-sale", str(d / "sale.csv"), "--last", str(d / "last")]
    if status:
        with pytest.raises(SystemExit, match=status):
            split.main(args)
    else:
        split.main(args)


def test_a_deleted_item_vouches_for_no_other_of_its_order(tmp_path, clock):
    """Each order has an item that is deleted since. The items for sale of every third are missing, which its other row does not make good."""
    rows = [(u, i, ts) for u, item, ts in orders(random.Random(8), 120) for i in (item, "gone")]
    split.main([written(tmp_path, "last", [r for r in rows if r[2] < day(7)]), str(tmp_path / "last")])
    (tmp_path / "sale.csv").write_text("item_id\n" + "".join(f"i{k}\n" for k in range(80)))
    with pytest.raises(SystemExit, match="8[0-9.]+%, are in this one, and want 90% or more"):
        split.main([written(tmp_path, "next", [(u, i.replace("gone", "0"), ts) for n, (u, i, ts) in enumerate(rows) if n % 6]), str(tmp_path / "next"),
                    "--for-sale", str(tmp_path / "sale.csv"), "--last", str(tmp_path / "last")])


@pytest.mark.parametrize("customers, gone, stops", [(20, 10, True), (20, 9, False), (19, 19, False), (40, 40, True)])
def test_days_that_lost_their_customers(tmp_path, clock, customers, gone, stops):
    """A day of 20 customers or more that lost half of them stops it, though more than 90% of the rows are here. One customer's order of a hundred items
    is one customer, and customers who bought something else on that day still are here. The shop sells on no other day of that month."""
    d, rows = tmp_path, orders(random.Random(8), 120)
    rest = [r for r in rows if not day(55) <= r[2] < day(25)]
    that = [(f"d{k}", f"i{k}", day(40) + k * 1000) for k in range(customers)] + [("d0", f"i{k}", day(40) + 5000) for k in range(1, 80)]
    split.main([written(d, "before", [r for r in rest if r[2] < day(7)] + that), str(d / "before")])
    left = {f"d{k}" for k in range(gone, customers)}
    csv_ = written(d, "next", rest + [r for r in that if r[0] in left] + [("new", "i1", day(40) + k) for k in range(30)])
    if not stops:
        return split.main([csv_, str(d / "next"), "--last", str(d / "before")])
    with pytest.raises(SystemExit) as stopped:
        split.main([csv_, str(d / "next"), "--last", str(d / "before")])
    said = str(stopped.value)
    assert re.match(r"\d+ of the last export's \d+ rows from .* on, 9\d\.\d%, are in this one, but half of the customers or more are gone from 1 of "
                    rf"its days, as {iso(day(40))[:10]}, with {customers - gone} of {customers} left. ", said)
    assert f" are gone: {gone + 79} of {iso(day(40))[:10]}. If you left orders out" in said and "add --last '' to this one run" in said and not (d / "next").exists()
    split.main([csv_, str(d / "next"), "--last", str(d / "before"), "--last", ""])


def test_the_last_export_had_its_customers_mixed_up(tmp_path, clock):
    """Its newest week had them sorted by themselves, and this one is right. The split shows an order of both, and says that the last one may be wrong."""
    rows = sorted(orders(random.Random(8), 120), key=lambda r: r[2])
    last = [r for r in rows if r[2] < day(7)]
    k = sum(ts < day(14) for *_, ts in last)
    wrong = last[:k] + [(u, i, ts) for (_, i, ts), u in zip(last[k:], sorted(u for u, *_ in last[k:]))]
    split.main([written(tmp_path, "last", wrong), str(tmp_path / "last")])
    with pytest.raises(SystemExit) as stopped:
        split.main([written(tmp_path, "next", rows), str(tmp_path / "next"), "--last", str(tmp_path / "last")])
    said = str(stopped.value)
    had, item, when, has = re.search(r"half of the customers or more are gone from 7 of its days, .* Most of them are here with another customer\. The last export had customer "
                                     r"'(\w+)', item '(\w+)', ([\d: .-]+); this one has customer '(\w+)', item '\2', \3\. Look that order up in your shop\. If this export "
                                     r"is right, the last one was wrong, .*, When the last export was wrong, .* add --last '' to this one run", said).groups()
    assert (has, item, when) in {(u, i, iso(ts)) for u, i, ts in rows} and had != has
    assert "\n### When the last export was wrong\n" in (pathlib.Path(__file__).parents[2] / "docs/RUNNING.md").read_text()


def test_a_first_export_with_its_customers_sorted(tmp_path, clock):
    """Each customer's rows then lie together in time, so nobody comes back, and it is not for want of orders."""
    rows = sorted(orders(random.Random(8), 120), key=lambda r: r[2])
    wrong = [(u, i, ts) for (_, i, ts), u in zip(rows, sorted(u for u, *_ in rows))]
    with pytest.raises(SystemExit, match=r": 0 users of .*; the build needs 20\. Nobody came back in \d,\d+ orders, so look whether each has its own customer\. "):
        split.main([written(tmp_path, "first", wrong), str(tmp_path / "first")])


def small_shop(a_day, days=730, seed=5, closed=()):
    """Rows of a shop with that many orders a day, each of one to three items, by 25 customers for each of them, who return."""
    rng = random.Random(seed)
    rows = []
    for ago in range(days, 0, -1):
        if (days - ago) % 7 not in closed:
            for _ in range(a_day):
                user, ts = f"c{rng.randrange(25 * a_day)}", day(ago) + rng.randrange(split.DAY // 1000) * 1000
                rows += [(user, f"i{i}", ts) for i in rng.sample(range(80), rng.randint(1, 3))]
    return rows


def sent_back(rows, ago, share):
    """Without the orders of the last days that came back in the week."""
    rng, orders_ = random.Random(2), sorted({(u, ts) for u, _, ts in rows if ts >= day(ago)})
    back = set(rng.sample(orders_, round(share * len(orders_))))
    return [r for r in rows if (r[0], r[2]) not in back]


def fewer(rows, ago, share):
    rng = random.Random(3)
    return [r for r in rows if r[2] < day(ago) or rng.random() < share]


@pytest.mark.parametrize("a_day", [2, 8, 30])
@pytest.mark.parametrize("last, this", [
    (lambda rows: rows, lambda rows: rows),
    (lambda rows: [r for r in rows if r[2] >= day(728)], lambda rows: [r for r in rows if r[2] >= day(721)]),
    (lambda rows: rows, lambda rows: sent_back(rows, 28, 0.2)),
    (lambda rows: fewer(rows, 21, 0.08), lambda rows: fewer(rows, 21, 0.08)),
], ids=["a week more", "two years that move on", "a fifth sent back", "8% of the orders after a holiday"])
@pytest.mark.parametrize("closed", [(), (5, 6)], ids=["", "closed at weekends"])
def test_a_sound_export_of_a_small_shop(tmp_path, clock, a_day, last, this, closed):
    rows = small_shop(a_day, closed=closed)
    split.main([written(tmp_path, "last", [r for r in last(rows) if r[2] < day(7)]), str(tmp_path / "last")])
    split.main([written(tmp_path, "next", this(rows)), str(tmp_path / "next"), "--last", str(tmp_path / "last")])


@pytest.mark.parametrize("a_day, first, end", [(2, 80, 50), (8, 80, 50), (8, 80, 73), (30, 80, 79)])
def test_days_that_a_small_shop_s_export_lacks(tmp_path, clock, a_day, first, end):
    """A month, a week or a day without an order in the export, of a shop with too few customers a day to tell by one: days that lie together are taken
    together until they have 20."""
    rows = small_shop(a_day)
    split.main([written(tmp_path, "last", [r for r in rows if r[2] < day(7)]), str(tmp_path / "last")])
    with pytest.raises(SystemExit) as stopped:
        split.main([written(tmp_path, "next", [r for r in rows if not day(first) <= r[2] < day(end)]), str(tmp_path / "next"), "--last", str(tmp_path / "last")])
    n, a, b, left, of = re.search(r"%, are in this one, but half of the customers or more are gone from (\d+) of its days, as ([\d-]+)(?: to ([\d-]+))?, with (\d+) of (\d+) left",
                                  str(stopped.value)).groups()
    assert 1 <= int(n) <= first - end + 20 and int(of) >= 20 and 2 * int(left) <= int(of) and (b is None) == (a_day == 30)
    assert iso(day(first + 20))[:10] <= a <= iso(day(end))[:10]


def test_a_month_that_is_gone(weeks):
    d, rows = weeks
    with pytest.raises(SystemExit, match=rf"9[0-9.]+%, are in this one, but half of the customers or more are gone from 9 of its days, as {iso(day(60))[:10]}, with 0 of \d+ left"):
        split.main([written(d, "next", [r for r in rows if not day(60) <= r[2] < day(51)]), str(d / "next"), "--last", str(d / "last")])


def test_nothing_to_compare_with(weeks, capsys):
    d, rows = weeks
    csv_ = written(d, "next", rows)
    split.main([csv_, str(d / "first"), "--last", str(d / "none"), "--for-sale", listed(d, range(80))])
    assert f"note: not compared with the last export, since there is no {d}/none/Shop.train.csv.gz" in capsys.readouterr().out
    old, late = ([r for r in rows if (r[2] >= NOW - 60 * split.DAY) is new] for new in (False, True))
    split.main([written(d, "old", old), str(d / "old")])
    split.main([written(d, "late", late), str(d / "late"), "--last", str(d / "old")])
    assert f"note: not compared with the last export, since {d}/old has no row from " in capsys.readouterr().out


def warned(capsys):
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith("warning: ") and "has no order" in line]


@pytest.mark.parametrize("a_day, closed, gone, says", [
    (40, (), (), None),
    (40, (), (4,), "on 2025-12-28, where the shop usually has 40"),
    (40, (), (5, 4, 3), "from 2025-12-27 to 2025-12-29, where the shop usually has 120"),
    (40, (3,), (6, 4), "from 2025-12-26 to 2025-12-28, where the shop usually has 80"),  # and closed on the 27th, which joins the two
    (40, (3,), (), None),
    (5, (), (4,), None),
    (5, (), (5, 4), "from 2025-12-27 to 2025-12-28, where the shop usually has 10"),
    (40, (), (9,), None),  # which the last export lacked too, and its round said so
], ids=["whole", "a day", "three days", "around a closed day", "a closed day", "a small shop's day", "a small shop's two days", "a day of the last export"])
def test_days_without_an_order(tmp_path, capsys, clock, a_day, closed, gone, says):
    """Days since the last export on which the shop usually sells are named once, a weekday on which it is closed is not, nor is what chance can do."""
    rows = small_shop(a_day, days=120, closed=closed)
    left = [r for r in rows if not any(day(ago) <= r[2] < day(ago - 1) for ago in gone)]
    split.main([written(tmp_path, "last", [r for r in left if r[2] < day(7)]), str(tmp_path / "last")])
    capsys.readouterr()
    split.main([written(tmp_path, "next", left), str(tmp_path / "next"), "--last", str(tmp_path / "last")])
    said = warned(capsys)
    assert [line.split("with a customer ")[1].split(". If")[0] for line in said] == [says] * bool(says)


def test_days_without_an_order_are_the_shop_s_own(tmp_path, capsys, clock):
    """A shop in Tokyo that lacks the 28th of its own days lacks parts of two days of UTC."""
    rows = [r for r in small_shop(40, days=120) if not day(4) - 9 * HOUR <= r[2] < day(3) - 9 * HOUR]
    tokyo = [(u, i, ts + 9 * HOUR) for u, i, ts in rows if ts < NOW - 9 * HOUR]
    for name, zone, says in (("own", "Asia/Tokyo", 1), ("utc", "UTC", 0)):
        csv_ = written(tmp_path, name, tokyo if zone != "UTC" else rows)
        split.main([csv_, str(tmp_path / name), "--timezone", zone])
        assert len(warned(capsys)) == says


@pytest.mark.parametrize("days, lost, closed, made, says", [
    (400, 4, None, 0, "of 2025-12-27, and the file was made on 2026-01-01. On the 4 days between, your shop usually has 40 orders"),
    (400, 0, None, 0, None),
    (400, 2, None, 0, None),
    (300, 4, None, 0, None),
    (400, 4, 100, 0, None),
    (450, 4, 420, 0, "On the 4 days between"),
    (400, 4, None, 4, None),
    (400, 20, None, 0, None),  # an old export, of which another note says so
], ids=["four days", "whole", "two days", "under a year of orders", "a shop that was closed for two weeks", "closed longer ago", "a file of four days ago", "weeks"])
def test_an_export_that_broke_off(tmp_path, capsys, clock, days, lost, closed, made, says):
    """Between an export's newest order and the time of its file no more days without an order lie than the shop knew in the year before (D391)."""
    rows = [r for r in small_shop(10, days=days) if r[2] < day(lost) and not (closed and day(closed + 14) <= r[2] < day(closed))]
    os.utime(path := written(tmp_path, "e", rows), (day(made) / 1000,) * 2)
    split.main([path, str(tmp_path / "e")])
    said = [line for line in capsys.readouterr().out.splitlines() if "the file broke off" in line]
    assert len(said) == bool(says) and all(says in line for line in said)


@pytest.mark.parametrize("column, customers, orders_, warns", [("Country", 30, 1500, True), ("Country", 30, 1470, False), ("Customer ID", 200, 1500, False)],
                         ids=["a country", "a small shop with good customers", "customers"])
def test_a_customer_column_that_is_none(tmp_path, capsys, clock, column, customers, orders_, warns):
    """A few values with fifty orders each may be countries. The split names three, and the column that looks like customers, and goes on."""
    rng = random.Random(4)
    rows = []
    for k in range(orders_):
        buyer, when = rng.randrange(200), iso(NOW - (orders_ - k) * HOUR)
        rows += [[k, f"i{i}", f"thing {i}", rng.randrange(900), when, f"b{buyer}", f"land {buyer % customers}"] for i in rng.sample(range(150), 3)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["Invoice", "StockCode", "Description", "Price", "InvoiceDate", "Buyer", column], *rows])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--user-column", column])
    last = capsys.readouterr().out.splitlines()[-1]
    assert last.startswith("warning: ") == warns
    if warns:
        assert "was read from 'Country', which has 30 values in 1500 orders, as 'land " in last and "'Buyer' looks more like them, with 200 values, as 'b" in last
        assert last.endswith("split again with --user-column Buyer")


def test_a_customer_column_of_three_values(tmp_path, clock):
    """Such an export is refused, as before, but no longer told that the shop is too small."""
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["customer_id", "item_id", "timestamp"], *([("web", "till", "phone")[k % 3], f"i{k % 30}", NOW - (300 - k) * HOUR] for k in range(300))])
    with pytest.raises(SystemExit, match=r"the build needs 20\. Look at the column first: the customer was read from 'customer_id', which has 3 values in 300 orders"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])


def test_the_names_of_the_items(tmp_path, clock):
    """From the export's own column, the newest row's, or from the list for sale, which goes first; cut for a mail. A column called name may hold a customer's."""
    export(tmp_path / "e.csv", ("user_id", "item_id", "timestamp"), n=300)
    with open(tmp_path / "e.csv", newline="") as f:
        head, *rows = csv.reader(f)
    for head_, name in ((["Name", "Description"], lambda k: ["Jane", f"Thing {k},\n boxed"]), (["Name"], lambda k: ["Jane"])):
        with open(tmp_path / "named.csv", "w", newline="") as f:
            csv.writer(f).writerows([[*head, *head_], *([*r, *name(k)] for k, r in enumerate(rows))])
        with open(tmp_path / "sale.csv", "w", newline="") as f:
            csv.writer(f).writerows([["item_id", "Name"], ["i1", "Ünique and " + "so " * 30], *([f"i{k}", ""] for k in range(30) if k != 1)])
        out = tmp_path / f"d{len(head_)}"
        split.main([str(tmp_path / "named.csv"), str(out), "--for-sale", str(tmp_path / "sale.csv")])
        names = dict(line.split("\t") for line in (out / "Shop.names.tsv").read_text().splitlines())
        assert names == {"i1": "Ünique and " + "so " * 22 + "so"} | ({f"i{k}": f"Thing {270 + k}, boxed" for k in range(30) if k != 1} if len(head_) == 2 else {})


def sent(d, rows, lag=2000):
    """The path of what ingest -purchases writes of rows, each lag after its time."""
    with open(d / "sent.csv", "w", newline="") as f:
        csv.writer(f).writerows([("came", "user_id", "item_id", "ts"), *((ts + lag, u, i, ts) for u, i, ts in rows)])
    return str(d / "sent.csv")


def from_events(d, name, last, rows, *options, lag=2000):
    """A round from the events of rows after that of last, both in d."""
    since, zone, *_ = (d / last / "Shop.exported").read_text().split()
    split.main([sent(d, rows, lag), str(d / name), "--last", str(d / last), "--since", since, "--timezone", zone, *options])


@pytest.fixture
def live(tmp_path, clock, capsys):
    """A shop of 10 orders a day that sends them, and the split of its export of a week ago, in last/."""
    rows = small_shop(10, days=120)
    split.main([written(tmp_path, "last", [r for r in rows if r[2] < day(7)]), str(tmp_path / "last"), "--timezone", "UTC"])
    capsys.readouterr()
    return tmp_path, rows


def in_melbourne(rows):
    """Rows with the times that an export of a shop in Melbourne has, read as UTC."""
    return [(u, i, ts + 11 * HOUR) for u, i, ts in rows]


def test_rounds_from_events(tmp_path, clock, capsys):
    """Two rounds from the events of a shop in Melbourne give the files of the export at each one's time, byte for byte. What the last list for sale left out
    stays out, also if it had not sold yet, as i79, which nothing tells from a new item (D430). One that the list has and that sells only since is in, with its
    name and category (D357). An export after them moves the time from which on events are new, and one with a new list names no new item as back."""
    rows = [r for r in small_shop(10, days=120) if r[1] != "i79" and (r[1] != "i60" or r[2] >= day(7))] + [(f"c{n}", "i79", day(5) + n * 1000) for n in range(3)]
    old = tmp_path / "old.csv"
    old.write_text("item_id,name,categories\n" + "".join(f"i{k},Thing {k},Toys\n" for k in range(70)))
    zone, out = ("--timezone", "Australia/Melbourne"), {f"i{k}" for k in range(70, 80)}
    split.main([written(tmp_path, "e", in_melbourne([r for r in rows if r[2] < day(7)]), day(7)), str(tmp_path / "e0"), "--for-sale", str(old), *zone])
    for n, ago in ((1, 3), (2, 0)):
        this = [r for r in rows if r[2] < day(ago)]
        split.main([written(tmp_path, "e", in_melbourne(this), day(ago)), str(tmp_path / f"e{n}"), "--for-sale", str(old), *zone])
        capsys.readouterr()
        from_events(tmp_path, f"v{n}", f"v{n - 1}" if n > 1 else "e0", [r for r in this if r[2] >= day(14)])
        said = capsys.readouterr().out
        for name in ("train", "valid", "test"):
            assert (tmp_path / f"v{n}/Shop.{name}.csv.gz").read_bytes() == (tmp_path / f"e{n}/Shop.{name}.csv.gz").read_bytes()
        late = [item for _, item, ts in this if item in out and ts >= day(7)]
        some = re.search(f"and {len(late)} more, of {len(set(late))} items that the last list for sale does not have [(](.*) and {len(set(late)) - 5} more[)], stay out until a new one: make a new export by", said)[1]
        counts = [late.count(item) for item in some.split(", ")]  # the five that sold most
        assert counts == sorted(map(late.count, set(late)), reverse=True)[:5]
        assert "purchases without a customer" not in said and "categories of the last export" not in said
        assert "every item in the file can be recommended" not in said  # what the last list left out stays out
        for name in ("left-out.json", "exported", "for-sale.sha256", "categories.json", "names.tsv"):
            assert (tmp_path / f"v{n}/Shop.{name}").read_text() == (tmp_path / f"e0/Shop.{name}").read_text()
    assert "i60" in json.loads((tmp_path / "v2/Shop.categories.json").read_text())["Toys"] and "\ni60\tThing 60\n" in (tmp_path / "v2/Shop.names.tsv").read_text()
    assert not any(item == "i79" for part in splits(tmp_path / "v2") for _, item, _ in part)
    (tmp_path / "now.csv").write_text(old.read_text() + "i79,Thing 79,Toys\n")
    split.main([written(tmp_path, "e", in_melbourne(rows), NOW), str(tmp_path / "e3"), "--for-sale", str(tmp_path / "now.csv"), "--last", str(tmp_path / "v2"), *zone])
    assert "3 rows are new, the newest of" in (said := capsys.readouterr().out) and "had no rows in the last export" not in said
    newest = [max(ts for _, _, ts in rows if ts < day(ago)) for ago in (7, 0)]
    assert [(tmp_path / name / "Shop.exported").read_text() for name in ("v2", "e2")] == [f"{ts} Australia/Melbourne {day(ago)}\n" for ts, ago in zip(newest, (7, 0))]


def test_a_round_from_events_with_a_new_list(tmp_path, clock, capsys):
    """It has the files of an export with that list, byte for byte: a new item is in, one taken off is out, and one that neither list has stays out. The rounds
    after it go by this list. What both lists left out counts for the build, and a list that lacks a fifth of what sells stops the round (D430)."""
    rows = [r for r in small_shop(10, days=120) if r[1] not in ("i78", "i79")] + [(f"c{n}", i, day(5) + n * 1000) for n in range(3) for i in ("i78", "i79")]
    was, now, half = (tmp_path / f"{name}.csv" for name in ("was", "now", "half"))
    was.write_text("item_id,name,categories\n" + "".join(f"i{k},Thing {k},Toys\n" for k in range(70)))
    now.write_text("item_id,name,categories\n" + "".join(f"i{k},Thing {k},Books\n" for k in [*range(5), *range(6, 70), 79]))
    half.write_text("item_id\n" + "".join(f"i{k}\n" for k in range(40)))
    split.main([written(tmp_path, "e0", [r for r in rows if r[2] < day(7)]), str(tmp_path / "e0"), "--for-sale", str(was), "--timezone", "UTC"])
    split.main([written(tmp_path, "e1", rows), str(tmp_path / "e1"), "--for-sale", str(now), "--timezone", "UTC"])
    capsys.readouterr()
    late = [r for r in rows if r[2] >= day(14)]
    from_events(tmp_path, "v1", "e0", late, "--for-sale", str(now))
    said = capsys.readouterr().out
    from_events(tmp_path, "v2", "v1", late)
    for name in ("v1", "v2"):
        for part in ("train", "valid", "test"):
            assert (tmp_path / f"{name}/Shop.{part}.csv.gz").read_bytes() == (tmp_path / f"e1/Shop.{part}.csv.gz").read_bytes()
        assert (tmp_path / f"{name}/Shop.categories.json").read_text() == (tmp_path / "e1/Shop.categories.json").read_text()
        assert (tmp_path / f"{name}/Shop.exported").read_text() == (tmp_path / "e0/Shop.exported").read_text()
        assert "\ni79\tThing 79\n" in (tmp_path / f"{name}/Shop.names.tsv").read_text()
    assert " items that this list for sale does not have (" in said and "categories of the last export are not in" in said
    now.write_text("item_id,name,categories\n" + "".join(f"i{k},Thing {k},Toys\n" for k in range(80) if k not in (5, 78)))
    from_events(tmp_path, "v4", "v2", late, "--for-sale", str(now))
    assert " of 2 items that this list for sale does not have (i5, i78), stay out until a new one" in capsys.readouterr().out
    (tmp_path / "v2/Shop.left-out.json").unlink()  # which is the list for a round that has none
    with pytest.raises(SystemExit, match="v2/Shop.left-out.json is gone, so nobody knows which items the last list for sale had. Name a list with --for-sale FILE"):
        from_events(tmp_path, "v3", "v2", late)
    before, after = (json.loads((tmp_path / f"{name}/Shop.left-out.json").read_text()) for name in ("e0", "v1"))
    assert after["events"] == before["events"] + len({r for r in rows if r[1] == "i5" and r[2] < day(7)}) and after["items"] == before["items"] + 1 and "i5" not in after["listed"]
    with pytest.raises(SystemExit, match="half.csv lacks .* items that sold in the last 30 days"):
        from_events(tmp_path, "v3", "e0", late, "--for-sale", str(half))
    for part in ("test", "valid", "train"):  # somebody has deleted the orders of the last round, in part or whole
        (tmp_path / f"v1/Shop.{part}.csv.gz").unlink()
        with pytest.raises(SystemExit, match=f"v1/Shop.{part}.csv.gz is gone, and a round without an export needs .* Run one round with a new export, as weekly.sh new-orders.csv with --for-sale"):
            from_events(tmp_path, "v3", "v1", late)
    assert not (tmp_path / "v3").exists()


def test_an_order_paid_after_the_export(live):
    """It comes as an event with a time before the export's end. It counts once, whether the export has it or not, and also if the export gives no seconds. The
    same purchase a minute and a half later is another one."""
    d, rows = live
    before, after = ([r for r in rows if (r[2] < day(7)) is so] for so in (True, False))
    lacked, held = ("c1", "i1", day(8) + 12_000), before[-40]
    again = (*held[:2], held[2] + 90_000)
    minutes = [(u, i, ts // 60_000 * 60_000) for u, i, ts in before]
    split.main([written(d, "minutes", minutes), str(d / "minutes"), "--timezone", "UTC"])
    for name, export_ in (("last", before), ("minutes", minutes)):
        with open(sent(d, [r for r in rows if r[2] >= day(14)]), "a", newline="") as f:
            csv.writer(f).writerows([(NOW, u, i, ts) for u, i, ts in (lacked, held, again)])
        split.main([str(d / "sent.csv"), str(d / f"of-{name}"), "--last", str(d / name), "--since", (d / name / "Shop.exported").read_text().split()[0]])
        assert sorted(r for part in splits(d / f"of-{name}") for r in part) == sorted({*export_, *after, lacked, again})


def test_orders_cancelled_before_the_export(live, capsys):
    """Six orders after the last one that stays are cancelled, and of that one a line was sent back, and the export is made at once. The rounds from events after
    it do not bring them back, and say how many they left out. The orders placed since are all there, also one that comes two seconds after the file was made (D437)."""
    d, rows = live
    before, after = ([r for r in rows if (r[2] < day(7)) is so] for so in (True, False))
    end, made = max(ts for _, _, ts in before), min(ts for _, _, ts in after)
    made_up = [(f"x{n}", i, end + (made - end) // 8 * (n + 1)) for n in range(6) for i in ("i1", f"i{n + 2}")]
    made_up.append((before[-1][0], "i-back", end))  # its event came two seconds after the order
    split.main([written(d, "at-once", before, made), str(d / "at-once"), "--timezone", "UTC"])
    capsys.readouterr()
    came = [r for r in rows if r[2] >= day(14)] + made_up
    for name, last, now in (("v1", "at-once", day(3)), ("v2", "v1", NOW)):
        from_events(d, name, last, [r for r in came if r[2] < now])
        assert "left out: 13 purchases came after the last order of the last export and before its file was made" in capsys.readouterr().out
        assert {r for part in splits(d / name) for r in part} == {*before, *(r for r in after if r[2] < now)}


@pytest.mark.parametrize("days, lost, made, there", [(120, 0, -30 * split.DAY, True), (400, 4, 4 * split.DAY, True), (120, 4, 4 * split.DAY, False)],
                         ids=["a file older than its last order", "an export that broke off", "in a shop's first year"])
def test_a_file_whose_time_does_not_say_when_the_export_was_made(tmp_path, clock, days, lost, made, there):
    """Then the last order says it: what came after it is new, and an order cancelled days before it is out. In the first year nothing tells an export that broke
    off (D391)."""
    rows = small_shop(10, days=days)
    before = [r for r in rows if r[2] < day(7 + lost)]
    end = max(ts for _, _, ts in before)
    split.main([written(tmp_path, "last", before, end + made), str(tmp_path / "last"), "--timezone", "UTC"])
    from_events(tmp_path, "next", "last", [r for r in rows if r[2] >= day(21)] + [("x0", "i1", end - 2 * split.DAY)])
    assert ({r for part in splits(tmp_path / "next") for r in part} == set(rows)) is there


@pytest.mark.parametrize("ahead", [100_000, 50 * 60_000, 3 * HOUR], ids=["100 seconds", "50 minutes", "3 hours"])
def test_an_order_dated_after_the_export_was_made(live, ahead):
    """A till whose clock is fast, or an order typed in for later, is the last of the export. The orders that come between the export and its date are new."""
    d, rows = live
    before = [r for r in rows if r[2] < day(7)]
    made = max(ts for _, _, ts in before) + 60_000
    since = [("c1", "i1", made + 30_000), ("c2", "i2", made + 20 * 60_000), ("c3", "i3", made + 2 * HOUR)]
    till = ("c4", "i4", made + ahead)
    split.main([written(d, "till", [*before, till], made), str(d / "till"), "--timezone", "UTC"])
    from_events(d, "next", "till", [r for r in rows if r[2] >= day(14)] + since)
    assert {r for part in splits(d / "next") for r in part} == {*rows, till, *since}


def test_orders_that_a_file_dated_too_late_leaves_out_are_all_counted(live, capsys):
    """The clock of the shop is 20 minutes ahead, and so is the time that it gives the file. The orders of the 20 minutes after the export count as cancelled, and
    the report says how many they are."""
    d, rows = live
    before = [r for r in rows if r[2] < day(7)]
    end = max(ts for _, _, ts in before)
    split.main([written(d, "fast", before, end + 60_000), str(d / "fast"), "--timezone", "UTC"])
    capsys.readouterr()
    lost = [(f"c{n}", f"i{n}", end + n * 60_000) for n in (2, 6, 13)]
    from_events(d, "next", "fast", [r for r in rows if r[2] >= day(14)] + lost, lag=-20 * 60_000)
    assert "left out: 3 purchases came" in capsys.readouterr().out
    assert not set(lost) & {r for part in splits(d / "next") for r in part}


MADE_UP = [(f"x{n}", "i1", n + 1) for n in range(6)]
TILL, BEFORE, SINCE = ("c4", "i4", 50), [("c1", "i1", 10)], [("c2", "i2", 30), ("c3", "i3", 45)]


@pytest.mark.parametrize("first, second, sent_, there, says, options", [
    (([], 10), ([], 4 * 1440), MADE_UP, [], "left out: 6 purchases came", ()),
    (([], 4 * 1440), ([], 10), SINCE, SINCE, "", ()),
    (([TILL], 1), ([TILL, *BEFORE], 21), [*BEFORE, *SINCE], [TILL, *BEFORE, *SINCE], "", ()),
    (([], 0), ([], 20), MADE_UP, MADE_UP, "", ()),
    ((MADE_UP, 10), ([], 20), MADE_UP, MADE_UP, "", ()),
    ((MADE_UP, 10), ([], 20), MADE_UP, [], "left out: 6 purchases came", ("--last", "")),
], ids=["the same file copied anew", "the file itself after its copy", "a last order dated ahead in both", "no order since but cancelled ones", "an older file copied anew, or cancelled ones that the last export has", "the same, and the owner says so"])
def test_an_export_without_a_later_order(live, capsys, first, second, sent_, there, says, options):
    """The orders that each export has beside the shop's, and when its file was made, in minutes from the shop's last order. An export without an order later than the last
    one's may be an old file copied anew, so what came since the last one is new, and what had been cancelled before that stays out. Where nothing but cancelled orders came
    since, these are back, unless the round has --last '' (D437)."""
    d, rows = live
    end = max(ts for _, _, ts in rows if ts < day(7) - HOUR)
    rows = [r for r in rows if not end < r[2] < day(7)]

    def at(some):
        return [(u, i, end + minute * 60_000) for u, i, minute in some]
    for name, (more, made), last in (("first", first, ()), ("second", second, ("--last", str(d / "first"), *options))):
        path = written(d, name, [r for r in rows if r[2] <= end] + at(more), end + made * 60_000 + 30_000)
        split.main([path, str(d / name), "--timezone", "UTC", *last])
    capsys.readouterr()
    from_events(d, "next", "second", [r for r in rows if r[2] >= day(14)] + at(sent_))
    assert {r for part in splits(d / "next") for r in part} == {*rows, *at(there)}
    assert re.findall(r"left out: \d+ purchases came", capsys.readouterr().out) == [says] * bool(says)


def test_a_shop_whose_clock_is_ahead(live):
    """The first orders after the export come before its end by the gateway's clock, and are in the round. One that was cancelled before the export, and is dated after
    its last order, is not. Events hours ahead are of another zone. The last orders of the export would then count twice, and the round stops."""
    d, rows = live
    end = max(ts for _, _, ts in rows if ts < day(7))
    split.main([written(d, "ahead", [r for r in rows if r[2] < day(7)], end - 4 * 60_000), str(d / "ahead"), "--timezone", "UTC"])
    rows = rows + [("c1", "i1", end + 2 * 60_000), ("c2", "i2", end + 4 * 60_000)]
    week = [r for r in rows if r[2] >= day(14)]
    from_events(d, "next", "ahead", [*week, ("x", "i1", end + 30_000)], lag=-5 * 60_000)
    assert {r for part in splits(d / "next") for r in part} == set(rows)
    with pytest.raises(SystemExit, match="the last export gives its orders 3 hours earlier than your shop sent them"):
        from_events(d, "zone", "last", [(u, i, ts + 3 * HOUR) for u, i, ts in week], lag=-3 * HOUR)


@pytest.mark.parametrize("zone, change, says", [
    ("UTC", lambda rows: rows[-1:], "of the 148 order lines in the last 7 days of the last export only 0 came as events"),
    ("UTC", lambda rows: [r for r in rows if r[2] >= day(10)], "only 69 came as events, and half is the least. The other 79 may be"),
    ("UTC", lambda rows: [("C-" + u, i, ts) for u, i, ts in rows], "only 0 came as events"),
    ("UTC", lambda rows: [r for r in rows if r[2] < day(7)], "no purchase has come since the last export ended at "),
    ("UTC", lambda rows: [r for r in rows if r[2] < day(7)] + [("x", f"i{n}", max(ts for _, _, ts in rows if ts < day(7)) + 1000 * n) for n in (1, 2)],
     "no purchase has come since the last export was made, at .* UTC, but 2 that came before that are not in it, so they count as cancelled"),
    ("Australia/Melbourne", lambda rows: rows, "the last export gives its orders 11 hours earlier than your shop sent them, as with a wrong --timezone"),
    ("America/New_York", lambda rows: rows, "the last export gives its orders 5 hours later than your shop sent them"),
], ids=["Kafka is new", "sent since three days before", "another ID", "none since", "none since but cancelled ones", "a zone east of the shop's", "a zone west of it"])
def test_events_that_do_not_follow_the_export(live, zone, change, says):
    """Kafka lost its data, the shop began to send later or stopped, or the two write an order differently: the split stops and writes nothing."""
    d, rows = live
    split.main([written(d, "z", [r for r in rows if r[2] < day(7)]), str(d / "z"), "--timezone", zone])
    with pytest.raises(SystemExit, match=says) as stopped:
        from_events(d, "next", "z", change([r for r in rows if r[2] >= day(16)]))
    assert "run one round with a new export" in str(stopped.value) and not (d / "next").exists()
    assert "with the statuses Processing and Completed" in str(stopped.value)


@pytest.mark.parametrize("a_day, days, quiet, stops, names", [
    (10, 400, 0, None, False), (10, 400, 6, None, True), (10, 60, 6, None, True), (10, 400, 7, 70, True), (10, 60, 7, 70, True), (2, 400, 7, 14, True), (1, 400, 9, None, False)])
def test_a_shop_that_sends_no_more(tmp_path, clock, capsys, a_day, days, quiet, stops, names):
    """After 7 days without an order in which the shop usually has 10 orders the round stops, in a shop of some weeks too. Fewer are named, and in
    a shop with few orders neither."""
    rows = [r for r in small_shop(a_day, days=days) if r[2] < day(quiet)]
    if a_day < 10:
        rows = list({r[2]: r for r in rows}.values())  # one line an order
    split.main([written(tmp_path, "last", [r for r in rows if r[2] < day(12)]), str(tmp_path / "last"), "--timezone", "UTC"])
    capsys.readouterr()
    if stops:
        with pytest.raises(SystemExit, match=f"no purchase has come for 7 days, and your shop usually has {stops} orders in such a time"):
            from_events(tmp_path, "next", "last", [r for r in rows if r[2] >= day(20)])
    else:
        from_events(tmp_path, "next", "last", [r for r in rows if r[2] >= day(20)])
    assert bool(warned(capsys)) is names
    assert (tmp_path / "next").exists() is (stops is None)


@pytest.mark.parametrize("ahead, says", [(-HOUR, False), (4 * 60_000, False), (6 * 60_000, True), (11 * HOUR, True)])
def test_an_order_later_than_now(tmp_path, clock, capsys, ahead, says):
    """An export that ends after this machine's clock was most likely read in another zone. It is said with both times, in words that weekly.sh shows at its end,
    and stops nothing. A clock may be some minutes behind."""
    shift = NOW - max(ts for _, _, ts in small_shop(10, days=60)) + ahead
    split.main([written(tmp_path, "e", [(u, i, ts + shift) for u, i, ts in small_shop(10, days=60)]), str(tmp_path / "d"), "--timezone", "UTC"])
    said = [line for line in capsys.readouterr().out.splitlines() if "later than now" in line]
    assert [f"is of {split.iso(NOW + ahead)} UTC, later than now, 2026-01-01 00:00:00 UTC." in line for line in said] == [True] * says
    shown = re.search(r"^list=\$\(grep -E '([^']*)'", (ROOT / "deploy/weekly.sh").read_text(), re.M)[1]
    assert all(re.search(shown, line) for line in said)


def part(rows, share, seed=4):
    """About that share of the orders of rows."""
    rng = random.Random(seed)
    some = {order: rng.random() < share for order in sorted({(u, ts) for u, _, ts in rows})}
    return [r for r in rows if some[r[0], r[2]]]


@pytest.mark.parametrize("a_day, days, ago, older, before, sent_, since, until, warns", [
    (30, 90, 10, 1, 1, 1, 1, 0, False), (30, 90, 10, 1, 1, 1, 0.1, 0, True), (30, 90, 3, 1, 1, 1, 0.1, 0, True), (30, 90, 2, 1, 1, 1, 0.1, 0, False), (30, 90, 5, 1, 1, 1, 0.6, 0, False),
    (30, 90, 15, 1, 1, 1, 0.1, 7, True), (30, 90, 10, 1, 0.2, 1, 0.2, 0, False), (30, 90, 10, 0.2, 1, 1, 0.3, 0, False), (30, 90, 10, 1, 1, 0.6, 0.42, 0, False),
    (60, 26, 10, 1, 1, 1, 0.35, 0, True), (1, 400, 10, 1, 1, 1, 0.1, 0, False)],
    ids=["all come", "one in ten comes", "the same after 3 days", "and after 2", "6 in 10 after 5 days", "one in ten came in the week before", "the shop sells less since the export's last week",
         "that week was a sale", "4 in 10 by telephone", "an export of 16 days", "a small shop"])
def test_far_fewer_purchases_than_usual(tmp_path, clock, capsys, a_day, days, ago, older, before, sent_, since, until, warns):
    """A usual week is the export's last one or the mean of its last four, the smaller of them, and of these what comes as events alone. Each week since the export
    is held against it, and the round goes on."""
    rows = small_shop(a_day, days=days)
    old, late, new = [r for r in rows if r[2] < day(ago + 7)], part([r for r in rows if day(ago + 7) <= r[2] < day(ago)], before), [r for r in rows if r[2] >= day(ago)]
    split.main([written(tmp_path, "last", part(old, older) + late), str(tmp_path / "last"), "--timezone", "UTC"])
    lost = [r for r in new if day(until + 7) <= r[2] < day(until)]
    came = part(late, sent_) + [r for r in new if r not in set(lost)] + (part(lost, since) or lost[:1])
    capsys.readouterr()
    from_events(tmp_path, "next", "last", came)
    said = [line for line in capsys.readouterr().out.splitlines() if "your shop usually has" in line]
    assert (tmp_path / "next").exists() and len(said) == warns
    if warns:
        assert re.match(rf"warning: in the {min(ago, 7)} days up to {iso(day(until))[:10]} \d+ purchases came, and your shop usually has \d+ a week. Either it sold less, .* or it did not "
                        "send all.* Make a new export: orders that are missing come with it alone", said[0])


@pytest.mark.parametrize("zone", ["America/New_York", "America/Los_Angeles", "Asia/Tokyo", "Australia/Melbourne", "UTC"])
def test_a_day_of_the_shop_without_an_order(tmp_path, clock, capsys, zone):
    """A round from events counts the days in the zone of the last export, where a day of the shop's own is parts of two days of UTC."""
    at = split.ZoneInfo(zone)

    def local(ts):
        return datetime.datetime.fromtimestamp(ts / 1000, at)
    rows = [r for r in small_shop(20, days=120) if local(r[2]).date() != datetime.date(2025, 12, 28)]
    split.main([written(tmp_path, "last", [(u, i, ts + local(ts).utcoffset() // datetime.timedelta(milliseconds=1)) for u, i, ts in rows if ts < day(7)]),
                str(tmp_path / "last"), "--timezone", zone])
    capsys.readouterr()
    from_events(tmp_path, "next", "last", [r for r in rows if r[2] >= day(14)])
    assert [line.split("with a customer ")[1].split(",")[0] for line in warned(capsys)] == ["on 2025-12-28"]


@pytest.mark.parametrize("changed, shop, given, says", [
    ("2025-10-26", "Etc/GMT-2", "Europe/Berlin", "1 hours later"), ("2025-03-30", "Etc/GMT-1", "Europe/Berlin", "1 hours earlier"),
    ("2025-10-26", "Europe/Berlin", "Etc/GMT-2", "1 hours earlier"), ("2025-10-26", "Europe/Berlin", "Europe/Berlin", None), ("2025-10-26", "Etc/GMT-2", "Etc/GMT-2", None)],
    ids=["autumn", "spring", "the other way round", "one city", "one offset"])
def test_a_fixed_offset_and_a_city(tmp_path, monkeypatch, changed, shop, given, says):
    """The shop's settings and --timezone agree until the clocks change, two days before the export ends. The days before do not hide it."""
    now = datetime.datetime.fromisoformat(changed).replace(tzinfo=datetime.UTC) + datetime.timedelta(days=5)
    now = int(now.timestamp() * 1000)
    monkeypatch.setattr(split, "now_ms", lambda: now)
    rows = [(u, i, ts + now - NOW) for u, i, ts in small_shop(10, days=120)]
    end = now - 3 * split.DAY
    written_ = [(u, i, int(datetime.datetime.fromtimestamp(ts / 1000, split.ZoneInfo(shop)).replace(tzinfo=datetime.UTC).timestamp() * 1000)) for u, i, ts in rows if ts < end]
    split.main([written(tmp_path, "last", written_, end), str(tmp_path / "last"), "--timezone", given])
    came = [r for r in rows if r[2] >= end - 7 * split.DAY]
    if says:
        with pytest.raises(SystemExit, match=f"the last export gives its orders {says} than your shop sent them"):
            from_events(tmp_path, "next", "last", came)
    else:
        from_events(tmp_path, "next", "last", came)
        assert len([r for part_ in splits(tmp_path / "next") for r in part_]) == len(set(rows))


def test_the_newest_rows_two_hours_after_others(live):
    """Five of the ten newest rows are no zone: orders typed in elsewhere, which did not come, of customers who had bought the same two hours before (D333)."""
    d, rows = live
    before = sorted(r for r in rows if r[2] < day(7))[:5]
    typed = [(u, i, day(7) - (k + 1) * 60_000) for k, (u, i, _) in enumerate(before)]
    came = [r for r in rows if day(14) <= r[2] and not day(7) - 2 * HOUR < r[2] < day(7)] + [(u, i, ts - 2 * HOUR) for u, i, ts in typed]
    split.main([written(d, "typed", [r for r in rows if r[2] < day(14)] + [r for r in came if r[2] < day(7)] + typed), str(d / "typed"), "--timezone", "UTC"])
    from_events(d, "next", "typed", came)
    assert set(came + typed) <= {r for part in splits(d / "next") for r in part}


def test_events_that_no_row_can_hold(live, capsys, monkeypatch):
    """Kafka keeps what a gateway took, so one bad event must not stop each round until the next export. One dated hours from now would make each export of the next
    day look like an old one. It is in once its time has come, since each round reads all events since the export again."""
    d, rows = live
    early = ("c1", "i1", NOW + 23 * HOUR)
    bad = [("c1", "i1", 315_532_800_000), ("c1", " ", NOW), ("null", "i1", NOW), ("c1", "a\nb", NOW), ("c1", "1.2E+11", NOW), ("c1", "i1", day(38))]
    from_events(d, "next", "last", [r for r in rows if r[2] >= day(14)] + bad + [early], lag=NOW)
    assert "left out: 7 purchases without a customer or an item" in capsys.readouterr().out
    assert {r for part in splits(d / "next") for r in part} == set(rows)
    monkeypatch.setattr(split, "now_ms", lambda: NOW + 23 * HOUR)
    from_events(d, "later", "next", [r for r in rows if r[2] >= day(14)] + bad + [early], lag=NOW)
    assert {r for part in splits(d / "later") for r in part} == {*rows, early}


@pytest.mark.parametrize("times, args, there", [(iso, (), False), (iso, ("--timezone", "UTC"), True), (str, (), True), (lambda ts: iso(ts + 3 * HOUR), ("--timezone", "UTC"), False)],
                         ids=["no zone", "a zone", "epoch", "after the clock"])
def test_an_export_says_where_events_begin(tmp_path, clock, times, args, there):
    export(tmp_path / "e.csv", when=times)
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), *args])
    assert (tmp_path / "d/Shop.exported").exists() is there


def to_the_minute(rows):
    return [(u, i, ts // 60_000 * 60_000) for u, i, ts in rows]


@pytest.mark.parametrize("shown", [list, to_the_minute], ids=["seconds", "no seconds"])
@pytest.mark.parametrize("share", [0.02, 0.1])
def test_an_export_after_weeks_of_events(tmp_path, clock, capsys, share, shown):
    """It lacks the orders that were sent back since, which the events had, and is taken, also from a plugin that writes no seconds."""
    rows = small_shop(10, days=120)
    split.main([written(tmp_path, "last", shown([r for r in rows if r[2] < day(28)])), str(tmp_path / "last"), "--timezone", "UTC"])
    from_events(tmp_path, "events", "last", [r for r in rows if r[2] >= day(35)])
    capsys.readouterr()
    this = shown(sent_back(rows, 28, share))
    split.main([written(tmp_path, "next", this), str(tmp_path / "next"), "--last", str(tmp_path / "events"), "--timezone", "UTC"])
    assert {r for part_ in splits(tmp_path / "next") for r in part_} == set(this) and "no row is new" in capsys.readouterr().out


def test_an_export_that_loses_its_seconds(live):
    """Rows that both are from exports are held to the second: loaded, each would count twice (D154)."""
    d, rows = live
    with pytest.raises(SystemExit, match="writes the time another way"):
        split.main([written(d, "next", to_the_minute(rows)), str(d / "next"), "--last", str(d / "last"), "--timezone", "UTC"])
