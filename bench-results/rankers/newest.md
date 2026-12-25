# Rankers on the same candidates: newest

`rankers.py table` at c349200, ALS's seed 1, every other of the bundles built every 28 days, from the first. Right items of ten per 100 requests, and the change against the first row with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests; bundles; requests that teach from the cuts 0.8 and 0.9, the median | 17,950; 8; 1,511 and 1,642 | 18,270; 8; 1,311 and 1,400 | 45,643; 8; 2,186 and 2,213 | 30,766; 8; 1,553 and 1,708 | 6,090; 8; 931 and 946 | 19,010; 3; 621 and 844 | 5,369; 1; 588 and 565 |
| today | 5.00 | 3.94 | 2.86 | 5.01 | 81.61 | 5.40 | 35.13 |
| logistic, cuts 0.9 | 5.10, +2.0% (-0.9% to +5.0%) | 4.16, +5.6% (+2.1% to +9.0%) | 3.05, +6.7% (+3.7% to +9.8%) | 5.18, +3.4% (+1.2% to +5.8%) | 82.63, +1.2% (+0.1% to +2.3%) | 5.57, +3.2% (-0.6% to +6.9%) | 35.82, +2.0% (+0.6% to +3.3%) |
| softmax, cuts 0.9 | 5.28, +5.5% (+2.4% to +8.5%) | 4.40, +11.5% (+7.6% to +15.6%) | 3.06, +7.0% (+3.8% to +10.4%) | 5.34, +6.6% (+4.2% to +9.1%) | 81.61, +0.0% (-1.1% to +1.1%) | 5.53, +2.5% (-1.4% to +6.5%) | 35.82, +2.0% (+0.6% to +3.3%) |
| trees, binary, small and rising, cuts 0.9 | 5.17, +3.3% (-1.4% to +8.0%) | 4.37, +11.0% (+5.8% to +16.6%) | 2.92, +2.1% (-2.4% to +6.5%) | 5.36, +7.1% (+3.4% to +10.8%) | 79.10, -3.1% (-5.2% to -1.0%) | 5.57, +3.1% (-1.6% to +7.8%) | 34.53, -1.7% (-4.5% to +1.1%) |
| logistic, cuts 0.8, 0.9 | 5.04, +0.8% (-1.5% to +3.0%) | 4.05, +2.8% (+0.0% to +5.5%) | 2.99, +4.7% (+2.4% to +7.0%) | 5.11, +1.9% (+0.2% to +3.8%) | 82.05, +0.5% (-0.3% to +1.3%) | 5.46, +1.1% (-1.6% to +3.6%) | 35.50, +1.1% (+0.1% to +2.1%) |
| softmax, cuts 0.8, 0.9 | 5.18, +3.6% (+1.0% to +6.1%) | 4.24, +7.6% (+4.4% to +11.0%) | 3.12, +9.3% (+6.5% to +12.0%) | 5.21, +4.0% (+2.0% to +6.1%) | 81.33, -0.3% (-1.3% to +0.6%) | 5.52, +2.2% (-0.7% to +5.2%) | 35.61, +1.4% (+0.2% to +2.6%) |
| trees, binary, small and rising, cuts 0.8, 0.9 | 5.05, +1.0% (-3.4% to +5.4%) | 4.33, +10.0% (+5.0% to +15.2%) | 2.98, +4.1% (-0.6% to +8.6%) | 5.34, +6.6% (+3.0% to +10.2%) | 78.90, -3.3% (-5.3% to -1.4%) | 5.89, +9.2% (+5.3% to +13.1%) | 35.67, +1.5% (-0.8% to +3.8%) |
| trees, binary, small and rising, 200 rounds, cuts 0.8, 0.9 | 5.26, +5.2% (+0.7% to +9.8%) | 4.42, +12.1% (+6.9% to +17.6%) | 3.19, +11.4% (+6.8% to +16.0%) | 5.46, +9.1% (+5.4% to +12.8%) | 82.18, +0.7% (-1.1% to +2.5%) | 5.92, +9.6% (+5.3% to +14.1%) | 36.34, +3.4% (+0.9% to +6.0%) |
| trees, binary, small and rising, 15 leaves, 200 rounds, cuts 0.8, 0.9 | 5.23, +4.6% (+0.0% to +9.3%) | 4.40, +11.7% (+6.0% to +17.6%) | 3.14, +9.7% (+4.8% to +14.5%) | 5.52, +10.2% (+6.3% to +14.0%) | 80.94, -0.8% (-2.8% to +1.1%) | 5.60, +3.7% (-1.5% to +8.9%) | 36.23, +3.1% (+0.4% to +5.9%) |
| trees, rank_xendcg, small and rising, 600 rounds, cuts 0.8, 0.9 | 5.13, +2.4% (-2.1% to +7.0%) | 4.40, +11.5% (+5.5% to +17.8%) | 3.13, +9.3% (+4.8% to +14.0%) | 5.59, +11.6% (+8.1% to +15.0%) | 83.63, +2.5% (+0.7% to +4.2%) | 5.91, +9.6% (+4.1% to +15.0%) | 38.20, +8.7% (+5.5% to +12.0%) |
| trees, lambdarank, small and rising, 600 rounds, cuts 0.8, 0.9 | 4.74, -5.2% (-10.4% to +0.1%) | 3.37, -14.4% (-21.5% to -7.4%) | 2.25, -21.1% (-26.7% to -15.5%) | 4.96, -0.9% (-4.9% to +3.1%) | 74.66, -8.5% (-10.8% to -6.2%) | 4.70, -13.0% (-18.9% to -7.0%) | 36.25, +3.2% (-0.2% to +6.5%) |
| trees, lambdarank, small and rising, 600 rounds, every pair, cuts 0.8, 0.9 | 5.27, +5.3% (+0.2% to +10.5%) | 4.26, +8.1% (+2.0% to +14.1%) | 3.23, +12.8% (+7.8% to +17.9%) | 5.59, +11.6% (+7.9% to +15.3%) | 80.26, -1.6% (-3.7% to +0.5%) | 5.28, -2.2% (-7.8% to +3.5%) | 35.74, +1.7% (-1.1% to +4.6%) |
| logistic, then trees, binary, small and rising, cuts 0.8, 0.9 | 5.39, +7.8% (+4.3% to +11.4%) | 4.49, +13.9% (+9.3% to +18.8%) | 3.13, +9.4% (+5.6% to +13.3%) | 5.32, +6.2% (+3.5% to +9.0%) | 83.73, +2.6% (+1.3% to +3.8%) | 5.71, +5.8% (+2.2% to +9.6%) | 36.60, +4.2% (+2.4% to +5.9%) |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
