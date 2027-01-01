"""Downloads the orders of a public shop with tools/bundle/shops.py and cleans them. With a second word it writes the category of each product too.

usage: fetch.py uci | fetch.py cosmetics categories | fetch.py electronics categories"""

import csv
import io
import json
import sys
import zipfile

from common import REPO, WORK

sys.path.insert(0, str(REPO / "tools/bundle"))
import shops

name = sys.argv[1]
rows = shops.lines(WORK / "shops", name, 1 << 62)
print(name, len(rows), "lines", len({u for u, *_ in rows}), "customers", len({i for _, i, _ in rows}), "products")
if sys.argv[2:] == ["categories"]:
    of = {}
    with zipfile.ZipFile(WORK / f"shops/{name}/{name}.zip") as z:
        for month in z.namelist():
            with z.open(month) as f:
                for row in csv.DictReader(io.TextIOWrapper(f, "utf-8")):
                    if row.get("event_type", "purchase") == "purchase" and row["category_id"]:
                        of[row["product_id"]] = row["category_id"]
    with open(WORK / f"shops/{name}/categories.json", "w") as f:
        json.dump(of, f)
    print(name, len(of), "products in", len(set(of.values())), "categories")
