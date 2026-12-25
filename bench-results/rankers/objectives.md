# Rankers on the same candidates: objectives

`rankers.py table` at f8c2d49, ALS's seed 1, every other of the bundles built every 28 days, from the first. Right items of ten per 100 requests, and the change against the first row with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests; bundles; requests that teach from the cuts 0.8 and 0.9, the median | 17,950; 8; 1,511 and 1,642 | 18,270; 8; 1,311 and 1,400 | 45,643; 8; 2,186 and 2,213 | 30,766; 8; 1,553 and 1,708 | 6,090; 8; 931 and 946 | 19,010; 3; 621 and 844 | 5,369; 1; 588 and 565 |
| today | 5.00 | 3.94 | 2.86 | 5.01 | 81.61 | 5.40 | 35.13 |
| softmax | 5.04, +0.8% (-1.8% to +3.3%) | 4.17, +5.7% (+2.8% to +8.6%) | 3.05, +6.8% (+4.4% to +9.2%) | 5.17, +3.3% (+1.7% to +4.9%) | 80.82, -1.0% (-1.8% to -0.2%) | 5.52, +2.3% (+0.6% to +4.2%) | 35.05, -0.2% (-1.5% to +1.1%) |
| trees, binary | 4.90, -2.0% (-7.2% to +3.3%) | 3.91, -0.7% (-6.9% to +5.6%) | 2.84, -0.5% (-5.6% to +4.5%) | 4.88, -2.7% (-6.8% to +1.6%) | 76.88, -5.8% (-7.9% to -3.7%) | 4.76, -11.8% (-17.3% to -6.3%) | 31.94, -9.1% (-12.7% to -5.6%) |
| trees, lambdarank | 4.47, -10.6% (-16.6% to -4.4%) | 3.32, -15.8% (-23.2% to -8.3%) | 2.22, -22.5% (-28.2% to -16.6%) | 4.33, -13.5% (-17.8% to -9.1%) | 73.84, -9.5% (-11.8% to -7.3%) | 3.85, -28.8% (-35.0% to -22.7%) | 31.70, -9.8% (-13.5% to -6.2%) |
| trees, rank_xendcg | 4.85, -3.0% (-8.1% to +2.0%) | 3.59, -8.9% (-15.1% to -2.7%) | 2.85, -0.3% (-5.2% to +4.6%) | 4.92, -1.8% (-5.7% to +2.3%) | 80.36, -1.5% (-3.3% to +0.3%) | 5.13, -4.9% (-10.2% to +0.4%) | 34.74, -1.1% (-4.6% to +2.3%) |
| logistic, then trees, binary | 4.95, -1.1% (-5.9% to +4.0%) | 3.88, -1.5% (-7.3% to +4.6%) | 2.85, -0.3% (-4.9% to +4.3%) | 5.03, +0.5% (-3.1% to +4.3%) | 79.38, -2.7% (-4.5% to -0.9%) | 4.66, -13.6% (-18.9% to -8.4%) | 32.26, -8.2% (-11.5% to -4.9%) |
| softmax, then trees, lambdarank | 4.36, -12.9% (-18.7% to -7.0%) | 3.57, -9.4% (-16.4% to -2.4%) | 2.47, -13.5% (-19.2% to -8.0%) | 4.40, -12.2% (-16.3% to -8.0%) | 77.22, -5.4% (-7.4% to -3.3%) | 4.06, -24.9% (-30.9% to -19.0%) | 31.25, -11.0% (-15.0% to -7.3%) |
| softmax, then trees, rank_xendcg | 3.79, -24.2% (-30.0% to -18.4%) | 3.16, -19.7% (-25.9% to -13.7%) | 2.71, -5.2% (-9.7% to -0.6%) | 3.91, -21.9% (-25.9% to -17.8%) | 69.56, -14.8% (-17.1% to -12.4%) | 3.88, -28.2% (-34.3% to -22.2%) | 24.49, -30.3% (-34.0% to -26.7%) |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
