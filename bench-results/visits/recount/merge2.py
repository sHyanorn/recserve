"""before.tsv from table2.py's tables: four sets counted anew, YOOCHOOSE as it was first, since its rows did not change. argv: folder of the tables."""
import csv, sys
D = sys.argv[1]; N = ("events", "retailrocket", "cosmetics", "marketplace", "yoochoose"); rows = {}; head = ["way", "last", "category", "shop", "days", "views", "weight"]
for path, names in ((f"{D}/b_small.tsv", N[:3]), (f"{D}/b_market.tsv", N[3:4]), (f"{D}/../old/before.tsv", N[4:])):
    for r in csv.DictReader(open(path), delimiter="\t"):
        k = tuple(r[h] for h in head)
        for n in names:
            if r[n] != "-": rows.setdefault(k, {})[n] = r[n]
old = [tuple(r[h] for h in head) for r in csv.DictReader(open(f"{D}/../old/before.tsv"), delimiter="\t")]; order = {k: i for i, k in enumerate(old)}
with open(f"{D}/before.tsv", "w") as f:
    f.write("\t".join([*head, *N]) + "\n")
    for k in sorted(rows, key=lambda k: order.get(k, 10**6)): f.write("\t".join([*k, *(rows[k].get(n, "-") for n in N)]) + "\n")
print(len(rows), "rows; not in the old table:", [k for k in rows if k not in order], "| gone:", [k for k in old if k not in rows])
