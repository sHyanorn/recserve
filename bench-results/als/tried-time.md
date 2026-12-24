# The time of a build

`build_time.py` at 9b447c9, before by 980c19b: README.md's build of made-up shops of two years, 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, one build at a time, Python 3.13.18.

| rows | customers | items | lines an order | before | after | memory before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 382,372 | 7,730 | 4,000 | 1 | 33 s | 57 s | 1.0 GB | 1.0 GB |
| 382,353 | 31,572 | 4,000 | 1 | 39 s | 72 s | 1.0 GB | 1.1 GB |
| 953,835 | 17,206 | 5,000 | 1 | 46 s | 74 s | 1.3 GB | 1.5 GB |
| 370,758 | 3,000 | 4,000 | 30 | 18 s | 28 s | 0.7 GB | 0.8 GB |

The bundles of the same shops, and the gateways on them with the three files preloaded, one request at a time and to each in turn, ten items, the stages' budgets off, the time as the client sees it.

| rows | customers | lines an order | bundle before | after | ready before | after | requests | p50, p99 before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 382,372 | 7,730 | 1 | 6.5 MB | 6.5 MB | 1.6 s | 1.6 s | 5,000 | 4.56 ms, 6.39 ms | 4.55 ms, 6.49 ms |
| 382,353 | 31,572 | 1 | 6.3 MB | 6.4 MB | 2.0 s | 1.8 s | 5,000 | 4.18 ms, 6.20 ms | 4.31 ms, 6.40 ms |
| 953,835 | 17,206 | 1 | 7.5 MB | 7.5 MB | 4.6 s | 4.6 s | 5,000 | 4.72 ms, 7.89 ms | 4.71 ms, 7.88 ms |
| 370,758 | 3,000 | 30 | 6.7 MB | 6.7 MB | 1.6 s | 1.6 s | 3,000 | 3.60 ms, 5.59 ms | 3.63 ms, 5.47 ms |
