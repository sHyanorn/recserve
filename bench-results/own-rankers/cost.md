# What the rankers take

`own_rankers.py cost` at f30ce28: milliseconds that ONNX Runtime takes on one thread for a request's rows, the median and the 99th percentile over 1,000 requests of one period, 3 rounds, the systems in turn at each request, 4 vCPUs with nothing else to do. The rows of own items are computed today too, so the run is what comes on top. One ranker takes both kinds in one run, trees for own items a run of their own.

| | `uci`, `own` "auto" | `uci`, without `own` | `X5-2`, `own` "auto" | `X5-2`, without `own` |
|---|---:|---:|---:|---:|
| today | 2.07, 3.00 | 2.07, 3.00 | 2.04, 3.01 | 2.04, 3.01 |
| one ranker | 2.48, 4.18 | 1.96, 2.84 | 2.22, 3.52 | 1.88, 2.88 |
| one ranker, 100 others of each kind | 2.54, 4.25 | 2.00, 2.92 | 2.12, 3.33 | 1.81, 2.75 |
| weights, three more numbers | 2.08, 3.00 | as today | 2.04, 3.07 | as today |
| one ranker, three more numbers | 2.40, 4.09 | 1.86, 2.78 | 2.11, 3.45 | 1.78, 2.82 |
| one ranker, three more numbers, 100 others of each kind | 2.44, 4.02 | 1.89, 2.83 | 2.05, 3.26 | 1.74, 2.72 |
| trees for own items | 2.67, 4.44 | as today | 2.43, 3.82 | as today |
| trees for own items, three more numbers | 2.63, 4.35 | as today | 2.41, 3.72 | as today |
| one ranker, and the times of the history | 2.36, 4.06 | 1.81, 2.74 | 2.01, 3.28 | 1.70, 2.73 |
| trees for own items, and the times of the history | 2.67, 4.35 | as today | 2.44, 3.83 | as today |

Rows of a request, the median: `uci` 73 own and 353 new; `X5-2` 45 own and 394 new.

What comes on top of today, the larger of the two:

| | own auto, the median | own auto, the 99th percentile | without own, the median |
|---|---:|---:|---:|
| at most, by the rule | 1.00 | 2.00 | 0.20 |
| today | +0.00 | +0.00 | +0.00 |
| one ranker | +0.42 | +1.18 | -0.11 |
| one ranker, 100 others of each kind | +0.47 | +1.24 | -0.07 |
| weights, three more numbers | +0.01 | +0.06 | +0.00 |
| one ranker, three more numbers | +0.33 | +1.09 | -0.20 |
| one ranker, three more numbers, 100 others of each kind | +0.37 | +1.02 | -0.18 |
| trees for own items | +0.61 | +1.44 | +0.00 |
| trees for own items, three more numbers | +0.56 | +1.35 | +0.00 |
| one ranker, and the times of the history | +0.29 | +1.06 | -0.26 |
| trees for own items, and the times of the history | +0.60 | +1.35 | +0.00 |
