"""A made-up shop's orders of any size. gen.py OUTDIR --rows N --items M [--seed 1]
Popularity (ETUDE's fit to bol.com), the 1,000 clusters and draw_items are tools/bundle/synth.py's; added are orders of
several rows, customers of unequal size, launches in the year, seasons and hours. 372 days are drawn: orders.csv holds the
first 365, new-orders.csv the last 365 (the export of a week later), for-sale.csv / new-for-sale.csv the catalogue."""
import argparse, sys, os, time
sys.path.insert(0, os.environ["BUNDLE_TOOLS"])
import synth
import numpy as np
from scipy import stats
DAY = 86400
END = 1_798_063_200          # 2026-12-23T22:00:00Z
DAYS = 372
p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--rows", type=int, required=True)
p.add_argument("--items", type=int, required=True); p.add_argument("--seed", type=int, default=1); a = p.parse_args()
t0 = time.time()
rng = np.random.default_rng([a.seed, a.rows])
users = a.rows // 10
total = a.rows * DAYS / 365 * 1.10      # some rows fall before their item's launch
BASKET = 2.5
n_orders = int(total / BASKET)
# customers of unequal size: a gamma weight, everyone at least a little
w = rng.gamma(0.8, size=users) + 0.2
cw = np.cumsum(w)
buyer = np.searchsorted(cw, rng.random(n_orders) * cw[-1], side="right").clip(max=users - 1).astype(np.int32)
# a day by season (a peak before Christmas) and week, a second by the hours of the day
days = np.arange(DAYS)
dw = 1 + 0.15 * np.sin(2 * np.pi * days / 7) + 0.6 * np.exp(-((days - (DAYS - 15)) / 14) ** 2)
day = rng.choice(DAYS, size=n_orders, p=dw / dw.sum())
sec = np.clip(rng.normal(14.5, 4.2, n_orders) * 3600, 0, DAY - 1).astype(np.int64)
start = END - DAYS * DAY
ts = start + day * DAY + sec
size = np.minimum(rng.geometric(1 / BASKET, n_orders), 40)
# the catalogue: enough items that about --items of them sell (the tail is long, many never do)
def catalogue(n):
    r = np.random.default_rng([a.seed, 7, n])
    return (r.integers(0, synth.CLUSTERS, n), stats.powerlaw.rvs(synth.ETUDE["a"], loc=synth.ETUDE["loc"], scale=synth.ETUDE["scale"], size=n, random_state=r),
            np.where(r.random(n) < 0.15, r.integers(0, DAYS - 20, n), -1))
n = a.items
for _ in range(12):
    c, wt, launch = catalogue(n)
    exp = 0.98 * total * wt / wt.sum()
    sells = (1 - np.exp(-exp)).sum()
    if abs(sells / a.items - 1) < 0.01: break
    n = int(n * a.items / sells)
home = rng.integers(0, synth.CLUSTERS, users)
theme = np.where(rng.random(n_orders) < 0.8, home[buyer], rng.integers(0, synth.CLUSTERS, n_orders))  # an order is about one thing
row_order = np.repeat(np.arange(n_orders, dtype=np.int64), size)
u = rng.random(len(row_order)); at = rng.random(len(row_order)) < synth.HOME
item = synth.draw_items(c, wt, theme[row_order], at, u).astype(np.int32)
keep = launch[item] <= day[row_order]
row_order, item = row_order[keep], item[keep]
o = np.lexsort((item, row_order, ts[row_order])); row_order, item = row_order[o], item[o]
row_ts, row_user = ts[row_order], buyer[row_order]
os.makedirs(a.out, exist_ok=True)
cut1, cut2 = END - 7 * DAY, start + 7 * DAY
def write(path, lo, hi):
    with open(path, "w", buffering=1 << 22) as f:
        f.write("Invoice,StockCode,Quantity,InvoiceDate,Customer ID\n")
        for k in range(lo, hi, 1 << 20):
            s = slice(k, min(k + (1 << 20), hi))
            when = np.char.replace(np.datetime_as_string(row_ts[s].astype("datetime64[s]")), "T", " ").tolist()
            f.write("".join([f"{o},SKU-{i:07d},1,{t},C{v:07d}\n" for o, i, t, v in zip(row_order[s].tolist(), item[s].tolist(), when, row_user[s].tolist())]))
lo, hi = np.searchsorted(row_ts, cut2), np.searchsorted(row_ts, cut1)
write(a.out + "/orders.csv", 0, hi); write(a.out + "/new-orders.csv", lo, len(row_ts))
for name, last in (("for-sale.csv", DAYS - 7), ("new-for-sale.csv", DAYS)):
    with open(a.out + "/" + name, "w") as f:
        f.write("StockCode\n"); f.writelines(f"SKU-{i:07d}\n" for i in np.flatnonzero(launch < last).tolist())
cnt = np.sort(np.bincount(item[:hi], minlength=n))[::-1]
print(f"catalogue {n}; orders.csv {hi} rows, {np.unique(row_user[:hi]).size} customers, {(cnt>0).sum()} items sold, top 1% of them {cnt[:(cnt>0).sum()//100].sum()/hi:.1%} of rows, "
      f"most sold {cnt[0]}, items sold once {(cnt==1).sum()}; rows per customer max {np.bincount(row_user[:hi]).max()}; new-orders.csv {len(row_ts)-lo}; {time.time()-t0:.0f} s")
