"""What an item page and a customer without a history are best shown (D099):
the items that go with one item, ranked by what the gateway holds, and the
answers a customer gets at their first event, both beside the best sellers of
the last 14 days.

usage: pages.py DATA WORK OUT --step choice|confirm|check    (make bench-pages)

It reads UCI Online Retail II from WORK, where own.py downloads it, and
Musical_Instruments from DATA (scripts/data.sh). For each period of the step
it builds the bundles of README.md's Your own data on every event before the
period (own.build), asks their gateway for the strangers' answers and ranks
the items that go with each asked item from the bundle's files and the stream
state, both read at the request's time with the period's earlier events in
them. It writes the tables to OUT, which must not exist, and what they are
computed from to WORK. The step check reads the bundles that confirm left in
WORK and compares the answers of bin/gateway with the lists that were
measured: /v1/similar's with those of pages_people.py (D415), and a stranger's with the best sellers
in plain order, with the best sellers as the gateway has them now (Lists). It writes nothing and fails at the first that differs.
"""

import argparse
import csv
import datetime
import gzip
import json
import multiprocessing
import os
import pathlib
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, NamedTuple

import numpy as np

import fresh
import own

K = own.K
DAY = own.DAY
RETENTION = 365  # days, own.build's
WINDOW = 14  # days, of the best sellers that every ranking is held against
ROW = 50  # partners of an item, those of the bundle's table and of the state's rows
FLOOR = 2  # pairs under which a partner's count is not corrected
VECTORS = 200  # items taken by inner product and put in order by cosine
RRF = 60  # the constant of reciprocal rank fusion
# The candidates of part A, the simplest first, and what they are held against.
CANDIDATES = ("state", "table", "state, corrected", "table, corrected", "vectors", "blend")
CHOSEN = "table"  # by the step choice, and what /v1/similar answered with before 0.6.0 (D100)
BEST = "best sellers"
NEAR = 0.98  # of the best candidate's figure, from which an earlier one is taken
TODAY, UNRANKED, PLAIN = "today's", "best sellers through MMR", "best sellers in plain order"


class Data(NamedTuple):
    name: str
    asks: Callable  # of a customer's events, what an item page is asked in a period
    days: int  # of a period
    windows: tuple  # of the stream state, in days
    starts: dict  # by step


def dates(*days):
    return [datetime.datetime.fromisoformat(d) for d in days]


def ms(t):
    return int(t.replace(tzinfo=datetime.UTC).timestamp() * 1000)


def amazon(data, name):
    """The (customer, item, time) of the category's three split files."""
    epoch = datetime.datetime(1970, 1, 1)
    return [(u, i, epoch + datetime.timedelta(milliseconds=ts)) for s in ("train", "valid", "test") for u, i, ts in fresh.read_split(data, name, s)]


def by_customer(events):
    """Each customer's (time, item), in time order."""
    out = defaultdict(list)
    for u, i, t in events:
        out[u].append((t, i))
    for evs in out.values():
        evs.sort()
    return out


def together(evs, start, end):
    """The asks of a customer who buys many items at once: the first day in
    [start, end) on which they buy two or more, as its first moment and each
    item with the others of that day; None without one."""
    days = defaultdict(list)
    for t, i in evs:
        if start <= t < end:
            days[t.date()].append((t, i))
    for _, day in sorted(days.items()):
        items = {i for _, i in day}
        if len(items) > 1:
            return day[0][0], [(i, items - {i}) for i in sorted(items)]
    return None


def after(evs, start, end, within=28 * DAY):
    """The ask of a customer who buys one item at a time: their first event
    in [start, end) that is followed within the span by one on another item,
    as its moment and its item with the next one, or with those of one moment;
    None without one."""
    for k, (t, i) in enumerate(evs):
        if start <= t < end:
            later = [(s, j) for s, j in evs[k + 1:] if t < s <= t + within and j != i]
            if later:
                return t, [(i, {j for s, j in later if s == later[0][0]})]
    return None


SHOP = Data("Online Retail II", together, 7, (WINDOW, 7), {
    "choice": dates("2010-04-09", "2010-04-30", "2010-05-21", "2010-06-11"),
    "confirm": dates("2010-07-02", "2010-07-09", "2010-07-16", "2010-07-23", "2010-07-30", "2010-08-20", "2010-08-27", "2010-09-03",
                     "2010-09-10", "2010-09-17", "2010-10-08", "2010-10-15", "2010-10-22", "2010-10-29", "2010-11-05")})
AMAZON = Data("Musical_Instruments", after, 28, (WINDOW,), {
    "choice": dates("2019-03-01", "2019-07-05"),
    "confirm": dates("2020-01-03", "2020-04-03", "2020-07-03", "2020-10-02")})


def corrected(ids, counts, sold):
    """A row of partners with their pairs, most first, put in order by pairs
    over the square root of how often each sold, the cosine of the two items
    but for the asked item's own sales, which are the same for all; those of
    fewer than FLOOR pairs follow as they were."""
    few = counts < FLOOR
    score = np.where(few, 0, counts / np.sqrt(np.maximum(sold[ids], 1)))
    return ids[np.lexsort((np.arange(len(ids)), -score, few))]


def fuse(*lists):
    """The items of the lists by reciprocal rank fusion, ties to the lower ID."""
    score = defaultdict(float)
    for ids in lists:
        for r, i in enumerate(ids, 1):
            score[int(i)] += 1 / (RRF + r)
    return sorted(score, key=lambda i: (-score[i], i))


class Lists:
    """The lists of an item page at a request's time, from a bundle and the
    stream state of rows (customer, raw item, ms): the best sellers as D099
    measured them, the 100 with the most events, or if today as the gateway
    has them since, by customers (D107), and beyond the first 100 the rest of
    the window's and then the bundle's (D105)."""

    def __init__(self, bundle, rows, today=False):
        with open(bundle / "items.ids") as f:
            self.raw = [None, *f.read().split("\n")[:-1]]
        self.ix = {raw: n for n, raw in enumerate(self.raw) if n}
        self.vecs = np.load(bundle / "items.npy").astype(np.float64)
        self.norm = np.sqrt((self.vecs * self.vecs).sum(1))
        self.table = np.load(bundle / "cooc_ids.npy"), np.load(bundle / "cooc_counts.npy")
        self.bundle, self.of_page = bundle, None
        self.state = fresh.State(rows, self.ix, RETENTION * fresh.DAY)
        self.popular = np.load(bundle / "popular.npy") if today else None
        self.at = None, None  # today's best sellers of WINDOW, at the last time asked for
        self.sold = None, None  # every item's sales within the retention, at the last time asked for

    def best(self, ts, days, n=100):
        read = self.state.popular if self.popular is None else self.state.best_sellers
        return np.array(read(ts, days * fresh.DAY, n), dtype=np.int64)

    def fill(self, ts):
        """The best sellers that fill an answer at ts."""
        if self.popular is None:
            return self.best(ts, WINDOW)
        if self.at[0] != ts:
            self.at = ts, np.concatenate([self.best(ts, WINDOW, len(self.raw)), self.popular])
        return self.at[1]

    def rows(self, item, ts):
        """The item's partners and pairs, most first, from the bundle's table
        and from the state."""
        ids, counts = (a[item] for a in self.table)
        table = ids[ids > 0], counts[ids > 0]
        pairs = self.state.pairs(item)
        if pairs is None:
            return table, (np.array([], dtype=np.int64), np.array([]))
        lo, hi = np.searchsorted(pairs[0], (ts - self.state.retention, ts))
        ids, counts = np.unique(pairs[1][pairs[2][lo:hi]], return_counts=True)
        first = np.lexsort((ids, -counts))[:ROW]
        return table, (ids[first], counts[first])

    def near(self, item, out):
        """The VECTORS items with the highest inner product with the item's
        vector, by cosine, without those marked in out; none for an item
        without a vector."""
        if not self.norm[item]:
            return np.array([], dtype=np.int64)
        dot = self.vecs @ self.vecs[item]
        pool = np.flatnonzero((self.norm > 0) & ~out)
        pool = pool[np.lexsort((pool, -dot[pool]))[:VECTORS]]
        return pool[np.lexsort((pool, -dot[pool] / self.norm[pool]))]

    def lists(self, raw, ts, excluded=(), k=K):
        """The k raw items of each candidate and of the best sellers, without
        the asked item and the excluded ones. Places a candidate leaves empty
        go to the vectors' items, if it has none in it, then to the best
        sellers. For an item the bundle does not know, the best sellers alone."""
        out = np.zeros(len(self.raw), dtype=bool)
        out[[self.ix[i] for i in {raw, *excluded} if i in self.ix]] = True
        best = self.fill(ts)
        best = best[~out[best]]
        got = {BEST: [best]}
        if item := self.ix.get(raw):
            if self.sold[0] != ts:
                self.sold = ts, self.state.counts(ts, self.state.retention)
            (tids, tn), (sids, sn) = self.rows(item, ts)
            near = self.near(item, out)
            rows = {"state": sids, "table": tids, "state, corrected": corrected(sids, sn, self.sold[1]),
                    "table, corrected": corrected(tids, tn, self.sold[1])}
            rows = {c: ids[~out[ids]] for c, ids in rows.items()}
            got |= {c: [ids, near, best] for c, ids in rows.items()}
            got["vectors"] = [near, best]
            got["blend"] = [fuse(rows["table, corrected"], rows["state, corrected"], near[:ROW]), best]
        return {c: [self.raw[i] for i in list(dict.fromkeys(int(i) for ids in lists for i in ids))[:k]] for c, lists in got.items()}


    def page(self, raw, ts, excluded=(), k=K):
        """The k raw items that /v1/similar answers with: those that the bundle's similar.npy has for the item, then the best sellers (D415)."""
        if self.of_page is None:
            self.of_page = np.load(self.bundle / "similar.npy")
        out = {self.ix[i] for i in {raw, *excluded} if i in self.ix}
        ids = dict.fromkeys(i for i in [*self.of_page[self.ix[raw]].tolist(), *self.fill(ts).tolist()] if i and i not in out)
        return [self.raw[i] for i in list(ids)[:k]]


def item_page(lists, customers, asks, start, end):
    """A row per customer with an ask in the period: the customer, their
    asks, those of items the bundle does not know, and for each candidate and
    the best sellers the mean hits of an answer, and the mean on items new to
    the customer when what they had before is excluded from every list."""
    rows = []
    for u in sorted(customers):
        if (a := asks(customers[u], start, end)) is None:
            continue
        t, items = a
        had = {i for s, i in customers[u] if s < t}
        hits, new = defaultdict(float), defaultdict(float)
        for i, others in items:
            for total, excluded in ((hits, ()), (new, had)):
                for c, ids in lists.lists(i, ms(t), excluded).items():
                    total[c] += len(others.difference(excluded) & set(ids)) / len(items)
        rows.append((u, len(items), sum(i not in lists.ix for i, _ in items), dict(hits), dict(new)))
    return rows


def strangers(customers, start, end):
    """The customers whose first event lies in the period, its time and what
    they buy in the seven days from it on."""
    return [(u, evs[0][0], {i for t, i in evs if t < evs[0][0] + 7 * DAY}) for u, evs in sorted(customers.items()) if start <= evs[0][0] < end]


def first_visits(work, version, lists, days, who, ports):
    """A row per stranger: the customer and the hits of the gateway's answer
    at the moment of their first event, of its answer without the ranker, and
    of the best sellers in plain order."""
    got = {}
    files = [*own.preloads(work), work / "period.csv.gz"]
    for name, flags in ((TODAY, ()), (UNRANKED, ("-experiment", "pages", "-arms", "unranked=retrieval:100"))):
        with own.gateway(work, version, files, ports, flags) as c:
            got[name] = [[it["id"] for it in own.ask(c, version, "/v1/recommend", user_id=u, k=K, ts=ms(t))] for u, t, _ in who]
    got[PLAIN] = [[lists.raw[i] for i in lists.best(ms(t), days, K)] for _, t, _ in who]
    with open(work / "strangers.json", "w") as f:
        json.dump([[u, ms(t), sorted(bought), {n: got[n][k] for n in got}] for k, (u, t, bought) in enumerate(who)], f)
    return [(u, {n: len(bought & set(got[n][k])) for n in got}) for k, (u, _, bought) in enumerate(who)]


EVENTS = {}  # by data set, read by the processes of the pool


def place(work, data, start, days):
    return work / f"{data.name.split()[0]}-{start:%Y-%m-%d}-{days}d"


def period(args):
    """The rows of one period and window: the strangers' and, with the first
    window, the item page's."""
    data, start, days, work, port = args
    events = EVENTS[data.name]
    end = start + data.days * DAY
    work = place(work, data, start, days)
    version = own.build(work, events, start, days)
    with gzip.open(work / "period.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "parent_asin", "rating", "timestamp"])
        w.writerows((u, i, 1, ms(t)) for u, i, t in events if start <= t < end)
    lists = Lists(work / "bundle" / version, [(u, i, ms(t)) for u, i, t in events if t < end])
    customers = by_customer(events)
    first = first_visits(work, version, lists, days, strangers(customers, start, end), (port, port + 1))
    page = item_page(lists, customers, data.asks, start, end) if days == WINDOW else []
    with open(work / "rows.json", "w") as f:
        json.dump([version, first, page], f)
    return version, first, page


def checked(args):
    """The numbers of answers for item pages and to strangers in a period that
    the gateway gave as they were measured. Half of the item pages name what
    the customer had before in exclude."""
    data, start, days, work, port = args
    end = start + data.days * DAY
    work = place(work, data, start, days)
    [version] = os.listdir(work / "bundle")
    lists = Lists(work / "bundle" / version, [(u, i, ms(t)) for u, i, t in EVENTS[data.name] if t < end], today=True)
    customers = by_customer(EVENTS[data.name])
    pages = visits = 0

    def same(got, want, what):
        if (got := [it["id"] for it in got]) != want:
            sys.exit(f"{data.name} from {start:%Y-%m-%d}, {what}: the gateway answers {got}, measured was {want}")
        return 1

    with own.gateway(work, version, [*own.preloads(work), work / "period.csv.gz"], (port, port + 1)) as c:
        for u, t, _ in strangers(customers, start, end):
            visits += same(own.ask(c, version, "/v1/recommend", user_id=u, k=K, ts=ms(t)), [lists.raw[i] for i in lists.best(ms(t), days, K)], u)
        for u in sorted(customers):
            t, items = data.asks(customers[u], start, end) or (None, [])
            for i, _ in items:
                if i in lists.ix:
                    had = sorted({j for s, j in customers[u] if s < t}) if pages % 2 else []
                    got = own.ask(c, version, "/v1/similar", item_id=i, k=K, ts=ms(t), exclude=had)
                    pages += same(got, lists.page(i, ms(t), had), (i, u))
    return pages, visits


def resampled(rows):
    """The mean of each column over the customers, each customer the mean of
    their rows, and the same over own.RESAMPLES resamples of the customers."""
    each = defaultdict(list)
    for u, values in rows:
        each[u].append(values)
    each = np.array([np.mean(v, 0) for _, v in sorted(each.items())])
    drawn = np.random.default_rng(own.SEED).multinomial(len(each), np.full(len(each), 1 / len(each)), own.RESAMPLES)
    return each.mean(0), drawn @ each / len(each)


def compared(rows, names, base):
    """A line per name of its p@10 and its difference from base's, with 95%
    intervals, and those figures: (p@10, difference, its lower and upper end)."""
    mean, drawn = resampled([(u, [hits[n] / K for n in names]) for u, hits in rows])
    at = {n: k for k, n in enumerate(names)}
    lines, figures = [], {}
    for n in names:
        gap = drawn[:, at[n]] - drawn[:, at[base]]
        figures[n] = mean[at[n]], mean[at[n]] - mean[at[base]], *np.percentile(gap, [2.5, 97.5])
        line = f"| {n} | {mean[at[n]]:.4f} | {{:.4f}} to {{:.4f}} |".format(*np.percentile(drawn[:, at[n]], [2.5, 97.5]))
        lines.append(line + (" | |" if n == base else " {:.4f} | {:.4f} to {:.4f} |".format(*figures[n][1:])))
    return lines, figures


def page_table(rows):
    """The table of the item page over rows of item_page, and its figures. A
    candidate has no hit on an item the bundle does not know."""
    names = (*CANDIDATES, BEST)
    full = [(u, {n: hits.get(n, 0) for n in names}) for u, _, _, hits, _ in rows]
    news = [(u, {n: hits.get(n, 0) for n in names}) for u, _, _, _, hits in rows]
    lines, figures = compared(full, names, BEST)
    new, _ = resampled([(u, [hits[n] / K for n in names]) for u, hits in news])
    head = [f"{len(rows)} customer periods of {len({r[0] for r in rows})} customers, {sum(r[1] for r in rows)} asked items, "
            f"{sum(r[2] for r in rows)} of them unknown to the bundle.", "",
            f"| ranked by | p@10 | 95% | less the {BEST}' | 95% | p@10 on items new to the customer, those they had excluded |", "|---|---|---|---|---|---|"]
    return head + [f"{line} {v:.4f} |" for line, v in zip(lines, new)], figures


def first_table(rows):
    """The table of the strangers over rows of first_visits, and its figures."""
    lines, figures = compared(rows, (TODAY, UNRANKED, PLAIN), TODAY)
    between = compared(rows, (UNRANKED, PLAIN), PLAIN)[1][UNRANKED]
    return [f"{len(rows)} customers.", "", f"| answer | p@10 | 95% | less {TODAY} | 95% |", "|---|---|---|---|---|", *lines, "",
            f"- {UNRANKED} less those in plain order: " + "{:.4f}, 95% interval {:.4f} to {:.4f}".format(*between[1:])], figures


def choose(shop, instruments):
    """Part A's choice, from the figures of the two data sets, and its lines:
    the candidate with the highest geometric mean of its p@10 over the best
    sellers', or the first one within NEAR of it."""
    score = {c: float(np.sqrt(np.prod([f[c][0] / f[BEST][0] for f in (shop, instruments)]))) for c in CANDIDATES}
    chosen = next(c for c in CANDIDATES if score[c] >= NEAR * max(score.values()))
    return chosen, [f"- {c}: {s:.3f}" for c, s in score.items()] + ["", f"Chosen: {chosen}."]


def main(data, work, out, step):
    if out.exists() and step != "check":
        sys.exit(f"{out} exists")
    work.mkdir(parents=True, exist_ok=True)
    EVENTS[SHOP.name] = own.clean(own.sheet(work, "Year 2009-2010"))[0]
    EVENTS[AMAZON.name] = amazon(data, AMAZON.name)
    of = "confirm" if step == "check" else step
    todo = [(d, start, days, work / "pages" / of) for d in (AMAZON, SHOP) for start in d.starts[of] for days in d.windows]
    todo = [(*t, own.PORTS[0] + 2 * n) for n, t in enumerate(todo)]
    pool = ProcessPoolExecutor(os.cpu_count(), mp_context=multiprocessing.get_context("fork"))  # the builds run on one thread each
    if step == "check":
        with pool as ex:
            pages, visits = np.sum(list(ex.map(checked, [t for t in todo if t[2] == WINDOW])), axis=0)
        print(f"{pages} answers for item pages and {visits} to strangers, all as measured")
        return
    (work / "pages" / step).mkdir(parents=True)
    with pool as ex:
        got = dict(zip(((t[0].name, t[2], t[1]) for t in todo), ex.map(period, todo)))
    lines = [f"# The item page and the first visit: {step}", "", f"95% intervals over {own.RESAMPLES} resamples of the customers, seed {own.SEED}."]
    figures = {}
    for d in (SHOP, AMAZON):
        rows = [r for s in d.starts[step] for r in got[d.name, WINDOW, s][2]]
        table, figures[d.name] = page_table(rows)
        lines += ["", f"## Item page, {d.name}", "", *table]
    if step == "choice":
        lines += ["", f"Geometric mean over the two of p@10 over the {BEST}':", "", *choose(figures[SHOP.name], figures[AMAZON.name])[1]]
    for d in (SHOP, AMAZON):
        for days in d.windows:
            each = {s: got[d.name, days, s][1] for s in d.starts[step]}
            table, _ = first_table([r for rows in each.values() for r in rows])
            lines += ["", f"## First visit, {d.name}, best sellers of {days} days", "", *table, "",
                      f"| from | bundle | customers | {TODAY} | {UNRANKED} | {PLAIN} |", "|---|---|---|---|---|---|"]
            for s, rows in each.items():
                lines.append(f"| {s:%Y-%m-%d} | {got[d.name, days, s][0]} | {len(rows)} | "
                             + " | ".join(f"{np.mean([hits[n] for _, hits in rows]) / K:.4f}" for n in (TODAY, UNRANKED, PLAIN)) + " |")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text(), end="")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What an item page and a customer without a history are best shown.")
    p.add_argument("data", type=pathlib.Path)
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--step", choices=("choice", "confirm", "check"), required=True)
    a = p.parse_args()
    main(a.data.resolve(), a.work.resolve(), a.out.resolve(), a.step)
