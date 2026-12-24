`experiments/big-swap/run.sh` and `table.py` ([how](../../experiments/big-swap/README.md)): a gateway of b47d4fa, before, and of ba72d7c, after, in turn on 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, 16 GB, with the load on the same machine: 100 requests a second to `/v1/recommend`, 20 to `/v1/similar` and 20 to `/v1/events`. Each cell holds the three runs, from least to most.

The shop: 2,945,736 lines of 265,773 customers and 97,206 items in day1, 2,972,489 lines of 266,051 customers and 97,620 items in day2.

| | before | after |
|---|---|---|
| the swap, s | 25.3 / 26.1 / 30.1 | 9.0 / 9.5 / 11.1 |
| longest wait of an event in the swap, ms | 24811.46 / 25647.04 / 29570.67 | 11.13 / 18.65 / 73.12 |
| recommend p99 before, ms | 7.55 / 7.92 / 8.29 | 6.64 / 7.84 / 8.64 |
| recommend p99 in the swap, ms | 8.23 / 8.36 / 9.33 | 8.19 / 8.51 / 9.07 |
| recommend p99 in the 20 s after, ms | 12.65 / 46.91 / 91.51 | 6.47 / 7.78 / 8.26 |
| recommend, longest in the 20 s after, ms | 198.84 / 233.92 / 272.20 | 10.46 / 14.81 / 19.97 |
| most memory in the preload, MiB | 3097 / 3097 / 3101 | 3187 / 3215 / 3267 |
| most memory in the swap, MiB | 3888 / 3910 / 3960 | 3753 / 3815 / 3918 |
| the start, s | 29.8 / 32.8 / 35.6 | 17.6 / 18.5 / 19.1 |

Wrong or missing answers: none
