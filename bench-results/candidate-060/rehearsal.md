# The candidate for 0.6.0 on unread orders

`candidate.py table` at 014a39f7, **a rehearsal on orders that were read before.** It shows that the program runs, and decides nothing.

**If it decided: The share goes in where 50 or more customers bought an item again, and every other shop gets 0.5.0's weights (build.py's FEW_ARE_DRAWN is False).**

## The rule

| line | the change over 0.5.0 | |
|---|---|---|
| X5, all: the interval lies above +0.5% | +1.89% (+1.65% to +2.13%) | holds |
| X5, one order: the interval lies above -1.0% | +3.52% (+2.07% to +5.07%) | holds |
| X5, several orders: the interval lies above -0.5% | +1.86% (+1.62% to +2.10%) | holds |
| X5, new items: the interval lies above -5.0% | -1.44% (-2.29% to -0.58%) | holds |
| Iowa, all: the interval lies above -2.0% | -0.13% (-1.01% to +0.77%) | holds |
| Iowa, new items: the interval lies above -15.0% | +1.47% (-2.31% to +6.10%) | holds |
| 1 to 9, others: the interval lies above +0.0% | +6.75% (+1.89% to +11.39%) | holds |
| 1 to 9, its own: the interval lies above +0.0% | +6.15% (+0.00% to +21.43%) | **does not hold** |
| 10 to 49, others: the interval lies above -2.0% | +4.71% (+2.36% to +7.69%) | holds |
| 10 to 49, its own: the interval lies above -2.0% | +1.89% (-0.07% to +4.15%) | holds |
| 50 or more, others: the interval lies above -2.0% | +0.44% (+0.13% to +0.91%) | holds |
| 50 or more, its own: the interval lies above -2.0% | +1.06% (-1.34% to +2.96%) | holds |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -0.94% (-2.17% to +0.00%) | holds |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.04% (-7.13% to +0.71%) | **does not hold** |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -2.88% (-4.94% to -1.05%) | holds |
| X5 and Iowa: without `own` and with 5 every answer is 0.5.0's, item by item, scores included | | holds |
| X5 and Iowa: 50 or more customers who bought an item again teach each bundle | | holds |
| small shops: the lists of either side's gateway hold the items that are counted, but for one in a thousand | | holds |

## Full shops

Right items of ten with `own` "auto", bought before + new, a mean over 3 seeds of ALS, by each side's own builder and gateway. 95% intervals over 10,000 draws of the customers.

| shop | customers | requests | 0.5.0 | the candidate | change |
|---|---|---:|---|---|---|
| X5 | all | 18,968 | 2.8908 + 0.1657 | 2.9510 + 0.1633 | +1.89% (+1.65% to +2.13%) |
| X5 | one order | 786 | 0.8287 + 0.5912 | 0.8554 + 0.6145 | +3.52% (+2.07% to +5.07%) |
| X5 | several orders | 18,182 | 2.9799 + 0.1473 | 3.0416 + 0.1438 | +1.86% (+1.62% to +2.10%) |
| X5 | new items | 18,968 | 2.8908 + 0.1657 | 2.9510 + 0.1633 | -1.44% (-2.29% to -0.58%) |
| Iowa | all | 1,009 | 2.9366 + 0.0674 | 2.9316 + 0.0684 | -0.13% (-1.01% to +0.77%) |
| Iowa | one order | 104 | 1.6763 + 0.3173 | 1.6795 + 0.3205 | +0.32% (-2.80% to +3.76%) |
| Iowa | several orders | 905 | 3.0814 + 0.0387 | 3.0755 + 0.0394 | -0.17% (-1.10% to +0.79%) |
| Iowa | new items | 1,009 | 2.9366 + 0.0674 | 2.9316 + 0.0684 | +1.47% (-2.31% to +6.10%) |

## Small shops

The candidate's change: the mean over the group's sets, with a 95% interval over draws of each set's shops.

| customers who bought an own item again | asked | over 0.5.0 | over list a | over list b | over list c |
|---|---|---|---|---|---|
| 1 to 9 | others | +6.7% (+1.9% to +11.4%) | -2.5% (-2.7% to -2.2%) | -2.9% (-3.3% to -2.7%) | -2.9% (-3.3% to -2.7%) |
| 1 to 9 | its own | +6.2% (+0.0% to +21.4%) | -5.5% (-22.7% to +9.7%) | -5.5% (-22.7% to +9.7%) | -5.5% (-22.7% to +9.7%) |
| 1 to 9 | new items | -0.9% (-2.2% to +0.0%) |  |  |  |
| 10 to 49 | others | +4.7% (+2.4% to +7.7%) | -2.9% (-6.8% to +0.6%) | -0.8% (-4.6% to +2.8%) | -1.1% (-5.0% to +2.6%) |
| 10 to 49 | its own | +1.9% (-0.1% to +4.2%) | -3.6% (-8.5% to +0.5%) | -0.3% (-5.9% to +4.5%) | -1.5% (-7.4% to +3.5%) |
| 10 to 49 | new items | -3.0% (-7.1% to +0.7%) |  |  |  |
| 50 or more | others | +0.4% (+0.1% to +0.9%) | +3.5% (+1.0% to +6.7%) | +3.8% (+0.6% to +7.8%) | -0.5% (-2.1% to +1.1%) |
| 50 or more | its own | +1.1% (-1.3% to +3.0%) | +2.3% (-0.4% to +6.1%) | +4.4% (+2.0% to +10.6%) | -0.7% (-3.0% to +3.6%) |
| 50 or more | new items | -2.9% (-4.9% to -1.1%) |  |  |  |

How many more right items in all it finds for each new one that it loses: 1 to 9: 22.3; 10 to 49: 3.8; 50 or more: 19.4.

By set, right items of ten, bought before + new, and of the two sides the own items shown:

| set | who bought an own item again | shops | orders | asked | requests | 0.5.0 | the candidate | list a | list b | list c | BM25 | best sellers |
|---|---|---:|---:|---|---:|---|---|---|---|---|---|---|
| cosmetics | 1 to 9 | 1 | 1,021 | others | 1,000 | 0.1430 + 0.2020, 1.63 | 0.2450 + 0.1750, 2.87 | 0.4390 + 0.0730 | 0.4120 + 0.0730 | 0.4360 + 0.0730 |  |  |
| cosmetics | 1 to 9 | 1 | 1,021 | its own | 83 | 0.4217 + 0.1807, 4.55 | 0.6024 + 0.1205, 6.39 | 0.7349 + 0.0723 | 0.7108 + 0.0723 | 0.6988 + 0.0723 | 0.5904 + 0.1205 | 0.0361 + 0.3373 |
| cosmetics | 10 to 49 | 7 | 1,908 | others | 7,000 | 0.3976 + 0.1170, 5.79 | 0.4100 + 0.1176, 5.88 | 0.4696 + 0.0883 | 0.4474 + 0.0883 | 0.4509 + 0.0883 |  |  |
| cosmetics | 10 to 49 | 7 | 1,908 | its own | 1,356 | 0.4624 + 0.1018, 5.97 | 0.4801 + 0.0944, 6.30 | 0.5804 + 0.0553 | 0.5450 + 0.0553 | 0.5590 + 0.0553 | 0.5560 + 0.0575 | 0.0516 + 0.2412 |
| electronics | 1 to 9 | 3 | 2,740 | others | 3,000 | 0.0500 + 0.0340, 1.44 | 0.0563 + 0.0333, 1.69 | 0.0583 + 0.0337 | 0.0587 + 0.0337 | 0.0587 + 0.0337 |  |  |
| electronics | 1 to 9 | 3 | 2,740 | its own | 435 | 0.1126 + 0.0368, 2.86 | 0.1218 + 0.0368, 3.10 | 0.1241 + 0.0437 | 0.1241 + 0.0437 | 0.1241 + 0.0437 | 0.1195 + 0.0207 | 0.0161 + 0.0552 |
| electronics | 10 to 49 | 9 | 5,108 | others | 9,000 | 0.0714 + 0.0349, 1.54 | 0.0794 + 0.0342, 1.84 | 0.0831 + 0.0310 | 0.0827 + 0.0310 | 0.0827 + 0.0310 |  |  |
| electronics | 10 to 49 | 9 | 5,108 | its own | 2,301 | 0.1204 + 0.0352, 2.69 | 0.1247 + 0.0339, 2.97 | 0.1265 + 0.0282 | 0.1247 + 0.0282 | 0.1252 + 0.0282 | 0.1195 + 0.0269 | 0.0113 + 0.0400 |
| uci | 50 or more | 4 | 2,353 | others | 1,222 | 2.9280 + 0.0507, 8.86 | 2.9435 + 0.0483, 8.90 | 2.8781 + 0.0115 | 2.8699 + 0.0115 | 2.9959 + 0.0115 |  |  |
| uci | 50 or more | 4 | 2,353 | its own | 260 | 3.2192 + 0.0346, 9.18 | 3.2538 + 0.0346, 9.21 | 3.2038 + 0.0115 | 3.1385 + 0.0115 | 3.3000 + 0.0115 | 2.8346 + 0.0115 | 0.7577 + 0.2192 |

## Beside it, in no line of the rule

| shop | requests | list | right of ten | the candidate over it |
|---|---:|---|---|---|
| X5 | 18,968 | list a | 2.9876 + 0.0312 | +3.16% (+2.75% to +3.56%) |
| X5 | 18,968 | list b | 3.0550 + 0.0312 | +0.91% (+0.55% to +1.28%) |
| X5 | 18,968 | list c | 3.0921 + 0.0312 | -0.29% (-0.63% to +0.06%) |
| X5 | 18,968 | BM25 | 2.4563 + 0.1644 | +18.83% (+18.15% to +19.50%) |
| X5 | 18,968 | best sellers | 1.3050 + 0.5878 | +64.53% (+63.03% to +66.03%) |
| Iowa | 1,009 | list a | 2.7939 + 0.0030 | +7.26% (+4.11% to +10.49%) |
| Iowa | 1,009 | list b | 2.8127 + 0.0030 | +6.55% (+3.32% to +9.85%) |
| Iowa | 1,009 | list c | 2.9782 + 0.0030 | +0.63% (-1.41% to +2.74%) |
| Iowa | 1,009 | BM25 | 2.3469 + 0.1219 | +21.52% (+17.33% to +25.91%) |
| Iowa | 1,009 | best sellers | 0.7552 + 0.2448 | +200.00% (+177.73% to +225.38%) |

## The orders

`marketplace` is [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), `megamarket` [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket) (CC BY 4.0), and Iowa [Iowa Liquor Sales, 2024](https://catalog.data.gov/dataset/iowa-liquor-sales-2024) (CC BY 4.0).

- `cosmetics`: 12 cut, 4 refused by the split
- `electronics`: 12 cut
- `uci`: 4 cut
- Of 4,435 lists of the gateway of 0.5.0 in small shops 4,435 hold the items that are counted, 4,435 in the same order
- Of 4,435 lists of the gateway of the candidate in small shops 4,435 hold the items that are counted, 4,435 in the same order
