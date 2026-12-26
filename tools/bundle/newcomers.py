"""How long the best sellers of a customer without an order reach back in a
small shop (docs/DECISIONS.md, D297 to D299).

usage: newcomers.py sizes|count WORK [--jobs N]
       newcomers.py choose|confirm WORK OUT
       newcomers.py mended|full WORK OUT [--jobs N]

WORK is that of own_auto.py, whose lines has run. A small shop is made in two
ways: of a part of the customers of a shop that was read, as small_shops.py and
candidate.py draw them, or of all the customers of `electronics` or `cosmetics`
and the items of one brand or one category. sizes says how many of the second
kind there are, and nothing of what a list finds. count asks each shop that the
split takes for its new customers of the 28 days from its first build, each at
their first moment, and keeps the right items of ten by each list and what a
rule can read: the orders of the window and the customers of its tenth item. The
bundle is built anew every seven days, so that its list is up to a week old. The
shops and the customers who are asked are in two halves. choose takes a way and
a border on the first by D297's rule, and confirm holds them on the second,
which it opens only after choose has written OUT. mended asks D289's shops with
and without the new customers that they lacked. full says what the rule does at
the whole shops. None of what WORK holds enters the repository. OUT must not
exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import own_auto as oa
import partners as p
import short_histories as sh
import small_column as sc
import small_shops as ss
import split
import together

import numpy as np

DAY = fresh.DAY
WEEK, NEVER = 7 * DAY, p.SPAN  # how often the bundle is built, and once for all 28 days
DAYS = (14, 28, 56)  # of the live windows
LISTS = (*(f"{d} days" for d in DAYS), "bundle")  # each with the other behind it: the bundle's 30 days behind the live ones, and the 14 live days behind the bundle's
WHO = {"new": "without an order", "one": "with one order"}  # who is asked
MADE = ("brand", "category")
SOURCES = {"electronics": 6, "cosmetics": 2}  # whose files name them, and how many periods each has


# The shops


class Shop(NamedTuple):
    """The order lines of a small shop until the end of the period from T, in time order, and who is asked: by WHO (customer, moment, what they had bought, what they buy then)."""

    T: int
    rows: list
    asked: dict
    come: set = frozenset()  # its customers whose first order lies in the period, where the shop is drawn


def asked_of(rows, T, here=lambda u: True, most=oa.JUDGES):
    """Of the customers of rows, in time order, that here takes, those whose first moment lies in the period from T, and those whose second does, who had bought at one moment before: up to most of either half, by a draw of their own."""
    moments = defaultdict(dict)
    for u, i, t in rows:
        if t < T + p.SPAN:
            moments[u].setdefault(t, set()).add(i)
    out = {w: [] for w in WHO}
    for u in sorted(moments):
        when = sorted(moments[u])
        later = [t for t in when if t >= T]
        if later and len(when) - len(later) < 2 and here(u):
            had = moments[u][when[0]] if when[0] < T else set()
            out["one" if had else "new"].append((u, later[0], had, moments[u][later[0]]))
    for w, some in out.items():
        some = [some[k] for k in np.random.default_rng((T // DAY, 18)).permutation(len(some))]
        out[w] = sorted((x for half in (0, 1) for x in [x for x in some if half_of(x[0]) == half][:most]), key=lambda x: x[1])
    return out


def half_of(name):
    """The half that a customer is asked in."""
    return hashlib.sha256(name.encode()).digest()[0] % 2


def drawn(name, n, k, work):
    """The small shop k of n customers that small_shops.shop_of draws, which goes on getting new customers in the period as the shop does that it is drawn from, by the share of customers that it was given. Asked are those who are not its own."""
    if (shop := ss.shop_of(name, n, k, work, ss.case_kept)) is None:
        return None
    c, T, export, _ = shop
    mine, first = {u for u, *_ in export}, {}
    for u, _, t in c.rows:
        first.setdefault(u, t)
    before, later = sum(t < T for t in first.values()), sorted(u for u, t in first.items() if T <= t < T + p.SPAN)
    come = {u for u, x in zip(later, np.random.default_rng((n, k, 18)).random(len(later))) if x < n / before}
    mine |= come
    return Shop(T, [r for r in c.rows if r[0] in mine and r[2] < T + p.SPAN], asked_of(c.rows, T, lambda u: u not in mine), come)


def made_of(name, work):
    """{what: {item: its brand or category}} by the lines before the validation cut, most of which name it so."""
    path = work / name / "made.json"
    if not path.exists():
        shops, _ = sh.load(HERE)
        shop, seen = shops.SHOPS[name], {what: defaultdict(Counter) for what in MADE}
        with zipfile.ZipFile(work / name / shop.file) as z:
            for file in z.namelist():
                with z.open(file) as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, "utf-8")):
                        if row.get("event_type", "purchase") == "purchase" and row["user_id"] and not row["event_time"].startswith("1970") and shops.ms(row["event_time"].removesuffix(" UTC")) < shops.ms(shop.valid):
                            for what, column in (("brand", "brand"), ("category", "category_id")):
                                if row[column]:
                                    seen[what][row["product_id"]][row[column]] += 1
        last = shops.ms(p.ba.SHOPS[name][1]) + p.SPAN
        code = shops.codes([r for r in sh.lines(shops, work, name) if r[2] < last], 1)  # the IDs that a case has
        path.with_suffix(".new").write_text(json.dumps({what: {code[i]: max(sorted(x), key=x.get) for i, x in some.items() if i in code} for what, some in seen.items()}))
        path.with_suffix(".new").rename(path)
    return json.loads(path.read_text())


def cuts(name, what, at, work):
    """The small shops of all customers and of one brand or category each, at the start at: {its name: the shop}. Asked are its own new customers."""
    c, of = ss.case_kept(name, work), made_of(name, work)[what]
    T, by = c.starts[at], defaultdict(list)
    for r in c.rows:
        if r[2] < T + p.SPAN and (its := of.get(r[1])):
            by[its].append(r)
    return {its: Shop(T, rows, asked_of(rows, T)) for its, rows in sorted(by.items())}


def let_in(export):
    """Whether split.py takes the shop: GOLDEN_CASES customers come back, and as many of them leave RANKED items to rank."""
    times = sorted(t for *_, t in export)
    if len(set(times)) < 3:
        return False
    first, second = split.cuts(times)
    since = times[second - 1] - split.RETENTION_DAYS * DAY
    back, has = {u for u, _, t in export if t >= times[second]} & {u for u, _, t in export if since < t <= times[first - 1]}, defaultdict(set)
    for u, i, t in export:
        if t > since and u in back:
            has[u].add(i)
    items = len({i for _, i, _ in export})
    return len(back) >= split.GOLDEN_CASES and sum(items - len(x) >= split.RANKED for x in has.values()) >= split.GOLDEN_CASES


# What a list finds


class Window:
    """How many customers bought each of n items in the days before a moment that only moves on."""

    def __init__(self, events, n, days):
        self.events, self.w, self.lo, self.hi = events, days * DAY, 0, 0
        self.customers, self.bought = np.zeros(n + 1, np.int64), Counter()

    def at(self, ts):
        while self.hi < len(self.events) and self.events[self.hi][2] < ts:
            u, i, _ = self.events[self.hi]
            self.bought[u, i] += 1
            self.customers[i] += self.bought[u, i] == 1
            self.hi += 1
        while self.lo < self.hi and self.events[self.lo][2] < ts - self.w:
            u, i, _ = self.events[self.lo]
            self.bought[u, i] -= 1
            self.customers[i] -= self.bought[u, i] == 0
            self.lo += 1
        return self.customers


def best(customers, n, but=()):
    """The at most n items that most customers bought, ties to the lower ID, without those of but."""
    key = customers * len(customers) - np.arange(len(customers))
    key[list(but)] = 0
    at = np.argpartition(-key, n)[:n] if n < len(key) else np.arange(len(key))
    return [i for i in at[np.argsort(-key[at])].tolist() if key[i] > 0]


def count(rows, asked, T, every=WEEK, days=DAYS):
    """For asked in time order, (_, moment, had, bought) each, with a bundle made at T and again after every: the right items of ten by the list of each of days and by the bundle's, the orders of the first two of days, and how many customers bought the tenth item of each. The gateway knows the items that the newest bundle knows."""
    right, orders, tenth = [], [], []
    for at in range(T, T + p.SPAN, every):
        ix = {i: n for n, i in enumerate(sorted({i for _, i, t in rows if t < at}), 1)}
        events = [(u, ix[i], t) for u, i, t in rows if i in ix and at - max(days) * DAY <= t < at + every]
        moments = np.sort([t for _, t in {(u, t) for u, _, t in events}])
        windows, popular = [Window(events, len(ix), d) for d in days], best(Window(events, len(ix), build.POPULAR_DAYS).at(at), build.POPULAR_TOP)
        for _, ts, had, bought in asked:
            if at <= ts < at + every:
                now, out = [w.at(ts) for w in windows], {ix[i] for i in had if i in ix}
                live, bundled, good = [best(x, sh.K, out) for x in now], [i for i in popular if i not in out], {ix.get(i, -1) for i in bought - had}
                right.append([len(good.intersection(list(dict.fromkeys(some))[: sh.K])) for some in (*(x + bundled for x in live), bundled + live[0])])
                orders.append([np.searchsorted(moments, ts) - np.searchsorted(moments, ts - d * DAY) for d in days[:2]])
                tenth.append([tenth_of(x) for x in now[:2]])
    return {k: np.array(x, np.int64).reshape(-1, n) for k, x, n in (("right", right, len(days) + 1), ("orders", orders, 2), ("tenth", tenth, 2))}


def tenth_of(customers):
    """How many customers bought the tenth of the best sellers, 0 if fewer than ten items sold."""
    return int(np.partition(customers, -sh.K)[-sh.K]) if len(customers) > sh.K else 0


def at_start(shop):
    """The orders of the 14 days before the first build and the customers of their tenth item."""
    ix = {i: n for n, i in enumerate(sorted({i for _, i, t in shop.rows if t < shop.T}), 1)}
    events = [(u, ix[i], t) for u, i, t in shop.rows if shop.T - DAYS[0] * DAY <= t < shop.T]
    return len({(u, t) for u, _, t in events}), tenth_of(Window(events, len(ix), DAYS[0]).at(shop.T))


def keep(out, shop):
    """Writes what the shop's requests find, with a bundle a week and with one alone, or that the split refuses it."""
    taken, save = let_in([r for r in shop.rows if r[2] < shop.T]), {}
    if taken:
        for w, asked in shop.asked.items():
            save[f"{w}/half"] = np.array([half_of(u) for u, *_ in asked], np.int64)
            for how, every in (("week", WEEK), ("never", NEVER)):
                save |= {f"{w}/{how}/{k}": x for k, x in count(shop.rows, asked, shop.T, every).items()}
        save["fortnight"], save["few"] = at_start(shop)
    together.save(out, let_in=taken, **save)


def path_of(work, kind, source, name):
    return work / "newcomers" / kind / source / f"{name}.npz"


def counted(a):
    kind, name, *some, work = a
    began = time.time()
    if kind == "customers":
        n, k = some
        out = path_of(work, kind, name, f"{n}-{k}")
        if not out.exists() and (shop := drawn(name, n, k, work)):
            keep(out, shop)
    else:
        what, at = some
        for its, shop in cuts(name, what, at, work).items():
            out = path_of(work, kind, name, f"{what}-{its}-{at}")
            if not out.exists():
                keep(out, shop)
    print(*a[:-1], f"{time.time() - began:.0f} s", flush=True)


def sizes(a):
    """How many shops of one brand or category the split takes at a start, by the orders of 14 days, and how many new customers they are asked for."""
    name, what, at, work = a
    found = defaultdict(list)
    for its, shop in cuts(name, what, at, work).items():
        if let_in([r for r in shop.rows if r[2] < shop.T]):
            found[group_of(at_start(shop)[0])].append(len(shop.asked["new"]))
    return name, what, at, {lo: (len(x), sum(x)) for lo, x in sorted(found.items())}


def group_of(orders):
    return max(lo for lo in sc.FORTNIGHT if lo <= orders)


# The rule


class Way(NamedTuple):
    """Where what is read of the live 14 days is under least, another list stands in place of theirs."""

    list: str  # "bundle", "28 days", or "grows": 28 days, or 56 where 28 are under least too
    by: str  # "tenth" or "orders"
    least: int

    def right(self, x):
        few, still = (x[self.by] < self.least).T
        r = x["right"]
        other = {"bundle": r[:, 3], "28 days": r[:, 1], "grows": np.where(still, r[:, 2], r[:, 1])}[self.list]
        return np.where(few, other, r[:, 0])


LEAST = {"tenth": (5, 10, 20, 40), "orders": (250, 500, 1000, 2500)}
FORMS = [(list_, by) for list_ in ("bundle", "28 days", "grows") for by in LEAST]  # by the code they take, the least first
WAYS = [Way(*form, least) for form in FORMS for least in LEAST[form[1]]]
SAME = .01  # of the mean gain, within which the way with less code is taken
LOSS = .005  # from which on a loss counts
KINDS = {"customers": "a part of the customers", "items": "a brand or a category"}


class Asked(NamedTuple):
    """A small shop's requests of one half."""

    source: str
    group: int  # by its orders in 14 days
    unit: str  # what a draw takes or leaves: the periods of one brand together
    fortnight: int
    few: int
    who: dict  # by WHO and how often the bundle is built, count's arrays


def in_order(names):
    return sorted(names, key=lambda x: hashlib.sha256(x.encode()).digest())


def halves(work, kind):
    """The shops of a kind that the split takes, as (the file, its source, group and unit), in two halves: by the hash of a shop's number within each source's group, or by that of a brand's or category's name."""
    some = []
    for path in sorted((work / "newcomers" / kind).glob("*/*.npz")):
        with np.load(path) as f:
            if f["let_in"] and len(f["new/half"]):
                source = path.parent.name
                some.append((path, ss.source_of(source), group_of(int(f["fortnight"])), f"{source}/{path.stem if kind == 'customers' else path.stem.rsplit('-', 1)[0]}"))
    within = defaultdict(set)
    for _, source, group, unit in some:
        within[(source, group) if kind == "customers" else source].add(unit)
    first = {unit for names in within.values() for unit in in_order(names)[::2]}
    return [x for x in some if x[3] in first], [x for x in some if x[3] not in first]


def shops_of(work, kind, half):
    out = []
    for path, source, group, unit in halves(work, kind)[half]:
        with np.load(path) as f:
            who = {(w, how): {k: f[f"{w}/{how}/{k}"][f[f"{w}/half"] == half] for k in ("right", "orders", "tenth")} for w in WHO for how in ("week", "never")}
            out.append(Asked(source, group, unit, int(f["fortnight"]), int(f["few"]), who))
    return out


def change_of(shops, right, who="new", how="week"):
    """The change of the right items, which right gives of a shop's requests, over those by the 14 days, the mean of the sources', with its 95% interval over draws of each source's shops, each draw over its own base; None if no source has three."""
    by = defaultdict(lambda: defaultdict(lambda: np.zeros(2)))
    for x in shops:
        some = x.who[who, how]
        by[x.source][x.unit] += some["right"][:, 0].sum(), right(some).sum()
    cells = [np.array(list(units.values())) for _, units in sorted(by.items()) if len(units) >= 3]
    cells = [x for x in cells if x[:, 0].sum()]
    if not cells:
        return None
    rng, draws, change = np.random.default_rng(sh.SEED), 0., 0.
    for x in cells:
        some = x[rng.integers(0, len(x), (sh.RESAMPLES, len(x)))].sum(1)
        draws, change = draws + (some[:, 1] / np.maximum(some[:, 0], 1) - 1) / len(cells), change + (x[:, 1].sum() / x[:, 0].sum() - 1) / len(cells)
    return change, *np.percentile(draws, [2.5, 97.5])


def by_group(shops, way, **how):
    """{group: its change}."""
    found = {lo: change_of([x for x in shops if x.group == lo], way.right, **how) for lo in sc.FORTNIGHT}
    return {lo: x for lo, x in found.items() if x}


def loses(changes):
    """The groups that are lower for certain, and by LOSS or more."""
    return [lo for lo, (change, _, high) in changes.items() if high < 0 and change <= -LOSS]


def least_code(mean):
    """Of {way: its mean gain} the way with the least code of those within SAME of the best, and of one form the best."""
    if not mean:
        return None
    near = [way for way in mean if mean[way] >= max(mean.values()) - SAME]
    form = min(FORMS.index(way[:2]) for way in near)
    return max((way for way in near if FORMS.index(way[:2]) == form), key=mean.get)


def choice(changes):
    """Of {kind: {way: its changes by group}} the way that each kind takes, and the one for both."""
    mean = {kind: {way: float(np.mean([c for c, *_ in x.values()])) for way, x in ways.items() if not loses(x)} for kind, ways in changes.items()}
    each = {kind: least_code(x) for kind, x in mean.items()}
    if len(set(each.values())) == 1:
        return each, next(iter(each.values()))
    return each, least_code({way: float(np.mean([x[way] for x in mean.values()])) for way in WAYS if all(way in x for x in mean.values())})


def text_of(way):
    list_ = {"bundle": "the bundle's list", "28 days": "28 live days", "grows": "28 or 56 live days"}[way.list]
    return f"{list_} where " + (f"fewer than {way.least} customers bought the tenth item" if way.by == "tenth" else f"there are fewer than {way.least:,} orders")


def group_text(lo):
    return f"{lo:,} to {sc.FORTNIGHT[sc.FORTNIGHT.index(lo) + 1] - 1:,}" if lo != sc.FORTNIGHT[-1] else f"{lo:,} or more"


def under(shops, way):
    """The shops in which the way acts at the first build."""
    return [x for x in shops if (x.few if way.by == "tenth" else x.fortnight) < way.least]


def ways_table(changes):
    rows = []
    for kind, ways in changes.items():
        for way, x in ways.items():
            rows.append(f"| {KINDS[kind]} | {text_of(way)} | {np.mean([c for c, *_ in x.values()]):+.1%} | " + " | ".join(oa.span(x[lo]) if lo in x else "" for lo in sc.FORTNIGHT) + f" | {', '.join(map(group_text, loses(x)))} |")
    return ["| shops of | way | mean | " + " | ".join(map(group_text, sc.FORTNIGHT)) + " | lower for certain |", "|---|---|---:|" + "---|" * (len(sc.FORTNIGHT) + 1), *rows]


ABOUT = f"Asked are customers without an order at the shop, at their first moment in the 28 days from its first build, the bundle being built anew every seven days. Right is what they buy then, among ten. Changes are over the best sellers of 14 live days with the bundle's of {build.POPULAR_DAYS} days behind them, which is what 0.5.0 shows. 95% intervals over {sh.RESAMPLES:,} draws of each source's shops, the periods of one brand or category together, each draw over its own base. A group's change is the mean of its sources', those with three shops or more."


def choose(work, out):
    shops = {kind: shops_of(work, kind, 0) for kind in KINDS}
    changes = {kind: {way: by_group(some, way) for way in WAYS} for kind, some in shops.items()}
    each, taken = choice(changes)
    sh.write(out, ["# The best sellers for customers without an order: the choice", "", f"`newcomers.py choose` at {sh.head()}, by the rule of D297, on the first half of the shops: " + ", ".join(f"{len(some)} of {KINDS[kind]}" for kind, some in shops.items()) + ".", "", ABOUT, "",
                   *(f"Shops of {KINDS[kind]} take {text_of(way) if way else 'none'}." for kind, way in each.items()), f"Taken: **{text_of(taken) if taken else 'none'}**.", "", "By the shop's orders in the 14 days before its first build:", "", *ways_table(changes)])
    (work / "newcomers/chosen.json").write_text(json.dumps(taken))


def confirm(work, out):
    if not (taken := json.loads((work / "newcomers/chosen.json").read_text())):
        sys.exit("choose took no way")
    way, rows, held, others = Way(*taken), [], [], {}
    for kind in KINDS:
        shops = shops_of(work, kind, 1)
        few = under(shops, way)
        whole, changes = change_of(few, way.right), by_group(shops, way)
        lost = loses(changes)
        held.append((f"Shops of {KINDS[kind]} under the border, {len(few)} of {len(shops)}: {oa.span(whole)}", whole[1] > 0))
        held.append((f"Groups of these shops that are lower for certain by {LOSS:.1%} or more: {', '.join(map(group_text, lost)) or 'none'}", not lost))
        for lo in sc.FORTNIGHT:
            some = [x for x in shops if x.group == lo]
            for source in ("**all**", *sorted({x.source for x in some})):
                cell = [x for x in some if source in ("**all**", x.source)]
                if cell:
                    asked = [x.who["new", "week"] for x in cell]
                    n = sum(len(x["right"]) for x in asked)
                    rows.append(f"| {KINDS[kind]} | {group_text(lo)} | {source} | {len(cell)} | {n:,} | {sum((x[way.by][:, 0] < way.least).sum() for x in asked) / n:.0%} | {sum(x['right'][:, 0].sum() for x in asked) / n:.4f} | " + " | ".join(oa.span(x) if x else "" for x in (change_of(cell, way.right), change_of(cell, way.right, how="never"), change_of(cell, way.right, who="one"))) + " |")
        others[kind] = {w: by_group(shops, w) for w in WAYS}
    sh.write(out, ["# The best sellers for customers without an order: the other half", "", f"`newcomers.py confirm` at {sh.head()}, by the rule of D297, on the shops and the customers that had no part in the choice. The way: {text_of(way)}.", "", ABOUT, "",
                   f"**{'Confirmed' if all(ok for _, ok in held) else 'Not confirmed'}.**", "", *(f"- {line}: {'holds' if ok else 'does not hold'}" for line, ok in held), "", "## By the shop's orders in the 14 days before its first build", "",
                   "Acts is the share of the requests at which the way shows another list than the 14 days. A bundle that stays is built once, so that its list is up to 28 days old. One order: customers with one order at the shop, asked at their second, for what fills a list behind the ranker's.", "",
                   "| shops of | orders in 14 days | drawn from | shops | requests | acts | 14 days, right of ten | the way | the same, a bundle that stays | one order |", "|---|---|---|---:|---:|---:|---:|---|---|---|", *rows, "",
                   "## Every way on this half", "", "This decided nothing.", "", *ways_table(others)])


# What D289's shops lacked


COMPARED = (14, 7, 28)  # days, the list of today first


def mended(a):
    """A small shop of D289 with a bundle that stays, as D289 asked it, without new customers and with them: what the best sellers of COMPARED find for the same customers."""
    name, n, k, work = a
    out = path_of(work, "mended", name, f"{n}-{k}")
    if out.exists() or (shop := drawn(name, n, k, work)) is None:
        return
    export, save = [r for r in shop.rows if r[2] < shop.T], {}
    if taken := let_in(export):
        for how, rows in (("still", [r for r in shop.rows if r[0] not in shop.come]), ("goes on", shop.rows)):
            save[how] = count(rows, shop.asked["new"], shop.T, NEVER, COMPARED)["right"]
            save[f"{how}, orders"] = len({(u, t) for u, _, t in rows if shop.T + p.SPAN / 2 <= t < shop.T + p.SPAN})
        save["fortnight"] = at_start(shop)[0]
    together.save(out, let_in=taken, **save)


def mended_table(work, out):
    shops, orders = {"still": [], "goes on": []}, defaultdict(lambda: defaultdict(list))
    for path in sorted((work / "newcomers/mended").glob("*/*.npz")):
        with np.load(path) as f:
            if f["let_in"] and len(f["still"]):
                source, lo = ss.source_of(path.parent.name), group_of(int(f["fortnight"]))
                for how, some in shops.items():
                    some.append(Asked(source, lo, f"{path.parent.name}/{path.stem}", int(f["fortnight"]), 0, {("new", "week"): {"right": f[how]}}))
                    orders[lo, source][how].append(int(f[f"{how}, orders"]) / int(f["fortnight"]))
    rows = []
    for lo in sc.FORTNIGHT:
        for source in ("**all**", *sorted({s for lo_, s in orders if lo_ == lo})):
            cells = {how: [x for x in some if x.group == lo and source in ("**all**", x.source)] for how, some in shops.items()}
            left = [np.mean([np.mean(orders[lo, s][how]) for s in ([source] if source != "**all**" else sorted({x.source for x in cells[how]}))]) for how in shops]
            rows.append(f"| {group_text(lo)} | {source} | {len(cells['still'])} | " + " | ".join(f"{x:.0%}" for x in left) + " | " + " | ".join(oa.span(x) if (x := change_of(cells[how], lambda f, at=at: f["right"][:, at])) else "" for at in (1, 2) for how in shops) + " |")
    sh.write(out, ["# What the small shops of D289 lacked: new customers", "", f"`newcomers.py mended` at {sh.head()}. D289 drew a small shop's customers from those who had bought before the build, so in the 28 days after it nobody new bought there, and its live days emptied. Here each of its shops that the split takes is asked for the same customers twice: as D289 had it, and with the share of the later new customers that it has of the earlier ones. The bundle is built once, as there. This chose nothing.", "",
                   f"Orders later: those of the 15th to the 28th day after the build, as a share of those of the 14 days before it, the mean of the shops. Changes are over the best sellers of 14 live days. 95% intervals over {sh.RESAMPLES:,} draws of each source's shops, a group's change the mean of its sources', those with three shops or more.", "",
                   "| orders in 14 days | drawn from | shops | orders later, D289 | with new customers | 7 days, D289 | with new customers | 28 days, D289 | with new customers |", "|---|---|---:|---:|---:|---|---|---|---|", *rows])


# The whole shops


def full(a):
    name, at, work = a
    out = work / "newcomers/full" / f"{name}-{at}.npz"
    if not out.exists():
        c = oa.case(name, work)
        T = c.starts[at]
        rows = [r for r in c.rows if r[2] < T + p.SPAN]
        asked = asked_of(rows, T, most=len(rows))["new"]
        together.save(out, users=np.array([u for u, *_ in asked]), **count(rows, asked, T), **dict(zip(("fortnight", "few"), at_start(Shop(T, rows, {})))))
    return out


def full_table(work, out):
    way = Way(*json.loads((work / "newcomers/chosen.json").read_text()))
    rows = []
    for source, names in oa.SETS.items():
        some = [np.load(f) for name in names for f in sorted((work / "newcomers/full").glob(f"{name}-*.npz"))]
        x = {k: np.concatenate([f[k] for f in some]) for k in ("right", "orders", "tenth", "users")}
        few = x[way.by][:, 0] < way.least
        change = oa.span(p.ba.change_of(x["right"][:, 0].astype(float), way.right(x).astype(float), x["users"])) if few.any() else "none"
        rows.append(f"| {source} | {len(some)} | {min(int(f['fortnight']) for f in some):,} to {max(int(f['fortnight']) for f in some):,} | {min(int(f['few']) for f in some):,} to {max(int(f['few']) for f in some):,} | {len(few):,} | {few.sum():,} | {x['right'][:, 0].mean():.4f} | {change} |")
    sh.write(out, ["# The best sellers for customers without an order: the whole shops", "", f"`newcomers.py full` at {sh.head()}. The way: {text_of(way)}. All customers without an order of each period, asked at their first moment, with a bundle a week. X5 is five shops, each of a twentieth of its customers, and two periods. 95% intervals over the customers.", "",
                   "| | periods | orders in the 14 days before | customers of the tenth item | requests | at which it acts | 14 days, right of ten | the way |", "|---|---:|---:|---:|---:|---:|---:|---|", *rows])


if __name__ == "__main__":
    q = argparse.ArgumentParser(description="The best sellers of how many days for customers without an order (D297).")
    q.add_argument("step", choices=("sizes", "count", "choose", "confirm", "mended", "full"))
    q.add_argument("work", type=pathlib.Path)
    q.add_argument("out", type=pathlib.Path, nargs="?")
    q.add_argument("--jobs", type=int, default=os.cpu_count())
    a = q.parse_args()
    a.work = a.work.resolve()
    if a.step in ("choose", "confirm", "mended", "full") and (a.out is None or a.out.exists()):
        sys.exit(f"{a.out} exists" if a.out else "OUT is missing")
    drawn_ = sorted((*shop, a.work) for some in sc.FROM.values() for shop in some)
    made = [(name, what, at, a.work) for name in SOURCES for what in MADE for at in range(SOURCES[name])]
    with ProcessPoolExecutor(a.jobs) as ex:
        if a.step == "sizes":
            list(ex.map(made_of, SOURCES, [a.work] * len(SOURCES)))
            for name, what, at, found in ex.map(sizes, made):
                print(name, what, at, ", ".join(f"{group_text(lo)}: {n} shops, {asked:,} asked" for lo, (n, asked) in found.items()), flush=True)
        if a.step == "count":
            list(ex.map(made_of, SOURCES, [a.work] * len(SOURCES)))
            list(ex.map(counted, [("items", *x) for x in made] + [("customers", *x) for x in drawn_]))
        if a.step == "mended":
            list(ex.map(mended, drawn_))
            mended_table(a.work, a.out)
        if a.step == "full":
            list(ex.map(full, [(name, at, a.work) for names in oa.SETS.values() for name in names for at in range(len(oa.case(name, a.work).starts))]))
            full_table(a.work, a.out)
    if a.step == "choose":
        choose(a.work, a.out)
    if a.step == "confirm":
        confirm(a.work, a.out)
