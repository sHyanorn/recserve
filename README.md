# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers from the shop's own orders. You build the model files, a **bundle**, from an export. The gateway, a server in Go, serves them over HTTP: send a customer's ID, get items back.

**On a supermarket's past orders, of every 100 items that recserve picked for customers who came back within four weeks, they then bought 31. A list of what each customer had bought most often got 30, and [implicit](https://github.com/benfred/implicit)'s BM25, which picks similar items, 26.** At a grocery it was 9.4 against 8.2 and 8.1 ([record](docs/BENCHMARKS.md#the-ranker-of-trees-on-new-data-2026-12-25)). Most of these they had bought before.

**It is for** a team with a log of orders that runs its own services. Answers follow each customer's latest purchases, and go on, [less well](#results), when a part fails.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** for a system that trains itself, reads items' texts and images, and has a dashboard.

## Your own data

On Shopify or WooCommerce, start with [docs/SHOPS.md](docs/SHOPS.md).

You need linux/amd64 with Docker, and a directory that others can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. Python 3.11 or later writes those of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/tools/bundle/sample_orders.py && python3 sample_orders.py .`

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 split orders.csv day1 --for-sale for-sale.csv --timezone UTC
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.4.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"2000","k":10,"own":"auto"}'    # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'                 # a stranger
```

`<version>` is the last line that the build prints. The gateway answers once `docker logs recserve` says `serving`. For customer 2000 of the made-up shop:

```json
{"items":[{"id":"sku-03","score":-0.6330342702286345,"own":true}, …, {"id":"sku-19","score":-11.172929763793945}, …],
 "arm":"default","ranking":"ranker","model_version":"0ebfcd2fad9a","degraded":[],"coverage":{"shards":2,"answered":2}}
```

`"own":true` marks items the customer bought before. Send `"own":"auto"` if your customers buy the same things again, as at a grocery. Without `own` there are none from the last year ([more](docs/RUNNING.md#items-to-buy-again)). A stranger gets the best sellers of 14 days, with `"coverage":null`.

- **`--timezone`** names the zone of the times in `orders.csv`: UTC for the made-up shop, yours as `Europe/Berlin`. With a wrong one a purchase that you also send as it happens counts twice. Drop it if the times carry a zone.
- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: customer, item and time. Leave out refunded, cancelled and test orders in the shop's admin, and [take out](tools/bundle/README.md#from-one-csv) postage, manual entries and shared guest IDs.
- **`for-sale.csv`** lists the items you still sell, without fees sold as products. Drop `--for-sale` if you sell them all.
- **A small shop** needs a few hundred to 1,000 orders; the split says how many. Until then show best sellers, or what each customer bought most often.
- **The build** takes under a minute and 1 GB of memory for 380,000 rows. Copy its options and `Shop` unchanged ([what they do](docs/RUNNING.md#from-your-orders-to-answers)).
- **A restart forgets** events and items out of stock. To go live, run [compose.yaml](#in-production).

### Is it better than your best sellers?

It was at three shops, whose earlier orders helped choose the method: of 100 items new to them, customers with several orders bought 7.6 (wholesale), 2.6 (cosmetics) and 0.55 (electronics), against 5.8, 2.3 and 0.46 of the best sellers ([record](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24), with an older ranker). [Count at yours](tools/bundle/README.md#which-bundle-to-serve); a small shop often gets no clear answer.

### Events and items out of stock

Send each purchase and what ran out, and the next answer follows:

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # the whole list, in place of the last one
```

Send the time as the export will hold it, to the same precision, or the purchase counts twice. `unknown_items` counts items that the bundle lacks: new or mistyped.

### The next export

Build again each week, from a new export and a new list of items for sale. An item missing from either is not recommended, and an old list brings back what you no longer sell.

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone UTC
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks the export against the last one, builds the bundle and swaps to it. If a step fails, the old one stays, and the last lines say why. In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin 2>&1 | tee weekly.log | tail -n 10`. [The same by hand](docs/RUNNING.md#the-next-export-by-hand).

## In production

Run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host. It keeps events and items out of stock over a restart ([how](docs/RUNNING.md#kafka-and-valkey-in-docker)). There `weekly.sh` restarts the gateway, and requests fail while it loads: about a second with 6,000 customers. See the [settings](docs/RUNNING.md#production-settings) and [alerts](docs/RUNNING.md#alerts).

For an item's page, [`/v1/similar`](docs/RUNNING.md#item-pages) gives what goes with it.

## Results

[Every run](docs/BENCHMARKS.md#current-state).

| Question | Result |
|---|---|
| Better than what each bought most often? | Somewhat: 4% at the supermarket (X5, 30.7 of 100 items against 29.5), 15% at the grocery (Ta-Feng, 9.4 against 8.2), [compared](docs/BENCHMARKS.md#the-ranker-of-trees-on-new-data-2026-12-25) after the results were known. The supermarket's customers had no part in choosing the method; the grocery's orders had been read before. At the [three shops](bench-results/again/order-trees.md) used to choose it, customers with several orders bought 33 against 28 (wholesale, `uci`), 8.0 against 6.7 (cosmetics) and 1.7 either way (electronics) |
| Keep half of the places for new items, with `"own":5`? | Only to show new items: [the supermarket's](docs/BENCHMARKS.md#the-ranker-of-trees-on-new-data-2026-12-25) customers bought 24 of 100, about 4 new to them; with `"auto"` 31, about 1 new ([new ones counted](docs/BENCHMARKS.md#items-to-buy-again-2026-12-24) with an older ranker) |
| Does following the events help? | On Amazon's Musical_Instruments, yes: the next item was among the ten in [3.2% of cases](docs/BENCHMARKS.md#m8-2026-11-14-and-15), against 2.4% with weekly bundles alone. On Video_Games, no: 3.8% either way |
| Is an item page better than best sellers? | [At the wholesaler](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23) yes for the rest of the day's order: 12.5 of 100 items bought, against 9.7. For the next purchase no: 5.0 against 7.7 |
| How many requests a second can one 4-vCPU machine answer, with p99 within 50 ms and at most 1% of the answers lacking a part? | [1,100](docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) without `--stream`, 550 with it and an event after each request, in a shop with 25,612 items |
| Does it keep answering when a part fails? | Yes. With [a replica killed](docs/BENCHMARKS.md#m7-second-set-2026-11-12) no answer was worse; with both replicas of a shard slowed by 50 ms, 62% lacked its items. With [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) 99.9% did not know the customer's history. With Kafka down new purchases are refused |
| How large a shop? | Made up: [1,000,000 items](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) at 1,000 requests a second on 8 vCPUs with `-shard-mode hnsw`; [10,000,000 order lines](docs/RUNNING.md#large-catalogs) in a weekly round of 21 minutes with 32 GB of memory |

### Should you train a sequence model besides?

**No.** At three shops, with recserve 0.3.0, [such a model](https://github.com/sHyanorn/seqrec-lab) found no more than the default, except 1.09 times as much for the cosmetics shop's customers with one order. Gorse beat recserve there ([figures](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24)).

## Limits

- **Sales are not measured:** customers may have bought those items anyway. Only an A/B test tells.
- **An item without a purchase** is never recommended: give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **A power cut** costs the last second or two of events: [send them again](docs/RUNNING.md#after-a-power-cut).
- **No TLS**, and no authentication on the admin port, 8081, or the replicas: keep both inside your network, and the gateway behind a TLS proxy.
- **Kubernetes:** the manifests, for kind, cover gateways and replicas only.

[All limits](docs/RUNNING.md#limits-in-detail).

## More

- [Running it](docs/RUNNING.md), [building bundles](tools/bundle/README.md), [the HTTP API](docs/openapi.yaml)
- [Components](docs/FEATURES.md), [design](docs/SPEC.md), [reasons](docs/DECISIONS.md)
- [Releases](https://github.com/sHyanorn/recserve/releases), [CHANGELOG.md](CHANGELOG.md)

MIT license. The datasets have their own terms.
