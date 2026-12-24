# Orders of a customer's own items

`again.py order` at 5dc1ca4, from what `again.py read` computed. Right items among the ten, own + new, and the mean number of own items shown. The mean over three seeds of ALS.

In 5, 8 or 10 places the own items stand first, by the score that the row names, and new ones fill the rest. In one list both kinds stand by how likely they are to be bought: a logistic regression on the requests that teach the ranker turns a score into that, and a line through the ranker's scores does so for the ten best new items of those requests, each scored by a ranker that learned from the other half of them.

The chosen one is: weights for the ranker's, times, one list.

## The chosen one against the others

The difference in right items with its 95% interval over 10,000 draws of the customers, and the ratio. The best fixed `own` and the best setting of BM25 are the best for these very requests.

| shop | customers with | requests | the chosen one | less `own` 5 | less the best fixed `own` | less BM25, the comparison's setting | less BM25, its best setting |
|---|---|---:|---:|---|---|---|---|
| `uci` | several orders | 11,189 | 3.2689 | +1.1019 (+1.0546 to +1.1488), 1.51 times | +0.4301 (+0.4021 to +0.4586), 1.15 times, at 10 | +0.6646 (+0.6240 to +0.7052), 1.26 times | +0.5818 (+0.5435 to +0.6197), 1.22 times, setting 3 |
| `uci` | one order | 1,769 | 2.0480 | +0.6712 (+0.6050 to +0.7400), 1.49 times | +0.5318 (+0.4747 to +0.5904), 1.35 times, at 10 | +0.3686 (+0.3064 to +0.4319), 1.22 times | +0.2527 (+0.1946 to +0.3105), 1.14 times, setting 3 |
| `electronics` | several orders | 20,557 | 0.1691 | +0.0062 (+0.0041 to +0.0085), 1.04 times | +0.0010 (-0.0003 to +0.0024), 1.01 times, at 9 | +0.0151 (+0.0119 to +0.0181), 1.10 times | +0.0151 (+0.0119 to +0.0181), 1.10 times, setting 6 |
| `electronics` | one order | 19,915 | 0.1092 | +0.0006 (-0.0000 to +0.0014), 1.01 times | -0.0004 (-0.0008 to -0.0001), 1.00 times, at 9 | +0.0203 (+0.0174 to +0.0232), 1.23 times | +0.0203 (+0.0174 to +0.0232), 1.23 times, setting 6 |
| `cosmetics` | several orders | 4,254 | 0.8033 | +0.1235 (+0.1030 to +0.1438), 1.18 times | +0.1048 (+0.0867 to +0.1229), 1.15 times, at 8 | +0.1505 (+0.1288 to +0.1722), 1.23 times | +0.1505 (+0.1288 to +0.1722), 1.23 times, setting 6 |
| `cosmetics` | one order | 6,583 | 0.6223 | +0.0652 (+0.0519 to +0.0790), 1.12 times | +0.0453 (+0.0368 to +0.0542), 1.08 times, at 9 | +0.0856 (+0.0731 to +0.0984), 1.16 times | +0.0856 (+0.0731 to +0.0984), 1.16 times, setting 6 |

## The first 5 of the ten places

Right items there. Own items first is a list whose number of own places is that of the one list.

| | `uci`, several orders | `uci`, one order | `electronics`, several orders | `electronics`, one order | `cosmetics`, several orders | `cosmetics`, one order |
|---|---:|---:|---:|---:|---:|---:|
| today's `own` 5 | 1.6612 | 0.8097 | 0.1258 | 0.0844 | 0.4531 | 0.3469 |
| the chosen one, likeliest first | 1.9094 | 1.2693 | 0.1269 | 0.0840 | 0.5384 | 0.4122 |
| the chosen one, own items first | 1.9124 | 1.2706 | 0.1262 | 0.0842 | 0.5250 | 0.3992 |

## Every order, customers with several orders

| | `uci`, 11,189 requests | `electronics`, 20,557 requests | `cosmetics`, 4,254 requests |
|---|---|---|---|
| own 0 | 0.8658 (0.000 + 0.866, 0.0) | 0.0705 (0.000 + 0.070, 0.0) | 0.3622 (0.000 + 0.362, 0.0) |
| own 1 | 1.2122 (0.412 + 0.801, 1.0) | 0.1191 (0.054 + 0.065, 1.0) | 0.4938 (0.157 + 0.337, 1.0) |
| own 2 | 1.5035 (0.769 + 0.735, 2.0) | 0.1405 (0.080 + 0.060, 2.0) | 0.5696 (0.257 + 0.312, 2.0) |
| own 3 | 1.7468 (1.085 + 0.662, 3.0) | 0.1524 (0.095 + 0.057, 2.7) | 0.6172 (0.330 + 0.287, 3.0) |
| own 4 | 1.9685 (1.379 + 0.589, 4.0) | 0.1586 (0.105 + 0.053, 3.2) | 0.6558 (0.397 + 0.259, 4.0) |
| own 5 | 2.1670 (1.659 + 0.508, 4.9) | 0.1629 (0.112 + 0.051, 3.6) | 0.6798 (0.450 + 0.230, 4.9) |
| own 6 | 2.3427 (1.916 + 0.427, 5.9) | 0.1652 (0.117 + 0.049, 3.9) | 0.6946 (0.496 + 0.198, 5.8) |
| own 7 | 2.5092 (2.170 + 0.339, 6.9) | 0.1669 (0.120 + 0.047, 4.1) | 0.6964 (0.536 + 0.160, 6.7) |
| own 8 | 2.6468 (2.403 + 0.244, 7.8) | 0.1677 (0.123 + 0.045, 4.3) | 0.6986 (0.576 + 0.122, 7.6) |
| own 9 | 2.7501 (2.614 + 0.136, 8.8) | 0.1681 (0.124 + 0.044, 4.4) | 0.6931 (0.610 + 0.083, 8.5) |
| own 10 | 2.8388 (2.830 + 0.009, 9.8) | 0.1678 (0.126 + 0.042, 4.5) | 0.6714 (0.647 + 0.025, 9.3) |
| times bought, the latest first among equals (D092), 5 places | 2.1670 (1.659 + 0.508, 4.9) | 0.1629 (0.112 + 0.051, 3.6) | 0.6798 (0.450 + 0.230, 4.9) |
| times bought, the latest first among equals (D092), 8 places | 2.6468 (2.403 + 0.244, 7.8) | 0.1677 (0.123 + 0.045, 4.3) | 0.6986 (0.576 + 0.122, 7.6) |
| times bought, the latest first among equals (D092), 10 places | 2.8388 (2.830 + 0.009, 9.8) | 0.1678 (0.126 + 0.042, 4.5) | 0.6714 (0.647 + 0.025, 9.3) |
| times bought, the latest first among equals (D092), one list | 2.8003 (2.661 + 0.139, 8.6) | 0.1681 (0.125 + 0.043, 4.5) | 0.6903 (0.563 + 0.127, 7.4) |
| the latest first, 5 places | 1.6183 (1.111 + 0.508, 4.9) | 0.1621 (0.111 + 0.051, 3.6) | 0.5583 (0.328 + 0.230, 4.9) |
| the latest first, 8 places | 1.9685 (1.725 + 0.244, 7.8) | 0.1676 (0.123 + 0.045, 4.3) | 0.6064 (0.484 + 0.122, 7.6) |
| the latest first, 10 places | 2.1192 (2.110 + 0.009, 9.8) | 0.1681 (0.126 + 0.042, 4.5) | 0.5958 (0.571 + 0.025, 9.3) |
| the latest first, one list | 2.1128 (1.994 + 0.119, 9.0) | 0.1669 (0.121 + 0.046, 4.0) | 0.6004 (0.473 + 0.128, 7.5) |
| times bought, each worth half after 14 days, 5 places | 2.0345 (1.527 + 0.508, 4.9) | 0.1623 (0.112 + 0.051, 3.6) | 0.6479 (0.418 + 0.230, 4.9) |
| times bought, each worth half after 14 days, 8 places | 2.4513 (2.208 + 0.244, 7.8) | 0.1677 (0.123 + 0.045, 4.3) | 0.6706 (0.548 + 0.122, 7.6) |
| times bought, each worth half after 14 days, 10 places | 2.6066 (2.598 + 0.009, 9.8) | 0.1681 (0.126 + 0.042, 4.5) | 0.6489 (0.624 + 0.025, 9.3) |
| times bought, each worth half after 14 days, one list | 2.5821 (2.473 + 0.109, 9.0) | 0.1637 (0.117 + 0.047, 3.6) | 0.6644 (0.547 + 0.117, 7.7) |
| times bought, each worth half after 28 days, 5 places | 2.0617 (1.554 + 0.508, 4.9) | 0.1620 (0.111 + 0.051, 3.6) | 0.6603 (0.430 + 0.230, 4.9) |
| times bought, each worth half after 28 days, 8 places | 2.4926 (2.249 + 0.244, 7.8) | 0.1675 (0.123 + 0.045, 4.3) | 0.6812 (0.559 + 0.122, 7.6) |
| times bought, each worth half after 28 days, 10 places | 2.6582 (2.649 + 0.009, 9.8) | 0.1681 (0.126 + 0.042, 4.5) | 0.6559 (0.631 + 0.025, 9.3) |
| times bought, each worth half after 28 days, one list | 2.6351 (2.526 + 0.109, 9.0) | 0.1644 (0.118 + 0.046, 3.7) | 0.6765 (0.560 + 0.117, 7.7) |
| times bought, each worth half after 56 days, 5 places | 2.1086 (1.601 + 0.508, 4.9) | 0.1621 (0.111 + 0.051, 3.6) | 0.6685 (0.438 + 0.230, 4.9) |
| times bought, each worth half after 56 days, 8 places | 2.5669 (2.323 + 0.244, 7.8) | 0.1676 (0.123 + 0.045, 4.3) | 0.6896 (0.567 + 0.122, 7.6) |
| times bought, each worth half after 56 days, 10 places | 2.7474 (2.739 + 0.009, 9.8) | 0.1681 (0.126 + 0.042, 4.5) | 0.6632 (0.638 + 0.025, 9.3) |
| times bought, each worth half after 56 days, one list | 2.7288 (2.618 + 0.110, 9.0) | 0.1660 (0.120 + 0.046, 3.9) | 0.6858 (0.569 + 0.117, 7.7) |
| times bought, each worth half after 112 days, 5 places | 2.1595 (1.652 + 0.508, 4.9) | 0.1621 (0.111 + 0.051, 3.6) | 0.6690 (0.439 + 0.230, 4.9) |
| times bought, each worth half after 112 days, 8 places | 2.6351 (2.391 + 0.244, 7.8) | 0.1677 (0.123 + 0.045, 4.3) | 0.6899 (0.568 + 0.122, 7.6) |
| times bought, each worth half after 112 days, 10 places | 2.8235 (2.815 + 0.009, 9.8) | 0.1680 (0.126 + 0.042, 4.5) | 0.6635 (0.639 + 0.025, 9.3) |
| times bought, each worth half after 112 days, one list | 2.8119 (2.699 + 0.113, 8.9) | 0.1683 (0.125 + 0.043, 4.4) | 0.6913 (0.569 + 0.122, 7.7) |
| TIFU-KNN's vector of the customer, without neighbours, 5 places | 2.1546 (1.647 + 0.508, 4.9) | 0.1624 (0.112 + 0.051, 3.6) | 0.6580 (0.428 + 0.230, 4.9) |
| TIFU-KNN's vector of the customer, without neighbours, 8 places | 2.6279 (2.384 + 0.244, 7.8) | 0.1682 (0.123 + 0.045, 4.3) | 0.6783 (0.556 + 0.122, 7.6) |
| TIFU-KNN's vector of the customer, without neighbours, 10 places | 2.8220 (2.813 + 0.009, 9.8) | 0.1685 (0.126 + 0.042, 4.5) | 0.6526 (0.628 + 0.025, 9.3) |
| TIFU-KNN's vector of the customer, without neighbours, one list | 2.8094 (2.759 + 0.050, 9.4) | 0.1674 (0.120 + 0.047, 4.0) | 0.6714 (0.548 + 0.124, 7.6) |
| how many of the item's customers bought it again (RCP), 5 places | 1.9205 (1.413 + 0.508, 4.9) | 0.1582 (0.108 + 0.051, 3.6) | 0.7163 (0.486 + 0.230, 4.9) |
| how many of the item's customers bought it again (RCP), 8 places | 2.3333 (2.090 + 0.244, 7.8) | 0.1654 (0.120 + 0.045, 4.3) | 0.7825 (0.660 + 0.122, 7.6) |
| how many of the item's customers bought it again (RCP), 10 places | 2.5053 (2.497 + 0.009, 9.8) | 0.1669 (0.125 + 0.042, 4.5) | 0.7692 (0.744 + 0.025, 9.3) |
| how many of the item's customers bought it again (RCP), one list | 2.4846 (2.443 + 0.041, 9.5) | 0.1663 (0.123 + 0.043, 4.4) | 0.7892 (0.685 + 0.104, 8.0) |
| RCP by the item's usual days between (ATD), 5 places | 2.0581 (1.550 + 0.508, 4.9) | 0.1636 (0.113 + 0.051, 3.6) | 0.6937 (0.464 + 0.230, 4.9) |
| RCP by the item's usual days between (ATD), 8 places | 2.5339 (2.290 + 0.244, 7.8) | 0.1690 (0.124 + 0.045, 4.3) | 0.7465 (0.624 + 0.122, 7.6) |
| RCP by the item's usual days between (ATD), 10 places | 2.7268 (2.718 + 0.009, 9.8) | 0.1689 (0.127 + 0.042, 4.5) | 0.7279 (0.703 + 0.025, 9.3) |
| RCP by the item's usual days between (ATD), one list | 2.7019 (2.621 + 0.081, 9.2) | 0.1674 (0.120 + 0.048, 3.5) | 0.7522 (0.636 + 0.116, 7.8) |
| RCP by the customer's own rate (PG), 5 places | 2.0930 (1.585 + 0.508, 4.9) | 0.1633 (0.113 + 0.051, 3.6) | 0.6932 (0.463 + 0.230, 4.9) |
| RCP by the customer's own rate (PG), 8 places | 2.5842 (2.341 + 0.244, 7.8) | 0.1676 (0.123 + 0.045, 4.3) | 0.7552 (0.633 + 0.122, 7.6) |
| RCP by the customer's own rate (PG), 10 places | 2.7980 (2.789 + 0.009, 9.8) | 0.1680 (0.126 + 0.042, 4.5) | 0.7462 (0.721 + 0.025, 9.3) |
| RCP by the customer's own rate (PG), one list | 2.7825 (2.724 + 0.058, 9.3) | 0.1666 (0.121 + 0.045, 4.0) | 0.7685 (0.663 + 0.106, 8.0) |
| RCP by that rate, highest at the customer's usual days between (MPG), 5 places | 2.0698 (1.562 + 0.508, 4.9) | 0.1630 (0.112 + 0.051, 3.6) | 0.6812 (0.451 + 0.230, 4.9) |
| RCP by that rate, highest at the customer's usual days between (MPG), 8 places | 2.5458 (2.302 + 0.244, 7.8) | 0.1676 (0.123 + 0.045, 4.3) | 0.7338 (0.612 + 0.122, 7.6) |
| RCP by that rate, highest at the customer's usual days between (MPG), 10 places | 2.7564 (2.748 + 0.009, 9.8) | 0.1677 (0.126 + 0.042, 4.5) | 0.7290 (0.704 + 0.025, 9.3) |
| RCP by that rate, highest at the customer's usual days between (MPG), one list | 2.7389 (2.680 + 0.059, 9.3) | 0.1663 (0.121 + 0.045, 4.0) | 0.7485 (0.642 + 0.107, 8.0) |
| weights for times, one list | 2.7386 (2.605 + 0.134, 8.6) | 0.1658 (0.123 + 0.043, 4.5) | 0.6920 (0.563 + 0.129, 7.5) |
| weights for times, days, one list | 2.8039 (2.679 + 0.125, 8.8) | 0.1676 (0.122 + 0.046, 4.0) | 0.6789 (0.546 + 0.133, 7.4) |
| weights for times, since, one list | 2.8229 (2.763 + 0.060, 9.4) | 0.1691 (0.124 + 0.045, 4.3) | 0.7003 (0.584 + 0.116, 7.8) |
| weights for times, window_count, one list | 3.1800 (3.135 + 0.045, 9.4) | 0.1691 (0.126 + 0.043, 4.5) | 0.8103 (0.698 + 0.113, 7.8) |
| weights for times, window_count, vector_score, one list | 3.2112 (3.170 + 0.041, 9.4) | 0.1693 (0.126 + 0.043, 4.5) | 0.8138 (0.698 + 0.116, 7.7) |
| weights for the ranker's, one list | 3.0064 (2.967 + 0.039, 9.4) | 0.1690 (0.124 + 0.045, 4.2) | 0.7438 (0.636 + 0.108, 8.0) |
| weights for the ranker's, times, one list | 3.2689 (3.231 + 0.038, 9.4) | 0.1691 (0.123 + 0.046, 4.2) | 0.8033 (0.690 + 0.113, 7.8) |
| weights for the ranker's, times, 5 places | 2.4197 (1.912 + 0.508, 4.9) | 0.1633 (0.113 + 0.051, 3.6) | 0.7511 (0.521 + 0.230, 4.9) |
| weights for the ranker's, times, 8 places | 3.0136 (2.770 + 0.244, 7.8) | 0.1683 (0.123 + 0.045, 4.3) | 0.8032 (0.681 + 0.122, 7.6) |
| weights for the ranker's, times, 10 places | 3.2801 (3.271 + 0.009, 9.8) | 0.1690 (0.127 + 0.042, 4.5) | 0.7858 (0.761 + 0.025, 9.3) |
| weights for the ranker's, times, one list, the ranker's score as it is | 1.6896 (0.943 + 0.746, 1.8) | 0.0762 (0.006 + 0.070, 0.0) | 0.3717 (0.010 + 0.362, 0.0) |
| weights for the ranker's, times, one list, the ranker's score moved alone | 3.2674 (3.239 + 0.029, 9.5) | 0.1687 (0.125 + 0.044, 4.3) | 0.8019 (0.714 + 0.088, 8.1) |
| weights for the ranker's, times, since, one list | 3.2669 (3.229 + 0.038, 9.4) | 0.1696 (0.123 + 0.046, 4.1) | 0.8018 (0.688 + 0.113, 7.8) |
| weights for the ranker's, times, days, one list | 3.2499 (3.211 + 0.039, 9.4) | 0.1688 (0.121 + 0.048, 3.6) | 0.7788 (0.652 + 0.127, 7.6) |
| weights for the ranker's, times, rcp, one list | 3.2842 (3.248 + 0.036, 9.5) | 0.1694 (0.123 + 0.046, 4.1) | 0.8469 (0.735 + 0.112, 7.9) |
| weights for the ranker's less vector_score, times, one list | 3.2480 (3.214 + 0.034, 9.5) | 0.1690 (0.123 + 0.046, 4.2) | 0.8042 (0.691 + 0.113, 7.8) |
| weights for the ranker's less cooc_count, times, one list | 3.2704 (3.233 + 0.038, 9.4) | 0.1694 (0.123 + 0.046, 4.2) | 0.8052 (0.691 + 0.114, 7.8) |
| weights for the ranker's less popular_score, times, one list | 3.2688 (3.231 + 0.038, 9.4) | 0.1692 (0.123 + 0.046, 4.2) | 0.8018 (0.688 + 0.113, 7.8) |
| weights for the ranker's less item_norm, times, one list | 3.2296 (3.192 + 0.038, 9.4) | 0.1690 (0.123 + 0.046, 4.2) | 0.8079 (0.696 + 0.112, 7.9) |
| weights for the ranker's less last_item_cosine, times, one list | 3.2696 (3.232 + 0.038, 9.4) | 0.1687 (0.123 + 0.046, 4.2) | 0.8016 (0.689 + 0.113, 7.9) |
| weights for the ranker's less log_history_len, times, one list | 3.2738 (3.241 + 0.033, 9.5) | 0.1686 (0.124 + 0.045, 4.2) | 0.7753 (0.666 + 0.109, 7.9) |
| weights for the ranker's less window_count, times, one list | 3.2370 (3.202 + 0.035, 9.5) | 0.1694 (0.124 + 0.046, 4.2) | 0.8055 (0.692 + 0.114, 7.8) |
| weights for the ranker's less item_age, times, one list | 3.2751 (3.237 + 0.038, 9.4) | 0.1694 (0.124 + 0.046, 4.2) | 0.8021 (0.687 + 0.115, 7.8) |
| weights for the ranker's less pair_share, times, one list | 3.2703 (3.233 + 0.038, 9.4) | 0.1690 (0.123 + 0.046, 4.2) | 0.8005 (0.688 + 0.113, 7.8) |
| weights for the ranker's less nearest_cosine, times, one list | 3.2705 (3.232 + 0.038, 9.4) | 0.1692 (0.123 + 0.046, 4.2) | 0.8054 (0.693 + 0.113, 7.8) |
| weights for the ranker's less recent_count, times, one list | 3.2669 (3.229 + 0.038, 9.4) | 0.1692 (0.123 + 0.046, 4.2) | 0.8098 (0.698 + 0.112, 7.8) |
| BM25 without its filter, setting 1 | 2.6043 (2.524 + 0.081, 8.8) | 0.1366 (0.120 + 0.016, 4.5) | 0.4892 (0.468 + 0.021, 9.0) |
| BM25 without its filter, setting 2 | 2.6578 (2.565 + 0.093, 8.6) | 0.1367 (0.120 + 0.016, 4.5) | 0.4751 (0.454 + 0.021, 9.1) |
| BM25 without its filter, setting 3 | 2.6871 (2.592 + 0.095, 8.6) | 0.1371 (0.121 + 0.017, 4.5) | 0.4605 (0.441 + 0.020, 9.1) |
| BM25 without its filter, setting 4 | 0.7667 (0.728 + 0.039, 3.2) | 0.1149 (0.107 + 0.008, 4.0) | 0.3496 (0.336 + 0.014, 7.9) |
| BM25 without its filter, setting 5 | 0.9384 (0.896 + 0.043, 3.9) | 0.1160 (0.108 + 0.008, 4.1) | 0.3592 (0.346 + 0.013, 8.2) |
| BM25 without its filter, setting 6 | 2.3368 (2.167 + 0.170, 6.9) | 0.1540 (0.125 + 0.029, 4.5) | 0.6528 (0.627 + 0.026, 9.1) |

## Every order, customers with one order

| | `uci`, 1,769 requests | `electronics`, 19,915 requests | `cosmetics`, 6,583 requests |
|---|---|---|---|
| own 0 | 0.9778 (0.000 + 0.978, 0.0) | 0.0566 (0.000 + 0.057, 0.0) | 0.3629 (0.000 + 0.363, 0.0) |
| own 1 | 1.0718 (0.170 + 0.902, 1.0) | 0.0968 (0.044 + 0.052, 1.0) | 0.4264 (0.088 + 0.338, 1.0) |
| own 2 | 1.1511 (0.327 + 0.824, 1.9) | 0.1036 (0.052 + 0.051, 1.2) | 0.4789 (0.165 + 0.314, 1.9) |
| own 3 | 1.2404 (0.488 + 0.753, 2.8) | 0.1064 (0.055 + 0.051, 1.3) | 0.5142 (0.226 + 0.288, 2.8) |
| own 4 | 1.3115 (0.631 + 0.681, 3.7) | 0.1076 (0.057 + 0.051, 1.4) | 0.5412 (0.280 + 0.261, 3.6) |
| own 5 | 1.3769 (0.777 + 0.600, 4.6) | 0.1086 (0.058 + 0.051, 1.4) | 0.5571 (0.319 + 0.238, 4.3) |
| own 6 | 1.4140 (0.901 + 0.513, 5.4) | 0.1088 (0.058 + 0.051, 1.4) | 0.5657 (0.352 + 0.213, 4.9) |
| own 7 | 1.4439 (1.025 + 0.419, 6.2) | 0.1091 (0.059 + 0.051, 1.4) | 0.5722 (0.383 + 0.190, 5.5) |
| own 8 | 1.4841 (1.159 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5746 (0.409 + 0.165, 6.0) |
| own 9 | 1.5103 (1.287 + 0.224, 7.8) | 0.1096 (0.059 + 0.050, 1.4) | 0.5770 (0.434 + 0.143, 6.4) |
| own 10 | 1.5163 (1.410 + 0.106, 8.5) | 0.1096 (0.059 + 0.050, 1.4) | 0.5650 (0.453 + 0.113, 6.8) |
| times bought, the latest first among equals (D092), 5 places | 1.3769 (0.777 + 0.600, 4.6) | 0.1086 (0.058 + 0.051, 1.4) | 0.5571 (0.319 + 0.238, 4.3) |
| times bought, the latest first among equals (D092), 8 places | 1.4841 (1.159 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5746 (0.409 + 0.165, 6.0) |
| times bought, the latest first among equals (D092), 10 places | 1.5163 (1.410 + 0.106, 8.5) | 0.1096 (0.059 + 0.050, 1.4) | 0.5650 (0.453 + 0.113, 6.8) |
| times bought, the latest first among equals (D092), one list | 1.3183 (0.770 + 0.548, 4.8) | 0.1095 (0.059 + 0.050, 1.4) | 0.5756 (0.417 + 0.158, 6.1) |
| the latest first, 5 places | 1.3723 (0.773 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.5520 (0.314 + 0.238, 4.3) |
| the latest first, 8 places | 1.4784 (1.154 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5659 (0.400 + 0.165, 6.0) |
| the latest first, 10 places | 1.4959 (1.389 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.5555 (0.443 + 0.113, 6.8) |
| the latest first, one list | 1.4596 (1.116 + 0.343, 6.7) | 0.1091 (0.058 + 0.051, 1.4) | 0.5613 (0.367 + 0.194, 5.4) |
| times bought, each worth half after 14 days, 5 places | 1.3723 (0.773 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.5520 (0.314 + 0.238, 4.3) |
| times bought, each worth half after 14 days, 8 places | 1.4784 (1.154 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5659 (0.400 + 0.165, 6.0) |
| times bought, each worth half after 14 days, 10 places | 1.4959 (1.389 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.5555 (0.443 + 0.113, 6.8) |
| times bought, each worth half after 14 days, one list | 1.4383 (1.079 + 0.359, 6.4) | 0.1079 (0.057 + 0.051, 1.2) | 0.5610 (0.377 + 0.184, 5.6) |
| times bought, each worth half after 28 days, 5 places | 1.3723 (0.773 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.5520 (0.314 + 0.238, 4.3) |
| times bought, each worth half after 28 days, 8 places | 1.4784 (1.154 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5659 (0.400 + 0.165, 6.0) |
| times bought, each worth half after 28 days, 10 places | 1.4959 (1.389 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.5555 (0.443 + 0.113, 6.8) |
| times bought, each worth half after 28 days, one list | 1.4323 (1.061 + 0.371, 6.3) | 0.1081 (0.057 + 0.051, 1.3) | 0.5626 (0.382 + 0.181, 5.7) |
| times bought, each worth half after 56 days, 5 places | 1.3723 (0.773 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.5520 (0.314 + 0.238, 4.3) |
| times bought, each worth half after 56 days, 8 places | 1.4784 (1.154 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5659 (0.400 + 0.165, 6.0) |
| times bought, each worth half after 56 days, 10 places | 1.4959 (1.389 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.5555 (0.443 + 0.113, 6.8) |
| times bought, each worth half after 56 days, one list | 1.4168 (1.019 + 0.398, 6.0) | 0.1085 (0.058 + 0.051, 1.3) | 0.5644 (0.392 + 0.172, 5.8) |
| times bought, each worth half after 112 days, 5 places | 1.3723 (0.773 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.5520 (0.314 + 0.238, 4.3) |
| times bought, each worth half after 112 days, 8 places | 1.4784 (1.154 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5659 (0.400 + 0.165, 6.0) |
| times bought, each worth half after 112 days, 10 places | 1.4959 (1.389 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.5555 (0.443 + 0.113, 6.8) |
| times bought, each worth half after 112 days, one list | 1.4070 (0.962 + 0.445, 5.6) | 0.1096 (0.059 + 0.051, 1.4) | 0.5658 (0.399 + 0.167, 5.9) |
| TIFU-KNN's vector of the customer, without neighbours, 5 places | 1.3723 (0.773 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.5520 (0.314 + 0.238, 4.3) |
| TIFU-KNN's vector of the customer, without neighbours, 8 places | 1.4784 (1.154 + 0.325, 7.0) | 0.1094 (0.059 + 0.051, 1.4) | 0.5659 (0.400 + 0.165, 6.0) |
| TIFU-KNN's vector of the customer, without neighbours, 10 places | 1.4959 (1.389 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.5555 (0.443 + 0.113, 6.8) |
| TIFU-KNN's vector of the customer, without neighbours, one list | 1.4937 (1.364 + 0.129, 8.4) | 0.1095 (0.059 + 0.050, 1.4) | 0.5658 (0.425 + 0.140, 6.4) |
| how many of the item's customers bought it again (RCP), 5 places | 1.7658 (1.166 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.6164 (0.379 + 0.238, 4.3) |
| how many of the item's customers bought it again (RCP), 8 places | 1.9374 (1.613 + 0.325, 7.0) | 0.1095 (0.059 + 0.051, 1.4) | 0.6183 (0.453 + 0.165, 6.0) |
| how many of the item's customers bought it again (RCP), 10 places | 1.9465 (1.840 + 0.106, 8.5) | 0.1096 (0.059 + 0.050, 1.4) | 0.5960 (0.484 + 0.113, 6.8) |
| how many of the item's customers bought it again (RCP), one list | 1.9184 (1.708 + 0.211, 7.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.6185 (0.455 + 0.164, 5.9) |
| RCP by the item's usual days between (ATD), 5 places | 1.7273 (1.128 + 0.600, 4.6) | 0.1086 (0.058 + 0.051, 1.4) | 0.6179 (0.380 + 0.238, 4.3) |
| RCP by the item's usual days between (ATD), 8 places | 1.8866 (1.562 + 0.325, 7.0) | 0.1095 (0.059 + 0.051, 1.4) | 0.6180 (0.453 + 0.165, 6.0) |
| RCP by the item's usual days between (ATD), 10 places | 1.9126 (1.806 + 0.106, 8.5) | 0.1096 (0.059 + 0.050, 1.4) | 0.5960 (0.484 + 0.113, 6.8) |
| RCP by the item's usual days between (ATD), one list | 1.8276 (1.500 + 0.328, 6.6) | 0.1082 (0.057 + 0.051, 1.2) | 0.6214 (0.436 + 0.186, 5.5) |
| RCP by the customer's own rate (PG), 5 places | 1.7658 (1.166 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.6164 (0.379 + 0.238, 4.3) |
| RCP by the customer's own rate (PG), 8 places | 1.9374 (1.613 + 0.325, 7.0) | 0.1095 (0.059 + 0.051, 1.4) | 0.6183 (0.453 + 0.165, 6.0) |
| RCP by the customer's own rate (PG), 10 places | 1.9465 (1.840 + 0.106, 8.5) | 0.1096 (0.059 + 0.050, 1.4) | 0.5960 (0.484 + 0.113, 6.8) |
| RCP by the customer's own rate (PG), one list | 1.8930 (1.614 + 0.279, 7.0) | 0.1092 (0.058 + 0.051, 1.4) | 0.6201 (0.451 + 0.169, 5.8) |
| RCP by that rate, highest at the customer's usual days between (MPG), 5 places | 1.7658 (1.166 + 0.600, 4.6) | 0.1087 (0.058 + 0.051, 1.4) | 0.6164 (0.379 + 0.238, 4.3) |
| RCP by that rate, highest at the customer's usual days between (MPG), 8 places | 1.9374 (1.613 + 0.325, 7.0) | 0.1095 (0.059 + 0.051, 1.4) | 0.6183 (0.453 + 0.165, 6.0) |
| RCP by that rate, highest at the customer's usual days between (MPG), 10 places | 1.9465 (1.840 + 0.106, 8.5) | 0.1096 (0.059 + 0.050, 1.4) | 0.5960 (0.484 + 0.113, 6.8) |
| RCP by that rate, highest at the customer's usual days between (MPG), one list | 1.8971 (1.623 + 0.274, 7.0) | 0.1092 (0.058 + 0.051, 1.4) | 0.6202 (0.451 + 0.169, 5.8) |
| weights for times, one list | 1.3177 (0.765 + 0.553, 4.8) | 0.1095 (0.059 + 0.051, 1.4) | 0.5653 (0.402 + 0.163, 6.0) |
| weights for times, days, one list | 1.4089 (0.914 + 0.495, 5.3) | 0.1091 (0.058 + 0.051, 1.4) | 0.5602 (0.359 + 0.201, 5.3) |
| weights for times, since, one list | 1.4743 (1.251 + 0.223, 7.7) | 0.1094 (0.059 + 0.051, 1.4) | 0.5767 (0.418 + 0.158, 6.1) |
| weights for times, window_count, one list | 2.0192 (1.746 + 0.273, 6.9) | 0.1097 (0.059 + 0.051, 1.4) | 0.6161 (0.442 + 0.174, 5.8) |
| weights for times, window_count, vector_score, one list | 2.0350 (1.785 + 0.250, 7.1) | 0.1097 (0.059 + 0.051, 1.4) | 0.6165 (0.442 + 0.174, 5.8) |
| weights for the ranker's, one list | 2.0268 (1.788 + 0.239, 7.1) | 0.1093 (0.059 + 0.051, 1.4) | 0.6212 (0.469 + 0.153, 6.2) |
| weights for the ranker's, times, one list | 2.0480 (1.824 + 0.224, 7.4) | 0.1092 (0.059 + 0.051, 1.4) | 0.6223 (0.468 + 0.154, 6.2) |
| weights for the ranker's, times, 5 places | 1.8359 (1.236 + 0.600, 4.6) | 0.1085 (0.058 + 0.051, 1.4) | 0.6093 (0.372 + 0.238, 4.3) |
| weights for the ranker's, times, 8 places | 2.0134 (1.689 + 0.325, 7.0) | 0.1093 (0.059 + 0.051, 1.4) | 0.6213 (0.456 + 0.165, 6.0) |
| weights for the ranker's, times, 10 places | 2.0450 (1.939 + 0.106, 8.5) | 0.1095 (0.059 + 0.050, 1.4) | 0.6006 (0.488 + 0.113, 6.8) |
| weights for the ranker's, times, one list, the ranker's score as it is | 0.9900 (0.013 + 0.977, 0.0) | 0.0566 (0.000 + 0.057, 0.0) | 0.3629 (0.000 + 0.363, 0.0) |
| weights for the ranker's, times, one list, the ranker's score moved alone | 2.0399 (1.832 + 0.208, 7.4) | 0.1095 (0.059 + 0.051, 1.4) | 0.6158 (0.478 + 0.137, 6.4) |
| weights for the ranker's, times, since, one list | 2.0458 (1.821 + 0.225, 7.4) | 0.1093 (0.059 + 0.051, 1.4) | 0.6220 (0.467 + 0.155, 6.1) |
| weights for the ranker's, times, days, one list | 2.0693 (1.858 + 0.211, 7.5) | 0.1091 (0.058 + 0.051, 1.4) | 0.6258 (0.451 + 0.175, 5.8) |
| weights for the ranker's, times, rcp, one list | 2.0752 (1.855 + 0.221, 7.4) | 0.1093 (0.059 + 0.051, 1.4) | 0.6277 (0.469 + 0.159, 6.1) |
| weights for the ranker's less vector_score, times, one list | 2.0418 (1.832 + 0.210, 7.6) | 0.1092 (0.059 + 0.051, 1.4) | 0.6219 (0.468 + 0.154, 6.2) |
| weights for the ranker's less cooc_count, times, one list | 2.0490 (1.825 + 0.224, 7.4) | 0.1091 (0.059 + 0.051, 1.4) | 0.6226 (0.468 + 0.154, 6.1) |
| weights for the ranker's less popular_score, times, one list | 2.0465 (1.822 + 0.224, 7.4) | 0.1092 (0.059 + 0.051, 1.4) | 0.6226 (0.468 + 0.154, 6.2) |
| weights for the ranker's less item_norm, times, one list | 2.0349 (1.814 + 0.221, 7.4) | 0.1092 (0.059 + 0.051, 1.4) | 0.6217 (0.468 + 0.154, 6.2) |
| weights for the ranker's less last_item_cosine, times, one list | 2.0460 (1.822 + 0.224, 7.4) | 0.1094 (0.059 + 0.051, 1.4) | 0.6214 (0.467 + 0.155, 6.2) |
| weights for the ranker's less log_history_len, times, one list | 2.0558 (1.845 + 0.211, 7.6) | 0.1093 (0.059 + 0.051, 1.4) | 0.6211 (0.455 + 0.167, 5.9) |
| weights for the ranker's less window_count, times, one list | 2.0215 (1.796 + 0.225, 7.4) | 0.1092 (0.059 + 0.051, 1.4) | 0.6220 (0.466 + 0.156, 6.1) |
| weights for the ranker's less item_age, times, one list | 2.0454 (1.821 + 0.224, 7.4) | 0.1093 (0.059 + 0.051, 1.4) | 0.6222 (0.468 + 0.154, 6.1) |
| weights for the ranker's less pair_share, times, one list | 2.0471 (1.823 + 0.224, 7.4) | 0.1092 (0.059 + 0.051, 1.4) | 0.6231 (0.468 + 0.155, 6.2) |
| weights for the ranker's less nearest_cosine, times, one list | 2.0552 (1.829 + 0.226, 7.3) | 0.1092 (0.059 + 0.051, 1.4) | 0.6216 (0.467 + 0.155, 6.1) |
| weights for the ranker's less recent_count, times, one list | 2.0490 (1.826 + 0.223, 7.4) | 0.1093 (0.059 + 0.051, 1.4) | 0.6186 (0.466 + 0.153, 6.2) |
| BM25 without its filter, setting 1 | 1.6795 (1.439 + 0.241, 7.5) | 0.0784 (0.059 + 0.019, 1.4) | 0.4457 (0.389 + 0.057, 6.5) |
| BM25 without its filter, setting 2 | 1.7371 (1.477 + 0.261, 7.4) | 0.0786 (0.059 + 0.020, 1.4) | 0.4414 (0.386 + 0.055, 6.5) |
| BM25 without its filter, setting 3 | 1.7954 (1.533 + 0.263, 7.4) | 0.0786 (0.059 + 0.020, 1.4) | 0.4410 (0.385 + 0.056, 6.5) |
| BM25 without its filter, setting 4 | 0.7230 (0.630 + 0.093, 4.2) | 0.0685 (0.058 + 0.011, 1.4) | 0.3111 (0.281 + 0.030, 5.0) |
| BM25 without its filter, setting 5 | 0.8005 (0.694 + 0.106, 4.6) | 0.0685 (0.058 + 0.011, 1.4) | 0.3222 (0.293 + 0.029, 5.2) |
| BM25 without its filter, setting 6 | 1.7507 (1.303 + 0.448, 4.9) | 0.0889 (0.059 + 0.030, 1.4) | 0.5367 (0.452 + 0.084, 6.6) |
