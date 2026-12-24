# The customers' own items, through the gateway

`again.py gateway` at 21aa703, beside ed98d17. Right items among the ten, own + new, and the mean number of own items shown, for the customers who buy in a period and had bought before it, asked for at its start: the builder and the gateway themselves, over 3 seeds of ALS. Differences with their 95% interval over 10,000 draws of the customers.

| shop | customers with | requests | without own | `own` 5 | `own` "auto" | BM25, the comparison's setting | "auto" less `own` 5 | "auto" less BM25 |
|---|---|---:|---|---|---|---|---|---|
| `uci` | several orders | 11,189 | 0.8447 (0.042 + 0.803, 0.0) | 2.1574 (1.683 + 0.474, 4.9) | 3.2549 (3.207 + 0.048, 9.3) | 2.6043 (2.524 + 0.081, 8.8) | +1.0975 (+1.0514 to +1.1431), 1.51 times | +0.6506 (+0.6109 to +0.6897), 1.25 times |
| `uci` | one order | 1,769 | 0.9146 (0.003 + 0.911, 0.0) | 1.3648 (0.781 + 0.584, 4.6) | 2.0479 (1.832 + 0.216, 7.5) | 1.6795 (1.439 + 0.241, 7.5) | +0.6831 (+0.6143 to +0.7539), 1.50 times | +0.3684 (+0.3060 to +0.4321), 1.22 times |
| `electronics` | several orders | 20,557 | 0.0614 (0.000 + 0.061, 0.0) | 0.1562 (0.112 + 0.044, 3.6) | 0.1628 (0.124 + 0.039, 4.2) | 0.1540 (0.125 + 0.029, 4.5) | +0.0065 (+0.0043 to +0.0089), 1.04 times | +0.0088 (+0.0052 to +0.0122), 1.06 times |
| `electronics` | one order | 19,915 | 0.0516 (0.000 + 0.052, 0.0) | 0.1038 (0.058 + 0.046, 1.4) | 0.1046 (0.059 + 0.046, 1.4) | 0.0889 (0.059 + 0.030, 1.4) | +0.0008 (+0.0001 to +0.0016), 1.01 times | +0.0157 (+0.0125 to +0.0190), 1.18 times |
| `cosmetics` | several orders | 4,254 | 0.3289 (0.000 + 0.329, 0.0) | 0.6602 (0.450 + 0.211, 4.9) | 0.8036 (0.679 + 0.124, 7.7) | 0.6528 (0.627 + 0.026, 9.1) | +0.1433 (+0.1237 to +0.1633), 1.22 times | +0.1508 (+0.1281 to +0.1730), 1.23 times |
| `cosmetics` | one order | 6,583 | 0.3265 (0.000 + 0.326, 0.0) | 0.5406 (0.319 + 0.221, 4.3) | 0.6093 (0.449 + 0.161, 5.9) | 0.5367 (0.452 + 0.084, 6.6) | +0.0687 (+0.0564 to +0.0814), 1.13 times | +0.0726 (+0.0588 to +0.0863), 1.14 times |

Answers without own and with `own` 5, asked of the gateway before too, each on the bundle of its own builder, seed 1: 128,534, of which 0 differ in an item, a score or a mark.

Lists of "auto" with as many right own, right new and own items as `order.md`'s replay has: 191,856 of 192,801.
