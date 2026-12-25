# `own` "auto" on orders that had no part in it

`again.py confirm` as registered at 79c943b59b21dffafbda5c0af9cac2ea943f4463. The rule is D194's. Right items among the ten, bought before or not, for each customer who buys in the last 28 days of the file and had bought before them, asked for at their start. The mean over three seeds of ALS. 95% intervals over 10,000 draws of the customers.

| set | customers | requests | `own` 5 | `own` "auto" | BM25 | "auto" less `own` 5 | "auto" less BM25 | over BM25 |
|---|---|---:|---:|---:|---:|---|---|---|
| X5 | all | 18,968 | 2.3263 | 3.0175 | 2.5786 | +0.6912 (+0.6740 to +0.7085) | +0.4389 (+0.4223 to +0.4556) | +17.0% (+16.4% to +17.7%) |
| X5 | several orders | 18,182 | 2.3777 | 3.0910 | 2.6437 | +0.7133 (+0.6951 to +0.7315) | +0.4473 (+0.4301 to +0.4640) | +16.9% (+16.3% to +17.6%) |
| X5 | one order | 786 | 1.1383 | 1.3176 | 1.0712 | +0.1794 (+0.1332 to +0.2265) | +0.2464 (+0.1930 to +0.3024) | +23.0% (+18.0% to +28.2%) |
| Ta-Feng | all | 13,255 | 0.6623 | 0.7962 | 0.8121 | +0.1339 (+0.1228 to +0.1454) | -0.0159 (-0.0265 to -0.0053) | -2.0% (-3.3% to -0.7%) |
| Ta-Feng | several orders | 10,204 | 0.7515 | 0.9023 | 0.9188 | +0.1508 (+0.1371 to +0.1648) | -0.0165 (-0.0292 to -0.0036) | -1.8% (-3.2% to -0.4%) |
| Ta-Feng | one order | 3,051 | 0.3640 | 0.4415 | 0.4556 | +0.0775 (+0.0612 to +0.0943) | -0.0141 (-0.0304 to +0.0023) | -3.1% (-6.7% to +0.5%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide: of +17.0% (X5, all) about +16.4% to +17.8%. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

## The rule

- X5, all customers: "auto" less `own` 5 lies above 0: **holds**
- X5, all customers: "auto" less BM25, over BM25, lies above -3%: **holds**
- Ta-Feng, all customers: "auto" less `own` 5 does not lie wholly below 0: **holds**
- X5, customers with several orders: "auto" less `own` 5 does not lie wholly below 0: **holds**
- X5, customers with one order: "auto" less `own` 5 does not lie wholly below 0: **holds**
- Ta-Feng, customers with several orders: "auto" less `own` 5 does not lie wholly below 0: **holds**
- Ta-Feng, customers with one order: "auto" less `own` 5 does not lie wholly below 0: **holds**

`"auto"` is **confirmed**.

## Described, in no rule

- X5, all customers: the interval of "auto" less BM25 lies wholly above 0
- Ta-Feng, all customers: the interval of "auto" less BM25 does not lie wholly above 0

What was bought before and what is new, of the right items:

| set | customers | `own` 5: bought before + new | "auto": bought before + new | BM25: bought before + new | bought before, "auto" less `own` 5 | new, "auto" less `own` 5 |
|---|---|---|---|---|---|---|
| X5 | all | 1.9123 + 0.4140 | 2.8852 + 0.1323 | 2.4126 + 0.1659 | +0.9728 (+0.9561 to +0.9902) | -0.2817 (-0.2894 to -0.2741) |
| X5 | several orders | 1.9704 + 0.4073 | 2.9721 + 0.1189 | 2.4823 + 0.1614 | +1.0017 (+0.9841 to +1.0196) | -0.2884 (-0.2961 to -0.2806) |
| X5 | one order | 0.5700 + 0.5683 | 0.8745 + 0.4432 | 0.8015 + 0.2697 | +0.3045 (+0.2553 to +0.3541) | -0.1251 (-0.1527 to -0.0984) |
| Ta-Feng | all | 0.5315 + 0.1307 | 0.7313 + 0.0649 | 0.7832 + 0.0290 | +0.1998 (+0.1892 to +0.2107) | -0.0659 (-0.0699 to -0.0619) |
| Ta-Feng | several orders | 0.6183 + 0.1332 | 0.8477 + 0.0546 | 0.9004 + 0.0183 | +0.2295 (+0.2167 to +0.2430) | -0.0787 (-0.0836 to -0.0739) |
| Ta-Feng | one order | 0.2416 + 0.1225 | 0.3421 + 0.0994 | 0.3910 + 0.0646 | +0.1005 (+0.0843 to +0.1171) | -0.0231 (-0.0283 to -0.0180) |

How many own items "auto" shows, in percent of the requests:

| set | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| X5 | 0.0% | 0.4% | 0.6% | 0.6% | 0.9% | 1.4% | 2.8% | 7.4% | 20.8% | 38.1% | 27.1% |
| Ta-Feng | 0.0% | 2.9% | 3.7% | 4.2% | 4.9% | 6.7% | 11.2% | 20.9% | 31.5% | 12.3% | 1.7% |

## The data

- X5: the period begins on 2019-02-19; BM25's setting is 6, the best on the 28 days before; the file has SHA-256 `866ace4ff511aa3ad548efba204b61c48048f020ba327616fafc2939c1e00362`
- Ta-Feng: the period begins on 2001-02-01; BM25's setting is 6, the best on the 28 days before; the file has SHA-256 `aacd37a048aa6e5b814d7c5301a27ad6fad7a478c6116b6e24eaeb6ac618516a`
