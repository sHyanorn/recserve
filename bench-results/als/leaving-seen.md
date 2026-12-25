# What the builds of D164 saw when they chose

`leaving.py seen` at aae5fd8: bundles of D164's run that tried two settings of ALS, made again or replayed by `leaving.py read`, whose first draw is the build; 7 are both, and the same customer by customer. Those of the categories that are missing were not made again. A build shows each customer of its newest orders ten items by either setting, from rankers that learned from other customers, and D164's kept the setting with more right ones. The lead is how many more the other setting, 64, 0.01, 40, shows them, also as a share of the default's, and its standard error the root of the sum of the squares of the customers' leads. Every build keeps the setting that it kept in D164, X5's and Ta-Feng's have the same `model_version`, and the last two columns are that run's, of its bundle against the default's.

| data | bundle | seed | customers who choose | requests that teach | right with the default | with the other | lead | | standard error | lead in standard errors | kept | right items in the 28 days, without `own` | with `"auto"` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| Cell_Phones_and_Accessories | 0 | 1 | 17,182 | 5,000 | 716 | 746 | +30 | +4.2% | 16.4 | **+1.8** | the other | +18.4% |  |
| Cell_Phones_and_Accessories | 1 | 2 | 17,147 | 5,000 | 717 | 738 | +21 | +2.9% | 15.3 | **+1.4** | the other | +13.5% |  |
| Cell_Phones_and_Accessories | 2 | 3 | 17,098 | 5,000 | 740 | 820 | +80 | +10.8% | 17.5 | **+4.6** | the other | +14.4% |  |
| Cell_Phones_and_Accessories | 6 | 1 | 18,539 | 5,000 | 839 | 964 | +125 | +14.9% | 20.4 | **+6.1** | the other | +24.7% |  |
| Patio_Lawn_and_Garden | 0 | 1 | 26,566 | 5,000 | 571 | 691 | +120 | +21.0% | 21.3 | **+5.6** | the other | +26.7% |  |
| X5 |  | 1 | 6,507 | 5,000 | 3,694 | 3,642 | -52 | -1.4% | 24.7 | **-2.1** | the default | +0.0% | +0.0% |
| X5 |  | 2 | 6,536 | 5,000 | 3,649 | 3,690 | +41 | +1.1% | 24.0 | **+1.7** | the other | -4.7% | +0.7% |
| X5 |  | 3 | 6,475 | 5,000 | 3,664 | 3,619 | -45 | -1.2% | 24.0 | **-1.9** | the default | +0.0% | +0.0% |
| Ta-Feng |  | 1 | 5,769 | 4,155 | 1,723 | 1,812 | +89 | +5.2% | 29.1 | **+3.1** | the other | +2.6% | -1.3% |
| Ta-Feng |  | 2 | 5,769 | 4,153 | 1,720 | 1,743 | +23 | +1.3% | 28.7 | **+0.8** | the other | +4.2% | -0.3% |
| Ta-Feng |  | 3 | 5,769 | 4,146 | 1,712 | 1,777 | +65 | +3.8% | 30.5 | **+2.1** | the other | +3.8% | -0.6% |

| data | builds | least lead in standard errors | median | largest | least lead as a share | median | largest |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cell_Phones_and_Accessories | 4 | +1.4 | +3.2 | +6.1 | +2.9% | +7.5% | +14.9% |
| Patio_Lawn_and_Garden | 1 | +5.6 | +5.6 | +5.6 | +21.0% | +21.0% | +21.0% |
| X5 | 3 | -2.1 | -1.9 | +1.7 | -1.4% | -1.2% | +1.1% |
| Ta-Feng | 3 | +0.8 | +2.1 | +3.1 | +1.3% | +3.8% | +5.2% |

## The replay against the gateways

Right items among ten in the 28 days that the bundles of D164's run showed through their gateways, and those that the first draw of the replay counts. A customer who never had an item that the bundle knows gets the best sellers from either setting; the replay leaves them out, and the two differ by the right ones among these alone, or this table would not be written.

| data | bundle | seed | setting | requests | of them get the best sellers | right among these | without `own`, the gateway | the replay | with `"auto"`, the gateway | the replay |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Cell_Phones_and_Accessories | 0 | 1 | the default | 15,675 | 238 | 2 | 511 | 509 |  |  |
| Cell_Phones_and_Accessories | 0 | 1 | the other | 15,675 | 238 | 2 | 605 | 603 |  |  |
| Cell_Phones_and_Accessories | 6 | 1 | the default | 30,955 | 111 | 1 | 884 | 883 |  |  |
| Cell_Phones_and_Accessories | 6 | 1 | the other | 30,955 | 111 | 1 | 1,102 | 1,101 |  |  |
| Patio_Lawn_and_Garden | 0 | 1 | the default | 47,086 | 324 | 1 | 883 | 882 |  |  |
| Patio_Lawn_and_Garden | 0 | 1 | the other | 47,086 | 324 | 1 | 1,119 | 1,118 |  |  |
| X5 |  | 1 | the default | 18,969 | 0 | 0 | 14,920 | 14,920 | 58,526 | 58,526 |
| X5 |  | 2 | the default | 18,969 | 0 | 0 | 14,628 | 14,628 | 58,310 | 58,310 |
| X5 |  | 2 | the other | 18,969 | 0 | 0 | 13,937 | 13,937 | 58,718 | 58,718 |
| X5 |  | 3 | the default | 18,969 | 0 | 0 | 14,747 | 14,747 | 58,048 | 58,048 |
| Ta-Feng |  | 1 | the default | 13,255 | 0 | 0 | 3,506 | 3,506 | 12,485 | 12,485 |
| Ta-Feng |  | 1 | the other | 13,255 | 0 | 0 | 3,597 | 3,597 | 12,326 | 12,326 |
| Ta-Feng |  | 2 | the default | 13,255 | 0 | 0 | 3,384 | 3,384 | 12,577 | 12,577 |
| Ta-Feng |  | 2 | the other | 13,255 | 0 | 0 | 3,526 | 3,526 | 12,539 | 12,539 |
| Ta-Feng |  | 3 | the default | 13,255 | 0 | 0 | 3,414 | 3,414 | 12,482 | 12,482 |
| Ta-Feng |  | 3 | the other | 13,255 | 0 | 0 | 3,543 | 3,543 | 12,411 | 12,411 |
