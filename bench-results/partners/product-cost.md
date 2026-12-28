# What the column from an item's partners costs

**The product has 10 partners** (D341). `PARTNERS` was 5 at d659731e, so the commands below are for a checkout of that commit.

With 5 partners and with 10, on 2026-12-26: one VM with 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.30GHz, 16 GB, kernel 6.18.44, Go 1.27.5, with nothing else running. **0.5.0** is 5a81f93f with the bundle of its builder, **5** and **10** are d659731e with that of its own, 10 with `PARTNERS = 10` in `build.py` and no other change. The three take turns. Cells with several numbers have one for each run, and [product-cost.txt](product-cost.txt) holds what the tools printed.

## A request

Under load, by `SCENARIO=stream scripts/bench-versions.sh 550`: Video_Games with 25,612 items and a window of 14 days, built as [BENCHMARKS.md](../../docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) has it, four shard replicas, Kafka and Valkey on three of the CPUs, 550 requests a second with an event after each, the cache off, six runs of 60 s each: three rounds from 0.5.0 to 10 and three more from 10 to 0.5.0. No run was noisy.

| | bundle | p50, the middle run of each three | p99 of each run | degraded, each run | gateway, ms CPU a recommendation, the middle run of each three |
|---|---|---:|---:|---:|---:|
| 0.5.0 | 7542f2dd1cf5 | 2.53 / 2.49 ms | 7.87 / 11.71 / 12.03 / 9.77 / 8.51 / 12.97 ms | 0.04 / 0.13 / 0.17 / 0.08 / 0.05 / 0.20% | 1.87 / 1.86 |
| 5 | e7d0f8595dcc | 2.54 / 2.52 ms | 10.48 / 19.18 / 11.80 / 11.27 / 10.11 / 12.77 ms | 0.13 / 0.56 / 0.12 / 0.18 / 0.07 / 0.14% | 1.91 / 1.89 |
| 10 | 04fb846fa134 | 2.67 / 2.49 ms | 11.36 / 16.83 / 10.41 / 12.34 / 9.66 / 9.61 ms | 0.12 / 0.35 / 0.12 / 0.15 / 0.12 / 0.06% | 1.94 / 1.89 |

The two highest p99 are of two runs one after the other, in the second round.

One request after another, by `partner_cost.py requests`, the three gateways in turn for the same customer, the shards and the histories in the gateway's process, the cache off, three rounds of 2,000 customers drawn at random and of the 200 with the longest histories three times:

| shop | history, lines | `own` | | 0.5.0 | 5 | 10 |
|---|---|---|---|---:|---:|---:|
| Video_Games, 25,612 items | half have 2 or fewer, one in 100 more than 18 | none | p50 | 1.07 / 1.06 / 1.05 ms | 1.09 / 1.08 / 1.08 ms | 1.09 / 1.08 / 1.07 ms |
| | | | p99 | 1.75 / 1.71 / 1.74 ms | 1.84 / 1.91 / 1.80 ms | 1.82 / 1.80 / 1.85 ms |
| | | "auto" | p50 | 1.05 / 1.01 / 1.02 ms | 1.08 / 1.04 / 1.05 ms | 1.08 / 1.04 / 1.06 ms |
| | | | p99 | 1.74 / 1.62 / 1.64 ms | 1.91 / 1.74 / 1.76 ms | 1.90 / 1.75 / 1.77 ms |
| | the 200 longest, 18 at the middle | none | p50 | 1.53 / 1.52 / 1.48 ms | 1.58 / 1.57 / 1.54 ms | 1.59 / 1.58 / 1.54 ms |
| | | | p99 | 1.94 / 2.04 / 2.17 ms | 2.00 / 2.01 / 1.97 ms | 2.06 / 2.09 / 1.94 ms |
| | | "auto" | p50 | 1.50 / 1.53 / 1.71 ms | 1.61 / 1.64 / 1.81 ms | 1.62 / 1.64 / 1.84 ms |
| | | | p99 | 1.97 / 2.20 / 2.55 ms | 2.14 / 2.62 / 2.60 ms | 2.49 / 2.23 / 2.74 ms |
| Ta-Feng, 22,542 items | half have 13 or fewer, one in 100 more than 128 | none | p50 | 1.76 / 1.61 / 1.59 ms | 1.81 / 1.67 / 1.63 ms | 1.81 / 1.67 / 1.63 ms |
| | | | p99 | 2.74 / 2.46 / 2.16 ms | 2.73 / 2.61 / 2.19 ms | 2.85 / 2.52 / 2.25 ms |
| | | "auto" | p50 | 1.71 / 1.78 / 1.88 ms | 1.76 / 1.84 / 1.93 ms | 1.75 / 1.83 / 1.93 ms |
| | | | p99 | 2.44 / 2.73 / 2.75 ms | 2.52 / 2.75 / 2.93 ms | 2.42 / 2.68 / 3.09 ms |
| | the 200 longest, 175 at the middle | none | p50 | 1.91 / 2.01 / 1.95 ms | 2.02 / 2.12 / 2.05 ms | 2.03 / 2.14 / 2.06 ms |
| | | | p99 | 2.71 / 2.94 / 2.64 ms | 2.80 / 3.03 / 2.63 ms | 2.81 / 3.09 / 2.66 ms |
| | | "auto" | p50 | 2.20 / 2.20 / 2.13 ms | 2.30 / 2.31 / 2.24 ms | 2.31 / 2.31 / 2.25 ms |
| | | | p99 | 2.81 / 3.33 / 2.69 ms | 3.02 / 3.43 / 2.88 ms | 3.03 / 3.19 / 2.90 ms |

From `tools/bundle`, with `$OLD` a worktree of 5a81f93f and `$TEN` one of here in which `PARTNERS` is 10, `bin/gateway` built in `$OLD` and here, and `$AT` a directory outside all three. For the second shop `$AT` holds what `partner_lists.py ask` leaves in `share/Ta-Feng/1-1`: its `split`, its `old`, and its `new` as `5` and that of `$TEN` as `10`:

```bash
bash ../../scripts/data.sh $AT/split
for side in old 5 10; do
  case $side in old) tree=$OLD;; 5) tree=../..;; 10) tree=$TEN;; esac
  uv run python $tree/tools/bundle/build.py $AT/split $AT/$side/bundle --baseline --encoder onnx --ranker --stream 14 --recency --retention 365
done
uv run python partner_cost.py requests $AT --old $OLD --category Video_Games
```

The sum alone, by `go test -bench PartnerSums ./internal/bundle`:

| items | lines | 5 | 10 |
|---:|---:|---:|---:|
| 25,612 | 60 | 0.013 ms | 0.014 ms |
| 25,612 | 500, the most that a gateway reads | 0.036 ms | 0.055 ms |
| 1,000,000 | 60 | 0.012 ms | 0.014 ms |
| 1,000,000 | 500 | 0.077 ms | 0.123 ms |

## The cache

By `partner_cost.py cache`: 3,000 customers of a made-up shop of 24,520 items, each asked for three times some seconds apart, with the default cache in the gateway's process. With each bundle the gateway found the same:

| | found | p50, 0.5.0 | 5 | 10 |
|---|---:|---:|---:|---:|
| without a time, as a page asks | 0 of 3,000 | 1.83 / 1.89 / 1.90 ms | 1.88 / 1.93 / 1.93 ms | 1.88 / 1.95 / 1.95 ms |
| at one time, the first visit | 0 of 3,000 | 1.84 ms | 1.89 ms | 1.89 ms |
| the second and the third at that time | 3,000 of 3,000 | 0.18 / 0.18 ms | 0.17 / 0.17 ms | 0.17 / 0.17 ms |

```bash
PYTHONPATH=. uv run python ../../experiments/big-swap/gen.py $AT --rows 400000 --items 25000
uv run python split.py $AT/orders.csv $AT/split --for-sale $AT/for-sale.csv
for side in old 5 10; do
  case $side in old) tree=$OLD;; 5) tree=../..;; 10) tree=$TEN;; esac
  uv run python $tree/tools/bundle/build.py $AT/split $AT/$side/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
done
uv run python partner_cost.py cache $AT --old $OLD
```

A gateway with a stream state has the request's time in the cache's key, in milliseconds, in every release so far (D059), so a customer who comes back is not found with or without the column.

## A bundle

`partners.npy` has (items + 1) · P · 8 bytes, whatever the orders, and a gateway holds as many for it:

| items | `partners.npy`, 5 | 10 | the whole bundle, 0.5.0 | 5 | 10 |
|---:|---:|---:|---:|---:|---:|
| 25,612 | 1.0 MB | 2.0 MB | 30.7 MB | 32.0 MB | 33.0 MB |
| 97,206 | 3.9 MB | 7.8 MB | 112.7 MB | 117.1 MB | 121.0 MB |
| 1,000,000, worked out | 40 MB | 80 MB | about 1,160 MB, at the bytes an item of the row above | 1,200 MB | 1,240 MB |

## A build

README.md's build of a made-up shop, 2,945,736 lines of 97,206 items in day1 and 2,972,489 of 97,620 in day2, one after another, day1 from 0.5.0 to 10 and day2 from 10 to 0.5.0:

| | day1 | day2 | most memory |
|---|---:|---:|---:|
| 0.5.0 | 270 s | 211 s | 2.62 / 2.56 GiB |
| 5 | 269 s | 258 s | 2.61 / 2.61 GiB |
| 10 | 235 s | 238 s | 2.61 / 2.62 GiB |

Two builds of 0.5.0 lie 59 s apart, further than the versions do, so what the table takes is timed alone. A build makes two, one for the lessons, from nine tenths of the lines, and one to serve. Six runs of the one to serve:

| | 5 | 10 |
|---|---:|---:|
| the made-up shop, day1 | 15.3 to 17.8 s | 15.8 to 19.3 s |
| Ta-Feng, 618,702 lines of 22,542 items, where each customer has many | 7.3 to 8.4 s | 6.9 to 10.8 s |

## A swap

By `experiments/big-swap/run.sh` on the same shop, from day1's bundle to day2's under load, three runs each, from the least to the most:

| | 0.5.0 | 5 | 10 |
|---|---:|---:|---:|
| the swap | 7.8 / 7.9 / 8.1 s | 7.6 / 7.8 / 8.0 s | 7.8 / 7.9 / 8.2 s |
| most memory in it | 3,736 / 3,748 / 3,783 MiB | 3,737 / 3,743 / 3,760 MiB | 3,770 / 3,796 / 3,955 MiB |
| the start | 13.2 / 13.4 / 13.4 s | 12.7 / 13.6 / 14.0 s | 12.8 / 13.5 / 13.8 s |
| recommend p99 in the swap | 4.70 / 4.75 / 5.40 ms | 4.33 / 4.77 / 4.89 ms | 4.31 / 4.81 / 5.67 ms |
| longest wait of an event in it | 4.28 / 4.33 / 4.48 ms | 3.68 / 4.76 / 12.19 ms | 4.98 / 5.11 / 27.99 ms |

No answer was wrong or missing.
