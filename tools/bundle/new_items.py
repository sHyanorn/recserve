"""What a place of an answer costs when it goes to an item nobody has bought
yet (D114), explored on months of UCI Online Retail II. No gateway runs: a
plain item-to-item neighbour list stands for its answers.

usage: new_items.py WORK OUT --months YYYY-MM...    (make bench-new-items)

It downloads the data into WORK, as own.py does. At the start of each week of
a month, each customer with a purchase in the week and one in the 365 days
before it gets ten items they do not have: those nearest to theirs by the
cosine of their buyers, then the best sellers of 14 days. The new items are
those whose first sale of all the data is still to come and lies in the month,
which no shop can know, so the figures flatter them. The last one or two of the
ten places then go to new items: those whose descriptions are nearest to the
customer's own items', those whose nearest known items by description score best
for the customer, or any of them, by the mean over all. It writes the table to
OUT, which must not exist.
"""

import argparse
import datetime
import pathlib

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer

import own
from pages import ms

DAY = 86_400_000
K, NEAREST, OWN = 10, 10, 3  # places, the known items nearest to a new one, and the customer's items it is compared with
CHOICES = ("text", "its neighbours by text", "chance")


def month(t, u, i, text, first, size, start, end):
    """The requests, the hits at each place, those of 1 and 2 places given to new items by each choice, the new items at
    each week's start, and of the week's purchases new to their customer all and those of new items."""
    def matrix(rows):
        return sp.csr_matrix((np.ones(rows.sum()), (u[rows], i[rows])), shape=size).sign()
    asked, places, news = 0, np.zeros(K), []
    given, bought = {c: np.zeros(2) for c in CHOICES}, np.zeros(2)
    for week in range(start, end - 7 * DAY + 1, 7 * DAY):
        had = matrix((week - 365 * DAY <= t) & (t < week))
        buys = matrix((week <= t) & (t < week + 7 * DAY))
        who = np.flatnonzero((had.getnnz(1) > 0) & (buys.getnnz(1) > 0))
        new = np.flatnonzero((week <= first) & (first < end))
        norm = sp.diags(1 / np.sqrt(np.maximum(had.getnnz(0), 1)))
        near = (norm @ (had.T @ had) @ norm).tolil()
        near.setdiag(0)
        known = (had[who] @ near.tocsr()).toarray()
        sold = matrix((week - 14 * DAY <= t) & (t < week)).sum(0)
        score = known + 1e-6 * np.asarray(sold)
        score[had[who].toarray() > 0] = -1
        score[:, new] = -1
        hit = (buys[who].toarray() > 0) & (had[who].toarray() == 0)
        places += np.take_along_axis(hit, np.argsort(-score, 1, kind="stable")[:, :K], 1).sum(0)
        like = (text[new] @ text.T).toarray()
        like[:, first >= week] = 0
        closest = np.argsort(-like, 1, kind="stable")[:, :NEAREST]
        by = {"text": np.stack([np.sort(like[:, had[c].indices], 1)[:, -OWN:].mean(1) for c in who]),
              "its neighbours by text": np.stack([known[:, closest[n]] @ like[n, closest[n]] for n in range(len(new))], 1)}
        for c, score in by.items():
            right = np.take_along_axis(hit[:, new], np.argsort(-score, 1, kind="stable")[:, :2], 1)
            given[c] += right[:, 0].sum(), right.sum()
        given["chance"] += hit[:, new].mean(1).sum() * np.array([1, 2])
        asked += len(who)
        news.append(len(new))
        bought += hit.sum(), hit[:, new].sum()
    return asked, places, given, news, bought


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--months", nargs="+", required=True)
    a = p.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    rows = [r for name in ("Year 2009-2010", "Year 2010-2011") for r in own.sheet(a.work, name)]
    events = sorted({(ms(when), user, item) for user, item, when in own.clean(rows)[0]})
    items = sorted({item for _, _, item in events})
    number = {item: n for n, item in enumerate(items)}
    customers = {user: n for n, user in enumerate(sorted({user for _, user, _ in events}))}
    named = {}
    for _, code, description, *_ in rows:
        if description:
            named.setdefault(str(code), str(description).lower())
    text = TfidfVectorizer(sublinear_tf=True).fit_transform(named.get(item, "") for item in items)
    t, u, i = (np.array(c) for c in zip(*((ts, customers[user], number[item]) for ts, user, item in events)))
    first = np.full(len(items), t[-1] + 1)
    np.minimum.at(first, i, t)
    lines = ["| Month | Requests | New items, each week | Of the purchases new to their customer | Hits of ten places | At the last place "
             "| " + " | ".join(f"By {c}" for c in CHOICES) + " | Hits lost, 1 place by text | 2 places by text |", "|---" * (8 + len(CHOICES)) + "|"]
    for name in a.months:
        start = datetime.datetime.strptime(name, "%Y-%m")
        end = (start + datetime.timedelta(days=31)).replace(day=1)
        asked, places, given, news, bought = month(t, u, i, text, first, (len(customers), len(items)), ms(start), ms(end))
        lost = [(places[-n:].sum() - given["text"][n - 1]) / places.sum() for n in (1, 2)]
        lines.append(f"| {name} | {asked} | {', '.join(map(str, news))} | {bought[1] / bought[0]:.1%} | {places.sum() / asked:.3f} a request | "
                     f"{places[-1] / asked:.2%} | " + " | ".join(f"{given[c][0] / asked:.2%}" for c in CHOICES) + f" | {lost[0]:.1%} | {lost[1]:.1%} |")
    with open(a.out, "x") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
