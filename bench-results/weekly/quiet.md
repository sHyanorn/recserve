# How often a round is stopped or warned though no order is missing

Counted on 2026-12-27 for D330 and D331 by [quiet.py](quiet.py), whose head says how to run it. How the two numbers would be chosen was committed before (9a5185e). The shops are UCI Online Retail II, a wholesaler, the electronics and the cosmetics shop of [shops.py](../../tools/bundle/shops.py), and five parts of X5, a supermarket. All of these orders have been read before, for other questions. A smaller shop is one of these with customers drawn, each with all of their orders, until it has so many orders a week: 5 draws of 1,000 and 20 of 100 for each shop, and for X5 as many over its five parts. UCI has 349 orders a week, so there is no draw of 1,000.

The mean of the shops takes each shop's share over all of its sizes, and then the mean of the four.

## Days without an order in a young shop

The weeks in which a day is named on which the whole shop had an order, by how many weeks of orders there are before the last export's end.

| shop | orders a week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uci | whole | 0 of 102 | 0 of 101 | 0 of 100 | 0 of 99 | 0 of 98 | 0 of 97 | 0 of 96 | 0 of 95 |
| uci | 100 | 2 of 2039 | 2 of 2019 | 2 of 1999 | 1 of 1979 | 1 of 1959 | 1 of 1939 | 1 of 1919 | 1 of 1899 |
| electronics | whole | 0 of 44 | 0 of 43 | 0 of 42 | 0 of 41 | 0 of 40 | 0 of 39 | 0 of 38 | 0 of 37 |
| electronics | 1000 | 0 of 220 | 0 of 215 | 0 of 210 | 0 of 205 | 0 of 200 | 0 of 195 | 0 of 190 | 0 of 185 |
| electronics | 100 | 1 of 870 | 1 of 850 | 1 of 830 | 1 of 810 | 0 of 790 | 0 of 770 | 0 of 750 | 0 of 730 |
| cosmetics | whole | 0 of 20 | 0 of 19 | 0 of 18 | 0 of 17 | 0 of 16 | 0 of 15 | 0 of 14 | 0 of 13 |
| cosmetics | 1000 | 0 of 100 | 0 of 95 | 0 of 90 | 0 of 85 | 0 of 80 | 0 of 75 | 0 of 70 | 0 of 65 |
| cosmetics | 100 | 1 of 399 | 1 of 379 | 1 of 359 | 1 of 339 | 1 of 319 | 1 of 299 | 1 of 279 | 1 of 260 |
| X5 | whole | 0 of 75 | 0 of 70 | 0 of 65 | 0 of 60 | 0 of 55 | 0 of 50 | 0 of 45 | 0 of 40 |
| X5 | 1000 | 0 of 73 | 0 of 68 | 0 of 63 | 0 of 58 | 0 of 53 | 0 of 48 | 0 of 43 | 0 of 38 |
| X5 | 100 | 0 of 288 | 0 of 268 | 0 of 248 | 0 of 228 | 0 of 208 | 0 of 188 | 0 of 168 | 0 of 148 |
| mean of the shops | | 0.09% | 0.10% | 0.10% | 0.09% | 0.07% | 0.08% | 0.08% | 0.09% |

One week is enough by the rule of D330.

## Fewer purchases than usual

An export at the end of each week from the fifth on, and rounds from events after it with every order sent. A round is counted under a share if that share of a usual week came in the last 7 days, or less. Rounds in which nothing came at all stand apart, since D322 stops them. Those of 7 days and more are UCI's Christmas.

Rounds 7, 14, 21 and 28 days after the export:

| shop | orders a week | rounds | none at all | under 1/2 | under 1/3 | under 1/4 |
|---|---:|---:|---:|---:|---:|---:|
| uci | whole | 398 | 4 | 6 | 5 | 5 |
| uci | 100 | 7,960 | 80 | 167 | 100 | 100 |
| electronics | whole | 158 | 0 | 6 | 0 | 0 |
| electronics | 1000 | 790 | 0 | 31 | 0 | 0 |
| electronics | 100 | 3,024 | 0 | 138 | 46 | 16 |
| cosmetics | whole | 62 | 0 | 1 | 0 | 0 |
| cosmetics | 1000 | 310 | 0 | 4 | 0 | 0 |
| cosmetics | 100 | 1,240 | 0 | 33 | 1 | 0 |
| X5 | whole | 210 | 0 | 0 | 0 | 0 |
| X5 | 1000 | 210 | 0 | 0 | 0 | 0 |
| X5 | 100 | 840 | 0 | 0 | 0 | 0 |
| mean of the shops | | | | 2.21% | 0.62% | 0.41% |

| days after the export | under 1/2 | under 1/3 | under 1/4 |
|---:|---:|---:|---:|
| 1 | 12.48% | 5.26% | 3.03% |
| 2 | 5.41% | 1.64% | 0.89% |
| 3 | 2.81% | 0.61% | 0.26% |
| 4 | 2.02% | 0.54% | 0.25% |
| 5 | 2.32% | 0.50% | 0.28% |
| 6 | 1.82% | 0.44% | 0.27% |
| 7 | 1.28% | 0.62% | 0.50% |
| 14 | 1.89% | 0.42% | 0.32% |
| 21 | 2.23% | 0.66% | 0.38% |
| 28 | 3.62% | 0.80% | 0.46% |

What a loss does, by the same rounds of 7 to 28 days with the count of what came made smaller, those without any purchase among them:

| share of the orders that comes | rounds stopped |
|---:|---:|
| 10% | 98.7% |
| 20% | 87.8% |
| 30% | 46.0% |
| 50% | 6.6% |
| 70% | 2.1% |

By the rule of D331 the share is a third, and it counts from the third day after the export on.

A first count took the rounds of the first 6 days without any purchase for stops of this rule, though D322 stops them. It gave 1.10% at 3 days and 1.00% at 5, and so 5 days. The table above counts them as D331 says.
