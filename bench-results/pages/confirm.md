# The item page and the first visit: confirm

95% intervals over 10000 resamples of the customers, seed 42.

## Item page, Online Retail II

4613 customer periods of 2514 customers, 113768 asked items, 1108 of them unknown to the bundle.

| ranked by | p@10 | 95% | less the best sellers' | 95% | p@10 on items new to the customer, those they had excluded |
|---|---|---|---|---|---|
| state | 0.1104 | 0.1069 to 0.1140 | 0.0130 | 0.0092 to 0.0166 | 0.0615 |
| table | 0.1250 | 0.1219 to 0.1281 | 0.0276 | 0.0237 to 0.0315 | 0.0822 |
| state, corrected | 0.0964 | 0.0933 to 0.0995 | -0.0010 | -0.0054 to 0.0032 | 0.0576 |
| table, corrected | 0.1111 | 0.1082 to 0.1140 | 0.0137 | 0.0095 to 0.0178 | 0.0757 |
| vectors | 0.1172 | 0.1138 to 0.1206 | 0.0198 | 0.0152 to 0.0242 | 0.0788 |
| blend | 0.1278 | 0.1243 to 0.1312 | 0.0303 | 0.0257 to 0.0349 | 0.0842 |
| best sellers | 0.0975 | 0.0932 to 0.1018 | | | 0.0616 |

## Item page, Musical_Instruments

3873 customer periods of 3595 customers, 3873 asked items, 169 of them unknown to the bundle.

| ranked by | p@10 | 95% | less the best sellers' | 95% | p@10 on items new to the customer, those they had excluded |
|---|---|---|---|---|---|
| state | 0.0029 | 0.0024 to 0.0034 | -0.0002 | -0.0009 to 0.0005 | 0.0029 |
| table | 0.0033 | 0.0027 to 0.0039 | 0.0002 | -0.0005 to 0.0008 | 0.0034 |
| state, corrected | 0.0027 | 0.0022 to 0.0032 | -0.0004 | -0.0011 to 0.0003 | 0.0027 |
| table, corrected | 0.0026 | 0.0021 to 0.0031 | -0.0005 | -0.0012 to 0.0001 | 0.0026 |
| vectors | 0.0018 | 0.0014 to 0.0023 | -0.0013 | -0.0019 to -0.0007 | 0.0019 |
| blend | 0.0032 | 0.0027 to 0.0038 | 0.0001 | -0.0007 to 0.0009 | 0.0033 |
| best sellers | 0.0031 | 0.0026 to 0.0037 | | | 0.0031 |

## First visit, Online Retail II, best sellers of 14 days

816 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0576 | 0.0516 to 0.0641 | | |
| best sellers through MMR | 0.0850 | 0.0781 to 0.0925 | 0.0275 | 0.0216 to 0.0333 |
| best sellers in plain order | 0.0888 | 0.0811 to 0.0969 | 0.0312 | 0.0239 to 0.0387 |

- best sellers through MMR less those in plain order: -0.0038, 95% interval -0.0077 to -0.0001

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2010-07-02 | 71d3fe0bf028 | 42 | 0.0667 | 0.0833 | 0.0810 |
| 2010-07-09 | 03b494a70e8b | 31 | 0.0645 | 0.0548 | 0.0645 |
| 2010-07-16 | 983b6ea8fa5a | 43 | 0.0721 | 0.0977 | 0.0953 |
| 2010-07-23 | f11752b16ce5 | 47 | 0.0702 | 0.0723 | 0.0766 |
| 2010-07-30 | c450f159cfe6 | 36 | 0.0778 | 0.1167 | 0.1028 |
| 2010-08-20 | d25ced1d76f6 | 39 | 0.0333 | 0.0769 | 0.0795 |
| 2010-08-27 | 903233df53b0 | 30 | 0.0400 | 0.0567 | 0.0800 |
| 2010-09-03 | 613a6191f3db | 39 | 0.0513 | 0.0795 | 0.0692 |
| 2010-09-10 | e373b849c109 | 44 | 0.0568 | 0.0750 | 0.0795 |
| 2010-09-17 | 6db986e6acdd | 65 | 0.0292 | 0.0677 | 0.0785 |
| 2010-10-08 | 980edd30e3f8 | 92 | 0.0511 | 0.0750 | 0.0859 |
| 2010-10-15 | b9f89c091cfa | 74 | 0.0824 | 0.1311 | 0.1311 |
| 2010-10-22 | c1f5df8c4562 | 90 | 0.0544 | 0.0756 | 0.0744 |
| 2010-10-29 | e5cc181a07c8 | 78 | 0.0487 | 0.0769 | 0.0808 |
| 2010-11-05 | 1452cb08f9ab | 66 | 0.0697 | 0.1136 | 0.1258 |

## First visit, Online Retail II, best sellers of 7 days

816 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0550 | 0.0488 to 0.0614 | | |
| best sellers through MMR | 0.0842 | 0.0768 to 0.0919 | 0.0292 | 0.0233 to 0.0353 |
| best sellers in plain order | 0.0864 | 0.0787 to 0.0946 | 0.0314 | 0.0240 to 0.0390 |

- best sellers through MMR less those in plain order: -0.0022, 95% interval -0.0064 to 0.0018

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2010-07-02 | 618abf91f368 | 42 | 0.0667 | 0.0738 | 0.0810 |
| 2010-07-09 | d430dccc6abf | 31 | 0.0613 | 0.0516 | 0.0581 |
| 2010-07-16 | b1dc1b13f418 | 43 | 0.0651 | 0.0837 | 0.0767 |
| 2010-07-23 | 69f764e10eab | 47 | 0.0511 | 0.0830 | 0.0830 |
| 2010-07-30 | 5fa1373cd683 | 36 | 0.0778 | 0.1139 | 0.1000 |
| 2010-08-20 | ee914ba89f10 | 39 | 0.0410 | 0.0795 | 0.0795 |
| 2010-08-27 | 24fd845d3cca | 30 | 0.0367 | 0.0667 | 0.0700 |
| 2010-09-03 | 146268bc2d9b | 39 | 0.0590 | 0.0718 | 0.0718 |
| 2010-09-10 | 15094e06ed02 | 44 | 0.0545 | 0.0886 | 0.0818 |
| 2010-09-17 | 6dfb5efd46e9 | 65 | 0.0431 | 0.0738 | 0.0831 |
| 2010-10-08 | cef759b8217f | 92 | 0.0446 | 0.0783 | 0.0793 |
| 2010-10-15 | 81b81fb7366e | 74 | 0.0716 | 0.1243 | 0.1203 |
| 2010-10-22 | b15a93eb9332 | 90 | 0.0433 | 0.0700 | 0.0700 |
| 2010-10-29 | 617e9f827cdf | 78 | 0.0462 | 0.0744 | 0.0795 |
| 2010-11-05 | ec5fffacd58f | 66 | 0.0773 | 0.1106 | 0.1333 |

## First visit, Musical_Instruments, best sellers of 14 days

1223 customers.

| answer | p@10 | 95% | less today's | 95% |
|---|---|---|---|---|
| today's | 0.0081 | 0.0065 to 0.0097 | | |
| best sellers through MMR | 0.0068 | 0.0053 to 0.0083 | -0.0013 | -0.0025 to -0.0002 |
| best sellers in plain order | 0.0089 | 0.0073 to 0.0106 | 0.0008 | -0.0003 to 0.0020 |

- best sellers through MMR less those in plain order: -0.0021, 95% interval -0.0032 to -0.0011

| from | bundle | customers | today's | best sellers through MMR | best sellers in plain order |
|---|---|---|---|---|---|
| 2020-01-03 | a0f1eb5d2e2c | 443 | 0.0086 | 0.0079 | 0.0104 |
| 2020-04-03 | f7057985e62e | 203 | 0.0064 | 0.0039 | 0.0069 |
| 2020-07-03 | 46105dc071a8 | 292 | 0.0055 | 0.0058 | 0.0086 |
| 2020-10-02 | d73f47b4e688 | 285 | 0.0112 | 0.0081 | 0.0084 |
