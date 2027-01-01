"""Sums up what newcomer.py and addresses.py wrote.

usage: newcomer_tables.py shares FILE...    the share of the first four that are the buyer's, and the points over the other two worlds
       newcomer_tables.py versions          this version's points less 0.6.0's on the same asks of newcomer.py, for each shop that has both
       newcomer_tables.py read FILE...      only the asks whose product is read in both worlds, and the one that tells the most

FILE is a pattern in WORK, as 'newcomer/*' or 'addresses/cosmetics.new.*'. The files of one shop and version are summed together. The intervals are of 95%,
over draws of the buyers looked for, and with read over draws of the asks."""

import collections
import json
import sys

import numpy as np

from common import WORK

GROUPS = ("1", "2", "3-5", "5", "6-10", "11-20", "two", "1+6", "2+5", "3+4", "5+2", "1+7", "2+6", "3+5", "5+3")
RNG = np.random.default_rng(1)


def asks(file):
    """Of each ask its three worlds: all, without and swapped. An ask that lacks one is left out."""
    by = collections.defaultdict(dict)
    for line in open(file):
        x = json.loads(line)
        by[x["ask"]][x["world"].rstrip("0123456789")] = x
    return {n: v for n, v in by.items() if len(v) == 3}


def by_shop(patterns):
    kinds = collections.defaultdict(list)
    for file in sorted(f for p in patterns for f in WORK.glob(p)):
        name, which, _, _ = file.name.rsplit(".", 3)
        kinds[name, which].append(file)
    return kinds


def interval(d, ids, draws):
    """The mean of d in points with its interval, ids the buyer of each."""
    s, n = np.bincount(ids, d), np.bincount(ids)
    draw = RNG.integers(0, len(n), (draws, len(n)))
    low, high = np.quantile(s[draw].sum(1) / n[draw].sum(1), [.025, .975])
    return f"{100 * d.mean():+.1f} ({100 * low:+.1f} to {100 * high:+.1f})"


def numbered(keys):
    seen = {}
    return np.array([seen.setdefault(k, len(seen)) for k in keys])


def shares(patterns):
    for (name, which), files in by_shop(patterns).items():
        every = [(file, x) for file in files for x in asks(file).values()]
        print(f"\n{name} {which} ({len(files)} shops)")
        for group in GROUPS:
            for pick in ("any", "most"):
                some = [(file, x) for file, x in every if (x["all"]["group"], x["all"]["pick"]) == (group, pick)]
                if not some:
                    continue
                four, ten = (np.array([[x[w][places] / k for w in ("all", "without", "swapped")] for _, x in some]) for places, k in (("four", 4), ("ten", 10)))
                ids = numbered((file, x["all"]["v"]) for file, x in some)
                print(f"  {group:>5} {pick:4} n={len(some):4} read {np.mean([x['all']['read'] for _, x in some]):4.0%}"
                      f" | four {four[:, 0].mean():.0%} without {four[:, 1].mean():.0%} swapped {four[:, 2].mean():.0%}"
                      f" | over without {interval(four[:, 0] - four[:, 1], ids, 4000)} | over swapped {interval(four[:, 0] - four[:, 2], ids, 4000)}"
                      f" | ten, over swapped {interval(ten[:, 0] - ten[:, 2], ids, 4000)}")


def versions():
    pairs = collections.defaultdict(list)
    for new in sorted(WORK.glob("newcomer/*.new.*.jsonl")):
        if (old := new.with_name(new.name.replace(".new.", ".old."))).exists():
            pairs[new.name.split(".")[0]].append((new, old))
    for name, files in pairs.items():
        print(name, len(files), "shops")
        for group in GROUPS[:6]:
            for pick in ("any", "most"):
                some = []
                for new, old in files:
                    a, b = asks(new), asks(old)
                    assert a.keys() == b.keys()
                    for n in a:
                        assert all(a[n]["all"][x] == b[n]["all"][x] for x in ("v", "group", "pick", "others", "buyers"))
                        if (a[n]["all"]["group"], a[n]["all"]["pick"]) == (group, pick):
                            some.append((new, a[n], b[n]))
                if not some:
                    continue
                ids = numbered((file, a["all"]["v"]) for file, a, _ in some)
                over = lambda x, world, places, k: (x["all"][places] - x[world][places]) / k
                points = lambda *how: [np.array([over(x, *how) for x in both]) for both in zip(*((a, b) for _, a, b in some))]
                new, old = points("swapped", "four", 4)
                line = f"  {group:>5} {pick:4} n={len(some):4} | four, over swapped: new {100 * new.mean():+.1f}, 0.6.0 {100 * old.mean():+.1f}, less {interval(new - old, ids, 10000)}"
                a, b = points("without", "four", 4)
                line += f" | over without: less {interval(a - b, ids, 10000)}"
                a, b = points("swapped", "ten", 10)
                line += f" | ten, over swapped: less {interval(a - b, ids, 10000)}"
                read = np.array([a["all"]["read"] and a["swapped"]["read"] for _, a, _ in some])
                if 5 < read.sum() < len(some):
                    line += (f" | read in both worlds n={read.sum()}: new {100 * new[read].mean():+.1f}, 0.6.0 {100 * old[read].mean():+.1f},"
                             f" less {interval((new - old)[read], np.unique(ids[read], return_inverse=True)[1], 10000)}")
                print(line)


def read(patterns):
    for (name, which), files in by_shop(patterns).items():
        every = [x for file in files for x in asks(file).values() if x["all"]["read"] and x["swapped"]["read"]]
        print(f"\n{name} {which} ({len(files)} shops)")
        for group in ("6-10", "11-20"):
            for pick in ("any", "most"):
                some = [x for x in every if (x["all"]["group"], x["all"]["pick"]) == (group, pick)]
                if len(some) < 5:
                    print(f"  {group:>5} {pick:4} read {len(some):4}")
                    continue
                four, ten = (np.array([(x["all"][places] - x["swapped"][places]) / k for x in some]) for places, k in (("four", 4), ("ten", 10)))
                one = np.arange(len(some))
                top = max(some, key=lambda x: (x["all"]["ten"] - x["swapped"]["ten"], x["all"]["four"] - x["swapped"]["four"]))
                print(f"  {group:>5} {pick:4} read {len(some):4} | over swapped: four {interval(four, one, 4000)}, ten {interval(ten, one, 4000)}"
                      f" | the most: {top['all']['four']} of 4 and {top['all']['ten']} of 10 are the buyer's, {top['swapped']['four']} and {top['swapped']['ten']} with another in the place,"
                      f" {top['all']['buyers']} buyers, {top['all']['others']} other products of the buyer")


if __name__ == "__main__":
    {"shares": shares, "versions": lambda _: versions(), "read": read}[sys.argv[1]](sys.argv[2:])
