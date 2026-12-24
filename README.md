# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve is a recommendation server in Go. You build a **bundle**, the model files, from your users' past events. The gateway serves it over HTTP: send a user ID and get items back, ranked from that user's latest events.

**It is for** a team that has a log of user events and runs its own services. It answers within deadlines, swaps to a new bundle without a restart, and keeps answering when a replica, Valkey or Kafka fails. Each answer names what was skipped.

**It leaves out what a customer already has,** the items of their latest 500 events within the retention, the time a history is kept, a year in the settings below. If your customers buy again (the split counts it), `own` is worth switching on: `"k":10,"own":5` gives half the places to the items they have most events on, marked, so one answer fills two shelves, buy again and new for you. Offline, a wholesale shop's customers who bought again within the week bought 17.1% of the items so answered, against 6.3% without `own`, with 43% of the hits on new items lost ([record](docs/BENCHMARKS.md#own-places-on-a-wholesale-shop-2026-12-22)).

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

Export your events of the last two or three years as one CSV with a header and a row per event: the customer, the item and the time. Take out postage, manual entries, guests under a shared ID and cancellations without a negative `Quantity` first, since every other row counts as a customer's purchase. List the items you still sell in a second CSV, or leave out `--for-sale` if you sell them all: the bundle recommends any item in its files.

In a directory with the two files that other users can read (`chmod 755 .`, as the gateway runs as a user of its own), on linux/amd64 with Docker:

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.3.0 split orders.csv day1 --for-sale for-sale.csv
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.3.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.3.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'       # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'     # a stranger
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10,"exclude":["sku-12","sku-31"]}'    # without two items out of stock
```

The build took 17 to 36 seconds and 0.6 GB of memory for 400,000 rows, and 45 to 82 seconds and 1.3 to 1.8 GB for 1,000,000, depending on the made-up shop, on a 4-vCPU cloud VM of which it uses one. Its last line is the `<version>`. The gateway answers once `docker logs recserve` says `serving`. The same [from source](docs/RUNNING.md#from-source) takes Go, uv and make.

**The split** leaves out rows without a customer or with a quantity below 0, repeated rows and rows of items not for sale, and counts each. It cuts the rest by time into the oldest 80%, the next 10% and the newest 10%, and prints the commands that follow. A row it cannot read stops it with the file and the line. [Its options](tools/bundle/README.md#your-own-data) name columns it does not find, your time zone, and the format of times such as 12/1/2010 8:26.

**The bundle** has a ranker, trained on the middle file, and follows what sold in the last 14 days, events that arrive while it serves included. That costs speed (row 2 of [Results](#results)).

**To check that a returning customer is known,** look at `coverage`. Their answer has `"coverage":{"shards":2,"answered":2}`. A stranger's has `"coverage":null` and holds the best sellers of the last 14 days, by the number of customers who bought them. `degraded` is empty in both. `coverage` is `null` too for a customer whose items all first sold after the oldest file, and for one whose last event is older than the retention.

**Items out of stock** go into each request's `exclude`, as in the last command.

### The next export

An item in none of the files is never recommended, so build again from a fresh export as your catalog changes. The gateway goes on serving:

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.3.0 split new-orders.csv day2 --for-sale for-sale.csv
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.3.0 build day2 day2/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
curl -s localhost:8081/v1/admin/preload -d '{"files":["day2/Shop.train.csv.gz","day2/Shop.valid.csv.gz","day2/Shop.test.csv.gz"]}'
curl -s localhost:8081/v1/admin/swap -d '{"bundle":"day2/bundle/<version>"}'
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

**The swap leaves the histories as they are,** so the first `curl` loads the new files into them. Without it customers are offered what they have just bought, and the swap's answer has a `warning`, as for a bundle of older data. To go back, swap to `day1/bundle/<version>`. A restarted container serves what its command names: keep a new bundle by `docker rm -f recserve` and the `docker run` above with `day2` for `day1`.

## An item page

```bash
curl -s localhost:8080/v1/similar -d '{"item_id":"sku-07","k":10}'    # ten items that go with sku-07
```

First come the items your customers had close to it, then the nearest by the bundle's vectors, then best sellers for the places left, each marked with its `source`. It is good for what is bought together on one day, in a shop whose orders hold several items: offline, a wholesale shop's customers bought 12.5% of the items so answered on the day they bought the asked one, against 9.7% of the best sellers, while for buyers of Amazon's Musical_Instruments, who take one item at a time, it showed no gain on their next item. For what the shop's customers bought next, after that order, the best sellers did better ([record](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23)). [docs/RUNNING.md](docs/RUNNING.md#item-pages) says what to do for an item the bundle does not hold.

## In production

[deploy/compose.yaml](deploy/compose.yaml) runs a gateway, ingest, Kafka and Valkey on one host with these settings, from the images above ([how](docs/RUNNING.md#kafka-and-valkey-in-docker)). [docs/RUNNING.md](docs/RUNNING.md#production-settings) explains each.

- **Histories:** `-valkey-addr` and `-kafka-brokers` on the gateway, with the `recserve-ingest` image. Without them a restart loses every event but those of the preload files.
- **Retention:** `-history-retention 8760h`, or the span you keep, on every gateway and on ingest, and the same span in days as the build's `--retention`. Without it memory grows with every event.
- **Valkey's memory:** one span of events at 87 bytes each, besides the cache. **Kafka's retention:** two spans or more.
- **Access:** the commands above open both ports to this host only. Leave 8081, the admin port, so; `-api-token-file` if clients outside your network reach 8080.
- **A large catalog:** `-shard-mode hnsw` ([large catalogs](docs/RUNNING.md#large-catalogs)).
- **Alerts:** [deploy/prometheus/alerts.yml](deploy/prometheus/alerts.yml), with your own days in `BundleDataOld`, without `IngestNotApplying` if you run no Kafka.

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

### Do you need to train a model of your own?

**No. On the orders of three shops, training a sequence model as well did not bring more of the items that returning customers bought. Use the default.** The model came from [seqrec-lab](https://github.com/sHyanorn/seqrec-lab) and took the place of recserve's own vectors. Of 100 items shown to customers with two orders or more, they bought this many within 28 days that were new to them:

| | [Gifts, wholesale](https://archive.ics.uci.edu/dataset/502/online+retail+ii) | [Cosmetics](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop), by [REES46](https://rees46.com) | [Electronics](https://www.kaggle.com/datasets/mkechinov/ecommerce-purchase-history-from-electronics-store), by REES46 | Longest run on 4 CPUs |
|---|---:|---:|---:|---|
| Best sellers of 14 days | 5.81 | 2.31 | 0.46 | 6 s |
| [implicit](https://github.com/benfred/implicit), BM25 | 4.26 | 2.16 | 0.43 | 22 s |
| implicit, ALS | 4.92 | 2.33 | 0.46 | 31 s |
| Gorse | 4.68 | 2.87 | 0.45 | 87 min |
| recserve, set up as above | 6.03 | 2.57 | 0.54 | 2 min |
| recserve, the best of six settings for each shop | 6.03 | 2.89 | 0.54 | 5 min |
| recserve with the sequence model | 5.76 | 2.59 | 0.56 | 4 min, after 10 min of training on an RTX 4090 |

- **ALS, which makes recserve's own vectors, stays the default.** Against its best settings the sequence model had 0.955 times the bought items on the gifts (95% interval 0.912 to 0.998), 0.895 times on the cosmetics (0.856 to 0.935) and 1.031 times on the electronics (0.931 to 1.151). The line set before the run was 1.10 times on two shops. Among customers with one order one gain is shown, on the cosmetics and against the default settings alone: 1.087 times (1.022 to 1.155).
- **Gorse did better on the cosmetics** than recserve set up as above, by 0.29 items of 100 (0.15 to 0.44). Against recserve's best settings there no difference is shown for these customers, and with one order Gorse is still ahead, by 0.21 (0.03 to 0.39).
- **If you keep places for items to buy again,** implicit's BM25 is worth a look. Where those count too, 22.2 of its 100 items were bought on the gifts, against 19.2 with `"own":5`, and 7.8 against 7.4 on the cosmetics, with recserve's best settings there.
- **Other settings may show your customers more.** On the cosmetics one of the six had 1.125 times the bought items of the default (1.081 to 1.171). On the other two shops the default was the best. [Two commands build a bundle with it](tools/bundle/README.md#other-als-settings), and `compare-bundles` says whether to serve it, if your file has enough returning customers to tell.

These are figures of 0.3.0. On the same orders 0.4.0 had 0.993, 1.004 and 1.004 times its bought items, and no difference is shown. Gorse was given orders alone, and its ranker learns from views too. Its 87 minutes hold two runs of its pipeline, the second with the settings that it searched for after the first. Others had scored sequence models and BM25 on a part of the gifts' 28 days before. The rules were registered before the one run: [every figure](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24).

## Limits

- **Quality** was measured offline: on two Amazon categories, and for `own`, the item page and a stranger's answer on one wholesale shop, whose customers may have bought those items anyway. Only an A/B test shows what it is for your users; the gateway can run one, [of `own` too](docs/RUNNING.md#items-to-buy-again), but not of the item page or a stranger's answer, which are the same in every arm.
- **Load figures** hold for the machine they were measured on.
- **An item** that a user had only before their latest 500 events, or before the retention, can come back.
- **Through Kafka**, a request may miss an event sent just before it.
- **Valkey** persists with snapshots only. After a crash, replay the missing events from Kafka ([how](docs/RUNNING.md#replaying-the-histories-after-valkey-loses-writes)).
- **No TLS** anywhere, and no authentication on the admin API or the replicas. Keep those two inside your network, and put a proxy with TLS in front of the gateway.
- **Kubernetes:** the manifests, for kind, cover the gateways and the replicas only.

[docs/RUNNING.md](docs/RUNNING.md#limits-in-detail) gives every limit in full.

## More

- [docs/RUNNING.md](docs/RUNNING.md): images and source, replicas, Kafka and Valkey, swaps, alerts, compose, kind
- [docs/openapi.yaml](docs/openapi.yaml): the HTTP API
- [docs/FEATURES.md](docs/FEATURES.md), [docs/SPEC.md](docs/SPEC.md), [docs/DECISIONS.md](docs/DECISIONS.md): the components, the design and its reasons
- [Releases](https://github.com/sHyanorn/recserve/releases) and [CHANGELOG.md](CHANGELOG.md)

MIT license. Scripts download the datasets, under their own terms.
