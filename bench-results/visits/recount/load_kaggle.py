"""Sets with customers as arrays (seconds -> ms). argv: set, zip, out.npz. Views and baskets are looks; categories of the event (REES46) or of the property files (Retailrocket)."""
import sys, zipfile, io, numpy as np, polars as pl
name, src, out = sys.argv[1:]
z = zipfile.ZipFile(src)
if name == "retailrocket":
    e = pl.read_csv(z.read("events.csv"), columns=["timestamp", "visitorid", "event", "itemid"]).rename({"timestamp": "t", "visitorid": "u", "event": "k", "itemid": "i"})
    p = pl.concat([pl.read_csv(z.read(n), schema_overrides={"value": pl.String}).filter(pl.col("property") == "categoryid") for n in ("item_properties_part1.csv", "item_properties_part2.csv")])
    c = p.select(pl.col("timestamp").alias("t"), pl.col("itemid").alias("i"), pl.col("value").cast(pl.Int64).alias("c"))
    names = {"view": 0, "addtocart": 1, "transaction": 2}
    e = e.with_columns(pl.col("t") // 1000 * 1000)  # whole seconds, those of one second in the order of the file, as the study reads them
else:
    parts = [pl.read_csv(z.read(n), columns=["event_time", "event_type", "product_id", "category_id", "user_id"]) for n in sorted(z.namelist())]
    e = pl.concat(parts).rename({"event_time": "t", "event_type": "k", "product_id": "i", "category_id": "c", "user_id": "u"})
    e = e.with_columns(pl.col("t").str.slice(0, 19).str.to_datetime("%Y-%m-%d %H:%M:%S").dt.epoch("ms")).filter(pl.col("t") > 365 * 86_400_000)
    c = e.select("t", "i", "c").drop_nulls(); names = {"view": 0, "cart": 1, "purchase": 2}
e = e.filter(pl.col("k").is_in(list(names))).drop_nulls(["t", "u", "i"]).with_row_index("line")
e = e.with_columns(pl.col("k").replace_strict(names, return_dtype=pl.Int8)).sort(["u", "t", "line"])
items = np.unique(e["i"].to_numpy()); c = c.filter(pl.col("i").is_in(items)).sort("t")
cats = np.unique(c["c"].to_numpy())
np.savez(out, u=np.unique(e["u"].to_numpy(), return_inverse=True)[1].astype(np.int32), t=e["t"].to_numpy(), i=np.searchsorted(items, e["i"].to_numpy()).astype(np.int32), k=e["k"].to_numpy(),
         ct=c["t"].to_numpy(), ci=np.searchsorted(items, c["i"].to_numpy()).astype(np.int32), cc=(np.searchsorted(cats, c["c"].to_numpy()) + 1).astype(np.int32), items=items)
print(name, e.height, "events", e["u"].n_unique(), "visitors", len(items), "products", len(cats), "categories", e["k"].value_counts().rows(), np.datetime64(e["t"].min(), "ms"), np.datetime64(e["t"].max(), "ms"))
