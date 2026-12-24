# The replay against the gateway

`own_rankers.py gateway` at f5693c7: the answers of the builder and the gateway themselves, seed 1 of ALS, against the lists that the replay of `read` makes of today's trees and own.npy. An answer is the same if it holds the same items in the same places, each marked `own` or not.

| case | period | requests | without `own`, the same | the largest difference of a score | `own` "auto", the same | the largest difference of a score |
|---|---:|---:|---:|---:|---:|---:|
| `uci` | 15 | 1,009 | 1,009 | 0.0e+00 | 1,009 | 3.5e-08 |
| `uci` | 4 | 1,219 | 1,219 | 0.0e+00 | 1,219 | 4.0e-08 |
| `electronics` | 5 | 10,969 | 10,969 | 0.0e+00 | 10,969 | 2.2e-08 |
| `cosmetics` | 1 | 5,468 | 5,468 | 0.0e+00 | 5,468 | 3.6e-08 |
| `X5-2` | 1 | 18,734 | 18,734 | 0.0e+00 | 18,734 | 8.3e-08 |

## All periods of the three shops

Right items of `own` "auto" by the gateway, from bench-results/again/gateway-trees.md on pm-rs-rank at 0723018, and by the replay, three seeds of ALS each.

| shop | customers with | requests | the gateway | the replay |
|---|---|---:|---:|---:|
| `uci` | several orders | 11,189 | 3.2689 | 3.2689 |
| `uci` | one order | 1,769 | 2.0480 | 2.0480 |
| `electronics` | several orders | 20,557 | 0.1691 | 0.1691 |
| `electronics` | one order | 19,915 | 0.1092 | 0.1092 |
| `cosmetics` | several orders | 4,254 | 0.8033 | 0.8033 |
| `cosmetics` | one order | 6,583 | 0.6223 | 0.6223 |
