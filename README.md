# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers. It learns from the shop's own orders and runs on the shop's own machine. You build its model files, a **bundle**, from an export. The gateway, a server in Go, serves them over HTTP: send a customer's ID, get items back.

**Is it for your shop?** You need a linux/amd64 machine with Docker, and somebody who works in a terminal.

| Your shop | What to do |
|---|---|
| WooCommerce | Go by [docs/SHOPS.md](docs/SHOPS.md): two exports, a few commands, and a plugin that shows the products on the page |
| Shopify | The same page, but somebody must write the part that shows them |
| any other that logs its orders | Go by [Your own data](#your-own-data) |
| under 500 to 1,000 orders in all | Wait, and show your best sellers. With 60 orders a week 1,000 take four months |

A shop with 5,000 orders a week does the same as one with 60. Only a [small one](#your-own-data) shows two shelves in place of one list: items new to the customer, and what they buy most often. The build says if yours is small.

**Each week you run one command,** with new exports of the orders and the products: `bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin`. If the shop sends its purchases as they happen, `bash weekly.sh` alone does in [three weeks of four](#in-production).

**Take [Gorse](https://github.com/gorse-io/gorse) instead** for a system that trains itself, reads items' texts and images, and has a dashboard.

## What it finds

Offline, on orders that nobody here had read but for the grocery's:

| Of 100 items shown, bought | recserve | best simple method | over it, 95% interval | best sellers |
|---|---:|---|---|---:|
| Supermarket, four weeks | 31.4 | own list, 31.4 | -0.1% (-0.2% to +0.0%) | 19.0 |
| Supermarket, items new to the customer | 8.32 | BM25, 8.36 | -0.4% (-0.6% to -0.1%) | 7.94 |
| Amazon health, new items, next review | 0.246 | weighed BM25, 0.203 | +21% (+19% to +23%) | 0.111 |
| Amazon groceries | 0.344 | weighed BM25, 0.292 | +18% (+15% to +21%) | 0.132 |
| Amazon sports | 0.252 | weighed BM25, 0.225 | +12% (+9% to +16%) | 0.128 |
| Amazon pets | 0.318 | weighed BM25, 0.285 | +11% (+9% to +14%) | 0.129 |
| Grocery (orders used before), four weeks | 9.77 | own list, 9.42 | +3.7% (+2.8% to +4.7%) | 3.4 |
| Grocery (orders used before), new items | 2.65 | BM25, 3.19 | -17% (-19% to -14%) | 2.24 |

The intervals are for other customers of the same shops and weeks. In other months and at other shops the lead can differ by more, so [ask on your own orders](tools/bundle/README.md#which-bundle-to-serve).

The weighed [BM25](https://github.com/benfred/implicit) has [recent purchases and sales weighed more](bench-results/partners/loss.md#older-purchases-that-count-for-less-and-what-sells-now). The own list, the best of three, ranks what the customer buys most and others buy again. The [rule](docs/BENCHMARKS.md#the-lists-of-060-on-orders-nobody-had-read-2026-12-28) was written beforehand.

**In small shops,** cut from two marketplaces, it helps with new items. Where the build says that fewer than 10 customers could teach the ranker, 0.7.0 finds 24% to 56% more right ones than the best sellers, on orders used before ([record](bench-results/small-shops/check-2.md)). On unread orders 0.6.0 had found 18% fewer where 1 to 9 customers bought again, and of all items 1.6% fewer than a simple list. In one list for both, 0.7.0 finds 2% to 5% more than that list at one marketplace and 3% to 5% fewer at the other ([record](bench-results/small-shops/placed.md)).

**New items need a second request,** without `own`: of the supermarket's 31.4 only 1.7 are new. With `"own":"auto"` it gets 1.3% fewer right new items than 0.5.0, and small shops 2.9% to 6.4% ([more](docs/RUNNING.md#what-changes-in-the-lists)). No shop that sells to traders was judged.

**Do your item pages show `/v1/similar` of 0.2.0 to 0.5.0?** They can show everybody what else the few buyers of an item bought. 0.6.0 shows only what at least five customers bought with it, and fills the page with best sellers, which in a small shop can still come from one order. Change the gateway, then clear your cached pages. Until you can, [take it off your pages](docs/RUNNING.md#item-pages).

**If your pages ask `/v1/recommend` for a customer, that customer can learn what another one bought.** Whoever orders a product that only one or two others bought is then shown mostly what those others bought, though no name. No version mends this yet. If you sell what people keep to themselves, [leave those products out](docs/SHOPS.md#products-that-people-keep-to-themselves) of the list for sale, each week.

## Your own data

On Shopify or WooCommerce go by [docs/SHOPS.md](docs/SHOPS.md) in place of this. You need a directory that others can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. Python 3.11 or later writes those of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/tools/bundle/sample_orders.py && python3 sample_orders.py .`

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

`"own":true` marks items the customer bought before. Send `"own":"auto"` if your customers buy the same things again and your shop is not [small](#your-own-data). Without `own`, items in the customer's latest 500 order lines of a year are left out ([more](docs/RUNNING.md#items-to-buy-again)). A stranger gets the best sellers of 14 days.

- **`--timezone`** names the zone of the times in `orders.csv`: UTC for the made-up shop, yours as `Europe/Berlin`. With a wrong one a purchase that you also send as it happens counts twice. Drop it if the times carry a zone.
- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: customer, item and time, as `customer_id`, `sku` and `created_at`. Leave out refunded, cancelled and test orders in the shop's admin, and [take out](tools/bundle/README.md#from-one-csv) postage, manual entries and shared guest IDs.
- **`for-sale.csv`** lists the items you still sell, without fees sold as products. Drop `--for-sale` if you sell them all. With a column `categories` a page can ask for [one category](docs/RUNNING.md#category-pages).
- **A small shop** is one whose build says that fewer than 50 customers of the newest orders bought an item again. Give it [two shelves](docs/RUNNING.md#items-to-buy-again): for new items ask without `own`, and to buy again send `"own":5` and show the items marked `"own":true`. [Count on your own orders](tools/bundle/README.md#which-bundle-to-serve) whether the new items beat your best sellers.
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

Build again each week, from a new export and a new list of items for sale. An old list brings back what you no longer sell.

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone UTC
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks the export against the last one, builds the bundle and swaps to it. If a step fails, the old one stays, and the last lines say why. Else they show [what the new lists are like](docs/RUNNING.md#the-last-lines-of-a-round). In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin 2>&1 | tee weekly.log | tail -n 25`.

## In production

Run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host. [Events and stock](docs/RUNNING.md#kafka-and-valkey-in-docker) survive a restart. If most of your orders go through the web shop, `bash weekly.sh` alone builds from the purchases that it has sent, and [an export every four weeks](docs/RUNNING.md#a-round-without-an-export) is enough. `weekly.sh` restarts the gateway, and requests fail while it loads: [4 to 5 seconds](bench-results/outages/weekly.txt) with 700,000 order lines, longer with more. See the [settings](docs/RUNNING.md#production-settings) and [alerts](docs/RUNNING.md#alerts).

## Speed, size and faults

| Question | Result |
|---|---|
| Is an [item page](docs/RUNNING.md#item-pages), `/v1/similar`, better than best sellers? | [At the wholesaler](docs/BENCHMARKS.md#item-pages-that-five-customers-stand-behind-2026-12-31) yes for the rest of the day's order: 16.0 of 100 bought, against 9.8. For the next purchase it is level, 7.5 against 7.6. In a small shop most item pages may be best sellers alone |
| Requests a second on one 4-vCPU machine, p99 within 50 ms, at most 1% of answers lacking a part? | [1,100](docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) without `--stream`, 550 with it and an event after each request, for 25,612 items |
| How large a shop? | Made up: [10,000,000 order lines](docs/RUNNING.md#large-catalogs) in a weekly round of 21 minutes with 32 GB |
| Does it answer when a part fails? | With [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) 99.9% of the answers did not know the customer's history. With Kafka down new purchases are refused |

[Every run](docs/BENCHMARKS.md#current-state), those of [item pages](docs/RUNNING.md#item-pages) and Gorse too.

## Limits

- **Sales are not measured:** customers may have bought those items anyway. Only an A/B test tells.
- **An item without a purchase** is never recommended. Give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **A power cut** costs the last second or two of events: [send them again](docs/RUNNING.md#after-a-power-cut).
- **No TLS**, and no authentication on the admin port, 8081, or the replicas: keep both inside your network, and the gateway behind a TLS proxy.

[All limits](docs/RUNNING.md#limits-in-detail).

## More

- [Running it](docs/RUNNING.md), [building bundles](tools/bundle/README.md), [the HTTP API](docs/openapi.yaml)
- [Components](docs/FEATURES.md), [design](docs/SPEC.md), [reasons](docs/DECISIONS.md)
- [Releases](https://github.com/sHyanorn/recserve/releases), [CHANGELOG.md](CHANGELOG.md)

MIT license. The datasets have their own terms.
