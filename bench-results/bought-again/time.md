# What the number takes at a request

`bought_again.py time` at f7af803, beside baf2def. bin/loadgen at 200 requests a second for 15s after 3s, `k` 10 and `own` "auto", on CPU 0, a gateway on the other 3. A request for each line of the shop's last period, at its time, on the bundle of its start, with the histories in the process and no result cache. In milliseconds, the median of 5 rounds, and the lowest to the highest. The gateways take turns. A build is the whole of build.py on the shop's three files, in seconds, over 3 rounds.

| shop | gateway | p50 | p99 | bytes of the bundle | a build |
|---|---|---:|---:|---:|---:|
| `uci` | before | 4.15 (3.78 to 4.58) | 5.90 (5.51 to 6.35) | 7,728,590 | 26 (24 to 27) |
| `uci` | after | 4.27 (4.16 to 4.54) | 6.19 (5.99 to 6.51) | 7,746,372 | 24 (24 to 24) |
| `electronics` | before | 1.31 (1.28 to 1.35) | 6.70 (6.60 to 6.87) | 20,521,089 | 90 (85 to 91) |
| `electronics` | after | 1.33 (1.31 to 1.35) | 6.59 (6.57 to 6.78) | 20,587,147 | 85 (82 to 90) |
| `cosmetics` | before | 1.42 (1.39 to 1.44) | 7.56 (7.45 to 7.65) | 41,171,542 | 68 (64 to 70) |
| `cosmetics` | after | 1.44 (1.41 to 1.44) | 7.49 (7.45 to 7.62) | 41,307,282 | 64 (62 to 66) |
