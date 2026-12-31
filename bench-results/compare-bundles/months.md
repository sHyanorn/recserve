# How far two lists trade places from month to month

Counted on 2026-12-31 for D390 by [months.py](months.py), whose head says how to run it, after a second reader had found it by a program of their own. UCI Online Retail II, a wholesaler, was exported as it stood at the start of 13 months. Each export was split and built with `--cutoff`, and [compare_bundles.py](../../tools/bundle/compare_bundles.py) asked the gateway. [months.json](months.json) has the counts. These orders had been read before, for other questions.

The last table of each part asks what the t interval says where one list finds as much as the other over the year, or 1.2 or 1.5 times as much. Each month keeps the part of its difference that the draw of the customers does not explain. A file has its customers from one month, and there are 40,000 for each month. A word may be right for the weeks of its file and wrong for the year.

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

Each share is of the runs, or pairs or threes of runs, that all say that the bundle beats the other. Without a shared order there are 11 pairs and 9 threes.

| over the year the bundle finds | customers | one run | two exports a month apart | two without a shared order | three | two of months drawn at random | three |
|---|---:|---:|---:|---:|---:|---:|---:|
| as much | 40 | 2.3% | 0.1% | 0.0% | 0.0% | 0.1% | 0.0% |
| as much | 200 | 7.2% | 0.8% | 0.7% | 0.0% | 0.5% | 0.0% |
| as much | 1,000 | 22.9% | 8.6% | 7.5% | 0.0% | 5.2% | 1.2% |
| 1.2 times | 40 | 18.1% | 4.1% | 3.5% | 0.4% | 3.3% | 0.6% |
| 1.2 times | 200 | 59.1% | 42.0% | 36.4% | 15.6% | 35.0% | 20.7% |
| 1.2 times | 1,000 | 89.3% | 80.2% | 77.2% | 66.4% | 79.7% | 71.1% |
| 1.5 times | 40 | 71.1% | 52.9% | 52.5% | 36.7% | 50.6% | 36.0% |
| 1.5 times | 200 | 99.7% | 99.4% | 99.4% | 99.1% | 99.5% | 99.2% |
| 1.5 times | 1,000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |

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

Each share is of the runs, or pairs or threes of runs, that all say that the bundle beats the other. Without a shared order there are 11 pairs and 9 threes.

| over the year the bundle finds | customers | one run | two exports a month apart | two without a shared order | three | two of months drawn at random | three |
|---|---:|---:|---:|---:|---:|---:|---:|
| as much | 40 | 2.6% | 0.1% | 0.1% | 0.0% | 0.1% | 0.0% |
| as much | 200 | 6.0% | 0.5% | 0.1% | 0.0% | 0.4% | 0.0% |
| as much | 1,000 | 20.1% | 6.2% | 0.5% | 0.1% | 4.0% | 0.8% |
| 1.2 times | 40 | 71.4% | 49.7% | 49.5% | 35.4% | 51.0% | 36.4% |
| 1.2 times | 200 | 99.9% | 99.8% | 99.9% | 99.8% | 99.8% | 99.8% |
| 1.2 times | 1,000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1.5 times | 40 | 100.0% | 100.0% | 100.0% | 99.9% | 100.0% | 99.9% |
| 1.5 times | 200 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1.5 times | 1,000 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |

A newest file holds three to eleven weeks here, so two exports one month apart share many of its orders, and with them their word. The pairs and threes without a shared order are few, so beside them stand months drawn at random. This is one shop. How far lists trade places at a retailer is not known.
