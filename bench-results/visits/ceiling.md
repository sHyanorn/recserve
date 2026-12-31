# What a visitor without an order looks at before the first one

`visits.py ceiling` at 55466dce. Counted are the orders of the period that chooses, the 28 days before the last 28 of the file, at `otto` the week before the last. The last period is not read. An order is all that a visitor buys on one UTC day, and the first one is the first in the file: a customer from before the file begins counts as new here, so the shares of first orders are too high. A visit ends after 30 minutes without an event. Of `marketplace`, `megamarket` and `otto` one visitor in eight is taken, with all that they did.

## How many orders are first orders

| set | period | days of the file before it | orders | first orders | products in first orders, of all bought |
|---|---:|---:|---:|---:|---:|
| cosmetics | 2020-01-05 to 2020-02-01 | 96 | 30,196 | 64.1% | 58.6% |
| events | 2021-01-04 to 2021-01-31 | 101 | 4,859 | 90.1% | 89.9% |
| retailrocket | 2015-07-25 to 2015-08-21 | 82 | 2,618 | 88.5% | 70.1% |
| marketplace | 2020-03-06 to 2020-04-02 | 156 | 74,402 | 37.2% | 34.7% |
| megamarket | 2023-03-20 to 2023-04-16 | 63 | 233,880 | 22.1% | 17.0% |
| otto | 2022-08-22 to 2022-08-28 | 21 | 68,955 | 56.3% | 57.5% |

## What was looked at in the visit before the first order

Products viewed or put into the basket in the visit of the first order, up to its first purchase, each once. The bought ones are among them.

| set | visitors | products bought | looked at, median | none | 1 | 2 to 4 | 5 or more |
|---|---:|---:|---:|---:|---:|---:|---:|
| cosmetics | 19,364 | 7.46 | 5 | 9.6% | 12.3% | 23.2% | 54.9% |
| events | 4,380 | 1.12 | 1 | 4.0% | 67.6% | 23.7% | 4.7% |
| retailrocket | 2,318 | 1.33 | 1 | 6.6% | 61.0% | 24.8% | 7.6% |
| marketplace | 27,683 | 1.16 | 2 | 0.2% | 46.7% | 34.9% | 18.2% |
| megamarket | 51,673 | 2.90 | 0 | 92.1% | 2.4% | 2.7% | 2.8% |
| otto | 38,805 | 2.13 | 3 | 8.1% | 20.6% | 32.7% | 38.6% |

## What of it could still be found

Of the products in first orders, those looked at in the same visit before, those looked at in an earlier visit alone, and those never. A page is a product's page opened for the first time in a visit, in the seven days before the first order. The last column is the ceiling: the share of these pages, the mean over the visitors who opened one, at which a product of the order had not been looked at yet.

| set | looked at in the visit | in an earlier visit alone | never | visitors who opened a page | pages with a product to find |
|---|---:|---:|---:|---:|---:|
| cosmetics | 60.9% | 32.2% | 6.9% | 90.5% | 73.1% |
| events | 90.7% | 2.2% | 7.1% | 97.5% | 17.9% |
| retailrocket | 84.2% | 8.4% | 7.4% | 93.1% | 22.8% |
| marketplace | 87.6% | 1.7% | 10.7% | 99.7% | 40.7% |
| megamarket | 6.2% | 1.8% | 91.9% | 9.0% | 57.7% |
| otto | 76.2% | 15.2% | 8.5% | 98.8% | 56.6% |

## Who knows the products to find

Of the products to find at these pages, up to five pages of a visitor: those that anybody had bought before the period, which is all that a build from orders can show, those that anybody had looked at, and those of a category that the visit had looked at. `otto` names no categories.

| set | bought before by anybody | looked at before by anybody | of a category looked at |
|---|---:|---:|---:|
| cosmetics | 98.4% | 99.5% | 22.3% |
| events | 77.0% | 96.0% | 75.3% |
| retailrocket | 41.0% | 94.0% | 23.4% |
| marketplace | 87.7% | 98.1% | 60.3% |
| megamarket | 81.5% | 89.1% | 17.1% |
| otto | 69.9% | 95.2% | 0.0% |
