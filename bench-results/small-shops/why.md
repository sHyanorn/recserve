# Why `own` "auto" gives a small shop's own items too few places

`small_shops.py why` at 83096dc, on the small shops that `draw` made: D214's, those of its draw in which nobody who taught bought an own item again among them, and those of X5. The rows part them by how many of the customers who teach did so in the newest file. "auto" is the product's, with the repurchase share.

## What teaches

The means over the shops, and of the orders and the spread the median. The spread is the standard deviation of what the row of weights gives the own items that taught it, in logits. The two columns after it count the shops whose row says that an item is the less likely to be bought the more often the customer bought it, and the more of its customers bought it again. The last two columns: of the orders of customers who had bought before, how many hold an item of theirs, in each one's first order in the newest file, and in all orders of the export.

| drawn from | who bought an own item again | shops | orders | days of the newest file | customers who teach | own items they bought again | new items they bought among the ranker's best ten | spread | times bought count against an item | the repurchase share does | first order in the newest file | all orders |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uci | 10 to 49 | 10 | 816 | 34 | 46.6 | 548.9 | 26.2 | 0.79 | 0 | 0 | 89% | 85% |
| uci | 50 or more | 36 | 3,218 | 41 | 200.9 | 2439.3 | 171.5 | 0.88 | 0 | 0 | 91% | 86% |
| electronics | 0 | 25 | 320 | 11 | 11.2 | 0.0 | 0.0 |  | | | 0% | 10% |
| electronics | 1 to 9 | 113 | 1,200 | 11 | 34.3 | 3.3 | 0.7 | 1.43 | 60 | 75 | 8% | 16% |
| electronics | 10 to 49 | 6 | 2,630 | 10 | 65.0 | 13.2 | 2.0 | 1.48 | 1 | 2 | 14% | 25% |
| cosmetics | 0 | 2 | 236 | 2 | 2.0 | 0.0 | 0.5 |  | | | 0% | 34% |
| cosmetics | 1 to 9 | 89 | 484 | 4 | 11.7 | 11.0 | 2.4 | 1.49 | 35 | 58 | 35% | 35% |
| cosmetics | 10 to 49 | 52 | 1,924 | 5 | 40.4 | 37.8 | 10.4 | 1.13 | 9 | 16 | 37% | 36% |
| X5 | 50 or more | 136 | 7,450 | 6 | 439.1 | 1615.7 | 192.6 | 0.93 | 0 | 0 | 76% | 68% |

## What is claimed, and what is bought

Asked at the build for the 28 days from it: up to 1,000 other customers of the shop that the small one was drawn from, as D214 did, and the small shop's own customers who came back. Claimed is the sum of the likelihoods that the row of weights gives a customer's own items, and that D191's line gives the ranker's ten best new ones, both as bought in the newest file. The spread is that of the own items asked for.

| drawn from | who bought an own item again | shops | asked | requests | own items claimed | bought | new items claimed | bought | spread | own items shown, of ten places or as many as there are |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| uci | 10 to 49 | 10 | others | 7,444 | 10.716 | 10.619 | 0.624 | 0.587 | 0.84 | 9.40 of 9.58 |
| uci | 10 to 49 | 10 | its own | 409 | 12.882 | 11.626 | 0.587 | 0.516 | 0.82 | 9.57 of 9.70 |
| uci | 50 or more | 36 | others | 22,766 | 11.312 | 11.068 | 0.822 | 0.698 | 0.90 | 9.33 of 9.62 |
| uci | 50 or more | 36 | its own | 6,243 | 12.274 | 11.357 | 0.861 | 0.750 | 0.89 | 9.34 of 9.63 |
| electronics | 0 | 25 | others | 25,000 | no row | 0.021 |  | 0.017 |  | 0.00 of 0.69 |
| electronics | 0 | 25 | its own | 1,063 | no row | 0.070 |  | 0.026 |  | 0.00 of 2.88 |
| electronics | 1 to 9 | 113 | others | 113,000 | 0.075 | 0.037 | 0.057 | 0.021 | 1.95 | 0.74 of 1.13 |
| electronics | 1 to 9 | 113 | its own | 9,216 | 0.115 | 0.082 | 0.046 | 0.028 | 1.69 | 2.20 of 2.95 |
| electronics | 10 to 49 | 6 | others | 6,000 | 0.207 | 0.071 | 0.044 | 0.036 | 2.00 | 1.43 of 1.76 |
| electronics | 10 to 49 | 6 | its own | 892 | 0.195 | 0.130 | 0.048 | 0.024 | 1.53 | 2.64 of 2.98 |
| cosmetics | 0 | 2 | others | 2,000 | no row | 0.338 |  | 0.082 |  | 0.00 of 3.59 |
| cosmetics | 0 | 2 | its own | 63 | no row | 0.778 |  | 0.111 |  | 0.00 of 7.78 |
| cosmetics | 1 to 9 | 89 | others | 89,000 | 0.818 | 0.434 | 0.249 | 0.191 | 2.18 | 2.80 of 4.86 |
| cosmetics | 1 to 9 | 89 | its own | 5,347 | 1.226 | 0.829 | 0.279 | 0.236 | 1.78 | 5.13 of 7.78 |
| cosmetics | 10 to 49 | 52 | others | 52,000 | 0.911 | 0.635 | 0.288 | 0.268 | 1.28 | 5.04 of 6.42 |
| cosmetics | 10 to 49 | 52 | its own | 8,630 | 1.034 | 0.886 | 0.295 | 0.277 | 1.21 | 6.18 of 7.76 |
| X5 | 50 or more | 136 | others | 136,000 | 2.590 | 5.919 | 0.471 | 0.818 | 0.92 | 7.77 of 9.47 |
| X5 | 50 or more | 136 | its own | 97,055 | 3.430 | 6.948 | 0.417 | 0.803 | 0.93 | 8.68 of 9.64 |

## Right items of ten, bought before + new

Own items first keeps the order that the row of weights gives them. Lists a and c are those of own_lists.py on the small shop's orders: own items first, then best sellers.

| drawn from | who bought an own item again | shops | asked | "auto" | the same order, own items first | list a | list c |
|---|---|---:|---|---:|---:|---:|---:|
| uci | 10 to 49 | 10 | others | 2.7703 + 0.0236 | 2.7959 + 0.0140 | 2.7851 + 0.0091 | 2.7989 + 0.0091 |
| uci | 10 to 49 | 10 | its own | 2.9095 + 0.0196 | 2.9267 + 0.0098 | 2.9046 + 0.0122 | 2.9560 + 0.0122 |
| uci | 50 or more | 36 | others | 2.9210 + 0.0369 | 2.9500 + 0.0168 | 2.8502 + 0.0115 | 2.8742 + 0.0115 |
| uci | 50 or more | 36 | its own | 2.9819 + 0.0420 | 3.0103 + 0.0184 | 2.9164 + 0.0085 | 2.9516 + 0.0085 |
| electronics | 0 | 25 | others | 0.0000 + 0.0168 |  | 0.0210 + 0.0173 | 0.0211 + 0.0173 |
| electronics | 0 | 25 | its own | 0.0000 + 0.0263 |  | 0.0687 + 0.0245 | 0.0687 + 0.0245 |
| electronics | 1 to 9 | 113 | others | 0.0247 + 0.0196 | 0.0356 + 0.0186 | 0.0358 + 0.0199 | 0.0357 + 0.0199 |
| electronics | 1 to 9 | 113 | its own | 0.0592 + 0.0221 | 0.0763 + 0.0205 | 0.0783 + 0.0219 | 0.0776 + 0.0219 |
| electronics | 10 to 49 | 6 | others | 0.0587 + 0.0303 | 0.0683 + 0.0290 | 0.0673 + 0.0278 | 0.0672 + 0.0278 |
| electronics | 10 to 49 | 6 | its own | 0.1110 + 0.0191 | 0.1211 + 0.0191 | 0.1233 + 0.0213 | 0.1222 + 0.0213 |
| cosmetics | 0 | 2 | others | 0.0000 + 0.0815 |  | 0.3035 + 0.1060 | 0.3035 + 0.1060 |
| cosmetics | 0 | 2 | its own | 0.0000 + 0.1111 |  | 0.5873 + 0.0159 | 0.5714 + 0.0159 |
| cosmetics | 1 to 9 | 89 | others | 0.2107 + 0.1366 | 0.3494 + 0.0910 | 0.3691 + 0.1074 | 0.3617 + 0.1074 |
| cosmetics | 1 to 9 | 89 | its own | 0.3490 + 0.1259 | 0.4997 + 0.0417 | 0.5558 + 0.0479 | 0.5136 + 0.0479 |
| cosmetics | 10 to 49 | 52 | others | 0.3798 + 0.1331 | 0.4593 + 0.0811 | 0.4876 + 0.0837 | 0.4757 + 0.0837 |
| cosmetics | 10 to 49 | 52 | its own | 0.4727 + 0.1094 | 0.5567 + 0.0492 | 0.5875 + 0.0509 | 0.5733 + 0.0509 |
| X5 | 50 or more | 136 | others | 2.6083 + 0.2205 | 2.7804 + 0.0495 | 2.7984 + 0.0518 | 2.7847 + 0.0518 |
| X5 | 50 or more | 136 | its own | 2.9119 + 0.1426 | 3.0077 + 0.0363 | 2.9903 + 0.0380 | 3.0247 + 0.0380 |
