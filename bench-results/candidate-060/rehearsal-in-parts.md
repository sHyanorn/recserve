# The candidate for 0.6.0 on unread orders

`candidate.py table` at 82eba345, **a rehearsal on orders that were read before.** It shows that the program runs, and decides nothing.

**If it decided: The column does not go in. Neither the share nor the general weights go in.** build.py is set as {'PARTNERS': 0, 'FEW_ARE_DRAWN': False, 'ENOUGH': inf}.

## Step W: how many partners

New items of X5's customers without `own`, asked for at the start.

| line | the change | |
|---|---|---|
| X5, 10 partners over 5: the interval lies above +0.0% | +5.16% (+4.32% to +5.99%) | holds |

| asked | customers | requests | 0.5.0 | 5 partners, over 0.5.0 | 10 partners, over 0.5.0 | 10 partners over 5 |
|---|---|---:|---:|---|---|---|
| at the start | all | 18,968 | 0.7844 | 0.7840, -0.05% (-0.76% to +0.66%) | 0.8244, +5.10% (+4.43% to +5.79%) | +5.16% (+4.42% to +5.89%) |
| at the start | one order | 786 | 0.9224 | 0.9177, -0.51% (-2.53% to +1.58%) | 0.9466, +2.62% (+0.60% to +4.73%) | +3.14% (+0.62% to +5.68%) |
| at the start | several orders | 18,182 | 0.7784 | 0.7782, -0.03% (-0.77% to +0.70%) | 0.8191, +5.23% (+4.52% to +5.95%) | +5.26% (+4.50% to +6.06%) |
| at their own moment | all | 18,968 | 0.7941 | 0.7901, -0.51% (-1.25% to +0.23%) | 0.8306, +4.60% (+3.92% to +5.28%) | +5.13% (+4.37% to +5.89%) |
| at their own moment | one order | 786 | 0.9389 | 0.9131, -2.76% (-5.07% to -0.41%) | 0.9529, +1.49% (-0.32% to +3.34%) | +4.37% (+1.64% to +7.23%) |
| at their own moment | several orders | 18,182 | 0.7879 | 0.7848, -0.39% (-1.14% to +0.35%) | 0.8254, +4.76% (+4.07% to +5.46%) | +5.17% (+4.39% to +5.96%) |

## Step A: the column

The column from 10 partners. New items without `own`, the candidate over 0.5.0. The intervals have the luck of rankers taught anew in them.

| line | the change | |
|---|---|---|
| X5, at the start: the interval lies above +1.0% | +5.10% (+4.32% to +5.89%) | holds |
| X5, one order: the interval lies above -2.0% | +2.62% (+0.56% to +4.77%) | holds |
| X5, at their own moment: the interval lies above +0.0% | +4.60% (+3.82% to +5.38%) | holds |
| Iowa, at the start: the interval lies above -5.0% | +0.40% (-2.60% to +3.42%) | holds |
| Amazon, the mean: the interval lies above +0.0% | +5.06% (+2.22% to +8.01%) | holds |
| Amazon, Grocery_and_Gourmet_Food: the interval lies above -4.0% | nobody to count | **does not hold** |
| Amazon, Sports_and_Outdoors: the interval lies above -4.0% | nobody to count | **does not hold** |
| Amazon, Pet_Supplies: the interval lies above -4.0% | nobody to count | **does not hold** |
| Amazon, Health_and_Household: the interval lies above -4.0% | nobody to count | **does not hold** |
| 1 to 9, at the start: the interval lies above -5.0% | -0.81% (-5.10% to +1.13%) | **does not hold** |
| 10 to 49, at the start: the interval lies above -3.0% | -0.05% (-1.78% to +1.88%) | holds |
| 50 or more, at the start: the interval lies above -3.0% | +1.10% (-4.64% to +8.65%) | **does not hold** |
| X5, with `own` "auto": the interval lies above -0.5% | +0.00% (-0.03% to +0.04%) | holds |
| Iowa, with `own` "auto": the interval lies above -2.0% | +0.19% (-0.14% to +0.52%) | holds |
| 1 to 9, with `own` "auto": the interval lies above -2.0% | -0.14% (-0.48% to +0.00%) | holds |
| 10 to 49, with `own` "auto": the interval lies above -2.0% | -0.12% (-0.83% to +0.61%) | holds |
| 50 or more, with `own` "auto": the interval lies above -2.0% | -0.01% (-0.11% to +0.12%) | holds |

## Step C: the share and the general weights

`own` "auto", without the column over 0.5.0.

| line | the change | |
|---|---|---|
| X5, all: the interval lies above +0.5% | +1.89% (+1.65% to +2.13%) | holds |
| X5, one order: the interval lies above -1.0% | +3.52% (+2.07% to +5.07%) | holds |
| X5, several orders: the interval lies above -0.5% | +1.86% (+1.62% to +2.10%) | holds |
| X5, new items: the interval lies above -5.0% | -1.44% (-2.29% to -0.58%) | holds |
| Iowa, all: the interval lies above -2.0% | -0.13% (-1.01% to +0.77%) | holds |
| Iowa, new items: the interval lies above -15.0% | +1.47% (-2.31% to +6.10%) | holds |
| 1 to 9, others: the interval lies above +0.0% | +6.75% (+1.89% to +11.39%) | holds |
| 1 to 9, its own: the interval lies above +0.0% | +6.15% (+0.00% to +21.43%) | **does not hold** |
| 10 to 49, others: the interval lies above -2.0% | +4.71% (+2.36% to +7.69%) | holds |
| 10 to 49, its own: the interval lies above -2.0% | +1.89% (-0.07% to +4.15%) | holds |
| 50 or more, others: the interval lies above -2.0% | +0.44% (+0.13% to +0.91%) | holds |
| 50 or more, its own: the interval lies above -2.0% | +1.06% (-1.34% to +2.96%) | holds |
| 1 to 9, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -0.94% (-2.17% to +0.00%) | holds |
| 10 to 49, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -2.96% (-5.86% to -0.41%) | **does not hold** |
| 50 or more, new items: the interval lies above -5.0%, or above -15% with 2 right items more in all for each one lost | -3.36% (-5.80% to -1.25%) | **does not hold** |
| X5: 50 or more customers who bought an item again teach each bundle | 5558 at the least | holds |
| Iowa: 50 or more customers who bought an item again teach each bundle | 1246 at the least | holds |

Beside the lines, the whole candidate over 0.5.0 with `own` "auto":

| shop | customers | the change |
|---|---|---|
| X5 | all | +1.90% (+1.66% to +2.14%) |
| X5 | one order | +4.06% (+2.49% to +5.72%) |
| X5 | several orders | +1.86% (+1.62% to +2.10%) |
| X5 | new items | +0.12% (-0.82% to +1.03%) |
| Iowa | all | -0.12% (-1.05% to +0.81%) |
| Iowa | one order | +0.80% (-3.08% to +5.10%) |
| Iowa | several orders | -0.19% (-1.15% to +0.78%) |
| Iowa | new items | -5.39% (-14.48% to +4.05%) |
| 1 to 9 | others | +6.75% (+1.89% to +12.66%) |
| 1 to 9 | its own | +6.15% (+0.00% to +21.43%) |
| 1 to 9 | new items | -0.94% (-2.68% to +0.00%) |
| 10 to 49 | others | +4.79% (+2.31% to +7.90%) |
| 10 to 49 | its own | +1.83% (-0.24% to +3.92%) |
| 10 to 49 | new items | -5.30% (-9.37% to -1.61%) |
| 50 or more | others | +0.41% (-0.11% to +0.93%) |
| 50 or more | its own | +0.95% (-1.88% to +3.17%) |
| 50 or more | new items | -8.62% (-18.22% to +3.76%) |

The run itself: X5 and Iowa: with the column turned off every answer without `own` and with 5, those to a customer without an order among them, is 0.5.0's, item by item, scores included: holds; small shops: the lists of each side's gateway hold the items that are counted, but for one in a thousand: holds; the width that was built is the one that step W takes: holds.

## New items, beside the strongest simple lists

Right new items of ten without `own`, a mean over 3 seeds of ALS at X5 and Iowa. After each simple list's figure stands the candidate over it. Each has the setting that the 28 days before take. 95% intervals over 10,000 draws of the customers, or of the small shops of each set.

| shop | asked | customers | requests | 0.5.0 | the candidate | change | BM25 | the simple way | the best sellers |
|---|---|---|---:|---:|---:|---|---|---|---|
| X5 | at the start | all | 18,968 | 0.7844 | 0.8244 | +5.10% (+4.43% to +5.79%) | 0.8242, +0.02% (-1.05% to +1.11%) | 0.7907, +4.26% (+3.29% to +5.25%) | 0.7812, +5.52% (+4.53% to +6.54%) |
| X5 | at the start | one order | 786 | 0.9224 | 0.9466 | +2.62% (+0.60% to +4.73%) | 0.7646, +23.79% (+17.09% to +31.11%) | 0.9313, +1.64% (-1.13% to +4.57%) | 0.9084, +4.20% (+1.12% to +7.46%) |
| X5 | at the start | several orders | 18,182 | 0.7784 | 0.8191 | +5.23% (+4.52% to +5.95%) | 0.8268, -0.93% (-1.98% to +0.14%) | 0.7846, +4.39% (+3.40% to +5.41%) | 0.7757, +5.59% (+4.56% to +6.65%) |
| X5 | at their own moment | all | 18,968 | 0.7941 | 0.8306 | +4.60% (+3.92% to +5.28%) | 0.8268, +0.46% (-0.60% to +1.55%) | 0.7863, +5.64% (+4.65% to +6.65%) | 0.7663, +8.39% (+7.35% to +9.45%) |
| X5 | at their own moment | one order | 786 | 0.9389 | 0.9529 | +1.49% (-0.32% to +3.34%) | 0.7774, +22.59% (+16.01% to +29.88%) | 0.9377, +1.63% (-1.56% to +4.99%) | 0.9427, +1.08% (-2.12% to +4.50%) |
| X5 | at their own moment | several orders | 18,182 | 0.7879 | 0.8254 | +4.76% (+4.07% to +5.46%) | 0.8290, -0.43% (-1.49% to +0.64%) | 0.7798, +5.84% (+4.80% to +6.90%) | 0.7587, +8.78% (+7.74% to +9.84%) |
| Iowa | at the start | all | 1,009 | 0.7364 | 0.7393 | +0.40% (-1.88% to +2.69%) | 0.5005, +47.72% (+33.90% to +63.53%) | 0.3647, +102.72% (+80.00% to +129.38%) | 0.3806, +94.27% (+73.54% to +118.43%) |
| Iowa | at the start | one order | 104 | 0.8301 | 0.8077 | -2.70% (-7.58% to +2.20%) | 0.7885, +2.44% (-16.85% to +25.11%) | 0.5096, +58.49% (+18.58% to +126.85%) | 0.4808, +68.00% (+22.22% to +139.59%) |
| Iowa | at the start | several orders | 905 | 0.7256 | 0.7315 | +0.81% (-1.73% to +3.39%) | 0.4674, +56.50% (+40.42% to +75.36%) | 0.3481, +110.16% (+84.75% to +141.44%) | 0.3691, +98.20% (+75.46% to +126.04%) |
| Iowa | at their own moment | all | 1,009 | 0.8698 | 0.8672 | -0.30% (-2.20% to +1.63%) | 0.5005, +73.27% (+57.17% to +92.07%) | 0.3717, +133.33% (+107.53% to +163.86%) | 0.4579, +89.39% (+72.46% to +109.40%) |
| Iowa | at their own moment | one order | 104 | 0.8718 | 0.8910 | +2.21% (-2.35% to +7.14%) | 0.7981, +11.65% (-5.56% to +32.89%) | 0.5288, +68.48% (+27.54% to +136.28%) | 0.4615, +93.06% (+47.02% to +161.62%) |
| Iowa | at their own moment | several orders | 905 | 0.8696 | 0.8645 | -0.59% (-2.56% to +1.47%) | 0.4663, +85.39% (+66.48% to +108.62%) | 0.3536, +144.48% (+115.03% to +181.04%) | 0.4575, +88.97% (+70.50% to +110.59%) |
| Video_Games | at each event | all | 18,202 | 0.0575 | 0.0607 | +5.64% (+2.89% to +8.47%) | 0.0452, +34.26% (+25.34% to +44.04%) | 0.0572, +6.15% (+0.28% to +12.27%) | 0.0329, +84.78% (+68.66% to +102.97%) |
| Musical_Instruments | at each event | all | 18,386 | 0.0462 | 0.0482 | +4.48% (+0.47% to +8.69%) | 0.0358, +34.60% (+23.95% to +46.55%) | 0.0419, +15.19% (+7.68% to +23.31%) | 0.0289, +66.73% (+49.11% to +87.08%) |
| small shops, 1 to 9 | at the start | its own | 435 | | | +0.00% (+0.00% to +0.00%) | +18.75% (-30.00% to +350.00%) | +58.33% (-40.00% to +133.33%) | -17.39% (-57.14% to +28.57%) |
| small shops, 10 to 49 | at the start | its own | 3,657 | | | -0.12% (-2.89% to +3.00%) | +22.78% (+7.40% to +41.61%) | +25.25% (+15.06% to +39.62%) | +5.18% (-1.31% to +14.15%) |
| small shops, 50 or more | at the start | its own | 260 | | | +2.34% (-4.41% to +17.50%) | +36.46% (+26.92% to +61.43%) | +61.73% (+46.15% to +70.00%) | +36.46% (+26.53% to +56.38%) |

## Full shops with `own` "auto"

Right items of ten, bought before + new. The last column is what goes in over 0.5.0, or over the simple list of the row.

| shop | customers | requests | 0.5.0 | the candidate | the column alone | without the column | what goes in |
|---|---|---:|---|---|---|---|---|
| X5 | all | 18,968 | 2.8908 + 0.1657 | 2.9487 + 0.1659 | 2.8880 + 0.1686 | 2.9510 + 0.1633 | +0.00% (+0.00% to +0.00%) |
| X5 | one order | 786 | 0.8287 + 0.5912 | 0.8550 + 0.6226 | 0.8227 + 0.6018 | 0.8554 + 0.6145 | +0.00% (+0.00% to +0.00%) |
| X5 | several orders | 18,182 | 2.9799 + 0.1473 | 3.0393 + 0.1461 | 2.9773 + 0.1498 | 3.0416 + 0.1438 | +0.00% (+0.00% to +0.00%) |
| X5 | beside it: list a | 18,968 | 2.9876 + 0.0312 | | | | +1.25% (+0.87% to +1.63%) |
| X5 | beside it: list b | 18,968 | 3.0550 + 0.0312 | | | | -0.96% (-1.37% to -0.55%) |
| X5 | beside it: list c | 18,968 | 3.0921 + 0.0312 | | | | -2.14% (-2.53% to -1.75%) |
| X5 | beside it: BM25 | 18,968 | 2.4563 + 0.1644 | | | | +16.62% (+15.96% to +17.29%) |
| X5 | beside it: best sellers | 18,968 | 1.3050 + 0.5878 | | | | +61.48% (+60.01% to +62.96%) |
| Iowa | all | 1,009 | 2.9366 + 0.0674 | 2.9366 + 0.0638 | 2.9455 + 0.0641 | 2.9316 + 0.0684 | +0.00% (+0.00% to +0.00%) |
| Iowa | one order | 104 | 1.6763 + 0.3173 | 1.7083 + 0.3013 | 1.6987 + 0.2949 | 1.6795 + 0.3205 | +0.00% (+0.00% to +0.00%) |
| Iowa | several orders | 905 | 3.0814 + 0.0387 | 3.0777 + 0.0365 | 3.0888 + 0.0376 | 3.0755 + 0.0394 | +0.00% (+0.00% to +0.00%) |
| Iowa | beside it: list a | 1,009 | 2.7939 + 0.0030 | | | | +7.41% (+4.31% to +10.63%) |
| Iowa | beside it: list b | 1,009 | 2.8127 + 0.0030 | | | | +6.69% (+3.35% to +10.02%) |
| Iowa | beside it: list c | 1,009 | 2.9782 + 0.0030 | | | | +0.76% (-1.30% to +2.89%) |
| Iowa | beside it: BM25 | 1,009 | 2.3469 + 0.1219 | | | | +21.68% (+17.48% to +26.06%) |
| Iowa | beside it: best sellers | 1,009 | 0.7552 + 0.2448 | | | | +200.40% (+178.10% to +225.56%) |

## Small shops with `own` "auto"

What goes in: the mean over the group's sets, with a 95% interval over draws of each set's shops.

| customers who bought an own item again | asked | over 0.5.0 | over list a | over list b | over list c | over BM25 | over best sellers |
|---|---|---|---|---|---|---|---|
| 1 to 9 | others | +0.00% (+0.00% to +0.00%) |  |  |  |  |  |
| 1 to 9 | its own | +0.00% (+0.00% to +0.00%) | -10.96% (-36.36% to +9.68%) | -10.96% (-36.36% to +9.68%) | -10.96% (-36.36% to +9.68%) | +6.56% (-10.53% to +25.93%) | +109.68% (+16.67% to +240.00%) |
| 10 to 49 | others | +0.00% (+0.00% to +0.00%) |  |  |  |  |  |
| 10 to 49 | its own | +0.00% (+0.00% to +0.00%) | -5.35% (-11.88% to +0.20%) | -2.16% (-9.40% to +4.25%) | -3.37% (-10.76% to +3.06%) | -0.91% (-7.77% to +5.21%) | +148.04% (+123.68% to +174.77%) |
| 50 or more | others | +0.00% (+0.00% to +0.00%) |  |  |  |  |  |
| 50 or more | its own | +0.00% (+0.00% to +0.00%) | +5.75% (+1.94% to +11.01%) | +5.49% (+1.84% to +12.73%) | -3.75% (-6.15% to -0.53%) | +14.32% (+8.41% to +22.97%) | +233.07% (+186.23% to +258.37%) |

By set, right items of ten: the new ones without `own` by 0.5.0 and with the column, and with `own` "auto" bought before + new:

| set | who bought an own item again | shops | orders | asked | requests | 0.5.0, new | the column, new | 0.5.0 | the candidate | the column alone | without the column | list a | list b | list c | BM25 | best sellers |
|---|---|---:|---:|---|---:|---:|---:|---|---|---|---|---|---|---|---|---|
| cosmetics | 1 to 9 | 1 | 1,021 | others | 1,000 | 0.2430 | 0.2450 | 0.1430 + 0.2020 | 0.2980 + 0.1560 | 0.1650 + 0.1960 | 0.2450 + 0.1750 |  |  |  |  |  |
| cosmetics | 1 to 9 | 1 | 1,021 | its own | 83 | 0.3614 | 0.3614 | 0.4217 + 0.1807 | 0.6145 + 0.1084 | 0.4819 + 0.1687 | 0.6024 + 0.1205 | 0.7349 + 0.0723 | 0.7108 + 0.0723 | 0.6988 + 0.0723 | 0.5904 + 0.1205 | 0.0361 + 0.3373 |
| cosmetics | 10 to 49 | 7 | 1,908 | others | 7,000 | 0.3010 | 0.2999 | 0.3976 + 0.1170 | 0.4149 + 0.1136 | 0.4023 + 0.1136 | 0.4100 + 0.1176 |  |  |  |  |  |
| cosmetics | 10 to 49 | 7 | 1,908 | its own | 1,356 | 0.2611 | 0.2552 | 0.4624 + 0.1018 | 0.4853 + 0.0885 | 0.4653 + 0.0959 | 0.4801 + 0.0944 | 0.5804 + 0.0553 | 0.5450 + 0.0553 | 0.5590 + 0.0553 | 0.5560 + 0.0575 | 0.0516 + 0.2412 |
| electronics | 1 to 9 | 3 | 2,740 | others | 3,000 | 0.0383 | 0.0377 | 0.0500 + 0.0340 | 0.0563 + 0.0333 | 0.0500 + 0.0337 | 0.0563 + 0.0333 |  |  |  |  |  |
| electronics | 1 to 9 | 3 | 2,740 | its own | 435 | 0.0437 | 0.0437 | 0.1126 + 0.0368 | 0.1218 + 0.0368 | 0.1126 + 0.0368 | 0.1218 + 0.0368 | 0.1241 + 0.0437 | 0.1241 + 0.0437 | 0.1241 + 0.0437 | 0.1195 + 0.0207 | 0.0161 + 0.0552 |
| electronics | 10 to 49 | 9 | 5,108 | others | 9,000 | 0.0422 | 0.0423 | 0.0714 + 0.0349 | 0.0796 + 0.0341 | 0.0716 + 0.0354 | 0.0794 + 0.0342 |  |  |  |  |  |
| electronics | 10 to 49 | 9 | 5,108 | its own | 2,301 | 0.0430 | 0.0439 | 0.1204 + 0.0352 | 0.1247 + 0.0339 | 0.1204 + 0.0343 | 0.1247 + 0.0339 | 0.1265 + 0.0282 | 0.1247 + 0.0282 | 0.1252 + 0.0282 | 0.1195 + 0.0269 | 0.0113 + 0.0400 |
| uci | 50 or more | 4 | 2,353 | others | 1,222 | 0.5532 | 0.5532 | 2.9403 + 0.0385 | 2.9550 + 0.0360 | 2.9403 + 0.0376 | 2.9558 + 0.0360 |  |  |  |  |  |
| uci | 50 or more | 4 | 2,353 | its own | 260 | 0.4923 | 0.5038 | 3.2192 + 0.0346 | 3.2538 + 0.0308 | 3.2269 + 0.0269 | 3.2538 + 0.0346 | 3.0731 + 0.0038 | 3.0808 + 0.0038 | 3.3769 + 0.0038 | 2.8346 + 0.0115 | 0.7577 + 0.2192 |

## Where a simple list is ahead for certain

- X5, with `own` "auto", list b: -0.96% (-1.37% to -0.55%)
- X5, with `own` "auto", list c: -2.14% (-2.53% to -1.75%)
- small shops, 50 or more, with `own` "auto", list c: -3.75% (-6.15% to -0.53%)

## The orders

- `x5`, at 82eba345: started `orders` 2 times, `ask` 2 times, from 2026-12-27T02:15:41Z to 2026-12-27T06:21:28Z. It read X5-0/lines.csv.gz (2403eca83ea489a77214e477dd1b61f8a9122d984337b1b631db9a40d16776f7)
- `small`, at 82eba345: started `orders` 1 time, `ask` 1 time, from 2026-12-27T03:07:33Z to 2026-12-27T03:39:37Z. It read cosmetics/lines.csv.gz (1e15dc035a4b7369c37afba39325afd4a37bde0a874c752ad32af625a8e4a5e6), electronics/lines.csv.gz (5a3cdd43a61be52fe4878f9caaf930366936f0b0792c1dc2486b36b0bf362382), uci/lines.csv.gz (e2e1787a57af07c56520e8af94b33a40eb52d3589e0896e7b9d6fdd6032bdbc1)
- `health`, at 82eba345: started `orders` 1 time, `ask` 1 time, from 2026-12-27T02:15:42Z to 2026-12-27T02:45:18Z. It read Video_Games.test.csv.gz (ae45e50e84374f40096c1c910be41cf6d560e13258d9b5742728897c2969a583), Video_Games.train.csv.gz (d5ae21987afc20ffd0f1a87d7f06073d3a8089382901ebc021a53b2b06a92ca8), Video_Games.valid.csv.gz (5d701162193fda1be9ff3fe43cbb030a1346ad8064e2b59f874eea7b61aaebc0)
- `pet`, at 82eba345: started `orders` 1 time, `ask` 1 time, from 2026-12-27T02:45:54Z to 2026-12-27T03:07:16Z. It read Musical_Instruments.test.csv.gz (366b1b5cc870ea54c956514ad8fcd6efc7aa19aeeb5fff54c7e4971d49160125), Musical_Instruments.train.csv.gz (4b6f1cfc3b0d0007e5dbf699267331d6ef4d7fddad9e46eceac6a67c056cdecd), Musical_Instruments.valid.csv.gz (8acf46ae972980e96bb9bfdb89b9ccaebab1bec6d96552421a68e7e3b15230ad)
- `cosmetics`: 12 cut, 4 refused by the split
- `electronics`: 12 cut
- `uci`: 4 cut
- Of 8,870 lists of the gateway of 0.5.0 in small shops 8,870 hold the items that are counted, 8,870 in the same order
- Of 8,870 lists of the gateway of the candidate in small shops 8,870 hold the items that are counted, 8,870 in the same order
- Of 4,435 lists of the gateway of the column alone in small shops 4,435 hold the items that are counted, 4,435 in the same order
- Of 8,870 lists of the gateway of without the column in small shops 8,870 hold the items that are counted, 8,870 in the same order
