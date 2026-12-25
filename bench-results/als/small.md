# ALS's settings in small shops

`als_shops.py smalls` at cd3973a: shops of 50, 100, 200, 400, 800, 1600, 3200, 6400, 12800 customers, drawn from each data set's with all of their orders, as `rankers.py small` draws them, at the bundles that did not choose. Those whose newest tenth teaches the ranker by 500 requests or more are left out: they are as the data sets themselves. The ranker is build.py's, drawn to general weights that the six other data sets teach on the same setting's vectors.

Over all of them, by others' requests, the mean over the data sets of the change against setting 1 with its 95% interval over the shops: setting 8 +3.0% (+1.5% to +4.5%); the build tries 1, 3 +2.4% (+1.4% to +3.5%).

## By the requests that teach

The changes as above. How often the build that tries several kept another setting than 1, and then found fewer right items for others' requests than setting 1, more, certainly fewer and certainly more, of all shops of the class; the rest found as many.

| requests that teach | shops | setting 8 | the build tries 1, 3 | kept another | fewer | more | certainly fewer | certainly more | fewer, by the shop's own requests | more |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| none | 122 | +2.2% | +0.0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |
| 1 to 9 | 300 | -0.1% | -0.6% | 8% | 4% | 2% | 1% | 0% | 1% | 1% |
| 10 to 29 | 151 | +3.0% | -2.6% | 24% | 13% | 8% | 5% | 3% | 7% | 7% |
| 30 to 99 | 176 | +1.9% | +1.3% | 43% | 16% | 23% | 3% | 2% | 19% | 15% |
| 100 to 299 | 123 | +5.6% | +6.7% | 59% | 15% | 39% | 1% | 11% | 18% | 33% |
| 300 to 499 | 77 | +3.3% | +6.0% | 57% | 8% | 44% | 0% | 14% | 4% | 47% |
| all | 949 | +3.0% | +2.4% | 27% | 9% | 15% | 2% | 3% | 8% | 12% |

## By data set

| | shops | right items of 100 requests, setting 1 | setting 8 | the build tries 1, 3 |
|---|---:|---:|---:|---:|
| Video_Games | 142 | 2.08 | +4.7% | +2.4% |
| Musical_Instruments | 144 | 1.36 | +3.1% | +6.1% |
| Baby_Products | 144 | 0.85 | +7.7% | +3.3% |
| Industrial_and_Scientific | 137 | 1.48 | +3.4% | +4.6% |
| uci | 94 | 52.88 | +0.4% | -0.3% |
| electronics | 144 | 3.12 | +0.7% | -1.0% |
| cosmetics | 144 | 20.47 | +1.0% | +1.9% |

## Does the build end?

build.py ends without a bundle if the encoder's user vector in float32 is more than 0.0001 from the one worked out in float64, for one of its 20 cases. The largest difference over all requests of a shop:

| setting | the median shop | the worst | shops above |
|---|---:|---:|---:|
| 1: 64, 0.05, 1 | 2.4e-07 | 4.9e-06 | 0 of 949 |
| 3: 64, 0.01, 40 | 2.4e-07 | 1.1e-06 | 0 of 949 |
| 8: 64, 0.01, 4 | 2.4e-07 | 8.5e-07 | 0 of 949 |
