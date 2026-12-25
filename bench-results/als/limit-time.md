# What the ranker does for more rows

`cap.py time` at 2ef5196: up to 2,000 requests of each data set's first bundle, drawn at random. ONNX Runtime scores the rows of each on one thread, as in the gateway, once up to the 512 of today and once up to 768, the median of five runs in turn. What the gateway does before, to find the candidates and their features, is not in it.

`cap.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8.

| | requests | rows today, the mean | times as many with 768 | time today, the mean | longer with 768 | requests above the limit | rows today | times as many | time today | longer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Video_Games | 2,000 | 339 | 1.00 | 1.51 ms | -1% | 16 | 512 | 1.04 | 2.32 ms | +4% |
| Musical_Instruments | 2,000 | 360 | 1.00 | 2.11 ms | -1% | 93 | 512 | 1.06 | 2.98 ms | +6% |
| Baby_Products | 2,000 | 386 | 1.01 | 1.83 ms | +0% | 278 | 512 | 1.07 | 2.40 ms | +7% |
| Industrial_and_Scientific | 2,000 | 363 | 1.00 | 1.69 ms | -1% | 84 | 512 | 1.06 | 2.33 ms | +6% |
| uci | 690 | 364 | 1.00 | 1.73 ms | -1% | 1 | 512 | 1.03 | 3.21 ms | +5% |
| electronics | 1,564 | 325 | 1.00 | 0.05 ms | -4% | 7 | 512 | 1.03 | 0.07 ms | +3% |
| cosmetics | 2,000 | 440 | 1.02 | 2.17 ms | +1% | 460 | 512 | 1.06 | 2.55 ms | +6% |
