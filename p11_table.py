"""Sums up p11_own10.py: of each kind of shop the right items among ten and the changes, with 95% intervals over draws of whole shops, and by the share of the order lines on items that seven customers bought.
usage: p11_table.py"""
import glob, json
import numpy as np
S = "/tmp/claude-0/s/786738954646/scratchpad/work/p11/"
PAIRS = [("own 10", "auto", 0), ("own 10", "0.6.0 auto", 0), ("auto", "0.6.0 auto", 0), ("own 10", "list a", 0), ("auto", "list a", 0), ("own 10", "auto", 1)]
right = lambda shops, how, c: np.array([sum(v[c] for v in x["lists"][how]) for x in shops], float)
def change(shops, a, b, c=0):
    n = len(shops); w = np.vstack([np.ones(n), np.random.default_rng(1).multinomial(n, np.full(n, 1 / n), 4000)]); x, y = w @ right(shops, a, c), w @ right(shops, b, c)
    z = x[y > 0] / y[y > 0] - 1; return f"{z[0]:+.1%} ({np.percentile(z[1:], 2.5):+.1%} to {np.percentile(z[1:], 97.5):+.1%})" if len(z) > 1 else "-"
every = []
for f in sorted(glob.glob(S + "*.jsonl")):
    d = [json.loads(l) for l in open(f)]; ok = [x for x in d if "refused" not in x]; every += ok
    if not ok: continue
    m = lambda k: np.mean([x[k] for x in ok]); less = right(ok, "own 10", 0) - right(ok, "auto", 0)
    print(f"{ok[0]['shop']}: {len(ok)} shops, {len(d) - len(ok)} that the build refused, {m('customers'):.0f} customers, {m('lines per item'):.1f} lines per item, {m('seven'):.0%} of the lines on items of seven, {sum(x['asked'] for x in ok)} asked; own 10 finds fewer than auto in {(less < 0).sum()}, more in {(less > 0).sum()}")
    for a, b, c in PAIRS: print(f"   {a} over {b}{', new ones' if c else ''}: {change(ok, a, b, c)}")
for lo, hi in ((0, .1), (.1, .2), (.2, .3), (.3, .5), (.5, 1)):
    some = [x for x in every if lo <= x["seven"] < hi]
    if some: print(f"{lo:.0%} to {hi:.0%} of the lines on items of seven, {len(some)} shops: own 10 over auto {change(some, 'own 10', 'auto')}")
