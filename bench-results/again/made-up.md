# `own` "auto" on orders that had no part in it

`again.py confirm` at 21aa703, on two made-up files. It shows that the program runs and says nothing of `own`. The rule is D194's. Right items among the ten, bought before or not, for each customer who buys in the last 28 days of the file and had bought before them, asked for at their start. The mean over three seeds of ALS. 95% intervals over 10,000 draws of the customers.

| set | customers | requests | `own` 5 | `own` "auto" | BM25 | "auto" less `own` 5 | "auto" less BM25 | over BM25 |
|---|---|---:|---:|---:|---:|---|---|---|
| X5 | all | 1,107 | 2.7492 | 2.9202 | 2.5926 | +0.1710 (+0.1195 to +0.2204) | +0.3276 (+0.2864 to +0.3701) | +12.6% (+11.0% to +14.3%) |
| X5 | several orders | 1,020 | 2.8477 | 3.0301 | 2.7059 | +0.1824 (+0.1291 to +0.2373) | +0.3242 (+0.2807 to +0.3680) | +12.0% (+10.4% to +13.6%) |
| X5 | one order | 87 | 1.5939 | 1.6322 | 1.2644 | +0.0383 (-0.0230 to +0.1034) | +0.3678 (+0.2452 to +0.4981) | +29.1% (+19.4% to +39.4%) |
| Ta-Feng | all | 1,666 | 2.4366 | 2.6739 | 2.3589 | +0.2373 (+0.1971 to +0.2781) | +0.3149 (+0.2803 to +0.3495) | +13.4% (+11.9% to +14.8%) |
| Ta-Feng | several orders | 1,499 | 2.5430 | 2.8043 | 2.4937 | +0.2613 (+0.2166 to +0.3069) | +0.3107 (+0.2744 to +0.3478) | +12.5% (+11.0% to +13.9%) |
| Ta-Feng | one order | 167 | 1.4810 | 1.5030 | 1.1497 | +0.0220 (-0.0120 to +0.0599) | +0.3533 (+0.2595 to +0.4491) | +30.7% (+22.6% to +39.1%) |

## The rule

- X5, all customers: "auto" less `own` 5 lies above 0: **holds**
- X5, all customers: "auto" less BM25, over BM25, lies above -3%: **holds**
- Ta-Feng, all customers: "auto" less `own` 5 does not lie wholly below 0: **holds**
- X5, customers with several orders: "auto" less `own` 5 does not lie wholly below 0: **holds**
- X5, customers with one order: "auto" less `own` 5 does not lie wholly below 0: **holds**
- Ta-Feng, customers with several orders: "auto" less `own` 5 does not lie wholly below 0: **holds**
- Ta-Feng, customers with one order: "auto" less `own` 5 does not lie wholly below 0: **holds**

On made-up files the rule decides nothing.

## Described, in no rule

- X5, all customers: the interval of "auto" less BM25 lies wholly above 0
- Ta-Feng, all customers: the interval of "auto" less BM25 lies wholly above 0

What was bought before and what is new, of the right items:

| set | customers | `own` 5: bought before + new | "auto": bought before + new | BM25: bought before + new | bought before, "auto" less `own` 5 | new, "auto" less `own` 5 |
|---|---|---|---|---|---|---|
| X5 | all | 2.1771 + 0.5721 | 2.7221 + 0.1981 | 2.5736 + 0.0190 | +0.5450 (+0.5041 to +0.5866) | -0.3740 (-0.4095 to -0.3397) |
| X5 | several orders | 2.2696 + 0.5781 | 2.8552 + 0.1748 | 2.6941 + 0.0118 | +0.5856 (+0.5425 to +0.6301) | -0.4033 (-0.4418 to -0.3657) |
| X5 | one order | 1.0920 + 0.5019 | 1.1609 + 0.4713 | 1.1609 + 0.1034 | +0.0690 (+0.0230 to +0.1264) | -0.0307 (-0.0690 to -0.0038) |
| Ta-Feng | all | 1.9826 + 0.4540 | 2.5356 + 0.1383 | 2.3229 + 0.0360 | +0.5530 (+0.5188 to +0.5880) | -0.3157 (-0.3427 to -0.2891) |
| Ta-Feng | several orders | 2.0961 + 0.4470 | 2.7060 + 0.0983 | 2.4696 + 0.0240 | +0.6100 (+0.5735 to +0.6480) | -0.3487 (-0.3783 to -0.3204) |
| Ta-Feng | one order | 0.9641 + 0.5170 | 1.0060 + 0.4970 | 1.0060 + 0.1437 | +0.0419 (+0.0120 to +0.0719) | -0.0200 (-0.0399 to -0.0040) |

How many own items "auto" shows, in percent of the requests:

| set | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| X5 | 0.0% | 0.0% | 1.0% | 1.5% | 2.3% | 3.3% | 4.8% | 5.8% | 12.0% | 39.6% | 29.6% |
| Ta-Feng | 0.0% | 0.4% | 1.0% | 2.0% | 3.9% | 3.2% | 3.5% | 5.5% | 9.3% | 17.6% | 53.7% |

## The data

- X5: the period begins on 2019-02-19; BM25's setting is 2, the best on the 28 days before; the file has SHA-256 `790e58d10c41f19f0e03603b15d605234e79ac16866f0e7aed7d484f3dfe37d2`
- Ta-Feng: the period begins on 2001-02-01; BM25's setting is 1, the best on the 28 days before; the file has SHA-256 `ade0412dd06e1ea3768caca4e58d5e75ad5bc804e25afa3d7fa4806e9a71c160`

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
