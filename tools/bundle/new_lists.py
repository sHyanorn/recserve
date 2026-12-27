"""What simple lists find among items that a customer never had, at D164's two
Amazon categories (docs/DECISIONS.md, D164, "Added after the result"). In no
rule of D164. Its run was the first to read these orders, and none of
recserve's choices rests on them.

usage: new_lists.py ask DATA WORK --middle TREE [--jobs N]
       new_lists.py count DATA WORK OUT --registered COMMIT [--jobs N]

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
                          the customer had bought in them and since. Empty
                          places get the first of the two lists above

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


def best_sellers(e, asked, among=None, days=14):
    """The ten best sellers of the days before each request that its customer had not bought, -1 in a place left empty. asked is in time order; among marks the items that may be shown."""
    n = int(e.i.max()) + 1
    key, bought = np.arange(n, 0, -1), {}  # the customers x (n + 1), and above them for equals the lower ID
    out, u, i = np.full((len(asked), sh.K), -1), e.u.tolist(), e.i.tolist()
    starts, ends = (np.searchsorted(e.t, e.t[asked] - d).tolist() for d in (days * fresh.DAY, 0))
    lo = hi = starts[0]
    for r, (q, a, b) in enumerate(zip(asked.tolist(), starts, ends)):
        for x in range(hi, b):
            if among is None or among[i[x]]:
                pair = u[x], i[x]
                bought[pair] = bought.get(pair, 0) + 1
                if bought[pair] == 1:
                    key[i[x]] += n + 1
        for x in range(lo, a):
            if among is None or among[i[x]]:
                pair = u[x], i[x]
                bought[pair] -= 1
                if not bought[pair]:
                    del bought[pair]
                    key[i[x]] -= n + 1
        lo, hi = a, b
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
    kept = (e.t[x] >= e.starts[k] - ba.EXPORT) & (items[np.minimum(at, len(items) - 1)] == e.i[x])
    had = sp.csr_matrix((np.ones(kept.sum(), np.float32), (of[kept], at[kept])), shape=(len(asked), len(items)))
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
        low, high = np.percentile(drawn[:, 0] / drawn[:, j] - 1, [2.5, 97.5])
        out.append(f"| {head} | {what} | {x.mean():.4f} | {ours.mean():.4f} | {ours.sum() / x.sum() - 1:+.1%} ({low:+.1%} to {high:+.1%}) |")
    return out


HEAD = "## Items new to the customer at two Amazon categories"


def count(a):
    commit = again.registered(a.registered)
    if HEAD in a.out.read_text():
        sys.exit(f"{a.out} has the section already")
    with ProcessPoolExecutor(a.jobs) as ex:
        some = dict(zip(rankers.CATEGORIES, ex.map(prepared, [(a.data, a.work, c) for c in rankers.CATEGORIES])))
        sold_ = {c: by_days(ex, a.work, c) for c in some}
        list(ex.map(lists, [(a.work, c, k, sorted(set(sold_[c][0][max(k - 1, 0) : k + 1]))) for c, ps in some.items() for k in range(len(ps) + 1)]))
        found, about, short, days = {}, [], [], []
        for c, ps in some.items():
            asked = rankers.of_category(a.work, c, ps, ("middle",))
            ours = np.zeros(len(asked.users))
            ours[asked.right[rankers.WITHOUT]["middle"][0]] = 1
            took, sums, right, shown, fourteen = sold_[c]
            theirs, settings, few, left = gathered(a.work, c, took)
            if (fourteen != theirs[EVERY]).any():
                sys.exit(f"{c}: the best sellers of 14 days differ from those of lists")
            theirs = {what: x for what in (BEST, EVERY, SOLD, SIX, NEAR, FILLED) for x in [right if what == SOLD else theirs[what]]}
            few[SOLD] = float((shown < sh.K).mean())
            days += [f"{c}: {', '.join(map(str, took))}", f"right items of all the periods' 28 days before, by days: {', '.join(f'{d}: {x:,}' for d, x in sums.items())}"]
            assert all(len(x) == len(ours) for x in theirs.values())
            found[c] = np.array([f"{c} {u}" for u in asked.users]), asked.orders, ours, {what: x.astype(float) for what, x in theirs.items()}
            about += [f"{c}, {what}: {', '.join(map(str, took))}" for what, took in settings.items()]
            about.append(f"{c}, places of the last of these that the best sellers fill: {left:.1%}")
            short.append(f"{c} {', '.join(f'{what} {x:.2%}' for what, x in few.items())}")
        users, orders, ours, theirs = zip(*found.values())
        found[rankers.TOGETHER] = *(np.concatenate(x) for x in (users, orders, ours)), again.joined(theirs)
        if (got := {c: f"{x[2].mean():.4f}" for c, x in found.items()}) != KNOWN:
            sys.exit(f"without own the answers give {got}, and confirm.md has {KNOWN}")
        jobs = []
        for c, (users, orders, ours, theirs) in found.items():
            for g, (lo, hi) in rankers.GROUPS.items():
                k = (orders >= lo) & (orders <= hi)
                jobs.append((f"{c} | {'one order or more' if g == 'all' else g} | {k.sum():,}", ours[k], {what: x[k] for what, x in theirs.items()}, users[k]))
        rows = [r for some in ex.map(compared, jobs) for r in some]
    again_ = np.concatenate([bought_before(a.work, c) for c in some]).mean()
    with a.out.open("a") as f:
        f.write("\n".join([
            "", HEAD, "", f"`new_lists.py count` at {commit}, counted after the result of D164, in no rule. The two categories had no part in the choice of recserve's method. {again_:.1%} of the requests are for an item that the customer had bought before, which no list here can show. The requests are those of `confirm.md`: {len(found[rankers.TOGETHER][0]):,} events of the test files whose customer had one in the 365 days before, each asked for at its time, right if its item is among the ten. "
            f"recserve is e0b7800 without `own`, with a bundle built every 28 days. Every list reads the rows before the request alone and leaves out what the customer had. 95% intervals over {sh.RESAMPLES:,} draws of the customers.", "",
            "- **best sellers:** by the customers who bought an item in the 14 days before the request, among the items of the bundle of the day, as the gateway answers a stranger",
            "- **best sellers, every item:** the same with the items first sold since the bundle was built, which recserve cannot show",
            "- **best sellers, days chosen:** every item, by the days before the request that had the most right items in the 28 days before, of 3, 7, 14 and 28, of equals the nearest to 14; when some period took the shortest or the longest, the next one beyond was tried too. The rule was written after the rows with 14 days had been read and 7 days had been seen to find more, so it is against recserve",
            f"- **BM25:** implicit's between items, fitted every 28 days on the rows that the bundle is built of, and asked with what the customer had bought until the request; its empty places get the best sellers of the first kind. Each 28 days take the setting with the most right items in the 28 days before: of the comparison's six, and of these and {len(SETTINGS) - len(FIRST)} more. The others were written down after the first had been read: 30 of 31 periods took the sixth, at the edge of the six, and a look at five periods found more beyond it",
            "- **BM25, filled by the days chosen:** the same with all settings, its empty places filled with the best sellers of the days that the period takes, every item, also on the 28 days that choose its setting. Asked for after the row above had been read, and against recserve", "",
            f"The settings: {'; '.join(f'{n}: {own_lists.named(x)}' for n, x in SETTINGS.items())}.", "",
            "| data | customers with | requests | list | right of ten | recserve | recserve over the list |", "|---|---|---:|---|---:|---:|---:|", *rows, "",
            f"The best sellers' days by period. {'; '.join(days)}.", "", f"BM25's setting by period. {'. '.join(about)}.", "", f"Requests with fewer than ten items: {'; '.join(short)}."]) + "\n")
    print(*rows, sep="\n")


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
            s.add_argument("--registered", required=True, metavar="COMMIT")
        s.add_argument("--jobs", type=int, default=4, help="how many parts at a time")
    a = p.parse_args()
    a.data, a.work = a.data.resolve(), a.work.resolve()
    a.run(a)
