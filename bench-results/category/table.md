# How the ten items of a category's page are best found

[`main.go`](main.go) in this directory, on one machine with 4 vCPUs (Intel Xeon at 2.10 GHz) and nothing else to do, on 2026-12-26. No product code is changed for it: it chooses the candidates of a category itself and ranks them with the bundle's ranker, as `recommend.Pipeline` does.

- **Data:** Video_Games and Musical_Instruments of Amazon Reviews 2023 with their metadata (`make data META=1`), both read before. An item is in the last category of its path and in all above it.
- **Bundles:** `build.py --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365 --cutoff` at the first event of the test file, 1658003248622 and 1658003232256. Every request is asked at that moment. The purchases of the 28 days after it are used in the third table alone.
- **What it says:**
  1. Today's way leaves a small category all but empty. With the filter in each source, a category of up to 200 items is ranked as a whole, and a request takes less time than the one for 100 items.
  2. From 800 items on the filter gives another ten than a ranking of every item, and no worse one. In Video_Games it holds more of what customers bought, 17.2% against 11.2%. In Musical_Instruments both hold 19.0%. That fits with how the ranker learned: on what the sources name, at most 512 of the shop's items for a request.
  3. More of the nearest, up to 512 candidates, finds nothing more for certain and takes longer.

## Video_Games: 25612 items, 482 categories, vectors of 64, bundle e1471b553b37

Of the ten that come first when every item of the category is ranked, how many a way gives, then a request's p50 and p99 in ms, one after another:

| items of the category | categories | requests | 100 asked for, others thrown away | each source with the filter | the same, filled to 512 | every item ranked |
|---|---:|---:|---|---|---|---|
| 8 to 12 | 20 | 1000 | **0.17**, 0.96 and 1.53 | **10.00**, 0.07 and 0.19 | **10.00**, 0.06 and 0.16 | **10.00**, 0.09 and 0.18 |
| 80 to 125 | 20 | 1000 | **0.43**, 0.98 and 1.57 | **10.00**, 0.22 and 0.41 | **10.00**, 0.20 and 0.38 | **10.00**, 0.21 and 0.37 |
| 800 to 1250 | 10 | 500 | **1.01**, 1.02 and 1.59 | **2.03**, 0.52 and 0.87 | **3.22**, 0.94 and 1.52 | **10.00**, 1.36 and 2.32 |
| 3000 or more | 5 | 250 | **3.45**, 1.10 and 1.67 | **4.09**, 0.96 and 1.88 | **4.13**, 1.46 and 2.43 | **10.00**, 8.39 and 35.86 |

A customer without a history, who gets the best sellers of the category in plain order. With 100 asked for and the others thrown away:

| items of the category | categories | of the ten | categories with an empty page |
|---|---:|---:|---:|
| 8 to 12 | 49 | 0.14 | 44 |
| 80 to 125 | 27 | 0.33 | 19 |
| 800 to 1250 | 10 | 2.30 | 2 |
| 3000 or more | 5 | 7.60 | 0 |

Of the items new to them that customers with a history bought in the 28 days after, on the page of the item's category, how many are in the ten, in percent, 1000 drawn for a size. In brackets how many a way has that each source with the filter lacks, and the other way round:

| items of the category | bought | 100 asked for, others thrown away | each source with the filter | the same, filled to 512 | every item ranked | best sellers of the category |
|---|---:|---:|---:|---:|---:|---:|
| 8 to 12 | 61 | **34.4** (0, 39) | **98.4** | **98.4** (0, 0) | **98.4** (0, 0) | **93.4** (1, 4) |
| 80 to 125 | 183 | **8.2** (2, 44) | **31.1** | **31.1** (0, 0) | **31.1** (0, 0) | **33.9** (31, 26) |
| 800 to 1250 | 466 | **10.3** (5, 37) | **17.2** | **16.5** (6, 9) | **11.2** (18, 46) | **12.2** (16, 39) |
| 3000 or more | 2783 | **4.5** (2, 3) | **4.6** | **4.6** (0, 0) | **4.5** (5, 6) | **2.7** (13, 32) |

The 200 nearest of a category alone, its items drawn from 1000000 with random vectors of 64, on one core:

| items of the category | p50 ms | p99 ms |
|---:|---:|---:|
| 1000 | 0.07 | 0.28 |
| 10000 | 0.42 | 1.21 |
| 100000 | 2.89 | 9.28 |

## Musical_Instruments: 24587 items, 633 categories, vectors of 64, bundle bd0f2217db3f

Of the ten that come first when every item of the category is ranked, how many a way gives, then a request's p50 and p99 in ms, one after another:

| items of the category | categories | requests | 100 asked for, others thrown away | each source with the filter | the same, filled to 512 | every item ranked |
|---|---:|---:|---|---|---|---|
| 8 to 12 | 20 | 1000 | **0.04**, 0.99 and 1.63 | **10.00**, 0.08 and 0.23 | **10.00**, 0.07 and 0.20 | **10.00**, 0.10 and 0.22 |
| 80 to 125 | 20 | 1000 | **0.51**, 1.00 and 1.69 | **10.00**, 0.24 and 0.46 | **10.00**, 0.22 and 0.41 | **10.00**, 0.23 and 0.40 |
| 800 to 1250 | 6 | 300 | **5.32**, 1.13 and 2.03 | **9.35**, 0.64 and 1.13 | **9.75**, 1.08 and 1.86 | **10.00**, 1.77 and 2.99 |
| 3000 or more | 3 | 150 | **9.19**, 1.28 and 2.21 | **9.61**, 1.36 and 2.69 | **9.70**, 1.84 and 3.21 | **10.00**, 16.67 and 38.95 |

A customer without a history, who gets the best sellers of the category in plain order. With 100 asked for and the others thrown away:

| items of the category | categories | of the ten | categories with an empty page |
|---|---:|---:|---:|
| 8 to 12 | 51 | 0.00 | 51 |
| 80 to 125 | 45 | 0.31 | 37 |
| 800 to 1250 | 6 | 4.17 | 2 |
| 3000 or more | 3 | 10.00 | 0 |

Of the items new to them that customers with a history bought in the 28 days after, on the page of the item's category, how many are in the ten, in percent, 1000 drawn for a size. In brackets how many a way has that each source with the filter lacks, and the other way round:

| items of the category | bought | 100 asked for, others thrown away | each source with the filter | the same, filled to 512 | every item ranked | best sellers of the category |
|---|---:|---:|---:|---:|---:|---:|
| 8 to 12 | 21 | **0.0** (0, 21) | **100.0** | **100.0** (0, 0) | **100.0** (0, 0) | **85.7** (0, 3) |
| 80 to 125 | 380 | **6.6** (0, 104) | **33.9** | **33.9** (0, 0) | **33.9** (0, 0) | **32.6** (45, 50) |
| 800 to 1250 | 704 | **15.6** (0, 24) | **19.0** | **19.3** (2, 0) | **19.0** (2, 2) | **15.9** (27, 49) |
| 3000 or more | 4585 | **3.6** (0, 0) | **3.6** | **3.7** (1, 0) | **3.7** (1, 0) | **2.1** (4, 19) |

The 200 nearest of a category alone, its items drawn from 1000000 with random vectors of 64, on one core:

| items of the category | p50 ms | p99 ms |
|---:|---:|---:|
| 1000 | 0.07 | 0.26 |
| 10000 | 0.42 | 1.12 |
| 100000 | 2.96 | 9.36 |
