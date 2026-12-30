# Which way gives a small shop what the simple list gives: both parts of the choice

`small_lists.py choose` at bf128ec, by the rule of docs/DECISIONS.md, D346, on small shops of `uci`, `electronics`, `cosmetics` and X5, and on the judged shops of `marketplace` and `megamarket`. All had been read before. Every change is of right items of ten, with a 95% interval over 10,000 draws of a cell's shops. A group's is the mean over its cells, for each part by itself. Beside the simple lists a cell has the shops in which the way acts, beside today's all of them. Today's is 0.6.0. The weights of small shops are those of [choice.md](choice.md); the marketplaces taught none of them.

## Own items, with `own` "auto"

By the rule: **the simple list's order, below 50**.

Right items of ten for the shops' own customers, bought before + new:

| list | marketplace, 1 to 9: 203 shops | megamarket, 1 to 9: 177 shops | marketplace, 10 to 49: 466 shops | megamarket, 10 to 49: 474 shops | electronics, 0: 10 shops | cosmetics, 1 to 9: 53 shops | electronics, 1 to 9: 157 shops | X5, 10 to 49: 91 shops | cosmetics, 10 to 49: 181 shops | electronics, 10 to 49: 16 shops | uci, 10 to 49: 62 shops |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| today's | 0.2099 + 0.1103 | 0.3153 + 0.0018 | 0.2426 + 0.1302 | 0.3246 + 0.0063 | 0.0524 + 0.0266 | 0.4279 + 0.1185 | 0.0753 + 0.0223 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the simple list's order, below 10 | 0.2220 + 0.1021 | 0.3313 + 0.0017 | 0.2426 + 0.1302 | 0.3246 + 0.0063 | 0.0641 + 0.0266 | 0.5565 + 0.0469 | 0.0789 + 0.0217 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the simple list's order, below 50 | 0.2220 + 0.1021 | 0.3313 + 0.0017 | 0.2518 + 0.1233 | 0.3330 + 0.0057 | 0.0641 + 0.0266 | 0.5565 + 0.0469 | 0.0789 + 0.0217 | 2.9585 + 0.0415 | 0.5896 + 0.0523 | 0.0779 + 0.0323 | 2.7930 + 0.0077 |
| the simple list's order, placed by today's line, below 10 | 0.2174 + 0.1042 | 0.3307 + 0.0018 | 0.2426 + 0.1302 | 0.3246 + 0.0063 | 0.0524 + 0.0266 | 0.4597 + 0.1031 | 0.0785 + 0.0218 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the simple list's order, placed by today's line, below 50 | 0.2174 + 0.1042 | 0.3307 + 0.0018 | 0.2505 + 0.1252 | 0.3318 + 0.0062 | 0.0524 + 0.0266 | 0.4597 + 0.1031 | 0.0785 + 0.0218 | 2.7985 + 0.1562 | 0.5429 + 0.0865 | 0.0779 + 0.0323 | 2.7510 + 0.0147 |
| the weights of small shops, below 10 | 0.2137 + 0.1091 | 0.3308 + 0.0018 | 0.2426 + 0.1302 | 0.3246 + 0.0063 | 0.0493 + 0.0266 | 0.4576 + 0.1085 | 0.0783 + 0.0218 | 2.7953 + 0.1305 | 0.5182 + 0.0931 | 0.0764 + 0.0349 | 2.8077 + 0.0189 |
| the weights of small shops, below 50 | 0.2154 + 0.1080 | 0.3295 + 0.0018 | 0.2488 + 0.1287 | 0.3337 + 0.0062 | 0.0493 + 0.0266 | 0.4602 + 0.1041 | 0.0784 + 0.0218 | 2.8761 + 0.1276 | 0.5336 + 0.0937 | 0.0777 + 0.0325 | 2.8182 + 0.0105 |
| list a | 0.2224 + 0.0915 | 0.3318 + 0.0027 | 0.2524 + 0.1114 | 0.3349 + 0.0047 | 0.0641 + 0.0289 | 0.5615 + 0.0477 | 0.0792 + 0.0215 | 2.9642 + 0.0440 | 0.5883 + 0.0523 | 0.0783 + 0.0306 | 2.8063 + 0.0049 |
| list b | 0.2197 + 0.0915 | 0.3296 + 0.0027 | 0.2498 + 0.1114 | 0.3271 + 0.0047 | 0.0633 + 0.0289 | 0.5108 + 0.0477 | 0.0782 + 0.0215 | 2.9364 + 0.0440 | 0.5468 + 0.0523 | 0.0781 + 0.0306 | 2.7524 + 0.0049 |
| list c | 0.2209 + 0.0915 | 0.3279 + 0.0027 | 0.2516 + 0.1114 | 0.3300 + 0.0047 | 0.0633 + 0.0289 | 0.5280 + 0.0477 | 0.0785 + 0.0215 | 2.9329 + 0.0440 | 0.5694 + 0.0523 | 0.0783 + 0.0306 | 2.8490 + 0.0049 |
| BM25 | 0.2080 + 0.0963 | 0.3098 + 0.0032 | 0.2351 + 0.1204 | 0.3238 + 0.0046 | 0.0633 + 0.0211 | 0.5433 + 0.0404 | 0.0758 + 0.0196 | 2.4931 + 0.2484 | 0.5577 + 0.0669 | 0.0764 + 0.0306 | 2.6112 + 0.0350 |

### the simple list's order, below 10

An upper end that leaves out 0.26% of the draws decides, for 38 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +3.3% (+1.4% to +5.1%) | +4.2% (+2.3% to +6.2%) | +3.7% (+1.9% to +5.7%) | +6.5% (+4.1% to +9.0%) | +1.2% (+0.0% to +2.5%) | +4.9% (+4.0% to +5.9%) |  | -7.4% | 3.4% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -0.4% (-1.6% to +0.7%) | +0.2% (-1.1% to +1.6%) | +0.8% (-0.6% to +2.2%) | +6.4% (+4.1% to +8.8%) | +5.0% (+3.2% to +7.0%) | +5.2% (+3.7% to +6.8%) |  | -5.0% | 2.1% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -1.0% (-2.1% to +0.2%) | +8.0% (+5.7% to +10.3%) | +4.8% (+2.9% to +6.6%) | +3.4% (+0.8% to +6.2%) | +10.4% (+6.0% to +15.6%) | +13.7% (+10.1% to +17.8%) |  | -60.5% | 2.1% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | -0.2% (-2.7% to +2.4%) | +0.9% (-1.7% to +3.5%) | +0.5% (-2.0% to +3.1%) | +5.5% (+2.6% to +8.5%) | +3.0% (+1.7% to +4.7%) | +2.2% (+1.4% to +3.2%) |  | -2.7% | 4.7% |
| the mean of the two marketplaces | 1 to 9 |  |  | +1.4% (+0.3% to +2.5%) | +2.2% (+1.0% to +3.4%) | +2.3% (+1.1% to +3.5%) | +6.5% (+4.8% to +8.2%) | +3.1% (+2.0% to +4.2%) | +5.0% (+4.2% to +6.0%) | -12.5% (-26.5% to +9.0%) | -6.2% | 2.0% |
| the mean of those read before | 1 to 9 |  |  | -0.6% (-2.0% to +0.8%) | +4.4% (+2.7% to +6.2%) | +2.7% (+1.1% to +4.2%) | +4.4% (+2.5% to +6.5%) | +6.7% (+4.4% to +9.4%) | +7.9% (+6.1% to +10.0%) | -0.4% (-7.8% to +7.6%) | -31.6% | 2.6% |

### the simple list's order, below 50

An upper end that leaves out 0.12% of the draws decides, for 82 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +3.3% (+1.4% to +5.1%) | +4.2% (+2.3% to +6.2%) | +3.7% (+1.9% to +5.7%) | +6.5% (+4.1% to +9.0%) | +1.2% (+0.0% to +2.5%) | +4.9% (+4.0% to +5.9%) |  | -7.4% | 3.6% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -0.4% (-1.6% to +0.7%) | +0.2% (-1.1% to +1.6%) | +0.8% (-0.6% to +2.2%) | +6.4% (+4.1% to +8.8%) | +5.0% (+3.2% to +7.0%) | +5.2% (+3.7% to +6.8%) |  | -5.0% | 2.3% |
| marketplace | 10 to 49 | 466 of 466 | 42,046 | +3.1% (+2.3% to +3.9%) | +3.9% (+3.1% to +4.7%) | +3.3% (+2.6% to +4.2%) | +5.5% (+4.6% to +6.4%) | +0.6% (+0.2% to +0.9%) | +2.7% (+2.3% to +3.0%) |  | -5.3% | 1.6% |
| megamarket | 10 to 49 | 474 of 474 | 115,474 | -0.3% (-0.6% to +0.1%) | +2.1% (+1.6% to +2.5%) | +1.2% (+0.8% to +1.6%) | +3.1% (+2.5% to +3.8%) | +2.4% (+1.9% to +2.9%) | +5.4% (+4.7% to +6.1%) |  | -8.7% | 0.7% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -1.0% (-2.1% to +0.1%) | +8.0% (+5.7% to +10.3%) | +4.8% (+3.0% to +6.6%) | +3.4% (+0.6% to +6.2%) | +10.4% (+6.1% to +15.7%) | +13.7% (+10.1% to +17.8%) |  | -60.5% | 2.2% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | -0.2% (-2.7% to +2.4%) | +0.9% (-1.7% to +3.5%) | +0.5% (-2.0% to +3.1%) | +5.5% (+2.7% to +8.5%) | +3.0% (+1.7% to +4.7%) | +2.2% (+1.4% to +3.2%) |  | -2.7% | 5.0% |
| X5 | 10 to 49 | 91 of 91 | 5,563 | -0.3% (-0.6% to +0.1%) | +0.7% (+0.2% to +1.1%) | +0.8% (+0.2% to +1.4%) | +9.4% (+7.9% to +11.0%) | +2.5% (+1.7% to +3.4%) | +5.0% (+4.0% to +6.0%) |  | -68.2% | 0.7% |
| cosmetics | 10 to 49 | 181 of 181 | 31,444 | +0.2% (-0.3% to +0.7%) | +7.1% (+6.3% to +8.0%) | +3.3% (+2.6% to +4.0%) | +2.8% (+1.7% to +3.9%) | +5.0% (+3.8% to +6.4%) | +6.3% (+5.3% to +7.5%) |  | -43.8% | 1.0% |
| uci | 10 to 49 | 62 of 62 | 1,430 | -0.4% (-2.0% to +1.3%) | +1.6% (-0.7% to +3.7%) | -1.9% (-4.1% to +0.3%) | +5.8% (+2.7% to +9.1%) | -0.9% (-2.8% to +1.0%) | +4.4% (+2.9% to +6.1%) |  | -59.3% | 3.3% |
| the mean of the two marketplaces | 1 to 9 |  |  | +1.4% (+0.3% to +2.5%) | +2.2% (+1.0% to +3.4%) | +2.3% (+1.1% to +3.5%) | +6.5% (+4.8% to +8.2%) | +3.1% (+2.0% to +4.2%) | +5.0% (+4.2% to +6.0%) | -12.5% (-26.5% to +9.0%) | -6.2% | 2.2% |
| the mean of the two marketplaces | 10 to 49 |  |  | +1.4% (+1.0% to +1.9%) | +3.0% (+2.5% to +3.4%) | +2.3% (+1.8% to +2.7%) | +4.3% (+3.8% to +4.9%) | +1.5% (+1.2% to +1.8%) | +4.0% (+3.6% to +4.4%) | +16.1% (+10.1% to +22.8%) | -7.0% | 0.9% |
| the mean of those read before | 1 to 9 |  |  | -0.6% (-1.9% to +0.8%) | +4.4% (+2.7% to +6.2%) | +2.7% (+1.1% to +4.3%) | +4.4% (+2.5% to +6.5%) | +6.7% (+4.4% to +9.4%) | +7.9% (+6.1% to +10.0%) | -0.4% (-7.8% to +7.3%) | -31.6% | 2.7% |
| the mean of those read before | 10 to 49 |  |  | -0.1% (-0.7% to +0.4%) | +3.1% (+2.3% to +3.9%) | +0.7% (-0.1% to +1.5%) | +6.0% (+4.8% to +7.3%) | +2.2% (+1.4% to +3.1%) | +5.2% (+4.5% to +6.0%) | +17.2% (-22.6% to +94.8%) | -57.1% | 1.2% |

### the simple list's order, placed by today's line, below 10

An upper end that leaves out 0.26% of the draws decides, for 38 changes. **It is refused:** over list a, cosmetics, 1 to 9: -7.6%; over list a, the mean of those read before, 1 to 9: -4.0%.

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +2.4% (+0.3% to +4.6%) | +3.3% (+1.2% to +5.5%) | +2.9% (+0.8% to +5.1%) | +5.7% (+3.2% to +8.2%) | +0.4% (-0.7% to +1.5%) | +4.1% (+3.2% to +5.0%) |  | -5.5% | 3.9% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -0.6% (-1.8% to +0.6%) | +0.1% (-1.3% to +1.4%) | +0.6% (-0.8% to +2.0%) | +6.2% (+3.9% to +8.6%) | +4.9% (+3.0% to +6.8%) | +4.0% (+2.7% to +5.5%) |  | +0.0% | 2.2% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -7.6% (-13.1% to -2.9%) | +0.7% (-5.5% to +6.2%) | -2.3% (-8.2% to +2.9%) | -3.6% (-9.7% to +2.0%) | +3.0% (-1.4% to +7.5%) | +5.4% (+1.8% to +9.1%) |  | -13.0% | 9.4% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | -0.4% (-3.0% to +2.1%) | +0.6% (-2.0% to +3.2%) | +0.3% (-2.3% to +2.9%) | +5.2% (+2.4% to +8.2%) | +2.8% (+1.5% to +4.3%) | +2.1% (+1.3% to +3.0%) |  | -2.4% | 4.7% |
| the mean of the two marketplaces | 1 to 9 |  |  | +0.9% (-0.3% to +2.1%) | +1.7% (+0.4% to +3.0%) | +1.8% (+0.5% to +3.1%) | +5.9% (+4.2% to +7.7%) | +2.6% (+1.6% to +3.7%) | +4.0% (+3.2% to +4.9%) | -9.7% (-24.2% to +13.1%) | -2.7% | 2.3% |
| the mean of those read before | 1 to 9 |  |  | -4.0% (-7.0% to -1.3%) | +0.7% (-2.7% to +3.8%) | -1.0% (-4.3% to +1.9%) | +0.8% (-2.6% to +4.0%) | +2.9% (+0.6% to +5.2%) | +3.8% (+1.9% to +5.7%) | +58.6% (+34.2% to +89.2%) | -7.7% | 5.3% |

### the simple list's order, placed by today's line, below 50

An upper end that leaves out 0.12% of the draws decides, for 82 changes. **It is refused:** over list a, cosmetics, 1 to 9: -7.6%; over list a, X5, 10 to 49: -1.8%; over list a, the mean of those read before, 1 to 9: -4.0%; over list a, the mean of those read before, 10 to 49: -1.7%.

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +2.4% (+0.3% to +4.6%) | +3.3% (+1.2% to +5.5%) | +2.9% (+0.8% to +5.1%) | +5.7% (+3.2% to +8.2%) | +0.4% (-0.7% to +1.5%) | +4.1% (+3.2% to +5.0%) |  | -5.5% | 4.2% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -0.6% (-1.8% to +0.6%) | +0.1% (-1.3% to +1.4%) | +0.6% (-0.8% to +2.0%) | +6.2% (+3.9% to +8.6%) | +4.9% (+3.0% to +6.8%) | +4.0% (+2.7% to +5.5%) |  | +0.0% | 2.3% |
| marketplace | 10 to 49 | 466 of 466 | 42,046 | +3.3% (+2.5% to +4.1%) | +4.0% (+3.2% to +4.9%) | +3.5% (+2.7% to +4.3%) | +5.7% (+4.8% to +6.6%) | +0.8% (+0.4% to +1.1%) | +2.6% (+2.2% to +2.9%) |  | -3.9% | 1.6% |
| megamarket | 10 to 49 | 474 of 474 | 115,474 | -0.5% (-0.9% to -0.1%) | +1.8% (+1.4% to +2.3%) | +1.0% (+0.5% to +1.4%) | +2.9% (+2.2% to +3.6%) | +2.1% (+1.6% to +2.6%) | +4.7% (+4.0% to +5.4%) |  | -1.8% | 0.8% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -7.6% (-13.1% to -3.0%) | +0.7% (-5.5% to +6.0%) | -2.3% (-8.2% to +2.7%) | -3.6% (-9.8% to +1.9%) | +3.0% (-1.5% to +7.3%) | +5.4% (+1.7% to +9.2%) |  | -13.0% | 9.9% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | -0.4% (-2.9% to +2.1%) | +0.6% (-2.0% to +3.2%) | +0.3% (-2.2% to +2.9%) | +5.2% (+2.4% to +8.2%) | +2.8% (+1.5% to +4.3%) | +2.1% (+1.3% to +3.0%) |  | -2.4% | 4.9% |
| X5 | 10 to 49 | 91 of 91 | 5,563 | -1.8% (-2.6% to -1.0%) | -0.9% (-1.7% to -0.1%) | -0.7% (-1.6% to +0.1%) | +7.8% (+6.2% to +9.4%) | +1.0% (+0.2% to +1.8%) | +2.4% (+1.5% to +3.4%) |  | +19.7% | 1.6% |
| cosmetics | 10 to 49 | 181 of 181 | 31,444 | -1.7% (-3.5% to -0.2%) | +5.1% (+3.1% to +6.7%) | +1.2% (-0.6% to +2.8%) | +0.8% (-1.3% to +2.7%) | +3.0% (+1.5% to +4.4%) | +3.2% (+1.8% to +4.4%) |  | -7.1% | 3.3% |
| uci | 10 to 49 | 62 of 62 | 1,430 | -1.6% (-4.2% to +0.6%) | +0.3% (-2.2% to +2.8%) | -3.1% (-5.6% to -0.7%) | +4.5% (+1.3% to +7.9%) | -2.2% (-4.5% to +0.1%) | +3.0% (+1.3% to +4.7%) |  | -22.2% | 4.7% |
| the mean of the two marketplaces | 1 to 9 |  |  | +0.9% (-0.3% to +2.1%) | +1.7% (+0.4% to +3.0%) | +1.8% (+0.5% to +3.1%) | +5.9% (+4.2% to +7.7%) | +2.6% (+1.6% to +3.7%) | +4.0% (+3.2% to +4.9%) | -9.7% (-24.2% to +13.1%) | -2.7% | 2.4% |
| the mean of the two marketplaces | 10 to 49 |  |  | +1.4% (+1.0% to +1.8%) | +2.9% (+2.5% to +3.4%) | +2.2% (+1.8% to +2.7%) | +4.3% (+3.7% to +4.9%) | +1.4% (+1.1% to +1.8%) | +3.6% (+3.2% to +4.0%) | +21.5% (+14.7% to +29.2%) | -2.8% | 0.9% |
| the mean of those read before | 1 to 9 |  |  | -4.0% (-7.0% to -1.4%) | +0.7% (-2.7% to +3.6%) | -1.0% (-4.2% to +1.9%) | +0.8% (-2.6% to +4.0%) | +2.9% (+0.5% to +5.1%) | +3.8% (+1.8% to +5.7%) | +58.6% (+34.5% to +89.1%) | -7.7% | 5.6% |
| the mean of those read before | 10 to 49 |  |  | -1.7% (-2.8% to -0.7%) | +1.5% (+0.4% to +2.5%) | -0.9% (-1.9% to +0.1%) | +4.4% (+3.0% to +5.7%) | +0.6% (-0.3% to +1.5%) | +2.8% (+2.1% to +3.6%) | +173.4% (+104.3% to +351.9%) | -3.2% | 2.0% |

### the weights of small shops, below 10

An upper end that leaves out 0.26% of the draws decides, for 38 changes. **It is refused:** over list a, cosmetics, 1 to 9: -7.1%; over list a, the mean of those read before, 1 to 9: -3.9%.

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +2.8% (+0.8% to +4.9%) | +3.7% (+1.6% to +5.9%) | +3.3% (+1.2% to +5.4%) | +6.1% (+3.7% to +8.5%) | +0.8% (-0.1% to +1.8%) | +3.4% (+2.7% to +4.2%) |  | -1.1% | 3.8% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -0.6% (-1.7% to +0.6%) | +0.1% (-1.3% to +1.5%) | +0.6% (-0.8% to +2.1%) | +6.2% (+4.0% to +8.6%) | +4.9% (+3.0% to +6.8%) | +3.7% (+2.5% to +5.0%) |  | +0.0% | 2.2% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -7.1% (-11.2% to -3.4%) | +1.3% (-3.6% to +5.7%) | -1.7% (-6.4% to +2.6%) | -3.0% (-7.9% to +1.5%) | +3.6% (+0.1% to +7.5%) | +3.5% (+0.4% to +6.6%) |  | -8.5% | 7.2% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | -0.6% (-3.3% to +2.0%) | +0.4% (-2.4% to +3.1%) | +0.1% (-2.7% to +2.8%) | +5.0% (+2.1% to +8.1%) | +2.5% (+1.2% to +4.1%) | +1.9% (+1.2% to +2.6%) |  | -2.2% | 5.0% |
| the mean of the two marketplaces | 1 to 9 |  |  | +1.1% (-0.1% to +2.3%) | +1.9% (+0.6% to +3.2%) | +2.0% (+0.7% to +3.3%) | +6.2% (+4.5% to +7.9%) | +2.8% (+1.8% to +3.9%) | +3.6% (+2.8% to +4.3%) | -7.1% (-21.7% to +15.9%) | -0.5% | 2.2% |
| the mean of those read before | 1 to 9 |  |  | -3.9% (-6.3% to -1.6%) | +0.9% (-1.9% to +3.5%) | -0.8% (-3.6% to +1.8%) | +1.0% (-1.9% to +3.8%) | +3.1% (+1.2% to +5.1%) | +2.7% (+1.1% to +4.3%) | +64.4% (+41.5% to +92.5%) | -5.3% | 4.4% |

### the weights of small shops, below 50

An upper end that leaves out 0.12% of the draws decides, for 82 changes. **It is refused:** over list a, cosmetics, 1 to 9: -7.4%; over list a, cosmetics, 10 to 49: -2.1%; over list a, the mean of those read before, 1 to 9: -4.0%.

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +3.0% (+1.0% to +5.1%) | +3.9% (+1.8% to +6.1%) | +3.5% (+1.4% to +5.6%) | +6.3% (+3.9% to +8.7%) | +1.0% (+0.0% to +2.0%) | +3.3% (+2.5% to +4.0%) |  | -2.1% | 4.1% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -1.0% (-2.2% to +0.2%) | -0.3% (-1.7% to +1.1%) | +0.2% (-1.2% to +1.6%) | +5.8% (+3.5% to +8.2%) | +4.5% (+2.7% to +6.3%) | +3.4% (+2.3% to +4.7%) |  | +0.0% | 2.4% |
| marketplace | 10 to 49 | 466 of 466 | 42,046 | +3.8% (+2.9% to +4.6%) | +4.5% (+3.7% to +5.4%) | +4.0% (+3.2% to +4.8%) | +6.2% (+5.3% to +7.1%) | +1.2% (+0.8% to +1.6%) | +1.9% (+1.6% to +2.3%) |  | -1.2% | 1.6% |
| megamarket | 10 to 49 | 474 of 474 | 115,474 | +0.1% (-0.3% to +0.4%) | +2.4% (+2.0% to +2.9%) | +1.5% (+1.1% to +2.0%) | +3.5% (+2.8% to +4.1%) | +2.7% (+2.2% to +3.2%) | +4.9% (+4.2% to +5.6%) |  | -1.7% | 0.8% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -7.4% (-11.7% to -3.7%) | +1.0% (-4.0% to +5.3%) | -2.0% (-6.9% to +2.1%) | -3.3% (-8.3% to +1.1%) | +3.3% (-0.4% to +7.1%) | +1.9% (-1.4% to +5.2%) |  | -12.2% | 7.9% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | -0.5% (-3.1% to +2.1%) | +0.5% (-2.2% to +3.3%) | +0.2% (-2.5% to +2.9%) | +5.1% (+2.2% to +8.1%) | +2.7% (+1.4% to +4.2%) | +1.6% (+0.9% to +2.4%) |  | -2.4% | 5.2% |
| X5 | 10 to 49 | 91 of 91 | 5,563 | -0.1% (-0.9% to +0.5%) | +0.8% (+0.2% to +1.4%) | +0.9% (+0.3% to +1.5%) | +9.6% (+8.0% to +11.1%) | +2.7% (+2.0% to +3.3%) | +4.6% (+3.7% to +5.5%) |  | -2.2% | 1.4% |
| cosmetics | 10 to 49 | 181 of 181 | 31,444 | -2.1% (-3.4% to -0.9%) | +4.7% (+3.2% to +6.1%) | +0.9% (-0.4% to +2.2%) | +0.4% (-1.3% to +2.0%) | +2.6% (+1.4% to +3.9%) | +0.6% (-0.6% to +1.8%) |  | +0.6% | 2.5% |
| uci | 10 to 49 | 62 of 62 | 1,430 | +0.6% (-1.1% to +2.3%) | +2.6% (+0.6% to +4.5%) | -0.9% (-2.8% to +1.0%) | +6.9% (+3.9% to +10.0%) | +0.1% (-1.8% to +1.9%) | +4.9% (+3.3% to +6.6%) |  | -44.4% | 3.4% |
| the mean of the two marketplaces | 1 to 9 |  |  | +1.0% (-0.2% to +2.2%) | +1.8% (+0.5% to +3.1%) | +1.9% (+0.6% to +3.1%) | +6.0% (+4.4% to +7.8%) | +2.7% (+1.7% to +3.8%) | +3.4% (+2.6% to +4.1%) | -7.7% (-22.2% to +15.2%) | -1.0% | 2.4% |
| the mean of the two marketplaces | 10 to 49 |  |  | +1.9% (+1.5% to +2.4%) | +3.5% (+3.0% to +3.9%) | +2.8% (+2.3% to +3.2%) | +4.8% (+4.3% to +5.4%) | +2.0% (+1.6% to +2.3%) | +3.4% (+3.1% to +3.8%) | +23.2% (+16.4% to +30.9%) | -1.4% | 0.9% |
| the mean of those read before | 1 to 9 |  |  | -4.0% (-6.5% to -1.7%) | +0.8% (-2.0% to +3.4%) | -0.9% (-3.7% to +1.6%) | +0.9% (-1.9% to +3.6%) | +3.0% (+1.0% to +5.0%) | +1.7% (+0.1% to +3.4%) | +59.7% (+37.1% to +87.6%) | -7.3% | 4.8% |
| the mean of those read before | 10 to 49 |  |  | -0.5% (-1.3% to +0.2%) | +2.7% (+1.9% to +3.5%) | +0.3% (-0.5% to +1.1%) | +5.6% (+4.4% to +6.9%) | +1.8% (+1.0% to +2.6%) | +3.3% (+2.6% to +4.1%) | +127.8% (+76.1% to +243.6%) | -15.3% | 1.5% |

## New items, without `own`

By the rule: **the weights of small shops, below 10**.

Right items of ten for the shops' own customers:

| list | marketplace, 1 to 9: 203 shops | megamarket, 1 to 9: 177 shops | marketplace, 10 to 49: 466 shops | megamarket, 10 to 49: 474 shops | electronics, 0: 10 shops | cosmetics, 1 to 9: 53 shops | electronics, 1 to 9: 157 shops | X5, 10 to 49: 91 shops | cosmetics, 10 to 49: 181 shops | electronics, 10 to 49: 16 shops |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| today's | 0.1475 | 0.0099 | 0.1747 | 0.0282 | 0.0313 | 0.2521 | 0.0299 | 0.7359 | 0.2830 | 0.0445 |
| the simple list's order, below 5 | 0.1463 | 0.0129 | 0.1747 | 0.0281 | 0.0336 | 0.2521 | 0.0301 | 0.7359 | 0.2830 | 0.0448 |
| the simple list's order, below 10 | 0.1373 | 0.0129 | 0.1742 | 0.0263 | 0.0328 | 0.2546 | 0.0305 | 0.7334 | 0.2832 | 0.0448 |
| the weights of small shops, below 5 | 0.1489 | 0.0188 | 0.1747 | 0.0288 | 0.0328 | 0.2521 | 0.0312 | 0.7359 | 0.2830 | 0.0452 |
| the weights of small shops, below 10 | 0.1579 | 0.0194 | 0.1750 | 0.0308 | 0.0399 | 0.2532 | 0.0347 | 0.7359 | 0.2827 | 0.0450 |
| the best sellers | 0.1455 | 0.0158 | 0.1692 | 0.0237 | 0.0352 | 0.2636 | 0.0307 | 0.7440 | 0.2770 | 0.0381 |
| the simple way | 0.1275 | 0.0168 | 0.1557 | 0.0287 | 0.0242 | 0.2412 | 0.0232 | 0.7748 | 0.2700 | 0.0351 |
| BM25 | 0.1224 | 0.0132 | 0.1535 | 0.0235 | 0.0235 | 0.2053 | 0.0276 | 0.7367 | 0.2314 | 0.0398 |

### the simple list's order, below 5

An upper end that leaves out 0.38% of the draws decides, for 26 changes. **It is refused:** over the simple way, megamarket, 10 to 49: -40.2%; over the simple way, the mean of the two marketplaces, 10 to 49: -40.2%.

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| marketplace | 1 to 9 | 0 of 203 | 10,075 |  |  |  | -0.8% (-1.7% to -0.1%) | -0.4% (-0.8% to +0.1%) |  |
| megamarket | 1 to 9 | 165 of 177 | 11,248 | -20.0% (-33.3% to -4.0%) | -23.7% (-38.6% to -6.2%) | -4.3% (-22.1% to +18.2%) | +30.6% (+7.7% to +60.2%) | -4.7% (-10.1% to +0.9%) | 26.3% |
| megamarket | 10 to 49 | 38 of 474 | 115,474 | -9.5% (-30.7% to +23.3%) | -40.2% (-57.5% to -16.2%) | -26.2% (-45.9% to +2.1%) | -0.2% (-1.1% to +0.7%) | -0.9% (-1.9% to -0.1%) | 48.3% |
| electronics | 1 to 9 | 0 of 157 | 18,499 |  |  |  | +0.4% (-1.3% to +2.3%) | +0.7% (-1.2% to +2.6%) |  |
| the mean of the two marketplaces | 1 to 9 |  |  | -20.0% (-33.3% to -4.0%) | -23.7% (-38.6% to -6.2%) | -4.3% (-22.1% to +18.2%) | +14.9% (+3.4% to +29.7%) | -2.6% (-5.2% to +0.3%) | 26.3% |
| the mean of the two marketplaces | 10 to 49 |  |  | -9.5% (-30.7% to +23.3%) | -40.2% (-57.5% to -16.2%) | -26.2% (-45.9% to +2.1%) | -0.2% (-1.1% to +0.7%) | -0.9% (-1.9% to -0.1%) | 48.3% |
| the mean of those read before | 1 to 9 |  |  |  |  |  | +0.4% (-1.3% to +2.3%) | +0.7% (-1.2% to +2.6%) |  |

### the simple list's order, below 10

An upper end that leaves out 0.22% of the draws decides, for 45 changes. **It is refused:** over the best sellers, marketplace, 1 to 9: -20.4%; over the best sellers, the mean of the two marketplaces, 1 to 9: -19.5%; over the simple way, megamarket, 10 to 49: -31.4%; over the simple way, the mean of the two marketplaces, 1 to 9: -16.2%; over the simple way, the mean of the two marketplaces, 10 to 49: -31.4%; over BM25, megamarket, 10 to 49: -18.2%; over BM25, the mean of the two marketplaces, 10 to 49: -18.2%; over today's, marketplace, 1 to 9: -6.9%; over today's, megamarket, 10 to 49: -6.8%; over today's, the mean of the two marketplaces, 10 to 49: -3.6%; over today's, others, marketplace, 1 to 9: -6.0%; over today's, others, megamarket, 10 to 49: -7.2%; over today's, others, the mean of the two marketplaces, 1 to 9: -5.4%; over today's, others, the mean of the two marketplaces, 10 to 49: -3.8%.

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| marketplace | 1 to 9 | 94 of 203 | 10,075 | -20.4% (-27.6% to -12.9%) | -9.1% (-16.6% to -1.4%) | -3.3% (-10.2% to +3.8%) | -6.9% (-9.7% to -4.4%) | -6.0% (-7.8% to -4.2%) | 13.9% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | -18.5% (-31.4% to -3.4%) | -23.3% (-37.8% to -6.5%) | -2.7% (-21.1% to +19.7%) | +30.6% (+6.7% to +60.7%) | -4.8% (-10.4% to +1.3%) | 26.3% |
| marketplace | 10 to 49 | 0 of 466 | 42,046 |  |  |  | -0.3% (-0.6% to -0.0%) | -0.4% (-0.8% to -0.1%) |  |
| megamarket | 10 to 49 | 172 of 474 | 115,474 | -9.7% (-18.0% to -0.5%) | -31.4% (-38.6% to -23.8%) | -18.2% (-26.9% to -9.0%) | -6.8% (-9.5% to -4.2%) | -7.2% (-9.2% to -5.4%) | 16.4% |
| cosmetics | 1 to 9 | 0 of 53 | 5,763 |  |  |  | +1.0% (+0.0% to +3.2%) | +0.7% (+0.0% to +2.1%) |  |
| electronics | 1 to 9 | 77 of 157 | 18,499 | -8.2% (-21.3% to +5.1%) | +16.3% (-4.1% to +39.6%) | -5.8% (-19.3% to +9.2%) | +2.0% (-3.6% to +8.7%) | +0.3% (-3.1% to +3.8%) | 24.8% |
| X5 | 10 to 49 | 0 of 91 | 5,563 |  |  |  | -0.3% (-0.9% to +0.0%) | -0.6% (-1.6% to +0.0%) |  |
| cosmetics | 10 to 49 | 0 of 181 | 31,444 |  |  |  | +0.1% (+0.0% to +0.3%) | +0.1% (+0.0% to +0.3%) |  |
| the mean of the two marketplaces | 1 to 9 |  |  | -19.5% (-27.0% to -11.3%) | -16.2% (-24.5% to -7.1%) | -3.0% (-12.8% to +8.6%) | +11.8% (-0.1% to +27.0%) | -5.4% (-8.4% to -2.3%) | 14.8% |
| the mean of the two marketplaces | 10 to 49 |  |  | -9.7% (-18.0% to -0.5%) | -31.4% (-38.6% to -23.8%) | -18.2% (-26.9% to -9.0%) | -3.6% (-4.9% to -2.3%) | -3.8% (-4.8% to -2.9%) | 16.4% |
| the mean of those read before | 1 to 9 |  |  | -8.2% (-21.3% to +5.1%) | +16.3% (-4.1% to +39.6%) | -5.8% (-19.3% to +9.2%) | +1.5% (-1.5% to +5.0%) | +0.5% (-1.3% to +2.4%) | 24.8% |
| the mean of those read before | 10 to 49 |  |  |  |  |  | -0.1% (-0.4% to +0.1%) | -0.3% (-0.8% to +0.1%) |  |

### the weights of small shops, below 5

An upper end that leaves out 0.38% of the draws decides, for 26 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| marketplace | 1 to 9 | 0 of 203 | 10,075 |  |  |  | +0.9% (+0.0% to +2.2%) | +0.9% (+0.3% to +1.8%) |  |
| megamarket | 1 to 9 | 165 of 177 | 11,248 | +20.6% (+3.2% to +42.9%) | +15.0% (-3.7% to +37.0%) | +44.2% (+20.0% to +75.9%) | +91.0% (+59.2% to +132.6%) | +39.5% (+32.1% to +47.7%) | 35.5% |
| megamarket | 10 to 49 | 38 of 474 | 115,474 | +78.6% (+40.8% to +142.1%) | +18.1% (-1.1% to +44.3%) | +45.6% (+9.8% to +100.0%) | +2.0% (+0.9% to +3.5%) | +2.7% (+1.7% to +4.0%) | 90.6% |
| electronics | 1 to 9 | 0 of 157 | 18,499 |  |  |  | +4.3% (+1.8% to +7.6%) | +5.0% (+2.5% to +8.2%) |  |
| the mean of the two marketplaces | 1 to 9 |  |  | +20.6% (+3.2% to +42.9%) | +15.0% (-3.7% to +37.0%) | +44.2% (+20.0% to +75.9%) | +46.0% (+30.0% to +66.9%) | +20.2% (+16.5% to +24.3%) | 35.5% |
| the mean of the two marketplaces | 10 to 49 |  |  | +78.6% (+40.8% to +142.1%) | +18.1% (-1.1% to +44.3%) | +45.6% (+9.8% to +100.0%) | +2.0% (+0.9% to +3.5%) | +2.7% (+1.7% to +4.0%) | 90.6% |
| the mean of those read before | 1 to 9 |  |  |  |  |  | +4.3% (+1.8% to +7.6%) | +5.0% (+2.5% to +8.2%) |  |

### the weights of small shops, below 10

An upper end that leaves out 0.22% of the draws decides, for 45 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over the best sellers | over the simple way | over BM25 | over today's | over today's, others | shows a loss over the best sellers from |
|---|---|---:|---:|---|---|---|---|---|---:|
| marketplace | 1 to 9 | 94 of 203 | 10,075 | +17.1% (+9.8% to +25.7%) | +33.8% (+24.9% to +44.3%) | +42.3% (+31.7% to +54.8%) | +7.1% (+4.3% to +10.2%) | +7.0% (+5.4% to +8.8%) | 14.9% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | +22.5% (+5.3% to +43.5%) | +15.3% (-3.0% to +36.4%) | +46.3% (+22.0% to +77.1%) | +96.4% (+63.1% to +140.0%) | +40.9% (+33.6% to +49.0%) | 36.0% |
| marketplace | 10 to 49 | 0 of 466 | 42,046 |  |  |  | +0.2% (+0.0% to +0.4%) | +0.4% (+0.2% to +0.8%) |  |
| megamarket | 10 to 49 | 172 of 474 | 115,474 | +59.3% (+44.5% to +77.0%) | +21.0% (+12.5% to +30.3%) | +44.2% (+32.0% to +57.7%) | +9.2% (+6.3% to +12.4%) | +11.3% (+9.0% to +13.8%) | 30.6% |
| cosmetics | 1 to 9 | 0 of 53 | 5,763 |  |  |  | +0.4% (+0.0% to +1.4%) | +0.4% (+0.0% to +1.2%) |  |
| electronics | 1 to 9 | 77 of 157 | 18,499 | +30.9% (+11.6% to +56.3%) | +66.0% (+36.8% to +106.5%) | +34.4% (+13.8% to +62.6%) | +15.7% (+9.4% to +23.6%) | +16.2% (+11.6% to +21.6%) | 42.0% |
| X5 | 10 to 49 | 0 of 91 | 5,563 |  |  |  | +0.0% (-0.1% to +0.1%) | +0.3% (+0.0% to +0.9%) |  |
| cosmetics | 10 to 49 | 0 of 181 | 31,444 |  |  |  | -0.1% (-0.3% to +0.0%) | -0.1% (-0.3% to +0.0%) |  |
| the mean of the two marketplaces | 1 to 9 |  |  | +19.8% (+10.4% to +31.0%) | +24.6% (+14.4% to +36.4%) | +44.3% (+31.2% to +60.8%) | +51.7% (+35.2% to +73.5%) | +24.0% (+20.2% to +28.1%) | 19.4% |
| the mean of the two marketplaces | 10 to 49 |  |  | +59.3% (+44.5% to +77.0%) | +21.0% (+12.5% to +30.3%) | +44.2% (+32.0% to +57.7%) | +4.7% (+3.2% to +6.3%) | +5.9% (+4.7% to +7.1%) | 30.6% |
| the mean of those read before | 1 to 9 |  |  | +30.9% (+11.6% to +56.3%) | +66.0% (+36.8% to +106.5%) | +34.4% (+13.8% to +62.6%) | +8.1% (+4.9% to +12.0%) | +8.3% (+6.0% to +11.0%) | 42.0% |
| the mean of those read before | 10 to 49 |  |  |  |  |  | -0.1% (-0.2% to +0.1%) | +0.1% (-0.1% to +0.5%) |  |

## Both ways together, with `own` "auto"

An upper end that leaves out 0.12% of the draws decides, for 82 changes. **It passes.**

| source | who bought an own item again | shops in which it acts, if 30 or more | requests | over list a | over list b | over list c | over BM25 | over today's | over today's, others | new items over list a's | new items over today's | shows a loss over list a from |
|---|---|---:|---:|---|---|---|---|---|---|---|---:|---:|
| marketplace | 1 to 9 | 203 of 203 | 10,075 | +6.0% (+4.1% to +8.0%) | +7.0% (+4.9% to +9.1%) | +6.5% (+4.5% to +8.6%) | +9.4% (+6.9% to +11.9%) | +3.9% (+2.4% to +5.6%) | +7.7% (+6.7% to +8.8%) |  | +0.5% | 3.9% |
| megamarket | 1 to 9 | 177 of 177 | 11,248 | +0.2% (-0.9% to +1.3%) | +0.9% (-0.4% to +2.2%) | +1.4% (+0.0% to +2.8%) | +7.1% (+4.8% to +9.4%) | +5.7% (+3.8% to +7.6%) | +9.0% (+7.3% to +10.8%) |  | +115.0% | 2.2% |
| marketplace | 10 to 49 | 466 of 466 | 42,046 | +3.2% (+2.4% to +4.0%) | +4.0% (+3.2% to +4.8%) | +3.4% (+2.7% to +4.3%) | +5.6% (+4.7% to +6.6%) | +0.7% (+0.3% to +1.1%) | +2.9% (+2.5% to +3.3%) |  | -5.0% | 1.6% |
| megamarket | 10 to 49 | 474 of 474 | 115,474 | -0.2% (-0.5% to +0.2%) | +2.2% (+1.7% to +2.6%) | +1.3% (+0.9% to +1.7%) | +3.2% (+2.6% to +3.9%) | +2.5% (+1.9% to +3.0%) | +6.2% (+5.5% to +6.9%) |  | -4.0% | 0.7% |
| cosmetics | 1 to 9 | 53 of 53 | 5,763 | -1.0% (-2.2% to +0.1%) | +8.0% (+5.6% to +10.2%) | +4.7% (+2.9% to +6.5%) | +3.3% (+0.6% to +6.2%) | +10.4% (+6.0% to +15.6%) | +13.8% (+10.2% to +17.9%) |  | -60.8% | 2.2% |
| electronics | 1 to 9 | 157 of 157 | 18,499 | +3.5% (+1.0% to +6.2%) | +4.6% (+1.9% to +7.4%) | +4.2% (+1.6% to +7.1%) | +9.4% (+6.4% to +12.7%) | +6.8% (+4.7% to +9.2%) | +8.3% (+6.5% to +10.3%) |  | +13.8% | 5.2% |
| X5 | 10 to 49 | 91 of 91 | 5,563 | -0.3% (-0.6% to +0.1%) | +0.7% (+0.2% to +1.1%) | +0.8% (+0.2% to +1.4%) | +9.4% (+7.9% to +11.0%) | +2.6% (+1.7% to +3.5%) | +5.0% (+4.0% to +6.0%) |  | -67.8% | 0.7% |
| cosmetics | 10 to 49 | 181 of 181 | 31,444 | +0.2% (-0.3% to +0.7%) | +7.1% (+6.3% to +8.0%) | +3.3% (+2.6% to +4.0%) | +2.8% (+1.7% to +3.9%) | +5.0% (+3.8% to +6.4%) | +6.4% (+5.3% to +7.5%) |  | -43.8% | 1.0% |
| uci | 10 to 49 | 62 of 62 | 1,430 | -0.4% (-2.0% to +1.3%) | +1.6% (-0.7% to +3.7%) | -1.9% (-4.1% to +0.3%) | +5.8% (+2.7% to +9.1%) | -0.9% (-2.8% to +1.0%) | +4.4% (+2.9% to +6.1%) |  | -59.3% | 3.3% |
| the mean of the two marketplaces | 1 to 9 |  |  | +3.1% (+2.0% to +4.3%) | +3.9% (+2.7% to +5.2%) | +4.0% (+2.7% to +5.2%) | +8.2% (+6.5% to +10.0%) | +4.8% (+3.6% to +6.1%) | +8.3% (+7.4% to +9.4%) | +32.2% (+10.9% to +67.9%) | +57.7% | 2.3% |
| the mean of the two marketplaces | 10 to 49 |  |  | +1.5% (+1.1% to +2.0%) | +3.1% (+2.6% to +3.5%) | +2.4% (+1.9% to +2.8%) | +4.4% (+3.9% to +5.0%) | +1.6% (+1.3% to +1.9%) | +4.5% (+4.1% to +4.9%) | +19.3% (+13.5% to +26.0%) | -4.5% | 0.9% |
| the mean of those read before | 1 to 9 |  |  | +1.2% (-0.2% to +2.7%) | +6.3% (+4.5% to +8.1%) | +4.5% (+2.9% to +6.1%) | +6.3% (+4.3% to +8.5%) | +8.6% (+6.1% to +11.5%) | +11.0% (+9.1% to +13.3%) | +7.8% (+0.0% to +16.4%) | -23.5% | 2.9% |
| the mean of those read before | 10 to 49 |  |  | -0.1% (-0.7% to +0.5%) | +3.1% (+2.3% to +3.9%) | +0.7% (-0.1% to +1.5%) | +6.0% (+4.8% to +7.3%) | +2.2% (+1.4% to +3.1%) | +5.3% (+4.6% to +6.0%) | +17.6% (-22.1% to +95.2%) | -56.9% | 1.2% |
