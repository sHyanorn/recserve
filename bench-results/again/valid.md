# The customers' own items, through the gateway

`again.py gateway` at 5af6673, beside 90d69e4. Right items among the ten, own + new, and the mean number of own items shown, for the customers who buy in a period and had bought before it, asked for at its start: the builder and the gateway themselves, over 3 seeds of ALS. Differences with their 95% interval over 10,000 draws of the customers.

| shop | customers with | requests | without own | `own` 5 | `own` "auto" | BM25, the comparison's setting | "auto" less `own` 5 | "auto" less BM25 |
|---|---|---:|---|---|---|---|---|---|
| `uci-valid` | several orders | 937 | 0.8236 (0.083 + 0.741, 0.0) | 1.8837 (1.465 + 0.418, 4.8) | 2.7332 (2.668 + 0.065, 9.0) | 2.1793 (2.112 + 0.067, 8.6) | +0.8495 (+0.7417 to +0.9527), 1.45 times | +0.5539 (+0.4490 to +0.6564), 1.25 times |
| `uci-valid` | one order | 121 | 0.8237 (0.025 + 0.799, 0.0) | 1.1791 (0.702 + 0.477, 3.9) | 1.5289 (1.325 + 0.204, 6.6) | 1.5041 (1.306 + 0.198, 7.3) | +0.3499 (+0.1598 to +0.5482), 1.30 times | +0.0248 (-0.2067 to +0.2534), 1.02 times |
| `electronics-valid` | several orders | 4,882 | 0.0677 (0.000 + 0.068, 0.0) | 0.1726 (0.119 + 0.053, 3.5) | 0.1750 (0.127 + 0.048, 4.0) | 0.1555 (0.128 + 0.028, 4.5) | +0.0024 (-0.0017 to +0.0064), 1.01 times | +0.0195 (+0.0121 to +0.0269), 1.13 times |
| `electronics-valid` | one order | 3,207 | 0.0656 (0.000 + 0.066, 0.0) | 0.1200 (0.060 + 0.060, 1.4) | 0.1198 (0.060 + 0.060, 1.4) | 0.0939 (0.060 + 0.033, 1.4) | -0.0002 (-0.0012 to +0.0007), 1.00 times | +0.0260 (+0.0180 to +0.0343), 1.28 times |
| `cosmetics-valid` | several orders | 3,955 | 0.3306 (0.000 + 0.331, 0.0) | 0.7815 (0.573 + 0.209, 4.9) | 0.9724 (0.838 + 0.135, 7.4) | 0.7707 (0.741 + 0.030, 9.2) | +0.1910 (+0.1694 to +0.2123), 1.24 times | +0.2018 (+0.1777 to +0.2259), 1.26 times |
| `cosmetics-valid` | one order | 3,564 | 0.3395 (0.000 + 0.340, 0.0) | 0.5492 (0.318 + 0.231, 4.2) | 0.6254 (0.446 + 0.179, 5.7) | 0.5362 (0.442 + 0.094, 6.3) | +0.0762 (+0.0595 to +0.0931), 1.14 times | +0.0892 (+0.0695 to +0.1092), 1.17 times |

Answers without own and with `own` 5, asked of the gateway before too, each on the bundle of its own builder, seed 1: 33,332, of which 0 differ in an item, a score or a mark.
