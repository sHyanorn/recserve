"""table.py DIR: the records of run.sh as a table, each cell the three runs' values from least to most."""
import re
import sys
from pathlib import Path

ROWS = [("the swap, s", "swap took ([0-9.]+)"),
        ("longest wait of an event in the swap, ms", r"swap +events .* max +([0-9.]+)"),
        ("recommend p99 before, ms", r"before +recommend .* p99 +([0-9.]+)"),
        ("recommend p99 in the swap, ms", r"swap +recommend .* p99 +([0-9.]+)"),
        ("recommend p99 in the 20 s after, ms", r"after +recommend .* p99 +([0-9.]+)"),
        ("recommend, longest in the 20 s after, ms", r"after +recommend .* max +([0-9.]+)"),
        ("most memory in the preload, MiB", r"preload +recommend .* memory ([0-9]+)"),
        ("most memory in the swap, MiB", r"swap +recommend .* memory ([0-9]+)"),
        ("the start, s", "start took ([0-9.]+)")]
runs = {side: [p.read_text() for p in sorted(Path(sys.argv[1]).glob(f"{side}-*.txt"))] for side in ("before", "after")}
print("| | before | after |\n|---|---|---|")
for name, pattern in ROWS:
    cells = [sorted((re.search(pattern, t).group(1) for t in runs[side]), key=float) for side in runs]
    print(f"| {name} | " + " | ".join(" / ".join(c) for c in cells) + " |")
bad = [b for side in runs for t in runs[side] for b in re.findall(r"bad map\[(.+?)\]", t)]
print(f"\nWrong or missing answers: {'; '.join(bad) or 'none'}")
