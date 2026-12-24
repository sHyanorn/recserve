# The time of a build

`build_time.py` at a79cc22, before by e1d94c5: README.md's build of made-up shops of two years, 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, one build at a time, Python 3.13.18.

| rows | customers | items | lines an order | before | after | memory before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 382,372 | 7,730 | 4,000 | 1 | 37 s | 39 s | 0.8 GB | 0.8 GB |
| 382,353 | 31,572 | 4,000 | 1 | 66 s | 71 s | 1.3 GB | 1.3 GB |
| 953,835 | 17,206 | 5,000 | 1 | 116 s | 115 s | 1.7 GB | 1.7 GB |
| 370,758 | 3,000 | 4,000 | 30 | 16 s | 18 s | 0.7 GB | 0.8 GB |

The bundles of the same shops, and the gateways on them with the three files preloaded, one request at a time and to each in turn, ten items, the stages' budgets off, the time as the client sees it.

| rows | customers | lines an order | bundle before | after | ready before | after | requests | p50, p99 before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 382,372 | 7,730 | 1 | 5.8 MB | 5.8 MB | 3.6 s | 3.8 s | 5,000 | 1.49 ms, 2.32 ms | 1.51 ms, 2.32 ms |
| 382,353 | 31,572 | 1 | 5.7 MB | 5.8 MB | 3.0 s | 3.4 s | 5,000 | 1.69 ms, 2.72 ms | 1.69 ms, 2.81 ms |
| 953,835 | 17,206 | 1 | 6.8 MB | 6.9 MB | 10.6 s | 10.2 s | 5,000 | 1.63 ms, 2.77 ms | 1.66 ms, 2.88 ms |
| 370,758 | 3,000 | 30 | 5.8 MB | 5.7 MB | 2.6 s | 2.8 s | 3,000 | 1.53 ms, 2.16 ms | 1.52 ms, 2.10 ms |
