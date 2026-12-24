# recserve

[![CI](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sHyanorn/recserve/actions/workflows/ci.yml?query=branch%3Amain)

recserve recommends items to your shop's customers from the shop's own orders. You build the model files, a **bundle**, from an export of the orders. The gateway, a server in Go, serves them over HTTP: send a customer's ID and get items back.

**Returning customers of a British wholesaler bought 17 of every 100 items that recserve picked for them, within a week.** Half of the places were kept for items they had bought before. With none kept, they bought 6. Both come from [replaying the shop's orders of 2010](docs/BENCHMARKS.md#own-places-on-a-wholesale-shop-2026-12-22).

**It is for** a team that has a log of orders and runs its own services. Answers follow each customer's latest purchases, and each week a new bundle takes the old one's place without a restart. When a replica, Valkey or Kafka fails, it still answers, and `degraded` in the answer names what is missing.

**Take [Gorse](https://github.com/gorse-io/gorse) instead** if you want a system that trains itself, can use the texts and images of items, and has a dashboard. On the orders of a cosmetics shop it also named more of the items that customers bought next ([figures](#do-you-need-to-train-a-model-of-your-own)).

## Your own data

On Shopify or WooCommerce, start with [docs/SHOPS.md](docs/SHOPS.md): it leads from the admin's export button to the first answer.

Three commands lead from an export to answers, on linux/amd64 with Docker. Run them in a directory that other users can read (`chmod 755 .`), with `orders.csv` and `for-sale.csv`. No export at hand? Python 3.11 or later writes the files of a made-up shop: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/tools/bundle/sample_orders.py && python3 sample_orders.py .`

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 split orders.csv day1 --for-sale for-sale.csv
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.4.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'       # a returning customer
curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":10}'     # a stranger
```

`<version>` is the last line that the build prints. The gateway answers once `docker logs recserve` says `serving`. For customer 1042 of the made-up shop, cut here after three items:

```json
{"items":[{"id":"sku-29","score":-1.3738528490066528},{"id":"sku-15","score":-1.6503826379776},{"id":"sku-03","score":-2.2378580570220947}, …],
 "arm":"default","ranking":"ranker","model_version":"7c8e306a301f","degraded":[],"coverage":{"shards":2,"answered":2}}
```

The best item comes first, and what the customer bought in the last year is left out. A stranger gets the best sellers of the last 14 days, with `"coverage":null`.

**If your customers buy again,** add `"own":"auto"` to the request, and the bundle picks each customer's [items to buy again](docs/RUNNING.md#items-to-buy-again). Offline, a supermarket's customers bought 1.30 times as many of the ten as with half of the places for those, and a grocery's 1.20 times. Most of the ten are then ones bought before: for a shelf "new for you", send a second request without `own`.

- **`orders.csv`** holds the last two or three years, with a header and a row per item bought: the customer, the item and the time. Filter out refunded, cancelled and test orders in the shop's own admin before the export: Shopify writes an order's status on its first line only, so a spreadsheet filter leaves the other lines in. [Take out](tools/bundle/README.md#from-one-csv) postage, manual entries and guests under a shared ID too.
- **`for-sale.csv`** lists the items you still sell, without fees sold as products, such as shipping insurance. Drop `--for-sale` if you sell every item in `orders.csv`.
- **The build's options:** `--encoder onnx --ranker` add the two models that read a customer's history and put the items in order. `--stream 14 --recency` follow what sold in the last 14 days and how new each item is. `--retention 365` reads a year of each history, the same span as the gateway's 8760 hours.
- **This container forgets** events and items out of stock when it restarts. To go live, run [deploy/compose.yaml](#in-production).

[docs/RUNNING.md](docs/RUNNING.md#from-your-orders-to-answers) has what the split leaves out, what a build costs, and the same from source or on public data.

### Is it better than your best sellers?

On a small shop it may not be, so ask before you go live. The bundle above has learned from all of your orders, so [these commands](tools/bundle/README.md#which-bundle-to-serve) build one without the newest tenth of them, and count how many of its ten items customers then bought, and how many of ten best sellers. They say whether the bundle wins, loses, or the file cannot tell, and what to do today if it does not win.

### Events and items out of stock

Send each purchase and the items that ran out, and the next answer follows:

```bash
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-07","ts":'$(date +%s000)',"kind":"purchase"}]}'
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'    # the whole list, in place of the last one
```

Send the same time, at the same precision, as the export will hold. Otherwise the purchase counts twice. `unknown_items` in both answers counts items that the bundle does not hold: new or mistyped ones.

### The next export

Build again each week, from a new export and a new list of the items for sale. An item missing from either is not recommended. Offline, on two Amazon categories, bundles built every 28 days held a customer's next item in 2.3% of the answers, and one kept for 14 months in 1.6%: it did not know 45% of those items ([record](docs/BENCHMARKS.md#how-often-items-are-bought-together-2026-12-24)).

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/deploy/weekly.sh
echo "BUNDLE=day1/bundle/<version>" > .env    # the bundle served; the .env of deploy/compose.yaml has it already
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv
curl -s localhost:8080/v1/recommend -d '{"user_id":"1043","k":10}'       # a customer whose first order is in the new export
```

The script checks that the new export holds the orders of the last one, builds the new bundle, swaps, and prints which one is served. The old one stays if a step before the swap fails, if the export lacks a tenth of those orders, or if it writes customers, items or times another way. It comes back if the swap has a `warning`. In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh new-orders.csv --for-sale new-for-sale.csv > weekly.log 2>&1; tail -n 6 weekly.log`. [The same by hand](docs/RUNNING.md#the-next-export-by-hand).

## In production

Run [deploy/compose.yaml](deploy/compose.yaml): a gateway, ingest, Kafka and Valkey on one host, from the same images. It keeps the events and the items out of stock over a restart ([five commands](docs/RUNNING.md#kafka-and-valkey-in-docker)). [docs/RUNNING.md](docs/RUNNING.md#production-settings) explains each setting: retention, memory, a token on the API, large catalogs and [alerts](docs/RUNNING.md#alerts).

For an item's page, [`/v1/similar`](docs/RUNNING.md#item-pages) gives the items that go with it.

## Results

[docs/BENCHMARKS.md](docs/BENCHMARKS.md#current-state) has every run, failed ones too.

| Question | Result |
|---|---|
| Show items to buy again? | At [a supermarket and a grocery](docs/BENCHMARKS.md#items-to-buy-again-2026-12-24), yes. Of 100 items, customers bought 30.2 and 8.0 in 28 days with `"own":"auto"`, 23.3 and 6.6 with half of the places. New ones fell from 4.1 to 1.3 and from 1.3 to 0.6 |
| Does following the events improve the recommendations? | Yes: a customer's next item was among the ten in [3.2% of cases](docs/BENCHMARKS.md#m8-2026-11-14-and-15), and in 2.0% with the bundle alone, on Amazon's Musical_Instruments |
| Is an item page better than best sellers? | For the rest of the same day's order, yes: customers bought 12.5 of 100 items, against 9.7, on [the wholesale shop](docs/BENCHMARKS.md#an-item-page-and-a-first-visit-2026-12-23). For the next order, the best sellers do better |
| How many requests a second can one 4-vCPU machine answer, with p99 within 50 ms? | [50](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) with `--stream` and an event after each request; [550](docs/BENCHMARKS.md#load-sweep-replay-with-the-cache-off-headline-550-requestss) without either |
| Does it keep answering when a part fails? | Yes, at 275 requests a second: with [a replica killed or paused, with slow or hanging searches](docs/BENCHMARKS.md#m7-second-set-2026-11-12), and with [Valkey down](docs/BENCHMARKS.md#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |
| 1,000,000 items? | 1,000 requests a second on [one 8-vCPU machine](docs/BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) with `-shard-mode hnsw`, p90 at most 6.45 ms, on a made-up catalog |
| 10,000,000 order lines? | [The weekly round](docs/RUNNING.md#large-catalogs) takes 21 minutes on 4 vCPUs beside the gateway and needs 32 GB of memory. With 3,000,000 it takes 6 minutes and needs 8 GB. On made-up orders |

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
- **Where customers buy again,** see BM25 too: `"own":"auto"` had 17.0% more bought items than it at [the supermarket and 2.0% fewer at the grocery](docs/BENCHMARKS.md#items-to-buy-again-2026-12-24).
- **Other settings may show your customers more.** On the cosmetics one of the six had 1.125 times the bought items of the default (1.081 to 1.171). On the other two shops the default was the best. [Two commands build a bundle with it](tools/bundle/README.md#other-als-settings), and `compare-bundles` says whether to serve it, if your file has enough returning customers to tell.

The three shops' figures are of 0.3.0. On the same orders 0.4.0 had 0.993, 1.004 and 1.004 times its bought items, no difference shown. Gorse had orders alone, and its ranker learns from views too. Its 87 minutes are two runs. Others had scored sequence models and BM25 on a part of the gifts' 28 days before. The rules were registered before the one run: [every figure](docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24).

## Limits

- **Sales are not measured.** The figures on quality are offline, and customers may have bought those items anyway. Only an A/B test shows what a bundle sells.
- **An item without a purchase** is never recommended: give new arrivals [a shelf of their own](docs/RUNNING.md#new-items).
- **Through Kafka**, a request may miss an event sent just before it. **A power cut** costs the events of the last second or two: [send them again](docs/RUNNING.md#after-a-power-cut).
- **No TLS**, and no authentication on the admin port, 8081, or the replicas: keep those inside your network, and a proxy with TLS in front of the gateway.
- **Kubernetes:** the manifests, for kind, cover the gateways and the replicas only.

[docs/RUNNING.md](docs/RUNNING.md#limits-in-detail) gives every limit in full.

## More

- [docs/RUNNING.md](docs/RUNNING.md) and [tools/bundle/README.md](tools/bundle/README.md): running it, and building bundles, with a model of your own too
- [docs/openapi.yaml](docs/openapi.yaml): the HTTP API
- [docs/FEATURES.md](docs/FEATURES.md), [docs/SPEC.md](docs/SPEC.md), [docs/DECISIONS.md](docs/DECISIONS.md): the components, the design and its reasons
- [Releases](https://github.com/sHyanorn/recserve/releases) and [CHANGELOG.md](CHANGELOG.md)

MIT license. Scripts download the datasets, under their own terms.
