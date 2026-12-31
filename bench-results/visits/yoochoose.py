"""The check of D374 on a shop that nobody here had read, by the rule of D375: do rows from views find a tenth more than the mix and than today's best request?

usage, in tools/bundle: uv run --frozen --with pyarrow==22.0.0 --with py7zr==1.0.0 python ../../bench-results/visits/yoochoose.py WORK OUT

WORK/yoochoose may hold the two files already, as those of a made-up shop. If
not they are fetched.
"""

import hashlib
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bought
import visits as v

URL = "https://s3-eu-west-1.amazonaws.com/yc-rdata/yoochoose-data.7z"
FILES = {"yoochoose-clicks.dat": ("session", "time", "item", "category"), "yoochoose-buys.dat": ("session", "time", "item", "price", "quantity")}
LEAST, LINE = 5, 0.1
WAYS = ["best sellers of 14 days", "best sellers of the page's category", "the row from orders of the page's product", "the mix",
        "**rows from views, five sessions and five**", "rows from views, any number of sessions"]
MIX, ROWS = 3, 4  # those before the mix are today's requests


def fetched(at):
    import py7zr

    at.mkdir(parents=True, exist_ok=True)
    if not all((at / f).exists() for f in FILES):
        subprocess.run(["curl", "-fsS", "--retry", "3", "-o", at / "set.7z", URL], check=True)
        with py7zr.SevenZipFile(at / "set.7z") as z:
            z.extract(at, [*FILES])
        (at / "set.7z").unlink()
    return [f"`{f}` {hashlib.file_digest(open(at / f, 'rb'), 'sha256').hexdigest()}" for f in FILES]


def events(at):
    """The clicks, then the purchases, each session a visitor. What a session that began before the last period does in it is left out."""
    import pyarrow as pa
    import pyarrow.csv as pc

    read = []
    for (file, names), kind in zip(FILES.items(), (v.VIEW, v.BUY)):
        x = pc.read_csv(at / file, pc.ReadOptions(column_names=names), convert_options=pc.ConvertOptions(
            include_columns=names[:4], column_types={"session": pa.int64(), "time": pa.timestamp("ms", "UTC"), "item": pa.int64(), "category": pa.string(), "price": pa.string()}))
        t = x["time"].cast(pa.int64()).to_numpy() // 1000
        c = v.kinds(x["category"], [str(n) for n in range(1, 13)]) if kind == v.VIEW else np.full(len(t), -1)
        read.append((t, v.numbers(x["session"]), v.numbers(x["item"]), np.full(len(t), kind, np.int8), c))
    t, u, i, k, c = (np.concatenate(x) for x in zip(*read))
    first = np.full(int(u.max()) + 1, np.iinfo(np.int64).max)
    np.minimum.at(first, u, t)
    begin = (int(t.max()) // v.DAY + 1 - 28) * v.DAY
    kept = (t < begin) | (first[u] >= begin)
    print(f"{(~kept).sum()} of {len(t)} lines left out, of sessions from before the period", flush=True)
    yield tuple(x[kept] for x in (t, u, i, k, c))


v.SETS["yoochoose"] = v.Set(None, events)


def seen(e, begin, wanted):
    """The rows from views of D374, with its number of sessions and with any."""
    n, before = len(e.c), int(np.searchsorted(e.t, begin))
    t, u, i, k = (np.asarray(x[:before]) for x in (e.t, e.u, e.i, e.k))
    sold = np.zeros(n, bool)
    sold[i[k == v.BUY]] = True
    order = np.flatnonzero(k == v.VIEW)
    order = order[np.argsort(u[order], kind="stable")]
    t, u, i = t[order], u[order], i[order]
    visit = v.visits(u, t)
    once = np.sort(np.unique(visit * n + i, return_index=True)[1])  # each product of a visit once, where it was first looked at
    once = once[sold[i[once]]]
    people = np.bincount(np.unique(i[once].astype(np.int64) * (int(u.max()) + 1) + u[once]) // (int(u.max()) + 1), minlength=n)
    table = bought.by_people(visit[once], u[once], i[once], n, wanted)
    return sold, bought.cut(table, LEAST, people), table


def bundled(e, begin, wanted):
    """The rows from orders, as build.py counts them, a session's day as one order."""
    some = np.flatnonzero((np.asarray(e.k) == v.BUY) & (np.asarray(e.t) < begin))
    who, _, item = np.unique(np.stack([e.u[some], e.t[some] // v.DAY, e.i[some]]), axis=1)
    return v.close(who, item, len(e.c), wanted)


def counted(e, begin, asked):
    """By session and way, the mean over its pages of the right new products among ten and among the first four, of those among ten without the product looked at next, and of the places that the way fills itself. And the share of the pages whose product has a row."""
    wanted = np.zeros(len(e.c), bool)
    wanted[[x for p in asked for x in p.looked]] = True
    orders, (sold, five, whole) = bundled(e, begin, wanted), seen(e, begin, wanted)
    sellers, by, has = v.Sellers(e, begin), {}, []
    for p in asked:
        sellers.move(p.t)
        without, last = set(p.looked), [x for x in p.looked if sold[x]]
        every, best = sellers.best(without), {of: sellers.best(without, of) if of >= 0 else [] for of in e.c[p.looked[-10:]].tolist()}
        here = best[int(e.c[p.looked[-1]])]
        lists = [every, here, v.join(orders, None, None, p.looked, 1, "place"), v.mixed(orders, [best[of] for of in e.c[p.looked[:-11:-1]].tolist()], p.looked, 10, 0.5),
                 *(v.join(table, None, None, last, 3, "place") for table in (five, whole))]
        got = []
        for w, own in enumerate(lists):
            shown = [x for x in dict.fromkeys([*own, *(here if w else []), *every]) if x not in without][: v.K]
            got.append([len(p.new.intersection(shown)), len(p.new.intersection(shown[:4])), len((p.new - {p.then}).intersection(shown)), len(own)])
        by.setdefault(p.u, []).append(got)
        has.append([p.looked[-1] in five, p.looked[-1] in whole])
    return np.array([np.mean(by[u], 0) for u in sorted(by)]), np.mean(has, 0)


def main(work, out):
    name, sums = "yoochoose", fetched(work / "yoochoose")
    v.fetch(work, name)
    begin, end = v.periods(work, name)[1:]
    e = v.load(work, name, begin, end)
    asked = v.pages(e, begin, end)
    x, has = counted(e, begin, asked)
    drawn = np.stack([np.concatenate([x[:, :, c].mean(0)[None], v.draws(x[:, :, c])]) for c in range(3)], 2)
    today = int(drawn[0, :MIX, 0].argmax())
    over = lambda w, base, c=0: "" if w == base else v.said(v.over(drawn[:, w, c], drawn[:, base, c]))
    passed = all(change >= LINE and low > 0 for change, low, _ in (v.over(drawn[:, ROWS, 0], drawn[:, base, 0]) for base in (MIX, today)))
    day = lambda s: str(np.datetime64(int(s), "s"))[:10]
    k, before = np.asarray(e.k), np.asarray(e.t) < begin
    v.sh.write(out, ["# Rows from views at a shop that nobody here had read", "",
                     f"`yoochoose.py` at {v.sh.head()}, by the rule of docs/DECISIONS.md, D375. The data are those of the RecSys Challenge 2015 by YOOCHOOSE GmbH, CC BY-NC-ND 4.0. sha256: {', '.join(sums)}.", "",
                     f"**{'Passed' if passed else 'Not passed'}.** Against the mix the rows find {over(ROWS, MIX)}, against the best of today's requests {over(ROWS, today)}. The line is 10% more than both, with both whole intervals above 0.", "",
                     f"The build has {day(e.t[0])} to {day(begin - 1)}, with {((k == v.VIEW) & before).sum():,} clicks and {((k == v.BUY) & before).sum():,} purchases. The period is {day(begin)} to {day(end - 1)}. Asked are {len(asked):,} pages of {len(x):,} sessions. "
                     f"The page's product has a category at {np.mean([e.c[p.looked[-1]] >= 0 for p in asked]):.0%} of them, and a row at {has[0]:.0%}, with any number of sessions at {has[1]:.0%}.", "",
                     "Of 100 products shown, those that the session buys and had not looked at before. The first two changes of the rows in bold decide, and nothing else here.", "",
                     "| way | right of 100 | over the mix | over today's best | right of 100, the first four | over the mix | right of 100, without the product that comes next | over the mix | places of ten that the way fills |", "|---|---:|---|---|---:|---|---:|---|---:|",
                     *(f"| {called}{' (today)' if w == today else ''} | {100 * drawn[0, w, 0] / v.K:.3f} | {over(w, MIX)} | {over(w, today)} | {100 * drawn[0, w, 1] / 4:.3f} | {over(w, MIX, 1)} | {100 * drawn[0, w, 2] / v.K:.3f} | {over(w, MIX, 2)} | {x[:, w, 3].mean():.1f} |" for w, called in enumerate(WAYS))])


if __name__ == "__main__":
    main(*map(pathlib.Path, sys.argv[1:]))
