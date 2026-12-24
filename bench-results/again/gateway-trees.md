# The customers' own items, through the gateway

`again.py gateway` at 5dc1ca4, beside 44d18aa. Right items among the ten, own + new, and the mean number of own items shown, for the customers who buy in a period and had bought before it, asked for at its start: the builder and the gateway themselves, over 3 seeds of ALS. Differences with their 95% interval over 10,000 draws of the customers.

| shop | customers with | requests | without own | `own` 5 | `own` "auto" | BM25, the comparison's setting | "auto" less `own` 5 | "auto" less BM25 |
|---|---|---:|---|---|---|---|---|---|
| `uci` | several orders | 11,189 | 0.8658 (0.042 + 0.824, 0.0) | 2.1670 (1.682 + 0.485, 4.9) | 3.2689 (3.235 + 0.034, 9.4) | 2.6043 (2.524 + 0.081, 8.8) | +1.1019 (+1.0546 to +1.1488), 1.51 times | +0.6646 (+0.6240 to +0.7052), 1.26 times |
| `uci` | one order | 1,769 | 0.9778 (0.003 + 0.974, 0.0) | 1.3769 (0.781 + 0.596, 4.6) | 2.0480 (1.827 + 0.221, 7.4) | 1.6795 (1.439 + 0.241, 7.5) | +0.6712 (+0.6050 to +0.7400), 1.49 times | +0.3686 (+0.3064 to +0.4319), 1.22 times |
| `electronics` | several orders | 20,557 | 0.0705 (0.000 + 0.070, 0.0) | 0.1629 (0.112 + 0.051, 3.6) | 0.1691 (0.123 + 0.046, 4.2) | 0.1540 (0.125 + 0.029, 4.5) | +0.0062 (+0.0041 to +0.0085), 1.04 times | +0.0151 (+0.0119 to +0.0181), 1.10 times |
| `electronics` | one order | 19,915 | 0.0566 (0.000 + 0.057, 0.0) | 0.1086 (0.058 + 0.051, 1.4) | 0.1092 (0.059 + 0.051, 1.4) | 0.0889 (0.059 + 0.030, 1.4) | +0.0006 (-0.0000 to +0.0014), 1.01 times | +0.0203 (+0.0174 to +0.0232), 1.23 times |
| `cosmetics` | several orders | 4,254 | 0.3622 (0.000 + 0.362, 0.0) | 0.6798 (0.450 + 0.230, 4.9) | 0.8033 (0.690 + 0.113, 7.8) | 0.6528 (0.627 + 0.026, 9.1) | +0.1235 (+0.1030 to +0.1438), 1.18 times | +0.1505 (+0.1288 to +0.1722), 1.23 times |
| `cosmetics` | one order | 6,583 | 0.3629 (0.000 + 0.363, 0.0) | 0.5571 (0.319 + 0.238, 4.3) | 0.6223 (0.468 + 0.154, 6.2) | 0.5367 (0.452 + 0.084, 6.6) | +0.0652 (+0.0519 to +0.0790), 1.12 times | +0.0856 (+0.0731 to +0.0984), 1.16 times |

## Beside 44d18aa

The same requests to the builder and the gateway of that commit.

| shop | customers with | asked | before | now | now less before | over before |
|---|---|---|---|---|---|---|
| `uci` | several orders | without own | 0.8447 (0.042 + 0.803, 0.0) | 0.8658 (0.042 + 0.824, 0.0) | +0.0211 (+0.0101 to +0.0320) | +2.5% (+1.2% to +3.8%) |
| `uci` | several orders | `own` 5 | 2.1574 (1.683 + 0.474, 4.9) | 2.1670 (1.682 + 0.485, 4.9) | +0.0095 (+0.0008 to +0.0182) | +0.4% (+0.0% to +0.8%) |
| `uci` | several orders | `own` "auto" | 3.2549 (3.207 + 0.048, 9.3) | 3.2689 (3.235 + 0.034, 9.4) | +0.0140 (+0.0026 to +0.0253) | +0.4% (+0.1% to +0.8%) |
| `uci` | one order | without own | 0.9146 (0.003 + 0.911, 0.0) | 0.9778 (0.003 + 0.974, 0.0) | +0.0631 (+0.0335 to +0.0927) | +6.9% (+3.6% to +10.3%) |
| `uci` | one order | `own` 5 | 1.3648 (0.781 + 0.584, 4.6) | 1.3769 (0.781 + 0.596, 4.6) | +0.0121 (-0.0130 to +0.0377) | +0.9% (-0.9% to +2.8%) |
| `uci` | one order | `own` "auto" | 2.0479 (1.832 + 0.216, 7.5) | 2.0480 (1.827 + 0.221, 7.4) | +0.0002 (-0.0260 to +0.0273) | +0.0% (-1.3% to +1.3%) |
| `electronics` | several orders | without own | 0.0614 (0.000 + 0.061, 0.0) | 0.0705 (0.000 + 0.070, 0.0) | +0.0091 (+0.0063 to +0.0118) | +14.8% (+10.0% to +19.7%) |
| `electronics` | several orders | `own` 5 | 0.1562 (0.112 + 0.044, 3.6) | 0.1629 (0.112 + 0.051, 3.6) | +0.0066 (+0.0043 to +0.0090) | +4.2% (+2.7% to +5.8%) |
| `electronics` | several orders | `own` "auto" | 0.1628 (0.124 + 0.039, 4.2) | 0.1691 (0.123 + 0.046, 4.2) | +0.0063 (+0.0040 to +0.0087) | +3.9% (+2.4% to +5.4%) |
| `electronics` | one order | without own | 0.0516 (0.000 + 0.052, 0.0) | 0.0566 (0.000 + 0.057, 0.0) | +0.0050 (+0.0026 to +0.0074) | +9.7% (+5.0% to +14.7%) |
| `electronics` | one order | `own` 5 | 0.1038 (0.058 + 0.046, 1.4) | 0.1086 (0.058 + 0.051, 1.4) | +0.0048 (+0.0024 to +0.0070) | +4.6% (+2.3% to +6.9%) |
| `electronics` | one order | `own` "auto" | 0.1046 (0.059 + 0.046, 1.4) | 0.1092 (0.059 + 0.051, 1.4) | +0.0046 (+0.0023 to +0.0069) | +4.4% (+2.1% to +6.7%) |
| `cosmetics` | several orders | without own | 0.3289 (0.000 + 0.329, 0.0) | 0.3622 (0.000 + 0.362, 0.0) | +0.0333 (+0.0224 to +0.0442) | +10.1% (+6.7% to +13.7%) |
| `cosmetics` | several orders | `own` 5 | 0.6602 (0.450 + 0.211, 4.9) | 0.6798 (0.450 + 0.230, 4.9) | +0.0196 (+0.0108 to +0.0289) | +3.0% (+1.6% to +4.4%) |
| `cosmetics` | several orders | `own` "auto" | 0.8036 (0.679 + 0.124, 7.7) | 0.8033 (0.690 + 0.113, 7.8) | -0.0002 (-0.0134 to +0.0129) | -0.0% (-1.7% to +1.6%) |
| `cosmetics` | one order | without own | 0.3265 (0.000 + 0.326, 0.0) | 0.3629 (0.000 + 0.363, 0.0) | +0.0364 (+0.0273 to +0.0456) | +11.1% (+8.3% to +14.1%) |
| `cosmetics` | one order | `own` 5 | 0.5406 (0.319 + 0.221, 4.3) | 0.5571 (0.319 + 0.238, 4.3) | +0.0165 (+0.0090 to +0.0240) | +3.1% (+1.6% to +4.5%) |
| `cosmetics` | one order | `own` "auto" | 0.6093 (0.449 + 0.161, 5.9) | 0.6223 (0.468 + 0.154, 6.2) | +0.0130 (+0.0042 to +0.0220) | +2.1% (+0.7% to +3.6%) |

Lists of "auto" with as many right own, right new and own items as `order.md`'s replay has: 192,682 of 192,801.
