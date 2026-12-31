# What fills the places of a category's page and of an item page

`fills.py` beside `visits.py` at ea9f7f86, on the 28 days before the last 28 of four sets. `marketplace` is one visitor in eight. A small shop has about 2,000 orders before the period, of whole visitors by lot.

The ways. What they leave empty goes to the whole shop's best sellers, those that five customers bought in 14 days and then the others by all their customers. The third and the fourth are of 0.6.0, where one customer in the 14 days was enough:

- **the category, five in 14 days:** the best sellers of the category of the page's product, those that at least five customers bought in the last 14 days, then the others by all their customers
- **the row, then the same:** before them what at least five customers bought with the product, while five bought it without (`similar.npy`, D415)
- **0.6.0's item page:** that row, then the whole shop's best sellers
- **the category, no number:** as the first, but one customer in the 14 days is enough
- **the category, five everywhere:** as the first, but no product of the category that fewer than five customers ever bought
- **the row, then the category's 14 days alone:** as the second, without the others of the category by all their customers

## What they find

Of 100 products shown on the page of a product, those that a visitor without an order buys within seven days and had not looked at, as in [the last period](last.md). The changes are over the first way, with 95% intervals over the visitors.

| set | visitors | pages with a row | places | the category, five in 14 days | the row, then the same | 0.6.0's item page | the category, no number | the category, five everywhere | the row, then the category's 14 days alone |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| events | 4,268 | 1% | 4 | 1.017 | +0.3% (+0.0% to +0.9%) | -37.0% (-43.7% to -30.1%) | -4.5% (-7.8% to -1.2%) | -5.0% (-7.7% to -2.5%) | -21.8% (-27.7% to -15.9%) |
| events | 4,268 | 1% | 10 | 0.643 | +0.0% (+0.0% to +0.0%) | -33.0% (-38.6% to -27.0%) | -0.7% (-2.9% to +1.7%) | -5.5% (-8.7% to -2.3%) | -19.4% (-24.4% to -14.2%) |
| events, 6 small shops | 4,268 | 0% | 4 | 0.820 | +0.0% (+0.0% to +0.0%) | -37.8% (-45.3% to -29.9%) | -4.7% (-9.6% to +0.2%) | -19.1% (-25.6% to -12.4%) | -34.9% (-42.5% to -27.0%) |
| events, 6 small shops | 4,268 | 0% | 10 | 0.552 | +0.0% (+0.0% to +0.0%) | -35.4% (-41.4% to -28.9%) | -1.2% (-6.0% to +4.0%) | -16.6% (-21.7% to -11.5%) | -43.6% (-49.6% to -37.2%) |
| retailrocket | 2,131 | 1% | 4 | 0.518 | +8.0% (+1.8% to +16.7%) | -57.4% (-75.9% to -35.0%) | -5.1% (-21.0% to +13.1%) | -36.5% (-51.5% to -20.1%) | -48.6% (-67.9% to -25.5%) |
| retailrocket | 2,131 | 1% | 10 | 0.339 | +4.9% (+1.1% to +10.1%) | -55.2% (-70.4% to -38.1%) | -1.1% (-10.4% to +9.1%) | -33.0% (-47.0% to -17.9%) | -55.8% (-70.3% to -39.8%) |
| retailrocket, 4 small shops | 2,131 | 0% | 4 | 0.388 | +0.0% (+0.0% to +0.0%) | -37.9% (-64.6% to -6.1%) | -2.3% (-15.0% to +10.9%) | -44.3% (-66.4% to -18.3%) | -54.2% (-75.4% to -28.3%) |
| retailrocket, 4 small shops | 2,131 | 0% | 10 | 0.248 | +0.0% (+0.0% to +0.0%) | -38.9% (-60.5% to -14.6%) | +7.8% (-0.3% to +16.5%) | -54.7% (-71.4% to -36.1%) | -60.8% (-77.4% to -42.3%) |
| cosmetics | 17,113 | 66% | 4 | 2.326 | +28.9% (+24.7% to +33.4%) | +22.2% (+17.1% to +27.5%) | +0.1% (-0.6% to +0.9%) | -0.1% (-0.4% to +0.1%) | +28.1% (+23.8% to +32.7%) |
| cosmetics | 17,113 | 66% | 10 | 1.603 | +27.1% (+23.8% to +30.4%) | +18.1% (+14.0% to +22.4%) | -0.3% (-1.0% to +0.3%) | -0.2% (-0.6% to +0.1%) | +25.8% (+22.4% to +29.5%) |
| cosmetics, 48 small shops | 17,113 | 4% | 4 | 1.909 | +1.3% (+0.3% to +2.2%) | -32.0% (-36.7% to -27.2%) | -9.8% (-12.7% to -7.0%) | -12.7% (-15.5% to -9.9%) | -29.5% (-34.0% to -24.9%) |
| cosmetics, 48 small shops | 17,113 | 4% | 10 | 1.293 | +0.7% (-0.0% to +1.3%) | -25.9% (-30.0% to -21.7%) | -4.7% (-6.5% to -2.8%) | -10.4% (-13.4% to -7.2%) | -23.6% (-27.8% to -19.4%) |
| marketplace | 19,890 | 50% | 4 | 1.346 | +16.1% (+11.8% to +20.6%) | -0.9% (-5.8% to +4.4%) | +1.4% (+0.2% to +2.6%) | +0.4% (-0.1% to +1.0%) | +15.5% (+11.0% to +20.3%) |
| marketplace | 19,890 | 50% | 10 | 0.998 | +8.7% (+6.1% to +11.4%) | -8.9% (-12.2% to -5.6%) | +0.3% (-0.6% to +1.2%) | +0.3% (-0.3% to +0.9%) | +5.9% (+3.0% to +9.0%) |
| marketplace, 205 small shops | 27,537 | 8% | 4 | 0.958 | +1.7% (+0.3% to +3.2%) | -15.7% (-19.7% to -11.4%) | -2.7% (-5.7% to +0.4%) | -7.9% (-10.6% to -5.0%) | -14.6% (-18.0% to -10.9%) |
| marketplace, 205 small shops | 27,537 | 8% | 10 | 0.713 | +0.4% (-0.1% to +0.9%) | -16.1% (-19.1% to -13.1%) | -2.8% (-5.2% to -0.5%) | -6.3% (-8.5% to -4.1%) | -12.7% (-15.2% to -10.2%) |

## Pages of categories without a row of four

Views of products in the period, by whether the category of the product has under four products that somebody had bought, and none. Then the same with five customers behind each. A shelf in WooCommerce shows a whole row or nothing.

| set | under four | none | five everywhere: under four | none |
|---|---:|---:|---:|---:|
| events | 5% | 0% | 33% | 14% |
| events, 6 small shops | 18% | 0% | 60% | 40% |
| retailrocket | 7% | 0% | 81% | 46% |
| retailrocket, 4 small shops | 21% | 0% | 100% | 91% |
| cosmetics | 0% | 0% | 1% | 0% |
| cosmetics, 48 small shops | 4% | 0% | 54% | 25% |
| marketplace | 1% | 0% | 9% | 4% |
| marketplace, 205 small shops | 22% | 0% | 71% | 59% |

## What a page tells of one buyer

Each purchase of 3 small shops is asked as by somebody who knows of it. Counted are the products among the ten on the item's page that the buyer had and that are not there without the orders of a twentieth of the customers, the buyer among them: the mean, and the most on one page.

| set | pages | asked | the category, five in 14 days | the row, then the same | 0.6.0's item page | the category, no number | the category, five everywhere | the row, then the category's 14 days alone |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| events | of a product with one buyer | 2,967 | 0.05, 6 | 0.05, 6 | 0.00, 1 | 0.05, 6 | 0.00, 1 | 0.00, 1 |
| events | of what was bought in the last 14 days | 847 | 0.03, 2 | 0.03, 2 | 0.01, 1 | 0.06, 2 | 0.01, 1 | 0.01, 1 |
| events | all | 6,197 | 0.03, 7 | 0.03, 7 | 0.00, 1 | 0.04, 7 | 0.00, 1 | 0.00, 1 |
| retailrocket | of a product with one buyer | 7,124 | 0.21, 8 | 0.21, 8 | 0.06, 2 | 0.21, 8 | 0.05, 1 | 0.05, 1 |
| retailrocket | of what was bought in the last 14 days | 1,693 | 0.23, 4 | 0.23, 4 | 0.23, 2 | 0.31, 4 | 0.02, 2 | 0.02, 2 |
| retailrocket | all | 9,933 | 0.19, 8 | 0.19, 8 | 0.06, 2 | 0.19, 8 | 0.05, 2 | 0.05, 2 |
| cosmetics | of a product with one buyer | 16,036 | 0.47, 8 | 0.47, 8 | 0.05, 2 | 0.39, 8 | 0.13, 3 | 0.02, 2 |
| cosmetics | of what was bought in the last 14 days | 4,098 | 0.27, 7 | 0.29, 7 | 0.24, 3 | 0.94, 9 | 0.12, 3 | 0.11, 3 |
| cosmetics | all | 48,821 | 0.29, 8 | 0.31, 8 | 0.08, 5 | 0.24, 9 | 0.13, 4 | 0.05, 5 |
| marketplace | of a product with one buyer | 2,960 | 0.28, 7 | 0.28, 7 | 0.03, 2 | 0.29, 7 | 0.02, 2 | 0.02, 1 |
| marketplace | of what was bought in the last 14 days | 595 | 0.13, 3 | 0.13, 3 | 0.08, 2 | 0.19, 3 | 0.05, 1 | 0.05, 2 |
| marketplace | all | 6,318 | 0.17, 7 | 0.18, 7 | 0.05, 2 | 0.19, 7 | 0.03, 2 | 0.03, 2 |
