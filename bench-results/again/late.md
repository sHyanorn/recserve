# With a bundle 28 days old

`again.py late` at c75e94e, from what `again.py read --late` computed: each period asked, at its start, of the bundle that was built at the start of the period before, by a gateway that has the events since. Right items among the ten, own + new, and the mean number of own items shown. Differences with their 95% interval over 10,000 draws of the customers.

| shop, 3 seeds | customers with | requests | `own` 5 | `own` "auto" | BM25 without its filter, fitted anew | "auto" less `own` 5 | "auto" less BM25 |
|---|---|---:|---|---|---|---|---|
| `uci` | several orders | 10,637 | 2.0867 (1.653 + 0.434, 4.9) | 3.2376 (3.193 + 0.045, 9.4) | 2.5906 (2.509 + 0.081, 8.8) | +1.1509 (+1.1048 to +1.1977), 1.55 times | +0.6470 (+0.6071 to +0.6869), 1.25 times |
| `uci` | one order | 1,631 | 1.3137 (0.766 + 0.548, 4.6) | 1.9963 (1.803 + 0.194, 7.6) | 1.6438 (1.406 + 0.237, 7.5) | +0.6826 (+0.6154 to +0.7496), 1.52 times | +0.3525 (+0.2888 to +0.4169), 1.21 times |
| `electronics` | several orders | 19,817 | 0.1541 (0.108 + 0.046, 3.5) | 0.1553 (0.111 + 0.044, 3.6) | 0.1566 (0.127 + 0.029, 4.5) | +0.0012 (-0.0010 to +0.0034), 1.01 times | -0.0014 (-0.0057 to +0.0029), 0.99 times |
| `electronics` | one order | 19,091 | 0.1047 (0.055 + 0.049, 1.4) | 0.1039 (0.054 + 0.050, 1.3) | 0.0908 (0.061 + 0.030, 1.4) | -0.0008 (-0.0014 to -0.0002), 0.99 times | +0.0131 (+0.0094 to +0.0168), 1.14 times |
| `cosmetics` | several orders | 2,525 | 0.6531 (0.455 + 0.198, 4.9) | 0.7715 (0.654 + 0.118, 7.5) | 0.6321 (0.609 + 0.023, 9.1) | +0.1184 (+0.0941 to +0.1439), 1.18 times | +0.1394 (+0.1110 to +0.1678), 1.22 times |
| `cosmetics` | one order | 2,943 | 0.5070 (0.303 + 0.204, 4.2) | 0.5597 (0.406 + 0.154, 5.6) | 0.5063 (0.416 + 0.091, 6.2) | +0.0528 (+0.0365 to +0.0694), 1.10 times | +0.0535 (+0.0327 to +0.0740), 1.11 times |
