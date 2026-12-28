# The best sellers of how many days in small shops

**The losses of 7 days and the gains of 28 below are too large.** Nobody new bought in these shops after the build. [newcomers-mended.md](newcomers-mended.md) has the same shops with new customers, and D299 in docs/DECISIONS.md says what is left: below 1,000 orders in 14 days 7 days still find 8% to 12% fewer, and 28 days find 1% to 8% more.

`small_column.py sellers` at f767d74b, on the small shops that `small_shops.py` and `candidate.py` draw from shops read before, those that the split takes. D252's rule had proposed 7 days in place of 14, on 13 sets of full shops and categories ([lengths.md](../partners/lengths.md)).

Asked for are customers who buy in the 28 days from the build in the shop that the small one was drawn from, and never did before, up to 1,000 for each, at their first moment. Right is what they buy then, among the ten that most customers of the small shop bought in so many days until then, with the bundle's best sellers of 30 days behind them where these are fewer, as the gateway has it. 95% intervals over 10,000 draws of each source's shops, from three shops on; the change of a row that is made of all is the mean of its sources'.

| orders of the shop in 14 days | drawn from | shops | requests | 14 days, right of ten | 7 days | 3 days | 28 days |
|---|---|---:|---:|---:|---|---|---|
| 0 to 99 | **all** | 35 | 13,096 | 0.2365 | -6.4% (-16.7% to +5.4%) | -18.2% (-30.7% to -5.1%) | -7.5% (-14.9% to +3.0%) |
| 0 to 99 | electronics | 9 | 9,000 | 0.0239 | +4.2% (-15.8% to +27.4%) | -0.5% (-24.8% to +24.8%) | -23.7% (-37.8% to -3.2%) |
| 0 to 99 | uci | 26 | 4,096 | 0.7036 | -17.0% (-21.2% to -13.0%) | -35.8% (-41.4% to -31.0%) | +8.7% (+4.9% to +13.5%) |
| 100 to 249 | **all** | 63 | 49,335 | 0.1115 | -12.3% (-17.5% to -6.8%) | -15.3% (-23.2% to -6.5%) | +27.0% (+20.5% to +34.5%) |
| 100 to 249 | cosmetics | 22 | 22,000 | 0.1378 | -33.3% (-37.0% to -29.7%) | -65.0% (-68.3% to -61.5%) | +30.4% (+25.2% to +35.8%) |
| 100 to 249 | electronics | 25 | 25,000 | 0.0215 | +3.5% (-11.4% to +19.2%) | +42.9% (+20.1% to +68.6%) | +47.4% (+29.6% to +68.6%) |
| 100 to 249 | uci | 16 | 2,335 | 0.8283 | -7.1% (-10.2% to -4.3%) | -23.8% (-28.9% to -19.0%) | +3.1% (-0.4% to +7.1%) |
| 250 to 499 | **all** | 113 | 110,003 | 0.1944 | -15.1% (-17.8% to -11.7%) | -28.8% (-32.0% to -25.2%) | +18.7% (+14.1% to +23.8%) |
| 250 to 499 | X5 | 8 | 8,000 | 0.9081 | -3.3% (-4.4% to -2.1%) | -8.2% (-11.1% to -5.0%) | +3.3% (-0.1% to +6.8%) |
| 250 to 499 | cosmetics | 80 | 80,000 | 0.1576 | -31.1% (-33.6% to -28.6%) | -59.5% (-61.8% to -57.3%) | +24.3% (+21.8% to +27.0%) |
| 250 to 499 | electronics | 21 | 21,000 | 0.0333 | -22.6% (-32.4% to -10.0%) | -32.1% (-41.1% to -20.9%) | +47.6% (+31.9% to +67.6%) |
| 250 to 499 | uci | 4 | 1,003 | 0.8026 | -3.6% (-5.9% to +1.7%) | -15.3% (-24.4% to -7.4%) | -0.4% (-7.9% to +4.4%) |
| 500 to 999 | **all** | 78 | 77,913 | 0.5018 | -19.0% (-21.7% to -16.4%) | -37.1% (-39.7% to -34.4%) | +11.4% (+8.1% to +14.5%) |
| 500 to 999 | X5 | 34 | 33,913 | 0.9587 | -1.9% (-3.3% to -0.5%) | -7.8% (-9.6% to -6.1%) | +1.7% (+0.0% to +3.3%) |
| 500 to 999 | cosmetics | 31 | 31,000 | 0.1946 | -19.4% (-22.5% to -16.3%) | -46.3% (-49.9% to -42.6%) | +15.6% (+12.9% to +18.4%) |
| 500 to 999 | electronics | 13 | 13,000 | 0.0424 | -35.8% (-43.4% to -28.7%) | -57.4% (-63.7% to -50.2%) | +16.9% (+7.5% to +25.8%) |
| 1,000 to 2,499 | **all** | 90 | 89,826 | 0.7263 | -5.3% (-6.3% to -4.4%) | -17.5% (-18.9% to -16.1%) | +3.0% (+1.9% to +4.0%) |
| 1,000 to 2,499 | X5 | 60 | 59,826 | 0.9890 | -1.6% (-2.5% to -0.7%) | -5.5% (-6.9% to -4.1%) | +2.3% (+1.2% to +3.4%) |
| 1,000 to 2,499 | cosmetics | 30 | 30,000 | 0.2025 | -9.1% (-10.7% to -7.4%) | -29.5% (-32.0% to -27.1%) | +3.6% (+1.8% to +5.5%) |
| 2,500 or more | **all** | 104 | 103,913 | 0.4396 | -3.4% (-4.9% to -1.7%) | -12.4% (-14.5% to -10.1%) | -0.3% (-1.8% to +1.0%) |
| 2,500 or more | X5 | 34 | 33,913 | 1.0342 | -1.9% (-2.8% to -0.9%) | -4.6% (-5.8% to -3.4%) | +2.1% (+0.9% to +3.4%) |
| 2,500 or more | cosmetics | 30 | 30,000 | 0.2476 | -1.1% (-2.6% to +0.3%) | -9.4% (-11.0% to -7.9%) | +3.3% (+1.7% to +4.8%) |
| 2,500 or more | electronics | 40 | 40,000 | 0.0796 | -7.1% (-11.6% to -2.4%) | -23.2% (-29.2% to -16.5%) | -6.4% (-10.1% to -2.8%) |

A shop here is a small part of a large one, so an item of it sells less often than in a real shop of its size, whose best sellers may need fewer orders.
