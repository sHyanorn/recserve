# Rows from views at a shop that nobody here had read

`yoochoose.py` at 6b12c28a, by the rule of docs/DECISIONS.md, D375. The data are those of the RecSys Challenge 2015 by YOOCHOOSE GmbH, CC BY-NC-ND 4.0. sha256: `yoochoose-clicks.dat` 0deaf041a4f60955928fe8430e525a1dbf38e9013c7482420973e4aa492fa762, `yoochoose-buys.dat` 0c5c0f5084da2ff703c15d7d72298136e4243806adc3e29eccfa920ce3e24e23.

**Passed.** Against the mix the rows find +22.6% (+20.3% to +25.0%), against the best of today's requests +31.8% (+29.4% to +34.3%). The line is 10% more than both, with both whole intervals above 0.

The build has 2014-04-01 to 2014-09-02, with 28,107,752 clicks and 961,428 purchases. The period is 2014-09-03 to 2014-09-30. Asked are 65,157 pages of 20,000 sessions. The page's product has a category at 70% of them, and a row at 67%, with any number of sessions at 67%.

Of 100 products shown, those that the session buys and had not looked at before. The first two changes of the rows in bold decide, and nothing else here.

| way | right of 100 | over the mix | over today's best | right of 100, the first four | over the mix | right of 100, without the product that comes next | over the mix | places of ten that the way fills |
|---|---:|---|---|---:|---|---:|---|---:|
| best sellers of 14 days | 0.305 | -72.6% (-74.2% to -70.9%) | -70.5% (-72.3% to -68.7%) | 0.242 | -85.5% (-87.0% to -83.9%) | 0.181 | -66.9% (-69.4% to -64.4%) | 10.0 |
| best sellers of the page's category | 0.649 | -41.6% (-43.6% to -39.6%) | -37.2% (-39.5% to -34.8%) | 0.719 | -57.1% (-59.3% to -54.7%) | 0.344 | -37.1% (-39.9% to -34.3%) | 7.2 |
| the row from orders of the page's product (today) | 1.033 | -7.0% (-8.2% to -5.8%) |  | 1.648 | -1.5% (-3.2% to +0.2%) | 0.501 | -8.4% (-10.2% to -6.6%) | 6.2 |
| the mix | 1.111 |  | +7.5% (+6.1% to +8.9%) | 1.674 |  | 0.546 |  | 8.4 |
| **rows from views, five sessions and five** | 1.362 | +22.6% (+20.3% to +25.0%) | +31.8% (+29.4% to +34.3%) | 2.134 | +27.5% (+24.1% to +31.0%) | 0.611 | +11.8% (+8.8% to +14.9%) | 7.7 |
| rows from views, any number of sessions | 1.357 | +22.2% (+19.9% to +24.6%) | +31.4% (+29.0% to +33.9%) | 2.132 | +27.4% (+23.9% to +30.9%) | 0.607 | +11.2% (+8.2% to +14.3%) | 7.9 |
