# What a visitor without an order is shown: the last period

`visits.py last` at 7fc03ff, by the rule of docs/DECISIONS.md, D371, with the settings of [the choice](choice.md), on the last 28 days, at `otto` the last week. 95% intervals over 10,000 draws of the visitors, each draw over its own base.

## Products not looked at before

Of 100 products shown, those that the visitor buys within seven days and had not looked at before. Today is the best of the gateway's three answers at the set, and orders the better of the two ways that take nothing but orders.

| set | way | right of 100 | over today | over orders | right of 100, the first four | over today | places of ten that the way fills |
|---|---|---:|---|---|---:|---|---:|
| cosmetics | best sellers of 14 days | 0.876 | -52.9% (-55.6% to -50.1%) |  | 1.171 | -58.1% (-61.2% to -54.8%) | 10.0 |
| cosmetics | best sellers of the page's category | 1.500 | -19.5% (-22.4% to -16.4%) |  | 2.173 | -22.2% (-25.7% to -18.6%) | 10.0 |
| cosmetics | `/v1/similar` of the page's product (today) | 1.862 |  |  | 2.794 |  | 10.0 |
| cosmetics | the visit as the history | 2.289 | +22.9% (+20.3% to +25.5%) |  | 3.262 | +16.8% (+13.6% to +20.0%) | 10.0 |
| cosmetics | orders: last 10, by place | 2.106 | +13.1% (+11.6% to +14.7%) |  | 3.037 | +8.7% (+7.1% to +10.3%) | 9.8 |
| cosmetics | views: last 3, by place, looked at together, all days | 2.398 | +28.7% (+25.7% to +31.8%) | +4.7% (+2.2% to +7.4%) | 3.426 | +22.6% (+19.0% to +26.4%) | 9.9 |
| cosmetics | visits: newest 500, nearest 500, a bought product counts 1 | 2.428 | +30.4% (+27.2% to +33.6%) | +6.1% (+3.4% to +8.9%) | 3.535 | +26.5% (+22.7% to +30.5%) | 10.0 |
| events | best sellers of 14 days | 0.419 | -37.7% (-43.4% to -31.9%) |  | 0.728 | -32.9% (-39.3% to -26.8%) | 10.0 |
| events | best sellers of the page's category (today) | 0.672 |  |  | 1.085 |  | 10.0 |
| events | `/v1/similar` of the page's product | 0.466 | -30.7% (-37.8% to -23.2%) |  | 0.753 | -30.6% (-39.6% to -20.4%) | 10.0 |
| events | the visit as the history | 0.577 | -14.1% (-21.2% to -6.6%) |  | 0.886 | -18.3% (-26.0% to -10.2%) | 10.0 |
| events | orders: last 10, by place | 0.700 | +4.1% (-3.0% to +11.8%) |  | 1.068 | -1.6% (-11.1% to +9.1%) | 4.0 |
| events | views: last 3, by place, looked at together, all days | 0.948 | +41.1% (+30.6% to +52.6%) | +35.6% (+26.6% to +45.6%) | 1.611 | +48.5% (+33.4% to +66.3%) | 8.5 |
| events | visits: newest 500, nearest 500, a bought product counts 1 | 0.958 | +42.5% (+31.4% to +54.7%) | +36.9% (+27.6% to +47.1%) | 1.567 | +44.5% (+28.8% to +62.5%) | 8.5 |
| retailrocket | best sellers of 14 days | 0.214 | -27.8% (-50.4% to +1.4%) |  | 0.318 | -21.0% (-52.5% to +23.8%) | 10.0 |
| retailrocket | best sellers of the page's category (today) | 0.297 |  |  | 0.402 |  | 10.0 |
| retailrocket | `/v1/similar` of the page's product | 0.179 | -39.7% (-57.2% to -16.6%) |  | 0.368 | -8.5% (-39.6% to +37.1%) | 10.0 |
| retailrocket | the visit as the history | 0.250 | -15.8% (-39.6% to +14.4%) |  | 0.523 | +30.1% (-11.7% to +90.1%) | 10.0 |
| retailrocket | orders: last 10, by place | 0.285 | -3.9% (-20.7% to +17.4%) |  | 0.451 | +12.2% (-15.1% to +50.3%) | 3.3 |
| retailrocket | views: last 3, by place, looked at together, all days | 0.637 | +114.9% (+78.4% to +164.2%) | +123.6% (+84.3% to +176.8%) | 1.145 | +184.8% (+122.4% to +278.1%) | 8.8 |
| retailrocket | visits: newest 500, nearest 500, a bought product counts 1 | 0.589 | +98.7% (+65.3% to +145.0%) | +106.8% (+69.9% to +156.3%) | 1.120 | +178.6% (+118.4% to +269.7%) | 8.8 |
| marketplace | best sellers of 14 days | 0.600 | -32.0% (-35.2% to -28.8%) |  | 0.858 | -33.9% (-38.0% to -29.7%) | 10.0 |
| marketplace | best sellers of the page's category (today) | 0.882 |  |  | 1.297 |  | 10.0 |
| marketplace | `/v1/similar` of the page's product | 0.777 | -11.9% (-15.1% to -8.7%) |  | 1.105 | -14.9% (-19.2% to -10.4%) | 10.0 |
| marketplace | the visit as the history | 0.950 | +7.7% (+3.9% to +11.4%) |  | 1.387 | +6.9% (+2.1% to +11.9%) | 10.0 |
| marketplace | orders: last 10, by place | 0.840 | -4.8% (-8.0% to -1.5%) |  | 1.160 | -10.6% (-15.0% to -6.0%) | 8.9 |
| marketplace | views: last 3, by place, looked at together, all days | 1.248 | +41.5% (+37.3% to +45.9%) | +31.4% (+27.4% to +35.7%) | 1.846 | +42.2% (+36.0% to +48.8%) | 9.8 |
| marketplace | visits: newest 500, nearest 500, a bought product counts 1 | 1.344 | +52.4% (+47.8% to +57.1%) | +41.6% (+37.4% to +45.9%) | 2.039 | +57.1% (+50.6% to +64.1%) | 9.9 |
| otto | best sellers of 14 days | 0.019 | -93.1% (-94.9% to -91.2%) |  | 0.012 | -97.6% (-98.8% to -96.1%) | 10.0 |
| otto | best sellers of the page's category | 0.019 | -93.2% (-95.0% to -91.3%) |  | 0.012 | -97.6% (-98.8% to -96.1%) | 10.0 |
| otto | `/v1/similar` of the page's product (today) | 0.281 |  |  | 0.485 |  | 10.0 |
| otto | the visit as the history | 0.367 | +30.8% (+25.9% to +36.1%) |  | 0.640 | +32.0% (+25.8% to +38.6%) | 10.0 |
| otto | orders: last 10, by place | 0.338 | +20.4% (+17.2% to +23.7%) |  | 0.566 | +16.7% (+13.6% to +20.0%) | 7.0 |
| otto | views: last 3, by place, looked at together, all days | 1.094 | +289.6% (+268.8% to +312.1%) | +197.8% (+182.7% to +214.2%) | 1.652 | +240.6% (+218.4% to +265.6%) | 9.8 |
| otto | visits: newest 500, nearest 500, a bought product counts 1 | 1.103 | +292.8% (+271.8% to +315.4%) | +200.2% (+185.0% to +216.8%) | 1.665 | +243.3% (+220.8% to +268.7%) | 9.8 |

## Products looked at before

What the visitor buys within seven days, and how much of what they had looked at a shelf shows. The ways leave out the products of this visit, so they can show one of an earlier visit alone. The last ones looked at are a list of the ten that this visit looked at last.

| set | visitors | pages | bought, not looked at | bought, looked at | right of 100 by the last ones looked at | best sellers of 14 days | best sellers of the page's category | `/v1/similar` of the page's product | the visit as the history | orders: last 10, by place | views: last 3, by place, looked at together, all days | visits: newest 500, nearest 500, a bought product counts 1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cosmetics | 15,350 | 56,267 | 3.75 | 3.95 | 18.77 | 0.567 | 0.449 | 0.641 | 0.973 | 0.798 | 0.704 | 0.720 |
| events | 4,058 | 7,221 | 0.25 | 0.92 | 9.03 | 0.022 | 0.044 | 0.035 | 0.039 | 0.059 | 0.066 | 0.064 |
| retailrocket | 1,858 | 3,950 | 0.45 | 0.97 | 9.17 | 0.011 | 0.037 | 0.023 | 0.016 | 0.044 | 0.118 | 0.122 |
| marketplace | 19,910 | 66,397 | 0.60 | 0.70 | 6.07 | 0.110 | 0.156 | 0.147 | 0.181 | 0.162 | 0.242 | 0.257 |
| otto | 19,615 | 69,106 | 1.02 | 1.05 | 9.08 | 0.002 | 0.002 | 0.012 | 0.021 | 0.016 | 0.051 | 0.053 |
