# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers. It learns from your own orders, on your own machine. You build the model files, a **bundle**, from an export. The gateway serves them over HTTP: send a customer's ID, get items back.

**Is it for your shop?** You need a linux/amd64 machine with Docker, and somebody who works in a terminal.

| Your shop | What to do |
|---|---|
| WooCommerce | Go by [docs/SHOPS.md](docs/SHOPS.md): two exports, a few commands, and a plugin for the page |
| Shopify | The same page, and a file for your theme, not yet tried in a real shop |
| another that logs its orders | Go by [Your own data](#your-own-data) |
| under 500 to 1,000 orders in all | Wait, and show your best sellers |

**If you mail your customers,** [one file](docs/SHOPS.md#lists-in-your-e-mails) for your e-mail tool holds a list for each.

**Each week you run one command,** with new exports of orders and products: `bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin`. If the shop sends its purchases, [three weeks of four](#in-production) need no export.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** for a system that trains itself, reads items' texts and images, and has a dashboard.

## What customers can learn of each other

**Do your pages ask `/v1/recommend` of 0.6.0 or before for a customer?** Then whoever orders a product that only one or two others bought is shown what those bought, though no name. From 0.6.1 on a list reads only what seven customers or more bought, [at a cost](docs/RUNNING.md#what-becomes-of-your-lists). [Run a round with the new version today](docs/RUNNING.md#from-061-to-070). A list can [still tell something](docs/RUNNING.md#what-a-list-tells-of-another-customer), so if you sell what people keep to themselves, [leave those products out](docs/SHOPS.md#products-that-people-keep-to-themselves) of the list for sale, each week.

**Do your item pages show `/v1/similar` of 0.2.0 to 0.5.0?** They can show everybody what else the few buyers of an item bought. From 0.6.0 on they show only what at least five customers bought with it, and then best sellers, which in a small shop can still come from one order. [Upgrade with a round](docs/RUNNING.md#from-050), then clear your cached pages. Until then [take it off your pages](docs/RUNNING.md#item-pages).

## What it finds

Offline, on orders that had no part in choosing the method, but for the grocery's:

| Of 100 items shown, bought | recserve | best simple method | over it, 95% interval | best sellers |
|---|---:|---|---|---:|
| Supermarket, four weeks | 31.4 | own list, 31.4 | -0.1% (-0.2% to +0.0%) | 19.0 |
| Supermarket, new items | 8.32 | BM25, 8.36 | -0.4% (-0.6% to -0.1%) | 7.94 |
| Amazon health, new items, next review | 0.235 | weighed BM25, 0.203 | +16% (+13% to +18%) | 0.111 |
| Amazon groceries | 0.332 | weighed BM25, 0.292 | +14% (+11% to +16%) | 0.132 |
| Amazon sports | 0.224 | weighed BM25, 0.225 | -0.5% (-3.6% to +2.7%) | 0.128 |
| Amazon pets | 0.307 | weighed BM25, 0.285 | +8% (+6% to +10%) | 0.129 |
| Grocery, four weeks | 9.77 | own list, 9.42 | +3.7% (+2.8% to +4.7%) | 3.4 |
| Grocery, new items | 2.65 | BM25, 3.19 | -17% (-19% to -14%) | 2.24 |

In other months and shops the lead can differ by more than the intervals say: [ask on your own orders](tools/bundle/README.md#which-bundle-to-serve).

The weighed [BM25](https://github.com/benfred/implicit) has [recent purchases and sales weighed more](bench-results/partners/loss.md#older-purchases-that-count-for-less-and-what-sells-now). The own list, the best of three, ranks what the customer bought most and others buy again. The [rule](docs/BENCHMARKS.md#the-lists-of-060-on-orders-nobody-had-read-2026-12-28) was written beforehand, for 0.6.0. The Amazon rows are [0.6.1's](docs/BENCHMARKS.md#what-the-rule-of-seven-costs-2026-12-31), which finds as much as 0.6.0 at the supermarket. The grocery was not counted again.

**In small shops where few products have seven buyers** `"own":"auto"` finds up to 25% fewer right items than a simple list: what a customer bought most often, then best sellers. Send [`"own":10`](docs/RUNNING.md#items-to-buy-again) there. Counted afterwards in 1,399 shops, it finds as much as that list, or up to 3.5% more ([every case](docs/BENCHMARKS.md#what-the-rule-of-seven-costs-2026-12-31)).

**New items need a second request,** without `own`: of the supermarket's 31.4 only 1.7 are new ([more](docs/RUNNING.md#items-to-buy-again)). No shop that sells to traders was judged.

## Your own data

You need a directory that others can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. Python 3.11+ writes those of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.1/tools/bundle/sample_orders.py && python3 sample_orders.py .`

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.1 split orders.csv day1 --for-sale for-sale.csv --timezone UTC
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.1 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.6.1 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"2000","k":10,"own":"auto"}'    # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'                 # a stranger
```

`<version>` is the build's last line. The gateway answers once `docker logs recserve` says `serving`. Customer 2000 of the made-up shop gets, with other scores:

```json
{"items":[{"id":"sku-03","score":-0.6330342702286345,"own":true}, …, {"id":"sku-19","score":-11.172929763793945}, …],
 "arm":"default","ranking":"ranker","model_version":"0ebfcd2fad9a","degraded":[],"coverage":{"shards":2,"answered":2}}
```

`"own":true` marks items the customer bought before. Without `own`, items in the customer's latest 500 order lines of a year are left out. A stranger gets the best sellers of 14 days.

- **`--timezone`** names the zone of the times in `orders.csv`, as `Europe/Berlin`. Drop it if the times carry one.
- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: customer, item and time, as `customer_id`, `sku` and `created_at`. An address as customer ID goes in small letters, here and in requests. Leave out unpaid, refunded, cancelled and test orders, [postage, manual entries and shared guest IDs](tools/bundle/README.md#from-one-csv).
- **`for-sale.csv`** lists the items you still sell, without fees sold as products. Drop `--for-sale` if you sell them all. A column `categories` lets a page ask for [one](docs/RUNNING.md#category-pages).
- **If your customers buy the same things again,** send `"own":"auto"`, or the number that the split names for your shop ([more](docs/RUNNING.md#items-to-buy-again)).
- **The build** takes under a minute and 1 GB RAM for 380,000 rows. Copy its options and `Shop` unchanged ([what they do](docs/RUNNING.md#from-your-orders-to-answers)).

### Events and items out of stock

Send each purchase once it is paid, and what ran out, and the next answer follows:

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # the whole list, in place of the last one
```

Send the order's own time, as the export will hold it, to the same precision, or the purchase counts twice.

### The next export

Build again each week. An old list of items for sale brings back what you no longer sell.

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.1/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone UTC
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks the export against the last one, builds the bundle and swaps to it. If a step fails, the old one stays. The last lines say why, or [what the new lists are like](docs/RUNNING.md#the-last-lines-of-a-round). In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin 2>&1 | tee weekly.log | tail -n 25`.

## In production

To go live, run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host. There [events and stock](docs/RUNNING.md#kafka-and-valkey-in-docker) survive a restart. `bash weekly.sh` alone builds from the orders [that your shop sends](docs/RUNNING.md#a-round-without-an-export). `weekly.sh` restarts the gateway, and requests fail while it loads: [4 to 5 seconds](bench-results/outages/weekly.txt) with 700,000 order lines, longer with more. See the [settings](docs/RUNNING.md#production-settings) and [alerts](docs/RUNNING.md#alerts).

## Speed, size and faults

| Question | Result |
|---|---|
| Is an [item page](docs/RUNNING.md#item-pages), `/v1/similar`, better than best sellers? | [At the wholesaler](docs/BENCHMARKS.md#item-pages-that-five-customers-stand-behind-2026-12-31) yes for the rest of the day's order: 16.0 of 100 bought, against 9.8. In a small shop most may be best sellers alone |
| Requests a second on 4 vCPUs, p99 within 50 ms, at most 1% of answers lacking a part? | [1,100](docs/BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25) without `--stream`, 550 with it and an event after each request, for 25,612 items |
| How large a shop? | Made up: [10,000,000 order lines](docs/RUNNING.md#large-catalogs) in a weekly round of 21 minutes with 32 GB |
| Does it answer when a part fails? | With [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) 99.9% of the answers did not know the customer's history. With Kafka down purchases are refused |

[Every run](docs/BENCHMARKS.md#current-state).

## Limits

- **Sales are not measured:** only an A/B test tells what customers would have bought anyway.
- **An item without a purchase** is never recommended. Give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **A power cut** costs the last second or two of events: [send them again](docs/RUNNING.md#after-a-power-cut).
- **No TLS**, and no authentication on the admin port, 8081, or the replicas: keep both inside your network, and the gateway behind a TLS proxy.

[All limits](docs/RUNNING.md#limits-in-detail).

## More

- [Running it](docs/RUNNING.md), [building bundles](tools/bundle/README.md), [the HTTP API](docs/openapi.yaml)
- [Components](docs/FEATURES.md), [design](docs/SPEC.md), [reasons](docs/DECISIONS.md)
- [Releases](https://github.com/sHyanorn/recserve/releases), [CHANGELOG.md](CHANGELOG.md)

MIT license. The datasets have their own terms.
