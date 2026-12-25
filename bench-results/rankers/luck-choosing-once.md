# Ways to take the luck out of the ranker: the bundles that choose

`draws.py choose` at 6fecc9d: right items of ten per 100 requests, on the setting of ALS that the build keeps, and the change against today's ranker. Each figure is a mean over the draws, which are paired: draw k of a way has the seeds of draw k of today's. The 95% interval is over 10,000 draws of the customers and holds the luck of the rankers' draws too. The mean gives each data set the same weight. **Added 2026-12-25 and judges nothing: D219's intervals count twice what a draw changes from customer to customer, in the draws of the customers and in the luck. Here it counts once.** Every other bundle from the first, seed 1 of ALS.

`draws.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](luck-steps.md).

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests; draws | | 17,950; 3 | 18,270; 3 | 45,643; 3 | 30,766; 3 | 6,090; 3 | 19,010; 8 | 5,369; 24 |
| today |  | 6.49 | 5.33 | 3.78 | 6.33 | 82.01 | 6.25 | 39.61 |
| 200 others | -0.4% (-1.0% to +0.2%) | 6.35, -2.1% (-4.4% to +0.1%) | 5.28, -0.9% (-3.7% to +1.9%) | 3.77, -0.3% (-2.0% to +1.3%) | 6.33, +0.1% (-1.2% to +1.4%) | 82.07, +0.1% (-0.8% to +1.0%) | 6.23, -0.4% (-1.5% to +0.6%) | 39.94, +0.8% (-0.2% to +1.9%) |
| 400 others | -2.6% (-3.3% to -1.8%) | 6.13, -5.6% (-7.7% to -3.4%) | 5.08, -4.6% (-7.4% to -1.7%) | 3.62, -4.3% (-6.7% to -2.0%) | 6.16, -2.7% (-4.2% to -1.1%) | 82.18, +0.2% (-0.9% to +1.3%) | 6.14, -1.8% (-3.2% to -0.5%) | 39.91, +0.8% (-0.5% to +2.0%) |
| all others | -2.5% (-3.2% to -1.8%) | 6.17, -4.9% (-7.1% to -2.8%) | 5.17, -3.0% (-5.5% to -0.4%) | 3.57, -5.7% (-7.8% to -3.5%) | 6.17, -2.5% (-4.1% to -0.9%) | 82.05, +0.0% (-0.9% to +1.0%) | 6.11, -2.3% (-3.7% to -1.0%) | 39.94, +0.8% (-0.5% to +2.2%) |
| rows by request 0.5 | +0.2% (-0.3% to +0.8%) | 6.52, +0.5% (-1.3% to +2.3%) | 5.27, -1.1% (-3.4% to +1.2%) | 3.84, +1.5% (-0.0% to +3.0%) | 6.30, -0.4% (-1.8% to +0.9%) | 81.65, -0.4% (-1.4% to +0.5%) | 6.17, -1.3% (-2.5% to +0.0%) | 40.76, +2.9% (+1.4% to +4.4%) |
| features 0.5 | -0.0% (-0.5% to +0.5%) | 6.48, -0.1% (-1.7% to +1.4%) | 5.32, -0.1% (-2.0% to +2.0%) | 3.81, +0.8% (-0.5% to +2.1%) | 6.36, +0.5% (-0.5% to +1.6%) | 82.43, +0.5% (-0.5% to +1.5%) | 6.23, -0.3% (-1.0% to +0.5%) | 39.04, -1.4% (-2.1% to -0.8%) |
| features 0.8 | +0.1% (-0.2% to +0.5%) | 6.48, -0.1% (-1.2% to +1.1%) | 5.34, +0.2% (-1.3% to +1.7%) | 3.82, +1.0% (-0.1% to +2.0%) | 6.34, +0.3% (-0.8% to +1.3%) | 82.21, +0.2% (-0.3% to +0.8%) | 6.25, -0.1% (-0.7% to +0.5%) | 39.34, -0.7% (-1.2% to -0.2%) |
| 3 of 100 trees at 0.1 | +0.4% (-0.1% to +0.8%) | 6.55, +0.9% (-0.5% to +2.3%) | 5.40, +1.3% (-0.5% to +3.1%) | 3.81, +0.7% (-0.6% to +1.9%) | 6.37, +0.7% (-0.5% to +1.9%) | 82.01, -0.0% (-0.7% to +0.7%) | 6.23, -0.3% (-1.1% to +0.6%) | 39.33, -0.7% (-1.5% to +0.1%) |
| 3 of 100 trees at 0.15 | +0.5% (+0.1% to +1.0%) | 6.52, +0.5% (-1.0% to +1.8%) | 5.44, +2.1% (+0.4% to +3.9%) | 3.83, +1.3% (-0.0% to +2.6%) | 6.39, +0.9% (-0.1% to +1.9%) | 81.58, -0.5% (-1.1% to +0.1%) | 6.21, -0.7% (-1.6% to +0.3%) | 39.65, +0.1% (-0.7% to +0.9%) |
| 3 of 100 trees at 0.2 | +0.5% (+0.0% to +1.0%) | 6.58, +1.5% (-0.1% to +3.1%) | 5.37, +0.9% (-0.7% to +2.5%) | 3.84, +1.7% (+0.1% to +3.2%) | 6.37, +0.6% (-0.8% to +2.0%) | 81.55, -0.6% (-1.4% to +0.3%) | 6.18, -1.2% (-2.3% to -0.1%) | 39.92, +0.8% (-0.1% to +1.7%) |
| 5 of 60 trees at 0.15 | +0.4% (-0.1% to +0.9%) | 6.53, +0.6% (-1.0% to +2.3%) | 5.41, +1.6% (-0.3% to +3.5%) | 3.82, +1.1% (-0.2% to +2.4%) | 6.39, +0.9% (-0.3% to +2.1%) | 81.92, -0.1% (-0.9% to +0.6%) | 6.22, -0.5% (-1.4% to +0.4%) | 39.28, -0.8% (-1.7% to +0.1%) |
| 5 of 60 trees at 0.25 | +0.5% (-0.0% to +1.0%) | 6.57, +1.3% (-0.5% to +3.0%) | 5.38, +1.1% (-0.7% to +2.8%) | 3.80, +0.7% (-1.0% to +2.4%) | 6.37, +0.7% (-0.4% to +1.8%) | 82.23, +0.3% (-0.5% to +1.0%) | 6.22, -0.5% (-1.5% to +0.6%) | 39.54, -0.2% (-1.1% to +0.8%) |
| 5 of 60 trees at 0.35 | +0.2% (-0.3% to +0.8%) | 6.56, +1.1% (-0.6% to +2.8%) | 5.39, +1.3% (-0.6% to +3.1%) | 3.82, +1.1% (-0.8% to +2.9%) | 6.28, -0.7% (-2.2% to +0.8%) | 81.86, -0.2% (-1.0% to +0.6%) | 6.20, -0.8% (-2.2% to +0.7%) | 39.60, -0.0% (-1.0% to +1.0%) |
| 10 of 30 trees at 0.3 | +0.3% (-0.2% to +0.9%) | 6.63, +2.2% (+0.3% to +4.1%) | 5.32, -0.1% (-1.9% to +1.7%) | 3.84, +1.6% (-0.2% to +3.4%) | 6.32, -0.2% (-1.4% to +1.0%) | 82.04, +0.0% (-0.8% to +0.8%) | 6.23, -0.4% (-1.6% to +0.9%) | 39.29, -0.8% (-1.8% to +0.2%) |
| 10 of 30 trees at 0.5 | -0.1% (-0.6% to +0.5%) | 6.59, +1.6% (-0.4% to +3.6%) | 5.34, +0.2% (-1.8% to +2.3%) | 3.79, +0.1% (-1.8% to +2.1%) | 6.25, -1.2% (-2.4% to +0.1%) | 82.05, +0.0% (-0.8% to +0.9%) | 6.19, -0.9% (-2.2% to +0.5%) | 39.45, -0.4% (-1.5% to +0.7%) |
| 10 of 30 trees at 0.7 | -1.2% (-2.0% to -0.5%) | 6.52, +0.5% (-1.8% to +2.8%) | 5.30, -0.5% (-2.9% to +1.9%) | 3.68, -2.6% (-4.7% to -0.4%) | 6.14, -3.0% (-4.7% to -1.4%) | 81.89, -0.1% (-1.5% to +1.2%) | 6.16, -1.5% (-3.5% to +0.5%) | 39.06, -1.4% (-3.0% to +0.1%) |
| rows by request 0.5 + 3 of 100 trees at 0.15 | +0.6% (+0.0% to +1.3%) | 6.68, +3.0% (+1.1% to +4.8%) | 5.26, -1.3% (-3.6% to +1.0%) | 3.86, +2.0% (+0.4% to +3.6%) | 6.29, -0.5% (-2.3% to +1.3%) | 81.74, -0.3% (-1.1% to +0.4%) | 6.17, -1.3% (-2.6% to +0.0%) | 40.76, +2.9% (+1.4% to +4.5%) |

The luck of one draw: the standard deviation of a data set's right items over the draws, and what teaches one bundle's ranker, a mean over the data sets.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | requests | rows | trees | seconds to teach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| today | 0.84% | 1.25% | 0.80% | 0.74% | 0.69% | 0.83% | 1.51% | 1,346 | 142,041 | 286 | 2.9 |
| 200 others | 1.43% | 1.45% | 0.92% | 0.67% | 0.56% | 1.07% | 1.11% | 1,346 | 264,323 | 286 | 5.0 |
| 400 others | 1.17% | 1.71% | 1.27% | 1.07% | 0.40% | 1.24% | 1.29% | 1,346 | 456,876 | 286 | 8.2 |
| all others | 0.78% | 1.11% | 1.16% | 0.49% | 0.42% | 0.95% | 1.32% | 1,346 | 484,454 | 286 | 8.3 |
| rows by request 0.5 | 0.57% | 0.91% | 0.49% | 0.62% | 0.58% | 0.80% | 1.49% | 1,346 | 142,041 | 286 | 3.2 |
| features 0.5 | 0.67% | 1.10% | 0.50% | 0.70% | 0.44% | 0.94% | 1.63% | 1,346 | 142,041 | 286 | 3.1 |
| features 0.8 | 0.56% | 1.07% | 0.63% | 0.80% | 0.63% | 0.72% | 1.54% | 1,346 | 142,041 | 286 | 2.7 |
| 3 of 100 trees at 0.1 | 0.94% | 0.75% | 0.48% | 0.53% | 0.52% | 0.83% | 1.31% | 4,037 | 426,122 | 286 | 3.5 |
| 3 of 100 trees at 0.15 | 1.00% | 0.81% | 0.88% | 0.54% | 0.50% | 1.04% | 1.47% | 4,037 | 426,122 | 286 | 3.6 |
| 3 of 100 trees at 0.2 | 0.66% | 1.37% | 0.81% | 0.81% | 0.56% | 1.19% | 1.40% | 4,037 | 426,122 | 286 | 3.6 |
| 5 of 60 trees at 0.15 | 0.81% | 0.46% | 0.62% | 0.54% | 0.46% | 0.73% | 1.05% | 6,728 | 710,203 | 286 | 4.6 |
| 5 of 60 trees at 0.25 | 1.04% | 0.89% | 0.86% | 0.70% | 0.48% | 0.92% | 1.39% | 6,728 | 710,203 | 286 | 4.5 |
| 5 of 60 trees at 0.35 | 0.77% | 1.29% | 0.89% | 0.74% | 0.48% | 1.20% | 1.48% | 6,728 | 710,203 | 286 | 4.5 |
| 10 of 30 trees at 0.3 | 0.95% | 0.55% | 0.81% | 0.51% | 0.41% | 0.99% | 0.87% | 13,456 | 1,420,406 | 286 | 6.8 |
| 10 of 30 trees at 0.5 | 1.03% | 0.88% | 0.95% | 0.58% | 0.43% | 0.97% | 1.33% | 13,456 | 1,420,406 | 286 | 6.8 |
| 10 of 30 trees at 0.7 | 1.17% | 1.01% | 0.85% | 0.64% | 0.65% | 1.45% | 2.04% | 13,456 | 1,420,406 | 286 | 6.7 |
| rows by request 0.5 + 3 of 100 trees at 0.15 | 0.78% | 1.07% | 0.71% | 0.85% | 0.54% | 0.72% | 1.62% | 4,037 | 426,122 | 286 | 7.7 |

## What D219's rule makes of it

- The best of each family together: rows by request 0.5 + 3 of 100 trees at 0.15
- 400 others certainly loses at Video_Games, Musical_Instruments, Baby_Products, Industrial_and_Scientific, electronics
- all others certainly loses at Video_Games, Musical_Instruments, Baby_Products, Industrial_and_Scientific, electronics
- features 0.5 certainly loses at cosmetics
- features 0.8 certainly loses at cosmetics
- 3 of 100 trees at 0.2 certainly loses at electronics
- 10 of 30 trees at 0.7 certainly loses at Baby_Products, Industrial_and_Scientific
- To the other half goes: **3 of 100 trees at 0.15**
