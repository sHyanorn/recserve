"""Room for the column of likeness among the candidates that the ranker sees, and
the strongest simple method of each shop beside it (docs/DECISIONS.md, D364 to
D369, D476).

usage: room.py ask WORK choose|codes|again|check [--jobs N]
       room.py choose WORK OUT [SLOW...]
       room.py codes WORK WAY OUT
       room.py held WORK OUT
       room.py again|check WORK OUT
       room.py weights WORK OUT [--jobs N]

WORK is that of arrivals.py, whose shops, bundles and requests these are, after
its steps orders and ask, for the half that chooses and the one that checks.
ask cuts the small shops from `uci` and keeps in WORK what is right in the
lists of each way and by each simple method; it goes on where it was. choose
writes the table of D364's choice and applies its rule. SLOW names the ways
that the rule on time leaves out.

codes asks `uci` with its names as the codes of compressed vectors, as the shops
that check have them. again asks the shops that choose for D366's two lists,
those of 0.7.0 with the rule of seven and the same with the column, and applies
the rule to them, after held has held the replay to bin/gateway. check does so at
the shops that check, whose files lie in WORK/unread/synerise and
WORK/unread/parts, as their pages give them. weights asks the small shops of the
check once more, for 0.7.0 with the weights of small shops and with a shop's own
(D476). It needs what arrivals.py needs.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import copy
import csv
import functools
import gzip
import itertools
import shutil
import time
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import arrivals as ar
import fresh
import partners as p
import shelf_rules
import shops
import short_histories as sh
import small_column
import together

import numpy as np
import scipy.cluster.vq as vq

with ar.contextlib.suppress(ImportError):  # as in arrivals.py
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

TODAY = p.NEAR | p.PAIRS | p.SELLERS
LIKELY, FREE, ROOM = p.FIRST_TABLE << 1, 1 << 29, 1 << 30  # bits of a candidate: named by likeness, and seen by the ranker of the second way and of the third
NAMES = "10", "likeness", "likeness by sales"  # the tables, in their order
MORE = "sum of 10", "sum of likeness"


class Side(p.Side):
    """A bundle that marks which candidates the ways' rankers see: 0.7.0's as they stand, and of the others that likeness names the likest first."""

    def one(self, *asked):
        ids, bits, x, own, own_x = super().one(*asked)
        today = np.flatnonzero(bits & TODAY)[: build.RANKER_ROWS]
        others = np.flatnonzero((bits & TODAY == 0) & (bits & LIKELY > 0))
        others = others[np.argsort(-x[others, p.names(NAMES).index(MORE[1])], kind="stable")]
        bits[today] |= FREE | ROOM
        bits[others[: build.RANKER_ROWS - len(today)]] |= FREE
        bits[others] |= ROOM
        return ids, bits, x, own, own_x


class Wide(p.Way):
    """A way whose ranker sees every candidate that its sources mark."""

    def rows(self, bits):
        return np.flatnonzero(bits & self.sources)


ALONE, FILLED, WIDE = OURS = "the column alone", "the free places", "room for all"  # the least code first
WAYS = {ar.KNOWN: ar.COLUMNS, ALONE: p.Way(more=MORE), FILLED: p.Way(FREE, MORE), WIDE: Wide(ROOM, MORE), "the column of D363": ar.LIKENESS}
LIKEST = {"the likest": p.Way(LIKELY, by=MORE[1]), "the likest by sales": p.Way(LIKELY << 1, by="sum of likeness by sales")}
LISTS = ar.TODAY, *WAYS  # whose right items WORK keeps
DAYS = 7, 14, 28, 56  # of the best sellers
SIMPLE = [*LIKEST, *(f"best sellers of {d} days" for d in DAYS), *(p.named_simple(s) for s in p.SIMPLE)]


def tables(b, x):
    """arrivals.tables with the likeness a second time, read by the week's sales."""
    out = ar.tables(b, x)
    how, *both = out["likeness"]
    return out | {"likeness by sales": (how._replace(sold=True), *both)}


class Buyers(p.Sales):
    """p.Sales of how many customers bought each item: a purchase counts while it is the last of its customer and item."""

    def __init__(self, state, days):
        super().__init__(state, days)
        pair = state.ev_item * (state.ev_user.max() + 1) + state.ev_user
        by = np.argsort(pair, kind="stable")
        same = np.flatnonzero(np.diff(pair[by]) == 0)
        self.before, self.after = np.full(len(by), -1), np.full(len(by), len(by))
        self.before[by[same + 1]], self.after[by[same]] = by[same], by[same + 1]

    def to(self, ts):
        lo, hi = np.searchsorted(self.ts, (ts - self.span, ts)).tolist()
        come = self.item[self.hi : hi]
        np.add.at(self.n, come, 1)
        np.subtract.at(self.n, come[self.before[self.hi : hi] >= self.lo], 1)
        np.subtract.at(self.n, self.item[self.lo : lo][self.after[self.lo : lo] >= hi], 1)
        self.lo, self.hi, self.sorted = lo, hi, None
        self.pool = np.union1d(self.pool, come[self.n[come] >= self.least])


def simple(b, x, table):
    """The right items of each of SIMPLE for the requests x, given the table of likeness."""
    rows = b.known + b.week
    y, bm25 = p.simple_right(p.Case(rows, [b.T], True), 0, rows, {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}, True)
    assert y.users == x.users
    state, had = fresh.State(rows, b.ix), {u: set() for u in x.users}
    sellers = [Buyers(state, d) for d in DAYS]
    for u, i, _ in b.known:
        if u in had:
            had[u].add(b.ix[i])
    out = np.zeros((len(x.users), len(LIKEST) + len(DAYS)), int)
    for r in sorted(range(len(x.users)), key=lambda r: x.ts[r]):
        own, ts, hist = had[x.users[r]], x.ts[r], x.hists[r]
        for s in sellers:
            s.to(ts)
        lists = [itertools.islice((i for i in s.best(len(own) + sh.K) if i not in own), sh.K) for s in sellers]
        if len(hist):
            like = np.asarray((.5 ** ((ts - x.times[r]) / fresh.DAY / build.HALF_LIFE)) @ table[hist])
            like[hist] = 0
            named = np.flatnonzero(like > 0)
            both = like[named], like[named] * np.sqrt(1 + state.counts(ts, 7 * fresh.DAY)[named])
            lists = [p.ten(by.astype(np.float32), named).tolist() for by in both] + lists
        else:  # the likest to nothing are what a stranger gets
            lists = [state.best_sellers(ts, 14 * fresh.DAY, sh.K)] * 2 + lists
        out[r] = [len(x.wanted[r].intersection(some)) for some in lists]
    return np.column_stack([out, bm25])


def rarest(b, x):
    """For each request the fewest other customers who had bought an item of its history before the bundle."""
    once = {(u, b.ix[i]) for u, i, _ in b.known}
    buyers = np.bincount([i for _, i in once], minlength=len(b.ix) + 1)
    return np.array([min((int(buyers[i]) - ((u, i) in once) for i in set(hist.tolist())), default=len(once)) for u, hist in zip(x.users, x.hists)])


def tested(way, lessons):
    """The right items in the ten of the requests that teach, by rankers that the other half of them taught (D364's way 4)."""
    columns = way.columns(p.names(NAMES))
    some = [(q.x[at][:, columns], q.y[at], q.ids[at]) for q in lessons[: build.MOST] for at in [way.rows(q.bits)]]
    teach = sum(bool(y.any() and not y.all()) for _, y, _ in some)
    with p.ranker_of([p.names(NAMES)[c] for c in columns]):
        scores = build.unseen_scores(some, len(columns), teach >= build.LEAST) if teach >= build.FEW else [x @ np.pad(build.OF_SMALL, (0, len(columns) - len(build.OF_SMALL))) for x, *_ in some]
    return sum(int(y[np.lexsort((ids, -s))[: sh.K]].sum()) for (_, y, ids), s in zip(some, scores))


def ask(a):
    """What each way and each simple method shows the customers of a bundle that is right, or before the judged weeks the simple methods alone; WORK keeps it."""
    name, k, seed, work = a
    path, judged = work / name / "room" / f"{k}.npz", not tuned(name, k)
    if path.exists():
        return
    began, p.SPAN = time.time(), ar.span(name)
    old, b = (ar.bundle(name, work, start(name, work, k), seed, new) for new in (False, True))
    vecs, both = ar.vectors(name, work, b), tables(b, ar.words_of(ar.said_of(name, work, b)))
    x, shown, rankers, lessons = ar.answers(b, vecs, both, WAYS | LIKEST if judged else {ar.KNOWN: ar.COLUMNS} | LIKEST, Side)
    out = {"users": np.array(x.users), "orders": x.orders}
    if judged:
        as_old = np.array([0, *(b.ix[c] for c in sorted(old.ix, key=old.ix.get))])
        y, today, _ = ar.asked(old, [v[as_old] for v in vecs], ar.tables(old), ar.COLUMNS)
        assert y.users == x.users
        kinds = ar.kinds_of(b)
        out |= {f"right-{n}": kinds(want & set(row) for row, want in zip(rows.tolist(), x.wanted)) for n, rows in enumerate([as_old[today], *(shown[way] for way in WAYS)])}
        out |= {"rarest": rarest(b, x), "tested": np.array([tested(WAYS[way], lessons) for way in (ar.KNOWN, *OURS)] if len(lessons) >= 2 else [0] * 4)}
    if not ar.of_reviews(name):
        out["simple"] = simple(b, x, both["likeness"][2])
    together.save(path, **out)
    print(name, k, f"{len(x.users):,} requests, {out['right-0'].sum() if judged else '-'} right, {rankers[ar.KNOWN].requests} teach, {time.time() - began:.0f} s", flush=True)


# The shops


FIVE, APART, CUT = ("uci", "electronics", "cosmetics", "X5", "jewelry to its end"), "pakistan to its end", "small uci "
SIZES = (100, 300) * 12  # customers of the small shops


def small_shops(work):
    """Cuts the small shops from `uci`, of which no two share a customer."""
    with np.load(work / "uci/orders.npz") as d:
        x = dict(d)
    who, a = np.random.default_rng(1).permutation(np.unique(x["u"])), 0
    for n, size in enumerate(SIZES, 1):
        at, k = work / f"{CUT}{n:02d}", np.isin(x["u"], who[a : a + size])
        a += size
        if not (at / "orders.npz").exists():
            at.mkdir(exist_ok=True)
            shutil.copy(work / "uci/texts.parquet", at)
            np.savez(at / "new.npz", names=x["names"], **{c: x[c][k] for c in "uit"})
            (at / "new.npz").rename(at / "orders.npz")


CODES, CATEGORY = "uci by codes", "small synerise "


def put(at, u, i, t, names, said):
    """Keeps a shop's purchases, a customer, item and moment once, by time, and what its file says of the items, as arrivals.py keeps them."""
    at.mkdir(exist_ok=True)
    t, u, i = np.unique(np.stack([t, u, i]), axis=1)
    pq.write_table(pa.table([pa.array(c, kind) for c, kind in zip(zip(*said), ar.SCHEMA.types)], schema=ar.SCHEMA), at / "texts.parquet")
    np.savez(at / "new.npz", u=u, i=i, t=t, names=np.array(names))
    (at / "new.npz").rename(at / "orders.npz")


def by_code(codes):
    """A name for the codes of an item: each in its place is a word."""
    return " ".join(f"{chr(97 + n % 26)}{n}x{c}" for n, c in enumerate(codes))


def names_as_codes(work):
    """`uci` with the name of each item as 16 codes: its vector by all-MiniLM-L6-v2 in 16 parts, each by the nearest of 256 means."""
    import content

    at = work / CODES
    if (at / "orders.npz").exists():
        return
    said = pq.read_table(work / "uci/texts.parquet").to_pylist()
    vecs = content.codes({n: r["name"] for n, r in enumerate(said)}, len(said), content.Encoder(work / "minilm", 4)).astype(np.float64)
    codes = np.stack([vq.kmeans2(part, 256, seed=1, minit="++")[1] for part in np.split(vecs, 16, axis=1)], 1)
    at.mkdir(exist_ok=True)
    pq.write_table(pa.Table.from_pylist([r | {"name": by_code(row)} for r, row in zip(said, codes.tolist())], schema=ar.SCHEMA), at / "texts.parquet")
    shutil.copy(work / "uci/orders.npz", at)


def synerise(work):
    """The shop, whose step of the price stands for a price of so many halves of a doubling, and up to 100 of its categories with 500 to 2,000 orders, each a shop. What a customer buys on one day is one order."""
    at = work / "unread/synerise"
    bought, said = (pq.read_table(at / f"product_{what}.parquet") for what in ("buy", "properties"))
    names, i = np.unique(bought["sku"].to_numpy(), return_inverse=True)
    u, t = bought["client_id"].to_numpy(), pc.strptime(bought["timestamp"], "%Y-%m-%d %H:%M:%S", "ms").cast(pa.int64()).to_numpy()
    _, day = np.unique(np.stack([u, t // fresh.DAY]), axis=1, return_inverse=True)
    first = np.full(day.max() + 1, np.iinfo(np.int64).max)
    np.minimum.at(first, day, t)
    said = said.take(pc.index_in(pa.array(names), said["sku"].combine_chunks()))
    rows = [(str(n), by_code(name.strip("[]").split()), str(c), "", 2. ** (price / 2), None) for n, name, c, price in zip(names.tolist(), said["name"].to_pylist(), said["category"].to_pylist(), said["price"].to_pylist())]
    if not (work / "synerise/orders.npz").exists():
        put(work / "synerise", u, i, first[day], names.astype(str), rows)
    category = said["category"].to_numpy()[i]
    of, orders = np.unique(np.unique(np.stack([category, day]), axis=1)[0], return_counts=True)
    some = np.random.default_rng(1).permutation(of[(orders >= 500) & (orders <= 2000)])[:100]
    for n, c in enumerate(some.tolist(), 1):
        if not (work / f"{CATEGORY}{n:03d}/orders.npz").exists():
            k = category == c
            mine, i_ = np.unique(i[k], return_inverse=True)
            put(work / f"{CATEGORY}{n:03d}", u[k], i_, first[day][k], names[mine].astype(str), [rows[m] for m in mine.tolist()])


def parts(work):
    """The supplier of machine parts, each with its first price."""
    if (work / "parts/orders.npz").exists():
        return
    rows, said, who = [], {}, {}
    for path in sorted((work / "unread/parts").glob("*.csv")):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                said.setdefault(r["ITEM_ID"], (r["ITEM_ID"], by_code(r["ITEM_DESCRIPTION"].strip("[]").replace(",", " ").split()), "", "", float(r["PRICE_EXACT"].replace(",", ".")), None))
                rows.append((who.setdefault(r["CUSTOMER_ID"], len(who)), r["ITEM_ID"], int(np.datetime64(r["REQUEST_DATE"], "ms").astype(np.int64))))
    names = sorted(said)
    at = {name: n for n, name in enumerate(names)}
    u, i, t = zip(*((u, at[i], t) for u, i, t in rows))
    put(work / "parts", np.array(u), np.array(i), np.array(t), names, [said[name] for name in names])


def start(name, work, k):
    """Where the bundle k begins to serve; those below 0 are the weeks before the first."""
    starts = ar.starts_of(name, work)
    return starts[k] if k >= 0 else starts[0] + k * ar.WEEK


def asked_at(work, half="choose"):
    """Which bundles each shop is asked at: all weeks of D361 in which somebody buys who had bought before, and the four before them, in which the simple methods are tuned; of Amazon's the first and the last. The shops that check are asked in the last 12 weeks, and the supplier in the last 52."""
    if half == "choose":
        of = {"uci": range(-4, 52), "electronics": range(-4, 22), "cosmetics": range(-4, 10), **{part: [n - 4, 2 * n] for n, part in enumerate(ar.PARTS)}, FIVE[4]: range(52), APART: range(52), **{f"{CUT}{n:02d}": range(-4, 52) for n in range(1, len(SIZES) + 1)}}
    elif half == "codes":
        of = {CODES: range(-4, 52)}
    else:
        of = {"synerise": range(-4, 12), "parts": range(-4, 52), **{at.name: range(-4, 12) for at in sorted(work.glob(f"{CATEGORY}*"))}}
    out = {}
    for name, ks in of.items():
        u, _, t = ar.load(work, name)
        first = np.full(int(u.max()) + 1, np.iinfo(np.int64).max)
        np.minimum.at(first, u, t)
        ks = [k for k in ks if k < len(ar.starts_of(name, work))]
        begins = [start(name, work, k) for k in ks]
        out[name] = [k for k, T in zip(ks, begins) if (first[u[slice(*np.searchsorted(t, [T, T + ar.WEEK]))]] < T).any()]
    return out | ({at.name: (0, 3) for some in ("choose", "check") for at in sorted(work.glob(f"{some} *"))} if half == "choose" else {})


def tuned(name, k):
    """Whether a bundle is one at which the simple methods are tuned."""
    return k < (4 if name in (FIVE[4], APART) else 0)


# 0.7.0 as it is released


CROWD, SELLERS = 7, 5  # recommend.Crowd and recommend.Sellers
RELEASED = ar.TODAY, ALONE  # whose right items WORK keeps


class Served(small_column.Served):
    """A bundle as the gateway reads it with the rule of seven (D420 to D422): of a history what seven customers bought, and the best sellers of five."""

    def __init__(self, b, *rest):
        super().__init__(*rest)
        self.state = shelf_rules.State(b.known + b.week, b.ix, p.YEAR)
        self.behind = build.behind(b.known, b.ix) >= CROWD
        bought = np.diff(build.customers_items(b.known, b.ix).indptr)
        self.popular = [i + 1 for i in np.argsort(-bought, kind="stable")[: build.POPULAR_TOP].tolist() if bought[i]]  # popular.npy

    def reads(self, hist, ts):
        return np.array([self.behind[i] and self.state.enough(i, ts, -1, CROWD) for i in hist.tolist()], bool)

    def sellers(self, ts):
        s = self.state
        a, b = np.searchsorted(s.ev_ts, (ts - sh.W, ts))
        c = np.bincount(s.ev_item[a:b][s.before[a:b] < a], minlength=s.n)
        ids = np.flatnonzero(c >= SELLERS)
        self.best_sellers = list(dict.fromkeys(ids[np.argsort(-c[ids], kind="stable")].tolist() + self.popular))
        return np.array(self.best_sellers[: build.POPULAR_CANDIDATES])

    def stranger(self, hist, ts, days):
        self.now(ts)
        return [i for i in self.best_sellers if i not in hist][: sh.K]


def by_onnx(graph):
    """partners.scorer as the gateway has it: ONNX Runtime adds the trees up in float32, and equal sums go by the ID."""
    session = build.session(graph.SerializeToString())
    return lambda x: session.run(["score"], {"features": x})[0]


def released(b, vecs, way=ar.COLUMNS, more={}):
    """The requests of a bundle and the ten items that 0.7.0 shows each, or a way that reads the tables more too."""
    ten, p.scorer = (ar.PARTNERS, *(small_column.table_of(rows, b.ix, build.PARTNERS) for rows in (b.files()[0], b.known))), by_onnx
    return ar.asked(b, vecs, {"10": ten} | more, way, functools.partial(Served, b))


def ask_again(a):
    """What each of RELEASED shows the customers of a bundle that is right, and the simple methods, which ask has counted at the shops that choose; WORK keeps it."""
    name, k, seed, work = a
    path, before = (work / name / where / f"{k}.npz" for where in ("again", "room"))
    if path.exists():
        return
    began, p.SPAN = time.time(), ar.span(name)
    old, b = (ar.bundle(name, work, start(name, work, k), seed, new) for new in (False, True))
    x = p.Asked(p.Case(b.known + b.week, [b.T], True), 0, b.known + b.week, b.ix, True)
    like = tables(b, ar.words_of(ar.said_of(name, work, b)))["likeness"]
    out = {"users": np.array(x.users), "orders": x.orders}
    if before.exists():
        with np.load(before) as d:
            assert d["users"].tolist() == x.users
            out["simple"] = d["simple"]
    else:
        out["simple"] = simple(b, x, like[2])
    if not tuned(name, k):
        vecs, as_old, kinds = ar.vectors(name, work, b), np.array([0, *(b.ix[c] for c in sorted(old.ix, key=old.ix.get))]), ar.kinds_of(b)
        (y, today, _), (z, column, _) = released(old, [v[as_old] for v in vecs]), released(b, vecs, WAYS[ALONE], {"likeness": like})
        assert y.users == x.users == z.users
        out |= {f"right-{n}": kinds(want & set(row) for row, want in zip(rows.tolist(), x.wanted)) for n, rows in enumerate((as_old[today], column))}
        out["rarest"] = rarest(b, x)
    together.save(path, **out)
    print(name, k, f"{len(x.users):,} requests, {time.time() - began:.0f} s", flush=True)


HELD = {"uci": 26, "cosmetics": 5, **{f"{CUT}{n:02d}": 26 for n in range(1, len(SIZES) + 1)}}


def held(work, out):
    """The replay's lists of 0.7.0 against those of bin/gateway on a bundle of build.py, for every request of a week, each at its own moment."""
    text = ["# The replay against the gateway", "", f"`room.py held` at {sh.head()}: the ten items of `/v1/recommend` for every customer who buys in the week after a build and had bought before, at the moment of the first purchase in it, by `build.py`'s bundle and `bin/gateway`, and by the replay that `room.py again` counts.", "",
            "| Shop | Week | Requests | of them with an item in the history that is not read | with nothing that is read | lists that differ |", "|---" * 6 + "|"]
    for name, k in HELD.items():
        at, p.SPAN = work / "held" / name.replace(" ", "-"), ar.span(name)
        shutil.rmtree(at, ignore_errors=True)
        at.mkdir(parents=True)
        b = ar.bundle(name, work, start(name, work, k), 1, False)
        shops.write(at / "orders.csv", b.known)
        try:
            files, names = sh.three_files(at), [None, *sorted(b.ix, key=b.ix.get)]
        except SystemExit:
            text.append(f"| {name} | {k} | none: `split.py` refuses a shop with so few customers who come back | | | |")
            continue
        version = sh.bundle(sh.ROOT, files, at / "bundle", "Shop", **sh.SHOP)
        with gzip.open(at / "week.csv.gz", "wt", newline="") as f:
            csv.writer(f).writerows([("user_id", "parent_asin", "rating", "timestamp"), *((u, i, 1, t) for u, i, t in b.week)])
        x, shown, _ = released(b, ar.vectors(name, work, b))
        got = sh.answers(sh.ROOT, at, version, [*(files / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")), at / "week.csv.gz"], list(zip(x.users, x.ts)), ("-cache-size", "0"))
        side = Served(b, np.zeros((len(b.ix) + 1, 1), np.float32), 1, None, {})
        read = [side.reads(h, ts) for h, ts in zip(x.hists, x.ts)]
        differ = [r for r, (row, one) in enumerate(zip(shown.tolist(), got)) if [names[i] for i in row if i] != one]
        text.append(f"| {name} | {k} | {len(got):,} | {sum(not r.all() for r in read):,} | {sum(not r.any() for r in read):,} | {len(differ)} |")
        print(text[-1], [(x.users[r], [names[i] for i in shown[r]], got[r]) for r in differ[:2]], flush=True)
    sh.write(out, text)


# The choice


class Found:
    """What is right for the requests of a shop, of ask's lists or of ask_again's: right[request, list, how often the item had been bought], and best, the simple method that found most in the weeks before."""

    def __init__(self, work, asked, where="room"):
        self.lists = {"room": LISTS, "again": RELEASED}[where]
        rows = {name: {k: dict(np.load(work / name / where / f"{k}.npz")) for k in ks} for name, ks in asked.items()}
        judged = [d for name, some in rows.items() for k, d in some.items() if not tuned(name, k)]
        self.right = np.concatenate([np.stack([d[f"right-{n}"] for n in range(len(self.lists))], 1) for d in judged])
        self.orders, self.rarest = (np.concatenate([d[what] for d in judged]) for what in ("orders", "rarest"))
        self.users = np.concatenate([np.char.add(f"{name} ", d["users"]) for name, some in rows.items() for k, d in some.items() if not tuned(name, k)]).tolist()
        if where == "room":
            kept = np.concatenate([np.repeat(d["tested"][None], len(d["users"]), 0) for d in judged])
            self.guarded = {way: np.where((kept[:, n] >= 1.01 * kept[:, 0]) & (kept[:, n] > 0), LISTS.index(way), LISTS.index(ar.KNOWN)) for n, way in enumerate(OURS, 1)}  # way 4: the list that each request gets
        if "simple" in judged[0]:
            before = sum(d["simple"].sum(0) for name, some in rows.items() for k, d in some.items() if tuned(name, k))
            self.best = SIMPLE[int(before.argmax())]
            self.simple = np.concatenate([d["simple"][:, before.argmax()] for d in judged])

    def only(self, some):
        """The same for some of the requests."""
        part = copy.copy(self)
        for what in ("right", "orders", "rarest", "users", "simple"):
            setattr(part, what, np.array(getattr(self, what))[some])
        return part

    def of(self, way, kinds=slice(None)):
        """The right items of each request by a way, or by "way, tested", or by the simple method."""
        if way == "simple":
            return self.simple.astype(float)
        name, _, test = way.partition(", ")
        n = self.guarded[name] if test else np.full(len(self.right), self.lists.index(name))
        return self.right[np.arange(len(n)), n][:, kinds].sum(1).astype(float)

    def change(self, way, over=ar.TODAY, some=slice(None), kinds=slice(None)):
        """The change of a way's right items for some of the requests, over all of those of another: its value and draws of it."""
        x = [self.of(way, kinds)[some], self.of(over, kinds)[some], self.of(over)[some]]
        users, *means = np.array(self.users)[some].tolist(), *(c.mean() for c in x)
        drawn = sh.resampled(x, users)
        return (means[0] - means[1]) / means[2], (drawn[:, 0] - drawn[:, 1]) / drawn[:, 2]


def mean(changes):
    return tuple(np.mean([c[j] for c in changes], 0) for j in (0, 1))


def lost(c, of=1):
    """Whether a change is a loss of 1% or more for certain, of so many that share one chance in ten."""
    return c[0] <= -ar.SIZE_OF and np.percentile(c[1], 100 - 10 / of) < 0


def wins(c, size=0):
    return c[0] >= size and np.percentile(c[1], 2.5) > 0


def by_groups(shops_, way):
    """The change of a way at each shop: of all customers, of those with one order, of those with several, and of the items bought more often, over all right items."""
    out = {}
    for name, v in shops_.items():
        out |= {(name, "all"): v.change(way), (name, "with one order"): v.change(way, some=v.orders == 1), (name, "with several"): v.change(way, some=v.orders > 1), (name, "items bought more often"): v.change(way, kinds=slice(2, None))}
    return out


def losses(changes):
    """The line of the rule that nobody loses 1% or more for certain."""
    those = [f"{name}, {who} {ar.said(*c)}" for (name, who), c in changes.items() if lost(c, len(changes))]
    return "loses for certain", "; ".join(those) or "nowhere", not those


def lines_of(x, small, way):
    """What a way has to hold to be chosen, and its mean gain."""
    changes, few = by_groups(x, way), small.change(way)
    gain, over = mean([changes[name, "all"] for name in FIVE]), mean([x[name].change(way, "simple") for name in FIVE])
    return [losses(changes), ("over 0.7.0, the mean of five", ar.said(*gain), wins(gain, .02)), ("at `uci`", ar.said(*changes["uci", "all"]), changes["uci", "all"][0] >= .02),
            ("over the strongest simple method, the mean of five", ar.said(*over), wins(over)), ("the small shops together", ar.said(*few), not lost(few))], gain[0]


def taken(held, gains, without=()):
    """The way with the least code that holds every line but those without, and has three quarters of the gain of the best that does."""
    left = [way for way in held if all(ok for n, ok in enumerate(held[way]) if n not in without)]
    return next((way for way in left if gains[way] >= .75 * max(gains[w] for w in left)), None)


def tables_of(shops_):
    """What the lists of each shop find, whatever the rule asks."""
    lists = next(iter(shops_.values())).lists
    ways, ours = lists[1:], [way for way in OURS if way in lists]
    text = ["| Shop | Requests | 0.7.0 | the strongest simple method | " + " | ".join(ways) + " | the simple method | which it is |", "|---" * (len(ways) + 6) + "|"]
    for name, v in shops_.items():
        simple_ = [f"{v.simple.mean() * 100:.2f}", ar.said(*v.change("simple")), v.best] if hasattr(v, "simple") else [""] * 3
        text.append(f"| {name} | {len(v.right):,} | {v.of(ar.TODAY).mean() * 100:.2f} | {simple_[0]} | " + " | ".join(ar.said(*v.change(way)) for way in ways) + f" | {simple_[1]} | {simple_[2]} |")
    text += ["", "## By how often the items had been bought before the bundle, right of 100 requests", "", "| Shop | Way | never | 1 to 4 times | more often |", "|---" * 5 + "|"]
    text += [f"| {name} | {way} | " + " | ".join(f"{c:.3f}" for c in v.right[:, n].mean(0) * 100) + " |" for name, v in shops_.items() for n, way in enumerate(lists)]
    text += ["", "## By the rarest item of the history: how many other customers had bought it", "", "| Shop | Others | Requests | 0.7.0 | " + " | ".join(ours) + " |", "|---" * (len(ours) + 4) + "|"]
    for name, v in shops_.items():
        for who, some in {"0 to 2": v.rarest <= 2, "3 to 5": (v.rarest > 2) & (v.rarest <= 5), "more": v.rarest > 5}.items():
            if some.any():
                text.append(f"| {name} | {who} | {some.sum():,} | {v.of(ar.TODAY)[some].mean() * 100:.2f} | " + " | ".join(ar.said(*v.change(way, some=some)) if v.of(ar.TODAY)[some].any() else "" for way in ours) + " |")
    return text


HOW = "Right items are those of ten, for 100 requests; a change is over 0.7.0 with its 95% interval."


def choose(work, out, slow):
    """D364's choice."""
    at = asked_at(work)
    shops_ = {name: Found(work, {part: at[part] for part in (ar.PARTS if name == "X5" else [name])}) for name in (*FIVE, APART)}
    small, amazon = Found(work, {name: ks for name, ks in at.items() if name.startswith(CUT)}), {name: Found(work, {name: ks}) for name, ks in at.items() if ar.of_reviews(name)}
    rule = {way: lines_of(shops_, small, way) for way in OURS if way not in slow}
    held, gains = {way: [ok for *_, ok in lines] for way, (lines, _) in rule.items()}, {way: gain for way, (_, gain) in rule.items()}
    one = taken(held, gains)
    if one is None and (would := taken(held, gains, (0,))):  # way 4 may mend a loss
        rule[f"{would}, tested"] = lines_of(shops_, small, f"{would}, tested")
        one = f"{would}, tested" if all(ok for *_, ok in rule[f"{would}, tested"][0]) else None
    sh.write(out, ["# Room for the column of likeness: the choice", "", f"`room.py choose` at {sh.head()}. {HOW}", "", "## The rule", "", f"Too slow: {', '.join(slow) or 'none'}.", "",
                   "| Way | Line | | holds |", "|---" * 4 + "|", *(f"| {way} | {what} | {value} | {'yes' if ok else '**no**'} |" for way, (lines, _) in rule.items() for what, value, ok in lines), "", f"**Taken: {one or 'none'}.**", "", "## The shops", "", *tables_of({**shops_, "24 small shops": small, **amazon})])


def again(work, out):
    """The rule of the choice for the 0.7.0 that is released and the column on it (D366)."""
    at = asked_at(work)
    shops_ = {name: Found(work, {part: at[part] for part in (ar.PARTS if name == "X5" else [name])}, "again") for name in (*FIVE, APART)}
    small = Found(work, {name: ks for name, ks in at.items() if name.startswith(CUT)}, "again")
    lines, _ = lines_of(shops_, small, ALONE)
    sh.write(out, ["# The column of likeness on the 0.7.0 that is released", "", f"`room.py again` at {sh.head()}: 0.7.0 reads of a history only what seven customers bought, and the column reads all of it. {HOW}", "", "| Line | | holds |", "|---" * 3 + "|", *(f"| {what} | {value} | {'yes' if ok else '**no**'} |" for what, value, ok in lines), "",
                   f"**The check {'may be opened' if all(ok for *_, ok in lines) else 'stays shut'}.**", "", "## The shops", "", *tables_of({**shops_, "24 small shops": small})])


# The check


def codes(work, way, out):
    """Whether names as codes can speak for names: what a way gains at `uci` by either."""
    x = {"by words": Found(work, {"uci": asked_at(work)["uci"]}), "by codes": Found(work, asked_at(work, "codes"))}
    gains = {how: v.change(way) for how, v in x.items()}
    share = gains["by codes"][0] / gains["by words"][0]
    sh.write(out, ["# Names as codes, at `uci`", "", f"`room.py codes` at {sh.head()}, of the way \"{way}\". {HOW}", "", "| Names | Change |", "|---|---|", *(f"| {how} | {ar.said(*c)} |" for how, c in gains.items()), "",
                   f"The codes keep {share:.0%} of the gain, so the check {'may be opened' if share >= .5 else 'stays shut'}."])


def check(work, out):
    """D364's check of the way that was taken, on the 0.7.0 of D366. Beside the rule stand Synerise's customers with an even ID alone (D368)."""
    at, way = asked_at(work, "check"), ALONE
    x = {name: Found(work, {name: at[name]}, "again") for name in ("synerise", "parts")}
    x["the small shops"] = Found(work, {name: ks for name, ks in at.items() if name.startswith(CATEGORY)}, "again")
    gain, over = x["synerise"].change(way), x["synerise"].change(way, "simple")
    few, behind = x["the small shops"].change(way), {name: (v.change(ar.TODAY, "simple"), v.change(way, "simple")) for name, v in x.items()}
    behind = {name: both for name, both in behind.items() if np.percentile(both[0][1], 97.5) < 0}
    held = [("over 0.7.0 at synerise", ar.said(*gain), wins(gain, .02)), ("over the strongest simple method there", ar.said(*over), wins(over)),
            losses(by_groups({"synerise": x["synerise"]}, way) | {(name, "all"): x[name].change(way) for name in ("parts", "the small shops")}), ("the small shops together", ar.said(*few), few[0] >= 0),
            ("behind the simple method where 0.7.0 is for certain, then and now", "; ".join(f"{name} {ar.said(*a)}, {ar.said(*b)}" for name, (a, b) in behind.items()) or "nowhere", all(b[0] > a[0] for a, b in behind.values()))]
    sh.write(out, ["# Room for the column of likeness: the check", "", f"`room.py check` at {sh.head()}, of the way \"{way}\" on the 0.7.0 that is released. {HOW}", "", "| Line | | holds |", "|---" * 3 + "|", *(f"| {what} | {value} | {'yes' if ok else '**no**'} |" for what, value, ok in held), "",
                   f"**{'Every line holds' if all(ok for *_, ok in held) else 'Refused'}.**", "", "## The shops", "", *tables_of(x | {"synerise, even IDs alone": x["synerise"].only([int(who.split()[-1]) % 2 == 0 for who in x["synerise"].users])})])


# The weights of small shops, at those of the check (D476)

BM25 = 30, 14, .5  # the simple method that was the strongest there


def both_weights(a):
    """Of a bundle of a small shop: its name, the customers, for each whether 0.7.0 reads anything of theirs and the right items by the weights of small shops, by the shop's own, drawn to the general ones as in 0.6.1, and by BM25 of the whole history and of what 0.7.0 reads of it, and whether the lists of both weights are the same."""
    name, k, seed, work = a
    p.SPAN = ar.span(name)
    old, b = (ar.bundle(name, work, start(name, work, k), seed, new) for new in (False, True))
    vecs, few, shown = [v[[0, *(b.ix[c] for c in sorted(old.ix, key=old.ix.get))]] for v in ar.vectors(name, work, b)], build.FEW, []
    for build.FEW in (0, few):
        x, ten, _ = released(old, vecs)
        shown.append(ten)
    side, rows = Served(old, vecs[1], build.BASELINE_ALS["regularization"], None, {}), old.known + old.week
    names = sorted({i for _, i, _ in rows})
    at = np.array([0, *(old.ix.get(i, 0) for i in names)])
    bm25 = [p.simple_right(p.Case(rows, [old.T], True), 0, rows, {i: n for n, i in enumerate(names, 1)}, True, reads)[1][:, p.SIMPLE.index(BM25)] for reads in (None, lambda hist, ts: side.reads(at[hist], ts))]
    return name, x.users, np.array([[side.reads(h, ts).any() for h, ts in zip(x.hists, x.ts)], *([len(want & set(row)) for want, row in zip(x.wanted, ten.tolist())] for ten in shown[::-1]), *bm25]), (shown[0] == shown[1]).all()


def told(got):
    """Whether the weights of small shops stay by the line of D476, and the tables, of what both_weights says of the bundles. A customer who stands in several shops counts once, with all requests of theirs."""
    users = [u for _, some, *_ in got for u in some]
    read, small, own, whole, seven = np.concatenate([x for _, _, x, _ in got], 1).astype(int)
    drawn = sh.resampled([small, own, whole, seven], users).T
    loss, *simple_ = ((a.sum() / b.sum() - 1, drawn[n] / drawn[m] - 1) for a, b, n, m in ((small, own, 0, 1), (whole, small, 2, 0), (seven, small, 3, 0)))
    same = {name: all(alike for other, *_, alike in got if other == name) for name, *_ in got}
    return not np.percentile(loss[1], 97.5) < 0, [
        f"{len(got)} bundles of {len(same)} shops, {len(users):,} requests of {len(set(users)):,} customers. 0.7.0 reads something of the history of {read.sum():,} of them, {read.mean():.1%}.", "",
        "| The weights of 0.7.0's ranker | Right items | Change |", "|---|---:|---|", f"| the shop's own, as in 0.6.1 | {own.sum():,} | |", f"| those of small shops | {small.sum():,} | {ar.said(*loss)} |", "", f"All lists are the same by both at {sum(same.values())} of the shops.", "",
        "## The simple method under the same rule", "", "| List | Right items | Over 0.7.0 |", "|---|---:|---|", f"| 0.7.0, with the weights of small shops | {small.sum():,} | |", *(f"| {p.named_simple(BM25)}, of {what} | {a.sum():,} | {ar.said(*c)} |" for what, a, c in zip(("the whole history", "what seven customers bought"), (whole, seven), simple_))]


def weights(work, out, jobs):
    """D476's count."""
    with ProcessPoolExecutor(jobs) as pool:
        stay, text = told(list(pool.map(both_weights, [(name, k, k % 3 + 1, work) for name, ks in asked_at(work, "check").items() if name.startswith(CATEGORY) for k in ks if not tuned(name, k)])))
    sh.write(out, ["# The weights of small shops, at shops that nobody had read", "", f"`room.py weights` at {sh.head()}, by the line of docs/DECISIONS.md, D476: the released 0.7.0 at the small shops of the check, with the same candidates and two sets of weights. Right items are those of ten, and a change has its 95% interval over {sh.RESAMPLES:,} draws of the customers.", "", f"**By the line the weights {'stay' if stay else 'go out'}.**", "", *text])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("step", choices=("ask", "choose", "codes", "held", "again", "check", "weights"))
    a.add_argument("work", type=pathlib.Path)
    a.add_argument("rest", nargs="+")
    a.add_argument("--jobs", type=int, default=3)
    a = a.parse_args()
    if a.step == "choose":
        return choose(a.work, pathlib.Path(a.rest[0]), a.rest[1:])
    if a.step == "codes":
        return codes(a.work, a.rest[0], pathlib.Path(a.rest[1]))
    if a.step == "weights":
        return weights(a.work, pathlib.Path(a.rest[0]), a.jobs)
    if a.step != "ask":
        return {"held": held, "again": again, "check": check}[a.step](a.work, pathlib.Path(a.rest[0]))
    half, = a.rest
    for make in {"choose": [small_shops], "codes": [names_as_codes], "again": [], "check": [synerise, parts]}[half]:
        make(a.work)
    at = asked_at(a.work, "choose" if half == "again" else half)
    todo = [(name, k, k % 3 + 1, a.work) for name, ks in at.items() if half != "again" or not ar.of_reviews(name) for k in ks]
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=20) as pool:
        list(pool.map(ask if half in ("choose", "codes") else ask_again, todo))


if __name__ == "__main__":
    main()
