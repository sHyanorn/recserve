"""The share of the split's line "bought again" on the five shops where `own`
"auto" was measured, and the line that split.py draws from it (D188).

usage: uv run --with openpyxl==3.1.5 python repeats.py DATA OUT

DATA gets the downloads and the lines read of them; delete it afterwards.
Of uci, cosmetics and electronics only the lines before the validation cut
are kept and counted, of X5 and Ta-Feng all that D194 read. The counting is
split.py's own: the rows cut 80/10/10 by time, and of the newest tenth those
whose item the customer had bought at an earlier time.

The rule was set before the shares were counted: the line is the least share
among the shops where customers with several orders got at least GAIN times
as many right items with "auto" as with `own` 5, down to a whole percent.
"""

import math
import pathlib
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import again  # first: it limits BLAS to one thread before numpy loads
import short_histories as sh
import split

GAIN = 1.10
RESULTS = sh.ROOT / "bench-results/again"


def gains():
    """How many times the right items of `own` 5 "auto" has, for customers with several orders, from the tables of D193 and D194."""
    found = {}
    for line in (RESULTS / "gateway.md").read_text().splitlines():
        if m := re.match(r"\| `(\w+)` \| several orders \|.*?, (\d\.\d+) times", line):
            found[m[1]] = float(m[2])
    for line in (RESULTS / "confirm.md").read_text().split("## The rule")[0].splitlines():
        if m := re.match(r"\| (\S+) \| several orders \| [\d,]+ \| ([\d.]+) \| ([\d.]+) \|", line):
            found[m[1]] = round(float(m[3]) / float(m[2]), 2)
    return found


def line_of(shares, gain):
    """The line, by the rule above."""
    return math.floor(100 * min(share for name, share in shares.items() if gain[name] >= GAIN)) / 100


def counted(a):
    """The rows of a shop and the share of the newest tenth that repeat an item of their customer."""
    name, data = a
    if name in again.CONFIRM:
        lines = again.kept_lines(data / name / "lines.csv.gz")
    else:
        lines = sh.lines(sh.load(pathlib.Path(__file__).resolve().parent)[0], data, name)
    rows = sorted((t, u, i) for u, i, t in lines)
    return len(rows), split.bought_again(rows, rows[split.cuts([t for t, *_ in rows])[1]:])


def main(data, out):
    if out.exists():
        sys.exit(f"{out} exists")
    known = (RESULTS / "confirm.md").read_text()
    for name, got in again.fetched(data, False).items():
        if f"- {name}: " not in known or got not in known:
            sys.exit(f"{name}'s file has SHA-256 {got}, which confirm.md does not give")
    again.orders_of_sets(data, data)
    gain = gains()
    with ProcessPoolExecutor(2) as ex:
        found = dict(zip(gain, ex.map(counted, [(name, data) for name in gain])))
    shares = {name: share for name, (_, share) in found.items()}
    sh.write(out, ["# How often customers buy again, as the split counts it", "",
                   f"`repeats.py` at {sh.head()}. The share is the one that `split.py` prints: of the newest tenth of the rows, those whose item the customer had bought before. "
                   "`uci`, `cosmetics` and `electronics` up to their validation cut, X5 and Ta-Feng whole, as D194 read them. The last column is of customers with several orders, from `gateway.md` and `confirm.md`.", "",
                   "| shop | rows | bought again | right items with \"auto\" over `own` 5 |", "|---|---:|---:|---:|",
                   *(f"| {name} | {rows:,} | {share:.1%} | {gain[name]:.2f} times |" for name, (rows, share) in found.items()), "",
                   f"The line, by the rule set before the count (D188): the least share of a shop with {GAIN:.2f} times or more, down to a whole percent, **{line_of(shares, gain):.0%}**."])


if __name__ == "__main__":
    main(*(pathlib.Path(p).resolve() for p in sys.argv[1:3]))
