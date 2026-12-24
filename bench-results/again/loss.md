# Where the right items are lost

`again.py loss` at ada7478, from what `again.py read` computed: the lists that the builder and the gateway of this commit give in the periods of 28 days before each shop's validation cut, asked for at a period's start. Right is every item that the customer buys in the period, had before or not. The mean over three seeds of ALS. 95% intervals over 10,000 draws of the customers.

## `uci`

| | several orders, 11,189 requests | one order, 1,769 requests |
|---|---|---|
| own items in the history, the median | 76 | 18 |
| of them bought again in the period, a customer | 12.432 | 3.678 |
| of these shown by `own` 5 | 1.659 | 0.777 |
| places that `own` 5 gives to own items, and to ones not bought | 4.94, 3.28 | 4.57, 3.80 |
| right new items at `own` 0 and at `own` 5 | 0.845, 0.498 | 0.917, 0.588 |

Right items among the ten, own + new, and all with the interval:

| | several orders | one order |
|---|---|---|
| `own` 0 | 0.000 + 0.845, 0.8447 (0.8101 to 0.8812) | 0.000 + 0.917, 0.9167 (0.8630 to 0.9729) |
| `own` 5 | 1.659 + 0.498, 2.1573 (2.1026 to 2.2108) | 0.777 + 0.588, 1.3657 (1.3032 to 1.4291) |
| the best fixed `own` | 2.830 + 0.008, 2.8385 (2.7539 to 2.9242), at 10 | 1.410 + 0.093, 1.5024 (1.4283 to 1.5779), at 10 |
| BM25 without its filter, setting 1 | 2.524 + 0.081, 2.6043 (2.5232 to 2.6855) | 1.439 + 0.241, 1.6795 (1.5879 to 1.7722) |
| the best number of places for each customer, known afterwards | 2.577 + 0.648, 3.2250 (3.1425 to 3.3065) | 1.185 + 0.809, 1.9947 (1.9146 to 2.0735) |
| the best items for each customer, known afterwards | 6.630 + 0.823, 7.4524 (7.3352 to 7.5670) | 3.132 + 1.879, 5.0104 (4.8485 to 5.1734) |

How many places the best split gives to own items, in percent of the customers with ten own items or more, for 0 to 10 places: 24, 5, 5, 5, 5, 6, 6, 8, 9, 10, 16. Of equals the lowest.

| own items | requests | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 94 | 94 | 64 (68.1%) | 0 (0%) | 94 | 30 (32%) |
| 2 to 5 | 357 | 1,300 | 385 (29.6%) | 0 (0%) | 1,300 | 915 (70%) |
| 6 to 10 | 499 | 3,974 | 967 (24.3%) | 272 (28%) | 2,495 | 1,800 (72%) |
| 11 to 20 | 1,211 | 18,881 | 3,459 (18.3%) | 2,038 (59%) | 6,055 | 4,634 (77%) |
| 21 to 50 | 3,074 | 106,538 | 15,932 (15.0%) | 11,941 (75%) | 15,370 | 11,379 (74%) |
| 51 to 100 | 3,384 | 248,246 | 31,686 (12.8%) | 26,302 (83%) | 16,920 | 11,536 (68%) |
| more than 100 | 4,227 | 781,991 | 93,117 (11.9%) | 85,117 (91%) | 21,135 | 13,135 (62%) |

| times bought | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|
| 1 | 840,877 | 71,319 (8.5%) | 68,925 (97%) | 15,678 | 13,284 (85%) |
| 2 | 187,442 | 32,907 (17.6%) | 29,162 (89%) | 14,519 | 10,774 (74%) |
| 3 to 4 | 98,388 | 26,636 (27.1%) | 20,377 (77%) | 17,972 | 11,713 (65%) |
| 5 to 8 | 29,447 | 11,966 (40.6%) | 6,389 (53%) | 12,010 | 6,433 (54%) |
| more than 8 | 4,870 | 2,782 (57.1%) | 817 (29%) | 3,190 | 1,225 (38%) |

| days since the last time | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|
| 1 to 7 | 43,486 | 11,292 (26.0%) | 9,221 (82%) | 5,393 | 3,322 (62%) |
| 8 to 28 | 130,387 | 29,723 (22.8%) | 24,231 (82%) | 14,855 | 9,363 (63%) |
| 29 to 56 | 149,153 | 28,266 (19.0%) | 23,566 (83%) | 13,360 | 8,660 (65%) |
| 57 to 112 | 231,160 | 31,786 (13.8%) | 27,509 (87%) | 14,191 | 9,914 (70%) |
| 113 to 224 | 341,916 | 28,881 (8.4%) | 26,181 (91%) | 11,523 | 8,823 (77%) |
| more than 224 | 264,922 | 15,662 (5.9%) | 14,962 (96%) | 4,047 | 3,347 (83%) |

## `electronics`

| | several orders, 20,557 requests | one order, 19,915 requests |
|---|---|---|
| own items in the history, the median | 4 | 1 |
| of them bought again in the period, a customer | 0.135 | 0.059 |
| of these shown by `own` 5 | 0.112 | 0.058 |
| places that `own` 5 gives to own items, and to ones not bought | 3.59, 3.48 | 1.40, 1.34 |
| right new items at `own` 0 and at `own` 5 | 0.061, 0.044 | 0.052, 0.046 |

Right items among the ten, own + new, and all with the interval:

| | several orders | one order |
|---|---|---|
| `own` 0 | 0.000 + 0.061, 0.0614 (0.0575 to 0.0654) | 0.000 + 0.052, 0.0516 (0.0485 to 0.0548) |
| `own` 5 | 0.112 + 0.044, 0.1562 (0.1494 to 0.1632) | 0.058 + 0.046, 0.1038 (0.0990 to 0.1086) |
| the best fixed `own` | 0.124 + 0.038, 0.1618 (0.1544 to 0.1694), at 9 | 0.059 + 0.046, 0.1050 (0.1000 to 0.1100), at 9 |
| BM25 without its filter, setting 6 | 0.125 + 0.029, 0.1540 (0.1467 to 0.1619) | 0.059 + 0.030, 0.0889 (0.0841 to 0.0939) |
| the best number of places for each customer, known afterwards | 0.124 + 0.061, 0.1849 (0.1770 to 0.1932) | 0.059 + 0.052, 0.1102 (0.1052 to 0.1153) |
| the best items for each customer, known afterwards | 0.135 + 0.173, 0.3077 (0.2960 to 0.3198) | 0.059 + 0.155, 0.2142 (0.2072 to 0.2213) |

How many places the best split gives to own items, in percent of the customers with ten own items or more, for 0 to 10 places: 85, 3, 2, 2, 1, 1, 1, 2, 1, 1, 1. Of equals the lowest.

| own items | requests | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 15,862 | 15,862 | 944 (6.0%) | 0 (0%) | 15,862 | 14,918 (94%) |
| 2 to 5 | 18,397 | 54,685 | 1,607 (2.9%) | 0 (0%) | 54,685 | 53,078 (97%) |
| 6 to 10 | 4,429 | 32,773 | 760 (2.3%) | 165 (22%) | 22,145 | 21,550 (97%) |
| 11 to 20 | 1,466 | 20,432 | 397 (1.9%) | 161 (41%) | 7,330 | 7,094 (97%) |
| 21 to 50 | 295 | 8,088 | 217 (2.7%) | 144 (66%) | 1,475 | 1,402 (95%) |
| 51 to 100 | 17 | 1,072 | 21 (2.0%) | 19 (90%) | 85 | 83 (98%) |
| more than 100 | 6 | 800 | 15 (1.9%) | 15 (100%) | 30 | 30 (100%) |

| times bought | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|
| 1 | 124,889 | 2,937 (2.4%) | 454 (15%) | 93,512 | 91,029 (97%) |
| 2 | 6,568 | 572 (8.7%) | 39 (7%) | 5,949 | 5,416 (91%) |
| 3 to 4 | 1,633 | 292 (17.9%) | 9 (3%) | 1,548 | 1,265 (82%) |
| 5 to 8 | 488 | 123 (25.2%) | 1 (1%) | 470 | 348 (74%) |
| more than 8 | 134 | 37 (27.6%) | 1 (3%) | 133 | 97 (73%) |

| days since the last time | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|
| 1 to 7 | 14,559 | 1,736 (11.9%) | 143 (8%) | 13,243 | 11,650 (88%) |
| 8 to 28 | 30,098 | 1,073 (3.6%) | 128 (12%) | 25,832 | 24,887 (96%) |
| 29 to 56 | 24,386 | 405 (1.7%) | 67 (17%) | 19,233 | 18,895 (98%) |
| 57 to 112 | 36,109 | 474 (1.3%) | 87 (18%) | 26,233 | 25,846 (99%) |
| 113 to 224 | 27,407 | 269 (1.0%) | 78 (29%) | 16,464 | 16,273 (99%) |
| more than 224 | 1,153 | 4 (0.3%) | 1 (25%) | 607 | 604 (100%) |

## `cosmetics`

| | several orders, 4,254 requests | one order, 6,583 requests |
|---|---|---|
| own items in the history, the median | 21 | 7 |
| of them bought again in the period, a customer | 1.308 | 0.585 |
| of these shown by `own` 5 | 0.450 | 0.319 |
| places that `own` 5 gives to own items, and to ones not bought | 4.91, 4.46 | 4.30, 3.98 |
| right new items at `own` 0 and at `own` 5 | 0.329, 0.211 | 0.326, 0.221 |

Right items among the ten, own + new, and all with the interval:

| | several orders | one order |
|---|---|---|
| `own` 0 | 0.000 + 0.329, 0.3289 (0.3098 to 0.3478) | 0.000 + 0.326, 0.3265 (0.3118 to 0.3419) |
| `own` 5 | 0.450 + 0.211, 0.6602 (0.6293 to 0.6915) | 0.319 + 0.221, 0.5406 (0.5207 to 0.5609) |
| the best fixed `own` | 0.576 + 0.130, 0.7062 (0.6708 to 0.7410), at 8 | 0.434 + 0.138, 0.5723 (0.5487 to 0.5957), at 9 |
| BM25 without its filter, setting 6 | 0.627 + 0.026, 0.6528 (0.6167 to 0.6894) | 0.452 + 0.084, 0.5367 (0.5116 to 0.5617) |
| the best number of places for each customer, known afterwards | 0.608 + 0.315, 0.9238 (0.8850 to 0.9639) | 0.423 + 0.318, 0.7409 (0.7150 to 0.7668) |
| the best items for each customer, known afterwards | 1.239 + 0.833, 2.0720 (2.0003 to 2.1443) | 0.563 + 0.835, 1.3980 (1.3558 to 1.4397) |

How many places the best split gives to own items, in percent of the customers with ten own items or more, for 0 to 10 places: 70, 5, 3, 3, 3, 2, 2, 3, 3, 3, 4. Of equals the lowest.

| own items | requests | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 357 | 357 | 94 (26.3%) | 0 (0%) | 357 | 263 (74%) |
| 2 to 5 | 2,420 | 8,544 | 977 (11.4%) | 0 (0%) | 8,544 | 7,567 (89%) |
| 6 to 10 | 2,456 | 19,253 | 1,389 (7.2%) | 445 (32%) | 12,280 | 11,336 (92%) |
| 11 to 20 | 2,758 | 40,826 | 2,157 (5.3%) | 1,308 (61%) | 13,790 | 12,941 (94%) |
| 21 to 50 | 2,314 | 71,853 | 3,260 (4.5%) | 2,358 (72%) | 11,570 | 10,668 (92%) |
| 51 to 100 | 467 | 31,222 | 1,305 (4.2%) | 1,087 (83%) | 2,335 | 2,117 (91%) |
| more than 100 | 65 | 9,246 | 237 (2.6%) | 205 (86%) | 325 | 293 (90%) |

| times bought | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|
| 1 | 174,053 | 8,136 (4.7%) | 5,257 (65%) | 44,317 | 41,438 (94%) |
| 2 | 6,479 | 985 (15.2%) | 137 (14%) | 4,198 | 3,350 (80%) |
| 3 to 4 | 739 | 276 (37.3%) | 9 (3%) | 656 | 389 (59%) |
| 5 to 8 | 30 | 22 (73.3%) | 0 (0%) | 30 | 8 (27%) |

| days since the last time | own items | bought again | of these not shown by `own` 5 | places of `own` 5 | of these not bought |
|---|---:|---:|---:|---:|---:|
| 1 to 7 | 31,623 | 1,955 (6.2%) | 1,003 (51%) | 11,282 | 10,330 (92%) |
| 8 to 28 | 79,934 | 4,393 (5.5%) | 2,327 (53%) | 24,608 | 22,542 (92%) |
| 29 to 56 | 57,591 | 2,592 (4.5%) | 1,701 (66%) | 11,573 | 10,682 (92%) |
| 57 to 112 | 12,153 | 479 (3.9%) | 372 (78%) | 1,738 | 1,631 (94%) |
