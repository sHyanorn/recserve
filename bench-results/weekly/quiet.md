# How often a round warns though no order is missing

Counted on 2026-12-27 for D330 and D331 by [quiet.py](quiet.py), whose head says how to run it. How the numbers would be chosen was committed before (9a5185e). The shops are UCI Online Retail II, a wholesaler, the electronics and the cosmetics shop of [shops.py](../../tools/bundle/shops.py), and five parts of X5, a supermarket. All of these orders have been read before, for other questions. A smaller shop is one of these with customers drawn, each with all of their orders, until it has so many orders a week: 5 draws of 1,000 and 20 of 100 for each shop, and for X5 as many over its five parts. UCI has 349 orders a week, so there is no draw of 1,000.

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

The mean takes each shop's share over all of its sizes, and then the mean of the four. One week is enough by the rule of D330.

## Fewer purchases than usual

An export at the end of each week from the fifth on, and rounds from events 7, 14, 21 and 28 days after it with every order sent. A round is counted under a share if less than that share of a usual week came in the last 7 days. Rounds in which nothing came at all stand apart, since D322 stops them. They are UCI's Christmas.

| shop | orders a week | rounds | none at all | under 1/2 | under 1/3 | under 1/4 |
|---|---:|---:|---:|---:|---:|---:|
| uci | whole | 398 | 4 | 6 (1.5%) | 5 (1.3%) | 5 (1.3%) |
| uci | 100 | 7,960 | 80 | 167 (2.1%) | 100 (1.3%) | 100 (1.3%) |
| electronics | whole | 158 | 0 | 6 (3.8%) | 0 (0.0%) | 0 (0.0%) |
| electronics | 1000 | 790 | 0 | 31 (3.9%) | 0 (0.0%) | 0 (0.0%) |
| electronics | 100 | 3,024 | 0 | 138 (4.6%) | 46 (1.5%) | 16 (0.5%) |
| cosmetics | whole | 62 | 0 | 1 (1.6%) | 0 (0.0%) | 0 (0.0%) |
| cosmetics | 1000 | 310 | 0 | 4 (1.3%) | 0 (0.0%) | 0 (0.0%) |
| cosmetics | 100 | 1,240 | 0 | 33 (2.7%) | 1 (0.1%) | 0 (0.0%) |
| X5 | whole | 210 | 0 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| X5 | 1000 | 210 | 0 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| X5 | 100 | 840 | 0 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| uci | all sizes | | | 2.07% | 1.26% | 1.26% |
| electronics | all sizes | | | 4.41% | 1.16% | 0.40% |
| cosmetics | all sizes | | | 2.36% | 0.06% | 0.00% |
| X5 | all sizes | | | 0.00% | 0.00% | 0.00% |

No share has 1% or fewer at every shop, so by the rule of D331 nothing is stopped, and the round warns. The rounds under 1/3 at UCI are those of 5 January and 28 December 2010, at the whole shop and at the eight draws looked at. At the electronics shop they are, in eight draws, of April 2020.

## How often the warning speaks without cause

The rounds in which some week since the export had under half of a usual one, by the days since the export. Before the seventh day it is the days since then.

| days after the export | uci | electronics | cosmetics | X5 |
|---:|---:|---:|---:|---:|
| 1 | 13.4% | 16.3% | 13.8% | 6.4% |
| 2 | 6.4% | 7.2% | 6.1% | 1.9% |
| 3 | 2.5% | 5.9% | 2.3% | 0.6% |
| 4 | 1.7% | 5.4% | 0.9% | 0.0% |
| 5 | 3.3% | 5.0% | 0.7% | 0.3% |
| 6 | 1.8% | 4.3% | 0.9% | 0.3% |
| 7 | 2.7% | 1.9% | 0.5% | 0.0% |
| 14 | 3.4% | 5.2% | 1.9% | 0.0% |
| 21 | 4.1% | 8.0% | 3.6% | 0.0% |
| 28 | 4.0% | 10.6% | 9.3% | 0.0% |

The warning begins on the third day. After 14 days and more a week that was quiet is named again in each round.

## What a loss does

The same rounds of 7 to 28 days, with the count of what came in the last 7 days made smaller. Those without any purchase, which D322 stops, are among them. It is the mean of the four shops.

| share of the orders that comes | rounds warned or stopped |
|---:|---:|
| 10% | 100% |
| 20% | 97% |
| 30% | 88% |
| 50% | 32% |
| 70% | 9% |

## Made-up shops, by the split of f03cef2 and by this one

`quiet.py made`: 2,600 shops of 8 to 60 orders a day, 50 to 250 days old, in eight time zones, some closed at weekends. Each order comes. One in ten is paid one to three days after it was placed, and in some shops up to 30% are typed in by hand, up to 5% refunded, or the export has no seconds. Besides, 50 shops of each of the four kinds that the second reader found. Each has a round from an export and then one from events after each of four weeks, up to the first that stops.

| | shops | rounds | the same files and ends | stopped before | stopped now | named before | named now |
|---|---:|---:|---:|---:|---:|---:|---:|
| nothing is lost | 2,600 | 12,779 | 2,600 | 56 | 56 | 0 | 0 |
| a young shop stops | 50 | 150 | 0 | 0 | 50 | 0 | 0 |
| one in ten comes | 50 | 250 | 50 | 0 | 0 | 30 | 50 |
| a day of its own is gone | 50 | 250 | 50 | 0 | 0 | 0 | 50 |
| an offset and a city | 50 | 100 | 0 | 0 | 50 | 0 | 0 |

"Named" is a round that goes on with a line for days without an order or for far fewer purchases than usual. The shops of the first line that stop have too few orders for a build, by both alike.

UCI's own four rounds ([events.md](events.md)) go through this split too, without a stop or a warning, and with the same files as before.
