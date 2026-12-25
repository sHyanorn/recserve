# How often the rule of 0.6.0's registration is right

`candidate.py draws` at 91f5bd50: 1,000 registrations drawn from orders that were read before. The right items of `own` "auto" with the change are scaled so that over all of these orders the change is worth what the column says, and as many customers and shops are drawn, with replacement, as the registration would have. The scatter from customer to customer and from shop to shop stays what it was.

- A change that harms nobody, worth nothing in each line that asks for no loss, passes all 9 of these together in **41.3%** of the draws
- The change as it was on these orders passes all 12 lines together in **20.3%**
- A change that loses its size in one line is caught there in **96.2%** or more

## Line by line: how often it holds

| line | the change on the orders read | as it was | worth nothing | half the size lost | the size lost |
|---|---:|---:|---:|---:|---:|
| X5, all: the interval lies above +0.5% | +1.95% | 100.0% | 0.0% |  |  |
| X5, one order: the interval lies above -1.0% | +3.63% | 100.0% | 98.5% | 55.1% | 1.6% |
| X5, several orders: the interval lies above -0.5% | +1.92% | 100.0% | 100.0% | 100.0% | 2.3% |
| Iowa, all: the interval lies above -1.0% | +0.62% | 98.7% | 75.5% | 26.5% | 3.0% |
| X5, new items: the interval lies above -5.0% | -1.23% | 100.0% | 100.0% | 100.0% | 3.2% |
| Iowa, new items: the interval lies above -5.0% | -2.53% | 20.5% | 54.3% | 21.2% | 3.8% |
| 1 to 9, others: the interval lies above +0.0% | +12.17% | 100.0% | 2.9% |  |  |
| 1 to 9, its own: the interval lies above +0.0% | +13.55% | 100.0% | 3.2% |  |  |
| 10 to 49, others: the interval lies above -3.0% | +5.88% | 100.0% | 100.0% | 96.1% | 2.6% |
| 10 to 49, its own: the interval lies above -3.0% | +4.87% | 100.0% | 100.0% | 98.5% | 2.2% |
| 1 to 9, new items: the interval lies above -5.0%, or 2 right items more in all for each one lost | -6.56% | 100.0% | 99.6% | 68.5% | 2.4% |
| 10 to 49, new items: the interval lies above -5.0%, or 2 right items more in all for each one lost | -5.56% | 99.9% | 100.0% | 75.0% | 2.8% |

For a line that asks for a gain, worth nothing means that a change without effect gets through it by chance.

## How many small shops

Of each set and group so many that every line on the group lets the change pass in 99% of the draws: one that asks for a gain the change as it was, one that asks for no loss a change worth nothing, and one on the new items both. A loss of the size is caught by any number, since the whole interval has to lie above it; fewer shops refuse more changes that do no harm. **1 to 9: 125**; **10 to 49: 125**.

| shops of a set | 1 to 9, others: as it was | 1 to 9, its own: as it was | 10 to 49, others: nothing | 10 to 49, its own: nothing | 1 to 9, new items: nothing | 1 to 9, new items: as it was | 10 to 49, new items: nothing | 10 to 49, new items: as it was |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 100.0% | 90.9% | 53.6% | 70.4% | 35.1% | 50.2% | 38.6% | 38.3% |
| 20 | 100.0% | 99.1% | 86.0% | 95.4% | 50.2% | 69.2% | 56.5% | 50.9% |
| 30 | 100.0% | 100.0% | 97.2% | 99.0% | 63.6% | 80.0% | 71.9% | 67.0% |
| 40 | 100.0% | 100.0% | 99.1% | 100.0% | 75.7% | 91.3% | 83.1% | 78.7% |
| 60 | 100.0% | 100.0% | 100.0% | 100.0% | 89.8% | 97.7% | 92.3% | 89.7% |
| 80 | 100.0% | 100.0% | 100.0% | 100.0% | 95.3% | 99.6% | 97.9% | 96.3% |
| 100 | 100.0% | 100.0% | 100.0% | 100.0% | 98.5% | 99.7% | 99.0% | 98.6% |
| 125 | 100.0% | 100.0% | 100.0% | 100.0% | 99.6% | 100.0% | 100.0% | 99.9% |
| 150 | 100.0% | 100.0% | 100.0% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% |
| 200 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |

## What was drawn from

X5: the last 28 days of the remainders 0 to 4, 94,645 requests, of which 189,290 are drawn, as many as ten remainders would have. Iowa: nobody has read how many shops order there in 28 days. 1,500 requests are drawn of the 12,958 in every period of `uci`, whose customers are mostly traders too.

| small shops of | who bought an own item again | asked | read, and taken by the split | requests of a shop | the change |
|---|---|---|---:|---:|---:|
| electronics | 1 to 9 | others | 60 | 1,000 | +16.9% |
| cosmetics | 1 to 9 | others | 39 | 1,000 | +7.4% |
| electronics | 1 to 9 | its own | 60 | 42 | +18.2% |
| cosmetics | 1 to 9 | its own | 39 | 43 | +8.9% |
| electronics | 10 to 49 | others | 6 | 1,000 | +8.1% |
| cosmetics | 10 to 49 | others | 94 | 1,000 | +3.7% |
| electronics | 10 to 49 | its own | 6 | 88 | +5.2% |
| cosmetics | 10 to 49 | its own | 94 | 83 | +4.6% |

They stand for the two sets of the registration. Of a shop's own customers 43 (1 to 9) and 88 (10 to 49) at most are kept, as many as came back in 28 days to the smaller of the shops that are to be cut ([shape.md](shape.md)). The general weights are here the mean of the other full shops, as an unread shop would have them.

Of all small shops that were read, how many the split takes, by how many of their customers taught by an own item bought again: 0: 2 of 27, 1 to 9: 99 of 275, 10 to 49: 110 of 115, 50 or more: 36 of 36.
