# What is left to win

`own_rankers.py left` at f5693c7, from what `read` computed: today's trees for new items and own.npy for own ones, `own` "auto", ten places, a request for each customer who buys in the 28 days from a period's start and had bought before. Right is every item bought in them. A mean over the seeds of ALS that a set's title names. X5 is the three samples together. Orders are those before the request.

## `uci`, 16 periods, 3 seeds

| | all | one order | 2 to 5 orders | more than 5 |
|---|---:|---:|---:|---:|
| requests | 12,958 | 1,769 | 4,717 | 6,472 |
| own items in the history, the median | 65 | 18 | 45 | 108 |
| own items bought again | 11.2371 | 3.6778 | 7.6239 | 15.9367 |
| today: bought before + new | 3.0392 + 0.0631 | 1.8238 + 0.2242 | 2.6855 + 0.0684 | 3.6292 + 0.0151 |
| today, all | 3.1023 | 2.0480 | 2.7539 | 3.6443 |
| own items shown | 9.1594 | 7.4206 | 8.9953 | 9.7543 |
| own items in a perfect order, in today's places | 6.1877, 1.99 times | 3.3198, 1.62 times | 5.3531, 1.94 times | 7.5799, 2.08 times |
| both as today, in the best places | 3.4606, 1.12 times | 2.4986, 1.22 times | 3.1551, 1.15 times | 3.9463, 1.08 times |
| own items in a perfect order, in the best places | 6.4278, 2.07 times | 3.7268, 1.82 times | 5.6692, 2.06 times | 7.7189, 2.12 times |
| a perfect order of all | 8.0655, 2.60 times | 7.1185, 3.48 times | 7.7525, 2.82 times | 8.5525, 2.35 times |
| bought before, but dropped from the history | 0.9895 | 0.0712 | 0.2396 | 1.7871 |

## `electronics`, 6 periods, 3 seeds

| | all | one order | 2 to 5 orders | more than 5 |
|---|---:|---:|---:|---:|
| requests | 40,472 | 19,915 | 17,544 | 3,013 |
| own items in the history, the median | 2 | 1 | 3 | 10 |
| own items bought again | 0.0979 | 0.0593 | 0.1044 | 0.3153 |
| today: bought before + new | 0.0913 + 0.0483 | 0.0586 + 0.0506 | 0.1015 + 0.0462 | 0.2485 + 0.0452 |
| today, all | 0.1396 | 0.1092 | 0.1477 | 0.2937 |
| own items shown | 2.8092 | 1.4080 | 3.6639 | 7.0939 |
| own items in a perfect order, in today's places | 0.1458, 1.04 times | 0.1098, 1.01 times | 0.1506, 1.02 times | 0.3561, 1.21 times |
| both as today, in the best places | 0.1553, 1.11 times | 0.1151, 1.05 times | 0.1652, 1.12 times | 0.3636, 1.24 times |
| own items in a perfect order, in the best places | 0.1602, 1.15 times | 0.1155, 1.06 times | 0.1672, 1.13 times | 0.4150, 1.41 times |
| a perfect order of all | 0.5638, 4.04 times | 0.4700, 4.30 times | 0.5774, 3.91 times | 1.1039, 3.76 times |
| bought before, but dropped from the history | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## `cosmetics`, 2 periods, 3 seeds

| | all | one order | 2 to 5 orders | more than 5 |
|---|---:|---:|---:|---:|
| requests | 10,837 | 6,583 | 4,011 | 243 |
| own items in the history, the median | 11 | 7 | 20 | 53 |
| own items bought again | 0.8692 | 0.5853 | 1.2443 | 2.3663 |
| today: bought before + new | 0.5552 + 0.1381 | 0.4681 + 0.1542 | 0.6788 + 0.1139 | 0.8752 + 0.1029 |
| today, all | 0.6934 | 0.6223 | 0.7927 | 0.9781 |
| own items shown | 6.8171 | 6.1515 | 7.8387 | 7.9863 |
| own items in a perfect order, in today's places | 0.9556, 1.38 times | 0.7142, 1.15 times | 1.2718, 1.60 times | 2.2743, 2.33 times |
| both as today, in the best places | 0.9018, 1.30 times | 0.8070, 1.30 times | 1.0367, 1.31 times | 1.2401, 1.27 times |
| own items in a perfect order, in the best places | 1.1594, 1.67 times | 0.9041, 1.45 times | 1.4965, 1.89 times | 2.5089, 2.57 times |
| a perfect order of all | 3.1929, 4.60 times | 2.8689, 4.61 times | 3.6279, 4.58 times | 4.7901, 4.90 times |
| bought before, but dropped from the history | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## `X5`, 6 periods, 3 seeds

| | all | one order | 2 to 5 orders | more than 5 |
|---|---:|---:|---:|---:|
| requests | 104,937 | 4,939 | 23,552 | 76,446 |
| own items in the history, the median | 41 | 6 | 18 | 53 |
| own items bought again | 6.9832 | 1.0559 | 2.4707 | 8.7564 |
| today: bought before + new | 2.9130 + 0.1480 | 0.8592 + 0.5882 | 1.5243 + 0.2645 | 3.4735 + 0.0837 |
| today, all | 3.0610 | 1.4475 | 1.7888 | 3.5572 |
| own items shown | 8.7202 | 4.8873 | 7.6444 | 9.2993 |
| own items in a perfect order, in today's places | 5.1792, 1.69 times | 1.6359, 1.13 times | 2.6180, 1.46 times | 6.1972, 1.74 times |
| both as today, in the best places | 3.3906, 1.11 times | 1.6980, 1.17 times | 2.1485, 1.20 times | 3.8826, 1.09 times |
| own items in a perfect order, in the best places | 5.4554, 1.78 times | 1.8745, 1.30 times | 2.9461, 1.65 times | 6.4599, 1.82 times |
| a perfect order of all | 7.2300, 2.36 times | 4.3300, 2.99 times | 5.3337, 2.98 times | 8.0016, 2.25 times |
| bought before, but dropped from the history | 0.0045 | 0.0000 | 0.0000 | 0.0062 |

