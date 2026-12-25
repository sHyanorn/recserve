# What a build sees of the other setting's lead

`leads.py --seen` at 81b518f5, beside D223's rule and in no part of it. A build shows the customers of its newest orders lists on `BASELINE_ALS` and on 64, 0.01, 40. The lead is how many more right items the second has, here as a part of those that the first has.

## How far the lead moves with a build's luck

The bundles that three seeds of ALS made, half 1. The first standard deviation is that between the builds of the three seeds, which differ in all that a build draws: the numbers from which ALS starts, the order of the requests, the halves, the others and LightGBM's seeds. The second is that between draws of the choice on the vectors of one seed. The third is the standard error that D220 asks for a multiple of, which knows the customers alone. Each is the root of the mean of the squares over the bundles. The luck and the standard error share a part, what a draw changes from customer to customer (D221), so they do not simply add up.

| | bundles | requests that teach, the median | between the builds of three seeds | between draws on one seed's vectors | the standard error over the customers | bundles whose three builds keep the same setting |
|---|---:|---:|---:|---:|---:|---:|
| Video_Games | 7 | 1,609 | 4.42% | 3.63% | 3.82% | 6 of 7 |
| Musical_Instruments | 7 | 1,367 | 5.86% | 4.88% | 6.03% | 6 of 7 |
| Baby_Products | 7 | 2,236 | 2.36% | 2.81% | 3.84% | 7 of 7 |
| Industrial_and_Scientific | 7 | 1,789 | 2.84% | 3.50% | 3.89% | 7 of 7 |
| uci | 8 | 971 | 2.27% | 2.11% | 2.24% | 8 of 8 |
| electronics | 3 | 1,203 | 3.46% | 4.81% | 5.20% | 3 of 3 |
| cosmetics | 1 | 1,487 | 3.01% | 1.49% | 1.82% | 0 of 1 |
| up to 1,000 teach | 5 | 664 | 3.18% | 4.01% | 3.99% | 5 of 5 |
| to 1,500 | 17 | 1,335 | 4.24% | 3.87% | 4.67% | 15 of 17 |
| to 2,000 | 8 | 1,694 | 4.31% | 3.57% | 3.66% | 7 of 8 |
| more than 2,000 | 10 | 2,206 | 2.33% | 2.65% | 3.64% | 10 of 10 |
| all | 40 | 1,445 | 3.74% | 3.56% | 4.16% | 37 of 40 |

The rank correlation of the requests that teach with the first standard deviation of each bundle, which three builds give, is -0.01.

## How often the other setting is the better one, by the lead that a build saw

Both halves and all draws of the choice, a draw counting its part of a bundle. In each cell: how many bundles or shops; in how many of them 64, 0.01, 40 finds more right items in the 28 days after, by the mean over the rankers' draws; and by how much more it finds, a mean over them. Bundles of one data set share customers and orders, and those of half 1 are there with three seeds, so these are shares that were counted and have no interval.

| the lead | the seven data sets | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics | small shops, 1 to 29 teach | small shops, 30 or more |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% or less | 38.3; 38%; +0.8% | 1.3; 100%; +15.0% | 1.3; 100%; +28.4% | 3.3; 100%; +11.8% | 0.7; 100%; +6.3% | 26.7; 19%; -3.0% | 3.8; 47%; +1.4% | 1.2; 100%; +3.8% | 686.7; 32%; -8.2% | 371.3; 54%; +8.1% |
| to 1% | 3.4; 63%; +11.6% |  | 1.0; 67%; +21.7% | 0.3; 100%; +50.0% |  | 0.7; 0%; -5.0% | 0.4; 33%; +0.8% | 1.0; 100%; +4.0% |  | 2.0; 33%; +1.9% |
| 1% to 2% | 8.2; 72%; +6.8% | 1.7; 100%; +11.0% |  | 2.3; 86%; +6.4% | 1.0; 100%; +28.5% | 2.3; 14%; -4.2% | 0.2; 100%; +4.2% | 0.6; 100%; +3.8% |  | 7.3; 73%; +30.4% |
| 2% to 3% | 7.2; 75%; +6.4% | 2.7; 87%; +9.4% | 1.0; 100%; +16.4% | 0.3; 0%; -1.8% | 0.7; 100%; +5.7% | 1.0; 0%; -6.3% | 1.0; 88%; +5.5% | 0.6; 100%; +4.1% |  | 13.7; 71%; +5.5% |
| 3% to 5% | 15.2; 89%; +10.5% | 5.0; 100%; +13.0% | 2.3; 86%; +22.2% | 3.0; 89%; +8.1% | 2.3; 100%; +7.6% | 1.0; 33%; -4.2% | 1.1; 67%; +4.2% | 0.5; 100%; +3.8% | 0.3; 100%; +41.1% | 33.3; 67%; +11.3% |
| more than 5% | 91.6; 86%; +12.4% | 18.3; 91%; +13.3% | 23.3; 90%; +17.7% | 19.7; 80%; +10.5% | 24.3; 79%; +9.7% | 0.3; 100%; +0.2% | 5.5; 95%; +6.3% | 0.1; 100%; +2.4% | 139.0; 39%; -8.6% | 307.3; 64%; +13.4% |
