# The ranker of trees on data that had no part in it

`rankers.py confirm --made-up` at 1a1a761: a rehearsal, on two shops that a program made up and on a category that had a part in the choice. It shows that the program runs and confirms nothing. Right items among the ten a request, by the builder and the gateway of each side, and the change with its 95% interval over 10,000 draws of the customers. Of a category a request for each event of its test file, the bundles built every 28 days; of a shop one for each customer who buys in its last 28 days, a mean over 3 seeds of ALS. Asked without `own` a list holds nothing that the customer had. The last column draws the items that were bought in place of the customers; it is wider where few items carry the change, and in no rule.

## The ranker of trees

Before is 44d18aa, and after is e0b7800.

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

The rule, without `own` but where it says `"auto"`:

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

## The settings of ALS that a build tries

Before is e0b7800, and after is 1a1a761, a rehearsal.

| data | asked | customers with | requests | customers | before | after | change | 95%, over the customers | 95%, over the items |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| Baby_Products | without own | one order or more | 22,165 | 7,732 | 0.0319 | 0.0334 | +4.7% | +0.7% to +8.7% | -0.4% to +9.9% |
| Baby_Products | without own | several orders | 17,991 | 5,775 | 0.0344 | 0.0360 | +4.5% | +0.2% to +8.9% | -1.0% to +9.9% |
| Baby_Products | without own | one order | 4,174 | 4,159 | 0.0213 | 0.0225 | +5.6% | -6.7% to +18.0% | -7.9% to +18.0% |
| the categories together | without own | one order or more | 22,165 | 7,732 | 0.0319 | 0.0334 | +4.7% | +0.7% to +8.7% | -0.4% to +9.9% |
| the categories together | without own | several orders | 17,991 | 5,775 | 0.0344 | 0.0360 | +4.5% | +0.2% to +8.9% | -1.0% to +9.9% |
| the categories together | without own | one order | 4,174 | 4,159 | 0.0213 | 0.0225 | +5.6% | -6.7% to +18.0% | -7.9% to +18.0% |
| X5 | without own | one order or more | 1,107 | 1,107 | 0.8109 | 0.8220 | +1.4% | +0.0% to +2.7% | -1.2% to +4.6% |
| X5 | without own | several orders | 1,027 | 1,027 | 0.8231 | 0.8348 | +1.4% | +0.1% to +2.8% | -1.3% to +4.7% |
| X5 | without own | one order | 80 | 80 | 0.6542 | 0.6583 | +0.6% | -5.1% to +7.0% | -4.5% to +6.4% |
| X5 | own 5 | one order or more | 1,107 | 1,107 | 2.7802 | 2.7796 | -0.0% | -0.3% to +0.3% | -0.8% to +0.5% |
| X5 | own 5 | several orders | 1,027 | 1,027 | 2.8935 | 2.8929 | -0.0% | -0.3% to +0.3% | -0.8% to +0.5% |
| X5 | own 5 | one order | 80 | 80 | 1.3250 | 1.3250 | +0.0% | -3.5% to +3.8% | -3.5% to +3.1% |
| X5 | own auto | one order or more | 1,107 | 1,107 | 2.9365 | 2.9479 | +0.4% | -0.1% to +0.9% | -0.2% to +1.0% |
| X5 | own auto | several orders | 1,027 | 1,027 | 3.0562 | 3.0685 | +0.4% | -0.1% to +0.9% | -0.2% to +1.0% |
| X5 | own auto | one order | 80 | 80 | 1.4000 | 1.4000 | +0.0% | -3.3% to +3.6% | -3.3% to +3.0% |
| Ta-Feng | without own | one order or more | 1,666 | 1,666 | 0.7501 | 0.7407 | -1.3% | -1.9% to -0.6% | -3.4% to +0.7% |
| Ta-Feng | without own | several orders | 1,499 | 1,499 | 0.7585 | 0.7485 | -1.3% | -2.0% to -0.6% | -3.5% to +0.6% |
| Ta-Feng | without own | one order | 167 | 167 | 0.6747 | 0.6707 | -0.6% | -2.7% to +1.5% | -3.8% to +3.0% |
| Ta-Feng | own 5 | one order or more | 1,666 | 1,666 | 2.4410 | 2.4290 | -0.5% | -0.7% to -0.2% | -2.1% to +1.1% |
| Ta-Feng | own 5 | several orders | 1,499 | 1,499 | 2.5495 | 2.5381 | -0.4% | -0.7% to -0.2% | -1.9% to +1.2% |
| Ta-Feng | own 5 | one order | 167 | 167 | 1.4671 | 1.4491 | -1.2% | -2.6% to +0.1% | -3.9% to +1.4% |
| Ta-Feng | own auto | one order or more | 1,666 | 1,666 | 2.6991 | 2.6879 | -0.4% | -0.7% to -0.2% | -1.9% to +0.7% |
| Ta-Feng | own auto | several orders | 1,499 | 1,499 | 2.8328 | 2.8223 | -0.4% | -0.6% to -0.1% | -1.8% to +0.7% |
| Ta-Feng | own auto | one order | 167 | 167 | 1.4990 | 1.4810 | -1.2% | -2.4% to +0.0% | -3.6% to +0.9% |

The rule, without `own` but where it says `"auto"`:

- the categories together, all customers: the interval lies above 0: **holds**
- Baby_Products, all customers: the interval does not lie wholly below 0: **holds**
- Baby_Products, customers with several orders: the interval does not lie wholly below 0: **holds**
- Baby_Products, customers with one order: the interval does not lie wholly below 0: **holds**
- X5, all customers: the interval does not lie wholly below 0: **holds**
- X5, customers with several orders: the interval does not lie wholly below 0: **holds**
- X5, customers with one order: the interval does not lie wholly below 0: **holds**
- Ta-Feng, all customers: the interval does not lie wholly below 0: **does not hold**
- Ta-Feng, customers with several orders: the interval does not lie wholly below 0: **does not hold**
- Ta-Feng, customers with one order: the interval does not lie wholly below 0: **holds**
- X5, all customers, `own` "auto": the interval lies above -3%: **holds**
- Ta-Feng, all customers, `own` "auto": the interval lies above -3%: **holds**

## Both, in no rule

Before is 44d18aa, and after is 1a1a761, a rehearsal.

| data | asked | customers with | requests | customers | before | after | change | 95%, over the customers | 95%, over the items |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| Baby_Products | without own | one order or more | 22,165 | 7,732 | 0.0249 | 0.0334 | +34.5% | +25.9% to +43.1% | +19.8% to +48.3% |
| Baby_Products | without own | several orders | 17,991 | 5,775 | 0.0258 | 0.0360 | +39.4% | +29.9% to +49.2% | +24.8% to +53.2% |
| Baby_Products | without own | one order | 4,174 | 4,159 | 0.0208 | 0.0225 | +8.0% | -10.3% to +26.4% | -18.4% to +33.3% |
| the categories together | without own | one order or more | 22,165 | 7,732 | 0.0249 | 0.0334 | +34.5% | +25.9% to +43.1% | +19.8% to +48.3% |
| the categories together | without own | several orders | 17,991 | 5,775 | 0.0258 | 0.0360 | +39.4% | +29.9% to +49.2% | +24.8% to +53.2% |
| the categories together | without own | one order | 4,174 | 4,159 | 0.0208 | 0.0225 | +8.0% | -10.3% to +26.4% | -18.4% to +33.3% |
| X5 | without own | one order or more | 1,107 | 1,107 | 0.7868 | 0.8220 | +4.5% | +2.2% to +6.9% | -4.8% to +14.1% |
| X5 | without own | several orders | 1,027 | 1,027 | 0.7971 | 0.8348 | +4.7% | +2.4% to +7.2% | -4.3% to +14.2% |
| X5 | without own | one order | 80 | 80 | 0.6542 | 0.6583 | +0.6% | -9.6% to +12.1% | -14.0% to +15.3% |
| X5 | own 5 | one order or more | 1,107 | 1,107 | 2.7877 | 2.7796 | -0.3% | -0.9% to +0.3% | -3.5% to +2.5% |
| X5 | own 5 | several orders | 1,027 | 1,027 | 2.9026 | 2.8929 | -0.3% | -0.9% to +0.2% | -3.4% to +2.4% |
| X5 | own 5 | one order | 80 | 80 | 1.3125 | 1.3250 | +1.0% | -2.5% to +4.8% | -7.3% to +8.9% |
| X5 | own auto | one order or more | 1,107 | 1,107 | 3.0253 | 2.9479 | -2.6% | -3.5% to -1.6% | -8.2% to +1.6% |
| X5 | own auto | several orders | 1,027 | 1,027 | 3.1538 | 3.0685 | -2.7% | -3.7% to -1.8% | -8.4% to +1.6% |
| X5 | own auto | one order | 80 | 80 | 1.3750 | 1.4000 | +1.8% | -0.6% to +5.2% | -2.4% to +7.9% |
| Ta-Feng | without own | one order or more | 1,666 | 1,666 | 0.7249 | 0.7407 | +2.2% | +0.6% to +3.8% | -4.7% to +10.0% |
| Ta-Feng | without own | several orders | 1,499 | 1,499 | 0.7323 | 0.7485 | +2.2% | +0.5% to +3.9% | -5.0% to +10.4% |
| Ta-Feng | without own | one order | 167 | 167 | 0.6587 | 0.6707 | +1.8% | -2.7% to +6.4% | -7.0% to +11.8% |
| Ta-Feng | own 5 | one order or more | 1,666 | 1,666 | 2.4366 | 2.4290 | -0.3% | -1.0% to +0.4% | -4.9% to +5.4% |
| Ta-Feng | own 5 | several orders | 1,499 | 1,499 | 2.5430 | 2.5381 | -0.2% | -0.9% to +0.5% | -4.8% to +5.5% |
| Ta-Feng | own 5 | one order | 167 | 167 | 1.4810 | 1.4491 | -2.2% | -5.3% to +0.9% | -8.5% to +4.6% |
| Ta-Feng | own auto | one order or more | 1,666 | 1,666 | 2.6739 | 2.6879 | +0.5% | -0.1% to +1.2% | -1.9% to +3.1% |
| Ta-Feng | own auto | several orders | 1,499 | 1,499 | 2.8043 | 2.8223 | +0.6% | -0.0% to +1.3% | -1.6% to +3.1% |
| Ta-Feng | own auto | one order | 167 | 167 | 1.5030 | 1.4810 | -1.5% | -4.4% to +1.5% | -7.4% to +5.0% |

## The rankers

What each build says of its own (D160, D162): what it is, the factors, the regularization and alpha of ALS, and how many requests taught it.

| data | bundles | 44d18aa | e0b7800 | 1a1a761, a rehearsal |
|---|---:|---|---|---|
| Baby_Products | 3 | 3 logistic_regression; 3 on ALS 64, 0.05, 1; 3,006 to 3,398 requests | 3 lightgbm; 3 on ALS 64, 0.05, 1; 2,499 to 2,750 requests | 3 lightgbm; 2 on ALS 64, 0.01, 40, 1 on ALS 64, 0.05, 1; 2,464 to 2,743 requests |
| X5 | 3 | 3 logistic_regression; 3 on ALS 64, 0.05, 1; 498 to 502 requests | 3 conditional_logit; 3 on ALS 64, 0.05, 1; 491 to 495 requests | 3 conditional_logit; 3 on ALS 64, 0.01, 40; 491 to 494 requests |
| Ta-Feng | 3 | 3 logistic_regression; 3 on ALS 64, 0.05, 1; 752 to 758 requests | 3 lightgbm; 3 on ALS 64, 0.05, 1; 702 to 705 requests | 3 lightgbm; 2 on ALS 64, 0.05, 1, 1 on ALS 64, 0.01, 40; 702 to 705 requests |

## Small shops

Shops of 50, 100, 200, 400, 800, 1600 customers drawn from X5's with all of their orders, judged by other customers, as `rankers.py small` has it (D162), on the settings of ALS that stood.

| requests that teach | shops | against the retrieval order: the shop alone | drawn to general weights | drawn against alone | 95%, over the shops |
|---|---:|---:|---:|---:|---|
| no request | 0 | | | | |
| 1 to 9 | 0 | | | | |
| 10 to 99 | 7 | +198.2% | +210.5% | +4.1% | +0.7% to +7.5% |
| 100 to 499 | 1 | +335.3% | +332.3% | -0.7% | -0.7% to -0.7% |
| 1 to 499 | 8 | +214.4% | +224.8% | +3.3% | +0.3% to +6.5% |

By itself: small shops drawn from X5, 1 to 499 requests teach: the interval of the ranker drawn to general weights against what the shop alone teaches does not lie wholly below 0: **holds**.

## The data

- X5: SHA-256 `df2e6e55ee5fca68873a1a0dd2b80e5013eb9b42994f5448b253f49b22bbd57c`
- Ta-Feng: SHA-256 `44d5ea3b4a9bb5247f48bb054e8e8334e3d97f0cd4c21647229ad25781168794`
- Baby_Products.train: SHA-256 `341ab28f153e250ae90ba795a5f4cc9e8b07c6e48823f848d591f9b8cc16e399`
- Baby_Products.valid: SHA-256 `7fffd5c1ee1094f236e15922ac63d01912a410851bc3a1f73017492377df37a0`
- Baby_Products.test: SHA-256 `4ff526af29d244f20fa2883b984831b2686b474a09faa61885353afda156bf7d`

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
