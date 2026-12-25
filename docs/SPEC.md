# recserve Specification

## 1. Summary

An online recommendation and search serving system written in Go. A request goes through multi-source retrieval, point-in-time feature lookup, filtering and model ranking, under a latency budget, with degradation, caching, A/B assignment, index hot swaps and a sharded vector tier. Serving engineering is the focus: latency, throughput, availability, distribution and observability. The models are simple or come from the sister project seqrec-lab.

## 2. Scope

### Required

- Retrieval from several sources in parallel: vector nearest neighbors (HNSW or exact), item co-occurrence, popularity fallback
- The items that go with one item, for an item page, from the same sources (D100)
- Features known at request time only: a user's recent events before the request timestamp, item features
- Seen-item filtering and deduplication; ranking with an ONNX model
- Per-stage deadlines with degradation: a retrieval source that times out is skipped, a ranker that times out falls back to retrieval order, a missing shard yields partial results; every response reports what was degraded and the shard coverage
- Result cache keyed by user, request, bundle version, experiment arm and the user's history before the request
- Rate limiting and overload protection (bounded concurrency, fail fast with 503)
- A/B assignment by deterministic hash of the user ID, configurable traffic split, the arm and what ordered the items in every response, and an exposure log
- Prometheus metrics and OpenTelemetry tracing across the gateway and the replicas, on when the standard `OTEL_EXPORTER_OTLP_ENDPOINT` is set (D051)
- Index and model hot swap: a new version loads and verifies in the background, then all shards switch atomically; no request mixes versions
- Sharded vector tier: shards with replicas, scatter-gather with per-shard deadlines, hedged requests, replica failover
- Event ingestion through a Kafka-protocol topic: `POST /v1/events` produces to it, keyed by user; an ingest consumer applies events to the user histories at least once, idempotently, and resumes from its committed offsets after a restart
- User histories and the result cache in Valkey, shared by all gateway instances; stampede protection with singleflight; degradation when Valkey is unavailable
- Fault injection under load: a dead shard replica, shard latency, Valkey unavailable, a stalled consumer
- Deployment on a local kind cluster with readiness and liveness probes, resource limits and an HPA, and a check that a rolling update and a model swap under load produce no errors
- Reproducible open-loop load generator and a benchmark report
- docker compose that starts the whole system with one command; Kubernetes manifests for kind

### Optional

- BM25 keyword retrieval fused with vector retrieval (hybrid search)
- A small fresh-item tier searched exactly beside the HNSW index

### Out of scope

- Consensus, automatic resharding, dynamic membership: the cluster layout is a static file
- Model training beyond simple baselines; seqrec-lab trains the sequence models
- A public online demo (D011)

## 3. Scale, stated plainly

The catalog served is Amazon Reviews 2023 Video_Games, 5-core: 25.6k items, 137.2k before filtering. Exact search over its 22,976 items that have a vector, at 256 dimensions, takes a median of 1.784 ms on one core, measured by `make bench-exact` into `bench-results/m8/exact-search.txt`. Items whose vector is zero are left out of the shards (D028). At this size neither ANN nor sharding is needed; the service shards it anyway to exercise the mechanism. ANN and shard performance is measured separately on 1M-scale vectors: glove-100-angular and synthetic vectors (D008), and the report says which figures come from which.

All load tests run on one 4-vCPU VM. Kafka, Valkey, the shards and their replicas, the gateway, the ingest consumer and the load generator share its CPUs and memory, so the figures show behavior under load and relative effects (a fault, a cache, a degradation); they do not predict the capacity of a real multi-machine deployment. Headline figures come from docker compose; the kind cluster is used to check deployment behavior, not for throughput, since its own control plane runs on the same CPUs.

## 4. Architecture

```
                    client (HTTP/JSON)
                          │
        ┌─────────────────▼──────────────────────────────┐
        │ gateway (stateless, N instances)                │
        │  rate limit → A/B arm → features: user history ◄┼── Valkey: user histories,
        │  before request ts → cache keyed by it ◄────────┼── result cache
        │  POST /v1/events ───────────────────────────────┼─► Kafka topic `events`
        │                                                 │   (keyed by user) ──► ingest
        │                                                 │   consumer ──► Valkey
        │  user encoder (ONNX)                            │
        │  retrieval fan-out ──────────┐                  │
        │    co-occurrence, popularity │ (in memory)      │
        │  merge, dedup → filter → rank (ONNX)            │
        └──────────────────────────────┼─────────────────┘
                                       │ gRPC scatter-gather,
                                       │ per-shard deadline, hedging
             ┌─────────────────────────┼───────────────────┐
     ┌───────▼───────┐          ┌──────▼────────┐
     │ annshard 0    │          │ annshard 1    │   each shard: R replicas
     │ replica a, b  │          │ replica a, b  │   exact search or HNSW
     └───────────────┘          └───────────────┘   indexes of the versions served and at most one other
```

- **gateway** holds item features, the co-occurrence table, the popularity list and the models in memory, loaded from versioned bundles; per-user state lives in Valkey, so gateway instances are interchangeable.
- **ingest** is a Kafka consumer group that applies events to the user histories in Valkey (§7, properties 8 and 9).
- **Valkey** holds each user's events as a sorted set (member: event ID and raw item ID, score: event time; D033), none of them trimmed or expired, and the result cache. Item features stay in the gateway: they are part of the bundle, immutable per version, and a request reads about 500 of them (D020).
- **annshard** is one replica of a shard of the item vectors. Items are assigned to shards by hash of their internal ID. A replica has no shard settings of its own: every request names its index (the bundle version, the shard and the number of shards, the mode and the HNSW build parameters), and the replica answers from that index or refuses (D040). The gateway lists the replicas in `-shard-addrs`; without the flag it holds the shards itself, behind the same interface, and its responses are the same.
- **Versions.** A bundle version names the vectors, the ID map and the models together. A swap is two-phase. Prepare: the gateway loads the bundle and checks its checksums, golden cases and cutoff in the background, then has the shards built, in the process or by a `Prepare` to every replica; each shard needs one replica that holds the version, or the swap is rejected and the active version stays, and a shard's other replicas get 5 s once one holds it: one still preparing then is counted lost and catches up (D063). Activate: one atomic store in the gateway; each request runs on one version and names it in every shard search, so no response mixes versions whatever the replicas hold, and the previous bundle is closed once no request holds it. A replica that missed the prepare, or restarted empty, is sent the version served as soon as the gateway's connection to it is up, again whenever that version changes and every 10 s, and when a search finds it lacking, while the shard's other replica answers; it is ready, by `grpc.health.v1`, while it holds every version the gateways serve (D044, D063). A replica keeps the indexes of the versions the gateways say they serve, each gateway by its own claim, which lapses after 30 s without a refresh, and of one more, the one named last; it drops the others (D042, D063). The new bundle may hold other items: histories are stored by raw item ID, and each request maps its history with the bundle it runs on (D032).
- Noted 2026-11-12: the version a replica does not drop is the one the last `Prepare` to reach it named served, from whichever gateway (D043). A `Prepare` the gateway gave up at `-prepare-timeout` and that a stalled replica runs after a later one can name an older version, and that replica can then drop the version the gateway serves while the shard's other replica answers (D042, Limits; D057)
- Amended 2026-11-22: each gateway has its own claim on a replica, ordered by a sequence number that the gateway gives its `Prepare`s, so a `Prepare` run late no longer makes an older version the one served, and a replica keeps the version of every gateway that serves one (D063)

## 5. Request path and latency budget

| Stage | p99 budget | On timeout or error |
|---|---|---|
| Rate limit, A/B | 1 ms | over `-max-rate` or `-max-inflight`: 503 with `Retry-After: 1`, at once |
| Feature lookup (Valkey), then cache lookup | 5 ms | history from the request's `recent` only: `history_unavailable` |
| List of the items out of stock, in memory | — | the last one read, once Valkey has not answered for 5 s or since the start: `stock_unavailable` (D112) |
| User encoder | 30 ms, of which ALS's takes 0.01 ms (D122) | vector retrieval skipped: `encoder_timeout`, `encoder_error` |
| Retrieval (parallel; shard deadline 15 ms, replicas included) | 15 ms | shards that did not answer skipped: `vector_timeout` (every shard timed out), `vector_error` (none answered, one failed) or `shards_partial` (some answered); source skipped: `cooc_timeout`, `cooc_error`, `popular_timeout`, `popular_error`; a stream window that holds no event before the request's time: the bundle's popular list, `stream_window_empty`; a stream state that lacks the events topic, since no broker has answered since the start: what it holds, `stream_incomplete` (D103) |
| Ranking (at most 512 candidates) | 15 ms | retrieval order kept: `ranker_timeout`, `ranker_error` |
| Re-ranking and filters | 2 ms | — |
| Other overhead | 7 ms | — |
| **Server-side end to end** | **50 ms** | |

A budget is the most that a stage may take, and with a sequence model's encoder the budgets add up to 75 ms. The service target is a server-side p99 of 50 ms; the headline figure is the highest request rate that meets it with at most 1% of the responses degraded (D005, D054). Filters are never skipped: a degraded response is still filtered.

The cache is looked up after the history, since its key includes the history (D030); a response is cached only if it was not degraded, so a request whose history cannot be read neither reads nor writes it. With `-valkey-addr` the cache is on Valkey and shared by the gateways; the cache read shares the history budget with the history read, the cache write gets it once more, and a cache that cannot be read or written within it costs the request nothing but the cache: it is answered in full as a miss, and is not degraded (D036). The gateway's calls to Valkey go through a circuit breaker: once at least 100 calls have ended in its current window of 1 s and at least half of them failed, it answers from `recent` without asking Valkey, and tries Valkey again after a second (D037). Connections to Valkey are opened in the background: a request that finds none waits for one within its history budget, or, once an attempt to open one has failed, not at all, and falls back the same way without counting as a failure. Requests that miss on the same key at the same time compute the response once and share it.

Each stage runs under its own deadline, set by the gateway flags `-budget-history`, `-budget-encoder`, `-budget-retrieval`, `-budget-shard` and `-budget-ranker` (0 for none); a shard search ends at the earlier of its own deadline and the retrieval deadline. A stage that runs out of time or fails is skipped or falls back as the table says, and the response lists the reasons in `degraded`, in the table's order, each once; `recserve_degraded_total{reason}` counts them, and an error other than a timeout is logged. The stages check their deadline themselves (exact search every 1,024 rows, ONNX Runtime between nodes), and the gateway waits for each to return, so a stage ends shortly after its deadline (D029). A request that its client cancels fails with status 499, and one past a deadline its caller set fails with 504; neither is a degradation. `/v1/similar` runs its vector and best-seller stages under the same deadlines and reports the reasons of those two alone; its cache read has the history budget. A request that the admission limits turn away is answered 503 at once, before the pipeline: the rate is checked before the body is read, the in-flight limit once it is read. Nothing waits for a slot, and `/readyz` does not change (D050).

With the shards on replicas, a shard search is one call to one replica, within the shard deadline, which the call carries to the replica. Among a shard's replicas with a ready connection the gateway takes a different one each time. If the call fails, the search goes to the next replica at once, each at most once. If the first replica has not answered after `-hedge-delay` (2.5 ms), the search also asks a second one, takes the first answer and cancels the other call; a shard's hedges are limited to 10 in reserve plus one for every ten searches, so slow replicas are not sent twice the load. A shard is skipped only when no replica answers in time: as a timeout if its calls ended at the deadline, as an error if a replica failed. A replica whose calls end at the shard deadline five times in a row leaves the selection, and no hedge asks it, while another replica of its shard is ready and in the selection, has answered since the first of those five calls ended, and has had no call end at the deadline since its last answer; once a second one search asks it first, and an answer brings it back. A replica from which nothing was read for 10 s is pinged, and its connection closed after 3 s without an answer (D041).

## 6. API

| Method | Path | Description |
|---|---|---|
| POST | `/v1/recommend` | `{"user_id", "k", "own"?, "ts"?, "exclude"?, "recent"?}` → items, scores, arm, ranking, versions, degraded reasons (§5), coverage |
| POST | `/v1/similar` | `{"item_id", "k", "ts"?, "exclude"?}` → the items that go with one item, each with its score and source, version, degraded reasons, coverage; 404 for an item the bundle does not hold (D100) |
| POST | `/v1/events` | Append user events, `{"events": [...]}`, each with `user_id`, `item_id`, `ts`, `kind`; 202 once the broker has acknowledged them, or, without `-kafka-brokers`, once they are stored; 503 if that fails or takes longer than `-events-timeout` |
| POST | `/v1/admin/swap` | `{"bundle": dir}`: prepare and activate the bundle in a directory → version, previous version, the items of both and how many of the previous one's the new one lacks (D090), the date at which the new one's data ends (D104), prepare and drain times; 409 while another swap runs or if the version is active, 422 if the bundle fails to load or verify. A `warning` in the answer says that the bundle's data ends before that of the one it replaces (D104), or that the gateway holds fewer events of the last week of the bundle's export than the bundle was built from (D095). Served on its own listener (`-admin-addr`, 127.0.0.1:8081 by default), without authentication |
| POST | `/v1/admin/preload` | `{"files": [...]}`: add the events of split files to the histories, as `-preload` does at start → their number; 422 if a file cannot be read or Valkey refuses its events (D095). On the same listener |
| POST | `/v1/admin/out-of-stock` | `{"items": [...]}` replaces the list of the items that no answer holds, `{"add"?, "remove"?}` changes it → its length, the one before, and how many items of the request the bundle does not hold, the first 10 named; 400 beyond 100,000 items, 503 if Valkey does not take it (D112). On the same listener |
| GET | `/debug/pprof/*` | Go runtime profiles, on the admin listener only, without authentication (D052) |
| GET | `/livez`, `/readyz`, `/metrics` | Liveness (the process serves), readiness (a bundle is active and the instance is not stopping: 503 from SIGTERM on, D045), Prometheus metrics |

[docs/openapi.yaml](openapi.yaml) describes every route above but `/metrics` and `/debug/pprof/*`, with each status and body, and a test checks the handlers against it (D076).

`recent` is the client's own list of the user's latest item IDs, oldest first, at most 500; it is used only when the stored history cannot be read, and IDs the bundle does not know are ignored. `coverage` is `{"shards", "answered"}`: the shards searched for vector retrieval and those that answered in time; it is null when vector retrieval did not run (no user vector, or the encoder failed). An event's ID is a hash of its user, item and time, so an event sent twice, or sent and held by a `-preload` file, is one event, whatever its `kind`, which the histories do not hold (D094); its `ts` counts milliseconds since the Unix epoch, and one before 1e11, in 1973, as a time in seconds is, or more than a day after the gateway's clock is refused with 400 (D078). `/v1/events` answers `{"accepted": n}`, and every event is stored under its raw item ID, also for an item the active bundle does not know: a request ignores the history items its bundle does not know, and a later bundle may know them. Through Kafka the 202 does not promise that the next request sees the event: ingest applies it later (D034). After a 503 some of the events may have been accepted, and sending them again is safe. Readiness does not depend on Valkey or Kafka, nor does a start (D097, D103): their failure is handled by degradation, and failing readiness on it would take every instance out of service at once.

`own`, 0 to `k` and 0 by default, is how many of the `k` places go to items of the user's own history H (§8): those with the most events in H, the latest first among equals, without the excluded ones. They come first in the answer, each with `"own": true` and its number of events as `score`; the pipeline's items fill the rest, with the places that H cannot fill, and are the first of the answer the same request gets without `own`. With 0 the answer is the one without the field. The events of every kind count, since a stored history does not hold the kind (D092).

`own` `"auto"` lets the bundle decide how many (D190, D191). Each item of H without the excluded ones scores w · x + b with the weights of `own.npy` (§8), x being the ranker's features of the item, ln(1 + its events in H) and, in a bundle with `again.npy`, the item's value there, which says how many of its customers bought it again (D214). That score is on the scale of the ranker's, so the `k` items of the highest scores, own and new together, are the likeliest to be bought, and as many own items as are among them take the first places, by score, ties to the lower internal ID; of an own item and a new one with equal scores the new one stands. The others are, as with a number, the first of the answer without `own`. Every score is then on one scale, so sorting an answer by `score` makes one list of both kinds. When the ranker did not order the answer (an arm in mode `retrieval`, no ranker, a timeout or an error, which `degraded` names) there is no common scale, and `k`/2 places, rounded down, go to own items as a number gives them. A bundle with a ranker but without `own.npy` comes from an export in which nobody bought an item again, and gives no own item in either case. An arm's third number bounds the own items of `"auto"` too.

A user whose history H is empty, of whom the bundle knows no item, gets the best sellers in plain order: those on which the most users have events in the stream window before the request, each user once for an item however many their events (D107), or the first of `popular.npy` without a window, best first, without the excluded ones. When the window holds no more items than those, `popular.npy` follows (D105). The ranker runs in no arm, and `ranking` is `retrieval` (D101).

`/v1/similar` fills its `k` places from three sources in turn, each item once, without the asked item and the excluded ones, and marks each item with its `source`. `cooc`: the item's row of `cooc_ids.npy`, in the row's order, the item at position r, counted from 0, scored 1 / (r + 1). `vector`: of the 200 items with the highest inner product with the item's vector, those with the highest cosine, which is the score, ties to the lower internal ID; an item whose vector is zero has none. `popular`: the best sellers that a user without a history gets, as many as there are places left, scored as the row is. A source is read only if those before it leave places empty, so `coverage` is null when the row fills the answer. The answer depends on no user and is in no arm and no exposure; the client names in `exclude` what the customer already has. It is cached by item, `k`, `exclude` and bundle version, unless the row alone fills it, which takes less than a lookup, or it holds places for best sellers of a stream window, which move with the time. Both endpoints share the token and the admission limits (D100).

`ts` defaults to the server clock, and the history then holds the user's stored events after it too, which only a slow clock or a wrong time leaves there (D183); benchmarks and evaluation pass the event time from the dataset so the same request always sees the same history. A `ts`, when given, must be at least 1e11 ms, in 1973, the earliest event time; a request with a lower one, as a time in seconds is, gets 400 (D071). There is no upper bound (D033 point 3).

With `-experiment NAME -arms control=retrieval:50,treatment=ranker:50` each user is in one arm: bucket = the first 8 bytes of SHA-256(NAME + "." + user_id) as a big-endian unsigned integer, mod 10,000, and the arms take consecutive buckets in the order listed, 100 per percent of weight. An arm in mode `ranker` orders the candidates with the bundle's ranker, one in mode `retrieval` by retrieval score without running it. An arm given a third number, as `control=ranker:50:0`, gives its requests at most that many places for own items, whatever their `own` asks (D092). Without an experiment every request is in the arm `default`, mode `ranker` (D049). `arm` names the request's arm, and `ranking` what ordered its items other than own ones: `ranker` only if the ranker scored them, `retrieval` otherwise, as when the arm does not rank, the bundle has no ranker, the user has no history, or the ranker timed out or failed. With `-exposure-log` every answered recommend request, cached or degraded, writes one JSON line to stdout: `{"time", "user_id", "ts", "experiment", "arm", "ranking", "model_version", "items", "degraded", "cached"}`, `items` being the item IDs in order, and, when it is above 0, `own`, how many of them, from the first, are own items; a line that finds the writer's queue full is dropped and counted in `recserve_exposures_dropped_total`.

## 7. Correctness properties

Each property is an executable test; those marked * also run against a deliberately broken implementation to show the test catches it.

1. * Features use only events strictly before the request's `ts` (property test against a naive scan); a request without one reads the user's events of any time (D183)
2. * A response holds items from the user's history before the request only in the places `own` asks for, first and marked `own`: the items with the most events, the latest first among equals, as many as the history has; with `"auto"` those among the `k` highest scores of a plain sort of both kinds. No other item is from the history, none is an excluded one or appears twice, and the others are the first of the answer without `own`, in order, whatever the `k` of either
3. * A/B assignment is uniform (chi-square over 1M IDs in 100 bucket ranges, below 148.23), stable across processes and restarts (golden buckets computed outside Go), and matches the configured split within 0.003; the broken variant assigns with an in-process random seed. The arm is in the result cache key, and a response's `ranking` says what ordered its items
4. * During concurrent queries and repeated swaps, every returned score recomputes exactly from the vectors of the version the response names; the broken variant scores with the bundle active when scoring starts. Also with the shards on replicas, where the broken variant is a replica that answers from the version it prepared last
5. * The cache never serves a result from another index or model version, including right after a swap
6. * Scatter-gather top-k in exact mode equals single-node exact top-k item by item on small data; ties break by internal ID ascending. The same check runs on the in-process shards and on replicas over gRPC
7. * The load generator charges a server stall to every request it delayed (coordinated omission)
8. * Delivering any event more than once, in any order relative to other events, leaves every user history and every response unchanged; the broken variant appends without the event ID
9. * After the ingest consumer is killed at random points and restarted, every user history equals the one built by applying each produced event exactly once
10. * With Valkey unavailable, every response is 200, uses only the request's `recent` items as history, reports `history_unavailable`, and is never written to the cache, also after Valkey returns; the broken variant caches it
11. * Concurrent identical requests that miss the cache compute the result once per gateway instance (singleflight)
12. * With one replica of every shard lost (it refuses connections, does not answer, or answers with errors), every response equals the one with all replicas healthy: every shard answered, nothing degraded; for the replica that does not answer, within the hedge budget. The broken variant knows only the lost replicas
13. * With every replica slower than the hedge delay, n searches of a shard send at most 10 + n/10 hedges, and each hedge that loses is cancelled; the broken variant hedges every slow search
14. * An answer of `/v1/similar` equals a plain reading of §6: the row, then the nearest vectors, then the best sellers counted over the users of the window's events, each item once, without the asked and the excluded items. While bundles swap, it is wholly that of the version it names
15. A user without a history gets the best sellers in the order of a plain count over the users of the window's events, whatever the ranker, the arm and the number of items excluded, and the answers to requests that read a history are byte for byte those recorded, last when the rerank for diversity was taken out (D140), but for items that fill places left empty behind the others

## 8. Model bundle contract with seqrec-lab

A bundle is a directory `bundle/<version>/`:

| File | Content |
|---|---|
| `manifest.json` | `format_version`, `model_version` (the first 12 hex digits of the SHA-256 of every other file's name followed by its sha256 below, in name order), `dataset`, `train_cutoff_ts` (latest event time used in training), `newest_event_ts` and `last_week_events` (optional: the latest event time of the files it was built from, the test split's events included, and the number of their events in the 7 days up to it; D095), `event_count`, `oldest_event_ts` and `unlisted_items` (optional: the number of the events of the export of those files and the time of the oldest, with those that its list for sale left out, and the number of the items left out; D155, D174), `item_count`, `dim`, `metric` (`dot`), `normalized`, `max_seq_len`, `pad_id` (0), `user_encoder` (`mean` or `onnx`), `ranker_features` (with a ranker), `stream` (with a stream window: `popular_window_ms` and, for gateways with `-history-retention`, `history_retention_ms`; D060, D081), build parameters, sha256 of every other file |
| `items.ids` | One raw item ID per line; line i is internal ID i, starting at 1 |
| `items.npy` | float32, (item_count + 1) × D, little-endian; row i is internal ID i, row 0 is padding and all zeros |
| `user_encoder.onnx` | With `user_encoder: onnx`: input `item_seq` int64 [B, L], left-padded with 0; output `user_emb` float32 [B, D]. The service passes B = 1 and L = `max_seq_len`: the last `max_seq_len` history items. With `mean`, absent: the user vector is the mean of the last `max_seq_len` history items' vectors. A user vector of zeros counts as none; from an encoder given items whose vectors are not zero, it is an error. Score = dot product |
| `ranker.onnx` | Optional. Input `features` float32 [C, F], one row per candidate, the columns named by `ranker_features` in the manifest; output `score` float32 [C], higher is better, any finite range. Each row's score must depend on that row only, and C must be free: the service passes a request's candidates alone, 512 at most. `ranker_features` must equal the first six of the list below, in order, or with a stream window those or all eleven, followed by `bought_again` where the bundle has `again.npy`, which is no column of the ranker, and is absent without a ranker |
| `cooc_ids.npy`, `cooc_counts.npy` | Optional, both or neither. int64 and float32, (item_count + 1) × 50: each item's most frequent co-occurring items, best first, and their counts, 0-padded |
| `popular.npy` | Optional. int64: the most popular internal IDs, best first; `build.py` counts the users with an event on an item (D107) |
| `first_ts.npy` | Optional, with a ranker whose `ranker_features` include `item_age` (D060). int64, item_count + 1: each item's first event time in the data the bundle was built on, at or before `train_cutoff_ts`, 2^63 − 1 for none; `item_age` counts from the earlier of it and the stream state's first event (D081, amended) |
| `own.npy` | Optional, with a ranker (D191). float32, F + 2 values: a weight for each of the ranker's features, one for ln(1 + the item's events in H), and the bias; they score an item of the history on the scale of the ranker's scores. `build.py` leaves it out when no customer of the requests that teach the ranker bought an item again. With `again.npy` F + 3 values, a weight for the item's value there before the bias |
| `again.npy` | Optional, with `own.npy` (D214). float32, item_count + 1: the logarithm of the share of an item's customers who bought it at a second time, ln((again + 10 m) / (customers + 10)), over every event the bundle is made of. customers are the users with an event on the item, again those of them with events on it at two times or more, so the lines of one order, which have one time, are one purchase, and m is the sum of again over the sum of customers of all items, 0.5 taking the place of a sum of again of 0. An item without a customer has ln m, as row 0 does. A value above 0 or not finite is refused |
| `golden.jsonl` | Sample histories with the expected user vector (from the encoder, if the bundle has one) and top-10 IDs (history excluded, ties by internal ID); with a ranker, also each case's candidates and their features, in the order of `ranker_features`; with a stream window too, what the features read from the stream state: the request's time, each seed's co-occurring items and their counts (`cooc_rows`, `cooc_counts`), the popular items, and each candidate's window count, count of the last three days (`recent_counts`) and first event time; with `own.npy` the candidates end with the history's items, and `own_scores` gives the score of each, by ID |

### Ranker features

H is the request's history: of the user's latest 500 stored events strictly before the request time, or without a `ts` of any time (D183), and with `-history-retention` R at or after the request time less R (D081), those whose item the bundle knows, ordered by time, then event ID, one entry per event (an item may appear more than once); when the stored history cannot be read, the request's `recent` items the bundle knows, in their order (§6). A bundle with a stream window records in `stream.history_retention_ms` the R with which its ranker's features and golden cases were computed, absent for none, and a gateway whose `-history-retention` is another refuses it; a gateway with `-history-retention` also refuses a bundle whose ranker has no stream window, trained on whole histories (D081, amended). u is the user vector, computed from the last `max_seq_len` entries of H (none if H is empty, the vector is zero, or the encoder fails or times out); v_i is row i of `items.npy`. Every value is computed in float64 from these float32 inputs and rounded to float32. For candidate i:

1. `vector_score`: u · v_i; 0 without a user vector
2. `cooc_count`: ln(1 + Σ c_s(i) / √(s + 1)) over the seeds s = 0, 1, …, min(10, |H|) − 1, seed s being the entry H[|H| − 1 − s] (s = 0 is the latest), and c_s(i) the count of i among that item's co-occurring items, `cooc_counts.npy` beside i in its row of `cooc_ids.npy`, 0 if it is not there (D150)
3. `popular_score`: 1 / (r + 1) for the smallest r < 100 with `popular.npy`[r] = i; 0 if there is none
4. `item_norm`: ‖v_i‖ = √(v_i · v_i)
5. `last_item_cosine`: v_i · v_l / (‖v_i‖ ‖v_l‖), l being the last entry of H; 0 if H is empty or either norm is 0
6. `log_history_len`: ln(1 + |H|)

With a stream window five more may follow, read from the stream state before the request's time t (D060, D160):

7. `window_count`: ln(1 + the events of i in the window before t)
8. `item_age`: ln(1 + the days from i's first event to t); 0 for an item with none before t
9. `pair_share`: ln(1 + 100 · Σ p_s(i) / √(s + 1)) over the seeds of `cooc_count`, p_s(i) being c_s(i) as a share of the counts of all the items that co-occur with seed s
10. `nearest_cosine`: the highest cosine of v_i with the vector of a seed, as `last_item_cosine` has it for the latest
11. `recent_count`: ln(1 + the events of i in the three days before t)

When the co-occurrence or popularity source is skipped (§5), `cooc_count` or `popular_score` is 0 for every candidate. `vector_score` depends only on the user vector, so it stays when shards are skipped.

With an empty H the popularity source is the answer (§6), and nothing below applies. Otherwise the candidates are the union of the retrieval sources' results without the seen and excluded items. Each has a retrieval score: u · v_i, or without a user vector its best source score (the values above for `cooc_count` and `popular_score`, and their maximum). With a ranker, the 512 candidates with the highest retrieval scores (ties to the lower internal ID) are ranked and the rest are dropped and counted in the metrics; a candidate's score becomes the ranker's. If the ranker times out or fails, the retrieval scores stay. The popularity source names 100 items, all of which can be excluded or in H: the places that the candidates leave empty go, after them, to the next best sellers, each with its best-seller score or that of the last item before them if it is lower (D105). The answer holds the candidates with the highest scores, ties to the lower internal ID, so only the order of the ranker's scores counts (D140).

The service verifies the checksums and that `model_version` is the one they give, so a version names the content of every file (D046), and replays `golden.jsonl` through the user encoder (tolerance 1e-4 on the user vector, exact top-10), and runs the ranker on 512 rows, all zero, then with row 0 changed, then with rows 1, 256 and 511 changed, requiring the other rows' scores to stay the same bit for bit, and with half the rows, requiring the first changed row's score to stay the same within 1e-5, and recomputes the golden cases' features from their histories and user vectors, within 1e-6 of the bundle's, before it accepts a bundle; it rejects a bundle whose directory holds an optional file (`user_encoder.onnx`, `ranker.onnx`, `cooc_ids.npy`, `cooc_counts.npy`, `popular.npy`, `first_ts.npy`, `own.npy`, `again.npy`) that the manifest does not list, and one whose `train_cutoff_ts` is not before the first test event of the evaluation split; a failure rejects the swap. `tools/bundle` builds the baseline bundle (implicit-feedback ALS on the train split) and verifies a bundle in Python with the same rules, except the comparison with the first test event, which needs the evaluation split, and the differences noted below.

- Amended 2026-11-12: `train_cutoff_ts` is the time of the latest event that the model or its item vocabulary depends on, validation events used for early stopping included, in milliseconds since the Unix epoch, as the dataset's times are. For seqrec-lab's global temporal split it is T, the end of the training period. The service rejects a manifest without it or with a value of 0 or less, and, given the test split, one under 1/100 of the first test event's time, which a time in seconds would be
- Amended 2026-11-12: a golden case may carry `history_raw`, its history in raw item IDs; the service and `verify.py` then require `items.ids` to map each to the internal ID in its place, which the other fields, in internal IDs, cannot check (D010)
- Amended 2026-11-12: a model whose score is not the user vector times an item vector, such as one that adds a per-item bias, is outside this contract (D056)
- Amended 2026-11-12, later the same day: in the definition of `train_cutoff_ts` the vocabulary counts where events choose it, as seqrec-lab's 5-core of its training period does. The baseline bundle's `items.ids` lists every item of recserve's three splits; those without train events have zero vectors and no file is computed from their events, so its cutoff stays the last event its vectors, co-occurrence, popularity and ranker are computed from
- Noted 2026-11-12: of the files the manifest does not list, the service and `verify.py` reject only the optional ones (`user_encoder.onnx`, `ranker.onnx`, `cooc_ids.npy`, `cooc_counts.npy`, `popular.npy`, `first_ts.npy`, `own.npy`, `again.npy`); both ignore a file of any other name, so an exporter that checks its bundle with `verify.py` gets no error for one
- Noted 2026-11-12: when fewer than 10 items lie outside a golden case's history, `verify.py` (`build.top_k`) expects the top 10 filled with row 0 and the history's items, while the service requires 10 IDs and finds fewer, so no such case passes both. A bundle of thousands of items has none
- Noted 2026-11-13: `verify.py` applies the service's checks of the manifest's fields and JSON types, `items.ids` (split at `\n` only, no empty or repeated ID), the `.npy` files (C order, `<f4` or `<i8`, the data size its shape gives, finite item vectors, the shapes of `cooc_ids.npy` and `popular.npy`) and the golden cases (no unknown field, at least one case). It rejects three kinds of file the service reads: a JSON field name in another letter case, which Go's decoder matches; data after a golden case's object on its line, which the service ignores; and a `.npy` header that NumPy cannot parse but the service's parser reads
- Amended 2026-12-23: `build.py --vectors-from DIR` takes the item vectors and the user encoder of a directory that `seqrec export-model` of seqrec-lab wrote (its docs/EXPORT.md), in place of ALS's. `items.ids` stays the sorted items of the three files, so the encoder's graph begins with a table from the bundle's internal IDs to the export's. `max_seq_len` is the export's, `build.vectors` names it with its `train_cutoff_ts`, and an item it does not hold has a zero vector (D120). The golden histories and the requests that a ranker is trained on are in the order of H above, by time, then event ID, for ALS too (D121), and hold its latest 500 events (D126)
- Amended 2026-12-23: the encoder that `build.py` writes gives a user vector of length 1, ALS's and an export's (D140, D142), so that `vector_score` does not grow with the lines of H. `build.user_vector_length` is 1 in such a bundle, and `--ranker-from` refuses the ranker of one without it. The service takes a user vector of any length, so a bundle built before serves as it did, but for the rerank for diversity, which is gone from the service
- Amended 2026-12-23: `build.py --ranker` computes the vectors, the co-occurrence table, the popularity list and the golden cases from every event of the three files, or with `--cutoff T` from those before T, after its ranker has learned on vectors of the train split (D145). `train_cutoff_ts` is then the last of those events, so a gateway given the test split refuses a bundle built without `--cutoff`. Without a ranker nothing changes
- Amended 2026-12-24: `cooc_count` takes the place of `cooc_score`, the largest 1 / ((s + 1)(r + 1)) over the seeds and the places r of i in their rows, and golden cases carry `cooc_counts` (D150). The service refuses a bundle whose `ranker_features` name `cooc_score`, and one of a version before refuses `cooc_count`. In the stream state an event pairs with its user's 5 latest events before it by time, then event ID, those of its own time included, as `build.py`'s table does with items in place of event IDs
- Amended 2026-12-24: three features follow `item_age`, `pair_share`, `nearest_cosine` and `recent_count`, and golden cases carry `recent_counts` (D160, D161). A bundle whose ranker takes eight features is refused. `build.py`'s `ranker.onnx` holds trees, one `TreeEnsembleRegressor` of the domain `ai.onnx.ml`, or a linear score (D160, D162); the service asks nothing of the graph but its input, its output and that each row's score depends on that row only. The ranker's scores order the candidates of one request and are no logits, and `own.npy` is on their scale (D191, amended). `build.py --ranker` teaches the ranker from the newest of the three files that has events before `--cutoff`, on vectors of those before it
- Amended 2026-12-24: the service no longer fills the rows past the candidates with zeros up to 512, since a run of trees takes time by the row. A `ranker.onnx` whose number of rows is fixed is refused; `build.py`'s have never fixed it
- Amended 2026-12-25: the service runs a `ranker.onnx` that holds nothing but at most 1,000 trees of at most 8 leaves in Go, after ONNX Runtime has given the same scores to the bit on the numbers that the trees compare with, on a row into each leaf and on the golden cases' candidates; otherwise ONNX Runtime runs it, as every other ranker (D210). The contract is the same
- Amended 2026-12-25: `again.npy` and its weight in `own.npy` (D214). The golden cases' `own_scores` hold the values of the items in their histories. A bundle without the file loads and scores as before. `ranker_features` then ends with `bought_again`, by which a 0.5.0 gateway refuses the bundle: `its ranker learned on bought_again, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one` (D245). While `build.py` teaches the ranker and `own.npy`, the shares are counted without the events of the file that teaches; `--ranker-from` takes the other bundle's `own.npy` and, if that has the weight, counts the shares of its own events. An item that the bundle does not know is in no H, so it gets no score

## 9. Data

Data is downloaded by `make data` and never committed. Development and benchmarks use Amazon Reviews 2023 Video_Games (5-core, timestamp split); MovieLens and Steam are optional on a local machine (D013). See D011 for licenses.

## 10. Testing strategy

- Unit and table-driven tests for every stage; property tests for section 7; fuzzing for request parsing and the bundle loader
- Fault injection: slow and dead shards, lost, silent and restarted replicas (ready again with no request), a replica whose `Prepare` does not return, slow ranker, failed swaps, Valkey down, consumer killed; under load per docs/BENCHMARKS.md
- Integration tests against real Kafka and Valkey containers; `internal/e2e` runs the gateway and ingest binaries on them, kills ingest, pauses Valkey, kills Valkey and replays the events it lost from Kafka, stops Kafka, and runs the gateway on four `annshard` processes through a killed replica, a swap, an empty restart, a rejected swap, swaps in a row over three bundles and a rolling restart of the replicas (`make e2e`, on its own, since it takes the services away from other tests)
- The replicas of the shard tests are real gRPC servers on loopback ports, in the test's process, with faults put in the network by a TCP proxy of the test or in the replica by a server interceptor
- `make kind-check` deploys the images in kind and offers load through rolling restarts of the gateways and of the replicas and a bundle swap: no response may fail or be degraded (D047). In CI, the deploy job builds the images, unit-tests the alert rule with promtool and checks in kind that the NetworkPolicy is enforced
- `make test-real` runs the pipeline on the real data and bundle, also with the shards on replicas, where every response must equal the in-process one
- All tests run under `-race`
- Benchmarks and evaluation follow docs/BENCHMARKS.md, fixed before results are looked at

## 11. Deliverables

- Runnable services and images, docker compose, kind manifests
- README with architecture, results table and quick start
- docs/BENCHMARKS.md with load-test and retrieval-quality results
