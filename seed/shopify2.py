"""Shopify's orders export and products export -> the two files that recserve's split reads, one item per product.

usage: shopify2.py ORDERS.csv PRODUCTS.csv [--without HANDLE ...]     writes orders.recserve.csv and for-sale.recserve.csv
"""
import collections, csv, sys

args = sys.argv[1:]
without = set(args[args.index("--without") + 1:]) if "--without" in args else set()
rows = lambda path: csv.DictReader(open(path, encoding="utf-8-sig", newline=""))
get = lambda row, *names: next((row[n].strip() for n in names if row.get(n)), "")
low = lambda text: " ".join(text.lower().split())

by_sku, by_name, title, active = {}, {}, {}, {}
for r in rows(args[1]):                                  # the products export: a product's later rows leave title and status empty
    handle = get(r, "URL handle", "Handle")
    title.setdefault(handle, get(r, "Title"))
    active.setdefault(handle, low(get(r, "Status")) in ("", "active"))
    if sku := get(r, "SKU", "Variant SKU"):
        by_sku[sku] = handle
    options = [v for i in "123" if (v := get(r, f"Option{i} value", f"Option{i} Value")) and v != "Default Title"]
    by_name[low(title[handle] + (" - " + " / ".join(options) if options else ""))] = by_name[low(title[handle])] = handle

orders, first, left, sold = [], {}, collections.Counter(), collections.defaultdict(set)
for r in rows(args[0]):                                  # an order's later rows leave status and payment empty
    head = first.setdefault(r["Name"], r)
    if head["Financial Status"] in ("refunded", "voided") or head["Cancelled at"]:
        left["refunded or cancelled"] += 1
    elif "bogus" in head["Payment Method"].lower():
        left["test orders"] += 1
    elif not head["Email"]:
        left["without an e-mail"] += 1
    else:
        orders.append((head["Email"].strip().lower(), get(r, "Lineitem sku"), low(r["Lineitem name"]), head["Created at"]))
for _, sku, name, _ in orders:                           # an old SKU, or none, goes to the product that has its name
    if sku in by_sku:
        by_name.setdefault(name, by_sku[sku])
with open("orders.recserve.csv", "w", encoding="utf-8", newline="") as f:
    out = csv.writer(f)
    out.writerow(["customer_id", "item_id", "created_at"])
    for who, sku, name, at in orders:
        item = by_sku.get(sku) or by_name.get(name) or by_name.get(name.split(" - ")[0]) or sku or name
        if item in without:
            left["of --without"] += 1
            continue
        left["(kept) of products no longer in the list"] += item not in title
        sold[item].add(who)
        out.writerow([who, item, at])
with open("for-sale.recserve.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows([["item_id"]] + [[h] for h, on in active.items() if on and h not in without])
print("rows left out:", ", ".join(f"{n} {why}" for why, n in left.items()))
print("part refunds keep all their rows: the export does not say which was returned")
print("bought by the most customers; name with --without what is no product, as shipping protection or tips:")
for item, who in sorted(sold.items(), key=lambda x: -len(x[1]))[:10]:
    print(f"  {len(who):6} {item}  ({title.get(item, '')})")
