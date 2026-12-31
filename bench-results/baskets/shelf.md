# The shelf to buy again in another order

`baskets.py shelf-table` at 6a513553, by the rule of docs/DECISIONS.md, D383, which was pushed with this program at d50c3b34ba91c63a0a35dd95bfee23619cd6f385 before anything was counted. Right items among the first five own ones of each customer who came back. Today they go by the times bought, (a) by the score of `"own":"auto"`, and (b) by the purchases that fade × the share bought again × (1 + the lines of 14 days) to a power. Both read an item only if 7 customers stand behind it. 95% intervals over 10,000 draws of the customers of a large shop and of the small shops of a cell. All of these days had been read before.

## The choice, in the 28 days before the first judged ones

| source | requests | today | (a) | over today | (b)'s h and p, by the other six | (b) | over today |
|---|---:|---:|---:|---|---|---:|---|
| X5 | 161,338 | 1.8686 | 2.0096 | +7.5% | 112 days, 0.2 | 1.9431 | +4.0% |
| Ta-Feng | 11,204 | 0.4480 | 0.5203 | +16.2% | 112 days, 0.1 | 0.5104 | +13.9% |
| uci | 1,009 | 1.5312 | 1.7582 | +14.8% | 56 days, 0.1 | 1.6819 | +9.8% |
| electronics | 10,969 | 0.0955 | 0.0934 | -2.2% | 112 days, 0.1 | 0.0934 | -2.1% |
| cosmetics | 5,468 | 0.3683 | 0.4557 | +23.7% | 112 days, 0.1 | 0.4629 | +25.7% |
| marketplace | 20,271 | 0.2537 | 0.2524 | -0.5% | 112 days, 0.1 | 0.2573 | +1.4% |
| megamarket | 60,549 | 0.2319 | 0.2298 | -0.9% | 112 days, 0.1 | 0.2322 | +0.1% |

The mean gain is +8.37% by (a) and +7.55% by (b), so **(a) is taken**.

## The judged days

| orders of | who bought an own item again | requests | today | (a) | over today | (a), every item read | (b) | TIFU-KNN | (a) over it | TIFU-KNN, one setting | (a) over it | UP-CF | (a) over it | UP-CF, one setting | (a) over it |
|---|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|---:|---|---:|---|
| X5 | the whole shop | 190,127 | 1.9215 | 1.6038 | **-16.5% (-16.7% to -16.3%)** | 2.0042 | 1.9356 | 1.9867 | -19.3% (-19.5% to -19.1%) |  |  | 1.9879 | -19.3% (-19.5% to -19.1%) |  |  |
| Ta-Feng | the whole shop | 13,255 | 0.5335 | 0.6105 | +14.4% (+12.5% to +16.5%) | 0.6112 | 0.6229 | 0.6179 | -1.2% (-2.5% to +0.1%) |  |  | 0.6074 | +0.5% (-0.9% to +1.9%) |  |  |
| uci | the whole shop | 2,467 | 1.3697 | 1.5715 | +14.7% (+11.6% to +17.9%) | 1.5784 | 1.4487 | 1.5249 | +3.1% (+0.5% to +5.6%) |  |  | 1.4730 | +6.7% (+3.8% to +9.6%) |  |  |
| electronics | the whole shop | 17,970 | 0.0800 | 0.0792 | -0.9% (-2.5% to +0.7%) | 0.0797 | 0.0788 | 0.0811 | -2.3% (-4.0% to -0.4%) |  |  | 0.0797 | -0.6% (-2.3% to +1.1%) |  |  |
| cosmetics | the whole shop | 15,235 | 0.4509 | 0.5735 | +27.2% (+25.1% to +29.3%) | 0.5769 | 0.5696 | 0.5395 | +6.3% (+5.1% to +7.5%) |  |  | 0.5298 | +8.3% (+6.9% to +9.6%) |  |  |
| X5 | 50 or more | 167,902 | 1.9164 | 1.8387 | **-4.1% (-4.9% to -3.1%)** | 1.9723 | 1.8942 | 1.9727 | -6.8% (-7.6% to -5.9%) | 1.9793 | -7.1% (-8.0% to -6.1%) | 1.9798 | -7.1% (-8.0% to -6.2%) | 1.9763 | -7.0% (-7.8% to -6.0%) |
| Ta-Feng | 10 to 49 | 8,400 | 0.5393 | 0.5420 | +0.5% (-1.9% to +2.9%) | 0.5670 | 0.5776 | 0.5654 | -4.1% (-7.2% to -1.3%) | 0.5969 | -9.2% (-11.3% to -7.1%) | 0.5750 | -5.7% (-8.8% to -2.7%) | 0.5919 | -8.4% (-10.9% to -6.0%) |
| Ta-Feng | 50 or more | 69,548 | 0.5326 | 0.5559 | +4.4% (+3.0% to +5.7%) | 0.5813 | 0.5824 | 0.5898 | -5.7% (-7.2% to -4.3%) | 0.5975 | -7.0% (-8.2% to -5.9%) | 0.5985 | -7.1% (-8.2% to -6.1%) | 0.6021 | -7.7% (-8.8% to -6.6%) |
| uci | 50 or more | 17,399 | 1.3605 | 1.2418 | **-8.7% (-12.0% to -5.7%)** | 1.4833 | 1.4253 | 1.4970 | -17.0% (-20.0% to -14.4%) | 1.4848 | -16.4% (-19.3% to -13.6%) | 1.4434 | -14.0% (-17.1% to -11.1%) | 1.4454 | -14.1% (-17.4% to -11.1%) |
| electronics | 1 to 9 | 3,666 | 0.0816 | 0.0807 | -1.0% (-2.8% to +0.4%) | 0.0810 | 0.0810 | 0.0791 | +2.1% (-1.1% to +5.5%) | 0.0810 | -0.3% (-2.3% to +1.7%) | 0.0788 | +2.4% (-0.7% to +5.5%) | 0.0761 | +6.1% (+1.7% to +11.1%) |
| cosmetics | 10 to 49 | 8,092 | 0.4378 | 0.4516 | +3.1% (-1.0% to +6.9%) | 0.4644 | 0.4799 | 0.4750 | -4.9% (-8.9% to -1.4%) | 0.4727 | -4.5% (-8.3% to -1.2%) | 0.4721 | -4.3% (-8.3% to -0.9%) | 0.4737 | -4.7% (-8.5% to -1.2%) |
| marketplace | 1 to 9 | 10,075 | 0.1997 | 0.1981 | -0.8% (-1.9% to +0.2%) | 0.1996 | 0.2018 | 0.2018 | -1.8% (-3.2% to -0.5%) | 0.2028 | -2.3% (-3.4% to -1.2%) | 0.1981 | +0.0% (-1.6% to +1.7%) | 0.1984 | -0.2% (-1.5% to +1.2%) |
| marketplace | 10 to 49 | 42,046 | 0.2253 | 0.2229 | **-1.1% (-1.7% to -0.4%)** | 0.2262 | 0.2277 | 0.2280 | -2.3% (-3.0% to -1.5%) | 0.2287 | -2.6% (-3.2% to -1.9%) | 0.2238 | -0.4% (-1.2% to +0.4%) | 0.2253 | -1.1% (-1.8% to -0.3%) |
| marketplace | 50 or more | 14,680 | 0.2227 | 0.2224 | -0.1% (-1.7% to +1.5%) | 0.2262 | 0.2261 | 0.2267 | -1.9% (-3.2% to -0.6%) | 0.2265 | -1.8% (-3.2% to -0.6%) | 0.2216 | +0.4% (-1.2% to +1.9%) | 0.2232 | -0.3% (-1.9% to +1.1%) |
| marketplace | all small shops | 66,801 | 0.2208 | 0.2191 | -0.8% (-1.4% to -0.3%) | 0.2222 | 0.2234 | 0.2238 | -2.1% (-2.7% to -1.5%) | 0.2243 | -2.4% (-2.9% to -1.8%) | 0.2194 | -0.2% (-0.8% to +0.5%) | 0.2208 | -0.8% (-1.4% to -0.2%) |
| megamarket | 1 to 9 | 11,248 | 0.2372 | 0.2360 | -0.5% (-1.3% to +0.0%) | 0.2247 | 0.2376 | 0.2336 | +1.0% (-1.1% to +3.2%) | 0.2398 | -1.6% (-3.0% to -0.3%) | 0.2178 | +8.4% (+5.2% to +11.5%) | 0.2305 | +2.4% (-0.2% to +5.0%) |
| megamarket | 10 to 49 | 115,474 | 0.2429 | 0.2419 | -0.4% (-0.6% to -0.2%) | 0.2372 | 0.2419 | 0.2371 | +2.0% (+1.4% to +2.7%) | 0.2432 | -0.5% (-0.9% to -0.1%) | 0.2288 | +5.7% (+4.9% to +6.7%) | 0.2387 | +1.4% (+0.6% to +2.1%) |
| megamarket | 50 or more | 40,416 | 0.2396 | 0.2394 | -0.1% (-1.0% to +0.8%) | 0.2409 | 0.2395 | 0.2367 | +1.1% (-0.2% to +2.5%) | 0.2406 | -0.5% (-1.7% to +0.7%) | 0.2343 | +2.2% (+0.5% to +3.9%) | 0.2393 | +0.0% (-1.4% to +1.5%) |
| megamarket | all small shops | 167,138 | 0.2418 | 0.2409 | -0.3% (-0.6% to -0.1%) | 0.2373 | 0.2410 | 0.2368 | +1.8% (+1.2% to +2.4%) | 0.2423 | -0.6% (-1.0% to -0.2%) | 0.2294 | +5.0% (+4.3% to +5.8%) | 0.2383 | +1.1% (+0.5% to +1.8%) |

The mean of the seven sources, the five whole shops and all small shops of each marketplace: +5.4% (+4.7% to +6.1%). In bold: (a) finds fewer than today for certain, by the upper end that leaves out 0.59% of the draws, for 17 cells. **It is out:** X5, the whole shop: -16.5%; X5, 50 or more: -4.1%; uci, 50 or more: -8.7%; marketplace, 10 to 49: -1.1%.

The pair of (b) that all seven sources take on the days of the choice: 112 days, 0.1. Those of the judged days are of the other six.
