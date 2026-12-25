# Three shops through the gateways

`together.py gateway` at 449b66b against 675ae91, one seed of ALS. Right items of ten per 100 customers with orders, asked for at the start of 28 days in which they buy. 95% intervals over 10,000 draws of the customers.

| shop | periods from | requests | before | after | change | 95% |
|---|---|---:|---:|---:|---:|---|
| uci | 2010-07-09, 2010-08-06, 2010-09-03, 2010-10-01, 2010-10-29, 2010-11-26, 2010-12-24, 2011-01-21, 2011-02-18, 2011-03-18, 2011-04-15, 2011-05-13, 2011-06-10, 2011-07-08, 2011-08-05, 2011-09-02 | 12,958 | 81.71 | 83.80 | +2.6% | +1.1% to +4.0% |
| electronics | 2020-04-11, 2020-05-09, 2020-06-06, 2020-07-04, 2020-08-01, 2020-08-29 | 40,472 | 5.71 | 6.37 | +11.5% | +7.9% to +15.1% |
| cosmetics | 2019-11-09, 2019-12-07 | 10,837 | 32.07 | 35.45 | +10.6% | +8.3% to +12.8% |

## Beside the best sellers, and how alike the lists are

The best sellers are those of the 14 days before, by customers, as a stranger gets them, without what the customer has bought and filled to ten. The last three columns are the share of all places that the ten commonest items hold and the number of items shown, a mean over the periods.

| shop | best sellers | before less them | after less them | before | after | best sellers |
|---|---:|---|---|---|---|---|
| uci | 54.02 | +27.69 (+25.83 to +29.58) | +29.78 (+27.76 to +31.84) | 46%, 357 | 35%, 494 | 79%, 52 |
| electronics | 5.30 | +0.41 (+0.20 to +0.62) | +1.06 (+0.82 to +1.31) | 61%, 377 | 50%, 2658 | 99%, 16 |
| cosmetics | 29.83 | +2.23 (+1.46 to +3.03) | +5.62 (+4.61 to +6.63) | 65%, 570 | 54%, 2363 | 96%, 20 |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
