# What the program for the e-mails leaves to the shop's visitors

On 2026-12-31, on 4 vCPUs that other work kept busy too. The gateway had `-max-rate=100`, which it counts over every request together. `mail` asked it without an end while visitors asked at random times.

| Shop | `mail` | visitors, on the mean | answered | refused with 503 |
|---|---|---|---:|---:|
| cosmetics, 92,652 customers, with the `compose.yaml` of docs/SHELF-SHOPIFY.md and shelves through Caddy | as it is | 5 a second for 20 s | 99 | 0 |
| the same | as it is | 40 a second for 45 s | 1,789 | 0 |
| made up, 41 customers | as it is | 40 a second for 20 s | 798 | 0 |
| the same | without its pause | 40 a second for 20 s | 795 | 3 |

At the cosmetics shop the median visitor waited 3 ms and one in a hundred 9 ms. `mail` made 2,755 requests in the 65 seconds of the first two rows, 42 a second.

The run at the cosmetics shop went to its end: 92,652 rows of 18 cells, none of them empty, in 35 minutes and 49 seconds, 43 a second, and no request of it was refused. 2,195 rows held the best sellers. 769 of the 38,403 products had no picture and were passed over.

Alone, on one connection and without a pause, a program asked for the 92,652 customers in 140 s, 662 a second. A second gateway, asked over four connections in 46 s, gave each the same four products.
