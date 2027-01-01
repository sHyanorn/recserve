# Which way gives a small shop what the simple list gives: the check

`small_lists.py check` at 86bfcb0, by the rule of docs/DECISIONS.md, D344 and D346, with both ways fixed: for own items the simple list's order, below 50, for new ones the weights of small shops, below 10. The shops are new ones of `marketplace` and `megamarket`, of customers who stood in no judged shop of 0.6.0's run. Most of those who come back had been asked there as others all the same ([counts](check-bounds.md)). **It is no check on unread orders:** both marketplaces were judged for 0.6.0, D343 found the cause on them, the second part of the choice was made on them, and these shops share their weeks and their best sellers with the judged ones.

**By the rule the weights of small shops, below 10 and the simple list's order, below 50 may go in.**

`marketplace`: 1,200 shops cut, 103 of them refused by the split or without a customer who came back; `megamarket`: 3,600 shops cut, 603 of them refused by the split or without a customer who came back. 95% intervals over 10,000 draws of a cell's shops.

## New items, without `own`

An upper end that leaves out 0.33% of the draws decides, for 30 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| marketplace | 1 to 9 | 352 of 632 | 29,496 | +24.9% (+20.1% to +30.1%) | +40.0% (+34.7% to +45.8%) | +47.1% (+41.3% to +53.6%) | +10.6% (+8.7% to +12.6%) | +9.0% (+7.5% to +10.5%) | 9.0% |
| megamarket | 1 to 9 | 2,116 of 2,116 | 133,682 | +45.4% (+38.0% to +53.2%) | +31.5% (+24.4% to +39.1%) | +42.5% (+34.7% to +50.6%) | +88.3% (+77.3% to +100.6%) | +48.6% (+43.3% to +54.2%) | 13.8% |
| marketplace | 10 to 49 | 84 of 464 | 34,433 | +23.6% (+15.6% to +32.8%) | +39.5% (+29.4% to +51.3%) | +32.1% (+23.3% to +42.1%) | +2.0% (+1.2% to +3.0%) | +2.7% (+1.8% to +3.7%) | 15.6% |
| megamarket | 10 to 49 | 469 of 878 | 169,132 | +55.8% (+44.1% to +68.9%) | +25.3% (+17.6% to +33.5%) | +45.1% (+35.4% to +55.8%) | +13.8% (+11.1% to +16.6%) | +15.7% (+12.1% to +19.7%) | 22.5% |
| the mean of the two marketplaces | 1 to 9 |  |  | +35.1% (+30.7% to +39.9%) | +35.8% (+31.4% to +40.5%) | +44.8% (+40.0% to +49.9%) | +49.5% (+43.8% to +55.7%) | +28.8% (+26.1% to +31.7%) | 8.3% |
| the mean of the two marketplaces | 10 to 49 |  |  | +39.7% (+32.7% to +47.7%) | +32.4% (+26.1% to +39.5%) | +38.6% (+32.0% to +45.8%) | +7.9% (+6.5% to +9.4%) | +9.2% (+7.3% to +11.2%) | 13.6% |

| list | megamarket, 0: 3 shops | marketplace, 1 to 9: 632 shops | megamarket, 1 to 9: 2116 shops | marketplace, 10 to 49: 464 shops | megamarket, 10 to 49: 878 shops |
|---|---:|---:|---:|---:|---:|
| today's | 0.0000 | 0.1412 | 0.0094 | 0.1621 | 0.0266 |
| the weights of small shops, below 10 | 0.0056 | 0.1562 | 0.0177 | 0.1653 | 0.0302 |
| the best sellers | 0.0111 | 0.1369 | 0.0122 | 0.1574 | 0.0225 |
| the simple way | 0.0056 | 0.1218 | 0.0135 | 0.1457 | 0.0276 |
| BM25 | 0.0167 | 0.1177 | 0.0124 | 0.1459 | 0.0237 |

## With `own` "auto", the way of own items beside the way of new ones

An upper end that leaves out 0.26% of the draws decides, for 38 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 632 of 632 | 29,496 | +7.6% (+6.5% to +8.8%) | +8.8% (+7.6% to +10.0%) | +8.2% (+7.0% to +9.4%) | +11.5% (+10.2% to +12.8%) | +6.1% (+5.1% to +7.0%) | +8.2% (+7.3% to +9.1%) |  | +4.3% | 2.2% |
| megamarket | 1 to 9 | 2,116 of 2,116 | 133,682 | -0.3% (-0.6% to -0.0%) | +0.7% (+0.4% to +1.0%) | +0.6% (+0.3% to +0.9%) | +6.3% (+5.6% to +6.9%) | +5.3% (+4.7% to +5.8%) | +11.8% (+10.8% to +12.8%) |  | +116.5% | 0.6% |
| marketplace | 10 to 49 | 464 of 464 | 34,433 | +2.4% (+1.6% to +3.3%) | +3.3% (+2.5% to +4.2%) | +2.9% (+2.0% to +3.7%) | +6.4% (+5.4% to +7.5%) | +1.5% (+1.0% to +2.1%) | +3.5% (+2.9% to +4.2%) |  | -3.6% | 1.5% |
| megamarket | 10 to 49 | 878 of 878 | 169,132 | -0.2% (-0.5% to +0.0%) | +2.1% (+1.7% to +2.4%) | +1.1% (+0.8% to +1.4%) | +3.6% (+3.1% to +4.2%) | +3.4% (+2.9% to +3.8%) | +7.0% (+5.9% to +8.3%) |  | +2.2% | 0.5% |
| the mean of the two marketplaces | 1 to 9 |  |  | +3.6% (+3.0% to +4.2%) | +4.8% (+4.1% to +5.4%) | +4.4% (+3.8% to +5.0%) | +8.9% (+8.1% to +9.6%) | +5.7% (+5.1% to +6.2%) | +10.0% (+9.3% to +10.7%) | +29.8% (+23.3% to +37.3%) | +60.4% | 1.1% |
| the mean of the two marketplaces | 10 to 49 |  |  | +1.1% (+0.7% to +1.5%) | +2.7% (+2.2% to +3.2%) | +2.0% (+1.5% to +2.4%) | +5.0% (+4.4% to +5.6%) | +2.4% (+2.1% to +2.8%) | +5.3% (+4.6% to +6.0%) | +17.2% (+12.6% to +22.3%) | -0.7% | 0.8% |

| list | megamarket, 0: 3 shops | marketplace, 1 to 9: 632 shops | megamarket, 1 to 9: 2116 shops | marketplace, 10 to 49: 464 shops | megamarket, 10 to 49: 878 shops |
|---|---:|---:|---:|---:|---:|
| today's | 0.2167 + 0.0000 | 0.2226 + 0.1076 | 0.3160 + 0.0018 | 0.2506 + 0.1197 | 0.3284 + 0.0060 |
| own items alone | 0.2778 + 0.0000 | 0.2380 + 0.1013 | 0.3307 + 0.0017 | 0.2604 + 0.1131 | 0.3395 + 0.0055 |
| new items alone | 0.2167 + 0.0000 | 0.2226 + 0.1199 | 0.3147 + 0.0043 | 0.2506 + 0.1221 | 0.3283 + 0.0067 |
| both | 0.2778 + 0.0000 | 0.2380 + 0.1123 | 0.3307 + 0.0039 | 0.2604 + 0.1154 | 0.3395 + 0.0062 |
| list a | 0.3000 + 0.0000 | 0.2389 + 0.0866 | 0.3327 + 0.0030 | 0.2611 + 0.1058 | 0.3416 + 0.0049 |
| list b | 0.3056 + 0.0000 | 0.2354 + 0.0866 | 0.3292 + 0.0030 | 0.2579 + 0.1058 | 0.3338 + 0.0049 |
| list c | 0.3056 + 0.0000 | 0.2372 + 0.0866 | 0.3296 + 0.0030 | 0.2596 + 0.1058 | 0.3371 + 0.0049 |
| BM25 | 0.2667 + 0.0000 | 0.2226 + 0.0916 | 0.3117 + 0.0032 | 0.2437 + 0.1094 | 0.3287 + 0.0049 |
