# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

A recommendation serving system in Go: one HTTP API runs each request through retrieval, features, ranking and rerank, with a sharded vector tier, caching, degradation and A/B assignment.

- **Small scale.** The catalog has 25.6k items, and the load and fault runs on cloud VMs put every service on one 4-vCPU machine; sharding only demonstrates the mechanism, and the throughput does not predict the capacity of a multi-machine deployment. In a separate scale test a synthetic 1,000,000-item catalog was served on three rented 8-vCPU machines, each running the gateway and its four replicas without Valkey or Kafka (Scale).
- **550 requests/s with p99 ≤ 50 ms** and at most 1% of responses degraded (one 4-vCPU VM), replaying requests with the cache off; p99 there is 4.6 to 5.1 ms, and at 600 one run is 1.69% degraded.
- **Faults judged by criteria committed before the runs:** a killed or paused replica, hanging searches and 50 ms added on a shard pass at 275 requests/s with the cache off, in a second set of runs; Valkey down fails there, one run recovering in 7 s with 5 allowed, and in a later round it fails before a change to the gateway's Valkey circuit breaker and passes after it (recovery 0, 0 and 1 s).
- **State kept from the event stream raises recall@10 from 0.0200 to 0.0317** on Musical_Instruments, in an offline test registered before the test split was read. With each Video_Games test request followed by its event, in time order, on one 4-vCPU VM, the highest rate meeting the same condition on the recommendations is 50 recommend requests/s with the state kept ranked as events arrive, the default, 150 with the state that counts and sorts at each read, and 250 without.

```mermaid
flowchart LR
    client(["client"])
    gw["gateway<br>retrieval, features, ranking, rerank"]
    ann["annshard replicas<br>vector shards over gRPC"]
    valkey[("Valkey<br>user histories, result cache")]
    kafka[["Kafka events"]]
    ingest["ingest consumer"]
    client -- "HTTP" --> gw
    gw -- "search, failover, hedge" --> ann
    gw --> valkey
    kafka --> ingest --> valkey
    kafka -. "stream state" .-> gw
```

## Run it

Each [release](https://github.com/sHyanorn/recserve/releases) lists the digests of its images, `ghcr.io/shyanorn/recserve-gateway`, `recserve-annshard` and `recserve-ingest`, tagged with its version. The HTTP API is in [docs/openapi.yaml](docs/openapi.yaml). A `ts` counts milliseconds since the Unix epoch: `/v1/events` and `/v1/recommend` refuse with 400 a time before 1e11, in 1973, as a time in seconds is, and `/v1/events` one more than a day after the gateway's clock, as a time in microseconds is.

On Linux, building from source needs Go 1.27.4 with a C compiler, as the gateway links ONNX Runtime's Go binding through cgo, [uv](https://docs.astral.sh/uv/), which installs Python 3.12 or later if there is none and the bundle tools' packages, make, curl, sha256sum and awk. A bundle made with `ENCODER=onnx` or `RANKER=1` also needs ONNX Runtime 1.31 in the gateway, through `-ort-lib` ([docs/RUNNING.md](docs/RUNNING.md#encoder-ranker-swaps-ab-arms-and-tracing)).

```bash
make data DATA=data      # Amazon Reviews 2023 Video_Games, 5-core timestamp split: three files, 13 MB
make bundle DATA=data    # baseline ALS bundle into data/bundle/<version>; ls data/bundle prints the version
make build
bin/gateway -bundle data/bundle/<version> -test-split data/Video_Games.test.csv.gz -preload data/Video_Games.train.csv.gz,data/Video_Games.valid.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","k":10}'    # ten items for a user of the test split
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","item_id":"B09QZZPVCY","ts":1661366739812,"kind":"rating"}]}'    # the user's first test event
bin/loadgen -split data/Video_Games.test.csv.gz -rate 200 -duration 30s
```

This is the smallest bundle, without a ranker. Use it to try the service and to measure its speed. The test file stays out of `-preload` because `loadgen` replays it. For recommendations you show to customers, use the settings of [Your own data](#your-own-data).

In production set:

- `-history-retention 8760h`, or the span you keep, on every gateway and on ingest, one value for all: a request reads its user's latest 500 events within that span before its time, and older events are deleted. A gateway whose value differs from the one ingest records in Valkey refuses to start. Without the flag every event is kept, and memory grows by about 280 bytes per event in a gateway that keeps the stream state and 87 bytes in Valkey.
- `RETENTION=365`, the same span in days, on `make bundle ... STREAM=14` for a bundle with a ranker, so that the ranker learns from the histories and co-occurrence rows such a gateway reads. A gateway refuses, at start and at a swap, a bundle built for another span and one whose ranker has no stream window, trained on whole histories; a bundle built without `RETENTION` is built for none. What it costs a ranker on Video_Games is in [docs/RUNNING.md](docs/RUNNING.md#kafka-and-valkey).
- Valkey's `maxmemory`: one span of events at 87 bytes each, besides the result cache ([docs/RUNNING.md](docs/RUNNING.md#kafka-and-valkey), D081).
- The events topic's `retention.ms`: at least what a restarted gateway reads back, two spans. Ingest creates the topic with the brokers' default, 7 days; the compose broker keeps every record. Without `-history-retention` a gateway reads back the bundle's stream window, or to the last event of its `-preload` files if that is earlier; with preload files the topic must then keep every record since their last event, `retention.ms` -1 unless preload files exported more recently move that event closer, and each restart reads all of those records before the gateway reports ready.
- `-api-token-file` on a gateway that clients outside your own network can reach: without it `/v1/recommend` and `/v1/events` answer anyone ([docs/RUNNING.md](docs/RUNNING.md#a-token-on-the-api), D086).
- An alert on the warning a gateway logs when records of that span, or records it has not read yet, may be deleted: it names the partition and the time from which its state holds every event, which `recserve_stream_complete_from_timestamp_seconds` gives (D062).

[docs/RUNNING.md](docs/RUNNING.md) covers the ONNX encoder and the ranker, bundle swaps, A/B arms, tracing, a token on the API, replicas, Kafka and Valkey, compose and kind. `make e2e` runs the tests on the built binaries under faults, and the `make bench-*` targets rerun the measurements, except `bench-quality`, `bench-bundles` and `bench-read`, which compute quality on a test split: once a category's registered reads are logged, another is refused.

## Your own data

**1. Leave out rows.** Take out the rows without a customer, the repeated rows, and the rows of items you no longer sell. The bundle recommends any item in its files, so one you no longer sell would come back.

**2. Write three files.** Sort the rows by time and cut them at 80% and 90%. Keep rows of the same time in one file.

| File in `data/shop/` | Holds | A row |
|---|---|---|
| `Shop.train.csv.gz` | the oldest 80% | `1042,sku-07,1,1772409600000` |
| `Shop.valid.csv.gz` | the next 10% | `1043,sku-12,1,1794268800000` |
| `Shop.test.csv.gz` | the newest 10% | `1042,sku-31,1,1797292800000` |

Each is gzip-compressed and starts with the line `user_id,parent_asin,rating,timestamp`. `parent_asin` is your item ID, nothing reads `rating`, and `timestamp` counts milliseconds since the Unix epoch. The build stops at the first row without a user, an item or such a time, and names its file and line. At least 20 customers of the newest file must be in the oldest one too.

**3. Build and serve.**

```bash
make bundle DATA=data/shop CATEGORY=Shop ENCODER=onnx RANKER=1 STREAM=14 RECENCY=1 RETENTION=365
make build
bin/gateway -bundle data/shop/bundle/<version> -history-retention 8760h \
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \
  -preload data/shop/Shop.train.csv.gz,data/shop/Shop.valid.csv.gz,data/shop/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'       # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'     # a stranger
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10,"exclude":["sku-12","sku-31"]}'    # without two items out of stock
```

This bundle has a ranker, trained on the middle file, and follows what sold in the last 14 days, also from the events that arrive while it serves. Preload all three files: a customer whose events are only in the newest one is a stranger otherwise.

**4. Check that a returning customer is known.** Their answer has `"coverage":{"shards":2,"answered":2}`. A stranger's has `"coverage":null` and holds what sells now. `degraded` is empty in both, so look at `coverage`. It is `null` too for a customer whose items all first sold after the oldest file, though their events count.

**5. Items out of stock** go into the request's `exclude`, as in the last request. The list applies to that one request, so send the current one with each.

An item that is in none of the files is never recommended. Build again from a fresh export when your catalog changes, and [swap](docs/RUNNING.md#encoder-ranker-swaps-ab-arms-and-tracing) to the new bundle.

## Results

The load and fault rows of M6 to M8 and R3, except the one in kind, were measured on 4-vCPU cloud VMs, with the load generator on one CPU and every service on the other three. Figures from different VMs are not compared. The load and fault runs are in [docs/BENCHMARKS.md](docs/BENCHMARKS.md), and M6 has a [report with charts](bench-results/m6/report.md). Faults were judged by criteria committed before the runs. The quality rows run the pipeline in process, offline, one request per test event of an Amazon Reviews 2023 category; M8's are judged by [a registration](docs/registration/m8-freshness.md) committed before its runs.

| What | Result |
|---|---|
| Headline: the highest rate with p99 ≤ 50 ms and at most 1% of the responses degraded; replay, cache off, with the earlier 3 ms history budget (M6) | 550 requests/s, p99 4.6 to 5.1 ms |
| Faults at 275 requests/s, cache off, outlier detection, three runs each (M7, second set, another VM) | pass: replica killed, replica paused, searches hanging, 50 ms on a shard, with a fault-phase p99 of 6.8 to 20.5 ms; fail: Valkey down, one run recovering in 7 s with 5 allowed; not judged: consumer paused, two valid runs of three |
| Rolling restarts of gateways and replicas and a swap in kind, 100 requests/s, SPEC §5's stage budgets, three runs (M6) | no failed response; at most 0.133% of a phase's responses degraded |
| recall@10 of one bundle trained once, b7ff0634dd7b, on 43,249 Video_Games test events, each degradation forced (M7) | 0.0181 healthy, 0.0098 without co-occurrence, 0.0050 without the ranker; without the encoder, with a shard missing or with HNSW at ef 400, within 0.0004 of healthy |
| recall@10 with state kept from the event stream for retrieval and ranking, against the bundle frozen: Musical_Instruments, its one test read, registered before it (M8) | 0.0317 against 0.0200, +0.0117, 95% interval over users +0.0096 to +0.0137, confirming the registered hypothesis; bundles rebuilt every 7 or 30 days 0.0242 and 0.0231 |
| The same on Video_Games, exploratory (M8) | 0.0375 against 0.0197, +0.0178, 95% interval over users +0.0152 to +0.0202; a bundle rebuilt every 7 days about the same, 0.0381 |
| Headline on the recommendations, Video_Games test events requested then written in time order, cache off (M8) | 150 recommend requests/s with the stream state, 300 without; with it, at 100, 200, 400 and 800 recommend requests/s, the gateway's median CPU per recommendation 1.79 to 1.91 times as high and median resident memory before load 215 to 246 MB higher |
| The stream state kept ranked as events arrive (G14 B), in process on one laptop core | a request then its event 1.779 ms, against 2.780 ms with the state that counts and sorts at each read and 1.800 ms on B1, which keeps no state (no difference shown from live); the gateway under load in R3, below |
| bol.com's bar, 1,000 requests/s with p90 ≤ 50 ms, checked with at most 1% of responses degraded, on a synthetic 1,000,000-item catalog, three rented 8-vCPU machines (two AMD EPYC 9654, one 7713), ten rounds each (R1) | pass on each machine, each verdict its machine's, p90 2.48 to 2.51, 2.74 to 2.85 and 4.68 to 6.45 ms; exact search over the same catalog fails the check on each by its degraded share, 99.60%, 99.43% and 99.98% of responses past the vector budget; headline 2,750, 2,400 and 1,350 requests/s |
| Headline on the recommendations, Video_Games test events requested then written in time order, cache off, one 4-vCPU VM: the stream state kept ranked (live), the state that counts and sorts at each read (scan) and no state (off) (G14 B, run in R3) | live 50, scan 150, off 250 recommend requests/s; live missed the condition at 100 only by a run flagged noisy after three attempts, and at 200 by a run 1.06% degraded; at 100 the median gateway CPU per recommendation 3.687 ms live, 5.475 ms scan and 3.257 ms off, live against scan not judged |
| Freshness under load, from the gateway's hand-off of an event to the producer until the stream state and the user's history in Valkey hold it, in the runs above up to each headline (R3) | pass: every valid, unflagged run up to its group's headline has p99 ≤ 1 s on each path; highest p99 on the stream path 11.369 ms in scan and 2.980 ms in live, on the ingest path 9.095 ms in off and scan and 4.657 ms in live, quantiles as bucket upper bounds; every predicted bound held, and the prediction that live's headline is above scan's did not |
| Valkey unavailable (F3) again, 275 requests/s, cache off, before and after D037's R3 revision, runs interleaved on one 4-vCPU VM (R3) | fail at 78c9064, one run recovering in 15 s with 5 allowed and one with no valid attempt in three; pass at bdce0d3, recovery 0, 0 and 1 s, the breaker opening in no attempt; answers naming `history_unavailable` in the 5 s after the fault's removal 182 and 175 at 78c9064, 26, 27 and 39 at bdce0d3 |

### Scale

The catalog served has 25.6k items (Amazon Reviews 2023 Video_Games, 5-core). Exact search over the 22,976 items that have a vector, at 256 dimensions, takes a median of 1.784 ms on one core ([bench-results/m8/exact-search.txt](bench-results/m8/exact-search.txt)). At this size sharding only demonstrates the mechanism.

At 1,000,000 items (R1, [docs/BENCHMARKS.md](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc)) the catalog is synthetic, set against a 25,612-item one with the same users, event counts and times, each event's item drawn from its own catalog (D072); it was served on three rented 8-vCPU machines, two AMD EPYC 9654 and one 7713, and each figure is its own machine's. The gateway holds a median 1,908 MiB before load on each machine; its largest peak is 3,701, 3,704 and 3,702 MiB on pod-1, pod-2 and pod-3 in the grid and the bol.com check, and 4,738, 4,741 and 4,343 MiB in the swap run, which holds two versions. A replica builds the HNSW graph of its 500,000-item shard with one worker in the swap run in 103 to 127 s, 118 to 129 s and 133 to 175 s on the three machines. At 1,000 requests/s, over ten rounds on each machine, the gateway's CPU per recommendation and p99 are lower with 1,000,000 items than with 25,612 on all three, with median ratios 0.944, 0.935 and 0.976, and 0.556, 0.562 and 0.678. No conclusion is drawn on the replicas' CPU, whose interval on pod-3 holds 1 and overlaps its A/A interval, or on p90, higher on one machine and lower on two. In process, HNSW at ef 400 keeps recall@10 0.99985 against exact search over the same two shards.

## How it works

The gateway runs each request through retrieval, features, ranking and rerank, each stage with its own deadline. Retrieval draws on co-occurrence, popularity and item vectors. The vectors are split into shards and searched exactly or with a hand-written HNSW, in the gateway or on `annshard` replicas over gRPC. A search goes to a shard's next replica when one fails, and to a second one when the first is slow.

User histories reach Valkey from Kafka through an ingest consumer. The result cache is in Valkey too, shared by every gateway, behind a circuit breaker. A model bundle's version is the digest of its files. A swap is two-phase: the new version is prepared and verified in the background, then activated atomically; across replicas, one per shard is enough to go on, and the shard's other replicas get 5 s to follow. Every response reports its degradation reasons and shard coverage.

It runs as processes, in compose with Prometheus, Grafana and Jaeger, and in kind with only the gateways and the replicas. [docs/FEATURES.md](docs/FEATURES.md) lists every component with its decision; the design is in [docs/SPEC.md](docs/SPEC.md) and [docs/DECISIONS.md](docs/DECISIONS.md).

## Limits

- The ranker's effect on users is for an A/B experiment to show. Offline, before MMR, its recall@10 is 0.091 against 0.026 for retrieval order on 680 held-out users (D027).
- M7's quality figures come from bundles trained once and not updated over the test period, July 2022 to September 2023. The target item of 60% of the Video_Games test events, and of 33% of Musical_Instruments', has no train event; on those events every row of M8's first Video_Games test read has recall@10 0.0000 ([its file](bench-results/m8/Video_Games/read-1.md)).
- M8's quality figures come from the pipeline in process. Its serving figures, three runs per rate on one boot, are not compared with M6's or M7's; at 100 recommend requests/s the replicas' CPU per call was higher with the state in every run, on both shards, a measurement anomaly of unknown cause.
- R1's catalogs are synthetic, with Video_Games' interaction volume, and its histories live in the gateway's process. Its machines are rented pods that share their hosts with other tenants; each figure is its machine's, and only ratios measured within one machine are concluded on.
- G14 B's ranked stream state ran in compose on one boot of one 4-vCPU cloud VM (R3). Live's headline there, 50 recommend requests/s, rests on one run flagged noisy at 100, and live against scan was not judged at any of the four rates.
- A gateway whose first bundle names a stream window keeps every event in its process, or with `-history-retention` R those of the last 2R. At start it reads the events topic back one window, or to its `-preload` files' last event if that is earlier, or with the retention 2R. So after a restart its state misses only the events past Kafka's retention, which a warning names; without preload files or a retention, those before the window; and without Kafka, the events other gateways receive (D062).
- An item first seen after the bundle's data and the preload files, and before the events a restarted state holds, gets an `item_age` from a later event. A gateway with Kafka names this in a warning. A gateway without Kafka, as in kind, loses the events it took at each restart or rollout, and an item first seen in them gets an `item_age` from a later event with no warning (D081).
- M8's confirmatory result is one test read of one category. Video_Games' test split had been used in M7 and for 18 exploratory configurations, so its figures are exploratory (D061).
- Without `-history-retention` user histories keep every event, with no expiry. When they fill Valkey's memory, `/v1/events` answers 503 without Kafka; with Kafka it answers 202 and the ingest consumer retries the events until Valkey has room (D033, D035). With it, a full Valkey evicts the result cache's entries first and then the histories nearest their expiry, those written least recently, and compose's Prometheus alerts on the first eviction (D083); it picks among samples of keys, 10 in compose, where the default 5 let a few histories go while cache entries remained, so set 10 on your own Valkey too (D033, D081).
- A request reads its user's latest 500 events, so the seen filter misses an item a user saw only before those (D023, D081).
- Valkey persists with snapshots only. After an unclean stop, the events applied since the last snapshot are missing from the histories until ingest is reset to replay them from Kafka, which keeps them 7 days by default ([docs/RUNNING.md](docs/RUNNING.md#replaying-the-histories-after-valkey-loses-writes), D080).
- The circuit breaker on Valkey never opens below 100 calls a second; there, while Valkey keeps its connections open without answering, every request waits out its 5 ms history budget (D037).
- With Kafka, a request may not see an event sent just before it.
- The gateway and the replicas talk without TLS or authentication (D040). The admin API, on 127.0.0.1:8081, has no authentication either. kind's NetworkPolicy is enforced only on a kernel with nftables' queue expression (D047).
- The kind manifests deploy only the gateways and the replicas, with stage budgets of 100 ms. A production deployment also needs Valkey, Kafka and ingest (D047).
- When both replicas of a shard are slow, at most one replica is left out, under the conditions in D041. Beyond the hedge budget a search waits for its first replica, and if that replica does not answer by the shard deadline the shard is left out and responses report `shards_partial` (D041).
- A replica holds the version each gateway serves and at most one other. A gateway cut off from a replica for more than 30 s can find the version it serves dropped there, if another gateway has the replica build a new one meanwhile. While no replica of a shard holds that version, responses report `shards_partial`, or `vector_error` when that holds for every shard (D042, D043, D044, D048, D063).
- Exposure lines can be dropped or lost (D049). The cost of tracing is not measured, and Valkey and Kafka calls have no spans of their own (D051).

[docs/RUNNING.md](docs/RUNNING.md#limits-in-detail) gives each limit in full, with its measurements.

## License

MIT. Datasets are downloaded by script under their own terms and are not redistributed.
