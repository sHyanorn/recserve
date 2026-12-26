# The column from an item's partners through the builder and the gateway

`partner_lists.py table` at 6e009b2a, beside the builder and the gateway of 0.5.0, 5a81f93f, and the replay of `partners.py` at 872ab2f1, with 50 partners, K1 1.2 and B 0.1. Ten places, for every customer who buys in 28 days and had bought before, asked for at their start.

## Lists beside the replay's

| of 37,417 | the replay, without `own` | the replay, `own` "auto" | the replay with the builder's column, without `own` | the replay with the builder's column, `own` "auto" |
|---|---:|---:|---:|---:|
| the same | 33,398 | 19,650 | 37,415 | 37,417 |
| its items in its places, a score off by 0.001 or more | 755 | 17,192 | 1 | 0 |
| its items in other places | 2,088 | 90 | 1 | 0 |
| other items | 1,050 | 325 | 0 | 0 |
| other items, whose scores are within 0.001 of the tenth's | 126 | 160 | 0 | 0 |

The same means its items in its places with scores within 0.001. The gateway shows a customer's own items first. The study adds the weights up in float32 and the builder in float64, so the column differs in its last digits, and where a value lies on the edge of two of LightGBM's bins the trees that learn from it are others. The replay with the builder's column has the builder's values there and all else of its own.

| right items of ten, a request | 0.5.0 | the gateway | the replay |
|---|---:|---:|---:|
| without `own` | 0.4488 | 0.4583 | 0.4581 |
| `own` "auto" | 1.6102 | 1.6414 | 1.6417 |

## Shop by shop

| shop | period | requests | a bundle of 0.5.0: answers of both gateways to the bit the same, without `own`, with 5 and with "auto" | the lists of the replay, without `own` | the lists of the replay, `own` "auto" | the lists of the replay with the builder's column, without `own` | the lists of the replay with the builder's column, `own` "auto" | lists without `own` that are not 0.5.0's | customers who had bought nothing, each with 0.5.0's list from the bundle of now |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ta-Feng | 1 | 11,204 | 33,612 | 11,203 | 11,204 | 11,202 | 11,204 | 11,165 | 4,442 |
| Ta-Feng | 2 | 13,255 | 39,765 | 13,255 | 617 | 13,255 | 13,255 | 13,252 | 3,656 |
| uci | 1 | 690 | 2,070 | 690 | 690 | 690 | 690 | 689 | 157 |
| uci | 2 | 693 | 2,079 | 693 | 693 | 693 | 693 | 689 | 145 |
| uci | 3 | 842 | 2,526 | 842 | 842 | 842 | 842 | 832 | 226 |
| uci | 4 | 1,048 | 3,144 | 1,048 | 1 | 1,048 | 1,048 | 1,045 | 357 |
| uci | 5 | 1,219 | 3,657 | 1,219 | 6 | 1,219 | 1,219 | 1,216 | 306 |
| uci | 6 | 956 | 2,868 | 0 | 0 | 956 | 956 | 951 | 114 |
| uci | 7 | 446 | 1,338 | 446 | 2 | 446 | 446 | 444 | 41 |
| uci | 8 | 660 | 1,980 | 5 | 526 | 660 | 660 | 654 | 100 |
| uci | 9 | 658 | 1,974 | 7 | 529 | 658 | 658 | 648 | 154 |
| uci | 10 | 813 | 2,439 | 813 | 813 | 813 | 813 | 804 | 146 |
| uci | 11 | 735 | 2,205 | 735 | 735 | 735 | 735 | 723 | 100 |
| uci | 12 | 865 | 2,595 | 865 | 865 | 865 | 865 | 837 | 88 |
| uci | 13 | 787 | 2,361 | 14 | 594 | 787 | 787 | 773 | 92 |
| uci | 14 | 785 | 2,355 | 785 | 623 | 785 | 785 | 764 | 104 |
| uci | 15 | 752 | 2,256 | 752 | 752 | 752 | 752 | 740 | 87 |
| uci | 16 | 1,009 | 3,027 | 26 | 158 | 1,009 | 1,009 | 981 | 177 |

## Two versions at once

The gateways of 0.5.0 and of here side by side on one Valkey, each with its own builder's bundle of the row uci, 16:

- Their 6,054 answers are those that each gives alone
- Of 1,009 events, sent to either in turn, one for each customer, 1,932 of the 2,018 answers of both to `own` 100 show the item as bought, and the 86 others hold 100 items that the customer bought more often
- The gateway of now took the bundle of before and its own again, without a warning

The gateway of 0.5.0, given the bundle of here, at a swap answers 422 and goes on with its own:

```
{"error": "prepare: bundle WORK/share/uci/1-15/new/bundle/2c348b76295d: its ranker learned on partner_sum, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one"}
```

and at its start ends with:

```
{"time":"2026-12-26T09:36:13.754954715Z","level":"ERROR","msg":"gateway stopped","err":"bundle WORK/share/uci/1-15/new/bundle/2c348b76295d: its ranker learned on partner_sum, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one"}
```
