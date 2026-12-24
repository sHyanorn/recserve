"""A made-up shop's orders, two exports a week apart, for run.sh (docs/DECISIONS.md D175).

usage: gen.py OUT --rows N --items M [--end UNIX_SECONDS] [--seed S] [--largest L]     with tools/bundle on PYTHONPATH

OUT/orders.csv holds 365 days and OUT/new-orders.csv the 365 that end a week later, at --end, now by default: a request
without a time reads the 14 days before now. for-sale.csv and new-for-sale.csv hold the items on sale at each end. The
items' popularity and clusters are synth.py's; orders of several lines, customers of unequal size, new items, a season
and the hours of a day are added. Another --seed gives other orders of the same customers and items. With --largest one
customer has L of the lines, and every time is a day's midnight, as in an export that knows only the date.
"""
import argparse
import os
import time

import numpy as np
from scipy import stats

import synth

DAY = 86_400
DAYS = 372
BASKET = 2.5  # lines an order, on average

p = argparse.ArgumentParser()
p.add_argument("out")
p.add_argument("--rows", type=int, required=True)
p.add_argument("--items", type=int, required=True)
p.add_argument("--end", type=int, default=int(time.time()) // 3600 * 3600)
p.add_argument("--seed", type=int, default=1)
p.add_argument("--largest", type=int, default=0)
a = p.parse_args()
rng = np.random.default_rng([a.seed, a.rows])
users = a.rows // 10
lines = a.rows * DAYS / 365 * 1.10  # some fall before their item is on sale
orders = int(lines / BASKET)

weight = np.cumsum(rng.gamma(0.8, size=users) + 0.2)
buyer = np.searchsorted(weight, rng.random(orders) * weight[-1], side="right").clip(max=users - 1).astype(np.int32)
days = np.arange(DAYS)
season = 1 + 0.15 * np.sin(2 * np.pi * days / 7) + 0.6 * np.exp(-((days - (DAYS - 15)) / 14) ** 2)
day = rng.choice(DAYS, size=orders, p=season / season.sum())
second = np.clip(rng.normal(14.5, 4.2, orders) * 3600, 0, DAY - 1).astype(np.int64)
start = a.end - DAYS * DAY
ts = start + day * DAY + second
size = np.minimum(rng.geometric(1 / BASKET, orders), 40)


def catalogue(n):
    """n items' clusters, weights and first days on sale, -1 for from the start."""
    r = np.random.default_rng([1, 7, n])
    return (r.integers(0, synth.CLUSTERS, n),
            stats.powerlaw.rvs(synth.ETUDE["a"], loc=synth.ETUDE["loc"], scale=synth.ETUDE["scale"], size=n, random_state=r),
            np.where(r.random(n) < 0.15, r.integers(0, DAYS - 20, n), -1))


n = a.items
for _ in range(12):  # until about --items of them are sold: many never are
    cluster, w, launch = catalogue(n)
    sold = (1 - np.exp(-0.98 * lines * w / w.sum())).sum()
    if abs(sold / a.items - 1) < 0.01:
        break
    n = int(n * a.items / sold)
home = rng.integers(0, synth.CLUSTERS, users)
theme = np.where(rng.random(orders) < 0.8, home[buyer], rng.integers(0, synth.CLUSTERS, orders))
order = np.repeat(np.arange(orders, dtype=np.int64), size)
u = rng.random(len(order))
at_home = rng.random(len(order)) < synth.HOME
item = synth.draw_items(cluster, w, theme[order], at_home, u).astype(np.int32)
keep = launch[item] <= day[order]
order, item = order[keep], item[keep]
by_time = np.lexsort((item, order, ts[order]))
order, item = order[by_time], item[by_time]
when, user = ts[order], buyer[order]
if a.largest:
    user[rng.choice(len(user), size=a.largest, replace=False)] = 0
    when = when // DAY * DAY


def write(path, lo, hi):
    with open(path, "w") as f:
        f.write("Invoice,StockCode,Quantity,InvoiceDate,Customer ID\n")
        for k in range(lo, hi, 1 << 20):
            s = slice(k, min(k + (1 << 20), hi))
            times = np.char.replace(np.datetime_as_string(when[s].astype("datetime64[s]")), "T", " ").tolist()
            f.writelines(f"{o},SKU-{i:07d},1,{t},C{c:07d}\n" for o, i, t, c in zip(order[s].tolist(), item[s].tolist(), times, user[s].tolist()))


os.makedirs(a.out, exist_ok=True)
write(f"{a.out}/orders.csv", 0, np.searchsorted(when, a.end - 7 * DAY))
write(f"{a.out}/new-orders.csv", np.searchsorted(when, start + 7 * DAY), len(when))
for name, last in (("for-sale.csv", DAYS - 7), ("new-for-sale.csv", DAYS)):
    with open(f"{a.out}/{name}", "w") as f:
        f.write("StockCode\n")
        f.writelines(f"SKU-{i:07d}\n" for i in np.flatnonzero(launch < last).tolist())
