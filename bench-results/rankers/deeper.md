# Rankers on the same candidates: deeper

`rankers.py table` at c349200, ALS's seed 1, every other of the bundles built every 28 days, from the first. Right items of ten per 100 requests, and the change against the first row with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests; bundles; requests that teach from the cuts 0.8 and 0.9, the median | 17,950; 8; 1,511 and 1,642 | 18,270; 8; 1,311 and 1,400 | 45,643; 8; 2,186 and 2,213 | 30,766; 8; 1,553 and 1,708 | 6,090; 8; 931 and 946 | 19,010; 3; 621 and 844 | 5,369; 1; 588 and 565 |
| today | 5.00 | 3.94 | 2.86 | 5.01 | 81.61 | 5.40 | 35.13 |
| trees, rank_xendcg, small and rising, 600 rounds, cuts 0.8, 0.9 | 5.13, +2.4% (-2.1% to +7.0%) | 4.40, +11.5% (+5.5% to +17.8%) | 3.13, +9.3% (+4.8% to +14.0%) | 5.59, +11.6% (+8.1% to +15.0%) | 83.63, +2.5% (+0.7% to +4.2%) | 5.91, +9.6% (+4.1% to +15.0%) | 38.20, +8.7% (+5.5% to +12.0%) |
| trees, rank_xendcg, small and rising, 600 rounds, cuts 0.8, 0.9, 100 others | 5.60, +11.9% (+7.1% to +16.7%) | 4.54, +15.1% (+9.5% to +21.0%) | 3.27, +14.3% (+9.8% to +18.9%) | 5.65, +12.8% (+9.2% to +16.5%) | 83.91, +2.8% (+1.1% to +4.6%) | 5.80, +7.5% (+2.1% to +13.0%) | 38.11, +8.5% (+5.5% to +11.5%) |
| trees, rank_xendcg, small and rising, 600 rounds, cuts 0.9, 100 others | 5.38, +7.6% (+2.9% to +12.2%) | 4.45, +12.9% (+6.9% to +19.3%) | 3.29, +15.0% (+10.2% to +19.9%) | 5.63, +12.4% (+8.7% to +16.1%) | 82.18, +0.7% (-1.2% to +2.6%) | 5.45, +1.0% (-4.9% to +6.8%) | 37.49, +6.7% (+3.5% to +10.0%) |
| trees, binary, small and rising, 600 rounds, cuts 0.8, 0.9, 100 others | 5.19, +3.8% (-1.1% to +8.6%) | 4.35, +10.3% (+4.4% to +16.3%) | 3.20, +11.9% (+7.1% to +16.7%) | 5.49, +9.6% (+5.6% to +13.5%) | 81.38, -0.3% (-2.2% to +1.6%) | 5.24, -2.8% (-8.2% to +2.5%) | 35.56, +1.2% (-2.0% to +4.3%) |
| trees, binary after logistic, 60 rounds, cuts 0.8, 0.9, 100 others | 5.50, +9.9% (+6.4% to +13.5%) | 4.55, +15.6% (+10.5% to +20.8%) | 3.15, +10.3% (+6.3% to +14.5%) | 5.53, +10.4% (+7.5% to +13.2%) | 83.55, +2.4% (+1.1% to +3.6%) | 5.62, +4.2% (+0.4% to +8.1%) | 36.75, +4.6% (+2.9% to +6.3%) |
| trees, binary after logistic, 200 rounds, cuts 0.8, 0.9, 100 others | 5.56, +11.1% (+7.1% to +15.2%) | 4.52, +14.7% (+9.2% to +20.4%) | 3.23, +13.0% (+8.7% to +17.4%) | 5.61, +11.9% (+8.7% to +15.3%) | 84.58, +3.6% (+2.1% to +5.2%) | 5.74, +6.3% (+1.7% to +11.0%) | 36.51, +3.9% (+1.5% to +6.4%) |
| trees, binary after logistic, 200 rounds, cuts 0.9, 100 others | 5.49, +9.7% (+5.3% to +14.1%) | 4.46, +13.2% (+7.7% to +18.9%) | 3.25, +13.6% (+9.0% to +18.1%) | 5.61, +12.1% (+8.6% to +15.4%) | 84.22, +3.2% (+1.5% to +4.8%) | 5.24, -2.9% (-8.9% to +3.0%) | 37.55, +6.9% (+4.2% to +9.6%) |
| trees, binary after logistic, 600 rounds, cuts 0.8, 0.9, 100 others | 5.34, +6.7% (+2.2% to +11.1%) | 4.43, +12.5% (+6.4% to +18.7%) | 3.21, +12.3% (+7.6% to +16.8%) | 5.57, +11.2% (+7.6% to +14.9%) | 83.43, +2.2% (+0.6% to +3.9%) | 5.25, -2.7% (-8.2% to +2.6%) | 36.30, +3.3% (+0.4% to +6.3%) |
| trees, rank_xendcg after softmax, 200 rounds, L2 100, cuts 0.8, 0.9, 100 others | 5.25, +5.0% (-0.4% to +10.4%) | 4.01, +1.8% (-5.0% to +8.6%) | 2.75, -3.7% (-8.8% to +1.5%) | 5.09, +1.7% (-2.3% to +5.8%) | 66.27, -18.8% (-21.6% to -16.0%) | 4.37, -19.1% (-25.7% to -12.7%) | 27.94, -20.5% (-24.8% to -16.2%) |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
