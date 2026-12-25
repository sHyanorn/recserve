# What the limit of candidates leaves out

`cap.py count` at aa1433b: the requests of all bundles built every 28 days, seed 1 of ALS, `BASELINE_ALS`. A request whose sources name more than 512 candidates keeps those with the highest retrieval score.

`cap.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8.

| | requests | candidates, the median and the most | requests above the limit | candidates left out | of these bought | of those kept bought | of all bought candidates left out | that pairs and best sellers first would keep |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Video_Games | 33,303 | 355, 639 | 7.5% | 87,506 | 46 (0.053%) | 0.083% | 0.4% | 46 |
| Musical_Instruments | 34,685 | 360, 629 | 5.7% | 64,461 | 40 (0.062%) | 0.067% | 0.5% | 40 |
| Baby_Products | 84,796 | 431, 703 | 31.9% | 1,702,839 | 905 (0.053%) | 0.055% | 4.3% | 905 |
| Industrial_and_Scientific | 59,775 | 389, 684 | 17.3% | 514,380 | 281 (0.055%) | 0.067% | 1.7% | 281 |
| uci | 12,846 | 363, 562 | 0.3% | 670 | 9 (1.343%) | 1.714% | 0.0% | 9 |
| electronics | 40,472 | 319, 628 | 3.1% | 39,497 | 79 (0.200%) | 0.137% | 0.4% | 79 |
| cosmetics | 10,837 | 454, 642 | 22.6% | 78,585 | 752 (0.957%) | 0.586% | 2.6% | 752 |

On 5 of the seven 5% of the requests or more are above the limit, so the two ways are measured.
