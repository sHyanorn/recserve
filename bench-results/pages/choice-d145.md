# The item page and the first visit: choice

95% intervals over 10000 resamples of the customers, seed 42.

## Item page, Online Retail II

1056 customer periods of 844 customers, 25135 asked items, 168 of them unknown to the bundle.

| ranked by | p@10 | 95% | less the best sellers' | 95% | p@10 on items new to the customer, those they had excluded |
|---|---|---|---|---|---|
| state | 0.0996 | 0.0939 to 0.1052 | -0.0036 | -0.0100 to 0.0029 | 0.0570 |
| table | 0.1382 | 0.1322 to 0.1444 | 0.0351 | 0.0274 to 0.0429 | 0.0970 |
| state, corrected | 0.0779 | 0.0735 to 0.0825 | -0.0252 | -0.0326 to -0.0180 | 0.0475 |
| table, corrected | 0.1233 | 0.1175 to 0.1292 | 0.0202 | 0.0117 to 0.0286 | 0.0897 |
| vectors | 0.1239 | 0.1175 to 0.1303 | 0.0208 | 0.0117 to 0.0298 | 0.0897 |
| blend | 0.1379 | 0.1316 to 0.1444 | 0.0348 | 0.0262 to 0.0433 | 0.0975 |
| best sellers | 0.1031 | 0.0957 to 0.1107 | | | 0.0714 |

## Item page, Musical_Instruments

2191 customer periods of 2129 customers, 2191 asked items, 127 of them unknown to the bundle.

| ranked by | p@10 | 95% | less the best sellers' | 95% | p@10 on items new to the customer, those they had excluded |
|---|---|---|---|---|---|
| state | 0.0022 | 0.0016 to 0.0028 | -0.0004 | -0.0012 to 0.0004 | 0.0022 |
| table | 0.0041 | 0.0033 to 0.0050 | 0.0016 | 0.0006 to 0.0026 | 0.0041 |
| state, corrected | 0.0019 | 0.0014 to 0.0025 | -0.0006 | -0.0015 to 0.0002 | 0.0019 |
| table, corrected | 0.0030 | 0.0023 to 0.0038 | 0.0005 | -0.0005 to 0.0015 | 0.0030 |
| vectors | 0.0021 | 0.0015 to 0.0027 | -0.0005 | -0.0014 to 0.0004 | 0.0021 |
| blend | 0.0027 | 0.0020 to 0.0034 | 0.0001 | -0.0008 to 0.0010 | 0.0027 |
| best sellers | 0.0026 | 0.0019 to 0.0032 | | | 0.0026 |

Geometric mean over the two of p@10 over the best sellers':

- state: 0.903
- table: 1.471
- state, corrected: 0.754
- table, corrected: 1.190
- vectors: 0.991
- blend: 1.177

Chosen: table.

## First visit, Online Retail II, best sellers of 14 days

259 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.1031 | 0.0888 to 0.1178 | | |
| best sellers through MMR | 0.1031 | 0.0888 to 0.1178 | 0.0000 | 0.0000 to 0.0000 |
| best sellers in plain order | 0.1023 | 0.0884 to 0.1170 | -0.0008 | -0.0035 to 0.0019 |

- best sellers through MMR less those in plain order: 0.0008, 95% interval -0.0019 to 0.0035

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2010-04-09 | a1133ef069ac | 62 | 0.1065 | 0.1065 | 0.1032 |
| 2010-04-30 | 942a9a00ea9a | 53 | 0.0943 | 0.0943 | 0.0943 |
| 2010-05-21 | 90e15e855d52 | 70 | 0.1086 | 0.1086 | 0.1086 |
| 2010-06-11 | 62d2aa93e1c8 | 74 | 0.1014 | 0.1014 | 0.1014 |

## First visit, Online Retail II, best sellers of 7 days

259 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0950 | 0.0811 to 0.1089 | | |
| best sellers through MMR | 0.0950 | 0.0811 to 0.1089 | 0.0000 | 0.0000 to 0.0000 |
| best sellers in plain order | 0.0961 | 0.0826 to 0.1100 | 0.0012 | -0.0008 to 0.0031 |

- best sellers through MMR less those in plain order: -0.0012, 95% interval -0.0031 to 0.0008

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2010-04-09 | 5b8af8309d0e | 62 | 0.0984 | 0.0984 | 0.0984 |
| 2010-04-30 | b5bb3e1741e0 | 53 | 0.0849 | 0.0849 | 0.0868 |
| 2010-05-21 | 875b13e3dcd9 | 70 | 0.0943 | 0.0943 | 0.0957 |
| 2010-06-11 | 3029ed52115f | 74 | 0.1000 | 0.1000 | 0.1014 |

## First visit, Musical_Instruments, best sellers of 14 days

924 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0080 | 0.0062 to 0.0101 | | |
| best sellers through MMR | 0.0080 | 0.0062 to 0.0101 | 0.0000 | 0.0000 to 0.0000 |
| best sellers in plain order | 0.0080 | 0.0062 to 0.0101 | 0.0000 | 0.0000 to 0.0000 |

- best sellers through MMR less those in plain order: 0.0000, 95% interval 0.0000 to 0.0000

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2019-03-01 | bf79d10f41a5 | 441 | 0.0091 | 0.0091 | 0.0091 |
| 2019-07-05 | e777ec55a5d2 | 483 | 0.0070 | 0.0070 | 0.0070 |
