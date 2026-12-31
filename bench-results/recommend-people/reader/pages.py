"""Holds every number that docs/RUNNING.md and docs/BENCHMARKS.md take from judged.md in a table against it, and what is in bold.

usage: pages.py"""

import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[3]
read = lambda name: (REPO / name).read_text()
cells = lambda line: [x.strip() for x in line.strip().strip("|").split("|")]


def record():
    """Of each part of judged.md its lines, and how many shops or periods and requests it has."""
    out, name = {}, None
    for line in read("bench-results/recommend-people/judged.md").splitlines():
        if line.startswith("### "):
            name = line[4:]
        elif line.startswith("| ") and name:
            first, *more = cells(line)
            out.setdefault(name, {})[first] = more
        if m := re.match(r"(\d+) (shops|periods), ([\d,]+) asked", line):
            out.setdefault(name, {})["asked"] = m[1], m[3]
    return out


def table(name, head):
    text = read(name)
    for line in text[text.index(head):].splitlines()[2:]:
        if not line.startswith("|"):
            return
        yield cells(line)


J = record()
NONE, AUTO, NEW = "without own, new ones", "own auto, all right products", "own auto, new ones"
TEN, BEST, FIVE = "own 10, over 0.6.0's own auto, all right products", "without own, over the best sellers", "own 5, all right products"
seen = differ = 0


def part(label):
    """The part of judged.md that a table's line is of."""
    label = label.replace("`", "").replace("Amazon ", "")
    if m := re.match(r"(marketplace|megamarket), (\d+) shops of ([\d,]+) customers", label):
        name = f"{m[1]}, shops of {m[3].replace(',', '')} customers"
        hold(label, J[name]["asked"][0], m[2])
        return J[name]
    return J["X5" if label.startswith("X5") else f"X5, the customers of remainder {label}" if label.isdigit() else label]


def hold(where, want, got):
    global seen, differ
    if not got:
        return
    seen += 1
    interval = re.search(r"\([-+][\d.]+% to ([-+][\d.]+)%\)", want)
    if got.replace("*", "") != want or interval and ("**" in got) != (float(interval[1]) < 0):
        differ += 1
        print("differs:", where, "| the page:", got, "| judged.md:", want)


def of(p, line, column):
    return p[line][column] if line in p else "nothing"


for label, *got in table("docs/RUNNING.md", "| | new items, without `own` | all items, `\"own\":\"auto\"` | new items, `\"own\":\"auto\"` | all items"):
    p = part(label)
    for line, x in zip((NONE, AUTO, NEW, TEN), got, strict=True):
        hold(f"RUNNING.md, {label}", of(p, line, 2), x)
for label, *got in table("docs/BENCHMARKS.md", "| | Requests | 0.6.0 | 0.6.1 | 0.6.1 over 0.6.0 | over the best sellers |"):
    p = part(label)
    for want, x in zip((p["asked"][1], of(p, NONE, 1), of(p, NONE, 0), of(p, NONE, 2), of(p, BEST, 2)), got, strict=True):
        hold(f"BENCHMARKS.md, new items, {label}", want, x)
for label, *got in table("docs/BENCHMARKS.md", '| | 0.6.0, "auto" | 0.6.1, "auto"'):
    p = part(label)
    for want, x in zip((of(p, AUTO, 1), of(p, AUTO, 0), of(p, AUTO, 2), of(p, NEW, 2), of(p, FIVE, 0), of(p, TEN, 0), of(p, TEN, 2)), got, strict=True):
        hold(f"BENCHMARKS.md, all items, {label}", want, x)
for label, *got in table("docs/BENCHMARKS.md", "| X5's part | Requests"):
    p = part(label)
    for want, x in zip((p["asked"][1], of(p, NONE, 2), of(p, AUTO, 2), of(p, NEW, 2)), got, strict=True):
        hold(f"BENCHMARKS.md, X5's part {label}", want, x)
print(f"{seen} cells, {differ} differ")
