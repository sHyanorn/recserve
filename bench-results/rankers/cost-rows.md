# What a request costs

`rankers.py cost` at ed8824a against 725051a: milliseconds, 4 vCPUs with nothing else to do, requests of `k` 10 one after another, each of another customer, 3 rounds of the two gateways in turn. The ranker alone is ONNX Runtime on one thread for the candidates of the golden cases, before with rows of zeros up to 512 as its gateway adds them, after without.

| shop | requests | candidates, the median | request before, p50 and p99 | after | ranker before, p50 and p99 | after |
|---|---:|---:|---|---|---|---|
| uci, from 2011-09-02 | 3,027 | 322 | 4.18 and 6.33 | 3.72 and 5.58 | 2.16 and 2.67 | 1.56 and 2.23 |
| electronics, from 2020-08-29 | 9,000 | 354 | 4.10 and 6.59 | 3.67 and 6.25 | 1.76 and 2.65 | 1.64 and 2.54 |
| cosmetics, from 2019-12-07 | 9,000 | 473 | 5.09 and 8.03 | 5.09 and 7.81 | 1.74 and 2.61 | 1.67 and 2.40 |
