"""One month of the REES46 marketplace, read as it comes. argv: file.csv.gz, out prefix."""
import sys, gzip, numpy as np, pyarrow as pa, pyarrow.csv as pc, pyarrow.compute as c
src, out = sys.argv[1:]; START = 1585872000  # 2020-04-03, the last period; checked when the months are joined
opt = pc.ConvertOptions(include_columns=["event_time", "event_type", "product_id", "category_id", "user_id"], column_types={"event_time": pa.string(), "event_type": pa.string(), "product_id": pa.int64(), "category_id": pa.int64(), "user_id": pa.int64()})
parts, last = [], []
with gzip.open(src) as f, pc.open_csv(f, pc.ReadOptions(block_size=1 << 26), convert_options=opt) as r:
    for b in r:
        t = np.array(c.utf8_slice_codeunits(b["event_time"], 0, 19).to_numpy(zero_copy_only=False), dtype="U19").astype("datetime64[s]").astype(np.int64)
        k = c.fill_null(c.index_in(b["event_type"], pa.array(["view", "cart", "purchase"])), -1).to_numpy(zero_copy_only=False).astype(np.int8)
        i, u, g = (c.fill_null(b[x], -1).to_numpy(zero_copy_only=False) for x in ("product_id", "user_id", "category_id"))
        ok = (t > 365 * 86400) & (k >= 0) & (u >= 0) & (i >= 0)
        assert max(i.max(), u.max(), t.max()) < 2**31
        parts.append(tuple(x[ok].astype(d) for x, d in ((t, np.int32), (u, np.int32), (i, np.int32), (k, np.int8))))
        m = np.flatnonzero((t > 365 * 86400) & (i >= 0) & (g >= 0) & (t < START)); o = m[np.lexsort((t[m], i[m]))]
        e = np.append(i[o][1:] != i[o][:-1], True) if len(o) else np.zeros(0, bool); last.append((i[o][e], t[o][e], g[o][e]))
np.savez(out + ".npz", **{n: np.concatenate(x) for n, x in zip("tuik", zip(*parts))}, li=np.concatenate([x[0] for x in last]), lt=np.concatenate([x[1] for x in last]), lc=np.concatenate([x[2] for x in last]))
print(out, sum(len(p[0]) for p in parts), flush=True)
