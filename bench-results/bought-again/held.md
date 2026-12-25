# The builder and the gateway against the study's replay

`bought_again.py held` at 32ad0f6: the answers of the builder and the gateway themselves, against the lists that own_rankers.py of cd79f2a makes of the same orders with its own counts of who bought an item again. An answer is the same if it holds the same items in the same places, each marked `own` or not.

| orders | periods and seeds | requests | `own` "auto" with the share, the same | the largest difference of a score | `own` "auto" before, the same | the largest difference | without `own`, the same as the replay | without `own`, the same as before, scores and all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `uci` | 48 | 38,874 | 38,874 | 1.6e-07 | 38,874 | 6.1e-08 | 38,874 | 38,874 |
| `electronics` | 18 | 121,416 | 121,416 | 1.5e-06 | 121,416 | 7.0e-07 | 121,416 | 121,416 |
| `cosmetics` | 6 | 32,511 | 32,511 | 9.5e-08 | 32,511 | 3.8e-08 | 32,511 | 32,511 |
| `X5-2` | 2 | 34,698 | 34,698 | 1.1e-07 | 34,698 | 8.2e-08 | 34,698 | 34,698 |
| `X5-3` | 2 | 35,154 | 35,142 | 2.5e-04 | 35,154 | 1.0e-07 | 35,154 | 35,154 |
| `X5-4` | 2 | 35,085 | 35,085 | 1.7e-07 | 35,085 | 1.0e-07 | 35,085 | 35,085 |

The answers with the share that differ:

- `X5-3`, period 1, seed 1: 12 answers. 2 of its lessons have one score at the 10th new item and the next. The study takes the lower ID there and the builder the one that was found first, and the line through the best 10 (D191) has the slope 4.082908 in the replay and 4.083696 in the bundle

## What it brings there

Right items among ten with `own` "auto", the answers of the gateways, over those periods and seeds. These orders chose the number, so the figures flatter it.

| orders | before | after | change, 95% over the customers |
|---|---:|---:|---|
| `uci` | 3.1024 | 3.1201 | +0.57% (+0.33% to +0.82%) |
| `electronics` | 0.1415 | 0.1415 | -0.03% (-0.24% to +0.18%) |
| `cosmetics` | 0.6970 | 0.7130 | +2.29% (+1.75% to +2.83%) |
| `X5-2` | 3.0853 | 3.1389 | +1.74% (+1.57% to +1.90%) |
| `X5-3` | 3.0324 | 3.1046 | +2.38% (+2.17% to +2.59%) |
| `X5-4` | 3.0664 | 3.1337 | +2.20% (+1.99% to +2.40%) |
