# Where the items that customers go on to buy are lost

`rankers.py lost` at c4eb47f, seed 1 of ALS, bundles built every 28 days. A wanted item is one that a customer with a history buys: at Amazon each event, at a shop each item of the 28 days from the build.

## Of all wanted items

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| wanted items | 33,303 | 34,685 | 84,796 | 59,775 | 194,497 | 78,751 | 119,189 |
| not in the bundle | 16.6% | 10.4% | 17.8% | 21.3% | 5.2% | 6.6% | 5.6% |
| bought before | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| no candidate | 52.0% | 64.2% | 57.6% | 51.2% | 53.3% | 69.1% | 70.5% |
| beyond 512 | 0.1% | 0.1% | 1.1% | 0.5% | 0.0% | 0.1% | 0.6% |
| place 51 and on | 18.6% | 16.0% | 15.3% | 15.4% | 26.0% | 15.7% | 15.5% |
| place 21 to 50 | 4.9% | 3.6% | 3.7% | 4.4% | 6.7% | 3.8% | 3.2% |
| place 11 to 20 | 2.4% | 2.0% | 1.7% | 2.4% | 3.3% | 1.7% | 1.6% |
| shown | 5.3% | 3.8% | 2.9% | 4.9% | 5.4% | 2.9% | 3.0% |

## Right items per 100 requests, and what they could be

A perfect ranker puts every wanted candidate first. The two rows below it keep today's ranker and give it more candidates: every item of the bundle, or 1,000 by the vectors and 500 best sellers beside those bought together, none of them dropped.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| requests | 33,303 | 34,685 | 84,796 | 59,775 | 12,846 | 40,472 | 10,837 |
| candidates of a request | 374 | 376 | 427 | 403 | 366 | 342 | 436 |
| today | 5.28 | 3.81 | 2.88 | 4.89 | 82.43 | 5.66 | 32.88 |
| a perfect ranker | 31.17 | 25.33 | 23.54 | 27.04 | 479.45 | 46.78 | 247.13 |
| today's ranker, every item | 5.25 | 3.83 | 2.81 | 4.90 | 83.71 | 5.68 | 31.19 |
| today's ranker, 5 times the candidates | 5.25 | 3.82 | 2.81 | 4.90 | 83.71 | 5.68 | 33.36 |

## By source

The wanted items that a source names, those of them that are shown, and those that no other source names, of all wanted items.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| vector | 13.3%, 2.4%, 6.5% | 13.1%, 1.9%, 7.4% | 9.5%, 1.3%, 5.3% | 11.9%, 2.5%, 5.1% | 25.9%, 4.1%, 9.6% | 12.9%, 1.2%, 6.6% | 12.3%, 1.3%, 4.6% |
| bought together | 15.2%, 4.0%, 7.2% | 11.9%, 3.0%, 5.4% | 12.3%, 2.0%, 6.8% | 14.6%, 4.3%, 6.3% | 24.9%, 3.5%, 6.6% | 9.1%, 2.1%, 3.2% | 16.0%, 2.8%, 5.4% |
| best sellers | 13.8%, 4.0%, 8.3% | 9.5%, 2.6%, 4.9% | 10.2%, 2.4%, 6.0% | 12.3%, 3.4%, 6.9% | 16.7%, 4.6%, 5.1% | 11.9%, 2.6%, 6.4% | 9.9%, 2.7%, 2.3% |

## By the lines of the history

The share of the wanted items: no candidate, a candidate below place ten, shown, of those.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 line | 22%: 61.6%, 21.7%, 4.2% | 20%: 75.1%, 15.2%, 2.5% | 14%: 73.0%, 14.3%, 1.9% | 17%: 67.1%, 15.3%, 2.7% | 0%: 60.3%, 33.3%, 5.2% | 32%: 70.8%, 19.9%, 3.1% | 1%: 75.0%, 17.2%, 4.0% |
| 2 to 5 | 51%: 53.5%, 25.1%, 5.5% | 49%: 68.4%, 20.1%, 3.3% | 41%: 66.5%, 19.1%, 2.6% | 44%: 57.2%, 20.4%, 4.3% | 1%: 62.4%, 32.2%, 3.9% | 45%: 69.8%, 20.9%, 2.8% | 12%: 71.8%, 20.1%, 3.7% |
| 6 to 20 | 23%: 41.9%, 31.0%, 5.6% | 25%: 55.4%, 27.2%, 4.7% | 27%: 50.2%, 21.9%, 3.2% | 30%: 40.3%, 26.1%, 5.7% | 8%: 49.5%, 40.9%, 6.2% | 20%: 66.5%, 23.0%, 2.8% | 46%: 69.3%, 21.5%, 3.3% |
| 21 or more | 4%: 36.4%, 30.7%, 7.1% | 6%: 31.7%, 29.2%, 8.3% | 17%: 35.7%, 27.6%, 3.8% | 9%: 27.0%, 30.7%, 9.1% | 90%: 53.5%, 35.7%, 5.4% | 3%: 57.6%, 28.4%, 4.0% | 40%: 71.4%, 18.9%, 2.4% |

## By the item's place among the best sellers of 14 days

As above.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 to 10 | 3%: 0.0%, 32.4%, 67.3% | 2%: 0.0%, 54.7%, 44.8% | 2%: 0.0%, 35.1%, 60.4% | 2%: 0.0%, 43.0%, 54.2% | 3%: 0.0%, 41.3%, 58.7% | 3%: 0.0%, 34.9%, 64.2% | 3%: 0.0%, 16.5%, 77.9% |
| 11 to 100 | 11%: 0.0%, 79.4%, 19.7% | 8%: 0.0%, 76.4%, 22.6% | 8%: 0.0%, 77.7%, 14.4% | 10%: 0.0%, 76.2%, 21.0% | 14%: 0.0%, 78.4%, 21.6% | 9%: 0.0%, 88.7%, 10.5% | 7%: 0.0%, 85.2%, 9.1% |
| 101 to 1,000 | 23%: 67.6%, 28.1%, 4.2% | 15%: 66.2%, 28.8%, 4.8% | 24%: 70.2%, 27.2%, 1.8% | 20%: 67.3%, 26.6%, 5.8% | 55%: 60.7%, 37.8%, 1.5% | 31%: 72.0%, 27.2%, 0.7% | 22%: 62.6%, 35.8%, 1.3% |
| beyond | 6%: 75.7%, 23.3%, 1.0% | 10%: 71.1%, 26.0%, 2.9% | 15%: 80.1%, 19.5%, 0.1% | 11%: 72.6%, 25.4%, 1.8% | 17%: 85.7%, 14.3%, 0.0% | 37%: 91.9%, 8.0%, 0.1% | 57%: 90.3%, 9.7%, 0.0% |
| not sold | 56%: 55.6%, 14.6%, 0.3% | 66%: 71.9%, 11.9%, 0.3% | 51%: 56.6%, 8.3%, 0.1% | 56%: 52.4%, 9.5%, 0.3% | 11%: 46.9%, 5.6%, 0.0% | 20%: 63.5%, 2.6%, 0.0% | 11%: 47.8%, 2.4%, 0.0% |

## The wanted items that are no candidates

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| among the 1,000 nearest vectors | 22% | 19% | 17% | 18% | 42% | 24% | 17% |
| among the 500 best sellers | 20% | 9% | 18% | 20% | 34% | 17% | 10% |
| sold in the 14 days | 40% | 26% | 50% | 43% | 90% | 82% | 92% |
| not sold in the 14 days | 60% | 74% | 50% | 57% | 10% | 18% | 8% |
| first sold since the oldest file | 40% | 16% | 35% | 38% | 21% | 4% | 3% |

## How far each feature moves a score between the candidates of a request

Its weight in today's ranker times its standard deviation among the candidates of a request, a mean over requests and bundles. The length of the history is the same for all of them.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| vector_score | +0.03 | +0.04 | +0.04 | +0.06 | +0.33 | +0.02 | +0.09 |
| cooc_count | +0.28 | +0.23 | +0.18 | +0.33 | +0.07 | +0.23 | +0.22 |
| popular_score | +0.05 | -0.01 | +0.00 | +0.02 | +0.04 | +0.01 | +0.04 |
| item_norm | +0.17 | +0.28 | +0.23 | +0.17 | -0.17 | +0.13 | +0.08 |
| last_item_cosine | +0.12 | +0.11 | +0.12 | +0.07 | +0.03 | +0.08 | +0.21 |
| log_history_len | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| window_count | +0.46 | +0.30 | +0.50 | +0.43 | +0.67 | +0.71 | +0.59 |
| item_age | -0.25 | -0.17 | -0.05 | -0.16 | -0.15 | -0.08 | -0.14 |
