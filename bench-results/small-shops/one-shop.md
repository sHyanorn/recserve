# Whether `marketplace` is a shop that was read

`shape.py shared` at 0ff15c67. All three are of one vendor, [REES46](https://rees46.com). `marketplace`, which is [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store), before its first judged day, the other two before their validation cuts. IDs are compared as they are written.

| shop | from, to | customers | items | digits of a customer's ID | of an item's | its customers that `marketplace` has | its items that `marketplace` has | moments at which one customer buys in both | purchases that are in both | of its moments, those at which `marketplace` sells | the same moments moved by one week back, one on and two on |
|---|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|
| marketplace | 2019-10-01 to 2020-01-31 | 1,260,642 | 103,751 | 9 to 9 | 7 to 9 | | | | | | |
| cosmetics | 2019-10-01 to 2020-01-03 | 73,324 | 36,434 | 7 to 9 | 4 to 7 | 0 | 164 | 0 | 0 | 30.8% | 30.0% to 31.6% |
| electronics | 2020-01-05 to 2020-09-25 | 154,170 | 18,000 | 19 to 19 | 19 to 19 | 0 | 0 | 0 | 0 | 40.5% | 40.3% to 41.1% |

## With clocks that differ

The same moments moved by -14 to 14 hours, half an hour at a time, each beside the same shift moved by one week back, one on and two on besides. Two files of one shop would meet at one shift in nearly all of their moments, far above the same shift in other weeks. A shift that stands above all three weeks by no more than these differ from one another says nothing: of 57 shifts about one in four does so by chance.

| shop | the share at which `marketplace` sells, over the shifts | highest at, hours | most above the highest of the three weeks | at, hours | shifts above all three weeks | the most that the three weeks differ at one shift |
|---|---|---:|---:|---:|---:|---:|
| cosmetics | 20.7% to 33.3% | -2.5 | +0.1% | +13.5 | 1 of 57 | 1.6% |
| electronics | 10.8% to 40.9% | +0.5 | +0.9% | +2.5 | 7 of 57 | 2.8% |
