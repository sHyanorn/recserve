"""What simple lists find among items that a customer never had, at D164's two
Amazon categories (docs/DECISIONS.md, D164, "Added after the result"). In no
rule of D164. Its run was the first to read these orders, and none of
recserve's choices rests on them.

usage: new_lists.py ask DATA WORK --middle TREE [--jobs N]
       new_lists.py count DATA WORK OUT --shops WORK2 --registered COMMIT [--jobs N]

DATA holds the files of the two categories (scripts/data.sh). TREE is a
worktree at e0b7800. The requests are those of rankers.py confirm: each event
of the test file whose customer had one in the 365 days before, at its time,
right if the event's item is among the ten. ask keeps what the builder and
the gateway of TREE answer, as that run did, with a bundle every 28 days and
each event given to the gateway after its request. count makes the lists
below and adds a table to OUT. It runs only if COMMIT is on origin and holds
this program as it stands here, and ends if the answers do not give the
figures of confirm.md again. WORK keeps what both compute, and the same
command goes on after a stop.

A list reads the rows before its request alone, and leaves out all that the
customer had bought in them:

best sellers              the items that most customers bought in the 14 days
                          before the request, of equals the lower ID, among
                          those in the bundle of the day: what the gateway
                          answers a stranger
best sellers, every item  the same with the items first sold since the bundle
best sellers, days chosen  every item, by the days before the request that the
                          rule of own_lists.py takes for each 28 days
BM25                      implicit's between items, fitted every 28 days on the
                          rows that the bundle is built of, and asked with what
                          the customer had bought in them and since. What they
                          had bought before has no weight and is left out.
                          Empty places get the first of the two lists above

THE RULE FOR BM25'S SETTING, written before anything was counted: of the six
settings of the comparison of the shops (shops_systems.py) each period of 28
days takes the one with the most right items in the 28 days before it, fitted
at their start, of equals the first. README.md takes the better of the two
lists of best sellers.

Widened after the first table had been read: 30 of the 31 periods took the
sixth setting, at the edge of the six, and on five of them B 0 found 23% to
29% more. With K from 20 on some periods took 20, and a K of 5 or 10 would have
been taken in others, so K goes down to 2, where one neighbour is left. So BM25 stands in the table twice, by the rule among the six and by
the same rule among these and those of own_lists.WIDER with K1 1.2. The others
of WIDER would give the same lists, since B 0 leaves K1 to count what a
customer bought more than once, and here nobody has an item twice. README.md
takes the latter, and since the days were chosen the last of the best sellers,
which then fill BM25's empty places too.

BM25, recent purchases and sales weighed more, came last, from an independent
reader's words: recent and neighbours have it, WAYS its 60 settings, and THE
RULE above takes one for each period, whose best sellers fill its empty places
on the 28 days before too. The table of f9ae38c in own-lists.md is counted
again with it, by intervals whose draws have a right number of the list each
(D267), and --shops adds X5 and Ta-Feng.
"""

import argparse
import json
import pathlib
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import own_lists
import rankers
import short_histories as sh
import together

import numpy as np
import scipy.sparse as sp

MIDDLE = rankers.SIDES["middle"]
KNOWN = {"Cell_Phones_and_Accessories": "0.0305", "Patio_Lawn_and_Garden": "0.0192", rankers.TOGETHER: "0.0234"}  # confirm.md: without own, after
BEST, EVERY, SOLD, SIX, NEAR = "best sellers", "best sellers, every item", "best sellers, days chosen", "BM25, of six settings", "BM25, of all settings"
FILLED = "BM25, filled by the days chosen"
SETTINGS = sh.load(rankers.HERE)[1].BM25 | {n: x for n, x in own_lists.WIDER.items() if x[1] == 1.2}  # K, K1, B
PART, MANY = 1000, 1000  # requests asked at once with so many neighbours or more
FIRST = [n for n in SETTINGS if n not in own_lists.WIDER]
RECENT = "BM25, recent purchases and sales weighed more"
FITS = [(days, k) for days in (1095, 365) for k in (None, 20)]  # the days of rows, and the neighbours that an item keeps, None for all
HALVES = (None, 30, 120)  # days after which a purchase of the customer's own counts half
SALES = ((None, 0), (7, .5), (7, 1), (30, .5), (30, 1))  # the days of an item's sales, and their power
WAYS = [(*fit, half, *sold) for fit in FITS for half in HALVES for sold in SALES]  # RECENT's settings


class Events:
    """The rows of a category in time order as numbers, users and items by their IDs' order, and for each row where its user's rows begin in by_user and how many of them have an earlier time."""

    def __init__(self, rows, starts):
        u, i, t = zip(*rows)
        self.u, self.i = (np.unique(x, return_inverse=True)[1] for x in (u, i))
        self.t, self.starts = np.array(t), np.array([starts[0] - ba.SPAN, *starts, t[-1] + 1])
        self.derive()

    def derive(self):
        n = len(self.t)
        self.by_user = np.lexsort((np.arange(n), self.u))
        u, t = self.u[self.by_user], self.t[self.by_user]
        new_user = np.append(True, u[1:] != u[:-1])
        new_time = new_user | np.append(True, t[1:] != t[:-1])
        begin, at = (np.maximum.accumulate(np.where(x, np.arange(n), 0)) for x in (new_user, new_time))
        self.begin, self.before = np.empty(n, int), np.empty(n, int)
        self.begin[self.by_user], self.before[self.by_user] = begin, at - begin
        last = self.t[self.by_user[np.maximum(self.begin + self.before - 1, 0)]]
        self.asks = (self.before > 0) & (last >= self.t - together.YEAR)

    def save(self, path):
        together.save(path, u=self.u, i=self.i, t=self.t, starts=self.starts)

    @classmethod
    def load(cls, path):
        self = cls.__new__(cls)
        with np.load(path) as d:
            self.u, self.i, self.t, self.starts = (d[k] for k in ("u", "i", "t", "starts"))
        self.derive()
        return self

    def past(self, q):
        """The rows of q's customer before its time."""
        return self.by_user[self.begin[q] : self.begin[q] + self.before[q]]

    def requests(self, k):
        """The rows that ask in the k-th 28 days, from 0, the ones before the first bundle."""
        lo, hi = np.searchsorted(self.t, self.starts[k : k + 2])
        return lo + np.flatnonzero(self.asks[lo:hi])

    def export(self, k):
        """The rows that a bundle built at the start of the k-th 28 days is made of."""
        return slice(*np.searchsorted(self.t, [self.starts[k] - ba.EXPORT, self.starts[k]]))


def sales(e, asked, days, counts, step=1, among=None):
    """Goes through the requests, which are in time order, and at each has added to counts, by item, step for each customer who bought it in the days before."""
    u, i, bought = e.u.tolist(), e.i.tolist(), {}
    starts, ends = (np.searchsorted(e.t, e.t[asked] - d).tolist() for d in (days * fresh.DAY, 0))
    lo = hi = starts[0] if starts else 0
    for a, b in zip(starts, ends):
        for x in range(hi, b):
            if among is None or among[i[x]]:
                pair = u[x], i[x]
                bought[pair] = bought.get(pair, 0) + 1
                if bought[pair] == 1:
                    counts[i[x]] += step
        for x in range(lo, a):
            if among is None or among[i[x]]:
                pair = u[x], i[x]
                bought[pair] -= 1
                if not bought[pair]:
                    del bought[pair]
                    counts[i[x]] -= step
        lo, hi = a, b
        yield counts


def best_sellers(e, asked, among=None, days=14):
    """The ten best sellers of the days before each request that its customer had not bought, -1 in a place left empty. asked is in time order; among marks the items that may be shown."""
    n = int(e.i.max()) + 1
    key = np.arange(n, 0, -1)  # the customers x (n + 1), and above them for equals the lower ID
    out = np.full((len(asked), sh.K), -1)
    for r, (q, _) in enumerate(zip(asked.tolist(), sales(e, asked, days, key, n + 1, among))):
        had = set(e.i[e.past(q)].tolist())
        most = min(sh.K + len(had), n)
        top = np.argpartition(key, n - most)[n - most :]
        top = top[np.argsort(-key[top])]
        shown = [j for j in top[key[top] > n].tolist() if j not in had][: sh.K]
        out[r, : len(shown)] = shown
    return out


def filled(x, sellers):
    """The lists of near, their empty places filled with the best sellers of each request."""
    out = x.copy()
    for r in np.flatnonzero(x[:, -1] < 0).tolist():
        shown = [j for j in x[r].tolist() if j >= 0]
        shown += [j for j in sellers[r].tolist() if j >= 0 and j not in shown][: sh.K - len(shown)]
        out[r, : len(shown)] = shown
    return out


def near(e, k, asked, setting):
    """Up to ten items of each request by implicit's BM25 between the items of the k-th export, -1 in a place left empty."""
    rows = e.export(k)
    items, col = np.unique(e.i[rows], return_inverse=True)
    users, row = np.unique(e.u[rows], return_inverse=True)
    m = sp.csr_matrix((np.ones(len(row), np.float32), (row, col)), shape=(len(users), len(items)))
    m.sum_duplicates()
    past = [e.past(q) for q in asked.tolist()]
    of, x = np.repeat(np.arange(len(asked)), [len(p) for p in past]), np.concatenate([*past, np.zeros(0, int)]).astype(int)
    at = np.searchsorted(items, e.i[x])
    known = items[np.minimum(at, len(items) - 1)] == e.i[x]
    # What the customer had before the export has no weight, but it is left out before the ten are taken.
    had = sp.csr_matrix(((e.t[x] >= e.starts[k] - ba.EXPORT)[known].astype(np.float32), (of[known], at[known])), shape=(len(asked), len(items)))
    had.sum_duplicates()
    many = (SETTINGS[setting][0] or MANY) >= MANY  # then each part of the requests has the neighbours of its own items alone, for the memory
    parts = np.array_split(np.arange(len(asked)), len(asked) // PART + 1 if many else 1)
    ids, scores = (np.concatenate(x) for x in zip(*(own_lists.bm25(m, *SETTINGS[setting], had[some].indices if many else None).recommend(np.arange(len(some)), had[some], N=sh.K, filter_already_liked_items=True) for some in parts)))
    out = np.full((len(asked), sh.K), -1)
    for r, (p, row, score) in enumerate(zip(past, ids, scores)):
        mine = set(e.i[p].tolist())
        shown = [j for j in items[row[(row >= 0) & np.isfinite(score) & (score > 0)]].tolist() if j not in mine]
        out[r, : len(shown)] = shown
    return out


def highest(score, ids, k):
    """The places of the k highest scores, the highest first, of equals the item with the higher number."""
    at = np.arange(len(score)) if len(score) <= k else np.flatnonzero(score >= np.partition(score, len(score) - k)[len(score) - k])
    return at[np.lexsort((-ids[at], -score[at]))[:k]]


def neighbours(e, start, days, k=None):
    """How near two items are by the rows of the days before start, [item, item]: the sum over the customers of both of the products of their weights. An item keeps its k nearest, itself one of them, or all. The weight of a customer for an item bought x times is BM25's with K1 1.2 and B 0, x 2.2 / (1.2 + x) (ln(items) - ln(1 + items of the customer))."""
    rows, n = slice(*np.searchsorted(e.t, [start - days * fresh.DAY, start])), int(e.i.max()) + 1
    m = sp.csr_matrix((np.ones(rows.stop - rows.start), (e.u[rows], e.i[rows])), shape=(int(e.u.max()) + 1, n))
    m.sum_duplicates()
    m.data *= 2.2 / (1.2 + m.data) * np.repeat(np.log(len(np.unique(m.indices))) - np.log1p(np.diff(m.indptr)), np.diff(m.indptr))
    s = (m.T.tocsr() @ m).tocsr()
    if k:
        kept = [a + highest(s.data[a:b], s.indices[a:b], k) for a, b in zip(s.indptr, s.indptr[1:])]
        at = np.concatenate(kept)
        s = sp.csr_matrix((s.data[at], s.indices[at], np.cumsum([0, *map(len, kept)])), shape=s.shape)
    return s


def recent(e, s, asked):
    """{(half, days, power): up to ten items of each request, -1 in a place left empty}, for each of HALVES and SALES. An item's score is (1 + its customers in the days before the request) ^ power x the sum over the customer's own rows of the nearness s to it, each halved after each half days."""
    out = {(h, *x): np.full((len(asked), sh.K), -1) for h in HALVES for x in SALES}
    sold = {d: np.zeros(s.shape[1], int) for d, _ in SALES if d}
    counts, had = zip(*(sales(e, asked, d, x) for d, x in sold.items())), np.zeros(s.shape[1], bool)
    for some in np.array_split(np.arange(len(asked)), len(asked) // 256 + 1):
        past = [e.past(q) for q in asked[some].tolist()]
        of, x = np.repeat(np.arange(len(some)), [len(p) for p in past]), np.concatenate([*past, np.zeros(0, int)]).astype(int)
        age = (e.t[asked[some]][of] - e.t[x]) / fresh.DAY
        near_ = [sp.csr_matrix((.5 ** (age / (h or np.inf)), (of, e.i[x])), shape=(len(some), s.shape[0])) @ s for h in HALVES]
        assert all((m.indices == near_[0].indices).all() for m in near_)
        for r, (at, p, _) in enumerate(zip(some.tolist(), past, counts)):
            a, b = near_[0].indptr[r : r + 2]
            had[e.i[p]] = True
            left = np.flatnonzero(~had[near_[0].indices[a:b]] & (near_[0].data[a:b] > 0))
            had[e.i[p]] = False
            ids = near_[0].indices[a:b][left]
            more = [(1 + sold[d][ids]) ** power if d else 1 for d, power in SALES]
            for h, m in zip(HALVES, near_):
                score = m.data[a:b][left]
                for (d, power), y in zip(SALES, more):
                    shown = ids[highest(score * y, ids, sh.K)]
                    out[h, d, power][at, : len(shown)] = shown
    return out


def lists(a):
    """Keeps which requests of the k-th 28 days each list answers with the right item, how many items it shows, and how many of them BM25 has itself. Its empty places are filled with BEST and with the best sellers of each of fills days, every item."""
    work, c, k, fills = a
    out = work / "lists" / c / f"{k}.npz"
    if out.exists():
        return
    began, e = time.time(), Events.load(work / "lists" / c / "events.npz")
    asked, among = e.requests(k), np.zeros(int(e.i.max()) + 1, bool)
    among[e.i[e.export(k)]] = True
    got, kept = {BEST: best_sellers(e, asked, among), EVERY: best_sellers(e, asked)}, []
    sellers = {d: best_sellers(e, asked, days=d) for d in fills}
    for n in SETTINGS:
        x = near(e, k, asked, n)
        kept.append((x >= 0).sum(1))
        got |= {f"BM25 {n}": filled(x, got[BEST])} | {f"BM25 {n}, {d}": filled(x, sellers[d]) for d in fills}
    for what, x in got.items():
        for q, items in zip(asked.tolist(), x.tolist()):
            items = [i for i in items if i >= 0]
            if len(set(items)) < len(items) or set(items) & set(e.i[e.past(q)].tolist()):
                sys.exit(f"{c} {k}, {what}: the list of row {q} holds an item twice or one that the customer had")
    together.save(out, names=list(got), right=np.stack([(x == e.i[asked][:, None]).any(1) for x in got.values()]), shown=np.stack([(x >= 0).sum(1) for x in got.values()]), kept=np.stack(kept))
    print(c, k, f"{len(asked)} requests, {time.time() - began:.0f} s", flush=True)


def recents(a):
    """Keeps which requests of the k-th 28 days RECENT answers with the right item, by the days of the best sellers that fill its empty places and by setting."""
    work, c, k, fills = a
    out = work / "lists" / c / f"recent-{k}.npz"
    if not out.exists():
        began, e = time.time(), Events.load(work / "lists" / c / "events.npz")
        asked, right = e.requests(k), []
        sellers = [best_sellers(e, asked, days=d) for d in fills]
        for days, near_ in FITS:
            for x in recent(e, neighbours(e, e.starts[k], days, near_), asked).values():
                right.append([(filled(x, y) == e.i[asked][:, None]).any(1) for y in sellers])
        together.save(out, fills=fills, user=e.u[asked], right=np.array(right).transpose(1, 0, 2))
        print(c, k, f"{RECENT}, {len(asked)} requests, {time.time() - began:.0f} s", flush=True)


class Recents:
    """RECENT at a category: of each period the right items by setting, [setting, request], those of the 28 days before with the period's own best sellers in the empty places, and the customers of both."""

    def __init__(self, work, c, took):
        self.parts = []
        for k, d in enumerate(took, 1):
            with np.load(work / "lists" / c / f"recent-{k - 1}.npz") as was, np.load(work / "lists" / c / f"recent-{k}.npz") as now:
                self.parts.append([x for z in (was, now) for x in (z["right"][z["fills"].tolist().index(d)], z["user"])])

    def chosen(self, ways=WAYS, half=None):
        """THE RULE among these ways: the setting of each period with the most right items in the 28 days before it, of equals the first. half marks the customers that choose, all without it."""
        at = [WAYS.index(w) for w in ways]
        return [ways[int(np.argmax(before[at][:, half[u]].sum(1) if half is not None else before[at].sum(1)))] for before, u, *_ in self.parts]

    def right(self, ways):
        """Whether each request has its item, by the setting of each period."""
        return np.concatenate([now[WAYS.index(w)] for w, (*_, now, _) in zip(ways, self.parts, strict=True)])


def sold(a):
    """By 28 days, the ones before the first bundle first: whether each request has its item among the best sellers of the days before it, every item, and how many items it is shown. WORK keeps them."""
    work, c, days = a
    out = work / "lists" / c / f"sellers-{days}.npz"
    if not out.exists():
        began, e = time.time(), Events.load(work / "lists" / c / "events.npz")
        asked = [e.requests(k) for k in range(len(e.starts) - 1)]
        x = [best_sellers(e, q, days=days) for q in asked]
        together.save(out, at=np.cumsum([len(q) for q in asked])[:-1], right=np.concatenate([(i == e.i[q][:, None]).any(1) for i, q in zip(x, asked)]), shown=np.concatenate([(i >= 0).sum(1) for i in x]))
        print(c, f"best sellers of {days} days, {time.time() - began:.0f} s", flush=True)
    with np.load(out) as d:
        return [np.split(d[k], d["at"]) for k in ("right", "shown")]


def by_days(ex, work, c):
    """The days of the best sellers that the rule of own_lists.py takes for each period of a category, the right items of all that were tried on the 28 days before the periods, summed, and by request whether the lists are right, and how many items they show."""
    list(ex.map(sold, [(work, c, d) for d in (3, 7, 14, 28)]))
    took, sums = own_lists.windows(lambda d: [x.sum() for x in ex.submit(sold, (work, c, d)).result()[0][:-1]])
    kept = {d: sold((work, c, d)) for d in {14, *took}}
    return took, {d: int(sum(x)) for d, x in sums.items()}, *(np.concatenate([kept[d][j][k] for k, d in enumerate(took, 1)]) for j in range(2)), np.concatenate(kept[14][0][1:])


def chosen(right, settings):
    """THE RULE: BM25's setting for each period from the right items of each of the settings in the one before it: [period, setting]."""
    return [settings[int(np.argmax(x))] for x in right[:-1]]


def gathered(work, c, days):
    """{list: whether it is right, by request}, BM25 with the setting that THE RULE takes for each period, {BM25's list: those settings}, {list: the share of the requests with fewer than ten items}, and the share of BM25's places that the best sellers of the days taken fill."""
    some, kept = [], []
    while (path := work / "lists" / c / f"{len(some)}.npz").exists():
        with np.load(path) as d:
            some.append({n: (r, s) for n, r, s in zip(d["names"].tolist(), d["right"], d["shown"])})
            kept.append(dict(zip(SETTINGS, d["kept"])))
    settings = {what: chosen([[d[f"BM25 {n}"][0].sum() for n in of] for d in some], of) for what, of in ((SIX, FIRST), (NEAR, list(SETTINGS)))}
    parts = {what: [d[what] for d in some[1:]] for what in (BEST, EVERY)} | {what: [d[f"BM25 {n}"] for n, d in zip(took, some[1:])] for what, took in settings.items()}
    # A period's own days fill the lists that choose its setting too.
    settings[FILLED] = [max(SETTINGS, key=lambda n: before[f"BM25 {n}, {d}"][0].sum()) for before, d in zip(some, days)]
    parts[FILLED] = [now[f"BM25 {n}, {d}"] for now, n, d in zip(some[1:], settings[FILLED], days)]
    left = 1 - np.concatenate([x[n] for x, n in zip(kept[1:], settings[FILLED])]).mean() / sh.K
    return {what: np.concatenate([r for r, _ in x]) for what, x in parts.items()}, settings, {what: float((np.concatenate([s for _, s in x]) < sh.K).mean()) for what, x in parts.items()}, left


def bought_before(work, c):
    """Whether each request is for an item that its customer had."""
    e = Events.load(work / "lists" / c / "events.npz")
    return np.concatenate([[e.i[q] in e.i[e.past(q)] for q in e.requests(k)] for k in range(1, len(e.starts) - 1)])


def prepared(a):
    """The files, the events and the asking events of each bundle of a category, and the events as numbers for lists."""
    data, work, c = a
    some, path = rankers.periods(data, work, c), work / "lists" / c / "events.npz"
    if not path.exists():
        rows, first, starts, had = ba.of_category(data, c)
        e = Events(rows, starts)
        assert (e.asks[first:] == had).all() and e.starts[1] == rows[first][2]
        path.parent.mkdir(parents=True, exist_ok=True)
        e.save(path)
    return some


def sums(data):
    return {f"{c}.{s}": build.sha256(data / f"{c}.{s}.csv.gz") for c in rankers.CATEGORIES for s in ("train", "valid", "test")}


def ask(a):
    tree = a.middle.resolve()
    if not sh.head(tree).startswith(MIDDLE):
        sys.exit(f"{tree} is not at {MIDDLE}")
    subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=tree, check=True)
    record, files = (sh.ROOT / "bench-results/rankers/confirm.md").read_text(), sums(a.data)
    if missing := [name for name, s in files.items() if s not in record]:
        sys.exit(f"not the files of confirm.md: {missing}")
    again.held_to(a.work, {"middle": MIDDLE, "files": files})
    with ProcessPoolExecutor(a.jobs) as ex:
        some = dict(zip(rankers.CATEGORIES, ex.map(prepared, [(a.data, a.work, c) for c in rankers.CATEGORIES])))
        list(ex.map(rankers.anew, [(a.work, c, k, "middle", tree, *p) for c, ps in some.items() for k, p in enumerate(ps)]))


def compared(a):
    """A row for each list of a group's requests: the right items of ten of recserve and of the list, and the change with its 95% interval over the customers."""
    head, ours, theirs, users = a
    drawn, out = sh.resampled([ours, *theirs.values()], users), []
    for j, (what, x) in enumerate(theirs.items(), 1):
        low, high = sh.ends_of_change(drawn[:, j], drawn[:, 0])
        out.append(f"| {head} | {what} | {x.mean():.4f} | {ours.mean():.4f} | {ours.sum() / x.sum() - 1:+.1%} ({low:+.1%} to {high:+.1%}) |")
    return out


def named_users(a):
    """The IDs of a category's customers, by the numbers of Events."""
    data, c = a
    return np.unique([u for s in ("train", "valid", "test") for u, *_ in build.read_split(data, s, c)])


def halves(names, ways):
    """Two halves of all customers who ask, as the independent reader drew them: whether each of a category's customers is in the first."""
    asked = np.unique(np.concatenate([names[c][np.unique(np.concatenate([u for p in x.parts for u in p[1::2]]))] for c, x in ways.items()]))
    first = asked[np.random.default_rng(2026).permutation(len(asked)) % 2 == 0]
    return {c: np.isin(x, first) for c, x in names.items()}


def of_shop(a):
    """Of X5 or Ta-Feng, whose customers are all asked at the start of the last 28 days: the best sellers' days, the right items a customer of the 28 days before by each setting of RECENT, their number, the setting with the most, and on the judged days the right items of each customer by the best sellers, by BM25 and by RECENT."""
    work, name = a
    c, (days, *_, fourteen, _) = again.case(name, rankers.HERE, work), own_lists.by_days(a)

    def by(at, ways):
        T = c.starts[at]
        rows, asked = [r for r in c.rows if r[2] < T], own_lists.Asked([r for r in c.rows if r[2] < T + ba.SPAN], T)
        items = sorted({i for _, i, _ in rows})
        e = Events(sorted(rows + [(u, items[0], T) for u in asked.users], key=lambda r: (r[2], r[0], r[1])), [T])
        q, out = np.arange(len(rows), len(e.t)), {}
        sellers = best_sellers(e, q, days=days)
        for k in dict.fromkeys(w[1] for w in ways):
            got = recent(e, neighbours(e, T, (T - e.t[0]) / fresh.DAY + 1, k), q)
            out |= {w: asked.right([[items[j] for j in x] for x in filled(got[w[2:]], sellers).tolist()]).sum(1) for w in ways if w[1] == k}
        return out, asked
    before, was = by(0, [w for w in WAYS if w[0] == WAYS[0][0]])  # all rows before the start, so the days of rows say nothing
    way = max(before, key=lambda w: before[w].sum())
    after, asked = by(1, [way])
    setting, known = own_lists.TAKEN[name, False]
    theirs = {f"{BEST} of 14 days": fourteen.sum(1), f"BM25, {own_lists.named(own_lists.WIDER[setting])}": own_lists.tried((work, name, 1, False, [setting]))[setting].sum(1),
              RECENT: after[way], f"{BEST} of 56 days, seen afterwards": asked.right(own_lists.bestsellers(c.rows, c.starts[1], asked, 56)).sum(1)}
    if (got := [f"{x.mean():.4f}" for x in theirs.values()][:2]) != [own_lists.FOURTEEN[name], known]:
        sys.exit(f"{name} gives {got}, and the records have {own_lists.FOURTEEN[name], known}")
    return days, {w: x.mean() for w, x in before.items()}, len(was.users), way, theirs


def worded(way):
    """A setting of RECENT: the days of rows, K, the half-life, and the days and the power of the sales."""
    days, k, half, *sold = way
    return " / ".join([str(days), str(k or "all"), str(half or "none"), sales_of(sold)])


def sales_of(sold):
    return f"{sold[0]}, {'½' if sold[1] == .5 else '1'}" if sold[0] else "none"


HEAD = "## The same with a BM25 that weighs recent purchases and sales more"
FIXED = (1095, None, 120, 7, .5)  # the setting with the most right items of all, known afterwards
LESS = {"with all three": (lambda w: True, FIXED), "without the sales": (lambda w: not w[3], (1095, None, 120, None, 0)), "without the halving": (lambda w: not w[2], (1095, None, None, 7, .5)),
        "with 20 neighbours in place of all": (lambda w: w[1], (1095, 20, 120, 7, .5)), "without any of the three": (lambda w: w[1] and not w[2] and not w[3], (1095, 20, None, None, 0))}
SEEN = {"Cell_Phones_and_Accessories": (3, 8), "Patio_Lawn_and_Garden": (3,)}  # the periods, from 0, that the reader had looked at before the range of the settings was written
TEXT = """`new_lists.py count` at {commit}, counted after the tables above, in no rule. An independent reader had found this list on the same requests, with a program of their own; this one was written from their words. The requests, recserve's answers and the other lists are those of the section above, asked and counted again. The 95% intervals are over {draws:,} draws of the customers, each draw's change over its own right items of the list. Above they were over those of the whole sample, which made them too narrow (D267).

- **BM25, recent purchases and sales weighed more:** two items are as near as the sum of w² over the customers who had both in the days before the period, w being ln(items) - ln(1 + the customer's items). That is BM25's weight with B 0 where nobody has an item twice. An item keeps its K nearest, itself one of them, or all. A request at a time t scores an item by (1 + its sales in the days before t) ^ power × the sum of its nearness to each item that the customer had before t, however long ago, times ½ ^ (days since / half-life). What the customer had is left out. The empty places get the best sellers of the days that the period takes, every item. Of equals the item with the higher number, the IDs sorted as text
- **Its settings:** the rows of 1,095 or 365 days, K 20 or all, a half-life of 30 or 120 days or none, and the sales of 7 or 30 days to the power ½ or 1, or none: 60. Each 28 days take the one with the most right items in the 28 days before, by the model of their start and with the period's own best sellers in the empty places, of equals the first in the table of the 60 below"""


def count(a):
    commit = again.registered(a.registered)
    if HEAD in a.out.read_text():
        sys.exit(f"{a.out} has the section already")
    with ProcessPoolExecutor(a.jobs) as ex:
        some = dict(zip(rankers.CATEGORIES, ex.map(prepared, [(a.data, a.work, c) for c in rankers.CATEGORIES])))
        sold_ = {c: by_days(ex, a.work, c) for c in some}
        parts = [(a.work, c, k, sorted(set(sold_[c][0][max(k - 1, 0) : k + 1]))) for c, ps in some.items() for k in range(len(ps) + 1)]
        for run in (lists, recents):
            list(ex.map(run, parts))
        found, ways, took, period = {}, {}, {}, {}
        for c, ps in some.items():
            asked = rankers.of_category(a.work, c, ps, ("middle",))
            ours = np.zeros(len(asked.users))
            ours[asked.right[rankers.WITHOUT]["middle"][0]] = 1
            days, _, right, _, fourteen = sold_[c]
            theirs, *_ = gathered(a.work, c, days)
            if (fourteen != theirs[EVERY]).any():
                sys.exit(f"{c}: the best sellers of 14 days differ from those of lists")
            ways[c] = Recents(a.work, c, days)
            took[c] = ways[c].chosen()
            theirs |= {SOLD: right, RECENT: ways[c].right(took[c])}
            period[c] = np.repeat(np.arange(len(ps)), [len(p[-1]) for p in ways[c].parts])
            assert all(len(x) == len(ours) for x in (*theirs.values(), period[c]))
            found[c] = np.array([f"{c} {u}" for u in asked.users]), asked.orders, ours, {what: theirs[what].astype(float) for what in (BEST, EVERY, SOLD, SIX, NEAR, FILLED, RECENT)}
        users, orders, ours, theirs = zip(*found.values())
        found[rankers.TOGETHER] = *(np.concatenate(x) for x in (users, orders, ours)), again.joined(theirs)
        if (got := {c: f"{x[2].mean():.4f}" for c, x in found.items()}) != KNOWN:
            sys.exit(f"without own the answers give {got}, and confirm.md has {KNOWN}")
        jobs = []
        for c, (users, orders, ours, theirs) in found.items():
            for g, (lo, hi) in rankers.GROUPS.items():
                k = (orders >= lo) & (orders <= hi)
                jobs.append((f"{c} | {'one order or more' if g == 'all' else g} | {k.sum():,}", ours[k], {what: x[k] for what, x in theirs.items()}, users[k]))
        users, _, ours, theirs = found[rankers.TOGETHER]
        unseen = np.concatenate([~np.isin(x, SEEN.get(c, ())) for c, x in period.items()])
        first = halves(dict(zip(some, ex.map(named_users, [(a.data, c) for c in some]))), ways)
        checks = [(f"without the {sum(map(len, SEEN.values()))} periods seen before", ours[unseen], theirs[RECENT][unseen], users[unseen])]
        for what, of in (("one half of the customers chooses, counted on the other", first), ("the other half chooses, counted on the first", {c: ~x for c, x in first.items()})):
            k = np.concatenate([~of[c][np.concatenate([u for *_, u in x.parts])] for c, x in ways.items()])
            checks.append((what, ours[k], np.concatenate([x.right(x.chosen(half=of[c])) for c, x in ways.items()])[k].astype(float), users[k]))
        checks += [("the best of the 60 settings for all periods, known afterwards", ours, np.concatenate([x.right([FIXED] * len(x.parts)) for x in ways.values()]).astype(float), users)]
        weak = ex.map(compared, [(f"{what} | {len(x):,}", x, {RECENT: y}, u) for what, x, y, u in checks])
        rows = [r for some in ex.map(compared, jobs) for r in some]
        weak = [r.replace(f"| {RECENT} ", "") for some in weak for r in some]
        shops, text, grid = {name: ex.submit(of_shop, (a.shops, name)) for name in again.CONFIRM}, [], []
        for name, y in shops.items():
            (days, before, n, way, theirs), (users, orders, x) = y.result(), own_lists.without((a.shops, name))
            if (got := f"{x.sum(1).mean():.4f}") != own_lists.WITHOUT[name]:
                sys.exit(f"{name} gives {got} without own, and confirm.md has {own_lists.WITHOUT[name]}")
            some = "; ".join(f"{worded(w).split(' / ', 1)[1]}: {v:.4f}{', taken' * (w == way)}" for w, v in before.items())
            grid.append(f"{name}, {n:,} customers, the best sellers of {days} days in the empty places: {some}")
            for g, (lo, hi) in rankers.GROUPS.items():
                k = (orders >= lo) & (orders <= hi)
                text += compared((f"{name} | {'one order or more' if g == 'all' else g} | {k.sum():,}", x[k].sum(1), {what: z[k] for what, z in theirs.items()}, users[k]))
    total, n = sum(now.sum(1) for x in ways.values() for *_, now, _ in x.parts), len(found[rankers.TOGETHER][0])
    worth = [f"| {what} | {sum(x.right(x.chosen([w for w in WAYS if ok(w)])).sum() for x in ways.values()) / n:.4f} | {total[WAYS.index(way)] / n:.4f} |" for what, (ok, way) in LESS.items()]
    with a.out.open("a") as f:
        f.write("\n".join([
            "", HEAD, "", TEXT.format(commit=commit, draws=sh.RESAMPLES), "",
            "| data | customers with | requests | list | right of ten | recserve | recserve over the list |", "|---|---|---:|---|---:|---:|---:|", *rows, "",
            "What weakens the comparison with the last list, both categories together. The range of its 60 settings was written after the reader had looked at how long a history helps in three periods, the fourth and the ninth of Cell_Phones_and_Accessories and the fourth of Patio_Lawn_and_Garden. Where a half of the customers chooses the settings, all of them have chosen the days of the best sellers in the empty places.", "", "| | requests | right of ten | recserve | recserve over it |", "|---|---:|---:|---:|---:|", *weak, "",
            f"Right items of each setting in all {sum(len(x.parts) for x in ways.values())} periods. recserve has {int(found[rankers.TOGETHER][2].sum()):,}. The columns are the days and the power of the sales.", "",
            f"| rows of days | K | half-life | {' | '.join(map(sales_of, SALES))} |", "|---:|---:|---:|" + "---:|" * len(SALES),
            *(f"| {days:,} | {k or 'all'} | {half or 'none'} | {' | '.join(f'{total[WAYS.index((days, k, half, *x))]:,}' for x in SALES)} |" for days, k in FITS for half in HALVES), "",
            "The settings by period, as days of rows / K / half-life / sales. " + " ".join(f"{c}: {'; '.join(map(worded, t))}." for c, t in took.items()), "",
            "What each of the three is worth, right of ten, with the settings chosen for each period and with one for all:", "", "| | chosen | one |", "|---|---:|---:|", *worth, "",
            "The same list at X5 and Ta-Feng, new items alone, all customers asked at the start of the last 28 days. All rows before it count, an item bought x times weighs x × 2.2 / (1.2 + x) × w, each purchase of the customer's own is halved by its own age, and an item's sales are its customers. The best sellers of 56 days were counted afterwards and no rule takes them: at Ta-Feng the 14 days before the judged ones hold the buying before a holiday.", "",
            "| shop | customers with | requests | list | right of ten | recserve | recserve over the list |", "|---|---|---:|---|---:|---:|---:|", *text, "",
            "Its right items of ten on the 28 days before, by K / half-life / sales. " + " ".join(f"{x}." for x in grid)]) + "\n")
    print(*rows, *weak, *worth, *text, sep="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Simple lists of new items at D164's two Amazon categories.")
    sub = p.add_subparsers(dest="step", required=True)
    for step, run in (("ask", ask), ("count", count)):
        s = sub.add_parser(step)
        s.set_defaults(run=run)
        s.add_argument("data", type=pathlib.Path)
        s.add_argument("work", type=pathlib.Path)
        if step == "ask":
            s.add_argument("--middle", type=pathlib.Path, required=True, metavar="TREE")
        else:
            s.add_argument("out", type=pathlib.Path)
            s.add_argument("--shops", type=pathlib.Path, required=True, metavar="WORK", help="that of own_lists.py ask, with X5 and Ta-Feng")
            s.add_argument("--registered", required=True, metavar="COMMIT")
        s.add_argument("--jobs", type=int, default=4, help="how many parts at a time")
    a = p.parse_args()
    a.data, a.work = a.data.resolve(), a.work.resolve()
    a.run(a)
