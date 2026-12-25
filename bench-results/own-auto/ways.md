# Ways to order a customer's own items

`own_auto.py ways` at 0dbaf52, by the rule of docs/DECISIONS.md, D240, which was pushed before the first of these tables. Right items of ten with `own` "auto": a request for each customer who buys in 28 days and had bought before, asked for at their start, by the replay of the builder and the gateway. A mean over 3 seeds of ALS. 95% intervals over 10,000 draws of the customers. List c is that of [own-lists.md](../rankers/own-lists.md), chosen anew on the 28 days before each period. Where that file has figures, of X5's remainder 1 and Ta-Feng in the last 28 days and of the other three shops, today's row and list c find the same here to the fourth decimal, or the program ends.

By the rule: **the repurchase share**.

## The rule

| way | mean change over the five shops | order of code | out because |
|---|---:|---:|---|
| today's row | +0.00% | 0 |  |
| the repurchase share | +1.90% | 1 |  |
| a fading count, 56 days | -1.91% | 2 | X5, all: wholly below today's; X5, several orders: wholly below today's; Ta-Feng, all: wholly below today's; Ta-Feng, one order: wholly below today's; Ta-Feng, several orders: wholly below today's; uci, all: wholly below today's; uci, several orders: wholly below today's; electronics, all: wholly below today's; electronics, one order: wholly below today's; electronics, several orders: wholly below today's; cosmetics, all: wholly below today's; cosmetics, several orders: wholly below today's; X5, the 28 days before the last 28: wholly below today's; X5, the last 28 days: wholly below today's; small shops, all: wholly below today's |
| a fading count, the build's half-life | -0.65% | 3 | uci, all: wholly below today's; uci, several orders: wholly below today's; electronics, all: wholly below today's; electronics, one order: wholly below today's; electronics, several orders: wholly below today's; cosmetics, all: wholly below today's; cosmetics, several orders: wholly below today's; small shops, all: wholly below today's |
| both, 56 days | +0.59% | 4 | uci, all: wholly below today's; uci, several orders: wholly below today's; electronics, all: wholly below today's; electronics, several orders: wholly below today's; small shops, all: wholly below today's |
| both, the build's half-life | +1.43% | 5 | electronics, all: wholly below today's; electronics, several orders: wholly below today's; small shops, all: wholly below today's |
| list c's three numbers, the build's half-life | +0.78% | 6 | uci, all: wholly below today's; uci, one order: wholly below today's; uci, several orders: wholly below today's; electronics, all: wholly below today's; electronics, one order: wholly below today's; electronics, several orders: wholly below today's |
| list c, only the line learned | +0.41% | 7 | uci, all: wholly below today's; uci, several orders: wholly below today's; electronics, all: wholly below today's; electronics, one order: wholly below today's; electronics, several orders: wholly below today's |
| both, taught by the 28 days before | +1.94% | 8 | electronics, all: wholly below today's; electronics, one order: wholly below today's; cosmetics, one order: wholly below today's; X5: -11.4% right new items; Ta-Feng: -45.6% right new items; uci: -8.8% right new items; cosmetics: -22.0% right new items |

## Change over today's

All customers.

| way | X5, 175,170 requests | Ta-Feng, 24,459 requests | uci, 12,958 requests | electronics, 40,472 requests | cosmetics, 10,837 requests | small shops, 134 |
|---|---|---|---|---|---|---|
| the repurchase share | +2.3% (+2.2% to +2.4%) | +3.9% (+3.4% to +4.5%) | +0.6% (+0.4% to +0.9%) | +0.1% (-0.2% to +0.3%) | +2.6% (+2.0% to +3.2%) | +0.1% (-0.2% to +0.4%) |
| a fading count, 56 days | -0.5% (-0.5% to -0.4%) | -3.3% (-3.8% to -2.7%) | -3.9% (-4.4% to -3.3%) | -0.9% (-1.4% to -0.3%) | -1.1% (-1.8% to -0.3%) | -4.2% (-5.4% to -3.1%) |
| a fading count, the build's half-life | +0.1% (+0.1% to +0.2%) | +0.1% (+0.0% to +0.3%) | -1.1% (-1.5% to -0.8%) | -1.1% (-1.7% to -0.5%) | -1.3% (-2.0% to -0.6%) | -0.9% (-1.4% to -0.4%) |
| both, 56 days | +2.3% (+2.2% to +2.4%) | +2.3% (+1.6% to +3.0%) | -2.4% (-3.0% to -1.8%) | -0.7% (-1.3% to -0.1%) | +1.5% (+0.7% to +2.2%) | -3.6% (-4.7% to -2.7%) |
| both, the build's half-life | +2.3% (+2.2% to +2.4%) | +4.1% (+3.5% to +4.7%) | -0.2% (-0.6% to +0.2%) | -0.8% (-1.4% to -0.2%) | +1.7% (+0.8% to +2.6%) | -0.6% (-1.2% to -0.1%) |
| list c's three numbers, the build's half-life | +3.0% (+2.9% to +3.1%) | +4.1% (+3.3% to +4.8%) | -2.2% (-2.8% to -1.7%) | -1.8% (-2.6% to -1.1%) | +0.9% (-0.3% to +2.1%) | -0.9% (-1.9% to +0.2%) |
| list c, only the line learned | +2.4% (+2.3% to +2.5%) | +2.8% (+1.9% to +3.6%) | -3.1% (-3.7% to -2.5%) | -1.3% (-2.1% to -0.6%) | +1.4% (+0.2% to +2.6%) | -0.6% (-1.8% to +0.6%) |
| both, taught by the 28 days before | +3.4% (+3.3% to +3.5%) | +6.7% (+6.0% to +7.4%) | +0.2% (-0.2% to +0.6%) | -0.7% (-1.3% to -0.2%) | +0.1% (-0.9% to +1.1%) | -1.0% (-2.6% to +0.6%) |
| list c | +1.8% (+1.7% to +2.0%) | +5.7% (+4.8% to +6.6%) | -2.5% (-3.1% to -1.8%) | -5.2% (-6.8% to -3.7%) | -5.1% (-6.4% to -3.7%) | +2.8% (+1.3% to +4.3%) |

## Change over list c

All customers.

| way | X5, 175,170 requests | Ta-Feng, 24,459 requests | uci, 12,958 requests | electronics, 40,472 requests | cosmetics, 10,837 requests | small shops, 134 |
|---|---|---|---|---|---|---|
| today's row | -1.8% (-1.9% to -1.7%) | -5.4% (-6.3% to -4.5%) | +2.5% (+1.9% to +3.2%) | +5.5% (+3.9% to +7.1%) | +5.3% (+3.9% to +6.8%) | -2.7% (-4.2% to -1.2%) |
| the repurchase share | +0.4% (+0.3% to +0.5%) | -1.7% (-2.4% to -1.0%) | +3.2% (+2.6% to +3.7%) | +5.6% (+4.0% to +7.2%) | +8.1% (+6.7% to +9.4%) | -2.6% (-4.2% to -1.1%) |
| a fading count, 56 days | -2.3% (-2.4% to -2.1%) | -8.5% (-9.4% to -7.6%) | -1.4% (-2.1% to -0.8%) | +4.6% (+2.9% to +6.3%) | +4.2% (+2.7% to +5.8%) | -6.8% (-8.3% to -5.4%) |
| a fading count, the build's half-life | -1.7% (-1.8% to -1.5%) | -5.3% (-6.1% to -4.4%) | +1.4% (+0.8% to +2.0%) | +4.3% (+2.6% to +6.1%) | +3.9% (+2.4% to +5.5%) | -3.6% (-5.1% to -2.1%) |
| both, 56 days | +0.5% (+0.4% to +0.6%) | -3.2% (-3.9% to -2.6%) | +0.0% (-0.7% to +0.7%) | +4.8% (+3.1% to +6.5%) | +6.9% (+5.4% to +8.3%) | -6.2% (-7.7% to -4.8%) |
| both, the build's half-life | +0.5% (+0.4% to +0.6%) | -1.5% (-2.3% to -0.8%) | +2.3% (+1.7% to +2.9%) | +4.6% (+2.9% to +6.4%) | +7.2% (+5.7% to +8.7%) | -3.3% (-4.9% to -1.8%) |
| list c's three numbers, the build's half-life | +1.1% (+1.0% to +1.2%) | -1.6% (-2.3% to -0.9%) | +0.2% (-0.3% to +0.7%) | +3.6% (+1.9% to +5.3%) | +6.3% (+4.8% to +7.8%) | -3.5% (-4.9% to -2.3%) |
| list c, only the line learned | +0.5% (+0.5% to +0.6%) | -2.8% (-3.4% to -2.2%) | -0.7% (-1.2% to -0.2%) | +4.1% (+2.4% to +5.8%) | +6.8% (+5.3% to +8.2%) | -3.3% (-4.7% to -2.1%) |
| both, taught by the 28 days before | +1.6% (+1.5% to +1.7%) | +0.9% (+0.3% to +1.6%) | +2.7% (+2.2% to +3.3%) | +4.7% (+3.1% to +6.4%) | +5.4% (+4.1% to +6.7%) | -3.6% (-5.3% to -2.1%) |

## Right items, bought before + new, and own items shown

| way | X5 | Ta-Feng | uci | electronics | cosmetics |
|---|---|---|---|---|---|
| today's row | 2.9062 + 0.1488, 8.72 | 0.7504 + 0.0708, 7.15 | 3.0392 + 0.0631, 9.16 | 0.0913 + 0.0483, 2.81 | 0.5552 + 0.1381, 6.82 |
| the repurchase share | 2.9767 + 0.1480, 8.68 | 0.7816 + 0.0719, 7.01 | 3.0599 + 0.0615, 9.17 | 0.0915 + 0.0483, 2.80 | 0.5731 + 0.1381, 6.81 |
| a fading count, 56 days | 2.8908 + 0.1501, 8.63 | 0.7248 + 0.0695, 7.05 | 2.9102 + 0.0724, 9.05 | 0.0888 + 0.0496, 2.45 | 0.5445 + 0.1415, 6.77 |
| a fading count, the build's half-life | 2.9085 + 0.1509, 8.66 | 0.7510 + 0.0714, 7.14 | 2.9983 + 0.0689, 9.10 | 0.0883 + 0.0498, 2.41 | 0.5337 + 0.1505, 6.59 |
| both, 56 days | 2.9746 + 0.1510, 8.60 | 0.7684 + 0.0716, 6.94 | 2.9570 + 0.0696, 9.08 | 0.0891 + 0.0496, 2.45 | 0.5615 + 0.1419, 6.75 |
| both, the build's half-life | 2.9755 + 0.1510, 8.60 | 0.7825 + 0.0724, 7.00 | 3.0296 + 0.0666, 9.12 | 0.0887 + 0.0498, 2.41 | 0.5550 + 0.1503, 6.59 |
| list c's three numbers, the build's half-life | 2.9821 + 0.1646, 8.41 | 0.7845 + 0.0700, 6.90 | 2.9487 + 0.0841, 8.96 | 0.0881 + 0.0490, 2.41 | 0.5392 + 0.1603, 6.25 |
| list c, only the line learned | 2.9731 + 0.1550, 8.52 | 0.7747 + 0.0691, 6.90 | 2.9279 + 0.0769, 9.02 | 0.0889 + 0.0489, 2.45 | 0.5465 + 0.1564, 6.35 |
| both, taught by the 28 days before | 3.0283 + 0.1319, 8.72 | 0.8375 + 0.0385, 8.11 | 3.0512 + 0.0575, 9.21 | 0.0901 + 0.0485, 2.60 | 0.5862 + 0.1077, 7.38 |
| list c | 3.0739 + 0.0373 | 0.8459 + 0.0224 | 3.0194 + 0.0066 | 0.0937 + 0.0387 | 0.6056 + 0.0526 |

## Groups

The change over today's.

| shop | customers | requests | the repurchase share | a fading count, 56 days | a fading count, the build's half-life | both, 56 days | both, the build's half-life | list c's three numbers, the build's half-life | list c, only the line learned | both, taught by the 28 days before | list c |
|---|---|---:|---|---|---|---|---|---|---|---|---|
| X5 | one order | 8,213 | +3.4% (+2.9% to +3.9%) | -0.0% (-0.5% to +0.4%) | +0.2% (-0.1% to +0.5%) | +3.2% (+2.6% to +3.7%) | +3.2% (+2.7% to +3.8%) | +3.5% (+2.8% to +4.2%) | +4.0% (+3.4% to +4.7%) | +3.6% (+2.9% to +4.2%) | -2.4% (-3.2% to -1.5%) |
| X5 | several orders | 166,957 | +2.3% (+2.2% to +2.3%) | -0.5% (-0.6% to -0.4%) | +0.1% (+0.1% to +0.2%) | +2.3% (+2.2% to +2.4%) | +2.3% (+2.2% to +2.4%) | +3.0% (+2.9% to +3.1%) | +2.4% (+2.2% to +2.5%) | +3.4% (+3.3% to +3.5%) | +1.9% (+1.8% to +2.1%) |
| Ta-Feng | one order | 6,538 | +3.2% (+1.8% to +4.5%) | -1.4% (-2.4% to -0.4%) | -0.1% (-0.3% to +0.0%) | +3.0% (+1.5% to +4.5%) | +3.2% (+1.8% to +4.5%) | +2.0% (+0.3% to +3.7%) | +1.0% (-0.9% to +2.8%) | +6.6% (+5.0% to +8.3%) | +6.0% (+3.7% to +8.3%) |
| Ta-Feng | several orders | 17,921 | +4.1% (+3.4% to +4.7%) | -3.6% (-4.3% to -3.0%) | +0.2% (+0.0% to +0.4%) | +2.2% (+1.4% to +2.9%) | +4.3% (+3.6% to +4.9%) | +4.4% (+3.6% to +5.2%) | +3.1% (+2.2% to +4.0%) | +6.7% (+5.9% to +7.5%) | +5.7% (+4.7% to +6.7%) |
| uci | one order | 1,769 | +1.5% (+0.7% to +2.3%) | -0.7% (-2.0% to +0.7%) | -0.2% (-1.3% to +0.9%) | +1.0% (-0.3% to +2.3%) | +1.4% (+0.2% to +2.5%) | -2.1% (-3.9% to -0.3%) | -1.5% (-3.3% to +0.4%) | +1.9% (+0.6% to +3.1%) | -1.7% (-3.9% to +0.5%) |
| uci | several orders | 11,189 | +0.5% (+0.3% to +0.8%) | -4.2% (-4.8% to -3.6%) | -1.2% (-1.6% to -0.8%) | -2.8% (-3.4% to -2.2%) | -0.4% (-0.8% to +0.1%) | -2.3% (-2.8% to -1.7%) | -3.3% (-3.9% to -2.7%) | +0.0% (-0.4% to +0.5%) | -2.5% (-3.2% to -1.9%) |
| electronics | one order | 19,915 | +0.1% (-0.0% to +0.2%) | -0.5% (-0.9% to -0.1%) | -0.5% (-1.0% to -0.1%) | -0.4% (-0.8% to +0.0%) | -0.4% (-0.9% to +0.0%) | -1.1% (-1.8% to -0.3%) | -0.9% (-1.5% to -0.2%) | -0.5% (-1.0% to -0.1%) | -5.8% (-8.5% to -3.1%) |
| electronics | several orders | 20,557 | +0.1% (-0.3% to +0.5%) | -1.1% (-2.0% to -0.3%) | -1.5% (-2.4% to -0.5%) | -0.9% (-1.7% to -0.0%) | -1.1% (-2.0% to -0.2%) | -2.3% (-3.4% to -1.2%) | -1.6% (-2.7% to -0.6%) | -0.9% (-1.8% to +0.0%) | -4.8% (-6.6% to -3.0%) |
| cosmetics | one order | 6,583 | +0.7% (+0.1% to +1.3%) | +0.1% (-0.6% to +0.8%) | +0.1% (-0.7% to +0.9%) | +0.7% (-0.1% to +1.5%) | +0.8% (-0.1% to +1.8%) | +0.2% (-1.1% to +1.6%) | +0.2% (-1.2% to +1.5%) | -1.6% (-2.5% to -0.6%) | -8.8% (-10.5% to -7.2%) |
| cosmetics | several orders | 4,254 | +4.8% (+3.7% to +6.0%) | -2.5% (-3.8% to -1.1%) | -3.0% (-4.2% to -1.8%) | +2.4% (+0.9% to +3.9%) | +2.8% (+1.2% to +4.4%) | +1.7% (-0.3% to +3.7%) | +2.8% (+0.7% to +4.9%) | +2.1% (+0.2% to +3.9%) | -0.6% (-2.7% to +1.6%) |
| X5 | the 28 days before the last 28 | 80,525 | +2.7% (+2.5% to +2.8%) | -0.7% (-0.8% to -0.6%) | -0.0% (-0.1% to +0.0%) | +2.5% (+2.4% to +2.7%) | +2.6% (+2.4% to +2.7%) | +3.2% (+3.0% to +3.4%) | +2.6% (+2.4% to +2.8%) | +3.4% (+3.3% to +3.6%) | +1.5% (+1.3% to +1.7%) |
| X5 | the last 28 days | 94,645 | +1.9% (+1.8% to +2.1%) | -0.3% (-0.4% to -0.2%) | +0.3% (+0.2% to +0.4%) | +2.1% (+2.0% to +2.3%) | +2.2% (+2.0% to +2.3%) | +2.8% (+2.7% to +3.0%) | +2.2% (+2.0% to +2.4%) | +3.4% (+3.3% to +3.6%) | +2.1% (+1.9% to +2.3%) |
| small shops | drawn from uci | 46 | +0.4% (+0.1% to +0.6%) | -4.9% (-5.7% to -4.2%) | -0.8% (-1.3% to -0.4%) | -4.0% (-4.8% to -3.3%) | -0.3% (-0.8% to +0.1%) | -1.4% (-2.1% to -0.6%) | -1.8% (-2.7% to -1.0%) | -1.7% (-2.8% to -0.7%) | -1.4% (-2.2% to -0.6%) |
| small shops | drawn from electronics | 41 | +0.3% (-0.7% to +1.4%) | +3.9% (+1.7% to +6.3%) | +2.3% (+0.5% to +4.3%) | +4.0% (+1.7% to +6.5%) | +3.6% (+1.2% to +6.4%) | +13.6% (+7.8% to +19.3%) | +15.3% (+9.2% to +21.5%) | +0.5% (-6.0% to +6.8%) | +23.2% (+15.5% to +31.5%) |
| small shops | drawn from cosmetics | 47 | -1.1% (-2.5% to -0.1%) | -1.8% (-3.5% to -0.2%) | -1.5% (-2.9% to -0.2%) | -2.7% (-4.6% to -0.9%) | -2.5% (-4.3% to -0.8%) | -0.1% (-4.6% to +4.6%) | +3.2% (-1.8% to +8.3%) | +2.0% (-5.2% to +9.0%) | +19.3% (+14.2% to +25.2%) |
| small shops | 1 to 9 who did | 66 | -1.5% (-3.8% to -0.1%) | -0.5% (-2.9% to +1.7%) | -0.8% (-2.7% to +1.0%) | -2.7% (-6.0% to +0.1%) | -2.0% (-5.1% to +0.5%) | +3.1% (-3.5% to +10.3%) | +5.6% (-1.9% to +13.8%) | +3.1% (-7.9% to +13.8%) | +29.7% (+20.0% to +40.9%) |
| small shops | 10 to 49 who did | 32 | +0.1% (-0.4% to +0.5%) | -4.1% (-6.2% to -2.1%) | -0.5% (-1.1% to +0.1%) | -3.4% (-5.4% to -1.7%) | -0.3% (-1.1% to +0.3%) | +0.0% (-1.8% to +1.9%) | +1.1% (-1.1% to +3.2%) | -1.1% (-4.3% to +1.5%) | +3.2% (+1.1% to +5.1%) |
| small shops | 50 or more who taught by an own item bought again | 36 | +0.4% (+0.1% to +0.6%) | -4.9% (-5.7% to -4.1%) | -1.1% (-1.7% to -0.6%) | -3.9% (-4.8% to -3.1%) | -0.5% (-1.1% to +0.0%) | -2.0% (-2.7% to -1.3%) | -2.5% (-3.2% to -1.8%) | -1.6% (-2.8% to -0.6%) | -2.1% (-2.8% to -1.3%) |

## Taught by the 28 days before

The customers who bought in the 28 days before a period, asked for at their start by a bundle of the orders before them, as lessons in place of the newest file's. The change over the same numbers taught as today, all customers.

| the numbers of | X5 | Ta-Feng | uci | electronics | cosmetics |
|---|---|---|---|---|---|
| today's row | +1.1% (+1.1% to +1.2%) | +2.7% (+2.2% to +3.3%) | +0.2% (-0.1% to +0.4%) | -0.4% (-0.8% to -0.0%) | -1.7% (-2.5% to -0.8%) |
| both, the build's half-life | +1.1% (+1.0% to +1.2%) | +2.5% (+1.9% to +3.0%) | +0.4% (+0.2% to +0.6%) | +0.1% (-0.5% to +0.7%) | -1.6% (-2.7% to -0.6%) |

## What the lessons chose

The half-lives in days, and for list c the power of the sales, with how many bundles took each.

| way | X5 | Ta-Feng | uci | electronics | cosmetics |
|---|---|---|---|---|---|
| a fading count, the build's half-life | 112: 28, 56: 2 | none: 6 | none: 9, 112: 39 | 112: 9, 56: 6, 28: 3 | none: 3, 14: 3 |
| both, the build's half-life | 112: 3, 56: 27 | none: 6 | none: 9, 112: 39 | 112: 6, 56: 9, 28: 3 | none: 3, 14: 3 |
| list c's three numbers, the build's half-life | 56: 30 | none: 6 | 112: 48 | 112: 3, 56: 9, 28: 3, 14: 3 | 112: 3, 7: 3 |
| list c, only the line learned | 56 and 0.1: 15, 56 and 0: 15 | 112 and 0.3: 3, 112 and 0.1: 3 | 112 and 1: 30, 112 and 0.5: 18 | 56 and 0.5: 3, 56 and 0.3: 3, 28 and 1: 3, 28 and 0.2: 3, 14 and 1: 3, 7 and 0.1: 3 | 56 and 0.3: 3, 7 and 0.5: 3 |
| both, taught by the 28 days before | 112: 30 | none: 3, 112: 3 | none: 15, 112: 33 | none: 3, 112: 12, 28: 3 | none: 3, 7: 3 |
| list c | 112 and 0.1: 4, 112 and 0: 2, 56 and 0.1: 3, 56 and 0: 1 | 112 and 0.2: 1, 56 and 0.2: 1 | none and 0.5: 1, none and 0.3: 1, 112 and 1: 1, 112 and 0.5: 6, 112 and 0.3: 5, 56 and 1: 2 | none and 0.5: 1, none and 0.2: 1, none and 0.1: 1, 56 and 0.5: 1, 28 and 0.2: 1, 14 and 0.5: 1 | none and 1: 2 |
