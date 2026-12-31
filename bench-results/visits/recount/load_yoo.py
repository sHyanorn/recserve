"""YOOCHOOSE's clicks and purchases as arrays, sorted by session and time. argv: folder of .dat, output folder."""
import sys, numpy as np, polars as pl
src, out = sys.argv[1:]
def read(name, cols):
    f = pl.read_csv(f"{src}/{name}", has_header=False, new_columns=cols, schema_overrides=[pl.Int64, pl.String, pl.Int64] + [pl.String] * (len(cols) - 3))
    return f.with_columns(pl.col("t").str.strip_suffix("Z").str.to_datetime("%Y-%m-%dT%H:%M:%S%.3f", strict=True).dt.epoch("ms").alias("t"))
c = read("yoochoose-clicks.dat", ["s", "t", "i", "c"])
b = read("yoochoose-buys.dat", ["s", "t", "i", "price", "q"])
print("clicks", c.height, "buys", b.height, "nulls", c.null_count().row(0), b.null_count().row(0))
print("categories", c["c"].value_counts(sort=True).head(20).rows(), c["c"].n_unique())
c = c.with_row_index("line"); b = b.with_row_index("line")
c = c.sort(["s", "t", "line"]); b = b.sort(["s", "t", "i"])
cat = c["c"].cast(pl.Int64, strict=False).fill_null(0).to_numpy()
cat = np.where((cat >= 1) & (cat <= 12), cat, 0).astype(np.int8)
items = np.unique(np.concatenate([c["i"].unique().to_numpy(), b["i"].unique().to_numpy()]))
np.savez(f"{out}/yoo.npz", cs=c["s"].to_numpy(), ct=c["t"].to_numpy(), ci=np.searchsorted(items, c["i"].to_numpy()).astype(np.int32), cc=cat,
         bs=b["s"].to_numpy(), bt=b["t"].to_numpy(), bi=np.searchsorted(items, b["i"].to_numpy()).astype(np.int32), items=items)
for n, f in (("clicks", c), ("buys", b)):
    print(n, "sessions", f["s"].n_unique(), "items", f["i"].n_unique(), "from", np.datetime64(f["t"].min(), "ms"), "to", np.datetime64(f["t"].max(), "ms"))
print("zero price", (b["price"] == "0").sum(), "of", b.height)
