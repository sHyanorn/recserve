# The column from an item's partners through the builder and the gateway

`partner_lists.py table` at 6e009b2a, beside the builder and the gateway of 0.5.0, 5a81f93f, and the replay of `partners.py` at 872ab2f1, with 50 partners, K1 1.2 and B 0.1. Ten places, for every customer who buys in 28 days and had bought before, asked for at their start. The shop is made of one in 32 customers of uci, so that 30 to 43 of those who teach bought an own item again and their weights are drawn to the general ones (D259).

## Lists beside the replay's

| of 342 | the replay, without `own` | the replay, `own` "auto" | the replay with the builder's column, without `own` | the replay with the builder's column, `own` "auto" |
|---|---:|---:|---:|---:|
| the same | 340 | 342 | 339 | 342 |
| its items in other places | 2 | 0 | 3 | 0 |

The same means its items in its places with scores within 0.001. The gateway shows a customer's own items first. The study adds the weights up in float32 and the builder in float64, so the column differs in its last digits, and where a value lies on the edge of two of LightGBM's bins the trees that learn from it are others. The replay with the builder's column has the builder's values there and all else of its own.

| right items of ten, a request | 0.5.0 | the gateway | the replay |
|---|---:|---:|---:|
| without `own` | 0.5029 | 0.5205 | 0.5205 |
| `own` "auto" | 2.8684 | 2.8947 | 2.8947 |

## Shop by shop

| shop | period | requests | a bundle of 0.5.0: answers of both gateways to the bit the same, without `own`, with 5 and with "auto" | the lists of the replay, without `own` | the lists of the replay, `own` "auto" | the lists of the replay with the builder's column, without `own` | the lists of the replay with the builder's column, `own` "auto" | lists without `own` that are not 0.5.0's | customers who had bought nothing, each with 0.5.0's list from the bundle of now |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uci | 5 | 46 | 138 | 46 | 46 | 45 | 46 | 46 | 9 |
| uci | 6 | 31 | 93 | 30 | 31 | 30 | 31 | 31 | 3 |
| uci | 7 | 12 | 36 | 12 | 12 | 12 | 12 | 12 | 1 |
| uci | 8 | 25 | 75 | 25 | 25 | 25 | 25 | 25 | 5 |
| uci | 9 | 22 | 66 | 22 | 22 | 22 | 22 | 22 | 8 |
| uci | 10 | 30 | 90 | 30 | 30 | 30 | 30 | 30 | 4 |
| uci | 11 | 32 | 96 | 32 | 32 | 32 | 32 | 32 | 2 |
| uci | 12 | 32 | 96 | 32 | 32 | 32 | 32 | 31 | 3 |
| uci | 13 | 25 | 75 | 25 | 25 | 25 | 25 | 25 | 4 |
| uci | 14 | 31 | 93 | 31 | 31 | 31 | 31 | 31 | 1 |
| uci | 15 | 22 | 66 | 21 | 22 | 21 | 22 | 22 | 4 |
| uci | 16 | 34 | 102 | 34 | 34 | 34 | 34 | 33 | 6 |
