"""The tables of bench-results/big-build from its records (docs/DECISIONS.md D195 to D197).

usage: table.py OUT
"""
import csv
import gzip
import json
import pathlib
import sys

import numpy as np

out = pathlib.Path(sys.argv[1])


def span(xs, digits=0):
    xs = [f"{x:.{digits}f}" for x in sorted(xs)] or [""]
    return xs[0] if xs[0] == xs[-1] else f"{xs[0]} to {xs[-1]}"


for shop, title in (("s3", "3,000,000"), ("s10", "10,000,000")):
    runs = {side: [json.loads(p.read_text()) for p in sorted((out / shop).glob(f"{side}-*.json"))] for side in ("before", "after")}
    print(f"\n## {title} lines\n\n| step | before, s | after, s | before, GiB | after, GiB |\n|---|---:|---:|---:|---:|")
    for step in ("split", "build", "compare", "all three"):
        cells = []
        for key, digits in (("seconds", 0), ("gib", 1)):
            for side in runs.values():
                if step == "all three":
                    whole = [r for r in side if {"split", "build", "compare"} <= r.keys() and "ended_with" not in r["build"]]
                    values = [(sum if key == "seconds" else max)(r[s][key] for s in ("split", "build", "compare")) for r in whole]
                else:
                    values = [r[step][key] for r in side if step in r]
                killed = step in ("build",) and any("ended_with" in r.get(step, {}) for r in side)
                cells.append((span(values, digits) + (", then killed" if killed else "")) if values else "")
        print(f"| {step} | {' | '.join(cells)} |")
    print("\n| part of the build | before, s | after, s |\n|---|---:|---:|")
    parts = {side: [r["build"]["parts"] for r in rs if "build" in r] for side, rs in runs.items()}
    # Both name the same steps, but for the count before the ranker, which is gone.
    names = {"start": "start", "reading": "reading", "fitting": "vectors", "counting": "pairs", "training": "ranker", "computing": "cases and writing"}
    for key, name in names.items():
        print(f"| {name} | " + " | ".join(span([sum(s for line, s, _ in p if key in line) for p in side if any(key in line for line, _, _ in p)]) for side in parts.values()) + " |")
    if gateways := [g for rs in runs.values() for r in rs for g in r.get("compare", {}).get("gateways_gib", ())]:
        print(f"\nEach gateway of the comparison: {span(gateways, 1)} GiB at most")

if (out / "beside").exists():
    print("\n## The gateway beside a build\n\n| step | side | p50, ms | p99, ms | p99 of the rounds together, ms | degraded |\n|---|---|---:|---:|---:|---:|")
    sides = {}
    for p in sorted((out / "beside").glob("*-*-*.csv.gz")):
        side, _, step = p.name.split(".")[0].split("-")
        with gzip.open(p, "rt") as f:
            sides.setdefault((step, side), []).append([r for r in csv.DictReader(f) if r["path"] == "/v1/recommend"])
    for (step, side), rounds in sorted(sides.items()):
        ms = [np.array([float(r["latency_ms"]) for r in rs]) for rs in rounds]
        asked = sum(rounds, [])
        print(f"| {step} | {side} | {span([np.percentile(x, 50) for x in ms], 1)} | {span([np.percentile(x, 99) for x in ms], 1)} | "
              f"{np.percentile(np.concatenate(ms), 99):.1f} | {sum(r['degraded'] != '' or r['status'] != '200' for r in asked)} of {len(asked)} |")
