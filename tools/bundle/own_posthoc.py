"""What was asked of D093's run once its result was known, so post hoc: how
5 own places and 5 best sellers do, how customers with few earlier orders
do, and the figures over every customer with a history.

usage: own_posthoc.py WORK OUT --sheet NAME --weeks DATE...    (make bench-own-posthoc)

It reads the answers that own.py left in WORK, starts no gateway and builds
nothing, and writes OUT, which must not exist.
"""

import json
import sys
from collections import Counter, defaultdict

import numpy as np

import own

WINDOW = 14 * own.DAY  # of the best sellers, the bundles' stream window


def best_sellers(events, start):
    """The items with events in the WINDOW before start, those with the most
    first, ties by item; a row that repeats another is one event."""
    n = Counter(i for _, i, t in set(events) if start - WINDOW <= t < start)
    return sorted(n, key=lambda i: (-n[i], i))


def week(work, events, start):
    """For each customer with a purchase in the week and an event before it,
    the customer, the number of earlier orders, counted by their times, and
    the hits with no own place, with 5, and with the 5 filled up by the best
    sellers that the customer has not bought; and the number of customers
    with an event before the week."""
    before, orders, bought = defaultdict(set), defaultdict(set), defaultdict(set)
    for u, i, t in events:
        if t < start:
            before[u].add(i)
            orders[u].add(t)
        elif t < start + 7 * own.DAY:
            bought[u].add(i)
    best = best_sellers(events, start)
    with open(work / "answers.json") as f:
        got = {(u, places): items for u, places, items in json.load(f)}
    rows = []
    for u in sorted(before.keys() & bought.keys()):
        zero, five = ({it["id"] for it in got[u, places]} for places in (0, 5))
        mine = {it["id"] for it in got[u, 5] if it.get("own")}
        mixed = mine | set([i for i in best if i not in before[u]][:own.K - len(mine)])
        rows.append((u, len(orders[u]), [len(hits & bought[u]) for hits in (zero, five, mixed)]))
    return rows, len(before)


def resampled(rows):
    """The number of rows and the sums of their hits, and the same for each
    of own.RESAMPLES resamples of the customers, each with all their rows."""
    users = {u: n for n, u in enumerate(sorted({r[0] for r in rows}))}
    per_user = np.zeros((len(users), 4))
    for u, _, hits in rows:
        per_user[users[u]] += [1, *hits]
    rng = np.random.default_rng(own.SEED)
    return per_user.sum(0), np.array([per_user[rng.integers(0, len(users), len(users))].sum(0) for _ in range(own.RESAMPLES)])


def main(work, out, name, starts):
    if out.exists():
        sys.exit(f"{out} exists")
    events, _ = own.clean(own.sheet(work, name))
    rows, known = [], 0
    for start in starts:
        r, n = week(work / f"{start:%Y-%m-%d}", events, start)
        rows += r
        known += n
    (n, zero, five, mixed), drawn = resampled(rows)
    gap = (drawn[:, 2] - drawn[:, 3]) / drawn[:, 0] / own.K
    lines = ["# own, asked after the result was known", "",
             f"Post hoc, on the answers of `result.md`: {len(rows)} customer weeks. 95% intervals over {own.RESAMPLES} resamples of the customers, seed {own.SEED}.", "",
             f"- p@10 with 5 own places and the pipeline's items: {five / n / own.K:.4f}; with 5 own places and the best sellers of the last "
             f"{WINDOW.days} days that the customer has not bought: {mixed / n / own.K:.4f}; the difference {(five - mixed) / n / own.K:.4f}, "
             + "{:.4f} to {:.4f}".format(*np.percentile(gap, [2.5, 97.5]))]
    for most, which in ((1, "one earlier order"), (3, "one to three earlier orders")):
        few = [r for r in rows if r[1] <= most]
        total, drawn = resampled(few)
        lines.append(f"- p@10 at 5 of 10 over that at 0, customers with {which}, {len(few)} customer weeks: {total[2] / total[1]:.2f}, "
                     + "{:.2f} to {:.2f}".format(*np.percentile(drawn[:, 2] / drawn[:, 1], [2.5, 97.5])))
    lines.append(f"- over the {known} customer weeks with a history, a purchase in the week or not: p@10 {zero / known / own.K:.4f} at 0 and {five / known / own.K:.4f} at 5 of 10")
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text(), end="")


if __name__ == "__main__":
    a = own.arguments("What was asked of D093's run after its result.")
    main(a.work.resolve(), a.out.resolve(), a.sheet, a.weeks)
