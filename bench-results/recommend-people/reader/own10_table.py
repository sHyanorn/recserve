"""Sums up own10-shops.csv: what `own` 10 finds over "auto" at each kind of shop, and by the share of the order lines that are of products which seven customers bought.

usage: own10_table.py [FILE]    FILE: the lines of own10.py, or else those here

Right products among ten, all of them. The 95% intervals are over 4,000 draws of whole shops."""

import csv
import pathlib
import sys

import numpy as np

with open(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("own10-shops.csv"), newline="") as f:
    shops = [x for x in csv.DictReader(f) if x["own 10"] != "refused"]  # by the build, for too few customers who came back


def change(some, a, b):
    n = len(some)
    drawn = np.vstack([np.ones(n), np.random.default_rng(1).multinomial(n, np.full(n, 1 / n), 4000)])
    x, y = (drawn @ np.array([float(s[how]) for s in some]) for how in (a, b))
    z = x[y > 0] / y[y > 0] - 1
    return f"{z[0]:+.1%} ({np.percentile(z[1:], 2.5):+.1%} to {np.percentile(z[1:], 97.5):+.1%})"


def line(what, some):
    asked = sum(int(s["asked"]) for s in some)
    print(f"{what}: {len(some)} shops, {asked} asked; own 10 over auto {change(some, 'own 10', 'auto')}, over 0.6.0's auto {change(some, 'own 10', '0.6.0 auto')}; auto over 0.6.0's {change(some, 'auto', '0.6.0 auto')}")


share = "share of lines on items of seven"
for kind in dict.fromkeys(s["shop"] for s in shops):
    some = [s for s in shops if s["shop"] == kind]
    mean = lambda k: np.mean([float(s[k].rstrip("%")) for s in some])
    line(f"{kind} orders, {mean('lines per item'):.1f} lines per item, {mean(share):.0f}% of the lines on items of seven", some)
for lo, hi in ((0, 10), (10, 20), (20, 30), (30, 50), (50, 100)):
    if some := [s for s in shops if lo <= float(s[share].rstrip("%")) < hi]:
        line(f"{lo}% to {hi}% of the lines on items of seven", some)
