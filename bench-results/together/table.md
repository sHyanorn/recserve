# What counts of the items bought together find

`together.py table` at 78eec06, from what `alone`, `ease` and `path` computed. Right items of ten per 100 requests, with bundles built every 28 days unless a heading says otherwise. A request at Amazon is an event whose customer had one in the 365 days before, right if its item is among the ten. At a shop it is a customer who buys in 28 days, asked for at their start, right for each item bought in them and never before.

## The source alone, without the ranker

A way of counting | its weights | the partners kept for an item | how a history reads them. The best of each column in bold.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---:|---:|---:|---:|---:|---:|---:|
| requests | 33,303 | 34,685 | 84,796 | 59,775 | 12,846 | 40,472 | 10,837 |
| the stream's pairs, as today | 3.77 | 2.46 | 1.99 | 3.74 | 33.29 | 3.67 | 14.61 |
| the bundle's table, as today | 3.93 | 2.81 | 2.07 | 3.31 | 33.43 | 4.25 | 20.70 |
| best sellers | 2.82 | 2.04 | 2.10 | 2.41 | 52.43 | 5.09 | 29.83 |
| 5 places, count, 50, largest | 3.93 | 2.81 | 2.07 | 3.31 | 33.43 | 4.25 | 20.70 |
| 5 places, count, 50, sum | 4.05 | 3.10 | 2.03 | 3.40 | 41.75 | 4.81 | 31.84 |
| 5 places, count, 50, sum, latest more | 4.57 | **3.41** | **2.43** | 3.88 | 42.43 | 4.68 | 31.76 |
| 5 places, cosine, 0 added, 50, largest | 2.78 | 1.67 | 1.22 | 2.70 | 27.78 | 2.01 | 8.32 |
| 5 places, cosine, 0 added, 50, sum | 2.80 | 1.65 | 0.98 | 2.84 | 44.69 | 2.24 | 11.59 |
| 5 places, cosine, 0 added, 50, sum, latest more | 3.22 | 1.91 | 1.30 | 3.13 | 46.81 | 2.16 | 11.49 |
| 5 places, cosine, 10 added, 50, largest | 3.55 | 2.14 | 1.43 | 3.10 | 28.97 | 2.47 | 11.42 |
| 5 places, cosine, 10 added, 50, sum | 3.80 | 2.17 | 1.14 | 3.24 | 44.88 | 2.91 | 19.58 |
| 5 places, cosine, 10 added, 50, sum, latest more | 3.90 | 2.26 | 1.49 | 3.49 | 47.08 | 2.81 | 19.42 |
| 5 places, cosine, 100 added, 50, largest | 4.31 | 2.95 | 2.06 | 3.57 | 31.64 | 3.42 | 15.83 |
| 5 places, cosine, 100 added, 50, sum | 4.48 | 3.15 | 1.91 | 3.70 | 44.51 | 3.92 | 26.60 |
| 5 places, cosine, 100 added, 50, sum, latest more | 4.83 | 3.22 | 2.22 | 4.05 | 46.21 | 3.81 | 26.45 |
| 5 places, lift, 1 added, 50, largest | 4.32 | 2.87 | 2.05 | 3.52 | 21.68 | 3.48 | 14.25 |
| 5 places, lift, 1 added, 50, sum | 4.39 | 2.95 | 1.83 | 3.52 | 33.50 | 4.02 | 21.12 |
| 5 places, lift, 1 added, 50, sum, latest more | 4.69 | 3.00 | 2.12 | 3.84 | 37.49 | 3.84 | 20.93 |
| 5 places, lift, 10 added, 50, largest | 4.39 | 3.00 | 2.23 | 3.64 | 27.38 | 3.83 | 17.30 |
| 5 places, lift, 10 added, 50, sum | 4.44 | 3.18 | 2.03 | 3.69 | 42.58 | 4.44 | 25.55 |
| 5 places, lift, 10 added, 50, sum, latest more | **4.88** | 3.35 | 2.39 | **4.06** | 45.53 | 4.31 | 25.30 |
| 5 places, BM25 1.2, 0.75, 50, largest | 2.74 | 1.75 | 1.17 | 2.58 | 28.31 | 2.12 | 8.35 |
| 5 places, BM25 1.2, 0.75, 50, sum | 2.73 | 1.70 | 0.97 | 2.67 | 47.00 | 2.23 | 11.38 |
| 5 places, BM25 1.2, 0.75, 50, sum, latest more | 2.98 | 1.91 | 1.27 | 2.96 | 49.79 | 2.20 | 11.32 |
| 5 places, BM25 1.2, 0.2, 50, largest | 3.77 | 2.35 | 1.65 | 3.06 | 32.86 | 3.11 | 12.94 |
| 5 places, BM25 1.2, 0.2, 50, sum | 3.95 | 2.49 | 1.60 | 3.21 | 48.00 | 3.46 | 19.63 |
| 5 places, BM25 1.2, 0.2, 50, sum, latest more | 4.18 | 2.53 | 1.80 | 3.47 | 49.31 | 3.34 | 19.50 |
| 5 places, BM25 100, 0.8, 50, largest | 2.03 | 1.44 | 0.93 | 2.18 | 22.59 | 1.17 | 3.70 |
| 5 places, BM25 100, 0.8, 50, sum | 2.09 | 1.54 | 0.88 | 2.23 | 29.99 | 1.24 | 5.02 |
| 5 places, BM25 100, 0.8, 50, sum, latest more | 2.40 | 1.69 | 1.08 | 2.53 | 34.66 | 1.27 | 5.20 |
| customer, count, 50, largest | 3.85 | 2.73 | 1.99 | 3.15 | 41.86 | 4.58 | 24.91 |
| customer, count, 50, sum | 3.90 | 2.98 | 1.97 | 3.32 | 37.05 | 5.15 | 33.78 |
| customer, count, 50, sum, latest more | 4.32 | 3.21 | 2.25 | 3.68 | 37.48 | 5.10 | 33.94 |
| customer, count, 200, largest | 3.85 | 2.73 | 1.99 | 3.15 | 41.86 | 4.58 | 24.91 |
| customer, count, 200, sum | 3.99 | 3.08 | 2.02 | 3.35 | 39.02 | **5.22** | 34.33 |
| customer, count, 200, sum, latest more | 4.46 | 3.31 | 2.30 | 3.75 | 39.76 | 5.22 | **34.47** |
| customer, cosine, 0 added, 50, largest | 2.76 | 1.53 | 1.06 | 2.59 | 37.45 | 1.65 | 10.31 |
| customer, cosine, 0 added, 50, sum | 2.60 | 1.46 | 0.90 | 2.61 | 48.11 | 1.70 | 12.49 |
| customer, cosine, 0 added, 50, sum, latest more | 2.94 | 1.68 | 1.10 | 2.89 | 50.26 | 1.71 | 12.42 |
| customer, cosine, 0 added, 200, largest | 2.76 | 1.53 | 1.06 | 2.59 | 37.45 | 1.65 | 10.31 |
| customer, cosine, 0 added, 200, sum | 2.69 | 1.51 | 0.84 | 2.66 | 43.83 | 1.80 | 13.87 |
| customer, cosine, 0 added, 200, sum, latest more | 3.02 | 1.68 | 1.13 | 2.97 | 45.88 | 1.78 | 13.64 |
| customer, cosine, 10 added, 50, largest | 3.51 | 1.93 | 1.29 | 3.05 | 38.95 | 2.35 | 13.92 |
| customer, cosine, 10 added, 50, sum | 3.54 | 2.05 | 1.09 | 3.12 | 47.77 | 2.63 | 21.94 |
| customer, cosine, 10 added, 50, sum, latest more | 3.65 | 2.11 | 1.33 | 3.31 | 49.78 | 2.45 | 22.16 |
| customer, cosine, 10 added, 200, largest | 3.51 | 1.93 | 1.29 | 3.05 | 38.95 | 2.35 | 13.93 |
| customer, cosine, 10 added, 200, sum | 3.66 | 2.15 | 1.10 | 3.14 | 43.23 | 2.79 | 22.82 |
| customer, cosine, 10 added, 200, sum, latest more | 3.80 | 2.19 | 1.34 | 3.37 | 45.16 | 2.54 | 22.93 |
| customer, cosine, 100 added, 50, largest | 4.30 | 2.80 | 1.92 | 3.51 | 41.85 | 3.73 | 19.00 |
| customer, cosine, 100 added, 50, sum | 4.28 | 3.13 | 1.83 | 3.61 | 42.78 | 4.35 | 29.81 |
| customer, cosine, 100 added, 50, sum, latest more | 4.64 | 3.17 | 2.07 | 3.87 | 44.02 | 4.13 | 29.70 |
| customer, cosine, 100 added, 200, largest | 4.30 | 2.80 | 1.92 | 3.51 | 41.85 | 3.73 | 18.99 |
| customer, cosine, 100 added, 200, sum | 4.34 | 3.15 | 1.87 | 3.54 | 41.92 | 4.44 | 30.82 |
| customer, cosine, 100 added, 200, sum, latest more | 4.62 | 3.23 | 2.13 | 3.87 | 43.03 | 4.28 | 30.71 |
| customer, lift, 1 added, 50, largest | 4.28 | 2.74 | 1.94 | 3.45 | 31.43 | 3.72 | 17.10 |
| customer, lift, 1 added, 50, sum | 4.17 | 2.91 | 1.83 | 3.43 | 31.36 | 4.34 | 23.32 |
| customer, lift, 1 added, 50, sum, latest more | 4.48 | 2.94 | 2.01 | 3.69 | 36.89 | 4.03 | 23.21 |
| customer, lift, 1 added, 200, largest | 4.28 | 2.74 | 1.94 | 3.45 | 31.43 | 3.72 | 17.09 |
| customer, lift, 1 added, 200, sum | 4.18 | 2.90 | 1.78 | 3.32 | 20.47 | 4.30 | 24.13 |
| customer, lift, 1 added, 200, sum, latest more | 4.46 | 3.06 | 2.04 | 3.64 | 25.20 | 4.16 | 23.94 |
| customer, lift, 10 added, 50, largest | 4.39 | 2.90 | 2.10 | 3.55 | 37.94 | 4.12 | 21.28 |
| customer, lift, 10 added, 50, sum | 4.31 | 3.19 | 2.04 | 3.61 | 45.67 | 4.78 | 29.84 |
| customer, lift, 10 added, 50, sum, latest more | 4.64 | 3.30 | 2.28 | 3.91 | 49.40 | 4.67 | 30.06 |
| customer, lift, 10 added, 200, largest | 4.39 | 2.90 | 2.10 | 3.55 | 37.94 | 4.12 | 21.27 |
| customer, lift, 10 added, 200, sum | 4.35 | 3.21 | 2.01 | 3.52 | 39.37 | 4.84 | 30.68 |
| customer, lift, 10 added, 200, sum, latest more | 4.61 | 3.36 | 2.30 | 3.86 | 42.45 | 4.79 | 30.88 |
| customer, BM25 1.2, 0.75, 50, largest | 2.77 | 1.71 | 1.19 | 2.61 | 36.03 | 2.05 | 10.63 |
| customer, BM25 1.2, 0.75, 50, sum | 2.72 | 1.71 | 0.98 | 2.73 | 52.05 | 2.03 | 12.95 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 2.89 | 1.85 | 1.23 | 2.91 | **56.29** | 2.01 | 13.14 |
| customer, BM25 1.2, 0.75, 200, largest | 2.77 | 1.71 | 1.19 | 2.61 | 36.03 | 2.05 | 10.63 |
| customer, BM25 1.2, 0.75, 200, sum | 2.75 | 1.74 | 0.94 | 2.71 | 51.48 | 2.09 | 13.20 |
| customer, BM25 1.2, 0.75, 200, sum, latest more | 2.98 | 1.93 | 1.25 | 2.96 | 55.50 | 2.07 | 13.27 |
| customer, BM25 1.2, 0.2, 50, largest | 3.76 | 2.33 | 1.65 | 3.12 | 41.16 | 3.41 | 14.55 |
| customer, BM25 1.2, 0.2, 50, sum | 3.91 | 2.54 | 1.61 | 3.23 | 47.26 | 3.80 | 21.06 |
| customer, BM25 1.2, 0.2, 50, sum, latest more | 4.12 | 2.46 | 1.78 | 3.52 | 48.79 | 3.61 | 21.22 |
| customer, BM25 1.2, 0.2, 200, largest | 3.76 | 2.33 | 1.65 | 3.12 | 41.16 | 3.41 | 14.55 |
| customer, BM25 1.2, 0.2, 200, sum | 4.07 | 2.56 | 1.65 | 3.20 | 46.24 | 3.86 | 21.40 |
| customer, BM25 1.2, 0.2, 200, sum, latest more | 4.19 | 2.53 | 1.85 | 3.54 | 47.61 | 3.66 | 21.60 |
| customer, BM25 100, 0.8, 50, largest | 1.98 | 1.37 | 0.93 | 2.07 | 31.22 | 0.91 | 4.99 |
| customer, BM25 100, 0.8, 50, sum | 2.07 | 1.39 | 0.88 | 2.13 | 38.97 | 0.95 | 5.25 |
| customer, BM25 100, 0.8, 50, sum, latest more | 2.26 | 1.52 | 1.02 | 2.35 | 45.58 | 0.98 | 5.17 |
| customer, BM25 100, 0.8, 200, largest | 1.98 | 1.37 | 0.93 | 2.07 | 31.22 | 0.91 | 4.99 |
| customer, BM25 100, 0.8, 200, sum | 2.10 | 1.40 | 0.83 | 2.16 | 39.13 | 0.95 | 5.44 |
| customer, BM25 100, 0.8, 200, sum, latest more | 2.28 | 1.52 | 1.02 | 2.39 | 46.14 | 0.98 | 5.43 |
| order, count, 50, largest | 0.00 | 0.00 | 0.00 | 0.00 | 42.39 | 3.53 | 22.69 |
| order, count, 50, sum | 0.00 | 0.00 | 0.00 | 0.00 | 39.36 | 3.87 | 32.23 |
| order, count, 50, sum, latest more | 0.00 | 0.00 | 0.00 | 0.00 | 40.34 | 3.81 | 32.23 |
| order, cosine, 10 added, 50, largest | 0.00 | 0.00 | 0.00 | 0.00 | 36.66 | 2.18 | 12.88 |
| order, cosine, 10 added, 50, sum | 0.00 | 0.00 | 0.00 | 0.00 | 46.16 | 2.37 | 20.24 |
| order, cosine, 10 added, 50, sum, latest more | 0.00 | 0.00 | 0.00 | 0.00 | 48.51 | 2.32 | 20.27 |
| order, lift, 10 added, 50, largest | 0.00 | 0.00 | 0.00 | 0.00 | 36.09 | 3.09 | 19.28 |
| order, lift, 10 added, 50, sum | 0.00 | 0.00 | 0.00 | 0.00 | 44.75 | 3.41 | 26.93 |
| order, lift, 10 added, 50, sum, latest more | 0.00 | 0.00 | 0.00 | 0.00 | 48.58 | 3.32 | 27.13 |
| order, BM25 1.2, 0.75, 50, largest | 0.00 | 0.00 | 0.00 | 0.00 | 34.69 | 1.86 | 9.84 |
| order, BM25 1.2, 0.75, 50, sum | 0.00 | 0.00 | 0.00 | 0.00 | 49.98 | 1.95 | 12.51 |
| order, BM25 1.2, 0.75, 50, sum, latest more | 0.00 | 0.00 | 0.00 | 0.00 | 53.66 | 1.98 | 12.45 |
| 5 orders, count, 50, largest | 3.93 | 2.81 | 2.07 | 3.31 | 38.28 | 4.14 | 23.70 |
| 5 orders, count, 50, sum | 4.05 | 3.10 | 2.03 | 3.40 | 36.34 | 4.59 | 33.83 |
| 5 orders, count, 50, sum, latest more | 4.57 | **3.41** | **2.43** | 3.88 | 36.82 | 4.53 | 33.75 |
| 5 orders, cosine, 10 added, 50, largest | 3.55 | 2.14 | 1.43 | 3.10 | 35.33 | 2.44 | 11.42 |
| 5 orders, cosine, 10 added, 50, sum | 3.80 | 2.17 | 1.14 | 3.24 | 37.04 | 2.82 | 18.57 |
| 5 orders, cosine, 10 added, 50, sum, latest more | 3.90 | 2.26 | 1.49 | 3.49 | 37.68 | 2.71 | 18.77 |
| 5 orders, lift, 10 added, 50, largest | 4.39 | 3.00 | 2.23 | 3.64 | 35.91 | 3.81 | 20.06 |
| 5 orders, lift, 10 added, 50, sum | 4.44 | 3.18 | 2.03 | 3.69 | 34.30 | 4.32 | 30.17 |
| 5 orders, lift, 10 added, 50, sum, latest more | **4.88** | 3.35 | 2.39 | **4.06** | 35.11 | 4.18 | 30.01 |
| 5 orders, BM25 1.2, 0.75, 50, largest | 2.74 | 1.75 | 1.17 | 2.58 | 33.50 | 2.04 | 8.67 |
| 5 orders, BM25 1.2, 0.75, 50, sum | 2.73 | 1.70 | 0.97 | 2.67 | 39.37 | 2.17 | 11.61 |
| 5 orders, BM25 1.2, 0.75, 50, sum, latest more | 2.98 | 1.91 | 1.27 | 2.96 | 41.13 | 2.14 | 11.32 |
| ALS, seed 1 | 2.27 | 1.87 | 1.33 | 1.73 | 56.11 | 3.18 | 16.93 |
| ALS, seed 2 | 2.27 | 1.84 | 1.32 | 1.70 | 55.91 | 3.19 | 16.91 |
| ALS, seed 3 | 2.29 | 1.84 | 1.33 | 1.73 | 55.91 | 3.32 | 16.95 |

### By customer and item

Items sold by the end of the bundle's oldest file + first sold since.

| Video_Games | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 33,303 | 6,959 | 26,344 | 1,288 |
| the stream's pairs, as today | 2.42 + 1.35 | 2.07 + 0.99 | 2.51 + 1.45 | 1.32 + 1.86 |
| the bundle's table, as today | 2.89 + 1.04 | 2.60 + 0.72 | 2.97 + 1.12 | 1.40 + 1.40 |
| 5 places, count, 50, sum, latest more | 3.25 + 1.31 | 2.60 + 0.72 | 3.43 + 1.47 | 1.94 + 1.86 |
| customer, lift, 10 added, 50, sum, latest more | 3.18 + 1.46 | 2.63 + 0.93 | 3.33 + 1.60 | 1.79 + 1.94 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 1.24 + 1.65 | 1.22 + 0.92 | 1.25 + 1.84 | 0.85 + 2.56 |
| ALS, seed 1 | 2.11 + 0.17 | 2.20 + 0.20 | 2.08 + 0.16 | 1.32 + 0.08 |
| best sellers | 1.10 + 1.72 | 1.28 + 1.84 | 1.05 + 1.69 | 1.09 + 1.63 |

| Musical_Instruments | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 34,685 | 6,580 | 28,105 | 2,254 |
| the stream's pairs, as today | 1.30 + 1.16 | 1.11 + 0.44 | 1.34 + 1.32 | 0.98 + 4.26 |
| the bundle's table, as today | 1.99 + 0.83 | 1.81 + 0.26 | 2.03 + 0.96 | 1.02 + 2.97 |
| 5 places, count, 50, sum, latest more | 2.35 + 1.06 | 1.81 + 0.26 | 2.48 + 1.24 | 1.42 + 3.86 |
| customer, lift, 10 added, 50, sum, latest more | 2.22 + 1.08 | 1.81 + 0.41 | 2.32 + 1.23 | 1.11 + 2.93 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 0.57 + 1.28 | 0.64 + 0.40 | 0.56 + 1.48 | 0.35 + 4.35 |
| ALS, seed 1 | 1.61 + 0.25 | 1.46 + 0.03 | 1.65 + 0.30 | 1.06 + 1.60 |
| best sellers | 0.82 + 1.22 | 0.68 + 0.55 | 0.85 + 1.37 | 1.15 + 4.30 |

| Baby_Products | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 84,796 | 11,380 | 73,416 | 15,524 |
| the stream's pairs, as today | 1.03 + 0.96 | 0.89 + 0.25 | 1.05 + 1.07 | 0.52 + 2.23 |
| the bundle's table, as today | 1.34 + 0.73 | 1.15 + 0.18 | 1.37 + 0.82 | 0.44 + 1.67 |
| 5 places, count, 50, sum, latest more | 1.53 + 0.90 | 1.15 + 0.18 | 1.59 + 1.01 | 0.63 + 2.18 |
| customer, lift, 10 added, 50, sum, latest more | 1.50 + 0.78 | 1.20 + 0.29 | 1.55 + 0.86 | 0.77 + 1.60 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 0.29 + 0.94 | 0.43 + 0.25 | 0.27 + 1.05 | 0.10 + 2.00 |
| ALS, seed 1 | 1.14 + 0.20 | 1.27 + 0.02 | 1.12 + 0.22 | 0.62 + 0.62 |
| best sellers | 0.60 + 1.50 | 0.69 + 0.69 | 0.59 + 1.63 | 0.61 + 2.49 |

| Industrial_and_Scientific | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 59,775 | 9,486 | 50,289 | 5,686 |
| the stream's pairs, as today | 1.62 + 2.12 | 1.24 + 0.71 | 1.69 + 2.38 | 2.20 + 4.36 |
| the bundle's table, as today | 1.73 + 1.58 | 1.63 + 0.50 | 1.74 + 1.79 | 1.55 + 3.32 |
| 5 places, count, 50, sum, latest more | 2.04 + 1.84 | 1.63 + 0.50 | 2.12 + 2.09 | 1.95 + 3.99 |
| customer, lift, 10 added, 50, sum, latest more | 2.05 + 1.86 | 1.68 + 0.60 | 2.12 + 2.10 | 2.11 + 3.57 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 0.70 + 2.21 | 0.67 + 0.65 | 0.71 + 2.50 | 0.83 + 5.12 |
| ALS, seed 1 | 1.28 + 0.46 | 1.12 + 0.06 | 1.31 + 0.53 | 1.67 + 1.46 |
| best sellers | 0.77 + 1.64 | 0.52 + 0.92 | 0.82 + 1.77 | 0.91 + 2.69 |

| uci | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 12,846 | 1,933 | 10,913 | 11,024 |
| the stream's pairs, as today | 31.87 + 1.42 | 49.82 + 0.31 | 28.69 + 1.61 | 31.33 + 1.58 |
| the bundle's table, as today | 30.69 + 2.73 | 49.41 + 0.83 | 27.38 + 3.07 | 29.93 + 3.08 |
| 5 places, count, 50, sum, latest more | 42.36 + 0.06 | 64.51 + 0.05 | 38.44 + 0.06 | 42.09 + 0.05 |
| customer, lift, 10 added, 50, sum, latest more | 44.57 + 4.83 | 65.24 + 2.48 | 40.91 + 5.25 | 45.15 + 5.21 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 51.73 + 4.56 | 74.50 + 2.90 | 47.70 + 4.86 | 51.98 + 4.89 |
| ALS, seed 1 | 53.67 + 2.44 | 81.32 + 1.45 | 48.77 + 2.62 | 53.65 + 2.60 |
| best sellers | 31.32 + 21.11 | 43.25 + 16.66 | 29.20 + 21.90 | 32.38 + 23.18 |

| electronics | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 40,472 | 19,915 | 20,557 | 514 |
| the stream's pairs, as today | 3.64 + 0.02 | 3.30 + 0.02 | 3.98 + 0.02 | 7.78 + 0.00 |
| the bundle's table, as today | 4.23 + 0.03 | 3.79 + 0.03 | 4.65 + 0.03 | 8.56 + 0.00 |
| 5 places, count, 50, sum, latest more | 4.66 + 0.02 | 3.93 + 0.03 | 5.38 + 0.02 | 15.95 + 0.19 |
| customer, lift, 10 added, 50, sum, latest more | 4.64 + 0.03 | 3.80 + 0.03 | 5.44 + 0.04 | 14.59 + 0.19 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 1.95 + 0.05 | 1.82 + 0.03 | 2.08 + 0.08 | 5.45 + 0.19 |
| ALS, seed 1 | 3.18 + 0.00 | 2.83 + 0.00 | 3.52 + 0.00 | 8.75 + 0.00 |
| best sellers | 5.06 + 0.03 | 4.70 + 0.04 | 5.40 + 0.02 | 14.98 + 0.19 |

| cosmetics | all | one order | several orders | more than 20 lines |
|---|---:|---:|---:|---:|
| requests | 10,837 | 6,583 | 4,254 | 2,946 |
| the stream's pairs, as today | 14.44 + 0.17 | 14.23 + 0.12 | 14.76 + 0.24 | 15.04 + 0.10 |
| the bundle's table, as today | 20.50 + 0.19 | 20.78 + 0.14 | 20.08 + 0.28 | 20.91 + 0.20 |
| 5 places, count, 50, sum, latest more | 31.55 + 0.21 | 30.75 + 0.17 | 32.79 + 0.28 | 37.41 + 0.10 |
| customer, lift, 10 added, 50, sum, latest more | 29.83 + 0.23 | 29.32 + 0.18 | 30.63 + 0.31 | 33.81 + 0.14 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 12.90 + 0.24 | 12.87 + 0.21 | 12.95 + 0.28 | 12.86 + 0.20 |
| ALS, seed 1 | 16.93 + 0.00 | 16.66 + 0.00 | 17.35 + 0.00 | 20.10 + 0.00 |
| best sellers | 29.83 + 0.00 | 29.59 + 0.00 | 30.21 + 0.00 | 37.81 + 0.00 |

### EASE, on some of the bundles

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics |
|---|---:|---:|---:|---:|---:|---:|
| bundles | 3 | 3 | 3 | 3 | 3 | 2 |
| requests | 6,965 | 7,547 | 16,845 | 12,049 | 2,371 | 12,533 |
| EASE, lambda 10, sum | 4.05 | 3.15 | 1.67 | 3.37 | 48.71 | 5.07 |
| EASE, lambda 10, sum, latest more | 4.21 | 3.26 | 1.76 | 3.16 | 53.02 | 5.07 |
| EASE, lambda 100, sum | 4.48 | 3.86 | 2.14 | 3.53 | 58.71 | 5.72 |
| EASE, lambda 100, sum, latest more | 4.51 | 3.92 | 2.30 | 3.64 | 64.61 | 5.58 |
| EASE, lambda 500, sum | 4.36 | 3.79 | 2.27 | 3.47 | 62.04 | 5.72 |
| EASE, lambda 500, sum, latest more | 4.62 | 3.98 | 2.45 | 3.83 | 68.49 | 5.78 |
| EASE, lambda 2000, sum | 4.44 | 3.71 | 2.33 | 3.45 | 61.24 | 5.64 |
| EASE, lambda 2000, sum, latest more | 4.52 | 3.96 | 2.40 | 3.88 | 66.17 | 5.70 |
| the stream's pairs, as today | 3.86 | 2.81 | 1.79 | 3.54 | 33.07 | 4.12 |
| the bundle's table, as today | 3.99 | 3.29 | 2.17 | 3.14 | 33.91 | 4.52 |
| 5 places, count, 50, sum, latest more | 4.65 | 3.92 | 2.49 | 3.76 | 45.00 | 4.90 |
| customer, lift, 10 added, 50, sum, latest more | 4.59 | 3.91 | 2.21 | 3.75 | 50.40 | 5.27 |
| customer, BM25 1.2, 0.75, 50, sum, latest more | 2.80 | 2.07 | 1.04 | 2.51 | 59.51 | 2.32 |
| ALS, seed 1 | 2.51 | 2.13 | 1.45 | 1.58 | 62.46 | 2.91 |

## Through the ranker, bundles built every 28 days, every design

What stands in the place of the ranker's co-occurrence source. The change against the first row, with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests, seeds | 33,303, 1 | 34,685, 1 | 84,796, 1 | 59,775, 1 | 12,846, 1 | 40,472, 1 | 10,837, 1 |
| as today | 4.45 | 3.00 | 2.54 | 3.91 | 82.29 | 5.60 | 30.78 |
| no pairs at all | 3.47, -21.9% (-25.2% to -18.8%) | 2.21, -26.6% (-31.2% to -22.1%) | 2.07, -18.5% (-21.3% to -15.7%) | 2.93, -25.2% (-28.5% to -22.0%) | 81.92, -0.4% (-0.9% to -0.0%) | 5.29, -5.5% (-7.7% to -3.3%) | 30.78, +0.0% (-1.5% to +1.5%) |
| the customers' table, BM25 | 4.58, +3.0% (-1.1% to +7.0%) | 3.19, +6.3% (+1.0% to +11.9%) | 2.59, +1.9% (-1.4% to +5.2%) | 4.24, +8.5% (+4.7% to +12.4%) | 81.25, -1.3% (-2.9% to +0.4%) | 5.70, +1.7% (-1.1% to +4.5%) | 28.92, -6.1% (-8.7% to -3.4%) |
| the customers' table, lift | 4.81, +8.2% (+4.4% to +11.8%) | 3.18, +5.9% (+1.1% to +10.8%) | 2.65, +4.3% (+1.3% to +7.4%) | 4.18, +6.8% (+3.5% to +10.2%) | 81.40, -1.1% (-2.6% to +0.5%) | 5.80, +3.5% (+0.7% to +6.4%) | 30.87, +0.3% (-2.5% to +3.1%) |
| the table's counts | 4.93, +10.9% (+7.2% to +14.7%) | 3.23, +7.6% (+3.0% to +12.3%) | 2.71, +6.7% (+4.2% to +9.3%) | 4.28, +9.5% (+6.3% to +12.7%) | 82.26, -0.0% (-0.5% to +0.5%) | 5.66, +1.1% (-1.7% to +3.7%) | 31.75, +3.1% (+1.1% to +5.2%) |
| the stream's counts, by lift | 4.87, +9.5% (+6.1% to +12.9%) | 3.62, +20.6% (+15.5% to +26.1%) | 2.83, +11.3% (+8.7% to +14.1%) | 4.82, +23.3% (+19.4% to +27.6%) | 82.14, -0.2% (-0.7% to +0.3%) | 5.61, +0.2% (-2.3% to +2.6%) | 30.28, -1.6% (-3.5% to +0.2%) |
| the stream's counts, by BM25 | 4.71, +6.0% (+1.8% to +10.2%) | 3.23, +7.6% (+2.6% to +12.8%) | 2.74, +8.0% (+5.0% to +11.0%) | 4.61, +17.8% (+13.8% to +21.9%) | 82.38, +0.1% (-0.4% to +0.7%) | 5.65, +0.9% (-1.5% to +3.4%) | 28.78, -6.5% (-8.5% to -4.5%) |
| the stream's counts, no logarithm | 4.28, -3.8% (-6.5% to -1.1%) | 3.37, +12.2% (+8.2% to +16.4%) | 2.68, +5.6% (+3.4% to +7.8%) | 4.28, +9.5% (+6.6% to +12.6%) | 82.24, -0.1% (-0.5% to +0.3%) | 5.53, -1.3% (-3.3% to +0.8%) | 31.06, +0.9% (-0.2% to +2.0%) |
| the stream's counts | 5.17, +16.2% (+12.4% to +20.1%) | 3.69, +22.7% (+17.5% to +28.2%) | 2.78, +9.4% (+6.8% to +12.0%) | 4.90, +25.3% (+21.5% to +29.2%) | 82.13, -0.2% (-0.6% to +0.2%) | 5.55, -0.8% (-3.3% to +1.7%) | 31.31, +1.7% (+0.5% to +3.0%) |
| the stream's counts, no decay | 5.24, +17.8% (+13.5% to +22.0%) | 3.77, +25.6% (+19.9% to +31.4%) | 2.90, +14.1% (+11.0% to +17.2%) | 4.76, +21.7% (+17.9% to +25.6%) | 82.06, -0.3% (-0.6% to +0.1%) | 5.54, -1.0% (-3.7% to +1.5%) | 31.53, +2.4% (+1.1% to +3.8%) |
| the stream's counts, root decay | 5.28, +18.8% (+14.7% to +22.9%) | 3.81, +26.8% (+21.0% to +32.9%) | 2.88, +13.3% (+10.5% to +16.2%) | 4.89, +25.1% (+21.1% to +29.2%) | 82.03, -0.3% (-0.7% to +0.1%) | 5.56, -0.6% (-3.2% to +1.9%) | 31.49, +2.3% (+1.0% to +3.6%) |
| the stream's counts, whole history | 5.13, +15.4% (+11.5% to +19.4%) | 3.66, +22.0% (+16.5% to +27.9%) | 2.76, +8.6% (+5.8% to +11.5%) | 4.82, +23.4% (+19.4% to +27.5%) | 82.06, -0.3% (-1.1% to +0.5%) | 5.54, -1.1% (-3.7% to +1.4%) | 29.24, -5.0% (-7.2% to -2.9%) |
| the stream's counts, 200 partners | 5.20, +17.0% (+12.9% to +21.2%) | 3.67, +22.3% (+16.9% to +27.9%) | 2.79, +9.9% (+6.6% to +13.3%) | 4.95, +26.4% (+22.2% to +30.8%) | 82.77, +0.6% (-0.2% to +1.4%) | 5.48, -2.2% (-5.0% to +0.5%) | 28.12, -8.7% (-11.1% to -6.2%) |
| the stream's counts, and as today | 5.10, +14.6% (+10.8% to +18.5%) | 3.63, +20.9% (+15.8% to +26.1%) | 2.79, +10.0% (+7.5% to +12.6%) | 4.89, +25.0% (+21.1% to +29.1%) | 82.04, -0.3% (-0.7% to +0.1%) | 5.63, +0.6% (-1.8% to +2.8%) | 31.24, +1.5% (+0.3% to +2.7%) |
| the stream's counts, orders too | 5.17, +16.2% (+12.4% to +20.1%) | 3.69, +22.7% (+17.5% to +28.2%) | 2.78, +9.4% (+6.8% to +12.0%) | 4.90, +25.3% (+21.5% to +29.2%) | 82.24, -0.1% (-0.6% to +0.5%) | 5.65, +1.0% (-1.9% to +3.7%) | 32.57, +5.8% (+3.8% to +7.9%) |

## Through the ranker, bundles built every 28 days

What stands in the place of the ranker's co-occurrence source. The change against the first row, with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests, seeds | 33,303, 3 | 34,685, 3 | 84,796, 3 | 59,775, 3 | 12,846, 3 | 40,472, 3 | 10,837, 3 |
| as today | 4.37 | 3.01 | 2.53 | 3.95 | 82.10 | 5.64 | 30.79 |
| no pairs at all | 3.46, -20.8% (-23.7% to -17.8%) | 2.22, -26.4% (-30.6% to -22.3%) | 2.05, -19.2% (-21.8% to -16.7%) | 2.97, -24.8% (-28.0% to -21.8%) | 81.78, -0.4% (-0.7% to -0.1%) | 5.34, -5.2% (-7.2% to -3.3%) | 30.59, -0.6% (-1.8% to +0.6%) |
| the table's counts | 4.92, +12.6% (+9.0% to +16.1%) | 3.27, +8.6% (+4.6% to +12.6%) | 2.67, +5.4% (+3.3% to +7.7%) | 4.28, +8.6% (+5.7% to +11.5%) | 82.08, -0.0% (-0.3% to +0.3%) | 5.71, +1.4% (-1.2% to +3.9%) | 32.06, +4.1% (+2.4% to +5.8%) |
| the stream's counts | 5.11, +17.0% (+13.3% to +20.6%) | 3.69, +22.4% (+17.8% to +27.3%) | 2.80, +10.4% (+8.1% to +12.7%) | 4.92, +24.6% (+20.9% to +28.5%) | 82.11, +0.0% (-0.2% to +0.3%) | 5.53, -1.8% (-4.1% to +0.5%) | 31.29, +1.6% (+0.7% to +2.6%) |
| the stream's counts, root decay | 5.22, +19.4% (+15.5% to +23.3%) | 3.81, +26.5% (+21.5% to +31.8%) | 2.87, +13.5% (+10.9% to +16.1%) | 4.92, +24.7% (+20.8% to +28.7%) | 82.06, -0.0% (-0.3% to +0.2%) | 5.55, -1.4% (-3.8% to +0.9%) | 31.40, +2.0% (+1.0% to +3.0%) |
| the stream's counts, orders too, root decay | 5.22, +19.4% (+15.5% to +23.3%) | 3.81, +26.5% (+21.5% to +31.8%) | 2.87, +13.5% (+10.9% to +16.1%) | 4.92, +24.7% (+20.8% to +28.7%) | 81.96, -0.2% (-0.6% to +0.3%) | 5.66, +0.4% (-2.2% to +3.0%) | 32.74, +6.4% (+4.5% to +8.2%) |

`the stream's counts, orders too, root decay` against `as today`, by customer and item, with the right items per 100 requests before and after:

| | one order | several orders | more than 20 lines | items sold by the end of the oldest file | items first sold since |
|---|---|---|---|---|---|
| Video_Games | 3.95 to 4.27, +8.3% (+1.2% to +15.6%) | 4.48 to 5.47, +22.0% (+17.5% to +26.4%) | 3.96 to 6.63, +67.3% (+42.4% to +97.7%) | 1.67 to 2.06, +23.5% (+17.3% to +29.9%) | 2.70 to 3.15, +16.8% (+12.0% to +21.8%) |
| Musical_Instruments | 2.41 to 2.59, +7.8% (+1.0% to +15.2%) | 3.16 to 4.10, +29.9% (+24.0% to +36.0%) | 5.37 to 8.12, +51.2% (+31.0% to +69.7%) | 1.88 to 2.06, +9.6% (+5.3% to +13.7%) | 1.13 to 1.75, +54.7% (+43.1% to +67.2%) |
| Baby_Products | 1.90 to 1.92, +1.4% (-3.9% to +6.8%) | 2.63 to 3.02, +14.8% (+12.0% to +17.6%) | 3.05 to 3.70, +21.4% (+14.8% to +27.9%) | 1.38 to 1.48, +7.3% (+4.4% to +10.2%) | 1.15 to 1.40, +20.8% (+16.5% to +25.1%) |
| Industrial_and_Scientific | 2.49 to 2.70, +8.3% (+1.3% to +15.7%) | 4.22 to 5.34, +26.5% (+22.2% to +30.8%) | 6.06 to 8.77, +44.8% (+31.6% to +59.2%) | 1.54 to 1.86, +21.2% (+15.9% to +26.8%) | 2.41 to 3.06, +26.9% (+22.0% to +31.8%) |
| uci | 92.08 to 91.88, -0.2% (-1.3% to +0.8%) | 80.33 to 80.20, -0.2% (-0.6% to +0.3%) | 85.96 to 85.85, -0.1% (-0.6% to +0.3%) | 42.23 to 42.74, +1.2% (+0.6% to +1.9%) | 39.87 to 39.21, -1.6% (-2.3% to -1.0%) |
| electronics | 5.26 to 5.16, -2.1% (-5.6% to +1.7%) | 5.99 to 6.14, +2.5% (-1.2% to +6.2%) | 16.41 to 17.19, +4.7% (-9.7% to +19.7%) | 5.61 to 5.60, -0.2% (-2.8% to +2.3%) | 0.02 to 0.06, +140.0% (+66.5% to +219.3%) |
| cosmetics | 30.74 to 32.65, +6.2% (+3.9% to +8.5%) | 30.86 to 32.89, +6.6% (+3.6% to +9.5%) | 36.63 to 38.82, +6.0% (+2.5% to +9.4%) | 30.53 to 32.39, +6.1% (+4.3% to +7.9%) | 0.25 to 0.36, +41.5% (+17.1% to +69.4%) |

## Through the ranker, the first bundle kept to the end

What stands in the place of the ranker's co-occurrence source. The change against the first row, with its 95% interval over the customers.

| | Video_Games | Musical_Instruments | Baby_Products | Industrial_and_Scientific | uci | electronics | cosmetics |
|---|---|---|---|---|---|---|---|
| requests, seeds | 27,418, 3 | 32,405, 3 | 76,480, 3 | 48,431, 3 | 12,831, 3 | 37,826, 3 | 10,829, 3 |
| as today | 3.64 | 2.25 | 1.63 | 2.29 | 55.35 | 5.43 | 30.95 |
| no pairs at all | 2.87, -21.1% (-24.8% to -17.6%) | 1.92, -14.8% (-18.6% to -11.0%) | 1.44, -11.7% (-14.6% to -8.8%) | 1.92, -16.4% (-19.7% to -13.1%) | 55.43, +0.1% (-0.3% to +0.6%) | 5.18, -4.6% (-6.4% to -2.9%) | 30.84, -0.4% (-1.6% to +0.9%) |
| the table's counts | 4.03, +10.8% (+6.4% to +15.2%) | 2.37, +5.5% (+1.6% to +9.5%) | 1.66, +2.3% (-0.7% to +5.2%) | 2.31, +0.7% (-3.3% to +4.6%) | 55.36, +0.0% (-0.5% to +0.5%) | 5.17, -4.8% (-7.1% to -2.5%) | 31.50, +1.8% (+0.2% to +3.3%) |
| the stream's counts | 4.08, +12.2% (+8.4% to +15.9%) | 2.54, +12.9% (+9.3% to +16.6%) | 1.73, +6.1% (+3.9% to +8.4%) | 2.66, +16.0% (+12.3% to +19.8%) | 55.26, -0.1% (-0.4% to +0.1%) | 5.59, +2.8% (+0.3% to +5.4%) | 31.53, +1.9% (+1.0% to +2.8%) |
| the stream's counts, root decay | 4.11, +13.1% (+9.1% to +17.0%) | 2.55, +13.4% (+9.5% to +17.3%) | 1.76, +8.5% (+6.1% to +10.9%) | 2.70, +17.6% (+13.8% to +21.5%) | 55.28, -0.1% (-0.4% to +0.2%) | 5.58, +2.7% (+0.1% to +5.2%) | 31.58, +2.0% (+1.1% to +3.0%) |
| the stream's counts, orders too, root decay | 4.11, +13.1% (+9.1% to +17.0%) | 2.55, +13.4% (+9.5% to +17.3%) | 1.76, +8.5% (+6.1% to +10.9%) | 2.70, +17.6% (+13.8% to +21.5%) | 55.58, +0.4% (-0.2% to +1.1%) | 5.70, +5.0% (+1.9% to +8.2%) | 32.53, +5.1% (+3.4% to +6.8%) |

`the stream's counts, orders too, root decay` against `as today`, by customer and item, with the right items per 100 requests before and after:

| | one order | several orders | more than 20 lines | items sold by the end of the oldest file | items first sold since |
|---|---|---|---|---|---|
| Video_Games | 3.62 to 3.94, +8.8% (+0.3% to +17.6%) | 3.64 to 4.16, +14.1% (+9.6% to +18.7%) | 2.24 to 3.59, +60.0% (+29.9% to +97.6%) | 2.56 to 2.74, +7.0% (+2.5% to +11.6%) | 1.08 to 1.38, +27.4% (+19.5% to +35.7%) |
| Musical_Instruments | 2.33 to 2.42, +3.6% (-1.7% to +9.1%) | 2.23 to 2.58, +15.7% (+11.0% to +20.4%) | 1.61 to 2.56, +58.7% (+29.0% to +89.9%) | 2.03 to 2.15, +5.7% (+2.5% to +8.9%) | 0.21 to 0.40, +87.0% (+59.4% to +116.0%) |
| Baby_Products | 2.03 to 2.02, -0.5% (-4.6% to +3.6%) | 1.57 to 1.73, +10.2% (+7.4% to +13.1%) | 0.71 to 1.01, +41.3% (+27.9% to +55.4%) | 1.51 to 1.59, +4.8% (+2.6% to +7.1%) | 0.11 to 0.18, +58.1% (+41.3% to +76.0%) |
| Industrial_and_Scientific | 2.26 to 2.25, -0.2% (-7.6% to +7.2%) | 2.30 to 2.78, +20.8% (+16.4% to +25.1%) | 1.95 to 2.76, +41.0% (+26.0% to +57.6%) | 1.84 to 2.03, +10.2% (+6.6% to +14.0%) | 0.45 to 0.67, +47.9% (+36.8% to +59.4%) |
| uci | 82.80 to 83.28, +0.6% (-0.6% to +1.7%) | 50.51 to 50.70, +0.4% (-0.4% to +1.2%) | 55.64 to 55.82, +0.3% (-0.4% to +1.0%) | 54.83 to 55.09, +0.5% (-0.2% to +1.1%) | 0.52 to 0.49, -5.0% (-21.5% to +11.3%) |
| electronics | 5.05 to 5.17, +2.3% (-2.1% to +7.0%) | 5.77 to 6.18, +7.0% (+2.8% to +11.2%) | 16.18 to 14.87, -8.1% (-22.6% to +6.5%) | 5.20 to 5.49, +5.6% (+2.5% to +8.9%) | 0.24 to 0.21, -10.0% (-24.1% to +4.4%) |
| cosmetics | 31.00 to 32.70, +5.5% (+3.3% to +7.8%) | 30.87 to 32.26, +4.5% (+1.6% to +7.4%) | 37.25 to 38.50, +3.4% (+0.1% to +6.6%) | 30.95 to 32.52, +5.1% (+3.4% to +6.8%) |  |

## How wide the intervals of D153 will be

The half-width of the change over the four Amazon categories together, and that times the root of 256.2 / 429.6, the events of their test files and of D153's two in thousands. Passes: how often a change that is worth nothing, or a gain of 5%, passes that part of the rule, if the estimate is normal with that width.

| bundles | requests | change | half-width | expected | the rule | worth nothing passes | a gain of 5% passes |
|---|---:|---:|---:|---:|---|---:|---:|
| built every 28 days | 212,559 | +20.4% | 1.9% | 1.5% | lower end above 0% | 2% | 100% |
| the first one kept | 184,734 | +13.0% | 1.8% | 1.4% | lower end above -5% | 100% | 100% |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
