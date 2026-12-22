# Changelog

All notable changes to this project are listed here, in the form of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The quick start in README.md asks the gateway for a test user's recommendations and writes an event with curl. CI runs its commands as README.md gives them, on small splits written in place of the download, and requires 200 with items and 202.
- README.md takes a shop from its own events to recommendations: the rows to leave out, the three files, a bundle with a ranker and a stream window, all three files in `-preload`, a request, an event, and `coverage` in the answer to see that a returning customer is known. Its one sentence led to the benchmark's setting, which left the newest events out of the histories. CI runs the section's commands on small files (`scripts/readme-check.sh`).
- `-history-retention` on the gateway and on ingest: a request reads only its user's events within that span before its time, Valkey trims and expires each history as it is written, and the gateway's stream state drops what no read can take, so its memory grows only by about 41 bytes for each distinct item ID it has ever received, including IDs no bundle knows, whose first event time it keeps. It is 0 by default, which keeps every event (D081).
- Ingest records its `-history-retention` in Valkey at start, and a gateway with Kafka whose value differs refuses to start and names both, where the reads and the trims took different spans with no error (D082).
- An alert, `ValkeyEvictingKeys`, on any key Valkey evicts, with redis_exporter in compose to give Prometheus Valkey's statistics: with `-history-retention`, a full Valkey evicts whole histories once the result cache's entries are gone, which nothing reported (D083).
- tools/bundle/README.md gives the format of the three split files a bundle is built from, for events other than Amazon Reviews 2023, and `build.py --dataset NAME` names them in the manifest, which holds the category by default where it held an Amazon Reviews 2023 name. The build exits naming the cause when the test users or the items are too few for the golden cases, where it failed in numpy or wrote a bundle the gateway refused (D084).
- `make bench-retention` trains the ranker of a bundle with a stream window without and with `RETENTION`, 365 days by default, and scores both on a seeded fifth of the valid split's users with train events, held out of both; on Video_Games, one category and one seed, the 2,847 held out have a recall@10 of 0.0649 with the retention against 0.0655 without, a difference of -0.0006 with a 95% interval over users of -0.0045 to +0.0033, so no measurable recall@10 cost (D081).
- A gateway that keeps the stream state warns when Kafka may have deleted records of the span it reads back at start, or records it has not read yet, naming the partition and the time from which its state holds every event, and gives that time as `recserve_stream_complete_from_timestamp_seconds`. The state lacked those events with no message (D062).
- `-api-token-file` on the gateway: `/v1/recommend` and `/v1/events` then need `Authorization: Bearer <token>` and answer 401 without it, before reading the body and before the admission limits count the request, while the probes, `/metrics` and the admin API answer as before. `loadgen -api-token-file` sends the token. Without the flag, the default, anyone who reaches the port can still write events and read recommendations (D086).
- Two alerts: `AnswersDegraded`, when for 10 minutes more than 1% of the recommendations report one reason, and `IngestNotApplying`, when the gateways accept events and ingest applies none, which no answer and no gateway metric showed (D089).
- Two signals for a bundle that does not fit the shop's data, which the gateway serves with nothing in `degraded`: the answer to a swap has `items`, `previous_items` and `missing_items`, the items of the previous bundle that the new one does not hold, and the gateway's metrics `recserve_history_items_total`, by whether the bundle knows a request's history items, and `recserve_bundle_info`, whose label is the version served (D090).

### Changed

- README.md is 1,400 words, where it was 3,150: what recserve is and when to take Gorse instead, how to run it, your own data, the production settings as a list, six results, the limits. The details of the production settings are in docs/RUNNING.md, and the exact-search time and the swap run's memory in docs/BENCHMARKS.md, which hold every result and limit the README gave.
- `make data` downloads a category's three split files, 13 MB for Video_Games, and its item metadata, 103 MB more, only with `META=1`, as only tools/bundle/content.py reads it. The README names what building from source on Linux needs: Go 1.27.4 with a C compiler, uv, make, curl, sha256sum and awk, and ONNX Runtime 1.31 for a bundle with an encoder or a ranker (D061, amended).
- A request reads its user's latest 500 stored events, where it read all of them, and the compose Valkey evicts by `volatile-ttl` with 10 samples in place of `volatile-lru` (D081).

### Fixed

- docs/openapi.yaml said that a swap refuses a bundle with other item IDs, which the gateway takes. It now says what becomes of the histories, and when a swap is refused. docs/RUNNING.md says that a restarted gateway serves the bundle of its start command, and what to change there after a swap and after a rollback (D031, D032).
- `build.py` refuses a split file with other columns than `user_id,parent_asin,rating,timestamp`, a row without a user or an item, and a time that is not an integer, naming the file, the line, what was found and what is expected. It merged the rows without a user into one customer with no message, and answered the others with a Python traceback (D088).
- `/v1/recommend` and `/v1/events` answer 400 to a `ts` before 1e11, in 1973 as milliseconds, naming the unit, as a split file's time is refused. A request in seconds was answered with the popular items and nothing in `degraded`, and an event in seconds was stored in January 1970, outside every stream window (D071, D078, D085).
- `build.py` and the gateway's `-preload` and `-test-split` refuse a split file time before 1e11, in 1973 as milliseconds, naming the file, the line and the unit. A file in seconds, as many datasets keep them, built a bundle that `verify.py` passed and the gateway served with no message, its 14-day stream window spanning 14,000 days (D085).
- A gateway that keeps the stream state takes a record of the events topic that repeats a `-preload` row under another kind once while it runs, as after a restart, where it took the row a second time (D062).
- A gateway that keeps the stream state reads the events topic at start from the bundle's window before then, or twice `-history-retention`, up to the topic's end, before it reports ready, and takes an event also in its `-preload` files once. It read only the events produced after its start, so after a restart its window counts lacked those its `-preload` files did not hold, with no error. Without `-history-retention` it reads from the last event of its `-preload` files when that is before the window, so its co-occurrence rows and item ages come back too, where they lacked the events before the window that its `-preload` files did not hold; the topic must then keep every record since that event, and the compose broker now keeps every record. Without `-preload` files they still lack the events before the window (D062).
- With `-history-retention` R, a gateway counted `item_age` from an item's first event in the last R, so a served age stopped at R while `build.py` counts from the item's first event in all its data, with nothing in `degraded`. The stream state keeps each item's first event time whatever its age, and `build.py` writes `first_ts.npy`, each item's first event in the bundle's data, which the gateway takes when it is earlier, so a restarted gateway serves the trainer's ages too. A bundle without the file still loads. An item first seen after the bundle's data and the `-preload` files, and before the events a restarted gateway reads back, gets its age from a later event, which a gateway with Kafka names in a warning; a gateway without Kafka, as in kind, loses the events it took at each restart or rollout, and an item first seen in them gets its age from a later event with no warning (D060, D081).
- With `-history-retention` R, a ranker with a stream window was served histories and co-occurrence rows of the span of R, while `build.py` had trained it and computed its golden cases on every event. `build.py --retention DAYS`, `make bundle ... RETENTION=DAYS`, computes them as a gateway with that span reads them and records it in the manifest, and a gateway refuses, at start and at a swap, a bundle with a stream window built for another span, naming both and the flag. A bundle built before is built for none (D081).
- A gateway serving a bundle with a stream window answers a request whose window holds no event before its time, as a new user's just after a start whose `-preload` files end before the window, from the bundle's popular list with `stream_window_empty` in `degraded`, where it gave no items and nothing in `degraded` (D059).
- A gateway with `-history-retention` refuses, at start and at a swap, a bundle whose ranker has no stream window, naming the bundle and the flag. `build.py` trains such a ranker on whole histories, which the retention shortened with nothing in `degraded` (D081).

## [0.1.0] - 2026-12-19

The first release: the gateway, the annshard replica and the ingest consumer, as images and as source.

### Added

- The gateway: one HTTP API that runs each request through retrieval (co-occurrence, popularity and item vectors), features, an ONNX ranker and MMR rerank, each stage within its own deadline. A stage that runs out of time or fails is skipped or falls back, and the response says which in `degraded` (SPEC §5, D029).
- The HTTP API, described in [docs/openapi.yaml](docs/openapi.yaml): `POST /v1/recommend`, `POST /v1/events`, `GET /livez`, `GET /readyz`, and the operator's `POST /v1/admin/swap` on its own listener; `GET /metrics` for Prometheus.
- `/v1/events` answers 400 to an event whose `ts` is more than a day after the gateway's clock, as a time in microseconds is, and names the field, its value and the unit (D078).
- The annshard replica: item vectors split into shards, searched exactly or with a hand-written HNSW over gRPC, with failover to a shard's next replica, a hedge to a second one when the first is slow, and outlier detection (D041).
- The ingest consumer: user events from Kafka into Valkey, delivered at least once and applied idempotently, so a redelivered event changes nothing (D019, D020, D034).
- Two-phase bundle swaps in the gateway and across its replicas, the active bundle serving until the new one is verified (D031, D042).
- A result cache in Valkey shared by every gateway, behind a circuit breaker (D036, D037); admission limits that answer 503 at once (D050); A/B arms with an exposure log (D049); tracing (D051).
- State kept from the event stream for retrieval and ranking, ranked as events arrive (D062, D070).
- The stream state repairs the pairs of a user's later events when an event of theirs arrives late, so it equals a state built from the same events (D079).
- Images of the three services on distroless, running as a non-root user: `ghcr.io/shyanorn/recserve-gateway`, `recserve-annshard` and `recserve-ingest`. deploy/compose.yaml runs them on Kafka and Valkey with Prometheus, Grafana and Jaeger; deploy/kind runs the gateways and the replicas.
- docs/RUNNING.md gives the steps to replay the user histories from Kafka after Valkey stops uncleanly and loses the events applied since its last snapshot, and an end-to-end test kills Valkey and runs them (D080).

### Measured

- 550 requests/s with p99 ≤ 50 ms and at most 1% of the responses degraded, p99 4.59 to 5.07 ms, replaying Video_Games test requests with the cache off, every service on one 4-vCPU VM (M6; [bench-results/m6/report.md](bench-results/m6/report.md)).
- A replica killed, a replica paused, searches hanging and 50 ms added on a shard each pass at 275 requests/s, three runs each, by criteria committed before the runs (M7, second set; [docs/BENCHMARKS.md](docs/BENCHMARKS.md#m7-second-set-2026-11-12)). Valkey down fails there and passes after D037's R3 revision, recovering in 0, 0 and 1 s (R3; [docs/BENCHMARKS.md](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18), `bench-results/r3/f3`).
- Rolling restarts of the gateways and the replicas and a swap in kind at 100 requests/s: no failed response, at most 0.133% of a phase's responses degraded (M6; [bench-results/m6/kind/kind.md](bench-results/m6/kind/kind.md)).
- recall@10 on 43,249 Video_Games test events with each degradation forced: 0.0181 healthy, 0.0098 without co-occurrence, 0.0050 without the ranker (M7; [bench-results/m7/quality.md](bench-results/m7/quality.md)).
- State kept from the event stream raises recall@10 on Musical_Instruments from 0.0200 to 0.0317, +0.0117 with a 95% interval over users of +0.0096 to +0.0137, in a test registered before the test split was read (M8; [bench-results/m8/Musical_Instruments/read-1.md](bench-results/m8/Musical_Instruments/read-1.md), [docs/registration/m8-freshness.md](docs/registration/m8-freshness.md)).
- A synthetic 1,000,000-item catalog meets 1,000 requests/s with p90 ≤ 50 ms on each of three rented 8-vCPU machines, p90 2.48 to 2.51, 2.74 to 2.85 and 4.68 to 6.45 ms; headlines 2,750, 2,400 and 1,350 requests/s (R1; [docs/BENCHMARKS.md](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc), [bench-results/r1/pods.md](bench-results/r1/pods.md)).
- With each test event requested then written, in time order, on one 4-vCPU VM: 50 recommend requests/s with the ranked stream state, 150 with the state that counts and sorts at each read, 250 without; an accepted event reaches the stream state and Valkey with p99 at most 11.369 ms up to each headline (R3; [docs/BENCHMARKS.md](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18), `bench-results/g14b/serving/grid/table.md`).

### Known limits

- The real catalogs are small, 25.6k items in Video_Games and 24.6k in Musical_Instruments, and the load runs put every service on one machine; the 1,000,000-item catalog is synthetic, with its histories in the gateway's process.
- The ranker's effect on users is for an A/B experiment to show.
- User histories keep every event, with no cap and no expiry; once they fill Valkey's memory, `/v1/events` answers 503 without Kafka (D023, D033).
- Valkey persists with snapshots only. After an unclean stop, the events applied since the last snapshot are missing from the histories until ingest is reset to replay them from Kafka, which keeps them 7 days by default (D080).
- The gateway and the replicas talk without TLS or authentication (D040), and the admin API has no authentication.
- The kind manifests deploy only the gateways and the replicas; a production deployment also needs Valkey, Kafka and ingest (D047).
- Each limit in full, with its measurements: [docs/RUNNING.md](docs/RUNNING.md#limits-in-detail).

[0.1.0]: https://github.com/sHyanorn/recserve/releases/tag/v0.1.0
