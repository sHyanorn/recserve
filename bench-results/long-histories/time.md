# What a longer history takes

`long_histories.py time` at 2a7ee53, on 4 vCPUs with nothing else running, with the Valkey of `deploy/compose.yaml` and with the gateway's own store. In milliseconds.

## The read alone

`experiments/long-histories/read.go`: the gateway's code for a history. 100 customers with 50 events and 100 with 6000, 5000 reads of each kind with each limit, one at a time.

| store | events of the customer | limit | read | p50, ms | p99, ms | the longest, ms | over the 5 ms budget | left of it at p99, ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Valkey | 50 | 500 | 50 | 0.136 | 0.261 | 6.022 | 2 | 4.74 |
| Valkey | 50 | 1000 | 50 | 0.137 | 0.264 | 6.638 | 3 | 4.74 |
| Valkey | 50 | 2000 | 50 | 0.137 | 0.297 | 6.908 | 5 | 4.70 |
| Valkey | 50 | 5000 | 50 | 0.136 | 0.278 | 6.045 | 2 | 4.72 |
| Valkey | 6000 | 500 | 500 | 0.266 | 0.474 | 6.541 | 3 | 4.53 |
| Valkey | 6000 | 1000 | 1000 | 0.384 | 0.626 | 9.410 | 4 | 4.37 |
| Valkey | 6000 | 2000 | 2000 | 0.597 | 1.008 | 7.356 | 5 | 3.99 |
| Valkey | 6000 | 5000 | 5000 | 1.103 | 1.767 | 7.900 | 5 | 3.23 |
| the gateway's own | 50 | 500 | 50 | 0.001 | 0.004 | 0.172 | 0 | 5.00 |
| the gateway's own | 50 | 1000 | 50 | 0.001 | 0.006 | 0.026 | 0 | 4.99 |
| the gateway's own | 50 | 2000 | 50 | 0.001 | 0.005 | 0.050 | 0 | 4.99 |
| the gateway's own | 50 | 5000 | 50 | 0.001 | 0.005 | 0.172 | 0 | 5.00 |
| the gateway's own | 6000 | 500 | 500 | 0.006 | 0.022 | 0.084 | 0 | 4.98 |
| the gateway's own | 6000 | 1000 | 1000 | 0.009 | 0.028 | 0.172 | 0 | 4.97 |
| the gateway's own | 6000 | 2000 | 2000 | 0.015 | 0.038 | 0.222 | 0 | 4.96 |
| the gateway's own | 6000 | 5000 | 5000 | 0.033 | 0.074 | 0.768 | 0 | 4.93 |

## A request

Requests of `uci`'s last period, `k` 10, one after another, to a gateway with this limit on the bundle of this limit, SPEC §5's budgets and no result cache, asked over HTTP from the same machine. Each is of a customer drawn from those of its size in the year before, 120 with 40 to 60 lines, 35 with 501 to 1,000 lines, 10 with 1,001 to 2,000 lines, 4 with 2,001 to 5,000 lines, 1 with over 5,000 lines. The median of 3 rounds of 500 requests, and the lowest to the highest. The gateways take turns.

### Valkey, `own` "auto", p50

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 2.61 (2.60 to 2.81) | 2.83 (2.70 to 2.93) | 2.72 (2.64 to 2.87) | 2.83 (2.78 to 3.15) | 2.94 (2.86 to 3.09) |
| 1,000 | 2.78 (2.74 to 2.97) | 3.08 (2.95 to 3.20) | 3.11 (2.90 to 3.20) | 3.17 (3.04 to 3.37) | 3.04 (2.97 to 3.24) |
| 2,000 | 2.77 (2.61 to 3.01) | 3.16 (2.87 to 3.20) | 3.61 (3.07 to 3.76) | 3.64 (3.57 to 4.55) | 3.63 (3.23 to 3.68) |
| 5,000 | 2.78 (2.61 to 2.82) | 2.94 (2.93 to 3.19) | 3.20 (3.19 to 3.41) | 4.13 (3.82 to 4.21) | 4.29 (4.24 to 4.36) |
| none | 2.72 (2.71 to 2.82) | 3.02 (2.90 to 3.12) | 3.21 (3.10 to 3.59) | 4.14 (3.87 to 4.30) | 4.43 (4.30 to 4.61) |

### Valkey, `own` "auto", p99

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 3.29 (3.22 to 3.90) | 3.38 (3.36 to 3.93) | 3.22 (3.17 to 4.38) | 3.49 (3.43 to 4.28) | 3.66 (3.41 to 4.57) |
| 1,000 | 3.83 (3.60 to 4.31) | 4.16 (3.57 to 5.00) | 4.52 (3.42 to 4.93) | 4.05 (3.78 to 4.58) | 4.15 (3.67 to 5.14) |
| 2,000 | 4.01 (3.29 to 4.24) | 4.34 (3.48 to 4.93) | 5.30 (3.99 to 5.47) | 5.23 (4.48 to 5.96) | 5.17 (4.07 to 7.03) |
| 5,000 | 4.14 (3.33 to 4.57) | 3.58 (3.50 to 4.75) | 4.42 (4.15 to 4.83) | 6.10 (4.99 to 6.38) | 6.15 (5.57 to 6.46) |
| none | 4.12 (3.63 to 4.18) | 3.82 (3.51 to 4.37) | 4.40 (4.10 to 6.73) | 6.50 (5.25 to 8.07) | 7.03 (6.20 to 8.70) |

### Valkey, without `own`, p50

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 2.56 (2.55 to 2.77) | 2.54 (2.43 to 2.56) | 2.47 (2.32 to 2.50) | 2.46 (2.40 to 2.74) | 2.55 (2.52 to 2.68) |
| 1,000 | 2.72 (2.64 to 2.74) | 2.70 (2.52 to 2.73) | 2.63 (2.39 to 2.80) | 2.65 (2.46 to 2.83) | 2.53 (2.38 to 2.59) |
| 2,000 | 2.69 (2.56 to 3.09) | 2.78 (2.53 to 2.87) | 2.72 (2.45 to 2.98) | 2.78 (2.59 to 3.11) | 2.82 (2.42 to 2.84) |
| 5,000 | 2.57 (2.55 to 2.62) | 2.57 (2.54 to 2.73) | 2.60 (2.55 to 2.71) | 2.90 (2.70 to 3.07) | 2.88 (2.75 to 2.95) |
| none | 2.60 (2.59 to 2.84) | 2.60 (2.48 to 2.75) | 2.60 (2.51 to 3.21) | 2.88 (2.71 to 3.17) | 2.85 (2.83 to 2.98) |

### Valkey, without `own`, p99

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 3.59 (3.10 to 3.93) | 3.11 (2.93 to 3.43) | 3.25 (2.75 to 3.75) | 3.01 (2.99 to 3.82) | 3.24 (2.95 to 3.38) |
| 1,000 | 3.90 (3.34 to 4.00) | 3.58 (3.09 to 3.62) | 3.57 (3.05 to 4.12) | 3.98 (2.99 to 4.01) | 3.54 (2.99 to 3.59) |
| 2,000 | 3.97 (3.17 to 4.33) | 4.27 (3.29 to 5.51) | 3.41 (2.87 to 5.96) | 3.89 (3.30 to 4.52) | 3.83 (3.10 to 4.82) |
| 5,000 | 3.27 (3.18 to 3.46) | 3.34 (3.25 to 3.97) | 3.76 (3.21 to 4.10) | 3.83 (3.50 to 4.66) | 3.66 (3.64 to 4.07) |
| none | 3.39 (3.32 to 4.09) | 3.27 (3.07 to 4.55) | 3.27 (3.18 to 4.99) | 3.44 (3.40 to 4.94) | 4.11 (3.69 to 4.18) |

### the gateway's own, `own` "auto", p50

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 2.61 (2.31 to 2.77) | 2.62 (2.39 to 3.01) | 2.45 (2.33 to 2.61) | 2.64 (2.36 to 3.17) | 2.79 (2.51 to 2.97) |
| 1,000 | 2.58 (2.42 to 2.61) | 2.55 (2.55 to 2.61) | 2.68 (2.50 to 2.80) | 2.75 (2.59 to 2.87) | 2.66 (2.58 to 2.68) |
| 2,000 | 2.60 (2.43 to 2.66) | 2.69 (2.58 to 2.78) | 2.99 (2.72 to 2.99) | 3.16 (3.10 to 3.40) | 2.90 (2.77 to 3.08) |
| 5,000 | 2.64 (2.46 to 2.73) | 2.74 (2.65 to 2.96) | 2.75 (2.55 to 2.94) | 3.34 (3.34 to 3.61) | 3.57 (3.37 to 3.67) |
| none | 2.47 (2.39 to 2.84) | 2.73 (2.51 to 3.45) | 2.87 (2.74 to 3.49) | 3.27 (3.20 to 4.94) | 3.48 (3.43 to 4.22) |

### the gateway's own, `own` "auto", p99

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 4.06 (2.94 to 4.31) | 3.61 (2.96 to 4.83) | 3.60 (3.25 to 3.70) | 3.90 (3.01 to 4.79) | 3.97 (2.71 to 5.49) |
| 1,000 | 3.85 (3.10 to 4.20) | 3.18 (3.13 to 3.25) | 3.86 (3.22 to 4.94) | 3.67 (3.05 to 4.24) | 3.42 (3.18 to 3.86) |
| 2,000 | 4.07 (3.01 to 4.27) | 3.97 (3.12 to 4.23) | 4.74 (3.79 to 5.65) | 6.39 (4.88 to 7.26) | 4.42 (3.17 to 5.13) |
| 5,000 | 3.76 (3.27 to 3.96) | 4.29 (3.68 to 4.79) | 4.38 (3.21 to 4.59) | 5.53 (5.27 to 6.07) | 5.78 (4.91 to 6.41) |
| none | 3.67 (2.95 to 4.22) | 4.15 (3.31 to 5.00) | 4.34 (3.90 to 5.98) | 5.31 (4.45 to 7.70) | 5.29 (4.54 to 6.72) |

### the gateway's own, without `own`, p50

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 2.42 (2.27 to 2.54) | 2.30 (2.11 to 2.50) | 2.17 (2.01 to 2.25) | 2.31 (2.09 to 2.77) | 2.38 (2.21 to 2.54) |
| 1,000 | 2.38 (2.35 to 2.39) | 2.19 (2.16 to 2.26) | 2.18 (2.07 to 2.20) | 2.16 (1.99 to 2.20) | 2.16 (2.07 to 2.17) |
| 2,000 | 2.44 (2.42 to 2.64) | 2.31 (2.15 to 2.32) | 2.21 (2.13 to 2.23) | 2.32 (2.19 to 2.34) | 2.14 (2.01 to 2.18) |
| 5,000 | 2.53 (2.39 to 2.62) | 2.31 (2.22 to 2.40) | 2.16 (1.97 to 2.36) | 2.29 (2.19 to 2.37) | 2.01 (1.84 to 2.06) |
| none | 2.39 (2.36 to 2.97) | 2.30 (2.12 to 2.80) | 2.20 (2.04 to 2.47) | 2.15 (2.03 to 2.79) | 1.88 (1.87 to 2.06) |

### the gateway's own, without `own`, p99

| lines read | 40 to 60 | 501 to 1,000 | 1,001 to 2,000 | 2,001 to 5,000 | over 5,000 |
|---|---:|---:|---:|---:|---:|
| 500 | 3.71 (2.81 to 3.83) | 3.16 (2.94 to 3.74) | 2.80 (2.40 to 3.37) | 3.25 (2.40 to 4.21) | 3.04 (2.38 to 4.50) |
| 1,000 | 3.16 (3.00 to 3.19) | 2.86 (2.77 to 2.87) | 2.77 (2.73 to 2.91) | 2.74 (2.73 to 3.00) | 2.57 (2.39 to 2.98) |
| 2,000 | 3.44 (3.36 to 4.60) | 3.43 (2.87 to 3.77) | 3.24 (3.00 to 3.32) | 3.75 (2.91 to 5.42) | 3.06 (2.48 to 3.45) |
| 5,000 | 3.66 (3.13 to 3.78) | 3.15 (2.86 to 3.55) | 3.18 (2.59 to 3.88) | 3.45 (3.17 to 3.62) | 3.20 (2.51 to 3.28) |
| none | 3.17 (3.02 to 4.28) | 3.47 (2.69 to 4.48) | 3.43 (2.62 to 3.85) | 3.01 (2.49 to 4.36) | 2.60 (2.42 to 3.43) |

### Answers with a degradation

Of 15,000 for each line.

| store | lines read | |
|---|---|---|
| Valkey | 500 | 1 history_unavailable |
| Valkey | 1,000 | 1 history_unavailable |
| Valkey | 2,000 | none |
| Valkey | 5,000 | none |
| Valkey | none | 1 history_unavailable |
| the gateway's own | 500 | none |
| the gateway's own | 1,000 | none |
| the gateway's own | 2,000 | none |
| the gateway's own | 5,000 | none |
| the gateway's own | none | none |

## All customers of the period, 200 requests a second

`bin/loadgen`, a request for each line that the customers buy in the period, at its time, `own` "auto", 15 s after 3 s, on CPU 0 and the gateway on the others. A customer who buys much is asked for often: 16% of the requests are of customers with more than 500 lines.

| store | lines read | p50 | p99 | outcomes |
|---|---|---:|---:|---|
| Valkey | 500 | 3.26 (3.02 to 3.44) | 4.97 (4.11 to 5.33) | 9,000 recommend_ok |
| Valkey | 1,000 | 3.42 (3.16 to 3.67) | 5.22 (4.36 to 5.99) | 1 recommend_degraded, 8,999 recommend_ok |
| Valkey | 2,000 | 3.47 (3.34 to 3.74) | 5.28 (5.20 to 5.79) | 9,000 recommend_ok |
| Valkey | 5,000 | 3.43 (3.29 to 3.44) | 5.26 (5.21 to 5.32) | 9,000 recommend_ok |
| Valkey | none | 3.39 (3.08 to 3.42) | 5.32 (4.46 to 5.42) | 9,000 recommend_ok |
| the gateway's own | 500 | 3.11 (2.83 to 3.16) | 4.78 (3.80 to 4.96) | 9,000 recommend_ok |
| the gateway's own | 1,000 | 3.02 (2.91 to 3.06) | 4.27 (4.00 to 4.90) | 9,000 recommend_ok |
| the gateway's own | 2,000 | 3.14 (3.04 to 3.22) | 4.77 (4.48 to 5.36) | 9,000 recommend_ok |
| the gateway's own | 5,000 | 3.09 (2.84 to 3.29) | 4.69 (4.01 to 5.36) | 9,000 recommend_ok |
| the gateway's own | none | 3.13 (2.96 to 3.58) | 4.76 (4.36 to 5.73) | 1 recommend_degraded, 8,999 recommend_ok |
