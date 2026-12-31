# How often a round warns though no order is missing

Counted on 2026-12-27 for D330, D331, D336 and D337 by [quiet.py](quiet.py), whose head says how to run it. How the numbers would be chosen was committed before (9a5185e). The shops are UCI Online Retail II, a wholesaler, the electronics and the cosmetics shop of [shops.py](../../tools/bundle/shops.py), and five parts of X5, a supermarket. All of these orders have been read before, for other questions. A smaller shop is one of these with customers drawn, each with all of their orders, until it has so many orders a week: 5 draws of 1,000 and 20 of 100 for each shop, and for X5 as many over its five parts. UCI has 349 orders a week, so there is no draw of 1,000.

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

## Shops that send six orders in ten

`quiet.py stops`, for D337: rounds 7, 14, 21 and 28 days after an export at the end of each week from the fifth on, and the share of them that the split stops. "Under half" is the stop of D321, `half is the least`, and "none came" that of D322. The others of the ten orders are drawn by the order, or by the customer, all of whose orders are then missing.

| shop | orders a week | rounds | all: under half | none came | 6 in 10 orders: under half | none came | 6 in 10 customers: under half | none came |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| uci | whole | 394 | 0.0% | 1.0% | 0.0% | 1.0% | 0.0% | 1.0% |
| uci | 100 | 7,880 | 0.0% | 1.0% | 7.7% | 1.0% | 11.6% | 1.0% |
| electronics | whole | 154 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| electronics | 1000 | 770 | 0.0% | 0.0% | 0.0% | 0.0% | 0.5% | 0.0% |
| electronics | 100 | 3,080 | 0.0% | 0.0% | 7.2% | 0.0% | 9.0% | 0.0% |
| cosmetics | whole | 58 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| cosmetics | 1000 | 290 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| cosmetics | 100 | 1,160 | 0.0% | 0.0% | 6.3% | 0.0% | 10.3% | 0.0% |
| X5 | whole | 190 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| X5 | 1000 | 190 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| X5 | 100 | 760 | 0.0% | 0.0% | 7.0% | 0.0% | 4.2% | 0.0% |

The rounds were counted by the two rules, and 293 of those at 100 orders a week went through `split.py` itself, which said the same each time. The four rounds after one export stop together, since D321 looks at the export's last week alone. UCI's 1% is Christmas.

## Whether purchases count twice

`quiet.py twice`, for D336: what `weekly.sh` says of an export at the end of each week from the fifth on, by its rule counted here. Each cell has the rounds that are warned of so many in which the gateway holds five or more of the 200 newest purchases, over all sizes of the shop. "Before" is the rule of 0.5.0, by which one purchase at its own time was enough for silence. The rule was chosen on this table.

| the export | orders sent | uci | before | electronics | before | cosmetics | before | X5 | before |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| with seconds | 100% | 0 of 2,079 | 0 | 0 of 1,066 | 0 | 0 of 416 | 0 | 0 of 360 | 0 |
| with seconds | 50% | 2 of 2,032 | 2 | 0 of 1,057 | 0 | 0 of 416 | 0 | 0 of 360 | 0 |
| with seconds | 10% | 20 of 1,119 | 16 | 1 of 898 | 0 | 2 of 349 | 1 | 5 of 341 | 3 |
| the clocks go back | 100% | 0 of 2,079 | 0 | 0 of 1,066 | 0 | 0 of 416 | 0 | 0 of 360 | 0 |
| the clocks go back | 50% | 2 of 2,032 | 2 | 0 of 1,057 | 0 | 0 of 416 | 0 | 0 of 360 | 0 |
| the clocks go back | 10% | 20 of 1,119 | 16 | 1 of 898 | 0 | 2 of 349 | 1 | 5 of 341 | 3 |
| the busiest hour comes twice | 100% | 111 of 2,079 | 12 | 0 of 1,066 | 0 | 1 of 416 | 0 | 0 of 360 | 0 |
| the busiest hour comes twice | 50% | 231 of 2,034 | 78 | 0 of 1,057 | 0 | 1 of 416 | 0 | 0 of 360 | 0 |
| the busiest hour comes twice | 10% | 241 of 1,125 | 203 | 4 of 898 | 0 | 13 of 349 | 4 | 15 of 340 | 7 |
| without seconds | 100% | 2,031 of 2,079 | 1,821 | 1,065 of 1,066 | 227 | 416 of 416 | 282 | 360 of 360 | 199 |
| without seconds | 50% | 1,977 of 2,031 | 1,895 | 1,052 of 1,057 | 439 | 416 of 416 | 342 | 359 of 360 | 263 |
| without seconds | 10% | 1,100 of 1,119 | 1,098 | 890 of 898 | 711 | 340 of 349 | 331 | 331 of 341 | 315 |
| an hour off | 100% | 2,079 of 2,079 | 2,079 | 1,066 of 1,066 | 1,066 | 416 of 416 | 416 | 360 of 360 | 360 |
| an hour off | 50% | 2,032 of 2,032 | 2,032 | 1,057 of 1,057 | 1,057 | 416 of 416 | 416 | 360 of 360 | 360 |
| an hour off | 10% | 1,119 of 1,119 | 1,119 | 898 of 898 | 898 | 349 of 349 | 349 | 341 of 341 | 341 |

- **With seconds** and every order sent no round is warned. If one order in ten is sent, some are: a customer bought an item twice that week and one of the two came.
- **The clocks go back** on the Sunday that ends the week, and the orders of 2 to 3 stand an hour early. The electronics shop has 891 order lines in that hour on 34 Sundays, the cosmetics shop 1,262 on 21, part 0 of X5 14 and UCI none.
- **The busiest hour comes twice** is made up, to see the worst that such a change can do. These purchases do count twice, and the cause is another one than the warning names.
- **Without seconds** one order in sixty is of a whole minute. UCI's own times have no seconds, so each of its orders was given one by chance.

The share of the rounds that is warned if the purchases at another time must be more than so many times those at their own. The rule is three times.

| more than | the export | orders sent | uci | electronics | cosmetics | X5 |
|---:|---|---:|---:|---:|---:|---:|
| 1 times | with seconds | 10% | 2.6% | 4.3% | 0.6% | 4.1% |
| 2 times | with seconds | 10% | 1.8% | 0.1% | 0.6% | 2.3% |
| 3 times | with seconds | 10% | 1.8% | 0.1% | 0.6% | 1.5% |
| 4 times | with seconds | 10% | 1.7% | 0.0% | 0.3% | 1.2% |
| 9 times | with seconds | 10% | 1.4% | 0.0% | 0.3% | 0.9% |
| 1 times | without seconds | 100% | 99.8% | 100.0% | 100.0% | 100.0% |
| 2 times | without seconds | 100% | 98.8% | 100.0% | 100.0% | 100.0% |
| 3 times | without seconds | 100% | 97.7% | 99.9% | 100.0% | 100.0% |
| 4 times | without seconds | 100% | 96.8% | 99.6% | 99.8% | 100.0% |
| 9 times | without seconds | 100% | 93.4% | 97.8% | 97.6% | 98.9% |

The same on the images, with `deploy/compose.yaml` and a made-up shop of 20 orders a day in Melbourne that sends them all:

1. An export without seconds, a week after the first: `purchases count twice. Your shop sent 177 of the newest ones`. The 200 rows took 756 requests of 9 ms.
2. The next export, with its seconds: refused, since 1.4% of the last export's rows are in it. With `--last ''` it is taken. Of 400 items of customers 378 had another number of purchases in the histories than in the files.
3. [Begin empty](../../docs/RUNNING.md#begin-empty) and replay: none of 400.
4. Ten more purchases and an export with them and their seconds: no warning, and none of 400.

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
