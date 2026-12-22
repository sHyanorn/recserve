"""split.py on small exports: the rows it leaves out and counts, the columns and times it reads, the cut by time, what
it refuses with nothing written, and its files built into a bundle that verify.py accepts."""

import csv
import datetime
import gzip
import json
import pathlib
import random
import time

import build  # first: it limits BLAS to one thread before numpy loads
import split
import verify

import pytest

NOW = 1_767_225_600_000  # 2026-01-01T00:00:00Z
HOUR = 3_600_000
README = pathlib.Path(__file__).parents[2] / "README.md"


def iso(ts, zone=""):
    return datetime.datetime.fromtimestamp(ts / 1000, datetime.UTC).strftime("%Y-%m-%d %H:%M:%S") + zone


def write_orders(d, now=None):
    """orders.csv and for-sale.csv in d, a shop's export and its catalog: 40 customers buy two of 30 SKUs at a time
    over the 60 days up to an hour before now, by default the clock, in times without a zone. Customer 1042's one
    order is the newest. Besides, 12 rows of guests, 9 of three SKUs no longer for sale and 5 repeats. CI runs
    README.md's Your own data on them (scripts/readme-check.sh)."""
    now = now or int(time.time() * 1000)
    rng = random.Random(3)
    end, minutes = now - HOUR, 60 * 24 * 60
    start = end - minutes * 60_000
    rows = []
    for n, at in enumerate(sorted(rng.sample(range(minutes - 60), 300))):
        for sku in rng.sample(range(30), 2):
            rows.append((start + at * 60_000, str(2000 + n % 40), f"sku-{sku:02d}"))
    guests = [(rows[7 * k][0], "", rows[7 * k][2]) for k in range(12)]
    gone = [(rows[11 * k][0], "2001", f"old-{k % 3}") for k in range(9)]
    rows += guests + gone + rows[100:105] + [(end, "1042", "sku-07"), (end, "1042", "sku-12")]
    with open(d / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Customer ID"])
        w.writerows([1, sku, f"a {sku}, boxed", 1, iso(ts), user] for ts, user, sku in sorted(rows))
    with open(d / "for-sale.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["StockCode", "Price"])
        w.writerows([f"sku-{sku:02d}", "4.95"] for sku in range(30))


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
    assert out == f"""\
orders.csv: 628 rows; user in 'Customer ID', item in 'StockCode', time in 'InvoiceDate'
times read as ISO 8601 without a zone, taken as UTC
note: --timezone, TIMEZONE of make split, names the shop's zone if it is another
left out: 12 rows without a user
left out: 9 rows of 3 items that for-sale.csv does not list
left out: 5 rows that repeat another row's user, item and time
kept: 602 rows of 41 users and 30 items, {iso(train[0][2])} to {iso(test[-1][2])} UTC

data/shop/Shop.train.csv.gz: 482 rows, the oldest 80.1%, to {iso(train[-1][2])}
data/shop/Shop.valid.csv.gz: 60 rows, the next 10.0%, to {iso(valid[-1][2])}
data/shop/Shop.test.csv.gz: 60 rows, the newest 10.0%, to {iso(test[-1][2])}

Build the bundle, serve it with <version>, the last line that make bundle prints, and ask for a returning customer:

make bundle DATA=data/shop CATEGORY=Shop ENCODER=onnx RANKER=1 STREAM=14 RECENCY=1 RETENTION=365
make build
bin/gateway -bundle data/shop/bundle/<version> -history-retention 8760h \\
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \\
  -preload data/shop/Shop.train.csv.gz,data/shop/Shop.valid.csv.gz,data/shop/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{{"user_id":"{test[-3][0]}","k":10}}'
"""
    with open("orders.csv", newline="") as f:
        want = {(r["Customer ID"], r["StockCode"], r["InvoiceDate"]) for r in csv.DictReader(f)
                if r["Customer ID"] and r["StockCode"].startswith("sku-")}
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


def test_the_readme_s_commands():
    """README.md's Your own data gives the build and serve commands that split.py prints for its example."""
    section = README.read_text().split("\n## Your own data\n")[1].split("\n## ")[0]
    assert split.commands("data/shop", "Shop") in section


# An export of 25 customers with one event an hour each on 30 items, in the columns named and the times time gives.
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
    """The build ranks 10 items that a customer does not have, so with the customers who have most of the items it says
    how many it takes; with that many the build has the 10."""
    few_items(tmp_path / "e.csv", 24, 17)
    with pytest.raises(SystemExit, match=r"e\.csv: a customer has 17 of the 24 items in the oldest 80%, and the build ranks 10 that "
                                         r"a customer does not have: it needs 27 items or more$"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert not (tmp_path / "d").exists()
    few_items(tmp_path / "e27.csv", 27, 17)
    split.main([str(tmp_path / "e27.csv"), str(tmp_path / "d")])
    build.main(str(tmp_path / "d"), str(tmp_path / "out"), "onnx", False, "Shop")


def test_day_and_month_that_may_be_exchanged(tmp_path, capsys, clock):
    """No day above 12 in the whole file means the format may have the two the wrong way round: one line says so with
    the dates as read. A day above 12, and ISO 8601, which has one order, leave it out."""
    note = "note: no day is above 12, so --time-format may have day and month exchanged: read as "
    month = 30 * 24 * HOUR
    for name, when, args, want in (
        ("a", lambda ts: f"{(ts // month) % 12 + 1}/{(ts // HOUR) % 12 + 1}/2025 {(ts // 60_000) % 24}:{(ts // HOUR) % 60:02}", ["--time-format", "%d/%m/%Y %H:%M"], True),
        ("b", dated("{d}/{m}/{y} {H}:{M:02}"), ["--time-format", "%d/%m/%Y %H:%M"], False),
        ("c", lambda ts: iso(ts - 12 * 24 * HOUR + (NOW - ts) * 23 // 24), [], False),
    ):
        export(tmp_path / f"{name}.csv", when=when)
        split.main([str(tmp_path / f"{name}.csv"), str(tmp_path / name), *args])
        out = capsys.readouterr().out
        assert (note in out) == want, out
        if want:
            rows = [r[2] for part in splits(tmp_path / name) for r in part]
            assert f"{note}{iso(rows[0])[:10]} to {iso(rows[-1])[:10]}\n" in out


def test_refuses_too_few_returning_customers(tmp_path, clock):
    """The build needs 20 customers of the newest file in the oldest too, so fewer are refused before it runs."""
    rows = [[f"u{k % 19}", f"i{k % 30}", str(NOW - (400 - k) * HOUR)] for k in range(400)]
    with open(tmp_path / "e.csv", "w", newline="") as f:
        csv.writer(f).writerows([["user_id", "item_id", "timestamp"]] + rows)
    with pytest.raises(SystemExit, match=r"e\.csv: 19 users of the newest 10% have events in the oldest 80% within the 365 days up to "
                                         r"\S+ \S+; the build needs 20$"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert not (tmp_path / "d").exists()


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


@pytest.mark.parametrize("name", ["train", "valid", "test"])
def test_never_overwrites(tmp_path, clock, name):
    export(tmp_path / "e.csv")
    (tmp_path / "d").mkdir()
    there = tmp_path / "d" / f"Shop.{name}.csv.gz"
    there.write_bytes(b"mine")
    with pytest.raises(SystemExit, match=rf"Shop\.{name}\.csv\.gz exists"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert there.read_bytes() == b"mine" and list((tmp_path / "d").iterdir()) == [there]


def test_a_failed_write_leaves_nothing(tmp_path, clock, monkeypatch):
    """A disk that fills up while the second file is written leaves none of the three."""
    export(tmp_path / "e.csv")
    whole = gzip.GzipFile
    opened = []

    def full(*args, **kw):
        opened.append(kw)
        if len(opened) == 2:
            raise OSError(28, "No space left on device")
        return whole(*args, **kw)

    monkeypatch.setattr(split.gzip, "GzipFile", full)
    with pytest.raises(OSError, match="No space left"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert list((tmp_path / "d").iterdir()) == []


def test_the_items_for_sale(tmp_path, capsys, clock):
    """Without the file every item stays, and the output says so; a broken line of the file is refused."""
    export(tmp_path / "e.csv")
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "all")])
    assert "every item in the file can be recommended\n" in capsys.readouterr().out
    (tmp_path / "s.csv").write_text("price,sku\n1,i3\n2\n")
    with pytest.raises(SystemExit, match=r"s\.csv line 3: 1 fields; want 2, as in line 1"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    # A list of nothing keeps no row, and neither it nor an empty name counts as no list.
    (tmp_path / "s.csv").write_text("price,sku\n")
    with pytest.raises(SystemExit, match="no row is left of 300: 0 have no user and 300 an item that is not for sale"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])
    with pytest.raises(SystemExit, match="^--for-sale names no file"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", ""])
    # The column named for the item is that of the list too, if the list has it.
    export(tmp_path / "named.csv", ("user_id", "code", "timestamp"))
    (tmp_path / "s.csv").write_text("sku,code\n" + "".join(f"x,i{k}\n" for k in range(30)))
    split.main([str(tmp_path / "named.csv"), str(tmp_path / "named"), "--item-column", "code", "--for-sale", str(tmp_path / "s.csv")])
    assert sum(map(len, splits(tmp_path / "named"))) == 300
    (tmp_path / "s.csv").write_text("price,sku\n1,none of them\n")
    with pytest.raises(SystemExit, match="no row is left of 300: 0 have no user and 300 an item that is not for sale"):
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d"), "--for-sale", str(tmp_path / "s.csv")])


@pytest.mark.parametrize("item", ["", " ", "NULL", "nan", "None", "NA", r"\N"])
def test_refuses_a_row_without_an_item(tmp_path, clock, item):
    """The words written for a missing value are no item either, where each became one that many customers had."""
    export(tmp_path / "e.csv", extra=[("u1", item, T)])
    with pytest.raises(SystemExit) as e:
        split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert str(e.value).endswith(f"line 302: the item, 'item_id', is {item!r}; want an item ID, under another name if this is one")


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


@pytest.mark.parametrize("user", ["", " ", "NULL", "null", "NaN", "None", "NA", r"\N"])
def test_rows_without_a_user(tmp_path, capsys, clock, user):
    """An empty user and the words a database or a data frame writes for none are no user."""
    export(tmp_path / "e.csv", extra=[(user, "i1", T), (user, "i2", T)])
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "d")])
    assert "left out: 2 rows without a user\n" in capsys.readouterr().out
    assert {u for rows in splits(tmp_path / "d") for u, _, _ in rows} == {f"u{k}" for k in range(25)}


def test_an_old_export_is_named(tmp_path, capsys, clock):
    """Served at today's time, events older than the bundle's window and the retention are not read: the output says so."""
    export(tmp_path / "e.csv")
    split.main([str(tmp_path / "e.csv"), str(tmp_path / "new")])
    assert "days old" not in capsys.readouterr().out
    export(tmp_path / "old.csv", when=lambda ts: str(ts - 400 * 24 * HOUR))
    split.main([str(tmp_path / "old.csv"), str(tmp_path / "old")])
    out = capsys.readouterr().out
    # The request printed is at the export's time, where the events are read.
    assert "an event at today's time deletes its user's events from more than 365 days before it, here all of them" in out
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
