# Other candidates for the ranker: the bundles that did not choose

`cap.py table` at 5ba0c26. Right items of ten per 100 requests, and the change against the limit of 512 as it is, with its 95% interval over the customers. Each way's ranker is taught on its own candidates.

`cap.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8.

## All

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 15,353 | 16,415 | 39,153 | 29,009 | 6,756 | 21,462 | 5,468 |
| as it is |  | 6.35 | 4.16 | 3.49 | 5.74 | 85.23 | 6.58 | 33.35 |
| 768 rows | -0.0% (-0.6% to +0.5%) | 6.34, -0.1% (-1.6% to +1.3%) | 4.27, +2.8% (+0.8% to +4.8%) | 3.50, +0.1% (-1.4% to +1.8%) | 5.74, -0.1% (-1.3% to +1.1%) | 85.28, +0.1% (-0.5% to +0.6%) | 6.42, -2.4% (-3.7% to -1.2%) | 33.14, -0.6% (-1.7% to +0.5%) |

## One order

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 3,180 | 3,033 | 5,083 | 4,331 | 1,017 | 10,401 | 2,943 |
| as it is |  | 5.35 | 3.06 | 2.06 | 3.50 | 95.94 | 5.86 | 33.41 |
| 768 rows | -0.1% (-1.6% to +1.3%) | 5.37, +0.4% (-2.9% to +3.7%) | 3.17, +3.6% (-2.2% to +9.4%) | 2.09, +1.6% (-4.1% to +7.3%) | 3.38, -3.5% (-7.5% to +0.4%) | 96.10, +0.2% (-1.3% to +1.6%) | 5.69, -3.0% (-4.9% to -1.0%) | 33.37, -0.1% (-1.6% to +1.3%) |

## Several orders

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 12,173 | 13,382 | 34,070 | 24,678 | 5,739 | 11,061 | 2,525 |
| as it is |  | 6.61 | 4.41 | 3.71 | 6.14 | 83.33 | 7.27 | 33.27 |
| 768 rows | -0.1% (-0.7% to +0.5%) | 6.60, -0.2% (-1.8% to +1.4%) | 4.53, +2.7% (+0.6% to +4.8%) | 3.71, -0.0% (-1.7% to +1.7%) | 6.15, +0.2% (-1.1% to +1.5%) | 83.36, +0.0% (-0.6% to +0.6%) | 7.12, -2.0% (-3.7% to -0.3%) | 32.87, -1.2% (-3.0% to +0.6%) |

## Requests whose candidates stay the same, and those above the limit

Right items with the limit as it is and the change with each way. Up to the limit a request has the same candidates with every way, so there the change is the ranker's, which other rows taught.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| up to the limit: the share of the requests | 91.7% | 94.3% | 68.5% | 81.6% | 99.7% | 96.6% | 78.0% |
| as it is | 886 | 640 | 809 | 1318 | 5752 | 1365 | 1407 |
| 768 rows | -0.0% | +2.4% | -1.4% | -0.9% | +0.0% | -2.1% | -1.2% |
| above it: the share of the requests | 8.3% | 5.7% | 31.5% | 18.4% | 0.3% | 3.4% | 22.0% |
| as it is | 89 | 43 | 560 | 348 | 6 | 48 | 416 |
| 768 rows | -0.7% | +8.5% | +2.4% | +2.9% | +10.5% | -11.8% | +1.3% |

## The rule of D201

- 768 rows: the interval of the mean lies above 0 **does not hold**; no data set's interval lies wholly below 0 **does not hold**
