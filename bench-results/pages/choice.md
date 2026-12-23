# The item page and the first visit: choice

95% intervals over 10000 resamples of the customers, seed 42.

## Item page, Online Retail II

1056 customer periods of 844 customers, 25135 asked items, 168 of them unknown to the bundle.

| ranked by | p@10 | 95% | less the best sellers' | 95% | p@10 on items new to the customer, those they had excluded |
|---|---|---|---|---|---|
| state | 0.0996 | 0.0940 to 0.1053 | -0.0036 | -0.0100 to 0.0029 | 0.0570 |
| table | 0.1268 | 0.1211 to 0.1326 | 0.0236 | 0.0161 to 0.0310 | 0.0860 |
| state, corrected | 0.0779 | 0.0735 to 0.0825 | -0.0252 | -0.0326 to -0.0179 | 0.0475 |
| table, corrected | 0.1128 | 0.1075 to 0.1183 | 0.0097 | 0.0017 to 0.0177 | 0.0794 |
| vectors | 0.1142 | 0.1083 to 0.1202 | 0.0110 | 0.0026 to 0.0195 | 0.0797 |
| blend | 0.1264 | 0.1204 to 0.1326 | 0.0233 | 0.0148 to 0.0317 | 0.0866 |
| best sellers | 0.1031 | 0.0957 to 0.1107 | | | 0.0714 |

## Item page, Musical_Instruments

2191 customer periods of 2129 customers, 2191 asked items, 127 of them unknown to the bundle.

| ranked by | p@10 | 95% | less the best sellers' | 95% | p@10 on items new to the customer, those they had excluded |
|---|---|---|---|---|---|
| state | 0.0022 | 0.0016 to 0.0029 | -0.0004 | -0.0012 to 0.0005 | 0.0022 |
| table | 0.0035 | 0.0027 to 0.0043 | 0.0009 | 0.0000 to 0.0019 | 0.0035 |
| state, corrected | 0.0020 | 0.0014 to 0.0026 | -0.0006 | -0.0014 to 0.0002 | 0.0020 |
| table, corrected | 0.0025 | 0.0019 to 0.0032 | -0.0000 | -0.0009 to 0.0008 | 0.0025 |
| vectors | 0.0022 | 0.0016 to 0.0028 | -0.0004 | -0.0012 to 0.0004 | 0.0022 |
| blend | 0.0034 | 0.0027 to 0.0042 | 0.0008 | -0.0001 to 0.0018 | 0.0034 |
| best sellers | 0.0026 | 0.0019 to 0.0032 | | | 0.0026 |

Geometric mean over the two of p@10 over the best sellers':

- state: 0.912
- table: 1.296
- state, corrected: 0.763
- table, corrected: 1.036
- vectors: 0.967
- blend: 1.272

Chosen: table.

## First visit, Online Retail II, best sellers of 14 days

259 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0749 | 0.0622 to 0.0880 | | |
| best sellers through MMR | 0.0965 | 0.0826 to 0.1108 | 0.0216 | 0.0108 to 0.0324 |
| best sellers in plain order | 0.1023 | 0.0884 to 0.1170 | 0.0274 | 0.0135 to 0.0413 |

- best sellers through MMR less those in plain order: -0.0058, 95% interval -0.0127 to 0.0012

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2010-04-09 | b9a26754cd25 | 62 | 0.0952 | 0.0935 | 0.1032 |
| 2010-04-30 | 2c14ff748a48 | 53 | 0.0774 | 0.0981 | 0.0943 |
| 2010-05-21 | 3fa202200cba | 70 | 0.0729 | 0.1000 | 0.1086 |
| 2010-06-11 | a026939e7d3a | 74 | 0.0581 | 0.0946 | 0.1014 |

## First visit, Online Retail II, best sellers of 7 days

259 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0803 | 0.0668 to 0.0942 | | |
| best sellers through MMR | 0.0965 | 0.0822 to 0.1116 | 0.0162 | 0.0077 to 0.0243 |
| best sellers in plain order | 0.0961 | 0.0826 to 0.1100 | 0.0158 | 0.0050 to 0.0266 |

- best sellers through MMR less those in plain order: 0.0004, 95% interval -0.0066 to 0.0077

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2010-04-09 | e1b383aa378c | 62 | 0.0839 | 0.0984 | 0.0984 |
| 2010-04-30 | 719c062f9a51 | 53 | 0.0906 | 0.1019 | 0.0868 |
| 2010-05-21 | 237d6e9401c5 | 70 | 0.0686 | 0.0943 | 0.0957 |
| 2010-06-11 | 4c7ee7c107a6 | 74 | 0.0811 | 0.0932 | 0.1014 |

## First visit, Musical_Instruments, best sellers of 14 days

924 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0078 | 0.0061 to 0.0097 | | |
| best sellers through MMR | 0.0069 | 0.0053 to 0.0087 | -0.0009 | -0.0023 to 0.0005 |
| best sellers in plain order | 0.0080 | 0.0062 to 0.0101 | 0.0002 | -0.0014 to 0.0017 |

- best sellers through MMR less those in plain order: -0.0011, 95% interval -0.0023 to 0.0001

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2019-03-01 | 00c06f4d8bfc | 441 | 0.0098 | 0.0079 | 0.0091 |
| 2019-07-05 | de41520e1e3a | 483 | 0.0060 | 0.0060 | 0.0070 |
