import csv, json, sys, collections, datetime
o = collections.defaultdict(dict); d = sys.argv[1]; status = {}
P = {}
for r in csv.DictReader(open(d + "/products_export.csv")):
    if r["Title"]: P[r["URL handle"]] = {"title": r["Title"], "tags": [t for t in [r["Type"], *r["Tags"].split(",")] if t], "skus": []}
    P[r["URL handle"]]["skus"].append(r["SKU"])
by = {s: h for h, p in P.items() for s in p["skus"]}
for r in csv.DictReader(open(d + "/orders_export.csv")):
    x = o[r["Email"]].setdefault(r["Name"], {"name": r["Name"], "created_at": r["Created at"], "financial_status": r["Financial Status"], "cancelled": bool(r["Cancelled at"]), "lines": []})
    x["lines"].append(by.get(r["Lineitem sku"]))
for w in o:
    o[w] = list(o[w].values())
# customers for attack.js: many orders, orders that are undone, and products that are gone
day = lambda n: (datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=n)).strftime("%Y-%m-%d 10:00:00 +0000")
one = lambda n, status, off, lines: {"name": str(n), "created_at": day(n), "financial_status": status, "cancelled": off, "lines": lines}
h = list(P)
o["many@x"] = [one(1 + n * 3, "paid", False, [h[(n * 7 + i) % 20] for i in range(20)]) for n in range(60)]
o["undone@x"] = [one(1, "refunded", False, [h[3]]), one(2, "paid", True, [h[4]]), one(3, "voided", False, [h[6]])]
o["gone@x"] = [one(1, "paid", False, [None, "parcel-protection"])]
json.dump({"products": P, "customers": o}, open(sys.argv[2], "w"))
print(len(P), len(o), {k: len(v) for k, v in list(o.items())[:3]})
