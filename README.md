# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers from the shop's own orders. You build the model files, a **bundle**, from an export. The gateway, a server in Go, serves them over HTTP: send a customer's ID, get items back.

**Offline, recserve comes close to whichever simple method is best at a shop, except for new items at a grocery.** At two Amazon categories, where customers rarely buy an item twice, its picks were bought 1.6 times as often as the best sellers (counting reviews as orders), and as often as those of a [BM25](bench-results/rankers/own-lists.md#the-same-with-a-bm25-that-weighs-recent-purchases-and-sales-more) that weighs recent purchases and sales more. At a supermarket and a grocery it comes within 3% of a [list](bench-results/rankers/own-lists.md) of the customer's own items, but [implicit](https://github.com/benfred/implicit)'s BM25 finds 5% and 23% more new ones. Under about 10 order lines per item, start with a [simple list](#your-own-data).

| Of 100 items shown, bought | recserve | best sellers | BM25 | own list |
|---|---:|---:|---:|---:|
| Supermarket, four weeks | 30.7 | 18.9 | 26.5 | 31.1 |
| Supermarket, new items only | 7.8 | 7.7 | 8.1 | – |
| Grocery, four weeks | 9.4 | 3.4 | 8.1 | 9.4 |
| Grocery, new items only | 2.6 | 2.2 | 3.2 | – |
| Amazon, new items, next review | 0.234 | 0.145 | 0.191 | – |

**New items need a second request,** without `own`: of the supermarket's 30.7 only 1.5 are new to the customer ([record](docs/BENCHMARKS.md#the-ranker-of-trees-on-new-data-2026-12-25)). With recent purchases and sales weighed more, BM25 has 0.233 at Amazon.

**It is for** teams that log orders and run their own services.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** for a system that trains itself, reads items' texts and images, and has a dashboard.

**If your item pages show `/v1/similar`, take it off them now.** In 0.2.0 to 0.5.0 the page of an item that only a few customers bought can show everybody what else these customers bought, and no setting prevents it. Until 0.6.0 ask for the best sellers there, `/v1/recommend` with a customer ID that nobody has: `{"user_id":"item-page","k":10,"exclude":["sku-07"]}`, `sku-07` being the page's item. Then clear your cached pages, and let nobody outside your shop reach the gateway without a [token](docs/RUNNING.md#a-token-on-the-api), since it goes on answering `/v1/similar`.

**If your pages ask `/v1/recommend` for a customer, that customer can learn what another one bought.** Whoever orders a product that only one or two others bought is then shown mostly what those others bought. With three to five others it is less, but still so. No name is shown, but somebody who knows that a friend has the product learns what else the friend bought. No version mends this yet. If you sell what people keep to themselves, leave those products out of the file that you give `--for-sale` and build again, today and each week, and clear your cached pages. Once the new bundle serves, nobody is shown these products, and an order for one changes no list. If the split stops because the file lacks a fifth of what sells, add `--whole-list`.

## Your own data

On Shopify or WooCommerce, start with [docs/SHOPS.md](docs/SHOPS.md).

You need linux/amd64 with Docker, and a directory that others can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. Python 3.11 or later writes those of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.5.0/tools/bundle/sample_orders.py && python3 sample_orders.py .`

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 split orders.csv day1 --for-sale for-sale.csv --timezone UTC
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.5.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"2000","k":10,"own":"auto"}'    # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'                 # a stranger
```

`<version>` is the build's last line. The gateway answers once `docker logs recserve` says `serving`. For customer 2000 of the made-up shop, though your scores will differ:

```json
{"items":[{"id":"sku-03","score":-0.6330342702286345,"own":true}, …, {"id":"sku-19","score":-11.172929763793945}, …],
 "arm":"default","ranking":"ranker","model_version":"0ebfcd2fad9a","degraded":[],"coverage":{"shards":2,"answered":2}}
```

`"own":true` marks items the customer bought before. Send `"own":"auto"` if your customers buy the same things again. Without `own`, items bought in the last year are left out ([more](docs/RUNNING.md#items-to-buy-again)). A stranger gets the best sellers of 14 days.

- **`--timezone`** names the zone of the times in `orders.csv`: UTC for the made-up shop, yours as `Europe/Berlin`. With a wrong one a purchase that you also send as it happens counts twice. Drop it if the times carry a zone.
- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: customer, item and time, as `customer_id`, `sku` and `created_at`. Leave out refunded, cancelled and test orders in the shop's admin, and [take out](tools/bundle/README.md#from-one-csv) postage, manual entries and shared guest IDs.
- **`for-sale.csv`** lists the items you still sell, without fees sold as products. Drop `--for-sale` if you sell them all.
- **A small shop** can build from 500 to 1,000 orders on. The split prints rows and items: under about 10 rows per item start with a simple list: what a customer bought most often, ties by current sales, then best sellers. Above that, offline, `"own":"auto"` found from 2.9% fewer to 6.4% more right items than it at five shops ([record](bench-results/small-shops/from-050.md)).
- **The build** takes under a minute and 1 GB RAM for 380,000 rows. Copy its options and `Shop` unchanged ([what they do](docs/RUNNING.md#from-your-orders-to-answers)).
- **A restart forgets** events and items out of stock. To go live, run [compose.yaml](#in-production).

### Events and items out of stock

Send each purchase and what ran out, and the next answer follows:

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # the whole list, in place of the last one
```

Send the time as the export will hold it, to the same precision, or the purchase counts twice.

### The next export

Build again each week, from a new export and list of items for sale. An old list brings back what you no longer sell.

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.5.0/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone UTC
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks the export against the last one, builds the bundle and swaps to it. If a step fails, the old one stays, and the last lines say why. In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin 2>&1 | tee weekly.log | tail -n 10`.

## In production

Run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host. [Events and stock](docs/RUNNING.md#kafka-and-valkey-in-docker) survive a restart. There `weekly.sh` restarts the gateway, and requests fail while it loads: [4 to 5 seconds](bench-results/outages/weekly.txt) with 700,000 order lines, longer with more. See the [settings](docs/RUNNING.md#production-settings) and [alerts](docs/RUNNING.md#alerts).

## Results

[Every run](docs/BENCHMARKS.md#current-state).

| Question | Result |
|---|---|
| Better than a [simple list](bench-results/rankers/own-lists.md) of a customer's purchases? | Not at the supermarket (X5) or the grocery (Ta-Feng, whose orders had been used before). The list above goes by times bought × the share of the item's buyers who bought it again; if older purchases count less it gets 31.5 and 9.4. At three shops used to choose the method recserve is 2.5% to 5.5% above the best list |
| Better than best sellers elsewhere? | At those three: of 100 new items, customers with several orders bought 7.6 (wholesale), 2.6 (cosmetics) and 0.55 (electronics), against 5.8, 2.3 and 0.46 ([record](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24), older ranker). [Count at yours](tools/bundle/README.md#which-bundle-to-serve) |
| Does following the events help? | On Amazon's Musical_Instruments, yes: the next item was among the ten in [3.2%](docs/BENCHMARKS.md#m8-2026-11-14-and-15), against 2.4% with weekly bundles. On Video_Games, no: 3.8% either way |
| Is an [item page](docs/RUNNING.md#item-pages), `/v1/similar`, better than best sellers? | [At the wholesaler](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23) yes for the rest of the day's order: 12.5 of 100 bought, against 9.7. For the next purchase no: 5.0 against 7.7 |
| Requests a second on one 4-vCPU machine, p99 within 50 ms, at most 1% of answers lacking a part? | [1,100](docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) without `--stream`, 550 with it and an event after each request, for 25,612 items |
| Does it answer when a part fails? | With [one of a shard's two replicas killed](docs/BENCHMARKS.md#m7-second-set-2026-11-12) 1 of 49,500 answers lacked items. With [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) 99.9% did not know the customer's history. With Kafka down new purchases are refused |
| How large a shop? | Made up: [1,000,000 items](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) at 1,000 requests a second on 8 vCPUs; [10,000,000 order lines](docs/RUNNING.md#large-catalogs) in a weekly round of 21 minutes with 32 GB |
| Train a [sequence model](https://github.com/sHyanorn/seqrec-lab) besides? | No. At three shops only the cosmetics shop's customers with one order gained, by 9%. There Gorse beat recserve ([figures](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24), 0.3.0) |

## Limits

- **Sales are not measured:** customers may have bought those items anyway. Only an A/B test tells.
- **An item without a purchase** is never recommended: give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **A power cut** costs the last second or two of events: [send them again](docs/RUNNING.md#after-a-power-cut).
- **No TLS**, and no authentication on the admin port, 8081, or the replicas: keep both inside your network, and the gateway behind a TLS proxy.

[All limits](docs/RUNNING.md#limits-in-detail).

## More

- [Running it](docs/RUNNING.md), [building bundles](tools/bundle/README.md), [the HTTP API](docs/openapi.yaml)
- [Components](docs/FEATURES.md), [design](docs/SPEC.md), [reasons](docs/DECISIONS.md)
- [Releases](https://github.com/sHyanorn/recserve/releases), [CHANGELOG.md](CHANGELOG.md)

MIT license. The datasets have their own terms.
