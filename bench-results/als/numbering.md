# The settings that `uci`'s builds keep with its items numbered otherwise

`als_shops.py numbering` at 28a5dc1: the same orders, the 16 bundles built every 28 days, ALS's seed 1, and the items under other IDs. An ID says from which numbers ALS starts and orders equals. Right items of ten in the 28 days after each build, with setting 1: 64, 0.05, 1, `BASELINE_ALS`, and as the builds chose between it and 3: 64, 0.01, 40, with the 95% interval of the change over 10,000 draws of the customers.

| | builds that kept 3: 64, 0.01, 40 | right with `BASELINE_ALS` | right as built | change |
|---|---:|---:|---:|---:|
| other IDs, draw 2 | 2 of 16 | 10,872 | 10,865 | -0.06% (-0.51% to +0.36%) |
| other IDs, draw 3 | 2 of 16 | 10,860 | 10,841 | -0.17% (-0.65% to +0.29%) |
| other IDs, draw 4 | 2 of 16 | 10,903 | 10,892 | -0.10% (-0.62% to +0.42%) |
| all | 6 of 48 | 32,635 | 32,598 | -0.11% (-0.41% to +0.18%) |
