# recserve beside TIFU-KNN and UP-CF

`baskets.py table` at bb08af79, by the rule of docs/DECISIONS.md, D382, which was pushed at bb08af7923c02ae340ac85a202dc79c1f8217f6a before anything was counted. Right items of ten, or of five, for each customer who came back; recserve is 0.7.0. 95% intervals over 10,000 draws of the customers of a large shop and of the shops of a small cell. In bold: recserve finds fewer for certain. All of these days had been read before. recserve is here without the rule of seven customers (D420, D422), which came into 0.7.0 later, so ten of any kind and ten new ones differ somewhat from what the released 0.7.0 finds.

**By the rule recserve does not hold.**

## ten of any kind

The upper end that leaves out 0.17% of the draws decides, for 58 changes.

| orders of | who bought an own item again | shops | requests | recserve | TIFU-KNN | recserve over it | TIFU-KNN, one setting | recserve over it | UP-CF | recserve over it | UP-CF, one setting | recserve over it | GP-TopFreq | list a | list c | best sellers |
|---|---|---:|---:|---:|---:|---|---:|---|---:|---|---:|---|---:|---:|---:|---:|
| X5 | the whole shop | 10 | 190,127 | 3.1408 | 3.0523 | +2.9% (+2.8% to +3.0%) |  |  | 3.0667 | +2.4% (+2.3% to +2.5%) |  |  | 2.9562 | 3.0459 | 3.1431 | 1.8541 |
| Ta-Feng | the whole shop | 1 | 13,255 | 0.9770 | 0.9539 | +2.4% (+1.4% to +3.5%) |  |  | 0.9369 | +4.3% (+3.2% to +5.4%) |  |  | 0.8223 | 0.9172 | 0.9418 | 0.3302 |
| uci | the whole shop | 1 | 2,467 | 2.7912 | 2.6413 | +5.7% (+3.8% to +7.6%) |  |  | 2.5910 | +7.7% (+5.6% to +9.9%) |  |  | 2.4049 | 2.6121 | 2.7426 | 1.0004 |
| electronics | the whole shop | 1 | 17,970 | 0.1349 | 0.1192 | +13.2% (+10.4% to +16.2%) |  |  | 0.1214 | +11.2% (+8.7% to +13.8%) |  |  | 0.1236 | 0.1234 | 0.1239 | 0.0502 |
| cosmetics | the whole shop | 1 | 15,235 | 0.8746 | 0.7585 | +15.3% (+14.0% to +16.6%) |  |  | 0.7697 | +13.6% (+12.3% to +14.9%) |  |  | 0.6839 | 0.7693 | 0.8139 | 0.3242 |
| X5 | 50 or more | 150 | 167,902 | 3.0731 | 3.0282 | +1.5% (+1.3% to +1.7%) | 3.0332 | +1.3% (+1.1% to +1.5%) | 3.0409 | +1.1% (+0.9% to +1.2%) | 3.0250 | +1.6% (+1.4% to +1.8%) | 2.9428 | 3.0412 | 3.0980 | 1.8561 |
| Ta-Feng | 10 to 49 | 60 | 8,400 | 0.8695 | 0.9014 | **-3.5% (-5.7% to -1.3%)** | 0.9815 | **-11.4% (-13.1% to -9.8%)** | 0.8732 | -0.4% (-2.8% to +2.0%) | 0.8920 | -2.5% (-4.4% to -0.7%) | 0.8258 | 0.8831 | 0.8563 | 0.2424 |
| Ta-Feng | 50 or more | 90 | 69,548 | 0.9159 | 0.9290 | -1.4% (-2.6% to -0.2%) | 0.9665 | **-5.2% (-6.4% to -4.2%)** | 0.9064 | +1.0% (-0.0% to +2.1%) | 0.9026 | +1.5% (+0.4% to +2.5%) | 0.8149 | 0.9003 | 0.8867 | 0.3044 |
| uci | 50 or more | 119 | 17,399 | 2.6398 | 2.5801 | +2.3% (+1.4% to +3.2%) | 2.4573 | +7.4% (+6.3% to +8.5%) | 2.5192 | +4.8% (+3.8% to +5.7%) | 2.4741 | +6.7% (+5.6% to +7.7%) | 2.4012 | 2.5666 | 2.6403 | 0.9291 |
| electronics | 1 to 9 | 52 | 3,666 | 0.1143 | 0.1015 | +12.6% (+6.8% to +19.0%) | 0.0985 | +16.1% (+9.4% to +23.7%) | 0.0987 | +15.7% (+8.4% to +23.5%) | 0.1017 | +12.3% (+5.5% to +20.6%) | 0.1113 | 0.1110 | 0.1116 | 0.0349 |
| cosmetics | 10 to 49 | 68 | 8,092 | 0.6886 | 0.7006 | -1.7% (-4.0% to +0.6%) | 0.6539 | +5.3% (+2.8% to +7.6%) | 0.6657 | +3.4% (+0.5% to +6.6%) | 0.6885 | +0.0% (-2.5% to +2.3%) | 0.6640 | 0.7206 | 0.7105 | 0.2947 |
| marketplace | 1 to 9 | 203 | 10,075 | 0.3287 | 0.3274 | +0.4% (-1.7% to +2.5%) | 0.3239 | +1.5% (-0.6% to +3.6%) | 0.3026 | +8.6% (+5.9% to +11.4%) | 0.3036 | +8.3% (+5.7% to +10.9%) | 0.3125 | 0.3139 | 0.3125 | 0.2174 |
| marketplace | 10 to 49 | 466 | 42,046 | 0.3733 | 0.3642 | +2.5% (+1.6% to +3.3%) | 0.3661 | +2.0% (+1.2% to +2.8%) | 0.3400 | +9.8% (+8.7% to +10.9%) | 0.3385 | +10.3% (+9.3% to +11.3%) | 0.3622 | 0.3637 | 0.3630 | 0.2499 |
| marketplace | 50 or more | 39 | 14,680 | 0.3901 | 0.3739 | +4.3% (+2.8% to +5.9%) | 0.3745 | +4.1% (+2.6% to +5.6%) | 0.3609 | +8.1% (+6.6% to +9.7%) | 0.3524 | +10.7% (+8.8% to +12.6%) | 0.3796 | 0.3813 | 0.3808 | 0.2704 |
| megamarket | 1 to 9 | 177 | 11,248 | 0.3185 | 0.3205 | -0.6% (-2.9% to +1.7%) | 0.3340 | **-4.7% (-6.6% to -2.7%)** | 0.3113 | +2.3% (-0.2% to +4.8%) | 0.3268 | -2.6% (-4.7% to -0.4%) | 0.3345 | 0.3345 | 0.3305 | 0.0225 |
| megamarket | 10 to 49 | 474 | 115,474 | 0.3311 | 0.3297 | +0.4% (-0.2% to +1.1%) | 0.3344 | -1.0% (-1.6% to -0.4%) | 0.3228 | +2.6% (+1.8% to +3.3%) | 0.3337 | -0.8% (-1.4% to -0.1%) | 0.3370 | 0.3396 | 0.3347 | 0.0300 |
| megamarket | 50 or more | 40 | 40,416 | 0.3382 | 0.3327 | +1.6% (+0.6% to +2.6%) | 0.3353 | +0.8% (-0.1% to +1.9%) | 0.3328 | +1.6% (+0.3% to +3.0%) | 0.3381 | +0.0% (-1.0% to +1.1%) | 0.3355 | 0.3419 | 0.3379 | 0.0357 |

Fewer for certain: Ta-Feng, 10 to 49: TIFU-KNN, -3.5%; Ta-Feng, 10 to 49: TIFU-KNN, one setting, -11.4%; Ta-Feng, 50 or more: TIFU-KNN, one setting, -5.2%; megamarket, 1 to 9: TIFU-KNN, one setting, -4.7%.

## ten new ones

The upper end that leaves out 0.17% of the draws decides, for 58 changes.

| orders of | who bought an own item again | shops | requests | recserve | TIFU-KNN | recserve over it | TIFU-KNN, one setting | recserve over it | UP-CF | recserve over it | UP-CF, one setting | recserve over it | GP-TopFreq | list a | list c | best sellers |
|---|---|---:|---:|---:|---:|---|---:|---|---:|---|---:|---|---:|---:|---:|---:|
| X5 | the whole shop | 10 | 190,127 | 0.8330 | 0.7873 | +5.8% (+5.4% to +6.2%) |  |  | 0.8222 | +1.3% (+1.0% to +1.6%) |  |  |  |  |  | 0.7845 |
| Ta-Feng | the whole shop | 1 | 13,255 | 0.2648 | 0.3126 | **-15.3% (-17.7% to -12.9%)** |  |  | 0.2954 | **-10.4% (-12.4% to -8.2%)** |  |  |  |  |  | 0.2204 |
| uci | the whole shop | 1 | 2,467 | 0.8176 | 0.5063 | +61.5% (+51.3% to +72.9%) |  |  | 0.5983 | +36.7% (+28.7% to +45.5%) |  |  |  |  |  | 0.5817 |
| electronics | the whole shop | 1 | 17,970 | 0.0643 | 0.0423 | +51.7% (+42.1% to +62.6%) |  |  | 0.0525 | +22.3% (+16.4% to +28.5%) |  |  |  |  |  | 0.0460 |
| cosmetics | the whole shop | 1 | 15,235 | 0.3464 | 0.2393 | +44.8% (+40.8% to +49.0%) |  |  | 0.3266 | +6.0% (+4.0% to +8.1%) |  |  |  |  |  | 0.2668 |
| X5 | 50 or more | 150 | 167,902 | 0.7986 | 0.7743 | +3.1% (+2.6% to +3.7%) | 0.7590 | +5.2% (+4.7% to +5.8%) | 0.7780 | +2.7% (+2.1% to +3.2%) | 0.7620 | +4.8% (+4.3% to +5.3%) |  |  |  | 0.7758 |
| Ta-Feng | 10 to 49 | 60 | 8,400 | 0.2374 | 0.2810 | **-15.5% (-20.9% to -9.6%)** | 0.2808 | **-15.5% (-20.1% to -10.7%)** | 0.1705 | +39.2% (+26.9% to +53.4%) | 0.1304 | +82.1% (+65.5% to +100.2%) |  |  |  | 0.1651 |
| Ta-Feng | 50 or more | 90 | 69,548 | 0.2346 | 0.2862 | **-18.0% (-19.9% to -16.1%)** | 0.2907 | **-19.3% (-21.2% to -17.4%)** | 0.2596 | **-9.6% (-13.0% to -5.9%)** | 0.2336 | +0.4% (-3.0% to +4.5%) |  |  |  | 0.1973 |
| uci | 50 or more | 119 | 17,399 | 0.6275 | 0.3673 | +70.9% (+63.7% to +78.1%) | 0.2956 | +112.3% (+101.8% to +122.5%) | 0.4585 | +36.9% (+31.7% to +42.5%) | 0.4408 | +42.4% (+36.3% to +48.6%) |  |  |  | 0.4672 |
| electronics | 1 to 9 | 52 | 3,666 | 0.0363 | 0.0235 | +54.7% (+25.0% to +96.4%) | 0.0213 | +70.5% (+34.1% to +120.4%) | 0.0243 | +49.4% (+19.6% to +86.1%) | 0.0243 | +49.4% (+18.9% to +88.5%) |  |  |  | 0.0303 |
| cosmetics | 10 to 49 | 68 | 8,092 | 0.2572 | 0.2638 | -2.5% (-7.0% to +2.1%) | 0.1324 | +94.3% (+76.4% to +113.6%) | 0.2284 | +12.6% (+7.1% to +18.6%) | 0.2232 | +15.2% (+9.5% to +21.3%) |  |  |  | 0.2371 |
| marketplace | 1 to 9 | 203 | 10,075 | 0.1579 | 0.1464 | +7.9% (+4.0% to +12.1%) | 0.1512 | +4.5% (+0.5% to +8.5%) | 0.1203 | +31.3% (+24.9% to +38.1%) | 0.1225 | +28.9% (+22.5% to +35.8%) |  |  |  | 0.1427 |
| marketplace | 10 to 49 | 466 | 42,046 | 0.1750 | 0.1668 | +4.9% (+3.0% to +6.8%) | 0.1668 | +4.9% (+3.1% to +6.8%) | 0.1360 | +28.7% (+25.7% to +31.8%) | 0.1366 | +28.1% (+25.2% to +31.2%) |  |  |  | 0.1682 |
| marketplace | 50 or more | 39 | 14,680 | 0.1928 | 0.1755 | +9.9% (+7.4% to +12.5%) | 0.1776 | +8.6% (+5.8% to +11.5%) | 0.1634 | +18.0% (+14.3% to +21.8%) | 0.1611 | +19.7% (+16.0% to +23.3%) |  |  |  | 0.1849 |
| megamarket | 1 to 9 | 177 | 11,248 | 0.0194 | 0.0094 | +105.7% (+65.4% to +162.5%) | 0.0174 | +11.2% (-5.3% to +30.5%) | 0.0127 | +52.4% (+25.8% to +87.4%) | 0.0115 | +69.0% (+38.3% to +110.6%) |  |  |  | 0.0092 |
| megamarket | 10 to 49 | 474 | 115,474 | 0.0308 | 0.0211 | +46.0% (+37.5% to +55.0%) | 0.0081 | +281.7% (+250.5% to +316.3%) | 0.0198 | +55.2% (+47.1% to +63.9%) | 0.0195 | +58.2% (+50.0% to +66.6%) |  |  |  | 0.0215 |
| megamarket | 50 or more | 40 | 40,416 | 0.0485 | 0.0154 | +215.4% (+166.6% to +281.9%) | 0.0178 | +173.3% (+141.9% to +212.9%) | 0.0369 | +31.7% (+19.2% to +44.7%) | 0.0355 | +36.7% (+24.6% to +49.0%) |  |  |  | 0.0294 |

Fewer for certain: Ta-Feng, the whole shop: TIFU-KNN, -15.3%; Ta-Feng, the whole shop: UP-CF, -10.4%; Ta-Feng, 10 to 49: TIFU-KNN, -15.5%; Ta-Feng, 10 to 49: TIFU-KNN, one setting, -15.5%; Ta-Feng, 50 or more: TIFU-KNN, -18.0%; Ta-Feng, 50 or more: TIFU-KNN, one setting, -19.3%; Ta-Feng, 50 or more: UP-CF, -9.6%.

## the first five own ones

The upper end that leaves out 0.17% of the draws decides, for 58 changes.

| orders of | who bought an own item again | shops | requests | recserve | TIFU-KNN | recserve over it | TIFU-KNN, one setting | recserve over it | UP-CF | recserve over it | UP-CF, one setting | recserve over it | GP-TopFreq | list a | list c | best sellers |
|---|---|---:|---:|---:|---:|---|---:|---|---:|---|---:|---|---:|---:|---:|---:|
| X5 | the whole shop | 10 | 190,127 | 1.9215 | 1.9867 | **-3.3% (-3.4% to -3.1%)** |  |  | 1.9879 | **-3.3% (-3.5% to -3.2%)** |  |  | 1.9214 | 1.9796 | 2.0154 | 1.5008 |
| Ta-Feng | the whole shop | 1 | 13,255 | 0.5335 | 0.6179 | **-13.7% (-15.1% to -12.3%)** |  |  | 0.6074 | **-12.2% (-13.6% to -10.8%)** |  |  | 0.5336 | 0.6003 | 0.6108 | 0.4696 |
| uci | the whole shop | 1 | 2,467 | 1.3697 | 1.5249 | **-10.2% (-12.5% to -7.8%)** |  |  | 1.4730 | **-7.0% (-9.6% to -4.4%)** |  |  | 1.3851 | 1.5209 | 1.5845 | 1.3032 |
| electronics | the whole shop | 1 | 17,970 | 0.0800 | 0.0811 | -1.4% (-2.9% to +0.2%) |  |  | 0.0797 | +0.3% (-1.5% to +2.0%) |  |  | 0.0800 | 0.0777 | 0.0796 | 0.0764 |
| cosmetics | the whole shop | 1 | 15,235 | 0.4509 | 0.5395 | **-16.4% (-17.8% to -15.0%)** |  |  | 0.5298 | **-14.9% (-16.3% to -13.4%)** |  |  | 0.4509 | 0.5258 | 0.5716 | 0.4450 |
| X5 | 50 or more | 150 | 167,902 | 1.9164 | 1.9727 | **-2.9% (-3.0% to -2.7%)** | 1.9793 | **-3.2% (-3.4% to -3.0%)** | 1.9798 | **-3.2% (-3.4% to -3.0%)** | 1.9763 | **-3.0% (-3.2% to -2.9%)** | 1.9162 | 1.9765 | 1.9866 | 1.4884 |
| Ta-Feng | 10 to 49 | 60 | 8,400 | 0.5393 | 0.5654 | **-4.6% (-6.7% to -2.6%)** | 0.5969 | **-9.7% (-10.9% to -8.4%)** | 0.5750 | **-6.2% (-8.9% to -3.4%)** | 0.5919 | **-8.9% (-10.9% to -6.9%)** | 0.5394 | 0.5770 | 0.5626 | 0.4218 |
| Ta-Feng | 50 or more | 90 | 69,548 | 0.5326 | 0.5898 | **-9.7% (-10.7% to -8.7%)** | 0.5975 | **-10.9% (-11.4% to -10.4%)** | 0.5985 | **-11.0% (-11.7% to -10.3%)** | 0.6021 | **-11.6% (-12.2% to -10.9%)** | 0.5328 | 0.5950 | 0.5704 | 0.4418 |
| uci | 50 or more | 119 | 17,399 | 1.3605 | 1.4970 | **-9.1% (-9.9% to -8.4%)** | 1.4848 | **-8.4% (-9.2% to -7.6%)** | 1.4434 | **-5.7% (-6.7% to -4.8%)** | 1.4454 | **-5.9% (-6.7% to -5.0%)** | 1.3881 | 1.4973 | 1.5154 | 1.2207 |
| electronics | 1 to 9 | 52 | 3,666 | 0.0816 | 0.0791 | +3.1% (-0.4% to +7.4%) | 0.0810 | +0.7% (-1.3% to +2.5%) | 0.0788 | +3.5% (+0.3% to +6.5%) | 0.0761 | +7.2% (+2.5% to +12.2%) | 0.0816 | 0.0805 | 0.0799 | 0.0747 |
| cosmetics | 10 to 49 | 68 | 8,092 | 0.4378 | 0.4750 | **-7.8% (-10.3% to -5.1%)** | 0.4727 | **-7.4% (-9.4% to -5.4%)** | 0.4721 | **-7.3% (-9.8% to -4.3%)** | 0.4737 | **-7.6% (-9.9% to -5.1%)** | 0.4378 | 0.4868 | 0.4848 | 0.4003 |
| marketplace | 1 to 9 | 203 | 10,075 | 0.1997 | 0.2018 | -1.0% (-2.3% to +0.3%) | 0.2028 | -1.5% (-2.6% to -0.4%) | 0.1981 | +0.8% (-0.8% to +2.6%) | 0.1984 | +0.7% (-0.8% to +2.1%) | 0.1997 | 0.2021 | 0.1974 | 0.1902 |
| marketplace | 10 to 49 | 466 | 42,046 | 0.2253 | 0.2280 | **-1.2% (-1.8% to -0.6%)** | 0.2287 | **-1.5% (-2.0% to -1.0%)** | 0.2238 | +0.7% (-0.1% to +1.4%) | 0.2253 | +0.0% (-0.6% to +0.6%) | 0.2253 | 0.2276 | 0.2258 | 0.2155 |
| marketplace | 50 or more | 39 | 14,680 | 0.2227 | 0.2267 | -1.8% (-2.9% to -0.6%) | 0.2265 | **-1.7% (-2.5% to -0.9%)** | 0.2216 | +0.5% (-1.1% to +2.2%) | 0.2232 | -0.2% (-1.4% to +1.0%) | 0.2226 | 0.2257 | 0.2257 | 0.2173 |
| megamarket | 1 to 9 | 177 | 11,248 | 0.2372 | 0.2336 | +1.5% (-0.3% to +3.5%) | 0.2398 | -1.1% (-2.2% to +0.0%) | 0.2178 | +8.9% (+5.9% to +12.0%) | 0.2305 | +2.9% (+0.5% to +5.3%) | 0.2372 | 0.2382 | 0.2355 | 0.1931 |
| megamarket | 10 to 49 | 474 | 115,474 | 0.2429 | 0.2371 | +2.5% (+1.8% to +3.1%) | 0.2432 | -0.1% (-0.5% to +0.3%) | 0.2288 | +6.2% (+5.3% to +7.1%) | 0.2387 | +1.8% (+1.1% to +2.5%) | 0.2430 | 0.2448 | 0.2411 | 0.2014 |
| megamarket | 50 or more | 40 | 40,416 | 0.2396 | 0.2367 | +1.2% (+0.0% to +2.5%) | 0.2406 | -0.4% (-1.3% to +0.5%) | 0.2343 | +2.3% (+0.7% to +3.8%) | 0.2393 | +0.1% (-1.2% to +1.4%) | 0.2396 | 0.2451 | 0.2395 | 0.2087 |

Fewer for certain: X5, the whole shop: TIFU-KNN, -3.3%; X5, the whole shop: UP-CF, -3.3%; Ta-Feng, the whole shop: TIFU-KNN, -13.7%; Ta-Feng, the whole shop: UP-CF, -12.2%; uci, the whole shop: TIFU-KNN, -10.2%; uci, the whole shop: UP-CF, -7.0%; cosmetics, the whole shop: TIFU-KNN, -16.4%; cosmetics, the whole shop: UP-CF, -14.9%; X5, 50 or more: TIFU-KNN, -2.9%; X5, 50 or more: TIFU-KNN, one setting, -3.2%; X5, 50 or more: UP-CF, -3.2%; X5, 50 or more: UP-CF, one setting, -3.0%; Ta-Feng, 10 to 49: TIFU-KNN, -4.6%; Ta-Feng, 10 to 49: TIFU-KNN, one setting, -9.7%; Ta-Feng, 10 to 49: UP-CF, -6.2%; Ta-Feng, 10 to 49: UP-CF, one setting, -8.9%; Ta-Feng, 50 or more: TIFU-KNN, -9.7%; Ta-Feng, 50 or more: TIFU-KNN, one setting, -10.9%; Ta-Feng, 50 or more: UP-CF, -11.0%; Ta-Feng, 50 or more: UP-CF, one setting, -11.6%; uci, 50 or more: TIFU-KNN, -9.1%; uci, 50 or more: TIFU-KNN, one setting, -8.4%; uci, 50 or more: UP-CF, -5.7%; uci, 50 or more: UP-CF, one setting, -5.9%; cosmetics, 10 to 49: TIFU-KNN, -7.8%; cosmetics, 10 to 49: TIFU-KNN, one setting, -7.4%; cosmetics, 10 to 49: UP-CF, -7.3%; cosmetics, 10 to 49: UP-CF, one setting, -7.6%; marketplace, 10 to 49: TIFU-KNN, -1.2%; marketplace, 10 to 49: TIFU-KNN, one setting, -1.5%; marketplace, 50 or more: TIFU-KNN, one setting, -1.7%.

## The settings that the 28 days before chose

| shop, judged period | count | best sellers | TIFU-KNN | UP-CF |
|---|---|---|---|---|
| X5-5, 1 | ten of any kind | days 3 | k 300, alpha 0.3, m 1, within 1, between 0.5, worded False | r 25, q 5, alpha 1 |
| X5-5, 1 | ten new ones | days 56 | k 900, alpha 0.5, m 3, within 0.9, between 0.3, worded False | r 5, q 5, alpha 1 |
| X5-5, 1 | the first five own ones | days 1 | k 300, alpha 0.3, m 15, within 0.8, between 0.9, worded True | r 25, q 5, alpha 1 |
| X5-6, 1 | ten of any kind | days 2 | k 300, alpha 0.3, m 1, within 1, between 0.5, worded False | r 0, q 5, alpha 1 |
| X5-6, 1 | ten new ones | days 2 | k 2700, alpha 0.5, m 3, within 0.9, between 0.3, worded False | r 5, q 5, alpha 0.75 |
| X5-6, 1 | the first five own ones | days 1 | k 100, alpha 0.3, m 7, within 1, between 0.9, worded True | r 0, q 5, alpha 1 |
| X5-7, 1 | ten of any kind | days 2 | k 300, alpha 0.3, m 15, within 1, between 1, worded False | r 0, q 5, alpha 1 |
| X5-7, 1 | ten new ones | days 28 | k 300, alpha 0.5, m 15, within 0.9, between 0.7, worded True | r 5, q 5, alpha 0.75 |
| X5-7, 1 | the first five own ones | days 2 | k 900, alpha 0.3, m 3, within 0.9, between 0.7, worded True | r 25, q 5, alpha 1 |
| X5-8, 1 | ten of any kind | days 3 | k 900, alpha 0.3, m 1, within 1, between 0.5, worded False | r 0, q 5, alpha 1 |
| X5-8, 1 | ten new ones | days 28 | k 300, alpha 0.5, m 3, within 0.9, between 0.7, worded False | r 5, q 5, alpha 0.75 |
| X5-8, 1 | the first five own ones | days 1 | k 300, alpha 0.3, m 7, within 0.9, between 0.9, worded True | r 25, q 5, alpha 0.75 |
| X5-9, 1 | ten of any kind | days 1 | k 100, alpha 0.3, m 7, within 1, between 0.9, worded True | r 0, q 5, alpha 1 |
| X5-9, 1 | ten new ones | days 28 | k 300, alpha 0.5, m 3, within 0.8, between 0.9, worded False | r 5, q 5, alpha 0.75 |
| X5-9, 1 | the first five own ones | days 1 | k 100, alpha 0.3, m 31, within 0.9, between 1, worded True | r 0, q 5, alpha 1 |
| X5-10, 1 | ten of any kind | days 7 | k 300, alpha 0.3, m 1, within 1, between 0.5, worded False | r 0, q 5, alpha 1 |
| X5-10, 1 | ten new ones | days 2 | k 2700, alpha 0.5, m 7, within 0.9, between 0.7, worded False | r 5, q 5, alpha 0.75 |
| X5-10, 1 | the first five own ones | days 1 | k 30, alpha 0.3, m 31, within 0.9, between 1, worded True | r 0, q 5, alpha 0.75 |
| X5-11, 1 | ten of any kind | days 1 | k 900, alpha 0.7, m 1, within 1, between 0.5, worded False | r 0, q 5, alpha 0.75 |
| X5-11, 1 | ten new ones | days 28 | k 300, alpha 0.5, m 31, within 0.9, between 0.9, worded True | r 5, q 5, alpha 0.75 |
| X5-11, 1 | the first five own ones | days 1 | k 900, alpha 0.3, m 7, within 1, between 0.9, worded False | r 0, q 5, alpha 0.5 |
| X5-12, 1 | ten of any kind | days 2 | k 100, alpha 0.3, m 1, within 1, between 0.5, worded False | r 0, q 5, alpha 0.75 |
| X5-12, 1 | ten new ones | days 28 | k 300, alpha 0.5, m 7, within 0.9, between 1, worded False | r 5, q 5, alpha 0.75 |
| X5-12, 1 | the first five own ones | days 1 | k 900, alpha 0.7, m 31, within 0.9, between 1, worded True | r 0, q 5, alpha 0.5 |
| X5-13, 1 | ten of any kind | days 2 | k 30, alpha 0.3, m 7, within 0.9, between 0.9, worded True | r 0, q 5, alpha 0.75 |
| X5-13, 1 | ten new ones | days 28 | k 900, alpha 0.5, m 7, within 0.8, between 1, worded False | r 5, q 5, alpha 0.75 |
| X5-13, 1 | the first five own ones | days 2 | k 100, alpha 0.3, m 15, within 0.9, between 1, worded False | r 25, q 5, alpha 1 |
| X5-14, 1 | ten of any kind | days 1 | k 300, alpha 0.3, m 7, within 1, between 0.9, worded True | r 0, q 5, alpha 0.75 |
| X5-14, 1 | ten new ones | days 28 | k 300, alpha 0.5, m 15, within 0.8, between 0.7, worded True | r 5, q 5, alpha 0.75 |
| X5-14, 1 | the first five own ones | days 1 | k 300, alpha 0.3, m 1, within 1, between 0.5, worded False | r 0, q 5, alpha 1 |
| Ta-Feng, 1 | ten of any kind | days 3 | k 900, alpha 0.7, m 1, within 1, between 0.5, worded False | r 25, q 5, alpha 0.75 |
| Ta-Feng, 1 | ten new ones | days 3 | k 300, alpha 0.5, m 15, within 1, between 0.7, worded True | r 1, q 1, alpha 1 |
| Ta-Feng, 1 | the first five own ones | days 2 | k 2700, alpha 0.7, m 1, within 1, between 0.5, worded False | r 25, q 5, alpha 1 |
| uci, 1 | ten of any kind | days 56 | k 30, alpha 0.3, m 7, within 1, between 0.7, worded True | r 5, q 5, alpha 0.75 |
| uci, 1 | ten new ones | days 1 | k 100, alpha 0.5, m 31, within 0.9, between 0.3, worded True | r 1, q 5, alpha 0.5 |
| uci, 1 | the first five own ones | days 14 | k 30, alpha 0.1, m 15, within 0.9, between 0.7, worded True | r 5, q 5, alpha 0.5 |
| uci, 2 | ten of any kind | days 14 | k 30, alpha 0.3, m 15, within 0.9, between 0.9, worded False | r 5, q 5, alpha 0.5 |
| uci, 2 | ten new ones | days 7 | k 100, alpha 0.5, m 31, within 0.9, between 0.3, worded True | r 1, q 5, alpha 0.5 |
| uci, 2 | the first five own ones | days 28 | k 900, alpha 0.9, m 15, within 0.9, between 0.9, worded False | r 25, q 5, alpha 0.75 |
| electronics, 1 | ten of any kind | days 3 | k 900, alpha 0.3, m 15, within 1, between 0.7, worded False | r 1, q 1, alpha 0.75 |
| electronics, 1 | ten new ones | days 3 | k 2700, alpha 0.5, m 7, within 1, between 0.5, worded False | r 1, q 0.5, alpha 0.5 |
| electronics, 1 | the first five own ones | days 7 | k 100, alpha 0.1, m 7, within 0.9, between 0.7, worded True | r 1, q 5, alpha 1 |
| electronics, 2 | ten of any kind | days 28 | k 900, alpha 0.1, m 15, within 0.9, between 0.7, worded False | r 0, q 5, alpha 1 |
| electronics, 2 | ten new ones | days 7 | k 900, alpha 0.5, m 15, within 0.9, between 0.7, worded False | r 1, q 1, alpha 0.75 |
| electronics, 2 | the first five own ones | days 3 | k 100, alpha 0.1, m 7, within 0.8, between 0.7, worded True | r 1, q 100, alpha 0.75 |
| cosmetics, 1 | ten of any kind | days 7 | k 900, alpha 0.1, m 15, within 0.9, between 0.9, worded True | r 25, q 5, alpha 0.25 |
| cosmetics, 1 | ten new ones | days 2 | k 300, alpha 0.5, m 7, within 1, between 0.3, worded True | r 1, q 1, alpha 0.75 |
| cosmetics, 1 | the first five own ones | days 3 | k 900, alpha 0.1, m 7, within 0.9, between 1, worded True | r 25, q 5, alpha 0.25 |
| cosmetics, 2 | ten of any kind | days 2 | k 900, alpha 0.5, m 15, within 0.9, between 1, worded True | r 25, q 5, alpha 0.25 |
| cosmetics, 2 | ten new ones | days 2 | k 300, alpha 0.5, m 7, within 0.9, between 0.7, worded True | r 1, q 1, alpha 0.25 |
| cosmetics, 2 | the first five own ones | days 3 | k 2700, alpha 0.3, m 1, within 1, between 0.5, worded False | r 25, q 20, alpha 0.25 |
| small shops of X5 | ten of any kind | | k 100, alpha 0.3, m 15, within 0.9, between 0.9, worded True | r 25, q 5, alpha 0.5 |
| small shops of X5 | ten new ones | | k 300, alpha 0.5, m 15, within 1, between 0.5, worded True | r 1, q 1, alpha 0.75 |
| small shops of X5 | the first five own ones | | k 300, alpha 0.3, m 15, within 1, between 0.9, worded True | r 25, q 5, alpha 0.5 |
| small shops of Ta-Feng | ten of any kind | | k 300, alpha 0.1, m 15, within 1, between 0.9, worded False | r 25, q 5, alpha 0.5 |
| small shops of Ta-Feng | ten new ones | | k 300, alpha 0.5, m 15, within 1, between 0.5, worded True | r 1, q 1, alpha 0.75 |
| small shops of Ta-Feng | the first five own ones | | k 100, alpha 0.3, m 15, within 1, between 0.9, worded True | r 25, q 5, alpha 0.5 |
| small shops of uci | ten of any kind | | k 100, alpha 0.3, m 3, within 1, between 0.9, worded True | r 0, q 5, alpha 0.5 |
| small shops of uci | ten new ones | | k 900, alpha 0.5, m 7, within 1, between 0.5, worded True | r 1, q 1, alpha 0.75 |
| small shops of uci | the first five own ones | | k 300, alpha 0.3, m 15, within 1, between 0.9, worded True | r 0, q 5, alpha 0.5 |
| small shops of electronics | ten of any kind | | k 100, alpha 0.3, m 15, within 0.9, between 0.9, worded True | r 25, q 5, alpha 0.75 |
| small shops of electronics | ten new ones | | k 300, alpha 0.5, m 15, within 1, between 0.5, worded True | r 1, q 1, alpha 1 |
| small shops of electronics | the first five own ones | | k 300, alpha 0.3, m 15, within 1, between 0.9, worded True | r 25, q 5, alpha 0.5 |
| small shops of cosmetics | ten of any kind | | k 100, alpha 0.3, m 15, within 0.9, between 0.9, worded True | r 25, q 5, alpha 0.75 |
| small shops of cosmetics | ten new ones | | k 300, alpha 0.5, m 15, within 1, between 0.5, worded True | r 1, q 1, alpha 0.75 |
| small shops of cosmetics | the first five own ones | | k 300, alpha 0.3, m 15, within 1, between 0.9, worded True | r 25, q 5, alpha 1 |
| small shops of the marketplaces | ten of any kind | | k 100, alpha 0.3, m 15, within 0.9, between 0.9, worded True | r 25, q 5, alpha 0.75 |
| small shops of the marketplaces | ten new ones | | k 300, alpha 0.5, m 15, within 1, between 0.5, worded True | r 1, q 1, alpha 0.75 |
| small shops of the marketplaces | the first five own ones | | k 300, alpha 0.3, m 15, within 1, between 0.9, worded True | r 25, q 5, alpha 0.5 |

Small shops that the split refused, or where nobody came back, or that the source has too few customers for: 59 of cosmetics, 76 of electronics, 30 of uci.
