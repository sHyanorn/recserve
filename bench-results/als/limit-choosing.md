# Other candidates for the ranker: the bundles that choose

`cap.py table` at 9124b81. Right items of ten per 100 requests, and the change against the limit of 512 as it is, with its 95% interval over the customers. Each way's ranker is taught on its own candidates.

`cap.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8.

## All

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 17,950 | 18,270 | 45,643 | 30,766 | 6,090 | 19,010 | 5,369 |
| as it is |  | 5.81 | 4.67 | 3.45 | 6.00 | 84.15 | 6.11 | 38.37 |
| 768 rows | +1.1% (+0.3% to +1.9%) | 5.83, +0.4% (-2.1% to +2.8%) | 4.73, +1.3% (-1.6% to +4.2%) | 3.53, +2.3% (-0.1% to +4.8%) | 6.10, +1.7% (-0.1% to +3.6%) | 84.17, +0.0% (-0.9% to +0.9%) | 6.13, +0.3% (-1.9% to +2.6%) | 39.08, +1.8% (-0.2% to +3.9%) |
| pairs and best sellers first | +0.4% (-0.4% to +1.2%) | 5.81, +0.0% (-2.0% to +2.0%) | 4.72, +1.1% (-1.8% to +3.9%) | 3.53, +2.3% (-0.2% to +4.7%) | 6.03, +0.4% (-1.3% to +2.2%) | 83.78, -0.4% (-1.1% to +0.2%) | 6.02, -1.5% (-3.6% to +0.5%) | 38.87, +1.3% (-1.0% to +3.7%) |

## One order

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 3,779 | 3,547 | 6,297 | 5,155 | 916 | 9,514 | 3,640 |
| as it is |  | 5.03 | 2.76 | 2.18 | 2.87 | 100.33 | 5.37 | 37.80 |
| 768 rows | +3.2% (+0.8% to +5.5%) | 4.97, -1.1% (-6.3% to +4.2%) | 2.93, +6.1% (-4.1% to +16.3%) | 2.30, +5.8% (-2.2% to +13.9%) | 3.05, +6.1% (-0.7% to +13.5%) | 100.22, -0.1% (-2.3% to +2.2%) | 5.49, +2.2% (-1.2% to +5.5%) | 38.98, +3.1% (+0.7% to +5.5%) |
| pairs and best sellers first | +1.6% (-0.5% to +3.7%) | 5.05, +0.5% (-2.6% to +3.7%) | 2.90, +5.1% (-4.1% to +14.3%) | 2.22, +2.2% (-5.8% to +9.5%) | 2.97, +3.4% (-2.7% to +9.5%) | 99.02, -1.3% (-2.9% to +0.3%) | 5.36, -0.2% (-3.5% to +3.1%) | 38.32, +1.4% (-1.5% to +4.1%) |

## Several orders

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 14,171 | 14,723 | 39,346 | 25,611 | 5,174 | 9,496 | 1,729 |
| as it is |  | 6.01 | 5.13 | 3.66 | 6.63 | 81.29 | 6.86 | 39.56 |
| 768 rows | +0.4% (-0.6% to +1.4%) | 6.05, +0.7% (-2.1% to +3.5%) | 5.16, +0.7% (-2.4% to +3.6%) | 3.73, +2.0% (-0.6% to +4.6%) | 6.72, +1.4% (-0.5% to +3.3%) | 81.33, +0.0% (-0.9% to +1.0%) | 6.78, -1.1% (-3.9% to +1.8%) | 39.27, -0.7% (-4.5% to +3.1%) |
| pairs and best sellers first | +0.2% (-0.8% to +1.2%) | 6.01, -0.1% (-2.5% to +2.3%) | 5.16, +0.5% (-2.4% to +3.4%) | 3.74, +2.3% (-0.3% to +4.9%) | 6.64, +0.2% (-1.6% to +2.0%) | 81.08, -0.3% (-1.1% to +0.5%) | 6.68, -2.6% (-5.2% to +0.0%) | 40.02, +1.2% (-3.1% to +5.3%) |

## The rule of D201

- 768 rows: the mean is above 0 **holds**; no data set's interval lies wholly below 0 **holds**
- pairs and best sellers first: the mean is above 0 **holds**; no data set's interval lies wholly below 0 **holds**
- To the other half goes: 768 rows.
