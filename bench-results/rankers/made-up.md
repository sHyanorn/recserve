# The ranker of trees on data that had no part in it

`rankers.py confirm --made-up` at f19147c: a rehearsal, on two shops that a program made up and on a category that had a part in the choice. It shows that the program runs and confirms nothing. The builder and the gateway of here beside those of 44d18aa. Right items among the ten a request, and the change over before with its 95% interval over 10,000 draws of the customers. Of a category a request for each event of its test file, the bundles built every 28 days; of a shop one for each customer who buys in its last 28 days, a mean over 3 seeds of ALS. Asked without `own` a list holds nothing that the customer had. The last column draws the items that were bought in place of the customers; it is wider where few items carry the change, and in no rule.

| data | asked | customers with | requests | customers | before | after | change | 95%, over the customers | 95%, over the items |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| Baby_Products | without own | one order or more | 22,165 | 7,732 | 0.0249 | 0.0319 | +28.5% | +20.0% to +36.8% | +13.8% to +42.6% |
| Baby_Products | without own | several orders | 17,991 | 5,775 | 0.0258 | 0.0344 | +33.4% | +24.3% to +43.0% | +19.4% to +46.8% |
| Baby_Products | without own | one order | 4,174 | 4,159 | 0.0208 | 0.0213 | +2.3% | -16.1% to +20.7% | -27.6% to +29.9% |
| the categories together | without own | one order or more | 22,165 | 7,732 | 0.0249 | 0.0319 | +28.5% | +20.0% to +36.8% | +13.8% to +42.6% |
| the categories together | without own | several orders | 17,991 | 5,775 | 0.0258 | 0.0344 | +33.4% | +24.3% to +43.0% | +19.4% to +46.8% |
| the categories together | without own | one order | 4,174 | 4,159 | 0.0208 | 0.0213 | +2.3% | -16.1% to +20.7% | -27.6% to +29.9% |
| X5 | without own | one order or more | 1,107 | 1,107 | 0.7868 | 0.8109 | +3.1% | +0.6% to +5.6% | -6.6% to +12.6% |
| X5 | without own | several orders | 1,027 | 1,027 | 0.7971 | 0.8231 | +3.3% | +0.7% to +5.9% | -6.1% to +12.5% |
| X5 | without own | one order | 80 | 80 | 0.6542 | 0.6542 | +0.0% | -10.2% to +10.2% | -19.1% to +16.6% |
| X5 | own 5 | one order or more | 1,107 | 1,107 | 2.7877 | 2.7802 | -0.3% | -0.8% to +0.3% | -2.8% to +2.2% |
| X5 | own 5 | several orders | 1,027 | 1,027 | 2.9026 | 2.8935 | -0.3% | -0.9% to +0.2% | -2.8% to +2.2% |
| X5 | own 5 | one order | 80 | 80 | 1.3125 | 1.3250 | +1.0% | -2.5% to +5.1% | -3.8% to +5.7% |
| X5 | own auto | one order or more | 1,107 | 1,107 | 3.0253 | 2.9365 | -2.9% | -3.8% to -2.0% | -8.7% to +1.4% |
| X5 | own auto | several orders | 1,027 | 1,027 | 3.1538 | 3.0562 | -3.1% | -4.0% to -2.2% | -9.1% to +1.4% |
| X5 | own auto | one order | 80 | 80 | 1.3750 | 1.4000 | +1.8% | -0.6% to +5.8% | +0.0% to +5.2% |
| Ta-Feng | without own | one order or more | 1,666 | 1,666 | 0.7249 | 0.7501 | +3.5% | +1.7% to +5.3% | -4.7% to +12.7% |
| Ta-Feng | without own | several orders | 1,499 | 1,499 | 0.7323 | 0.7585 | +3.6% | +1.6% to +5.5% | -4.8% to +13.1% |
| Ta-Feng | without own | one order | 167 | 167 | 0.6587 | 0.6747 | +2.4% | -3.3% to +7.9% | -9.4% to +15.2% |
| Ta-Feng | own 5 | one order or more | 1,666 | 1,666 | 2.4366 | 2.4410 | +0.2% | -0.4% to +0.8% | -3.6% to +4.7% |
| Ta-Feng | own 5 | several orders | 1,499 | 1,499 | 2.5430 | 2.5495 | +0.3% | -0.3% to +0.8% | -3.6% to +4.8% |
| Ta-Feng | own 5 | one order | 167 | 167 | 1.4810 | 1.4671 | -0.9% | -3.5% to +1.5% | -5.7% to +4.0% |
| Ta-Feng | own auto | one order or more | 1,666 | 1,666 | 2.6739 | 2.6991 | +0.9% | +0.3% to +1.6% | -1.2% to +3.7% |
| Ta-Feng | own auto | several orders | 1,499 | 1,499 | 2.8043 | 2.8328 | +1.0% | +0.3% to +1.7% | -1.1% to +3.9% |
| Ta-Feng | own auto | one order | 167 | 167 | 1.5030 | 1.4990 | -0.3% | -2.7% to +2.1% | -4.9% to +4.8% |

## The rankers

What each build says of its own (D160, D162).

| data | bundles | before: the ranker, and the requests that taught it | now |
|---|---:|---|---|
| Baby_Products | 3 | 3 logistic_regression; 3,006 to 3,398 | 3 lightgbm; 2,499 to 2,750 |
| X5 | 3 | 3 logistic_regression; 498 to 502 | 3 conditional_logit; 491 to 495 |
| Ta-Feng | 3 | 3 logistic_regression; 752 to 758 | 3 lightgbm; 702 to 705 |

## Small shops

Shops of 50, 100, 200, 400, 800, 1600 customers drawn from X5's with all of their orders, judged by other customers, as `rankers.py small` has it (D162).

| requests that teach | shops | against the retrieval order: the shop alone | drawn to general weights | drawn against alone | 95%, over the shops |
|---|---:|---:|---:|---:|---|
| no request | 0 | | | | |
| 1 to 9 | 0 | | | | |
| 10 to 99 | 7 | +198.2% | +210.5% | +4.1% | +0.7% to +7.5% |
| 100 to 499 | 1 | +335.3% | +332.3% | -0.7% | -0.7% to -0.7% |
| 1 to 499 | 8 | +214.4% | +224.8% | +3.3% | +0.3% to +6.5% |

## The rule

Without `own`, but where it says `"auto"`.

- the categories together, all customers: the interval lies above 0: **holds**
- X5, all customers: the interval lies above 0: **holds**
- Baby_Products, all customers: the interval does not lie wholly below 0: **holds**
- Baby_Products, customers with several orders: the interval does not lie wholly below 0: **holds**
- Baby_Products, customers with one order: the interval does not lie wholly below 0: **holds**
- X5, customers with several orders: the interval does not lie wholly below 0: **holds**
- X5, customers with one order: the interval does not lie wholly below 0: **holds**
- Ta-Feng, all customers: the interval does not lie wholly below 0: **holds**
- Ta-Feng, customers with several orders: the interval does not lie wholly below 0: **holds**
- Ta-Feng, customers with one order: the interval does not lie wholly below 0: **holds**
- X5, all customers, `own` "auto": the interval lies above -3%: **does not hold**
- Ta-Feng, all customers, `own` "auto": the interval lies above -3%: **holds**

By itself: small shops drawn from X5, 1 to 499 requests teach: the interval of the ranker drawn to general weights against what the shop alone teaches does not lie wholly below 0: **holds**.

## The data

- X5: SHA-256 `df2e6e55ee5fca68873a1a0dd2b80e5013eb9b42994f5448b253f49b22bbd57c`
- Ta-Feng: SHA-256 `44d5ea3b4a9bb5247f48bb054e8e8334e3d97f0cd4c21647229ad25781168794`
- Baby_Products.train: SHA-256 `341ab28f153e250ae90ba795a5f4cc9e8b07c6e48823f848d591f9b8cc16e399`
- Baby_Products.valid: SHA-256 `7fffd5c1ee1094f236e15922ac63d01912a410851bc3a1f73017492377df37a0`
- Baby_Products.test: SHA-256 `4ff526af29d244f20fa2883b984831b2686b474a09faa61885353afda156bf7d`
