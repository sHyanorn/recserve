# The candidate for 0.6.0 on unread orders

`candidate.py table` at 618ce02f, **a rehearsal on orders that were read before.** It shows that the program runs, and decides nothing.

## The rule

- X5, all: the interval lies above +0.5%: **holds**
- X5, one order: the interval lies above -1.0%: **holds**
- X5, several orders: the interval lies above -0.5%: **holds**
- Iowa, all: the interval lies above -2.0%: **holds**
- X5, new items: the interval lies above -5.0%: **holds**
- 1 to 9, others: the interval lies above +0.0%: **holds**
- 1 to 9, its own: the interval lies above +0.0%: **holds**
- 10 to 49, others: the interval lies above -2.0%: **holds**
- 10 to 49, its own: the interval lies above -2.0%: **holds**
- X5: the general weights change no file: **holds**
- Iowa: the general weights change no file: **holds**
- without own: every answer is 0.5.0's: **holds**
- own 5: every answer is 0.5.0's: **holds**
- 1 to 9, new items: the interval lies above -5.0%, or 2 right items more in all for each one lost: **holds**
- 10 to 49, new items: the interval lies above -5.0%, or 2 right items more in all for each one lost: **does not hold**
- small shops with 50 or more: the general weights change no file: **holds**
- the gateway's lists are those that are counted, but for one in a thousand: **holds**

## Full shops

Right items of ten with `own` "auto", bought before + new, a mean over 3 seeds of ALS, by each side's own builder and gateway. 95% intervals over 10,000 draws of the customers.

| shop | customers | requests | 0.5.0 | the candidate | change |
|---|---|---:|---|---|---|
| X5 | all | 18,968 | 2.8908 + 0.1657 | 2.9510 + 0.1633 | +1.89% (+1.65% to +2.13%) |
| X5 | one order | 786 | 0.8287 + 0.5912 | 0.8554 + 0.6145 | +3.52% (+2.06% to +5.05%) |
| X5 | several orders | 18,182 | 2.9799 + 0.1473 | 3.0416 + 0.1438 | +1.86% (+1.62% to +2.10%) |
| X5 | new items | 18,968 | 2.8908 + 0.1657 | 2.9510 + 0.1633 | -1.44% (-2.30% to -0.58%) |
| Iowa | all | 1,009 | 2.9366 + 0.0674 | 2.9316 + 0.0684 | -0.13% (-1.01% to +0.76%) |
| Iowa | one order | 104 | 1.6763 + 0.3173 | 1.6795 + 0.3205 | +0.32% (-2.89% to +3.70%) |
| Iowa | several orders | 905 | 3.0814 + 0.0387 | 3.0755 + 0.0394 | -0.17% (-1.11% to +0.78%) |
| Iowa | new items | 1,009 | 2.9366 + 0.0674 | 2.9316 + 0.0684 | +1.47% (-2.45% to +5.39%) |

## Small shops

The change by the general weights: the mean over the group's sets, with a 95% interval over draws of each set's shops.

| customers who bought an own item again | asked | over the candidate without them | over 0.5.0 | over list a | over list b | over list c | the share alone over 0.5.0 |
|---|---|---|---|---|---|---|---|
| 1 to 9 | others | +7.6% (+2.8% to +12.8%) | +6.7% (+1.9% to +11.4%) | -2.5% (-2.7% to -2.2%) | -2.9% (-3.3% to -2.7%) | -2.9% (-3.3% to -2.7%) | -0.8% (-4.7% to +6.0%) |
| 1 to 9 | its own | +6.2% (+3.0% to +13.3%) | +6.2% (+0.0% to +21.4%) | -5.5% (-22.7% to +9.7%) | -5.5% (-22.7% to +9.7%) | -5.5% (-22.7% to +9.7%) | +0.0% (-2.9% to +7.1%) |
| 10 to 49 | others | +4.6% (+2.3% to +7.6%) | +4.7% (+2.4% to +7.7%) | -2.9% (-6.8% to +0.6%) | -0.8% (-4.6% to +2.8%) | -1.1% (-5.0% to +2.6%) | +0.1% (-0.3% to +0.6%) |
| 10 to 49 | its own | +2.4% (+0.5% to +4.4%) | +1.9% (-0.1% to +4.2%) | -3.6% (-8.5% to +0.5%) | -0.3% (-5.9% to +4.5%) | -1.5% (-7.4% to +3.5%) | -0.5% (-1.0% to +0.3%) |

What it does to the right items that are new to the customer, and how many more it finds in all for each that it loses:

| customers who bought an own item again | right new items | more in all for each lost |
|---|---:|---:|
| 10 to 49 | -4.7% | 2.7 |
| 1 to 9 | -0.9% | 23.3 |

By set, right items of ten, bought before + new, and of the three sides the own items shown:

| set | who bought an own item again | shops | orders | asked | requests | 0.5.0 | without the general weights | the candidate | list a | list b | list c | BM25 | best sellers |
|---|---|---:|---:|---|---:|---|---|---|---|---|---|---|---|
| cosmetics | 1 to 9 | 1 | 1,021 | others | 1,000 | 0.1430 + 0.2020, 1.63 | 0.1640 + 0.1900, 1.90 | 0.2450 + 0.1750, 2.87 | 0.4390 + 0.0730 | 0.4120 + 0.0730 | 0.4360 + 0.0730 |  |  |
| cosmetics | 1 to 9 | 1 | 1,021 | its own | 83 | 0.4217 + 0.1807, 4.55 | 0.3855 + 0.1928, 4.55 | 0.6024 + 0.1205, 6.39 | 0.7349 + 0.0723 | 0.7108 + 0.0723 | 0.6988 + 0.0723 | 0.5904 + 0.1205 | 0.0361 + 0.3373 |
| cosmetics | 10 to 49 | 7 | 1,908 | others | 7,000 | 0.3976 + 0.1170, 5.79 | 0.3964 + 0.1199, 5.76 | 0.4100 + 0.1176, 5.88 | 0.4696 + 0.0883 | 0.4474 + 0.0883 | 0.4509 + 0.0883 |  |  |
| cosmetics | 10 to 49 | 7 | 1,908 | its own | 1,356 | 0.4624 + 0.1018, 5.97 | 0.4550 + 0.1040, 5.94 | 0.4801 + 0.0944, 6.30 | 0.5804 + 0.0553 | 0.5450 + 0.0553 | 0.5590 + 0.0553 | 0.5560 + 0.0575 | 0.0516 + 0.2412 |
| electronics | 1 to 9 | 3 | 2,740 | others | 3,000 | 0.0500 + 0.0340, 1.44 | 0.0493 + 0.0340, 1.40 | 0.0563 + 0.0333, 1.69 | 0.0583 + 0.0337 | 0.0587 + 0.0337 | 0.0587 + 0.0337 |  |  |
| electronics | 1 to 9 | 3 | 2,740 | its own | 435 | 0.1126 + 0.0368, 2.86 | 0.1126 + 0.0368, 2.81 | 0.1218 + 0.0368, 3.10 | 0.1241 + 0.0437 | 0.1241 + 0.0437 | 0.1241 + 0.0437 | 0.1195 + 0.0207 | 0.0161 + 0.0552 |
| electronics | 10 to 49 | 9 | 5,108 | others | 9,000 | 0.0714 + 0.0349, 1.54 | 0.0714 + 0.0348, 1.55 | 0.0794 + 0.0342, 1.84 | 0.0831 + 0.0310 | 0.0827 + 0.0310 | 0.0827 + 0.0310 |  |  |
| electronics | 10 to 49 | 9 | 5,108 | its own | 2,301 | 0.1204 + 0.0352, 2.69 | 0.1204 + 0.0352, 2.70 | 0.1247 + 0.0339, 2.97 | 0.1265 + 0.0282 | 0.1247 + 0.0282 | 0.1252 + 0.0282 | 0.1195 + 0.0269 | 0.0113 + 0.0400 |

## Beside it, in no line of the rule

| shop | customers | requests | list | right of ten | the candidate over it |
|---|---|---:|---|---|---|
| X5 | all | 18,968 | list a | 2.9876 + 0.0312 | +3.16% (+2.76% to +3.56%) |
| X5 | all | 18,968 | list b | 3.0550 + 0.0312 | +0.91% (+0.55% to +1.27%) |
| X5 | all | 18,968 | list c | 3.0921 + 0.0312 | -0.29% (-0.63% to +0.06%) |
| X5 | all | 18,968 | BM25 | 2.4563 + 0.1644 | +18.83% (+18.19% to +19.47%) |
| X5 | all | 18,968 | best sellers | 1.3050 + 0.5878 | +64.53% (+63.31% to +65.78%) |
| Iowa | all | 1,009 | list a | 2.7939 + 0.0030 | +7.26% (+4.13% to +10.35%) |
| Iowa | all | 1,009 | list b | 2.8127 + 0.0030 | +6.55% (+3.34% to +9.69%) |
| Iowa | all | 1,009 | list c | 2.9782 + 0.0030 | +0.63% (-1.43% to +2.71%) |
| Iowa | all | 1,009 | BM25 | 2.3469 + 0.1219 | +21.52% (+17.58% to +25.38%) |
| Iowa | all | 1,009 | best sellers | 0.7552 + 0.2448 | +200.00% (+186.79% to +213.25%) |

## The orders

- `cosmetics`: 12 cut, 4 refused by the split
- `electronics`: 12 cut
- Of 4,175 lists of the gateway in small shops 4,175 hold the items that are counted, 4,175 in the same order
