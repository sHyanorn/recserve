# The luck of the ranker's draw

`draws.py luck` at 6fecc9d: every other of the bundles built every 28 days, from the first, seed 1 of ALS, on the setting that the build keeps. For each bundle 10 rankers that differ only in what was drawn to teach them.

`draws.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](luck-steps.md).

The standard deviation of the right items of ten over the ten rankers, as a share of their mean. Each bundle has a draw of its own, so with more bundles the luck evens out.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| bundles; requests | 8; 17,950 | 8; 18,270 | 8; 45,643 | 8; 30,766 | 8; 6,090 | 3; 19,010 | 1; 5,369 |
| requests that teach a bundle's ranker, the fewest and the most; 5,000 may | 1,393 to 2,020 | 1,284 to 1,555 | 1,950 to 2,743 | 1,396 to 2,110 | 519 to 1,262 | 427 to 976 | 577 to 577 |
| right items of ten per 100 requests, the mean | 6.48 | 5.34 | 3.79 | 6.35 | 81.98 | 6.24 | 39.68 |
| drawn: all of it | 0.94% | 1.27% | 0.95% | 0.58% | 0.67% | 0.88% | 1.66% |
| drawn: only the 100 others of each request | 0.96% | 0.99% | 0.88% | 0.43% | 0.64% | 0.81% | 1.67% |
| drawn: only LightGBM's own seeds | 0.84% | 0.76% | 1.24% | 0.46% | 0.42% | 0.87% | 1.03% |
| drawn: if 1,000 requests taught at most: only which | 1.09% | 1.16% | 1.05% | 0.89% |  |  |  |
| all of it: the best of the ten over the worst | +3.0% | +3.7% | +3.3% | +1.9% | +2.6% | +2.6% | +4.8% |

## Two rankers of the same settings

Each pair of the ten, compared as the tables of `bench-results` compare two settings: the change of the right items with its 95% interval over 10,000 draws of the customers. The settings are the same, so an interval that lies wholly on one side of 0 tells of the draw alone.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pairs whose interval lies wholly on one side of 0 | 2 of 45 | 7 of 45 | 5 of 45 | 2 of 45 | 12 of 45 | 3 of 45 | 24 of 45 | 55 of 315 |
| half of the interval's width, the median | 2.4% | 2.7% | 2.1% | 1.8% | 1.1% | 2.1% | 1.8% | |
| the change without its sign, the median and the largest | 1.0%, 3.0% | 1.3%, 3.5% | 0.9%, 3.3% | 0.6%, 1.9% | 0.6%, 2.6% | 1.0%, 2.5% | 2.0%, 4.8% | |
| added: the same pairs with the luck in the interval, wholly on one side of 0 | 2 of 45 | 1 of 45 | 5 of 45 | 0 of 45 | 7 of 45 | 3 of 45 | 3 of 45 | 21 of 315 |
| added: the same pairs, by the other 8 rankers alone, wholly on one side of 0 | 2 of 45 | 0 of 45 | 3 of 45 | 2 of 45 | 1 of 45 | 1 of 45 | 1 of 45 | 10 of 315 |
| added: three rankers a side, wholly on one side of 0 | 6% | 14% | 13% | 3% | 27% | 11% | 53% | 18% |
| added: of these half of the interval's width, the median | 1.4% | 1.6% | 1.2% | 1.0% | 0.7% | 1.2% | 1.0% | |

The pairs of a data set share 10 rankers, so they are not independent: 17% is the share that was counted and has no interval.

The rows that begin with added are of 2026-12-25, after D219's answer, and in no part of its rule. The first puts the luck of both sides into the interval over the customers, as the root of the sum of the two squares, with the variance over the 8 rankers that are not in the pair, bundle by bundle, less what the interval over the customers holds already: what a ranker finds more for one customer and less for the next. The second has no customers in it: √2 times the standard deviation of the data set's right items over those 8 rankers, by Student's t with 7 degrees of freedom. The third averages the right items, not the scores, of three rankers on each side, no ranker being on both, and has intervals over the customers alone, for 200 draws of the six. The mean of three takes from the luck and from the width alike, so it does not mend the interval.
