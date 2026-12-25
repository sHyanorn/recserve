# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers from the shop's own orders. You build the model files, a **bundle**, from an export of the orders. The gateway, a server in Go, serves them over HTTP: send a customer's ID, get items back.

**Of 100 items shown to a supermarket's returning customers, they bought 30 within four weeks,** against 26 with [implicit](https://github.com/benfred/implicit)'s BM25, which goes by similar items; at a grocery, 8 with either ([record](docs/BENCHMARKS.md#items-to-buy-again-2026-12-24), before 0.5.0's ranker). At a wholesaler that helped choose the method: 33, against 28 for what each [bought most often](bench-results/again/order-trees.md). This takes `"own":"auto"`. Of the 30, about 1 was new to them.

**It is for** a team with a log of orders that runs its own services. Answers follow each customer's latest purchases, and go on when a replica, Valkey or Kafka fails.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** if you want a system that trains itself, reads the texts and images of items, and has a dashboard.

## Your own data

On Shopify or WooCommerce, start with [docs/SHOPS.md](docs/SHOPS.md).

You need linux/amd64 with Docker, and a directory that other users can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. No export at hand? Python 3.11 or later writes those of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/tools/bundle/sample_orders.py && python3 sample_orders.py .`

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 split orders.csv day1 --for-sale for-sale.csv --timezone Europe/Berlin
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.4.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'       # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'     # a stranger
```

`<version>` is the last line that the build prints. The gateway answers once `docker logs recserve` says `serving`. For customer 1042 of the made-up shop:

```json
{"items":[{"id":"sku-29","score":-1.3738528490066528},{"id":"sku-15","score":-1.6503826379776}, …],
 "arm":"default","ranking":"ranker","model_version":"7c8e306a301f","degraded":[],"coverage":{"shards":2,"answered":2}}
```

The best item comes first, and what the customer bought in the last year is left out. A stranger gets the best sellers of 14 days, with `"coverage":null`.

- **`--timezone`** is the zone in which your export writes its times. If it is wrong, every purchase that you also send as it happens counts twice. Leave it out only if they carry a zone or are epoch times.
- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: customer, item and time. Leave out refunded, cancelled and test orders in the shop's admin, and [take out](tools/bundle/README.md#from-one-csv) postage, manual entries and guests under a shared ID.
- **`for-sale.csv`** lists the items you still sell, without fees sold as products. Drop `--for-sale` if you still sell them all.
- **A small shop** needs some 1,000 orders. Until then show the best sellers, and to customers who come back what they bought most often.
- **This container forgets** events and items out of stock when it restarts. To go live, run [compose.yaml](#in-production).

[More](docs/RUNNING.md#from-your-orders-to-answers): what the split leaves out, what a build costs.

### If your customers buy again

Add `"own":"auto"` to the request, and the bundle picks each customer's [items to buy again](docs/RUNNING.md#items-to-buy-again). They then fill most places: for a shelf "new for you", send a second request without `own`.

### Is it better than your best sellers?

On a small shop it may not be. [These commands](tools/bundle/README.md#which-bundle-to-serve) tell on your own newest orders, before you go live.

### Events and items out of stock

Send both, and the next answer follows:

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # the whole list, in place of the last one
```

Send the same time, at the same precision, as the export will hold, or the purchase counts twice. `unknown_items` counts items that the bundle does not hold: new or mistyped.

### The next export

Build again each week, from a new export and a new list of the items for sale. An item missing from either is not recommended, and an old list brings back what you no longer sell: look at its date. A bundle kept for 14 months found [a third fewer](docs/BENCHMARKS.md#how-often-items-are-bought-together-2026-12-24) of the items that customers bought next than bundles built every 28 days.

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks the export against the last one, builds the new bundle and swaps to it. If a step fails, the old one stays; the last lines say why. In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin > weekly.log 2>&1; tail -n 8 weekly.log`. [The same by hand](docs/RUNNING.md#the-next-export-by-hand).

## In production

Run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host. It keeps the events and the items out of stock over a restart ([how](docs/RUNNING.md#kafka-and-valkey-in-docker)). There `weekly.sh` starts the gateway again, and requests fail while it loads its files, for under a second in a shop with 6,000 customers. See also the [settings](docs/RUNNING.md#production-settings) and [alerts](docs/RUNNING.md#alerts).

For an item's page, [`/v1/similar`](docs/RUNNING.md#item-pages) gives the items that go with it.

## Results

[docs/BENCHMARKS.md](docs/BENCHMARKS.md#current-state) has every run, failed ones too.

| Question | Result |
|---|---|
| Keep places for new items? | [A supermarket's](docs/BENCHMARKS.md#items-to-buy-again-2026-12-24) customers bought 23 of 100 items with `"own":5`, 4 of them new to them, and 30 with `"auto"`, 1 of them new |
| Does following the events help? | Yes: a customer's next item was among the ten in [3.2% of cases](docs/BENCHMARKS.md#m8-2026-11-14-and-15), against 2.0% without, on Amazon's Musical_Instruments |
| Is an item page better than best sellers? | [On the wholesale shop](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23) yes for the rest of the same day's order, and no for the next order |
| How many requests a second can one 4-vCPU machine answer, with p99 within 50 ms? | With the ranker of 0.5.0 [50](docs/BENCHMARKS.md#the-ranker-of-trees-in-serving-2026-12-24) with `--stream` and an event after each request; [200](docs/BENCHMARKS.md#the-ranker-of-trees-in-serving-2026-12-24) without either |
| Does it keep answering when a part fails? | Yes: with [a replica down or slow](docs/BENCHMARKS.md#m7-second-set-2026-11-12), and with [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18). Measured before 0.5.0 |
| 1,000,000 items? | [One 8-vCPU machine](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) answers 1,000 requests a second with `-shard-mode hnsw`, on a made-up catalog |
| 10,000,000 order lines? | [The weekly round](docs/RUNNING.md#large-catalogs) takes 21 minutes on 4 vCPUs and needs 32 GB of memory, on made-up orders |

### Do you need to train a model of your own?

**No.** On the orders of three shops a sequence model showed returning customers 0.90 to 1.03 times as much of what they bought next as recserve's own vectors ([every figure](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24)). Two others did better in places: Gorse on the cosmetics shop, and implicit's BM25 by 2.0% [at a grocery](docs/BENCHMARKS.md#items-to-buy-again-2026-12-24).

## Limits

- **Sales are not measured.** The figures are offline, and customers may have bought those items anyway. Only an A/B test shows what a bundle sells.
- **An item without a purchase** is never recommended: give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **Through Kafka**, a request may miss an event sent just before it. **A power cut** costs the events of the last second or two: [send them again](docs/RUNNING.md#after-a-power-cut).
- **No TLS**, and no authentication on the admin port, 8081, or the replicas: keep those inside your network, and put a proxy with TLS before the gateway.
- **Kubernetes:** the manifests, for kind, cover the gateways and the replicas only.

[In full](docs/RUNNING.md#limits-in-detail).

## More

- [docs/RUNNING.md](docs/RUNNING.md): running it, and [tools/bundle/README.md](tools/bundle/README.md): building bundles
- [docs/openapi.yaml](docs/openapi.yaml): the HTTP API
- [docs/FEATURES.md](docs/FEATURES.md), [docs/SPEC.md](docs/SPEC.md), [docs/DECISIONS.md](docs/DECISIONS.md): components, design and reasons
- [Releases](https://github.com/sHyanorn/recserve/releases), [CHANGELOG.md](CHANGELOG.md)

MIT license. Scripts download the datasets, under their own terms.
