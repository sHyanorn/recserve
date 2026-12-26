# The column from an item's partners through the builder and the gateway

`partner_lists.py table` at c3f2cf66, beside the builder and the gateway of 0.5.0, 5a81f93f, and the replay of `partners.py`. Ten places, for every customer who buys in 28 days and had bought before, asked for at their start.

## Lists beside the replay's

The same means its items in its places, and its scores mean within 0.001; the gateway shows a customer's own items first. The study adds the weights of `partners.npy` up in float32 and the builder in float64, so the column differs in its last digits, and where a value lies on the edge of two of LightGBM's bins the trees that learn from it are others. With the builder's column the replay has the builder's values there and all else of its own.

| shops | partners | requests | asked | the replay's column | the same | its items and scores in other places | its items in its places, a score off by 0.001 or more | its items in other places, and other scores | other items | other items, whose scores are within 0.001 of the tenth's | bundles with a difference |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| Ta-Feng and uci | 5 | 37,417 | without `own` | the study's | 23,060 | 0 | 754 | 6,651 | 6,047 | 905 | 5 of 18 |
| Ta-Feng and uci | 5 | 37,417 | without `own` | the builder's | 37,415 | 0 | 2 | 0 | 0 | 0 | 2 of 18 |
| Ta-Feng and uci | 5 | 37,417 | `own` "auto" | the study's | 26,433 | 1 | 6,690 | 1,781 | 2,184 | 328 | 5 of 18 |
| Ta-Feng and uci | 5 | 37,417 | `own` "auto" | the builder's | 37,416 | 1 | 0 | 0 | 0 | 0 | 1 of 18 |
| Ta-Feng and uci | 10 | 37,417 | without `own` | the study's | 24,360 | 21 | 2,890 | 5,921 | 2,999 | 1,226 | 7 of 18 |
| Ta-Feng and uci | 10 | 37,417 | without `own` | the builder's | 37,412 | 2 | 1 | 0 | 1 | 1 | 3 of 18 |
| Ta-Feng and uci | 10 | 37,417 | `own` "auto" | the study's | 23,405 | 3 | 12,841 | 494 | 453 | 221 | 8 of 18 |
| Ta-Feng and uci | 10 | 37,417 | `own` "auto" | the builder's | 37,416 | 1 | 0 | 0 | 0 | 0 | 1 of 18 |
| every fourth customer of uci, a linear ranker | 5 | 3,290 | without `own` | the study's | 3,288 | 2 | 0 | 0 | 0 | 0 | 1 of 16 |
| every fourth customer of uci, a linear ranker | 5 | 3,290 | without `own` | the builder's | 3,290 | 0 | 0 | 0 | 0 | 0 | 0 of 16 |
| every fourth customer of uci, a linear ranker | 5 | 3,290 | `own` "auto" | the study's | 3,290 | 0 | 0 | 0 | 0 | 0 | 0 of 16 |
| every fourth customer of uci, a linear ranker | 5 | 3,290 | `own` "auto" | the builder's | 3,290 | 0 | 0 | 0 | 0 | 0 | 0 of 16 |
| every fourth customer of uci, a linear ranker | 10 | 3,290 | without `own` | the study's | 3,256 | 7 | 23 | 3 | 0 | 1 | 3 of 16 |
| every fourth customer of uci, a linear ranker | 10 | 3,290 | without `own` | the builder's | 3,289 | 1 | 0 | 0 | 0 | 0 | 1 of 16 |
| every fourth customer of uci, a linear ranker | 10 | 3,290 | `own` "auto" | the study's | 2,955 | 1 | 331 | 2 | 1 | 0 | 4 of 16 |
| every fourth customer of uci, a linear ranker | 10 | 3,290 | `own` "auto" | the builder's | 3,289 | 1 | 0 | 0 | 0 | 0 | 1 of 16 |
| one in 32 customers of uci, general weights | 5 | 342 | without `own` | the study's | 337 | 4 | 0 | 0 | 0 | 1 | 4 of 12 |
| one in 32 customers of uci, general weights | 5 | 342 | without `own` | the builder's | 337 | 4 | 0 | 0 | 0 | 1 | 4 of 12 |
| one in 32 customers of uci, general weights | 5 | 342 | `own` "auto" | the study's | 342 | 0 | 0 | 0 | 0 | 0 | 0 of 12 |
| one in 32 customers of uci, general weights | 5 | 342 | `own` "auto" | the builder's | 342 | 0 | 0 | 0 | 0 | 0 | 0 of 12 |
| one in 32 customers of uci, general weights | 10 | 342 | without `own` | the study's | 338 | 2 | 0 | 0 | 0 | 2 | 3 of 12 |
| one in 32 customers of uci, general weights | 10 | 342 | without `own` | the builder's | 338 | 2 | 0 | 0 | 0 | 2 | 3 of 12 |
| one in 32 customers of uci, general weights | 10 | 342 | `own` "auto" | the study's | 342 | 0 | 0 | 0 | 0 | 0 | 0 of 12 |
| one in 32 customers of uci, general weights | 10 | 342 | `own` "auto" | the builder's | 342 | 0 | 0 | 0 | 0 | 0 | 0 of 12 |

| right items of ten, a request | partners | | 0.5.0 | the gateway | the replay |
|---|---:|---|---:|---:|---:|
| Ta-Feng and uci | 5 | without `own` | 0.4488 | 0.4607 | 0.4610 |
| Ta-Feng and uci | 5 | `own` "auto" | 1.6102 | 1.6413 | 1.6415 |
| Ta-Feng and uci | 10 | without `own` | 0.4488 | 0.4575 | 0.4574 |
| Ta-Feng and uci | 10 | `own` "auto" | 1.6102 | 1.6407 | 1.6409 |
| every fourth customer of uci, a linear ranker | 5 | without `own` | 0.7833 | 0.8064 | 0.8064 |
| every fourth customer of uci, a linear ranker | 5 | `own` "auto" | 3.1277 | 3.1383 | 3.1383 |
| every fourth customer of uci, a linear ranker | 10 | without `own` | 0.7833 | 0.8012 | 0.8012 |
| every fourth customer of uci, a linear ranker | 10 | `own` "auto" | 3.1277 | 3.1383 | 3.1383 |
| one in 32 customers of uci, general weights | 5 | without `own` | 0.5029 | 0.5146 | 0.5175 |
| one in 32 customers of uci, general weights | 5 | `own` "auto" | 2.8684 | 2.9006 | 2.9006 |
| one in 32 customers of uci, general weights | 10 | without `own` | 0.5029 | 0.5292 | 0.5292 |
| one in 32 customers of uci, general weights | 10 | `own` "auto" | 2.8684 | 2.9006 | 2.9006 |

## Tables beside the replay's

| shops | partners | places filled | with the study's partner | with one that weighs the same | with another | the most that a weight is off, a share of it |
|---|---:|---:|---:|---:|---:|---:|
| Ta-Feng and uci | 5 | 537,531 | 537,521 | 10 | 0 | 2e-06 |
| Ta-Feng and uci | 10 | 1,072,390 | 1,072,360 | 30 | 0 | 2e-06 |
| every fourth customer of uci, a linear ranker | 5 | 294,870 | 294,862 | 8 | 0 | 4e-07 |
| every fourth customer of uci, a linear ranker | 10 | 589,532 | 589,510 | 22 | 0 | 4e-07 |
| one in 32 customers of uci, general weights | 5 | 154,532 | 154,527 | 5 | 0 | 2e-07 |
| one in 32 customers of uci, general weights | 10 | 308,827 | 308,794 | 33 | 0 | 2e-07 |

## Beside 0.5.0

| shops | partners | answers of both gateways to the bundle of 0.5.0, without `own`, with 5 and with "auto", all the same to the bit | customers who had bought nothing, all with 0.5.0's list from the bundle of now | lists without `own` of now that have other items or places than 0.5.0's |
|---|---:|---:|---:|---:|
| Ta-Feng and uci | 5 | 112,251 | 10,492 | 37,268 of 37,417 |
| Ta-Feng and uci | 10 | 112,251 | 10,492 | 37,241 of 37,417 |
| every fourth customer of uci, a linear ranker | 5 | 9,870 | 566 | 3,257 of 3,290 |
| every fourth customer of uci, a linear ranker | 10 | 9,870 | 566 | 3,258 of 3,290 |
| one in 32 customers of uci, general weights | 5 | 1,026 | 50 | 297 of 342 |
| one in 32 customers of uci, general weights | 10 | 1,026 | 50 | 340 of 342 |

## Two versions at once

The gateways of 0.5.0 and of here side by side on one Valkey, each with its own builder's bundle of the last period of uci:

- Their 6,054 answers are those that each gives alone
- Of 1,009 events, sent to either in turn, one for each customer, 1,932 of the 2,018 answers of both to `own` 100 show the item as bought, and the 86 others hold 100 items that the customer bought more often
- The gateway of now took the bundle of before and its own again, without a warning

The gateway of 0.5.0, given the bundle of here, at a swap answers 422 and goes on with its own:

```
{"error": "prepare: bundle WORK/share/uci/1-15/new/bundle/9cae26a21372: its ranker learned on partner_sum, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one"}
```

and at its start ends with:

```
{"time":"2026-12-26T13:53:16.681405215Z","level":"ERROR","msg":"gateway stopped","err":"bundle WORK/share/uci/1-15/new/bundle/9cae26a21372: its ranker learned on partner_sum, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one"}
```
