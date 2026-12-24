# What a request costs

`rankers.py cost` at 3ad1957 against 675ae91: milliseconds, 4 vCPUs with nothing else to do, requests of `k` 10 one after another, each of another customer, 3 rounds of the two gateways in turn. The ranker alone is ONNX Runtime on one thread and 512 rows.

| shop | requests | candidates, the median | request before, p50 and p99 | after | ranker before, p50 and p99 | after |
|---|---:|---:|---|---|---|---|
| uci, from 2011-09-02 | 3,027 | 322 | 1.75 and 2.62 | 4.27 and 5.97 | 0.05 and 0.11 | 2.16 and 3.72 |
| electronics, from 2020-08-29 | 9,000 | 354 | 1.92 and 2.78 | 4.19 and 6.45 | 0.07 and 0.13 | 2.21 and 3.78 |
| cosmetics, from 2019-12-07 | 9,000 | 473 | 2.66 and 3.94 | 5.59 and 7.91 | 0.07 and 0.10 | 2.12 and 2.80 |
