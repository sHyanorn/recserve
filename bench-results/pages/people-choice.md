# The item page under the rule: choice

`pages_people.py choice`, by D415, on the periods of D099, whose result was known: post hoc. 95% intervals over 10,000 resamples of the customers, seed 42.

## Online Retail II

844 customers in 4 periods.

| page | p@10 | less 0.5.0's | 95% | less the best sellers' | 95% | places that are no best sellers | pages with one |
|---|---:|---:|---|---:|---|---:|---:|
| best sellers | 0.1037 | -0.0345 | -0.0422 to -0.0268 |  |  |  | |
| 0.5.0 | 0.1382 |  |  | +0.0345 | +0.0268 to +0.0422 | 100.0% | 100.0% |
| whole, others | 0.1619 | +0.0237 | +0.0199 to +0.0275 | +0.0582 | +0.0512 to +0.0652 | 94.4% | 95.4% |
| whole, half | 0.1537 | +0.0155 | +0.0114 to +0.0196 | +0.0500 | +0.0432 to +0.0568 | 94.3% | 95.4% |
| near, others | 0.1392 | +0.0009 | -0.0011 to +0.0029 | +0.0354 | +0.0285 to +0.0421 | 82.9% | 93.1% |
| near, half | 0.1324 | -0.0058 | -0.0082 to -0.0035 | +0.0287 | +0.0222 to +0.0351 | 81.0% | 91.4% |

## Musical_Instruments

2,129 customers in 2 periods.

| page | p@10 | less 0.5.0's | 95% | less the best sellers' | 95% | places that are no best sellers | pages with one |
|---|---:|---:|---|---:|---|---:|---:|
| best sellers | 0.0026 | -0.0016 | -0.0026 to -0.0006 |  |  |  | |
| 0.5.0 | 0.0041 |  |  | +0.0016 | +0.0006 to +0.0026 | 100.0% | 100.0% |
| whole, others | 0.0037 | -0.0004 | -0.0013 to +0.0004 | +0.0012 | +0.0006 to +0.0018 | 23.1% | 35.3% |
| whole, half | 0.0037 | -0.0005 | -0.0013 to +0.0004 | +0.0011 | +0.0005 to +0.0017 | 23.1% | 35.2% |
| near, others | 0.0034 | -0.0007 | -0.0016 to +0.0002 | +0.0009 | +0.0003 to +0.0014 | 17.1% | 29.8% |
| near, half | 0.0034 | -0.0008 | -0.0016 to +0.0001 | +0.0008 | +0.0003 to +0.0014 | 17.1% | 29.7% |

## Online Retail II, cut to 2,000 orders

230 customers in 4 periods.

| page | p@10 | less 0.5.0's | 95% | less the best sellers' | 95% | places that are no best sellers | pages with one |
|---|---:|---:|---|---:|---|---:|---:|
| best sellers | 0.0973 | -0.0263 | -0.0417 to -0.0112 |  |  |  | |
| 0.5.0 | 0.1236 |  |  | +0.0263 | +0.0112 to +0.0417 | 100.0% | 100.0% |
| whole, others | 0.1308 | +0.0071 | -0.0020 to +0.0159 | +0.0335 | +0.0215 to +0.0459 | 76.5% | 79.4% |
| whole, half | 0.1108 | -0.0129 | -0.0223 to -0.0040 | +0.0135 | +0.0026 to +0.0245 | 76.2% | 79.4% |
| near, others | 0.1196 | -0.0041 | -0.0132 to +0.0048 | +0.0223 | +0.0135 to +0.0315 | 46.1% | 71.3% |
| near, half | 0.1052 | -0.0185 | -0.0288 to -0.0085 | +0.0078 | +0.0006 to +0.0153 | 42.0% | 67.6% |

Geometric mean over the first two of p@10 over the best sellers', cap `others`: whole 1.504, near 1.340. Chosen: whole.
