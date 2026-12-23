"""What was asked of D099's confirming run once its result was known, so post
hoc: how the item page's answer does on the shop's next purchase and in lists
of other lengths, and which sources filled it.

usage: pages_posthoc.py DATA WORK OUT    (make bench-pages-posthoc)

It reads the bundles that pages.py's step confirm left in WORK, builds nothing
and starts no gateway, and writes OUT, which must not exist.
"""

import argparse
import multiprocessing
import os
import pathlib
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import own
import pages

LENGTHS = 5, 10, 20


def sources(lists, raw, ts):
    """How many of the K places of the answer for an item the bundle knows
    come from its row of the table, from the vectors and from the best
    sellers."""
    item = lists.ix[raw]
    out = np.zeros(len(lists.raw), dtype=bool)
    out[item] = True
    table = {int(i) for i in lists.rows(item, ts)[0][0]} - {item}
    near = {int(i) for i in lists.near(item, out)} - table
    best = {int(i) for i in lists.best(ts, pages.WINDOW)} - table - near - {item}
    cooc = min(pages.K, len(table))
    vector = min(pages.K - cooc, len(near))
    return Counter(cooc=cooc, vector=vector, popular=min(pages.K - cooc - vector, len(best)))


def period(args):
    """A row per customer and length for the day's order and, with the length
    K, for the next purchase: the customer and the mean p@k of the answer and
    of the best sellers; and the places by source over the period's asks."""
    data, start, work = args
    end = start + data.days * pages.DAY
    work = pages.place(work, data, start, pages.WINDOW)
    [version] = os.listdir(work / "bundle")
    events = pages.EVENTS[data.name]
    lists = pages.Lists(work / "bundle" / version, [(u, i, pages.ms(t)) for u, i, t in events if t < end])
    rows, places = defaultdict(list), Counter()
    for u, evs in sorted(pages.by_customer(events).items()):
        questions = {"registered": (data.asks, LENGTHS)}
        if data.name == pages.SHOP.name:
            questions["next purchase"] = pages.after, (pages.K,)
        for what, (asks, lengths) in questions.items():
            if (a := asks(evs, start, end)) is None:
                continue
            t, items = a
            hits = {k: np.zeros(2) for k in lengths}
            for i, others in items:
                got = lists.lists(i, pages.ms(t), k=max(lengths))
                for k in lengths:
                    hits[k] += [len(others & set(got.get(c, [])[:k])) / k / len(items) for c in (pages.CHOSEN, pages.BEST)]
                if what == "registered" and i in lists.ix:
                    places += sources(lists, i, pages.ms(t))
            for k in lengths:
                rows[what, k].append((u, *hits[k]))
    return rows, places


def summary(weeks):
    """The p@k of the answer and of the best sellers and their difference over
    the customers of rows by period, each customer the mean of their rows,
    with the difference's 95% interval over resamples of the customers and
    over resamples of the periods and of the customers in each; the difference
    over the rows, each counted alike, with its interval over the latter; and
    in how many periods the answer is ahead."""
    users = {u: n for n, u in enumerate(sorted({r[0] for rows in weeks for r in rows}))}
    of = np.array([users[r[0]] for rows in weeks for r in rows])
    p = np.array([r[1:] for rows in weeks for r in rows])
    there = np.bincount(of)
    each = np.stack([np.bincount(of, p[:, c]) for c in (0, 1)], 1) / there[:, None]
    gap, rng = each[:, 0] - each[:, 1], np.random.default_rng(own.SEED)
    customers = rng.multinomial(len(gap), np.full(len(gap), 1 / len(gap)), own.RESAMPLES) @ gap / len(gap)
    ends = np.cumsum([0, *(len(rows) for rows in weeks)])
    diff, both, alike = p[:, 0] - p[:, 1], np.zeros(own.RESAMPLES), np.zeros(own.RESAMPLES)
    for d, times in enumerate(rng.multinomial(len(weeks), np.full(len(weeks), 1 / len(weeks)), own.RESAMPLES)):
        drawn = np.concatenate([rng.multinomial(n * (z - a), np.full(z - a, 1 / (z - a))) for n, a, z in zip(times, ends, ends[1:])])
        n = np.bincount(of, drawn)
        both[d] = (np.bincount(of, drawn * diff)[n > 0] / n[n > 0]).mean()
        alike[d] = drawn @ diff / drawn.sum()
    ahead = sum(np.mean([a - b for _, a, b in rows]) > 0 for rows in weeks)
    ends95 = [np.percentile(x, [2.5, 97.5]) for x in (customers, both, alike)]
    return len(users), *each.mean(0), gap.mean(), *ends95[:2], diff.mean(), ends95[2], ahead, len(weeks)


def line(name, weeks):
    n, a, b, gap, customers, both, rows, alike, ahead, of = summary(weeks)
    return (f"| {name} | {n} | {a:.4f} | {b:.4f} | {gap:.4f} | {{:.4f}} to {{:.4f}} | {{:.4f}} to {{:.4f}} | {rows:.4f} | {{:.4f}} to {{:.4f}} | {ahead} of {of} |"
            .format(*customers, *both, *alike))


def main(data, work, out):
    if out.exists():
        sys.exit(f"{out} exists")
    pages.EVENTS[pages.SHOP.name] = own.clean(own.sheet(work, "Year 2009-2010"))[0]
    pages.EVENTS[pages.AMAZON.name] = pages.amazon(data, pages.AMAZON.name)
    todo = [(d, start, work / "pages" / "confirm") for d in (pages.AMAZON, pages.SHOP) for start in d.starts["confirm"]]
    with ProcessPoolExecutor(os.cpu_count(), mp_context=multiprocessing.get_context("fork")) as ex:
        got = dict(zip(((d.name, start) for d, start, _ in todo), ex.map(period, todo)))
    lines = ["# The item page, asked after the result was known", "",
             f"Post hoc, on the confirming periods and their bundles: /v1/similar's list, the bundle's table with its fill, against the best sellers of {pages.WINDOW} days. "
             f"Each customer counts once, but where the table says otherwise. 95% intervals of the difference over {own.RESAMPLES} resamples of the customers, and of the periods and the customers in each, seed {own.SEED}.", "",
             "| question | customers | p@k | best sellers | difference | 95% over customers | 95% over periods and customers | difference, each customer period alike | "
             "95% over periods and customers | periods ahead |", "|---|---|---|---|---|---|---|---|---|---|"]
    for d in (pages.SHOP, pages.AMAZON):
        weeks = [got[d.name, s][0] for s in d.starts["confirm"]]
        what = "the day's other items" if d.name == pages.SHOP.name else "the next item"
        lines += [line(f"{d.name}, {what}, k {k}", [rows["registered", k] for rows in weeks]) for k in LENGTHS]
        if d.name == pages.SHOP.name:
            lines.append(line(f"{d.name}, the next purchase, k {pages.K}", [rows["next purchase", pages.K] for rows in weeks]))
    lines += ["", f"The places of the answers for the items the bundle knows, k {pages.K}:", "", "| periods | cooc | vector | popular |", "|---|---|---|---|"]
    for d in (pages.SHOP, pages.AMAZON):
        starts = d.starts["confirm"]
        for name, which in ((f"{d.name}, all {len(starts)}", starts), (f"{d.name}, the last, from {starts[-1]:%Y-%m-%d}", starts[-1:])):
            places = sum((got[d.name, s][1] for s in which), Counter())
            lines.append(f"| {name} | " + " | ".join(f"{places[s] / places.total():.1%}" for s in ("cooc", "vector", "popular")) + " |")
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text(), end="")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What was asked of D099's confirming run after its result.")
    p.add_argument("data", type=pathlib.Path)
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    a = p.parse_args()
    main(a.data.resolve(), a.work.resolve(), a.out.resolve())
