`experiments/big-swap/run.sh` and `table.py` ([how](../../experiments/big-swap/README.md)): gateways of b47d4fa, **before** D175 and D176, of 94968ef, the **first** form of D175, and of d3d67c9, **after**, in turn on 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, 16 GB, with the load on the same machine: 100 requests a second to `/v1/recommend`, 20 to `/v1/similar` and 20 to `/v1/events`. Each cell holds the three runs, from least to most.

## A swap

2,945,736 lines of 265,773 customers and 97,206 items in day1, 2,972,489 lines of 266,051 customers and 97,620 items in day2. The preload is of day2's files, most of whose lines the gateway holds.

| | before | after |
|---|---|---|
| the start, s | 38.3 / 39.4 / 40.2 | 18.7 / 19.7 / 21.9 |
| the preload, s | 6.5 / 6.9 / 6.9 | 6.5 / 6.6 / 6.8 |
| the swap, s | 30.4 / 31.3 / 31.3 | 11.2 / 11.5 / 11.8 |
| longest wait of an event in the preload, ms | 77.45 / 79.53 / 81.30 | 51.02 / 60.27 / 86.19 |
| longest wait of an event in the swap, ms | 29889.52 / 30608.20 / 30801.13 | 7.99 / 10.20 / 15.82 |
| recommend p99 before, ms | 7.57 / 8.21 / 8.85 | 6.73 / 7.34 / 7.64 |
| recommend p99 in the swap, ms | 9.05 / 9.85 / 9.89 | 9.02 / 9.13 / 10.87 |
| recommend p99 in the 20 s after, ms | 55.61 / 87.72 / 118.35 | 6.90 / 7.45 / 8.36 |
| recommend, longest in the 20 s after, ms | 240.67 / 280.93 / 306.61 | 9.46 / 10.96 / 14.01 |
| most memory in the preload, MiB | 3077 / 3079 / 3082 | 3301 / 3310 / 3364 |
| most memory in the swap, MiB | 3895 / 3913 / 3941 | 3571 / 3618 / 3620 |

Wrong or missing answers: none

## The same swap while a file is loaded

From 5 s before the swap on, 2,947,176 other lines of the same customers, 1,000 at a time without a pause. With the first form the swap ended only with the file.

| | before | first | after |
|---|---|---|---|
| the start, s | 37.5 / 37.6 / 41.1 | 19.3 / 20.2 / 21.0 | 20.0 / 20.4 / 21.5 |
| the preload, s | 6.1 / 6.6 / 6.7 | 6.8 / 6.9 / 7.3 | 6.5 / 6.8 / 6.9 |
| the swap, s | 32.0 / 32.5 / 33.5 | 143.8 / 148.0 / 149.9 | 33.5 / 34.3 / 36.5 |
| longest wait of an event in the preload, ms | 51.25 / 61.28 / 73.95 | 49.98 / 55.37 / 60.55 | 58.12 / 69.08 / 78.19 |
| longest wait of an event in the swap, ms | 30827.16 / 30971.15 / 31402.34 | 288.98 / 292.64 / 397.27 | 280.99 / 325.11 / 355.88 |
| recommend p99 before, ms | 6.76 / 8.11 / 10.13 | 7.05 / 7.18 / 13.59 | 6.61 / 6.66 / 8.55 |
| recommend p99 in the swap, ms | 18.02 / 21.51 / 22.28 | 43.22 / 43.38 / 43.87 | 29.32 / 30.28 / 32.43 |
| most memory in the preload, MiB | 3078 / 3098 / 3400 | 3125 / 3155 / 3191 | 3183 / 3302 / 3315 |
| most memory in the swap, MiB | 4389 / 4401 / 4488 | 8039 / 8130 / 8172 | 5334 / 5460 / 5496 |

Wrong or missing answers: none

## A preload with a large customer

968,341 lines of 88,422 customers, 48,468 of them one customer's, whose times are days. No swap.

| | before | first | after |
|---|---|---|---|
| the start, s | 0.6 / 0.6 / 2.6 | 0.4 / 0.6 / 0.6 | 0.6 / 0.6 / 0.6 |
| the preload, s | 15.4 / 15.5 / 17.5 | 32.0 / 32.9 / 33.0 | 15.6 / 15.9 / 16.4 |
| longest wait of an event in the preload, ms | 31.41 / 49.81 / 65.06 | 263.29 / 292.35 / 325.41 | 38.71 / 39.98 / 63.39 |
| recommend p99 before, ms | 4.12 / 4.13 / 4.28 | 4.37 / 4.46 / 4.56 | 4.01 / 4.23 / 4.46 |
| most memory in the preload, MiB | 959 / 965 / 968 | 1244 / 1278 / 1280 | 872 / 939 / 983 |

Wrong or missing answers: none
