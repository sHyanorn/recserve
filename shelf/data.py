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
json.dump({"products": P, "customers": o}, open(sys.argv[2], "w"))
print(len(P), len(o), {k: len(v) for k, v in list(o.items())[:3]})
