# What the column from an item's partners costs

With 50 partners, K1 1.2 and B 0.1, on 2026-12-26: one VM with 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.30GHz, 16 GB, kernel 6.18.44, Go 1.27.5, with nothing else running. **Before** is 0.5.0, 5a81f93f, with the bundle of its builder, **after** 8f69c7c3 with that of its own, in turn, and in the tables of `partner_cost.py` the same gateway as of 56336653. Cells with several numbers have one for each run.

## A request

Under load, by `SCENARIO=stream scripts/bench-versions.sh`: Video_Games with 25,612 items and a window of 14 days, built as [BENCHMARKS.md](../../docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) has it (7542f2dd1cf5 before, 66d4b92b3200 after), four shard replicas, Kafka and Valkey on three of the CPUs, an event after each request, the cache off, three runs of 60 s each. No run was noisy.

| requests/s | | p50, the middle run | p99 of each run | degraded, each run | gateway, ms CPU a recommendation |
|---:|---|---:|---:|---:|---:|
| 550 | before | 2.61 ms | 10.73 / 17.50 / 11.28 ms | 0.15 / 0.39 / 0.12% | 1.90 |
| 550 | after | 2.95 ms | 14.76 / 15.38 / 11.24 ms | 0.20 / 0.26 / 0.08% | 2.01 |
| 100 | before | 2.85 ms | 4.40 / 4.27 / 4.20 ms | 0.00 / 0.02 / 0.00% | 2.73 |
| 100 | after | 2.95 ms | 4.21 / 4.55 / 4.30 ms | 0.02 / 0.00 / 0.00% | 2.89 |

One request after another, by `partner_cost.py requests`, the two gateways in turn for the same customer, the shards and the histories in the gateway's process, the cache off, three rounds of 2,000 customers drawn at random and of the 200 with the longest histories three times:

| shop | history, lines | `own` | p50 before | p50 after | p99 before | p99 after |
|---|---|---|---:|---:|---:|---:|
| Video_Games, 25,612 items | half have 2 or fewer, one in 100 more than 18 | none | 1.18 / 1.17 / 1.24 ms | 1.23 / 1.21 / 1.29 ms | 2.16 / 2.06 / 2.27 ms | 2.26 / 2.11 / 2.44 ms |
| | | "auto" | 1.29 / 1.28 / 1.43 ms | 1.34 / 1.33 / 1.49 ms | 2.34 / 2.35 / 2.77 ms | 2.61 / 2.51 / 2.77 ms |
| Ta-Feng, 22,542 items | half have 13 or fewer, one in 100 more than 128 | none | 1.95 / 1.77 / 1.98 ms | 2.06 / 1.87 / 2.06 ms | 2.98 / 2.77 / 3.01 ms | 3.21 / 2.82 / 3.17 ms |
| | | "auto" | 1.89 / 2.30 / 2.09 ms | 2.00 / 2.37 / 2.19 ms | 3.01 / 3.49 / 3.31 ms | 3.16 / 3.73 / 3.45 ms |
| | the 200 longest, 175 at the middle | none | 2.57 / 2.50 / 2.42 ms | 2.93 / 2.82 / 2.77 ms | 3.68 / 3.50 / 4.12 ms | 4.00 / 3.93 / 4.24 ms |

From `tools/bundle`, with `$OLD` a worktree of 5a81f93f with `bin/gateway` built in it, `make build` done here, and `$AT` a directory outside both; the second shop is the directory that `partner_lists.py ask` leaves:

```bash
bash ../../scripts/data.sh $AT/split
for side in old new; do
  [ $side = old ] && tree=$OLD || tree=../..
  uv run python $tree/tools/bundle/build.py $AT/split $AT/$side/bundle --baseline --encoder onnx --ranker --stream 14 --recency --retention 365
done
uv run python partner_cost.py requests $AT --old $OLD --category Video_Games
uv run python partner_cost.py requests $WORK/share/Ta-Feng/1-1 --old $OLD
```

The sum alone takes 0.05 ms for a history of 60 lines and 0.26 to 0.38 ms for one of 500, the most that a gateway reads (`go test -bench PartnerSums ./internal/bundle`).

## The cache

By `partner_cost.py cache`: 3,000 customers of a made-up shop of 24,520 items, each asked for three times some seconds apart, with the default cache in the gateway's process:

| | found before | found after | p50 before | p50 after |
|---|---:|---:|---:|---:|
| without a time, as a page asks | 0 of 3,000 | 0 of 3,000 | 2.23 / 1.92 / 2.12 ms | 2.32 / 2.02 / 2.21 ms |
| at one time, the first visit | 0 of 3,000 | 0 of 3,000 | 2.18 ms | 2.27 ms |
| the second and the third at that time | 3,000 of 3,000 | 3,000 of 3,000 | 0.19 / 0.20 ms | 0.19 / 0.20 ms |

```bash
PYTHONPATH=. uv run python ../../experiments/big-swap/gen.py $AT --rows 400000 --items 25000
uv run python split.py $AT/orders.csv $AT/split --for-sale $AT/for-sale.csv
for side in old new; do
  [ $side = old ] && tree=$OLD || tree=../..
  uv run python $tree/tools/bundle/build.py $AT/split $AT/$side/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
done
uv run python partner_cost.py cache $AT --old $OLD
```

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
