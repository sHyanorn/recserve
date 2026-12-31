"""The line "bought again" that split.py prints for the exports on the days of the first and the last mailing (docs/DECISIONS.md, D461).

Run it in tools/bundle after mail_age.py run: uv run python ../../bench-results/mail-age/again.py WORK
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools/bundle"))

import mail_age as ma
import split

for name in ma.shops.SHOPS:
    rows, first = ma.orders_of(pathlib.Path(sys.argv[1]), name, 0)
    shares = []
    for at in (first, first + (ma.MAILINGS - 1) * ma.WEEK):
        export = sorted({(t, u, i) for u, i, t in rows if t < at})
        shares.append(split.bought_again(export, export[split.cuts([t for t, *_ in export])[1] :]))
    print(f"{name}: bought again: " + " and ".join(f"{share:.1%}" for share in shares), flush=True)
