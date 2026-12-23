"""Best sellers by events and by customers (D107): what a customer without a
history is right to be shown, and what popular.npy does to the ranker that is
trained on it.

usage: sellers.py WORK OUT    (make bench-sellers)

It downloads UCI Online Retail II and RetailRocket's events into WORK. At the
moment of each new customer's first event it takes the ten items with the most
events of the 14 days before it and the ten that the most customers have
events on, and counts those the customer has an event on in the seven days from
then on. For returning customers it builds two bundles without a stream window
on every event of the shop before each week, whose popular.npy differ in the
same way, and asks a gateway on each. It writes the tables to OUT, which must
not exist.
"""

import argparse
import contextlib
import csv
import hashlib
import io
import multiprocessing
import os
import pathlib
import subprocess
import sys
import urllib.request
import zipfile
from bisect import bisect_left, insort
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import own
import pages

K, WINDOW, WEEK = own.K, 14 * 86_400_000, 7 * 86_400_000
EVENTS, CUSTOMERS = "events", "customers"
CLICKS = "https://www.kaggle.com/api/v1/datasets/download/retailrocket/ecommerce-dataset"  # CC BY-NC-SA 4.0
CLICKS_SHA256 = "3745aa83238b1e6d44d8fda209807899f420084398f94ddf745f3cbcfecbf9e7"  # of its events.csv
SHOP, SITE = "Online Retail II", "RetailRocket"
# The Fridays from which the weeks of new customers run, the first and the last, and those of returning ones.
WEEKS = {SHOP: ("2010-04-09", "2011-11-25"), SITE: ("2015-06-05", "2015-09-04")}
RETURNING = pages.SHOP.starts["confirm"]
DATA = {}  # by data set, its (ms, customer, item) in time order, each once; read by the processes of the pool


class Best:
    """The items with the highest counts, ties to the lower item, as events come and go: by events, or by customers,
    each of whom counts once for an item however many events they have on it."""

    def __init__(self, by):
        self.by, self.pairs, self.count, self.blocks = by, Counter(), Counter(), defaultdict(list)
        self.levels = []  # the counts that blocks holds, ascending

    def move(self, item, d):
        n = self.count[item]
        for level, enters in ((n, False), (n + d, True)):
            if level:
                block = self.blocks[level]
                if enters:
                    if not block:
                        insort(self.levels, level)
                    insort(block, item)
                else:
                    del block[bisect_left(block, item)]
                    if not block:
                        del self.levels[bisect_left(self.levels, level)]
        self.count[item] = n + d

    def add(self, customer, item, d):
        """d is 1 for an event that enters the window and -1 for one that leaves it."""
        if self.by == EVENTS:
            return self.move(item, d)
        n = self.pairs[customer, item] = self.pairs[customer, item] + d
        if n == (d + 1) // 2:  # their first event on it enters, or their last one leaves
            self.move(item, d)

    def top(self, k=K):
        out = []
        for level in reversed(self.levels):
            out += self.blocks[level][:k - len(out)]
            if len(out) == k:
                break
        return out


def week(args):
    """For a week of a data set: a (hits by events, hits by customers) for each customer whose first event of all lies in
    it, the places in which the two lists differ at its start, and those of each list that go to an item which would not
    be there without the events of one customer."""
    name, start, first = args
    rows = DATA[name]
    lo, hi, end = (bisect_left(rows, (t,)) for t in (start - WINDOW, start, start + WEEK))
    known = {i for _, _, i in rows[:hi]}  # what a bundle built at the week's start holds
    lists = Best(EVENTS), Best(CUSTOMERS)
    for _, u, i in rows[lo:hi]:
        for best in lists:
            best.add(u, i, 1)
    at_start = [best.top() for best in lists]
    differ = K - len(set(at_start[0]) & set(at_start[1]))
    owed = [sum(one_customer(rows[lo:hi], best, i) for i in top) for best, top in zip(lists, at_start)]
    # What each new customer has events on in the seven days from their first one on.
    new = {u: set() for _, u, _ in rows[hi:end] if start <= first[u] < start + WEEK}
    for t, u, i in rows[hi:bisect_left(rows, (start + 2 * WEEK,))]:
        if u in new and t < first[u] + WEEK:
            new[u].add(i)
    hits, asked = [], set()
    a, b = lo, hi  # the window's events, rows[a:b]
    for t, u, _ in rows[hi:end]:
        if u not in new or u in asked:
            continue
        asked.add(u)
        while rows[b][0] < t:
            if rows[b][2] in known:
                for best in lists:
                    best.add(*rows[b][1:], 1)
            b += 1
        while rows[a][0] < t - WINDOW:
            if rows[a][2] in known:
                for best in lists:
                    best.add(*rows[a][1:], -1)
            a += 1
        hits.append(tuple(len(new[u].intersection(best.top())) for best in lists))
    return hits, differ, owed


def one_customer(rows, best, item):
    """Whether item leaves the K first of best without the events of the customer who has the most on it."""
    [(most, n)] = Counter(u for _, u, i in rows if i == item).most_common(1)
    gone = n if best.by == EVENTS else 1
    left = best.count[item] - gone
    others = sorted(((-c, i) for i, c in best.count.items() if c and i != item))[:K]
    return len(others) == K and (-left, item) > others[-1]


def returning(args):
    """The rows of a week's returning customers, (customer, hits by list), with popular.npy counted in each way."""
    start, work, port = args
    events = [(u, i, t) for t, u, i in DATA[SHOP]]
    lo = pages.ms(start)
    had, bought = set(), defaultdict(set)
    for u, i, t in events:
        if t < lo:
            had.add(u)
        elif t < lo + WEEK:
            bought[u].add(i)
    users = sorted(u for u in bought if u in had)
    work = work / f"{start:%Y-%m-%d}"
    work.mkdir(parents=True)
    with open(work / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "stock_code", "timestamp"])
        w.writerows((u, i, t) for u, i, t in events if t < lo)
    run = [sys.executable, "split.py", work / "orders.csv", work, "--category", "Shop"]
    subprocess.run(run, cwd=own.HERE, check=True, stdout=subprocess.DEVNULL)
    hits = defaultdict(dict)
    for by in (EVENTS, CUSTOMERS):
        code = f"import build, sellers; build.sold = sellers.sold_by[{by!r}]; build.main({str(work)!r}, {str(work / by)!r}, 'onnx', True, 'Shop')"
        version = subprocess.run([sys.executable, "-c", code], cwd=own.HERE, check=True, stdout=subprocess.PIPE, text=True).stdout.split()[-1]
        (work / "bundle").unlink(missing_ok=True)
        (work / "bundle").symlink_to(work / by)
        with own.gateway(work, version, own.preloads(work), (port, port + 1), ("-history-retention", "0")) as c:
            for u in users:
                hits[u][by] = len({it["id"] for it in own.ask(c, version, "/v1/recommend", user_id=u, k=K, ts=lo)} & bought[u])
    return list(hits.items())


# How build.py counts what sold, for popular.npy: from the (customer, item) of each event, the items to count.
sold_by = {EVENTS: lambda pairs: (i for _, i in pairs), CUSTOMERS: lambda pairs: (i for _, i in set(pairs))}


def resampled(pairs):
    """The mean hits of each list per place, their difference, and its 95% interval over resamples of the customers,
    each of whom has one pair of hits, drawn by the number of customers with each pair."""
    counts = Counter(pairs)
    values, n = np.array(list(counts), dtype=float) / K, np.array(list(counts.values()))
    drawn = np.random.default_rng(own.SEED).multinomial(len(pairs), n / len(pairs), own.RESAMPLES) @ values / len(pairs)
    mean = n @ values / len(pairs)
    return *mean, mean[1] - mean[0], *np.percentile(drawn[:, 1] - drawn[:, 0], [2.5, 97.5])


def shop(work):
    """D093's purchases of both sheets, (ms, customer, item)."""
    return {(pages.ms(t), u, i) for name in ("Year 2009-2010", "Year 2010-2011") for u, i, t in own.clean(own.sheet(work, name))[0]}


def clicks(work):
    """Every event of RetailRocket's events.csv, views, additions to a cart and purchases, (ms, visitor, item)."""
    path = work / "retailrocket.zip"
    if not path.exists():
        urllib.request.urlretrieve(CLICKS, path)
    with zipfile.ZipFile(path) as z:
        data = z.read("events.csv")
    if (got := hashlib.sha256(data).hexdigest()) != CLICKS_SHA256:
        sys.exit(f"{path}'s events.csv has SHA-256 {got}, want {CLICKS_SHA256}")
    return {(int(r["timestamp"]), r["visitorid"], r["itemid"]) for r in csv.DictReader(io.StringIO(data.decode()))}


def main(work, out):
    if out.exists():
        sys.exit(f"{out} exists")
    if (work / "sellers").exists():
        sys.exit(f"{work / 'sellers'} exists")
    lines = ["# Best sellers by events and by customers", "", f"95% intervals over {own.RESAMPLES} resamples of the customers, seed {own.SEED}."]
    todo = []
    for name, rows in ((SHOP, shop(work)), (SITE, clicks(work))):
        DATA[name] = sorted(rows)
        first = {}
        for t, u, _ in DATA[name]:
            first.setdefault(u, t)
        a, b = map(pages.ms, pages.dates(*WEEKS[name]))
        todo += [(name, start, {u: t for u, t in first.items() if start <= t < start + WEEK}) for start in range(a, b + 1, WEEK)]
    with ProcessPoolExecutor(os.cpu_count(), mp_context=multiprocessing.get_context("fork")) as ex:
        got = list(ex.map(week, todo))
        for name in (SHOP, SITE):
            weeks = [g for t, g in zip(todo, got) if t[0] == name]
            pairs = [h for hits, _, _ in weeks for h in hits]
            events, customers, gap, low, high = resampled(pairs)
            lines += ["", f"## A customer without a history, {name}", "",
                      f"{len(pairs)} customers of {len(weeks)} weeks.", "",
                      "| best sellers by | right items among the ten | p@10 | less by events | 95% |", "|---|---:|---:|---:|---|",
                      f"| {EVENTS} | {sum(h[0] for h in pairs)} | {events:.5f} | | |",
                      f"| {CUSTOMERS} | {sum(h[1] for h in pairs)} | {customers:.5f} | {gap:.5f} | {low:.5f} to {high:.5f} |", "",
                      f"- places of ten in which the lists differ at a week's start: {np.mean([d for _, d, _ in weeks]):.1f}",
                      "- places whose item would not be there without its most active customer: "
                      + " and ".join(f"{sum(o[k] for _, _, o in weeks)} by {by}" for k, by in enumerate((EVENTS, CUSTOMERS)))
                      + f", of {K * len(weeks)}"]
        rows = [r for w in ex.map(returning, [(s, work / "sellers", own.PORTS[0] + 2 * n) for n, s in enumerate(RETURNING)]) for r in w]
    table, _ = pages.compared(rows, (EVENTS, CUSTOMERS), EVENTS)
    lines += ["", f"## A returning customer, {SHOP}, bundles without a stream window", "",
              f"{len(rows)} customer weeks of {len({u for u, _ in rows})} customers in {len(RETURNING)} weeks.", "",
              f"| popular.npy by | p@10 | 95% | less by {EVENTS} | 95% |", "|---|---|---|---|---|", *table]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text(), end="")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Best sellers by events and by customers.")
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    main(a.work.resolve(), a.out.resolve())
