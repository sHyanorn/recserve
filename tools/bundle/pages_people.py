"""What an item page tells about one customer, and what the rule against it costs (docs/DECISIONS.md, D415).

usage: pages_people.py attack|rows WORK OUT                     (make bench-pages-people)
       pages_people.py choice|order|confirm|next DATA WORK OUT

attack asks for every purchase in a shop, as somebody does who knows of this one, and counts how many of the K items shown the same customer
bought too. It asks a second time where a part of the customers, this one among them, never ordered: the difference is what the page tells about
them. rows counts in the same shops how many items have a row at all. choice and
confirm count p@10 on pages.py's periods of these names, and order on three weeks of neither for other orders of a row. next asks the shop on confirm's weeks what a customer buys at their next purchase. All with bundles of their own in WORK. WORK is shops.py's and own.py's, and
gets the downloads. OUT must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import multiprocessing
import os
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import own
import pages
import pages_posthoc
import shops
import synth

import numpy as np
import scipy.sparse as sp

K, ROW, DAY = pages.K, build.COOC_TOP, fresh.DAY
POPULAR_DAYS = 30  # of the best sellers of a bundle until D421
PEOPLE = 5  # different customers who bought both items, the least of a pair that is shown
SMALL = 50  # buyers of the asked item, under which the cap "half" may hold
FOLDS = 20  # parts of the customers, each left out once
GROUPS = {"1": (1, 1), "2": (2, 2), "3 to 5": (3, 5), "6 to 20": (6, 20), "21 or more": (21, 1 << 40)}  # by the buyers of the asked item
JUDGED = 10, 20  # those by which the cap is chosen
BEFORE = "0.5.0"
COUNTS = "whole", "near"  # a pair's customers: those who bought both at any time, or within COOC_WINDOW places of each other
CAPS = "others", "half"  # and besides at least PEOPLE who bought the asked item alone, or for an item with fewer than SMALL buyers at most half of them
COUNT, CAP = "whole", "others"  # by the steps choice and attack
# The order of a row: by the pair's customers, or by these in whole PEOPLEs and then the shown item's buyers in all, the most first or the fewest.
ORDERS = "exact", "in fives", "in fives, fewest"
WAYS = {"choice": [(count, cap, "exact") for count in COUNTS for cap in CAPS], "attack": [(COUNT, cap, "exact") for cap in CAPS],
        "order": [(COUNT, CAP, order) for order in ORDERS], "confirm": [(COUNT, CAP, "exact")], "next": [(COUNT, CAP, "exact")]}
TRIAL = pages.dates("2010-05-28", "2010-06-04", "2010-06-18")  # of the step order
SIZES = (230, 300), (1000, 600), (6000, 3000)  # customers and items of a made-up shop; the first has about 2,000 purchases
TAILS = {"long tail": synth.ETUDE["a"], "short tail": .5}  # the exponent of the items' weights; the first is bol.com's
SEEDS = 1, 2, 3
PER_CLUSTER = 25  # items, as in the scale stage's catalogue
CUTS = ("uci", 2000), ("electronics", 2000), ("cosmetics", 2000), ("electronics", 10_000), ("cosmetics", 10_000)  # orders of a shop cut from a public one
YEAR = "Online Retail II, a year"


def named(way):
    return ", ".join(way).removesuffix(", exact")


def first(i, j, people, buyers, order, n):
    """n rows of the at most ROW items j of each i in the order, one of ORDERS, ties to the lower ID, 0-padded."""
    more = {"exact": 0 * j, "in fives": -buyers[j], "in fives, fewest": buyers[j]}[order]
    order = np.lexsort((j, more, -(people if order == "exact" else people // PEOPLE), i))
    i, j, out = i[order], j[order], np.zeros((n, ROW), np.int64)
    place = np.arange(len(i)) - np.searchsorted(i, i)
    out[i[place < ROW], place[place < ROW]] = j[place < ROW]
    return out


def tables(rows, ix, ways):
    """The rows of an item page by 0.5.0's bundle and by each of the ways, by name."""
    seqs, n = build.sequences(rows, ix), len(ix) + 1
    user = np.repeat(np.arange(len(seqs)), np.fromiter(map(len, seqs.values()), np.int64))
    item = np.fromiter((i for s in seqs.values() for i in s), np.int64)
    x = sp.csr_matrix((np.ones(len(item), np.int64), (item, user)), shape=(n, len(seqs)))
    x.sum_duplicates()
    x.data[:] = 1
    buyers, both = np.diff(x.indptr), (x @ x.T).tocsr()
    out = {BEFORE: build.cooc_table(seqs, n)[0]}
    for count in {way[0] for way in ways}:
        if count == "whole":
            whole = both.tocoo()
            i, j, c = whole.row, whole.col, whole.data
        else:
            a, b = fresh.near(user, np.arange(len(user)), build.COOC_WINDOW)
            pair, c = np.unique(np.unique((item[a] * n + item[b]) * len(seqs) + user[a]) // len(seqs), return_counts=True)
            i, j = pair // n, pair % n
        kept = (c >= PEOPLE) & (i != j)
        i, j, c = i[kept], j[kept], c[kept]
        had = np.asarray(both[i, j]).ravel() if len(i) else c
        others = buyers[i] - had >= PEOPLE
        kept = {"others": others, "half": others & ((2 * had <= buyers[i]) | (buyers[i] >= SMALL))}
        out |= {named(way): first(*(x[kept[way[1]]] for x in (i, j, c)), buyers, way[2], n) for way in ways if way[0] == count}
    return out


def best_sellers(rows, ix):
    """Those that fill an answer after the last of rows: of 14 days, then the bundle's list, by customers."""
    state, end = fresh.State(rows, ix), max(t for *_, t in rows) + 1
    return list(dict.fromkeys(state.best_sellers(end, pages.WINDOW * DAY, len(ix)) + state.best_sellers(end, POPULAR_DAYS * DAY, build.POPULAR_TOP)))


def nearest(vecs, norm, item):
    """The items of the source `vector`: of the VECTORS with the highest inner product with item's vector the order by cosine."""
    if not norm[item]:
        return []
    dot = vecs @ vecs[item]
    pool = np.flatnonzero(norm)
    pool = pool[pool != item]
    pool = pool[np.lexsort((pool, -dot[pool]))[: pages.VECTORS]]
    return pool[np.lexsort((pool, -dot[pool] / norm[pool]))].tolist()


def shown(rows, ix, table, vectors):
    """Of every item the K that its page shows, 0-padded, and how many of them, from the first, are not there as best sellers."""
    vecs = build.als_vectors(rows, ix, build.BASELINE_ALS).astype(np.float64) if vectors else None
    norm = None if vecs is None else np.sqrt((vecs * vecs).sum(1))
    best, items, own_places = best_sellers(rows, ix)[: 2 * K + 1], np.zeros((len(ix) + 1, K), np.int64), np.zeros(len(ix) + 1, np.int64)
    for i in range(1, len(ix) + 1):
        row = table[i, :K][table[i, :K] > 0].tolist()
        if vectors and len(row) < K:
            row = list(dict.fromkeys(row + nearest(vecs, norm, i)))[:K]
        own_places[i] = len(row)
        row = list(dict.fromkeys(row + [j for j in best if j != i]))[:K]
        items[i, : len(row)] = row
    return items, own_places


class Asked(NamedTuple):
    """What a bundle's item pages say: the items shown, how many of them are no best sellers, and the whole rows, now and a week before."""
    items: np.ndarray
    places: np.ndarray
    row: np.ndarray
    last: np.ndarray


def figures(page, has, u, i, week):
    """Of the purchases of the items i by the customers u what the pages of i show of them, a column each; week marks the purchases of the last week."""
    mine, places = has[u[:, None], page.items[i]], page.places[i]
    in_row = np.arange(K) < places[:, None]
    row, new = page.row[i], ~among(page.row[i], page.last[i]) & week[:, None]
    return {"hits": mine.sum(1), "first 4": mine[:, :4].sum(1), "row": places, "row hits": (mine & in_row).sum(1), "pages": places > 0,
            "new": (new & (row > 0)).sum(1), "new hits": (new & has[u[:, None], row]).sum(1)}


def among(a, b):
    """Which items of each row of a are in the same row of b."""
    return (a[:, :, None] == b[:, None, :]).any(2)


def pairs_of(has, rng, most=5):
    """At most so many pairs of purchases of each customer, as the customers, the ones and the others."""
    out = [(u, *rng.choice(mine, 2, replace=False)) for u in range(len(has)) for mine in [np.flatnonzero(has[u])] if len(mine) > 1 for _ in range(most)]
    return np.array(out).T


def counted(rows, ways):
    """The sums of the tables over every purchase of a shop's rows, by way, group of the asked item and figure: with everybody's orders, and
    without those of the customer's part of the shop."""
    ix = {i: n + 1 for n, i in enumerate(sorted({i for _, i, _ in rows}))}
    users = {u: n for n, u in enumerate(sorted({u for u, *_ in rows}))}
    rng, week = np.random.default_rng(own.SEED), max(t for *_, t in rows) - 7 * DAY
    fold, has, late = rng.permutation(len(users)) % FOLDS, *(np.zeros((len(users), len(ix) + 1), bool) for _ in range(2))
    for u, i, t in rows:
        has[users[u], ix[i]] = True
        late[users[u], ix[i]] |= t >= week

    def asked(rows):
        now, last = (tables(some, ix, ways) for some in (rows, [r for r in rows if r[2] < week]))
        return {w: Asked(*shown(rows, ix, now[w], w == BEFORE), now[w], last[w]) for w in now}

    (u, i), (v, a, b), buyers = np.nonzero(has), pairs_of(has, rng), has.sum(0)
    # For each purchase an item that the customer did not buy, which nobody named.
    other = np.array([rng.choice(np.flatnonzero(~has[c, 1:])) + 1 for c in u])
    groups = {g: (lo <= buyers[i]) & (buyers[i] <= hi) for g, (lo, hi) in {**GROUPS, "judged": JUDGED}.items()}
    sums, everybody = defaultdict(Counter), asked(rows)
    for f in range(FOLDS):
        for kind, by in (("with", everybody), ("without", asked([r for r in rows if fold[users[r[0]]] != f]))):
            for w, page in by.items():
                at = fold[u] == f
                got = figures(page, has, u[at], i[at], late[u[at], i[at]])
                for g, of in groups.items():
                    sums[w, g].update({f"{kind} {k}": int(x[of[at]].sum()) for k, x in got.items()})
                at = fold[v] == f
                both = among(page.row[a[at]], page.row[b[at]]) & (page.row[a[at]] > 0)
                sums[w, "two"].update({f"{kind} row": int(both.sum()), f"{kind} row hits": int((both & has[v[at][:, None], page.row[a[at]]]).sum()),
                                       f"{kind} pages": int(both.any(1).sum())})
    for w, page in everybody.items():
        for g, of in groups.items():
            sums[w, g].update(asks=int(of.sum()), late=int((of & late[u, i]).sum()), unnamed=int(has[u[:, None], page.items[other]][of].sum()))
        sums[w, "two"]["asks"] = len(v)
    return {k: dict(x) for k, x in sums.items()}


def made_up(customers, items, tail, seed):
    """The purchases of a made-up shop by synth.py's generator, each customer's at times of their own."""
    synth.CLUSTERS, synth.ETUDE = items // PER_CLUSTER, synth.ETUDE | {"a": TAILS[tail]}
    c = synth.Catalogue(items, seed, 1, customers)
    return [(f"u{u}", f"{i:05d}", int(t)) for u, i, t in zip(c.user, c.item, c.ts)]


def year(work):
    """pages.py's shop, in ms."""
    return [(u, i, pages.ms(t)) for u, i, t in own.clean(own.sheet(work / "uci", "Year 2009-2010"))[0]]


def cut(rows, orders, seed, until=None):
    """The rows of customers drawn one after another until they have so many orders, those before until alone if it is given."""
    moments = defaultdict(set)
    for u, _, t in rows:
        if until is None or t < until:
            moments[u].add(t)
    users = np.random.default_rng([orders, seed, own.SEED]).permutation(sorted(moments)).tolist()
    mine = set(users[: int(np.searchsorted(np.cumsum([len(moments[u]) for u in users]), orders)) + 1])
    return [r for r in rows if r[0] in mine]


def public(work, name, orders, seed):
    return cut(shops.lines(work, name, 1 << 62), orders, seed)


def shop(args):
    """A shop's name and its figures."""
    ways, name, make, *of = args
    return name, counted(make(*of), ways)


def rate(x, a, b):
    return f"{x[a] / x[b]:.2f}" if x[b] else ""


# The lines under a shop's first table: what, the group or all of them, and whose sum over whose.
MORE = [("shown for an item that nobody named, of 10, bought by the customer", None, "unnamed", "asks"),
        *((f"of the first 4 shown, {kind}", None, f"{kind} first 4", "asks") for kind in ("with", "without")),
        ("places that are no best sellers, of 10", None, "with row", "asks"),
        ("pages with such a place", None, "with pages", "asks"),
        *((f"such places bought by the customer, 10 to 20 buyers, {kind}", "judged", f"{kind} row hits", f"{kind} row") for kind in ("with", "without")),
        *((f"items in the rows of two purchases, {kind}", "two", f"{kind} row", "asks") for kind in ("with", "without")),
        *((f"these bought by the customer, {kind}", "two", f"{kind} row hits", f"{kind} row") for kind in ("with", "without")),
        *((f"items new in the row of a purchase of the last week, {kind}", None, f"{kind} new", "late") for kind in ("with", "without")),
        *((f"these bought by the customer, {kind}", None, f"{kind} new hits", f"{kind} new") for kind in ("with", "without"))]


def every_shop(work):
    """The shops of attack and rows: a name, which their seeds share, and how to make it; those made up and those of public orders."""
    for name in dict(CUTS):
        shops.lines(work, name, 0)  # which keeps its lines beside the download, before many processes want them
    made = [(f"made up, {c:,} customers, {i:,} items, {tail}", made_up, c, i, tail, seed) for c, i in SIZES for tail in TAILS for seed in SEEDS]
    return made, [(f"{name}, {n:,} orders", public, work, name, n, seed) for name, n in CUTS for seed in SEEDS] + [(YEAR, year, work)]


def with_row(args):
    """A shop's name, how many items it sold and how many purchases that were, each customer's of an item once, and of both those with a row."""
    name, make, *of = args
    rows = make(*of)
    ix = {i: n + 1 for n, i in enumerate(sorted({i for _, i, _ in rows}))}
    has = build.similar_table(rows, ix)[:, 0] > 0
    return name, np.array([len(ix), has.sum(), len({r[:2] for r in rows}), sum(has[ix[i]] for _, i in {r[:2] for r in rows})])


def rows_of(work, out, jobs):
    sums = defaultdict(lambda: np.zeros(4, np.int64))
    made, orders = every_shop(work)
    with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("fork")) as ex:
        for name, got in ex.map(with_row, made + orders):
            sums[name] += got
    lines = ["# How many items have a row of their own", "", f"`pages_people.py rows`: of the items that a shop sold, those of which `similar.npy` has a row (D415), so that their page shows more than "
             f"best sellers. Weighed by purchases, each customer's of an item once, it stands for the views of the pages. A shop is the sum of {len(SEEDS)} seeds, but for the year.", "",
             "| shop | items sold | with a row | of the purchases, on such an item |", "|---|---:|---:|---:|"]
    out.write_text("\n".join(lines + [f"| {name[0].upper() + name[1:]} | {a:,} | {b / a:.1%} | {d / c:.1%} |" for name, (a, b, c, d) in sums.items()]) + "\n")


def attack(work, out, jobs):
    made, orders = every_shop(work)
    sums = defaultdict(lambda: defaultdict(Counter))
    with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("fork")) as ex:
        for name, got in ex.map(shop, [(WAYS["attack"], *t) for t in orders[::-1] + made[::-1]]):  # the longest first
            for k, x in got.items():
                sums[name][k].update(x)
    ways, names = [BEFORE, *map(named, WAYS["attack"])], list(dict.fromkeys(t[0] for t in made + orders))
    lines = ["# What an item page tells about one customer", "",
             f"`pages_people.py attack`, by D415. Asked is for each item of each customer, as by somebody who knows of this purchase, and counted is how many of the {K} items shown "
             f"the customer bought too: with everybody's orders, without those of a {FOLDS}th of the customers, this one among them, and the difference. `{ways[1]}` and `{ways[2]}` are the "
             f"rule with its two caps. A shop is the sum of {len(SEEDS)} seeds, but for the year.", ""]
    for name in names:
        got = sums[name]
        lines += [f"## {name[0].upper() + name[1:]}", "", "| buyers of the item | purchases |" + "".join(f" {w}, with | without | difference |" for w in ways),
                  "|---|" + "---:|" * (1 + 3 * len(ways))]
        for g in GROUPS:
            if n := got[BEFORE, g]["asks"]:
                lines.append(f"| {g} | {n:,} |" + "".join(f" {a / n:.2f} | {b / n:.2f} | {(a - b) / n:+.2f} |" for w in ways for a, b in [(got[w, g]["with hits"], got[w, g]["without hits"])]))
        every = {w: sum((got[w, g] for g in GROUPS), Counter()) for w in ways}
        lines += ["", "| |" + "".join(f" {w} |" for w in ways), "|---|" + "---:|" * len(ways)]
        lines += [f"| {what} |" + "".join(f" {rate(got[w, g] if g else every[w], a, b)} |" for w in ways) for what, g, a, b in MORE] + [""]
    lines += ["## The cap", "", f"The share of the places that are no best sellers which a buyer of the asked item had bought, for items with {JUDGED[0]} to {JUDGED[1]} buyers, "
              "as the mean of the shops where both caps leave 100 such places:", ""]
    for kind, some in (("made up", names[: len(SIZES) * len(TAILS)]), ("public orders", names[len(SIZES) * len(TAILS) :])):
        some = [n for n in some if min(sums[n][w, "judged"]["with row"] for w in ways[1:]) >= 100]
        lines.append(f"- {kind}, {len(some)} shops: " + ", ".join(f"{w} {np.mean([sums[n][w, 'judged']['with row hits'] / sums[n][w, 'judged']['with row'] for n in some] or 0):.3f}" for w in ways[1:]))
    out.write_text("\n".join(lines) + "\n")


SMALL_SHOP = pages.SHOP._replace(name="Online Retail II, cut to 2,000 orders")


def period(args):
    """Of a period of pages.py each customer with an ask and the mean hits of the best sellers and of each way's items, and by way where the items
    come from, how many pages have one that is no best seller, and how many there are."""
    data, start, work, step = args
    events, end = pages.EVENTS[data.name], start + data.days * pages.DAY
    if data.name == SMALL_SHOP.name:  # a shop for each week, with 2,000 orders before it
        mine = {u for u, *_ in cut([(u, i, pages.ms(t)) for u, i, t in events], 2000, start.toordinal(), pages.ms(start))}
        events = [e for e in events if e[0] in mine]
    work = pages.place(work, data, start, pages.WINDOW) if data.name != SMALL_SHOP.name else work / f"small-{start:%Y-%m-%d}"
    version = own.build(work, events, start)
    lists = pages.Lists(work / "bundle" / version, [(u, i, pages.ms(t)) for u, i, t in events if t < end], today=True)
    table = tables([r for s in ("train", "valid", "test") for r in fresh.read_split(work, "Shop", s)], lists.ix, WAYS[step])
    hits, places = [], defaultdict(Counter)
    for u, evs in sorted(pages.by_customer(events).items()):
        if (a := data.asks(evs, start, end)) is None:
            continue
        (t, items), sums = a, defaultdict(float)
        if step == "order":  # the pages that have a row alone, which the order leaves as they are
            items = [(i, others) for i, others in items if i in lists.ix and table[named(WAYS[step][0])][lists.ix[i], 0]]
        for i, others in items:
            got = lists.lists(i, pages.ms(t))
            shown, item = {pages.BEST: got[pages.BEST]}, lists.ix.get(i)
            if item:
                from_ = pages_posthoc.sources(lists, i, pages.ms(t))
                shown[BEFORE] = got["table"]
                places[BEFORE].update(own=from_["cooc"] + from_["vector"], best=from_["popular"], pages=from_["popular"] < K, asked=1)
                best = [j for j in lists.fill(pages.ms(t)).tolist() if j != item]
                for w in map(named, WAYS[step]):
                    row = [j for j in table[w][item, :K].tolist() if j]
                    ids = list(dict.fromkeys(row + best))[:K]
                    shown[w] = [lists.raw[j] for j in ids]
                    places[w].update(own=len(row), best=len(ids) - len(row), pages=len(row) > 0, asked=1)
            for w, ids in shown.items():
                sums[w] += len(others & set(ids)) / len(items)
        if items:
            hits.append((u, dict(sums)))
    return hits, dict(places)


def use(data, work, out, step, jobs):
    pages.EVENTS[pages.SHOP.name] = pages.EVENTS[SMALL_SHOP.name] = own.clean(own.sheet(work / "uci", "Year 2009-2010"))[0]
    pages.EVENTS[pages.AMAZON.name] = pages.amazon(data, pages.AMAZON.name)
    (at := work / "people" / step).mkdir(parents=True)
    sets = {"order": (pages.SHOP, SMALL_SHOP), "next": (pages.SHOP._replace(asks=pages.after),)}.get(step, (pages.SHOP, pages.AMAZON, SMALL_SHOP))
    names = (pages.BEST, BEFORE, *map(named, WAYS[step]))
    todo = [(d, start, at, step) for d in sets for start in (TRIAL if step == "order" else d.starts["confirm" if step == "next" else step])]
    with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("fork")) as ex:
        got = list(ex.map(period, todo))
    lines = [f"# The item page under the rule: {step}", "", f"`pages_people.py {step}`, by D415, on {'three weeks tried before, and their pages that have a row alone' if step == 'order' else 'the periods of D099, whose result was known: post hoc'}. "
             f"95% intervals over {own.RESAMPLES:,} resamples of the customers, seed {own.SEED}.", ""]
    over = {}
    for d in sets:
        mine = [x for x, t in zip(got, todo) if t[0] is d]
        rows = [(u, {n: h.get(n, 0) for n in names}) for hits, _ in mine for u, h in hits]
        best, before = (pages.compared(rows, names, base)[1] for base in (pages.BEST, BEFORE))
        over[d.name] = {n: best[n][0] / best[pages.BEST][0] for n in names}
        lines += [f"## {d.name}", "", f"{len({u for u, _ in rows}):,} customers in {len(mine)} periods.", "",
                  f"| page | p@10 | less {BEFORE}'s | 95% | less the best sellers' | 95% | places that are no best sellers | pages with one |", "|---|---:|---:|---|---:|---|---:|---:|"]
        for n in names:
            less = [" | " if n == base else "{:+.4f} | {:+.4f} to {:+.4f}".format(*f[n][1:]) for f, base in ((before, BEFORE), (best, pages.BEST))]
            p = sum((p[n] for _, p in mine if n in p), Counter())
            lines.append(f"| {n} | {best[n][0]:.4f} | {less[0]} | {less[1]} | " + (f"{p['own'] / (p['own'] + p['best']):.1%} | {p['pages'] / p['asked']:.1%} |" if p else " | |"))
        lines.append("")
    if step == "choice":
        mean = {c: np.sqrt(np.prod([over[d.name][f"{c}, others"] for d in (pages.SHOP, pages.AMAZON)])) for c in COUNTS}
        lines += [f"Geometric mean over the first two of p@10 over the best sellers', cap `others`: " + ", ".join(f"{c} {x:.3f}" for c, x in mean.items())
                  + f". Chosen: {'whole' if mean['whole'] >= pages.NEAR * mean['near'] else 'near'}.", ""]
    out.write_text("\n".join(lines))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What an item page tells about one customer, and what the rule against it costs.")
    steps = p.add_subparsers(dest="step", required=True)
    alone = {"attack": attack, "rows": rows_of}  # which need no DATA
    for step in (*alone, "choice", "order", "confirm", "next"):
        a = steps.add_parser(step)
        for name in ("work", "out") if step in alone else ("data", "work", "out"):
            a.add_argument(name, type=lambda x: pathlib.Path(x).resolve())
        a.add_argument("--jobs", type=int, default=os.cpu_count())
    a = p.parse_args()
    if a.out.exists():
        sys.exit(f"{a.out} exists")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.step in alone:
        alone[a.step](a.work, a.out, a.jobs)
    else:
        use(a.data, a.work, a.out, a.step, a.jobs)
    print(a.out.read_text(), end="")
