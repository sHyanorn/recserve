# The column from an item's partners through the builder and the gateway

`partner_lists.py table` at 6e009b2a, beside the builder and the gateway of 0.5.0, 5a81f93f, and the replay of `partners.py` at 872ab2f1, with 50 partners, K1 1.2 and B 0.1. Ten places, for every customer who buys in 28 days and had bought before, asked for at their start. The shop is made of every fourth customer of uci, so that fewer than 500 requests teach and the ranker is linear.

## Lists beside the replay's

| of 3,290 | the replay, without `own` | the replay, `own` "auto" | the replay with the builder's column, without `own` | the replay with the builder's column, `own` "auto" |
|---|---:|---:|---:|---:|
| the same | 3,289 | 3,290 | 3,289 | 3,290 |
| its items in other places | 1 | 0 | 1 | 0 |

The same means its items in its places with scores within 0.001. The gateway shows a customer's own items first. The study adds the weights up in float32 and the builder in float64, so the column differs in its last digits, and where a value lies on the edge of two of LightGBM's bins the trees that learn from it are others. The replay with the builder's column has the builder's values there and all else of its own.

| right items of ten, a request | 0.5.0 | the gateway | the replay |
|---|---:|---:|---:|
| without `own` | 0.7833 | 0.8164 | 0.8164 |
| `own` "auto" | 3.1277 | 3.1395 | 3.1395 |

## Shop by shop

| shop | period | requests | a bundle of 0.5.0: answers of both gateways to the bit the same, without `own`, with 5 and with "auto" | the lists of the replay, without `own` | the lists of the replay, `own` "auto" | the lists of the replay with the builder's column, without `own` | the lists of the replay with the builder's column, `own` "auto" | lists without `own` that are not 0.5.0's | customers who had bought nothing, each with 0.5.0's list from the bundle of now |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| uci | 1 | 173 | 519 | 173 | 173 | 173 | 173 | 173 | 33 |
| uci | 2 | 166 | 498 | 166 | 166 | 166 | 166 | 166 | 27 |
| uci | 3 | 227 | 681 | 227 | 227 | 227 | 227 | 227 | 61 |
| uci | 4 | 260 | 780 | 260 | 260 | 260 | 260 | 260 | 80 |
| uci | 5 | 317 | 951 | 317 | 317 | 317 | 317 | 317 | 72 |
| uci | 6 | 233 | 699 | 233 | 233 | 233 | 233 | 233 | 18 |
| uci | 7 | 106 | 318 | 106 | 106 | 106 | 106 | 106 | 10 |
| uci | 8 | 160 | 480 | 160 | 160 | 160 | 160 | 160 | 33 |
| uci | 9 | 173 | 519 | 173 | 173 | 173 | 173 | 171 | 33 |
| uci | 10 | 194 | 582 | 194 | 194 | 194 | 194 | 191 | 29 |
| uci | 11 | 216 | 648 | 216 | 216 | 216 | 216 | 211 | 27 |
| uci | 12 | 230 | 690 | 230 | 230 | 230 | 230 | 225 | 23 |
| uci | 13 | 195 | 585 | 195 | 195 | 195 | 195 | 192 | 21 |
| uci | 14 | 199 | 597 | 198 | 199 | 198 | 199 | 198 | 25 |
| uci | 15 | 190 | 570 | 190 | 190 | 190 | 190 | 188 | 22 |
| uci | 16 | 251 | 753 | 251 | 251 | 251 | 251 | 244 | 52 |
