# Orders of a customer's own items

`again.py order` at ada7478, from what `again.py read` computed. Right items among the ten, own + new, and the mean number of own items shown. The mean over three seeds of ALS.

In 5, 8 or 10 places the own items stand first, by the score that the row names, and new ones fill the rest. In one list both kinds stand by how likely they are to be bought: a logistic regression on the requests that teach the ranker turns a score into that, and the ranker's scores are moved until the ten best new items of those requests are bought as often as they say.

The chosen one is: weights for the ranker's, times, one list.

## The chosen one against the others

The difference in right items with its 95% interval over 10,000 draws of the customers, and the ratio. The best fixed `own` and the best setting of BM25 are the best for these very requests.

| shop | customers with | requests | the chosen one | less `own` 5 | less the best fixed `own` | less BM25, the comparison's setting | less BM25, its best setting |
|---|---|---:|---:|---|---|---|---|
| `uci` | several orders | 11,189 | 3.2550 | +1.0976 (+1.0515 to +1.1433), 1.51 times | +0.4165 (+0.3883 to +0.4449), 1.15 times, at 10 | +0.6506 (+0.6109 to +0.6899), 1.25 times | +0.5678 (+0.5312 to +0.6044), 1.21 times, setting 3 |
| `uci` | one order | 1,769 | 2.0492 | +0.6834 (+0.6145 to +0.7549), 1.50 times | +0.5468 (+0.4867 to +0.6069), 1.36 times, at 10 | +0.3697 (+0.3073 to +0.4336), 1.22 times | +0.2538 (+0.1962 to +0.3115), 1.14 times, setting 3 |
| `electronics` | several orders | 20,557 | 0.1628 | +0.0065 (+0.0043 to +0.0089), 1.04 times | +0.0010 (-0.0003 to +0.0023), 1.01 times, at 9 | +0.0088 (+0.0052 to +0.0122), 1.06 times | +0.0088 (+0.0052 to +0.0122), 1.06 times, setting 6 |
| `electronics` | one order | 19,915 | 0.1046 | +0.0008 (+0.0001 to +0.0016), 1.01 times | -0.0004 (-0.0007 to -0.0001), 1.00 times, at 9 | +0.0157 (+0.0125 to +0.0190), 1.18 times | +0.0157 (+0.0125 to +0.0190), 1.18 times, setting 6 |
| `cosmetics` | several orders | 4,254 | 0.8036 | +0.1433 (+0.1237 to +0.1633), 1.22 times | +0.0973 (+0.0798 to +0.1149), 1.14 times, at 8 | +0.1508 (+0.1281 to +0.1730), 1.23 times | +0.1508 (+0.1281 to +0.1730), 1.23 times, setting 6 |
| `cosmetics` | one order | 6,583 | 0.6093 | +0.0687 (+0.0564 to +0.0814), 1.13 times | +0.0370 (+0.0283 to +0.0460), 1.06 times, at 9 | +0.0726 (+0.0588 to +0.0863), 1.14 times | +0.0726 (+0.0588 to +0.0863), 1.14 times, setting 6 |

## The first 5 of the ten places

Right items there. Own items first is a list whose number of own places is that of the one list.

| | `uci`, several orders | `uci`, one order | `electronics`, several orders | `electronics`, one order | `cosmetics`, several orders | `cosmetics`, one order |
|---|---:|---:|---:|---:|---:|---:|
| today's `own` 5 | 1.6613 | 0.8070 | 0.1242 | 0.0814 | 0.4528 | 0.3430 |
| the chosen one, likeliest first | 1.8917 | 1.2482 | 0.1227 | 0.0803 | 0.5474 | 0.4165 |
| the chosen one, own items first | 1.9068 | 1.2678 | 0.1244 | 0.0812 | 0.5266 | 0.3923 |

## Every order, customers with several orders

| | `uci`, 11,189 requests | `electronics`, 20,557 requests | `cosmetics`, 4,254 requests |
|---|---|---|---|
| own 0 | 0.8447 (0.000 + 0.845, 0.0) | 0.0614 (0.000 + 0.061, 0.0) | 0.3289 (0.000 + 0.329, 0.0) |
| own 1 | 1.1930 (0.412 + 0.781, 1.0) | 0.1107 (0.054 + 0.057, 1.0) | 0.4641 (0.157 + 0.307, 1.0) |
| own 2 | 1.4853 (0.769 + 0.717, 2.0) | 0.1324 (0.080 + 0.052, 2.0) | 0.5412 (0.257 + 0.284, 2.0) |
| own 3 | 1.7329 (1.085 + 0.648, 3.0) | 0.1443 (0.095 + 0.049, 2.7) | 0.5896 (0.330 + 0.260, 3.0) |
| own 4 | 1.9558 (1.379 + 0.576, 4.0) | 0.1512 (0.105 + 0.046, 3.2) | 0.6316 (0.397 + 0.235, 4.0) |
| own 5 | 2.1573 (1.659 + 0.498, 4.9) | 0.1562 (0.112 + 0.044, 3.6) | 0.6602 (0.450 + 0.211, 4.9) |
| own 6 | 2.3299 (1.916 + 0.414, 5.9) | 0.1583 (0.117 + 0.042, 3.9) | 0.6834 (0.496 + 0.187, 5.8) |
| own 7 | 2.4925 (2.170 + 0.322, 6.9) | 0.1599 (0.120 + 0.040, 4.1) | 0.6957 (0.536 + 0.159, 6.7) |
| own 8 | 2.6318 (2.403 + 0.229, 7.8) | 0.1612 (0.123 + 0.039, 4.3) | 0.7062 (0.576 + 0.130, 7.6) |
| own 9 | 2.7395 (2.614 + 0.125, 8.8) | 0.1618 (0.124 + 0.038, 4.4) | 0.6994 (0.610 + 0.089, 8.5) |
| own 10 | 2.8385 (2.830 + 0.008, 9.8) | 0.1618 (0.126 + 0.036, 4.5) | 0.6669 (0.647 + 0.020, 9.3) |
| times bought, the latest first among equals (D092), 5 places | 2.1573 (1.659 + 0.498, 4.9) | 0.1562 (0.112 + 0.044, 3.6) | 0.6602 (0.450 + 0.211, 4.9) |
| times bought, the latest first among equals (D092), 8 places | 2.6318 (2.403 + 0.229, 7.8) | 0.1612 (0.123 + 0.039, 4.3) | 0.7062 (0.576 + 0.130, 7.6) |
| times bought, the latest first among equals (D092), 10 places | 2.8385 (2.830 + 0.008, 9.8) | 0.1618 (0.126 + 0.036, 4.5) | 0.6669 (0.647 + 0.020, 9.3) |
| times bought, the latest first among equals (D092), one list | 2.7968 (2.657 + 0.140, 8.7) | 0.1611 (0.124 + 0.037, 4.5) | 0.6855 (0.544 + 0.142, 7.2) |
| the latest first, 5 places | 1.6087 (1.111 + 0.498, 4.9) | 0.1555 (0.111 + 0.044, 3.6) | 0.5387 (0.328 + 0.211, 4.9) |
| the latest first, 8 places | 1.9536 (1.725 + 0.229, 7.8) | 0.1612 (0.123 + 0.039, 4.3) | 0.6141 (0.484 + 0.130, 7.6) |
| the latest first, 10 places | 2.1188 (2.110 + 0.008, 9.8) | 0.1621 (0.126 + 0.036, 4.5) | 0.5912 (0.571 + 0.020, 9.3) |
| the latest first, one list | 2.0925 (1.961 + 0.131, 8.9) | 0.1569 (0.116 + 0.041, 3.5) | 0.5995 (0.475 + 0.124, 7.6) |
| times bought, each worth half after 14 days, 5 places | 2.0249 (1.527 + 0.498, 4.9) | 0.1557 (0.112 + 0.044, 3.6) | 0.6283 (0.418 + 0.211, 4.9) |
| times bought, each worth half after 14 days, 8 places | 2.4364 (2.208 + 0.229, 7.8) | 0.1613 (0.123 + 0.039, 4.3) | 0.6783 (0.548 + 0.130, 7.6) |
| times bought, each worth half after 14 days, 10 places | 2.6063 (2.598 + 0.008, 9.8) | 0.1621 (0.126 + 0.036, 4.5) | 0.6443 (0.624 + 0.020, 9.3) |
| times bought, each worth half after 14 days, one list | 2.5564 (2.410 + 0.146, 8.8) | 0.1531 (0.110 + 0.043, 3.0) | 0.6657 (0.543 + 0.123, 7.7) |
| times bought, each worth half after 28 days, 5 places | 2.0520 (1.554 + 0.498, 4.9) | 0.1554 (0.111 + 0.044, 3.6) | 0.6407 (0.430 + 0.211, 4.9) |
| times bought, each worth half after 28 days, 8 places | 2.4777 (2.249 + 0.229, 7.8) | 0.1610 (0.123 + 0.039, 4.3) | 0.6888 (0.559 + 0.130, 7.6) |
| times bought, each worth half after 28 days, 10 places | 2.6578 (2.649 + 0.008, 9.8) | 0.1621 (0.126 + 0.036, 4.5) | 0.6514 (0.631 + 0.020, 9.3) |
| times bought, each worth half after 28 days, one list | 2.6138 (2.469 + 0.145, 8.8) | 0.1553 (0.113 + 0.042, 3.2) | 0.6748 (0.552 + 0.123, 7.6) |
| times bought, each worth half after 56 days, 5 places | 2.0990 (1.601 + 0.498, 4.9) | 0.1555 (0.111 + 0.044, 3.6) | 0.6490 (0.438 + 0.211, 4.9) |
| times bought, each worth half after 56 days, 8 places | 2.5519 (2.323 + 0.229, 7.8) | 0.1612 (0.123 + 0.039, 4.3) | 0.6973 (0.567 + 0.130, 7.6) |
| times bought, each worth half after 56 days, 10 places | 2.7470 (2.739 + 0.008, 9.8) | 0.1620 (0.126 + 0.036, 4.5) | 0.6587 (0.638 + 0.020, 9.3) |
| times bought, each worth half after 56 days, one list | 2.7166 (2.578 + 0.139, 8.8) | 0.1577 (0.117 + 0.041, 3.6) | 0.6861 (0.559 + 0.127, 7.6) |
| times bought, each worth half after 112 days, 5 places | 2.1498 (1.652 + 0.498, 4.9) | 0.1555 (0.111 + 0.044, 3.6) | 0.6494 (0.439 + 0.211, 4.9) |
| times bought, each worth half after 112 days, 8 places | 2.6201 (2.391 + 0.229, 7.8) | 0.1613 (0.123 + 0.039, 4.3) | 0.6975 (0.568 + 0.130, 7.6) |
| times bought, each worth half after 112 days, 10 places | 2.8232 (2.815 + 0.008, 9.8) | 0.1620 (0.126 + 0.036, 4.5) | 0.6589 (0.639 + 0.020, 9.3) |
| times bought, each worth half after 112 days, one list | 2.8068 (2.678 + 0.129, 8.9) | 0.1602 (0.122 + 0.038, 4.2) | 0.6894 (0.560 + 0.130, 7.6) |
| TIFU-KNN's vector of the customer, without neighbours, 5 places | 2.1450 (1.647 + 0.498, 4.9) | 0.1558 (0.112 + 0.044, 3.6) | 0.6384 (0.428 + 0.211, 4.9) |
| TIFU-KNN's vector of the customer, without neighbours, 8 places | 2.6130 (2.384 + 0.229, 7.8) | 0.1617 (0.123 + 0.039, 4.3) | 0.6860 (0.556 + 0.130, 7.6) |
| TIFU-KNN's vector of the customer, without neighbours, 10 places | 2.8217 (2.813 + 0.008, 9.8) | 0.1624 (0.126 + 0.036, 4.5) | 0.6481 (0.628 + 0.020, 9.3) |
| TIFU-KNN's vector of the customer, without neighbours, one list | 2.7994 (2.720 + 0.080, 9.2) | 0.1599 (0.120 + 0.040, 4.0) | 0.6718 (0.543 + 0.129, 7.5) |
| how many of the item's customers bought it again (RCP), 5 places | 1.9108 (1.413 + 0.498, 4.9) | 0.1516 (0.108 + 0.044, 3.6) | 0.6967 (0.486 + 0.211, 4.9) |
| how many of the item's customers bought it again (RCP), 8 places | 2.3184 (2.090 + 0.229, 7.8) | 0.1590 (0.120 + 0.039, 4.3) | 0.7902 (0.660 + 0.130, 7.6) |
| how many of the item's customers bought it again (RCP), 10 places | 2.5050 (2.497 + 0.008, 9.8) | 0.1608 (0.125 + 0.036, 4.5) | 0.7647 (0.744 + 0.020, 9.3) |
| how many of the item's customers bought it again (RCP), one list | 2.4685 (2.405 + 0.063, 9.3) | 0.1597 (0.123 + 0.037, 4.4) | 0.7906 (0.679 + 0.112, 8.0) |
| RCP by the item's usual days between (ATD), 5 places | 2.0485 (1.550 + 0.498, 4.9) | 0.1570 (0.113 + 0.044, 3.6) | 0.6741 (0.464 + 0.211, 4.9) |
| RCP by the item's usual days between (ATD), 8 places | 2.5190 (2.290 + 0.229, 7.8) | 0.1625 (0.124 + 0.039, 4.3) | 0.7542 (0.624 + 0.130, 7.6) |
| RCP by the item's usual days between (ATD), 10 places | 2.7265 (2.718 + 0.008, 9.8) | 0.1629 (0.127 + 0.036, 4.5) | 0.7233 (0.703 + 0.020, 9.3) |
| RCP by the item's usual days between (ATD), one list | 2.6958 (2.609 + 0.087, 9.1) | 0.1586 (0.115 + 0.043, 3.0) | 0.7518 (0.636 + 0.115, 7.8) |
| RCP by the customer's own rate (PG), 5 places | 2.0812 (1.583 + 0.498, 4.9) | 0.1568 (0.113 + 0.044, 3.6) | 0.6553 (0.445 + 0.211, 4.9) |
| RCP by the customer's own rate (PG), 8 places | 2.5661 (2.337 + 0.229, 7.8) | 0.1613 (0.123 + 0.039, 4.3) | 0.7516 (0.622 + 0.130, 7.6) |
| RCP by the customer's own rate (PG), 10 places | 2.7854 (2.777 + 0.008, 9.8) | 0.1621 (0.126 + 0.036, 4.5) | 0.7283 (0.708 + 0.020, 9.3) |
| RCP by the customer's own rate (PG), one list | 2.7571 (2.687 + 0.070, 9.3) | 0.1593 (0.119 + 0.040, 3.7) | 0.7522 (0.636 + 0.116, 7.8) |
| RCP by that rate, highest at the customer's usual days between (MPG), 5 places | 2.0572 (1.559 + 0.498, 4.9) | 0.1565 (0.112 + 0.044, 3.6) | 0.6454 (0.435 + 0.211, 4.9) |
| RCP by that rate, highest at the customer's usual days between (MPG), 8 places | 2.5231 (2.294 + 0.229, 7.8) | 0.1612 (0.123 + 0.039, 4.3) | 0.7312 (0.601 + 0.130, 7.6) |
| RCP by that rate, highest at the customer's usual days between (MPG), 10 places | 2.7466 (2.738 + 0.008, 9.8) | 0.1619 (0.126 + 0.036, 4.5) | 0.7104 (0.690 + 0.020, 9.3) |
| RCP by that rate, highest at the customer's usual days between (MPG), one list | 2.7147 (2.643 + 0.072, 9.2) | 0.1590 (0.119 + 0.040, 3.7) | 0.7303 (0.614 + 0.116, 7.8) |
| weights for times, one list | 2.7357 (2.608 + 0.128, 8.8) | 0.1588 (0.122 + 0.037, 4.5) | 0.6853 (0.550 + 0.136, 7.4) |
| weights for times, days, one list | 2.8046 (2.686 + 0.118, 8.9) | 0.1578 (0.116 + 0.041, 3.5) | 0.6829 (0.555 + 0.128, 7.5) |
| weights for times, since, one list | 2.8073 (2.720 + 0.087, 9.2) | 0.1619 (0.124 + 0.038, 4.3) | 0.7021 (0.574 + 0.128, 7.7) |
| weights for times, window_count, one list | 3.1708 (3.113 + 0.057, 9.3) | 0.1623 (0.126 + 0.037, 4.5) | 0.8111 (0.697 + 0.115, 7.8) |
| weights for times, window_count, vector_score, one list | 3.1983 (3.144 + 0.054, 9.3) | 0.1626 (0.126 + 0.037, 4.4) | 0.8111 (0.691 + 0.120, 7.7) |
| weights for the ranker's, one list | 2.9916 (2.941 + 0.051, 9.3) | 0.1625 (0.124 + 0.038, 4.2) | 0.7418 (0.621 + 0.121, 7.8) |
| weights for the ranker's, times, one list | 3.2550 (3.203 + 0.052, 9.3) | 0.1628 (0.124 + 0.039, 4.2) | 0.8036 (0.679 + 0.124, 7.7) |
| weights for the ranker's, times, 5 places | 2.4026 (1.905 + 0.498, 4.9) | 0.1564 (0.112 + 0.044, 3.6) | 0.7341 (0.524 + 0.211, 4.9) |
| weights for the ranker's, times, 8 places | 2.9943 (2.766 + 0.229, 7.8) | 0.1616 (0.123 + 0.039, 4.3) | 0.8058 (0.676 + 0.130, 7.6) |
| weights for the ranker's, times, 10 places | 3.2709 (3.262 + 0.008, 9.8) | 0.1627 (0.127 + 0.036, 4.5) | 0.7704 (0.750 + 0.020, 9.3) |
| weights for the ranker's, times, one list, the ranker's score as it is | 3.2474 (3.180 + 0.067, 9.2) | 0.1541 (0.107 + 0.047, 3.1) | 0.7928 (0.640 + 0.153, 7.0) |
| weights for the ranker's, times, since, one list | 3.2501 (3.199 + 0.051, 9.4) | 0.1636 (0.125 + 0.039, 4.2) | 0.8088 (0.684 + 0.125, 7.7) |
| weights for the ranker's, times, days, one list | 3.2313 (3.182 + 0.050, 9.4) | 0.1609 (0.118 + 0.043, 3.3) | 0.7862 (0.665 + 0.122, 7.8) |
| weights for the ranker's, times, rcp, one list | 3.2734 (3.223 + 0.051, 9.4) | 0.1624 (0.123 + 0.039, 4.2) | 0.8490 (0.728 + 0.121, 7.8) |
| weights for the ranker's less vector_score, times, one list | 3.2256 (3.175 + 0.051, 9.4) | 0.1619 (0.123 + 0.039, 4.2) | 0.8063 (0.683 + 0.123, 7.8) |
| weights for the ranker's less cooc_count, times, one list | 3.2442 (3.190 + 0.054, 9.3) | 0.1621 (0.123 + 0.039, 4.2) | 0.8122 (0.686 + 0.126, 7.7) |
| weights for the ranker's less popular_score, times, one list | 3.2546 (3.203 + 0.052, 9.3) | 0.1628 (0.124 + 0.039, 4.2) | 0.8049 (0.680 + 0.124, 7.7) |
| weights for the ranker's less item_norm, times, one list | 3.2091 (3.154 + 0.055, 9.3) | 0.1623 (0.123 + 0.039, 4.2) | 0.8084 (0.684 + 0.124, 7.7) |
| weights for the ranker's less last_item_cosine, times, one list | 3.2577 (3.206 + 0.052, 9.3) | 0.1622 (0.124 + 0.038, 4.3) | 0.8043 (0.680 + 0.125, 7.7) |
| weights for the ranker's less log_history_len, times, one list | 3.2563 (3.207 + 0.049, 9.4) | 0.1621 (0.124 + 0.038, 4.2) | 0.7935 (0.674 + 0.120, 7.7) |
| weights for the ranker's less window_count, times, one list | 3.0481 (2.975 + 0.073, 9.2) | 0.1611 (0.122 + 0.039, 4.2) | 0.7866 (0.657 + 0.130, 7.6) |
| weights for the ranker's less item_age, times, one list | 3.2575 (3.206 + 0.052, 9.3) | 0.1631 (0.125 + 0.038, 4.3) | 0.8058 (0.681 + 0.125, 7.7) |
| BM25 without its filter, setting 1 | 2.6043 (2.524 + 0.081, 8.8) | 0.1366 (0.120 + 0.016, 4.5) | 0.4892 (0.468 + 0.021, 9.0) |
| BM25 without its filter, setting 2 | 2.6578 (2.565 + 0.093, 8.6) | 0.1367 (0.120 + 0.016, 4.5) | 0.4751 (0.454 + 0.021, 9.1) |
| BM25 without its filter, setting 3 | 2.6871 (2.592 + 0.095, 8.6) | 0.1371 (0.121 + 0.017, 4.5) | 0.4605 (0.441 + 0.020, 9.1) |
| BM25 without its filter, setting 4 | 0.7667 (0.728 + 0.039, 3.2) | 0.1149 (0.107 + 0.008, 4.0) | 0.3496 (0.336 + 0.014, 7.9) |
| BM25 without its filter, setting 5 | 0.9384 (0.896 + 0.043, 3.9) | 0.1160 (0.108 + 0.008, 4.1) | 0.3592 (0.346 + 0.013, 8.2) |
| BM25 without its filter, setting 6 | 2.3368 (2.167 + 0.170, 6.9) | 0.1540 (0.125 + 0.029, 4.5) | 0.6528 (0.627 + 0.026, 9.1) |

## Every order, customers with one order

| | `uci`, 1,769 requests | `electronics`, 19,915 requests | `cosmetics`, 6,583 requests |
|---|---|---|---|
| own 0 | 0.9167 (0.000 + 0.917, 0.0) | 0.0516 (0.000 + 0.052, 0.0) | 0.3265 (0.000 + 0.326, 0.0) |
| own 1 | 1.0252 (0.170 + 0.855, 1.0) | 0.0923 (0.044 + 0.048, 1.0) | 0.3940 (0.088 + 0.306, 1.0) |
| own 2 | 1.1210 (0.327 + 0.794, 1.9) | 0.0990 (0.052 + 0.047, 1.2) | 0.4490 (0.165 + 0.284, 1.9) |
| own 3 | 1.2208 (0.488 + 0.733, 2.8) | 0.1015 (0.055 + 0.046, 1.3) | 0.4901 (0.226 + 0.264, 2.8) |
| own 4 | 1.2958 (0.631 + 0.665, 3.7) | 0.1028 (0.057 + 0.046, 1.4) | 0.5213 (0.280 + 0.242, 3.6) |
| own 5 | 1.3657 (0.777 + 0.588, 4.6) | 0.1038 (0.058 + 0.046, 1.4) | 0.5406 (0.319 + 0.221, 4.3) |
| own 6 | 1.3976 (0.901 + 0.497, 5.4) | 0.1042 (0.058 + 0.046, 1.4) | 0.5528 (0.352 + 0.201, 4.9) |
| own 7 | 1.4238 (1.025 + 0.398, 6.2) | 0.1045 (0.059 + 0.046, 1.4) | 0.5626 (0.383 + 0.180, 5.5) |
| own 8 | 1.4679 (1.159 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5698 (0.409 + 0.161, 6.0) |
| own 9 | 1.4890 (1.287 + 0.202, 7.8) | 0.1050 (0.059 + 0.046, 1.4) | 0.5723 (0.434 + 0.138, 6.4) |
| own 10 | 1.5024 (1.410 + 0.093, 8.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.5543 (0.453 + 0.102, 6.8) |
| times bought, the latest first among equals (D092), 5 places | 1.3657 (0.777 + 0.588, 4.6) | 0.1038 (0.058 + 0.046, 1.4) | 0.5406 (0.319 + 0.221, 4.3) |
| times bought, the latest first among equals (D092), 8 places | 1.4679 (1.159 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5698 (0.409 + 0.161, 6.0) |
| times bought, the latest first among equals (D092), 10 places | 1.5024 (1.410 + 0.093, 8.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.5543 (0.453 + 0.102, 6.8) |
| times bought, the latest first among equals (D092), one list | 1.4034 (1.053 + 0.351, 6.5) | 0.1048 (0.059 + 0.046, 1.4) | 0.5630 (0.396 + 0.167, 5.8) |
| the latest first, 5 places | 1.3612 (0.773 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5355 (0.314 + 0.221, 4.3) |
| the latest first, 8 places | 1.4622 (1.154 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5611 (0.400 + 0.161, 6.0) |
| the latest first, 10 places | 1.4820 (1.389 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5447 (0.443 + 0.102, 6.8) |
| the latest first, one list | 1.4848 (1.229 + 0.256, 7.5) | 0.1033 (0.057 + 0.046, 1.3) | 0.5551 (0.383 + 0.173, 5.7) |
| times bought, each worth half after 14 days, 5 places | 1.3612 (0.773 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5355 (0.314 + 0.221, 4.3) |
| times bought, each worth half after 14 days, 8 places | 1.4622 (1.154 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5611 (0.400 + 0.161, 6.0) |
| times bought, each worth half after 14 days, 10 places | 1.4820 (1.389 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5447 (0.443 + 0.102, 6.8) |
| times bought, each worth half after 14 days, one list | 1.4635 (1.154 + 0.309, 6.9) | 0.1005 (0.053 + 0.047, 1.1) | 0.5484 (0.373 + 0.175, 5.6) |
| times bought, each worth half after 28 days, 5 places | 1.3612 (0.773 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5355 (0.314 + 0.221, 4.3) |
| times bought, each worth half after 28 days, 8 places | 1.4622 (1.154 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5611 (0.400 + 0.161, 6.0) |
| times bought, each worth half after 28 days, 10 places | 1.4820 (1.389 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5447 (0.443 + 0.102, 6.8) |
| times bought, each worth half after 28 days, one list | 1.4590 (1.137 + 0.322, 6.8) | 0.1014 (0.054 + 0.047, 1.1) | 0.5484 (0.370 + 0.178, 5.5) |
| times bought, each worth half after 56 days, 5 places | 1.3612 (0.773 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5355 (0.314 + 0.221, 4.3) |
| times bought, each worth half after 56 days, 8 places | 1.4622 (1.154 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5611 (0.400 + 0.161, 6.0) |
| times bought, each worth half after 56 days, 10 places | 1.4820 (1.389 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5447 (0.443 + 0.102, 6.8) |
| times bought, each worth half after 56 days, one list | 1.4492 (1.101 + 0.349, 6.6) | 0.1029 (0.056 + 0.047, 1.2) | 0.5516 (0.376 + 0.175, 5.6) |
| times bought, each worth half after 112 days, 5 places | 1.3612 (0.773 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5355 (0.314 + 0.221, 4.3) |
| times bought, each worth half after 112 days, 8 places | 1.4622 (1.154 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5611 (0.400 + 0.161, 6.0) |
| times bought, each worth half after 112 days, 10 places | 1.4820 (1.389 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5447 (0.443 + 0.102, 6.8) |
| times bought, each worth half after 112 days, one list | 1.4505 (1.081 + 0.369, 6.5) | 0.1043 (0.058 + 0.046, 1.4) | 0.5549 (0.387 + 0.168, 5.7) |
| TIFU-KNN's vector of the customer, without neighbours, 5 places | 1.3612 (0.773 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5355 (0.314 + 0.221, 4.3) |
| TIFU-KNN's vector of the customer, without neighbours, 8 places | 1.4622 (1.154 + 0.308, 7.0) | 0.1048 (0.059 + 0.046, 1.4) | 0.5611 (0.400 + 0.161, 6.0) |
| TIFU-KNN's vector of the customer, without neighbours, 10 places | 1.4820 (1.389 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5447 (0.443 + 0.102, 6.8) |
| TIFU-KNN's vector of the customer, without neighbours, one list | 1.4922 (1.326 + 0.166, 8.1) | 0.1049 (0.059 + 0.046, 1.4) | 0.5587 (0.416 + 0.143, 6.3) |
| how many of the item's customers bought it again (RCP), 5 places | 1.7547 (1.166 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5999 (0.379 + 0.221, 4.3) |
| how many of the item's customers bought it again (RCP), 8 places | 1.9212 (1.613 + 0.308, 7.0) | 0.1049 (0.059 + 0.046, 1.4) | 0.6135 (0.453 + 0.161, 6.0) |
| how many of the item's customers bought it again (RCP), 10 places | 1.9325 (1.840 + 0.093, 8.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.5852 (0.484 + 0.102, 6.8) |
| how many of the item's customers bought it again (RCP), one list | 1.9239 (1.729 + 0.195, 7.8) | 0.1044 (0.058 + 0.046, 1.4) | 0.6116 (0.449 + 0.163, 5.8) |
| RCP by the item's usual days between (ATD), 5 places | 1.7162 (1.128 + 0.588, 4.6) | 0.1038 (0.058 + 0.046, 1.4) | 0.6014 (0.380 + 0.221, 4.3) |
| RCP by the item's usual days between (ATD), 8 places | 1.8704 (1.562 + 0.308, 7.0) | 0.1049 (0.059 + 0.046, 1.4) | 0.6132 (0.453 + 0.161, 6.0) |
| RCP by the item's usual days between (ATD), 10 places | 1.8986 (1.806 + 0.093, 8.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.5852 (0.484 + 0.102, 6.8) |
| RCP by the item's usual days between (ATD), one list | 1.8860 (1.634 + 0.252, 7.4) | 0.1024 (0.055 + 0.047, 1.1) | 0.6173 (0.447 + 0.170, 5.7) |
| RCP by the customer's own rate (PG), 5 places | 1.7547 (1.166 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5999 (0.379 + 0.221, 4.3) |
| RCP by the customer's own rate (PG), 8 places | 1.9212 (1.613 + 0.308, 7.0) | 0.1049 (0.059 + 0.046, 1.4) | 0.6135 (0.453 + 0.161, 6.0) |
| RCP by the customer's own rate (PG), 10 places | 1.9325 (1.840 + 0.093, 8.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.5852 (0.484 + 0.102, 6.8) |
| RCP by the customer's own rate (PG), one list | 1.9329 (1.709 + 0.224, 7.5) | 0.1036 (0.057 + 0.046, 1.3) | 0.6131 (0.446 + 0.167, 5.7) |
| RCP by that rate, highest at the customer's usual days between (MPG), 5 places | 1.7547 (1.166 + 0.588, 4.6) | 0.1040 (0.058 + 0.046, 1.4) | 0.5999 (0.379 + 0.221, 4.3) |
| RCP by that rate, highest at the customer's usual days between (MPG), 8 places | 1.9212 (1.613 + 0.308, 7.0) | 0.1049 (0.059 + 0.046, 1.4) | 0.6135 (0.453 + 0.161, 6.0) |
| RCP by that rate, highest at the customer's usual days between (MPG), 10 places | 1.9325 (1.840 + 0.093, 8.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.5852 (0.484 + 0.102, 6.8) |
| RCP by that rate, highest at the customer's usual days between (MPG), one list | 1.9327 (1.712 + 0.221, 7.6) | 0.1037 (0.057 + 0.046, 1.3) | 0.6132 (0.446 + 0.167, 5.7) |
| weights for times, one list | 1.3959 (1.045 + 0.351, 6.6) | 0.1049 (0.059 + 0.046, 1.4) | 0.5566 (0.391 + 0.165, 5.9) |
| weights for times, days, one list | 1.4716 (1.130 + 0.342, 6.9) | 0.1030 (0.056 + 0.046, 1.3) | 0.5525 (0.372 + 0.180, 5.5) |
| weights for times, since, one list | 1.4681 (1.238 + 0.230, 7.6) | 0.1047 (0.059 + 0.046, 1.4) | 0.5689 (0.408 + 0.161, 6.0) |
| weights for times, window_count, one list | 2.0239 (1.787 + 0.237, 7.3) | 0.1051 (0.059 + 0.046, 1.4) | 0.6092 (0.437 + 0.172, 5.6) |
| weights for times, window_count, vector_score, one list | 2.0350 (1.812 + 0.223, 7.5) | 0.1050 (0.059 + 0.046, 1.4) | 0.6095 (0.436 + 0.174, 5.6) |
| weights for the ranker's, one list | 2.0362 (1.811 + 0.226, 7.3) | 0.1047 (0.059 + 0.046, 1.4) | 0.6090 (0.451 + 0.158, 6.0) |
| weights for the ranker's, times, one list | 2.0492 (1.832 + 0.218, 7.5) | 0.1046 (0.059 + 0.046, 1.4) | 0.6093 (0.449 + 0.161, 5.9) |
| weights for the ranker's, times, 5 places | 1.8246 (1.236 + 0.588, 4.6) | 0.1037 (0.058 + 0.046, 1.4) | 0.5894 (0.368 + 0.221, 4.3) |
| weights for the ranker's, times, 8 places | 2.0122 (1.704 + 0.308, 7.0) | 0.1046 (0.059 + 0.046, 1.4) | 0.6105 (0.450 + 0.161, 6.0) |
| weights for the ranker's, times, 10 places | 2.0390 (1.946 + 0.093, 8.5) | 0.1049 (0.059 + 0.046, 1.4) | 0.5870 (0.485 + 0.102, 6.8) |
| weights for the ranker's, times, one list, the ranker's score as it is | 2.0390 (1.797 + 0.242, 7.3) | 0.0987 (0.052 + 0.047, 1.2) | 0.6097 (0.428 + 0.182, 5.5) |
| weights for the ranker's, times, since, one list | 2.0550 (1.837 + 0.218, 7.5) | 0.1046 (0.059 + 0.046, 1.4) | 0.6083 (0.447 + 0.161, 5.9) |
| weights for the ranker's, times, days, one list | 2.0658 (1.864 + 0.201, 7.7) | 0.1039 (0.058 + 0.046, 1.3) | 0.6132 (0.448 + 0.165, 5.9) |
| weights for the ranker's, times, rcp, one list | 2.0607 (1.845 + 0.216, 7.5) | 0.1045 (0.059 + 0.046, 1.4) | 0.6211 (0.457 + 0.164, 5.8) |
| weights for the ranker's less vector_score, times, one list | 2.0311 (1.822 + 0.209, 7.6) | 0.1046 (0.059 + 0.046, 1.4) | 0.6101 (0.451 + 0.160, 6.0) |
| weights for the ranker's less cooc_count, times, one list | 2.0399 (1.824 + 0.216, 7.5) | 0.1045 (0.059 + 0.046, 1.4) | 0.6106 (0.453 + 0.158, 6.0) |
| weights for the ranker's less popular_score, times, one list | 2.0516 (1.835 + 0.217, 7.5) | 0.1046 (0.059 + 0.046, 1.4) | 0.6085 (0.448 + 0.161, 5.9) |
| weights for the ranker's less item_norm, times, one list | 2.0337 (1.813 + 0.221, 7.5) | 0.1045 (0.059 + 0.046, 1.4) | 0.6097 (0.450 + 0.160, 6.0) |
| weights for the ranker's less last_item_cosine, times, one list | 2.0554 (1.837 + 0.218, 7.5) | 0.1048 (0.059 + 0.046, 1.4) | 0.6097 (0.449 + 0.160, 5.9) |
| weights for the ranker's less log_history_len, times, one list | 2.0503 (1.845 + 0.205, 7.6) | 0.1045 (0.059 + 0.046, 1.4) | 0.6078 (0.434 + 0.174, 5.6) |
| weights for the ranker's less window_count, times, one list | 1.9371 (1.686 + 0.251, 7.4) | 0.1044 (0.058 + 0.046, 1.4) | 0.6009 (0.442 + 0.159, 6.0) |
| weights for the ranker's less item_age, times, one list | 2.0556 (1.839 + 0.216, 7.5) | 0.1047 (0.059 + 0.046, 1.4) | 0.6107 (0.450 + 0.161, 5.9) |
| BM25 without its filter, setting 1 | 1.6795 (1.439 + 0.241, 7.5) | 0.0784 (0.059 + 0.019, 1.4) | 0.4457 (0.389 + 0.057, 6.5) |
| BM25 without its filter, setting 2 | 1.7371 (1.477 + 0.261, 7.4) | 0.0786 (0.059 + 0.020, 1.4) | 0.4414 (0.386 + 0.055, 6.5) |
| BM25 without its filter, setting 3 | 1.7954 (1.533 + 0.263, 7.4) | 0.0786 (0.059 + 0.020, 1.4) | 0.4410 (0.385 + 0.056, 6.5) |
| BM25 without its filter, setting 4 | 0.7230 (0.630 + 0.093, 4.2) | 0.0685 (0.058 + 0.011, 1.4) | 0.3111 (0.281 + 0.030, 5.0) |
| BM25 without its filter, setting 5 | 0.8005 (0.694 + 0.106, 4.6) | 0.0685 (0.058 + 0.011, 1.4) | 0.3222 (0.293 + 0.029, 5.2) |
| BM25 without its filter, setting 6 | 1.7507 (1.303 + 0.448, 4.9) | 0.0889 (0.059 + 0.030, 1.4) | 0.5367 (0.452 + 0.084, 6.6) |
