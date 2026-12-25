# ALS's settings with the ranker of trees: the bundles that did not choose

`als_shops.py count` at cd3973a: the other bundles, a mean over the seeds 1 to 3 of ALS, counted once. A setting is factors, regularization, alpha. Right items of ten per 100 requests, and the change against setting 1, `BASELINE_ALS`, with its 95% interval over the customers. The mean gives each data set the same weight.

## All

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 15,353 | 16,415 | 39,153 | 29,009 | 6,756 | 21,462 | 5,468 |
| 1: 64, 0.05, 1 |  | 6.35 | 4.16 | 3.49 | 5.74 | 85.23 | 6.58 | 33.35 |
| 3: 64, 0.01, 40 | +7.7% (+6.5% to +8.9%) | 7.29, +14.8% (+11.4% to +18.2%) | 5.02, +20.7% (+15.8% to +25.7%) | 3.74, +7.1% (+3.9% to +10.2%) | 6.07, +5.7% (+2.8% to +8.4%) | 82.84, -2.8% (-4.4% to -1.2%) | 6.95, +5.6% (+2.9% to +8.3%) | 34.30, +2.9% (+1.1% to +4.6%) |
| 8: 64, 0.01, 4 | +3.1% (+2.2% to +4.0%) | 6.60, +4.0% (+1.1% to +7.0%) | 4.49, +7.9% (+4.2% to +11.6%) | 3.65, +4.4% (+1.7% to +7.1%) | 5.88, +2.4% (+0.4% to +4.5%) | 85.88, +0.8% (-0.4% to +1.9%) | 6.75, +2.5% (+0.3% to +4.8%) | 33.25, -0.3% (-1.8% to +1.2%) |
| the build tries 1, 3 | +7.5% (+6.4% to +8.6%) | 7.20, +13.4% (+10.2% to +16.7%) | 5.02, +20.7% (+15.7% to +25.6%) | 3.69, +5.6% (+2.7% to +8.4%) | 6.07, +5.7% (+2.8% to +8.4%) | 85.23, -0.0% (+0.0% to +0.0%) | 6.93, +5.3% (+2.7% to +7.8%) | 33.93, +1.8% (+0.4% to +3.1%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide: of +20.7% (Musical_Instruments, the build that tries 1 and 3) about +15.2% to +26.1%. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

## One order

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 3,180 | 3,033 | 5,083 | 4,331 | 1,017 | 10,401 | 2,943 |
| 1: 64, 0.05, 1 |  | 5.35 | 3.06 | 2.06 | 3.50 | 95.94 | 5.86 | 33.41 |
| 3: 64, 0.01, 40 | +10.7% (+7.2% to +14.2%) | 6.50, +21.6% (+13.3% to +30.1%) | 3.63, +18.7% (+3.9% to +33.8%) | 2.44, +18.5% (+5.1% to +32.5%) | 3.86, +10.3% (+1.1% to +19.8%) | 94.03, -2.0% (-6.2% to +2.3%) | 6.18, +5.5% (+1.5% to +9.7%) | 34.18, +2.3% (-0.0% to +4.7%) |
| 8: 64, 0.01, 4 | +4.2% (+1.4% to +7.0%) | 5.47, +2.4% (-4.7% to +9.8%) | 3.33, +9.0% (-1.8% to +20.2%) | 2.30, +11.8% (+0.3% to +23.2%) | 3.63, +3.7% (-4.4% to +11.9%) | 96.20, +0.3% (-2.6% to +3.2%) | 6.01, +2.5% (-0.8% to +5.8%) | 33.34, -0.2% (-2.1% to +1.7%) |
| the build tries 1, 3 | +10.1% (+6.9% to +13.4%) | 6.36, +19.0% (+11.4% to +27.1%) | 3.63, +18.7% (+3.9% to +33.8%) | 2.39, +15.9% (+4.8% to +27.4%) | 3.86, +10.3% (+1.1% to +19.8%) | 95.94, -0.0% (+0.0% to +0.0%) | 6.16, +5.1% (+1.3% to +9.0%) | 34.05, +1.9% (+0.1% to +3.7%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

## Several orders

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| requests | | 12,173 | 13,382 | 34,070 | 24,678 | 5,739 | 11,061 | 2,525 |
| 1: 64, 0.05, 1 |  | 6.61 | 4.41 | 3.71 | 6.14 | 83.33 | 7.27 | 33.27 |
| 3: 64, 0.01, 40 | +7.4% (+6.1% to +8.7%) | 7.49, +13.3% (+9.6% to +17.1%) | 5.34, +21.0% (+15.7% to +26.4%) | 3.94, +6.1% (+2.9% to +9.4%) | 6.46, +5.2% (+2.2% to +8.1%) | 80.86, -3.0% (-4.7% to -1.2%) | 7.67, +5.6% (+2.1% to +9.1%) | 34.43, +3.5% (+0.8% to +6.2%) |
| 8: 64, 0.01, 4 | +3.0% (+2.0% to +4.1%) | 6.90, +4.3% (+1.1% to +7.6%) | 4.75, +7.7% (+3.7% to +11.6%) | 3.85, +3.8% (+1.0% to +6.5%) | 6.28, +2.3% (+0.3% to +4.4%) | 84.05, +0.9% (-0.4% to +2.1%) | 7.45, +2.5% (-0.5% to +5.6%) | 33.14, -0.4% (-2.7% to +1.9%) |
| the build tries 1, 3 | +7.2% (+6.0% to +8.4%) | 7.42, +12.3% (+8.7% to +15.9%) | 5.33, +21.0% (+15.7% to +26.3%) | 3.88, +4.7% (+1.7% to +7.7%) | 6.46, +5.2% (+2.2% to +8.1%) | 83.33, -0.0% (+0.0% to +0.0%) | 7.66, +5.4% (+2.0% to +8.8%) | 33.80, +1.6% (-0.4% to +3.5%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

## How alike the lists are

The share of all places that the ten commonest items hold, and the number of items shown, a mean over the bundles.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| 1: 64, 0.05, 1 | 27.9%, 1452 | 29.7%, 1686 | 33.7%, 958 | 28.5%, 2303 | 35.7%, 505 | 48.8%, 2643 | 43.3%, 4798 |
| 3: 64, 0.01, 40 | 27.2%, 1618 | 23.6%, 1712 | 33.3%, 1067 | 26.4%, 2381 | 41.1%, 477 | 46.3%, 2662 | 47.7%, 4223 |
| 8: 64, 0.01, 4 | 28.0%, 1408 | 26.4%, 1695 | 35.2%, 986 | 26.5%, 2241 | 37.0%, 535 | 45.1%, 2430 | 45.4%, 4255 |

## What the builds that try several kept

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| 1: 64, 0.05, 1 | 1 of 21 | 1 of 21 | 3 of 21 | 0 of 21 | 24 of 24 | 3 of 9 | 1 of 3 |
| 3: 64, 0.01, 40 | 20 of 21 | 20 of 21 | 18 of 21 | 21 of 21 | 0 of 24 | 6 of 9 | 2 of 3 |
| fewer right items than setting 1 in its 28 days | 0 | 1 | 3 | 6 | 0 | 0 | 0 |
| more right items than setting 1 in its 28 days | 20 | 19 | 14 | 15 | 0 | 6 | 2 |

## The rule of D199

### Setting 8

The mean over the seven: +3.1% (+2.2% to +4.0%). Small shops: +3.0% (+1.5% to +4.5%).

- the interval of the mean lies above 0: **holds**
- Video_Games: the interval does not lie wholly below 0: **holds**
- Musical_Instruments: the interval does not lie wholly below 0: **holds**
- Baby_Products: the interval does not lie wholly below 0: **holds**
- Industrial_and_Scientific: the interval does not lie wholly below 0: **holds**
- uci: the interval does not lie wholly below 0: **holds**
- electronics: the interval does not lie wholly below 0: **holds**
- cosmetics: the interval does not lie wholly below 0: **holds**
- small shops: the interval does not lie wholly below 0: **holds**

### The build tries 1, 3

The mean over the seven: +7.5% (+6.4% to +8.6%). Small shops: +2.4% (+1.4% to +3.5%).

- the interval of the mean lies above 0: **holds**
- the mean is 2% or more: **holds**
- Video_Games: the interval does not lie wholly below 0: **holds**
- Musical_Instruments: the interval does not lie wholly below 0: **holds**
- Baby_Products: the interval does not lie wholly below 0: **holds**
- Industrial_and_Scientific: the interval does not lie wholly below 0: **holds**
- uci: the interval does not lie wholly below 0: **holds**
- electronics: the interval does not lie wholly below 0: **holds**
- cosmetics: the interval does not lie wholly below 0: **holds**
- small shops: the interval does not lie wholly below 0: **holds**
- certainly worse than the default in at most 10% of the small shops: 1.7%: **holds**

The build that tries several over setting 8: +4.2% (+3.3% to +5.1%).

The rule says **b**.
