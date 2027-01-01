"""The exports of a made-up shop as Shopify and as WooCommerce write them, for test_shopify.py and for the checks of docs/SHOPS.md.

usage: sample_shops.py DIR    writes the files of write_shopify into DIR/shopify, as they were a week ago, and those of now into
                              DIR/shopify/next, and those of write_woocommerce into DIR/woocommerce,
                              each with what an e-mail tool exports of its subscribers

In that week customer 1043, who is new, bought two things, and one customer a day bought one. The shop is that of sample_orders.py. Its customer 2001 is jane2001@example.com, and sku-07 is Thing 07, in two sizes.
"""

import csv
import hashlib
import pathlib
import sys
import tempfile
import time

from sample_orders import HOUR, iso, write_orders

FEE = ("Parcel Protection - 1.95", "PARCEL")
BARE = 9  # the thing without a picture


def orders(now=None):
    """The purchases of write_orders as a dict from the time and the customer of an order to its numbers of things."""
    found = {}
    with tempfile.TemporaryDirectory() as d:
        write_orders(pathlib.Path(d), now)
        for r in csv.DictReader(pathlib.Path(d, "orders.csv").read_text().splitlines()):
            if r["Customer ID"] and r["StockCode"].startswith("sku-") and int(r["Quantity"]) > 0:
                found.setdefault((r["InvoiceDate"], f"jane{r['Customer ID']}@example.com"), []).append(int(r["StockCode"][4:]))
    return found


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def pictures(t):
    return [] if t == BARE else [f"https://cdn.example.net/thing-{t:02d}{end}.jpg" for end in ("", "-side")]


def write_contacts(d):
    """contacts.csv, as an e-mail tool exports its subscribers: customers 2000 to 2039, of whom 2001 is there twice, once in capital letters, and as many who never ordered."""
    write(d / "contacts.csv", ["Email Address", "First Name", "Last Name", "MEMBER_RATING"],
          [["Jane2001@Example.com", "Jane", 'O"Hara, Jr.', 2], *([f"{who}{n}@example.com", who.title(), "", 2] for who in ("jane", "newsletter") for n in range(2000, 2040))])


def write_shopify(d, now=None, new=()):
    """orders_export.csv, the newest order first, its status on its first line alone, and products_export.csv, with the orders of new
    after those of the shop. Two orders of three have a parcel's insurance. A few are refunded, whole or in part, a test, or without an address, and a few lines name a product that is gone."""
    lines = []
    for n, ((when, who), things) in enumerate(sorted((orders(now) | dict(new)).items(), reverse=True), -len(new)):
        status = {7: "refunded", 13: "partially_refunded"}.get(n % 25, "paid")
        items = [(f"Thing {t:02d} - {'SL'[n % 2]}", f"T{t:02d}{'SL'[n % 2]}") for t in things] + [FEE] * (n % 3 < 2) + [("Gift Set", "")] * (n % 60 == 5)
        for k, (name, sku) in enumerate(items):
            lines.append([f"#{9000 - n}", "" if n % 37 == 19 else who, *(["", ""] if k else [status, "bogus" if n == 40 else "Shopify Payments"]),
                          f"{when} +0000", 1, name, sku, ""])
    write(d / "orders_export.csv", ["Name", "Email", "Financial Status", "Payment Method", "Created at", "Lineitem quantity", "Lineitem name",
                                    "Lineitem sku", "Cancelled at"], lines)
    products = [row for t in range(31) for front, side in [pictures(t) or ["", ""]] for row in (
        [f"Thing {t:02d}", f"thing-{t:02d}", "Active", f"T{t:02d}S", "S", ["Toys", "Books"][t % 2], "sale" * (t % 5 == 0), "true", front],
        ["", f"thing-{t:02d}", "", f"T{t:02d}L", "L", "", "", "", side])]
    write(d / "products_export.csv", ["Title", "URL handle", "Status", "SKU", "Option1 value", "Type", "Tags", "Published on online store", "Product image URL"],
          [*products, ["Parcel Protection", "parcel-protection", "Active", "PARCEL", "1.95", "", "", "true", "https://cdn.example.net/parcel.jpg"]])


def write_woocommerce(d, now=None, new=()):
    """orders.csv with the settings of docs/SHOPS.md in Advanced Order Export, and WooCommerce's export of products in a German shop, one of them a draft."""
    write(d / "orders.csv", ["item_id", "customer_id", "created_at"],
          [[100 + t, hashlib.sha256(who.encode()).hexdigest(), when] for (when, who), things in (orders(now) | dict(new)).items() for t in things])
    write(d / "wc-product-export.csv", ["ID", "Name", "Veröffentlicht", "Kategorien", "Bilder"],
          [[100 + t, f"Thing {t:02d}, boxed", -1 if t == 5 else 1, ["Toys > Balls\\, Games, Sale", "Books"][t % 2], ", ".join(pictures(t))] for t in range(31)])


if __name__ == "__main__":
    for shop, export in (("shopify", write_shopify), ("woocommerce", write_woocommerce)):
        (d := pathlib.Path(sys.argv[1], shop, "next")).mkdir(parents=True)
        now = int(time.time() * 1000)
        week = {(iso(now - HOUR - k * 24 * HOUR), f"jane{2000 + k}@example.com"): [20 + k] for k in range(1, 7)}
        for at, new in ((d.parent, {}), (d, week | {(iso(now - HOUR), "jane1043@example.com"): [20, 21]})):
            export(at, now - 7 * 24 * HOUR, new)
        write_contacts(d.parent)
