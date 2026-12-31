"""The item pages of two gateways on the same bundles: what the rest of a day's order finds there, and how long an answer takes (D441).

usage, in tools/bundle: uv run --frozen --with openpyxl==3.1.5 python ../../bench-results/visits/gateways.py WORK OLD NEW OUT    WORK as visits.py fetch left it, OLD and NEW are gateways

The wholesaler of pages.py names no categories and is fetched into WORK. Of a visitor's first day in the period on which they buy two products or more each is asked, and the others are right.
"""

import collections
import csv
import datetime
import gzip
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))
import build  # first: it limits BLAS to one thread before numpy loads
import own
import visits as v

K, TIMED, PORTS = 10, 20_000, (18_400, 18_401)


def wholesaler(work):
    """Online Retail II's first year as (customers, products, seconds), no categories, and the period, its last 28 days."""
    (work / "uci").mkdir(exist_ok=True)
    rows = sorted((t, u, i) for u, i, t in own.clean(own.sheet(work / "uci", "Year 2009-2010"))[0])
    end = (int(rows[-1][0].replace(tzinfo=datetime.UTC).timestamp()) // v.DAY + 1) * v.DAY
    return [(u, i, int(t.replace(tzinfo=datetime.UTC).timestamp())) for t, u, i in rows], {}, end - 28 * v.DAY, end


def shop(work, name):
    """A set's purchases, a customer's day as one order, each product's category, and the period that chooses."""
    begin, end = v.periods(work, name)[:2]
    e = v.load(work, name, begin, end)
    b, day, rows = np.flatnonzero(e.k == v.BUY), {}, {}
    for u, i, t in zip(*(x[b].tolist() for x in (e.u, e.i, e.t))):
        rows[f"u{u}", f"i{i:09d}", day.setdefault((u, t // v.DAY), t)] = None
    return list(rows), {f"i{i:09d}": f"c{e.c[i]}" for i in np.unique(e.i[b]).tolist() if e.c[i] >= 0}, begin, end


def bundled(at, rows, of, begin):
    """The version of the bundle that README.md's commands build in at from the rows before begin. The later rows go into live.csv.gz, as a shop sends them."""
    at.mkdir(parents=True)
    iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.UTC).isoformat()
    before = [(u, i, iso(t)) for u, i, t in rows if t < begin]
    for name, lines in (("orders.csv", [("customer_id", "item_id", "created_at"), *before]), ("for-sale.csv", [("item_id", "categories"), *((i, of.get(i, "")) for i in sorted({i for _, i, _ in before}))])):
        with open(at / name, "w", newline="") as f:
            csv.writer(f).writerows(lines)
    with gzip.open(at / "live.csv.gz", "wt", newline="") as f:
        csv.writer(f).writerows([("user_id", "parent_asin", "rating", "timestamp"), *((u, i, 5, t * 1000) for u, i, t in rows if t >= begin)])
    for args in (["split.py", at / "orders.csv", at, *(["--for-sale", at / "for-sale.csv"] if of else [])],
                 ["build.py", at, at / "bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", 14, "--recency", "--retention", 365]):
        out = subprocess.run([sys.executable, *map(str, args)], cwd=own.HERE, check=True, stdout=subprocess.PIPE, text=True).stdout
    return out.split()[-1]


def asks(rows, begin, end):
    """By customer the products of the first day in the period on which they buy several, and its first moment."""
    days = collections.defaultdict(dict)
    for u, i, t in rows:
        if begin <= t < end:
            days[u].setdefault(t // v.DAY, []).append((i, t))
    first = {u: next((x for _, x in sorted(d.items()) if len({i for i, _ in x}) > 1), None) for u, d in days.items()}
    some = {u: (sorted({i for i, _ in x}), min(t for _, t in x)) for u, x in first.items() if x}
    return {u: some[u] for u in np.random.default_rng(v.SEED).permutation(sorted(some))[:5000].tolist()}


def main(work, old, new, out):
    finds, takes = [], []
    for name in ("wholesaler", "cosmetics", "marketplace"):
        rows, of, begin, end = wholesaler(work) if name == "wholesaler" else shop(work, name)
        at = work / "gateways" / name
        version = bundled(at, rows, of, begin)
        known, asked, got = set((at / "bundle" / version / "items.ids").read_text().split()), asks(rows, begin, end), []
        pages = [(i, t) for items, t in asked.values() for i in items if i in known]
        for binary in (old, new):
            with own.gateway(at, version, [*own.preloads(at), at / "live.csv.gz"], PORTS, binary=binary) as c:
                answer = lambda i, t: own.ask(c, version, "/v1/similar", item_id=i, k=K, ts=t * 1000)
                got.append({x: answer(*x) for x in pages})
                body, took = [json.dumps({"item_id": i, "k": K, "ts": begin * 1000 + n}) for n, (i, _) in enumerate(pages)], []
                for n in range(TIMED):
                    start = time.perf_counter()
                    c.request("POST", "/v1/similar", body[n % len(body)])
                    c.getresponse().read()
                    took.append(1000 * (time.perf_counter() - start))
                takes.append([name, f"{len(known):,}", f"{len(set(of.values())):,}", "before" if binary == old else "after", *(f"{q:.2f}" for q in np.percentile(took, [50, 99]))])
        hits = np.array([[np.mean([len({x["id"] for x in answers.get((i, t), [])} & (set(items) - {i})) / K for i in items]) for answers in got] for items, t in asked.values()])
        d = np.concatenate([hits.mean(0)[None], v.draws(hits)])
        same = np.mean([got[0][x] == got[1][x] for x in pages])
        finds.append([name, f"{len(asked):,}", f"{len(pages):,}", f"{same:.1%}", *(f"{x:.4f}" for x in d[0]), v.said(v.over(d[:, 1], d[:, 0]))])
        print(finds[-1], *takes[-2:], sep="\n", flush=True)
    cpu = next(x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name"))
    line = lambda x: "| " + " | ".join(x) + " |"
    v.sh.write(out, ["# Item pages before and after the category fills them", "",
                     f"`gateways.py` at {v.sh.head()}, by the line of docs/DECISIONS.md, D441: a gateway without the change and one with it, on the same bundle of the orders before the period. The period of the wholesaler, Online Retail II's first year, is its last 28 days, and that of the others the 28 days before the last 28. The wholesaler names no categories. `marketplace` is one visitor in eight.", "",
                     f"p@{K}: of up to 5,000 customers the first day in the period on which they buy several products, each asked, the others right. The interval is over the customers.", "",
                     line(["shop", "customers", "pages", "the same answer, byte for byte", "before", "after", "change"]), "|---|" + "---:|" * 5 + "---|", *map(line, finds), "",
                     f"Milliseconds of {TIMED:,} answers, asked one after another over one connection on {cpu}, {os.cpu_count()} CPUs, by a client on the same machine.", "",
                     line(["shop", "products", "categories", "gateway", "median", "99th percentile"]), "|---|---:|---:|---|---:|---:|", *map(line, takes)])


if __name__ == "__main__":
    main(*map(pathlib.Path, sys.argv[1:]))
