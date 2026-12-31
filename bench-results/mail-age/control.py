"""How many contacts a comparison takes: a tenth get the best sellers in place of their own list (docs/DECISIONS.md, D459).

Run it in tools/bundle: uv run --with openpyxl==3.1.5 python ../../bench-results/mail-age/control.py WORK OUT
WORK is a directory of shops.py. The customers with an order before a shop's test period are counted, and those of them who order in its first 28 days.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))

from statistics import NormalDist

import shops

APART, SURE, LEVEL = 1 / 10, 0.8, 0.05
Z = (NormalDist().inv_cdf(1 - LEVEL / 2) + NormalDist().inv_cdf(SURE)) ** 2


def need(p, more):
    """The contacts of both groups, if the share p of those apart order and 1 + more times as many of the others."""
    q = p * (1 + more)
    return Z * (p * (1 - p) / APART + q * (1 - q) / (1 - APART)) / (q - p) ** 2


if __name__ == "__main__":
    lines = ["# How many contacts it takes to see that lists bring orders", "", "Written by `control.py` here.", "",
             "| Shop | customers before | of them order within 28 days | contacts for 10% more | for 20% | for 50% |", "|---|---:|---:|---:|---:|---:|"]
    for name, shop in shops.SHOPS.items():
        first = shops.ms(shop.test)
        rows = shops.lines(pathlib.Path(sys.argv[1]), name, first + 28 * shops.DAY)
        known = {u for u, _, t in rows if t < first}
        p = len({u for u, _, t in rows if t >= first} & known) / len(known)
        lines.append(f"| {name} | {len(known):,} | {100 * p:.1f}% | " + " | ".join(f"{need(p, more):,.0f}" for more in (0.1, 0.2, 0.5)) + " |")
    pathlib.Path(sys.argv[2]).write_text("\n".join(lines) + "\n")
