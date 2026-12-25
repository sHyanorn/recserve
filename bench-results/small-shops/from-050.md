# What `own` "auto" of 0.5.0 and its answer without `own` get in small shops

Taken over unchanged but for this line from the branch pm-rs-a12 at 64655b3, where `small_shops.py` and D247 are; they land with 0.6.0.

`small_shops.py from-050` at ee9fa48. **Orders read before, counted after the event** for a question of 0.5.0's README, after the rule of docs/DECISIONS.md, D247, was pushed and before its first table; neither knows of the other. The shops: the 469 small ones of `draw`, of even and of odd number; 60 larger ones cut from `electronics` and `cosmetics`, about 5,000 (12 from each), 10,000 (8), 20,000 (6) and 40,000 orders (4); and the 28 periods of the full shops, each one shop here. Cuts of one shop share customers, most of all the larger ones, so their intervals are too narrow, and a cut has a wider range of items than a real shop with as many orders.

"auto" is by the row of weights of 0.5.0, without the repurchase share. List a is the customer's own items by the times bought, of equals the one that more customers bought in 14 days, and then the best sellers. `own` 10 is what the gateway gives to that number: the customer's own items by the times bought, of equals the latest, and then the ranker's new ones. The best sellers are those of 14 days that the customer has not bought. Right items of ten in the 28 days from the build.

Its own are the shop's customers who came back in these days, whom a gateway is asked for. Others are customers of the shop that a small one was drawn from. 95% intervals over 10,000 draws of the shops. The split takes a shop with 20 customers of the newest tenth who had bought in the oldest 80%.

Of the small ones the split takes 2 of the 27 shops with 0, 69 of the 202 shops with 1 to 9, 66 of the 68 shops with 10 to 49, 172 of the 172 shops with 50 or more customers who taught and bought an own item again.

## From where on

The first step whose interval lies nowhere below 0, for the shop's own customers, if no later one does either. Its first says that no smaller shop of this source was counted. A step counts with three shops or more. The last column is the largest turning point over the smallest, by where their steps begin.

| what | size | uci | electronics | cosmetics | X5 | Ta-Feng | shops without one | largest over smallest |
|---|---|---|---|---|---|---|---:|---:|
| "auto" over list a | orders | 2,000 to 5,000 | 40,000 or more | 10,000 to 20,000 | none | not counted | 1 | 20.0 |
| "auto" over list a | order lines of an item | 10 to 20 | 10 to 20 | 5 to 10 | none | not counted | 1 | 2.0 |
| "auto" over list a | orders of a customer | 3 to 5, its first | none | none | none | not counted | 3 | 1.0 |
| "auto" over list a | customers who taught and bought an own item again | 50 to 200 | 200 to 1,000 | 50 to 200 | none | not counted | 1 | 4.0 |
| without `own` over best sellers | orders | 1,000 to 2,000 | 40,000 or more | 10,000 to 20,000 | none | not counted | 1 | 40.0 |
| without `own` over best sellers | order lines of an item | 5 to 10, its first | 5 to 10 | 5 to 10 | none | not counted | 1 | 1.0 |
| without `own` over best sellers | orders of a customer | 3 to 5, its first | 1.5 to 2 | under 1.5, its first | none | not counted | 1 | 2.0 |
| without `own` over best sellers | customers who taught and bought an own item again | 50 to 200 | 50 to 200 | 50 to 200 | none | not counted | 1 | 1.0 |

## `own` "auto" of 0.5.0 against list a

By how many of the customers who taught bought an own item again, of the small shops alone:

| drawn from | who bought an own item again | shops | asked | requests | "auto" | list a | `own` 10 | "auto" over list a | "auto" over `own` 10 |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| uci | 10 to 49 | 10 | its own | 409 | 2.8900 | 2.9169 | 2.7531 | -0.9% (-4.7% to +2.7%) | +5.0% (-0.2% to +9.5%) |
| uci | 10 to 49 | 10 | others | 7,444 | 2.7857 | 2.7946 | 2.5846 | -0.3% (-1.8% to +1.2%) | +7.8% (+5.4% to +10.2%) |
| uci | 50 or more | 36 | its own | 6,243 | 3.0107 | 2.9255 | 2.6598 | +2.9% (+2.1% to +3.7%) | +13.2% (+11.2% to +14.9%) |
| uci | 50 or more | 36 | others | 22,766 | 2.9470 | 2.8623 | 2.6115 | +3.0% (+2.2% to +3.7%) | +12.8% (+11.6% to +14.1%) |
| electronics | 0 | 25 | its own | 1,063 | 0.0263 | 0.0931 | 0.0941 | -71.7% (-88.3% to -59.8%) | -72.0% (-88.2% to -61.5%) |
| electronics | 0 | 25 | others | 25,000 | 0.0168 | 0.0384 | 0.0367 | -56.3% (-61.7% to -50.1%) | -54.4% (-58.9% to -49.5%) |
| electronics | 1 to 9 | 113 | its own | 9,216 | 0.0818 | 0.1003 | 0.0991 | -18.4% (-23.9% to -13.2%) | -17.4% (-21.5% to -13.7%) |
| electronics | 1 to 9 | 113 | others | 113,000 | 0.0446 | 0.0557 | 0.0543 | -19.9% (-23.5% to -16.3%) | -17.9% (-21.1% to -14.8%) |
| electronics | 10 to 49 | 6 | its own | 892 | 0.1368 | 0.1446 | 0.1413 | -5.4% (-9.7% to -0.8%) | -3.2% (-6.6% to +0.0%) |
| electronics | 10 to 49 | 6 | others | 6,000 | 0.0887 | 0.0952 | 0.0960 | -6.8% (-12.4% to +3.5%) | -7.6% (-14.2% to +0.0%) |
| cosmetics | 1 to 9 | 89 | its own | 5,347 | 0.4820 | 0.6037 | 0.5487 | -20.2% (-24.9% to -16.1%) | -12.2% (-17.8% to -7.4%) |
| cosmetics | 1 to 9 | 89 | others | 89,000 | 0.3533 | 0.4765 | 0.4467 | -25.9% (-30.1% to -21.9%) | -20.9% (-25.1% to -16.9%) |
| cosmetics | 10 to 49 | 52 | its own | 8,630 | 0.5837 | 0.6384 | 0.5761 | -8.6% (-12.2% to -5.5%) | +1.3% (-2.7% to +5.0%) |
| cosmetics | 10 to 49 | 52 | others | 52,000 | 0.5159 | 0.5712 | 0.5323 | -9.7% (-11.9% to -7.6%) | -3.1% (-5.6% to -0.8%) |
| X5 | 50 or more | 136 | its own | 97,055 | 3.0203 | 3.0283 | 2.9086 | -0.3% (-0.5% to -0.1%) | +3.8% (+3.5% to +4.2%) |
| X5 | 50 or more | 136 | others | 136,000 | 2.8272 | 2.8502 | 2.7245 | -0.8% (-1.1% to -0.5%) | +3.8% (+3.3% to +4.2%) |

By the orders, of the shops that the split takes:

| drawn from | orders | shops | asked | requests | "auto" | list a | `own` 10 | "auto" over list a | "auto" over `own` 10 |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| uci | 500 to 1,000 | 11 | its own | 453 | 2.8830 | 2.9073 | 2.7483 | -0.8% (-4.3% to +2.4%) | +4.9% (+0.3% to +8.9%) |
| uci | 500 to 1,000 | 11 | others | 8,356 | 2.8277 | 2.8264 | 2.6209 | +0.0% (-1.4% to +1.5%) | +7.9% (+5.7% to +10.0%) |
| uci | 1,000 to 2,000 | 12 | its own | 938 | 3.0149 | 2.9552 | 2.7260 | +2.0% (-0.2% to +3.9%) | +10.6% (+7.5% to +13.1%) |
| uci | 1,000 to 2,000 | 12 | others | 8,513 | 2.9071 | 2.8365 | 2.6196 | +2.5% (+1.2% to +3.9%) | +11.0% (+8.6% to +13.0%) |
| uci | 2,000 to 5,000 | 13 | its own | 2,019 | 3.0178 | 2.9406 | 2.6949 | +2.6% (+1.6% to +3.8%) | +12.0% (+9.4% to +14.6%) |
| uci | 2,000 to 5,000 | 13 | others | 8,341 | 2.9444 | 2.8685 | 2.5965 | +2.6% (+1.6% to +3.8%) | +13.4% (+11.9% to +14.9%) |
| uci | 5,000 to 10,000 | 11 | its own | 3,932 | 3.0613 | 2.9507 | 2.6425 | +3.7% (+2.5% to +4.7%) | +15.8% (+12.7% to +18.1%) |
| uci | 5,000 to 10,000 | 10 | others | 5,000 | 2.9786 | 2.8552 | 2.5672 | +4.3% (+3.2% to +5.6%) | +16.0% (+14.2% to +17.5%) |
| uci | 10,000 to 20,000 | 6 | its own | 5,204 | 3.1694 | 3.0138 | 2.6840 | +5.2% (+3.3% to +7.0%) | +18.1% (+15.2% to +19.8%) |
| uci | 20,000 to 40,000 | 9 | its own | 7,064 | 3.0322 | 2.8567 | 2.6118 | +6.1% (+4.7% to +7.6%) | +16.1% (+14.4% to +17.6%) |
| electronics | 500 to 1,000 | 8 | its own | 336 | 0.0476 | 0.0655 | 0.0744 | -27.3% (-56.5% to -3.7%) | -36.0% (-61.5% to -10.3%) |
| electronics | 500 to 1,000 | 8 | others | 8,000 | 0.0263 | 0.0404 | 0.0365 | -35.0% (-53.2% to -17.9%) | -28.1% (-46.1% to -12.4%) |
| electronics | 1,000 to 2,000 | 24 | its own | 1,763 | 0.0669 | 0.0908 | 0.0879 | -26.2% (-43.2% to -8.1%) | -23.9% (-36.5% to -12.9%) |
| electronics | 1,000 to 2,000 | 24 | others | 24,000 | 0.0395 | 0.0511 | 0.0484 | -22.7% (-29.4% to -15.4%) | -18.4% (-23.4% to -13.7%) |
| electronics | 2,000 to 5,000 | 36 | its own | 6,009 | 0.0940 | 0.1088 | 0.1088 | -13.6% (-19.9% to -7.5%) | -13.6% (-18.7% to -9.0%) |
| electronics | 2,000 to 5,000 | 36 | others | 36,000 | 0.0689 | 0.0794 | 0.0800 | -13.1% (-19.3% to -7.3%) | -13.8% (-19.0% to -9.0%) |
| electronics | 5,000 to 10,000 | 12 | its own | 3,923 | 0.1035 | 0.1096 | 0.1124 | -5.6% (-12.5% to +0.2%) | -7.9% (-14.2% to -3.0%) |
| electronics | 10,000 to 20,000 | 8 | its own | 5,413 | 0.1038 | 0.1053 | 0.1060 | -1.4% (-10.9% to +8.3%) | -2.1% (-5.1% to +0.9%) |
| electronics | 20,000 to 40,000 | 7 | its own | 9,458 | 0.1080 | 0.1093 | 0.1095 | -1.2% (-7.2% to +3.3%) | -1.4% (-2.1% to -0.4%) |
| electronics | 40,000 or more | 9 | its own | 49,417 | 0.1419 | 0.1336 | 0.1413 | +6.3% (+4.3% to +8.2%) | +0.5% (+0.0% to +1.0%) |
| cosmetics | 500 to 1,000 | 7 | its own | 834 | 0.6307 | 0.6703 | 0.6007 | -5.9% (-13.0% to +0.6%) | +5.0% (-2.8% to +11.7%) |
| cosmetics | 500 to 1,000 | 7 | others | 7,000 | 0.4997 | 0.5669 | 0.5306 | -11.8% (-20.9% to -4.9%) | -5.8% (-17.6% to +2.8%) |
| cosmetics | 1,000 to 2,000 | 34 | its own | 5,903 | 0.5811 | 0.6387 | 0.5728 | -9.0% (-13.9% to -5.1%) | +1.4% (-3.9% to +6.0%) |
| cosmetics | 1,000 to 2,000 | 34 | others | 34,000 | 0.5131 | 0.5686 | 0.5321 | -9.8% (-13.4% to -6.6%) | -3.6% (-7.7% to -0.1%) |
| cosmetics | 2,000 to 5,000 | 18 | its own | 2,804 | 0.5631 | 0.6248 | 0.5724 | -9.9% (-15.2% to -4.5%) | -1.6% (-7.4% to +4.3%) |
| cosmetics | 2,000 to 5,000 | 18 | others | 18,000 | 0.5023 | 0.5606 | 0.5224 | -10.4% (-14.0% to -7.0%) | -3.8% (-7.5% to -0.6%) |
| cosmetics | 5,000 to 10,000 | 12 | its own | 6,526 | 0.6560 | 0.6617 | 0.5895 | -0.9% (-3.2% to +1.5%) | +11.3% (+8.6% to +13.9%) |
| cosmetics | 10,000 to 20,000 | 8 | its own | 8,573 | 0.6762 | 0.6601 | 0.5917 | +2.4% (+1.3% to +3.3%) | +14.3% (+12.6% to +16.0%) |
| cosmetics | 20,000 to 40,000 | 7 | its own | 18,026 | 0.6789 | 0.6567 | 0.5987 | +3.4% (+1.1% to +5.0%) | +13.4% (+10.1% to +15.7%) |
| cosmetics | 40,000 or more | 5 | its own | 17,565 | 0.6738 | 0.6335 | 0.5823 | +6.4% (+5.5% to +7.1%) | +15.7% (+15.0% to +16.4%) |
| X5 | 2,000 to 5,000 | 49 | its own | 12,260 | 3.0107 | 3.0401 | 2.9105 | -1.0% (-1.5% to -0.4%) | +3.4% (+2.7% to +4.2%) |
| X5 | 2,000 to 5,000 | 49 | others | 49,000 | 2.6971 | 2.7301 | 2.5952 | -1.2% (-1.8% to -0.6%) | +3.9% (+3.1% to +4.8%) |
| X5 | 5,000 to 10,000 | 34 | its own | 19,085 | 3.0044 | 3.0058 | 2.8773 | -0.0% (-0.5% to +0.4%) | +4.4% (+3.8% to +5.0%) |
| X5 | 5,000 to 10,000 | 34 | others | 34,000 | 2.8619 | 2.8896 | 2.7611 | -1.0% (-1.6% to -0.3%) | +3.7% (+2.7% to +4.6%) |
| X5 | 10,000 to 20,000 | 34 | its own | 38,174 | 3.0082 | 3.0167 | 2.8820 | -0.3% (-0.6% to -0.0%) | +4.4% (+3.9% to +4.8%) |
| X5 | 10,000 to 20,000 | 34 | others | 34,000 | 2.9209 | 2.9328 | 2.8101 | -0.4% (-0.9% to +0.0%) | +3.9% (+3.2% to +4.7%) |
| X5 | 20,000 to 40,000 | 17 | its own | 27,181 | 3.0518 | 3.0548 | 2.9671 | -0.1% (-0.4% to +0.2%) | +2.9% (+2.5% to +3.2%) |
| X5 | 20,000 to 40,000 | 17 | others | 17,000 | 2.9655 | 2.9741 | 2.8788 | -0.3% (-0.6% to +0.0%) | +3.0% (+2.5% to +3.5%) |

By the order lines of an item, of the shops that the split takes:

| drawn from | order lines of an item | shops | asked | requests | "auto" | list a | `own` 10 | "auto" over list a | "auto" over `own` 10 |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| uci | 5 to 10 | 15 | its own | 759 | 3.0224 | 3.0211 | 2.8076 | +0.0% (-2.5% to +2.3%) | +7.6% (+3.5% to +11.2%) |
| uci | 10 to 20 | 14 | its own | 1,725 | 2.9380 | 2.8620 | 2.6041 | +2.7% (+1.2% to +4.1%) | +12.8% (+10.0% to +15.5%) |
| uci | 20 to 50 | 17 | its own | 4,168 | 3.0269 | 2.9335 | 2.6651 | +3.2% (+2.2% to +4.1%) | +13.6% (+10.7% to +15.8%) |
| uci | 50 or more | 16 | its own | 12,958 | 3.1023 | 2.9353 | 2.6485 | +5.7% (+4.6% to +6.8%) | +17.1% (+15.6% to +18.5%) |
| electronics | under 1.5 | 28 | its own | 1,854 | 0.0556 | 0.0814 | 0.0804 | -31.8% (-48.4% to -13.7%) | -30.9% (-43.9% to -19.6%) |
| electronics | 1.5 to 2 | 40 | its own | 6,254 | 0.0953 | 0.1095 | 0.1095 | -13.0% (-19.2% to -7.0%) | -13.0% (-17.9% to -8.6%) |
| electronics | 2 to 3 | 16 | its own | 6,467 | 0.1093 | 0.1115 | 0.1157 | -1.9% (-7.8% to +3.7%) | -5.5% (-10.0% to -2.0%) |
| electronics | 3 to 5 | 10 | its own | 10,763 | 0.1080 | 0.1091 | 0.1096 | -1.0% (-7.6% to +3.7%) | -1.5% (-2.7% to -0.3%) |
| electronics | 5 to 10 | 6 | its own | 16,689 | 0.1261 | 0.1213 | 0.1256 | +3.9% (-0.4% to +6.7%) | +0.3% (-0.5% to +1.0%) |
| electronics | 10 to 20 | 4 | its own | 34,292 | 0.1467 | 0.1375 | 0.1460 | +6.7% (+4.3% to +9.6%) | +0.4% (-0.1% to +1.2%) |
| cosmetics | 1.5 to 2 | 26 | its own | 3,047 | 0.5786 | 0.6449 | 0.5799 | -10.3% (-14.6% to -6.2%) | -0.2% (-5.2% to +4.1%) |
| cosmetics | 2 to 3 | 33 | its own | 6,829 | 0.5950 | 0.6434 | 0.5818 | -7.5% (-12.2% to -3.6%) | +2.3% (-2.8% to +6.7%) |
| cosmetics | 3 to 5 | 19 | its own | 14,718 | 0.6635 | 0.6574 | 0.5871 | +0.9% (-0.7% to +2.2%) | +13.0% (+11.2% to +14.6%) |
| cosmetics | 5 to 10 | 6 | its own | 12,657 | 0.6667 | 0.6505 | 0.5948 | +2.5% (+0.6% to +4.6%) | +12.1% (+9.5% to +14.9%) |
| cosmetics | 10 to 20 | 6 | its own | 22,934 | 0.6817 | 0.6423 | 0.5883 | +6.1% (+5.4% to +6.9%) | +15.9% (+15.2% to +16.4%) |
| X5 | 2 to 3 | 31 | its own | 5,855 | 2.9715 | 3.0186 | 2.8866 | -1.6% (-2.3% to -0.8%) | +2.9% (+1.8% to +4.1%) |
| X5 | 3 to 5 | 54 | its own | 25,845 | 3.0161 | 3.0199 | 2.8914 | -0.1% (-0.5% to +0.3%) | +4.3% (+3.8% to +4.8%) |
| X5 | 5 to 10 | 51 | its own | 65,355 | 3.0264 | 3.0325 | 2.9174 | -0.2% (-0.4% to -0.0%) | +3.7% (+3.3% to +4.1%) |

By the orders of a customer, of the shops that the split takes:

| drawn from | orders of a customer | shops | asked | requests | "auto" | list a | `own` 10 | "auto" over list a | "auto" over `own` 10 |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| uci | 3 to 5 | 51 | its own | 14,568 | 3.0789 | 2.9547 | 2.6592 | +4.2% (+3.2% to +5.1%) | +15.8% (+14.0% to +17.1%) |
| uci | 5 to 10 | 10 | its own | 4,951 | 3.0345 | 2.8604 | 2.6362 | +6.1% (+4.0% to +7.7%) | +15.1% (+12.8% to +16.9%) |
| electronics | under 1.5 | 18 | its own | 11,508 | 0.1022 | 0.1070 | 0.1080 | -4.4% (-17.8% to +0.6%) | -5.4% (-14.6% to -2.5%) |
| electronics | 1.5 to 2 | 86 | its own | 64,811 | 0.1315 | 0.1271 | 0.1331 | +3.5% (-0.5% to +5.6%) | -1.1% (-3.2% to -0.3%) |
| cosmetics | under 1.5 | 91 | its own | 60,231 | 0.6589 | 0.6479 | 0.5882 | +1.7% (-0.4% to +3.1%) | +12.0% (+10.0% to +13.4%) |
| X5 | 5 to 10 | 4 | its own | 1,060 | 2.9094 | 2.8689 | 2.7387 | +1.4% (+1.1% to +1.8%) | +6.2% (+6.0% to +6.5%) |
| X5 | 10 or more | 134 | its own | 131,124 | 3.0312 | 3.0257 | 2.9090 | +0.2% (-0.4% to +0.6%) | +4.2% (+3.6% to +4.9%) |

By the number of customers who taught and bought an own item again, of the shops that the split takes:

| drawn from | customers who taught and bought an own item again | shops | asked | requests | "auto" | list a | `own` 10 | "auto" over list a | "auto" over `own` 10 |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| uci | 10 to 50 | 10 | its own | 409 | 2.8900 | 2.9169 | 2.7531 | -0.9% (-4.7% to +2.7%) | +5.0% (-0.2% to +9.5%) |
| uci | 50 to 200 | 26 | its own | 3,001 | 3.0140 | 2.9434 | 2.7048 | +2.4% (+1.4% to +3.4%) | +11.4% (+9.4% to +13.4%) |
| uci | 200 to 1,000 | 16 | its own | 8,690 | 3.1417 | 3.0006 | 2.6733 | +4.7% (+3.4% to +5.9%) | +17.5% (+15.5% to +18.9%) |
| uci | 1,000 or more | 10 | its own | 7,510 | 3.0158 | 2.8483 | 2.6068 | +5.9% (+4.4% to +7.3%) | +15.7% (+13.9% to +17.3%) |
| electronics | 1 to 10 | 65 | its own | 8,890 | 0.0816 | 0.0966 | 0.0979 | -15.6% (-21.8% to -10.0%) | -16.7% (-21.0% to -12.8%) |
| electronics | 10 to 50 | 26 | its own | 18,584 | 0.1078 | 0.1076 | 0.1096 | +0.2% (-3.9% to +3.1%) | -1.7% (-3.0% to -0.7%) |
| electronics | 50 to 200 | 8 | its own | 21,228 | 0.1260 | 0.1196 | 0.1253 | +5.4% (-0.1% to +8.4%) | +0.6% (-0.3% to +1.1%) |
| electronics | 200 to 1,000 | 3 | its own | 27,364 | 0.1568 | 0.1479 | 0.1563 | +6.0% (+3.6% to +8.1%) | +0.3% (-0.2% to +1.2%) |
| cosmetics | 1 to 10 | 9 | its own | 1,164 | 0.5558 | 0.6486 | 0.5859 | -14.3% (-26.7% to -6.1%) | -5.1% (-19.8% to +3.3%) |
| cosmetics | 10 to 50 | 59 | its own | 13,744 | 0.6098 | 0.6438 | 0.5769 | -5.3% (-8.3% to -3.0%) | +5.7% (+2.2% to +8.5%) |
| cosmetics | 50 to 200 | 15 | its own | 19,455 | 0.6690 | 0.6555 | 0.5925 | +2.1% (+0.7% to +3.4%) | +12.9% (+11.1% to +14.8%) |
| cosmetics | 200 to 1,000 | 8 | its own | 25,868 | 0.6820 | 0.6443 | 0.5910 | +5.9% (+4.9% to +6.6%) | +15.4% (+13.9% to +16.3%) |
| X5 | 50 to 200 | 52 | its own | 13,015 | 3.0151 | 3.0400 | 2.9123 | -0.8% (-1.4% to -0.3%) | +3.5% (+2.8% to +4.2%) |
| X5 | 200 to 1,000 | 84 | its own | 84,040 | 3.0211 | 3.0265 | 2.9080 | -0.2% (-0.4% to +0.0%) | +3.9% (+3.6% to +4.2%) |

## The answer without `own` against best sellers

By how many of the customers who taught bought an own item again, of the small shops alone:

| drawn from | who bought an own item again | shops | asked | requests | without `own` | best sellers | without `own` over best sellers |
|---|---|---:|---|---:|---:|---:|---|
| uci | 10 to 49 | 10 | its own | 409 | 0.5159 | 0.3790 | +36.1% (-3.8% to +100.0%) |
| uci | 10 to 49 | 10 | others | 7,444 | 0.5870 | 0.4015 | +46.2% (+26.6% to +69.4%) |
| uci | 50 or more | 36 | its own | 6,243 | 0.7501 | 0.5230 | +43.4% (+33.9% to +53.5%) |
| uci | 50 or more | 36 | others | 22,766 | 0.6985 | 0.4884 | +43.0% (+36.2% to +51.1%) |
| electronics | 0 | 25 | its own | 1,063 | 0.0263 | 0.0292 | -9.7% (-46.9% to +41.2%) |
| electronics | 0 | 25 | others | 25,000 | 0.0168 | 0.0190 | -11.8% (-21.5% to -0.9%) |
| electronics | 1 to 9 | 113 | its own | 9,216 | 0.0276 | 0.0301 | -8.3% (-20.9% to +5.2%) |
| electronics | 1 to 9 | 113 | others | 113,000 | 0.0213 | 0.0227 | -6.5% (-12.3% to -0.4%) |
| electronics | 10 to 49 | 6 | its own | 892 | 0.0235 | 0.0258 | -8.7% (-30.4% to +15.0%) |
| electronics | 10 to 49 | 6 | others | 6,000 | 0.0358 | 0.0338 | +5.9% (-6.2% to +20.7%) |
| cosmetics | 1 to 9 | 89 | its own | 5,347 | 0.2358 | 0.2478 | -4.8% (-10.1% to +0.1%) |
| cosmetics | 1 to 9 | 89 | others | 89,000 | 0.1915 | 0.2195 | -12.8% (-18.1% to -7.6%) |
| cosmetics | 10 to 49 | 52 | its own | 8,630 | 0.2766 | 0.2753 | +0.5% (-2.2% to +3.3%) |
| cosmetics | 10 to 49 | 52 | others | 52,000 | 0.2684 | 0.2718 | -1.3% (-4.1% to +1.5%) |
| X5 | 50 or more | 136 | its own | 97,055 | 0.8032 | 0.8065 | -0.4% (-1.0% to +0.2%) |
| X5 | 50 or more | 136 | others | 136,000 | 0.8177 | 0.8050 | +1.6% (+1.1% to +2.1%) |

By the orders, of the shops that the split takes:

| drawn from | orders | shops | asked | requests | without `own` | best sellers | without `own` over best sellers |
|---|---|---:|---|---:|---:|---:|---|
| uci | 500 to 1,000 | 11 | its own | 453 | 0.5011 | 0.3664 | +36.7% (-1.3% to +95.1%) |
| uci | 500 to 1,000 | 11 | others | 8,356 | 0.5758 | 0.3994 | +44.2% (+26.7% to +64.9%) |
| uci | 1,000 to 2,000 | 12 | its own | 938 | 0.6557 | 0.4680 | +40.1% (+20.9% to +65.6%) |
| uci | 1,000 to 2,000 | 12 | others | 8,513 | 0.6464 | 0.4445 | +45.4% (+34.5% to +61.3%) |
| uci | 2,000 to 5,000 | 13 | its own | 2,019 | 0.7142 | 0.5141 | +38.9% (+28.6% to +50.0%) |
| uci | 2,000 to 5,000 | 13 | others | 8,341 | 0.7119 | 0.5141 | +38.5% (+28.8% to +50.6%) |
| uci | 5,000 to 10,000 | 11 | its own | 3,932 | 0.8134 | 0.5402 | +50.6% (+35.0% to +65.2%) |
| uci | 5,000 to 10,000 | 10 | others | 5,000 | 0.8040 | 0.5396 | +49.0% (+34.3% to +65.5%) |
| uci | 10,000 to 20,000 | 6 | its own | 5,204 | 0.8973 | 0.5536 | +62.1% (+46.9% to +90.0%) |
| uci | 20,000 to 40,000 | 9 | its own | 7,064 | 0.8719 | 0.5680 | +53.5% (+42.0% to +68.0%) |
| electronics | 500 to 1,000 | 8 | its own | 336 | 0.0208 | 0.0149 | +40.0% (+0.0% to +250.0%) |
| electronics | 500 to 1,000 | 8 | others | 8,000 | 0.0107 | 0.0140 | -23.2% (-42.0% to +8.7%) |
| electronics | 1,000 to 2,000 | 24 | its own | 1,763 | 0.0216 | 0.0267 | -19.1% (-55.6% to +31.6%) |
| electronics | 1,000 to 2,000 | 24 | others | 24,000 | 0.0173 | 0.0212 | -18.5% (-31.2% to -2.5%) |
| electronics | 2,000 to 5,000 | 36 | its own | 6,009 | 0.0325 | 0.0339 | -4.4% (-18.0% to +10.1%) |
| electronics | 2,000 to 5,000 | 36 | others | 36,000 | 0.0341 | 0.0328 | +3.7% (-3.8% to +12.7%) |
| electronics | 5,000 to 10,000 | 12 | its own | 3,923 | 0.0482 | 0.0415 | +16.0% (+2.0% to +30.7%) |
| electronics | 10,000 to 20,000 | 8 | its own | 5,413 | 0.0430 | 0.0423 | +1.7% (-14.8% to +20.9%) |
| electronics | 20,000 to 40,000 | 7 | its own | 9,458 | 0.0507 | 0.0494 | +2.6% (-13.3% to +16.9%) |
| electronics | 40,000 or more | 9 | its own | 49,417 | 0.0633 | 0.0521 | +21.5% (+15.0% to +29.4%) |
| cosmetics | 500 to 1,000 | 7 | its own | 834 | 0.2710 | 0.2818 | -3.8% (-12.3% to +3.6%) |
| cosmetics | 500 to 1,000 | 7 | others | 7,000 | 0.2757 | 0.2870 | -3.9% (-13.4% to +7.2%) |
| cosmetics | 1,000 to 2,000 | 34 | its own | 5,903 | 0.2887 | 0.2868 | +0.6% (-2.7% to +4.4%) |
| cosmetics | 1,000 to 2,000 | 34 | others | 34,000 | 0.2760 | 0.2800 | -1.4% (-5.1% to +2.2%) |
| cosmetics | 2,000 to 5,000 | 18 | its own | 2,804 | 0.2443 | 0.2436 | +0.3% (-4.4% to +5.4%) |
| cosmetics | 2,000 to 5,000 | 18 | others | 18,000 | 0.2491 | 0.2470 | +0.8% (-3.9% to +4.8%) |
| cosmetics | 5,000 to 10,000 | 12 | its own | 6,526 | 0.2994 | 0.3042 | -1.6% (-4.3% to +1.1%) |
| cosmetics | 10,000 to 20,000 | 8 | its own | 8,573 | 0.3246 | 0.3053 | +6.3% (+3.5% to +9.3%) |
| cosmetics | 20,000 to 40,000 | 7 | its own | 18,026 | 0.3550 | 0.3153 | +12.6% (+8.5% to +16.1%) |
| cosmetics | 40,000 or more | 5 | its own | 17,565 | 0.3304 | 0.2701 | +22.3% (+20.1% to +24.6%) |
| X5 | 2,000 to 5,000 | 49 | its own | 12,260 | 0.8160 | 0.7961 | +2.5% (+1.4% to +3.6%) |
| X5 | 2,000 to 5,000 | 49 | others | 49,000 | 0.8267 | 0.8064 | +2.5% (+1.4% to +3.6%) |
| X5 | 5,000 to 10,000 | 34 | its own | 19,085 | 0.8402 | 0.8254 | +1.8% (+0.9% to +2.7%) |
| X5 | 5,000 to 10,000 | 34 | others | 34,000 | 0.8335 | 0.8138 | +2.4% (+1.7% to +3.1%) |
| X5 | 10,000 to 20,000 | 34 | its own | 38,174 | 0.8144 | 0.8239 | -1.2% (-1.9% to -0.3%) |
| X5 | 10,000 to 20,000 | 34 | others | 34,000 | 0.8161 | 0.8129 | +0.4% (-0.2% to +1.0%) |
| X5 | 20,000 to 40,000 | 17 | its own | 27,181 | 0.7555 | 0.7732 | -2.3% (-3.6% to -1.2%) |
| X5 | 20,000 to 40,000 | 17 | others | 17,000 | 0.7629 | 0.7681 | -0.7% (-1.7% to +0.4%) |

By the order lines of an item, of the shops that the split takes:

| drawn from | order lines of an item | shops | asked | requests | without `own` | best sellers | without `own` over best sellers |
|---|---|---:|---|---:|---:|---:|---|
| uci | 5 to 10 | 15 | its own | 759 | 0.5916 | 0.3992 | +48.2% (+13.3% to +88.9%) |
| uci | 10 to 20 | 14 | its own | 1,725 | 0.7032 | 0.5061 | +38.9% (+25.7% to +53.4%) |
| uci | 20 to 50 | 17 | its own | 4,168 | 0.7754 | 0.5384 | +44.0% (+31.2% to +56.9%) |
| uci | 50 or more | 16 | its own | 12,958 | 0.8811 | 0.5587 | +57.7% (+48.1% to +70.2%) |
| electronics | under 1.5 | 28 | its own | 1,854 | 0.0205 | 0.0248 | -17.4% (-54.5% to +33.3%) |
| electronics | 1.5 to 2 | 40 | its own | 6,254 | 0.0323 | 0.0336 | -3.8% (-17.4% to +10.7%) |
| electronics | 2 to 3 | 16 | its own | 6,467 | 0.0478 | 0.0419 | +14.0% (+3.2% to +26.7%) |
| electronics | 3 to 5 | 10 | its own | 10,763 | 0.0488 | 0.0466 | +4.6% (-10.2% to +16.4%) |
| electronics | 5 to 10 | 6 | its own | 16,689 | 0.0550 | 0.0478 | +15.1% (+2.0% to +25.0%) |
| electronics | 10 to 20 | 4 | its own | 34,292 | 0.0665 | 0.0544 | +22.2% (+13.7% to +32.9%) |
| cosmetics | 1.5 to 2 | 26 | its own | 3,047 | 0.2694 | 0.2711 | -0.6% (-5.4% to +4.5%) |
| cosmetics | 2 to 3 | 33 | its own | 6,829 | 0.2768 | 0.2749 | +0.7% (-2.4% to +4.1%) |
| cosmetics | 3 to 5 | 19 | its own | 14,718 | 0.3149 | 0.3060 | +2.9% (-0.2% to +5.6%) |
| cosmetics | 5 to 10 | 6 | its own | 12,657 | 0.3393 | 0.3080 | +10.2% (+7.8% to +13.3%) |
| cosmetics | 10 to 20 | 6 | its own | 22,934 | 0.3449 | 0.2848 | +21.1% (+18.8% to +23.9%) |
| X5 | 2 to 3 | 31 | its own | 5,855 | 0.7939 | 0.7798 | +1.8% (-0.2% to +3.8%) |
| X5 | 3 to 5 | 54 | its own | 25,845 | 0.8389 | 0.8219 | +2.1% (+1.3% to +2.8%) |
| X5 | 5 to 10 | 51 | its own | 65,355 | 0.7899 | 0.8028 | -1.6% (-2.3% to -0.9%) |

By the orders of a customer, of the shops that the split takes:

| drawn from | orders of a customer | shops | asked | requests | without `own` | best sellers | without `own` over best sellers |
|---|---|---:|---|---:|---:|---:|---|
| uci | 3 to 5 | 51 | its own | 14,568 | 0.8064 | 0.5384 | +49.8% (+40.8% to +59.6%) |
| uci | 5 to 10 | 10 | its own | 4,951 | 0.9109 | 0.5643 | +61.4% (+47.9% to +77.8%) |
| electronics | under 1.5 | 18 | its own | 11,508 | 0.0454 | 0.0433 | +4.8% (-15.3% to +13.6%) |
| electronics | 1.5 to 2 | 86 | its own | 64,811 | 0.0578 | 0.0493 | +17.4% (+9.3% to +24.3%) |
| cosmetics | under 1.5 | 91 | its own | 60,231 | 0.3247 | 0.2929 | +10.8% (+6.6% to +14.0%) |
| X5 | 5 to 10 | 4 | its own | 1,060 | 0.8481 | 0.8415 | +0.8% (-1.9% to +2.0%) |
| X5 | 10 or more | 134 | its own | 131,124 | 0.8050 | 0.8089 | -0.5% (-1.4% to +0.4%) |

By the number of customers who taught and bought an own item again, of the shops that the split takes:

| drawn from | customers who taught and bought an own item again | shops | asked | requests | without `own` | best sellers | without `own` over best sellers |
|---|---|---:|---|---:|---:|---:|---|
| uci | 10 to 50 | 10 | its own | 409 | 0.5159 | 0.3790 | +36.1% (-3.8% to +100.0%) |
| uci | 50 to 200 | 26 | its own | 3,001 | 0.6908 | 0.4958 | +39.3% (+29.9% to +49.5%) |
| uci | 200 to 1,000 | 16 | its own | 8,690 | 0.8726 | 0.5541 | +57.5% (+45.3% to +73.3%) |
| uci | 1,000 or more | 10 | its own | 7,510 | 0.8581 | 0.5595 | +53.4% (+42.2% to +66.8%) |
| electronics | 1 to 10 | 65 | its own | 8,890 | 0.0336 | 0.0328 | +2.4% (-11.8% to +16.0%) |
| electronics | 10 to 50 | 26 | its own | 18,584 | 0.0477 | 0.0442 | +7.9% (-3.4% to +15.4%) |
| electronics | 50 to 200 | 8 | its own | 21,228 | 0.0582 | 0.0491 | +18.5% (+3.5% to +27.0%) |
| electronics | 200 to 1,000 | 3 | its own | 27,364 | 0.0673 | 0.0558 | +20.7% (+12.8% to +35.7%) |
| cosmetics | 1 to 10 | 9 | its own | 1,164 | 0.2577 | 0.2629 | -2.0% (-10.1% to +8.0%) |
| cosmetics | 10 to 50 | 59 | its own | 13,744 | 0.2884 | 0.2911 | -0.9% (-2.9% to +1.3%) |
| cosmetics | 50 to 200 | 15 | its own | 19,455 | 0.3316 | 0.3089 | +7.4% (+5.3% to +8.9%) |
| cosmetics | 200 to 1,000 | 8 | its own | 25,868 | 0.3417 | 0.2832 | +20.7% (+18.5% to +23.3%) |
| X5 | 50 to 200 | 52 | its own | 13,015 | 0.8148 | 0.7945 | +2.6% (+1.4% to +3.7%) |
| X5 | 200 to 1,000 | 84 | its own | 84,040 | 0.8014 | 0.8084 | -0.9% (-1.5% to -0.2%) |

## The full shops

All customers, every period, a mean over three seeds of ALS. The intervals are over the periods, which share customers and orders, so they are too narrow. The order lines of an item are all of them over the number of items.

| shop | orders, the median of the periods | order lines of an item | periods | "auto" | list a | change | without `own` | best sellers | change |
|---|---:|---|---:|---:|---:|---|---:|---:|---|
| uci | 20,652 | 54 to 137 | 16 | 3.1023 | 2.9353 | +5.7% (+4.6% to +6.8%) | 0.8811 | 0.5587 | +57.7% (+48.1% to +70.2%) |
| electronics | 90,993 | 7 to 19 | 6 | 0.1396 | 0.1321 | +5.7% (+2.4% to +8.2%) | 0.0636 | 0.0531 | +19.9% (+10.2% to +29.5%) |
| cosmetics | 56,026 | 11 to 18 | 2 | 0.6934 | 0.6517 | +6.4% (+5.4% to +7.4%) | 0.3626 | 0.2983 | +21.5% (+17.9% to +26.0%) |
| X5-1 | 235,714 | 37 to 52 | 2 | 3.0576 | 3.0138 | +1.5% (+1.3% to +1.7%) | 0.8112 | 0.8166 | -0.7% (-3.0% to +1.6%) |
| Ta-Feng | 74,966 | 21 to 27 | 2 | 0.8212 | 0.8461 | -2.9% (-11.3% to +3.0%) | 0.2168 | 0.1944 | +11.5% (+4.7% to +15.6%) |

By period:

| shop | period | orders | order lines of an item | "auto" | list a | change | without `own` | best sellers | change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uci | 1 | 9,603 | 54 | 3.3130 | 3.1464 | +5.3% | 0.8527 | 0.5029 | +69.5% |
| uci | 2 | 10,795 | 60 | 3.3853 | 3.2756 | +3.3% | 0.8211 | 0.4300 | +90.9% |
| uci | 3 | 11,960 | 65 | 3.1532 | 3.0594 | +3.1% | 0.9208 | 0.4038 | +128.0% |
| uci | 4 | 13,502 | 72 | 2.8365 | 2.7032 | +4.9% | 1.0073 | 0.6956 | +44.8% |
| uci | 5 | 15,455 | 81 | 3.2456 | 3.0673 | +5.8% | 1.0271 | 0.6678 | +53.8% |
| uci | 6 | 17,792 | 93 | 3.4878 | 3.1956 | +9.1% | 0.7660 | 0.5335 | +43.6% |
| uci | 7 | 19,552 | 101 | 2.7556 | 2.7152 | +1.5% | 0.6398 | 0.4260 | +50.2% |
| uci | 8 | 20,153 | 104 | 2.9869 | 2.8606 | +4.4% | 0.7379 | 0.5742 | +28.5% |
| uci | 9 | 21,152 | 108 | 2.9377 | 2.7812 | +5.6% | 0.7761 | 0.5623 | +38.0% |
| uci | 10 | 22,201 | 112 | 2.9717 | 2.8622 | +3.8% | 0.8307 | 0.6310 | +31.6% |
| uci | 11 | 23,476 | 118 | 2.9488 | 2.7320 | +7.9% | 0.8113 | 0.5088 | +59.4% |
| uci | 12 | 24,626 | 120 | 2.9353 | 2.7491 | +6.8% | 1.1946 | 0.8197 | +45.7% |
| uci | 13 | 25,996 | 125 | 2.8869 | 2.6773 | +7.8% | 0.9072 | 0.5451 | +66.4% |
| uci | 14 | 27,204 | 128 | 3.2730 | 2.9885 | +9.5% | 0.8913 | 0.5873 | +51.8% |
| uci | 15 | 28,433 | 132 | 3.3520 | 3.1290 | +7.1% | 0.8471 | 0.4960 | +70.8% |
| uci | 16 | 29,552 | 137 | 3.0040 | 2.9167 | +3.0% | 0.7985 | 0.4004 | +99.4% |
| electronics | 1 | 34,830 | 7 | 0.0769 | 0.0889 | -13.4% | 0.0431 | 0.0550 | -21.7% |
| electronics | 2 | 48,427 | 8 | 0.1084 | 0.1066 | +1.7% | 0.0496 | 0.0429 | +15.7% |
| electronics | 3 | 77,342 | 11 | 0.1070 | 0.0964 | +10.9% | 0.0631 | 0.0489 | +29.0% |
| electronics | 4 | 104,644 | 12 | 0.1033 | 0.0972 | +6.4% | 0.0564 | 0.0500 | +12.8% |
| electronics | 5 | 159,242 | 15 | 0.1849 | 0.1710 | +8.1% | 0.0626 | 0.0461 | +35.7% |
| electronics | 6 | 228,487 | 19 | 0.1584 | 0.1528 | +3.6% | 0.0777 | 0.0681 | +14.1% |
| cosmetics | 1 | 39,011 | 11 | 0.7076 | 0.6713 | +5.4% | 0.3923 | 0.3327 | +17.9% |
| cosmetics | 2 | 73,040 | 18 | 0.6794 | 0.6326 | +7.4% | 0.3335 | 0.2646 | +26.0% |
| X5-1 | 1 | 186,747 | 37 | 3.0393 | 2.9897 | +1.7% | 0.8497 | 0.8761 | -3.0% |
| X5-1 | 2 | 284,682 | 52 | 3.0732 | 3.0344 | +1.3% | 0.7784 | 0.7658 | +1.6% |
| Ta-Feng | 1 | 61,406 | 21 | 0.6757 | 0.7621 | -11.3% | 0.1667 | 0.1591 | +4.7% |
| Ta-Feng | 2 | 88,527 | 27 | 0.9441 | 0.9171 | +3.0% | 0.2591 | 0.2242 | +15.6% |
