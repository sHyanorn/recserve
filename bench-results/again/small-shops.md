# `own` "auto" in small shops

`rankers.py small-auto` at b99379b: shops of 200, 400, 800, 1600 customers drawn from the three shops' with all of their orders, so that fewer than 500 requests teach and the ranker is a linear score drawn to general weights (D162). Right items among the ten of `"auto"`, bought before or not, for up to 1,000 customers of the same shop who are not in the small one, asked at the start of 28 days in which they buy, by the small shop's bundle and events and their own histories. Before is the ranker of 44d18aa with its shift and now is build.py's, both worked out in one process. 95% intervals over 10,000 draws of the shops.

| shops drawn from | shops | requests that teach, the least, the median and the most | right before | now | change | 95%, over the shops | own items shown, before and now |
|---|---:|---|---:|---:|---:|---|---|
| uci | 30 | 31, 88, 349 | 2.9538 | 2.9642 | +0.4% | -0.8% to +1.6% | 9.0, 9.3 |
| electronics | 19 | 1, 10, 27 | 0.0538 | 0.0607 | +12.8% | +2.1% to +22.8% | 1.2, 1.3 |
| cosmetics | 31 | 1, 10, 40 | 0.4205 | 0.4631 | +10.1% | +1.7% to +19.5% | 3.4, 4.7 |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
