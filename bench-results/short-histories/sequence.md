# An exported sequence model with its user vectors at length 1

`short_histories.py sequence` at f209d12, on `uci`'s period from 2010-10-29. The model is bfb97ebb1ed7 of seqrec-lab, sasrec-ce, trained on the train file alone. No rerank in any row.

Customers with one order, 250

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| sequence model, user vectors as they are | 0.5920 | 0.4840 to 0.7040 |  |  |
| sequence model | 0.5840 | 0.4800 to 0.6960 | -0.0080 | -0.0240 to +0.0080 |

Customers with several orders, 969

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| sequence model, user vectors as they are | 0.6295 | 0.5697 to 0.6904 |  |  |
| sequence model | 0.6326 | 0.5728 to 0.6935 | +0.0031 | -0.0031 to +0.0093 |

Customers with one order, 250

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| ALS, user vectors as they are | 0.6120 | 0.4880 to 0.7400 |  |  |
| ALS | 0.8400 | 0.7000 to 0.9840 | +0.2280 | +0.1400 to +0.3200 |

Customers with several orders, 969

| system | right of 10 | 95% | less the first | 95% |
|---|---:|---|---:|---|
| ALS, user vectors as they are | 0.7771 | 0.7079 to 0.8514 |  |  |
| ALS | 0.8235 | 0.7523 to 0.8978 | +0.0464 | +0.0124 to +0.0795 |
