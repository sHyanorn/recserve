# Why customers with one order got worse lists

`short_histories.py cause` at f17b7a2, on the 6 periods D of `uci`, replayed in one process. 5,408 of 5,408 lists are those of the gateway before D140, item by item.

- Of the 577 items that implicit's ALS gets right for customers with one order, 573 are candidates of recserve. Their median place is 6 by u · v and 34 by the ranker.
- The median user vector has the length 0.87 for customers with one order (19 lines) and 1.63 for customers with several orders (106 lines).
- Of the 6,081 requests that teach the ranker, 16% are of customers with one order.

## Customers with one order, 743 requests

| tried | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.6218 | 0.5505 to 0.6972 |  |  |
| u · v alone | 0.7039 | 0.6380 to 0.7725 | +0.0821 | -0.0054 to +0.1682 |
| cooc_score alone | 0.5249 | 0.4697 to 0.5814 | -0.0969 | -0.1750 to -0.0229 |
| window_count alone | 0.5828 | 0.5101 to 0.6555 | -0.0390 | -0.0848 to +0.0054 |
| last_item_cosine alone | 0.3419 | 0.2907 to 0.3943 | -0.2799 | -0.3607 to -0.2005 |
| ranker without window_count | 0.6043 | 0.5384 to 0.6716 | -0.0175 | -0.0565 to +0.0202 |
| ranker without vector_score | 0.5841 | 0.5114 to 0.6608 | -0.0377 | -0.0646 to -0.0108 |
| ranker taught by customers with one order | 0.7147 | 0.6420 to 0.7914 | +0.0929 | +0.0525 to +0.1359 |
| ranker taught by those with several | 0.6110 | 0.5384 to 0.6878 | -0.0108 | -0.0269 to +0.0054 |
| requests with one order weigh three times | 0.6460 | 0.5747 to 0.7201 | +0.0242 | +0.0013 to +0.0471 |
| each request weighs the same | 0.6285 | 0.5559 to 0.7052 | +0.0067 | -0.0135 to +0.0269 |
| u · v as a z-score | 0.6824 | 0.6110 to 0.7550 | +0.0606 | +0.0283 to +0.0929 |
| products of u · v and window_count with the length | 0.6447 | 0.5734 to 0.7174 | +0.0229 | +0.0013 to +0.0458 |
| the same ranker, user vectors of length 0.4 | 0.5828 | 0.5087 to 0.6608 | -0.0390 | -0.0646 to -0.0135 |
| the same ranker, user vectors of length 0.87 | 0.6164 | 0.5424 to 0.6945 | -0.0054 | -0.0256 to +0.0148 |
| the same ranker, user vectors of length 1.63 | 0.6635 | 0.5935 to 0.7362 | +0.0417 | +0.0121 to +0.0713 |
| the same ranker, user vectors of length 2.5 | 0.7402 | 0.6662 to 0.8170 | +0.1184 | +0.0781 to +0.1588 |
| the same ranker, user vectors of length 4 | 0.7550 | 0.6837 to 0.8264 | +0.1332 | +0.0727 to +0.1925 |
| user vector at length 1 | 0.7052 | 0.6326 to 0.7793 | +0.0834 | +0.0471 to +0.1184 |
| length 1, one order weighs three times | 0.7147 | 0.6393 to 0.7914 | +0.0929 | +0.0552 to +0.1306 |
| length 1, taught by one order | 0.7066 | 0.6339 to 0.7820 | +0.0848 | +0.0444 to +0.1265 |
| before D140, relevance weighs 0.8 | 0.6366 | 0.5626 to 0.7133 | +0.0148 | +0.0013 to +0.0296 |
| before D140, relevance weighs 0.9 | 0.6662 | 0.5908 to 0.7470 | +0.0444 | +0.0162 to +0.0754 |
| before D140, relevance weighs 1.0 | 0.6931 | 0.6137 to 0.7753 | +0.0713 | +0.0363 to +0.1077 |
| length 1, relevance weighs 0.8 | 0.7281 | 0.6528 to 0.8048 | +0.1063 | +0.0659 to +0.1480 |
| length 1, relevance weighs 0.9 | 0.7820 | 0.7039 to 0.8627 | +0.1602 | +0.1104 to +0.2100 |
| length 1, relevance weighs 1.0 | 0.8102 | 0.7281 to 0.8950 | +0.1884 | +0.1252 to +0.2544 |

## Customers with several orders, 4,733 requests

| tried | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.7245 | 0.6858 to 0.7645 |  |  |
| u · v alone | 0.3947 | 0.3727 to 0.4175 | -0.3298 | -0.3688 to -0.2913 |
| cooc_score alone | 0.3080 | 0.2902 to 0.3270 | -0.4164 | -0.4533 to -0.3801 |
| window_count alone | 0.5893 | 0.5549 to 0.6248 | -0.1352 | -0.1538 to -0.1166 |
| last_item_cosine alone | 0.2297 | 0.2128 to 0.2472 | -0.4948 | -0.5327 to -0.4577 |
| ranker without window_count | 0.6630 | 0.6281 to 0.6994 | -0.0615 | -0.0802 to -0.0431 |
| ranker without vector_score | 0.6898 | 0.6507 to 0.7301 | -0.0347 | -0.0472 to -0.0226 |
| ranker taught by customers with one order | 0.6440 | 0.6115 to 0.6770 | -0.0805 | -0.1022 to -0.0599 |
| ranker taught by those with several | 0.7253 | 0.6862 to 0.7655 | +0.0008 | -0.0058 to +0.0075 |
| requests with one order weigh three times | 0.7203 | 0.6822 to 0.7596 | -0.0042 | -0.0126 to +0.0040 |
| each request weighs the same | 0.7165 | 0.6776 to 0.7574 | -0.0080 | -0.0163 to +0.0002 |
| u · v as a z-score | 0.7198 | 0.6824 to 0.7591 | -0.0046 | -0.0140 to +0.0050 |
| products of u · v and window_count with the length | 0.7270 | 0.6878 to 0.7676 | +0.0025 | -0.0049 to +0.0100 |
| the same ranker, user vectors of length 0.4 | 0.6898 | 0.6501 to 0.7306 | -0.0347 | -0.0470 to -0.0226 |
| the same ranker, user vectors of length 0.87 | 0.7050 | 0.6657 to 0.7455 | -0.0194 | -0.0300 to -0.0092 |
| the same ranker, user vectors of length 1.63 | 0.7281 | 0.6891 to 0.7683 | +0.0036 | -0.0039 to +0.0110 |
| the same ranker, user vectors of length 2.5 | 0.7148 | 0.6772 to 0.7535 | -0.0097 | -0.0210 to +0.0017 |
| the same ranker, user vectors of length 4 | 0.6630 | 0.6296 to 0.6973 | -0.0615 | -0.0813 to -0.0419 |
| user vector at length 1 | 0.7243 | 0.6864 to 0.7640 | -0.0002 | -0.0093 to +0.0091 |
| length 1, one order weighs three times | 0.7207 | 0.6827 to 0.7594 | -0.0038 | -0.0144 to +0.0066 |
| length 1, taught by one order | 0.6795 | 0.6438 to 0.7163 | -0.0450 | -0.0599 to -0.0301 |
| before D140, relevance weighs 0.8 | 0.7296 | 0.6909 to 0.7701 | +0.0051 | -0.0019 to +0.0119 |
| before D140, relevance weighs 0.9 | 0.7380 | 0.6988 to 0.7792 | +0.0135 | +0.0029 to +0.0242 |
| before D140, relevance weighs 1.0 | 0.7433 | 0.7044 to 0.7839 | +0.0188 | +0.0053 to +0.0325 |
| length 1, relevance weighs 0.8 | 0.7329 | 0.6952 to 0.7725 | +0.0085 | -0.0027 to +0.0195 |
| length 1, relevance weighs 0.9 | 0.7351 | 0.6968 to 0.7750 | +0.0106 | -0.0036 to +0.0246 |
| length 1, relevance weighs 1.0 | 0.7272 | 0.6896 to 0.7663 | +0.0027 | -0.0148 to +0.0204 |

## User vector at length 1, by the lines of the history and the age of the one order

| customers with | | requests | before | at length 1 |
|---|---|---:|---:|---:|
| one order | 1 to 5 lines | 91 | 0.2967 | 0.3736 |
| one order | 6 to 19 lines | 274 | 0.4599 | 0.5657 |
| one order | 20 to 49 lines | 265 | 0.7623 | 0.8792 |
| one order | 50 to 199 lines | 71 | 1.0000 | 0.9296 |
| several orders | 1 to 5 lines | 61 | 0.1803 | 0.1967 |
| several orders | 6 to 19 lines | 289 | 0.2803 | 0.3183 |
| several orders | 20 to 49 lines | 812 | 0.5357 | 0.5517 |
| several orders | 50 to 199 lines | 2300 | 0.6991 | 0.6970 |
| several orders | 200 to 500 lines | 1243 | 1.0274 | 1.0105 |
| one order | 0 to 30 days old | 171 | 0.4094 | 0.5263 |
| one order | 30 to 60 days old | 110 | 0.5909 | 0.7909 |
| one order | 60 to 120 days old | 119 | 0.7143 | 0.7983 |
| one order | 120 to 240 days old | 179 | 0.7207 | 0.7709 |
| one order | 240 to 366 days old | 124 | 0.6774 | 0.6855 |
