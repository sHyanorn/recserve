"""Write the purchases and the items for sale, which split.py reads, from two exports of a Shopify shop.

usage: shopify.py ORDERS PRODUCTS OUT [--whole-list] [--without HANDLE ...]

ORDERS and PRODUCTS are what Export gives on the pages Orders and Products of
Shopify's admin. Into OUT go orders.csv, a customer, an item and a time per
row, and for-sale.csv, with the product's type and tags as its categories, as
the export does not hold its collections (D308). The customer is the SHA-256 of the e-mail address in
small letters. The item is the product, by its handle: that of the line's SKU,
else the only one with the line's whole name, else, if the products export
lacks the SKU, the only one with its title. A line without a product keeps its
row, under an item that is not for sale, so that no later export seems to lack
orders. An order's address, time and status are those of its first line, as
later lines may lack them (D170, D171). An order that nobody has paid is no
purchase (D452).

It counts what it leaves out and names the ten products that most customers
bought, so that a fee or an insurance goes with --without. It ends if many of
the names that sold of late have no product, which is right only with
--whole-list (D173). What it cannot read ends it before it writes anything, and
it never overwrites a file.
"""

import argparse
import csv
import hashlib
import os
import re
import sys
from collections import Counter, defaultdict

import split

# The columns read, the SKU last, and what an older form of the products export calls four of them.
ORDER = ["Name", "Email", "Financial Status", "Cancelled at", "Payment Method", "Created at", "Lineitem quantity", "Lineitem name", "Lineitem sku"]
ONLINE = "Published on online store"
PRODUCT, OPTIONAL = ["URL handle", "Title", "Status", "Option1 value", "SKU"], ["Option2 value", "Option3 value", ONLINE, "Type", "Tags"]
OLDER = {"handle": "urlhandle", "variantsku": "sku", "published": "publishedononlinestore", "imagesrc": "productimageurl"}
# Each Financial Status of Shopify's API: those of an order whose money is held or taken, that of one not paid yet, and the others.
BOUGHT, UNPAID, UNDONE = {"paid", "partially_paid", "partially_refunded", "authorized"}, "pending", {"refunded", "voided", "expired"}


def customer(address):
    return hashlib.sha256(address.strip().lower().encode()).hexdigest()


def table(path, page, wanted, optional=()):
    """Each row of the export at path, with its line, as a dict by column."""
    rows = split.rows_of(path)
    _, head = next(rows)
    at = {OLDER.get(split.plain(name), split.plain(name)): i for i, name in enumerate(head)}
    col = {name: at.get(split.plain(name)) for name in [*wanted, *optional]}
    if ONLINE in optional and col[ONLINE] is None:
        print(f"warning: {path} has no column {ONLINE!r}, so each active product counts as for sale, also one that your online store does not show. "
              "Export the products again as Shopify makes the file, or take these out with shopify's --without HANDLE")
    if missing := [name for name in wanted if col[name] is None]:
        sys.exit(f"{path} is not what the page {page} of Shopify's admin exports: it has no column {', '.join(map(repr, missing))}. "
                 "Give the orders first, then the products, each as Shopify made it")
    for n, row in rows:
        if len(row) != len(head):
            sys.exit(f"{path} line {n}: {len(row)} fields; want {len(head)}, as in line 1")
        cells = {name: "" if i is None else row[i].strip() for name, i in col.items()}
        if wrong := split.rounded("SKU", (sku := wanted[-1]), cells[sku]):
            sys.exit(f"{path} line {n}: {wrong.split(';')[0]}; export again, and do not save the file in a spreadsheet")
        yield n, cells


def active(r):
    """Whether the shop sells the product whose first line in the products export is r."""
    return r["Status"].lower() == "active" and r[ONLINE].lower() != "false"


def key(*parts):
    return " ".join(" - ".join(filter(None, parts)).lower().split())


def main(argv):
    p = argparse.ArgumentParser(description="Write orders.csv and for-sale.csv into OUT, for split, from the exports of the pages Orders and "
                                "Products of Shopify's admin.")
    for name in ("orders", "products", "out"):
        p.add_argument(name, metavar=name.upper())
    p.add_argument("--whole-list", action="store_true", help="PRODUCTS is right, though it lacks many products sold in the last 30 days, since the shop has deleted them")
    p.add_argument("--without", metavar="HANDLE", nargs="+", default=[], help="products to leave out, as a fee or a shipping insurance")
    a = p.parse_args(argv)
    paths = [f"{a.out}/orders.csv", f"{a.out}/for-sale.csv"]
    if there := [path for path in paths if os.path.lexists(path)]:
        sys.exit(f"{there[0]} exists, and nothing is overwritten; delete it or name another directory")

    titles, for_sale, skus, names = {}, [], defaultdict(set), defaultdict(set)
    for _, r in table(a.products, "Products", PRODUCT, OPTIONAL):
        handle = r["URL handle"]
        if handle not in titles:  # whose later lines lack title and status
            titles[handle] = r["Title"]
            if active(r) and handle not in a.without:
                for_sale.append((handle, ", ".join(filter(None, (r["Type"].replace(",", "\\,"), r["Tags"])))))
        options = " / ".join(filter(None, (r[f"Option{i} value"] for i in "123")))
        for name in (key(titles[handle]), key(titles[handle], options)):
            names[name].add(handle)
        if r["SKU"]:
            skus[r["SKU"]].add(handle)
    if wrong := set(a.without) - set(titles):
        sys.exit(f"--without {' '.join(sorted(wrong))}: {a.products} has no such handle; want the last part of the address of a product's page")

    first, left, gone, late, partly, bought, out = {}, Counter(), Counter(), {}, [], defaultdict(set), []
    for n, r in table(a.orders, "Orders", ORDER):
        order, sku, name = first.setdefault(r["Name"], r), r["Lineitem sku"], key(r["Lineitem name"])
        found = skus[sku] if len(skus.get(sku, ())) == 1 else names.get(name)
        while not found and name and sku and sku not in skus:
            name = name.rpartition(" - ")[0]
            found = names.get(name)
        handle, status = min(found) if found and len(found) == 1 else None, order["Financial Status"].lower()
        if why := (f"of orders whose Financial Status, {status!r}, this command does not know" if status not in BOUGHT | {UNPAID} | UNDONE else
                   "of orders refunded, voided, expired or cancelled" if status in UNDONE or order["Cancelled at"] else
                   "of test orders" if re.search("bogus|test payment gateway", order["Payment Method"].lower()) else
                   "of orders without an e-mail address, as at a till" if not order["Email"] else
                   "whose quantity is not above 0" if not re.fullmatch("[1-9][0-9]*", r["Lineitem quantity"]) else
                   "of orders not paid yet, which count once they are paid or you mark them as paid" if status == UNPAID else None):
            left[why] += 1
        elif (at := split.read_time(order["Created at"], float("inf"))) is None:
            sys.exit(f"{a.orders} line {n}: order {r['Name']} was created at {order['Created at']!r}; want a time as 2026-03-02 08:26:00 -0500, "
                     "as Shopify writes it and a spreadsheet may not")
        else:
            if sku:  # which an item written into an order by hand does not have
                late[r["Lineitem name"]] = max(at[0], late.get(r["Lineitem name"], (0,))[0]), handle
            if handle is None:
                gone[title := r["Lineitem name"]] += 1
                # The title without the options, as far as the name shows it. An item written into an order by hand has a name of its own each time.
                handle = f"no product: {title.rpartition(' - ')[0] or title}" if sku else "no product"
            elif handle not in a.without:
                bought[handle].add(customer(order["Email"]))
            out.append((customer(order["Email"]), handle, order["Created at"]))
            partly += [r["Name"]] * (status == "partially_refunded")

    lacking = f"as {', '.join(f'{name!r} ({rows})' for name, rows in gone.most_common(3))}"
    newest = max((at for at, _ in late.values()), default=0)
    recent = [handle for at, handle in late.values() if at > newest - 30 * split.DAY]
    if len(recent) >= split.SOLD and recent.count(None) / len(recent) >= split.LACKS and not a.whole_list:
        sys.exit(f"{a.products} has no product for {recent.count(None)} of the {len(recent)} names with a SKU that sold in the last 30 days of {a.orders}, "
                 f"{lacking}; export all products, and if they come in several files, join them. If the shop has deleted them, add --whole-list, here and to "
                 "the split or weekly.sh")
    print(f"{a.orders}: {left.total() + len(out)} rows of {len(first)} orders")
    for why, rows in left.items():
        print(f"left out: {rows} rows {why}")
    if not bought:
        sys.exit(f"no purchase of a product in {a.products} is left, so nothing is written")
    os.makedirs(a.out, exist_ok=True)
    for path, rows in zip(paths, ([("customer_id", "item_id", "created_at"), *out], [("item_id", "categories"), *for_sale])):
        with open(path, "x", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
    os.utime(paths[0], (os.path.getmtime(a.orders),) * 2)  # for the split, which asks when the export was made (D391)
    print(f"{paths[0]}: {len(out)} rows of {len({who for who, _, _ in out})} customers\n{paths[1]}: {len(for_sale)} of {len(titles)} products")
    if partly:
        print(f"note: {len(partly)} rows are of {len(set(partly))} orders refunded in part; the export does not say which line went back, so all count")
    print("\nThe products that most customers bought, by handle:")
    for handle, who in sorted(bought.items(), key=lambda b: -len(b[1]))[:10]:
        print(f"{len(who):8} {handle}  {titles[handle]}")
    print(f"Is one a fee, an insurance or a tip? Delete {paths[0]} and {paths[1]} and run this again with --without HANDLE, this time and each week.")
    if gone:
        print(f"not for sale: {gone.total()} rows of {len(gone)} names that no product of {a.products} has, or several have, {lacking}; if you "
              "still sell these, export all products")


if __name__ == "__main__":
    main(sys.argv[1:])
