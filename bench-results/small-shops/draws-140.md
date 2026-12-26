# How often the rule of 0.6.0's registration is right

`candidate.py draws` at 32dd4c04: 1,000 registrations drawn from orders that were read before. The right items of the change are scaled so that over all of these orders it is worth what the column says over 0.5.0, and as many customers and shops are drawn, with replacement, as the registration would have. In a small shop its own customers are drawn anew too. The scatter from customer to customer and from shop to shop stays what it was, and the lines on one group of shops judge the same ones.

- A change that harms nobody, worth nothing in each line that asks for no loss, passes all 12 of these together in **96.6%** of the draws
- The change as it was on these orders passes all 15 lines together in **75.6%**
- A change that loses its size in one line is caught there in **95.8%** or more

## Line by line: how often it holds

With as many shops of each set as the registration should have at the least: 150 with 1 to 9, 140 with 10 to 49, 38 with 50 or more. For a line that asks for a gain, worth nothing means that a change without effect gets through it by chance.

| line | the change on the orders read | as it was | worth nothing | half the size lost | the size lost |
|---|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.95% | 100.0% | 0.0% |  |  |
| X5, one order: the interval lies above -1.0% | +3.63% | 100.0% | 98.5% | 55.4% | 1.6% |
| X5, several orders: the interval lies above -0.5% | +1.92% | 100.0% | 100.0% | 100.0% | 2.3% |
| X5, new items: the interval lies above -5.0% | -1.23% | 100.0% | 100.0% | 100.0% | 3.5% |
| Iowa, all: the interval lies above -2.0% | +0.62% | 100.0% | 100.0% | 76.3% | 3.0% |
| Iowa, new items: the interval lies above -15.0% | -2.53% | 99.6% | 100.0% | 89.4% | 3.8% |
| 1 to 9, others: the interval lies above +0.0% | +10.93% | 100.0% | 2.5% |  |  |
| 1 to 9, its own: the interval lies above +0.0% | +11.98% | 100.0% | 3.2% |  |  |
| 10 to 49, others: the interval lies above -2.0% | +5.35% | 100.0% | 100.0% | 85.6% | 1.8% |
| 10 to 49, its own: the interval lies above -2.0% | +2.95% | 100.0% | 98.5% | 55.9% | 3.3% |
| 50 or more, others: the interval lies above -2.0% | +0.53% | 100.0% | 100.0% | 100.0% | 2.4% |
| 50 or more, its own: the interval lies above -2.0% | +0.53% | 100.0% | 100.0% | 98.6% | 3.2% |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -4.97% | 99.8% | 99.7% | 71.2% | 2.6% |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -5.07% | 76.1% | 99.9% | 75.2% | 2.8% |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | +0.28% | 100.0% | 100.0% | 100.0% | 4.2% |

## If a change of the new items differs from period to period

The lines on the new items of small shops, where the change is as the row says over many periods and sets and differs by a standard deviation of 2% from one set to the next, beside the same without it. The last row is what the general weights did on read orders over the share alone where 1 to 9 bought again (D248).

| the change of the new items | 1 to 9, no drift | 1 to 9, with it | 10 to 49, no drift | 10 to 49, with it | 50 or more, no drift | 50 or more, with it |
|---|---:|---:|---:|---:|---:|---:|
| worth nothing | 100.0% | 92.1% | 99.9% | 95.6% | 100.0% | 100.0% |
| 5% lost | 3.7% | 16.7% | 4.3% | 15.4% | 3.4% | 34.5% |
| 10% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 15% lost | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| as it was | 99.7% | 89.8% | 77.5% | 61.6% | 100.0% | 99.9% |
| 11% lost, 4.4 more in all for each | 99.3% | 88.3% | 99.3% | 90.5% | 100.0% | 99.5% |

## How many small shops

Of each set and group so many that every line on the group lets the change pass in 99% of the draws: one that asks for a gain the change as it was, one that asks for no loss a change worth nothing, and one on the new items both. A loss of the size is caught by any number, since the whole interval has to lie above it; fewer shops refuse more changes that do no harm. **1 to 9: 125**; **10 to 49: 450**; **50 or more: 20**.

| shops of a set in each group | a harmless change passes every line | 1 to 9, others: as it was | 1 to 9, its own: as it was | 10 to 49, others: worth nothing | 10 to 49, its own: worth nothing | 50 or more, others: worth nothing | 50 or more, its own: worth nothing | 1 to 9, new items: worth nothing | 1 to 9, new items: as it was | 10 to 49, new items: worth nothing | 10 to 49, new items: as it was | 50 or more, new items: worth nothing | 50 or more, new items: as it was |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.9% | 100.0% | 73.1% | 34.9% | 25.7% | 100.0% | 97.9% | 33.8% | 33.0% | 39.7% | 20.4% | 100.0% | 100.0% |
| 20 | 5.9% | 100.0% | 92.8% | 62.9% | 37.4% | 100.0% | 99.8% | 46.9% | 47.6% | 52.9% | 22.9% | 100.0% | 100.0% |
| 38 | 29.5% | 100.0% | 98.7% | 90.5% | 58.5% | 100.0% | 100.0% | 71.2% | 67.8% | 76.0% | 32.3% | 100.0% | 100.0% |
| 60 | 62.8% | 100.0% | 99.9% | 98.6% | 79.7% | 100.0% | 100.0% | 87.7% | 84.9% | 90.7% | 45.3% | 100.0% | 100.0% |
| 80 | 80.9% | 100.0% | 100.0% | 99.8% | 89.6% | 100.0% | 100.0% | 94.4% | 92.0% | 96.5% | 57.3% | 100.0% | 100.0% |
| 100 | 88.8% | 100.0% | 100.0% | 99.8% | 92.6% | 100.0% | 100.0% | 98.1% | 96.5% | 98.8% | 66.4% | 100.0% | 100.0% |
| 125 | 94.7% | 100.0% | 100.0% | 100.0% | 97.0% | 100.0% | 100.0% | 99.3% | 99.1% | 99.9% | 73.6% | 100.0% | 100.0% |
| 140 | 96.5% | 100.0% | 100.0% | 100.0% | 98.5% | 100.0% | 100.0% | 99.6% | 99.3% | 99.9% | 76.1% | 100.0% | 100.0% |
| 150 | 96.9% | 100.0% | 100.0% | 100.0% | 98.7% | 100.0% | 100.0% | 99.7% | 99.8% | 100.0% | 79.1% | 100.0% | 100.0% |
| 200 | 98.4% | 100.0% | 100.0% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 99.9% | 100.0% | 88.4% | 100.0% | 100.0% |
| 300 | 98.4% | 100.0% | 100.0% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 97.0% | 100.0% | 100.0% |
| 450 | 98.5% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 99.7% | 100.0% | 100.0% |

## What was drawn from

X5: the last 28 days of the remainders 0 to 4, 94,645 requests, of which 189,290 are drawn, as many as ten remainders would have. Iowa: nobody has read how many shops order there in 28 days. 1,500 requests are drawn of the 12,958 in every period of `uci`, whose customers are mostly traders too.

| small shops of | who bought an own item again | asked | read, and taken by the split | requests of a shop | the change of all right items | of the new ones | of the new ones by period, others and own alike |
|---|---|---|---:|---:|---:|---:|---|
| electronics | 1 to 9 | others | 60 | 1,000 | +16.3% | -4.8% | -8.0%, -3.9%, -1.4%, -5.7%, -1.8%, -3.6% |
| electronics | 1 to 9 | its own | 60 | 43 | +18.8% | -3.2% |  |
| cosmetics | 1 to 9 | others | 39 | 1,000 | +5.6% | -2.4% | -8.7%, -2.3% |
| cosmetics | 1 to 9 | its own | 39 | 43 | +5.1% | -8.5% |  |
| electronics | 10 to 49 | others | 7 | 1,000 | +7.7% | -1.8% | -2.2%, +0.0%, -2.0%, -1.5% |
| electronics | 10 to 49 | its own | 7 | 88 | +2.1% | -1.2% |  |
| cosmetics | 10 to 49 | others | 99 | 1,000 | +3.0% | -1.9% | -6.5%, -5.7% |
| cosmetics | 10 to 49 | its own | 99 | 88 | +3.8% | -11.3% |  |
| electronics | 50 or more | others | 39 | 1,000 | +0.0% | -0.2% | -0.0%, +0.3%, +0.1%, +0.0% |
| electronics | 50 or more | its own | 39 | 354 | -0.1% | +0.4% |  |
| cosmetics | 50 or more | others | 55 | 1,000 | +1.0% | +0.5% | +0.2%, +0.5% |
| cosmetics | 50 or more | its own | 55 | 354 | +1.2% | +0.2% |  |

They stand for the two sets of the registration. Of a shop's own customers 43 (1 to 9) and 88 (10 to 49) and 354 (50 or more) are drawn, as many as came back in 28 days to the smaller of the shops that are to be cut ([shape.md](shape.md)). The general weights are here the mean of the other full shops, as an unread shop would have them.

Of all small shops that were read, how many the split takes, by how many of their customers taught by an own item bought again: 0: 2 of 27, 1 to 9: 99 of 275, 10 to 49: 116 of 121, 50 or more: 266 of 266.
