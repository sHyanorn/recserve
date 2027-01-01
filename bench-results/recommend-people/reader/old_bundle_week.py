"""How many of a week's customers buy a product that fewer than seven stood behind when the week began and that seven do at its end. Under a gateway that
asks the live state alone a bundle of 0.6.0 is read for such a product (D422). Three weeks of a public shop: the last, and those 8 and 16 weeks before.

usage: old_bundle_week.py uci|cosmetics|electronics"""

import sys

from common import DAY, YEAR, orders, standing, standing_live

name = sys.argv[1]
rows = orders(name)
last = max(t for *_, t in rows)
for back in (0, 8, 16):
    end = last - back * 7 * DAY
    begin = end - 7 * DAY
    built = standing([x for x in rows if x[2] < begin])
    live = standing_live([x for x in rows if x[2] < end], end - YEAR)
    lifted = {i for i in live if live[i] >= 7 and 0 < built[i] < 7}
    week = {u for u, _, t in rows if begin <= t < end}
    those = {u for u, i, t in rows if begin <= t < end and i in lifted}
    print(f"{name}, the week {back} before the last: {len(lifted)} products came to seven, and {len(those)} of {len(week)} customers bought one, {len(those) / len(week):.0%}")
