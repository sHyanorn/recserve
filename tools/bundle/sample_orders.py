"""Exports of a made-up shop, for test_split.py and for the checks of README.md's commands.

usage: sample_orders.py DIR    writes the files of write_two_exports into DIR
"""

import csv
import datetime
import pathlib
import random
import sys
import time

HOUR = 3_600_000


def iso(ts, zone=""):
    return datetime.datetime.fromtimestamp(ts / 1000, datetime.UTC).strftime("%Y-%m-%d %H:%M:%S") + zone


def write_orders(d, now=None):
    """orders.csv and for-sale.csv in d, a shop's export and its catalog: 40 customers buy two of 30 SKUs at a time
    over the 60 days up to an hour before now, by default the clock, in times without a zone. Customer 1042's one
    order is the newest. Besides, 12 rows of guests, 9 of three SKUs no longer for sale, 5 repeats and 4 cancellations,
    whose quantity is below 0. One SKU for sale was never sold."""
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
        w.writerows(["C1", sku, f"a {sku}, boxed", -1, iso(ts + HOUR), user] for ts, user, sku in rows[50:54])
    with open(d / "for-sale.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["StockCode", "Price"])
        w.writerows([f"sku-{sku:02d}", "4.95"] for sku in range(31))


def write_two_exports(d):
    """write_orders' files in d as they were a week ago, and the export of now in new-orders.csv: in the week customer
    1042 bought sku-20, and 1043, who is new, sku-21. Each of the 40 customers bought sku-31, one every four hours, which is new too and in
    new-for-sale.csv alone. CI runs README.md's Your own data on them (scripts/readme-check.sh)."""
    now = int(time.time() * 1000)
    write_orders(d, now - 7 * 24 * HOUR)
    when = iso(now - HOUR)
    (d / "new-orders.csv").write_text((d / "orders.csv").read_text() + f"2,sku-20,,1,{when},1042\n2,sku-21,,1,{when},1043\n2,sku-31,,1,{when},1043\n"
                                    + "".join(f"3,sku-31,,1,{iso(now - HOUR * (1 + 4 * n))},{2000 + n}\n" for n in range(40)))
    (d / "new-for-sale.csv").write_text((d / "for-sale.csv").read_text() + "sku-31,4.95\n")


if __name__ == "__main__":
    write_two_exports(pathlib.Path(sys.argv[1]))
