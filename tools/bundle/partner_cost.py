"""What a request takes with the column from an item's partners and without it, and what the result cache finds (docs/DECISIONS.md, D286).

usage: partner_cost.py requests|cache AT --old TREE [--category C]

AT holds the three files of a shop in split, and in old/bundle and new/bundle the bundle that the builder of TREE, a worktree of 0.5.0 with
bin/gateway built in it, and the one of here make of them. Both gateways run side by side, with the histories and the shards in their process, and are
asked in turn, one request after another. requests asks for ASKED customers drawn at random and for the LONGEST with the most lines, just after the
last event, with the cache off. cache asks for the customers of the newest file three times over with the cache as it is by default, without a time as
a page asks, and then at one time.
"""

import argparse
import contextlib
import pathlib
import re
import time
from collections import Counter

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import own
import short_histories as sh

import numpy as np

ROUNDS, ASKED, LONGEST, BACK = 3, 2_000, 200, 3_000
SIDES = ("old", "new")


class Pair:
    """The two gateways on their bundles."""

    def __init__(self, at, old, category, flags, stack):
        trees, files = {"old": old, "new": sh.ROOT}, [at / f"split/{category}.{s}.csv.gz" for s in ("train", "valid", "test")]
        self.version = {s: next((at / s / "bundle").iterdir()).name for s in SIDES}
        self.ports = {s: (sh.free_port(), sh.free_port()) for s in SIDES}
        self.c = {s: stack.enter_context(own.gateway(at / s, self.version[s], files, self.ports[s], flags, trees[s] / "bin/gateway")) for s in SIDES}

    def took(self, users, **more):
        """The time of each answer in ms, {side: [...]}, either side first at every other customer."""
        got = {s: [] for s in SIDES}
        for n, u in enumerate(users):
            for s in (SIDES, SIDES[::-1])[n % 2]:
                began = time.perf_counter()
                own.ask(self.c[s], self.version[s], "/v1/recommend", user_id=u, k=10, **more)
                got[s].append((time.perf_counter() - began) * 1000)
        return got

    def found(self, side):
        """How many answers the cache has given."""
        self.c[side].request("GET", "/metrics")
        hits = re.search(r'recserve_cache_lookups_total\{result="hit"\} (\S+)', self.c[side].getresponse().read().decode())
        return int(float(hits[1])) if hits else 0


def requests(at, old, category):
    rows = [r for s in ("train", "valid", "test") for r in build.read_split(str(at / "split"), s, category)]
    T = max(t for *_, t in rows) + 1
    lines = Counter(u for u, _, t in rows if t >= T - sh.R)
    drawn = np.random.default_rng(3).permutation(sorted(lines)).tolist()[:ASKED]
    longest = [u for u, _ in lines.most_common(LONGEST)]
    print(f"{len({i for _, i, _ in rows})} items; lines of a history, at most {build.HISTORY}: " + ", ".join(f"{np.percentile([min(lines[u], build.HISTORY) for u in some], q):.0f} at {q}% of the {what}" for some, what, q in ((drawn, "drawn", 50), (drawn, "drawn", 99), (longest, "longest", 50))))
    with contextlib.ExitStack() as stack:
        pair = Pair(at, old, category, ("-cache-size", "0"), stack)
        pair.took(drawn[:300], ts=T)
        for what, users in (("drawn", drawn), ("longest", longest * 3)):
            for how, more in (("without own", {}), ("own auto", {"own": "auto"})):
                runs = [pair.took(users, ts=T, **more) for _ in range(ROUNDS)]
                for q in (50, 99):
                    print(f"{what}, {how}, p{q}: " + "; ".join(f"{s} " + " / ".join(f"{np.percentile(r[s], q):.2f}" for r in runs) + " ms" for s in SIDES), flush=True)


def cache(at, old, category):
    users = np.random.default_rng(3).permutation(sorted({u for u, *_ in build.read_split(str(at / "split"), "test", category)})).tolist()[:BACK]
    with contextlib.ExitStack() as stack:
        pair = Pair(at, old, category, (), stack)
        for what, more in (("without a time", {}), ("at one time", {"ts": int(time.time() * 1000) // fresh.DAY * fresh.DAY})):
            for visit in ("first", "second", "third"):
                before = {s: pair.found(s) for s in SIDES}
                took = pair.took(users, **more)
                print(f"{what}, {visit} time: " + "; ".join(f"{s} {pair.found(s) - before[s]} of {len(users)} found, p50 {np.median(took[s]):.2f} ms" for s in SIDES), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="What the column from an item's partners costs a request (D286).")
    p.add_argument("step", choices=("requests", "cache"))
    p.add_argument("at", type=pathlib.Path)
    p.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
    p.add_argument("--category", default="Shop")
    a = p.parse_args()
    {"requests": requests, "cache": cache}[a.step](a.at.resolve(), a.old.resolve(), a.category)
