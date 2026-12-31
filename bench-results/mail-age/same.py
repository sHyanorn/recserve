"""How many of the customers mailed had the four best sellers themselves in a file of the day (docs/DECISIONS.md, D460).

Run it in tools/bundle after mail_age.py run: uv run python ../../bench-results/mail-age/same.py WORK
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))

import mail_age as ma

for draws in ([0], range(1, ma.DRAWS + 1)):
    for name in ma.shops.SHOPS:
        mails = same = shops = 0
        for draw in draws:
            exports = [json.loads((pathlib.Path(sys.argv[1]) / "mail" / f"{name}-{draw}-{e}.json").read_text()) for e in range(ma.AGES + ma.MAILINGS - 1)]
            if any("refused" in x for x in exports):
                continue
            shops += 1
            for of, answers in zip(ma.asked(*ma.orders_of(pathlib.Path(sys.argv[1]), name, draw)), exports[ma.AGES - 1 :]):
                mails, same = mails + len(of), same + sum(answers[u] == answers[ma.NOBODY] for u in of)
        print(f"{name}{', cut to 2,000 orders' if draws != [0] else ''}: {shops} shops, {mails:,} e-mails, {100 * same / mails:.1f}% with the best sellers themselves", flush=True)
