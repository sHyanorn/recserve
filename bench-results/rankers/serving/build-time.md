# The time of a build

`build_time.py` at e6bb062, before by 44d18aa: README.md's build of made-up shops of two years, 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, one build at a time, Python 3.13.18.

| rows | customers | items | lines an order | before | after | memory before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 382,372 | 7,730 | 4,000 | 1 | 50 s | 41 s | 0.9 GB | 1.1 GB |
| 382,353 | 31,572 | 4,000 | 1 | 89 s | 43 s | 1.4 GB | 1.3 GB |
| 953,835 | 17,206 | 5,000 | 1 | 130 s | 92 s | 1.8 GB | 1.6 GB |
| 370,758 | 3,000 | 4,000 | 30 | 25 s | 28 s | 0.8 GB | 0.9 GB |

The bundles of the same shops, and the gateways on them with the three files preloaded, one request at a time and to each in turn, ten items, the stages' budgets off, the time as the client sees it.

| rows | customers | lines an order | bundle before | after | ready before | after | requests | p50, p99 before | after |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 382,372 | 7,730 | 1 | 6.0 MB | 6.5 MB | 1.8 s | 1.8 s | 5,000 | 1.85 ms, 2.66 ms | 4.14 ms, 5.55 ms |
| 382,353 | 31,572 | 1 | 5.8 MB | 6.3 MB | 1.6 s | 1.8 s | 5,000 | 1.68 ms, 2.40 ms | 3.85 ms, 5.40 ms |
| 953,835 | 17,206 | 1 | 7.0 MB | 7.5 MB | 4.8 s | 4.8 s | 5,000 | 2.08 ms, 3.49 ms | 4.41 ms, 7.11 ms |
| 370,758 | 3,000 | 30 | 6.1 MB | 6.7 MB | 1.6 s | 1.6 s | 3,000 | 1.67 ms, 2.39 ms | 3.51 ms, 4.63 ms |
