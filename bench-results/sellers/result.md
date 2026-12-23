# Best sellers by events and by customers

95% intervals over 10000 resamples of the customers, seed 42.

## A customer without a history, Online Retail II

3624 customers of 86 weeks.

| best sellers by | right items among the ten | p@10 | less by events | 95% |
|---|---:|---:|---:|---|
| events | 3257 | 0.08987 | | |
| customers | 3272 | 0.09029 | 0.00041 | -0.00055 to 0.00138 |

- places of ten in which the lists differ at a week's start: 0.7
- places whose item would not be there without its most active customer: 148 by events and 78 by customers, of 860

## A customer without a history, RetailRocket

993046 customers of 14 weeks.

| best sellers by | right items among the ten | p@10 | less by events | 95% |
|---|---:|---:|---:|---|
| events | 12127 | 0.00122 | | |
| customers | 12832 | 0.00129 | 0.00007 | 0.00006 to 0.00008 |

- places of ten in which the lists differ at a week's start: 2.5
- places whose item would not be there without its most active customer: 24 by events and 2 by customers, of 140

## A returning customer, Online Retail II, bundles without a stream window

4009 customer weeks of 1982 customers in 15 weeks.

| popular.npy by | p@10 | 95% | less by events | 95% |
|---|---|---|---|---|
| events | 0.0578 | 0.0545 to 0.0612 | | |
| customers | 0.0582 | 0.0549 to 0.0616 | 0.0004 | -0.0002 to 0.0009 |
