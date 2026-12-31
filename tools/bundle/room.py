"""Room for the column of likeness among the candidates that the ranker sees, and
the strongest simple method of each shop beside it (docs/DECISIONS.md, D364).

usage: room.py ask WORK [--jobs N]
       room.py choose WORK OUT [SLOW...]

WORK is that of arrivals.py, whose shops, bundles and requests these are, after
its steps orders and ask, for the half that chooses and the one that checks.
ask cuts the small shops from `uci` and keeps in WORK what is right in the
lists of each way and by each simple method; it goes on where it was. choose
writes the table of D364's choice and applies its rule. SLOW names the ways
that the rule on time leaves out. It needs what arrivals.py needs.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import itertools
import shutil
import time
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import arrivals as ar
import fresh
import partners as p
import short_histories as sh
import together

import numpy as np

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


def simple(b, x, shown):
    """The right items of each of SIMPLE for the requests x, given the lists by likeness."""
    rows = b.known + b.week
    y, bm25 = p.simple_right(p.Case(rows, [b.T], True), 0, rows, {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}, True)
    assert y.users == x.users
    state, had = fresh.State(rows, b.ix), {u: set() for u in x.users}
    for u, i, _ in b.known:
        if u in had:
            had[u].add(b.ix[i])
    out = np.zeros((len(x.users), len(LIKEST) + len(DAYS)), int)
    for r, (u, ts, want) in enumerate(zip(x.users, x.ts, x.wanted)):
        lists = [shown[n][r].tolist() for n in LIKEST] + [itertools.islice((i for i in state.best_sellers(ts, d * fresh.DAY, len(had[u]) + sh.K) if i not in had[u]), sh.K) for d in DAYS]
        out[r] = [len(want.intersection(some)) for some in lists]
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
        scores = build.unseen_scores(some, len(columns), teach >= build.LEAST if teach >= build.FEW else None)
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
        out["simple"] = simple(b, x, shown)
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


def start(name, work, k):
    """Where the bundle k begins to serve; those below 0 are the weeks before the first."""
    starts = ar.starts_of(name, work)
    return starts[k] if k >= 0 else starts[0] + k * ar.WEEK


def asked_at(work):
    """Which bundles each shop is asked at: all weeks of D361 in which somebody buys who had bought before, and the four before them, in which the simple methods are tuned; of Amazon's the first and the last."""
    of = {"uci": range(-4, 52), "electronics": range(-4, 22), "cosmetics": range(-4, 10), **{part: [n - 4, 2 * n] for n, part in enumerate(ar.PARTS)}, FIVE[4]: range(52), APART: range(52), **{f"{CUT}{n:02d}": range(-4, 52) for n in range(1, len(SIZES) + 1)}}
    out = {}
    for name, ks in of.items():
        u, _, t = ar.load(work, name)
        first = np.full(int(u.max()) + 1, np.iinfo(np.int64).max)
        np.minimum.at(first, u, t)
        ks = [k for k in ks if k < len(ar.starts_of(name, work))]
        begins = [start(name, work, k) for k in ks]
        out[name] = [k for k, T in zip(ks, begins) if (first[u[slice(*np.searchsorted(t, [T, T + ar.WEEK]))]] < T).any()]
    return out | {at.name: (0, 3) for some in ("choose", "check") for at in sorted(work.glob(f"{some} *"))}


def tuned(name, k):
    """Whether a bundle is one at which the simple methods are tuned."""
    return k < (4 if name in (FIVE[4], APART) else 0)


# The choice


class Found:
    """What is right for the requests of a shop: right[request, list, how often the item had been bought], and best, the simple method that found most in the weeks before."""

    def __init__(self, work, asked):
        rows = {name: {k: dict(np.load(work / name / "room" / f"{k}.npz")) for k in ks} for name, ks in asked.items()}
        judged = [d for name, some in rows.items() for k, d in some.items() if not tuned(name, k)]
        self.right = np.concatenate([np.stack([d[f"right-{n}"] for n in range(len(LISTS))], 1) for d in judged])
        self.orders, self.rarest = (np.concatenate([d[what] for d in judged]) for what in ("orders", "rarest"))
        self.users = np.concatenate([np.char.add(f"{name} ", d["users"]) for name, some in rows.items() for k, d in some.items() if not tuned(name, k)]).tolist()
        kept = np.concatenate([np.repeat(d["tested"][None], len(d["users"]), 0) for d in judged])
        self.guarded = {way: np.where((kept[:, n] >= 1.01 * kept[:, 0]) & (kept[:, n] > 0), LISTS.index(way), LISTS.index(ar.KNOWN)) for n, way in enumerate(OURS, 1)}  # way 4: the list that each request gets
        if "simple" in judged[0]:
            before = sum(d["simple"].sum(0) for name, some in rows.items() for k, d in some.items() if tuned(name, k))
            self.best = SIMPLE[int(before.argmax())]
            self.simple = np.concatenate([d["simple"][:, before.argmax()] for d in judged])

    def of(self, way, kinds=slice(None)):
        """The right items of each request by a way, or by "way, tested", or by the simple method."""
        if way == "simple":
            return self.simple.astype(float)
        name, _, test = way.partition(", ")
        n = self.guarded[name] if test else np.full(len(self.right), LISTS.index(name))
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


def lines_of(x, small, way):
    """What a way has to hold: which of the shops' groups lose, whether it gains enough over 0.7.0, by the mean and at `uci`, and more than the simple methods, and whether the small shops lose; and its mean gain."""
    groups = {"all": {}, "with one order": {"some": 1}, "with several": {"some": 2}, "items bought more often": {"kinds": slice(2, None)}}
    changes = {(name, who): v.change(way, **({"some": v.orders == 1 if g["some"] == 1 else v.orders > 1} if "some" in g else g)) for name, v in x.items() for who, g in groups.items()}
    gain, over = mean([changes[name, "all"] for name in FIVE]), mean([x[name].change(way, "simple") for name in FIVE])
    few = small.change(way)
    return [("loses for certain", "; ".join(f"{name}, {who} {ar.said(*c)}" for (name, who), c in changes.items() if lost(c, len(changes))) or "nowhere", not any(lost(c, len(changes)) for c in changes.values())),
            ("over 0.7.0, the mean of five", ar.said(*gain), wins(gain, .02)), ("at `uci`", ar.said(*changes["uci", "all"]), changes["uci", "all"][0] >= .02),
            ("over the strongest simple method, the mean of five", ar.said(*over), wins(over)), ("the small shops together", ar.said(*few), not lost(few))], gain[0]


def taken(held, gains, without=()):
    """The way with the least code that holds every line but those without, and has three quarters of the gain of the best that does."""
    left = [way for way in held if all(ok for n, ok in enumerate(held[way]) if n not in without)]
    return next((way for way in left if gains[way] >= .75 * max(gains[w] for w in left)), None)


def choose(work, out, slow):
    """D364's choice."""
    at = asked_at(work)
    shops_ = {name: Found(work, {part: at[part] for part in (ar.PARTS if name == "X5" else [name])}) for name in (*FIVE, APART)}
    small, amazon = Found(work, {name: ks for name, ks in at.items() if name.startswith(CUT)}), {name: Found(work, {name: ks}) for name, ks in at.items() if ar.of_reviews(name)}
    text = ["# Room for the column of likeness: the choice", "", f"`room.py choose` at {sh.head()}. Right items are those of ten, for 100 requests; a change is over 0.7.0 with its 95% interval.", "",
            "| Shop | Requests | 0.7.0 | the strongest simple method | " + " | ".join(WAYS) + " | the simple method | which it is |", "|---" * (len(WAYS) + 6) + "|"]
    for name, v in {**shops_, "24 small shops": small, **amazon}.items():
        simple_ = [f"{v.simple.mean() * 100:.2f}", ar.said(*v.change("simple")), v.best] if name not in amazon else [""] * 3
        text.append(f"| {name} | {len(v.right):,} | {v.of(ar.TODAY).mean() * 100:.2f} | {simple_[0]} | " + " | ".join(ar.said(*v.change(way)) for way in WAYS) + f" | {simple_[1]} | {simple_[2]} |")
    rule = {way: lines_of(shops_, small, way) for way in OURS if way not in slow}
    held, gains = {way: [ok for *_, ok in lines] for way, (lines, _) in rule.items()}, {way: gain for way, (_, gain) in rule.items()}
    one = taken(held, gains)
    if one is None and (would := taken(held, gains, (0,))):  # way 4 may mend a loss
        rule[f"{would}, tested"] = lines_of(shops_, small, f"{would}, tested")
        one = f"{would}, tested" if all(ok for *_, ok in rule[f"{would}, tested"][0]) else None
    text += ["", "## The rule", "", f"Too slow: {', '.join(slow) or 'none'}.", "", "| Way | Line | | holds |", "|---" * 4 + "|", *(f"| {way} | {what} | {value} | {'yes' if ok else '**no**'} |" for way, (lines, _) in rule.items() for what, value, ok in lines), "", f"**Taken: {one or 'none'}.**"]
    text += ["", "## By how often the items had been bought before the bundle, right of 100 requests", "", "| Shop | Way | never | 1 to 4 times | more often |", "|---" * 5 + "|"]
    text += [f"| {name} | {way} | " + " | ".join(f"{c:.3f}" for c in v.right[:, n].mean(0) * 100) + " |" for name, v in {**shops_, "24 small shops": small, **amazon}.items() for n, way in enumerate(LISTS)]
    text += ["", "## By the rarest item of the history: how many other customers had bought it", "", "| Shop | Others | Requests | " + " | ".join(OURS) + " |", "|---" * 6 + "|"]
    for name, v in {**shops_, "24 small shops": small}.items():
        for who, some in {"0 to 2": v.rarest <= 2, "3 to 5": (v.rarest > 2) & (v.rarest <= 5), "more": v.rarest > 5}.items():
            text.append(f"| {name} | {who} | {some.sum():,} | " + " | ".join(ar.said(*v.change(way, some=some)) if v.of(ar.TODAY)[some].any() else "" for way in OURS) + " |")
    sh.write(out, text)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("step", choices=("ask", "choose"))
    a.add_argument("work", type=pathlib.Path)
    a.add_argument("rest", nargs="*")
    a.add_argument("--jobs", type=int, default=3)
    a = a.parse_args()
    if a.step == "choose":
        return choose(a.work, pathlib.Path(a.rest[0]), a.rest[1:])
    small_shops(a.work)
    todo = [(name, k, k % 3 + 1, a.work) for name, ks in asked_at(a.work).items() for k in ks]
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=20) as pool:
        list(pool.map(ask, todo))


if __name__ == "__main__":
    main()
