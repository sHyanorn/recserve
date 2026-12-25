# Ways to choose between two settings of ALS: the bundles that did not choose

`choice.py count` at 396cecb, once: right items of ten per 100 requests in the 28 days after a build, and the change against today's choice between `BASELINE_ALS` and 64, 0.01, 40, with its 95% interval, over 10,000 draws of the customers and with the luck of the draws, for small shops over the shops. A mean over the draws of the choice and of the ranker. The other bundles, seeds 1 to 3 of ALS. The rankers of the 28 days are today's. The rule judges **from 30 requests** alone; the others stand beside it.

`choice.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](../rankers/luck-steps.md).

| | the mean of the seven | small shops | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|---|
| requests; draws | | 949 shops; 3 | 46,059; 3 | 49,245; 3 | 117,459; 3 | 87,027; 3 | 20,268; 3 | 64,386; 8 | 16,404; 24 |
| today |  |  | 7.16 | 4.96 | 3.67 | 6.06 | 84.94 | 6.93 | 33.94 |
| from 30 requests | +0.0% (+0.0% to +0.0%) | +0.3% (+0.1% to +0.6%) | 7.16, +0.0% (+0.0% to +0.0%) | 4.96, +0.0% (+0.0% to +0.0%) | 3.67, +0.0% (+0.0% to +0.0%) | 6.06, +0.0% (+0.0% to +0.0%) | 84.94, +0.0% (+0.0% to +0.0%) | 6.93, +0.0% (+0.0% to +0.0%) | 33.94, +0.0% (+0.0% to +0.0%) |
| from 100 requests | +0.0% (+0.0% to +0.0%) | +0.0% (-0.5% to +0.5%) | 7.16, +0.0% (+0.0% to +0.0%) | 4.96, +0.0% (+0.0% to +0.0%) | 3.67, +0.0% (+0.0% to +0.0%) | 6.06, +0.0% (+0.0% to +0.0%) | 84.94, +0.0% (+0.0% to +0.0%) | 6.93, +0.0% (+0.0% to +0.0%) | 33.94, +0.0% (+0.0% to +0.0%) |
| a lead of 1 standard errors | -1.2% (-1.7% to -0.7%) | -0.9% (-1.4% to -0.3%) | 6.92, -3.4% (-5.5% to -1.2%) | 4.87, -1.8% (-3.6% to -0.0%) | 3.64, -0.8% (-2.1% to +0.5%) | 6.03, -0.5% (-1.1% to +0.2%) | 85.19, +0.3% (-0.1% to +0.6%) | 6.89, -0.5% (-1.0% to +0.0%) | 33.35, -1.7% (-2.6% to -0.9%) |
| a lead of 2 standard errors | -3.2% (-3.9% to -2.5%) | -1.8% (-2.6% to -1.0%) | 6.66, -7.1% (-9.7% to -4.5%) | 4.68, -5.6% (-8.5% to -2.7%) | 3.55, -3.1% (-5.1% to -1.0%) | 5.94, -1.9% (-3.4% to -0.4%) | 85.27, +0.4% (-0.0% to +0.8%) | 6.78, -2.2% (-3.4% to -0.9%) | 32.97, -2.9% (-4.1% to -1.6%) |
| by 3 of 100 trees at 0.15 | +0.2% (-0.1% to +0.5%) | -0.0% (-0.1% to +0.0%) | 7.16, +0.0% (-1.1% to +1.2%) | 4.98, +0.5% (-0.3% to +1.3%) | 3.70, +0.8% (-0.2% to +1.8%) | 6.06, +0.0% (-0.1% to +0.2%) | 84.84, -0.1% (-0.5% to +0.3%) | 6.93, -0.0% (-0.2% to +0.1%) | 33.98, +0.1% (-0.5% to +0.8%) |

## What the builds keep

Of all choices: the share that keep the other setting, 64, 0.01, 40; the share that keep the one that finds fewer in the 28 days; and how far the right items stay behind those of a build that always kept the better one. The better one is that by the same rankers, so the last is a little too large.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| bundles | 21 | 21 | 21 | 21 | 24 | 9 | 3 |
| today | 95%, 5%, -0.78% | 94%, 16%, -0.66% | 89%, 30%, -2.11% | 98%, 21%, -0.39% | 11%, 32%, -0.73% | 76%, 21%, -0.37% | 72%, 28%, -1.06% |
| from 30 requests | 95%, 5%, -0.78% | 94%, 16%, -0.66% | 89%, 30%, -2.11% | 98%, 21%, -0.39% | 11%, 32%, -0.73% | 76%, 21%, -0.37% | 72%, 28%, -1.06% |
| from 100 requests | 95%, 5%, -0.78% | 94%, 16%, -0.66% | 89%, 30%, -2.11% | 98%, 21%, -0.39% | 11%, 32%, -0.73% | 76%, 21%, -0.37% | 72%, 28%, -1.06% |
| a lead of 1 standard errors | 76%, 24%, -4.12% | 76%, 27%, -2.44% | 73%, 37%, -2.91% | 89%, 30%, -0.84% | 3%, 24%, -0.44% | 62%, 32%, -0.86% | 32%, 68%, -2.77% |
| a lead of 2 standard errors | 49%, 51%, -7.81% | 44%, 46%, -6.26% | 49%, 52%, -5.11% | 60%, 46%, -2.30% | 0%, 21%, -0.35% | 36%, 53%, -2.55% | 6%, 94%, -3.89% |
| by 3 of 100 trees at 0.15 | 97%, 3%, -0.76% | 97%, 13%, -0.19% | 92%, 27%, -1.33% | 100%, 19%, -0.38% | 14%, 32%, -0.85% | 75%, 22%, -0.42% | 75%, 25%, -0.93% |

The same in small shops, by the requests that teach the ranker of `BASELINE_ALS`, with the change against today's choice, a mean over the data sets with more than two such shops.

| | 1 to 9 | 10 to 29 | 30 to 99 | 100 to 299 | 300 to 499 |
|---|---|---|---|---|---|
| shops | 300 | 151 | 176 | 123 | 77 |
| today | 9%, 29%, -7.83% | 25%, 40%, -5.23% | 43%, 45%, -3.39% | 57%, 41%, -2.53% | 58%, 32%, -2.02% |
| from 30 requests | 0%, 27%, -5.85%; +1.4% (+0.4% to +2.3%) | 0%, 37%, -5.34%; +0.9% (-0.5% to +2.5%) | 43%, 45%, -3.39%; +0.0% (+0.0% to +0.0%) | 57%, 41%, -2.53%; +0.0% (+0.0% to +0.0%) | 58%, 32%, -2.02%; +0.0% (+0.0% to +0.0%) |
| from 100 requests | 0%, 27%, -5.85%; +1.4% (+0.4% to +2.3%) | 0%, 37%, -5.34%; +0.9% (-0.5% to +2.5%) | 0%, 51%, -3.85%; -1.4% (-3.0% to +0.4%) | 57%, 41%, -2.53%; +0.0% (+0.0% to +0.0%) | 58%, 32%, -2.02%; +0.0% (+0.0% to +0.0%) |
| a lead of 1 standard errors | 2%, 28%, -6.38%; +1.1% (+0.3% to +1.9%) | 9%, 37%, -5.49%; +0.9% (+0.1% to +1.9%) | 15%, 50%, -3.71%; -0.7% (-1.7% to +0.4%) | 28%, 53%, -3.25%; -2.7% (-4.0% to -1.5%) | 33%, 45%, -3.21%; -1.7% (-3.5% to -0.3%) |
| a lead of 2 standard errors | 0%, 27%, -5.85%; +1.4% (+0.4% to +2.3%) | 0%, 37%, -5.29%; +1.0% (-0.4% to +2.5%) | 2%, 51%, -3.81%; -1.2% (-2.6% to +0.4%) | 5%, 62%, -4.03%; -5.0% (-6.7% to -3.1%) | 7%, 60%, -4.73%; -3.9% (-6.7% to -1.8%) |
| by 3 of 100 trees at 0.15 | 9%, 29%, -7.83%; -0.0% (+0.0% to +0.0%) | 25%, 40%, -5.23%; +0.0% (+0.0% to +0.0%) | 43%, 45%, -3.39%; +0.0% (+0.0% to +0.0%) | 57%, 41%, -2.53%; +0.0% (+0.0% to +0.0%) | 58%, 33%, -2.04%; -0.1% (-0.3% to +0.0%) |

## Against a build that always keeps `BASELINE_ALS`

In no part of the rule: since D164's result the product has this one setting. In bold where the interval lies wholly below 0.

| | the mean of the seven | small shops | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | small, 1 to 9 teach | small, 10 to 29 teach | small, 30 to 99 teach | small, 100 to 299 teach | small, 300 to 499 teach |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| today | +7.4% (+6.3% to +8.4%) | +2.3% (+1.4% to +3.2%) | +13.6% (+10.3% to +17.1%) | +18.1% (+13.3% to +22.8%) | +5.8% (+2.9% to +8.7%) | +5.6% (+2.8% to +8.1%) | -0.4% (-0.8% to +0.0%) | +5.7% (+3.4% to +8.1%) | +3.2% (+1.9% to +4.6%) | **-1.3% (-2.2% to -0.4%)** | -0.9% (-2.3% to +0.5%) | +1.5% (-0.3% to +3.4%) | +6.1% (+3.9% to +8.4%) | +5.3% (+2.8% to +9.2%) |
| from 30 requests | +7.4% (+6.3% to +8.4%) | +2.7% (+1.8% to +3.5%) | +13.6% (+10.3% to +17.0%) | +18.1% (+13.3% to +22.8%) | +5.8% (+2.8% to +8.7%) | +5.6% (+2.9% to +8.1%) | -0.4% (-0.8% to +0.0%) | +5.7% (+3.3% to +8.0%) | +3.2% (+1.9% to +4.5%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +1.5% (-0.3% to +3.4%) | +6.1% (+3.9% to +8.4%) | +5.3% (+2.8% to +9.2%) |
| from 100 requests | +7.4% (+6.3% to +8.4%) | +2.3% (+1.6% to +3.1%) | +13.6% (+10.4% to +17.1%) | +18.1% (+13.3% to +22.9%) | +5.8% (+2.8% to +8.7%) | +5.6% (+2.9% to +8.1%) | -0.4% (-0.8% to +0.0%) | +5.7% (+3.4% to +8.1%) | +3.2% (+1.9% to +4.6%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +6.1% (+3.9% to +8.4%) | +5.3% (+2.8% to +9.2%) |
| a lead of 1 standard errors | +6.0% (+5.1% to +7.0%) | +1.4% (+0.8% to +2.0%) | +9.8% (+6.8% to +12.8%) | +15.9% (+11.6% to +20.4%) | +4.9% (+2.5% to +7.3%) | +5.1% (+2.5% to +7.5%) | -0.1% (-0.3% to +0.1%) | +5.2% (+3.0% to +7.4%) | +1.4% (+0.7% to +2.2%) | -0.3% (-0.7% to +0.1%) | +0.0% (-0.8% to +0.9%) | +0.7% (-0.5% to +2.1%) | +3.0% (+1.6% to +4.6%) | +3.5% (+1.9% to +5.9%) |
| a lead of 2 standard errors | +3.8% (+3.0% to +4.6%) | +0.4% (+0.2% to +0.7%) | +5.6% (+3.4% to +7.9%) | +11.4% (+7.6% to +15.2%) | +2.5% (+0.8% to +4.2%) | +3.5% (+1.4% to +5.6%) | +0.0% (+0.0% to +0.0%) | +3.4% (+1.6% to +5.2%) | +0.3% (-0.0% to +0.5%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.1%) | +0.2% (-0.2% to +0.7%) | +0.5% (+0.1% to +1.0%) | +1.2% (+0.4% to +2.2%) |
| by 3 of 100 trees at 0.15 | +7.6% (+6.5% to +8.6%) | +2.3% (+1.4% to +3.2%) | +13.6% (+10.2% to +17.1%) | +18.6% (+13.9% to +23.3%) | +6.6% (+3.7% to +9.6%) | +5.6% (+2.8% to +8.1%) | **-0.5% (-1.0% to -0.1%)** | +5.7% (+3.4% to +8.0%) | +3.4% (+2.0% to +4.7%) | **-1.3% (-2.2% to -0.4%)** | -0.9% (-2.3% to +0.5%) | +1.5% (-0.3% to +3.4%) | +6.1% (+3.9% to +8.4%) | +5.2% (+2.7% to +9.1%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide: of +18.1% (Musical_Instruments, today's choice) about +12.9% to +23.2%. The column of small shops had it right. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

## The same intervals without what they count twice

Added 2026-12-25, in no part of the rule. What a draw changes from customer to customer is in the draws of the customers and, above, in the luck as well. Here it counts once. The intervals over the shops never had it twice.

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| from 30 requests, against today's choice | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| from 100 requests, against today's choice | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| a lead of 1 standard errors, against today's choice | -1.2% (-1.6% to -0.7%) | -3.4% (-5.4% to -1.3%) | -1.8% (-3.4% to -0.2%) | -0.8% (-2.0% to +0.4%) | -0.5% (-1.0% to +0.1%) | +0.3% (-0.0% to +0.6%) | -0.5% (-1.0% to -0.0%) | -1.7% (-2.6% to -0.9%) |
| a lead of 2 standard errors, against today's choice | -3.2% (-3.9% to -2.5%) | -7.1% (-9.6% to -4.6%) | -5.6% (-8.4% to -2.8%) | -3.1% (-5.0% to -1.1%) | -1.9% (-3.3% to -0.5%) | +0.4% (+0.0% to +0.7%) | -2.2% (-3.4% to -1.0%) | -2.9% (-4.1% to -1.7%) |
| by 3 of 100 trees at 0.15, against today's choice | +0.2% (-0.1% to +0.4%) | +0.0% (-1.1% to +1.1%) | +0.5% (-0.3% to +1.2%) | +0.8% (-0.1% to +1.7%) | +0.0% (-0.1% to +0.1%) | -0.1% (-0.5% to +0.2%) | -0.0% (-0.1% to +0.0%) | +0.1% (-0.5% to +0.7%) |
| today, against `BASELINE_ALS` always | +7.4% (+6.3% to +8.4%) | +13.6% (+10.4% to +16.9%) | +18.1% (+13.5% to +22.7%) | +5.8% (+3.0% to +8.6%) | +5.6% (+2.9% to +8.0%) | -0.4% (-0.7% to -0.0%) | +5.7% (+3.4% to +8.1%) | +3.2% (+1.9% to +4.5%) |
| from 30 requests, against `BASELINE_ALS` always | +7.4% (+6.3% to +8.4%) | +13.6% (+10.4% to +16.9%) | +18.1% (+13.5% to +22.6%) | +5.8% (+2.9% to +8.6%) | +5.6% (+3.0% to +8.0%) | -0.4% (-0.7% to -0.0%) | +5.7% (+3.4% to +8.0%) | +3.2% (+1.9% to +4.5%) |
| from 100 requests, against `BASELINE_ALS` always | +7.4% (+6.3% to +8.4%) | +13.6% (+10.4% to +17.0%) | +18.1% (+13.5% to +22.7%) | +5.8% (+3.0% to +8.6%) | +5.6% (+2.9% to +8.0%) | -0.4% (-0.7% to -0.0%) | +5.7% (+3.4% to +8.1%) | +3.2% (+1.9% to +4.5%) |
| a lead of 1 standard errors, against `BASELINE_ALS` always | +6.0% (+5.1% to +7.0%) | +9.8% (+7.0% to +12.7%) | +15.9% (+11.8% to +20.2%) | +4.9% (+2.6% to +7.2%) | +5.1% (+2.5% to +7.4%) | -0.1% (-0.2% to +0.0%) | +5.2% (+3.0% to +7.4%) | +1.4% (+0.7% to +2.2%) |
| a lead of 2 standard errors, against `BASELINE_ALS` always | +3.8% (+3.1% to +4.6%) | +5.6% (+3.5% to +7.8%) | +11.4% (+7.8% to +15.0%) | +2.5% (+0.9% to +4.1%) | +3.5% (+1.5% to +5.5%) | +0.0% (+0.0% to +0.0%) | +3.4% (+1.7% to +5.1%) | +0.3% (-0.0% to +0.5%) |
| by 3 of 100 trees at 0.15, against `BASELINE_ALS` always | +7.6% (+6.5% to +8.6%) | +13.6% (+10.4% to +17.0%) | +18.6% (+14.1% to +23.2%) | +6.6% (+3.8% to +9.5%) | +5.6% (+2.9% to +8.1%) | -0.5% (-0.9% to -0.1%) | +5.7% (+3.4% to +8.0%) | +3.4% (+2.0% to +4.7%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide. The column of small shops had it right. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

## The rule of D220

- one of the two mean gains is 0.3% or more and its interval lies above 0: the seven sets +0.00% (+0.00% to +0.00%); the small shops +0.33% (+0.08% to +0.60%): **holds**
- no interval lies wholly below 0: **holds**

The rule says **from 30 requests**. By the intervals that count nothing twice it would say from 30 requests.
