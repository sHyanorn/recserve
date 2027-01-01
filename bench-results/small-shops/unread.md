# The weights of small shops, at shops that nobody had read

`room.py weights` at d5b4e27f, by the line of docs/DECISIONS.md, D476: the released 0.7.0 at the small shops of the check, with the same candidates and two sets of weights. Right items are those of ten, and a change has its 95% interval over 10,000 draws of the customers.

**By the line the weights stay.**

727 bundles of 95 shops, 2,042 requests of 1,758 customers. 0.7.0 reads something of the history of 447 of them, 21.9%.

| The weights of 0.7.0's ranker | Right items | Change |
|---|---:|---|
| the shop's own, as in 0.6.1 | 354 | |
| those of small shops | 355 | +0.3% (-2.7% to +3.3%) |

All lists are the same by both at 55 of the shops.

## The simple method under the same rule

| List | Right items | Over 0.7.0 |
|---|---:|---|
| 0.7.0, with the weights of small shops | 355 | |
| half-life 30, 14 days, power 0.5, of the whole history | 407 | +14.6% (+7.4% to +22.3%) |
| half-life 30, 14 days, power 0.5, of what seven customers bought | 380 | +7.0% (+0.9% to +13.5%) |

## The 25 right items between 0.7.0 and the simple method under the same rule, taken apart afterwards

This judges nothing. It was counted after the tables above, of the same lists, by a few lines that are not committed.

| Requests | | 0.7.0 | The simple method | Over 0.7.0 |
|---|---:|---:|---:|---|
| 0.7.0 reads something of the history | 447 | 149 | 146 | -2.0% (-9.7% to +5.9%) |
| it reads nothing | 1,595 | 206 | 234 | +13.6% (+4.8% to +23.3%) |
| it reads nothing, and the simple method's best sellers too are those of five customers, then the whole export's | 1,595 | 206 | 206 | +0.0% (+0.0% to +0.0%) |
