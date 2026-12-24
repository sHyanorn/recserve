# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items from your shop's own orders. You build a **bundle**, the model files, from an export of the orders. The gateway, a server in Go, serves it over HTTP: send a customer's ID and get items back, ranked from their latest events. Each week a new bundle takes the old one's place without a restart.

**It is for** a team that has a log of orders and runs its own services. It answers within deadlines and keeps answering when a replica, Valkey or Kafka fails. Each answer names what was skipped.

**It leaves out what a customer already has.** If your customers buy again, [`own` in a request](docs/RUNNING.md#items-to-buy-again) gives some of the places to those items.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** if you want a system that trains itself, can use the texts and images of items, and has a dashboard.

## Your own data

Export the orders of the last two or three years as one CSV with a header and a row per item bought: the customer, the item and the time. [Take out first](tools/bundle/README.md#from-one-csv) postage, manual entries, guests under a shared ID and cancellations without a negative `Quantity`. List the items you still sell in a second CSV, or leave out `--for-sale` if you sell them all. For a shop on Shopify or WooCommerce, [docs/SHOPS.md](docs/SHOPS.md) leads from the admin's export button to the first answer.

In a directory with the two files that other users can read (`chmod 755 .`), on linux/amd64 with Docker:

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.3.0 split orders.csv day1 --for-sale for-sale.csv
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.3.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.3.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'       # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'     # a stranger
```

The build's last line is the `<version>`. The gateway answers once `docker logs recserve` says `serving`. A returning customer's answer has a `coverage`; a stranger's has `"coverage":null` and holds the best sellers of the last 14 days. A restart of this container loses the events sent to it and the items out of stock: a shop that goes live runs [deploy/compose.yaml](#in-production).

[docs/RUNNING.md](docs/RUNNING.md#from-your-orders-to-answers) has what the split leaves out, what a build costs, and the same from source or on public data.

### Is it better than your best sellers?

Ask before you go live. The bundle above has learned from all of your orders, so [three commands](tools/bundle/README.md#which-bundle-to-serve) build one that has not seen the newest tenth of them and count what customers then bought: of the ten items shown to each, and of ten best sellers. They say that the bundle beats the best sellers, that it does worse, or that the file cannot tell, and what you can do today if it does not beat them.

### Events and items out of stock

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # no answer holds these two from now on
```

An event counts from the next answer on. Give it the time that its row in the export will have, to the unit: if the export writes whole seconds, send whole seconds. With another time the purchase counts twice. `unknown_items` in both answers counts the items that the bundle does not hold: new ones, or mistyped ones.

### The next export

An item in none of the files is never recommended, so build again each week, with the new list of the items for sale as well: the split leaves out what the list does not name. Offline, on two Amazon categories, bundles built every 28 days held the item that a customer took next in 3.1% of the answers, and one kept for 14 months in 1.8% ([record](docs/BENCHMARKS.md#a-bundle-of-every-order-2026-12-23)).

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/main/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script splits, checks that the orders of the last export are in the new one, builds, loads the files, swaps, and writes into `.env` what a restart must name. A gateway of `deploy/compose.yaml` is then started again to check it. It stops before the swap if a step fails, or if the export lacks a tenth of the last one's orders or writes customers, items or times another way, swaps back if the swap has a `warning`, and says which bundle is served. In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv > weekly.log 2>&1; tail -n 6 weekly.log`. [The same by hand](docs/RUNNING.md#the-next-export-by-hand).

## In production

[deploy/compose.yaml](deploy/compose.yaml) runs a gateway, ingest, Kafka and Valkey on one host from the same images, and keeps events and the items out of stock over a restart ([five commands](docs/RUNNING.md#kafka-and-valkey-in-docker)). Keep the admin port, 8081, on this host. [docs/RUNNING.md](docs/RUNNING.md#production-settings) explains each setting: retention, memory, a token on the API, large catalogs and [alerts](docs/RUNNING.md#alerts).

For an item's page, [`/v1/similar`](docs/RUNNING.md#item-pages) gives the items that go with it.

## Results

[docs/BENCHMARKS.md](docs/BENCHMARKS.md#current-state) has every run, failed ones too.

| Question | Result |
|---|---|
| Does following the events improve the recommendations? | recall@10 0.0317 with them, 0.0200 with the bundle alone; offline, on Amazon's Musical_Instruments, in a test registered before its [one run](docs/BENCHMARKS.md#m8-2026-11-14-and-15) |
| Is an item page better than best sellers? | For what is bought the same day, yes: 12.5% of the items shown against 9.7%, offline, on [one wholesale shop](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23). For the next order, no |
| How many requests a second can one 4-vCPU machine answer, with p99 within 50 ms? | 50 when [an event follows each](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18), with a bundle as above; [550](docs/BENCHMARKS.md#load-sweep-replay-with-the-cache-off-headline-550-requestss) without events and without `--stream` |
| Does it keep answering when a part fails? | At 275 requests a second it stays within its limits with a replica killed or paused, with slow or hanging searches, and, since a fix, with [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18). [Earlier sets](docs/BENCHMARKS.md#m7-second-set-2026-11-12) missed three of these, and a paused ingest was not judged |
| 1,000,000 items? | 1,000 requests a second with `-shard-mode hnsw`, p90 at most 6.45 ms on [three 8-vCPU machines](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) |

## Limits

- **Quality** was measured offline, on four Amazon categories and one wholesale shop. On a small shop the answers may not beat a list of best sellers, so [ask](#is-it-better-than-your-best-sellers). Customers may have bought those items anyway: only an A/B test shows what a bundle sells.
- **An item without a purchase** is never recommended: give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **An item** that a customer had only before their latest 500 events, or before the retention, can come back.
- **Through Kafka**, a request may miss an event sent just before it. **Valkey** can lose the last second or two in a power cut ([replay](docs/RUNNING.md#replaying-the-histories-after-valkey-loses-writes)).
- **No TLS**, and no authentication on the admin API or the replicas: keep those inside your network, and a proxy with TLS in front of the gateway.
- **Kubernetes:** the manifests, for kind, cover the gateways and the replicas only.

[docs/RUNNING.md](docs/RUNNING.md#limits-in-detail) gives every limit in full.

## More

- [docs/RUNNING.md](docs/RUNNING.md) and [tools/bundle/README.md](tools/bundle/README.md): running it, and building bundles, with a model of your own too
- [docs/openapi.yaml](docs/openapi.yaml): the HTTP API
- [docs/FEATURES.md](docs/FEATURES.md), [docs/SPEC.md](docs/SPEC.md), [docs/DECISIONS.md](docs/DECISIONS.md): the components, the design and its reasons
- [Releases](https://github.com/sHyanorn/recserve/releases) and [CHANGELOG.md](CHANGELOG.md)

MIT license. Scripts download the datasets, under their own terms.
