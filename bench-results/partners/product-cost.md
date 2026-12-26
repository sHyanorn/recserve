# What the column from an item's partners costs

With 50 partners, K1 1.2 and B 0.1, on 2026-12-26: one VM with 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.30GHz, 16 GB, kernel 6.18.44, Go 1.27.5, with nothing else running. **Before** is 0.5.0, 5a81f93f, with the bundle of its builder, **after** 8f69c7c3 with that of its own, in turn. Cells with several numbers have one for each run.

## A request

Under load, by `SCENARIO=stream scripts/bench-versions.sh`: Video_Games with 25,612 items and a window of 14 days, built as [BENCHMARKS.md](../../docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) has it (7542f2dd1cf5 before, 66d4b92b3200 after), four shard replicas, Kafka and Valkey on three of the CPUs, an event after each request, the cache off, three runs of 60 s each. No run was noisy.

| requests/s | | p50, the middle run | p99 of each run | degraded, each run | gateway, ms CPU a recommendation |
|---:|---|---:|---:|---:|---:|
| 550 | before | 2.61 ms | 10.73 / 17.50 / 11.28 ms | 0.15 / 0.39 / 0.12% | 1.90 |
| 550 | after | 2.95 ms | 14.76 / 15.38 / 11.24 ms | 0.20 / 0.26 / 0.08% | 2.01 |
| 100 | before | 2.85 ms | 4.40 / 4.27 / 4.20 ms | 0.00 / 0.02 / 0.00% | 2.73 |
| 100 | after | 2.95 ms | 4.21 / 4.55 / 4.30 ms | 0.02 / 0.00 / 0.00% | 2.89 |

One request after another, the two gateways in turn for the same customer, the shards and the histories in the gateway's process, the cache off, three rounds of 4,000 customers drawn at random and of the 200 with the longest histories five times:

| shop | history, lines | `own` | p50 before | p50 after | p99 before | p99 after |
|---|---|---|---:|---:|---:|---:|
| Video_Games, 25,612 items | half have 2 or fewer, one in 100 more than 18 | none | 1.18 / 1.11 / 1.07 ms | 1.22 / 1.15 / 1.10 ms | 2.11 / 1.88 / 1.83 ms | 2.20 / 1.99 / 1.94 ms |
| | | "auto" | 1.08 / 1.01 / 0.99 ms | 1.12 / 1.06 / 1.04 ms | 1.88 / 1.68 / 1.68 ms | 2.04 / 1.83 / 1.77 ms |
| Ta-Feng, 22,542 items | half have 13 or fewer, one in 100 more than 133 | none | 1.53 / 1.55 / 1.68 ms | 1.62 / 1.64 / 1.77 ms | 2.16 / 2.25 / 2.51 ms | 2.26 / 2.34 / 2.66 ms |
| | | "auto" | 1.84 / 1.78 / 1.57 ms | 1.94 / 1.88 / 1.66 ms | 2.74 / 2.78 / 1.93 ms | 2.95 / 2.94 / 2.11 ms |
| | the 200 longest, 175 at the middle | none | 1.63 / 1.67 / 1.62 ms | 1.90 / 1.93 / 1.89 ms | 1.88 / 2.17 / 2.39 ms | 2.34 / 2.41 / 2.69 ms |

The sum alone takes 0.05 ms for a history of 60 lines and 0.26 to 0.38 ms for one of 500, the most that a gateway reads (`go test -bench PartnerSums ./internal/bundle`).

## The cache

3,000 customers of a made-up shop of 24,520 items, each asked for three times some seconds apart, with the default cache in the gateway's process:

| | found before | found after | p50 before | p50 after |
|---|---:|---:|---:|---:|
| without a time, as a page asks | 0 of 3,000 | 0 of 3,000 | 1.87 to 1.90 ms | 1.95 to 1.99 ms |
| again at the same `ts` | 3,000 of 3,000 | 3,000 of 3,000 | 0.17 to 0.18 ms | 0.17 to 0.18 ms |

A gateway with a stream state has the request's time in the cache's key, in milliseconds, in every release so far (D059), so a customer who comes back is not found with or without the column.

## A bundle

`partners.npy` has (items + 1) · P · 8 bytes, whatever the orders.

| items | 5 partners | 10 | 20 | 50 | the whole bundle before |
|---:|---:|---:|---:|---:|---:|
| 25,612 | 1.0 MB | 2.0 MB | 4.1 MB | 10.2 MB | 31.1 MB |
| 97,206 | 3.9 MB | 7.8 MB | 15.6 MB | 38.9 MB | 113 MB |
| 1,000,000 | 40 MB | 80 MB | 160 MB | 400 MB | about 1,160 MB, at the bytes an item of the row above |

A gateway holds as many bytes for it, and twice that for a moment while it loads. With 1,000,000 items and 50 partners the checksum takes 0.4 s more and reading and checking the table 0.5 to 0.6 s.

## A build

README.md's build of a made-up shop, 2,945,736 lines of 97,206 items in day1 and 2,972,489 of 97,620 in day2, before and after in turn and then after and before:

| | day1 | day2 | most memory |
|---|---:|---:|---:|
| before | 214 s | 173 s | 2.61 / 2.61 GiB |
| after | 239 s | 220 s | 2.75 / 2.67 GiB |

The table alone takes 19 to 21 s there, and the build makes two, one for the lessons and one to serve. At Ta-Feng, 618,702 lines of which each customer has many, one takes 9 s. 73% of its places are filled in the made-up shop and 94% at Ta-Feng.

## A swap

By `experiments/big-swap/run.sh` on the same shop, from day1's bundle to day2's under load, three runs each, from the least to the most:

| | before | after |
|---|---:|---:|
| the swap | 7.9 / 8.5 / 8.9 s | 8.6 / 8.8 / 9.4 s |
| most memory in it | 3,703 / 3,761 / 3,809 MiB | 3,805 / 3,849 / 3,868 MiB |
| the start | 13.2 / 14.3 / 15.1 s | 14.2 / 14.2 / 14.5 s |
| recommend p99 in the swap | 4.90 / 5.45 / 5.98 ms | 5.54 / 5.60 / 5.77 ms |
| longest wait of an event in it | 6.99 / 7.23 / 17.66 ms | 6.54 / 7.14 / 13.18 ms |

No answer was wrong or missing.
