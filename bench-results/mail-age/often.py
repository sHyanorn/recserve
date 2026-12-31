"""`own` "auto" beside the simple list of docs/RUNNING.md, "Items to buy again", in the e-mails of D461: what the customer bought most often, of equals what sold
more in the last 14 days, and then the best sellers. And beside `own` 4, replayed: of the customer's latest 500 order lines of a year what they bought most often,
of equals the latest, and then the list without `own`. Lines of one order are in no order there, and at a gateway in that of a hash.

Run it in tools/bundle after mail_age.py own: uv run python ../../bench-results/mail-age/often.py WORK
"""

import json
import pathlib
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))

import mail_age as ma
import numpy as np

W, DAYS, K = pathlib.Path(sys.argv[1]), 14 * ma.shops.DAY, ma.K
for draws in ([0], range(1, ma.DRAWS + 1)):
    for name in ma.shops.SHOPS:
        total = defaultdict(lambda: np.zeros(4, int))
        for draw in draws:
            answers = [json.loads((W / "own" / f"{name}-{draw}-{e}.json").read_text()) for e in range(ma.AGES - 1, ma.AGES + ma.MAILINGS - 1)]
            if any("refused" in x for x in answers):
                continue
            rows, first = ma.orders_of(W, name, draw)
            for m, (of, ways) in enumerate(zip(ma.asked(rows, first), answers)):
                at, often, lines = first + m * ma.WEEK, defaultdict(Counter), defaultdict(list)
                sold = Counter(i for _, i, t in rows if at - DAYS <= t < at)
                for u, i, t in rows:
                    if t < at and u in of:
                        often[u][i] += 1
                        lines[u] += [(t, i)] * (t >= at - 365 * ma.shops.DAY)
                for u, (_, buys) in of.items():
                    own = sorted(often[u], key=lambda i: (-often[u][i], -sold[i], i))
                    simple = list(dict.fromkeys([*own[:K], *ways["without `own`"][ma.NOBODY]]))[:K]
                    latest = [i for _, i in sorted(lines[u])[-500:]]
                    most = sorted({*latest}, key=lambda i: (-latest.count(i), latest[::-1].index(i)))
                    four = list(dict.fromkeys([*most[:K], *ways["without `own`"][u]]))[:K]
                    total[u] += K, len(buys & {*ways['`own` "auto"'][u]}), len(buys & {*simple}), len(buys & {*four})
        x = np.array(list(total.values()))
        shares = 100 * x[:, 1:].sum(0) / x[:, 0].sum()
        drawn = ma.shops.resampled(*x.T).astype(float)
        text = f"{name}{', cut to 2,000 orders' if draws != [0] else ''}: of 100 products bought, \"auto\" {shares[0]:.3f}"
        for n, what in ((1, "the simple list"), (2, "`own` 4")):
            low, high = np.percentile(100 * (drawn[:, 1] - drawn[:, 1 + n]) / drawn[:, 0], [2.5, 97.5])
            text += f"; {what} {shares[n]:.3f}, \"auto\" less it {shares[0] - shares[n]:+.3f} ({low:+.3f} to {high:+.3f})"
        print(text, flush=True)
