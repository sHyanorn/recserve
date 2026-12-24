"""What a draw of customers does to what compare-bundles says (docs/DECISIONS.md D197): one comparison of every customer of a shop,
and ten draws of compare_bundles.ASKED of them.

usage: draws.py DATA A B     as compare_bundles.py takes them for the category Shop, with tools/bundle on PYTHONPATH
"""
import contextlib
import io
import sys

import compare_bundles as c

import numpy as np

asked, c.ASKED, kept, right = c.ASKED, sys.maxsize, [], c.hits
c.hits = lambda *lists: kept.append(right(*lists)) or kept[-1]
with contextlib.redirect_stdout(io.StringIO()):
    c.main(*sys.argv[1:4], "Shop")
a, b, best = kept[0], kept[1], kept[4]  # after those of customers with orders before
print(f"| customers | right of {c.K}: A | B | B - A, 95% interval | B / A, 95% interval | says |\n|---|---:|---:|---:|---:|---|")
for n in range(11):
    some = np.random.default_rng(n).permutation(len(a))[: asked if n else len(a)]
    interval, difference, ratio = c.figures(a[some], b[some])
    said = c.verdict(*interval), *(c.against_the_best(name, *c.figures(best[some], x[some])[0]) for name, x in (("A", a), ("B", b)))
    print(f"| {f'draw {n}, ' if n else 'all '}{len(some)} | {a[some].mean():.4f} | {b[some].mean():.4f} | {difference} | {ratio} | {' '.join(said)} |", flush=True)
