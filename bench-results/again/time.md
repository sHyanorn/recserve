# What a request with own takes

`again.py time` at 75f9840, beside 90d69e4. bin/loadgen at 200 requests a second for 15s after 3s, `k` 10, on CPU 0, a gateway on the other 3, on the machine that computed the rest. A request for each line of the shop's last period, at its time, on the bundle of its start, with the histories in the process and no result cache. In milliseconds, the median of 3 rounds, and the lowest to the highest. The gateways take turns.

| shop | lines in the history, the median | gateway | asked | p50 | p99 |
|---|---:|---|---|---:|---:|
| `uci` | 112 | before | without own | 2.06 (1.95 to 2.13) | 3.26 (3.01 to 3.40) |
| `uci` | 112 | before | `own` 5 | 2.19 (2.15 to 2.20) | 3.30 (3.19 to 3.47) |
| `uci` | 112 | now | without own | 2.08 (2.08 to 2.09) | 3.18 (3.13 to 3.25) |
| `uci` | 112 | now | `own` 5 | 2.15 (2.06 to 2.17) | 3.21 (3.02 to 3.27) |
| `uci` | 112 | now | `own` auto | 2.29 (2.24 to 2.34) | 3.43 (3.34 to 3.77) |
| `electronics` | 0 | before | without own | 1.43 (1.42 to 1.43) | 3.83 (3.75 to 3.89) |
| `electronics` | 0 | before | `own` 5 | 1.38 (1.37 to 1.42) | 3.79 (3.69 to 3.81) |
| `electronics` | 0 | now | without own | 1.42 (1.39 to 1.42) | 3.86 (3.79 to 3.95) |
| `electronics` | 0 | now | `own` 5 | 1.39 (1.37 to 1.40) | 3.88 (3.67 to 3.89) |
| `electronics` | 0 | now | `own` auto | 1.41 (1.40 to 1.44) | 3.84 (3.66 to 4.04) |
| `cosmetics` | 0 | before | without own | 1.44 (1.43 to 1.50) | 4.78 (4.78 to 4.79) |
| `cosmetics` | 0 | before | `own` 5 | 1.44 (1.42 to 1.46) | 4.51 (4.40 to 4.53) |
| `cosmetics` | 0 | now | without own | 1.48 (1.42 to 1.50) | 4.60 (4.44 to 4.62) |
| `cosmetics` | 0 | now | `own` 5 | 1.47 (1.42 to 1.49) | 4.40 (4.35 to 5.16) |
| `cosmetics` | 0 | now | `own` auto | 1.43 (1.41 to 1.46) | 4.47 (4.43 to 4.51) |
