# Ways to choose between two settings of ALS: the bundles that choose

`choice.py choose` at 42f48e4: right items of ten per 100 requests in the 28 days after a build, and the change against today's choice between `BASELINE_ALS` and 64, 0.01, 40, with its 95% interval, over 10,000 draws of the customers and with the luck of the draws, for small shops over the shops. A mean over the draws of the choice and of the ranker. Every other bundle from the first, seed 1 of ALS. The rankers of the 28 days are today's.

`choice.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](../rankers/luck-steps.md).

| | the mean of the seven | small shops | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|---|
| requests; draws | | 942 shops; 3 | 17,950; 3 | 18,270; 3 | 45,643; 3 | 30,766; 3 | 6,090; 3 | 19,010; 8 | 5,369; 24 |
| today |  |  | 6.45 | 5.33 | 3.72 | 6.38 | 82.43 | 6.20 | 39.17 |
| from 30 requests | +0.0% (+0.0% to +0.0%) | +0.5% (+0.2% to +0.9%) | 6.45, +0.0% (+0.0% to +0.0%) | 5.33, +0.0% (+0.0% to +0.0%) | 3.72, +0.0% (+0.0% to +0.0%) | 6.38, +0.0% (+0.0% to +0.0%) | 82.43, +0.0% (+0.0% to +0.0%) | 6.20, +0.0% (+0.0% to +0.0%) | 39.17, +0.0% (+0.0% to +0.0%) |
| from 100 requests | +0.0% (+0.0% to +0.0%) | +0.6% (+0.0% to +1.2%) | 6.45, +0.0% (+0.0% to +0.0%) | 5.33, +0.0% (+0.0% to +0.0%) | 3.72, +0.0% (+0.0% to +0.0%) | 6.38, +0.0% (+0.0% to +0.0%) | 82.43, +0.0% (+0.0% to +0.0%) | 6.20, +0.0% (+0.0% to +0.0%) | 39.17, +0.0% (+0.0% to +0.0%) |
| a lead of 1 standard errors | -0.9% (-1.5% to -0.3%) | -0.7% (-1.3% to -0.1%) | 6.25, -3.1% (-6.0% to -0.2%) | 5.28, -0.8% (-1.8% to +0.2%) | 3.72, -0.2% (-0.7% to +0.3%) | 6.35, -0.5% (-1.5% to +0.5%) | 83.07, +0.8% (-0.2% to +1.8%) | 6.12, -1.1% (-2.8% to +0.5%) | 38.66, -1.3% (-2.7% to +0.1%) |
| a lead of 2 standard errors | -2.7% (-3.7% to -1.7%) | -1.6% (-2.5% to -0.7%) | 6.07, -5.9% (-9.3% to -2.4%) | 4.93, -7.4% (-11.6% to -3.2%) | 3.63, -2.4% (-5.2% to +0.4%) | 6.24, -2.2% (-4.1% to -0.3%) | 83.69, +1.5% (+0.2% to +2.9%) | 6.12, -1.2% (-3.0% to +0.7%) | 38.69, -1.2% (-2.9% to +0.5%) |
| by 3 of 100 trees at 0.15 | -0.0% (-0.5% to +0.5%) | -0.0% (+0.0% to +0.0%) | 6.43, -0.2% (-2.7% to +2.3%) | 5.33, +0.0% (+0.0% to +0.0%) | 3.70, -0.5% (-1.9% to +0.9%) | 6.41, +0.5% (-0.5% to +1.5%) | 82.42, -0.0% (-1.2% to +1.1%) | 6.22, +0.3% (-1.1% to +1.7%) | 39.10, -0.2% (-1.3% to +0.9%) |

## What the builds keep

Of all choices: the share that keep the other setting, 64, 0.01, 40; the share that keep the one that finds fewer in the 28 days; and how far the right items stay behind those of a build that always kept the better one. The better one is that by the same rankers, so the last is a little too large.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| bundles | 8 | 8 | 8 | 8 | 8 | 3 | 1 |
| today | 96%, 17%, -0.69% | 100%, 0%, 0.00% | 87%, 12%, -1.51% | 96%, 4%, -0.49% | 33%, 21%, -1.53% | 46%, 25%, -0.89% | 62%, 38%, -1.11% |
| from 30 requests | 96%, 17%, -0.69% | 100%, 0%, 0.00% | 87%, 12%, -1.51% | 96%, 4%, -0.49% | 33%, 21%, -1.53% | 46%, 25%, -0.89% | 62%, 38%, -1.11% |
| from 100 requests | 96%, 17%, -0.69% | 100%, 0%, 0.00% | 87%, 12%, -1.51% | 96%, 4%, -0.49% | 33%, 21%, -1.53% | 46%, 25%, -0.89% | 62%, 38%, -1.11% |
| a lead of 1 standard errors | 71%, 33%, -3.72% | 83%, 17%, -0.82% | 79%, 21%, -1.72% | 92%, 8%, -0.96% | 17%, 12%, -0.77% | 12%, 29%, -2.03% | 17%, 83%, -2.41% |
| a lead of 2 standard errors | 42%, 50%, -6.52% | 46%, 54%, -7.40% | 54%, 46%, -3.90% | 62%, 38%, -2.70% | 0%, 12%, -0.02% | 4%, 29%, -2.08% | 0%, 100%, -2.33% |
| by 3 of 100 trees at 0.15 | 96%, 17%, -0.89% | 100%, 0%, 0.00% | 83%, 17%, -1.99% | 100%, 0%, 0.00% | 33%, 21%, -1.54% | 38%, 17%, -0.58% | 58%, 42%, -1.29% |

The same in small shops, by the requests that teach the ranker of `BASELINE_ALS`, with the change against today's choice, a mean over the data sets with more than two such shops.

| | 1 to 9 | 10 to 29 | 30 to 99 | 100 to 299 | 300 to 499 |
|---|---|---|---|---|---|
| shops | 300 | 152 | 169 | 134 | 60 |
| today | 11%, 34%, -7.64% | 33%, 38%, -3.44% | 40%, 48%, -3.06% | 57%, 34%, -2.18% | 52%, 33%, -1.41% |
| from 30 requests | 0%, 31%, -6.66%; +2.4% (+0.9% to +4.0%) | 0%, 42%, -4.50%; +0.8% (-0.5% to +2.2%) | 40%, 48%, -3.06%; +0.0% (+0.0% to +0.0%) | 57%, 34%, -2.18%; +0.0% (+0.0% to +0.0%) | 52%, 33%, -1.41%; +0.0% (+0.0% to +0.0%) |
| from 100 requests | 0%, 31%, -6.66%; +2.4% (+0.9% to +4.0%) | 0%, 42%, -4.50%; +0.8% (-0.5% to +2.2%) | 0%, 51%, -3.32%; +0.2% (-1.8% to +2.2%) | 57%, 34%, -2.18%; +0.0% (+0.0% to +0.0%) | 52%, 33%, -1.41%; +0.0% (+0.0% to +0.0%) |
| a lead of 1 standard errors | 2%, 31%, -6.71%; +1.6% (+0.4% to +2.8%) | 12%, 38%, -3.79%; +0.7% (-0.3% to +1.7%) | 13%, 50%, -3.03%; -0.0% (-1.7% to +1.7%) | 26%, 48%, -3.85%; -2.7% (-4.0% to -1.6%) | 27%, 51%, -2.38%; -2.5% (-3.8% to -1.5%) |
| a lead of 2 standard errors | 0%, 31%, -6.66%; +2.4% (+0.9% to +4.0%) | 0%, 42%, -4.49%; +0.8% (-0.5% to +2.2%) | 1%, 51%, -3.27%; +0.3% (-1.7% to +2.3%) | 8%, 58%, -5.13%; -5.0% (-7.1% to -3.2%) | 6%, 64%, -3.70%; -6.1% (-8.9% to -3.7%) |
| by 3 of 100 trees at 0.15 | 11%, 34%, -7.64%; +0.0% (+0.0% to +0.0%) | 33%, 38%, -3.44%; +0.0% (+0.0% to +0.0%) | 40%, 48%, -3.06%; +0.0% (+0.0% to +0.0%) | 57%, 34%, -2.18%; +0.0% (+0.0% to +0.0%) | 52%, 33%, -1.41%; +0.0% (+0.0% to +0.0%) |

## Against a build that always keeps `BASELINE_ALS`

In no part of the rule: since D164's result the product has this one setting. In bold where the interval lies wholly below 0.

| | the mean of the seven | small shops | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | small, 1 to 9 teach | small, 10 to 29 teach | small, 30 to 99 teach | small, 100 to 299 teach | small, 300 to 499 teach |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| today | +5.6% (+4.4% to +6.9%) | +2.1% (+1.1% to +3.2%) | +9.9% (+5.8% to +14.0%) | +14.7% (+9.5% to +19.9%) | +7.9% (+4.5% to +11.3%) | +5.9% (+3.0% to +8.7%) | **-1.5% (-2.8% to -0.2%)** | +1.4% (-0.6% to +3.5%) | +1.2% (-0.5% to +3.0%) | **-2.2% (-3.7% to -0.8%)** | -0.7% (-2.0% to +0.6%) | -0.1% (-2.0% to +1.9%) | +6.6% (+4.4% to +9.6%) | +8.3% (+4.5% to +13.6%) |
| from 30 requests | +5.6% (+4.4% to +6.9%) | +2.7% (+1.7% to +3.7%) | +9.9% (+5.8% to +14.1%) | +14.7% (+9.6% to +19.9%) | +7.9% (+4.5% to +11.3%) | +5.9% (+3.0% to +8.7%) | **-1.5% (-2.8% to -0.2%)** | +1.4% (-0.6% to +3.5%) | +1.2% (-0.5% to +3.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | -0.1% (-2.0% to +1.9%) | +6.6% (+4.4% to +9.6%) | +8.3% (+4.5% to +13.6%) |
| from 100 requests | +5.6% (+4.4% to +6.9%) | +2.8% (+1.9% to +3.7%) | +9.9% (+5.8% to +14.1%) | +14.7% (+9.6% to +19.9%) | +7.9% (+4.6% to +11.3%) | +5.9% (+3.0% to +8.7%) | **-1.5% (-2.8% to -0.2%)** | +1.4% (-0.7% to +3.5%) | +1.2% (-0.5% to +3.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +6.6% (+4.4% to +9.6%) | +8.3% (+4.5% to +13.6%) |
| a lead of 1 standard errors | +4.7% (+3.6% to +5.8%) | +1.4% (+0.7% to +2.2%) | +6.6% (+2.5% to +10.7%) | +13.7% (+8.7% to +18.8%) | +7.7% (+4.4% to +11.0%) | +5.4% (+2.6% to +8.1%) | -0.7% (-1.9% to +0.4%) | +0.3% (-0.5% to +1.1%) | -0.1% (-0.6% to +0.4%) | **-0.8% (-1.5% to -0.2%)** | -0.1% (-0.9% to +0.6%) | -0.2% (-0.8% to +0.5%) | +3.5% (+2.0% to +5.8%) | +5.5% (+2.3% to +9.9%) |
| a lead of 2 standard errors | +2.7% (+1.7% to +3.7%) | +0.4% (+0.2% to +0.8%) | +3.5% (+0.0% to +7.0%) | +6.2% (+1.1% to +11.2%) | +5.3% (+2.8% to +7.7%) | +3.5% (+1.3% to +5.7%) | +0.0% (+0.0% to +0.0%) | +0.2% (-0.3% to +0.8%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.1% (-0.0% to +0.2%) | +1.0% (+0.4% to +2.0%) | +1.1% (-0.2% to +3.2%) |
| by 3 of 100 trees at 0.15 | +5.6% (+4.4% to +6.8%) | +2.1% (+1.1% to +3.2%) | +9.7% (+5.7% to +13.7%) | +14.7% (+9.5% to +19.8%) | +7.4% (+4.2% to +10.4%) | +6.4% (+3.6% to +9.2%) | **-1.5% (-2.9% to -0.1%)** | +1.8% (-0.2% to +3.8%) | +1.1% (-0.5% to +2.6%) | **-2.2% (-3.7% to -0.8%)** | -0.7% (-2.0% to +0.6%) | -0.1% (-2.0% to +1.9%) | +6.6% (+4.4% to +9.6%) | +8.3% (+4.5% to +13.6%) |

## The same intervals without what they count twice

Added 2026-12-25, in no part of the rule. What a draw changes from customer to customer is in the draws of the customers and, above, in the luck as well. Here it counts once. The intervals over the shops never had it twice.

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| from 30 requests, against today's choice | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| from 100 requests, against today's choice | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| a lead of 1 standard errors, against today's choice | -0.9% (-1.4% to -0.4%) | -3.1% (-5.7% to -0.4%) | -0.8% (-1.7% to +0.1%) | -0.2% (-0.6% to +0.2%) | -0.5% (-1.4% to +0.4%) | +0.8% (-0.1% to +1.7%) | -1.1% (-2.6% to +0.4%) | -1.3% (-2.7% to +0.0%) |
| a lead of 2 standard errors, against today's choice | -2.7% (-3.6% to -1.8%) | -5.9% (-9.0% to -2.7%) | -7.4% (-11.3% to -3.5%) | -2.4% (-5.1% to +0.2%) | -2.2% (-3.9% to -0.5%) | +1.5% (+0.3% to +2.8%) | -1.2% (-2.9% to +0.5%) | -1.2% (-2.9% to +0.4%) |
| by 3 of 100 trees at 0.15, against today's choice | -0.0% (-0.5% to +0.5%) | -0.2% (-2.6% to +2.1%) | +0.0% (+0.0% to +0.0%) | -0.5% (-1.7% to +0.7%) | +0.5% (-0.5% to +1.5%) | -0.0% (-1.1% to +1.1%) | +0.3% (-0.9% to +1.5%) | -0.2% (-1.2% to +0.8%) |
| today, against `BASELINE_ALS` always | +5.6% (+4.5% to +6.8%) | +9.9% (+6.1% to +13.8%) | +14.7% (+9.8% to +19.6%) | +7.9% (+4.7% to +11.0%) | +5.9% (+3.3% to +8.5%) | -1.5% (-2.7% to -0.3%) | +1.4% (-0.5% to +3.3%) | +1.2% (-0.4% to +2.9%) |
| from 30 requests, against `BASELINE_ALS` always | +5.6% (+4.5% to +6.8%) | +9.9% (+6.2% to +13.8%) | +14.7% (+9.8% to +19.6%) | +7.9% (+4.8% to +11.0%) | +5.9% (+3.3% to +8.5%) | -1.5% (-2.7% to -0.3%) | +1.4% (-0.5% to +3.3%) | +1.2% (-0.5% to +2.9%) |
| from 100 requests, against `BASELINE_ALS` always | +5.6% (+4.5% to +6.8%) | +9.9% (+6.2% to +13.8%) | +14.7% (+9.8% to +19.6%) | +7.9% (+4.8% to +11.0%) | +5.9% (+3.3% to +8.5%) | -1.5% (-2.7% to -0.3%) | +1.4% (-0.5% to +3.3%) | +1.2% (-0.5% to +2.9%) |
| a lead of 1 standard errors, against `BASELINE_ALS` always | +4.7% (+3.6% to +5.7%) | +6.6% (+2.8% to +10.4%) | +13.7% (+9.0% to +18.5%) | +7.7% (+4.6% to +10.8%) | +5.4% (+2.9% to +7.8%) | -0.7% (-1.8% to +0.3%) | +0.3% (-0.4% to +1.0%) | -0.1% (-0.5% to +0.3%) |
| a lead of 2 standard errors, against `BASELINE_ALS` always | +2.7% (+1.7% to +3.6%) | +3.5% (+0.3% to +6.7%) | +6.2% (+1.4% to +10.9%) | +5.3% (+3.0% to +7.5%) | +3.5% (+1.5% to +5.6%) | +0.0% (+0.0% to +0.0%) | +0.2% (-0.2% to +0.6%) | +0.0% (+0.0% to +0.0%) |
| by 3 of 100 trees at 0.15, against `BASELINE_ALS` always | +5.6% (+4.5% to +6.7%) | +9.7% (+6.0% to +13.5%) | +14.7% (+9.8% to +19.5%) | +7.4% (+4.4% to +10.3%) | +6.4% (+3.8% to +9.0%) | -1.5% (-2.9% to -0.2%) | +1.8% (-0.1% to +3.6%) | +1.1% (-0.5% to +2.6%) |

## What D220's rule makes of it

- from 30 requests: the two mean gains together +0.51%
- from 100 requests: the two mean gains together +0.59%
- a lead of 1 standard errors: the two mean gains together -1.59%, and it certainly loses at the mean of the seven, the small shops, Video_Games
- a lead of 2 standard errors: the two mean gains together -4.32%, and it certainly loses at the mean of the seven, the small shops, Video_Games, Musical_Instruments, Industrial_and_Scientific
- by 3 of 100 trees at 0.15: the two mean gains together -0.01%
- To the other half goes: **from 30 requests**
- By the intervals that count nothing twice it would be from 30 requests; a lead of 1 standard errors certainly loses at the mean of the seven, the small shops, Video_Games; a lead of 2 standard errors certainly loses at the mean of the seven, the small shops, Video_Games, Musical_Instruments, Industrial_and_Scientific

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
