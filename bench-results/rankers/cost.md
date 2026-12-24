# What a request costs

`rankers.py cost` at ed8824a against 675ae91: milliseconds, 4 vCPUs with nothing else to do, requests of `k` 10 one after another, each of another customer, 3 rounds of the two gateways in turn. The ranker alone is ONNX Runtime on one thread for the candidates of the golden cases, before with rows of zeros up to 512 as its gateway adds them, after without.

| shop | requests | candidates, the median | request before, p50 and p99 | after | ranker before, p50 and p99 | after |
|---|---:|---:|---|---|---|---|
| uci, from 2011-09-02 | 3,027 | 322 | 1.57 and 2.59 | 3.58 and 5.91 | 0.05 and 0.10 | 1.23 and 2.00 |
| electronics, from 2020-08-29 | 9,000 | 354 | 1.74 and 2.74 | 3.23 and 5.38 | 0.05 and 0.07 | 1.38 and 1.87 |
| cosmetics, from 2019-12-07 | 9,000 | 473 | 2.50 and 3.94 | 5.06 and 8.01 | 0.06 and 0.09 | 1.76 and 2.58 |
