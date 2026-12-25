# Rankers on the same candidates: features, rank_xendcg

`rankers.py table` at 5cfb9c1, ALS's seed 1, every other of the bundles built every 28 days, from the first. Right items of ten per 100 requests, and the change against the first row with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests; bundles; requests that teach from the cuts 0.8 and 0.9, the median | 17,950; 8; 1,511 and 1,642 | 18,270; 8; 1,311 and 1,400 | 45,643; 8; 2,186 and 2,213 | 30,766; 8; 1,553 and 1,708 | 6,090; 8; 931 and 946 | 19,010; 3; 621 and 844 | 5,369; 1; 588 and 565 |
| today | 5.00 | 3.94 | 2.86 | 5.01 | 81.61 | 5.40 | 35.13 |
| rank_xendcg | 5.60, +11.9% (+7.1% to +16.7%) | 4.54, +15.1% (+9.5% to +21.0%) | 3.27, +14.3% (+9.8% to +18.9%) | 5.65, +12.8% (+9.2% to +16.5%) | 83.91, +2.8% (+1.1% to +4.6%) | 5.80, +7.5% (+2.1% to +13.0%) | 38.11, +8.5% (+5.5% to +11.5%) |
| rank_xendcg, pair_share | 5.84, +16.7% (+11.7% to +21.7%) | 4.58, +16.1% (+10.3% to +21.9%) | 3.31, +15.9% (+11.2% to +20.5%) | 5.95, +18.9% (+15.2% to +22.6%) | 83.86, +2.8% (+1.0% to +4.6%) | 5.93, +9.9% (+4.3% to +15.5%) | 38.29, +9.0% (+5.7% to +12.5%) |
| rank_xendcg, nearest_cosine | 5.50, +10.0% (+5.3% to +14.7%) | 4.55, +15.6% (+9.9% to +21.5%) | 3.22, +12.5% (+8.0% to +17.0%) | 5.71, +14.0% (+10.2% to +17.7%) | 84.07, +3.0% (+1.1% to +5.0%) | 5.80, +7.5% (+2.0% to +13.0%) | 39.39, +12.1% (+8.7% to +15.6%) |
| rank_xendcg, pair_share and nearest_cosine | 5.81, +16.0% (+11.2% to +20.7%) | 4.68, +18.8% (+12.8% to +24.8%) | 3.34, +16.9% (+12.3% to +21.7%) | 5.99, +19.5% (+15.8% to +23.3%) | 83.97, +2.9% (+0.9% to +4.9%) | 5.97, +10.5% (+4.9% to +16.2%) | 39.82, +13.4% (+9.9% to +16.9%) |
| rank_xendcg, pair_share and nearest_cosine, sales_3_days | 5.90, +17.9% (+12.9% to +22.9%) | 4.71, +19.6% (+13.8% to +25.6%) | 3.43, +20.0% (+15.2% to +24.8%) | 6.07, +21.1% (+17.3% to +24.8%) | 84.56, +3.6% (+1.6% to +5.6%) | 6.18, +14.4% (+8.7% to +20.1%) | 39.93, +13.7% (+10.2% to +17.3%) |
| rank_xendcg, pair_share and nearest_cosine, sales_decayed | 6.01, +20.0% (+15.1% to +25.1%) | 4.75, +20.4% (+14.3% to +26.7%) | 3.39, +18.5% (+13.8% to +23.2%) | 5.91, +18.0% (+14.4% to +21.7%) | 83.40, +2.2% (+0.2% to +4.1%) | 5.88, +8.9% (+3.2% to +14.5%) | 40.16, +14.3% (+10.8% to +17.9%) |
| rank_xendcg, pair_share and nearest_cosine, days_since_last | 5.92, +18.3% (+13.2% to +23.2%) | 4.65, +18.1% (+12.2% to +24.1%) | 3.40, +18.8% (+14.1% to +23.5%) | 5.93, +18.4% (+14.6% to +22.1%) | 85.21, +4.4% (+2.3% to +6.5%) | 6.01, +11.4% (+5.8% to +17.1%) | 39.69, +13.0% (+9.4% to +16.6%) |
| rank_xendcg, pair_share and nearest_cosine, taste | 5.78, +15.6% (+10.6% to +20.5%) | 4.74, +20.3% (+14.5% to +26.2%) | 3.32, +16.2% (+11.4% to +20.9%) | 5.93, +18.3% (+14.7% to +22.0%) | 83.63, +2.5% (+0.5% to +4.4%) | 6.04, +12.0% (+6.3% to +17.7%) | 39.69, +13.0% (+9.5% to +16.5%) |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
