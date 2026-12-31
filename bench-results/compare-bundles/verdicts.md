# How often compare-bundles gives a wrong word, and a right one

Counted on 2026-12-31 for D390 by [verdicts.py](verdicts.py), whose head says how to run it. The line was committed before (9011791). The customers are drawn from [pairs.json](pairs.json), the right items that customers of UCI Online Retail II, a wholesaler, and of a cosmetics shop had from two lists each, whole and cut to 100 orders a week ([pairs.py](pairs.py)). It holds 12 kinds of file: these four shops, and for each a bundle against the best sellers, against a second bundle, and with `"own":"auto"` against the simple list. All of these orders had been read before, for other questions.

## Wrong words

The share of 10,000 files in which one of two equally good lists is said to be better or worse, by the number of customers: the mean of the 12 kinds, and the largest. Swapped, apart and tilted are the three ways to make the lists equally good.

| rule, six customers who differ | equally good | 8 | 12 | 20 | 40 | 80 | 200 | 1,000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| the interval before | swapped | 0.4%, 1.9% | 1.4%, 5.8% | 2.4%, 6.9% | 2.8%, 5.8% | 3.1%, 5.3% | 4.5%, 5.3% | 4.8%, 5.1% |
| the interval before | apart | 3.0%, 9.5% | 4.6%, 8.8% | 5.6%, 7.1% | 5.6%, 5.9% | 5.2%, 5.7% | 4.9%, 5.3% | 5.0%, 5.3% |
| the interval before | tilted | 0.3%, 1.7% | 1.2%, 5.3% | 2.4%, 7.1% | 2.8%, 6.0% | 3.1%, 5.6% | 4.5%, 5.6% | 4.8%, 5.3% |
| the t interval | swapped | 0.2%, 0.7% | 0.7%, 2.9% | 1.6%, 4.8% | 2.3%, 4.8% | 2.9%, 5.1% | 4.4%, 5.3% | 5.0%, 5.3% |
| the t interval | apart | 1.4%, 4.5% | 2.5%, 5.0% | 3.9%, 5.2% | 4.7%, 5.2% | 4.9%, 5.3% | 4.9%, 5.3% | 5.0%, 5.3% |
| the t interval | tilted | 0.1%, 0.8% | 0.6%, 2.7% | 1.6%, 4.8% | 2.3%, 4.8% | 2.9%, 5.2% | 4.4%, 5.5% | 5.0%, 5.3% |
| the test of signs | swapped | 0.1%, 0.5% | 0.4%, 1.6% | 0.8%, 2.4% | 1.3%, 2.9% | 1.9%, 3.6% | 3.0%, 4.1% | 4.0%, 4.6% |
| the test of signs | apart | 0.6%, 1.5% | 1.2%, 2.3% | 2.1%, 3.2% | 2.9%, 3.5% | 3.4%, 4.2% | 3.9%, 4.4% | 4.5%, 4.8% |
| the test of signs | tilted | 0.1%, 0.5% | 0.4%, 1.5% | 0.8%, 2.4% | 1.4%, 3.1% | 1.9%, 3.7% | 3.2%, 4.7% | 5.2%, 8.7% |

With more customers who must differ for a word:

| customers who must differ | the interval before: cells over 5.5%, the largest | the t interval: cells over 5.5%, the largest |
|---:|---:|---:|
| 6 | 41 of 252, 9.5% | 1 of 252, 5.5% |
| 8 | 27 of 252, 8.6% | 1 of 252, 5.5% |
| 10 | 23 of 252, 6.8% | 1 of 252, 5.5% |
| 15 | 13 of 252, 6.4% | 1 of 252, 5.5% |
| 20 | 8 of 252, 5.9% | 1 of 252, 5.5% |
| 30 | 4 of 252, 5.7% | 1 of 252, 5.5% |
| 40 | 2 of 252, 5.7% | 1 of 252, 5.5% |

The t interval is over 5.5% in one cell: UCI whole, all items against the simple list, tilted, with 200 customers, 5.51%. In 400,000 new files of this cell it was 4.96%, so that was chance.

The test of signs is over the line where one list finds few items for many customers and the other many for few: it counts customers, and the question is about items.

### Files that these do not cover

The line speaks of customers who are of one kind and buy each for themselves. Two kinds of file, counted after it with 40,000 files a cell, get more wrong words from the t interval: a few wholesalers among the customers of a retailer, for whom the list that is better for the others is worse, so that both are equally good over all, and customers in twos who buy the same, as those of one household or office might.

| the t interval, equally good | | 8 | 12 | 20 | 40 | 80 | 200 | 1,000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| new items, the best sellers: 1% wholesalers, and 1.1 times the right items for the others | | 0.0% | 0.0% | 0.0% | 0.3% | 2.2% | 5.4% | 5.1% |
| new items, the best sellers: 2% wholesalers, and 1.1 times the right items for the others | | 0.0% | 0.0% | 0.0% | 0.3% | 2.2% | 5.0% | 5.1% |
| new items, the best sellers: 2% wholesalers, and 1.2 times the right items for the others | | 0.0% | 0.0% | 0.0% | 0.5% | 3.5% | 5.8% | 5.1% |
| new items, the best sellers: 5% wholesalers, and 1.2 times the right items for the others | | 0.0% | 0.0% | 0.0% | 0.7% | 3.2% | 5.1% | 5.2% |
| new items, the best sellers: a retailer's customers in twos who buy the same | | 0.0% | 0.1% | 0.5% | 2.6% | 9.2% | 17.1% | 17.0% |
| new items, the best sellers: a wholesaler's customers in twos who buy the same | | 3.9% | 8.9% | 15.6% | 18.2% | 17.2% | 16.8% | 16.7% |
| all items, the simple list: 1% wholesalers, and 1.1 times the right items for the others | | 0.0% | 0.0% | 0.0% | 0.7% | 5.0% | 9.5% | 5.5% |
| all items, the simple list: 2% wholesalers, and 1.1 times the right items for the others | | 0.0% | 0.0% | 0.0% | 0.6% | 4.4% | 7.5% | 5.5% |
| all items, the simple list: 2% wholesalers, and 1.2 times the right items for the others | | 0.0% | 0.0% | 0.1% | 2.0% | 8.7% | 8.0% | 5.4% |
| all items, the simple list: 5% wholesalers, and 1.2 times the right items for the others | | 0.0% | 0.0% | 0.1% | 1.8% | 6.4% | 6.3% | 5.3% |
| all items, the simple list: a retailer's customers in twos who buy the same | | 0.0% | 0.1% | 0.4% | 2.6% | 8.8% | 17.2% | 17.6% |
| all items, the simple list: a wholesaler's customers in twos who buy the same | | 7.7% | 14.0% | 18.2% | 17.7% | 17.4% | 16.5% | 16.7% |

## Right words

The share of 2,000 files in which the better list is named, the mean of the 12 kinds and of both lists as the better one:

| rule | the better list finds | 8 | 12 | 20 | 40 | 80 | 200 | 1,000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| the interval before | 1.2 times | 1.0% | 3.9% | 8.7% | 17.9% | 33.5% | 68.7% | 99.6% |
| the interval before | 1.5 times | 2.5% | 9.6% | 21.9% | 38.9% | 62.1% | 94.5% | 100.0% |
| the interval before | 2 times | 3.1% | 13.0% | 29.2% | 47.6% | 68.0% | 97.0% | 100.0% |
| the t interval | 1.2 times | 0.5% | 2.3% | 6.8% | 16.2% | 32.1% | 67.5% | 99.6% |
| the t interval | 1.5 times | 1.6% | 6.7% | 18.7% | 37.2% | 60.1% | 93.8% | 100.0% |
| the t interval | 2 times | 2.3% | 10.2% | 26.3% | 46.4% | 66.7% | 96.6% | 100.0% |
| the test of signs | 1.2 times | 0.4% | 1.4% | 3.9% | 10.6% | 24.8% | 58.6% | 98.6% |
| the test of signs | 1.5 times | 1.2% | 4.7% | 12.9% | 30.4% | 55.0% | 89.8% | 100.0% |
| the test of signs | 2 times | 1.9% | 7.9% | 21.0% | 41.8% | 64.5% | 95.2% | 100.0% |

A mean says little of one shop. By the t interval, where the better list finds twice as much:

| the t interval, the better list finds 2 times | | 8 | 12 | 20 | 40 | 80 | 200 | 1,000 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| cosmetics, 100: all items, the simple list | | 0.0% | 0.0% | 0.3% | 7.0% | 50.3% | 99.2% | 100.0% |
| cosmetics, 100: new items, the best sellers | | 0.0% | 0.0% | 0.1% | 2.1% | 25.6% | 92.3% | 100.0% |
| cosmetics, 100: new items, two bundles | | 0.0% | 0.0% | 0.0% | 1.1% | 14.5% | 85.0% | 100.0% |
| cosmetics, whole: all items, the simple list | | 0.0% | 0.1% | 0.6% | 9.1% | 52.5% | 97.2% | 100.0% |
| cosmetics, whole: new items, the best sellers | | 0.0% | 0.0% | 0.1% | 5.4% | 37.4% | 91.3% | 100.0% |
| cosmetics, whole: new items, two bundles | | 0.0% | 0.0% | 0.1% | 1.7% | 24.5% | 94.1% | 100.0% |
| uci, 100: all items, the simple list | | 11.8% | 44.0% | 84.8% | 99.4% | 100.0% | 100.0% | 100.0% |
| uci, 100: new items, the best sellers | | 0.7% | 8.2% | 36.7% | 78.9% | 98.4% | 100.0% | 100.0% |
| uci, 100: new items, two bundles | | 0.3% | 4.4% | 31.3% | 85.7% | 99.5% | 100.0% | 100.0% |
| uci, whole: all items, the simple list | | 12.2% | 47.6% | 85.1% | 99.4% | 100.0% | 100.0% | 100.0% |
| uci, whole: new items, the best sellers | | 1.5% | 10.9% | 39.2% | 79.3% | 97.6% | 100.0% | 100.0% |
| uci, whole: new items, two bundles | | 0.6% | 7.1% | 37.5% | 87.4% | 99.6% | 100.0% | 100.0% |

Over all of the cells that is 43.8% by the interval before, 42.5% by the t interval, 39.3% by the test of signs, and 22.3% by the interval before with 40 customers who must differ.
