# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve is a recommendation server in Go. You build a **bundle**, the model files, from your users' past events. The gateway serves it over HTTP: send a user ID and get items back, ranked from that user's latest events.

**It is for** a team that has a log of user events and runs its own services. It answers within deadlines, swaps to a new bundle without a restart, and keeps answering when a replica, Valkey or Kafka fails. Each answer names what was skipped.

**It leaves out what a customer already has,** the items of their latest 500 events within the retention, the time a history is kept, a year in the settings below. If your customers buy again, `own` is worth switching on: `"k":10,"own":5` gives half the places to the items they have most events on, marked, so one answer fills two shelves, buy again and new for you. Offline, a wholesale shop's customers who bought again within the week bought 17.1% of the items so answered, against 6.3% without `own`, with 43% of the hits on new items lost ([record](docs/BENCHMARKS.md#own-places-on-a-wholesale-shop-2026-12-22)).

**Take [Gorse](https://github.com/gorse-io/gorse) instead** if you want a system that trains itself, can use the texts and images of items, and has a dashboard. With recserve you build each bundle yourself, from events alone.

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

The gateway alone is enough to start.

## Run it

Linux needs Go 1.27.4 with a C compiler, [uv](https://docs.astral.sh/uv/), make, curl, sha256sum and awk.

```bash
make data DATA=data      # Amazon Reviews 2023 Video_Games: three files, 13 MB
make bundle DATA=data    # the last line printed is the bundle's <version>
make build
bin/gateway -bundle data/bundle/<version> -test-split data/Video_Games.test.csv.gz -preload data/Video_Games.train.csv.gz,data/Video_Games.valid.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","k":10}'    # ten items for a user of the test split
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","item_id":"B09QZZPVCY","ts":1661366739812,"kind":"rating"}]}'    # the user's first test event
bin/loadgen -split data/Video_Games.test.csv.gz -rate 200 -duration 30s
```

This smallest bundle, without a ranker, is for trying the service and measuring its speed. The test file stays out of `-preload` because `loadgen` replays it. For your customers, use the next section.

## Your own data

Export your events of the last two or three years as one CSV with a header and a row per event: the customer, the item and the time. Take out cancellations, postage, manual entries and guests under a shared ID first, since every row counts as a customer's purchase. List the items you still sell in a second CSV, or leave out `FOR_SALE` if you sell them all: the bundle recommends any item in its files.

```bash
make split CSV=data/orders.csv FOR_SALE=data/for-sale.csv DATA=data/shop CATEGORY=Shop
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

**The split.** `make split` finds the usual column names, or takes `USER_COLUMN`, `ITEM_COLUMN` and `TIME_COLUMN`. Times are ISO 8601, or epoch seconds or milliseconds. For times as 12/1/2010 8:26, name their format, as `TIME_FORMAT='%m/%d/%Y %H:%M'`. `TIMEZONE=Europe/London` names your zone, which is UTC otherwise. It leaves out rows without a customer, repeated rows and rows of items not for sale, and counts each. It cuts the rest by time into the oldest 80%, the next 10% and the newest 10%, and prints the commands that follow. A row it cannot read stops it with the file and the line. The [bundle tools' README](tools/bundle/README.md#your-own-data) gives its rules and the files' format.

**The bundle** has a ranker, trained on the middle file, and follows what sold in the last 14 days, events that arrive while it serves included. That costs speed (row 2 of [Results](#results)).

**All three files go into `-preload`,** or a customer whose events are only in the newest one is a stranger.

**To check that a returning customer is known,** look at `coverage`. Their answer has `"coverage":{"shards":2,"answered":2}`. A stranger's has `"coverage":null` and holds the best sellers of the last 14 days, those that sold most first. `degraded` is empty in both. `coverage` is `null` too for a customer whose items all first sold after the oldest file, and for one whose last event is older than the retention.

**Items out of stock** go into each request's `exclude`, as in the last command.

An item in none of the files is never recommended: when your catalog changes, build again from a fresh export in a new directory, and [swap](docs/RUNNING.md#encoder-ranker-swaps-ab-arms-and-tracing) to the new bundle.

## An item page

```bash
curl -s localhost:8080/v1/similar -d '{"item_id":"sku-07","k":10}'    # ten items that go with sku-07
```

First come the items your customers had close to it, then the nearest by the bundle's vectors, then best sellers for the places left, each marked with its `source`. It is good for what is bought together on one day, in a shop whose orders hold several items: offline, a wholesale shop's customers bought 12.5% of the items so answered on the day they bought the asked one, against 9.7% of the best sellers, while for buyers of Amazon's Musical_Instruments, who take one item at a time, it showed no gain on their next item. For what the shop's customers bought next, after that order, the best sellers did better ([record](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23)). [docs/RUNNING.md](docs/RUNNING.md#item-pages) says what to do for an item the bundle does not hold.

## In production

[docs/RUNNING.md](docs/RUNNING.md#production-settings) explains each setting.

- **Histories:** `-valkey-addr` and `-kafka-brokers` on the gateway, with `bin/ingest`. Without them a gateway keeps the events in its own memory and loses them at a restart, all but its preload files.
- **Retention:** `-history-retention 8760h`, or the span you keep, on every gateway and on ingest, and the same span in days as the bundle's `RETENTION`. Without it memory grows with every event.
- **Valkey:** `maxmemory` for one span of events at 87 bytes each, besides the result cache.
- **Kafka:** the events topic's `retention.ms` at two spans or more.
- **Access:** `-api-token-file` if clients outside your network reach the gateway.
- **A large catalog:** `-shard-mode hnsw` ([large catalogs](docs/RUNNING.md#large-catalogs)).
- **Alerts:** the rules of [deploy/prometheus/alerts.yml](deploy/prometheus/alerts.yml), without `IngestNotApplying` if you run no Kafka.
- **After a swap:** the new bundle in the start command, since a restart serves the bundle named there.

## Results

Rows 1, 2, 3 and 6 ran on 4-vCPU cloud VMs that also held the load generator and every other service; rows 1, 3 and 4 on bundles without `STREAM`. The faults were judged by criteria written before the runs. [docs/BENCHMARKS.md](docs/BENCHMARKS.md) has every run, failed ones too.

| Question | Result | Record |
|---|---|---|
| 1. How many requests can one 4-vCPU machine answer, with p99 within 50 ms and at most 1% degraded? | 550 a second, with p99 of 4.6 to 5.1 ms | [load sweep](docs/BENCHMARKS.md#load-sweep-replay-with-the-cache-off-headline-550-requestss) |
| 2. And when an event follows each request? | 50 a second with a bundle built with `STREAM`, as under Your own data; 250 with one built without it | [with events](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |
| 3. Does it stay within its limits when a part fails, at 275 requests a second? | Yes with a replica killed or paused, searches that hang, and 50 ms added to a shard; an earlier set missed on the last two, by one run each. Valkey down failed: one run took 7 s to recover where 5 were allowed. Since a fix it passes, in 0, 0 and 1 s. A paused ingest was not judged, for want of valid runs | [faults](docs/BENCHMARKS.md#m7-second-set-2026-11-12), [Valkey since the fix](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |
| 4. Does it serve 1,000,000 items at 1,000 requests a second? | Yes with `-shard-mode hnsw`, on each of three 8-vCPU machines and a synthetic catalog: p90 at most 2.51, 2.85 and 6.45 ms, with 50 allowed. With the default, exact search, nearly every answer was degraded | [large catalog](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) |
| 5. Does following the events improve the recommendations? | recall@10 0.0317 with them, 0.0200 with the bundle alone; offline, on Amazon's Musical_Instruments, in a test registered before its one run | [quality](docs/BENCHMARKS.md#m8-2026-11-14-and-15) |
| 6. How soon does an event count? | p99 at most 11.369 ms until the gateway's state holds it and 9.095 ms until the history in Valkey does, in the runs up to each setting's highest rate; 1 s was allowed | [freshness](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |

## Limits

- **Quality** was measured offline: on two Amazon categories, and for `own`, the item page and a stranger's answer on one wholesale shop, whose customers may have bought those items anyway. Only an A/B test shows what it is for your users; the gateway can run one, [of `own` too](docs/RUNNING.md#items-to-buy-again), but not of the item page or a stranger's answer, which are the same in every arm.
- **Load figures** hold for the machine they were measured on.
- **An item** that a user had only before their latest 500 events, or before the retention, can come back.
- **Through Kafka**, a request may miss an event sent just before it.
- **Valkey** persists with snapshots only. After a crash, replay the missing events from Kafka by [the steps in RUNNING.md](docs/RUNNING.md#replaying-the-histories-after-valkey-loses-writes).
- **No TLS** anywhere, and no authentication on the admin API or the replicas. Keep those two inside your network, and put a proxy with TLS in front of the gateway.
- **Kubernetes:** the manifests, for kind, cover the gateways and the replicas only.

[docs/RUNNING.md](docs/RUNNING.md#limits-in-detail) gives every limit in full.

## More

- [docs/RUNNING.md](docs/RUNNING.md): replicas, Kafka and Valkey, swaps, alerts, compose, kind
- [docs/openapi.yaml](docs/openapi.yaml): the HTTP API
- [docs/FEATURES.md](docs/FEATURES.md), [docs/SPEC.md](docs/SPEC.md), [docs/DECISIONS.md](docs/DECISIONS.md): the components, the design and its reasons
- [Releases](https://github.com/sHyanorn/recserve/releases) and [CHANGELOG.md](CHANGELOG.md)

MIT license. Scripts download the datasets, under their own terms.
