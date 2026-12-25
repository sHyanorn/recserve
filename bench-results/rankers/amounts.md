# Rankers on the same candidates: amounts

`rankers.py table` at 5cfb9c1, ALS's seed 1, every other of the bundles built every 28 days, from the first. Right items of ten per 100 requests, and the change against the first row with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests; bundles; requests that teach from the cuts 0.8 and 0.9, the median | 17,950; 8; 1,511 and 1,642 | 18,270; 8; 1,311 and 1,400 | 45,643; 8; 2,186 and 2,213 | 30,766; 8; 1,553 and 1,708 | 6,090; 8; 931 and 946 | 19,010; 3; 621 and 844 | 5,369; 1; 588 and 565 |
| today | 5.00 | 3.94 | 2.86 | 5.01 | 81.61 | 5.40 | 35.13 |
| after logistic, pair_share and nearest_cosine, sales_3_days | 5.73, +14.5% (+10.1% to +18.9%) | 4.60, +16.7% (+11.3% to +22.3%) | 3.33, +16.5% (+11.9% to +20.9%) | 5.75, +14.8% (+11.3% to +18.3%) | 85.29, +4.5% (+2.8% to +6.3%) | 6.06, +12.3% (+6.9% to +17.7%) | 39.09, +11.3% (+7.9% to +14.8%) |
| after logistic, pair_share and nearest_cosine, sales_3_days, none held out, 200 others | 5.82, +16.4% (+11.9% to +20.9%) | 4.61, +16.9% (+11.7% to +22.4%) | 3.30, +15.2% (+10.7% to +19.7%) | 5.90, +17.8% (+14.4% to +21.4%) | 85.21, +4.4% (+2.7% to +6.1%) | 6.06, +12.3% (+6.9% to +17.7%) | 40.44, +15.1% (+12.0% to +18.3%) |
| rank_xendcg, pair_share and nearest_cosine, sales_3_days | 5.90, +17.9% (+12.9% to +22.9%) | 4.71, +19.6% (+13.8% to +25.6%) | 3.43, +20.0% (+15.2% to +24.8%) | 6.07, +21.1% (+17.3% to +24.8%) | 84.56, +3.6% (+1.6% to +5.6%) | 6.18, +14.4% (+8.7% to +20.1%) | 39.93, +13.7% (+10.2% to +17.3%) |
| rank_xendcg, pair_share and nearest_cosine, sales_3_days, none held out | 5.96, +19.0% (+14.1% to +24.0%) | 4.65, +18.1% (+12.1% to +24.3%) | 3.42, +19.8% (+15.0% to +24.5%) | 6.04, +20.6% (+16.9% to +24.5%) | 85.01, +4.2% (+2.2% to +6.2%) | 6.10, +13.0% (+7.3% to +18.6%) | 40.38, +15.0% (+11.4% to +18.6%) |
| rank_xendcg, pair_share and nearest_cosine, sales_3_days, none held out, 200 others | 5.86, +17.1% (+12.3% to +22.0%) | 4.66, +18.2% (+12.4% to +24.2%) | 3.38, +18.2% (+13.6% to +22.9%) | 5.99, +19.7% (+16.0% to +23.4%) | 84.52, +3.6% (+1.6% to +5.5%) | 5.97, +10.6% (+5.0% to +16.3%) | 41.26, +17.4% (+14.2% to +20.8%) |
| rank_xendcg, pair_share and nearest_cosine, sales_3_days, none held out, cut 0.9 | 5.91, +18.2% (+13.2% to +23.1%) | 4.64, +17.6% (+11.6% to +24.1%) | 3.48, +21.7% (+16.9% to +26.5%) | 6.04, +20.6% (+16.8% to +24.5%) | 84.25, +3.2% (+1.1% to +5.3%) | 6.17, +14.2% (+8.4% to +20.0%) | 38.44, +9.4% (+5.5% to +13.4%) |
| rank_xendcg, pair_share and nearest_cosine, sales_3_days, none held out, 300 rounds | 5.87, +17.4% (+12.6% to +22.2%) | 4.69, +19.0% (+13.2% to +24.9%) | 3.38, +18.4% (+13.7% to +23.2%) | 6.06, +21.0% (+17.2% to +24.7%) | 84.88, +4.0% (+2.1% to +5.9%) | 6.19, +14.6% (+9.0% to +20.2%) | 39.99, +13.8% (+10.4% to +17.3%) |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
