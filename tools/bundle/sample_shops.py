"""The exports of a made-up shop as Shopify and as WooCommerce write them, for test_shopify.py and for the checks of docs/SHOPS.md.

usage: sample_shops.py DIR    writes the files of write_shopify into DIR/shopify, and those of write_woocommerce into DIR/woocommerce

The shop is that of sample_orders.py. Its customer 2001 is jane2001@example.com, and sku-07 is Thing 07, in two sizes.
"""

import csv
import hashlib
import pathlib
import sys
import tempfile

from sample_orders import write_orders

FEE = ("Parcel Protection - 1.95", "PARCEL")


def orders():
    """The purchases of write_orders as a dict from the time and the customer of an order to its numbers of things."""
    found = {}
    with tempfile.TemporaryDirectory() as d:
        write_orders(pathlib.Path(d))
        for r in csv.DictReader(pathlib.Path(d, "orders.csv").read_text().splitlines()):
            if r["Customer ID"] and r["StockCode"].startswith("sku-") and int(r["Quantity"]) > 0:
                found.setdefault((r["InvoiceDate"], f"jane{r['Customer ID']}@example.com"), []).append(int(r["StockCode"][4:]))
    return found


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def write_shopify(d):
    """orders_export.csv, the newest order first, its status on its first line alone, and products_export.csv. Two orders of three have
    a parcel's insurance. A few are refunded, whole or in part, a test, or without an address, and a few lines name a product that is gone."""
    lines = []
    for n, ((when, who), things) in enumerate(sorted(orders().items(), reverse=True)):
        status = {7: "refunded", 13: "partially_refunded"}.get(n % 25, "paid")
        items = [(f"Thing {t:02d} - {'SL'[n % 2]}", f"T{t:02d}{'SL'[n % 2]}") for t in things] + [FEE] * (n % 3 < 2) + [("Gift Set", "")] * (n % 60 == 5)
        for k, (name, sku) in enumerate(items):
            lines.append([f"#{9000 - n}", "" if n % 37 == 19 else who, *(["", ""] if k else [status, "bogus" if n == 40 else "Shopify Payments"]),
                          f"{when} +0000", 1, name, sku, ""])
    write(d / "orders_export.csv", ["Name", "Email", "Financial Status", "Payment Method", "Created at", "Lineitem quantity", "Lineitem name",
                                    "Lineitem sku", "Cancelled at"], lines)
    products = [row for t in range(31) for row in ([f"Thing {t:02d}", f"thing-{t:02d}", "Active", f"T{t:02d}S", "S"], ["", f"thing-{t:02d}", "", f"T{t:02d}L", "L"])]
    write(d / "products_export.csv", ["Title", "URL handle", "Status", "SKU", "Option1 value"],
          [*products, ["Parcel Protection", "parcel-protection", "Active", "PARCEL", "1.95"]])


def write_woocommerce(d):
    """orders.csv with the settings of docs/SHOPS.md in Advanced Order Export, and WooCommerce's list of products, one of them a draft."""
    write(d / "orders.csv", ["item_id", "customer_id", "created_at"],
          [[100 + t, hashlib.sha256(who.encode()).hexdigest(), when[:16]] for (when, who), things in orders().items() for t in things])
    write(d / "wc-product-export.csv", ["ID", "Published"], [[100 + t, -1 if t == 5 else 1] for t in range(31)])


if __name__ == "__main__":
    for shop, export in (("shopify", write_shopify), ("woocommerce", write_woocommerce)):
        (d := pathlib.Path(sys.argv[1], shop)).mkdir()
        export(d)
