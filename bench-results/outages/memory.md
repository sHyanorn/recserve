# The most memory of a gateway at its start

Taken on 2026-12-27 for D335 with [memory.py](memory.py), or the script that it was made from, on one 4-vCPU cloud VM with 16 GB. The gateways are that of 10229d5, before D324, that of 8831a6c, which put the files in a queue without a useful bound, and the one with D335. Valkey has the files already, as after a kill. UCI and X5 have their dates moved to today. The made-up shop is that of [experiments/big-swap/gen.py](../../experiments/big-swap/gen.py) with 300,000 items, and in the last three lines each customer is their SHA-256, as the plugin for WooCommerce sends it. Three turns of the first two shops, two of the third, and two to four of the last.

| shop | gateway | files read, s | serves after, s | most memory, GiB |
|---|---|---:|---:|---:|
| UCI, 766,037 lines | before D324 | 1.7 to 1.8 | 3.4 | 0.36 to 0.4 |
| UCI, 766,037 lines | D324 as it was first | 0.9 | 2.5 to 2.6 | 0.42 to 0.47 |
| UCI, 766,037 lines | D335 | 0.9 to 1 | 2.6 | 0.4 to 0.43 |
| X5's remainder 0, 2,141,417 lines | before D324 | 6.8 to 8 | 13.6 to 14.9 | 1.23 to 1.34 |
| X5's remainder 0, 2,141,417 lines | D324 as it was first | 3 to 3.3 | 9.8 to 10.4 | 1.22 to 1.26 |
| X5's remainder 0, 2,141,417 lines | D335 | 4.3 to 4.6 | 11 to 11.6 | 1.21 to 1.38 |
| made up, 10,000,000 lines, customers of 8 characters | before D324 | 56 to 57.4 | 91.2 to 91.7 | 5.17 to 5.4 |
| made up, 10,000,000 lines, customers of 8 characters | D324 as it was first | 18.6 to 19.6 | 52.3 to 54.1 | 5.6 to 6.55 |
| made up, 10,000,000 lines, customers of 8 characters | D335 | 39.9 to 41.1 | 73.7 to 77.5 | 5.25 to 5.38 |
| the same, customers of 64 characters | before D324 | 63 to 65.4 | 96.2 to 99.6 | 5.38 to 5.51 |
| the same, customers of 64 characters | D324 as it was first | 23.6 to 24.1 | 60 to 60.6 | 6.77 to 7.1 |
| the same, customers of 64 characters | D335 | 49.7 to 59.8 | 85.8 to 95.9 | 5.23 to 5.56 |

A start on an empty Valkey of the last shop held 6.0 GiB with D335 and 7.95 GiB with D324 as it was first.
