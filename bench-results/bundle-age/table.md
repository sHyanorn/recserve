# What a bundle's age costs, and what was tried

`bundle_age.py table` at b23d949, from the replays of `make`. Right items per 100 requests: those with a vector in ALS's model of the oldest file + those without one, so first sold after it. A request at Amazon is an event whose customer had one in the 365 days before, right if its item is among the ten. At a shop it is a customer who buys in 28 days, asked for at their start, right for each item bought in them and never before. A mean over ALS's seeds.

## Video_Games, 3 seeds

The oldest file ends 221 days before the build at the median of 15 bundles, 164 to 278.

| | built anew | kept, day 0 to 28 | 28 to 84 | 84 to 168 | 168 on |
|---|---:|---:|---:|---:|---:|
| requests | 33,304 | 2,359 | 4,845 | 9,143 | 11,071 |
| wanted items that nobody had bought before the build | 17% | 11% | 26% | 48% | 44% |
| before D140 | 1.48 + 2.31 | 2.15 + 1.61 | 2.29 + 1.49 | 2.03 + 0.75 | 2.26 + 0.79 |
| length 1 alone | 1.44 + 2.31 | 2.09 + 1.64 | 2.20 + 1.60 | 2.06 + 0.78 | 2.25 + 0.82 |
| no rerank alone | 1.76 + 2.19 | 2.30 + 1.55 | 2.80 + 1.40 | 2.71 + 0.57 | 2.56 + 0.60 |
| both, D140 | 1.74 + 2.21 | 2.33 + 1.61 | 2.69 + 1.41 | 2.68 + 0.59 | 2.54 + 0.65 |
| no rerank, own weights | 1.98 + 2.21 | 2.59 + 1.68 | 3.15 + 1.51 | 2.85 + 0.56 | 2.67 + 0.54 |
| D140, own weights | 1.95 + 2.17 | 2.61 + 1.71 | 3.04 + 1.51 | 2.82 + 0.54 | 2.67 + 0.54 |
| D140, vectors of 90% | 1.90 + 2.19 | 2.67 + 1.68 | 2.82 + 1.54 | 2.73 + 0.69 | 2.57 + 0.65 |
| D140, vectors of 90%, own weights | 2.04 + 2.17 | 2.81 + 1.61 | 3.08 + 1.43 | 2.81 + 0.66 | 2.60 + 0.57 |
| no rerank, vectors of 100% | 1.74 + 2.67 | 2.35 + 2.09 | 2.70 + 1.89 | 2.79 + 0.78 | 2.54 + 0.73 |
| D140, vectors of 100% | 1.69 + 2.70 | 2.19 + 2.22 | 2.59 + 1.92 | 2.71 + 0.78 | 2.50 + 0.72 |

## Musical_Instruments, 3 seeds

The oldest file ends 243 days before the build at the median of 15 bundles, 202 to 294.

| | built anew | kept, day 0 to 28 | 28 to 84 | 84 to 168 | 168 on |
|---|---:|---:|---:|---:|---:|
| requests | 34,685 | 2,951 | 6,131 | 10,174 | 13,149 |
| wanted items that nobody had bought before the build | 10% | 7% | 16% | 28% | 25% |
| before D140 | 1.79 + 0.88 | 2.19 + 0.56 | 1.81 + 0.10 | 1.79 + 0.07 | 2.04 + 0.07 |
| length 1 alone | 1.76 + 0.89 | 2.18 + 0.60 | 1.82 + 0.10 | 1.75 + 0.08 | 2.05 + 0.06 |
| no rerank alone | 1.93 + 0.61 | 2.30 + 0.24 | 1.90 + 0.07 | 1.80 + 0.04 | 2.08 + 0.04 |
| both, D140 | 1.94 + 0.67 | 2.26 + 0.32 | 1.90 + 0.08 | 1.81 + 0.04 | 2.14 + 0.04 |
| no rerank, own weights | 1.88 + 0.96 | 2.32 + 0.94 | 1.88 + 0.23 | 1.79 + 0.16 | 2.07 + 0.08 |
| D140, own weights | 1.91 + 0.93 | 2.27 + 0.89 | 1.88 + 0.19 | 1.79 + 0.15 | 2.10 + 0.06 |
| D140, vectors of 90% | 2.04 + 0.65 | 2.43 + 0.27 | 1.98 + 0.06 | 1.79 + 0.03 | 2.14 + 0.06 |
| D140, vectors of 90%, own weights | 1.99 + 0.88 | 2.37 + 0.89 | 1.94 + 0.17 | 1.80 + 0.13 | 2.13 + 0.06 |
| no rerank, vectors of 100% | 1.93 + 1.10 | 2.27 + 1.22 | 1.86 + 0.21 | 1.87 + 0.12 | 2.07 + 0.10 |
| D140, vectors of 100% | 1.90 + 1.13 | 2.33 + 1.10 | 2.01 + 0.20 | 1.87 + 0.10 | 2.12 + 0.09 |

## uci, 3 seeds

The oldest file ends 84 days before the build at the median of 16 bundles, 42 to 142.

| | built anew | kept, day 0 to 28 | 28 to 84 | 84 to 168 | 168 on | one order, anew | one order, kept from day 28 | several orders, anew | several orders, kept from day 28 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| requests | 12,846 | 12,846 | 23,617 | 28,544 | 43,701 | 1,697 | 10,149 | 11,149 | 85,713 |
| wanted items that nobody had bought before the build | 5% | 5% | 16% | 27% | 40% | 3% | 19% | 6% | 32% |
| before D140 | 22.28 + 45.19 | 22.28 + 45.19 | 24.24 + 32.95 | 31.51 + 12.94 | 30.82 + 5.84 | 28.58 + 35.06 | 41.41 + 17.59 | 21.33 + 46.73 | 27.98 + 14.28 |
| length 1 alone | 25.74 + 43.12 | 25.74 + 43.12 | 27.92 + 30.67 | 34.55 + 11.91 | 33.15 + 4.73 | 41.07 + 31.27 | 52.29 + 13.88 | 23.40 + 44.92 | 29.91 + 13.19 |
| no rerank alone | 31.63 + 39.05 | 31.63 + 39.05 | 36.25 + 24.73 | 42.79 + 7.96 | 39.73 + 1.58 | 39.32 + 31.82 | 58.14 + 11.27 | 30.46 + 40.16 | 37.62 + 8.93 |
| both, D140 | 38.83 + 33.97 | 38.83 + 33.97 | 43.17 + 19.57 | 47.05 + 5.26 | 42.06 + 0.81 | 64.84 + 22.16 | 73.74 + 5.16 | 34.87 + 35.77 | 40.28 + 6.95 |
| no rerank, own weights | 39.39 + 27.27 | 39.39 + 27.27 | 43.73 + 14.14 | 45.69 + 4.30 | 40.52 + 0.68 | 60.91 + 12.83 | 67.34 + 2.99 | 36.12 + 29.47 | 39.95 + 5.32 |
| D140, own weights | 44.86 + 24.47 | 44.86 + 24.47 | 47.92 + 12.02 | 48.38 + 3.35 | 42.24 + 0.60 | 80.00 + 7.78 | 76.89 + 1.99 | 39.51 + 27.01 | 41.75 + 4.50 |
| D140, vectors of 90% | 41.43 + 33.78 | 41.43 + 33.78 | 43.87 + 20.22 | 47.62 + 5.52 | 42.56 + 1.06 | 67.35 + 21.43 | 74.62 + 5.47 | 37.49 + 35.66 | 40.81 + 7.31 |
| D140, vectors of 90%, own weights | 43.88 + 28.61 | 43.88 + 28.61 | 46.61 + 14.98 | 48.39 + 4.10 | 42.76 + 0.88 | 75.19 + 14.10 | 76.41 + 3.30 | 39.12 + 30.81 | 41.71 + 5.55 |
| no rerank, vectors of 100% | 35.30 + 43.54 | 35.30 + 43.54 | 37.42 + 27.94 | 43.49 + 8.81 | 40.21 + 2.42 | 43.59 + 34.35 | 59.48 + 11.84 | 34.04 + 44.94 | 38.25 + 10.46 |
| D140, vectors of 100% | 42.23 + 39.87 | 42.23 + 39.87 | 43.54 + 24.17 | 47.33 + 6.75 | 42.70 + 1.70 | 67.71 + 25.08 | 74.51 + 6.82 | 38.35 + 42.12 | 40.71 + 8.97 |

## electronics, 3 seeds

The oldest file ends 18 days before the build at the median of 6 bundles, 14 to 27.

| | built anew | kept, day 0 to 28 | 28 to 84 | 84 to 168 | one order, anew | one order, kept from day 28 | several orders, anew | several orders, kept from day 28 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| requests | 40,472 | 40,472 | 71,441 | 55,276 | 19,915 | 58,119 | 20,557 | 68,598 |
| wanted items that nobody had bought before the build | 7% | 7% | 13% | 22% | 6% | 16% | 7% | 18% |
| before D140 | 5.47 + 0.02 | 5.47 + 0.02 | 5.35 + 0.11 | 5.28 + 0.24 | 5.21 + 0.01 | 4.95 + 0.19 | 5.72 + 0.03 | 5.64 + 0.15 |
| length 1 alone | 5.46 + 0.02 | 5.46 + 0.02 | 5.26 + 0.13 | 5.33 + 0.23 | 5.17 + 0.01 | 4.90 + 0.20 | 5.73 + 0.03 | 5.62 + 0.16 |
| no rerank alone | 5.68 + 0.01 | 5.68 + 0.01 | 5.69 + 0.07 | 5.73 + 0.12 | 5.38 + 0.01 | 5.38 + 0.12 | 5.98 + 0.01 | 5.98 + 0.07 |
| both, D140 | 5.67 + 0.01 | 5.67 + 0.01 | 5.59 + 0.08 | 5.75 + 0.12 | 5.37 + 0.01 | 5.30 + 0.12 | 5.96 + 0.02 | 5.96 + 0.08 |
| no rerank, own weights | 5.68 + 0.01 | 5.68 + 0.01 | 5.68 + 0.05 | 5.39 + 0.16 | 5.38 + 0.01 | 5.28 + 0.10 | 5.97 + 0.01 | 5.78 + 0.10 |
| D140, own weights | 5.67 + 0.01 | 5.67 + 0.01 | 5.60 + 0.04 | 5.43 + 0.15 | 5.36 + 0.01 | 5.22 + 0.08 | 5.97 + 0.01 | 5.79 + 0.10 |
| D140, vectors of 90% | 5.62 + 0.02 | 5.62 + 0.02 | 5.54 + 0.07 | 5.79 + 0.12 | 5.32 + 0.01 | 5.28 + 0.11 | 5.92 + 0.04 | 5.96 + 0.08 |
| D140, vectors of 90%, own weights | 5.61 + 0.02 | 5.61 + 0.02 | 5.57 + 0.04 | 5.68 + 0.09 | 5.32 + 0.01 | 5.27 + 0.05 | 5.90 + 0.04 | 5.91 + 0.06 |
| no rerank, vectors of 100% | 5.64 + 0.03 | 5.64 + 0.03 | 5.62 + 0.10 | 5.80 + 0.12 | 5.34 + 0.01 | 5.36 + 0.14 | 5.92 + 0.04 | 5.98 + 0.08 |
| D140, vectors of 100% | 5.61 + 0.02 | 5.61 + 0.02 | 5.60 + 0.10 | 5.83 + 0.12 | 5.26 + 0.01 | 5.33 + 0.13 | 5.95 + 0.04 | 6.01 + 0.09 |

## cosmetics, 3 seeds

The oldest file ends 9 days before the build at the median of 2 bundles, 6 to 12.

| | built anew | kept, day 0 to 28 | 28 to 84 | one order, anew | one order, kept from day 28 | several orders, anew | several orders, kept from day 28 |
|---|---:|---:|---:|---:|---:|---:|---:|
| requests | 10,837 | 10,837 | 5,460 | 6,583 | 2,936 | 4,254 | 2,524 |
| wanted items that nobody had bought before the build | 6% | 6% | 11% | 5% | 9% | 6% | 12% |
| before D140 | 29.49 + 0.30 | 29.49 + 0.30 | 27.05 + 0.00 | 29.59 + 0.25 | 26.83 + 0.00 | 29.33 + 0.39 | 27.30 + 0.00 |
| length 1 alone | 29.48 + 0.28 | 29.48 + 0.28 | 27.08 + 0.00 | 29.55 + 0.23 | 26.52 + 0.00 | 29.37 + 0.37 | 27.73 + 0.00 |
| no rerank alone | 29.95 + 0.00 | 29.95 + 0.00 | 27.74 + 0.00 | 29.68 + 0.00 | 27.27 + 0.00 | 30.36 + 0.00 | 28.28 + 0.00 |
| both, D140 | 30.57 + 0.00 | 30.57 + 0.00 | 28.08 + 0.00 | 30.70 + 0.00 | 27.75 + 0.00 | 30.37 + 0.00 | 28.46 + 0.00 |
| no rerank, own weights | 29.03 + 0.22 | 29.03 + 0.22 | 27.65 + 0.00 | 28.94 + 0.21 | 27.17 + 0.00 | 29.17 + 0.23 | 28.21 + 0.00 |
| D140, own weights | 29.69 + 0.21 | 29.69 + 0.21 | 28.07 + 0.00 | 29.93 + 0.20 | 27.70 + 0.00 | 29.32 + 0.22 | 28.50 + 0.00 |
| D140, vectors of 90% | 30.30 + 0.00 | 30.30 + 0.00 | 28.29 + 0.00 | 30.33 + 0.00 | 27.72 + 0.00 | 30.26 + 0.00 | 28.95 + 0.00 |
| D140, vectors of 90%, own weights | 29.33 + 0.21 | 29.33 + 0.21 | 28.27 + 0.00 | 29.54 + 0.20 | 27.71 + 0.00 | 29.00 + 0.22 | 28.92 + 0.00 |
| no rerank, vectors of 100% | 29.95 + 0.28 | 29.95 + 0.28 | 27.68 + 0.00 | 29.50 + 0.26 | 27.18 + 0.00 | 30.65 + 0.32 | 28.26 + 0.00 |
| D140, vectors of 100% | 30.53 + 0.25 | 30.53 + 0.25 | 28.14 + 0.00 | 30.53 + 0.21 | 27.77 + 0.00 | 30.54 + 0.31 | 28.58 + 0.00 |

## Video_Games-D141, 1 seed

The oldest file ends 340 days before the build at the median of 1 bundle, 340 to 340.

| | kept, day 0 to 28 | 28 to 84 | 84 to 168 | 168 on |
|---|---:|---:|---:|---:|
| requests | 3,249 | 6,875 | 14,342 | 16,999 |
| wanted items that nobody had bought before the build | 10% | 26% | 52% | 48% |
| before D140 | 0.65 + 2.49 | 0.67 + 3.55 | 0.31 + 3.60 | 0.39 + 3.20 |
| length 1 alone | 0.74 + 2.31 | 0.76 + 3.17 | 0.46 + 3.39 | 0.51 + 2.88 |
| no rerank alone | 1.23 + 2.34 | 0.97 + 3.51 | 0.44 + 3.57 | 0.49 + 3.15 |
| both, D140 | 1.72 + 1.94 | 1.48 + 3.00 | 0.69 + 3.35 | 0.71 + 2.83 |
| no rerank, own weights | 0.98 + 2.99 | 0.84 + 4.15 | 0.43 + 3.82 | 0.44 + 3.80 |
| D140, own weights | 1.60 + 2.89 | 1.40 + 3.85 | 0.73 + 3.72 | 0.71 + 3.73 |
| D140, vectors of 90% | 1.72 + 3.45 | 1.57 + 3.97 | 0.91 + 3.63 | 0.86 + 3.08 |
| D140, vectors of 90%, own weights | 1.51 + 3.45 | 1.66 + 4.22 | 1.03 + 3.81 | 0.95 + 3.62 |

## Musical_Instruments-D141, 1 seed

The oldest file ends 340 days before the build at the median of 1 bundle, 340 to 340.

| | kept, day 0 to 28 | 28 to 84 | 84 to 168 | 168 on |
|---|---:|---:|---:|---:|
| requests | 3,698 | 7,764 | 13,119 | 16,631 |
| wanted items that nobody had bought before the build | 6% | 15% | 30% | 26% |
| before D140 | 2.46 + 0.59 | 2.09 + 0.79 | 1.73 + 2.17 | 1.83 + 2.60 |
| length 1 alone | 2.43 + 0.68 | 2.00 + 0.80 | 1.65 + 2.11 | 1.72 + 2.51 |
| no rerank alone | 2.70 + 0.35 | 2.43 + 0.45 | 2.12 + 1.58 | 2.26 + 2.04 |
| both, D140 | 2.68 + 0.32 | 2.37 + 0.43 | 2.10 + 1.26 | 2.27 + 1.77 |
| no rerank, own weights | 2.65 + 1.05 | 2.37 + 0.95 | 2.13 + 2.07 | 2.25 + 2.13 |
| D140, own weights | 2.54 + 0.81 | 2.34 + 0.72 | 2.09 + 1.43 | 2.22 + 1.31 |
| D140, vectors of 90% | 2.00 + 1.33 | 2.49 + 0.53 | 2.38 + 1.07 | 2.48 + 1.52 |
| D140, vectors of 90%, own weights | 2.03 + 1.43 | 2.49 + 0.71 | 2.33 + 1.25 | 2.44 + 1.24 |

## The changes against before D140, with 95% intervals over the customers

| case | bundle | requests | no rerank alone | both, D140 | D140, vectors of 100% |
|---|---|---:|---|---|---|
| Video_Games | built anew | 33,304 | +4.5% (+2.9% to +6.1%) | +4.2% (+2.3% to +6.1%) | +16.1% (+12.7% to +19.5%) |
| Video_Games | kept | 27,418 | +9.2% (+6.4% to +12.0%) | +9.1% (+6.0% to +12.1%) | +15.4% (+11.3% to +19.5%) |
| Musical_Instruments | built anew | 34,685 | -4.4% (-7.0% to -1.8%) | -2.3% (-5.0% to +0.5%) | +13.9% (+10.1% to +17.8%) |
| Musical_Instruments | kept | 32,405 | -0.6% (-2.8% to +1.6%) | +1.1% (-1.8% to +3.9%) | +9.3% (+5.4% to +13.0%) |
| uci | built anew | 12,846 | +4.8% (+3.6% to +5.9%) | +7.9% (+6.3% to +9.6%) | +21.7% (+19.7% to +23.7%) |
| uci | kept | 108,708 | +10.1% (+8.8% to +11.5%) | +13.7% (+11.8% to +15.6%) | +20.6% (+18.7% to +22.6%) |
| electronics | built anew | 40,472 | +3.8% (+1.8% to +5.8%) | +3.6% (+1.5% to +5.8%) | +2.7% (+0.4% to +5.2%) |
| electronics | kept | 167,189 | +5.2% (+3.8% to +6.5%) | +4.6% (+3.2% to +6.0%) | +5.0% (+3.5% to +6.5%) |
| cosmetics | built anew | 10,837 | +0.5% (-0.8% to +1.9%) | +2.6% (+1.0% to +4.3%) | +3.3% (+1.5% to +5.2%) |
| cosmetics | kept | 16,297 | +1.2% (-0.1% to +2.4%) | +3.0% (+1.5% to +4.5%) | +3.6% (+1.9% to +5.2%) |
| Video_Games-D141 | kept | 41,465 | +3.3% (+2.1% to +4.6%) | +2.8% (-0.1% to +5.6%) |  |
| Musical_Instruments-D141 | kept | 41,212 | -3.0% (-6.0% to +0.1%) | -9.0% (-13.4% to -4.8%) |  |

## How wide the intervals of D146 will be

The half-width of the change of `D140, vectors of 100%` on Video_Games and Musical_Instruments, and that times the root of 85.8 / 170.4, the events of the test files in thousands. The last column is how often a change that costs nothing passes that part of the rule, if the estimate is normal with that width.

| part | here | expected | the rule | passes |
|---|---:|---:|---|---:|
| built anew, both categories | 2.5% | 1.8% | lower end above -4% | 99% |
| built anew, one category: Video_Games | 3.4% | 2.4% | upper end not below 0 | 98% |
| built anew, one category: Musical_Instruments | 3.8% | 2.7% | upper end not below 0 | 98% |
| built anew, items first sold since the oldest file | 3.9% | 2.8% | upper end not below 0 | 98% |
| kept, the first 168 days | 3.8% | 2.7% | lower end above -5% | 95% |
| kept, after them | 4.0% | 2.9% | lower end above -8% | 100% |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
