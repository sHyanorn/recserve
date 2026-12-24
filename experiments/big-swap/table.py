"""table.py DIR NAME...: the records of run.sh by those names as a table, each cell the runs' values from least to most."""
import re
import sys
from pathlib import Path

ROWS = [("the start, s", "start took ([0-9.]+)"),
        ("the preload, s", r"(?m)^preload took ([0-9.]+)"),
        ("the swap, s", "swap took ([0-9.]+)"),
        ("the ranker before, mean ms", r"before +ranker .* mean +([0-9.]+)"),
        ("the ranker in the preload, mean ms", r"preload +ranker .* mean +([0-9.]+)"),
        ("the ranker in the swap, mean ms", r"swap +ranker .* mean +([0-9.]+)"),
        ("answers in the preload with something missing, %", r"preload +recommend .* incomplete +([0-9.]+)"),
        ("answers in the swap with something missing, %", r"swap +recommend .* incomplete +([0-9.]+)"),
        ("wait of an event in the preload, mean ms", r"preload +events .* mean +([0-9.]+)"),
        ("longest wait of an event in the preload, ms", r"preload events .* max +([0-9.]+)"),
        ("longest wait of an event in the swap, ms", r"swap +events .* max +([0-9.]+)"),
        ("recommend p99 before, ms", r"before +recommend .* p99 +([0-9.]+)"),
        ("recommend p99 in the preload, ms", r"preload +recommend .* p99 +([0-9.]+)"),
        ("recommend p99 in the swap, ms", r"swap +recommend .* p99 +([0-9.]+)"),
        ("recommend p99 in the 20 s after, ms", r"after +recommend .* p99 +([0-9.]+)"),
        ("recommend, longest in the 20 s after, ms", r"after +recommend .* max +([0-9.]+)"),
        ("p50 with one event after each request, µs", r"due to reply +[0-9]+ +([0-9]+)"),
        ("p99 with one event after each request, µs", r"due to reply +[0-9]+ +[0-9]+ +[0-9]+ +([0-9]+)"),
        ("most memory in the preload, MiB", r"preload +recommend .* memory ([0-9]+)"),
        ("most memory in the swap, MiB", r"swap +recommend .* memory ([0-9]+)")]
names = sys.argv[2:]
runs = {name: [p.read_text() for p in sorted(Path(sys.argv[1]).glob(f"{name}-*.txt"))] for name in names}
print(f"| | {' | '.join(names)} |\n|---{'|---' * len(names)}|")
for row, pattern in ROWS:
    cells = [sorted((m.group(1) for t in runs[name] if (m := re.search(pattern, t))), key=float) for name in names]
    if any(cells):
        print(f"| {row} | " + " | ".join(" / ".join(c) for c in cells) + " |")
bad = [f"{name}: {b}" for name in names for t in runs[name] for b in re.findall(r"bad map\[([^\]]+)\]", t)]
print(f"\nWrong or missing answers: {'; '.join(bad) or 'none'}")
