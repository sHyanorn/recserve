# Rankers for a customer's own items: the judgement

`own_rankers.py judge` at f5693c7. The shops' odd periods and X5's samples 3 and 4: no system was chosen on them. A request for each customer who buys in the 28 days from a period's start and had bought before. A mean over 3 seeds of ALS, 10,000 draws of the customers.

Judged: **weights, three more numbers**. The rule is D204's in docs/DECISIONS.md.

- X5, all customers: the interval of the gain lies above 0: **holds**
- uci, all customers: the interval of the gain lies above 0: **holds**
- X5, all customers: the gain is 2% or more: **holds**
- uci, all customers: the gain is 2% or more: **does not hold**
- uci, all: the interval does not lie wholly below 0, on the half that judges: **holds**
- uci, customers with one order: the interval does not lie wholly below 0, on the half that judges: **holds**
- uci, customers with several orders: the interval does not lie wholly below 0, on the half that judges: **holds**
- electronics, all: the interval does not lie wholly below 0, on the half that judges: **holds**
- electronics, customers with one order: the interval does not lie wholly below 0, on the half that judges: **holds**
- electronics, customers with several orders: the interval does not lie wholly below 0, on the half that judges: **holds**
- cosmetics, all: the interval does not lie wholly below 0, on the half that judges: **holds**
- cosmetics, customers with one order: the interval does not lie wholly below 0, on the half that judges: **holds**
- cosmetics, customers with several orders: the interval does not lie wholly below 0, on the half that judges: **holds**
- X5, all: the interval does not lie wholly below 0, on the half that judges: **holds**
- X5, customers with one order: the interval does not lie wholly below 0, on the half that judges: **holds**
- X5, customers with several orders: the interval does not lie wholly below 0, on the half that judges: **holds**
- uci, all: the interval does not lie wholly below 0, on both halves: **holds**
- uci, customers with one order: the interval does not lie wholly below 0, on both halves: **holds**
- uci, customers with several orders: the interval does not lie wholly below 0, on both halves: **holds**
- electronics, all: the interval does not lie wholly below 0, on both halves: **holds**
- electronics, customers with one order: the interval does not lie wholly below 0, on both halves: **holds**
- electronics, customers with several orders: the interval does not lie wholly below 0, on both halves: **holds**
- cosmetics, all: the interval does not lie wholly below 0, on both halves: **holds**
- cosmetics, customers with one order: the interval does not lie wholly below 0, on both halves: **holds**
- cosmetics, customers with several orders: the interval does not lie wholly below 0, on both halves: **holds**
- X5, all: the interval does not lie wholly below 0, on both halves: **holds**
- X5, customers with one order: the interval does not lie wholly below 0, on both halves: **holds**
- X5, customers with several orders: the interval does not lie wholly below 0, on both halves: **holds**
- a request takes at most 1.0 ms more, own auto, the median: **holds**
- a request takes at most 2.0 ms more, own auto, the 99th percentile: **holds**
- a request takes at most 0.2 ms more, without own, the median: **holds**

By the rule it does **not** take the place of D191.

## The half that judges

Right items among the ten with `own` "auto": all (bought before + new, own items shown), and the change over today's with its 95% interval over the customers.

### All customers

| | `uci`, 6,829 requests | `electronics`, 21,462 requests | `cosmetics`, 5,468 requests | `X5`, 70,239 requests |
|---|---|---|---|---|
| today | 3.1014 (3.0319 + 0.0696, 9.1) | 0.1325 (0.0837 + 0.0489, 2.9) | 0.6794 (0.5207 + 0.1587, 6.4) | 3.0496 (2.8987 + 0.1509, 8.7) |
| weights, three more numbers | 3.1172 (3.0482 + 0.0690, 9.1), +0.5% (+0.1% to +0.9%) | 0.1330 (0.0843 + 0.0487, 2.9), +0.4% (-0.1% to +0.9%) | 0.7146 (0.5557 + 0.1589, 6.4), +5.2% (+4.1% to +6.3%) | 3.1254 (2.9758 + 0.1496, 8.6), +2.5% (+2.3% to +2.6%) |
| implicit's BM25, the best of its settings for these requests | 2.5462 (2.4229 + 0.1233, 8.4), -17.9% (-19.2% to -16.6%), setting 3 | 0.1145 (0.0844 + 0.0301, 3.0), -13.6% (-15.9% to -11.4%), setting 6 | 0.5644 (0.5048 + 0.0596, 7.6), -16.9% (-19.3% to -14.6%), setting 6 | 2.5713 (2.4285 + 0.1428, 8.5), -15.7% (-16.0% to -15.4%), setting 6 |
| the times bought, in the best number of places for these requests | 2.6655 (2.6396 + 0.0259, 9.6), -14.1% (-15.1% to -13.0%), 10 places | 0.1322 (0.0842 + 0.0480, 3.0), -0.2% (-1.0% to +0.5%), 9 places | 0.6194 (0.4700 + 0.1494, 6.6), -8.8% (-10.5% to -7.1%), 8 places | 2.8957 (2.8581 + 0.0376, 9.6), -5.0% (-5.3% to -4.8%), 10 places |
| the times bought, in all ten places | 2.6655 (2.6396 + 0.0259, 9.6), -14.1% (-15.1% to -13.0%) | 0.1318 (0.0847 + 0.0471, 3.1), -0.6% (-1.3% to +0.2%) | 0.5955 (0.5208 + 0.0747, 7.8), -12.3% (-14.4% to -10.4%) | 2.8957 (2.8581 + 0.0376, 9.6), -5.0% (-5.3% to -4.8%) |

### Customers with one order

| | `uci`, 923 requests | `electronics`, 10,401 requests | `cosmetics`, 2,943 requests | `X5`, 3,368 requests |
|---|---|---|---|---|
| today | 1.9628 (1.7122 + 0.2506, 7.3) | 0.1055 (0.0534 + 0.0521, 1.4) | 0.5867 (0.4115 + 0.1752, 5.6) | 1.4236 (0.8423 + 0.5813, 4.8) |
| weights, three more numbers | 1.9841 (1.7324 + 0.2517, 7.3), +1.1% (-0.1% to +2.3%) | 0.1055 (0.0534 + 0.0521, 1.4), +0.0% (+0.0% to +0.0%) | 0.5947 (0.4132 + 0.1816, 5.5), +1.4% (+0.1% to +2.6%) | 1.4710 (0.8614 + 0.6096, 4.4), +3.3% (+2.6% to +4.1%) |
| implicit's BM25, the best of its settings for these requests | 1.7010 (1.2470 + 0.4540, 4.9), -13.3% (-17.2% to -9.5%), setting 6 | 0.0858 (0.0537 + 0.0320, 1.4), -18.7% (-22.7% to -14.7%), setting 6 | 0.5063 (0.4156 + 0.0907, 6.2), -13.7% (-16.8% to -10.6%), setting 6 | 1.0606 (0.8037 + 0.2568, 5.3), -25.5% (-27.6% to -23.4%), setting 6 |
| the times bought, in the best number of places for these requests | 1.4691 (1.3369 + 0.1322, 8.5), -25.2% (-29.1% to -21.3%), 10 places | 0.1058 (0.0538 + 0.0520, 1.4), +0.3% (+0.0% to +0.8%), 9 places | 0.5471 (0.3955 + 0.1515, 6.1), -6.8% (-8.8% to -4.8%), 9 places | 1.3034 (0.8201 + 0.4834, 5.7), -8.4% (-9.7% to -7.1%), 9 places |
| the times bought, in all ten places | 1.4691 (1.3369 + 0.1322, 8.5), -25.2% (-29.1% to -21.3%) | 0.1058 (0.0538 + 0.0520, 1.4), +0.3% (+0.0% to +0.8%) | 0.5322 (0.4118 + 0.1204, 6.4), -9.3% (-11.5% to -7.1%) | 1.2924 (0.8548 + 0.4375, 6.0), -9.2% (-10.6% to -7.9%) |

### Customers with several orders

| | `uci`, 5,906 requests | `electronics`, 11,061 requests | `cosmetics`, 2,525 requests | `X5`, 66,871 requests |
|---|---|---|---|---|
| today | 3.2794 (3.2381 + 0.0413, 9.4) | 0.1580 (0.1122 + 0.0458, 4.3) | 0.7875 (0.6481 + 0.1394, 7.3) | 3.1315 (3.0022 + 0.1293, 8.9) |
| weights, three more numbers | 3.2943 (3.2539 + 0.0405, 9.4), +0.5% (+0.1% to +0.8%) | 0.1590 (0.1134 + 0.0456, 4.3), +0.6% (-0.2% to +1.4%) | 0.8544 (0.7218 + 0.1325, 7.5), +8.5% (+6.7% to +10.3%) | 3.2088 (3.0823 + 0.1265, 8.9), +2.5% (+2.3% to +2.6%) |
| implicit's BM25, the best of its settings for these requests | 2.6793 (2.5808 + 0.0985, 8.5), -18.3% (-19.7% to -16.9%), setting 3 | 0.1415 (0.1132 + 0.0283, 4.6), -10.5% (-13.2% to -7.7%), setting 6 | 0.6321 (0.6087 + 0.0234, 9.1), -19.7% (-23.2% to -16.2%), setting 6 | 2.6474 (2.5103 + 0.1371, 8.6), -15.5% (-15.8% to -15.1%), setting 6 |
| the times bought, in the best number of places for these requests | 2.8525 (2.8432 + 0.0093, 9.7), -13.0% (-14.1% to -11.9%), 10 places | 0.1571 (0.1127 + 0.0443, 4.5), -0.6% (-1.8% to +0.6%), 9 places | 0.7067 (0.5814 + 0.1253, 7.6), -10.3% (-13.0% to -7.6%), 8 places | 2.9765 (2.9590 + 0.0175, 9.8), -5.0% (-5.2% to -4.7%), 10 places |
| the times bought, in all ten places | 2.8525 (2.8432 + 0.0093, 9.7), -13.0% (-14.1% to -11.9%) | 0.1562 (0.1137 + 0.0425, 4.6), -1.1% (-2.3% to +0.0%) | 0.6693 (0.6479 + 0.0214, 9.3), -15.0% (-18.2% to -11.9%) | 2.9765 (2.9590 + 0.0175, 9.8), -5.0% (-5.2% to -4.7%) |

### Without `own`

Right items of lists without the customer's own items. The systems for own items alone leave them as they are.

| | `uci`, 6,829 requests | `electronics`, 21,462 requests | `cosmetics`, 5,468 requests | `X5`, 70,239 requests |
|---|---|---|---|---|
| today | 0.8871 | 0.0658 | 0.3335 | 0.8137 |

## Both halves

The change over today's, all right items, for the judged one.

| | `uci` | `electronics` | `cosmetics` | `X5` |
|---|---|---|---|---|
| all | +0.6% (+0.3% to +0.8%) | +0.3% (-0.1% to +0.7%) | +2.6% (+1.9% to +3.2%) | +2.4% (+2.3% to +2.5%) |
| one order | +1.3% (+0.5% to +2.2%) | +0.0% (-0.0% to +0.1%) | +0.7% (+0.0% to +1.3%) | +3.4% (+2.7% to +4.0%) |
| several orders | +0.5% (+0.2% to +0.8%) | +0.5% (-0.1% to +1.1%) | +4.8% (+3.6% to +6.1%) | +2.4% (+2.3% to +2.5%) |
