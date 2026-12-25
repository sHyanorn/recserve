# What the luck of the rankers adds to an interval over the customers

`draws.py intervals` at 6fecc9d. The tables of `bench-results` that compare two builds draw the customers, for the rankers that happened to be made. Each side has rankers of its own, so the luck of both is in the difference: its part is 1.96 times the standard deviation that it gives the difference. What a ranker finds more for one customer and less for the next moves its sum too, but the interval over the customers has that already, so it is taken off the luck's part. An interval that holds both is as wide as the root of the sum of the two squares.

`draws.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](luck-steps.md).

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| the standard deviation of the right items of one bundle, by the draw of its ranker | | 2.0% | 2.9% | 2.4% | 1.5% | 1.3% | 1.3% | 1.2% |
| the same without what an interval over the customers has already | | 0.4% | 1.4% | 1.5% | 0.4% | 0.9% | 0.6% | 1.0% |
| the luck's part of a difference: the bundles that do not choose, a mean over 3 seeds, as in D200 and D202 | ±0.3% | ±0.4% | ±0.8% | ±1.2% | ±0.0% | ±0.5% | ±0.7% | ±1.1% |
| all bundles, one ranker each, as D164 has them for a category | ±0.5% | ±0.0% | ±1.4% | ±1.1% | ±0.6% | ±0.6% | ±0.8% | ±2.4% |
| one bundle, a mean over 3 seeds, as D164 has it for a shop | | ±0.6% | ±2.3% | ±2.4% | ±0.6% | ±1.4% | ±1.0% | ±1.6% |

## The rows that D200 and D202 judge

The change, half the width of its interval over the customers, the same with the luck, and how often such an interval over the customers alone lies wholly on one side of 0 where nothing differs but the draw: it should in 5% of cases.

| | the mean of the seven | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|---|
| 8: 64, 0.01, 4 | +3.1% ±0.9%, ±0.9%, 6% | +4.0% ±3.0%, ±3.0%, 5% | +7.9% ±3.7%, ±3.8%, 6% | +4.4% ±2.7%, ±3.0%, 7% | +2.4% ±2.0%, ±2.0%, 5% | +0.8% ±1.1%, ±1.3%, 8% | +2.5% ±2.2%, ±2.4%, 6% | -0.3% ±1.5%, ±1.9%, 11% |
| the build tries 1, 3 | +7.5% ±1.1%, ±1.1%, 6% | +13.4% ±3.2%, ±3.3%, 5% | +20.7% ±5.0%, ±5.0%, 5% | +5.6% ±2.9%, ±3.1%, 7% | +5.7% ±2.8%, ±2.8%, 5% | -0.0%, the same builds | +5.3% ±2.5%, ±2.7%, 6% | +1.8% ±1.4%, ±1.7%, 13% |
| 768 rows | -0.0% ±0.6%, ±0.6%, 8% | -0.1% ±1.5%, ±1.5%, 6% | +2.8% ±2.0%, ±2.2%, 7% | +0.1% ±1.6%, ±2.0%, 12% | -0.1% ±1.2%, ±1.2%, 5% | +0.1% ±0.6%, ±0.8%, 16% | -2.4% ±1.2%, ±1.4%, 9% | -0.6% ±1.1%, ±1.5%, 16% |

## Builds of the same settings under D164's second step

How often an interval over the customers lies wholly below 0 where the two builds differ only in the draws of their rankers, in 2,000 pairs of them: it should in 2.5% of cases.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| all bundles, one ranker each, as a category | 4.4% | 4.7% | 6.2% | 3.4% | 6.6% | 6.7% | 22.7% |
| one bundle, a mean over 3 seeds, as a shop | 8.5% | 3.2% | 4.0% | 2.7% | 12.1% | 6.2% | 10.5% |

Two categories at the mean of the four, 4.7%, and two shops at the mean of the three, 9.6%: one of the four intervals of all customers would refuse a change that is worth nothing in 26% of cases, where it should in 10%. The eight intervals of customers with one order or several come on top.
