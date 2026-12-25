# Ways to take the luck out of the ranker: the bundles that did not choose

`draws.py count` at 6fecc9d: right items of ten per 100 requests, on the setting of ALS that the build keeps, and the change against today's ranker. Each figure is a mean over the draws, which are paired: draw k of a way has the seeds of draw k of today's. The 95% interval is over 10,000 draws of the customers and holds the luck of the rankers' draws too. The mean gives each data set the same weight. **Added 2026-12-25 and judges nothing: D219's intervals count twice what a draw changes from customer to customer, in the draws of the customers and in the luck. Here it counts once.** The other bundles, a mean over the seeds 1 to 3 of ALS too, each with draws of its own.

`draws.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](luck-steps.md).

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests; draws | | 46,059; 3 | 49,245; 3 | 117,459; 3 | 87,027; 3 | 20,268; 3 | 64,386; 8 | 16,404; 24 |
| today |  | 7.15 | 4.98 | 3.65 | 6.06 | 85.27 | 6.92 | 33.85 |
| 3 of 100 trees at 0.15 | -0.2% (-0.5% to +0.1%) | 7.20, +0.6% (-0.2% to +1.4%) | 4.92, -1.2% (-2.4% to -0.1%) | 3.65, -0.1% (-1.0% to +0.8%) | 6.04, -0.3% (-0.9% to +0.3%) | 85.09, -0.2% (-0.6% to +0.2%) | 6.91, -0.2% (-0.9% to +0.4%) | 33.95, +0.3% (+0.1% to +0.5%) |

The luck of one draw: the standard deviation of a data set's right items over the draws, and what teaches one bundle's ranker, a mean over the data sets.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | requests | rows | trees | seconds to teach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| today | 0.51% | 0.72% | 0.66% | 0.38% | 0.29% | 0.50% | 0.51% | 1,552 | 161,423 | 286 | 3.0 |
| 3 of 100 trees at 0.15 | 0.48% | 0.70% | 0.47% | 0.33% | 0.19% | 0.64% | 0.39% | 4,657 | 484,270 | 286 | 4.1 |

## 500 requests that teach

As above, but of those that could teach a bundle's ranker 500 requests are drawn, as a small shop has them.

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests; draws | | 46,059; 3 | 49,245; 3 | 117,459; 3 | 87,027; 3 | 20,268; 3 | 64,386; 8 | 16,404; 24 |
| 500 requests |  | 6.95 | 4.76 | 3.47 | 5.85 | 83.46 | 6.57 | 33.82 |
| 500 requests + 3 of 100 trees at 0.15 | -0.0% (-0.4% to +0.3%) | 6.96, +0.1% (-0.9% to +1.1%) | 4.74, -0.4% (-1.8% to +0.9%) | 3.49, +0.5% (-0.5% to +1.6%) | 5.84, -0.3% (-0.9% to +0.4%) | 83.42, -0.0% (-0.4% to +0.3%) | 6.57, -0.1% (-1.1% to +0.9%) | 33.83, +0.0% (-0.2% to +0.3%) |

The luck of one draw: the standard deviation of a data set's right items over the draws, and what teaches one bundle's ranker, a mean over the data sets.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | requests | rows | trees | seconds to teach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 500 requests | 0.89% | 1.15% | 1.12% | 0.79% | 0.39% | 1.39% | 0.89% | 488 | 52,782 | 286 | 1.1 |
| 500 requests + 3 of 100 trees at 0.15 | 0.97% | 1.23% | 0.99% | 0.72% | 0.35% | 1.66% | 0.80% | 1,463 | 158,345 | 286 | 2.9 |

## 1,000 requests that teach

As above, but of those that could teach a bundle's ranker 1,000 requests are drawn, as a small shop has them.

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests; draws | | 46,059; 3 | 49,245; 3 | 117,459; 3 | 87,027; 3 | 20,268; 3 | 64,386; 8 | 16,404; 24 |
| 1,000 requests |  | 7.05 | 4.92 | 3.58 | 6.01 | 84.84 | 6.74 | 33.98 |
| 1,000 requests + 3 of 100 trees at 0.15 | +0.1% (-0.3% to +0.4%) | 7.09, +0.5% (-0.3% to +1.3%) | 4.93, +0.1% (-1.2% to +1.5%) | 3.56, -0.6% (-1.6% to +0.4%) | 6.00, -0.1% (-0.8% to +0.6%) | 84.86, +0.0% (-0.4% to +0.4%) | 6.76, +0.3% (-0.4% to +1.0%) | 34.02, +0.1% (-0.1% to +0.3%) |

The luck of one draw: the standard deviation of a data set's right items over the draws, and what teaches one bundle's ranker, a mean over the data sets.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | requests | rows | trees | seconds to teach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 requests | 0.69% | 0.86% | 0.85% | 0.65% | 0.30% | 1.00% | 0.56% | 946 | 99,796 | 286 | 2.0 |
| 1,000 requests + 3 of 100 trees at 0.15 | 0.71% | 1.00% | 0.87% | 0.60% | 0.26% | 0.95% | 0.54% | 2,839 | 299,387 | 286 | 5.2 |

## The rule of D219

- the mean is 0.5% or more: **does not hold**
- the interval of the mean lies above 0: **does not hold**
- Video_Games: the interval does not lie wholly below 0: **holds**
- Musical_Instruments: the interval does not lie wholly below 0: **does not hold**
- Baby_Products: the interval does not lie wholly below 0: **holds**
- Industrial_and_Scientific: the interval does not lie wholly below 0: **holds**
- uci: the interval does not lie wholly below 0: **holds**
- electronics: the interval does not lie wholly below 0: **holds**
- cosmetics: the interval does not lie wholly below 0: **holds**
- 500 requests that teach, -0.0% (-0.4% to +0.3%): the interval of the mean does not lie wholly below 0: **holds**
- 1,000 requests that teach, +0.1% (-0.3% to +0.4%): the interval of the mean does not lie wholly below 0: **holds**
- small shops, -0.0% (-0.1% to +0.1%): the interval of the mean does not lie wholly below 0: **holds**
- no request asks more trees or leaves: **holds**
- a build of the shop with 31,572 customers takes 57 s where it took 57, and 1.0 GB where it took 1.0: at most 90 s and 1 GB more: **holds**
- a build of 3,000,000 lines takes 327 s where it took 311, and 3.1 GB where it took 3.1: at most 420 s and 1 GB more: **holds**

The rule says **today**.

## Today's rankers are the builds'

Right items per 100 requests, the draw of each ranker having the seed of its vectors.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| here | 7.20 | 5.02 | 3.69 | 6.07 | 85.23 | 6.93 | 33.93 |
| the build that tries two, in `bench-results/als/counted.md` | 7.20 | 5.02 | 3.69 | 6.07 | 85.23 | 6.93 | 33.93 |
