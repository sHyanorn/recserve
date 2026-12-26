# How often the rule of 0.6.0's registration is right

`candidate.py draws` at 68b7081c: 1,000 registrations drawn from orders that were read before. The right items of the change are scaled so that over all of these orders it is worth what the column says, and as many customers and shops are drawn, with replacement, as the registration would have. In a small shop its own customers are drawn anew too. A ranker that is taught anew moves the right items of a full shop and of a category, and the draws have that beside the scatter of the customers.

## Steps W and A

X5's customers are drawn from either period that was read; all else is the same. Step W's choice is wrong where it takes the width that finds fewer on the orders drawn from. Where the two are worth the same it takes 10 in 42 and 6 of 1,000 draws.

| X5 as it was | the changes | 5 partners pass A | 10 partners pass A | draws in which W takes 10 | in which it is wrong | A passes with what W takes | and where the new items of small shops change otherwise by 2% from set to set |
|---|---|---:|---:|---:|---:|---:|---:|
| in the last 28 days | as it was | 5.0% | 88.2% | 1,000 | 0 | 88.2% | 73.8% |
| in the last 28 days | half of that | 0.0% | 86.2% | 1,000 | 0 | 86.2% | 73.9% |
| in the 28 days before | as it was | 98.3% | 88.9% | 1,000 | 0 | 88.9% | 73.7% |
| in the 28 days before | half of that | 94.5% | 86.6% | 964 | 36 | 86.6% | 76.0% |

A change that harms nobody passes every line of A that asks for no loss, in the last 28 days: 54.8% with 5 partners, 53.3% with 10 partners. A is to ask for a gain, so that a change without one need not pass it.

## Step C

| beside the ranker | the change as it was on these orders passes every line | half of it does | a change that harms nobody passes every line that asks for no loss |
|---|---:|---:|---:|
| with the column from 5 partners | 99.7% | 97.9% | 98.6% |
| with the column from 10 partners | 99.8% | 96.0% | 98.4% |
| of 0.5.0 | 99.4% | 97.3% | 98.4% |

## Step A, the column from 5 partners, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +1.37% | 37.6% | 0.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | -1.87% | 5.6% | 73.5% | 99.8% | 67.5% | 2.8% | 2.0% |
| X5, at their own moment: the interval lies above +0.0% | +1.19% | 100.0% | 77.3% | 1.4% |  |  | any |
| Iowa, at the start: the interval lies above -5.0% | +0.86% | 99.4% | 97.6% | 95.4% | 45.2% | 3.1% | 5.0% |
| Amazon, the mean: the interval lies above +0.0% | +6.28% | 100.0% | 98.2% | 2.7% |  |  | any |
| Amazon, Grocery_and_Gourmet_Food: the interval lies above -4.0% | +6.28% | 100.0% | 99.5% | 86.2% | 33.2% | 2.1% | 3.6% |
| Amazon, Sports_and_Outdoors: the interval lies above -4.0% | +6.28% | 100.0% | 99.1% | 83.7% | 32.2% | 2.2% | 3.6% |
| Amazon, Pet_Supplies: the interval lies above -4.0% | +6.28% | 100.0% | 99.5% | 89.7% | 37.0% | 1.8% | 3.6% |
| Amazon, Health_and_Household: the interval lies above -4.0% | +6.28% | 99.8% | 99.8% | 89.9% | 38.2% | 3.2% | 4.0% |
| 1 to 9, at the start: the interval lies above -5.0% | -0.77% | 99.4% | 99.9% | 100.0% | 83.6% | 2.4% | 5.0% |
| 10 to 49, at the start: the interval lies above -3.0% | -0.74% | 100.0% | 100.0% | 100.0% | 100.0% | 3.0% | 3.0% |
| 50 or more, at the start: the interval lies above -3.0% | +1.66% | 100.0% | 100.0% | 100.0% | 81.3% | 3.1% | 3.0% |
| X5, with `own` "auto": the interval lies above -0.5% | -0.03% | 100.0% | 100.0% | 100.0% | 100.0% | 1.7% | 0.5% |
| Iowa, with `own` "auto": the interval lies above -2.0% | +0.04% | 100.0% | 100.0% | 100.0% | 100.0% | 2.5% | 2.0% |
| 1 to 9, with `own` "auto": the interval lies above -2.0% | -0.22% | 99.5% | 99.9% | 99.9% | 84.3% | 2.1% | 2.0% |
| 10 to 49, with `own` "auto": the interval lies above -2.0% | -0.24% | 100.0% | 100.0% | 100.0% | 100.0% | 2.5% | 2.0% |
| 50 or more, with `own` "auto": the interval lies above -2.0% | +0.42% | 100.0% | 100.0% | 100.0% | 99.2% | 2.5% | 2.0% |

The luck of the rankers in the change, a standard deviation: X5 0.21% at the start, X5 0.18% at their own moment, Iowa 0.97% at the start, Iowa 0.99% at their own moment, X5, all items with `own` "auto" 0.01% at the start, Iowa, all items with `own` "auto" 0.10% at the start.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 100.0% | 98.6% | 100.0% | 95.2% | 99.9% | 91.7% |
| 5% lost | 2.5% | 15.7% | 0.0% | 3.1% | 0.0% | 2.0% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 99.6% | 95.3% | 100.0% | 89.1% | 100.0% | 98.8% |
| half of that | 99.9% | 94.8% | 100.0% | 91.4% | 100.0% | 96.6% |
| 11% lost, 4.4 more in all for each | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

## Step A, the column from 10 partners, X5 as in the last 28 days

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +6.52% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | +1.73% | 100.0% | 100.0% | 100.0% | 74.9% | 1.5% | 2.0% |
| X5, at their own moment: the interval lies above +0.0% | +5.86% | 100.0% | 100.0% | 0.5% |  |  | any |
| Iowa, at the start: the interval lies above -5.0% | +0.44% | 98.2% | 97.4% | 96.4% | 46.8% | 2.9% | 5.0% |
| Amazon, the mean: the interval lies above +0.0% | +5.72% | 100.0% | 94.2% | 2.4% |  |  | any |
| Amazon, Grocery_and_Gourmet_Food: the interval lies above -4.0% | +5.72% | 99.8% | 98.9% | 85.5% | 32.5% | 2.1% | 3.6% |
| Amazon, Sports_and_Outdoors: the interval lies above -4.0% | +5.72% | 99.3% | 97.6% | 82.6% | 31.4% | 2.2% | 3.6% |
| Amazon, Pet_Supplies: the interval lies above -4.0% | +5.72% | 100.0% | 99.4% | 88.9% | 36.8% | 1.7% | 3.6% |
| Amazon, Health_and_Household: the interval lies above -4.0% | +5.72% | 99.8% | 99.3% | 89.5% | 37.9% | 3.2% | 4.0% |
| 1 to 9, at the start: the interval lies above -5.0% | -1.77% | 92.9% | 98.4% | 99.8% | 78.3% | 3.6% | 5.0% |
| 10 to 49, at the start: the interval lies above -3.0% | -0.00% | 100.0% | 100.0% | 100.0% | 100.0% | 1.9% | 3.0% |
| 50 or more, at the start: the interval lies above -3.0% | +1.88% | 100.0% | 100.0% | 99.9% | 79.2% | 3.5% | 3.0% |
| X5, with `own` "auto": the interval lies above -0.5% | -0.01% | 100.0% | 100.0% | 100.0% | 100.0% | 0.3% | 0.5% |
| Iowa, with `own` "auto": the interval lies above -2.0% | +0.05% | 100.0% | 100.0% | 100.0% | 100.0% | 2.6% | 2.0% |
| 1 to 9, with `own` "auto": the interval lies above -2.0% | -0.48% | 97.6% | 98.9% | 100.0% | 77.0% | 3.4% | 2.0% |
| 10 to 49, with `own` "auto": the interval lies above -2.0% | +0.26% | 100.0% | 100.0% | 100.0% | 100.0% | 2.3% | 2.0% |
| 50 or more, with `own` "auto": the interval lies above -2.0% | +0.27% | 100.0% | 100.0% | 100.0% | 99.8% | 2.7% | 2.0% |

The luck of the rankers in the change, a standard deviation: X5 0.12% at the start, X5 0.17% at their own moment, Iowa 0.98% at the start, Iowa 0.94% at their own moment, X5, all items with `own` "auto" 0.01% at the start, Iowa, all items with `own` "auto" 0.11% at the start.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 99.8% | 97.6% | 100.0% | 95.8% | 99.9% | 91.1% |
| 5% lost | 4.0% | 14.6% | 0.0% | 3.7% | 0.0% | 2.9% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 92.8% | 81.3% | 100.0% | 96.1% | 100.0% | 99.1% |
| half of that | 98.4% | 91.1% | 100.0% | 94.9% | 100.0% | 97.3% |
| 11% lost, 4.4 more in all for each | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

## Step A, the column from 5 partners, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +4.13% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | +0.15% | 100.0% | 100.0% | 100.0% | 77.2% | 1.6% | 1.8% |
| X5, at their own moment: the interval lies above +0.0% | +3.44% | 100.0% | 100.0% | 0.4% |  |  | any |
| X5, with `own` "auto": the interval lies above -0.5% | -0.01% | 100.0% | 100.0% | 100.0% | 100.0% | 0.9% | 0.5% |

The luck of the rankers in the change, a standard deviation: X5 0.13% at the start, X5 0.15% at their own moment, X5, all items with `own` "auto" 0.01% at the start.

## Step A, the column from 10 partners, X5 as in the 28 days before

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, at the start: the interval lies above +1.0% | +5.71% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -2.0% | +2.13% | 100.0% | 100.0% | 100.0% | 79.4% | 1.8% | 2.0% |
| X5, at their own moment: the interval lies above +0.0% | +4.97% | 100.0% | 100.0% | 1.4% |  |  | any |
| X5, with `own` "auto": the interval lies above -0.5% | +0.01% | 100.0% | 100.0% | 100.0% | 100.0% | 0.9% | 0.5% |

The luck of the rankers in the change, a standard deviation: X5 0.14% at the start, X5 0.17% at their own moment, X5, all items with `own` "auto" 0.01% at the start.

## Step C, the column from 5 partners

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.95% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.35% | 100.0% | 100.0% | 98.8% | 53.8% | 2.7% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +1.92% | 100.0% | 100.0% | 100.0% | 100.0% | 3.1% | 0.5% |
| X5, new items: the interval lies above -5.0% | -1.33% | 100.0% | 100.0% | 100.0% | 100.0% | 2.3% | 5.0% |
| Iowa, all: the interval lies above -2.0% | +0.60% | 100.0% | 100.0% | 99.9% | 74.7% | 4.1% | 2.0% |
| Iowa, new items: the interval lies above -15.0% | -1.91% | 99.7% | 99.9% | 99.9% | 85.3% | 2.9% | 15.0% |
| 1 to 9, others: the interval lies above +0.0% | +11.27% | 100.0% | 100.0% | 2.3% |  |  | any |
| 1 to 9, its own: the interval lies above +0.0% | +12.20% | 100.0% | 99.1% | 1.9% |  |  | any |
| 10 to 49, others: the interval lies above -2.0% | +5.70% | 100.0% | 100.0% | 100.0% | 100.0% | 2.3% | 2.0% |
| 10 to 49, its own: the interval lies above -2.0% | +2.79% | 100.0% | 100.0% | 100.0% | 98.5% | 1.9% | 2.0% |
| 50 or more, others: the interval lies above -2.0% | +0.48% | 100.0% | 100.0% | 100.0% | 100.0% | 1.5% | 2.0% |
| 50 or more, its own: the interval lies above -2.0% | +0.51% | 100.0% | 100.0% | 100.0% | 99.0% | 3.7% | 2.0% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.41% | 100.0% | 98.8% | 100.0% | 89.0% | 3.9% | 5.0% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -2.85% | 100.0% | 100.0% | 100.0% | 100.0% | 2.8% | 5.0% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.06% | 100.0% | 100.0% | 100.0% | 100.0% | 2.7% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5, all items with `own` "auto" 0.01% at the start, Iowa, all items with `own` "auto" 0.18% at the start.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 100.0% | 97.6% | 100.0% | 99.9% | 100.0% | 100.0% |
| 5% lost | 3.9% | 19.2% | 3.4% | 30.1% | 3.5% | 39.8% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 100.0% | 100.0% | 100.0% | 98.8% | 100.0% | 100.0% |
| half of that | 98.9% | 91.1% | 100.0% | 98.2% | 100.0% | 99.7% |
| 11% lost, 4.4 more in all for each | 100.0% | 95.9% | 100.0% | 99.7% | 100.0% | 99.8% |

## Step C, the column from 10 partners

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.94% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.52% | 100.0% | 100.0% | 98.6% | 55.7% | 2.1% | 0.9% |
| X5, several orders: the interval lies above -0.5% | +1.91% | 100.0% | 100.0% | 100.0% | 100.0% | 3.0% | 0.5% |
| X5, new items: the interval lies above -5.0% | -1.19% | 100.0% | 100.0% | 100.0% | 100.0% | 2.6% | 5.0% |
| Iowa, all: the interval lies above -2.0% | +0.61% | 100.0% | 100.0% | 99.8% | 74.4% | 4.0% | 2.0% |
| Iowa, new items: the interval lies above -15.0% | -0.80% | 99.8% | 99.8% | 99.9% | 86.3% | 2.7% | 15.0% |
| 1 to 9, others: the interval lies above +0.0% | +11.15% | 100.0% | 100.0% | 2.3% |  |  | any |
| 1 to 9, its own: the interval lies above +0.0% | +11.73% | 100.0% | 98.5% | 2.0% |  |  | any |
| 10 to 49, others: the interval lies above -2.0% | +5.20% | 100.0% | 100.0% | 100.0% | 99.9% | 1.9% | 2.0% |
| 10 to 49, its own: the interval lies above -2.0% | +2.91% | 100.0% | 100.0% | 100.0% | 99.0% | 2.1% | 2.0% |
| 50 or more, others: the interval lies above -2.0% | +0.50% | 100.0% | 100.0% | 100.0% | 100.0% | 1.6% | 2.0% |
| 50 or more, its own: the interval lies above -2.0% | +0.56% | 100.0% | 100.0% | 100.0% | 99.1% | 3.2% | 2.0% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.86% | 100.0% | 97.1% | 100.0% | 82.7% | 4.2% | 5.0% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.21% | 100.0% | 100.0% | 100.0% | 100.0% | 2.4% | 5.0% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.19% | 100.0% | 100.0% | 100.0% | 100.0% | 4.3% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5, all items with `own` "auto" 0.01% at the start, Iowa, all items with `own` "auto" 0.18% at the start.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 99.9% | 96.4% | 100.0% | 100.0% | 100.0% | 99.8% |
| 5% lost | 4.2% | 18.8% | 2.5% | 31.2% | 5.0% | 39.1% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 100.0% | 100.0% | 100.0% | 97.4% | 100.0% | 100.0% |
| half of that | 97.5% | 87.8% | 100.0% | 97.6% | 100.0% | 99.9% |
| 11% lost, 4.4 more in all for each | 99.6% | 95.3% | 100.0% | 99.7% | 100.0% | 99.9% |

## Step C, without the column

| line | the change on the orders read | as it was | half of that | worth nothing | 50% of the size lost | 100% of the size lost | a loss that it catches in 95% of the draws |
|---|---:|---:|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.95% | 100.0% | 100.0% | 0.0% |  |  | any |
| X5, one order: the interval lies above -1.0% | +3.63% | 100.0% | 100.0% | 98.5% | 56.2% | 1.6% | 1.0% |
| X5, several orders: the interval lies above -0.5% | +1.92% | 100.0% | 100.0% | 100.0% | 100.0% | 3.4% | 0.5% |
| X5, new items: the interval lies above -5.0% | -1.23% | 100.0% | 100.0% | 100.0% | 100.0% | 3.5% | 5.0% |
| Iowa, all: the interval lies above -2.0% | +0.62% | 100.0% | 100.0% | 99.9% | 75.9% | 3.8% | 2.0% |
| Iowa, new items: the interval lies above -15.0% | -2.43% | 99.4% | 99.8% | 100.0% | 86.9% | 3.2% | 15.0% |
| 1 to 9, others: the interval lies above +0.0% | +10.93% | 100.0% | 100.0% | 2.4% |  |  | any |
| 1 to 9, its own: the interval lies above +0.0% | +11.88% | 100.0% | 98.6% | 2.2% |  |  | any |
| 10 to 49, others: the interval lies above -2.0% | +5.35% | 100.0% | 100.0% | 100.0% | 100.0% | 2.4% | 2.0% |
| 10 to 49, its own: the interval lies above -2.0% | +2.98% | 100.0% | 100.0% | 100.0% | 94.7% | 2.6% | 2.0% |
| 50 or more, others: the interval lies above -2.0% | +0.53% | 100.0% | 100.0% | 100.0% | 100.0% | 1.9% | 2.0% |
| 50 or more, its own: the interval lies above -2.0% | +0.53% | 100.0% | 100.0% | 100.0% | 98.8% | 3.3% | 2.0% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.57% | 100.0% | 98.7% | 100.0% | 90.5% | 4.1% | 5.0% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.73% | 100.0% | 100.0% | 100.0% | 100.0% | 2.3% | 5.0% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.22% | 100.0% | 100.0% | 100.0% | 100.0% | 2.2% | 5.0% |

The luck of the rankers in the change, a standard deviation: X5, all items with `own` "auto" 0.01% at the start, Iowa, all items with `own` "auto" 0.15% at the start.

The new items of small shops where the change differs by a standard deviation of 2% from one set to the next, beside the same without it:

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 100.0% | 97.8% | 100.0% | 99.9% | 100.0% | 99.9% |
| 5% lost | 4.1% | 20.2% | 2.4% | 30.1% | 2.2% | 40.0% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 100.0% | 100.0% | 100.0% | 96.2% | 100.0% | 100.0% |
| half of that | 98.8% | 89.8% | 100.0% | 96.5% | 100.0% | 99.8% |
| 11% lost, 4.4 more in all for each | 100.0% | 97.1% | 100.0% | 99.5% | 100.0% | 99.9% |

## What was drawn from

X5: the remainders 0 to 4, as many customers as ten remainders would have; for step C the last 28 days. Iowa: nobody has read how many shops order there in 28 days. 1,500 requests are drawn of every period of `uci`, whose customers are mostly traders too. The categories: the change and the scatter of one of the six read, for 179,000 requests of Grocery_and_Gourmet_Food, 141,000 requests of Sports_and_Outdoors, 241,000 requests of Pet_Supplies, 375,000 requests of Health_and_Household. Small shops: those of `electronics` and `cosmetics` that the split takes, by `small_column.py ask`, whose general weights are the mean of the other full shops', as an unread shop would have them; of each set 150 with 1 to 9, 440 with 10 to 49, 38 with 50 or more.
