# The shops period by period

`rankers.py periods` at 4d08ec4, from what `path` computed: right items of ten, a mean over ALS's seeds, by the ranker before and by the builder's, with bundles built at each period's start. 95% intervals over 10,000 draws of the customers. The newest tenth of the orders teaches the ranker. The item is the one whose right places fell the most, and how many of them went.

| shop | from | the newest tenth | customers in it who had bought before | requests | right before | after | change | 95% | the item that lost most |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| uci | 2010-07-09 | 21 days | 596 | 690 | 587 | 577 | -1.8% | -6.8% to +2.8% | 12 to 7 |
| uci | 2010-08-06 | 25 days | 657 | 693 | 522 | 561 | +7.6% | +3.8% to +11.6% | 15 to 6 |
| uci | 2010-09-03 | 29 days | 725 | 842 | 701 | 759 | +8.3% | +3.9% to +12.6% | 18 to 4 |
| uci | 2010-10-01 | 22 days | 736 | 1,048 | 990 | 1045 | +5.6% | +0.7% to +10.5% | 90 to 39 |
| uci | 2010-10-29 | 20 days | 844 | 1,219 | 1132 | 1233 | +8.9% | +5.1% to +12.8% | 60 to 11 |
| uci | 2010-11-26 | 18 days | 984 | 956 | 733 | 712 | -2.9% | -7.6% to +1.7% | 25 to 6 |
| uci | 2010-12-24 | 30 days | 1,086 | 445 | 261 | 273 | +4.3% | -3.1% to +12.1% | 24 to 11 |
| uci | 2011-01-21 | 52 days | 1,075 | 655 | 496 | 446 | -10.1% | -16.0% to -4.3% | 78 to 52 |
| uci | 2011-02-18 | 70 days | 1,095 | 651 | 485 | 482 | -0.6% | -5.9% to +4.7% | 45 to 25 |
| uci | 2011-03-18 | 64 days | 1,137 | 805 | 570 | 617 | +8.3% | +3.3% to +13.3% | 45 to 27 |
| uci | 2011-04-15 | 57 days | 1,208 | 725 | 564 | 543 | -3.6% | -8.9% to +1.7% | 72 to 32 |
| uci | 2011-05-13 | 60 days | 1,293 | 848 | 932 | 997 | +7.0% | +4.0% to +10.0% | 68 to 47 |
| uci | 2011-06-10 | 63 days | 1,379 | 773 | 685 | 663 | -3.2% | -7.3% to +1.0% | 51 to 40 |
| uci | 2011-07-08 | 62 days | 1,435 | 768 | 665 | 651 | -2.2% | -7.3% to +2.9% | 26 to 7 |
| uci | 2011-08-05 | 65 days | 1,413 | 745 | 516 | 585 | +13.4% | +7.3% to +19.4% | 33 to 24 |
| uci | 2011-09-02 | 71 days | 1,384 | 983 | 689 | 729 | +5.9% | +0.7% to +11.1% | 59 to 19 |
| electronics | 2020-04-11 | 18 days | 1,214 | 1,564 | 61 | 67 | +10.4% | -14.2% to +35.5% | 14 to 0 |
| electronics | 2020-05-09 | 7 days | 767 | 4,616 | 210 | 229 | +9.0% | +2.5% to +15.6% | 7 to 4 |
| electronics | 2020-06-06 | 8 days | 2,369 | 6,928 | 398 | 437 | +9.9% | +3.4% to +16.6% | 7 to 0 |
| electronics | 2020-07-04 | 12 days | 3,547 | 5,877 | 382 | 332 | -13.2% | -20.3% to -5.9% | 74 to 26 |
| electronics | 2020-08-01 | 6 days | 2,633 | 10,518 | 583 | 658 | +12.9% | +5.7% to +20.2% | 45 to 2 |
| electronics | 2020-08-29 | 12 days | 6,405 | 10,969 | 655 | 852 | +30.1% | +23.6% to +36.5% | 38 to 17 |
| cosmetics | 2019-11-09 | 2 days | 766 | 5,369 | 1875 | 2106 | +12.3% | +9.5% to +15.2% | 140 to 83 |
| cosmetics | 2019-12-07 | 7 days | 1,961 | 5,468 | 1674 | 1823 | +8.9% | +5.6% to +12.3% | 97 to 40 |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
