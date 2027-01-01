# What a visitor without an order is shown: the last period

`visits.py last` at 21085d57, by the rule of docs/DECISIONS.md, D371, with the settings of [the choice](choice.md), on the last 28 days, at `otto` the last week. 95% intervals over 10,000 draws of the visitors, each draw over its own base. A category is the product's latest before the period. `otto` names none, so its best sellers of a category are those of the shop.

## Products not looked at before

Of 100 products shown, those that the visitor buys within seven days and had not looked at before. Today is the best of the gateway's three answers at the set, and orders the better of the two ways that take nothing but orders. **The mix was added after the first look at this period:** the rows from orders and the best sellers of the category of the last products looked at, joined. Nothing of it needs views in the build.

| set | way | right of 100 | over today | over the mix | over orders | right of 100, the first four | over the mix | places of ten that the way fills |
|---|---|---:|---|---|---|---:|---|---:|
| cosmetics | best sellers of 14 days | 0.876 | -52.9% (-55.6% to -50.1%) | -60.3% (-62.5% to -57.9%) |  | 1.171 | -62.1% (-64.9% to -59.2%) | 10.0 |
| cosmetics | best sellers of the page's category | 1.501 | -19.4% (-22.3% to -16.4%) | -31.9% (-33.9% to -29.9%) |  | 2.172 | -29.7% (-32.2% to -27.1%) | 10.0 |
| cosmetics | `/v1/similar` of the page's product (today) | 1.862 |  | -15.5% (-17.0% to -14.0%) |  | 2.794 | -9.6% (-11.6% to -7.6%) | 10.0 |
| cosmetics | the visit as the history | 2.289 | +22.9% (+20.3% to +25.5%) | +3.8% (+1.8% to +5.8%) |  | 3.262 | +5.6% (+2.8% to +8.4%) | 10.0 |
| cosmetics | mixed: last 10, a category's place counts 0.5 | 2.205 | +18.4% (+16.2% to +20.5%) |  |  | 3.089 |  | 9.9 |
| cosmetics | orders: last 10, by place | 2.106 | +13.1% (+11.6% to +14.6%) | -4.5% (-5.9% to -3.1%) |  | 3.035 | -1.8% (-3.5% to +0.1%) | 9.8 |
| cosmetics | views: last 3, by place, looked at together, all days | 2.398 | +28.8% (+25.7% to +31.8%) | +8.7% (+6.6% to +11.0%) | +4.8% (+2.2% to +7.4%) | 3.426 | +10.9% (+8.0% to +13.9%) | 9.9 |
| cosmetics | visits: newest 500, nearest 500, a bought product counts 1 | 2.429 | +30.4% (+27.3% to +33.6%) | +10.2% (+7.9% to +12.5%) | +6.1% (+3.5% to +8.9%) | 3.535 | +14.4% (+11.3% to +17.7%) | 10.0 |
| events | best sellers of 14 days | 0.419 | -37.8% (-43.4% to -32.0%) | -42.9% (-48.7% to -36.8%) |  | 0.728 | -34.2% (-42.6% to -25.1%) | 10.0 |
| events | best sellers of the page's category (today) | 0.673 |  | -8.2% (-13.5% to -2.6%) |  | 1.092 | -1.2% (-9.4% to +7.9%) | 10.0 |
| events | `/v1/similar` of the page's product | 0.466 | -30.8% (-37.8% to -23.3%) | -36.5% (-41.3% to -31.8%) |  | 0.753 | -31.9% (-38.3% to -25.4%) | 10.0 |
| events | the visit as the history | 0.577 | -14.2% (-21.3% to -6.8%) | -21.2% (-27.3% to -15.1%) |  | 0.886 | -19.8% (-28.9% to -10.4%) | 10.0 |
| events | mixed: last 10, a category's place counts 0.5 | 0.733 | +8.9% (+2.7% to +15.6%) |  |  | 1.105 |  | 9.2 |
| events | orders: last 10, by place | 0.698 | +3.8% (-3.3% to +11.5%) | -4.7% (-7.9% to -1.4%) |  | 1.068 | -3.4% (-8.0% to +1.4%) | 4.0 |
| events | views: last 3, by place, looked at together, all days | 0.945 | +40.5% (+30.1% to +51.9%) | +29.0% (+20.8% to +38.2%) | +35.3% (+26.6% to +45.1%) | 1.611 | +45.8% (+32.9% to +61.0%) | 8.5 |
| events | visits: newest 500, nearest 500, a bought product counts 1 | 0.955 | +41.9% (+31.0% to +53.9%) | +30.3% (+21.6% to +40.0%) | +36.7% (+27.6% to +46.7%) | 1.567 | +41.8% (+28.7% to +57.3%) | 8.5 |
| retailrocket | best sellers of 14 days | 0.214 | -24.2% (-47.6% to +5.8%) | -33.8% (-51.4% to -13.2%) |  | 0.318 | -30.8% (-57.1% to +4.5%) | 10.0 |
| retailrocket | best sellers of the page's category (today) | 0.283 |  | -12.6% (-25.7% to +2.3%) |  | 0.411 | -10.4% (-28.4% to +10.9%) | 10.0 |
| retailrocket | `/v1/similar` of the page's product | 0.179 | -36.8% (-54.9% to -13.5%) | -44.7% (-57.0% to -30.8%) |  | 0.368 | -19.8% (-41.4% to +8.5%) | 10.0 |
| retailrocket | the visit as the history | 0.250 | -11.6% (-36.5% to +19.3%) | -22.8% (-41.0% to -1.1%) |  | 0.523 | +14.1% (-17.6% to +55.3%) | 10.0 |
| retailrocket | mixed: last 10, a category's place counts 0.5 | 0.323 | +14.4% (-2.3% to +34.5%) |  |  | 0.459 |  | 8.9 |
| retailrocket | orders: last 10, by place | 0.263 | -6.9% (-24.5% to +14.7%) | -18.6% (-27.4% to -10.1%) |  | 0.436 | -5.0% (-20.8% to +14.1%) | 3.3 |
| retailrocket | views: last 3, by place, looked at together, all days | 0.633 | +124.0% (+85.9% to +176.4%) | +95.8% (+64.0% to +140.0%) | +140.5% (+95.9% to +202.4%) | 1.152 | +151.3% (+98.3% to +230.7%) | 8.8 |
| retailrocket | visits: newest 500, nearest 500, a bought product counts 1 | 0.585 | +107.0% (+71.2% to +156.6%) | +81.0% (+50.9% to +122.8%) | +122.2% (+80.4% to +181.0%) | 1.128 | +145.9% (+94.6% to +223.1%) | 8.8 |
| marketplace | best sellers of 14 days | 0.600 | -39.0% (-41.5% to -36.5%) | -38.7% (-41.2% to -36.2%) |  | 0.858 | -36.4% (-40.4% to -32.3%) | 10.0 |
| marketplace | best sellers of the page's category (today) | 0.983 |  | +0.4% (-1.9% to +2.8%) |  | 1.383 | +2.5% (-1.4% to +6.7%) | 10.0 |
| marketplace | `/v1/similar` of the page's product | 0.777 | -20.9% (-23.9% to -18.0%) | -20.6% (-22.6% to -18.6%) |  | 1.105 | -18.1% (-20.8% to -15.4%) | 10.0 |
| marketplace | the visit as the history | 0.950 | -3.4% (-6.6% to -0.1%) | -3.0% (-5.5% to -0.4%) |  | 1.387 | +2.8% (-1.1% to +7.0%) | 10.0 |
| marketplace | mixed: last 10, a category's place counts 0.5 | 0.979 | -0.4% (-2.7% to +1.9%) |  |  | 1.349 |  | 9.9 |
| marketplace | orders: last 10, by place | 0.851 | -13.4% (-16.3% to -10.4%) | -13.0% (-14.9% to -11.2%) |  | 1.166 | -13.6% (-16.1% to -11.0%) | 8.9 |
| marketplace | views: last 3, by place, looked at together, all days | 1.250 | +27.2% (+23.2% to +31.3%) | +27.7% (+24.3% to +31.2%) | +31.6% (+27.6% to +35.9%) | 1.843 | +36.6% (+31.7% to +42.0%) | 9.8 |
| marketplace | visits: newest 500, nearest 500, a bought product counts 1 | 1.346 | +37.0% (+32.9% to +41.3%) | +37.5% (+33.8% to +41.4%) | +41.8% (+37.5% to +46.1%) | 2.036 | +50.9% (+45.2% to +57.1%) | 9.9 |
| otto | best sellers of 14 days | 0.019 | -93.1% (-94.9% to -91.2%) | -94.3% (-95.8% to -92.7%) |  | 0.012 | -97.9% (-99.0% to -96.7%) | 10.0 |
| otto | best sellers of the page's category | 0.019 | -93.2% (-95.0% to -91.3%) | -94.4% (-95.9% to -92.8%) |  | 0.012 | -97.9% (-99.0% to -96.7%) | 10.0 |
| otto | `/v1/similar` of the page's product (today) | 0.281 |  | -16.9% (-19.2% to -14.7%) |  | 0.485 | -14.3% (-16.6% to -12.0%) | 10.0 |
| otto | the visit as the history | 0.367 | +30.8% (+25.9% to +36.1%) | +8.7% (+5.4% to +12.1%) |  | 0.640 | +13.2% (+8.7% to +18.0%) | 10.0 |
| otto | mixed: last 10, a category's place counts 0.5 | 0.338 | +20.4% (+17.2% to +23.7%) |  |  | 0.566 |  | 7.0 |
| otto | orders: last 10, by place | 0.338 | +20.4% (+17.2% to +23.7%) | +0.0% (+0.0% to +0.0%) |  | 0.566 | +0.0% (+0.0% to +0.0%) | 7.0 |
| otto | views: last 3, by place, looked at together, all days | 1.094 | +289.6% (+268.8% to +312.1%) | +223.7% (+207.2% to +241.5%) | +197.8% (+182.7% to +214.2%) | 1.652 | +192.0% (+173.6% to +212.6%) | 9.8 |
| otto | visits: newest 500, nearest 500, a bought product counts 1 | 1.103 | +292.8% (+271.8% to +315.4%) | +226.3% (+209.5% to +244.4%) | +200.2% (+185.0% to +216.8%) | 1.665 | +194.3% (+175.8% to +215.4%) | 9.8 |

## Products looked at before

What the visitor buys within seven days, and how much of what they had looked at a shelf shows. The ways leave out the products of this visit, so they can show one of an earlier visit alone. The last ones looked at are a list of the ten that this visit looked at last before the page's own, and it is empty on the first page of a visit. A place of the ten that stays empty counts as wrong.

| set | visitors | pages | bought, not looked at | of these, bought before by anybody | bought, looked at | right of 100 places by the last ones looked at | pages where they are none | best sellers of 14 days | best sellers of the page's category | `/v1/similar` of the page's product | the visit as the history | mixed: last 10, a category's place counts 0.5 | orders: last 10, by place | views: last 3, by place, looked at together, all days | visits: newest 500, nearest 500, a bought product counts 1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cosmetics | 15,350 | 56,267 | 3.75 | 97.3% | 3.95 | 15.42 | 31% | 0.567 | 0.457 | 0.641 | 0.973 | 0.799 | 0.799 | 0.705 | 0.721 |
| events | 4,058 | 7,221 | 0.25 | 83.5% | 0.92 | 0.83 | 82% | 0.022 | 0.042 | 0.035 | 0.039 | 0.058 | 0.057 | 0.066 | 0.064 |
| retailrocket | 1,858 | 3,950 | 0.45 | 45.5% | 0.97 | 1.70 | 76% | 0.011 | 0.035 | 0.023 | 0.016 | 0.038 | 0.038 | 0.115 | 0.119 |
| marketplace | 19,910 | 66,397 | 0.60 | 83.5% | 0.70 | 1.39 | 53% | 0.110 | 0.175 | 0.147 | 0.181 | 0.191 | 0.167 | 0.242 | 0.257 |
| otto | 19,615 | 69,106 | 1.02 | 71.8% | 1.05 | 5.10 | 41% | 0.002 | 0.002 | 0.012 | 0.021 | 0.016 | 0.016 | 0.051 | 0.053 |

## Without the product that the visitor comes to next

Added after the first look. The first table's count without the next other product that this visit looks at, puts into the basket or buys, which the visitor finds without the shelf.

| set | way | right of 100 | over today | over the mix |
|---|---|---:|---|---|
| cosmetics | best sellers of 14 days | 0.780 | -41.8% (-45.3% to -38.0%) | -50.5% (-53.4% to -47.2%) |
| cosmetics | best sellers of the page's category | 1.002 | -25.2% (-28.5% to -21.8%) | -36.4% (-38.7% to -34.0%) |
| cosmetics | `/v1/similar` of the page's product | 1.340 |  | -14.9% (-16.7% to -13.0%) |
| cosmetics | the visit as the history | 1.756 | +31.1% (+27.8% to +34.5%) | +11.6% (+9.0% to +14.2%) |
| cosmetics | mixed: last 10, a category's place counts 0.5 | 1.574 | +17.5% (+14.9% to +20.1%) |  |
| cosmetics | orders: last 10, by place | 1.554 | +16.0% (+14.1% to +17.9%) | -1.3% (-2.9% to +0.4%) |
| cosmetics | views: last 3, by place, looked at together, all days | 1.552 | +15.8% (+12.6% to +19.1%) | -1.4% (-3.8% to +1.1%) |
| cosmetics | visits: newest 500, nearest 500, a bought product counts 1 | 1.589 | +18.6% (+15.2% to +22.1%) | +0.9% (-1.7% to +3.6%) |
| events | best sellers of 14 days | 0.188 | -31.1% (-40.8% to -20.6%) | -40.8% (-50.3% to -30.3%) |
| events | best sellers of the page's category | 0.273 |  | -14.1% (-22.4% to -5.0%) |
| events | `/v1/similar` of the page's product | 0.213 | -22.2% (-34.1% to -8.7%) | -33.1% (-40.7% to -25.1%) |
| events | the visit as the history | 0.267 | -2.1% (-14.3% to +12.0%) | -15.9% (-25.4% to -5.5%) |
| events | mixed: last 10, a category's place counts 0.5 | 0.318 | +16.4% (+5.3% to +28.9%) |  |
| events | orders: last 10, by place | 0.312 | +14.3% (+1.1% to +29.5%) | -1.7% (-7.5% to +4.5%) |
| events | views: last 3, by place, looked at together, all days | 0.413 | +51.4% (+32.9% to +73.2%) | +30.1% (+16.6% to +45.5%) |
| events | visits: newest 500, nearest 500, a bought product counts 1 | 0.423 | +54.9% (+35.3% to +78.3%) | +33.1% (+18.6% to +50.2%) |
| retailrocket | best sellers of 14 days | 0.123 | -21.9% (-51.2% to +18.9%) | -27.8% (-52.3% to +3.9%) |
| retailrocket | best sellers of the page's category | 0.158 |  | -7.5% (-25.0% to +14.1%) |
| retailrocket | `/v1/similar` of the page's product | 0.105 | -33.0% (-55.2% to -3.1%) | -38.0% (-54.6% to -18.1%) |
| retailrocket | the visit as the history | 0.145 | -8.0% (-39.7% to +34.9%) | -14.9% (-41.2% to +19.8%) |
| retailrocket | mixed: last 10, a category's place counts 0.5 | 0.170 | +8.1% (-12.4% to +33.4%) |  |
| retailrocket | orders: last 10, by place | 0.145 | -7.7% (-29.3% to +20.0%) | -14.6% (-26.2% to -2.4%) |
| retailrocket | views: last 3, by place, looked at together, all days | 0.303 | +92.5% (+50.3% to +154.1%) | +78.1% (+41.7% to +131.2%) |
| retailrocket | visits: newest 500, nearest 500, a bought product counts 1 | 0.282 | +79.1% (+38.9% to +136.8%) | +65.7% (+30.2% to +115.8%) |
| marketplace | best sellers of 14 days | 0.441 | -32.5% (-35.7% to -29.1%) | -31.3% (-34.6% to -28.0%) |
| marketplace | best sellers of the page's category | 0.653 |  | +1.7% (-1.2% to +4.8%) |
| marketplace | `/v1/similar` of the page's product | 0.505 | -22.6% (-26.0% to -19.0%) | -21.3% (-23.8% to -18.7%) |
| marketplace | the visit as the history | 0.654 | +0.2% (-3.9% to +4.4%) | +1.9% (-1.4% to +5.3%) |
| marketplace | mixed: last 10, a category's place counts 0.5 | 0.642 | -1.7% (-4.5% to +1.2%) |  |
| marketplace | orders: last 10, by place | 0.554 | -15.2% (-18.8% to -11.6%) | -13.8% (-16.1% to -11.5%) |
| marketplace | views: last 3, by place, looked at together, all days | 0.790 | +21.0% (+16.4% to +25.9%) | +23.1% (+19.0% to +27.3%) |
| marketplace | visits: newest 500, nearest 500, a bought product counts 1 | 0.855 | +30.9% (+26.1% to +36.1%) | +33.1% (+28.5% to +38.0%) |
| otto | best sellers of 14 days | 0.015 | -88.2% (-91.7% to -84.4%) | -91.5% (-94.1% to -88.8%) |
| otto | best sellers of the page's category | 0.015 | -88.5% (-92.0% to -84.8%) | -91.8% (-94.3% to -89.0%) |
| otto | `/v1/similar` of the page's product | 0.127 |  | -28.4% (-31.6% to -25.0%) |
| otto | the visit as the history | 0.208 | +63.5% (+54.3% to +73.4%) | +17.1% (+12.2% to +22.3%) |
| otto | mixed: last 10, a category's place counts 0.5 | 0.177 | +39.6% (+33.3% to +46.3%) |  |
| otto | orders: last 10, by place | 0.177 | +39.6% (+33.3% to +46.3%) | +0.0% (+0.0% to +0.0%) |
| otto | views: last 3, by place, looked at together, all days | 0.521 | +310.4% (+280.7% to +343.1%) | +194.0% (+173.7% to +216.3%) |
| otto | visits: newest 500, nearest 500, a bought product counts 1 | 0.531 | +318.1% (+288.0% to +351.8%) | +199.5% (+179.0% to +222.1%) |

## Large categories

Added after the first look. Both periods together, by how many of the products that anybody had bought are in the category of the page's product.

| set | products of the category, of all bought | pages | products to find that are in it | places | right of 100 by the best sellers of 14 days | by those of the page's category | over those of 14 days |
|---|---|---:|---:|---:|---:|---:|---|
| cosmetics | under 1% | 84,614 | 10% | 10 | 1.006 | 1.609 | +60.0% (+52.8% to +67.7%) |
| cosmetics | under 1% | 84,614 | 10% | 4 | 1.379 | 2.387 | +73.2% (+63.9% to +83.2%) |
| cosmetics | 1% or more | 33,849 | 23% | 10 | 1.208 | 1.048 | -13.3% (-18.8% to -7.3%) |
| cosmetics | 1% or more | 33,849 | 23% | 4 | 1.674 | 1.388 | -17.1% (-23.9% to -9.6%) |
| events | under 1% | 4,174 | 66% | 10 | 0.067 | 0.367 | +450.7% (+253.2% to +931.9%) |
| events | under 1% | 4,174 | 66% | 4 | 0.093 | 0.625 | +574.5% (+273.4% to +1639.0%) |
| events | 1% or more | 10,501 | 75% | 10 | 0.611 | 0.799 | +30.8% (+23.8% to +38.7%) |
| events | 1% or more | 10,501 | 75% | 4 | 0.973 | 1.225 | +26.0% (+19.0% to +33.8%) |
| retailrocket | under 1% | 6,751 | 23% | 10 | 0.141 | 0.333 | +136.2% (+76.9% to +229.4%) |
| retailrocket | under 1% | 6,751 | 23% | 4 | 0.194 | 0.488 | +150.8% (+72.9% to +299.4%) |
| retailrocket | 1% or more | 1,810 | 16% | 10 | 0.444 | 0.256 | -42.2% (-59.9% to -19.4%) |
| retailrocket | 1% or more | 1,810 | 16% | 4 | 0.665 | 0.363 | -45.4% (-67.4% to -16.3%) |
| marketplace | under 1% | 65,733 | 41% | 10 | 0.422 | 0.776 | +83.6% (+69.2% to +99.2%) |
| marketplace | under 1% | 65,733 | 41% | 4 | 0.579 | 1.120 | +93.4% (+74.1% to +115.3%) |
| marketplace | 1% or more | 61,046 | 73% | 10 | 0.951 | 1.072 | +12.7% (+10.5% to +15.0%) |
| marketplace | 1% or more | 61,046 | 73% | 4 | 1.275 | 1.446 | +13.4% (+10.4% to +16.7%) |
| otto | 1% or more | 142,366 | 0% | 10 | 0.025 | 0.025 | -1.4% (-3.7% to +0.0%) |
| otto | 1% or more | 142,366 | 0% | 4 | 0.021 | 0.021 | +0.0% (+0.0% to +0.0%) |
