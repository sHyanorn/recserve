# Rankers of small shops

`rankers.py small` at 449b66b: shops of 50, 100, 200, 400, 800, 1600, 3200, 6400, 12800 customers, drawn from each data set's with all of their events, 16 of each size, their bundles as build.py makes them. The ranker of here is that of c349200, which wrote the rule: it learns from the shop alone, from 500 requests on by trees and below by a linear score. A shop on whose newest events nothing teaches gets the retrieval order from it and from today's.

## The rule

Written before the run. Every shop is judged by customers who are not in it, asked at their own times with the bundle and the events of the shop, so that a shop of 50 customers has up to 1,000 requests to tell better from worse.
By the requests that teach the ranker, a class of shops keeps the ranker of here if both hold: over the data sets, the mean change of its right items against the retrieval order's is above 0, and in at most one shop of ten is it certainly worse, the 95% interval of the difference wholly below 0.
In a class that fails, the retrieval order takes its place, or the linear ranker that is drawn to general weights if that finds at least 2% more there, since it costs eleven numbers in the build. The general weights are those of the six other data sets, so no shop is judged on weights that its own data set gave.

## Right items by the requests that teach

Of other customers. The change against the retrieval order is of a data set's shops together, and its mean over the data sets that have at least three shops in the class.

| requests that teach | shops; data sets | today's ranker | the ranker of here | linear, drawn to general weights | best sellers |
|---|---|---:|---:|---:|---:|
| none | 116; 6 | -14.1% | +0.0% | +13.8% | -33.6% |
| 1 to 9 | 302; 7 | +9.5% | +5.2% | +26.0% | -10.4% |
| 10 to 29 | 157; 7 | +39.2% | +48.4% | +64.4% | -8.0% |
| 30 to 99 | 169; 7 | +47.2% | +60.3% | +63.2% | -6.8% |
| 100 to 299 | 131; 7 | +56.3% | +68.4% | +70.1% | +5.4% |
| 300 to 499 | 71; 6 | +67.2% | +81.6% | +82.2% | +4.2% |
| 500 or more | 9; 1 | +87.0% | +89.0% | +81.0% | -20.0% |

## How often it is worse than the retrieval order

The share of the shops where a ranker has fewer right items than the retrieval order, more, and certainly fewer. Judged by other customers, and by the shop's own in the 28 days after the build, as a shop would see it. The rest have as many.

| requests that teach | ranker | shops | fewer | more | certainly fewer | shops with requests of their own | fewer, by their own | more, by their own |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| none | the ranker of here | 116 | 0% | 0% | 0% | 90 | 0% | 0% |
| none | linear, drawn to general weights | 116 | 24% | 46% | 3% | 90 | 6% | 12% |
| none | today's ranker | 116 | 18% | 9% | 4% | 90 | 3% | 2% |
| 1 to 9 | the ranker of here | 302 | 42% | 43% | 7% | 256 | 5% | 26% |
| 1 to 9 | linear, drawn to general weights | 302 | 27% | 53% | 2% | 256 | 5% | 27% |
| 1 to 9 | today's ranker | 302 | 35% | 37% | 4% | 256 | 7% | 20% |
| 10 to 29 | the ranker of here | 157 | 20% | 75% | 3% | 152 | 12% | 57% |
| 10 to 29 | linear, drawn to general weights | 157 | 13% | 83% | 1% | 152 | 12% | 61% |
| 10 to 29 | today's ranker | 157 | 21% | 73% | 3% | 152 | 12% | 57% |
| 30 to 99 | the ranker of here | 169 | 11% | 85% | 0% | 164 | 11% | 69% |
| 30 to 99 | linear, drawn to general weights | 169 | 9% | 85% | 0% | 164 | 10% | 70% |
| 30 to 99 | today's ranker | 169 | 18% | 78% | 1% | 164 | 15% | 63% |
| 100 to 299 | the ranker of here | 131 | 10% | 86% | 1% | 130 | 8% | 78% |
| 100 to 299 | linear, drawn to general weights | 131 | 10% | 87% | 1% | 130 | 8% | 78% |
| 100 to 299 | today's ranker | 131 | 11% | 82% | 2% | 130 | 9% | 78% |
| 300 to 499 | the ranker of here | 71 | 6% | 94% | 0% | 71 | 4% | 90% |
| 300 to 499 | linear, drawn to general weights | 71 | 4% | 94% | 0% | 71 | 4% | 90% |
| 300 to 499 | today's ranker | 71 | 6% | 93% | 0% | 71 | 8% | 85% |
| 500 or more | the ranker of here | 9 | 22% | 56% | 0% | 9 | 0% | 78% |
| 500 or more | linear, drawn to general weights | 9 | 22% | 56% | 0% | 9 | 0% | 67% |
| 500 or more | today's ranker | 9 | 22% | 44% | 11% | 9 | 11% | 67% |

## By data set

The change of the ranker of here, and of the linear one drawn to general weights, against the retrieval order's right items per 100 requests of other customers.

| requests that teach | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| none | 19 shops: 0.81, +0%, +37% | 18 shops: 0.61, +0%, +10% | 17 shops: 0.39, +0%, -7% | 17 shops: 0.76, +0%, +11% |  | 29 shops: 1.22, +0%, +16% | 16 shops: 6.29, +0%, +16% |
| 1 to 9 | 51 shops: 0.90, -23%, +10% | 51 shops: 0.62, -6%, +13% | 55 shops: 0.32, +24%, +34% | 47 shops: 0.67, -21%, +11% | 5 shops: 27.78, +4%, +18% | 46 shops: 1.36, +12%, +20% | 47 shops: 8.63, +46%, +78% |
| 10 to 29 | 17 shops: 1.35, +34%, +40% | 14 shops: 0.78, +55%, +81% | 21 shops: 0.61, +32%, +42% | 23 shops: 0.93, +55%, +87% | 27 shops: 28.61, +20%, +24% | 27 shops: 1.64, +74%, +92% | 28 shops: 15.07, +69%, +83% |
| 30 to 99 | 25 shops: 1.48, +54%, +59% | 29 shops: 1.17, +29%, +33% | 19 shops: 0.90, +47%, +50% | 20 shops: 1.20, +94%, +96% | 27 shops: 42.23, +26%, +26% | 27 shops: 2.26, +100%, +105% | 22 shops: 17.40, +71%, +74% |
| 100 to 299 | 16 shops: 1.93, +71%, +73% | 16 shops: 1.59, +47%, +51% | 22 shops: 1.23, +32%, +33% | 20 shops: 1.54, +91%, +93% | 21 shops: 46.02, +52%, +52% | 12 shops: 2.52, +104%, +106% | 24 shops: 17.21, +82%, +83% |
| 300 to 499 | 15 shops: 2.30, +69%, +70% | 16 shops: 1.49, +104%, +105% | 10 shops: 1.41, +61%, +63% | 9 shops: 1.61, +111%, +110% | 14 shops: 51.68, +55%, +55% |  | 7 shops: 15.59, +90%, +90% |
| 500 or more | 1 shops: 2.86, +0%, +0% |  |  | 8 shops: 2.51, +89%, +81% |  |  |  |

## The general weights

What the linear ranker learns from each data set, a mean over the bundles that chose, and the mean of them, which build.py has as GENERAL.

| | vector_score | cooc_count | popular_score | item_norm | last_item_cosine | log_history_len | window_count | item_age | pair_share | nearest_cosine | sales_3_days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Video_Games | 0.29 | 0.49 | 0.31 | 0.34 | 0.18 | -0.00 | 0.71 | -0.18 | 0.43 | 0.80 | 0.32 |
| Musical_Instruments | 0.76 | 0.56 | -0.28 | 0.53 | 0.30 | -0.00 | 0.59 | -0.14 | 0.24 | 0.66 | 0.16 |
| Baby_Products | 0.71 | 0.52 | -0.21 | 0.39 | 0.52 | -0.00 | 0.71 | 0.02 | 0.16 | 0.33 | 0.23 |
| Industrial_and_Scientific | 1.13 | 0.64 | -0.38 | 0.31 | 0.34 | -0.00 | 0.65 | -0.08 | 0.33 | 0.33 | 0.30 |
| uci | 5.17 | -0.03 | 0.40 | -0.69 | 0.09 | -0.00 | 0.61 | -0.24 | 0.12 | 0.91 | 0.10 |
| electronics | 0.04 | 0.43 | 0.06 | 0.11 | -0.30 | -0.00 | 0.36 | 0.07 | 0.27 | 0.91 | 0.48 |
| cosmetics | 0.18 | 0.03 | 0.51 | 0.12 | 0.42 | 0.00 | 0.16 | -0.48 | 0.40 | 2.04 | 0.53 |
| the mean | 1.18 | 0.38 | 0.06 | 0.16 | 0.22 | -0.00 | 0.54 | -0.15 | 0.28 | 0.86 | 0.30 |
