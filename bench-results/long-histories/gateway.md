# The replay against the gateway, with longer histories

`long_histories.py gateway` at 59eca63: the answers of the builder and the gateway themselves, each in a worktree of this commit in which only `MaxRecent` and `HISTORY` are another number, against the lists of `read`. Seed 1 of ALS. An answer is the same if it holds the same items in the same places, each marked `own` or not. The last column is the largest difference of a score with `own` "auto".

| case | period | the bundle's limit | the gateway's | requests | `own` "auto", the same | `own` 5, the same | without `own`, the same | a score differs by |
|---|---:|---|---|---:|---:|---:|---:|---:|
| `uci` | 15 | 500 | 500 | 1,009 | 1,009 | 1,009 | 1,009 | 3e-08 |
| `uci` | 15 | 2,000 | 2,000 | 1,009 | 1,009 | 1,009 | 1,009 | 3e-08 |
| `uci` | 15 | none | none | 1,009 | 1,009 | 1,009 | 1,009 | 3e-08 |
| `uci` | 5 | 500 | 500 | 956 | 956 | 956 | 956 | 5e-08 |
| `uci` | 5 | none | none | 956 | 956 | 956 | 956 | 1e-07 |
| `X5-2` | 1 | 500 | 500 | 18,734 | 18,734 | 18,734 | 18,734 | 8e-08 |
| `X5-2` | 1 | none | none | 18,734 | 18,734 | 18,734 | 18,734 | 8e-08 |
| `uci` | 15 | 500 | none | 1,009 | 1,009 | 1,009 | 1,009 | 3e-08 |
| `uci` | 15 | none | 500 | 1,009 | 1,009 | 1,009 | 1,009 | 3e-08 |

Today's limit over all periods and three seeds, right items with `own` "auto" by the gateway, from bench-results/again/gateway-trees.md, and by the replay:

| `uci`'s customers with | requests | the gateway | the replay |
|---|---:|---:|---:|
| several orders | 11,189 | 3.2689 | 3.2689 |
| one order | 1,769 | 2.0480 | 2.0480 |

Every gateway took every bundle, also one that was made for another limit, and no answer named a degradation.

## The golden cases

Half of a bundle's 20 cases are the customers with the longest histories.

| case | period | the bundle's limit | cases with more than 500 lines | the longest | bytes of `golden.jsonl` |
|---|---:|---|---:|---:|---:|
| `uci` | 15 | 500 | 0 | 500 | 2,604,302 |
| `uci` | 15 | 2,000 | 12 | 2,000 | 3,713,098 |
| `uci` | 15 | none | 12 | 5,306 | 4,087,524 |
| `uci` | 5 | 500 | 0 | 500 | 2,605,145 |
| `uci` | 5 | none | 10 | 5,316 | 3,903,131 |
| `X5-2` | 1 | 500 | 0 | 500 | 2,723,219 |
| `X5-2` | 1 | none | 10 | 1,051 | 3,026,451 |

## Shops without long histories

The version of a bundle names every byte of it. Each shop's last period, by the builder as it is, with a limit of 500 and with none:

- `electronics`: 4d813f63510b and 4d813f63510b, the same
- `cosmetics`: 99ea1667d11a and 99ea1667d11a, the same
