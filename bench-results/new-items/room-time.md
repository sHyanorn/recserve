# What room for the column of likeness costs

`room_time.py` at 61c35e1 with changes: milliseconds, 4 vCPUs with nothing else to do, 3,000 requests of `k` 10 one after another, each of another customer, 3 rounds of the four gateways in turn. All run this commit's program, which has the ways for the clock alone. The ranking step is what lies between the retrieval and the ranked list.

| Shop | Way | Candidates ranked, the median and the 99th | Ranking step, p50 | p99 | Whole request, p50 | p99 | p99 of the step over 0.7.0's | p50 of the request over 0.7.0's | too slow |
|---|---|---|---|---|---|---|---|---|---|
| uci | 0.7.0 | 371 and 495 | 1.14 | 1.74 | 2.27 | 3.24 | +0.00 | +0% | no |
| uci | the column alone | 371 and 495 | 1.30 | 1.98 | 2.48 | 3.74 | +0.24 | +9% | no |
| uci | the free places | 495 and 512 | 1.79 | 2.68 | 3.00 | 4.29 | +0.94 | +33% | yes |
| uci | room for all | 495 and 635 | 1.77 | 2.71 | 2.97 | 4.26 | +0.97 | +31% | yes |
| cosmetics | 0.7.0 | 389 and 512 | 1.14 | 1.98 | 2.40 | 3.60 | +0.00 | +0% | no |
| cosmetics | the column alone | 389 and 512 | 1.37 | 2.38 | 2.70 | 4.19 | +0.40 | +13% | no |
| cosmetics | the free places | 488 and 512 | 1.62 | 2.83 | 2.96 | 4.75 | +0.86 | +23% | yes |
| cosmetics | room for all | 488 and 701 | 1.71 | 3.21 | 3.05 | 4.83 | +1.24 | +27% | yes |
| X5, a fifteenth, 1 | 0.7.0 | 408 and 512 | 1.37 | 2.04 | 2.66 | 3.71 | +0.00 | +0% | no |
| X5, a fifteenth, 1 | the column alone | 408 and 512 | 1.39 | 2.10 | 2.62 | 3.71 | +0.06 | -1% | no |
| X5, a fifteenth, 1 | the free places | 512 and 512 | 1.96 | 2.75 | 3.27 | 4.38 | +0.71 | +23% | yes |
| X5, a fifteenth, 1 | room for all | 568 and 682 | 2.15 | 3.10 | 3.47 | 4.77 | +1.06 | +31% | yes |
