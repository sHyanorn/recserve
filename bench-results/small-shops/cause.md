# Where small shops lose to a simple list

`small_lists.py why` at 9c8ea9d: the small shops of 0.6.0's judged run ([confirm.md](../candidate-060/confirm.md)), cut again from the same files by the same program, and 0.6.0's lists for their own customers. The counts are those of the run. No list but 0.6.0's and the two simple ones is counted.

## New items, without `own`

Right new items of ten by the best sellers, of the days that found most in the 28 days before, and by recserve. Of the items that the best sellers have and recserve has not: how many are no candidate, how many are one and ranked below the tenth, and their median place. Last, which feature sets such a candidate back most against the mean of the ten shown, by the shop's weights, and of how many it is the one.

| orders of | who bought an own item again | shops | lines, at the median | items | requests | best sellers | recserve | both | lost, no candidate | lost, ranked too low | their place | set back most by |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| marketplace | 1 to 9 | 203 | 1,067 | 608 | 10,075 | 1,466 | 1,486 | 1,071 | 39 | 356 | 18 | item_norm 16%, window_count 15%, partner_sum 14% |
| marketplace | 10 to 49 | 466 | 2,096 | 1,053 | 42,046 | 7,115 | 7,345 | 5,670 | 101 | 1,344 | 16 | item_norm 24%, window_count 16%, popular_score 12% |
| marketplace | 50 or more | 39 | 8,514 | 3,195 | 14,680 | 2,752 | 2,831 | 2,316 | 0 | 436 | 15 | cooc_count 21%, window_count 19%, pair_share 18% |
| megamarket | 1 to 9 | 177 | 1,617 | 1,418 | 11,248 | 178 | 111 | 39 | 12 | 127 | 59 | recent_count 25%, nearest_cosine 20%, pair_share 13% |
| megamarket | 10 to 49 | 474 | 6,230 | 5,040 | 115,474 | 2,741 | 3,256 | 1,190 | 157 | 1,394 | 38 | recent_count 32%, partner_sum 15%, item_norm 14% |
| megamarket | 50 or more | 40 | 25,246 | 16,934 | 40,416 | 1,246 | 1,962 | 750 | 10 | 486 | 40 | recent_count 30%, popular_score 24%, partner_sum 15% |

By how many requests teach the ranker, right new items by either:

| requests that teach | marketplace: shops | best sellers | recserve | change | megamarket: shops | best sellers | recserve | change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 |  | 20 | 21 | 11 | -48% |
| 1 | 0 | 0 | 0 |  | 64 | 49 | 33 | -33% |
| 2 | 0 | 0 | 0 |  | 46 | 42 | 34 | -19% |
| 3 to 4 | 9 | 43 | 42 | -2% | 73 | 137 | 104 | -24% |
| 5 to 9 | 101 | 610 | 612 | +0% | 146 | 684 | 834 | +22% |
| 10 to 19 | 327 | 4,014 | 4,061 | +1% | 295 | 1,930 | 2,277 | +18% |
| 20 to 49 | 229 | 3,807 | 4,005 | +5% | 8 | 77 | 123 | +60% |
| 50 or more | 42 | 2,859 | 2,942 | +3% | 39 | 1,225 | 1,913 | +56% |

How well each feature by itself orders the candidates: how many of a request's other candidates stand below one that is bought, where chance has 50%. Then the same by the general weights and by 0.6.0's, which the shop's own requests have moved.

| | marketplace, 1 to 9 | marketplace, 10 to 49 | marketplace, 50 or more | megamarket, 1 to 9 | megamarket, 10 to 49 | megamarket, 50 or more |
|---|---:|---:|---:|---:|---:|---:|
| vector_score | 46.6% | 44.3% | 38.9% | 50.3% | 48.3% | 50.5% |
| cooc_count | 62.9% | 64.9% | 67.9% | 53.1% | 53.3% | 52.3% |
| popular_score | 70.6% | 73.5% | 79.1% | 52.9% | 57.0% | 60.2% |
| item_norm | 81.1% | 82.3% | 82.4% | 57.4% | 66.9% | 68.3% |
| last_item_cosine | 44.8% | 45.2% | 39.3% | 45.2% | 45.8% | 45.3% |
| log_history_len | 50.0% | 50.0% | 50.0% | 50.0% | 50.0% | 50.0% |
| window_count | 71.0% | 75.0% | 81.2% | 53.9% | 59.1% | 64.8% |
| item_age | 68.6% | 71.1% | 71.1% | 52.3% | 58.7% | 63.7% |
| pair_share | 62.8% | 64.8% | 67.7% | 53.1% | 53.3% | 52.2% |
| nearest_cosine | 48.7% | 46.3% | 33.9% | 50.5% | 48.0% | 43.3% |
| recent_count | 58.8% | 62.4% | 71.9% | 51.6% | 54.4% | 59.5% |
| partner_sum | 60.1% | 61.8% | 63.8% | 52.1% | 53.9% | 57.0% |
| the general weights | 74.0% | 76.5% | 80.6% | 55.3% | 56.9% | 61.8% |
| 0.6.0's | 80.5% | 83.3% | 84.3% | 55.1% | 64.9% | 70.4% |

## With `own` "auto", beside list a

Right items of list a (times bought, ties by current sales, then best sellers) and of recserve: own items of customers with ten or fewer, own items of those with more, new items. Of the own items that list a alone shows: how many stand below ten other own items, and how many below a new one. Then the own items that recserve alone shows. The last two columns are of what teaches the shop's weights, at the median shop: the own items, and those bought again.

| orders of | who bought an own item again | customers with more than ten | list a: ten or fewer | more | new | recserve: ten or fewer | more | new | lost by their order | lost to a new item | won | own items that teach | bought again |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| marketplace | 1 to 9 | 6% | 1,720 | 521 | 922 | 1,626 | 489 | 1,111 | 44 | 111 | 29 | 127 | 9 |
| marketplace | 10 to 49 | 7% | 7,870 | 2,741 | 4,683 | 7,630 | 2,572 | 5,476 | 210 | 348 | 149 | 245 | 19 |
| marketplace | 50 or more | 6% | 2,704 | 1,004 | 1,889 | 2,599 | 941 | 2,186 | 79 | 145 | 56 | 1020 | 76 |
| megamarket | 1 to 9 | 31% | 1,418 | 2,314 | 30 | 1,411 | 2,136 | 20 | 586 | 12 | 413 | 443 | 12 |
| megamarket | 10 to 49 | 30% | 15,336 | 23,338 | 546 | 15,285 | 22,194 | 726 | 5,296 | 155 | 4,256 | 1692 | 51 |
| megamarket | 50 or more | 30% | 5,448 | 8,130 | 241 | 5,435 | 7,800 | 432 | 1,569 | 45 | 1,271 | 6862 | 224 |

How well each number by itself orders the own items of a customer with more than ten: how many of the others stand below one that is bought again. The latest purchase is no feature.

| | marketplace, 1 to 9 | marketplace, 10 to 49 | marketplace, 50 or more | megamarket, 1 to 9 | megamarket, 10 to 49 | megamarket, 50 or more |
|---|---:|---:|---:|---:|---:|---:|
| vector_score | 62.5% | 62.7% | 66.2% | 50.9% | 53.0% | 55.7% |
| cooc_count | 68.6% | 70.2% | 70.9% | 56.6% | 56.9% | 57.5% |
| popular_score | 70.1% | 69.0% | 67.0% | 52.9% | 52.2% | 51.6% |
| item_norm | 61.8% | 64.7% | 64.9% | 51.8% | 53.9% | 56.4% |
| last_item_cosine | 47.4% | 46.5% | 46.2% | 48.2% | 46.9% | 45.3% |
| log_history_len | 50.0% | 50.0% | 50.0% | 50.0% | 50.0% | 50.0% |
| window_count | 70.4% | 70.6% | 69.7% | 55.8% | 56.5% | 58.4% |
| item_age | 53.3% | 56.2% | 57.8% | 49.3% | 51.3% | 53.4% |
| pair_share | 69.6% | 71.5% | 71.5% | 56.7% | 56.9% | 57.4% |
| nearest_cosine | 52.0% | 53.4% | 54.4% | 48.9% | 48.0% | 47.3% |
| recent_count | 61.2% | 62.3% | 63.8% | 52.3% | 52.7% | 53.8% |
| times bought | 66.3% | 67.0% | 67.0% | 57.7% | 57.8% | 57.8% |
| bought again | 62.8% | 64.2% | 63.1% | 56.3% | 56.0% | 56.2% |
| the latest purchase | 71.0% | 71.0% | 68.9% | 58.7% | 58.4% | 58.9% |
| the general weights | 67.7% | 67.9% | 68.1% | 60.3% | 59.6% | 59.2% |
| 0.6.0's | 71.4% | 72.1% | 72.4% | 59.1% | 60.0% | 61.5% |

## What the judged shops show, and how many show a loss of 5%

Right items of recserve over each list's at each marketplace by itself, with 95% intervals over 10,000 draws of its shops. Then from what size on a true loss gives an interval below 0 four times in five, with as many shops as were judged, and with how many a loss of 5% does.

| | orders of | who bought an own item again | against | shops judged | its right items | recserve's | recserve over it | the loss that they show | shops for 5% |
|---|---|---|---|---:|---:|---:|---|---:|---:|
| without `own` | marketplace | 1 to 9 | the best sellers | 203 | 1,466 | 1,486 | +1.36% (-3.37% to +6.41%) | 7.0% | 397 |
| without `own` | marketplace | 1 to 9 | the simple way | 203 | 1,285 | 1,486 | +15.64% (+9.76% to +21.88%) | 8.6% | 595 |
| without `own` | marketplace | 10 to 49 | the best sellers | 466 | 7,115 | 7,345 | +3.23% (+1.23% to +5.29%) | 2.9% | 158 |
| without `own` | marketplace | 10 to 49 | the simple way | 466 | 6,546 | 7,345 | +12.21% (+10.17% to +14.32%) | 3.0% | 167 |
| without `own` | marketplace | 50 or more | the best sellers | 39 | 2,752 | 2,831 | +2.87% (-0.21% to +6.01%) | 4.4% | 31 |
| without `own` | marketplace | 50 or more | the simple way | 39 | 2,735 | 2,831 | +3.51% (+1.49% to +5.65%) | 3.0% | 14 |
| without `own` | megamarket | 1 to 9 | the best sellers | 177 | 178 | 111 | -37.64% (-48.62% to -24.42%) | 17.1% | 2,072 |
| without `own` | megamarket | 1 to 9 | the simple way | 177 | 189 | 111 | -41.27% (-50.94% to -30.73%) | 14.4% | 1,466 |
| without `own` | megamarket | 10 to 49 | the best sellers | 474 | 2,741 | 3,256 | +18.79% (+12.59% to +25.59%) | 9.3% | 1,643 |
| without `own` | megamarket | 10 to 49 | the simple way | 474 | 3,313 | 3,256 | -1.72% (-6.32% to +3.19%) | 6.8% | 872 |
| without `own` | megamarket | 50 or more | the best sellers | 40 | 1,246 | 1,962 | +57.46% (+44.84% to +73.44%) | 20.4% | 665 |
| without `own` | megamarket | 50 or more | the simple way | 40 | 1,895 | 1,962 | +3.54% (-2.67% to +9.55%) | 8.7% | 121 |
| `own` "auto" | marketplace | 1 to 9 | list a | 203 | 3,163 | 3,226 | +1.99% (-0.18% to +4.30%) | 3.2% | 83 |
| `own` "auto" | marketplace | 10 to 49 | list a | 466 | 15,294 | 15,678 | +2.51% (+1.68% to +3.37%) | 1.2% | 27 |
| `own` "auto" | marketplace | 50 or more | list a | 39 | 5,597 | 5,726 | +2.30% (+0.60% to +3.88%) | 2.3% | 9 |
| `own` "auto" | megamarket | 1 to 9 | list a | 177 | 3,762 | 3,567 | -5.18% (-6.88% to -3.42%) | 2.5% | 45 |
| `own` "auto" | megamarket | 10 to 49 | list a | 474 | 39,220 | 38,205 | -2.59% (-3.12% to -2.06%) | 0.8% | 11 |
| `own` "auto" | megamarket | 50 or more | list a | 40 | 13,819 | 13,667 | -1.10% (-2.13% to -0.09%) | 1.4% | 3 |
