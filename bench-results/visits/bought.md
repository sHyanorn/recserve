# Rows from views without the products that nobody has bought, and by how many visitors a pair has

`bought.py` beside `visits.py` at 7c2bd4f4. **Counted after [the last period](last.md) had been looked at, so it changes nothing in D371.** Of 100 products shown, those that a visitor without an order buys within seven days and had not looked at before. The rows are those of the setting chosen there: products of one visit, joined for the last three looked at, by place, and what they leave empty goes to the best sellers. `marketplace` and `otto` are one visitor in eight, so fewer visitors stand behind each of their pairs than in the whole shop.

## Without the products that nobody has bought

| set | period | today's best request | the mix | rows of all products | of all, but only bought ones shown | of bought ones alone |
|---|---|---:|---:|---:|---:|---:|
| cosmetics | earlier | 1.846 | 2.257 | 2.473 | 2.474 | 2.468 |
| cosmetics | last | 1.862 | 2.205 | 2.398 | 2.392 | 2.390 |
| events | earlier | 0.638 | 0.662 | 0.901 | 0.869 | 0.856 |
| events | last | 0.673 | 0.733 | 0.945 | 0.911 | 0.886 |
| retailrocket | earlier | 0.335 | 0.317 | 0.603 | 0.454 | 0.416 |
| retailrocket | last | 0.283 | 0.323 | 0.633 | 0.468 | 0.416 |
| marketplace | earlier | 1.001 | 1.091 | 1.300 | 1.289 | 1.282 |
| marketplace | last | 0.983 | 0.979 | 1.250 | 1.238 | 1.243 |
| otto | earlier | 0.243 | 0.295 | 0.945 | 0.913 | 0.816 |
| otto | last | 0.281 | 0.338 | 1.094 | 1.051 | 0.941 |

## By the least number of visitors behind a pair

The rows of bought products alone, a pair counted by its different visitors. In each cell the change over the mix of [the last period](last.md) with its 95% interval, and the share of pages whose product has a row. The last column asks for five visitors who looked at both products and five who looked at the page's product and not beside it at the other.

| set | period | days | any | 2 or more | 3 or more | 5 or more | 10 or more | 5, and 5 with the one alone |
|---|---|---:|---|---|---|---|---|---|
| cosmetics | earlier | all | +8.7% (+6.7% to +10.9%), 96% | +8.8% (+6.8% to +11.0%), 96% | +8.9% (+6.8% to +11.0%), 96% | +8.0% (+6.0% to +10.2%), 94% | +4.7% (+2.8% to +6.7%), 89% | +8.0% (+6.0% to +10.2%), 94% |
| cosmetics | earlier | 28 | +2.9% (+0.9% to +5.0%), 96% | +3.8% (+1.9% to +5.9%), 94% | +2.7% (+0.8% to +4.8%), 91% | +0.4% (-1.5% to +2.4%), 83% | -6.1% (-7.8% to -4.2%), 70% | +0.3% (-1.6% to +2.3%), 83% |
| cosmetics | last | all | +8.0% (+5.9% to +10.3%), 96% | +8.1% (+6.0% to +10.3%), 96% | +7.9% (+5.7% to +10.1%), 95% | +7.2% (+5.1% to +9.4%), 94% | +5.2% (+3.1% to +7.3%), 90% | +7.2% (+5.1% to +9.4%), 94% |
| cosmetics | last | 28 | +2.8% (+0.7% to +5.0%), 96% | +3.6% (+1.5% to +5.7%), 94% | +2.8% (+0.6% to +4.9%), 91% | +0.1% (-1.9% to +2.2%), 85% | -4.5% (-6.5% to -2.6%), 73% | +0.1% (-1.9% to +2.2%), 85% |
| events | earlier | all | +29.4% (+21.7% to +37.9%), 75% | +29.8% (+22.4% to +38.4%), 70% | +29.8% (+22.4% to +38.1%), 64% | +27.5% (+20.3% to +35.7%), 59% | +22.5% (+16.0% to +29.9%), 47% | +27.5% (+20.3% to +35.7%), 58% |
| events | earlier | 28 | +23.3% (+16.1% to +31.5%), 70% | +24.0% (+16.8% to +32.1%), 57% | +21.5% (+14.6% to +29.4%), 51% | +20.7% (+13.9% to +28.4%), 41% | +15.1% (+8.6% to +22.2%), 33% | +20.7% (+13.8% to +28.3%), 41% |
| events | last | all | +20.7% (+13.6% to +28.6%), 79% | +20.7% (+13.7% to +28.2%), 74% | +19.7% (+12.9% to +27.2%), 68% | +17.2% (+10.4% to +24.4%), 63% | +13.9% (+7.4% to +21.1%), 53% | +17.2% (+10.4% to +24.4%), 63% |
| events | last | 28 | +12.2% (+5.3% to +19.8%), 73% | +13.4% (+6.7% to +20.9%), 62% | +12.4% (+5.9% to +19.6%), 55% | +11.3% (+4.9% to +18.5%), 45% | +6.2% (+0.2% to +12.9%), 35% | +11.3% (+4.9% to +18.5%), 45% |
| retailrocket | earlier | all | +30.1% (+16.1% to +47.6%), 46% | +35.9% (+22.0% to +53.4%), 41% | +35.9% (+21.7% to +54.3%), 35% | +27.8% (+14.9% to +43.4%), 28% | +20.1% (+9.2% to +33.3%), 18% | +27.8% (+14.9% to +43.4%), 28% |
| retailrocket | earlier | 28 | +22.3% (+9.0% to +38.1%), 44% | +28.8% (+15.9% to +44.3%), 33% | +29.8% (+16.9% to +45.2%), 24% | +22.6% (+11.6% to +35.9%), 17% | +17.7% (+7.8% to +29.3%), 10% | +22.6% (+11.6% to +35.9%), 17% |
| retailrocket | last | all | +27.8% (+9.4% to +50.8%), 47% | +33.9% (+15.5% to +57.0%), 43% | +30.9% (+12.5% to +53.7%), 38% | +20.6% (+3.5% to +40.8%), 28% | +13.4% (-2.2% to +31.7%), 18% | +20.6% (+3.5% to +40.8%), 28% |
| retailrocket | last | 28 | +2.9% (-12.3% to +20.8%), 43% | +19.0% (+2.7% to +38.5%), 31% | +18.7% (+2.2% to +38.2%), 22% | +2.0% (-13.1% to +19.6%), 12% | -4.2% (-17.9% to +11.3%), 6% | +2.0% (-13.1% to +19.6%), 12% |
| marketplace | earlier | all | +16.6% (+13.6% to +19.7%), 88% | +16.6% (+13.6% to +19.7%), 88% | +16.5% (+13.6% to +19.6%), 88% | +16.3% (+13.4% to +19.4%), 88% | +15.8% (+12.9% to +18.8%), 86% | +16.3% (+13.4% to +19.4%), 88% |
| marketplace | earlier | 28 | +23.8% (+20.7% to +27.1%), 88% | +24.0% (+21.0% to +27.3%), 87% | +24.0% (+21.0% to +27.2%), 87% | +23.3% (+20.3% to +26.5%), 85% | +21.7% (+18.8% to +24.8%), 81% | +23.3% (+20.3% to +26.5%), 85% |
| marketplace | last | all | +25.8% (+22.6% to +29.2%), 86% | +25.9% (+22.7% to +29.3%), 86% | +25.8% (+22.6% to +29.2%), 86% | +25.8% (+22.6% to +29.2%), 86% | +25.2% (+22.1% to +28.5%), 84% | +25.8% (+22.6% to +29.2%), 86% |
| marketplace | last | 28 | +35.6% (+32.2% to +39.1%), 86% | +36.4% (+33.0% to +39.8%), 85% | +35.8% (+32.5% to +39.3%), 84% | +35.4% (+32.1% to +38.8%), 82% | +34.2% (+31.0% to +37.5%), 77% | +35.4% (+32.0% to +38.8%), 82% |
| otto | earlier | all | +177.1% (+162.2% to +193.5%), 62% | +174.6% (+159.9% to +190.9%), 60% | +164.0% (+149.9% to +179.8%), 57% | +137.5% (+124.7% to +151.7%), 52% | +87.2% (+76.9% to +98.7%), 43% | +137.3% (+124.6% to +151.5%), 52% |
| otto | earlier | 28 | +177.1% (+162.2% to +193.5%), 62% | +174.6% (+159.9% to +190.9%), 60% | +164.0% (+149.9% to +179.8%), 57% | +137.5% (+124.7% to +151.7%), 52% | +87.2% (+76.9% to +98.7%), 43% | +137.3% (+124.6% to +151.5%), 52% |
| otto | last | all | +177.3% (+163.6% to +192.0%), 65% | +177.0% (+163.3% to +191.8%), 63% | +166.0% (+152.6% to +180.2%), 61% | +143.2% (+130.9% to +156.4%), 55% | +94.8% (+84.9% to +105.6%), 45% | +143.0% (+130.8% to +156.2%), 55% |
| otto | last | 28 | +177.5% (+163.7% to +192.1%), 65% | +177.1% (+163.3% to +191.8%), 63% | +166.1% (+152.7% to +180.3%), 61% | +143.2% (+130.9% to +156.4%), 55% | +94.8% (+84.9% to +105.6%), 45% | +143.0% (+130.7% to +156.2%), 55% |

## What the rows take

Those of bought products before the last period, all days: 50 numbers of four bytes for each product, counted by numpy on one core. Reading a shop's file is not in it.

| set | products looked at, each once in a visit | products bought before | megabytes | seconds | gigabytes of memory at the peak |
|---|---:|---:|---:|---:|---:|
| cosmetics | 9,672,468 | 38,481 | 8 | 64 | 1.6 |
| events | 263,361 | 5,746 | 1 | 0 | 0.1 |
| retailrocket | 549,509 | 10,396 | 2 | 0 | 0.2 |
| marketplace | 21,935,998 | 55,936 | 11 | 108 | 1.9 |
| otto | 11,144,044 | 215,593 | 43 | 55 | 1.6 |
