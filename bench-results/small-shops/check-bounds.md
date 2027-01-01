# Which way gives a small shop what the simple list gives: the check

`small_lists.py recount` at 8cc21e6, by the rule of docs/DECISIONS.md, D344 and D346, with both ways fixed: for own items the simple list's order, below 50, for new ones the weights of small shops, below 10. The shops are new ones of `marketplace` and `megamarket`, of customers who stood in no judged shop of 0.6.0's run. Most of those who come back had been asked there as others all the same ([counts](check-bounds.md)). **It is no check on unread orders:** both marketplaces were judged for 0.6.0, D343 found the cause on them, the second part of the choice was made on them, and these shops share their weeks and their best sellers with the judged ones.

**With the bounds of the row for own items.**

The row for own items keeps to the bounds of D353 here: fewer than 50 who bought again, fewer than 250 who teach. No bound by share was taken. The other shops have today's way for own items. So many fall out: marketplace, 0: 0 of 1, with 32 to 32 who teach, and 0, 0, 1 with a bound of 1%, 2%, 5%; marketplace, 1 to 9: 0 of 632, with 21 to 68 who teach, and 0, 0, 0 with a bound of 1%, 2%, 5%; marketplace, 10 to 49: 0 of 464, with 22 to 82 who teach, and 0, 0, 0 with a bound of 1%, 2%, 5%; megamarket, 0: 0 of 3, with 21 to 23 who teach, and 0, 0, 3 with a bound of 1%, 2%, 5%; megamarket, 1 to 9: 0 of 2,116, with 20 to 46 who teach, and 0, 0, 0 with a bound of 1%, 2%, 5%; megamarket, 10 to 49: 0 of 878, with 20 to 141 who teach, and 0, 0, 0 with a bound of 1%, 2%, 5%. The counts are those of [check-2.md](check-2.md), and no shop was asked again.

Of the own customers who come back so many had been asked as others in 0.6.0's run, and so in the second part of the choice: marketplace, 0: 36 of 36, 100.0%; marketplace, 1 to 9: 29,468 of 29,496, 99.9%; marketplace, 10 to 49: 34,402 of 34,433, 99.9%; megamarket, 0: 140 of 180, 77.8%; megamarket, 1 to 9: 101,510 of 133,682, 75.9%; megamarket, 10 to 49: 128,497 of 169,132, 76.0%. The others of the check are asked for several shops: marketplace 109,700 requests of 28,263 customers; megamarket 299,700 requests of 123,655 customers. Their intervals are over draws of the shops alone, and so too narrow.

**By the rule the weights of small shops, below 10 and the simple list's order, below 50 may go in.**

`marketplace`: 1,200 shops cut, 103 of them refused by the split or without a customer who came back; `megamarket`: 3,600 shops cut, 603 of them refused by the split or without a customer who came back. 95% intervals over 10,000 draws of a cell's shops.

## New items, without `own`

An upper end that leaves out 0.33% of the draws decides, for 30 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| marketplace | 1 to 9 | 352 of 632 | 29,496 | +24.9% (+20.2% to +30.0%) | +40.0% (+34.7% to +45.7%) | +47.1% (+41.3% to +53.8%) | +10.6% (+8.8% to +12.6%) | +9.0% (+7.6% to +10.5%) | 8.9% |
| megamarket | 1 to 9 | 2,116 of 2,116 | 133,682 | +45.4% (+37.9% to +53.4%) | +31.5% (+24.3% to +39.0%) | +42.5% (+34.8% to +50.5%) | +88.3% (+77.0% to +100.4%) | +48.6% (+43.2% to +54.2%) | 14.1% |
| marketplace | 10 to 49 | 84 of 464 | 34,433 | +23.6% (+15.6% to +32.6%) | +39.5% (+29.6% to +51.0%) | +32.1% (+23.1% to +42.0%) | +2.0% (+1.2% to +2.9%) | +2.7% (+1.8% to +3.7%) | 15.4% |
| megamarket | 10 to 49 | 469 of 878 | 169,132 | +55.8% (+44.0% to +69.3%) | +25.3% (+17.4% to +33.6%) | +45.1% (+35.4% to +56.0%) | +13.8% (+11.2% to +16.6%) | +15.7% (+11.9% to +19.7%) | 22.9% |
| the mean of the two marketplaces | 1 to 9 |  |  | +35.1% (+30.7% to +39.8%) | +35.8% (+31.4% to +40.5%) | +44.8% (+39.9% to +49.9%) | +49.5% (+43.8% to +55.6%) | +28.8% (+26.0% to +31.7%) | 8.3% |
| the mean of the two marketplaces | 10 to 49 |  |  | +39.7% (+32.5% to +47.9%) | +32.4% (+26.1% to +39.4%) | +38.6% (+32.0% to +45.8%) | +7.9% (+6.5% to +9.3%) | +9.2% (+7.3% to +11.2%) | 14.0% |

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
| marketplace | 1 to 9 | 632 of 632 | 29,496 | +7.6% (+6.5% to +8.8%) | +8.8% (+7.6% to +10.0%) | +8.2% (+7.0% to +9.4%) | +11.5% (+10.1% to +12.8%) | +6.1% (+5.2% to +7.0%) | +8.2% (+7.3% to +9.1%) |  | +4.3% | 2.1% |
| megamarket | 1 to 9 | 2,116 of 2,116 | 133,682 | -0.3% (-0.6% to -0.0%) | +0.7% (+0.4% to +1.0%) | +0.6% (+0.3% to +0.9%) | +6.3% (+5.6% to +6.9%) | +5.3% (+4.7% to +5.9%) | +11.8% (+10.7% to +12.8%) |  | +116.5% | 0.6% |
| marketplace | 10 to 49 | 464 of 464 | 34,433 | +2.4% (+1.6% to +3.3%) | +3.3% (+2.5% to +4.2%) | +2.9% (+2.0% to +3.7%) | +6.4% (+5.4% to +7.5%) | +1.5% (+1.0% to +2.1%) | +3.5% (+2.9% to +4.2%) |  | -3.6% | 1.5% |
| megamarket | 10 to 49 | 878 of 878 | 169,132 | -0.2% (-0.5% to +0.0%) | +2.1% (+1.7% to +2.4%) | +1.1% (+0.7% to +1.4%) | +3.6% (+3.1% to +4.2%) | +3.4% (+2.9% to +3.8%) | +7.0% (+5.8% to +8.2%) |  | +2.2% | 0.5% |
| the mean of the two marketplaces | 1 to 9 |  |  | +3.6% (+3.0% to +4.2%) | +4.8% (+4.1% to +5.4%) | +4.4% (+3.8% to +5.0%) | +8.9% (+8.1% to +9.6%) | +5.7% (+5.1% to +6.2%) | +10.0% (+9.3% to +10.7%) | +29.8% (+23.2% to +37.2%) | +60.4% | 1.1% |
| the mean of the two marketplaces | 10 to 49 |  |  | +1.1% (+0.7% to +1.5%) | +2.7% (+2.3% to +3.2%) | +2.0% (+1.5% to +2.4%) | +5.0% (+4.4% to +5.6%) | +2.4% (+2.1% to +2.8%) | +5.3% (+4.6% to +6.0%) | +17.2% (+12.5% to +22.2%) | -0.7% | 0.8% |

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

## Equals parted by the latest purchase, after the check

**This came after the check, which asked the row above.** Equals among own items are parted by the latest purchase in place of the hundredth of the general weights, so that the own items are list a's. Counted from what was kept: list a's right own items, and the right new ones of both ways together, since as many places are left for these. The gateway counts sales by events and list a by customers, and at `uci` list a knows purchases that are over a year old, so the product's can differ by a few items. `"auto"`, own customers, within the bounds.

| shops of | source | who bought an own item again | shops | over today's | over list a | the row that was checked, over list a | new items over today's |
|---|---|---|---:|---|---|---|---:|
| the check | marketplace | 1 to 9 | 632 | +6.34% (+5.44% to +7.29%) | +7.91% (+6.77% to +9.07%) | +7.61% (+6.46% to +8.78%) | +4.3% |
| the check | megamarket | 1 to 9 | 2,116 | +5.92% (+5.34% to +6.53%) | +0.27% (+0.17% to +0.37%) | -0.33% (-0.64% to -0.04%) | +116.5% |
| the check | marketplace | 10 to 49 | 464 | +1.69% (+1.15% to +2.26%) | +2.62% (+1.82% to +3.44%) | +2.44% (+1.63% to +3.26%) | -3.6% |
| the check | megamarket | 10 to 49 | 878 | +4.00% (+3.51% to +4.48%) | +0.36% (+0.24% to +0.47%) | -0.24% (-0.53% to +0.04%) | +2.2% |
| the check | the mean of the two marketplaces | 1 to 9 |  | +6.13% (+5.59% to +6.70%) | +4.09% (+3.51% to +4.67%) | +3.64% (+3.04% to +4.25%) | +60.4% |
| the check | the mean of the two marketplaces | 10 to 49 |  | +2.85% (+2.48% to +3.21%) | +1.49% (+1.09% to +1.90%) | +1.10% (+0.67% to +1.53%) | -0.7% |
| chose | marketplace | 1 to 9 | 203 | +4.06% (+2.48% to +5.74%) | +6.13% (+4.24% to +8.10%) | +6.01% (+4.05% to +8.03%) | +0.5% |
| chose | megamarket | 1 to 9 | 177 | +5.83% (+3.87% to +7.85%) | +0.35% (+0.00% to +0.67%) | +0.21% (-0.93% to +1.32%) | +115.0% |
| chose | marketplace | 10 to 49 | 466 | +0.85% (+0.47% to +1.23%) | +3.38% (+2.62% to +4.17%) | +3.22% (+2.44% to +4.04%) | -5.0% |
| chose | megamarket | 10 to 49 | 474 | +3.05% (+2.47% to +3.63%) | +0.39% (+0.24% to +0.54%) | -0.17% (-0.53% to +0.18%) | -4.0% |
| chose | cosmetics | 1 to 9 | 53 | +11.27% (+6.98% to +16.46%) | -0.20% (-1.00% to +0.53%) | -1.03% (-2.16% to +0.08%) | -60.8% |
| chose | electronics | 1 to 9 | 157 | +7.20% (+5.04% to +9.70%) | +3.86% (+1.39% to +6.54%) | +3.49% (+0.96% to +6.22%) | +13.8% |
| chose | X5 | 10 to 49 | 91 | +2.75% (+1.85% to +3.71%) | -0.07% (-0.21% to +0.07%) | -0.26% (-0.62% to +0.10%) | -67.8% |
| chose | cosmetics | 10 to 49 | 181 | +4.79% (+3.55% to +6.20%) | +0.01% (-0.38% to +0.37%) | +0.21% (-0.33% to +0.72%) | -43.8% |
| chose | uci | 10 to 49 | 62 | -0.45% (-2.48% to +1.66%) | +0.10% (-0.11% to +0.40%) | -0.37% (-2.03% to +1.29%) | -59.3% |
| chose | the mean of the two marketplaces | 1 to 9 |  | +4.95% (+3.68% to +6.25%) | +3.24% (+2.28% to +4.24%) | +3.11% (+1.98% to +4.27%) | +57.7% |
| chose | the mean of the two marketplaces | 10 to 49 |  | +1.95% (+1.61% to +2.30%) | +1.88% (+1.49% to +2.29%) | +1.53% (+1.09% to +1.97%) | -4.5% |
| chose | the mean of those read before | 1 to 9 |  | +9.24% (+6.81% to +12.13%) | +1.83% (+0.52% to +3.22%) | +1.23% (-0.16% to +2.73%) | -23.5% |
| chose | the mean of those read before | 10 to 49 |  | +2.37% (+1.52% to +3.24%) | +0.01% (-0.14% to +0.18%) | -0.14% (-0.73% to +0.45%) | -56.9% |

## Customers with ten own items or more

Their lists hold own items alone. The shops of the check in which the row acts, by the row that was checked. With equals parted by the latest purchase these lists are list a's.

| source | who bought an own item again | customers | list a's right items | the row's | the row over list a |
|---|---|---:|---:|---:|---|
| marketplace | 0 | 1 | 1 | 1 | +0.00% (+0.00% to +0.00%) |
| marketplace | 1 to 9 | 2,215 | 1,898 | 1,870 | -1.48% (-2.37% to -0.55%) |
| marketplace | 10 to 49 | 2,753 | 2,642 | 2,619 | -0.87% (-1.53% to -0.22%) |
| megamarket | 0 | 54 | 34 | 30 | -11.76% (-18.75% to +25.00%) |
| megamarket | 1 to 9 | 43,704 | 27,970 | 27,699 | -0.97% (-1.42% to -0.51%) |
| megamarket | 10 to 49 | 55,212 | 36,728 | 36,375 | -0.96% (-1.37% to -0.57%) |
