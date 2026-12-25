# What a read of a history takes with its times

`experiments/history-times` at b10ab1c, three rounds, against redis-server 7.0.15 on the same machine, 4 vCPUs with nothing else to do, on 2026-12-25. The gateway's store is Valkey, a fork of it, which was not measured. A read is that of `internal/history`, a customer's latest 500 events, by the members alone and with the scores, which are the events' times: 20,000 of each a row, in turn, over one connection. The bytes stored are those of the sorted set as it is today. The time is its score, so nothing is added.

Round 1:

| events | bytes stored | bytes of the reply | with the times | p50 | with the times | p99 | with the times |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 | 824 | 665 | 1066 | 0.044 ms | 0.062 ms | 0.104 ms | 0.125 ms |
| 100 | 4152 | 3306 | 5306 | 0.070 ms | 0.135 ms | 0.156 ms | 0.244 ms |
| 500 | 56896 | 16506 | 26506 | 0.242 ms | 0.583 ms | 0.485 ms | 0.966 ms |

Round 2:

| events | bytes stored | bytes of the reply | with the times | p50 | with the times | p99 | with the times |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 | 824 | 665 | 1065 | 0.044 ms | 0.062 ms | 0.105 ms | 0.124 ms |
| 100 | 4152 | 3306 | 5306 | 0.057 ms | 0.120 ms | 0.155 ms | 0.246 ms |
| 500 | 61696 | 16506 | 26506 | 0.234 ms | 0.568 ms | 0.491 ms | 0.944 ms |

Round 3:

| events | bytes stored | bytes of the reply | with the times | p50 | with the times | p99 | with the times |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 | 824 | 665 | 1065 | 0.047 ms | 0.065 ms | 0.101 ms | 0.121 ms |
| 100 | 4152 | 3306 | 5306 | 0.064 ms | 0.126 ms | 0.154 ms | 0.235 ms |
| 500 | 58496 | 16506 | 26506 | 0.237 ms | 0.582 ms | 0.475 ms | 0.940 ms |
