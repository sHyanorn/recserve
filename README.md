# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers from the shop's own orders. You build the model files, a **bundle**, from an export. The gateway, a server in Go, serves them over HTTP: send a customer's ID, get items back.

**Offline, on orders that had no part in choosing the method, customers at three Amazon categories bought 8% to 16% more of the new items that recserve picked than of those of the best of three simple methods (counting reviews as orders), and at a fourth, sports, as many. At a supermarket [BM25](https://github.com/benfred/implicit) finds 0.4% more new items than recserve, and at a grocery, on orders used before, 20% more.** A small shop starts with a [simple list](#your-own-data).

| Of 100 items shown, bought | recserve | best simple method | over it, 95% interval | best sellers |
|---|---:|---|---|---:|
| Supermarket, four weeks | 31.4 | own list, 31.4 | -0.1% (-0.2% to +0.0%) | 19.0 |
| Supermarket, new items | 8.32 | BM25, 8.36 | -0.4% (-0.6% to -0.1%) | 7.94 |
| Amazon health, new items, next review | 0.235 | weighed BM25, 0.203 | +16% | 0.111 |
| Amazon groceries | 0.332 | weighed BM25, 0.292 | +14% (+11% to +16%) | 0.132 |
| Amazon sports | 0.224 | weighed BM25, 0.225 | -0.5% (-3.6% to +2.7%) | 0.128 |
| Amazon pets | 0.307 | weighed BM25, 0.285 | +8% | 0.129 |
| Grocery (orders used before), four weeks | 9.77 | own list, 9.42 | +3.7% (+2.8% to +4.7%) | 3.4 |
| Grocery (orders used before), new items | 2.65 | BM25, 3.19 | -17% (-19% to -14%) | 2.24 |

The intervals are for other customers of the same shops and weeks. In other months and at other shops the lead can differ by more, so [ask on your own orders](tools/bundle/README.md#which-bundle-to-serve).

The weighed BM25 has [recent purchases and sales weighed more](bench-results/partners/loss.md#older-purchases-that-count-for-less-and-what-sells-now). The own list, the best of three, ranks what the customer buys most and others buy again. The [rule](docs/BENCHMARKS.md#the-lists-of-060-on-orders-nobody-had-read-2026-12-28) was written beforehand, for 0.6.0. The Amazon rows are [0.6.1's](docs/BENCHMARKS.md#what-the-rule-of-seven-costs-2026-12-31), which finds as much as 0.6.0 at the supermarket. The grocery was not counted again.

**Where a simple method is ahead for certain:** at the supermarket BM25 for new items, also for customers with several orders alone (0.4% each), and the own list for customers with several orders (0.2%). In small shops of one marketplace, `megamarket`, `"own":"auto"` finds 8% to 25% fewer right items than the [simple list](#your-own-data), and `"own":10` is level with it, or 1.4% behind where 50 or more customers bought again. At the other, `marketplace`, `"auto"` finds 2% to 4% more. Of new items the best sellers find 2% more at two of six sizes of small shops.

**New items need a second request,** without `own`: of the supermarket's 31.4 only 1.7 are new to the customer.

**It is for** teams that log orders and run their own services.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** for a system that trains itself, reads items' texts and images, and has a dashboard.

**Do your item pages show `/v1/similar` of 0.2.0 to 0.5.0?** They can show everybody what else the few buyers of an item bought. 0.6.0 shows only what at least five customers bought with it, and fills the page with best sellers, which in a small shop can still come from one order. [Upgrade with a round](docs/RUNNING.md#from-050), then clear your cached pages. Until then [take it off your pages](docs/RUNNING.md#item-pages).

**Do your pages ask `/v1/recommend` of 0.6.0 or before for a customer?** Then that customer can learn what another one bought: whoever orders a product that only one or two others bought is shown mostly what those others bought, though no name. 0.6.1 reads of a customer's purchases only what at least seven customers bought. [Run a round with it today](docs/RUNNING.md#from-060-to-061). A list can [still tell something](docs/RUNNING.md#what-a-list-tells-of-another-customer).

## Your own data

On Shopify or WooCommerce, start with [docs/SHOPS.md](docs/SHOPS.md).

You need linux/amd64 with Docker, and a directory that others can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. Python 3.11 or later writes those of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/tools/bundle/sample_orders.py && python3 sample_orders.py .`

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 split orders.csv day1 --for-sale for-sale.csv --timezone UTC
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.6.0 \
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

`"own":true` marks items the customer bought before. Send `"own":"auto"` if your customers buy the same things again, or [a number](docs/RUNNING.md#items-to-buy-again) in a small shop. Without `own`, items bought in the last year are left out ([more](docs/RUNNING.md#items-to-buy-again)). A stranger gets the best sellers of 14 days.

- **`--timezone`** names the zone of the times in `orders.csv`: UTC for the made-up shop, yours as `Europe/Berlin`. With a wrong one a purchase that you also send as it happens counts twice. Drop it if the times carry a zone.
- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: customer, item and time, as `customer_id`, `sku` and `created_at`. Leave out unpaid, refunded, cancelled and test orders in the shop's admin, and [take out](tools/bundle/README.md#from-one-csv) postage, manual entries and shared guest IDs.
- **`for-sale.csv`** lists the items you still sell, without fees sold as products. Drop `--for-sale` if you sell them all. With a column `categories` a page can ask for [one category](docs/RUNNING.md#category-pages).
- **A small shop** starts with a simple list: what a customer bought most often, ties by current sales, then best sellers. In 1,399 shops of 200 to 3,200 customers, cut from two marketplaces, recserve's `"own":10` finds as much, or up to 3.5% more ([record](docs/BENCHMARKS.md#what-the-rule-of-seven-costs-2026-12-31)). A shop can build from 500 to 1,000 orders on, and then [count on its own orders](tools/bundle/README.md#which-bundle-to-serve) whether recserve's new items beat the best sellers.
- **The build** takes under a minute and 1 GB RAM for 380,000 rows. Copy its options and `Shop` unchanged ([what they do](docs/RUNNING.md#from-your-orders-to-answers)).
- **A restart forgets** events and items out of stock. To go live, run [compose.yaml](#in-production).

### Events and items out of stock

Send each purchase once it is paid, and what ran out, and the next answer follows:

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # the whole list, in place of the last one
```

Send the order's own time, as the export will hold it, to the same precision, or the purchase counts twice.

### The next export

Build again each week, from a new export and list of items for sale. An old list brings back what you no longer sell.

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone UTC
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks the export against the last one, builds the bundle and swaps to it. If a step fails, the old one stays, and the last lines say why. Else they show [what the new lists are like](docs/RUNNING.md#the-last-lines-of-a-round). In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin 2>&1 | tee weekly.log | tail -n 25`.

## In production

Run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host. [Events and stock](docs/RUNNING.md#kafka-and-valkey-in-docker) survive a restart. There `weekly.sh` restarts the gateway, and requests fail while it loads: [4 to 5 seconds](bench-results/outages/weekly.txt) with 700,000 order lines, longer with more. See the [settings](docs/RUNNING.md#production-settings) and [alerts](docs/RUNNING.md#alerts).

## Results

[Every run](docs/BENCHMARKS.md#current-state).

| Question | Result |
|---|---|
| Better than the best of [three lists](bench-results/rankers/own-lists.md) of a customer's own purchases? | Level at the supermarket (X5), [3.7% better](bench-results/rankers/first-table.md#the-grocery-with-060) at the grocery (Ta-Feng). At three shops used to choose the method 0.5.0 was [2.5% to 5.5% better](docs/BENCHMARKS.md#the-ranker-of-trees-on-new-data-2026-12-25) |
| Does following the events help? | On Amazon's Musical_Instruments, yes: the next item was among the ten in [3.2%](docs/BENCHMARKS.md#m8-2026-11-14-and-15), against 2.4% with weekly bundles. On Video_Games, no: 3.8% either way |
| Is an [item page](docs/RUNNING.md#item-pages), `/v1/similar`, better than best sellers? | [At the wholesaler](docs/BENCHMARKS.md#item-pages-that-five-customers-stand-behind-2026-12-31) yes for the rest of the day's order: 16.0 of 100 bought, against 9.8. For the next purchase it is level, 7.5 against 7.6. In a small shop most item pages may be best sellers alone |
| Requests a second on one 4-vCPU machine, p99 within 50 ms, at most 1% of answers lacking a part? | [1,100](docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) without `--stream`, 550 with it and an event after each request, for 25,612 items |
| Does it answer when a part fails? | With [one of a shard's two replicas killed](docs/BENCHMARKS.md#m7-second-set-2026-11-12) 1 of 49,500 answers lacked items. With [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) 99.9% did not know the customer's history. With Kafka down new purchases are refused |
| How large a shop? | Made up: [1,000,000 items](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) at 1,000 requests a second on 8 vCPUs; [10,000,000 order lines](docs/RUNNING.md#large-catalogs) in a weekly round of 21 minutes with 32 GB |
| Train a [sequence model](https://github.com/sHyanorn/seqrec-lab) besides? | No. At three shops only the cosmetics shop's customers with one order gained, by 9%. There Gorse beat recserve ([figures](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24), 0.3.0) |

**For those who run 0.5.0:** how many more right items 0.6.0 finds ([every set](bench-results/candidate-060/each-set.md)), with 95% intervals and certain losses in bold. Small shops are cut from two marketplaces, and the rule judged the mean of both: without `own` it is -1.0%, +0.6% and +2.0% in the three groups, and none of these is a certain loss. At `marketplace` alone two are, of 1.2% and 0.7%. Shops that sell to traders were not judged. **0.6.1 finds less than 0.6.0** at Amazon, by 3% to 12%, and in some small shops ([every one](docs/RUNNING.md#what-becomes-of-your-lists)), since its lists [read only what seven customers bought](docs/RUNNING.md#what-a-list-tells-of-another-customer).

| | new items | all, `"own":"auto"` | new ones of these |
|---|---|---|---|
| Supermarket | +6.0% (+5.6% to +6.5%) | +1.9% (+1.9% to +2.0%) | **-1.3%** (-2.3% to -0.3%) |
| Amazon health | +7.2% (+4.7% to +9.7%) | | |
| Amazon sports | +11.7% (+8.6% to +14.9%) | | |
| Amazon pets | +10.0% (+7.4% to +12.6%) | | |
| Amazon groceries | +11.2% (+8.4% to +14.0%) | | |
| `marketplace`, 1 to 9 customers bought again | **-1.2%** (-2.4% to -0.2%) | +6.1% (+4.5% to +7.7%) | **-5.9%** (-7.1% to -4.7%) |
| `marketplace`, 10 to 49 | **-0.7%** (-1.0% to -0.3%) | +2.2% (+1.6% to +2.8%) | **-3.7%** (-4.2% to -3.2%) |
| `marketplace`, 50 or more | +0.1% (-0.4% to +0.6%) | -0.0% (-0.5% to +0.4%) | +0.2% (-0.3% to +0.8%) |
| `megamarket`, 1 to 9 customers bought again | -0.7% (-4.8% to +3.1%) | +9.2% (+7.0% to +11.7%) | **-7.0%** (-10.6% to -3.4%) |
| `megamarket`, 10 to 49 | +1.8% (+0.7% to +3.1%) | +1.4% (+1.0% to +1.7%) | **-2.2%** (-3.7% to -0.5%) |
| `megamarket`, 50 or more | +3.9% (+1.8% to +6.1%) | -0.3% (-0.8% to +0.1%) | +6.4% (+2.7% to +10.2%) |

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
