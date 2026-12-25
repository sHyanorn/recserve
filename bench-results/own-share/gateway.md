# The repurchase share through the builder and the gateway

`share.py table` at 4963c97, beside the builder and the gateway of 12c7fd8, which 0.5.0 is made of. Ten places, for each customer who buys in 28 days and had bought before, asked for at their start. The same means the same items in the same places with the same scores and marks.

| shop | period | seed of ALS | requests | the bundle of before, the gateway of now: without `own`, the same as before | the bundle of before, the gateway of now: `own` 5, the same | the bundle of before, the gateway of now: `own` "auto", the same | now: without `own`, the same as before | now: `own` 5, the same | now: `own` "auto", the same | now, `own` "auto": the replay's items | the replay's items in its places, scores within 0.001 | own items shown |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| X5-1 | 2 | 1 | 18,969 | 18,969 | 18,969 | 18,969 | 18,969 | 18,969 | 7 | 18,969 | 18,969 | 8.59 |
| Ta-Feng | 2 | 1 | 13,255 | 13,255 | 13,255 | 13,255 | 13,255 | 13,255 | 19 | 13,255 | 13,254 | 7.31 |
| cosmetics | 2 | 1 | 5,468 | 5,468 | 5,468 | 5,468 | 5,468 | 5,468 | 0 | 5,468 | 5,468 | 6.35 |
| uci | 15 | 1 | 752 | 752 | 752 | 752 | 752 | 752 | 8 | 752 | 752 | 9.16 |
| X5-1 | 2 | 2 | 18,969 | 18,969 | 18,969 | 18,969 | 18,969 | 18,969 | 1 | 18,969 | 18,969 | 8.64 |
| Ta-Feng | 2 | 2 | 13,255 | 13,255 | 13,255 | 13,255 | 13,255 | 13,255 | 10 | 13,255 | 13,255 | 7.33 |
| cosmetics | 2 | 2 | 5,468 | 5,468 | 5,468 | 5,468 | 5,468 | 5,468 | 0 | 5,468 | 5,468 | 6.44 |
| uci | 15 | 2 | 752 | 752 | 752 | 752 | 752 | 752 | 8 | 752 | 752 | 9.16 |

## Two versions at once

The gateways of 12c7fd8 and of here side by side on one Valkey, each with its own builder's bundle of the row uci, 15, 1:

- Their 4,512 answers are those that each gives alone
- Of 752 events, sent to either in turn, one for each customer, 1,422 of the 1,504 answers of both to `own` 100 show the item as bought, and the 82 others hold 100 items that the customer bought more often
- The gateway of now took the bundle of before and its own again, without a warning

The gateway of 12c7fd8, given the bundle of here, at a swap answers 422 and goes on with its own:

```
{"error": "prepare: bundle WORK/share/uci/1-14/new/bundle/b8bc7dd826f2: its ranker learned on bought_again, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one"}
```

and at its start ends with:

```
{"time":"2026-12-25T16:44:30.647832531Z","level":"ERROR","msg":"gateway stopped","err":"bundle WORK/share/uci/1-14/new/bundle/b8bc7dd826f2: its ranker learned on bought_again, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one"}
```
