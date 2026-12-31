# How old a file of lists for a shop's e-mails may be

Written by `tools/bundle/mail_age.py table`. What is counted, and what is written for each outcome, was fixed before (docs/DECISIONS.md, D453).

## uci

1,431 customers and 1,853 e-mails. Of 100 products shown:

| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |
|---:|---:|---|---:|---|---:|---|---:|---:|---:|
| 0 | 10.564 |  | 5.383 | +5.181 (+4.342 to +6.038) | 5.383 | +5.181 (+4.342 to +6.038) | 4.304 | 11.279 | 12.965 |
| 7 | 8.675 | 17.9% (12.6% to 23.0%) | 4.938 | +3.737 (+2.968 to +4.519) | 5.383 | +3.292 (+2.508 to +4.092) | 5.046 | 9.593 | 12.709 |
| 14 | 7.609 | 28.0% (21.5% to 34.0%) | 4.385 | +3.225 (+2.532 to +3.925) | 5.383 | +2.226 (+1.471 to +2.997) | 6.382 | 8.918 | 11.819 |
| 21 | 6.597 | 37.5% (31.2% to 43.3%) | 3.872 | +2.725 (+2.091 to +3.366) | 5.383 | +1.214 (+0.494 to +1.953) | 7.447 | 8.149 | 11.036 |
| 28 | 6.287 | 40.5% (34.8% to 46.0%) | 3.656 | +2.631 (+2.012 to +3.267) | 5.383 | +0.904 (+0.178 to +1.631) | 8.014 | 7.690 | 10.793 |

## cosmetics

8,423 customers and 9,815 e-mails. Of 100 products shown:

| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |
|---:|---:|---|---:|---|---:|---|---:|---:|---:|
| 0 | 4.017 |  | 2.583 | +1.434 (+1.253 to +1.617) | 2.583 | +1.434 (+1.253 to +1.617) | 0.000 | 4.017 | 3.278 |
| 7 | 3.754 | 6.5% (3.6% to 9.5%) | 2.504 | +1.251 (+1.081 to +1.418) | 2.583 | +1.172 (+1.003 to +1.339) | 0.644 | 3.821 | 3.097 |
| 14 | 3.533 | 12.0% (8.7% to 15.4%) | 2.343 | +1.190 (+1.032 to +1.351) | 2.583 | +0.950 (+0.780 to +1.124) | 1.276 | 3.660 | 2.863 |
| 21 | 3.377 | 15.9% (12.2% to 19.5%) | 2.328 | +1.049 (+0.896 to +1.202) | 2.583 | +0.795 (+0.620 to +0.965) | 1.923 | 3.548 | 2.904 |
| 28 | 3.197 | 20.4% (16.8% to 23.9%) | 2.435 | +0.762 (+0.619 to +0.905) | 2.583 | +0.614 (+0.454 to +0.776) | 2.720 | 3.449 | 3.133 |

## electronics

11,568 customers and 12,729 e-mails. Of 100 products shown:

| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |
|---:|---:|---|---:|---|---:|---|---:|---:|---:|
| 0 | 0.829 |  | 0.542 | +0.287 (+0.206 to +0.368) | 0.542 | +0.287 (+0.206 to +0.368) | 0.000 | 0.829 | 0.595 |
| 7 | 0.695 | 16.1% (9.6% to 22.5%) | 0.524 | +0.171 (+0.096 to +0.247) | 0.542 | +0.153 (+0.079 to +0.227) | 0.171 | 0.719 | 0.575 |
| 14 | 0.579 | 30.1% (23.1% to 36.8%) | 0.485 | +0.094 (+0.030 to +0.157) | 0.542 | +0.037 (-0.031 to +0.106) | 0.373 | 0.628 | 0.528 |
| 21 | 0.520 | 37.2% (30.2% to 44.0%) | 0.460 | +0.061 (+0.006 to +0.118) | 0.542 | -0.022 (-0.086 to +0.043) | 0.524 | 0.566 | 0.505 |
| 28 | 0.448 | 46.0% (39.1% to 52.4%) | 0.420 | +0.027 (-0.024 to +0.078) | 0.542 | -0.094 (-0.161 to -0.030) | 0.658 | 0.495 | 0.471 |

## uci, cut to 2,000 orders

1,032 customers and 2,281 e-mails, of 20 shops; 0 of 20 had too few orders for a bundle. Of 100 products shown:

| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |
|---:|---:|---|---:|---|---:|---|---:|---:|---:|
| 0 | 6.445 |  | 4.592 | +1.852 (+1.176 to +2.563) | 4.592 | +1.852 (+1.176 to +2.563) | 14.456 | 7.815 | 10.533 |
| 7 | 5.787 | 10.2% (2.3% to 17.6%) | 3.617 | +2.170 (+1.545 to +2.819) | 4.592 | +1.195 (+0.533 to +1.863) | 15.147 | 7.288 | 9.612 |
| 14 | 4.680 | 27.4% (19.1% to 35.0%) | 2.762 | +1.918 (+1.321 to +2.527) | 4.592 | +0.088 (-0.607 to +0.774) | 15.914 | 6.423 | 8.560 |
| 21 | 4.285 | 33.5% (24.9% to 41.2%) | 2.576 | +1.710 (+1.130 to +2.321) | 4.592 | -0.307 (-0.970 to +0.361) | 15.980 | 6.006 | 8.056 |
| 28 | 4.154 | 35.5% (27.0% to 43.0%) | 2.663 | +1.491 (+0.971 to +2.023) | 4.592 | -0.438 (-1.114 to +0.234) | 16.057 | 5.776 | 7.847 |

## cosmetics, cut to 2,000 orders

2,237 customers and 2,995 e-mails, of 20 shops; 0 of 20 had too few orders for a bundle. Of 100 products shown:

| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |
|---:|---:|---|---:|---|---:|---|---:|---:|---:|
| 0 | 2.846 |  | 2.262 | +0.584 (+0.341 to +0.832) | 2.262 | +0.584 (+0.341 to +0.832) | 0.000 | 2.846 | 2.988 |
| 7 | 2.780 | 2.3% (-6.2% to 10.0%) | 2.279 | +0.501 (+0.247 to +0.756) | 2.262 | +0.518 (+0.272 to +0.765) | 0.476 | 2.821 | 2.930 |
| 14 | 2.838 | 0.3% (-9.2% to 8.8%) | 2.262 | +0.576 (+0.341 to +0.805) | 2.262 | +0.576 (+0.321 to +0.835) | 1.027 | 2.938 | 2.855 |
| 21 | 2.546 | 10.6% (2.3% to 18.3%) | 2.137 | +0.409 (+0.187 to +0.630) | 2.262 | +0.284 (+0.025 to +0.536) | 1.661 | 2.679 | 2.763 |
| 28 | 2.462 | 13.5% (4.7% to 21.7%) | 2.237 | +0.225 (+0.000 to +0.453) | 2.262 | +0.200 (-0.050 to +0.454) | 2.229 | 2.621 | 2.972 |

## electronics, cut to 2,000 orders

510 customers and 575 e-mails, of 7 shops; 13 of 20 had too few orders for a bundle. Of 100 products shown:

| Days since the export | the file: bought, new to them | lost against a file of the day | best sellers of the export's day | the file less these | best sellers of the e-mail's day | the file less these | in the file, bought before the e-mail | the file: bought, new or not | best sellers: bought, new or not |
|---:|---:|---|---:|---|---:|---|---:|---:|---:|
| 0 | 0.435 |  | 0.435 | +0.000 (+0.000 to +0.000) | 0.435 | +0.000 (+0.000 to +0.000) | 0.000 | 0.435 | 0.522 |
| 7 | 0.391 | 10.0% (0.0% to 33.3%) | 0.391 | +0.000 (+0.000 to +0.000) | 0.435 | -0.043 (-0.133 to +0.000) | 0.174 | 0.391 | 0.435 |
| 14 | 0.304 | 30.0% (0.0% to 62.5%) | 0.261 | +0.043 (+0.000 to +0.132) | 0.435 | -0.130 (-0.303 to +0.000) | 0.348 | 0.304 | 0.304 |
| 21 | 0.304 | 30.0% (0.0% to 62.5%) | 0.261 | +0.043 (+0.000 to +0.132) | 0.435 | -0.130 (-0.303 to +0.000) | 0.391 | 0.304 | 0.304 |
| 28 | 0.261 | 40.0% (9.1% to 75.0%) | 0.217 | +0.043 (+0.000 to +0.132) | 0.435 | -0.174 (-0.356 to -0.042) | 0.348 | 0.261 | 0.304 |

## By the rule of D453

- Whole shops: a week costs a tenth or more at uci, electronics; the file is above the best sellers at each up to 21 days; above those of the e-mail's day up to 7 days; a file of the day is above them at each
- Small shops: a week costs a tenth or more at uci; at no age is the file above the best sellers at each; nor above those of the e-mail's day; a file of the day is not above them at electronics
