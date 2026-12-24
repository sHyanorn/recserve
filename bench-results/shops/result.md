# recserve beside Gorse, implicit and the best sellers

The test period of docs/registration/shop-comparison.md, at 61afdf77fd8037c171501ff2b829a60a2dc23f5d. The rows named recserve are 0.3.0.

## uci

Right items among the ten, those the customer had not bought before:

| system | setting | several orders, 1221 customers | one order, 188 customers | none, 184 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 2 | 0.4917 (0.4461 to 0.5386) | 0.7926 (0.6418 to 0.9557) | 0.8424 (0.6739 to 1.0217) | 1: 0.4873, 2: 0.5020, 3: 0.4857 |
| best | 1 | 0.5815 (0.5274 to 0.6364) | 0.7447 (0.6064 to 0.8936) | 0.8424 (0.6739 to 1.0217) | 1: 0.5815 |
| bm25 | 1 | 0.4259 (0.3817 to 0.4734) | 0.7340 (0.5745 to 0.9043) | 0.8424 (0.6739 to 1.0217) | 1: 0.4259 |
| gorse | 6 | 0.4685 (0.4242 to 0.5141) | 0.7961 (0.6507 to 0.9486) | 0.8424 (0.6739 to 1.0217) | 1: 0.4431, 2: 0.5037, 3: 0.4586 |
| recserve | 1 | 0.6033 (0.5520 to 0.6547) | 0.7128 (0.5691 to 0.8670) | 0.8424 (0.6739 to 1.0217) | 1: 0.5987, 2: 0.6085, 3: 0.6028 |
| recserve-0.4.0 | 1 | 0.5992 (0.5479 to 0.6506) | 0.7057 (0.5567 to 0.8635) | 0.8424 (0.6739 to 1.0217) | 1: 0.5954, 2: 0.6020, 3: 0.6003 |
| recserve-0.5.0-candidate | 1 | 0.7578 (0.6981 to 0.8187) | 0.8493 (0.6879 to 1.0266) | 0.8424 (0.6739 to 1.0217) | 1: 0.7535, 2: 0.7674, 3: 0.7527 |
| sequence | 3 | 0.5763 (0.5236 to 0.6287) | 0.6755 (0.5284 to 0.8333) | 0.8424 (0.6739 to 1.0217) | 1: 0.5741, 2: 0.5758, 3: 0.5790 |

| | over | customers with | difference | 95% | ratio | 95% |
|---|---|---|---:|---|---:|---|
| sequence 3 | als 2 | several orders | +0.0846 | 0.0213 to 0.1491 | 1.172 | 1.0412 to 1.3230 |
| sequence 3 | als 2 | one order | -0.1170 | -0.2926 to 0.0532 | 0.852 | 0.6653 to 1.0727 |
| sequence 3 | best 1 | several orders | -0.0052 | -0.0480 to 0.0390 | 0.991 | 0.9202 to 1.0701 |
| sequence 3 | best 1 | one order | -0.0691 | -0.2021 to 0.0603 | 0.907 | 0.7434 to 1.0876 |
| sequence 3 | bm25 1 | several orders | +0.1504 | 0.0868 to 0.2149 | 1.353 | 1.1927 to 1.5413 |
| sequence 3 | bm25 1 | one order | -0.0585 | -0.2482 to 0.1330 | 0.920 | 0.7037 to 1.2094 |
| sequence 3 | gorse 6 | several orders | +0.1078 | 0.0524 to 0.1641 | 1.230 | 1.1073 to 1.3683 |
| sequence 3 | gorse 6 | one order | -0.1206 | -0.2730 to 0.0284 | 0.849 | 0.6831 to 1.0390 |
| sequence 3 | recserve 1 | several orders | -0.0270 | -0.0535 to -0.0011 | 0.955 | 0.9119 to 0.9982 |
| sequence 3 | recserve 1 | one order | -0.0372 | -0.0975 to 0.0230 | 0.948 | 0.8650 to 1.0324 |
| sequence 3 | recserve-0.4.0 1 | several orders | -0.0229 | -0.0497 to 0.0030 | 0.962 | 0.9184 to 1.0051 |
| sequence 3 | recserve-0.4.0 1 | one order | -0.0301 | -0.0887 to 0.0266 | 0.957 | 0.8775 to 1.0376 |
| sequence 3 | recserve-0.5.0-candidate 1 | several orders | -0.1815 | -0.2285 to -0.1346 | 0.760 | 0.7076 to 0.8158 |
| sequence 3 | recserve-0.5.0-candidate 1 | one order | -0.1738 | -0.3174 to -0.0408 | 0.795 | 0.6596 to 0.9484 |
| recserve 1 | als 2 | several orders | +0.1117 | 0.0532 to 0.1709 | 1.227 | 1.1029 to 1.3684 |
| recserve 1 | als 2 | one order | -0.0798 | -0.2483 to 0.0869 | 0.899 | 0.7171 to 1.1225 |
| recserve 1 | best 1 | several orders | +0.0218 | -0.0227 to 0.0677 | 1.038 | 0.9624 to 1.1230 |
| recserve 1 | best 1 | one order | -0.0319 | -0.1613 to 0.0922 | 0.957 | 0.7983 to 1.1364 |
| recserve 1 | bm25 1 | several orders | +0.1775 | 0.1179 to 0.2364 | 1.417 | 1.2604 to 1.5981 |
| recserve 1 | bm25 1 | one order | -0.0213 | -0.2074 to 0.1649 | 0.971 | 0.7532 to 1.2667 |
| recserve 1 | gorse 6 | several orders | +0.1349 | 0.0824 to 0.1870 | 1.288 | 1.1676 to 1.4200 |
| recserve 1 | gorse 6 | one order | -0.0833 | -0.2323 to 0.0621 | 0.895 | 0.7296 to 1.0877 |
| recserve 1 | recserve-0.4.0 1 | several orders | +0.0041 | -0.0041 to 0.0123 | 1.007 | 0.9934 to 1.0206 |
| recserve 1 | recserve-0.4.0 1 | one order | +0.0071 | -0.0142 to 0.0284 | 1.010 | 0.9806 to 1.0427 |
| recserve 1 | recserve-0.5.0-candidate 1 | several orders | -0.1545 | -0.1966 to -0.1133 | 0.796 | 0.7481 to 0.8446 |
| recserve 1 | recserve-0.5.0-candidate 1 | one order | -0.1365 | -0.2713 to -0.0089 | 0.839 | 0.7083 to 0.9882 |
| recserve-0.4.0 1 | recserve 1 | several orders | -0.0041 | -0.0123 to 0.0041 | 0.993 | 0.9798 to 1.0067 |
| recserve-0.4.0 1 | recserve 1 | one order | -0.0071 | -0.0284 to 0.0142 | 0.990 | 0.9591 to 1.0198 |
| recserve-0.5.0-candidate 1 | recserve 1 | several orders | +0.1545 | 0.1133 to 0.1966 | 1.256 | 1.1840 to 1.3368 |
| recserve-0.5.0-candidate 1 | recserve 1 | one order | +0.1365 | 0.0089 to 0.2713 | 1.192 | 1.0119 to 1.4118 |

sequence 3 over recserve 1 by seed, customers with several orders: 1: 0.959, 2: 0.946, 3: 0.961.

The same with bought items allowed and counted. Gorse ran once for this table and three times for the one above:

| system | setting | several orders, 1221 customers | one order, 188 customers | none, 184 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 2 | 2.0693 (1.9593 to 2.1829) | 1.6259 (1.3777 to 1.8883) | 0.8424 (0.6739 to 1.0217) | 1: 2.0581, 2: 2.0778, 3: 2.0721 |
| best | 1 | 1.1106 (1.0360 to 1.1827) | 0.8883 (0.7287 to 1.0532) | 0.8424 (0.6739 to 1.0217) | 1: 1.1106 |
| bm25 | 1 | 2.2195 (2.0942 to 2.3448) | 1.5532 (1.2926 to 1.8351) | 0.8424 (0.6739 to 1.0217) | 1: 2.2195 |
| gorse | 6 | 1.5839 (1.4889 to 1.6839) | 1.0904 (0.9096 to 1.2819) | 0.8424 (0.6739 to 1.0217) | 1: 1.5839 |
| recserve | 1 | 1.9154 (1.8277 to 2.0057) | 1.1489 (0.9805 to 1.3262) | 0.8424 (0.6739 to 1.0217) | 1: 1.9189, 2: 1.9165, 3: 1.9107 |
| sequence | 3 | 1.8695 (1.7819 to 1.9577) | 1.1684 (1.0017 to 1.3440) | 0.8424 (0.6739 to 1.0217) | 1: 1.8665, 2: 1.8714, 3: 1.8706 |

## cosmetics

Right items among the ten, those the customer had not bought before:

| system | setting | several orders, 4345 customers | one order, 3371 customers | none, 17347 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 3 | 0.2329 (0.2177 to 0.2486) | 0.2393 (0.2209 to 0.2579) | 0.2183 (0.2099 to 0.2267) | 1: 0.2343, 2: 0.2311, 3: 0.2334 |
| best | 1 | 0.2308 (0.2152 to 0.2467) | 0.2278 (0.2100 to 0.2462) | 0.2183 (0.2099 to 0.2267) | 1: 0.2308 |
| bm25 | 6 | 0.2157 (0.1979 to 0.2336) | 0.2338 (0.2127 to 0.2554) | 0.2183 (0.2099 to 0.2267) | 1: 0.2157 |
| gorse | 5 | 0.2866 (0.2688 to 0.3050) | 0.2883 (0.2678 to 0.3097) | 0.2183 (0.2099 to 0.2267) | 1: 0.2856, 2: 0.2856, 3: 0.2886 |
| recserve | 1 | 0.2572 (0.2416 to 0.2731) | 0.2522 (0.2341 to 0.2710) | 0.2183 (0.2099 to 0.2267) | 1: 0.2580, 2: 0.2575, 3: 0.2562 |
| recserve | 6 | 0.2895 (0.2725 to 0.3066) | 0.2674 (0.2487 to 0.2863) | 0.2183 (0.2099 to 0.2267) | 1: 0.2907, 2: 0.2937, 3: 0.2840 |
| recserve-0.4.0 | 1 | 0.2582 (0.2422 to 0.2742) | 0.2518 (0.2336 to 0.2707) | 0.2183 (0.2099 to 0.2267) | 1: 0.2541, 2: 0.2591, 3: 0.2612 |
| recserve-0.5.0-candidate | 1 | 0.2644 (0.2484 to 0.2806) | 0.2737 (0.2549 to 0.2934) | 0.2183 (0.2099 to 0.2267) | 1: 0.2614, 2: 0.2633, 3: 0.2686 |
| sequence | 1 | 0.2589 (0.2442 to 0.2739) | 0.2740 (0.2573 to 0.2911) | 0.2183 (0.2099 to 0.2267) | 1: 0.2608, 2: 0.2568, 3: 0.2591 |

| | over | customers with | difference | 95% | ratio | 95% |
|---|---|---|---:|---|---:|---|
| sequence 1 | als 3 | several orders | +0.0260 | 0.0107 to 0.0414 | 1.112 | 1.0443 to 1.1845 |
| sequence 1 | als 3 | one order | +0.0347 | 0.0176 to 0.0517 | 1.145 | 1.0699 to 1.2267 |
| sequence 1 | best 1 | several orders | +0.0281 | 0.0147 to 0.0421 | 1.122 | 1.0613 to 1.1891 |
| sequence 1 | best 1 | one order | +0.0462 | 0.0292 to 0.0627 | 1.203 | 1.1224 to 1.2894 |
| sequence 1 | bm25 6 | several orders | +0.0433 | 0.0233 to 0.0634 | 1.201 | 1.1013 to 1.3132 |
| sequence 1 | bm25 6 | one order | +0.0402 | 0.0182 to 0.0615 | 1.172 | 1.0724 to 1.2826 |
| sequence 1 | gorse 5 | several orders | -0.0277 | -0.0417 to -0.0143 | 0.903 | 0.8603 to 0.9481 |
| sequence 1 | gorse 5 | one order | -0.0143 | -0.0310 to 0.0021 | 0.950 | 0.8973 to 1.0074 |
| sequence 1 | recserve 1 | several orders | +0.0017 | -0.0115 to 0.0150 | 1.007 | 0.9568 to 1.0602 |
| sequence 1 | recserve 1 | one order | +0.0219 | 0.0058 to 0.0375 | 1.087 | 1.0224 to 1.1550 |
| sequence 1 | recserve 6 | several orders | -0.0305 | -0.0428 to -0.0183 | 0.895 | 0.8561 to 0.9347 |
| sequence 1 | recserve 6 | one order | +0.0066 | -0.0075 to 0.0206 | 1.025 | 0.9728 to 1.0801 |
| sequence 1 | recserve-0.4.0 1 | several orders | +0.0008 | -0.0124 to 0.0143 | 1.003 | 0.9535 to 1.0570 |
| sequence 1 | recserve-0.4.0 1 | one order | +0.0222 | 0.0063 to 0.0379 | 1.088 | 1.0239 to 1.1571 |
| sequence 1 | recserve-0.5.0-candidate 1 | several orders | -0.0055 | -0.0183 to 0.0076 | 0.979 | 0.9329 to 1.0296 |
| sequence 1 | recserve-0.5.0-candidate 1 | one order | +0.0003 | -0.0144 to 0.0148 | 1.001 | 0.9486 to 1.0567 |
| recserve 6 | als 3 | several orders | +0.0565 | 0.0413 to 0.0717 | 1.243 | 1.1714 to 1.3188 |
| recserve 6 | als 3 | one order | +0.0281 | 0.0084 to 0.0484 | 1.117 | 1.0333 to 1.2130 |
| recserve 6 | best 1 | several orders | +0.0586 | 0.0466 to 0.0710 | 1.254 | 1.1965 to 1.3174 |
| recserve 6 | best 1 | one order | +0.0396 | 0.0281 to 0.0509 | 1.174 | 1.1205 to 1.2311 |
| recserve 6 | bm25 6 | several orders | +0.0738 | 0.0526 to 0.0948 | 1.342 | 1.2294 to 1.4667 |
| recserve 6 | bm25 6 | one order | +0.0336 | 0.0084 to 0.0589 | 1.144 | 1.0338 to 1.2697 |
| recserve 6 | gorse 5 | several orders | +0.0028 | -0.0105 to 0.0161 | 1.010 | 0.9642 to 1.0575 |
| recserve 6 | gorse 5 | one order | -0.0210 | -0.0387 to -0.0026 | 0.927 | 0.8698 to 0.9907 |
| recserve 6 | recserve 1 | several orders | +0.0322 | 0.0213 to 0.0430 | 1.125 | 1.0813 to 1.1705 |
| recserve 6 | recserve 1 | one order | +0.0152 | 0.0052 to 0.0253 | 1.060 | 1.0204 to 1.1036 |
| recserve 6 | recserve-0.4.0 1 | several orders | +0.0313 | 0.0203 to 0.0421 | 1.121 | 1.0771 to 1.1670 |
| recserve 6 | recserve-0.4.0 1 | one order | +0.0156 | 0.0055 to 0.0260 | 1.062 | 1.0213 to 1.1061 |
| recserve 6 | recserve-0.5.0-candidate 1 | several orders | +0.0250 | 0.0138 to 0.0362 | 1.095 | 1.0514 to 1.1402 |
| recserve 6 | recserve-0.5.0-candidate 1 | one order | -0.0063 | -0.0176 to 0.0049 | 0.977 | 0.9373 to 1.0184 |
| recserve-0.4.0 1 | recserve 1 | several orders | +0.0009 | -0.0012 to 0.0030 | 1.004 | 0.9955 to 1.0118 |
| recserve-0.4.0 1 | recserve 1 | one order | -0.0004 | -0.0027 to 0.0018 | 0.998 | 0.9893 to 1.0073 |
| recserve-0.5.0-candidate 1 | recserve 1 | several orders | +0.0072 | -0.0007 to 0.0152 | 1.028 | 0.9973 to 1.0603 |
| recserve-0.5.0-candidate 1 | recserve 1 | one order | +0.0216 | 0.0114 to 0.0317 | 1.085 | 1.0444 to 1.1280 |

sequence 1 over recserve 6 by seed, customers with several orders: 1: 0.897, 2: 0.875, 3: 0.912.

The same with bought items allowed and counted. Gorse ran once for this table and three times for the one above:

| system | setting | several orders, 4345 customers | one order, 3371 customers | none, 17347 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 3 | 0.5584 (0.5330 to 0.5847) | 0.3894 (0.3643 to 0.4153) | 0.2183 (0.2099 to 0.2267) | 1: 0.5636, 2: 0.5524, 3: 0.5593 |
| best | 1 | 0.3335 (0.3144 to 0.3530) | 0.2569 (0.2379 to 0.2768) | 0.2183 (0.2099 to 0.2267) | 1: 0.3335 |
| bm25 | 6 | 0.7809 (0.7441 to 0.8180) | 0.5461 (0.5105 to 0.5835) | 0.2183 (0.2099 to 0.2267) | 1: 0.7809 |
| gorse | 5 | 0.4357 (0.4124 to 0.4594) | 0.3563 (0.3325 to 0.3812) | 0.2183 (0.2099 to 0.2267) | 1: 0.4357 |
| recserve | 6 | 0.7435 (0.7129 to 0.7745) | 0.4970 (0.4692 to 0.5254) | 0.2183 (0.2099 to 0.2267) | 1: 0.7445, 2: 0.7473, 3: 0.7386 |
| sequence | 1 | 0.7272 (0.6974 to 0.7579) | 0.5119 (0.4841 to 0.5403) | 0.2183 (0.2099 to 0.2267) | 1: 0.7328, 2: 0.7213, 3: 0.7275 |

## electronics

Right items among the ten, those the customer had not bought before:

| system | setting | several orders, 4568 customers | one order, 5313 customers | none, 39941 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 3 | 0.0459 (0.0401 to 0.0517) | 0.0354 (0.0309 to 0.0402) | 0.0598 (0.0574 to 0.0622) | 1: 0.0473, 2: 0.0451, 3: 0.0453 |
| best | 1 | 0.0458 (0.0390 to 0.0528) | 0.0418 (0.0361 to 0.0474) | 0.0598 (0.0574 to 0.0622) | 1: 0.0458 |
| bm25 | 6 | 0.0431 (0.0363 to 0.0499) | 0.0318 (0.0265 to 0.0371) | 0.0598 (0.0574 to 0.0622) | 1: 0.0431 |
| gorse | 1 | 0.0452 (0.0387 to 0.0520) | 0.0325 (0.0277 to 0.0374) | 0.0040 (0.0034 to 0.0046) | 1: 0.0453, 2: 0.0447, 3: 0.0455 |
| recserve | 1 | 0.0541 (0.0472 to 0.0614) | 0.0418 (0.0364 to 0.0474) | 0.0598 (0.0574 to 0.0622) | 1: 0.0539, 2: 0.0545, 3: 0.0541 |
| recserve-0.4.0 | 1 | 0.0544 (0.0474 to 0.0617) | 0.0415 (0.0361 to 0.0472) | 0.0598 (0.0574 to 0.0622) | 1: 0.0543, 2: 0.0549, 3: 0.0539 |
| recserve-0.5.0-candidate | 1 | 0.0552 (0.0484 to 0.0626) | 0.0437 (0.0383 to 0.0494) | 0.0598 (0.0574 to 0.0622) | 1: 0.0543, 2: 0.0558, 3: 0.0556 |
| sequence | 3 | 0.0558 (0.0494 to 0.0626) | 0.0406 (0.0354 to 0.0459) | 0.0598 (0.0574 to 0.0622) | 1: 0.0554, 2: 0.0549, 3: 0.0571 |

| | over | customers with | difference | 95% | ratio | 95% |
|---|---|---|---:|---|---:|---|
| sequence 3 | als 3 | several orders | +0.0099 | 0.0033 to 0.0168 | 1.216 | 1.0664 to 1.3959 |
| sequence 3 | als 3 | one order | +0.0051 | -0.0003 to 0.0105 | 1.145 | 0.9931 to 1.3185 |
| sequence 3 | best 1 | several orders | +0.0101 | 0.0039 to 0.0165 | 1.220 | 1.0773 to 1.3949 |
| sequence 3 | best 1 | one order | -0.0012 | -0.0068 to 0.0043 | 0.971 | 0.8473 to 1.1121 |
| sequence 3 | bm25 6 | several orders | +0.0127 | 0.0047 to 0.0209 | 1.294 | 1.0991 to 1.5444 |
| sequence 3 | bm25 6 | one order | +0.0088 | 0.0029 to 0.0147 | 1.276 | 1.0829 to 1.5183 |
| sequence 3 | gorse 1 | several orders | +0.0107 | 0.0042 to 0.0173 | 1.236 | 1.0848 to 1.4212 |
| sequence 3 | gorse 1 | one order | +0.0081 | 0.0029 to 0.0135 | 1.249 | 1.0807 to 1.4580 |
| sequence 3 | recserve 1 | several orders | +0.0017 | -0.0039 to 0.0076 | 1.031 | 0.9310 to 1.1513 |
| sequence 3 | recserve 1 | one order | -0.0012 | -0.0062 to 0.0038 | 0.971 | 0.8608 to 1.0952 |
| sequence 3 | recserve-0.4.0 1 | several orders | +0.0015 | -0.0041 to 0.0074 | 1.027 | 0.9286 to 1.1451 |
| sequence 3 | recserve-0.4.0 1 | one order | -0.0009 | -0.0060 to 0.0040 | 0.977 | 0.8648 to 1.1046 |
| sequence 3 | recserve-0.5.0-candidate 1 | several orders | +0.0006 | -0.0043 to 0.0056 | 1.011 | 0.9257 to 1.1086 |
| sequence 3 | recserve-0.5.0-candidate 1 | one order | -0.0031 | -0.0075 to 0.0013 | 0.928 | 0.8355 to 1.0306 |
| recserve 1 | als 3 | several orders | +0.0082 | 0.0009 to 0.0157 | 1.180 | 1.0181 to 1.3684 |
| recserve 1 | als 3 | one order | +0.0063 | 0.0003 to 0.0124 | 1.179 | 1.0088 to 1.3759 |
| recserve 1 | best 1 | several orders | +0.0084 | 0.0040 to 0.0128 | 1.183 | 1.0830 to 1.3011 |
| recserve 1 | best 1 | one order | +0.0000 | -0.0035 to 0.0037 | 1.000 | 0.9180 to 1.0924 |
| recserve 1 | bm25 6 | several orders | +0.0110 | 0.0024 to 0.0199 | 1.255 | 1.0504 to 1.5148 |
| recserve 1 | bm25 6 | one order | +0.0100 | 0.0033 to 0.0167 | 1.314 | 1.0940 to 1.5890 |
| recserve 1 | gorse 1 | several orders | +0.0090 | 0.0042 to 0.0138 | 1.199 | 1.0881 to 1.3237 |
| recserve 1 | gorse 1 | one order | +0.0093 | 0.0040 to 0.0148 | 1.286 | 1.1126 to 1.4976 |
| recserve 1 | recserve-0.4.0 1 | several orders | -0.0002 | -0.0009 to 0.0004 | 0.996 | 0.9830 to 1.0081 |
| recserve 1 | recserve-0.4.0 1 | one order | +0.0003 | -0.0003 to 0.0008 | 1.006 | 0.9939 to 1.0190 |
| recserve 1 | recserve-0.5.0-candidate 1 | several orders | -0.0011 | -0.0046 to 0.0025 | 0.980 | 0.9182 to 1.0458 |
| recserve 1 | recserve-0.5.0-candidate 1 | one order | -0.0019 | -0.0049 to 0.0010 | 0.956 | 0.8908 to 1.0236 |
| recserve-0.4.0 1 | recserve 1 | several orders | +0.0002 | -0.0004 to 0.0009 | 1.004 | 0.9920 to 1.0173 |
| recserve-0.4.0 1 | recserve 1 | one order | -0.0003 | -0.0008 to 0.0003 | 0.994 | 0.9814 to 1.0062 |
| recserve-0.5.0-candidate 1 | recserve 1 | several orders | +0.0011 | -0.0025 to 0.0046 | 1.020 | 0.9562 to 1.0891 |
| recserve-0.5.0-candidate 1 | recserve 1 | one order | +0.0019 | -0.0010 to 0.0049 | 1.047 | 0.9769 to 1.1226 |

sequence 3 over recserve 1 by seed, customers with several orders: 1: 1.028, 2: 1.008, 3: 1.057.

The same with bought items allowed and counted. Gorse ran once for this table and three times for the one above:

| system | setting | several orders, 4568 customers | one order, 5313 customers | none, 39941 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 3 | 0.1033 (0.0934 to 0.1134) | 0.0568 (0.0504 to 0.0633) | 0.0598 (0.0574 to 0.0622) | 1: 0.1040, 2: 0.1040, 3: 0.1018 |
| best | 1 | 0.0528 (0.0455 to 0.0604) | 0.0446 (0.0390 to 0.0504) | 0.0598 (0.0574 to 0.0622) | 1: 0.0528 |
| bm25 | 6 | 0.1432 (0.1296 to 0.1576) | 0.0631 (0.0555 to 0.0706) | 0.0598 (0.0574 to 0.0622) | 1: 0.1432 |
| gorse | 1 | 0.0455 (0.0390 to 0.0523) | 0.0324 (0.0275 to 0.0373) | 0.0040 (0.0034 to 0.0046) | 1: 0.0455 |
| recserve | 1 | 0.1451 (0.1329 to 0.1575) | 0.0706 (0.0633 to 0.0780) | 0.0598 (0.0574 to 0.0622) | 1: 0.1456, 2: 0.1443, 3: 0.1456 |
| sequence | 3 | 0.1465 (0.1343 to 0.1586) | 0.0715 (0.0641 to 0.0789) | 0.0598 (0.0574 to 0.0622) | 1: 0.1469, 2: 0.1458, 3: 0.1467 |

The registered rule says: keep.

Sequence models and BM25 had been scored on a part of uci's test period before, by others (the amendments). On the other sets alone the rule says: undecided.

## How the run went

The lines above are the program's own. This section was added after the read.

The program was started once, at 2026-12-23T23:58:08Z, and ended without an error at 2026-12-24T09:19:13Z. No answer was made a second time. Gorse was started four times on each set, three for the main table and one for the table with bought items allowed, and no start was repeated. A second script, which shares no code with `shops.py`, counted the right items again from the order lines and the answers. The number of customers in each group, every mean and the ratio of the primary contrast came out the same. Its own draws of the customers gave the interval of that ratio to within 0.008.

Seconds from the input's rows to the last answer, on 4 CPUs. They are those of the main table's runs, the lowest and the highest where a row has more than one. The sequence model's do not hold its training, which is in the last line.

| | `uci` | `cosmetics` | `electronics` |
|---|---:|---:|---:|
| best sellers | under 1 | 6 | 3 |
| implicit BM25 | 1 | 22 | 10 |
| implicit ALS | 3 | 27 to 31 | 21 to 22 |
| Gorse | 260 to 307 | 947 to 1,061 | 4,914 to 5,210 |
| recserve 0.3.0, setting 1 | 33 to 34 | 110 to 126 | 72 to 82 |
| recserve 0.3.0, setting 6 | | 271 to 297 | |
| recserve 0.4.0 | 35 to 41 | 117 to 121 | 68 to 72 |
| recserve, the candidate of 0.5.0 | 37 to 46 | 130 to 138 | 88 to 92 |
| recserve 0.3.0 with the sequence model | 43 to 49 | 236 to 259 | 160 to 165 |
| the sequence model's training, on an RTX 4090 | 168 to 222 | 486 to 606 | 180 to 216 |

## Where another system beat recserve 0.3.0

Section 8 of the registration asks for this. The figures use the program's own functions and draws. Those marked with a star are not in its tables. Each is the difference in right items, the other system less recserve, where the interval excludes 0.

| Set | Bought items | Customers with | Other system | recserve's setting | Difference | 95% |
|---|---|---|---|---:|---:|---|
| `cosmetics` | left out | one order | Gorse 5 | 6, chosen | +0.0210 | 0.0026 to 0.0387 |
| `cosmetics` | left out | several orders | Gorse 5 | 1, README's | +0.0294* | 0.0149 to 0.0443 |
| `cosmetics` | left out | one order | Gorse 5 | 1, README's | +0.0362* | 0.0160 to 0.0559 |
| `uci` | allowed | several orders | implicit BM25 1 | 1, both | +0.3041* | 0.2072 to 0.4019 |
| `uci` | allowed | one order | implicit BM25 1 | 1, both | +0.4043* | 0.1844 to 0.6383 |
| `uci` | allowed | several orders | implicit ALS 2 | 1, both | +0.1540* | 0.0541 to 0.2563 |
| `uci` | allowed | one order | implicit ALS 2 | 1, both | +0.4770* | 0.2695 to 0.6897 |
| `cosmetics` | allowed | several orders | implicit BM25 6 | 6, chosen | +0.0374* | 0.0104 to 0.0648 |
| `cosmetics` | allowed | one order | implicit BM25 6 | 6, chosen | +0.0491* | 0.0240 to 0.0746 |

The sequence model is recserve with other vectors, so it is left out here. Its differences are in the tables above.
