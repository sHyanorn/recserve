# How far two lists trade places from month to month

Counted on 2026-12-31 for D390 by [months.py](months.py), whose head says how to run it, after a second reader had found it by a program of their own. UCI Online Retail II, a wholesaler, was exported as it stood at the start of 13 months. Each export was split and built with `--cutoff`, and [compare_bundles.py](../../tools/bundle/compare_bundles.py) asked the gateway. [months.json](months.json) has the counts. These orders had been read before, for other questions.

The last tables ask what the t interval says where both lists are equally good over the year. Each month keeps the part of its difference that the draw of the customers does not explain, and the 13 parts have a mean of 0. A file has its customers from one month, and there are 40,000 for each month. Each word may be right for the weeks of its file. It is wrong for the year.

## New items, against the best sellers

Over the 13 exports the bundle finds 0.204 right items a customer more. The standard deviation of the 13 differences is 0.072, and the draw of the customers gives 0.025. Beyond it are 0.068.

| export up to | its newest file from | customers | difference, 95% interval |
|---|---|---:|---:|
| 2010-12-01 | 2010-11-11 | 1,202 | +0.193 (+0.138 to +0.248) |
| 2011-01-01 | 2010-11-23 | 1,237 | +0.224 (+0.168 to +0.280) |
| 2011-02-01 | 2010-12-02 | 1,218 | +0.272 (+0.213 to +0.331) |
| 2011-03-01 | 2010-12-16 | 1,317 | +0.132 (+0.079 to +0.186) |
| 2011-04-01 | 2011-01-30 | 1,464 | +0.122 (+0.071 to +0.173) |
| 2011-05-01 | 2011-02-28 | 1,541 | +0.101 (+0.052 to +0.150) |
| 2011-06-01 | 2011-03-30 | 1,588 | +0.111 (+0.060 to +0.163) |
| 2011-07-01 | 2011-04-28 | 1,641 | +0.201 (+0.160 to +0.243) |
| 2011-08-01 | 2011-05-24 | 1,665 | +0.322 (+0.275 to +0.369) |
| 2011-09-01 | 2011-06-21 | 1,628 | +0.263 (+0.219 to +0.306) |
| 2011-10-01 | 2011-08-02 | 1,743 | +0.290 (+0.244 to +0.335) |
| 2011-11-01 | 2011-09-16 | 1,831 | +0.239 (+0.194 to +0.283) |
| 2011-12-01 | 2011-10-24 | 1,890 | +0.183 (+0.134 to +0.231) |

| customers | one export | two months that follow say the same | three | two exports whose newest files share no order | three |
|---:|---:|---:|---:|---:|---:|
| 40 | 6.7% | 0.3% | 0.0% | 0.2% | 0.0% |
| 200 | 15.3% | 2.2% | 0.3% | 1.2% | 0.0% |
| 1,000 | 46.4% | 22.4% | 11.2% | 11.6% | 0.0% |

Pairs without a shared order: 11, and threes: 9.

## All items, `"own":"auto"` against the simple list

Over the 13 exports the bundle finds 0.158 more. The standard deviation is 0.082, the draw of the customers gives 0.033, and beyond it are 0.075.

| export up to | its newest file from | customers | difference, 95% interval |
|---|---|---:|---:|
| 2010-12-01 | 2010-11-11 | 1,202 | +0.260 (+0.197 to +0.322) |
| 2011-01-01 | 2010-11-23 | 1,237 | +0.267 (+0.196 to +0.338) |
| 2011-02-01 | 2010-12-02 | 1,218 | +0.092 (+0.015 to +0.169) |
| 2011-03-01 | 2010-12-16 | 1,317 | +0.039 (-0.026 to +0.104) |
| 2011-04-01 | 2011-01-30 | 1,464 | +0.091 (+0.032 to +0.149) |
| 2011-05-01 | 2011-02-28 | 1,541 | +0.109 (+0.050 to +0.168) |
| 2011-06-01 | 2011-03-30 | 1,588 | +0.087 (+0.024 to +0.150) |
| 2011-07-01 | 2011-04-28 | 1,641 | +0.127 (+0.066 to +0.188) |
| 2011-08-01 | 2011-05-24 | 1,665 | +0.215 (+0.149 to +0.281) |
| 2011-09-01 | 2011-06-21 | 1,628 | +0.270 (+0.197 to +0.342) |
| 2011-10-01 | 2011-08-02 | 1,743 | +0.200 (+0.132 to +0.268) |
| 2011-11-01 | 2011-09-16 | 1,831 | +0.080 (+0.019 to +0.141) |
| 2011-12-01 | 2011-10-24 | 1,890 | +0.214 (+0.152 to +0.277) |

| customers | one export | two months that follow say the same | three | two exports whose newest files share no order | three |
|---:|---:|---:|---:|---:|---:|
| 40 | 6.1% | 0.2% | 0.0% | 0.2% | 0.0% |
| 200 | 12.4% | 1.1% | 0.1% | 0.5% | 0.0% |
| 1,000 | 39.9% | 12.5% | 2.0% | 4.1% | 0.1% |

Pairs without a shared order: 11, and threes: 9.

A newest file holds three to eleven weeks here, so two exports one month apart share many of its orders, and with them their word. This is one shop. How far lists trade places at a retailer is not known.
