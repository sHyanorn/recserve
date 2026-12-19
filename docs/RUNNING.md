# Running recserve

The README has the quick start. This file covers the rest of running it, then each limit in full.

## Encoder, ranker, swaps, A/B arms and tracing

`make bundle DATA=data ENCODER=onnx` adds an ONNX user encoder, which gives a history the user vector ALS would fit for it (D058), and `RANKER=1` adds a logistic-regression ranker trained on the valid split; the gateway then needs `-ort-lib` pointing to ONNX Runtime 1.31.x (`libonnxruntime.so`). To swap the served bundle while the gateway runs (the new bundle may hold other items):

```bash
curl -X POST localhost:8081/v1/admin/swap -d '{"bundle":"data/bundle/<version>"}'
```

The admin API listens on 127.0.0.1:8081 (`-admin-addr`) and has no authentication.

An A/B experiment splits users between arms by a hash of the experiment's name and the user ID; an arm ranks with the bundle's ranker or keeps retrieval order, and the response names the arm and what ordered its items. `-exposure-log` writes one JSON line per answered request to stdout. `-max-rate` and `-max-inflight` turn requests beyond them away with 503; both are off by default. Tracing is on when `OTEL_EXPORTER_OTLP_ENDPOINT` is set, in the gateway and the replicas:

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 bin/gateway -bundle data/bundle/<version> \
  -experiment ranker-v1 -arms control=retrieval:50,treatment=ranker:50 -exposure-log -max-rate 400 -max-inflight 64
```

## Replicas

By default the gateway holds the shards itself. To put them on replicas, here two shards of two replicas each, start `annshard` processes over the directory that holds the bundle versions and name them to the gateway, shards separated by `;` and a shard's replicas by `,`:

```bash
for port in 9101 9102 9103 9104; do bin/annshard -addr 127.0.0.1:$port -bundles data/bundle & done
bin/gateway -bundle data/bundle/<version> -shard-addrs "127.0.0.1:9101,127.0.0.1:9102;127.0.0.1:9103,127.0.0.1:9104"
```

A replica has no settings of its own: the gateway tells it which shard of which version to load, at start and in a swap, so every replica needs each bundle under its `-bundles` directory, in a directory named by the version, before the gateway is given it. The replicas' port has no TLS and no authentication (see [Limits in detail](#limits-in-detail)).

## Kafka and Valkey

`make infra-up` starts Kafka and Valkey in Docker (`deploy/compose.yaml`). With `-valkey-addr localhost:6379` the gateway keeps the user histories and the result cache in Valkey, where every instance shares them; without it they stay in the process. With `-kafka-brokers localhost:9094`, `POST /v1/events` produces to the `events` topic and answers 202 once the broker has the events; they reach the histories through the ingest consumer, so a request may not see an event sent just before it. Each record carries the time the gateway handed it to the producer; `recserve_ingest_freshness_seconds`, on ingest's metrics, and `recserve_stream_freshness_seconds`, on those of a gateway that keeps the stream state, give the seconds from then until the event is in its user's history and in the state (D075). Without the flag the gateway writes the histories itself and a request sees the events sent before it.

`-history-retention`, on the gateways and on ingest with one value, bounds what is kept, by event time: a request reads its user's latest 500 events in the span before its time; each write of a user's events deletes theirs older than the span before the newest of them and sets the history to expire one span later; and a gateway's stream state drops what no read at the newest event's time takes, keeping its own events for two spans so that late events still pair. The default, 0, keeps every event, so memory grows with each one, and compose sets none: the benchmark scripts run its ingest, and any span shorter than 8,716 days changes the inputs of M8 and R3 on Video_Games (D081). In production set it, such as `8760h` for a year, on every gateway and on ingest; ingest records its value in Valkey at start, under the key `history-retention`, and a gateway with `-kafka-brokers` whose value differs exits at start, naming both, so a change goes to ingest first (D082). Size Valkey's `maxmemory` for every history of one span, about 87 bytes per event of long histories, besides the result cache, and set `maxmemory-policy volatile-ttl` with `maxmemory-samples 10` as compose does: on a full 40 MB Valkey of 9,000 histories and 6,000 cache entries, the default 5 samples evicted 99 histories while 1,776 cache entries remained, and 10 evicted none (D033, amended); a gateway that keeps the stream state needs about 280 bytes per event of two spans (D081). A bundle whose stream window is longer than the span is refused.

Start order with Kafka: `make infra-up`, then `bin/ingest -kafka-brokers localhost:9094 -valkey-addr localhost:6379`, which creates the topic and starts once its partitions take records, then the gateways. A gateway started earlier answers 503 on `/v1/events` until then. One whose bundle names a stream window waits up to a minute for the topic at start, or else exits.

A bundle that names a stream window (`make bundle ... RANKER=1 STREAM=DAYS`) is served from the stream state, which the gateway builds at start from the `-preload` files. With `-kafka-brokers`, after the preload and before it reports ready, it reads every partition of the events topic from the first record stamped a span before its start, the bundle's window or with `-history-retention` two spans, up to the end offsets it listed at start, then every event produced after, so a restarted gateway's state holds the events of that span which its preload files lack (D062, amended), and if the brokers do not answer for a minute meanwhile it exits; without the flag it takes the events of its own `/v1/events` only. A gateway started on a bundle without a window keeps no state and rejects one with a window in a swap (D062). With `-stream-scan` the gateway keeps the stream state as before D070: each co-occurrence row it reads counts and sorts the item's pairs, and each popular list counts and sorts the window's events, as the evaluation's state does; only a popular read over the same events as the last one, with no event added since, returns that read's list. By default it keeps the counts ranked as events arrive, and its reads are the same (D070).

## Replaying the histories after Valkey loses writes

Valkey persists with snapshots only: after an unclean stop it starts from its last snapshot, and the histories lack the events applied since. Kafka still holds those events for its retention, 7 days by default, and ingest applies an event with `ZADD NX`, which leaves an event already stored as it is, so they can be replayed from a time before the snapshot (D020, D080). Events older than the retention, and those of a gateway that writes the histories itself without `-kafka-brokers`, cannot be replayed. In compose:

1. Find the snapshot's time. Valkey logs its age as it loads it at start: `docker compose -f deploy/compose.yaml logs valkey | grep 'RDB age'` prints a line such as `18 Dec 2026 20:05:14.693 * RDB age 6 seconds`, so this snapshot was taken at 20:05:08 UTC. Take a time T a minute before it, more if ingest was further behind then (`recserve_ingest_freshness_seconds`): an event produced before the snapshot but applied after it comes back only if T is before its record's time.
2. Stop every ingest instance; Kafka resets a group's offsets only while it has no member: `docker compose -f deploy/compose.yaml stop ingest`.
3. Move the group `ingest` back to T on the topic `events`. `--dry-run` in place of `--execute` lists the new offsets without moving them.

   ```bash
   docker compose -f deploy/compose.yaml exec kafka /opt/kafka/bin/kafka-consumer-groups.sh \
     --bootstrap-server localhost:9092 --group ingest --topic events \
     --reset-offsets --to-datetime 2026-12-18T20:04:08.000Z --execute
   ```

4. Start ingest: `docker compose -f deploy/compose.yaml start ingest`. The histories are whole again once the same tool with `--describe --group ingest` in place of the reset options shows a lag of 0 on every partition.

The gateways need no restart: their stream state is in their own memory, and result cache entries lost with Valkey are computed again. A gateway that started after the snapshot wrote its `-preload` files to Valkey outside Kafka; a restart writes them again. `TestValkeyKilledAndReplayed` runs these steps on the compose services.

## Compose and kind

To run it in containers, `make images` builds the gateway, annshard and ingest images, and `RECSERVE_E2E_TAG=dev make e2e` runs the end-to-end tests with each process in its image. `make up DATA=data VERSION=<version>` starts them in compose on Kafka and Valkey, with four replicas, Prometheus (localhost:9090, with alerts on replica failovers and on keys Valkey evicts, through redis_exporter), Grafana (localhost:3000) and Jaeger (localhost:16686), to which the gateway and the replicas send every request's trace; `make down` stops them. In kind (v0.33, with kubectl):

```bash
make kind-up DATA=data                        # the cluster, the images, deploy/kind; prints how long it took to be ready
make kind-check DATA=data VERSION=<version>   # load through rolling restarts and a swap to VERSION: no error, nothing degraded
make kind-swap VERSION=<version>              # a swap is a rollout of the gateways, one at a time
make kind-down
```

## Limits in detail

- Without `-history-retention` user histories keep every event, with no expiry (D033). In Valkey they are then never evicted (`maxmemory` is 1 GB in compose; a long history takes about 87 bytes per event). Once they fill it, reads go on and writes fail until memory is added or histories are deleted: without Kafka `/v1/events` answers 503; with Kafka, as in compose, it answers 202 and ingest retries the events, their offsets uncommitted (D035). With it, compose's `volatile-ttl` evicts the result cache's entries, which expire within 5.5 minutes, before the histories, and then the histories nearest their expiry; Valkey picks among a sample of keys, 10 in compose (D033, amended). The alert `ValkeyEvictingKeys` fires on the first eviction (D083).
- A request reads its user's latest 500 stored events: the seen filter misses an item a user saw only before those, and `log_history_len` stops at ln 501 (D023, D081). In Video_Games' workloads no request had more than 456 events before it.
- Valkey persists with snapshots only. After an unclean stop, the events applied since the last snapshot are missing from the histories until ingest replays them from Kafka (above); events past Kafka's retention, 7 days by default, are lost.
- Once every connection to Valkey is lost, and while the server accepts new ones without answering, each request waits out its history budget (5 ms) for up to a second; after that its calls fail at once without reaching the server, and the circuit breaker does not count them. While Valkey refuses connections they fail at once from the start, and reads reach it again once the client has reconnected after it starts taking connections (D037, revised in R3). With the cache off at 275 requests/s, in the 5 s after Valkey's outage ended, 26, 27 and 39 answers reported `history_unavailable` with the revision and 182 and 175 without it, and with it the breaker did not open (BENCHMARKS, R3).
- The history read and cache lookup budget is 5 ms: with the cache on, up to 1.74% of the requests at 400 requests/s ran past the earlier 3 ms, and at most 0.02% run past 5 ms at 550 requests/s (D039).
- The circuit breaker on Valkey opens for a second once at least 100 calls have ended in its current window of 1 s and at least half of them failed, a call that runs out of its budget included; for that second every response reports `history_unavailable`. Below 100 calls a second, as on a gateway serving fewer than 100 requests a second without the cache, it never opens; there, while Valkey keeps its connections open without answering, every request waits out its 5 ms history budget. At 275 requests/s with no fault it did not open in five runs with the cache on, nor, with the cache off, in any fault run outside Valkey's outage. Under the earlier rule, five failed calls in a row, it opened 6 times in 9 such attempts on another VM, and its openings failed F2 in M7's first set and F4 and F5 in M6. Its state and calls are metrics (D037; BENCHMARKS, M6 and M7).

- The kind manifests deploy the gateways and the replicas; the gateways keep histories in the process. A production deployment also needs Valkey, Kafka and ingest, with manifests of their own. In kind the gateways' stage budgets are 100 ms, since one node shares its CPUs with the control plane and the load generator (D047).
- A gateway that cannot prepare its first bundle exits; if the replicas come long after the gateways, the kubelet's restart back-off, up to 5 minutes, delays the first deployment (D047).
- The gateway and the `annshard` replicas talk without TLS or authentication (D040). A deployment must make the replicas' port reachable from the gateways only; the kind manifests do it with a NetworkPolicy, which kind enforces only on a kernel with nftables' queue expression (D047).
- A replica whose searches end at the shard deadline five times in a row is left out, and asked again one search a second, while the other replica of its shard answers in time; when both are slow, as with latency on a whole shard, at most one replica is left out, under the conditions in D041, and the hedge budget (10 in reserve, then one search in ten) covers the shard; beyond it a search waits for its first replica, and if that replica does not answer by the shard deadline the shard is left out and the response reports `shards_partial`. With the cache off at 275 requests/s, a paused replica left 0.14 to 0.17% of the responses partial in the 13 s after its pause, against 25.1% without outlier detection; a replica whose searches hang, 0.02 to 0.04 points above the healthy share, against 24.9 to 25.0 points (D041; BENCHMARKS, M7).
- In M6, for the replica faults, the criteria cannot show that a restarted replica serves again or how fast searches recover. M7's criteria, with the cache off so that every response searches, add that the replica serves again within the fault's recovery limit and answers at least 40% of its shard's calls in the last minute (BENCHMARKS, M6 and M7).
- A replica holds the version each gateway serves and one more, so gateways that serve different versions, as when several swap in no agreed order, lose none, in kind or with compose or processes; `make kind-swap` still keeps the gateways to two (D048, D063). A gateway refreshes its claim every 10 s and a replica forgets one after 30 s without a refresh: a gateway that stops or restarts leaves one more version in the replicas' memory for up to 30 s, and one cut off from a replica for longer can find the version it serves dropped there if another gateway has the replica build a new one meanwhile, its searches going to the shard's other replica until the replica has prepared it again. A swap goes on 5 s after the first replica of a shard holds the version, and a replica still preparing then is counted lost: its shard has one holder until it has built the version, and a second fault in that time fails the shard's searches until catch-up (D063)
- Exposure lines are dropped when the writer's queue is full or stdout fails, and lost if the process is killed with lines queued (D049).
- The rate and in-flight limits are per gateway. kind's values, 1,450 requests/s and 152 in flight, follow from an estimate of one gateway's capacity, made from its CPU per request while it shared three CPUs with the rest of the service (D050).
- The cost of tracing when on is not measured; Valkey and Kafka calls have no spans of their own (D051).
- The README's exact-search time comes from ten runs of 2,000 searches on one core of an Intel Xeon at 2.30 GHz, ranging from 1.663 to 1.890 ms. Items whose vector is zero are left out of the shards (D028).
- On the 680 held-out users the ranker's recall@10 is 0.091 against 0.026 for retrieval order, measured before MMR (D027). In an offline run of the pipeline in process, with no stage budgets and MMR included, on 43,249 test events and with one bundle trained once, recall@10 is 0.0181, and 0.0050 with the ranker forced to fail, which keeps the retrieval scores: a difference of −0.0131, 95% interval over test events −0.0143 to −0.0119 (BENCHMARKS, M7). Its effect on users is for an A/B experiment to show.
- M7's quality figures come from bundles trained once and not updated over the test period, July 2022 to September 2023. The target item of 60% of the Video_Games test events, and of 33% of Musical_Instruments', has no train event; on those events every row of M8's first Video_Games test read has recall@10 0.0000 ([its file](../bench-results/m8/Video_Games/read-1.md)).
- M8's quality figures come from the pipeline in process. Its serving figures come from one boot, with three runs per rate and group in phases 1 and 2, and are not compared with M6's or M7's, which come from the VMs their sections record, another bundle and scenarios that write none or 10% of the events. At 100 recommend requests/s, on both shards, the replicas' CPU per call was higher in each run with the state than in each run without, while every run asked 0.1740 to 0.1742 second replicas per recommendation; the protocol marks this as a measurement anomaly, and its cause is not known. At 200, 400 and 800 recommend requests/s a run had more than 1% of its recommendations degraded, and that reading was not judged (BENCHMARKS, M8, stream state in serving).
- A gateway whose first bundle names a stream window keeps every event it has taken, in addition to the state's own lists, with no expiry unless `-history-retention` is set (D059 point 5, D081). Its state holds the events of its `-preload` files and, with Kafka, those stamped since a span before it started: the bundle's window, or with `-history-retention` the two spans it keeps. Without a retention, the events before that span which its preload files lack are missing from it, which leaves the window counts whole but not the co-occurrence rows and item ages; events past Kafka's retention, 7 days by default, are missing too, and without Kafka so are the events other gateways receive, as in kind, where a swap is a rollout of the gateways (D048). An event that arrives after later events of its user also changes the pairs of up to 5 of them in each state, which on Video_Games took up to 8.0 µs of CPU more than an event in time order (D079).
- M8's confirmatory result is one test read of one category. Video_Games' test split had been used in M7 and for 18 exploratory configurations, so its figures are exploratory (D061).
- A replica that restarts is empty and not ready until the gateway has it prepare the version served again, which it does as soon as its connection is back (D044); for up to a second after a swap, a replica reports ready on the previous version.
