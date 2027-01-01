# Running recserve

The README has the commands from your own orders to an answer and for each week after. This file says more of them, then covers the rest of running it and each limit in full.

## From your orders to answers

What [README.md](../README.md#your-own-data)'s commands do:

- **The split** leaves out rows without a customer or with a quantity of 0 or below, repeated rows and rows of items not for sale, and counts each. It cuts the rest by time into the oldest 80%, the next 10% and the newest 10%, and prints the commands that follow. Its line `kept:` gives the rows and the items. It takes a shop with some 1,000 orders ([what a small one does](#items-to-buy-again)). A row it cannot read stops it with the file and the line. [Its options](../tools/bundle/README.md#your-own-data) name columns it does not find, your time zone, and the format of times such as 12/1/2010 8:26. If it finds no column of the quantity, and another one looks like it, with -1 in some rows, a `warning` names that column: give it with `--quantity-column`, or returns count as purchases. Every row left counts as a customer's purchase, and the bundle recommends any item in its files.
- **The bundle** is made of all three files. Its ranker learns from the newest one, and it follows what sold in the last 14 days, events that arrive while it serves included. That costs speed: one 4-vCPU machine answers 550 requests a second with p99 within 50 ms and at most 1% of the answers lacking a part, an event after each, and 1,100 with a bundle without `--stream` ([record](BENCHMARKS.md#the-faster-ranker-and-shards-in-serving-2026-12-25)). It can also hold a sequence model that you train on your own orders ([how](../tools/bundle/README.md#a-model-trained-on-your-own-orders)), whose item vectors end with the oldest file.
- **The build** took 33 and 39 seconds and 1.0 GB of memory for 380,000 rows of two made-up shops, and 46 seconds and 1.3 GB for 950,000 of a third, on a 4-vCPU cloud VM of which it mostly uses one ([record](../bench-results/als/tried-time.md), the columns before, [larger shops](#large-catalogs)). Before the `<version>` it says how much of what customers bought next the first ten places hold with the ranker and without it, each customer's by a ranker that learned from others alone. In a small shop, where fewer than 10 of these customers can teach it, the ranker has weights that other small shops taught and learns nothing from yours, and the build says so (D349). If the ranker does worse there, [compare the bundle with it and without it](../tools/bundle/README.md#which-bundle-to-serve) before you leave it out: in a small shop these customers are few.
- **The build's options:** `--encoder onnx --ranker` add the two models that read a customer's history and put the items in order. `--stream 14 --recency` follow what sold in the last 14 days and how new each item is, and with `--ranker` they let the ranker read what goes with every item of a customer's history, up to 500 lines (D283). Without `--recency` it reads the last ten alone. `--retention 365` reads a year of each history, the same span as the gateway's 8760 hours.
- **`coverage`** tells whether a returning customer is known: their answer has `"coverage":{"shards":2,"answered":2}`. A stranger's has `"coverage":null` and holds the best sellers: first what at least five customers bought in the last 14 days, by the number of these customers, then what most customers bought in the whole export. `degraded` is empty in both. `coverage` is `null` too for a customer [of whom nothing can be read](#what-a-list-tells-of-another-customer), since fewer than seven customers bought each of their items, for one whose items all first sold after the bundle was built, and for one whose last event is older than the retention.
- **`/v1/events`** answers with `accepted`, and with `unknown_items`, how many items of the events the bundle does not hold: they are new since its export, or the call writes their IDs another way. Their events are kept, and count once a bundle holds the items (D032).

**An event must carry the time of its row in the export, to the unit.** An event is its user, item and time (D094): one sent at 08:26:41.512 whose row says 08:26:41 is a second purchase once the export is loaded, and one whose row says 08:26 must be sent as 08:26:00.000. Take the time from the order, in the time zone that the split is given. `weekly.sh` looks whether the two agree ([more](#when-purchases-count-twice)). Give all lines of an order the order's one time, in the export and here: with a time for each line, an item on two of them counts as bought again, and the split says so if there are many (D213).

**A gateway's clock may be wrong by minutes** without a customer being offered what they have just bought: an answer to a request without `ts` leaves out all that the customer has bought, whatever the times say (D183). Best sellers go by the clock, and an event more than a day ahead of it is refused, so keep the hosts' clocks set.

**A restart of README.md's container** serves the bundle that its command names, and loses the events sent to it and the items out of stock. A shop that goes live runs [deploy/compose.yaml](#kafka-and-valkey-in-docker), which keeps both.

### On public data

To try the service and measure its speed without orders of your own, on Linux with Go 1.27.5 and a C compiler, [uv](https://docs.astral.sh/uv/), make, curl, sha256sum and awk:

```bash
make data DATA=data      # Amazon Reviews 2023 Video_Games: three files, 13 MB
make bundle DATA=data    # the last line printed is the bundle's <version>
make build
bin/gateway -bundle data/bundle/<version> -test-split data/Video_Games.test.csv.gz -preload data/Video_Games.train.csv.gz,data/Video_Games.valid.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","k":10}'    # ten items for a user of the test split
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","item_id":"B09QZZPVCY","ts":1661366739812,"kind":"rating"}]}'    # the user's first test event
bin/loadgen -split data/Video_Games.test.csv.gz -rate 200 -duration 30s
```

This smallest bundle has no ranker. The test file stays out of `-preload` because `loadgen` replays it.

## The next export by hand

What `deploy/weekly.sh` does with a new export, without its checks but the split's. `--last` names the directory of the last export's files: if under 90% of their rows since the new export's first are here again, the split stops and says whether the new export lacks orders or writes the customer, the item or the time another way, with a row of each (D154). It stops too if a day lost half of its customers (D174). Loaded, such orders would count twice. The split takes the new list of the items for sale: with the old one it leaves out every item that is new since. The gateway goes on serving:

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 split new-orders.csv day2 --for-sale new-for-sale.csv --timezone UTC --last day1
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 build day2 day2/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
curl -s localhost:8081/v1/admin/preload -d '{"files":["day2/Shop.train.csv.gz","day2/Shop.valid.csv.gz","day2/Shop.test.csv.gz"]}'
curl -s localhost:8081/v1/admin/swap -d '{"bundle":"day2/bundle/<version>"}'
```

- **The swap leaves the histories as they are,** so the first `curl` loads the new files into them. Without it customers are offered what they have just bought, and the swap's answer has a `warning`, as for a bundle of older data or of fewer orders ([more](#encoder-ranker-swaps-ab-arms-and-tracing)).
- **To go back,** swap to `day1/bundle/<version>`.
- **A restarted container serves what its command names.** Keep a new bundle by `docker rm -f recserve` and README.md's `docker run` with `day2` for `day1`, or with `deploy/compose.yaml` as [below](#kafka-and-valkey-in-docker).
- **`weekly.sh` loads the files once the bundle is built,** so a round that stops before the swap leaves the gateway as it was. If you load them and do not swap, the histories hold the new orders and the old bundle goes on. That is right: the orders happened, customers are no longer offered what they bought in them, and an order loaded again counts once.
- **If the swap has a warning,** `weekly.sh` swaps back, since nobody watches a job in cron, and ends with status 1 and the commands that take the new bundle all the same. By hand, look at the `warning` yourself.
- **Name the list of the items for sale each time.** If the last export had one and this one has none, the split stops, since what the list left out would be recommended again. It stops too if files of the last export are gone, since nobody knows then whether it had a list. If everything is for sale now, add `--last ''` to that one run (D431).
- **Look at the date of the list of the items for sale.** Three signs of an old one are named, and `weekly.sh` says them again at its end: it is the file of the last export, letter for letter, items that first sold in the last 7 days of the export are not in it, or it has items without a row in the last export's files that have older rows now (D225). The round goes on, since the list may not have changed, and an item can sell out or come back. The last sign also shows once when a right list follows an old one, and when the last export lacked the orders of those items.
- **`weekly.sh`** takes the split's options after the CSV, and `TAG`, `IMAGE_PREFIX` and `RETENTION` from `.env`, and gives the split the directory of `.env`'s `PRELOAD`, or that of the bundle, as `--last`. If you left orders out on purpose, as after taking guests out, add `--last ''` to that one run. The same export twice ends with status 0 and swaps nothing, and a new `TAG` in `.env` then waits for `docker compose up -d`. `.env` has the new files in `PRELOAD` beside the old bundle, since the next round goes by their list for sale. A gateway of `docker run` that was started again is back on its first bundle and files: the round then stops and prints the two commands that bring back those of `.env`. Each round leaves a directory `week-<time>`, of 130 MB with 3,000,000 order lines and 390 MB with 10,000,000.
- **To delete old bundles,** while no round runs, delete by name the directories that `for d in week-*/; do grep -qF "$d" .env* || echo "$d"; done` lists: neither `.env` nor a copy of it, as `.env.before`, names them. Keep the one that a gateway of `docker run` was started on, since a restart goes back to it (D198). If the one that `.env` names is gone, the gateway cannot start again: run `mv .env.before .env && docker compose up -d`, and then the round. Without an `.env.before`, [split and build](SHOPS.md#build-serve-and-ask) a new export into a new directory as on the first day, write its `BUNDLE` and `PRELOAD` into `.env` in place of the old ones, and run `docker compose up -d`.

### A round without an export

`bash weekly.sh` with nothing after it builds the new bundle from the orders of the last round and the purchases that your shop has sent since the last export. If both have the same orders and the same list for sale, it is the bundle that an export gives, to the byte ([record](../bench-results/weekly/events.md)). One hour a year is an exception. When the clocks go back an hour comes twice, and an export without a zone in its times gives the orders of the second as those of the first. The purchases that your shop sends have the right time. It needs [deploy/compose.yaml](#kafka-and-valkey-in-docker), whose Kafka keeps the purchases:

1. Let your shop send each purchase for a week, with `"kind":"purchase"`. The round leaves out every other kind.
2. Run one round with an export, and name your shop's zone if the times in it have none: `bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Australia/Melbourne`.
3. From then on run `bash weekly.sh`. In cron: `17 4 * * 1 cd /srv/shop && bash weekly.sh 2>&1 | tee weekly.log | tail -n 25`.

**Make a new export every four weeks.** Purchases alone lack five things: refunds and cancellations, what you change in an order after it was sent, as a product that you add, orders that never pass the web shop, orders from a time when the gateway did not answer, and items that the last list for sale does not have. Such an item stays out of the bundle, however often it is bought, since nothing tells a new one from one that you [keep out](SHOPS.md#products-that-people-keep-to-themselves) (D430). A new list by itself brings it in, with its purchases since the last export: `bash weekly.sh --for-sale new-for-sale.csv`. What you have taken off that list is out from then on. An item that was not on the last list and had sold before has its older orders with the next export alone. The orders that you type into WooCommerce by hand are sent like the others. At a wholesaler and a supermarket with 2% of the orders sent back the lists were as good as with exports after four weeks. At the wholesaler 2% of the purchases were then of items new since. After half a year it was 21%, and 10% fewer right items ([table](../bench-results/weekly/events.md#longer-without-an-export)). The report has a line on all this, here that of a made-up shop:

```
purchases: 294 came since the last export, which ended on 2026-12-25, 294 a week. The export has 294 a week in its last 4, and 294 of the 294 in its last came as events too. Events lack refunds, later changes of an order and what was sold elsewhere, and 9 more, of 2 items that the last list for sale does not have (sku-112, sku-113), stay out until a new one: make a new export by 2027-01-22
```

- **The items in brackets** are those bought most, five at most. If one is new and none that you keep out, give a round the new list.
- **Far fewer a week than the export has:** your shop does not send all of them. **Far more:** somebody else may send some. Whoever reaches the port of `/v1/events` can, so keep it closed or [set a token](#a-token-on-the-api). The next export is free of them.
- **A purchase counts once,** also if the export has it. An event is a row of the export if customer and item are the same and the times are less than a minute apart, since some exports give no seconds. So a customer who buys the same item twice within a minute counts once. The number of pieces does not count, as in an export: three of one item in an order are one purchase.
- **What reached the gateway before the export's file was made** is taken from the export alone. If the export does not have it, it counts as cancelled, and the report says how many purchases these are that came after its last order. A round with the same export and a new list for sale can say it of orders whose items the list no longer has. So in WooCommerce the export needs both statuses of a paid order, `Processing` and `Completed`.
- **Copy the export with its own time,** as `scp -p` and `cp -p` do. With a later one the orders between the export and the copy count as cancelled too, and are missing until the next export, as are those of the minutes in which a large export is written. The time says nothing where the file is over a day older than its last order, or where the export [broke off](#the-last-lines-of-a-round). Then what came after the last order is new. An export without a later order than the last one may be the same file again, and what came since that one is new.
- **An order that is paid later** is in the next round, though it is older than the last export. One that is paid more than 30 days late comes with the next export alone. Send no order before it is paid, since whoever need not pay could order just to see what others bought. The plugin for WooCommerce sends one with cash on delivery once you have marked it as `Completed` ([why](SHELF-WOOCOMMERCE.md#good-to-know)).
- **An order that was sent back or cancelled** leaves the bundle with the next export. Until then every round has it, four weeks at most if you go by this page. To be rid of it at once, export again after you have cancelled it and run a round with that. It then stays out. Add `--last ''` to the round's line for this once if no other order has come since the last export, because the new one then looks like an old one. Do the same if the round stops because such orders were half of a day's customers or more. The gateway keeps it in its customer's history until the retention ends it, so they are not offered its items as new ones.
- **A purchase without a customer or an item,** or with a time more than 30 days before the end of the last export or over an hour from now, is left out and counted.
- **One shop, one Kafka.** Two shops that send to the same one are mixed in every round, and only the purchases a week in the report show it. Give each shop a machine of its own, since the ports of `compose.yaml` and `weekly.sh` are made for one.
- **After a round that was killed** run it again. Nothing counts until `.env` names the new bundle. If it then stops, since the gateway serves another bundle than `.env` names, run the commands that it prints, and the round once more.

**The round looks whether events follow the last export. It cannot see that every order came.** Of the order lines in the export's last 7 days half or more must have come as events. So a shop with 45 of 100 orders by telephone passes, and these orders are missing until the next export. The round stops with status 1, and the old bundle stays, in the cases below. Each time one round with a new export is the way on (D321, D322):

| It says | Why |
|---|---|
| `Shop.exported is missing` | The last export was split by 0.6.0 or before, its times have no zone and `--timezone` did not name it, or its last order is over an hour ahead of the clock |
| `the last export gives its orders 11 hours later than your shop sent them` | `--timezone` named another zone than the shop's. Add `--last ''` to the next round, and see [below](#when-purchases-count-twice). One hour: the shop's settings have an offset as `UTC+2`, and `--timezone` a city, which changes its clocks ([WooCommerce](SHOPS.md#woocommerce)) |
| `only 12 came as events, and half is the least` | Of the order lines in the last 7 days of the export under half came as events too. The others may be of days before the shop began to send, or `On hold`, which [an export leaves out](SHOPS.md#woocommerce), or of another way to order, as by telephone, or Kafka lost its data, or a customer or an item is written another way |
| `may be deleted from Kafka` | `KAFKA_RETENTION_HOURS` is shorter than the time since a week before the export's end |
| `no purchase has come since the last export ended` | None at all |
| `no purchase has come since the last export was made` | Some came before its file was made, and it does not have them, so they count as cancelled. If they are not, the file has a later time than the export: see **Copy the export with its own time** above |
| `no purchase has come for 9 days` | 7 days or more up to now without one, in which the shop usually has 10 orders or more |

**If only a part of the purchases comes, the round goes on and warns.** Look for this in its last lines:

```
warning: in the 7 days up to 2026-12-27 22 purchases came, and your shop usually has 274 a week. Either it sold less, as after a holiday, or it did not send all: look at its plugin. Make a new export: orders that are missing come with it alone
```

It comes if a week since the export had under half of a usual one, and stays each week until a new export. A usual week is the last one of the export, or the mean of its last four if that is less. A quiet week with nothing wrong is warned of too, as the one after Christmas ([how often](../bench-results/weekly/quiet.md#fewer-purchases-than-usual)). A loss of less than half may not be: hold the purchases a week in the report against those of the export. Under 20 order lines a week nothing is said. Days without any order are [named](#the-last-lines-of-a-round) besides.

**Once your plugin sends every order again,** make two exports: one now, which brings the missing orders, and one a week later. The last 7 days of the first one lack events, so without the second the next round stops with `half is the least`.

**A shop with about 100 orders a week of which 4 in 10 never pass the web shop** is stopped now and then by chance, with `half is the least`: 4% to 12% of the rounds ([table](../bench-results/weekly/quiet.md#shops-that-send-six-orders-in-ten)). One round with a new export, as the message says, is enough. If all orders come, no round stops so.

**If half of your orders or more never pass the web shop,** as those by telephone or in a store, go on with an export each week. The round would stop each time, since the shop sends only the others.

### If your shop sends no purchases

**Send them,** [each as it is paid](../README.md#your-own-data), and the lists follow them at once. If you cannot, run a round with a new export each week and miss none. The [shelf for Shopify](SHELF-SHOPIFY.md) sends none, and the plugin for [WooCommerce](SHELF-WOOCOMMERCE.md) does.

Without them the gateway knows the orders of the last export alone. The 14 days whose sales it follows end at the request, so a week after the export they hold 7 days of sales, and after two weeks none. We counted that on public orders of a wholesaler, an electronics shop, a cosmetics shop and a grocery, and on small shops of 2,000 orders cut from the first three:

- **Lists of what is new to a customer** found less of what customers bought in the week after than with every purchase sent: 6% less at the wholesaler to 36% less at the electronics shop a week after the export, and 14% less at the small wholesalers to 42% less at the electronics shop two weeks after ([record](../bench-results/between/lose.md)).
- **The best sellers of the day found more than these lists** from the 3rd day after the export on at the cosmetics shop and the grocery, from the 5th at the electronics shop and from the 6th at the small ones cut from it ([record](../bench-results/between/days.md)). At the wholesaler and the small ones cut from it they did not within 14 days. At the small cosmetics shops they found more from the day of the export on, with every purchase sent too.
- **With `"own":"auto"`** the lists found more than the best sellers on each of the 14 days at every shop. They lose too, 2% to 45% after a week and 6% to 57% after two.

### The last lines of a round

A round of `weekly.sh` that takes a new bundle ends with a report, which README.md's line for cron mails whole. Here the figures and the warning are those of a wholesaler, UCI Online Retail II, and the customer, one of the three, is one of a made-up shop:

```
The newest order in new-orders.csv is of 2026-12-25 12:50:00 UTC. Of what customers bought next, the first ten places hold 4.8%, counted on 1331 customers; last week's round said 4.9%, counted on 1327 customers.
Customer 2012, who bought this week:
  before: Thing 00; Thing 14; Thing 25; Thing 26; Thing 11
  now:    Thing 00; Thing 06; Thing 26; Thing 13; Thing 14
warning: new-orders.csv has no order with a customer from 2026-12-21 to 2026-12-23, where the shop usually has 272. If the shop was closed then, all is well. If not, export again and repeat this
```

- **The newest order** should be as new as your export. An older one means that the export ends early. A warning says so if the export goes back a year or more, and lacks 3 days or more before its file was made, longer than your shop was without an order in the year before ([how often](../bench-results/weekly/early.md), D391). A shop that closes for two weeks a year hears of a longer gap alone, so look at the date.
- **The share** tells how good the lists are: each round's build counts it on its own newest orders, so the two are not of the same customers. If orders are missing, they are not of the same products either, and the share can rise though the lists are worse. Look closer if it fell by a third or more, as from 6% to 4%, and both were counted on 800 customers or more: with nothing wrong the largest fall was 8% at a wholesaler, 12% at a cosmetics shop and 30% at an electronics shop. Counted on 70 to 500 customers it fell by up to 70%, and on under 25 it can be anything ([table](../bench-results/weekly/report.md#how-much-the-share-moves-from-week-to-week)). A smaller fall can still have a cause, and this line cannot tell.
- **The three customers** are drawn anew each week from those who bought in it and had bought before. The lists are the first five places of an answer without `own`, before the round and now. They change as sales do. Look whether the items fit your shop and the season. An item has its name if the export has a column such as `Description` or `Product name`, or the list for sale one called `Name`. Otherwise its ID stands there.
- **Days without an order** are named if the shop usually has 10 or more on them together. A weekday on which you never sell is not. A holiday is, once ([how often](../bench-results/weekly/report.md)). If the orders are missing, export again and repeat the round.
- **Rows of the last export that are gone** are counted, with the days that lost most. A few are orders refunded or cancelled since. If they are many or old, something is missing, as a whole category: export again and repeat the round. Under 90% the round stops by itself.
- **`not compared with the last export`** means that nobody has looked for missing orders: the files of the last export are gone, or the new one begins after they end. Nobody has held your list for sale against the last one either, so look whether the items that you keep out are missing from it. Where files are gone, a round without `--for-sale` stops.
- **`there is no list of the items for sale`** means that the round had no `--for-sale`, and every item in the orders can be recommended, also one that you keep out or no longer sell. If you have a list, run the round again with the same export and `--for-sale`.
- **`the gateway has forgotten the list of the items out of stock`:** the round started a gateway without Valkey again. [Send the list](#items-out-of-stock), or a page that you wrote yourself shows what you cannot sell.
- **Whether your shop is small** stands further up, in the lines of `weekly.log` that begin with `build:`. It can change from one week to the next and back. Change the page only if it has stayed for some weeks.
- **`could teach the ranker`** in a note means that most of each list changes this week, though nothing is wrong. The number of customers from whom the ranker can learn has passed 10, one way or the other ([how much](../bench-results/weekly/whole.md#a-shop-that-crosses-the-border)). It says so in that week alone.
- **Every other note** comes from the split, [as here](#the-next-export-by-hand).

### When purchases count twice

A purchase that your shop sends as it happens and that the export gives at another time is two purchases to the gateway. Before it loads an export, `weekly.sh` asks the gateway for the customers of the 200 newest rows since the last export. It says `purchases count twice` if the gateway took five of these purchases or more at another time than the export gives, and under a third as many at the same one (D224, D336). A gateway with `-api-token-file` does not answer it, and it then says nothing. Three causes:

- **The export's zone is wrong,** by hours. If its newest order is then later than now, the split says so with both times. Give the next export the right one, once with `--last ''`, since the times of the last export differ: `bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin --last ''`. East of UTC the export that you have can be refused then, as `older than the bundle served`: its last order now counts as an hour or more earlier. Take one that ends after the time in that message, as the next day's. If it goes through, a note can say that the newest orders `count as cancelled`. Do not mind it this once: they are all there, at their right times.
- **The export gives no seconds,** as that of WooCommerce's plugin until [`H:i:s` is set](SHOPS.md#woocommerce). A purchase of 14:20:37 stands in it at 14:20. Set it, export again and give this one round `--last ''`, since every time in the last export differs: `bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Europe/Berlin --last ''`.
- **The shop sends another precision,** as milliseconds or a time of its own where the export has the order's seconds. Send the order's time.

What was loaded with wrong times stays in the histories until the retention ends it. With `deploy/compose.yaml`, [begin empty](#begin-empty) once after the round. Replay what Kafka holds if the export's zone or its missing seconds were the cause. If the shop sent wrong times, Kafka holds these, so leave the replay out. A gateway without Valkey is rid of them after a restart on the new files. For one of `docker run` that is `docker rm -f` and a new `docker run` that names them.

If you send views as well, against the [advice](#items-to-buy-again), and purchases not at all, the round says the same of the views.

### When the last export was wrong

If somebody sorts one column of an export by itself, each order gets another customer, and a round can take that file. The next round then stops. It says that the two exports have different customers, and shows an order of both. Look that order up in your shop.

- **This export is right:** run the round again with `--last ''` at the end of its line. With `deploy/compose.yaml`, [begin empty](#begin-empty) once after it, and replay what Kafka holds: the orders of the wrong file stay in the histories until the retention ends them. A gateway without Valkey is rid of them after a restart on the new files.
- **The last one was right:** export again, since this one is wrong. The gateway goes on with the bundle it has.
- **You have gone back** with the line `To go back:` of a round with a wrong export: with `deploy/compose.yaml`, [begin empty](#begin-empty) then too, or customers keep being shown, as their own, products that others bought.

A shop with fewer than about 8 orders a day gets no such stop ([table](../bench-results/weekly/report.md#the-round-after-an-export-with-its-customers-sorted)).

## Building and images

Each [release](https://github.com/sHyanorn/recserve/releases) lists the digests of its images for linux/amd64, tagged with its version: `ghcr.io/shyanorn/recserve-gateway`, `recserve-annshard`, `recserve-ingest` and `recserve-bundle`. The commands in this file that start `bin/gateway`, `bin/annshard` or `bin/ingest` take the same flags after `docker run ... IMAGE`. In a container `localhost` is the container itself: where they say `localhost:6379`, give the address at which the container reaches Valkey, as `valkey:6379` for a container of that name on the same Docker network.

- The gateway and the bundle tools read relative paths from `/data`, where [README.md](../README.md#your-own-data) mounts the directory with your files. The gateway runs as user 65532, so that directory must be readable for other users. The bundle tools run as its owner, to whom their files then belong, and use no network.
- The gateway's image sets `-ort-lib` itself, and it needs `-admin-addr :8081` for a swap from outside the container. Publish that port on 127.0.0.1 alone, as README.md does: it has no authentication.
- `docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 verify day1/bundle/<version>` checks a bundle, and `split -h` and `build -h` give the options ([tools/bundle/README.md](../tools/bundle/README.md)).
- ONNX Runtime's official builds send telemetry to Microsoft by default. The gateway and the bundle tools turn it off by setting `ORT_DISABLE_TELEMETRY=1` before they load it, unless you have set that variable. In the image of 0.1.0 it is on, and `-e ORT_DISABLE_TELEMETRY=1` turns it off.

### From source

On Linux, Go 1.27.5 needs a C compiler, as the gateway links ONNX Runtime's Go binding through cgo. [uv](https://docs.astral.sh/uv/) installs the bundle tools' packages, and Python 3.12 or later if there is none. README.md's path from your own events to an answer is then:

```bash
make split CSV=data/orders.csv FOR_SALE=data/for-sale.csv DATA=data/shop CATEGORY=Shop
make bundle DATA=data/shop CATEGORY=Shop ENCODER=onnx RANKER=1 STREAM=14 RECENCY=1 RETENTION=365
make build
bin/gateway -bundle data/shop/bundle/<version> -history-retention 8760h \
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \
  -preload data/shop/Shop.train.csv.gz,data/shop/Shop.valid.csv.gz,data/shop/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'       # a returning customer
```

`make split` takes the split's options as `USER_COLUMN`, `ITEM_COLUMN`, `TIME_COLUMN`, `QUANTITY_COLUMN`, `TIME_FORMAT` and `TIMEZONE`.

## Production settings

- `-valkey-addr` and `-kafka-brokers` on every gateway, and `bin/ingest` with the same two: the histories are then shared and outlive a gateway. Without Kafka a gateway writes the histories itself, and its stream state holds only the events it took; without Valkey the histories stay in its memory too, and a restart keeps only those of the `-preload` files ([Kafka and Valkey](#kafka-and-valkey)).
- `-history-retention 8760h`, or the span you keep, on every gateway and on ingest, one value for all: a request reads its user's latest 500 events within that span before its time, and older events are deleted. A gateway whose value differs from the one ingest records in Valkey refuses to start. Without the flag every event is kept, and memory grows by about 280 bytes per event in a gateway that keeps the stream state and 87 bytes in Valkey.
- `RETENTION=365`, the same span in days, on `make bundle ... STREAM=14` for a bundle with a ranker, so that the ranker learns from the histories and co-occurrence rows such a gateway reads. A gateway refuses, at start and at a swap, a bundle built for another span and one whose ranker has no stream window, trained on whole histories; a bundle built without `RETENTION` is built for none.
- Valkey's `maxmemory`: one span of events at 87 bytes each, besides the result cache, with `maxmemory-policy volatile-ttl` and `maxmemory-samples 10` (D081).
- Valkey's append-only file: `--appendonly yes --appendfsync everysec`, as `deploy/compose.yaml` has it. A Valkey that is killed then keeps what it has answered, unless the disk was too busy to take it, and a [power cut](#after-a-power-cut) costs the last second or two; with room on the disk for three times `maxmemory` it did not slow the writes (D124). A cut can also leave zeros at the end of the file, on which Valkey does not start. Compose's start command cuts them off, so take it over for a server of your own (D180). Turn it on in a server of your own while it runs, `valkey-cli config set appendonly yes`, and then in its settings: turned on at a start beside a snapshot alone, it begins empty. A server with snapshots only starts from the last one after an unclean stop, by default up to an hour old. The histories and the [items out of stock](#items-out-of-stock) then lack what came after it, and no answer or alert says so: [replay the histories from Kafka](#replaying-the-histories-after-valkey-loses-writes), without which they are lost, and send the whole list again.
- Kafka's `log.flush.interval.ms` of 1000 with `log.flush.scheduler.interval.ms` and `log.initial.task.delay.ms` of 500, as `deploy/compose.yaml` has them. Without the first two Kafka leaves it to Linux when an event reaches the disk, and a power cut costs up to half a minute of events that Kafka had confirmed. Without the third that holds for the first half minute after each start (D182). Several brokers that do not lose power together, with a replication factor of 3, need neither.
- 500 MB free on Kafka's disk before it starts, which `deploy/compose.yaml` waits for: Kafka 4.4.0 started on a full disk loses the topic (D181).
- The events topic's `retention.ms`: at least what a restarted gateway reads back, two spans. Ingest creates the topic with the brokers' default, 7 days; `deploy/compose.yaml` keeps two years, two spans of its 8760h. Without `-history-retention` a gateway reads back the bundle's stream window, or to the last event of its `-preload` files if that is earlier, and the topic must then keep every record since that event.
- `-api-token-file` on a gateway that clients outside your own network can reach: without it `/v1/recommend`, `/v1/similar` and `/v1/events` answer anyone ([A token on the API](#a-token-on-the-api), D086).
- `-shard-mode hnsw` for a large catalog ([Large catalogs](#large-catalogs)).
- The [alerts](#alerts), and one of your own on the warning a gateway logs when records of the span it reads back, or records it has not read yet, may be deleted: it names the partition and the time from which its state holds every event, which `recserve_stream_complete_from_timestamp_seconds` gives (D062).
- After a swap or a rollback, the bundle now served, and the newest files, in every gateway's start command (next section).

### Another retention

A bundle is built for one span, in whole days, and a gateway refuses one of another span. So `RETENTION` is a multiple of 24 hours, as `4368h` for 182 days, and bundle, gateway and ingest change together. With `deploy/compose.yaml`, build by hand and then write the new span and the new bundle into `.env` at once:

- `docker compose run --rm bundle split` and `build` as in [The next export by hand](#the-next-export-by-hand), with `--retention 182` in the build
- `RETENTION=4368h`, `BUNDLE` and `PRELOAD` in `.env`, and `docker compose up -d`

`weekly.sh` then builds for the span that `.env` names.

## Encoder, ranker, swaps, A/B arms and tracing

`make bundle DATA=data ENCODER=onnx` adds an ONNX user encoder, which gives a history the user vector ALS would fit for it (D058), and `RANKER=1 CUTOFF=1658003248622` adds a ranker, which learns from the valid split here, the newest with events before the cutoff. `CUTOFF` is the time of the first event in Video_Games' test file. A build with a ranker otherwise takes in all three files (D145), which is right for your own shop, and a gateway with `-test-split` refuses such a bundle at its start and in a swap, as `trained on events from the test period`. The swap below then has a `warning`, since README.md's first bundle names the last event of the test file as its newest. With either the gateway needs `-ort-lib` pointing to ONNX Runtime 1.31.x (`libonnxruntime.so`), which `make bundle` installs on Linux as `tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1`. To swap the served bundle while the gateway runs (the new bundle may hold other items):

```bash
curl -X POST localhost:8081/v1/admin/swap -d '{"bundle":"data/bundle/<version>"}'
```

The admin API listens on 127.0.0.1:8081 (`-admin-addr`) and has no authentication. A swap changes the one gateway it is sent to, so send it to each.

A swap changes no history. If the bundle comes from a newer export whose events you did not all send to `/v1/events`, load its files first, on each gateway:

```bash
curl -X POST localhost:8081/v1/admin/preload -d '{"files":["data/shop-2/Shop.train.csv.gz","data/shop-2/Shop.valid.csv.gz","data/shop-2/Shop.test.csv.gz"]}'
```

It does what `-preload` does at start, for the histories, in Valkey too, and for that gateway's stream state, while the gateway serves. An event is its user, item and time, so one held already counts once (D094) and the whole export can be loaded each time. Without it, an answer holds what its customer bought since the export before, and a customer who is new since then is a stranger. The answer to a swap then has a `warning`, which the log repeats, with the number of events the bundle was built from in the last 7 days of its export and how many of those days the gateway holds, if that is fewer; a start on such a bundle with older `-preload` files logs it too (D095). There is no warning with `-test-split`, with a `-history-retention` under 7 days, for a bundle built before 0.2.0, and for a gateway with its histories in Valkey on a bundle without a stream window, which does not count the events there.

Events that the gateway holds are passed over fast: 404,000 rows of which 4,000 were new took 0.7 s. New ones may come in any order: 589,147 new rows, each an hour older than one that the gateway held, took 23 s on 4 CPUs beside 100 requests a second, and no answer lacked anything meanwhile (D179). Loaded by a restart, in `-preload`, such files degrade no answer.

The new bundle may hold other items: histories keep raw item IDs, so a request leaves out the items of its user's history that the new bundle does not know, and a later bundle that knows them reads them again (D032).

The answer to a swap gives the items of the new bundle, those of the previous one, and how many of the previous one's the new bundle does not hold:

```json
{"model_version":"ae595ab7a10a","previous":"c987896e1d74","items":3790,"previous_items":3760,"missing_items":12,"newest_event":"2026-12-20T17:41:09Z","prepare_ms":412.7,"drain_ms":3.1}
```

The `warning` of a swap also says if the new bundle's export has under 90% of the events of the previous one's, or if its data begins later by more than a day over what its end moved, as after an export that lost its older half. An export that always holds the last twelve months gives none. A bundle built before 0.4.0 does not say how many events it has (D155).

`newest_event` is where the new bundle's data ends. If that is a minute or more before the end of the previous bundle's data, as with an old export or one that was cut short, the answer has a `warning` with both dates, which the log repeats. The swap is made all the same, since the way back looks the same (D104). `recserve_bundle_newest_event_timestamp_seconds` gives the time while the bundle is served, and the alert `BundleDataOld` its age. A bundle built before 0.2.0 does not say where its data ends.

Missing items are no longer recommended and no longer count in the histories. A few are the items you stopped selling. Nearly all of them mean a bundle of other data, or item IDs written another way, which the gateway serves as well: swap back. If more than half are missing the answer has a `warning` with both numbers (D155). Items that the split left out since, as no longer for sale, do not count for either (D174). `recserve_history_items_total`, by `result`, then counts the history items of each request that the bundle knows and does not know, and `recserve_bundle_info` names the version served in its label `model_version` (D090). The share of unknown items is

```promql
sum(rate(recserve_history_items_total{result="unknown"}[10m])) / sum(rate(recserve_history_items_total[10m]))
```

Compare it with the share before the swap. No alert watches it, since a healthy share depends on the shop: one whose catalog changes each season has many past purchases of items its bundle leaves out.

A swap ends with the process: a gateway started again, by hand, by a supervisor or after a crash, serves the bundle its start command names.

- After a swap you keep, write the new directory into `-bundle` of every gateway's start command, as `VERSION` for `make up`, and the new files into `-preload`. Until then a restart goes back to the old bundle. The line `serving` of the gateway's log then shows its `model_version` and the date of its `newest_event`, `recserve_bundle_info` the version, and `BundleDataOld` fires once its data is old enough.
- To roll back, swap to the previous directory, so keep it until you are sure of the new one. If the start command already names the new bundle, write the previous one back, or the next restart serves the bundle you rolled back from.

In kind `make kind-swap` changes the Deployment itself, so a restarted pod serves the version swapped to.

An A/B experiment splits users between arms by a hash of the experiment's name and the user ID; an arm ranks with the bundle's ranker or keeps retrieval order, and the response names the arm and what ordered its items. A user without a history gets the best sellers in plain order in every arm (D101). The shelf of `-shelf-addr` takes no part in an experiment, since nobody can tell its visitors apart: it ranks, and `recserve_arm_requests_total` counts it under `default`, so give no arm that name (D483). `-exposure-log` writes one JSON line per answered request to stdout. `-max-rate` and `-max-inflight` turn requests beyond them away with 503, those of `/v1/recommend` and `/v1/similar` counted together; both are off by default. Tracing is on when `OTEL_EXPORTER_OTLP_ENDPOINT` is set, in the gateway and the replicas:

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 bin/gateway -bundle data/bundle/<version> \
  -experiment ranker-v1 -arms control=retrieval:50,treatment=ranker:50 -exposure-log -max-rate 400 -max-inflight 64
```

## Items to buy again

By default no answer holds an item of the user's latest 500 events within the retention. `own` in a request gives that many of its `k` places to such items, those the user has the most events on, the latest first among equals:

```bash
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10,"own":5}'
```

They come first, each with `"own": true`, and the others follow as they do without `own`. An item's `score` is the number of its events for an own item and the ranker's or the retrieval score for another, so scores compare only within each of the two. The own items take places from the others: to keep all ten of `"k":10`, ask for `"k":15,"own":5`. A user with fewer own items than places gets the other items in their stead, and a stranger only those. [Items out of stock](#items-out-of-stock) and those in `exclude` are in neither. When the stored history cannot be read, the own items are those of the request's `recent`.

**If your customers buy again, send `"own":"auto"`.** Only where under a tenth of your order lines are of products that seven customers bought, send as many `own` as the shelf has places, as `"k":10,"own":10`. The split counts that and says so. The shelf then has room for new products only for customers who bought fewer than ten.

A list reads only products that [seven customers bought](#what-a-list-tells-of-another-customer), and such a shop has few of them. Of a customer who has none `"auto"` gives their own products at most half of the places. Offline, 1,399 small shops of two marketplaces were asked, and `"own":10` afterwards, of 0.6.1 ([record](BENCHMARKS.md#what-the-rule-of-seven-costs-2026-12-31), D423). In shops where fewer than 10 customers can teach the ranker 0.7.0 orders the new items by other weights. Offline no kind of shop lost right items for certain by that ([record](../bench-results/small-shops/seven.md), D439):

- **At `megamarket`** 1% of the order lines are of such products in the middle shop. Customers bought 7% to 21% fewer of the ten items with `"auto"` than with 0.6.0. With `"own":10` they bought 6% and 2% more than with 0.6.0's `"auto"` at 200 and 800 customers, and as many at 3,200.
- **At `marketplace`** it is 27% in the middle shop, and `"auto"` loses nothing for certain. `"own":10` finds 4.0% and 0.9% more than 0.6.0's `"auto"` at 400 and 800 customers, and 1.6% fewer at 3,200.
- **At small shops cut from a cosmetics shop,** with 20% and 56% of such lines, `"own":10` found 4.5% and 9.3% fewer than `"auto"` ([a second count](../bench-results/recommend-people/reader/README.md#own-10-or-auto)).

Up to about 10 order lines per item a simple list was as good as 0.5.0's `"auto"` or better at most shops: what the customer bought most often, of equals what sold more in the last 14 days, then best sellers ([D249](DECISIONS.md#d249-what-050s-own-auto-gets-in-small-shops-a-simple-list-is-as-good-or-better-until-an-item-has-about-10-order-lines)).

With `"auto"` the bundle decides, for each customer, how many places go to such items and to which: those that are likelier to be bought than the other items that would stand there. It learns this from your export, so build a bundle with this release first. Some customers get ten, others one or two. Offline, of ten items by 0.5.0, customers bought this many within 28 days ([record](BENCHMARKS.md#the-ranker-of-trees-on-new-data-2026-12-25), D164). The last three columns were counted with the ranker before 0.5.0's (`bench-results/again/confirm.md`, D194):

| | `"own":5` | `"own":"auto"` | of these new to them, `"own":5` | of these new to them, `"auto"` | answers with 8 or more own items, `"auto"` |
|---|---:|---:|---:|---:|---:|
| X5, a supermarket | 2.42 | 3.07 | 0.41 | 0.13 | 86.0% |
| Ta-Feng, a grocery | 0.73 | 0.94 | 0.13 | 0.06 | 45.5% |

Other customers of X5 bought 3.14 of ten by 0.6.0's `"auto"`, 1.95% more than by 0.5.0's, and 0.17 of them were new, 1.32% fewer (D340).

So little is left for new items. A page with a second shelf for those sends two requests, at the same time if it likes, here for a customer of README.md's made-up shop:

```bash
curl -s localhost:8080/v1/recommend -d '{"user_id":"2000","k":10,"own":"auto"}'    # buy again: the items with "own": true
curl -s localhost:8080/v1/recommend -d '{"user_id":"2000","k":10}'                 # new for you: all of them
```

The shelves for [Shopify](SHELF-SHOPIFY.md) and [WooCommerce](SHELF-WOOCOMMERCE.md) are the second, so the first takes a page of your own.

No item is on both, since an answer without `own` holds none of the customer's own. If the first shelf shows the other items of its answer too, send the second request after it with their IDs in `exclude`. Leave the first shelf out for a customer without own items.

The own items still come first with `"auto"`, and since every `score` is then on one scale, a shop that wants one list sorts the answer by `score`. Do that on your server and give the page the IDs alone, since the scores [tell of others' purchases](#what-a-list-tells-of-another-customer). Ask for as many items as the shelf shows, or the new ones are hidden behind the own. Build a new bundle each week: at an electronics shop `"auto"` had nothing over `"own":5` with one 28 days old (D193). Where fewer than 50 customers of your newest orders bought an item again, that says too little of what people buy again in your shop, so what five other shops taught decides with it; the build says which it was (D190, D191, D259).

**Leave out what nobody buys twice,** such as a coffee grinder, on the page that shows these items: `own` does not know which goods last, and neither does the bundle. Take them from your shop's categories and send their IDs in `exclude`.

**`"auto"` also shows what a customer bought days ago, even on the same day,** if people buy it again: it does not wait until something is used up. If that looks wrong on your page, send in `exclude` what the customer bought in the last days too, as many days as your goods last.

Events of every kind count, since a stored history does not hold the kind. If you send views to `/v1/events`, the own items are the ones a customer viewed most: send purchases alone, or leave `own` out. Send each with the time your export will give it: the event and the export's row are then one purchase, and two if the times differ by a millisecond (D094).

**Do not send a return.** There is no event for it. One with `"kind":"refund"` or `"cancelled"` is answered with 202, and with the time of the return it counts as one more purchase, as it did with 0.6.0. Leave the order out of the next export, as README.md says.

On a wholesale shop, offline, 5 of 10 own places made the answered items that the customer bought within the week 2.74 times as many and kept 0.57 of the hits on new items ([BENCHMARKS](BENCHMARKS.md#own-places-on-a-wholesale-shop-2026-12-22)). The customers may have bought them without being shown them, so test it on yours. Let every request of the shelf ask for `own` and hold it back in one arm, with a third number that bounds the arm's own places:

```bash
bin/gateway -bundle data/shop/bundle/<version> -history-retention 8760h \
  -ort-lib tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1 \
  -preload data/shop/Shop.train.csv.gz,data/shop/Shop.valid.csv.gz,data/shop/Shop.test.csv.gz \
  -experiment own-v1 -arms control=ranker:50:0,treatment=ranker:50 -exposure-log
```

A page that sends no `own` gets the same answers in both arms. The exposure log gives as `own` how many of `items`, from the first, are own items. `recserve_own_places_total`, by `result`, counts the places the answers were asked for and that the arm allows: `filled`, or `unfilled` for want of own items (D092).

## What a list tells of another customer

**A list reads of a customer's purchases only the products that at least seven customers bought, this one among them.** Each of the seven bought something else too. What fewer bought brings no other product into the list. The product itself stays the customer's own: it is not shown as new, and `own` still shows it, with `"auto"` at a place that others' purchases of it move, as said below. A customer of whom nothing can be read gets the best sellers. These take a product of the last 14 days only once five customers have bought it (D420, D421).

**0.6.0 and before had no such rule.** Whoever ordered a product that only one or two others bought was shown mostly what those others bought. No name was shown, but somebody who knew that a friend had the product learned what else the friend bought. Move to this version [with a round today](#from-061-to-070), and clear the pages that your shop keeps in a cache.

Somebody new orders one product. Of the first four that they are then shown, so many in a hundred are there because of one certain customer who had bought it before. Each kind of shop has its mean, and the lowest and the highest stand here, of three shops of public orders, whole and cut to 2,000 orders, and three sizes of made-up ones ([record](../bench-results/recommend-people/measured.md)):

| Customers who had bought the product before | 0.6.0 | 0.6.1 |
|---|---:|---:|
| 1 | 4.9 to 82.7 | 0.0 to 1.4 |
| 2 | 4.1 to 44.0 | 0.0 to 1.7 |
| 3 to 5 | 2.8 to 25.6 | -0.1 to 1.3 |
| 6 to 10 | 1.4 to 14.4 | 0.4 to 11.7 |
| 11 to 20 | -0.5 to 13.6 | 1.4 to 13.6 |

The highest figures of the last three rows, but for the 1.3, are of a whole shop with every order, as a gateway has them, and were counted apart ([record](../bench-results/recommend-people/reader/README.md)). All others leave out the newest orders of the three shops.

**What somebody can still learn,** with figures from [this record](../bench-results/recommend-people/reader/README.md):

- **From six other customers on a list tells what it told before.** The rule counts the customers of a product and does not ask how much each of them bought. One customer who bought much more than the others can fill most of the list: at the cosmetics shop a product had eight customers, and all of the first four came from one of them.
- **Six or seven addresses open a product to the rule.** Each orders the product and one same popular one, beside the one real customer who had bought it. One mailbox is enough for all of them: `jane+1@example.com` and `jane+2@example.com` are two addresses, and each is a customer. After the next round 65% of the first four were what this customer had bought at a cosmetics shop, 54% at an electronics shop and 76% at made-up ones. With another customer in that place it was 4% and 1% at the first two. A short `RETENTION` does not help: the bundle learns from the whole export, so a purchase of more than a year ago is told too. What you can see of it is several new customers who bought the same two products.
- **Such orders can cost nothing or little:**
  - one that nobody has paid yet. Leave these out of the export.
  - one with cash on delivery on WooCommerce, which is `Processing` at once. The plugin waits until you complete it, and so does the export with [its second line](SHOPS.md#woocommerce).
  - one for a free product, or with a coupon for the whole price, on either shop system. The export has it as any other.
  - one on Shopify whose payment is only `authorized`, and which is cancelled before you take the money. It counts until the round after that.
  - one whose product is sent back while a cheap one is kept, which an export does not show.
- **The `score` tells when others bought a product, however few they are.** With `"own":"auto"` the score of a customer's own product weighs its latest orders, its first one and how many buy it again. Whoever knows that one other customer has the product sees at once that somebody bought it again, and from two looks a week apart the day of that customer's first purchase. After the next round it can often say too whether it was that customer or somebody new. The other products' scores move with each purchase as well. So sort on your server, and give the page the IDs without `score`. The order still tells a little: such a product can come in or move up. A number, as `"own":5`, goes by the customer's own purchases alone.
- **An order that is returned or cancelled** counts until a bundle from an export without it serves. With the bundle of the week before it counts again.
- **In a shop of a few hundred orders** the best sellers end with products that only one customer ever bought, and the shelf of a small category can hold little else. With 700 orders these were 43% of the products on the categories' shelves of a cosmetics shop that had four to show, and 74% at an electronics shop. They are the same for everybody and do not say who bought them.
- **Whoever opens a customer's own page** sees what is made from that customer's purchases, and with `own` the purchases.

If you sell what people keep to themselves, [leave those products out](SHOPS.md#products-that-people-keep-to-themselves) of the list for sale all the same.

## Item pages

**Did your item pages show `/v1/similar` of 0.2.0 to 0.5.0?** The page of an item that only a few customers bought could show everybody what else these customers bought. With 0.6.0 an item stands beside another as bought with it only if at least five customers bought both. In a small shop the best sellers that fill the page may still come from one customer's orders ([more](#what-an-item-page-still-tells)). [Upgrade with a round](#from-050) and clear your cached pages. If you cannot upgrade yet, take `/v1/similar` off your pages, since no setting mends it. Ask `/v1/recommend` for a customer ID that nobody has, as `{"user_id":"item-page","k":10,"exclude":["sku-07"]}`, where `sku-07` is the page's item. That gives the best sellers. And let nobody outside your shop reach that gateway without a [token](#a-token-on-the-api).

`/v1/similar` lists what customers bought with one item:

```bash
curl -s localhost:8080/v1/similar -d '{"item_id":"sku-07","k":10}'
```

```json
{"items":[{"id":"sku-31","score":1,"source":"cooc"},{"id":"sku-12","score":0.5,"source":"cooc"},{"id":"sku-03","score":1,"source":"popular"}],"model_version":"ae595ab7a10a","degraded":[],"coverage":null}
```

Two sources fill the places in turn, and `source` marks each item:

- **`cooc`** is what customers bought with the item, at any time in the export, up to 50 items, the one that the most customers bought first. An item is there only if at least five customers bought both, and at least five others bought the asked one without it. So the asked item needs ten buyers to have any.
- **`popular`** is the best sellers of the item's category, if your list for sale names [categories](#category-pages), and then those of the whole shop. They fill what is left, and for an item with few buyers they are the whole answer. If the item is in several categories, it is the one with the fewest items, among those that have one to add to the page. A page that should show only what goes with the item leaves them out.

Scores compare only within a source. What goes with an item is the bundle's, so events that arrive while the gateway serves change only the best sellers. An item the bundle does not hold, as one first sold after it was built, is answered 404: show the answer of `/v1/recommend` to a user without a history there, and build again soon.

**In a small shop most item pages may be best sellers alone,** those of the item's category first. With 2,000 orders that was so for all pages of an electronics shop, for 93% at a cosmetics shop and for 37% at a wholesaler, by purchases ([record](../bench-results/pages/people-rows.md)). Without categories such a page says no more than a list of best sellers, and may not be worth the work. The metric `recserve_similar_items_total` below shows it for your shop.

The answer is the same for every customer. Name in `exclude` what this customer already has. An A/B arm does not change it and the exposure log does not hold it. A growing count of `recserve_http_requests_total{route="similar",code="404"}` is the sign of an old bundle: your pages show items it does not hold. `recserve_similar_items_total`, by `source`, counts the items of the answers given, without those 404s: its share of `popular` is the share of places for which too few customers stand behind anything else. If it is all of them, the bundle was built before 0.6.0, and the gateway's log says so.

On a wholesale shop's orders, offline, 16.0% of the items so answered were bought the same day as the asked one, against 9.8% of the best sellers. For what the shop's customers bought next, after that order, the two were level, 7.5% and 7.6%. Where people buy one item at a time the gain is small: for Amazon's Musical_Instruments the next item was among the 10 for 4.1% of the customers, and for 3.1% with the best sellers ([BENCHMARKS](BENCHMARKS.md#item-pages-that-five-customers-stand-behind-2026-12-31)).

### What an item page still tells

An item page shows what customers bought, so somebody can still guess a part of it. The figures are for shops of public orders ([record](../bench-results/pages/people-attack.md)):

- **Where customers buy hundreds of items,** the page of an item with 6 to 20 buyers tells more of one of them than with 0.5.0. At a wholesaler 1.35 of its ten items, on average, were there because of a known buyer's own orders, where it was 0.89. At two retail shops, cut to 2,000 and to 10,000 orders, it was under 0.1, where it had been about 1 or more. Single pages tell far more: a second reader found, at the wholesaler with 2,000 of its orders, one with all ten such items, and one with 7 at the cosmetics shop with all of its orders ([their figures](BENCHMARKS.md#a-second-readers-figures)).
- **Who compares a page with the one of the week before** sees which items came in. Of those that came in in the week in which a certain person bought the asked item, this person had bought 30% to 61%. Without their orders it would have been 8% to 29%.
- **Who knows two purchases of a person** can look for the items that go with both. At the wholesaler with 2,000 orders the person had bought 26% of these, and 16% where their orders were not counted.
- **Who orders under nine addresses** can test dozens of products at once. Four of them order the asked item and all the products in question, and five order the asked item alone. Once a bundle is built from an export with these orders, the item's list holds those of the products that at least one other customer bought with it, and none of the rest. One week is enough. It costs nothing where your export has orders that nobody has paid yet, so leave those out ([WooCommerce](SHOPS.md#woocommerce)). A [round without an export](#a-round-without-an-export) still has the orders that were cancelled after they were paid.
- **The best sellers of a small category** are items of it that somebody bought, and no sign that anybody bought them with this one. Where few items of a category ever sold, they can be one customer's. This is new since 0.6.0, whose pages went from the row to the best sellers of the whole shop. Of the ten items on the page of an item with one buyer so many were there because of that buyer ([record](../bench-results/visits/fills.md)):

  | Small shops cut from | 0.6.0, on average | at most | now, on average | at most |
  |---|---:|---:|---:|---:|
  | an electronics shop (`events`) | 0.00 | 1 | 0.05 | 6 |
  | `retailrocket` | 0.06 | 2 | 0.21 | 8 |
  | a marketplace | 0.03 | 2 | 0.28 | 7 |
  | a cosmetics shop | 0.05 | 2 | 0.47 | 8 |

  **To have an item's page as with 0.6.0,** leave its cell `categories` empty in the list for sale, each week. After the row come the best sellers of the whole shop then, and the item is on no shelf of a category.
- **The best sellers of the shop** follow an order that you send only where it makes at least five customers of a product in the last 14 days. The others are those of the whole export and change with each new bundle. In a very small shop the end of that list is products that one or two customers ever bought, and it stands on many pages, also of items that have nothing to do with them.

The products that you leave out of the list for sale, as said above, are on none of these pages.

## Category pages

`category` in a request keeps the answer to the items of one category:

```bash
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10,"category":"Clothing > Hoodies"}'
```

- **The categories come from the list for sale:** a column `categories` beside the item, as `"Clothing > Hoodies, Sale"`. A comma parts two of them, and `\,` is a comma in a name. An item is also in each category above its own, here `Clothing`. [WooCommerce's export of products](SHOPS.md#woocommerce) is such a list as it is, and `shopify` writes one from the types and tags of the products.
- **The answer** is the customer's own, from the whole history, and `own` gives places to what they bought in that category. A stranger gets first what at least five customers bought of it in the last 14 days, then its best sellers of the whole export. If fewer than `k` items are left, that is all: none of another category comes in.
- **A name that the bundle does not know is a 404.** It is compared letter for letter. A category that is on the list, but of which nothing has sold yet, gives an empty list.
- **A new list takes effect with its bundle,** each week. [Items out of stock](#items-out-of-stock) stay out at once.
- **`coverage`** is `{"shards":1,"answered":1}` where the list follows the customer's purchases, since the gateway searches the category itself, and `null` where it is of best sellers, as without `category`.
- **To ask for 100 items and keep those of the category** finds few of them. In a check on two of Amazon's catalogues a stranger's page stayed empty in 95 of 100 categories of 8 to 12 items ([record](../bench-results/category/table.md)).

## Items out of stock

Tell the gateway on its admin port what you cannot sell now, and no answer holds it, those of `/v1/similar` and the `own` places included:

```bash
curl -s localhost:8081/v1/admin/out-of-stock -d '{"items":["sku-03","sku-24"]}'              # the whole list in place of the one before; [] clears it
curl -s localhost:8081/v1/admin/out-of-stock -d '{"add":["sku-07"],"remove":["sku-24"]}'    # one item sold out, one back
```

```json
{"items":2,"previous_items":2,"unknown_items":0}
```

- **`unknown_items`** counts the items of your call that the bundle does not hold, and `unknown` names the first 10: they never sold, or the call writes their IDs another way than the export. They stay on the list, since a later bundle may hold them.
- **Kept in Valkey** with `-valkey-addr`, so one call to one gateway does: the others follow within a second, or go on with their last list for up to 5 seconds without a word if Valkey stops answering just then. A gateway started again has the list before its first answer, and a swap leaves it as it is. Without `-valkey-addr` it is in that gateway's memory, as the answer's `warning` says: send it to each gateway and again after each start. `weekly.sh` starts a gateway of docker compose again, so there send it after each round too. The [last lines of the round](#the-last-lines-of-a-round) say so if the gateway had a list.
- **While Valkey does not answer** a gateway goes on with the last list it read, and from 5 seconds on every answer reports `stock_unavailable`, since the list may have changed. A gateway started meanwhile knows no list and reports it at once. A change is answered 503: send it again.
- **After an unclean stop of Valkey** the list is whole with `deploy/compose.yaml`, but for a change in the last second or two before a [power cut](#after-a-power-cut). A Valkey of your own without the append-only file, or after a power cut, may have lost changes, also while the gateways ran on, and no answer says so: send the whole list again.
- **A gateway of 0.3.0** does not read the list, and Valkey keeps it. If you go back to 0.3.0 and later forward again, that old list holds from the first answer on, so send the whole list then too.
- **Up to 100,000 items.** Every answer reads the list: on a 4-vCPU cloud VM 1,000 items added under 1 ms to an answer, 10,000 1 to 2 ms, and 100,000 5 ms, or 9 ms with the shards on replicas. Build again without the items that stay out ([tools/bundle/README.md](../tools/bundle/README.md#from-one-csv)).
- **The result cache** finds an answer only under the list it was made with, so a list that changes every few seconds leaves it little to do. The same list sent again changes nothing there.
- **A list that nobody sends any more** shows in `recserve_out_of_stock_updated_timestamp_seconds`, the time of the last call, one that changed nothing included. Write an alert with your own span, as `time() - recserve_out_of_stock_updated_timestamp_seconds > 3600`. `recserve_out_of_stock_items` is the length of the list (D112).

`exclude` in a request adds to the list for that one answer, as for the items the page shows already.

The next best items take the places. Where a customer's own candidates run out, and for a customer without a history, those are the best sellers that follow: each item that at least five customers bought in the stream window, then the bundle's list, which ends at 500 items (D105, D421). Once both are used up, the answer is shorter than `k`, with nothing in `degraded`: from a bundle without a stream window a customer without a history gets 5 items of 10 with 495 of its list of 500 out, and none with all of them. If hundreds of your best sellers can be out at once, build with a stream window (`--stream 14`), build again without the items that stay out, so that the list holds 500 others, or fill the places left on the page yourself.

## New items

An item that nobody has bought yet is in no answer, so show your new arrivals on the page in a shelf of their own; `split` counts how many of the items in `--for-sale` have no purchase (D114).

## A token on the API

By default anyone who reaches the gateway's port can ask for recommendations and write events. With `-api-token-file`, `POST /v1/recommend`, `POST /v1/similar` and `POST /v1/events` need the header `Authorization: Bearer <token>`, and answer 401 without it before `-max-rate` and `-max-inflight` count the request; `/livez`, `/readyz` and `/metrics` stay open for probes and scrapes, and the admin API still has no authentication (D086). The file holds the token alone. The gateway reads it once at start, drops one trailing newline, and does not start if the token is then empty or holds whitespace or a control character. To make a token, start the gateway with it and send it, here with curl reading the header from a file so that the token stays out of its command line:

```bash
(umask 077 && openssl rand -hex 32 > token)
bin/gateway -bundle data/bundle/<version> -api-token-file token
curl -s localhost:8080/v1/recommend -H @<(echo "Authorization: Bearer $(cat token)") -d '{"user_id":"AFFZVSTUS3U2ZD22A2NPZSKOCPGQ","k":10}'
bin/loadgen -split data/Video_Games.test.csv.gz -rate 200 -duration 30s -api-token-file token
```

**In a container** the gateway runs as user 65532, and a file that you alone may read stops its start with `permission denied`. In the directory that it has at `/data`, as root:

```bash
(umask 077 && openssl rand -hex 32 > token) && chown 65532 token && chmod 400 token
```

Then add `-api-token-file=token` to the gateway's flags: at the end of `docker run`, or under `command` in `compose.yaml`. The shop sends the token too, a WooCommerce shop with [the plugin](SHELF-WOOCOMMERCE.md) by its `wp-config.php`. The report of `weekly.sh` then has `no answer` in place of the three customers' lists.

The gateway speaks plain HTTP, so the token crosses the network as it is: beyond a network you trust, put a proxy that terminates TLS in front of it.

## Replicas

By default the gateway holds the shards itself. To put them on replicas, here two shards of two replicas each, start `annshard` processes over the directory that holds the bundle versions and name them to the gateway, shards separated by `;` and a shard's replicas by `,`:

```bash
for port in 9101 9102 9103 9104; do bin/annshard -addr 127.0.0.1:$port -bundles data/bundle & done
bin/gateway -bundle data/bundle/<version> -shard-addrs "127.0.0.1:9101,127.0.0.1:9102;127.0.0.1:9103,127.0.0.1:9104"
```

With `deploy/compose.yaml`, add `shards` to `COMPOSE_PROFILES` and this line to `.env`, and run `docker compose up -d`. The replicas look for bundles in the directory that holds `BUNDLE`:

```
SHARD_ADDRS=annshard-0:9090,annshard-1:9090;annshard-2:9090,annshard-3:9090
```

`weekly.sh` puts each bundle into a directory of its own, where these replicas do not look, so its swap fails and the old bundle stays. With replicas, build [by hand](#the-next-export-by-hand), write the new `BUNDLE` and `PRELOAD` into `.env` and run `docker compose up -d` (D185).

A replica that was down is asked again some seconds after it listens, since a gateway tries it every 5 seconds or so and looks its name up each time (D177). Until then its shard has only the other replica, so leave that one alone until `recserve_shard_replica_ready` is 1 for both.

A replica has no settings of its own: the gateway tells it which shard of which version to load, at start and in a swap, so every replica needs each bundle under its `-bundles` directory, in a directory named by the version, before the gateway is given it. The replicas' port has no TLS and no authentication (see [Limits in detail](#limits-in-detail)).

## Large catalogs

**A weekly round needs 8 GB of memory with 3,000,000 order lines and 32 GB with 10,000,000,** for a build beside the gateway that serves. Kafka and Valkey come on top. Measured on made-up orders, on 4 vCPUs, of which a build uses one ([records](../bench-results/big-build/README.md), D195):

| Order lines | Items | Split | Build | Whole round | The gateway, after its start and at the swap |
|---|---|---|---|---|---|
| 3,000,000 | 97,000 | about 1 minute, 1.3 GiB | 3 to 5 minutes, 2.6 GiB | 5 to 6 minutes | 2.3 and 3.7 GiB |
| 10,000,000 | 290,000 | 3 to 4 minutes, 4.1 GiB | 10 to 14 minutes, 5.2 GiB | 19 to 21 minutes | 7.3 and 13.0 GiB |

**A round without an export** reads 1,000,000 purchases from Kafka in 3 seconds and 10,000,000 in 33, with under 300 MB. Its split takes as long as that of an export with as many lines: 8 minutes and 8.5 GiB for 10,000,000 purchases on top of 10,000,000 lines ([record](../bench-results/weekly/events.md#time-and-memory)).

The larger round ended on 16 GB too, with 2 GB to spare and nothing else running. To [compare two bundles](../tools/bundle/README.md#which-bundle-to-serve) takes a gateway for each, which at 10,000,000 lines are 7 GiB apiece. A build takes longer with more items, with longer histories, and with more customers up to the 5,000 from which the ranker learns at most (D160).

If memory runs out in a weekly round, Linux ends the round's container before the gateway that serves (D158). The round then says so and stops with status 1, and the old bundle stays. Give the machine more, or move the gateway and its round to a larger one.

Each shard is searched exactly by default. The measurements give two sizes. With 25,612 items exact search answers within its deadline: 24,070 item vectors of 64 numbers take a median of 0.196 ms on one core, of 256 numbers 0.481 ([BENCHMARKS](BENCHMARKS.md#exact-search-over-the-catalog-served)). With 1,000,000 items in two shards at 1,000 requests/s it ran past the vector stage's budget on each of three 8-vCPU machines, and a mean of 99.43% to 99.98% of the answers reported `vector_timeout`; with `-shard-mode hnsw` the same catalog passed ([BENCHMARKS, R1](BENCHMARKS.md#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc)). No size between them was measured, so between them watch `vector_timeout` in `recserve_degraded_total`, and use HNSW once it shows at your rate.

```bash
bin/gateway -bundle data/bundle/<version> -shard-mode hnsw -prepare-timeout 15m \
  -shard-addrs "127.0.0.1:9101,127.0.0.1:9102;127.0.0.1:9103,127.0.0.1:9104"
```

HNSW loses little: recall@10 is 0.99985 against exact search at 1,000,000 items. Its graph takes time to build, at start and in each swap: 103 to 175 s for a shard of 500,000 items with one worker. With replicas that runs into `-prepare-timeout`, 2 minutes by default, so raise it, as those runs did to 15 minutes.

## Kafka and Valkey

`make infra-up` starts Kafka and Valkey in Docker (`deploy/compose.yaml`). With `-valkey-addr localhost:6379` the gateway keeps the user histories and the result cache in Valkey, where every instance shares them; without it they stay in the process. With `-kafka-brokers localhost:9094`, `POST /v1/events` produces to the `events` topic and answers 202 once the broker has the events; they reach the histories through the ingest consumer, so a request may not see an event sent just before it. Each record carries the time the gateway handed it to the producer; `recserve_ingest_freshness_seconds`, on ingest's metrics, and `recserve_stream_freshness_seconds`, on those of a gateway that keeps the stream state, give the seconds from then until the event is in its user's history and in the state (D075). Without the flag the gateway writes the histories itself and a request sees the events sent before it.

`-history-retention`, on the gateways and on ingest with one value, bounds what is kept, by event time: a request reads its user's latest 500 events in the span before its time; in Valkey each write of a user's events deletes theirs older than the span before the newest of them and sets the history to expire one span later, while a gateway that keeps the histories itself deletes every user's events older than the span before the newest event it has taken from anyone; and a gateway's stream state drops what no read at the newest event's time takes, keeping its own events for two spans so that late events still pair, and each item's first event time whatever its age, for `item_age` (D081, amended). The default, 0, keeps every event, so memory grows with each one, and `make up` and the benchmark scripts set none, since any span shorter than 8,716 days changes the inputs of M8 and R3 on Video_Games (D081). In production set it, such as `8760h` for a year, on every gateway and on ingest; ingest records its value in Valkey at start, under the key `history-retention`, and a gateway with `-kafka-brokers` whose value differs exits at start, or as soon as Valkey answers it, naming both (D082). To change it, restart every ingest replica with the new value and only then the gateways, since each ingest records its value as it starts and the last one to start decides the key. A gateway checks only at its start, so one still running reads with the old span until it restarts. Size Valkey's `maxmemory` for every history of one span, about 87 bytes per event of long histories, besides the result cache, and set `maxmemory-policy volatile-ttl` with `maxmemory-samples 10` as compose does: on a full 40 MB Valkey of 9,000 histories and 6,000 cache entries, the default 5 samples evicted 99 histories while 1,776 cache entries remained, and 10 evicted none (D033, amended); a gateway that keeps the stream state needs about 280 bytes per event of two spans (D081), about 41 bytes for each distinct item ID it has ever received, including IDs no bundle knows, whose first event time it keeps (D081, amended), and 8 bytes per row of its `-preload` files, whose event IDs it keeps to take a record of one once (D062, amended). A bundle whose stream window is longer than the span is refused, and so are one built for another span and one whose ranker has no stream window, which is trained on whole histories: build a bundle with a ranker and a stream window with `make bundle ... RETENTION=DAYS`, the span in days, so that its ranker is trained on the histories and co-occurrence rows the gateway reads, and build it again before changing the span (D081, amended).

`make bench-retention` measures what `RETENTION=365` costs a ranker. On Video_Games' valid split, with `ENCODER=onnx RANKER=1 STREAM=14 RECENCY=1`, a seeded fifth of the 14,239 users with train events and a valid item, 2,847, is held out of both rankers, built with the retention and without; 62% of them read an empty history with the retention. Their ranker recall@10, 0 for a user whose valid items are not among the candidates, is 0.0649 with the retention against 0.0655 without, a difference of -0.0006 with a 95% interval over users of -0.0045 to +0.0033: on one category and one seed, no measurable recall@10 cost ([bench-results/retention](../bench-results/retention/Video_Games.txt)).

A gateway starts without Valkey too. If it cannot reach the server, or the server is still loading its snapshot, it logs a warning and serves: answers report `history_unavailable`, and `/v1/events` answers 503 on a gateway without Kafka. Once Valkey answers it checks `-history-retention`, writes the `-preload` files into it and logs `Valkey reached`; only from then on does it read the histories. A retention that differs from ingest's stops it at that point, and a server that asks for a password stops it whenever it answers, as the gateway has none to give. A wrong address looks like a server that is down, so it shows in the warning at start and in the alert `AnswersDegraded` (D097). Ingest does exit without Valkey: whatever runs it must start it again.

Start order with Kafka: `make infra-up`, then `bin/ingest -kafka-brokers localhost:9094 -valkey-addr localhost:6379`, which creates the topic and starts once its partitions take records, then the gateways. An ingest that was killed and is started again logs `consuming` at once and takes events after about 10 seconds: Kafka gives it the partitions once the killed one has been silent for `-session-timeout`. One stopped with SIGTERM hands them over at once. A gateway started earlier answers 503 on `/v1/events` until then. One whose bundle names a stream window waits up to a minute for the topic at start, or else exits, if a broker answers and does not hold it.

A bundle that names a stream window (`make bundle ... RANKER=1 STREAM=DAYS`) is served from the stream state, which the gateway builds at start from the `-preload` files. With `-kafka-brokers`, after the preload and before it reports ready, it reads every partition of the events topic from the first record stamped a span before its start, the bundle's window or with `-history-retention` two spans, or without a retention from the last event of its preload files if that is earlier, up to the end offsets it lists after the preload, then every event produced after, so a restarted gateway's state holds the events since then which its preload files lack (D062, amended); without the flag it takes the events of its own `/v1/events` only. If no broker answers for 10 seconds meanwhile, it serves without the events it has not read ([below](#a-start-without-kafka)). Ingest creates the topic with the brokers' default retention, 7 days, so set the topic's `retention.ms` to at least the span the gateway reads back. Without a retention and with preload files that span reaches back to their last event, so the topic must keep every record since then, with `retention.ms` -1 unless preload files exported more recently move that event closer, and each restart reads all of those records before the gateway reports ready, a start that grows with the topic. The compose broker keeps records for `KAFKA_RETENTION_HOURS`, two years by default; kind runs no Kafka. Kafka may have deleted records of the span, or only older ones, as the offsets do not tell which, where a partition's first record stamped since the span's start is its first record left, at an offset above 0, or where no record is left before its end offset and its first offset is above 0. It has deleted records unread where a fetch starts past the record the gateway asked for, as the client then resumes at the first record left. In each case the gateway logs a warning naming the partition and the time from which its state holds every event of the topic: a millisecond past the first record left, or past the listing of the end offsets where none is left before them. `recserve_stream_complete_from_timestamp_seconds` gives the latest such time, or else the span's start (D062, amended). Each record is stamped by its producer's clock, and the stamps of several gateways' records are not in time order, so that time bounds only the events stamped by the clock of the record it comes from. A gateway started on a bundle without a window keeps no state and rejects one with a window in a swap (D062). With `-stream-scan` the gateway keeps the stream state as before D070: each co-occurrence row it reads counts and sorts the item's pairs, and each popular list counts and sorts the window's events, as the evaluation's state does; only a popular read over the same events as the last one, with no event added since, returns that read's list. By default it keeps the counts ranked as events arrive, and its reads are the same (D070).

### A start without Kafka

A gateway whose bundle names a stream window and whose brokers do not answer for 10 seconds at the start logs `no Kafka broker answers` with the reason and serves what it has: the bundle, the `-preload` files, and the histories in Valkey. Its best sellers and co-occurrence rows then lack the events of the topic. Each answer that reads them reports `stream_incomplete`, `recserve_stream_caught_up` is 0, and `AnswersDegraded` fires after 10 minutes; `/v1/events` answers 503. The gateway goes on asking. Once a broker answers it reads the events it missed, logs `the events topic is read`, and the answers are whole again (D103). On 4-vCPU cloud VMs a million events took about 10 s for two made-up shops, about as long as a start with Kafka up takes for them, and about 40 s for the orders of UCI Online Retail II. Until then the answers report `stream_incomplete`, and at 50 requests a second their p99 was 12 to 37 ms, against 4 ms before. `recserve_stream_lag_records` counts down the records that are left.

A wrong address looks like a broker that is down, so it shows in the same places: the log line names `-kafka-brokers` as given and what became of the connection. Two mistakes end the start: an address that cannot be read, as one whose port is no number, and a topic that a broker says it does not hold for a minute. In a gateway that serves already, the second is logged and does not stop it.

## Kafka and Valkey in Docker

[deploy/compose.yaml](../deploy/compose.yaml) runs a gateway, ingest, Kafka and Valkey on one host from the released images, with the [production settings](#production-settings), and needs no other file of this repository.

**If your directory has a `.env`,** as with the `compose.yaml` of SHOPS.md or after a round of `weekly.sh`, keep it and go by [these commands](SHOPS.md#three-weeks-of-four-without-an-export). If you have no `compose.yaml` yet, `docker rm -f recserve` stands for the first of them.

Without a `.env`, in the directory of [README.md](../README.md#your-own-data), with the `day1` that `split` and `build` made there and no other container on ports 8080 and 8081 (`docker rm -f recserve`):

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/compose.yaml
echo "COMPOSE_PROFILES=app" > .env
echo "BUNDLE=day1/bundle/<version>" >> .env
echo "PRELOAD=day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz" >> .env
docker compose up -d
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'    # a returning customer
curl -s localhost:8080/v1/events -d '{"events":[{"user_id":"1042","item_id":"sku-25","ts":'$(date +%s000)',"kind":"purchase"}]}'
docker compose restart gateway
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10,"own":1}'    # what they bought is still known
```

The gateway answers once `docker compose logs gateway` says `serving`. The other variables of `.env` have defaults, and the head of the file lists them: `RETENTION`, 8760h, for the gateway and ingest alike, which the build's `--retention` must match in days; `KAFKA_RETENTION_HOURS`, two of those spans; and `VALKEY_MEMORY`, 1gb, for 87 bytes per event of one span. All ports are open to this host only.

- **Each week** run [`weekly.sh`](../README.md#the-next-export) in this directory, with a new export or [without one](#a-round-without-an-export). It writes the new bundle and its files into `.env`, starts the gateway again with `docker compose up -d --no-deps gateway` and checks that it serves the new bundle. The gateway does not answer while it loads its files, so run it at a quiet hour. A swap by hand needs the same: without it a restart goes back to the bundle before.
- **After a gateway was killed** Docker starts it again, and it answered after 2.9 seconds with 752,174 order lines on 4 vCPUs ([record](../bench-results/outages/start.txt)): 0.3 until the container runs, 1.2 to read the `-preload` files, 0.2 to read Kafka and 1.3 to make the bundle ready. With 2,141,417 lines of a supermarket the gateway served 11 to 12 seconds after it was started, and with 10,000,000 made-up lines after 86 to 96 ([more](../bench-results/outages/memory.md)). Your page has to leave the shelf out meanwhile, and a purchase that it sends then is lost.
- **A new version** comes with a round of `weekly.sh` ([commands](#from-061-to-070)), and from 0.4.0 or before by [commands of its own](#from-040-to-060). If you run 0.2.0's file, move its data first ([below](#from-the-compose-file-of-020)), since the new file would delete it.
- **To go back,** keep the new `compose.yaml`, write `TAG=0.3.0`, the version you had, into `.env` and run `docker compose up -d` again ([more](#going-back-to-an-older-version)).
- Kafka and Valkey keep their data in two volumes. `docker compose down` leaves them, `docker compose down -v` deletes them.
- The [alerts](#alerts) need Prometheus: with the repository's `deploy` directory in place of the one file, `COMPOSE_PROFILES=app,monitoring` starts it, with Grafana.
- It is one host, with one Kafka broker and one Valkey: when it is down, all of it is.

## From 0.4.0 to 0.6.0

**The commands go to 0.7.0 at once.** With 0.6.0 a list shows [what single customers bought](#what-a-list-tells-of-another-customer).

The new gateway refuses a bundle with a ranker that 0.4.0 or before built, and a 0.4.0 gateway refuses the new bundle (D151). So build a bundle with the new image while the old gateway serves, and change both at once.

### The new bundle and its gateway

In the directory of `compose.yaml` and `.env`, with your next export, or with the same one again. The first line writes the version that you run into `.env`, if it is not there: without it the new `compose.yaml` would start the new gateway on the old bundle.

```bash
grep -q '^TAG=' .env || sed -i '1i TAG=0.4.0' .env
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/compose.yaml
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/weekly.sh
TAG=0.7.0 docker compose run --rm bundle split new-orders.csv day2 --for-sale new-for-sale.csv --last day1
TAG=0.7.0 docker compose run --rm bundle build day2 day2/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
cp -p .env .env.0.4.0
rm -f .env.before    # of a round of 0.4.0, whose bundle the new gateway refuses
grep -Ev '^(TAG|BUNDLE|PRELOAD)=' .env.0.4.0 > .env
printf '%s\n' TAG=0.7.0 "BUNDLE=day2/bundle/<version>" PRELOAD=day2/Shop.train.csv.gz,day2/Shop.valid.csv.gz,day2/Shop.test.csv.gz >> .env
docker compose up -d
```

`<version>` is the last line that the build prints. Give the split the options of your other exports too, such as `--timezone`.

The last command stops the gateway for a few seconds. Requests fail in that time, those with events too: send them again.

- **With several gateways,** give one after another its new image and its new bundle together, as one rollout does in Kubernetes. Until the last is done a customer can get a list from either.
- **`weekly.sh` is for the weeks after.** If you change `TAG` alone and run it, the old gateway refuses the new bundle, the round ends with status 1, and the old bundle is still served. Set `TAG` back then: a restart would start the new gateway on the old bundle, which it refuses.
- **To compare the two first,** build both from one split as [Which bundle to serve](../tools/bundle/README.md#which-bundle-to-serve) says, the one of 0.4.0 with its own image and without `--cutoff`, and start `bundle-a` with the gateway of 0.4.0 and `bundle-b` with that of 0.7.0.

### Back to 0.4.0

**With 0.4.0 the lists again show what single customers bought** ([what that is](#what-a-list-tells-of-another-customer)).

`.env.0.4.0` names the old image, bundle and files, and the new `compose.yaml` runs them, also after rounds of `weekly.sh`, as long as you keep the directories that it names:

```bash
cp -p .env.0.4.0 .env
docker compose up -d
```

- **Take `"own":"auto"` out of your page first,** or send a number as `"own":5`: 0.4.0 answers it with 400.
- **For the week after,** take the `weekly.sh` of 0.4.0 back too: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/deploy/weekly.sh`.

## From 0.5.0 to 0.6.0

**Go to 0.7.0 at once,** by [its commands](#from-050). With 0.6.0 a list shows [what single customers bought](#what-a-list-tells-of-another-customer).

**Keep the directories that `.env` names now** as long as you may want to go [back](#back-to-050), which needs the bundle that 0.5.0 built. Two rounds later neither `.env` nor `.env.before` names them. The first of the commands writes them down in `.env.0.5.0`.

### What changes in the lists

Offline, on orders that nobody here had read, the right items among ten over those of 0.5.0, with 95% intervals ([record](BENCHMARKS.md#the-lists-of-060-on-orders-nobody-had-read-2026-12-28), D340). A small shop's middle column has its own customers:

| | new items, without `own` | all items, `"own":"auto"` | new items, `"own":"auto"` |
|---|---|---|---|
| X5, a supermarket | +6.02% (+5.57% to +6.48%) | +1.95% (+1.87% to +2.02%) | **-1.32%** (-2.34% to -0.30%) |
| Amazon Health_and_Household | +7.21% (+4.75% to +9.69%) | | |
| Amazon Sports_and_Outdoors | +11.75% (+8.60% to +14.93%) | | |
| Amazon Pet_Supplies | +9.98% (+7.37% to +12.61%) | | |
| Amazon Grocery_and_Gourmet_Food | +11.22% (+8.45% to +14.04%) | | |
| these four, the mean | +10.04% (+8.65% to +11.43%) | | |
| `marketplace`, 203 small shops where 1 to 9 customers bought an item again | **-1.25%** (-2.42% to -0.22%) | +6.08% (+4.51% to +7.71%) | **-5.89%** (-7.08% to -4.74%) |
| 466 where 10 to 49 did | **-0.68%** (-1.04% to -0.31%) | +2.20% (+1.65% to +2.78%) | **-3.71%** (-4.24% to -3.18%) |
| 39 where 50 or more did | +0.09% (-0.44% to +0.62%) | -0.03% (-0.49% to +0.38%) | +0.25% (-0.32% to +0.82%) |
| `megamarket`, 177 small shops where 1 to 9 customers bought an item again | -0.72% (-4.77% to +3.14%) | +9.25% (+7.03% to +11.73%) | **-6.97%** (-10.63% to -3.36%) |
| 474 where 10 to 49 did | +1.84% (+0.67% to +3.06%) | +1.37% (+1.02% to +1.72%) | **-2.16%** (-3.69% to -0.53%) |
| 40 where 50 or more did | +3.93% (+1.82% to +6.10%) | -0.31% (-0.76% to +0.12%) | +6.37% (+2.73% to +10.23%) |
| both marketplaces, the mean, 1 to 9 | -0.99% (-3.03% to +1.00%) | +7.67% (+6.29% to +9.13%) | **-6.43%** (-8.39% to -4.53%) |
| 10 to 49 | +0.58% (-0.05% to +1.23%) | +1.78% (+1.46% to +2.12%) | **-2.93%** (-3.74% to -2.08%) |
| 50 or more | +2.01% (+0.94% to +3.17%) | -0.17% (-0.48% to +0.13%) | +3.31% (+1.46% to +5.28%) |

A bold change is a loss for certain. The small shops are cut from the orders of two marketplaces, and what was judged is the mean of the two ([every set](../bench-results/candidate-060/each-set.md)).

What 0.6.1 changes in the lists again is [below](#what-becomes-of-your-lists). With `"own":"auto"` the supermarket, and small shops where fewer than 50 customers bought an item again, show fewer new items that are bought. Ask for new items in [a second request](#items-to-buy-again), without `own`. At `marketplace` that finds fewer than with 0.5.0 too, 1.25% where 1 to 9 customers bought an item again and 0.68% where 10 to 49 did. No shop whose customers are traders themselves was judged.

### Back to 0.5.0

**With 0.5.0 the lists again show what single customers bought** ([what that is](#what-a-list-tells-of-another-customer)).

`.env.0.5.0` names the bundle that 0.5.0 built. `PRELOAD` stays as it is, so that the gateway still knows last week's orders:

```bash
sed -i -E '/^(TAG|BUNDLE)=/d' .env
echo TAG=0.5.0 >> .env
grep ^BUNDLE= .env.0.5.0 >> .env
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.5.0/deploy/weekly.sh
docker compose up -d
```

- **Take `/v1/similar` off your item pages first.** With 0.5.0 they can show again what a few customers bought ([Item pages](#item-pages)).
- **With `docker run`,** `docker rm -f recserve` takes the place of the last line. Then start the `docker run` that you had, with the image of 0.5.0 and the bundle and the files that `.env` names.
- **On Shopify** write `0.5.0` for the version of `recserve-bundle` in `week.sh`. If you have opened the gateway for the shelf, see [Back to 0.6.1](#back-to-061) first.
- **On WooCommerce** `week.sh` stays if it still has the line with `awk` and the file of the products has no `Name` and `Categories`. Otherwise put these two lines in the place of its last ones. They read the file with all four columns, which 0.5.0 cannot:
  ```sh
  { echo item_id; sed -nE 's/^([0-9]+),("([^"]|"")*"|[^",]*),1,.*/\1/p' wc-product-export.csv; } > for-sale.csv
  bash weekly.sh orders.csv --for-sale for-sale.csv --timezone Europe/Berlin
  ```
  If you [keep products out](SHOPS.md#products-that-people-keep-to-themselves), leave that line of `awk` above them, let it write `kept.csv`, and write `kept.csv` for `wc-product-export.csv` in the first of the two. Otherwise these products are back.
  A 0.5.0 gateway knows no categories, so the plugin's shelf stays empty on their pages.

## From 0.6.0 to 0.6.1

**Go to 0.7.0 at once, and today,** by [one round](#from-061-to-070). Until then your shop's lists can show what single customers bought ([why](#what-a-list-tells-of-another-customer)). If you have no newer export, make one now.

**Do not start the new gateway first.** It does not read a customer's purchases by a bundle of 0.6.0, which cannot say how many customers bought a product. Everybody would see the best sellers until a round is through, and the log says `the bundle has no behind.npy` (D422). Nobody's purchases show in that time.

Then clear the pages that your shop keeps in a cache.

### What becomes of your lists

Offline, the right items among ten over those of 0.6.0, with 95% intervals ([record](BENCHMARKS.md#what-the-rule-of-seven-costs-2026-12-31), D423). A bold change is a loss for certain:

| | new items, without `own` | all items, `"own":"auto"` | new items, `"own":"auto"` | all items, `"own":10`, over 0.6.0's `"auto"` |
|---|---|---|---|---|
| X5, a supermarket | +0.1% (+0.0% to +0.2%) | +0.1% (+0.0% to +0.1%) | +1.5% (+1.4% to +1.7%) |  |
| Amazon Health_and_Household | **-4.5%** (-5.2% to -3.8%) |  |  |  |
| Amazon Sports_and_Outdoors | **-12.0%** (-13.7% to -10.4%) |  |  |  |
| Amazon Pet_Supplies | **-3.4%** (-4.1% to -2.6%) |  |  |  |
| Amazon Grocery_and_Gourmet_Food | **-3.5%** (-4.3% to -2.7%) |  |  |  |
| `marketplace`, 216 shops of 400 customers | +10.6% (+7.3% to +14.1%) | +1.8% (+0.1% to +3.4%) | +13.9% (+9.7% to +18.6%) | +4.0% (+2.3% to +5.6%) |
| `marketplace`, 450 shops of 800 customers | +2.4% (+1.3% to +3.5%) | +0.1% (-0.5% to +0.8%) | +4.7% (+3.2% to +6.3%) | +0.9% (+0.3% to +1.6%) |
| `marketplace`, 42 shops of 3,200 customers | -0.6% (-1.9% to +0.6%) | -0.6% (-1.4% to +0.1%) | -0.4% (-2.1% to +1.3%) | **-1.6%** (-2.5% to -0.6%) |
| `megamarket`, 201 shops of 200 customers | +135.9% (+95.1% to +190.7%) | **-21.1%** (-22.8% to -19.3%) | +613.6% (+391.7% to +1083.3%) | +5.9% (+4.3% to +7.5%) |
| `megamarket`, 450 shops of 800 customers | +5.8% (+2.0% to +9.6%) | **-14.8%** (-15.4% to -14.3%) | +97.4% (+82.3% to +114.2%) | +2.4% (+1.9% to +3.0%) |
| `megamarket`, 40 shops of 3,200 customers | **-7.8%** (-11.0% to -4.5%) | **-7.3%** (-8.1% to -6.4%) | -6.9% (-15.5% to +2.8%) | -0.5% (-1.3% to +0.3%) |

The last column was counted after the others were known.

- **Where under a tenth of your order lines are of products that seven customers bought,** send as many `own` as the shelf has places in place of `"auto"`. The split says if that is your shop ([why](#items-to-buy-again)).
- **For new items** send [a second request](#items-to-buy-again) without `own`, or `"k":15,"own":5`, which keeps ten places for them. In shops of 2,000 orders cut from a cosmetics shop `"auto"` found 10.4% fewer new items than with 0.6.0 ([record](../bench-results/recommend-people/measured.md)).
- What is lost of the new items comes from closing the leak, and no setting brings that back.

## From 0.6.1 to 0.7.0

The same commands are right from 0.6.0, and there you should run them [today](#from-060-to-061). From 0.5.0 [one command comes before them](#from-050), and 0.4.0 has [its own](#from-040-to-060).

**Run your next round of `weekly.sh` with the new version,** with new exports and your shop's time zone. It builds a new bundle, the gateway that you have takes it, and the new gateway then starts with it. So your customers keep their own lists, and requests fail only while the gateway starts, as in each round.

- **What changes:** an [item page](#item-pages) fills up from the item's category. In a small shop, where the build says that it has the weights that other small shops taught, the lists of new items are others.
- **On WooCommerce** take the [new plugin](SHELF-WOOCOMMERCE.md) first. It sends an order with cash on delivery only once you have marked it as `Completed`, since before that nobody has paid. Paste [the second line](SHOPS.md#woocommerce) into the settings of the export too, which leaves the others out there. If you export `Completed` orders alone since 0.6.1, take `Processing` in again with that line, so that orders by card count before you have sent them. On a product's page the plugin shows a visitor without an order what goes with the product. If you have changed the gateway's address in the old file, or added the line for a classic theme, do so in the new one.
- **To compare the bundles first,** split with the image that you have, which cannot build from a split of 0.7.0, and build from it with both images ([how](../tools/bundle/README.md#which-bundle-to-serve)). Where 10 customers or more could teach the ranker, the two are the same, to the byte. From 0.6.0 two files differ: the list of best sellers, `popular.npy`, and `behind.npy`, which counts the customers behind each item and is new.

### By one round

These lines are for the `compose.yaml` of SHOPS.md, for that of `deploy/` and for `docker run`. The last one is the round that you run each week, with your own options:

```bash
sed -i '/^TAG=/d' .env && echo TAG=0.7.0 >> .env
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/weekly.sh
bash weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone UTC
```

- **Make a new export for this round** and do not copy the last one again. The older version has not written down when that one was made, so a copy made later can look like a new export, and what your shop has sent between the two then counts as cancelled.
- **With SHOPS.md's file** that is all. The round starts the new gateway. On Shopify run `sed -i 's/\(recserve-bundle\):[0-9.]*/\1:0.7.0/' week.sh` before the last line, and `bash week.sh` in its place.
- **Orders that nobody has paid** are left out from now on, [on Shopify](SHOPS.md#shopify) from 0.6.0 and on WooCommerce those with cash on delivery. If they are over a tenth the round stops: add `--last ''` to its line, on Shopify the last one of `week.sh`, for this once. If that run ends with the old bundle too, run the two commands that it prints, and at once. From 0.5.0 it prints none: go on [here](#if-the-round-is-refused).
- **If the round stops or takes the new bundle back,** for whatever reason, `.env` names the new version with the old bundle. From 0.6.1 that does no harm. From 0.6.0 your old gateway goes on as before, but `docker compose up -d` would now start the new one, and everybody would see the best sellers alone. So mend what the last lines name and run the round again soon, or set `TAG` back to your old version. Then write `0.7.0` there again before the next round: with the old one your lists stay as they were, and only a line at its end says so.
- **With `deploy/compose.yaml`** take the new one before the round, `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/compose.yaml`, and run `docker compose up -d` after it, for the new ingest. If the shop has sent its purchases for a week, the next round needs [no export](#a-round-without-an-export).
- **With `docker run`** the round ends with the new bundle in the old gateway. Go on at once: `docker rm -f recserve`, then the image of 0.7.0 by [README.md](../README.md#your-own-data)'s `docker run`, with the bundle and the files that `.env` names.
- **Without Valkey** the new gateway has forgotten the items out of stock, as after each start: send them again.
- **The line `To go back:`** that the round prints takes last week's bundle and keeps the new version. From 0.6.0 do not use it after this one round, since everybody would see the best sellers alone. Go [back to 0.6.0](#back-to-060) in its place.

### From 0.5.0

There is no need for a version between. Keep what `.env` names first, since [the way back](#back-to-050) needs the bundle that 0.5.0 built:

```bash
cp -p .env .env.0.5.0
```

Then run the lines of [one round](#by-one-round). The gateway of 0.5.0 refuses the new bundle, so the round ends with the words [below](#if-the-round-is-refused), and the page says there how to go on. On Shopify it can stop before that, for the orders that nobody has paid: add `--last ''` as said above.

What 0.6.0 changed comes with it. Read there what becomes of [your lists](#what-changes-in-the-lists), and take `On hold` out of [WooCommerce's export of the orders](SHOPS.md#woocommerce). Your old `week.sh` goes on working there. For the shelf of a category take its line from [SHOPS.md](SHOPS.md#each-week), and tick `Name` and `Categories` in the export of the products in the same week: the old lines find no product for sale in that file.

From 0.4.0 take [its own way](#from-040-to-060): it builds the bundle first too.

### If the round is refused

If `weekly.sh` ends with these words, the gateway is still that of 0.5.0, and serves its bundle as before:

```
its ranker learned on partner_sum, which this gateway does not know, so it was built by a later release: start the gateway image of that release, or build the bundle again with the recserve-bundle image of this one
```

The new bundle is there all the same. Write it into `.env`, where `TAG` names the new version already, and start the new gateway with it:

```bash
week=$(ls -d week-* | tail -n 1)
sed -i -E '/^(BUNDLE|PRELOAD)=/d' .env
echo "BUNDLE=$(ls -d "$week"/bundle/*)" >> .env
echo "PRELOAD=$week/Shop.train.csv.gz,$week/Shop.valid.csv.gz,$week/Shop.test.csv.gz" >> .env
rm -f .env.before    # it names 0.5.0
docker compose up -d    # with docker run: docker rm -f recserve, and start the new image with these
```

**In this first week there is no bundle to go back to.** The refused round has left `.env.before` with 0.5.0 in it. The lines of [SHOPS.md](SHOPS.md#each-week) that go back a week would start that version again without a word, so the commands above delete the file. If you have moved already and no round has ended with a new bundle since, delete it now. If this week's export was wrong, run the round again with a right one.

### Back to 0.6.1

A gateway of 0.6.1 serves a bundle of 0.7.0, so `.env` keeps the bundle and the files that it names:

```bash
sed -i '/^TAG=/d' .env
echo TAG=0.6.1 >> .env
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.1/deploy/weekly.sh
docker compose up -d
```

- **Each round needs an export again.**
- **Without Valkey** the gateway forgets what your shop has sent since the last export, until the next one brings it.
- **The new plugin** for WooCommerce and the new settings of the export can stay.
- **On Shopify** write the same version for `recserve-bundle` in `week.sh`. If you have opened the gateway for [the shelf](SHELF-SHOPIFY.md), first put the `compose.yaml` of [SHOPS.md](SHOPS.md#build-serve-and-ask) back: these versions do not know the shelf's flags and would not start. The place in your pages is then empty.
- **With `docker run`,** `docker rm -f recserve` takes the place of the last line. Then start the image of 0.6.1 as above.
- **For 0.5.0** go by [its own steps](#back-to-050), since its gateway refuses a bundle of 0.7.0.

### Back to 0.6.0

**With 0.6.0 the lists again show what single customers bought,** with any bundle. It takes the new one, so the version is all there is to change. What is said of 0.6.1 [above](#back-to-061) holds for it too:

```bash
sed -i s/^TAG=.*/TAG=0.6.0/ .env
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/deploy/weekly.sh
docker compose up -d
```

## From 0.7.0

You need to do nothing: the lists, the files and the weekly round are the same. One kind of shop has its returns counted right from now on: one whose file has the quantity as `Qty (- Refund)`, or as the plugin Advanced Order Export calls it in German, French, Spanish or Dutch, as `Menge (- Rückerstattungen)`. If that stops its first round, the last lines say what to do. To make [a file for your e-mails](SHOPS.md#lists-in-your-e-mails) run [the three lines](#by-one-round) with 0.8.0 in place of 0.7.0.

## Going back to an older version

**With any version before 0.6.1 the lists again show what single customers bought** ([what that is](#what-a-list-tells-of-another-customer)).

If your bundle was built with 0.5.0 or later, set `BUNDLE` back to an older one too: an older gateway refuses the new one (D151). The `weekly.sh` of 0.5.0 needs the images of 0.5.0, so take that of your version back as well.

With the version you had as `TAG` in `.env`, the new `compose.yaml` runs the images of 0.3.0 and of 0.2.0, and Kafka and Valkey keep what they hold. A gateway of 0.3.0 serves the bundles that 0.4.0 built. It does not read the list of the items out of stock, so send them in `exclude` again, and do not run `weekly.sh`, which came with 0.4.0.

If you want the `compose.yaml` of 0.3.0 back as well, run this before you put it there, whether Valkey runs or not:

```bash
docker compose up -d valkey
until docker compose exec -T valkey valkey-cli -e save < /dev/null; do sleep 1; done && docker compose stop
```

That file reads only Valkey's snapshot. The commands wait until Valkey has read its data, which it reports as `LOADING`, and write a snapshot with all of it. Without them, after a kill of Valkey, the histories and the items out of stock lack what came since its last clean stop, and once the new file runs again the rest is deleted (D128). If the commands still repeat an error after a few minutes, stop them with Ctrl-C, which leaves the services as they are, and look at what the first command said and at `docker compose logs valkey`: with a damaged file, a full disk or a port in use they never end.

The `compose.yaml` of 0.2.0 has no volumes, so Kafka and Valkey start empty with it. Keep the new one and set `TAG=0.2.0`.

## From the compose file of 0.2.0

0.2.0's `deploy/compose.yaml` kept Kafka's records and Valkey's histories inside the containers, which the new file replaces: `docker compose up -d` alone starts with neither, and without an error. Copy both out first, in the directory of the old file:

```bash
docker compose --profile app stop
docker compose cp valkey:/data/dump.rdb .
docker compose cp -a kafka:/tmp/kafka-logs .
```

Go on once both copies are there, since the next command deletes the old containers. Put the new `compose.yaml` in the place of the old one, with this `.env` beside it for the paths that the old file named:

```
COMPOSE_PROFILES=app
DATA=../data
BUNDLE=bundle/<version>
PRELOAD=Video_Games.train.csv.gz,Video_Games.valid.csv.gz
RETENTION=0
```

The old file set no retention, so its bundle was built for none. Leave `RETENTION` out for a bundle built with `--retention 365`. Then fill the new volumes and start:

```bash
if docker volume inspect recserve_kafka > /dev/null 2>&1; then
  echo 'If the new gateway runs, the move is done and nothing is left to do. If it is stopped, docker compose up -d starts it.'
  echo 'Nothing was copied, since the new volumes exist.'
elif ! [ -f dump.rdb ] || ! [ -d kafka-logs ]; then
  echo 'Nothing was copied: dump.rdb or kafka-logs is not in this directory.'
elif docker compose create kafka valkey &&
  docker compose cp dump.rdb valkey:/data/ &&
  docker compose cp -a kafka-logs/. kafka:/var/lib/kafka/data; then
  docker compose up -d
else
  docker compose rm -sf kafka valkey
  docker volume rm recserve_kafka recserve_valkey
  echo 'The copy failed, and the new volumes are deleted again. Once the error above is mended, run these commands again.'
fi
```

Once the gateway runs, the move is done. Pasted again, these commands copy nothing, since a second copy would delete every event taken since the first. In two cases the new volumes exist and lack the old events: you broke off the copy with Ctrl-C, or you started the new file before it. Then stop with `docker compose down`, delete the volumes with `docker volume rm recserve_kafka recserve_valkey`, which loses the events taken since that start, and run the commands again.

The gateway's log then counts the old events in `stream events read from the topic`, if its bundle has a stream window, and `docker compose exec valkey valkey-cli dbsize` the histories. `docker compose --profile shards rm` removes the four replicas of the old file, which the new one does not need.

## After a power cut

With `deploy/compose.yaml` every container that ran before starts again with the host, and nobody has to help. What was sent in the last second or two is missing: in eight cuts Kafka lacked the events of at most the last 1.44 s, the histories those of 0.96 s, and the list of the items out of stock the changes of 0.39 s ([rounds](BENCHMARKS.md#a-power-cut-and-a-full-disk-2026-12-24)). A disk that cannot keep up with the writes costs more, 8 s where it was held to 1 MB a second. No answer and no alert says so, so do this:

1. **Send the events of the last minute before the cut again,** if your shop's system has them. Most of the lost ones are in neither Kafka nor Valkey, and a replay does not bring those back. An event that is there already counts once. The next export brings them too.
2. **If you cannot send them,** [replay the histories](#replaying-the-histories-after-valkey-loses-writes) from Kafka, which brings back those that Kafka still holds.
3. **Send the whole list of the [items out of stock](#items-out-of-stock)** again.
4. **If you built a bundle by hand in the minute before the cut,** its files can be missing or empty. `docker compose run --rm bundle verify day1/bundle/<version>` says so, and the build makes it again. `weekly.sh` names a bundle in `.env` only once it is on the disk (D186).

A cut can leave zeros at the end of Valkey's append-only file, and Valkey does not start on such a file. Compose's command then cuts it off where it becomes unreadable, and `docker compose logs valkey` says how many bytes went and in which file, `appendonly.cut-<time>-<file>`, they are kept. They hold nothing that the steps above do not bring back, so you can delete them later (D180).

A gateway that is up before Valkey knows neither the histories nor the items out of stock. Each of its answers says so in `degraded`, with `history_unavailable` and `stock_unavailable`, until Valkey is back. A page that must not show an item that is sold out has to look at its own stock while an answer has `stock_unavailable`.

## When Valkey does not start

If `docker compose logs valkey` names this section, or says `Bad file format` or `Internal error in RDB`, the append-only file cannot be read from some place on, and that place is further from its end than a power cut damages. A fault of the disk does that, so look at the disk first. Nothing has been changed yet. After `Internal error in RDB` go straight to [Begin empty](#begin-empty), since the damage is in the base file, which nothing mends. Otherwise these commands keep a copy in the volume, for which the disk needs as much room again, and cut the file off at that place:

```bash
docker compose stop valkey
docker compose run --rm --no-deps -T valkey sh -c 'cp -r appendonlydir damaged && cd appendonlydir && echo y | valkey-check-aof --fix appendonly.aof.manifest'
docker compose up -d
```

### Begin empty

If Valkey still does not start, or the second command above says `Failed to truncate`, move Valkey's data away and begin empty:

```bash
docker compose stop valkey
docker compose run --rm --no-deps -T valkey sh -c 'mkdir -p damaged/all && mv appendonlydir dump.rdb damaged/all'
docker compose up -d
```

After either, bring back what is missing: [replay](#replaying-the-histories-after-valkey-loses-writes) every event that Kafka has, with `--to-earliest` in place of `--to-datetime` and its time, restart the gateways, which write their `-preload` files again, and send the whole list of the [items out of stock](#items-out-of-stock).

## When the disk is full

Kafka stops, and `/v1/events` answers 503 until there is room, which the alert `EventsRefused` tells. `/v1/recommend` goes on, but a gateway that is started again meanwhile does not come up until there is room, and then by itself. `docker compose logs kafka` says `Kafka waits for room` with what is free, and it starts by itself at 500 MB. Then ingest and the gateways go on by themselves too. A change of the [items out of stock](#items-out-of-stock) is answered 503 as well, so send the whole list again once there is room. Make room outside the volumes, as with `docker image prune` or by deleting old directories `week-<time>`, and send the events again that were not answered 202.

If the host was also restarted or lost power while the disk was full, the histories can lack a few events that Kafka holds. [Replay](#replaying-the-histories-after-valkey-loses-writes) them once there is room.

Compose holds Kafka back because Kafka 4.4.0 takes a failed write during its start for damage. It then empties the log that holds its list of topics, and with it every event is gone. A broker of your own needs the same care: do not let it restart on a full disk (D181).

A split or a build that finds no room ends with `the disk is full`, and the gateway goes on with the bundle that it has. Delete old bundles [as here](#the-next-export-by-hand) and run the round again.

## Replaying the histories after Valkey loses writes

With compose's append-only file a Valkey that was killed has lost nothing, and after a power cut the histories lack the events of the last second or two (D124). Kafka lacks most of these as well, so [send them again](#after-a-power-cut) if you can, and replay for the rest. A Valkey with snapshots only starts from its last one after either, and the histories lack the events applied since. Nothing in the answers shows it, so do this after each such stop. Kafka holds the events that it has written to its disk for its retention, 7 days by default, and ingest applies an event with `ZADD NX`, which leaves an event already stored as it is, so they can be replayed from a time before the loss (D020, D080). Events older than the retention, and those of a gateway that writes the histories itself without `-kafka-brokers`, cannot be replayed. In compose, in the directory of `compose.yaml`:

1. Take a time T, in UTC, a few minutes before the power went, more if ingest was further behind then (`recserve_ingest_freshness_seconds`): an event produced earlier but applied after what the disk holds comes back only if T is before its record's time. For a Valkey with snapshots only, count from its snapshot, whose age it logs as it loads it at start: a line such as `18 Dec 2026 20:05:14.693 * RDB age 6 seconds` means 20:05:08 UTC.
2. Stop every ingest instance; Kafka resets a group's offsets only while it has no member: `docker compose stop ingest`.
3. Move the group `ingest` back to T on the topic `events`. `--dry-run` in place of `--execute` lists the new offsets without moving them.

   ```bash
   docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh \
     --bootstrap-server localhost:9092 --group ingest --topic events \
     --reset-offsets --to-datetime 2026-12-18T20:04:08.000Z --execute
   ```

4. Start ingest: `docker compose start ingest`. The histories are whole again once the same tool with `--describe --group ingest` in place of the reset options shows a lag of 0 on every partition.

The gateways need no restart: their stream state is in their own memory, and result cache entries lost with Valkey are computed again. A gateway that started shortly before the loss wrote its `-preload` files to Valkey outside Kafka; a restart writes them again. `TestValkeyKilledAndReplayed` kills compose's Valkey, which loses nothing, and runs these steps on histories deleted by hand.

## Compose and kind

To run it from source in containers, `make images` builds the four images, and `RECSERVE_E2E_TAG=dev make e2e` runs the end-to-end tests with each process in its image. `make up DATA=data VERSION=<version>` starts them with the same `deploy/compose.yaml`, on the files of `make data` as the benchmarks use them, so a bundle with a ranker takes `CUTOFF` as [above](#encoder-ranker-swaps-ab-arms-and-tracing), in kind too: without a retention, with Kafka and Valkey, four replicas, Prometheus (localhost:9090, with the [alerts](#alerts), and Valkey's statistics through redis_exporter), Grafana (localhost:3000) and Jaeger (localhost:16686), to which the gateway and the replicas send every request's trace; `make down` stops them and deletes their data. Compose calls the gateway healthy once its process runs, which is before it has loaded its files; `make up` returns when `/readyz` answers 200, so wait for that too if you start it with `docker compose` yourself. In kind (v0.33, with kubectl):

```bash
make kind-up DATA=data                        # the cluster, the images, deploy/kind on the newest bundle of make bundle; prints how long it took to be ready
make kind-check DATA=data VERSION=<version>   # load through rolling restarts and a swap to VERSION, another bundle without STREAM: no error, nothing degraded
make kind-swap VERSION=<version>              # a swap is a rollout of the gateways, one at a time
make kind-down
```

`make bundle DATA=data ENCODER=onnx RANKER=1` makes such another bundle. kind has no Kafka, so a bundle with a stream window is served there with `stream_window_empty` in every answer, and `make kind-check` fails on it.

## Alerts

`deploy/prometheus/alerts.yml` holds ten rules. Compose's Prometheus evaluates them and lists them at localhost:9090/alerts, each with what the shop loses and what to do; compose runs no Alertmanager, so nothing is sent. `make test-alerts` runs their unit tests.

Prometheus asks only the gateways that `deploy/prometheus/prometheus.yml` names, and that is compose's one. Add each further gateway to `targets` of the job `gateway`, by an address that Prometheus reaches, and run `docker compose restart prometheus`. Without it no alert tells that the other gateway is dead or serves another bundle:

```yaml
      - targets: ["gateway:8080", "10.0.0.12:8080"]
```

| Alert | Fires when | Look at |
|---|---|---|
| `GatewayDown` | a gateway has not answered Prometheus for 5 minutes | `docker compose ps` and the gateway's log. Send again the events that it did not answer with 202 |
| `EventsRefused` | for 10 minutes, more than 1% of the calls to `/v1/events` in the last 5 minutes have the answer other than 202 that its label `code` names, or the calls of the last half hour got a 5xx and none a 202, for shops whose calls are minutes apart. Those events are not stored | 503 is Kafka, which may be down or [out of room](#when-the-disk-is-full), 401 the token, and another code the calls themselves, whose answer says what is wrong |
| `GatewaysServeDifferentBundles` | the gateways have served more than one bundle for 15 minutes, so a customer gets other answers from one page to the next | `recserve_bundle_info`, for the gateway that is behind. `weekly.sh` swaps only the one at localhost:8081: load the files and swap on [each of the others](#encoder-ranker-swaps-ab-arms-and-tracing) |
| `ItemPagesUnknown` | for 10 minutes, more than half of the calls to `/v1/similar` ask for items that the bundle does not hold, and are answered 404 | whether the bundle is this shop's and new enough, and whether the pages write the item IDs as the export does |
| `ShardReplicaDown` | for 5 minutes, a replica is down or lacks the bundle served. Customers see nothing of it until the shard's other replica stops too | the replica's log, and whether the bundle is in its `-bundles` directory |
| `AnswersDegraded` | for 10 minutes, more than 1% of the answers of `/v1/recommend` or of `/v1/similar` in the last 5 minutes report the reason it names; its label `route` says which | the reason: `history_unavailable` and `stock_unavailable` are Valkey, so look at `docker compose ps` and `docker compose logs valkey`, `shards_partial` and `vector_*` the replicas, another `*_timeout` a stage over its budget, `stream_window_empty` a stream window without an event on an item of the bundle, as when the shop sends none or the bundle is another shop's, `stream_incomplete` a gateway [started without Kafka](#a-start-without-kafka) ([SPEC §5](SPEC.md#5-request-path-and-latency-budget)) |
| `IngestNotApplying` | for 5 minutes, the gateways have accepted events in the last 10 minutes and ingest has applied none in them; in a busy shop, 15 minutes after the last event applied | whether ingest runs, its log, and whether Valkey has room |
| `BundleDataOld` | a gateway serves a bundle whose newest event is more than 14 days old; write your own number of days into the rule, about twice the time between your exports. If your shop [sends no purchases](#if-your-shop-sends-no-purchases), 8 days tell you of the first round that you miss, or 10 if you sell nothing at weekends: write `expr: time() - recserve_bundle_newest_event_timestamp_seconds > 8 * 86400` into `deploy/prometheus/alerts.yml` and run `docker compose restart prometheus` | whether the last build and swap were made, on every gateway, and whether the start command names that bundle |
| `ShardReplicaFailing` | for 10 minutes, a replica fails searches that another one answers | if `ShardReplicaDown` fires too, the replica runs and lacks the bundle; otherwise that replica's log |
| `ValkeyEvictingKeys` | Valkey has evicted a key since it was started. Customers whose histories went are strangers and are offered what they have bought | Valkey's `maxmemory` ([Kafka and Valkey](#kafka-and-valkey)): raise `VALKEY_MEMORY` and run `docker compose up -d`. The alert ends within a minute, and the histories are still missing: [replay](#replaying-the-histories-after-valkey-loses-writes) with `--to-earliest` in place of `--to-datetime` and its time, and restart the gateways, which write their `-preload` files again |

With ingest stopped `/v1/events` still answers 202, since Kafka has the events, and no answer is degraded; the histories stand still until ingest runs again and applies what waited. `IngestNotApplying` counts over all partitions. It does not see one partition that stands still while others move: the customers whose events go to that partition then keep an old history. `kafka-consumer-groups.sh --describe --group ingest`, as in [Replaying the histories](#replaying-the-histories-after-valkey-loses-writes), shows each partition's lag. It also fires on a gateway without `-kafka-brokers`, which stores the events itself and has no ingest: leave the rule out there.

## Taking it away

Take the shelf off your pages first, and the round out of cron. Then, in the directory of `.env`:

```bash
docker compose down -v --rmi all    # with a compose.yaml: the containers, the volumes with every purchase, and the images
docker rm -f recserve               # with README.md's docker run
docker rmi $(docker images -q 'ghcr.io/shyanorn/recserve-*')
rm -r day1 week-*/                  # the split orders and the bundles
```

Your exports, `weekly.log` and `.env` are left, and for Shopify `shelf.key` and the directories `in-<time>`. All but `.env` and `shelf.key` name customers.

## Limits in detail

- No step of the weekly round asks whether the new bundle is worse than the one it replaces: a week of new orders seldom tells the two apart, and a bundle that has learned from every order cannot be asked about them. The build says in the log what a ranker finds for customers from whom it did not learn, and [`compare-bundles`](../tools/bundle/README.md#which-bundle-to-serve) compares two ways of building (D154).
- Without `-history-retention` user histories keep every event, with no expiry (D033). In Valkey they are then never evicted (`maxmemory` is 1 GB in compose; a long history takes about 87 bytes per event). Once they fill it, reads go on and writes fail until memory is added or histories are deleted: without Kafka `/v1/events` answers 503; with Kafka, as in compose, it answers 202 and ingest retries the events, their offsets uncommitted (D035). With it, compose's `volatile-ttl` evicts the result cache's entries, which expire within 5.5 minutes, before the histories, and then the histories nearest their expiry; Valkey picks among a sample of keys, 10 in compose (D033, amended). The alert `ValkeyEvictingKeys` fires on the first eviction and until Valkey is started again (D083, D184).
- A request reads its user's latest 500 stored events: the seen filter misses an item a user saw only before those, or before the retention, and `log_history_len` stops at ln 501 (D023, D081). In Video_Games' workloads no request had more than 456 events before it.
- After a power cut the events of the last second or two are gone from compose's Kafka and Valkey alike, unless the shop [sends them again](#after-a-power-cut) or the next export has them. The few that Kafka holds and the histories lack come back with a replay. With a Valkey that keeps snapshots only, the histories lack, after any unclean stop, the events since its last snapshot until they are replayed (D124); events past Kafka's retention, 7 days by default, are lost.
- Once every connection to Valkey is lost, and while the server accepts new ones without answering, each request waits out its history budget (5 ms) for up to a second; after that its calls fail at once without reaching the server, and the circuit breaker does not count them. While Valkey refuses connections they fail at once from the start, and reads reach it again once the client has reconnected after it starts taking connections (D037, revised in R3). With the cache off at 275 requests/s, in the 5 s after Valkey's outage ended, 26, 27 and 39 answers reported `history_unavailable` with the revision and 182 and 175 without it, and with it the breaker did not open (BENCHMARKS, R3).
- The history read and cache lookup budget is 5 ms: with the cache on, up to 1.74% of the requests at 400 requests/s ran past the earlier 3 ms, and at most 0.02% run past 5 ms at 550 requests/s (D039).
- The circuit breaker on Valkey opens for a second once at least 100 calls have ended in its current window of 1 s and at least half of them failed, a call that runs out of its budget included; for that second every response reports `history_unavailable`. Below 100 calls a second, as on a gateway serving fewer than 100 requests a second without the cache, it never opens; there, while Valkey keeps its connections open without answering, every request waits out its 5 ms history budget. At 275 requests/s with no fault it did not open in five runs with the cache on, nor, with the cache off, in any fault run outside Valkey's outage. Under the earlier rule, five failed calls in a row, it opened 6 times in 9 such attempts on another VM, and its openings failed F2 in M7's first set and F4 and F5 in M6. Its state and calls are metrics (D037; BENCHMARKS, M6 and M7).

- The kind manifests deploy the gateways and the replicas; the gateways keep histories in the process. A production deployment also needs Valkey, Kafka and ingest, with manifests of their own. In kind the gateways' stage budgets are 100 ms, since one node shares its CPUs with the control plane and the load generator (D047).
- A gateway that cannot prepare its first bundle exits; if the replicas come long after the gateways, the kubelet's restart back-off, up to 5 minutes, delays the first deployment (D047).
- The gateway and the `annshard` replicas talk without TLS or authentication (D040). A deployment must make the replicas' port reachable from the gateways only; the kind manifests do it with a NetworkPolicy, which kind enforces only on a kernel with nftables' queue expression (D047).
- A replica whose searches end at the shard deadline five times in a row is left out, and asked again one search a second, while the other replica of its shard answers in time; when both are slow, as with latency on a whole shard, at most one replica is left out, under the conditions in D041, and the hedge budget (10 in reserve, then one search in ten) covers the shard; beyond it a search waits for its first replica, and if that replica does not answer by the shard deadline the shard is left out and the response reports `shards_partial`. With the cache off at 275 requests/s, a paused replica left 0.14 to 0.17% of the responses partial in the 13 s after its pause, against 25.1% without outlier detection; a replica whose searches hang, 0.02 to 0.04 points above the healthy share, against 24.9 to 25.0 points (D041; BENCHMARKS, M7).
- In M6, for the replica faults, the criteria cannot show that a restarted replica serves again or how fast searches recover. M7's criteria, with the cache off so that every response searches, add that the replica serves again within the fault's recovery limit and answers at least 40% of its shard's calls in the last minute (BENCHMARKS, M6 and M7).
- A replica holds the version each gateway serves and one more, so gateways that serve different versions, as when several swap in no agreed order, lose none, in kind or with compose or processes; `make kind-swap` still keeps the gateways to two (D048, D063). A gateway refreshes its claim every 10 s and a replica forgets one after 30 s without a refresh: a gateway that stops or restarts leaves one more version in the replicas' memory for up to 30 s, and one cut off from a replica for longer can find the version it serves dropped there if another gateway has the replica build a new one meanwhile, its searches going to the shard's other replica until the replica has prepared it again. A swap goes on 5 s after the first replica of a shard holds the version, and a replica still preparing then is counted lost: its shard has one holder until it has built the version, and a second fault in that time fails the shard's searches until catch-up (D063)
- Exposure lines are dropped when the writer's queue is full or stdout fails, and lost if the process is killed with lines queued (D049).
- The rate and in-flight limits are per gateway. kind's values, 1,450 requests/s and 152 in flight, follow from an estimate of one gateway's capacity, made from its CPU per request while it shared three CPUs with the rest of the service (D050).
- The cost of tracing when on is not measured; Valkey and Kafka calls have no spans of their own (D051).
- Exact search over the catalog takes a median of 0.196 ms on one core with vectors of 64 numbers and 0.481 with 256 ([BENCHMARKS](BENCHMARKS.md#exact-search-over-the-catalog-served)), from ten runs of 2,000 searches on an Intel Xeon at 2.10 GHz. Items whose vector is zero are left out of the shards (D028).
- On the 680 held-out users the ranker's recall@10 is 0.091 against 0.026 for retrieval order (D027). In an offline run of the pipeline of 0.1.0 in process, with no stage budgets and with the rerank for diversity that D140 took out, on 43,249 test events and with one bundle trained once, recall@10 is 0.0181, and 0.0050 with the ranker forced to fail, which keeps the retrieval scores: a difference of −0.0131, 95% interval over test events −0.0143 to −0.0119 (BENCHMARKS, M7). Its effect on users is for an A/B experiment to show.
- M7's quality figures come from bundles trained once and not updated over the test period, July 2022 to September 2023. The target item of 60% of the Video_Games test events, and of 33% of Musical_Instruments', has no train event; on those events every row of M8's first Video_Games test read has recall@10 0.0000 ([its file](../bench-results/m8/Video_Games/read-1.md)).
- M8's quality figures come from the pipeline in process. Its serving figures come from one boot, with three runs per rate and group in phases 1 and 2, and are not compared with M6's or M7's, which come from the VMs their sections record, another bundle and scenarios that write none or 10% of the events. At 100 recommend requests/s, on both shards, the replicas' CPU per call was higher in each run with the state than in each run without, while every run asked 0.1740 to 0.1742 second replicas per recommendation; the protocol marks this as a measurement anomaly, and its cause is not known. At 200, 400 and 800 recommend requests/s a run had more than 1% of its recommendations degraded, and that reading was not judged (BENCHMARKS, M8, stream state in serving).
- A gateway whose first bundle names a stream window keeps every event it has taken, in addition to the state's own lists, with no expiry unless `-history-retention` is set (D059 point 5, D081). Its state holds the events of its `-preload` files and, with Kafka, those stamped since the earlier of their last event and the bundle's window before it started, or with `-history-retention` since the two spans it keeps. Without preload files or a retention, the events before the window are missing from it, which leaves the window counts whole but not the co-occurrence rows, nor the ages of items first seen after the bundle's data; events past Kafka's retention, 7 days by default, are missing too, as a warning names, and without Kafka so are the events other gateways receive, as in kind, where a swap is a rollout of the gateways (D048). An event that arrives after later events of its user also changes the pairs of up to 5 of them in each state, which on Video_Games took up to 8.0 µs of CPU more than an event in time order (D079).
- An item's `item_age` counts from the earlier of its first event in the bundle's data, which `first_ts.npy` gives, and in the stream state, which keeps that time whatever its age (D081, amended). For an item first seen after the bundle's data and the `-preload` files in a record of the events topic that the state lacks, one stamped before the time from which it holds every record, it counts from a later event. A gateway with Kafka that lacks records, as when the topic holds some stamped before the span it reads back, logs a warning at start and at each swap when the bundle's data and the preload files end before the latest event such a record may hold, a day after that time since `/v1/events` takes events up to a day ahead, as they do with a retention once they end about two spans before a restart; one that read every record of the topic, as after dated events were replayed into it since the span's start, logs none. A gateway without Kafka, as in kind, loses the events it took at each restart or rollout, and an item first seen in them counts from a later event with no warning (D081). A bundle built without `first_ts.npy` takes its item ages from the state alone.
- M8's confirmatory result is one test read of one category. Video_Games' test split had been used in M7 and for 18 exploratory configurations, so its figures are exploratory (D061).
- A replica that restarts is empty and not ready until the gateway has it prepare the version served again, which it does as soon as its connection is back (D044); for up to a second after a swap, a replica reports ready on the previous version.
