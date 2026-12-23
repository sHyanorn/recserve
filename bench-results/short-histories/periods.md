# Right items of ten in earlier periods of three shops

`short_histories.py periods` at f209d12, against a0093b9. A request for each customer who buys in the 28 days from a period's start. Right is an item bought in them and never before. 95% intervals over 10,000 draws of the customers, each with all of their periods, seed 42. D found the cause, T tried the change, F was read once after it.

## `uci`

D, 6 periods, customers with one order: 743 requests of 743 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.6218 | 0.5505 to 0.6972 |  |  |
| user vector at length 1 alone | 0.7052 | 0.6326 to 0.7793 | +0.0834 | +0.0471 to +0.1184 |
| no rerank alone | 0.6931 | 0.6137 to 0.7753 | +0.0713 | +0.0363 to +0.1077 |
| both, D140 | 0.8102 | 0.7281 to 0.8950 | +0.1884 | +0.1252 to +0.2544 |
| best sellers | 0.6245 | 0.5518 to 0.6999 | +0.0027 | -0.0525 to +0.0579 |
| implicit BM25, setting 1 | 0.7725 | 0.6891 to 0.8600 | +0.1507 | +0.0471 to +0.2530 |
| implicit ALS, setting 2 | 0.8116 | 0.7322 to 0.8923 | +0.1898 | +0.0929 to +0.2867 |

D, 6 periods, customers with several orders: 4,733 requests of 2,158 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.7245 | 0.6858 to 0.7645 |  |  |
| user vector at length 1 alone | 0.7243 | 0.6864 to 0.7640 | -0.0002 | -0.0093 to +0.0091 |
| no rerank alone | 0.7433 | 0.7044 to 0.7839 | +0.0188 | +0.0053 to +0.0325 |
| both, D140 | 0.7272 | 0.6896 to 0.7663 | +0.0027 | -0.0148 to +0.0204 |
| best sellers | 0.5878 | 0.5520 to 0.6252 | -0.1367 | -0.1596 to -0.1146 |
| implicit BM25, setting 1 | 0.4783 | 0.4490 to 0.5087 | -0.2461 | -0.2875 to -0.2056 |
| implicit ALS, setting 2 | 0.4733 | 0.4475 to 0.4994 | -0.2512 | -0.2909 to -0.2121 |

T, 5 periods, customers with one order: 601 requests of 601 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.5424 | 0.4725 to 0.6140 |  |  |
| user vector at length 1 alone | 0.6522 | 0.5774 to 0.7304 | +0.1098 | +0.0732 to +0.1481 |
| no rerank alone | 0.5973 | 0.5191 to 0.6789 | +0.0549 | +0.0283 to +0.0832 |
| both, D140 | 0.7820 | 0.6955 to 0.8719 | +0.2396 | +0.1814 to +0.2995 |
| best sellers | 0.5691 | 0.4958 to 0.6456 | +0.0266 | -0.0349 to +0.0882 |
| implicit BM25, setting 1 | 0.7637 | 0.6722 to 0.8602 | +0.2213 | +0.1248 to +0.3195 |
| implicit ALS, setting 2 | 0.8253 | 0.7354 to 0.9185 | +0.2829 | +0.1880 to +0.3777 |

T, 5 periods, customers with several orders: 3,585 requests of 1,852 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.6600 | 0.6207 to 0.7005 |  |  |
| user vector at length 1 alone | 0.6798 | 0.6413 to 0.7200 | +0.0198 | +0.0092 to +0.0304 |
| no rerank alone | 0.6921 | 0.6528 to 0.7332 | +0.0321 | +0.0183 to +0.0457 |
| both, D140 | 0.7199 | 0.6811 to 0.7607 | +0.0600 | +0.0405 to +0.0794 |
| best sellers | 0.5166 | 0.4813 to 0.5523 | -0.1434 | -0.1706 to -0.1171 |
| implicit BM25, setting 1 | 0.5272 | 0.4934 to 0.5623 | -0.1328 | -0.1741 to -0.0925 |
| implicit ALS, setting 2 | 0.5166 | 0.4859 to 0.5476 | -0.1434 | -0.1845 to -0.1027 |

F, 4 periods, customers with one order: 397 requests of 397 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.7985 | 0.6826 to 0.9169 |  |  |
| user vector at length 1 alone | 0.8463 | 0.7305 to 0.9647 | +0.0479 | -0.0050 to +0.1008 |
| no rerank alone | 0.8816 | 0.7607 to 1.0050 | +0.0831 | +0.0252 to +0.1411 |
| both, D140 | 1.0101 | 0.8866 to 1.1360 | +0.2116 | +0.1209 to +0.2997 |
| best sellers | 0.6499 | 0.5542 to 0.7481 | -0.1486 | -0.2494 to -0.0479 |
| implicit BM25, setting 1 | 0.9169 | 0.7834 to 1.0579 | +0.1184 | -0.0227 to +0.2620 |
| implicit ALS, setting 2 | 0.8892 | 0.7707 to 1.0126 | +0.0907 | -0.0353 to +0.2142 |

F, 4 periods, customers with several orders: 2,453 requests of 1,449 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.6327 | 0.5900 to 0.6752 |  |  |
| user vector at length 1 alone | 0.6319 | 0.5897 to 0.6742 | -0.0008 | -0.0132 to +0.0115 |
| no rerank alone | 0.6885 | 0.6438 to 0.7335 | +0.0558 | +0.0347 to +0.0777 |
| both, D140 | 0.6845 | 0.6404 to 0.7291 | +0.0518 | +0.0274 to +0.0771 |
| best sellers | 0.4558 | 0.4196 to 0.4925 | -0.1769 | -0.2094 to -0.1437 |
| implicit BM25, setting 1 | 0.5597 | 0.5183 to 0.6007 | -0.0730 | -0.1199 to -0.0253 |
| implicit ALS, setting 2 | 0.5561 | 0.5175 to 0.5965 | -0.0766 | -0.1227 to -0.0296 |

T and F, 9 periods, customers with one order: 998 requests of 998 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.6443 | 0.5822 to 0.7094 |  |  |
| user vector at length 1 alone | 0.7295 | 0.6643 to 0.7956 | +0.0852 | +0.0541 to +0.1162 |
| no rerank alone | 0.7104 | 0.6433 to 0.7816 | +0.0661 | +0.0371 to +0.0952 |
| both, D140 | 0.8727 | 0.8006 to 0.9469 | +0.2285 | +0.1784 to +0.2786 |
| best sellers | 0.6012 | 0.5441 to 0.6623 | -0.0431 | -0.0972 to +0.0130 |
| implicit BM25, setting 1 | 0.8246 | 0.7495 to 0.9058 | +0.1804 | +0.0992 to +0.2635 |
| implicit ALS, setting 2 | 0.8507 | 0.7776 to 0.9269 | +0.2064 | +0.1302 to +0.2836 |

T and F, 9 periods, customers with several orders: 6,038 requests of 2,205 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.6489 | 0.6177 to 0.6813 |  |  |
| user vector at length 1 alone | 0.6603 | 0.6297 to 0.6927 | +0.0114 | +0.0035 to +0.0195 |
| no rerank alone | 0.6906 | 0.6584 to 0.7238 | +0.0417 | +0.0290 to +0.0544 |
| both, D140 | 0.7055 | 0.6738 to 0.7379 | +0.0566 | +0.0409 to +0.0729 |
| best sellers | 0.4919 | 0.4645 to 0.5206 | -0.1570 | -0.1785 to -0.1360 |
| implicit BM25, setting 1 | 0.5404 | 0.5119 to 0.5696 | -0.1085 | -0.1416 to -0.0763 |
| implicit ALS, setting 2 | 0.5326 | 0.5067 to 0.5585 | -0.1163 | -0.1485 to -0.0853 |

## `electronics`

D, 1 period, customers with one order: 4,699 requests of 4,699 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0647 | 0.0572 to 0.0724 |  |  |
| user vector at length 1 alone | 0.0638 | 0.0564 to 0.0715 | -0.0009 | -0.0030 to +0.0013 |
| no rerank alone | 0.0645 | 0.0570 to 0.0721 | -0.0002 | -0.0045 to +0.0040 |
| both, D140 | 0.0632 | 0.0560 to 0.0707 | -0.0015 | -0.0060 to +0.0030 |
| best sellers | 0.0653 | 0.0579 to 0.0730 | +0.0006 | -0.0036 to +0.0049 |
| implicit BM25, setting 1 | 0.0272 | 0.0221 to 0.0328 | -0.0375 | -0.0455 to -0.0296 |
| implicit ALS, setting 2 | 0.0277 | 0.0230 to 0.0328 | -0.0370 | -0.0453 to -0.0289 |

D, 1 period, customers with several orders: 6,270 requests of 6,270 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0691 | 0.0622 to 0.0759 |  |  |
| user vector at length 1 alone | 0.0687 | 0.0619 to 0.0756 | -0.0003 | -0.0027 to +0.0021 |
| no rerank alone | 0.0659 | 0.0592 to 0.0727 | -0.0032 | -0.0070 to +0.0005 |
| both, D140 | 0.0678 | 0.0611 to 0.0748 | -0.0013 | -0.0053 to +0.0026 |
| best sellers | 0.0702 | 0.0632 to 0.0772 | +0.0011 | -0.0030 to +0.0053 |
| implicit BM25, setting 1 | 0.0276 | 0.0233 to 0.0321 | -0.0415 | -0.0491 to -0.0338 |
| implicit ALS, setting 2 | 0.0306 | 0.0262 to 0.0352 | -0.0384 | -0.0461 to -0.0308 |

T, 1 period, customers with one order: 3,138 requests of 3,138 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0567 | 0.0484 to 0.0653 |  |  |
| user vector at length 1 alone | 0.0567 | 0.0484 to 0.0653 | +0.0000 | -0.0025 to +0.0025 |
| no rerank alone | 0.0545 | 0.0465 to 0.0628 | -0.0022 | -0.0051 to +0.0003 |
| both, D140 | 0.0554 | 0.0472 to 0.0641 | -0.0013 | -0.0051 to +0.0025 |
| best sellers | 0.0456 | 0.0382 to 0.0532 | -0.0112 | -0.0159 to -0.0067 |
| implicit BM25, setting 1 | 0.0178 | 0.0124 to 0.0236 | -0.0389 | -0.0481 to -0.0296 |
| implicit ALS, setting 2 | 0.0264 | 0.0207 to 0.0328 | -0.0303 | -0.0398 to -0.0204 |

T, 1 period, customers with several orders: 2,739 requests of 2,739 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0675 | 0.0577 to 0.0781 |  |  |
| user vector at length 1 alone | 0.0701 | 0.0602 to 0.0807 | +0.0026 | -0.0007 to +0.0058 |
| no rerank alone | 0.0679 | 0.0581 to 0.0785 | +0.0004 | -0.0033 to +0.0044 |
| both, D140 | 0.0686 | 0.0584 to 0.0792 | +0.0011 | -0.0037 to +0.0058 |
| best sellers | 0.0551 | 0.0464 to 0.0646 | -0.0124 | -0.0186 to -0.0062 |
| implicit BM25, setting 1 | 0.0215 | 0.0157 to 0.0281 | -0.0460 | -0.0573 to -0.0343 |
| implicit ALS, setting 2 | 0.0329 | 0.0259 to 0.0402 | -0.0347 | -0.0464 to -0.0234 |

F, 1 period, customers with one order: 5,195 requests of 5,195 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0454 | 0.0395 to 0.0518 |  |  |
| user vector at length 1 alone | 0.0462 | 0.0402 to 0.0526 | +0.0008 | -0.0006 to +0.0021 |
| no rerank alone | 0.0527 | 0.0468 to 0.0593 | +0.0073 | +0.0037 to +0.0110 |
| both, D140 | 0.0529 | 0.0468 to 0.0595 | +0.0075 | +0.0038 to +0.0114 |
| best sellers | 0.0443 | 0.0387 to 0.0500 | -0.0012 | -0.0060 to +0.0037 |
| implicit BM25, setting 1 | 0.0229 | 0.0187 to 0.0275 | -0.0225 | -0.0295 to -0.0160 |
| implicit ALS, setting 2 | 0.0275 | 0.0229 to 0.0322 | -0.0179 | -0.0252 to -0.0108 |

F, 1 period, customers with several orders: 5,323 requests of 5,323 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0455 | 0.0395 to 0.0515 |  |  |
| user vector at length 1 alone | 0.0462 | 0.0402 to 0.0524 | +0.0008 | -0.0011 to +0.0026 |
| no rerank alone | 0.0573 | 0.0502 to 0.0648 | +0.0118 | +0.0079 to +0.0160 |
| both, D140 | 0.0575 | 0.0505 to 0.0648 | +0.0120 | +0.0079 to +0.0162 |
| best sellers | 0.0479 | 0.0417 to 0.0547 | +0.0024 | -0.0026 to +0.0075 |
| implicit BM25, setting 1 | 0.0265 | 0.0218 to 0.0316 | -0.0190 | -0.0261 to -0.0116 |
| implicit ALS, setting 2 | 0.0336 | 0.0286 to 0.0389 | -0.0118 | -0.0190 to -0.0047 |

T and F, 2 periods, customers with one order: 8,333 requests of 8,333 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0497 | 0.0448 to 0.0547 |  |  |
| user vector at length 1 alone | 0.0502 | 0.0451 to 0.0552 | +0.0005 | -0.0007 to +0.0017 |
| no rerank alone | 0.0534 | 0.0484 to 0.0586 | +0.0037 | +0.0012 to +0.0062 |
| both, D140 | 0.0539 | 0.0488 to 0.0590 | +0.0042 | +0.0014 to +0.0070 |
| best sellers | 0.0448 | 0.0403 to 0.0494 | -0.0049 | -0.0084 to -0.0014 |
| implicit BM25, setting 1 | 0.0210 | 0.0175 to 0.0246 | -0.0287 | -0.0342 to -0.0233 |
| implicit ALS, setting 2 | 0.0271 | 0.0235 to 0.0308 | -0.0226 | -0.0283 to -0.0169 |

T and F, 2 periods, customers with several orders: 8,062 requests of 7,109 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.0530 | 0.0477 to 0.0586 |  |  |
| user vector at length 1 alone | 0.0543 | 0.0489 to 0.0600 | +0.0014 | -0.0004 to +0.0031 |
| no rerank alone | 0.0609 | 0.0549 to 0.0673 | +0.0079 | +0.0050 to +0.0109 |
| both, D140 | 0.0613 | 0.0554 to 0.0676 | +0.0083 | +0.0052 to +0.0115 |
| best sellers | 0.0504 | 0.0451 to 0.0559 | -0.0026 | -0.0066 to +0.0014 |
| implicit BM25, setting 1 | 0.0248 | 0.0211 to 0.0288 | -0.0282 | -0.0346 to -0.0217 |
| implicit ALS, setting 2 | 0.0334 | 0.0292 to 0.0376 | -0.0196 | -0.0260 to -0.0134 |

## `cosmetics`

D, 1 period, customers with one order: 2,943 requests of 2,943 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.2667 | 0.2470 to 0.2871 |  |  |
| user vector at length 1 alone | 0.2644 | 0.2443 to 0.2847 | -0.0024 | -0.0095 to +0.0048 |
| no rerank alone | 0.2650 | 0.2443 to 0.2861 | -0.0017 | -0.0099 to +0.0068 |
| both, D140 | 0.2752 | 0.2545 to 0.2963 | +0.0085 | -0.0014 to +0.0183 |
| best sellers | 0.2480 | 0.2283 to 0.2688 | -0.0187 | -0.0306 to -0.0071 |
| implicit BM25, setting 1 | 0.1339 | 0.1176 to 0.1505 | -0.1329 | -0.1583 to -0.1077 |
| implicit ALS, setting 2 | 0.1529 | 0.1359 to 0.1702 | -0.1138 | -0.1373 to -0.0900 |

D, 1 period, customers with several orders: 2,525 requests of 2,525 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.2772 | 0.2547 to 0.3002 |  |  |
| user vector at length 1 alone | 0.2832 | 0.2606 to 0.3061 | +0.0059 | -0.0024 to +0.0143 |
| no rerank alone | 0.2855 | 0.2626 to 0.3085 | +0.0083 | -0.0024 to +0.0194 |
| both, D140 | 0.2812 | 0.2582 to 0.3042 | +0.0040 | -0.0083 to +0.0162 |
| best sellers | 0.2840 | 0.2602 to 0.3073 | +0.0067 | -0.0079 to +0.0218 |
| implicit BM25, setting 1 | 0.1323 | 0.1133 to 0.1533 | -0.1450 | -0.1747 to -0.1145 |
| implicit ALS, setting 2 | 0.1572 | 0.1394 to 0.1754 | -0.1200 | -0.1473 to -0.0923 |

F, 1 period, customers with one order: 3,640 requests of 3,640 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.3277 | 0.3071 to 0.3481 |  |  |
| user vector at length 1 alone | 0.3272 | 0.3066 to 0.3478 | -0.0005 | -0.0071 to +0.0060 |
| no rerank alone | 0.3179 | 0.2978 to 0.3374 | -0.0099 | -0.0187 to -0.0011 |
| both, D140 | 0.3261 | 0.3060 to 0.3459 | -0.0016 | -0.0110 to +0.0080 |
| best sellers | 0.3346 | 0.3132 to 0.3555 | +0.0069 | -0.0038 to +0.0173 |
| implicit BM25, setting 1 | 0.1212 | 0.1071 to 0.1360 | -0.2066 | -0.2313 to -0.1819 |
| implicit ALS, setting 2 | 0.1915 | 0.1745 to 0.2091 | -0.1363 | -0.1602 to -0.1115 |

F, 1 period, customers with several orders: 1,729 requests of 1,729 customers

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| recserve before D140 | 0.3302 | 0.3008 to 0.3603 |  |  |
| user vector at length 1 alone | 0.3279 | 0.2973 to 0.3592 | -0.0023 | -0.0127 to +0.0081 |
| no rerank alone | 0.3331 | 0.3036 to 0.3626 | +0.0029 | -0.0110 to +0.0168 |
| both, D140 | 0.3308 | 0.3013 to 0.3603 | +0.0006 | -0.0133 to +0.0145 |
| best sellers | 0.3285 | 0.2979 to 0.3603 | -0.0017 | -0.0185 to +0.0145 |
| implicit BM25, setting 1 | 0.1388 | 0.1180 to 0.1608 | -0.1914 | -0.2273 to -0.1550 |
| implicit ALS, setting 2 | 0.2024 | 0.1781 to 0.2285 | -0.1278 | -0.1643 to -0.0908 |
