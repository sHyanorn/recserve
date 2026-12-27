# How often the rule of 0.6.0's registration is right

`candidate.py draws` at f1958b57: 1,000 registrations drawn from orders that were read before. The right items of the change are scaled so that over all of these orders it is worth what the column says, and as many customers and shops are drawn, with replacement, as the registration would have. In a small shop its own customers are drawn anew too. A ranker that is taught anew moves the right items of a full shop and of a category, and the draws have that beside the scatter of the customers.

## The steps together

X5's customers are drawn from either period that was read; all else is the same. Step W's choice is wrong where it takes the width that finds fewer on the orders drawn from. Where the two are worth the same it takes 10 in 42 and 6 of 1,000 draws. A and C pass with the width that W takes, C beside the ranker with the column.

| X5 as it was | the changes | 5 partners pass A | 10 partners pass A | draws in which W takes 10 | in which it is wrong | A passes | C passes | both do | A, where the new items of small shops change otherwise by 2% from set to set | C | both |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| in the last 28 days | as it was | 4.6% | 73.2% | 1,000 | 0 | 73.2% | 98.1% | 72.6% | 59.3% | 90.5% | 56.7% |
| in the last 28 days | half of that | 0.0% | 80.7% | 1,000 | 0 | 80.7% | 61.1% | 52.3% | 67.7% | 47.2% | 37.6% |
| in the 28 days before | as it was | 96.5% | 73.2% | 1,000 | 0 | 73.2% | 98.1% | 72.6% | 59.3% | 90.5% | 56.7% |
| in the 28 days before | half of that | 91.1% | 80.7% | 964 | 36 | 80.8% | 62.1% | 53.1% | 67.7% | 47.8% | 38.0% |

The same by the lines that stood before, without A18 to A23 and C19 to C30, and with all of these, also the two on Iowa's new items that are shown and judge nothing, A20 and C23:

| X5 as it was | the changes | A passes, before | C | both | A passes, with A20 and C23 | C | both |
|---|---|---:|---:|---:|---:|---:|---:|
| in the last 28 days | as it was | 87.8% | 99.4% | 87.3% | 39.3% | 46.7% | 32.0% |
| in the last 28 days | half of that | 84.7% | 95.3% | 81.0% | 49.4% | 35.0% | 27.7% |
| in the 28 days before | as it was | 87.8% | 99.4% | 87.3% | 39.3% | 46.7% | 32.0% |
| in the 28 days before | half of that | 84.7% | 95.5% | 81.0% | 49.8% | 35.7% | 28.6% |

A change that harms nobody passes every line of A that asks for no loss, in the last 28 days: 53.9% with 5 partners, 51.3% with 10 partners. A is to ask for a gain, so that a change without one need not pass it.

## Step C

| beside the ranker | X5 as it was | the change as it was on these orders passes every line | half of it does | a change that harms nobody passes every line that asks for no loss |
|---|---|---:|---:|---:|
| with the column from 5 partners | in the last 28 days | 98.2% | 82.1% | 91.6% |
| with the column from 5 partners | in the 28 days before | 98.2% | 82.1% | 92.7% |
| with the column from 10 partners | in the last 28 days | 98.1% | 61.1% | 89.4% |
| with the column from 10 partners | in the 28 days before | 98.1% | 61.1% | 90.9% |
| of 0.5.0 | in the last 28 days | 98.6% | 96.4% | 98.1% |
| of 0.5.0 | in the 28 days before | 98.6% | 96.4% | 99.1% |

## Step A, the column from 5 partners, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +1.37% | 37.6% | 0.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | -1.87% | 5.6% | 73.5% | 99.8% | 67.5% | 2.8% | 2.0% |
| X5, at their own moment: the interval lies above +0.0% | +1.19% | 100.0% | 77.3% | 1.4% |  |  | any |
| Iowa, at the start: the interval lies above -5.0% | +0.86% | 97.9% | 97.0% | 94.9% | 44.7% | 2.2% | 5.0% |
| Amazon, the mean: the interval lies above +0.0% | +6.28% | 100.0% | 97.4% | 1.6% |  |  | any |
| Amazon, Grocery_and_Gourmet_Food: the interval lies above -4.0% | +6.28% | 100.0% | 99.0% | 85.8% | 34.6% | 2.5% | 4.0% |
| Amazon, Sports_and_Outdoors: the interval lies above -4.0% | +6.28% | 99.8% | 98.9% | 81.8% | 31.1% | 1.9% | 3.6% |
| Amazon, Pet_Supplies: the interval lies above -4.0% | +6.28% | 100.0% | 99.6% | 89.0% | 33.7% | 2.1% | 3.6% |
| Amazon, Health_and_Household: the interval lies above -4.0% | +6.28% | 100.0% | 99.6% | 90.9% | 39.3% | 2.9% | 4.0% |
| 1 to 9, at the start: the interval lies above -5.0% | -0.77% | 99.4% | 99.6% | 99.7% | 87.0% | 3.4% | 5.0% |
| 10 to 49, at the start: the interval lies above -3.0% | -0.74% | 100.0% | 100.0% | 100.0% | 100.0% | 2.0% | 3.0% |
| 50 or more, at the start: the interval lies above -3.0% | +1.66% | 100.0% | 100.0% | 100.0% | 81.7% | 3.9% | 3.0% |
| X5, with `own` "auto": the interval lies above -0.5% | -0.03% | 100.0% | 100.0% | 100.0% | 100.0% | 1.7% | 0.5% |
| Iowa, with `own` "auto": the interval lies above -2.0% | +0.04% | 100.0% | 100.0% | 100.0% | 100.0% | 2.6% | 2.0% |
| 1 to 9, with `own` "auto": the interval lies above -2.0% | -0.22% | 99.8% | 99.9% | 99.9% | 85.3% | 2.7% | 2.0% |
| 10 to 49, with `own` "auto": the interval lies above -2.0% | -0.24% | 100.0% | 100.0% | 100.0% | 100.0% | 2.6% | 2.0% |
| 50 or more, with `own` "auto": the interval lies above -2.0% | +0.42% | 100.0% | 100.0% | 100.0% | 99.6% | 3.1% | 2.0% |
| the column alone with `own` "auto": X5, one order: the interval lies above -2.0% | -0.07% | 100.0% | 100.0% | 100.0% | 100.0% | 1.1% | 2.0% |
| the column alone with `own` "auto": X5, new items: the interval lies above -5.0% | +0.55% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 5.0% |
| the column alone with `own` "auto": 1 to 9, new items: the interval lies above -5.0% | -0.72% | 99.3% | 99.6% | 99.9% | 84.4% | 5.1% | more than 5.0% |
| the column alone with `own` "auto": 10 to 49, new items: the interval lies above -5.0% | -2.18% | 100.0% | 100.0% | 100.0% | 100.0% | 2.1% | 5.0% |
| the column alone with `own` "auto": 50 or more, new items: the interval lies above -5.0% | +3.90% | 100.0% | 100.0% | 100.0% | 89.0% | 3.7% | 5.0% |
| the column alone with `own` "auto": Iowa, new items: the interval lies above -15.0%, shown alone | +1.95% | 75.0% | 71.6% | 66.5% | 25.8% | 3.0% | 15.0% |

The luck of the rankers in the change, a standard deviation: X5 0.21% at the start, the new items, X5 0.18% at their own moment, the new items, Iowa 0.97% at the start, the new items, Iowa 0.99% at their own moment, the new items, X5 0.01% at the start, all items, X5 0.30% at the start, the new items, Iowa 0.10% at the start, all items, Iowa 5.57% at the start, the new items, the column alone with `own` "auto": X5 0.01% at the start, all items, the column alone with `own` "auto": X5 0.30% at the start, the new items, the column alone with `own` "auto": Iowa 0.10% at the start, all items, the column alone with `own` "auto": Iowa 5.57% at the start, the new items.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it | the column alone with `own` "auto": 1 to 9, no drift | the column alone with `own` "auto": 1 to 9, with it | the column alone with `own` "auto": 10 to 49, no drift | the column alone with `own` "auto": 10 to 49, with it | the column alone with `own` "auto": 50 or more, no drift | the column alone with `own` "auto": 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| worth nothing | 99.7% | 97.5% | 100.0% | 95.2% | 100.0% | 90.9% | 99.8% | 97.0% | 100.0% | 99.9% | 100.0% | 98.2% |
| 5% lost | 3.6% | 18.1% | 0.0% | 2.5% | 0.0% | 2.2% | 4.6% | 19.2% | 2.0% | 31.8% | 3.6% | 18.7% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 99.2% | 95.1% | 100.0% | 88.1% | 100.0% | 99.6% | 99.3% | 94.0% | 100.0% | 93.4% | 100.0% | 100.0% |
| half of that | 99.5% | 97.2% | 100.0% | 91.8% | 100.0% | 96.4% | 99.7% | 96.4% | 100.0% | 98.8% | 100.0% | 100.0% |
| 11% lost, 4.4 more in all for each | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

## Step A, the column from 10 partners, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +6.52% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | +1.73% | 100.0% | 100.0% | 100.0% | 74.9% | 1.5% | 2.0% |
| X5, at their own moment: the interval lies above +0.0% | +5.86% | 100.0% | 100.0% | 0.5% |  |  | any |
| Iowa, at the start: the interval lies above -5.0% | +0.44% | 97.8% | 97.0% | 95.8% | 45.9% | 1.5% | 5.0% |
| Amazon, the mean: the interval lies above +0.0% | +5.72% | 99.9% | 93.7% | 1.6% |  |  | any |
| Amazon, Grocery_and_Gourmet_Food: the interval lies above -4.0% | +5.72% | 99.9% | 98.0% | 84.4% | 34.0% | 2.5% | 4.0% |
| Amazon, Sports_and_Outdoors: the interval lies above -4.0% | +5.72% | 99.5% | 97.6% | 80.2% | 30.4% | 1.9% | 3.6% |
| Amazon, Pet_Supplies: the interval lies above -4.0% | +5.72% | 100.0% | 99.1% | 88.5% | 33.5% | 2.2% | 3.6% |
| Amazon, Health_and_Household: the interval lies above -4.0% | +5.72% | 100.0% | 99.4% | 90.2% | 39.1% | 2.9% | 4.0% |
| 1 to 9, at the start: the interval lies above -5.0% | -1.77% | 93.7% | 98.9% | 99.8% | 79.6% | 4.1% | 5.0% |
| 10 to 49, at the start: the interval lies above -3.0% | -0.00% | 100.0% | 100.0% | 100.0% | 100.0% | 2.0% | 3.0% |
| 50 or more, at the start: the interval lies above -3.0% | +1.88% | 100.0% | 100.0% | 100.0% | 82.2% | 4.3% | 3.0% |
| X5, with `own` "auto": the interval lies above -0.5% | -0.01% | 100.0% | 100.0% | 100.0% | 100.0% | 0.3% | 0.5% |
| Iowa, with `own` "auto": the interval lies above -2.0% | +0.05% | 100.0% | 100.0% | 100.0% | 100.0% | 3.8% | 2.0% |
| 1 to 9, with `own` "auto": the interval lies above -2.0% | -0.48% | 96.1% | 98.9% | 99.9% | 75.1% | 3.0% | 2.0% |
| 10 to 49, with `own` "auto": the interval lies above -2.0% | +0.26% | 100.0% | 100.0% | 100.0% | 100.0% | 1.9% | 2.0% |
| 50 or more, with `own` "auto": the interval lies above -2.0% | +0.27% | 100.0% | 100.0% | 100.0% | 99.6% | 3.2% | 2.0% |
| the column alone with `own` "auto": X5, one order: the interval lies above -2.0% | +0.13% | 100.0% | 100.0% | 100.0% | 100.0% | 0.6% | 2.0% |
| the column alone with `own` "auto": X5, new items: the interval lies above -5.0% | +0.41% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 5.0% |
| the column alone with `own` "auto": 1 to 9, new items: the interval lies above -5.0% | -2.28% | 78.3% | 94.1% | 99.4% | 70.8% | 4.4% | 5.0% |
| the column alone with `own` "auto": 10 to 49, new items: the interval lies above -5.0% | -0.67% | 100.0% | 100.0% | 100.0% | 100.0% | 1.8% | 5.0% |
| the column alone with `own` "auto": 50 or more, new items: the interval lies above -5.0% | +2.71% | 100.0% | 100.0% | 100.0% | 92.1% | 3.3% | 5.0% |
| the column alone with `own` "auto": Iowa, new items: the interval lies above -15.0%, shown alone | -2.56% | 53.3% | 61.0% | 68.5% | 23.9% | 2.0% | 13.5% |

The luck of the rankers in the change, a standard deviation: X5 0.12% at the start, the new items, X5 0.17% at their own moment, the new items, Iowa 0.98% at the start, the new items, Iowa 0.94% at their own moment, the new items, X5 0.01% at the start, all items, X5 0.33% at the start, the new items, Iowa 0.11% at the start, all items, Iowa 5.13% at the start, the new items, the column alone with `own` "auto": X5 0.01% at the start, all items, the column alone with `own` "auto": X5 0.33% at the start, the new items, the column alone with `own` "auto": Iowa 0.11% at the start, all items, the column alone with `own` "auto": Iowa 5.13% at the start, the new items.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it | the column alone with `own` "auto": 1 to 9, no drift | the column alone with `own` "auto": 1 to 9, with it | the column alone with `own` "auto": 10 to 49, no drift | the column alone with `own` "auto": 10 to 49, with it | the column alone with `own` "auto": 50 or more, no drift | the column alone with `own` "auto": 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| worth nothing | 99.8% | 96.4% | 100.0% | 95.7% | 100.0% | 89.9% | 99.3% | 95.0% | 100.0% | 99.7% | 100.0% | 98.2% |
| 5% lost | 3.6% | 16.9% | 0.0% | 2.4% | 0.0% | 2.3% | 3.9% | 15.6% | 2.1% | 31.2% | 3.5% | 18.5% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 93.9% | 81.6% | 100.0% | 96.6% | 100.0% | 99.6% | 79.0% | 67.7% | 100.0% | 99.5% | 100.0% | 100.0% |
| half of that | 99.0% | 92.4% | 100.0% | 96.2% | 100.0% | 97.2% | 95.0% | 86.9% | 100.0% | 99.9% | 100.0% | 99.7% |
| 11% lost, 4.4 more in all for each | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

## Step C, the column from 5 partners, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.95% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.35% | 100.0% | 100.0% | 98.8% | 53.8% | 2.7% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +1.92% | 100.0% | 100.0% | 100.0% | 100.0% | 3.1% | 0.5% |
| X5, new items: the interval lies above -5.0% | -1.33% | 100.0% | 100.0% | 100.0% | 100.0% | 14.6% | more than 5.0% |
| Iowa, all: the interval lies above -2.0% | +0.60% | 100.0% | 99.9% | 99.8% | 71.4% | 4.0% | 2.0% |
| Iowa, new items: the interval lies above -15.0% | -1.91% | 98.7% | 99.5% | 99.6% | 78.6% | 7.2% | more than 15.0% |
| 1 to 9, others: the interval lies above +0.0% | +11.27% | 100.0% | 100.0% | 3.3% |  |  | any |
| 1 to 9, its own: the interval lies above +0.0% | +12.20% | 100.0% | 99.5% | 1.5% |  |  | any |
| 10 to 49, others: the interval lies above -2.0% | +5.70% | 100.0% | 100.0% | 100.0% | 100.0% | 2.9% | 2.0% |
| 10 to 49, its own: the interval lies above -2.0% | +2.79% | 100.0% | 100.0% | 100.0% | 98.2% | 3.2% | 2.0% |
| 50 or more, others: the interval lies above -2.0% | +0.48% | 100.0% | 100.0% | 100.0% | 100.0% | 2.8% | 2.0% |
| 50 or more, its own: the interval lies above -2.0% | +0.51% | 100.0% | 100.0% | 100.0% | 98.5% | 2.8% | 2.0% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.41% | 100.0% | 98.0% | 100.0% | 87.4% | 3.4% | 5.0% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -2.85% | 100.0% | 100.0% | 100.0% | 100.0% | 2.3% | 5.0% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.06% | 100.0% | 100.0% | 100.0% | 100.0% | 2.7% | 5.0% |
| the whole over 0.5.0: X5, one order: the interval lies above -1.0% | +3.27% | 100.0% | 100.0% | 94.8% | 41.9% | 1.8% | 0.9% |
| the whole over 0.5.0: X5, several orders: the interval lies above -0.5% | +1.90% | 100.0% | 100.0% | 100.0% | 100.0% | 1.4% | 0.5% |
| the whole over 0.5.0: X5, new items: the interval lies above -5.0% | -0.79% | 100.0% | 100.0% | 100.0% | 100.0% | 0.4% | 5.0% |
| the whole over 0.5.0: Iowa, all: the interval lies above -2.0% | +0.64% | 100.0% | 99.8% | 99.4% | 62.3% | 2.0% | 2.0% |
| the whole over 0.5.0: 10 to 49, others: the interval lies above -2.0% | +4.60% | 100.0% | 100.0% | 100.0% | 100.0% | 2.5% | 2.0% |
| the whole over 0.5.0: 10 to 49, its own: the interval lies above -2.0% | +3.07% | 100.0% | 100.0% | 100.0% | 92.4% | 2.5% | 2.0% |
| the whole over 0.5.0: 50 or more, others: the interval lies above -2.0% | +0.57% | 100.0% | 100.0% | 100.0% | 98.0% | 2.9% | 2.0% |
| the whole over 0.5.0: 50 or more, its own: the interval lies above -2.0% | +1.24% | 100.0% | 100.0% | 99.6% | 69.4% | 2.8% | 2.0% |
| the whole over 0.5.0: 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -5.11% | 99.9% | 83.3% | 98.2% | 61.0% | 3.2% | 5.0% |
| the whole over 0.5.0: 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -5.02% | 99.6% | 99.8% | 100.0% | 99.7% | 2.2% | 5.0% |
| the whole over 0.5.0: 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +3.96% | 100.0% | 100.0% | 100.0% | 89.5% | 3.6% | 5.0% |
| the whole over 0.5.0: Iowa, new items: the interval lies above -15.0%, shown alone | +0.00% | 65.0% | 65.0% | 65.0% | 22.0% | 1.8% | 13.5% |

The luck of the rankers in the change, a standard deviation: X5 0.01% at the start, all items, X5 0.22% at the start, the new items, Iowa 0.18% at the start, all items, Iowa 2.47% at the start, the new items, the whole over 0.5.0: X5 0.01% at the start, all items, the whole over 0.5.0: X5 0.42% at the start, the new items, the whole over 0.5.0: Iowa 0.20% at the start, all items, the whole over 0.5.0: Iowa 5.00% at the start, the new items.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it | the whole over 0.5.0: 1 to 9, no drift | the whole over 0.5.0: 1 to 9, with it | the whole over 0.5.0: 10 to 49, no drift | the whole over 0.5.0: 10 to 49, with it | the whole over 0.5.0: 50 or more, no drift | the whole over 0.5.0: 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| worth nothing | 100.0% | 98.4% | 100.0% | 99.9% | 100.0% | 100.0% | 97.5% | 91.4% | 100.0% | 99.7% | 100.0% | 98.6% |
| 5% lost | 3.1% | 16.7% | 2.3% | 30.2% | 3.0% | 38.8% | 3.2% | 13.0% | 2.8% | 23.2% | 3.9% | 18.4% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 100.0% | 100.0% | 100.0% | 99.1% | 100.0% | 100.0% | 99.9% | 99.2% | 99.3% | 81.6% | 100.0% | 100.0% |
| half of that | 98.2% | 92.4% | 100.0% | 98.4% | 100.0% | 100.0% | 83.1% | 75.8% | 99.8% | 86.8% | 100.0% | 100.0% |
| 11% lost, 4.4 more in all for each | 100.0% | 94.9% | 100.0% | 99.7% | 100.0% | 99.7% | 95.7% | 90.7% | 100.0% | 99.3% | 100.0% | 96.9% |

## Step C, the column from 10 partners, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.94% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.52% | 100.0% | 100.0% | 98.6% | 55.7% | 2.1% | 0.9% |
| X5, several orders: the interval lies above -0.5% | +1.91% | 100.0% | 100.0% | 100.0% | 100.0% | 3.0% | 0.5% |
| X5, new items: the interval lies above -5.0% | -1.19% | 100.0% | 100.0% | 100.0% | 100.0% | 11.4% | more than 5.0% |
| Iowa, all: the interval lies above -2.0% | +0.61% | 100.0% | 99.8% | 99.8% | 71.8% | 3.9% | 2.0% |
| Iowa, new items: the interval lies above -15.0% | -0.80% | 99.4% | 99.5% | 99.5% | 81.8% | 8.1% | more than 15.0% |
| 1 to 9, others: the interval lies above +0.0% | +11.15% | 100.0% | 100.0% | 3.2% |  |  | any |
| 1 to 9, its own: the interval lies above +0.0% | +11.73% | 100.0% | 98.6% | 1.7% |  |  | any |
| 10 to 49, others: the interval lies above -2.0% | +5.20% | 100.0% | 100.0% | 100.0% | 100.0% | 2.5% | 2.0% |
| 10 to 49, its own: the interval lies above -2.0% | +2.91% | 100.0% | 100.0% | 100.0% | 98.9% | 3.1% | 2.0% |
| 50 or more, others: the interval lies above -2.0% | +0.50% | 100.0% | 100.0% | 100.0% | 100.0% | 2.7% | 2.0% |
| 50 or more, its own: the interval lies above -2.0% | +0.56% | 100.0% | 100.0% | 100.0% | 98.8% | 2.4% | 2.0% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.86% | 100.0% | 97.1% | 100.0% | 85.6% | 2.9% | 5.0% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.21% | 100.0% | 100.0% | 100.0% | 100.0% | 3.1% | 5.0% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.19% | 100.0% | 100.0% | 100.0% | 100.0% | 3.4% | 5.0% |
| the whole over 0.5.0: X5, one order: the interval lies above -1.0% | +3.65% | 100.0% | 100.0% | 96.1% | 43.4% | 1.5% | 0.9% |
| the whole over 0.5.0: X5, several orders: the interval lies above -0.5% | +1.90% | 100.0% | 100.0% | 100.0% | 100.0% | 1.5% | 0.5% |
| the whole over 0.5.0: X5, new items: the interval lies above -5.0% | -0.79% | 100.0% | 100.0% | 100.0% | 100.0% | 0.2% | 5.0% |
| the whole over 0.5.0: Iowa, all: the interval lies above -2.0% | +0.66% | 100.0% | 99.9% | 99.4% | 64.4% | 1.9% | 2.0% |
| the whole over 0.5.0: 10 to 49, others: the interval lies above -2.0% | +4.87% | 100.0% | 100.0% | 100.0% | 100.0% | 2.4% | 2.0% |
| the whole over 0.5.0: 10 to 49, its own: the interval lies above -2.0% | +3.53% | 100.0% | 100.0% | 100.0% | 92.2% | 2.8% | 2.0% |
| the whole over 0.5.0: 50 or more, others: the interval lies above -2.0% | +0.63% | 100.0% | 100.0% | 100.0% | 98.2% | 2.8% | 2.0% |
| the whole over 0.5.0: 50 or more, its own: the interval lies above -2.0% | +0.97% | 100.0% | 100.0% | 99.4% | 69.9% | 3.4% | 2.0% |
| the whole over 0.5.0: 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -7.05% | 98.7% | 61.6% | 95.1% | 50.6% | 3.1% | 5.0% |
| the whole over 0.5.0: 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.86% | 100.0% | 100.0% | 100.0% | 99.9% | 2.1% | 5.0% |
| the whole over 0.5.0: 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +2.91% | 100.0% | 100.0% | 100.0% | 91.9% | 3.8% | 5.0% |
| the whole over 0.5.0: Iowa, new items: the interval lies above -15.0%, shown alone | -3.34% | 47.5% | 56.7% | 66.1% | 23.5% | 1.6% | 13.5% |

The luck of the rankers in the change, a standard deviation: X5 0.01% at the start, all items, X5 0.16% at the start, the new items, Iowa 0.18% at the start, all items, Iowa 2.54% at the start, the new items, the whole over 0.5.0: X5 0.01% at the start, all items, the whole over 0.5.0: X5 0.40% at the start, the new items, the whole over 0.5.0: Iowa 0.18% at the start, all items, the whole over 0.5.0: Iowa 4.82% at the start, the new items.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it | the whole over 0.5.0: 1 to 9, no drift | the whole over 0.5.0: 1 to 9, with it | the whole over 0.5.0: 10 to 49, no drift | the whole over 0.5.0: 10 to 49, with it | the whole over 0.5.0: 50 or more, no drift | the whole over 0.5.0: 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| worth nothing | 99.9% | 98.2% | 100.0% | 99.9% | 100.0% | 100.0% | 95.8% | 88.4% | 100.0% | 99.6% | 100.0% | 99.0% |
| 5% lost | 3.0% | 16.0% | 2.9% | 30.3% | 3.5% | 38.7% | 3.6% | 11.5% | 2.4% | 23.2% | 3.6% | 19.0% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 100.0% | 99.9% | 100.0% | 98.0% | 100.0% | 99.9% | 98.8% | 94.9% | 100.0% | 96.2% | 100.0% | 100.0% |
| half of that | 97.1% | 89.0% | 100.0% | 97.7% | 100.0% | 100.0% | 60.6% | 56.1% | 100.0% | 92.6% | 100.0% | 100.0% |
| 11% lost, 4.4 more in all for each | 99.7% | 94.4% | 100.0% | 99.7% | 100.0% | 99.8% | 91.0% | 84.9% | 100.0% | 99.3% | 100.0% | 96.9% |

## Step C, without the column, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.95% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.63% | 100.0% | 100.0% | 98.5% | 56.2% | 1.6% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +1.92% | 100.0% | 100.0% | 100.0% | 100.0% | 3.4% | 0.5% |
| X5, new items: the interval lies above -5.0% | -1.23% | 100.0% | 100.0% | 100.0% | 100.0% | 17.9% | more than 5.0% |
| Iowa, all: the interval lies above -2.0% | +0.62% | 100.0% | 99.9% | 99.8% | 72.9% | 3.4% | 2.0% |
| Iowa, new items: the interval lies above -15.0% | -2.43% | 98.6% | 99.4% | 99.8% | 82.2% | 8.6% | more than 15.0% |
| 1 to 9, others: the interval lies above +0.0% | +10.93% | 100.0% | 100.0% | 3.1% |  |  | any |
| 1 to 9, its own: the interval lies above +0.0% | +11.88% | 100.0% | 99.1% | 1.7% |  |  | any |
| 10 to 49, others: the interval lies above -2.0% | +5.35% | 100.0% | 100.0% | 100.0% | 100.0% | 2.6% | 2.0% |
| 10 to 49, its own: the interval lies above -2.0% | +2.98% | 100.0% | 100.0% | 100.0% | 94.6% | 2.7% | 2.0% |
| 50 or more, others: the interval lies above -2.0% | +0.53% | 100.0% | 100.0% | 100.0% | 100.0% | 3.1% | 2.0% |
| 50 or more, its own: the interval lies above -2.0% | +0.53% | 100.0% | 100.0% | 100.0% | 98.1% | 3.9% | 2.0% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.57% | 100.0% | 97.7% | 100.0% | 90.2% | 4.1% | 5.0% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.73% | 100.0% | 100.0% | 100.0% | 100.0% | 2.2% | 5.0% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.22% | 100.0% | 100.0% | 100.0% | 100.0% | 3.8% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5 0.01% at the start, all items, X5 0.23% at the start, the new items, Iowa 0.15% at the start, all items, Iowa 2.32% at the start, the new items.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 100.0% | 98.7% | 100.0% | 99.8% | 100.0% | 100.0% |
| 5% lost | 3.7% | 17.3% | 2.4% | 28.0% | 3.8% | 38.8% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 100.0% | 99.9% | 100.0% | 96.9% | 100.0% | 100.0% |
| half of that | 97.7% | 89.8% | 100.0% | 96.3% | 100.0% | 100.0% |
| 11% lost, 4.4 more in all for each | 99.7% | 95.2% | 100.0% | 99.5% | 100.0% | 99.8% |

## Step A, the column from 5 partners, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +4.13% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | +0.15% | 100.0% | 100.0% | 100.0% | 77.2% | 1.6% | 1.8% |
| X5, at their own moment: the interval lies above +0.0% | +3.44% | 100.0% | 100.0% | 0.4% |  |  | any |
| X5, with `own` "auto": the interval lies above -0.5% | -0.01% | 100.0% | 100.0% | 100.0% | 100.0% | 0.9% | 0.5% |
| the column alone with `own` "auto": X5, one order: the interval lies above -2.0% | -0.05% | 100.0% | 100.0% | 100.0% | 100.0% | 1.0% | 2.0% |
| the column alone with `own` "auto": X5, new items: the interval lies above -5.0% | +0.78% | 100.0% | 100.0% | 100.0% | 100.0% | 1.1% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5 0.13% at the start, the new items, X5 0.15% at their own moment, the new items, X5 0.01% at the start, all items, X5 0.47% at the start, the new items, the column alone with `own` "auto": X5 0.01% at the start, all items, the column alone with `own` "auto": X5 0.47% at the start, the new items.

## Step A, the column from 10 partners, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +5.71% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | +2.13% | 100.0% | 100.0% | 100.0% | 79.4% | 1.8% | 2.0% |
| X5, at their own moment: the interval lies above +0.0% | +4.97% | 100.0% | 100.0% | 1.4% |  |  | any |
| X5, with `own` "auto": the interval lies above -0.5% | +0.01% | 100.0% | 100.0% | 100.0% | 100.0% | 0.9% | 0.5% |
| the column alone with `own` "auto": X5, one order: the interval lies above -2.0% | +0.18% | 100.0% | 100.0% | 100.0% | 100.0% | 0.3% | 2.0% |
| the column alone with `own` "auto": X5, new items: the interval lies above -5.0% | +0.14% | 100.0% | 100.0% | 100.0% | 99.9% | 3.1% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5 0.14% at the start, the new items, X5 0.17% at their own moment, the new items, X5 0.01% at the start, all items, X5 0.56% at the start, the new items, the column alone with `own` "auto": X5 0.01% at the start, all items, the column alone with `own` "auto": X5 0.56% at the start, the new items.

## Step C, the column from 5 partners, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +2.69% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.17% | 100.0% | 100.0% | 99.4% | 60.6% | 2.8% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +2.68% | 100.0% | 100.0% | 100.0% | 99.9% | 3.1% | 0.5% |
| X5, new items: the interval lies above -5.0% | +0.37% | 100.0% | 100.0% | 100.0% | 100.0% | 21.2% | more than 5.0% |
| the whole over 0.5.0: X5, one order: the interval lies above -1.0% | +3.12% | 100.0% | 100.0% | 95.8% | 43.6% | 1.5% | 0.9% |
| the whole over 0.5.0: X5, several orders: the interval lies above -0.5% | +2.68% | 100.0% | 100.0% | 100.0% | 99.9% | 2.0% | 0.5% |
| the whole over 0.5.0: X5, new items: the interval lies above -5.0% | +1.15% | 100.0% | 100.0% | 100.0% | 98.8% | 4.1% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5 0.02% at the start, all items, X5 0.51% at the start, the new items, the whole over 0.5.0: X5 0.02% at the start, all items, the whole over 0.5.0: X5 0.62% at the start, the new items.

## Step C, the column from 10 partners, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +2.68% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.23% | 100.0% | 100.0% | 99.3% | 58.8% | 1.9% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +2.67% | 100.0% | 100.0% | 100.0% | 99.9% | 3.0% | 0.5% |
| X5, new items: the interval lies above -5.0% | +0.33% | 100.0% | 100.0% | 100.0% | 100.0% | 23.7% | more than 5.0% |
| the whole over 0.5.0: X5, one order: the interval lies above -1.0% | +3.42% | 100.0% | 100.0% | 97.2% | 44.4% | 1.5% | 0.9% |
| the whole over 0.5.0: X5, several orders: the interval lies above -0.5% | +2.67% | 100.0% | 100.0% | 100.0% | 99.9% | 2.5% | 0.5% |
| the whole over 0.5.0: X5, new items: the interval lies above -5.0% | +0.47% | 100.0% | 100.0% | 100.0% | 98.9% | 4.1% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5 0.02% at the start, all items, X5 0.57% at the start, the new items, the whole over 0.5.0: X5 0.02% at the start, all items, the whole over 0.5.0: X5 0.60% at the start, the new items.

## Step C, without the column, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +2.68% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.21% | 100.0% | 100.0% | 99.5% | 59.7% | 2.1% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +2.67% | 100.0% | 100.0% | 100.0% | 99.9% | 3.0% | 0.5% |
| X5, new items: the interval lies above -5.0% | +0.49% | 100.0% | 100.0% | 100.0% | 100.0% | 23.2% | more than 5.0% |

The luck of the rankers in the change, a standard deviation: X5 0.02% at the start, all items, X5 0.55% at the start, the new items.

## What was drawn from

X5: the remainders 0 to 4, as many customers as ten remainders would have. Iowa: nobody has read how many shops order there in 28 days. 1,500 requests are drawn of every period of `uci`, whose customers are mostly traders too. The categories: the change and the scatter of one of the six read, for 179,000 requests of Grocery_and_Gourmet_Food, 141,000 requests of Sports_and_Outdoors, 241,000 requests of Pet_Supplies, 375,000 requests of Health_and_Household. Small shops: those of `electronics` and `cosmetics` that the split takes, by `small_column.py ask`, whose general weights are the mean of the other full shops', as an unread shop would have them; of each set 150 with 1 to 9, 440 with 10 to 49, 38 with 50 or more.
