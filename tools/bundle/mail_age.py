"""What a file of lists for a shop's e-mails still finds some days after it was made, beside best sellers (docs/DECISIONS.md, D453), and what one of the
day finds that holds products the customer has bought (D461).

usage: mail_age.py run|own WORK [--jobs N]
       mail_age.py table|own-table WORK OUT

WORK is a directory of shops.py, which downloads the orders of three shops into it. Each shop mails its customers four times, a week apart. run
makes the bundle of each export from 28 days before the first mailing to the last, a week apart, with split.py and build.py as README.md gives
them, asks a gateway on it, at the time of the export, for the first products of every customer who buys in the week after a mailing that the
file could be for, and keeps the answers. It does the same for shops cut to SMALL orders. own asks on the days of the mailings in each of WAYS. The
same command goes on after a stop. table and own-table count the answers and write sums and shares alone to OUT, which must not exist.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import contextlib
import csv
import json
import os
import shutil
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import own
import shops
import split

import numpy as np

K = 4  # products in a row of the file
WEEK = 7 * shops.DAY
AGES, MAILINGS = 5, 4  # weeks: a file is 0 to 28 days old, and a shop mails in four weeks that follow one another
SMALL, DRAWS = 2000, 20  # orders of a small shop before its first mailing, and how many are cut from each shop
NOBODY = "nobody"  # who has no order, and gets the best sellers
WAYS = {"`own` \"auto\"": {"own": "auto"}, "`own` 2": {"own": 2}, "without `own`": {}}  # the last as in run, whose answers it must repeat


def small(rows, first, seed):
    """The orders of a shop of customers drawn until they have SMALL orders before first; of those who come later the same share is drawn."""
    orders = defaultdict(set)
    for u, _, t in rows:
        orders[u].add(t)
    before = {u: n for u, ts in orders.items() if (n := sum(t < first for t in ts))}
    rng = np.random.default_rng((seed, SMALL))
    known = rng.permutation(sorted(before)).tolist()
    mine = known[: int(np.searchsorted(np.cumsum([before[u] for u in known]), SMALL)) + 1]
    later = rng.permutation(sorted(orders.keys() - before.keys())).tolist()
    mine = {*mine, *later[: round(len(later) * len(mine) / len(known))]}
    return [r for r in rows if r[0] in mine]


def orders_of(work, name, draw):
    """The order lines of a shop up to a week after its last mailing, cut to a small one unless draw is 0, and the time of its first."""
    first = shops.ms(shops.SHOPS[name].test)
    rows = shops.lines(work, name, first + MAILINGS * WEEK)
    return (small(rows, first, draw) if draw else rows), first


def asked(rows, first):
    """For each mailing the customers with an order before it who buy in the week after it: what they had bought before, and what they buy then."""
    out = []
    for m in range(MAILINGS):
        at, had, buys = first + m * WEEK, defaultdict(set), defaultdict(set)
        for u, i, t in rows:
            if t < at:
                had[u].add(i)
            elif t < at + WEEK:
                buys[u].add(i)
        out.append({u: (had[u], buys[u]) for u in sorted(had.keys() & buys.keys())})
    return out


def export(a):
    """The answers of a gateway on the bundle of one export, e weeks after the oldest, for step mail, and in each of WAYS for step own."""
    work, step, name, draw, e = a
    out = work / step / f"{name}-{draw}-{e}.json"
    if out.exists():
        return
    rows, first = orders_of(work, name, draw)
    at = first + (e - AGES + 1) * WEEK
    who = {u for m, of in enumerate(asked(rows, first)) if 0 <= m + AGES - 1 - e < AGES for u in of}
    d = out.with_suffix("")
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    with open(d / "orders.csv", "w", newline="") as f:
        csv.writer(f).writerows([("customer_id", "item_id", "created_at"), *sorted((r for r in rows if r[2] < at), key=lambda r: r[2])])
    port = 9000 + 2 * (os.getpid() % 5000)
    with open(d / "log", "w") as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        try:
            split.main([str(d / "orders.csv"), str(d), "--category", "Shop"])
            build.main(str(d), str(d / "bundle"), "onnx", True, "Shop", stream_days=14, recency=True, retention_days=365)
        except SystemExit as end:  # too few orders
            lists = {"refused": str(end)}
        else:
            (version,) = (p.name for p in (d / "bundle").iterdir())
            with own.gateway(d, version, own.preloads(d), (port, port + 1)) as c:
                lists = {way: {u: [i["id"] for i in own.ask(c, version, "/v1/recommend", user_id=u, k=K, ts=at, **more)] for u in [NOBODY, *sorted(who)]}
                         for way, more in (WAYS.items() if step == "own" else [(step, {})])}
                lists = lists.get(step, lists)
            if step == "own":  # the bundle is built again, and must be the same
                kept = json.loads((work / "mail" / out.name).read_text())
                assert lists["without `own`"] == {u: kept[u] for u in lists["without `own`"]}, out
    out.with_suffix(".new").write_text(json.dumps(lists))
    out.with_suffix(".new").rename(out)
    shutil.rmtree(d)
    print(step, name, draw, e, len(who), flush=True)


def counts(rows, first, lists):
    """By customer, a row of sums over the mailings: the products shown, and for each age of the file its right ones, new to the customer, those that
    they had before the mailing, and all that they buy; then the right ones and all that they buy of the best sellers of the export's day, and the right
    ones of those of the mailing's."""
    out = defaultdict(lambda: np.zeros(1 + 6 * AGES, int))
    for m, of in enumerate(asked(rows, first)):
        for u, (had, buys) in of.items():
            out[u][0] += K
            for a in range(AGES):
                answers = lists[m + AGES - 1 - a]
                file, best, today = set(answers[u]), set(answers[NOBODY]), set(lists[m + AGES - 1][NOBODY])
                out[u][1 + 6 * a : 7 + 6 * a] += [len(file & buys - had), len(file & had), len(file & buys), len(best & buys - had), len(best & buys), len(today & buys - had)]
    return out


def groups(work, step="mail", counts=counts, exports=range(AGES + MAILINGS - 1)):
    """The counts of each whole shop, and of the small ones cut from each, by customer, with how many of these were refused."""
    for draws in ([0], range(1, DRAWS + 1)):
        for name in shops.SHOPS:
            total, refused = defaultdict(int), 0
            for draw in draws:
                lists = [json.loads((work / step / f"{name}-{draw}-{e}.json").read_text()) for e in exports]
                if any("refused" in x for x in lists):
                    refused += 1
                    continue
                for u, row in counts(*orders_of(work, name, draw), lists).items():
                    total[u] = total[u] + row
            yield name, draws != [0], refused, np.array(list(total.values()))


def table(work, out):
    lines = ["# How old a file of lists for a shop's e-mails may be", "", "Written by `tools/bundle/mail_age.py table`. What is counted, and what is written for each outcome, was fixed before (docs/DECISIONS.md, D453).", ""]
    kinds = defaultdict(list)
    for name, cut, refused, x in groups(work):
        drawn = shops.resampled(*x.T).astype(float)
        total, shown = x.sum(0), x[:, 0].sum()

        def interval(values, form):
            return " to ".join(form.format(v) for v in np.percentile(values, [2.5, 97.5]))
        lines += [f"## {name}{f', cut to {SMALL:,} orders' if cut else ''}", "",
                  f"{len(x):,} customers and {shown // K:,} e-mails" + (f", of {DRAWS - refused} shops; {refused} of {DRAWS} had too few orders for a bundle" if cut else "") + ". Of 100 products shown:", "",
                  "| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |",
                  "|---:|---:|---|---:|---|---:|---|---:|---:|---:|"]
        ages = []
        for a in range(AGES):
            right, since, every, best, best_every, today = (100 * total[1 + 6 * a : 7 + 6 * a] / shown).tolist()
            lost = 100 * (1 - drawn[:, 1 + 6 * a] / np.maximum(drawn[:, 1], 1))
            over, over_today = (100 * (drawn[:, 1 + 6 * a] - drawn[:, i + 6 * a]) / drawn[:, 0] for i in (4, 6))
            ages.append((100 * (1 - total[1 + 6 * a] / total[1]), np.percentile(over, 2.5), np.percentile(over_today, 2.5)))
            lines.append(f"| {7 * a} | {right:.3f} | " + (f"{ages[a][0]:.1f}% ({interval(lost, '{:.1f}%')})" if a else "") + f" | {best:.3f} | {right - best:+.3f} ({interval(over, '{:+.3f}')}) | {today:.3f} | {right - today:+.3f} ({interval(over_today, '{:+.3f}')}) | {since:.3f} | {every:.3f} | {best_every:.3f} |")
        lines.append("")
        kinds[cut].append((name, ages))
    lines += ["## By the rule of D453", ""]
    for cut, of in kinds.items():
        late = [name for name, ages in of if ages[1][0] >= 10]
        better, better_today = (next((a for a in range(AGES) if any(ages[a][i] <= 0 for _, ages in of)), AGES) - 1 for i in (1, 2))
        none = [name for name, ages in of if ages[0][1] <= 0]
        lines.append(f"- {'Small' if cut else 'Whole'} shops: " + "; ".join([
            f"a week costs a tenth or more at {', '.join(late)}" if late else "a week costs less than a tenth at each",
            f"the file is above the best sellers at each up to {7 * better} days" if better >= 0 else "at no age is the file above the best sellers at each",
            f"above those of the e-mail's day up to {7 * better_today} days" if better_today >= 0 else "nor above those of the e-mail's day",
            f"a file of the day is not above them at {', '.join(none)}" if none else "a file of the day is above them at each"]))
    with open(out, "x") as f:
        f.write("\n".join(lines) + "\n")


def kinds(rows, first, lists):
    """By customer, a row of sums over the mailings: the products shown, and of each of the first two WAYS and of the best sellers how many they buy in the
    week, and how many of these they never bought before."""
    out = defaultdict(lambda: np.zeros(1 + 2 * len(WAYS), int))
    for of, ways in zip(asked(rows, first), lists):
        for u, (had, buys) in of.items():
            out[u][0] += K
            for n, items in enumerate((*(ways[way][u] for way in list(WAYS)[:2]), ways["without `own`"][NOBODY])):
                out[u][1 + 2 * n : 3 + 2 * n] += [len(buys & {*items}), len(buys & {*items} - had)]
    return out


def own_table(work, out):
    """The rule of D461 needs the lower end above 0 at both wholesalers, and no shop with the upper end below 0."""
    lines = ["# Lists with products that the customer has bought, for a shop's e-mails", "", "Written by `tools/bundle/mail_age.py own-table`. The rule was fixed before (docs/DECISIONS.md, D461). Files of the day, "
             "beside the best sellers of the day. Of 100 products shown the customers bought in the week after, new to them or not:", "",
             "| | e-mails | best sellers | " + " | ".join(f"{way} | less the best sellers | of these new, {way}" for way in list(WAYS)[:2]) + " | of these new, best sellers |", "|---|---:|---:|---:|---|---:|---:|---|---:|---:|"]
    first, ends, over = AGES - 1, defaultdict(list), defaultdict(list)
    for name, cut, _, x in groups(work, "own", kinds, range(first, first + MAILINGS)):
        total, drawn = 100 * x.sum(0) / x[:, 0].sum(), shops.resampled(*x.T).astype(float)
        cells = []
        for n, way in enumerate(list(WAYS)[:2]):
            low, high = np.percentile(100 * (drawn[:, 1 + 2 * n] - drawn[:, 5]) / drawn[:, 0], [2.5, 97.5])
            ends[way].append((name, low, high))
            over[way].append(total[1 + 2 * n] / total[5] - 1)
            cells += [f"{total[1 + 2 * n]:.3f}", f"{total[1 + 2 * n] - total[5]:+.3f} ({low:+.3f} to {high:+.3f})", f"{total[2 + 2 * n]:.3f}"]
        lines.append(f"| {name}{f', cut to {SMALL:,} orders' if cut else ''} | {x[:, 0].sum() // K:,} | {total[5]:.3f} | {' | '.join(cells)} | {total[6]:.3f} |")
    lines += ["", "By the rule of D461:", ""]
    for way, of in ends.items():
        passes = all(low > 0 for name, low, _ in of if name == "uci") and all(high >= 0 for *_, high in of)
        lines.append(f"- {way}: {'passes' if passes else 'does not pass'}; over the best sellers by {100 * np.mean(over[way]):.1f}% on the mean of the six")
    with open(out, "x") as f:
        f.write("\n".join(lines) + "\n")


def main():
    p = argparse.ArgumentParser(description="How old a file of lists for a shop's e-mails may be (D453).")
    p.add_argument("step", choices=["run", "own", "table", "own-table"])
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", nargs="?")
    p.add_argument("--jobs", type=int, default=3)
    a = p.parse_args()
    if a.step in ("table", "own-table"):
        return {"table": table, "own-table": own_table}[a.step](a.work, a.out)
    todo = [(a.work, "own" if a.step == "own" else "mail", name, draw, e) for draw in range(DRAWS + 1) for name in shops.SHOPS
            for e in range(AGES - 1 if a.step == "own" else 0, AGES + MAILINGS - 1)]
    with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as pool:
        for _ in pool.map(export, todo):
            pass


if __name__ == "__main__":
    main()
