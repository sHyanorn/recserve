"""What a shop that sends no purchases loses between two rounds, and from when on its 14 days count (docs/DECISIONS.md, D463).

usage: between.py lose|rules|days|gateway WORK [--shop NAME...] [--jobs N]
       between.py table WORK OUT

A study in this process: nothing of the product is changed. WORK/auto has the orders as own_auto.py lines puts them there, of the shops before their
validation cuts, and WORK gets what the steps count. The same command goes on after a stop.

A bundle is made of a shop's orders before a moment. So many days later, AGES, those are asked for who buy in the week from then on and had bought before. The
gateway holds the orders of the export alone, as where a shop sends nothing, or those since then too. lose counts the right items among ten of both and
gives the first, one after another, what the second reads besides. rules counts the ways to say where the 14 days begin, and days the days between those
of AGES. gateway holds the lists of this replay against those of bin/gateway. table writes the sums to OUT.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import functools
import json
import os
import pickle
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

import build  # first: it limits BLAS to one thread before numpy loads
import bundle_age as ba
import own
import own_auto as oa
import pages_people as people
import shelf_rules as rules
import short_histories as sh
import small_shops as ss
import together

import numpy as np

DAY, WEEK, K = ba.DAY, 7 * ba.DAY, 10
AGES, BETWEEN = (0, 1, 3, 5, 7, 10, 14, 21, 28), (2, 4, 6, 8, 9, 11, 12, 13)
RULE = rules.RULES["gate 7 in all, floor 5, taught without"]  # what the gateway of 0.7.0 reads
CROWD, SELLERS, POPULAR = RULE.others, RULE.floor, build.POPULAR_TOP
STARTS = {"uci": (0, 28, 15), "electronics": (0, 14, 10), "cosmetics": (0, 7, 4), oa.GROCERY: (0, 7, 4)}  # the bundles: days from a case's first period, days between two, how many
ASKED, OTHERS = 1000, 300  # the most customers asked for at a moment, and at a small shop the most of those of the whole shop beside its own
SMALL, SEEDS = rules.SMALL, range(12, 32)  # orders of a small shop and the seeds of those cut from each
SHOPS = [f"{name}@{k}" for name, (*_, n) in STARTS.items() for k in range(n)] + [f"{name} small {k}" for name in oa.SHOPS for k in SEEDS]


class Shop(NamedTuple):
    known: list  # the orders of the export
    every: list  # those and the ones of the 28 days since
    whole: list  # the same of all who are asked for, and what they buy in the week after
    end: int  # the moment of the export
    mine: set  # the customers of a small shop, or none


def shop_of(work, name):
    """The orders of a shop of SHOPS, or None where the split refuses them."""
    base, _, seed = name.replace("@", " @ ").partition(" ")
    kind, n = seed.split()
    c = oa.case(base, work / "auto")
    first, step, of = STARTS[base]
    T = c.starts[0] + (first + step * (int(n) % of)) * DAY
    rows = [r for r in c.rows if T - ba.EXPORT <= r[2] < T + 5 * WEEK]
    known, every, mine = [r for r in rows if r[2] < T], [r for r in rows if r[2] < T + 4 * WEEK], set()
    if kind == "small":
        old = {u for u, *_ in known}
        mine = {u for u, *_ in people.cut(known, SMALL, int(n))}
        new = sorted({u for u, *_ in every} - old)  # who come since, as many of each hundred as of the others
        mine |= {u for u, x in zip(new, np.random.default_rng((int(n), SMALL)).random(len(new))) if x < len(mine) / len(old)}
        known, every = [r for r in known if r[0] in mine], [r for r in every if r[0] in mine]
        if ss.known_customers(known) < build.GOLDEN_CASES:
            return None
    return Shop(known, every, rows, T, mine)


class Bundle:
    """What build.main makes of the orders of an export, and the gateway reads of it."""

    def __init__(self, known):
        self.shop = shop = rules.Shop(known)
        self.ix, older = shop.ix, shop.older
        self.raw, vecs, lessons = [None, *self.ix], shop.vectors(True, 0), {}
        m, sources = build.fold_in_matrix(vecs, rules.REG), functools.lru_cache(8)(lambda ts: build.streamed(shop.state, ts, sh.W, True))
        queries = build.ranker_queries(vecs, sources, dict.fromkeys(u for u, *_ in older), shop.labels, self.ix, lambda h: build.unit(build.fold_in(m, vecs, h)),
                                       build.retained(older, self.ix, shop.state.retention), build.MOST, lessons, build.bought_again(older, self.ix), build.partner_table(older, self.ix))
        lessons, trees = list(lessons.values()), len(queries) >= build.LEAST if len(queries) >= build.FEW else None
        graph, self.stats = build.train_ranker(list(queries.values()), len(rules.NAMES), trees)
        self.own = build.own_weights(lessons, build.unseen_scores(lessons, len(rules.NAMES), trees), build.OWN_GENERAL)
        self.ranker, self.vecs = graph.SerializeToString(), shop.vectors(False, 0)

    def __getstate__(self):
        return {k: v for k, v in self.__dict__.items() if k in ("own", "ranker", "vecs", "stats")}

    def ready(self, known):
        """The rest, which is not kept with it."""
        self.state = rules.State(known, ix := {i: n for n, i in enumerate(sorted({i for _, i, _ in known}), 1)})
        self.ix, self.raw = ix, [None, *ix]
        self.model, self.again, self.behind = rules.Model(RULE, known, ix, self.vecs).served(), build.bought_again(known, ix), build.behind(known, ix)
        self.popular, self.sess, self.end = by_customers(self.state, 0, 1 << 62, 1)[:POPULAR], build.session(self.ranker), known[-1][2]
        return self


def bundle_of(work, name, known):
    """The bundle of a shop, made once."""
    path = work / "bundles" / f"{name}.pickle"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.with_suffix(".new").write_bytes(pickle.dumps(Bundle(known)))
        path.with_suffix(".new").rename(path)
    return pickle.loads(path.read_bytes()).ready(sorted(known, key=lambda r: r[2]))


def by_customers(state, since, ts, least):
    """The items that so many customers bought in [since, ts), those of the most first."""
    a, b = np.searchsorted(state.ev_ts, [since, ts])
    c = np.bincount(state.ev_item[a:b][state.before[a:b] < a], minlength=state.n)
    ids = np.flatnonzero(c >= least)
    return ids[np.lexsort((ids, -c[ids]))].tolist()


class Live:
    """What a gateway with the bundle reads at ts of a state whose 14 days, and the last three of them, begin as for a request at since, in the form that rules.Model asks for."""

    def __init__(self, bundle, state, ts, since=None):
        self.bundle, self.state, self.ts, self.since, self.first_ts = bundle, state, ts, since or ts, bundle.state.first_ts
        self.best = list(dict.fromkeys(by_customers(state, self.since - sh.W, ts, SELLERS) + bundle.popular))
        self.counts = [self.lines(w) for w in (sh.W, build.RECENT)]
        self.row = functools.cache(lambda i: state.partners(i, ts, build.COOC_TOP))
        self.read = functools.cache(lambda i: bundle.behind[i] >= CROWD and state.enough(i, ts, -1, CROWD))

    def lines(self, w):
        a, b = np.searchsorted(self.state.ev_ts, [self.since - w, self.ts])
        return np.bincount(self.state.ev_item[a:b], minlength=self.state.n)

    def selling(self, *_):
        return self.best[: build.POPULAR_CANDIDATES], *self.counts

    def row_by(self, i, *_):
        return self.row(i)

    def enough(self, i, *_):
        return self.read(i)

    def but(self, **more):
        """The same with some of it from elsewhere."""
        other = object.__new__(Live)
        other.__dict__ = self.__dict__ | more
        return other


def listed(b, live, hist, times, ts):
    """The ten items without `own` and with "auto" for a history, as recommend.compute picks them, and the scores of those that the ranker and own.npy scored."""
    hist, times = np.asarray(hist, np.int64), np.asarray(times, np.int64)
    seen = set(hist.tolist())
    best = [i for i in live.best[: len(seen) + 2 * K] if i not in seen]
    ids, (mine, own_x), x, read = b.model.ask(live, hist, times, ts, again=b.again) if len(hist) else ([], ([], None), None, False)
    if not read:
        often = sorted(seen, key=lambda i: (-(hist == i).sum(), -np.flatnonzero(hist == i)[-1]))[: K // 2 if b.own is not None else 0]
        return best[:K], [*often, *best][:K], {}
    scores = b.sess.run(["score"], {"features": x})[0].astype(np.float64) if len(ids) else np.zeros(0)
    by = np.lexsort((ids, -scores))
    new, scores, n = list(dict.fromkeys([*ids[by[:K]].tolist(), *best]))[:K], scores[by], 0
    scored = dict(zip(ids[by[:K]].tolist(), scores[:K].tolist()))
    if b.own is None:
        return new, new, scored
    *w, times_bought, again, bias = b.own.astype(np.float64)
    likely, last = times_bought * own_x[:, -2] + bias + again * own_x[:, -1], np.array([times[hist == i][-1] for i in mine])
    for weight, column in zip(w, own_x.T):  # one after another, as bundle.OwnHits adds them, or a tie has another order
        likely += weight * column
    by = np.lexsort((mine, -last, -likely))
    while n < min(K, len(mine)) and (K - n > len(scores) or likely[by[n]] > scores[K - n - 1]):
        n += 1
    return new, [*mine[by[:n]].tolist(), *new[: K - n]], scored | dict(zip(mine[by[:n]].tolist(), likely[by[:n]].tolist()))


class Moment(NamedTuple):
    """Those who are asked for at a moment, and what is known of them."""

    ts: int
    users: list
    wanted: dict  # what they buy in the week
    had: dict  # what they had bought


def moment(shop, ts, seed):
    wanted, had = defaultdict(set), defaultdict(set)
    for u, i, t in shop.whole:
        if t < ts:
            had[u].add(i)
        elif t < ts + WEEK:
            wanted[u].add(i)
    rng, users = np.random.default_rng((seed, ts // DAY)), sorted(wanted.keys() & had.keys())
    own = [u for u in users if u in shop.mine] if shop.mine else users
    some = lambda users, n: sorted(rng.permutation(users)[:n].tolist())
    return Moment(ts, some(own, ASKED) + (some(sorted(set(users) - set(own)), OTHERS) if shop.mine else []), wanted, had)


def histories(rows, ix, users):
    """together.timed of those who are asked for, with nothing for whom the rows do not know."""
    of = together.timed([r for r in rows if r[0] in users], ix)
    had = {u for u, *_ in rows} & users
    return lambda u, ts: of(u, ts)[:2] if u in had else ([], [])


def right(m, u, items, raw):
    """How many of the items the customer buys in the week and never had, and how many they buy then."""
    got = {raw[i] for i in items} & m.wanted[u]
    return len(got - m.had[u]), len(got)


def counted(a):
    """Counts a step for one shop: for each age and system a row for each customer, of the right items without `own`, new and all, and with "auto"."""
    step, work, name = a
    out, began = work / step / f"{name}.npz", time.time()
    if out.exists() or (shop := shop_of(work, name)) is None:
        return
    b, arrays = bundle_of(work, name, shop.known), {}
    sent = rules.State(shop.every, b.ix)
    for age in BETWEEN if step == "days" else AGES:
        m = moment(shop, shop.end + age * DAY, 1)
        if not m.users:
            continue
        past = [histories([r for r in shop.whole if r[2] < ts], b.ix, set(m.users)) for ts in (shop.end, m.ts)]
        for system, x in STEPS[step](b, shop, sent, m, past).items():
            arrays[f"{age}/{system}"] = np.array(x)
        arrays[f"{age}/user"] = np.array(m.users)
        arrays[f"{age}/of"] = np.array([[len(m.wanted[u] - m.had[u]), len(m.wanted[u]), len(past[0](u, m.ts)[0]), len(past[1](u, m.ts)[0])] for u in m.users])
    together.save(out, stats=np.array([b.stats["requests"], b.own is not None, len(shop.known), len(b.ix)]), **arrays)
    print(step, name, b.stats["model"], b.stats["requests"], f"{sum(len(v) for k, v in arrays.items() if k.endswith('/user')):,} asked, {time.time() - began:.0f} s", flush=True)


def asked(b, m, live, past, ts=None):
    """The right items of each customer by a system."""
    out = []
    for u in m.users:
        new, auto, _ = listed(b, live, *past(u, m.ts), ts or m.ts)
        out.append((*right(m, u, new, b.raw), *right(m, u, auto, b.raw)))
    return out


def sellers(b, m, best, past):
    """The right items of the ten best sellers, the new ones of a list without what the customer had bought."""
    out = []
    for u in m.users:
        had = set(np.asarray(past(u, m.ts)[0], int).tolist())
        out.append((right(m, u, [i for i in best[: len(had) + K] if i not in had][:K], b.raw)[0], right(m, u, best[:K], b.raw)[1]))
    return out


def lose(b, _, sent, m, past):
    unsent, full = Live(b, b.state, m.ts), Live(b, sent, m.ts)
    pairs = {"row": full.row, "read": full.read}
    ways = {"nothing sent": (unsent, past[0]), "sent": (full, past[1]),
            "best sellers": (unsent.but(best=full.best), past[0]), "counts": (unsent.but(counts=full.counts), past[0]), "pairs": (unsent.but(**pairs), past[0]), "own purchases": (unsent, past[1]),
            "best sellers, counts": (unsent.but(best=full.best, counts=full.counts), past[0]), "best sellers, counts, pairs": (full, past[0])}
    return {name: asked(b, m, *way) for name, way in ways.items()} | {
        "best sellers of the day": sellers(b, m, full.best, past[1]), "best sellers at the export": sellers(b, m, Live(b, b.state, b.end + 1).best, past[0]),
        "best sellers, nothing sent": sellers(b, m, unsent.best, past[0])}


def five_since(state, end, ts):
    """Whether so many customers have bought since the export's last order that the 14 days count from ts, else from that order."""
    a, b = np.searchsorted(state.ev_ts, [end, ts])
    return ts if len(np.unique(state.ev_user[a:b])) >= SELLERS else min(end, ts)


def newest(state, end, ts):
    """From the newest order known."""
    return int(state.ev_ts[np.searchsorted(state.ev_ts, ts) - 1]) + 1


def fifth_last(state, end, ts):
    """From the last order of the customer who is fifth from the end, if that is a day old."""
    last = {}
    for k in range(int(np.searchsorted(state.ev_ts, ts)) - 1, -1, -1):
        last.setdefault(state.ev_user[k], int(state.ev_ts[k]) + 1)
        if len(last) == SELLERS:
            break
    return ts if min(last.values()) > ts - DAY else min(last.values())


def half(state, end, ts):
    """From ts if since the export at least half as many lines a day have come as in its last 14 days, else from its end."""
    lo, a, b = np.searchsorted(state.ev_ts, [end - sh.W, end, ts])
    return ts if (b - a) * sh.W >= (a - lo) * (ts - end) / 2 else min(end, ts)


def half_full(state, end, ts):
    """From ts if the 14 days before it hold at least half as many lines as the export's last 14 days, else from its end."""
    a, b, c, d = np.searchsorted(state.ev_ts, [end - sh.W, end, ts - sh.W, ts])
    return ts if (d - c) * 2 >= b - a else min(end, ts)


FROM = {"0.7.0": lambda state, end, ts: ts, "five since": five_since, "newest": newest, "fifth last": fifth_last, "half": half, "half full": half_full}  # the moment from which the 14 days count back
SHARES = .05, .2  # of the orders since the export, which a till beside the web shop sends
TESTED = 3, 7, 14, 21  # the ages at which a few orders are known, or a part of them


def rules_(b, shop, sent, m, past):
    """The ways to read the live state where nothing was sent, then the rules for where the 14 days begin with nothing sent, with all, with a few orders and with a part of them."""
    ts, end = m.ts, min(b.end + 1, m.ts)
    unsent, early, first = Live(b, b.state, ts), Live(b, b.state, ts, end), np.minimum(b.state.first_ts, end)
    out = {"best sellers alone": asked(b, m, unsent.but(best=early.best), past[0])}
    for window, live in (("", unsent), ("window", early)):
        for age, at in (("", ts), ("age", end)):  # until when an item's days count, and what the customer's purchases weigh
            for weights, now in (("", ts), ("weights", end)):
                out[", ".join(filter(None, (window, age, weights))) or "0.7.0"] = asked(b, m, live.but(first_ts=first + now - at), past[0], now)
    out["list where empty"] = out["0.7.0" if unsent.counts[0].any() else "best sellers alone"]

    def by(what, state, history):
        known = {}
        for rule, of in FROM.items():
            if (since := of(state, b.end + 1, ts)) not in known:
                known[since] = asked(b, m, Live(b, state, ts, since), history)
            out[f"{what}, {rule}"] = known[since]
            out[f"{what}, {rule}, from"] = [(ts - since) / DAY]
    by("nothing sent", b.state, past[0])
    by("sent", sent, past[1])
    new = [r for r in shop.every if shop.end <= r[2] < ts]
    if (ts - shop.end) // DAY in TESTED:
        by("one test order", rules.State(shop.known + [("a test order", b.raw[b.popular[0]], ts - DAY // 24)], b.ix), past[0])
        last = set(sorted({(t, u) for u, _, t in new})[-10:])
        few = {"ten orders": [r for r in new if (r[2], r[0]) in last], "the last day sent": [r for r in new if r[2] >= ts - DAY]}
        for share in SHARES:  # the lines of an order together
            few[f"{share:.0%} sent"] = [r for r in new if np.random.default_rng([r[2] % (1 << 32), len(r[0]), *r[0].encode()]).random() < share]
        for what, sends in few.items():
            by(what, rules.State(shop.known + sends, b.ix), histories([r for r in shop.whole if r[2] < shop.end] + sends, b.ix, set(m.users)))
    return out


def days(b, _, sent, m, past):
    unsent, full = Live(b, b.state, m.ts), Live(b, sent, m.ts)
    out = {"nothing sent": asked(b, m, unsent, past[0]), "window": asked(b, m, Live(b, b.state, m.ts, b.end + 1), past[0])}
    return out | {"nothing sent, half full": out["nothing sent" if half_full(b.state, b.end + 1, m.ts) == m.ts else "window"], "sent": asked(b, m, full, past[1]),
                  "best sellers of the day": sellers(b, m, full.best, past[1])}


STEPS = {"lose": lose, "rules": rules_, "days": days}


def gateway(a):
    """Of one shop how many of a real gateway's lists the replay gives item by item, and the largest difference between their scores: of customers of each age
    with the orders of the export alone, then with those since."""
    _, work, name = a
    shop, to = shop_of(work, name), work / "gateway" / name.replace(" ", "-")
    data = ba.split_of(to, shop.known, shop.end)
    version = next(iter(x.name for x in (to / "bundle").glob("*") if x.is_dir()), None) or sh.bundle(sh.ROOT, data, to / "bundle", "Shop", **sh.SHOP)
    b, at = bundle_of(work, name, shop.known), to / "bundle" / version
    said = [f"{what} as built: {same}" for what, same in (("vectors", np.array_equal(b.vecs, np.load(at / "items.npy"))), ("ranker", b.ranker == (at / "ranker.onnx").read_bytes()),
                                                         ("own.npy", np.array_equal(b.own, np.load(at / "own.npy")) if (at / "own.npy").exists() else b.own is None))]
    sent, n, same, off, empty = rules.State(shop.every, b.ix), 0, 0, 0., 0
    with own.gateway(to, version, own.preloads(data), (sh.free_port(), sh.free_port()), ("-cache-size", "0")) as c:  # it is asked twice for one moment
        def post(path, body):
            c.request("POST", path, json.dumps(body))
            r = c.getresponse()
            a = json.loads(r.read())
            if r.status >= 300 or set(a.get("degraded", ())) - {"stream_window_empty"}:
                sys.exit(f"{path}: {r.status} {a}")
            return a
        for state, until in ((b.state, shop.end), (sent, 1 << 62)):
            if state is sent:
                new = [{"user_id": u, "item_id": i, "ts": t, "kind": "purchase"} for u, i, t in shop.every if t >= shop.end]
                for k in range(0, len(new), 1000):
                    post("/v1/events", {"events": new[k : k + 1000]})
            for age in AGES:
                m = moment(shop, shop.end + age * DAY, 1)
                users = [u for u in m.users if u in shop.mine or not shop.mine][:: max(1, len(m.users) // 60)]
                live, past = Live(b, state, m.ts), histories([r for r in shop.whole if r[2] < min(until, m.ts)], b.ix, set(users))
                for u in users:
                    *lists, scores = listed(b, live, *past(u, m.ts), m.ts)
                    for ten, how in zip(lists, ({}, {"own": "auto"})):
                        a = post("/v1/recommend", {"user_id": u, "k": K, "ts": m.ts, **how})
                        n, same, empty = n + 1, same + ([x["id"] for x in a["items"]] == [b.raw[i] for i in ten]), empty + bool(a["degraded"])
                        off = max([off, *(abs(x["score"] - scores[i]) for x in a["items"] if (i := b.ix[x["id"]]) in scores and i in ten)])
    print(name, *said, f"{same} of {n} lists the same, {empty} with stream_window_empty, the scores at most {off:.1e} apart", sep="; ", flush=True)


# The tables


NEW, NEW_ALL, AUTO_NEW, AUTO = range(4)  # the columns of a system's rows
WHAT = {NEW: "New ones, without `own`", AUTO: 'All, with `"own":"auto"`'}
DRAWS, WEEKS = sh.RESAMPLES, {"1 to 7": (1, 3, 5, 7), "14": (14,), "21": (21,), "28": (28,)}


def files_of(work, step, name, half=None):
    """The files of a kind of shop, or those of its earlier bundles, 0, by which a way is chosen, or of the later ones, 1, by which it is judged; of small shops by their seeds."""
    at = name.replace(", 2,000 orders", " small ")
    numbers = SEEDS if at != name else range(STARTS[name][2])
    middle = numbers[0] + (len(numbers) + 1) // 2
    files = [work / step / f"{at if at != name else at + '@'}{n}.npz" for n in numbers if half is None or (n >= middle) == half]
    return [f for f in files if f.exists()]


class Kind:
    """The sums over each customer's requests at a shop, or at the small ones cut from it, and of draws of the customers with all of theirs."""

    def __init__(self, work, step, name, half=None):
        rows, self.ages = defaultdict(list), BETWEEN if step == "days" else AGES
        files = [np.load(f) for f in files_of(work, step, name, half)]
        self.shops, users, asked_ = len(files), {}, []
        self.systems = list(dict.fromkeys(k.partition("/")[2] for d in files for k in d.files if "/" in k and not k.endswith(("/user", "/of", "from"))))
        for d in files:
            for age in {k.partition("/")[0] for k in d.files if "/" in k}:
                who = [users.setdefault(u, len(users)) for u in d[f"{age}/user"].tolist()]
                got = [np.pad(x, ((0, 0), (0, 4 - x.shape[1]))) if (k := f"{age}/{s}") in d.files and len(x := d[k]) else np.zeros((len(who), 4)) for s in self.systems]
                rows[int(age)].append((who, np.stack(got, 1)))
                asked_.append((int(age), d[f"{age}/of"]))
        self.asked = {age: np.concatenate([x for a, x in asked_ if a == age]) for age in self.ages}
        sums = np.zeros((len(users), len(self.ages), len(self.systems), 5))
        for a, age in enumerate(self.ages):
            for who, got in rows[age]:
                np.add.at(sums[:, a], who, np.concatenate([got, np.ones((*got.shape[:2], 1))], 2))
        flat, rng = np.nan_to_num(sums, nan=0.).reshape(len(users), -1).astype(np.float32), np.random.default_rng(sh.SEED)
        drawn = [flat.sum(0, dtype=np.float64)[None]] + [rng.multinomial(len(users), np.full(len(users), 1 / len(users)), 250).astype(np.float32) @ flat for _ in range(DRAWS // 250)]
        self.sums = np.concatenate(drawn).reshape(-1, *sums.shape[1:])  # the first of all customers, then the draws

    def right(self, system, what, ages):
        """Right ones of 100 shown, a mean over the ages: of all customers, then of each draw."""
        at = [self.ages.index(a) for a in ages]
        x = self.sums[:, at, self.systems.index(system)]
        return (100 / K * x[..., what] / np.maximum(x[..., 4], 1)).mean(1)


def change(a, b=None):
    """The change of b to a, or a change itself, with its 95% interval."""
    x = a if b is None else a / np.maximum(b, 1e-9) - 1
    return "{:+.1%} ({:+.1%} to {:+.1%})".format(x[0], *np.percentile(x[1:], [2.5, 97.5]))


def lines_of(names, rows):
    return ["| " + " | ".join(names) + " |", "|---" + "|---:" * (len(names) - 1) + "|", *("| " + " | ".join(row) + " |" for row in rows), ""]


KINDS = [*STARTS, *(f"{name}, 2,000 orders" for name in oa.SHOPS)]
PARTS = {"what sells: the list": "best sellers", "what sells: the counts that the ranker reads": "counts", "what was bought together": "pairs", "the customer's own purchases": "own purchases"}


def kinds_of(work, step, half=None):
    with ProcessPoolExecutor() as ex:
        return dict(zip(KINDS, ex.map(functools.partial(Kind, work, step, half=half), KINDS)))


def lose_table(work):
    kinds = kinds_of(work, "lose")
    text = []
    for what, title in WHAT.items():
        sold = 0 if what == NEW else 1
        text += [f"## {title}", ""]
        for name, k in kinds.items():
            far = lambda s, a: k.right(s, what, (a,))
            text += [f"### {name}", "", *lines_of(["days since the export", "asked", "nothing sent", "purchases sent", "loss", "best sellers of the day", "best sellers at the export"],
                                                  [[str(a), f"{len(k.asked[a]):,}", f"{far('nothing sent', a)[0]:.2f}", f"{far('sent', a)[0]:.2f}", change(far("nothing sent", a), far("sent", a)),
                                                    *(f"{k.right(s, sold, (a,))[0]:.2f}" for s in ("best sellers of the day", "best sellers at the export"))] for a in AGES])]
    text += ["## Where the loss comes from", "", "How much of what is lost comes back when the gateway without the purchases reads one thing as the other does, in percent of the loss.", ""]
    for what, title in WHAT.items():
        for label, ages in WEEKS.items():
            rows = []
            for name, k in kinds.items():
                least, most = k.right("nothing sent", what, ages)[0], k.right("sent", what, ages)[0]
                share = lambda s: f"{(k.right(s, what, ages)[0] - least) / (most - least):.0%}"
                rows.append([name, f"{least:.2f}", f"{most:.2f}", *(share(s) for s in PARTS.values()), share("best sellers, counts"), share("best sellers, counts, pairs")])
            text += [f"### {title}, {label} days", "", *lines_of(["shop", "nothing sent", "sent", *PARTS, "both of what sells", "and what was bought together"], rows)]
    return text


WAYS = "window", "window, age", "window, weights", "window, age, weights"
BESIDE = "age", "weights", "age, weights", "best sellers alone", "list where empty"
SENDS = {"nothing sent": (1, 3, 5, 7), "nothing sent, 14 days": (14,), "sent": (1, 3, 5, 7),
         **{f"{what}{late}": ages for what in ("one test order", "ten orders", "the last day sent") for late, ages in (("", (3, 7)), (", 14 days", (14,)))}, "5% sent": TESTED, "20% sent": TESTED}
DECIDES = 1, 3, 5, 7, 14, 21  # the ages by which one of WAYS is taken


def over(k, a, b, what, ages):
    return k.right(a, what, ages) / np.maximum(k.right(b, what, ages), 1e-9) - 1


def changes(kinds, names, base, what, ages, label="shop"):
    """A table of the change of each system to that of 0.7.0 at each kind of shop, and the mean of the kinds."""
    x = {name: [over(k, n, base, what, ages) for n in names] for name, k in kinds.items()}
    return lines_of([label, *(n.rpartition(", ")[2] if n.rpartition(", ")[2] in FROM else n for n in names)], [[name, *map(change, row)] for name, row in x.items()] + [["the mean of these", *(change(np.mean(c, 0)) for c in zip(*x.values()))]])


def rules_table(work):
    text = ["# By the earlier half of the bundles: which way", "", "The mean over the kinds, both measures and 1, 3, 5, 7, 14 and 21 days since the export, nothing sent.", ""]
    first = kinds_of(work, "rules", 0)
    x = {way: np.mean([over(k, way, "0.7.0", what, DECIDES) for k in first.values() for what in WHAT], 0) for way in (*WAYS, *BESIDE)}
    text += lines_of(["way", "over 0.7.0", "over `window`"], [[way, change(v), change(v - x["window"])] for way, v in x.items()])
    for title, kinds in (("# By the later half of the bundles: the line", kinds_of(work, "rules", 1)), ("# By all bundles", kinds_of(work, "rules"))):
        text += [title, ""]
        for what, name in WHAT.items():
            text += [f"## {name}: nothing sent, over 0.7.0", ""]
            for label, ages in WEEKS.items():
                text += [f"### {label} days since the export", "", *changes(kinds, WAYS, "0.7.0", what, ages), *changes(kinds, BESIDE, "0.7.0", what, ages)]
            text += [f"## {name}: by the rule that says from when on a shop sends, over 0.7.0", ""]
            for label, ages in SENDS.items():
                who = label.partition(",")[0]
                text += [f"### {label}{', 3 and 7 days' * (ages == (3, 7))}", "", *changes(kinds, [f"{who}, {rule}" for rule in list(FROM)[1:]], f"{who}, 0.7.0", what, ages)]
    text += ["# Each number of days", "", "Right of 100 shown, by all bundles.", ""]
    for what, title in WHAT.items():
        for name, k in kinds.items():
            text += [f"## {title}, {name}", "", *lines_of(["days", "0.7.0", *WAYS, *BESIDE, "all sent"], [[str(a), *(f"{k.right(s, what, (a,))[0]:.2f}" for s in ("0.7.0", *WAYS, *BESIDE, "sent, 0.7.0"))] for a in AGES])]
    text += ["# How many days before the request the 14 days end", "", "A mean over the bundles.", ""]
    rows = []
    for name in KINDS:
        files = [np.load(f) for f in files_of(work, "rules", name)]
        mean = lambda s, ages: np.mean([d[f"{a}/{s}, from"][0] for d in files for a in ages if f"{a}/{s}, from" in d.files])
        rows += [[f"{name}, {who}", *(f"{mean(f'{who}, {rule}', ages):.2f}" for rule in list(FROM)[1:])] for who, ages in (("sent", AGES), *((w, TESTED) for w in ("one test order", "ten orders", "the last day sent", "5% sent", "20% sent")))]
    return text + lines_of(["shop", *list(FROM)[1:]], rows)


def days_table(work):
    """From which day on the gateway of 0.7.0 without purchases finds less than the best sellers of the day."""
    text, of = [], {step: kinds_of(work, step) for step in ("lose", "rules", "days")}
    for what, title in WHAT.items():
        text += [f"## {title}", ""]
        for name in KINDS:
            rows = []
            for day in range(15):
                far = lambda system: (of["days"] if day in BETWEEN else of["rules" if system in ("window", "nothing sent, half full") else "lose"])[name].right(system, what if system != "best sellers of the day" else int(what != NEW), (day,))
                best, lists = far("best sellers of the day"), {s: far(s) for s in ("nothing sent", "window", "nothing sent, half full", "sent")}
                less = lambda x: "{:+.2f} ({:+.2f} to {:+.2f})".format((d := x - best)[0], *np.percentile(d[1:], [2.5, 97.5]))
                rows.append([str(day), f"{best[0]:.2f}", *(f"{x[0]:.2f}" for x in lists.values()), less(lists["nothing sent"]), less(lists["window"])])
            text += [f"### {name}", "", *lines_of(["days since the export", "best sellers of the day", "nothing sent", "window", "by half full", "sent", "nothing sent less the best sellers", "window less the best sellers"], rows)]
    return text


TABLES = {"lose": lose_table, "rules": rules_table, "days": days_table}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What a shop that sends no purchases loses between two rounds.")
    p.add_argument("step", choices=(*STEPS, "gateway", "table"))
    p.add_argument("work", type=lambda x: pathlib.Path(x).resolve())
    p.add_argument("out", nargs="?", type=pathlib.Path)
    p.add_argument("--shop", nargs="+", default=SHOPS)
    p.add_argument("--jobs", type=int, default=os.cpu_count())
    p.add_argument("--of", choices=TABLES, help="with table: the step whose sums it writes")
    a = p.parse_args()
    if a.step == "table":
        a.out.write_text("\n".join(TABLES[a.of](a.work)))
        sys.exit()
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
        list(ex.map(gateway if a.step == "gateway" else counted, [(a.step, a.work, s) for s in a.shop]))
