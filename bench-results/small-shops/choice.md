# Which way gives a small shop what the simple list gives: the choice

`small_lists.py choose` at 3b43701, by the rule of docs/DECISIONS.md, D344, on small shops of `uci`, `electronics`, `cosmetics` and X5, which had all been read before. Every change is of right items of ten, with a 95% interval over 10,000 draws of a cell's shops. A group's is the mean over its cells. Today's is 0.6.0.

## Own items, with `own` "auto"

By the rule: **the simple list's order, below 50**.

Right items of ten for the shops' own customers, bought before + new:

| list | electronics, 0: 10 shops | cosmetics, 1 to 9: 53 shops | electronics, 1 to 9: 157 shops | X5, 10 to 49: 91 shops | cosmetics, 10 to 49: 181 shops | electronics, 10 to 49: 16 shops | uci, 10 to 49: 62 shops |
|---|---:|---:|---:|---:|---:|---:|---:|
| today's | 0.0524 + 0.0266 | 0.4279 + 0.1185 | 0.0753 + 0.0223 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the simple list's order, below 10 | 0.0641 + 0.0266 | 0.5565 + 0.0469 | 0.0789 + 0.0217 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the simple list's order, below 50 | 0.0641 + 0.0266 | 0.5565 + 0.0469 | 0.0789 + 0.0217 | 2.9585 + 0.0415 | 0.5896 + 0.0523 | 0.0779 + 0.0323 | 2.7930 + 0.0077 |
| the weights of small shops, below 10 | 0.0493 + 0.0266 | 0.4576 + 0.1085 | 0.0783 + 0.0218 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the weights of small shops, below 50 | 0.0493 + 0.0266 | 0.4602 + 0.1041 | 0.0784 + 0.0218 | 2.8761 + 0.1276 | 0.5336 + 0.0937 | 0.0777 + 0.0325 | 2.8182 + 0.0105 |
| list a | 0.0641 + 0.0289 | 0.5615 + 0.0477 | 0.0792 + 0.0215 | 2.9642 + 0.0440 | 0.5883 + 0.0523 | 0.0783 + 0.0306 | 2.8063 + 0.0049 |
| list b | 0.0633 + 0.0289 | 0.5108 + 0.0477 | 0.0782 + 0.0215 | 2.9364 + 0.0440 | 0.5468 + 0.0523 | 0.0781 + 0.0306 | 2.7524 + 0.0049 |
| list c | 0.0633 + 0.0289 | 0.5280 + 0.0477 | 0.0785 + 0.0215 | 2.9329 + 0.0440 | 0.5694 + 0.0523 | 0.0783 + 0.0306 | 2.8524 + 0.0049 |
| BM25 | 0.0633 + 0.0211 | 0.5433 + 0.0404 | 0.0758 + 0.0196 | 2.4931 + 0.2484 | 0.5577 + 0.0669 | 0.0764 + 0.0306 | 2.6112 + 0.0350 |

### the simple list's order, below 10

210 of 210 shops are below the border. An upper end that leaves out 0.53% of the draws decides, for 19 changes. **It passes.**

| source | who bought an own item again | shops | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -1.0% (-2.1% to +0.2%) | +8.0% (+5.7% to +10.3%) | +4.8% (+3.0% to +6.6%) | +3.4% (+0.7% to +6.2%) | +10.4% (+6.1% to +15.6%) | +13.7% (+10.1% to +17.8%) |  | -60.5% | 2.0% |
| electronics | 1 to 9 | 157 | 18,499 | -0.2% (-2.6% to +2.4%) | +0.9% (-1.7% to +3.5%) | +0.5% (-1.9% to +3.2%) | +5.5% (+2.7% to +8.5%) | +3.0% (+1.7% to +4.7%) | +2.2% (+1.4% to +3.2%) |  | -2.7% | 4.4% |
| the mean | 1 to 9 |  |  | -0.6% (-1.9% to +0.9%) | +4.4% (+2.7% to +6.2%) | +2.7% (+1.1% to +4.3%) | +4.4% (+2.5% to +6.5%) | +6.7% (+4.4% to +9.4%) | +7.9% (+6.1% to +10.0%) | -0.4% (-7.7% to +7.5%) | -31.6% | 2.4% |

### the simple list's order, below 50

544 of 544 shops are below the border. An upper end that leaves out 0.23% of the draws decides, for 44 changes. **It passes.**

| source | who bought an own item again | shops | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -1.0% (-2.1% to +0.2%) | +8.0% (+5.7% to +10.3%) | +4.8% (+3.0% to +6.6%) | +3.4% (+0.7% to +6.2%) | +10.4% (+6.1% to +15.6%) | +13.7% (+10.1% to +17.8%) |  | -60.5% | 2.1% |
| electronics | 1 to 9 | 157 | 18,499 | -0.2% (-2.6% to +2.4%) | +0.9% (-1.7% to +3.5%) | +0.5% (-1.9% to +3.2%) | +5.5% (+2.7% to +8.5%) | +3.0% (+1.7% to +4.7%) | +2.2% (+1.4% to +3.2%) |  | -2.7% | 4.8% |
| X5 | 10 to 49 | 91 | 5,563 | -0.3% (-0.6% to +0.1%) | +0.7% (+0.2% to +1.1%) | +0.8% (+0.2% to +1.4%) | +9.4% (+7.9% to +11.0%) | +2.5% (+1.7% to +3.4%) | +5.0% (+4.0% to +6.0%) |  | -68.2% | 0.7% |
| cosmetics | 10 to 49 | 181 | 31,444 | +0.2% (-0.3% to +0.7%) | +7.1% (+6.3% to +8.0%) | +3.3% (+2.6% to +3.9%) | +2.8% (+1.7% to +3.9%) | +5.0% (+3.8% to +6.4%) | +6.3% (+5.3% to +7.5%) |  | -43.8% | 1.0% |
| uci | 10 to 49 | 62 | 1,430 | -0.4% (-2.0% to +1.3%) | +1.6% (-0.7% to +3.7%) | -2.0% (-4.2% to +0.3%) | +5.8% (+2.6% to +9.1%) | -0.9% (-2.8% to +1.0%) | +4.4% (+2.8% to +6.1%) |  | -59.3% | 3.1% |
| the mean | 1 to 9 |  |  | -0.6% (-1.9% to +0.9%) | +4.4% (+2.7% to +6.2%) | +2.7% (+1.1% to +4.3%) | +4.4% (+2.5% to +6.5%) | +6.7% (+4.4% to +9.4%) | +7.9% (+6.1% to +10.0%) | -0.4% (-7.7% to +7.5%) | -31.6% | 2.6% |
| the mean | 10 to 49 |  |  | -0.1% (-0.7% to +0.4%) | +3.1% (+2.3% to +3.9%) | +0.7% (-0.1% to +1.5%) | +6.0% (+4.8% to +7.3%) | +2.2% (+1.4% to +3.1%) | +5.2% (+4.5% to +6.0%) | +17.2% (-22.6% to +93.6%) | -57.1% | 1.1% |

### the weights of small shops, below 10

210 of 210 shops are below the border. An upper end that leaves out 0.53% of the draws decides, for 19 changes. **It is refused:** over list a, cosmetics, 1 to 9: -7.1%; over list a, the mean, 1 to 9: -3.9%.

| source | who bought an own item again | shops | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -7.1% (-11.2% to -3.5%) | +1.3% (-3.5% to +5.6%) | -1.7% (-6.4% to +2.5%) | -3.0% (-8.1% to +1.4%) | +3.6% (+0.1% to +7.6%) | +3.5% (+0.4% to +6.8%) |  | -8.5% | 6.7% |
| electronics | 1 to 9 | 157 | 18,499 | -0.6% (-3.3% to +2.0%) | +0.4% (-2.4% to +3.2%) | +0.1% (-2.7% to +2.8%) | +5.0% (+2.1% to +8.0%) | +2.5% (+1.3% to +4.1%) | +1.9% (+1.2% to +2.6%) |  | -2.2% | 4.6% |
| the mean | 1 to 9 |  |  | -3.9% (-6.3% to -1.6%) | +0.9% (-1.9% to +3.5%) | -0.8% (-3.5% to +1.7%) | +1.0% (-1.9% to +3.8%) | +3.1% (+1.2% to +5.2%) | +2.7% (+1.1% to +4.4%) | +64.4% (+41.3% to +93.2%) | -5.3% | 4.1% |

### the weights of small shops, below 50

544 of 544 shops are below the border. An upper end that leaves out 0.23% of the draws decides, for 44 changes. **It is refused:** over list a, cosmetics, 1 to 9: -7.4%; over list a, cosmetics, 10 to 49: -2.1%; over list a, the mean, 1 to 9: -4.0%.

| source | who bought an own item again | shops | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -7.4% (-11.6% to -3.6%) | +1.0% (-3.9% to +5.4%) | -2.0% (-6.8% to +2.2%) | -3.3% (-8.4% to +1.1%) | +3.3% (-0.3% to +7.2%) | +1.9% (-1.4% to +5.3%) |  | -12.2% | 7.5% |
| electronics | 1 to 9 | 157 | 18,499 | -0.5% (-3.2% to +2.1%) | +0.5% (-2.2% to +3.3%) | +0.2% (-2.5% to +2.9%) | +5.1% (+2.2% to +8.1%) | +2.7% (+1.4% to +4.2%) | +1.6% (+0.9% to +2.4%) |  | -2.4% | 4.9% |
| X5 | 10 to 49 | 91 | 5,563 | -0.1% (-0.8% to +0.5%) | +0.8% (+0.2% to +1.3%) | +0.9% (+0.3% to +1.5%) | +9.6% (+8.1% to +11.1%) | +2.7% (+2.1% to +3.3%) | +4.6% (+3.7% to +5.5%) |  | -2.2% | 1.3% |
| cosmetics | 10 to 49 | 181 | 31,444 | -2.1% (-3.4% to -0.9%) | +4.7% (+3.2% to +6.0%) | +0.9% (-0.5% to +2.1%) | +0.4% (-1.2% to +2.0%) | +2.6% (+1.4% to +3.8%) | +0.6% (-0.6% to +1.8%) |  | +0.6% | 2.4% |
| uci | 10 to 49 | 62 | 1,430 | +0.6% (-1.1% to +2.3%) | +2.6% (+0.6% to +4.6%) | -1.0% (-3.0% to +1.0%) | +6.9% (+3.8% to +10.0%) | +0.1% (-1.8% to +1.9%) | +4.9% (+3.3% to +6.6%) |  | -44.4% | 3.2% |
| the mean | 1 to 9 |  |  | -4.0% (-6.4% to -1.7%) | +0.8% (-2.0% to +3.4%) | -0.9% (-3.6% to +1.6%) | +0.9% (-2.0% to +3.7%) | +3.0% (+1.1% to +5.1%) | +1.7% (+0.1% to +3.5%) | +59.7% (+36.9% to +88.6%) | -7.3% | 4.5% |
| the mean | 10 to 49 |  |  | -0.5% (-1.3% to +0.2%) | +2.7% (+1.8% to +3.5%) | +0.3% (-0.6% to +1.1%) | +5.6% (+4.4% to +6.9%) | +1.8% (+1.0% to +2.6%) | +3.3% (+2.6% to +4.1%) | +127.8% (+75.2% to +242.1%) | -15.3% | 1.4% |

## New items, without `own`

By the rule: **the simple list's order, below 5**.

Right items of ten for the shops' own customers:

| list | electronics, 0: 10 shops | cosmetics, 1 to 9: 53 shops | electronics, 1 to 9: 157 shops | X5, 10 to 49: 91 shops | cosmetics, 10 to 49: 181 shops | electronics, 10 to 49: 16 shops |
|---|---:|---:|---:|---:|---:|---:|
| today's | 0.0313 | 0.2521 | 0.0299 | 0.7359 | 0.2830 | 0.0445 |
| the simple list's order, below 5 | 0.0336 | 0.2521 | 0.0301 | 0.7359 | 0.2830 | 0.0448 |
| the simple list's order, below 10 | 0.0328 | 0.2546 | 0.0305 | 0.7334 | 0.2832 | 0.0448 |
| the weights of small shops, below 5 | 0.0328 | 0.2521 | 0.0312 | 0.7359 | 0.2830 | 0.0452 |
| the weights of small shops, below 10 | 0.0399 | 0.2532 | 0.0347 | 0.7359 | 0.2827 | 0.0450 |
| the best sellers | 0.0352 | 0.2636 | 0.0307 | 0.7440 | 0.2770 | 0.0381 |
| the simple way | 0.0242 | 0.2412 | 0.0232 | 0.7748 | 0.2700 | 0.0351 |
| BM25 | 0.0235 | 0.2053 | 0.0276 | 0.7367 | 0.2314 | 0.0398 |

### the simple list's order, below 5

21 of 157 shops are below the border. An upper end that leaves out 1.00% of the draws decides, for 10 changes. **It passes.**

| source | who bought an own item again | shops | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| electronics | 1 to 9 | 157 | 18,499 | -2.1% (-12.4% to +9.1%) | +29.3% (+14.6% to +45.7%) | +9.0% (-2.6% to +21.9%) | +0.4% (-1.3% to +2.2%) | +0.7% (-1.2% to +2.5%) | 17.4% |
| the mean | 1 to 9 |  |  | -2.1% (-12.4% to +9.1%) | +29.3% (+14.6% to +45.7%) | +9.0% (-2.6% to +21.9%) | +0.4% (-1.3% to +2.2%) | +0.7% (-1.2% to +2.5%) | 17.4% |

### the simple list's order, below 10

81 of 482 shops are below the border. An upper end that leaves out 0.33% of the draws decides, for 30 changes. **It is refused:** over the simple way, X5, 10 to 49: -5.3%.

| source | who bought an own item again | shops | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -3.4% (-8.3% to +1.1%) | +5.5% (-1.2% to +12.8%) | +24.0% (+15.6% to +33.7%) | +1.0% (+0.0% to +3.1%) | +0.7% (+0.0% to +2.1%) | 8.5% |
| electronics | 1 to 9 | 157 | 18,499 | -0.5% (-10.2% to +9.9%) | +31.4% (+17.5% to +47.0%) | +10.8% (+0.0% to +22.9%) | +2.0% (-3.7% to +8.7%) | +0.3% (-3.0% to +3.8%) | 18.2% |
| X5 | 10 to 49 | 91 | 5,563 | -1.4% (-4.1% to +1.2%) | -5.3% (-7.8% to -3.1%) | -0.4% (-3.5% to +2.7%) | -0.3% (-0.9% to +0.0%) | -0.6% (-1.6% to +0.0%) | 4.8% |
| cosmetics | 10 to 49 | 181 | 31,444 | +2.3% (+0.3% to +4.2%) | +4.9% (+2.7% to +7.3%) | +22.4% (+18.9% to +26.3%) | +0.1% (+0.0% to +0.3%) | +0.1% (+0.0% to +0.3%) | 3.6% |
| the mean | 1 to 9 |  |  | -2.0% (-7.4% to +3.7%) | +18.5% (+10.8% to +27.2%) | +17.4% (+10.6% to +25.3%) | +1.5% (-1.5% to +4.9%) | +0.5% (-1.3% to +2.4%) | 10.1% |
| the mean | 10 to 49 |  |  | +0.4% (-1.2% to +2.0%) | -0.2% (-1.8% to +1.4%) | +11.0% (+8.6% to +13.5%) | -0.1% (-0.4% to +0.1%) | -0.3% (-0.8% to +0.1%) | 2.9% |

### the weights of small shops, below 5

21 of 157 shops are below the border. An upper end that leaves out 1.00% of the draws decides, for 10 changes. **It passes.**

| source | who bought an own item again | shops | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| electronics | 1 to 9 | 157 | 18,499 | +1.8% (-8.8% to +13.5%) | +34.4% (+19.4% to +51.5%) | +13.3% (+1.5% to +26.5%) | +4.3% (+1.9% to +7.7%) | +5.0% (+2.4% to +8.2%) | 18.1% |
| the mean | 1 to 9 |  |  | +1.8% (-8.8% to +13.5%) | +34.4% (+19.4% to +51.5%) | +13.3% (+1.5% to +26.5%) | +4.3% (+1.9% to +7.7%) | +5.0% (+2.4% to +8.2%) | 18.1% |

### the weights of small shops, below 10

81 of 482 shops are below the border. An upper end that leaves out 0.33% of the draws decides, for 30 changes. **It is refused:** over the simple way, X5, 10 to 49: -5.0%.

| source | who bought an own item again | shops | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -3.9% (-8.8% to +0.7%) | +5.0% (-1.7% to +12.2%) | +23.3% (+15.2% to +32.8%) | +0.4% (+0.0% to +1.3%) | +0.4% (+0.0% to +1.2%) | 8.6% |
| electronics | 1 to 9 | 157 | 18,499 | +12.9% (+2.0% to +25.5%) | +49.1% (+33.3% to +68.5%) | +25.7% (+13.6% to +40.6%) | +15.7% (+9.4% to +23.4%) | +16.2% (+11.4% to +21.5%) | 21.3% |
| X5 | 10 to 49 | 91 | 5,563 | -1.1% (-3.8% to +1.5%) | -5.0% (-7.3% to -2.8%) | -0.1% (-3.1% to +3.0%) | +0.0% (-0.1% to +0.1%) | +0.3% (+0.0% to +0.9%) | 4.8% |
| cosmetics | 10 to 49 | 181 | 31,444 | +2.1% (+0.1% to +4.0%) | +4.7% (+2.5% to +7.2%) | +22.2% (+18.7% to +26.0%) | -0.1% (-0.3% to +0.0%) | -0.1% (-0.3% to +0.0%) | 3.6% |
| the mean | 1 to 9 |  |  | +4.5% (-1.5% to +11.2%) | +27.0% (+18.5% to +37.3%) | +24.5% (+17.3% to +33.4%) | +8.1% (+4.9% to +11.9%) | +8.3% (+5.9% to +11.0%) | 11.5% |
| the mean | 10 to 49 |  |  | +0.5% (-1.1% to +2.1%) | -0.2% (-1.8% to +1.5%) | +11.1% (+8.7% to +13.5%) | -0.1% (-0.2% to +0.1%) | +0.1% (-0.1% to +0.5%) | 2.9% |

## Both ways together, with `own` "auto"

**They pass.**

| source | who bought an own item again | shops | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| cosmetics | 1 to 9 | 53 | 5,763 | -1.0% (-2.1% to +0.2%) | +8.0% (+5.7% to +10.3%) | +4.8% (+3.0% to +6.6%) | +3.4% (+0.7% to +6.2%) | +10.4% (+6.1% to +15.6%) | +13.7% (+10.1% to +17.8%) |  | -60.5% | 2.1% |
| electronics | 1 to 9 | 157 | 18,499 | -0.2% (-2.6% to +2.4%) | +0.9% (-1.7% to +3.5%) | +0.5% (-2.0% to +3.1%) | +5.5% (+2.7% to +8.5%) | +3.0% (+1.6% to +4.7%) | +2.4% (+1.3% to +3.5%) |  | -2.7% | 4.7% |
| X5 | 10 to 49 | 91 | 5,563 | -0.3% (-0.6% to +0.1%) | +0.7% (+0.2% to +1.1%) | +0.8% (+0.2% to +1.4%) | +9.4% (+7.9% to +11.0%) | +2.5% (+1.7% to +3.4%) | +5.0% (+4.0% to +6.0%) |  | -68.2% | 0.7% |
| cosmetics | 10 to 49 | 181 | 31,444 | +0.2% (-0.3% to +0.7%) | +7.1% (+6.3% to +8.0%) | +3.3% (+2.6% to +3.9%) | +2.8% (+1.7% to +3.9%) | +5.0% (+3.8% to +6.4%) | +6.3% (+5.3% to +7.5%) |  | -43.8% | 1.0% |
| uci | 10 to 49 | 62 | 1,430 | -0.4% (-2.0% to +1.3%) | +1.6% (-0.7% to +3.7%) | -2.0% (-4.2% to +0.3%) | +5.8% (+2.6% to +9.1%) | -0.9% (-2.8% to +1.0%) | +4.4% (+2.8% to +6.1%) |  | -59.3% | 3.1% |
| the mean | 1 to 9 |  |  | -0.6% (-1.9% to +0.8%) | +4.4% (+2.7% to +6.1%) | +2.7% (+1.1% to +4.2%) | +4.4% (+2.5% to +6.5%) | +6.7% (+4.4% to +9.4%) | +8.0% (+6.2% to +10.1%) | -0.4% (-7.7% to +7.4%) | -31.6% | 2.6% |
| the mean | 10 to 49 |  |  | -0.1% (-0.7% to +0.4%) | +3.1% (+2.3% to +3.9%) | +0.7% (-0.1% to +1.5%) | +6.0% (+4.8% to +7.3%) | +2.2% (+1.4% to +3.1%) | +5.2% (+4.5% to +6.0%) | +17.2% (-22.6% to +93.6%) | -57.1% | 1.1% |

## New items, looked at after the choice

In no rule. In how many shops of each cell a way acts, how the weights of small shops stand beside the simple list's order there, and how today's stands beside the simple way.

| border | source | who bought an own item again | shops | below the border | the weights over the order | others | today's over the simple way |
|---|---|---|---:|---:|---|---|---|
| below 5 | electronics | 1 to 9 | 157 | 21 | +4.0% (+1.2% to +7.4%) | +4.3% (+1.9% to +7.2%) | +28.8% (+14.1% to +45.3%) |
| below 5 | the mean | 1 to 9 |  |  | +4.0% (+1.2% to +7.4%) | +4.3% (+1.9% to +7.2%) | +28.8% (+14.1% to +45.3%) |
| below 10 | cosmetics | 1 to 9 | 53 | 1 | -0.5% (-1.7% to +0.0%) | -0.3% (-0.9% to +0.0%) | +4.5% (-2.2% to +11.8%) |
| below 10 | electronics | 1 to 9 | 157 | 77 | +13.5% (+6.7% to +21.8%) | +15.8% (+11.3% to +21.0%) | +28.8% (+14.0% to +45.8%) |
| below 10 | X5 | 10 to 49 | 91 | 2 | +0.3% (+0.0% to +0.9%) | +0.9% (+0.0% to +2.6%) | -5.0% (-7.4% to -2.8%) |
| below 10 | cosmetics | 10 to 49 | 181 | 1 | -0.2% (-0.6% to +0.0%) | -0.2% (-0.5% to +0.0%) | +4.8% (+2.7% to +7.2%) |
| below 10 | the mean | 1 to 9 |  |  | +6.5% (+3.0% to +10.7%) | +7.7% (+5.5% to +10.4%) | +16.7% (+8.5% to +25.8%) |
| below 10 | the mean | 10 to 49 |  |  | +0.1% (-0.2% to +0.4%) | +0.4% (-0.2% to +1.3%) | -0.1% (-1.7% to +1.6%) |

## The weights of small shops

What each source's shops below a border teach. A judged source has the mean of the others.

| | vector_score | cooc_count | popular_score | item_norm | last_item_cosine | log_history_len | window_count | item_age | pair_share | nearest_cosine | recent_count | times bought | bought again |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| own items, below 10, electronics | -0.380 | -0.090 | -0.335 | 0.284 | 0.527 | -0.032 | 0.497 | -0.003 | 0.073 | -0.049 | 0.203 | 2.086 | 0.227 |
| own items, below 10, cosmetics | 0.413 | -0.000 | -0.412 | -0.124 | 0.143 | -0.382 | 0.313 | 0.138 | 0.082 | -0.203 | 0.136 | 3.405 | 0.150 |
| own items, below 10, uci | 1.906 | 0.155 | -0.125 | 0.589 | 0.025 | -0.134 | 0.466 | -0.103 | 0.022 | 0.291 | -0.012 | 1.541 | 0.250 |
| own items, below 10, X5 | -0.679 | -0.108 | -0.039 | 1.237 | 0.155 | 0.058 | 0.242 | 0.062 | 0.066 | 0.349 | 0.041 | 2.049 | 0.147 |
| own items, below 10, **the mean** | 0.315 | -0.011 | -0.228 | 0.496 | 0.213 | -0.122 | 0.379 | 0.023 | 0.061 | 0.097 | 0.092 | 2.270 | 0.194 |
| own items, below 50, electronics | -0.428 | -0.045 | -0.234 | 0.341 | 0.566 | -0.028 | 0.457 | -0.015 | 0.076 | 0.004 | 0.186 | 2.026 | 0.221 |
| own items, below 50, cosmetics | 0.292 | -0.136 | -0.340 | -0.046 | 0.168 | -0.384 | 0.253 | 0.118 | 0.150 | -0.143 | 0.138 | 3.509 | 0.185 |
| own items, below 50, uci | 1.471 | -0.046 | -0.108 | 0.584 | 0.016 | -0.114 | 0.387 | -0.150 | 0.132 | 0.406 | -0.030 | 1.509 | 0.249 |
| own items, below 50, X5 | -0.226 | -0.082 | 0.284 | 0.621 | 0.155 | 0.122 | 0.187 | 0.056 | 0.141 | 0.340 | -0.021 | 2.106 | 0.096 |
| own items, below 50, **the mean** | 0.277 | -0.077 | -0.099 | 0.375 | 0.227 | -0.101 | 0.321 | 0.002 | 0.125 | 0.152 | 0.068 | 2.287 | 0.188 |

| | vector_score | cooc_count | popular_score | item_norm | last_item_cosine | log_history_len | window_count | item_age | pair_share | nearest_cosine | recent_count | partner_sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| new items, below 5, electronics | -0.067 | 0.334 | -0.348 | 0.625 | -0.148 | -0.000 | 0.952 | 0.185 | 0.081 | 0.287 | 0.216 | 0.051 |
| new items, below 5, cosmetics | 0.368 | -0.016 | 0.142 | 1.771 | 0.211 | 0.000 | 0.727 | 0.291 | 0.148 | 0.171 | 0.126 | 0.049 |
| new items, below 5, uci | 4.924 | 0.452 | -0.222 | 1.171 | 0.007 | 0.000 | 0.562 | -0.117 | -0.073 | 0.108 | 0.018 | 0.050 |
| new items, below 5, X5 | -0.700 | 0.112 | -0.990 | 3.225 | 0.161 | -0.000 | 0.476 | 0.301 | 0.033 | 0.067 | -0.135 | 0.129 |
| new items, below 5, **the mean** | 1.131 | 0.220 | -0.354 | 1.698 | 0.057 | -0.000 | 0.679 | 0.165 | 0.047 | 0.158 | 0.056 | 0.070 |
| new items, below 10, electronics | -0.046 | 0.316 | -0.317 | 0.736 | -0.051 | -0.000 | 0.879 | 0.177 | 0.087 | 0.213 | 0.201 | 0.062 |
| new items, below 10, cosmetics | 0.580 | -0.141 | 0.376 | 1.344 | 0.179 | -0.000 | 0.680 | 0.313 | 0.189 | 0.067 | 0.053 | 0.064 |
| new items, below 10, uci | 4.343 | 0.481 | -0.134 | 1.259 | 0.004 | -0.000 | 0.562 | -0.134 | -0.070 | 0.150 | -0.029 | 0.060 |
| new items, below 10, X5 | 0.837 | 0.078 | -1.367 | 3.061 | 0.029 | 0.000 | 0.572 | 0.321 | 0.066 | 0.085 | 0.039 | 0.103 |
| new items, below 10, **the mean** | 1.428 | 0.184 | -0.361 | 1.600 | 0.040 | -0.000 | 0.673 | 0.169 | 0.068 | 0.129 | 0.066 | 0.072 |
