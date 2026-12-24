"""lock.py PROBE LOAD.txt: what the state's lock cost while files were loaded, from the lines that a gateway with lock.patch
writes to $RECSERVE_PROBE and from load.go's record of the same run, in which the load is the phase "preload"."""
import re
import sys
from collections import defaultdict


def stats(xs, unit=1000):
    xs = sorted(xs)
    if not xs:
        return "none"
    return f"mean {sum(xs) / len(xs) / unit:.2f}, median {xs[len(xs) // 2] / unit:.2f}, p99 {xs[len(xs) * 99 // 100] / unit:.2f}, longest {xs[-1] / unit:.2f} ms"


lines = defaultdict(list)
for line in open(sys.argv[1]):
    what, ts, *rest = line.rstrip("\n").split(",")
    lines[what].append((int(ts), [int(x) if x.lstrip("-").isdigit() else x for x in rest]))
span = re.search(r"(?m)^preload took .* from ([0-9]+) to ([0-9]+)", open(sys.argv[2]).read())
lo, hi = int(span.group(1)), int(span.group(2))
load = defaultdict(list, {k: [r for t, r in v if lo <= t < hi] for k, v in lines.items()})
# feed.Add takes the state's lock only for a batch that holds something new.
new = [r for r in load["batch"] if r[2] > 0]
print(f"the load: {(hi - lo) / 1000:.1f} s, {len(load['batch'])} batches, {len(new)} of them with new events")
adds = load["add"]
print(f"State.Add took the lock {len(adds)} times for {sum(r[2] for r in adds)} events, {sum(r[3] for r in adds) / max(sum(r[2] for r in adds), 1):.1f} pairs each")
whole = [r for r in adds if r[2] >= 900]
if whole:
    print(f"  held it for {len(whole)} batches of 900 events and more: {stats([r[1] for r in whole])}")
print(f"  held it, all: {stats([r[1] for r in adds])}; {sum(r[1] for r in adds) / 1e6:.2f} s in all")
print(f"  waited for it: {sum(r[0] for r in adds) / 1e6:.2f} s in all")
print(f"State.Repair: {len(load['repair'])}, held {stats([r[1] for r in load['repair']])}; {sum(r[1] for r in load['repair']) / 1e6:.2f} s in all")
print(f"State.forget: {len(load['forget'])}, held {stats([r[1] for r in load['forget']])}")
for name, title in (("rank", "the ranker's features"), ("cooc", "the rows of co-occurrence")):
    rs = load[name]
    waited = [r for r in rs if r[4] > 0]
    print(f"{title}: {len(rs)} requests in the load, {len(waited)} waited for the lock ({100 * len(waited) / max(len(rs), 1):.1f}%)")
    print(f"  those that waited: {stats([r[2] for r in waited])} in all their waits; in {sum(r[4] for r in waited) / max(len(waited), 1):.1f} of {sum(r[5] for r in waited) / max(len(waited), 1):.0f} reads, at most {max((r[4] for r in waited), default=0)}")
    print(f"  the stage, all requests: {stats([r[0] for r in rs])}")
    if name == "rank":
        print(f"  the model: {stats([r[0] - r[1] for r in rs])}")
        slow = [r for r in rs if r[0] >= 15000]
        print(f"  over 15 ms: {len(slow)}, of which {sum(r[2] >= r[0] / 2 for r in slow)} spent half of it or more waiting for the lock")
