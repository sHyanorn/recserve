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

## The load of the week's file

The preload of the first table's day2, 77,509 of whose lines are new, with nothing after it: gateways of 0.4.0, of 44d18aa, before D179, and of 66f64a1, after, in turn on 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.30GHz, 16 GB, with the load on the same machine. 0.4.0 has bundles of its own builder. The records are in [`load`](load).

| | 0.4.0 | 44d18aa | 66f64a1 |
|---|---|---|---|
| the start, s | 31.7 / 33.7 / 34.2 | 15.1 / 15.6 / 16.9 | 17.3 / 17.5 / 17.5 |
| the preload, s | 5.4 / 5.5 / 5.7 | 6.0 / 6.1 / 6.1 | 5.6 / 5.7 / 5.8 |
| the ranker before, mean ms | 0.71 / 0.71 / 0.73 | 0.71 / 0.72 / 0.76 | 0.75 / 0.75 / 0.78 |
| the ranker in the preload, mean ms | 1.13 / 1.17 / 1.44 | 2.60 / 2.75 / 3.10 | 0.76 / 0.77 / 0.79 |
| answers in the preload with something missing, % | 0.00 / 0.00 / 0.00 | 3.61 / 4.01 / 4.09 | 0.00 / 0.00 / 0.00 |
| wait of an event in the preload, mean ms | 3.69 / 3.73 / 4.45 | 7.17 / 7.71 / 8.10 | 4.83 / 5.27 / 7.06 |
| longest wait of an event in the preload, ms | 27.37 / 27.46 / 33.34 | 50.54 / 53.80 / 76.68 | 26.62 / 32.90 / 79.23 |
| recommend p99 before, ms | 6.89 / 7.46 / 9.09 | 7.01 / 7.15 / 8.21 | 6.78 / 8.14 / 9.40 |
| recommend p99 in the preload, ms | 15.90 / 16.86 / 26.86 | 25.59 / 26.21 / 47.31 | 9.71 / 11.10 / 11.45 |
| most memory in the preload, MiB | 3010 / 3012 / 3014 | 3125 / 3336 / 3342 | 3349 / 3353 / 3370 |

Wrong or missing answers: none

What the state's lock cost at 44d18aa is in [`load/lock/now.txt`](load/lock/now.txt), with `State.Add` in pieces of one event in `pieces.txt`, the ranker's features under one lock in `one-lock.txt`, and both, which is D179, in `both.txt`. One run each, one after another; in the last two the machine was slower, as the rows before the load show:

| | now | pieces | one-lock | both |
|---|---|---|---|---|
| the start, s | 16.2 | 21.3 | 19.7 | 23.3 |
| the preload, s | 6.1 | 6.6 | 7.6 | 7.5 |
| the ranker before, mean ms | 0.73 | 0.74 | 0.89 | 0.92 |
| the ranker in the preload, mean ms | 4.15 | 4.77 | 1.72 | 0.97 |
| answers in the preload with something missing, % | 6.85 | 12.67 | 3.15 | 0.00 |
| wait of an event in the preload, mean ms | 10.61 | 10.06 | 7.02 | 6.52 |
| longest wait of an event in the preload, ms | 80.49 | 68.36 | 40.27 | 52.00 |
| recommend p99 before, ms | 8.62 | 7.74 | 9.72 | 10.03 |
| recommend p99 in the preload, ms | 56.56 | 28.84 | 25.78 | 16.22 |
| most memory in the preload, MiB | 3324 | 3327 | 3207 | 3317 |

Wrong or missing answers: none

### Then a swap

One run of 0.4.0, six of the others:

| | 0.4.0 | 44d18aa | 66f64a1 |
|---|---|---|---|
| the start, s | 27.9 | 17.0 / 17.3 / 17.7 / 18.0 / 18.2 / 18.6 | 16.2 / 17.9 / 17.9 / 17.9 / 17.9 / 19.0 |
| the preload, s | 5.6 | 5.6 / 6.2 / 6.2 / 6.2 / 6.5 / 6.5 | 5.8 / 5.9 / 6.0 / 6.1 / 6.3 / 6.3 |
| the swap, s | 26.8 | 9.0 / 10.7 / 11.1 / 11.2 / 11.4 / 12.1 | 10.6 / 11.0 / 11.3 / 11.4 / 11.5 / 12.2 |
| the ranker before, mean ms | 0.68 | 0.71 / 0.71 / 0.74 / 0.75 / 0.77 / 0.80 | 0.76 / 0.79 / 0.79 / 0.80 / 0.83 / 0.84 |
| the ranker in the preload, mean ms | 1.27 | 2.82 / 2.90 / 3.64 / 3.84 / 3.88 / 3.93 | 0.80 / 0.81 / 0.82 / 0.83 / 0.83 / 0.84 |
| the ranker in the swap, mean ms | 0.74 | 0.64 / 0.74 / 0.76 / 0.76 / 0.80 / 0.82 | 0.79 / 0.82 / 0.82 / 0.83 / 0.85 / 0.86 |
| answers in the preload with something missing, % | 0.00 | 3.55 / 3.67 / 4.94 / 5.95 / 6.13 / 6.29 | 0.00 / 0.00 / 0.00 / 0.00 / 0.00 / 0.00 |
| answers in the swap with something missing, % | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 / 0.00 / 0.08 | 0.00 / 0.00 / 0.00 / 0.00 / 0.00 / 0.00 |
| wait of an event in the preload, mean ms | 3.54 | 7.71 / 8.81 / 10.19 / 10.31 / 11.00 / 11.95 | 4.98 / 5.19 / 5.25 / 5.49 / 5.60 / 6.30 |
| longest wait of an event in the preload, ms | 30.14 | 66.13 / 68.17 / 73.97 / 79.08 / 88.79 / 88.89 | 24.56 / 24.92 / 30.61 / 31.95 / 45.09 / 65.61 |
| longest wait of an event in the swap, ms | 26324.11 | 6.20 / 6.50 / 6.94 / 7.09 / 18.07 / 18.52 | 6.99 / 9.16 / 13.43 / 14.65 / 17.86 / 22.36 |
| recommend p99 before, ms | 6.95 | 7.65 / 7.75 / 7.93 / 8.56 / 8.65 / 8.81 | 7.00 / 7.12 / 7.38 / 8.32 / 8.40 / 9.69 |
| recommend p99 in the preload, ms | 18.76 | 29.78 / 40.64 / 44.76 / 45.40 / 54.02 / 55.65 | 8.85 / 10.01 / 10.70 / 10.83 / 10.94 / 12.43 |
| recommend p99 in the swap, ms | 9.85 | 8.64 / 8.97 / 9.03 / 9.57 / 10.22 / 10.37 | 9.25 / 9.68 / 9.87 / 9.98 / 10.58 / 11.02 |
| recommend p99 in the 20 s after, ms | 48.67 | 6.98 / 7.65 / 7.79 / 7.88 / 8.09 / 8.15 | 7.68 / 7.75 / 7.87 / 7.88 / 7.96 / 8.68 |
| recommend, longest in the 20 s after, ms | 238.55 | 9.74 / 11.21 / 12.53 / 14.46 / 16.54 / 24.98 | 11.07 / 11.11 / 13.11 / 13.44 / 16.31 / 17.30 |
| most memory in the preload, MiB | 3008 | 3325 / 3328 / 3331 / 3333 / 3333 / 3334 | 3118 / 3346 / 3351 / 3353 / 3362 / 3378 |
| most memory in the swap, MiB | 3441 | 3577 / 3590 / 3595 / 3616 / 3629 / 3652 | 3625 / 3648 / 3666 / 3668 / 3690 / 3863 |

Wrong or missing answers: none

### Rows that all come late

589,147 lines, each an hour older than one that the gateway holds, one run each:

| | 44d18aa | 66f64a1 |
|---|---|---|
| the start, s | 16.7 | 18.0 |
| the preload, s | 30.3 | 23.4 |
| the ranker before, mean ms | 0.76 | 0.86 |
| the ranker in the preload, mean ms | 7.87 | 0.85 |
| answers in the preload with something missing, % | 5.64 | 0.00 |
| wait of an event in the preload, mean ms | 31.54 | 22.69 |
| longest wait of an event in the preload, ms | 168.13 | 148.64 |
| recommend p99 before, ms | 9.14 | 9.57 |
| recommend p99 in the preload, ms | 32.52 | 8.96 |
| most memory in the preload, MiB | 3318 | 3176 |

Wrong or missing answers: none

### One event after each request, without a load

200 requests a second for 40 s, the answers and the events counted together:

| | 44d18aa | 66f64a1 |
|---|---|---|
| p50 with one event after each request, µs | 1470 / 1553 / 1663 | 1593 / 1689 / 1855 |
| p99 with one event after each request, µs | 5783 / 6255 / 6895 | 5732 / 6308 / 6640 |

Wrong or missing answers: none

### The answers after the load

[`same.txt`](load/same.txt): 2,000 customers and 2,000 items, asked of 44d18aa and of 66f64a1 after both had loaded day2's files while they answered other requests.
