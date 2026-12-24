# The time of a build

`build_time.py` at 5af6673, before by 90d69e4: README.md's build of made-up shops of two years, 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, one build at a time, Python 3.13.18.

| rows | customers | items | lines an order | before | after | memory before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 382,372 | 7,730 | 4,000 | 1 | 46 s | 53 s | 0.8 GB | 0.9 GB |
| 382,353 | 31,572 | 4,000 | 1 | 96 s | 117 s | 1.3 GB | 1.4 GB |
| 953,835 | 17,206 | 5,000 | 1 | 146 s | 163 s | 1.8 GB | 1.8 GB |
| 370,758 | 3,000 | 4,000 | 30 | 28 s | 29 s | 0.8 GB | 0.8 GB |

The bundles of the same shops, and the gateways on them with the three files preloaded, one request at a time and to each in turn, ten items, the stages' budgets off, the time as the client sees it.

| rows | customers | lines an order | bundle before | after | ready before | after | requests | p50, p99 before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 382,372 | 7,730 | 1 | 5.8 MB | 6.0 MB | 4.8 s | 5.0 s | 5,000 | 2.23 ms, 4.34 ms | 2.24 ms, 3.97 ms |
| 382,353 | 31,572 | 1 | 5.8 MB | 5.8 MB | 5.2 s | 5.0 s | 5,000 | 2.06 ms, 3.42 ms | 2.05 ms, 3.28 ms |
| 953,835 | 17,206 | 1 | 6.9 MB | 7.0 MB | 15.5 s | 15.7 s | 5,000 | 2.43 ms, 3.95 ms | 2.41 ms, 3.99 ms |
| 370,758 | 3,000 | 30 | 5.7 MB | 6.1 MB | 3.6 s | 3.4 s | 3,000 | 1.90 ms, 2.64 ms | 1.89 ms, 2.59 ms |
