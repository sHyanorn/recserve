# From a shop's exports to recommendations

Two exports from the admin of Shopify or WooCommerce are enough. You need a machine with linux/amd64 and Docker with Compose, which `docker compose version` shows. The build takes about 1 GB of memory for 380,000 order lines, and a machine for 3,000,000 needs [8 GB](RUNNING.md#large-catalogs). Put the files into a directory of their own there and run every command in it. Somebody in the shop must be able to work in a terminal. What the service answers is shown [on the page](#on-the-page) by a file that you add to the shop.

1. Export and prepare the files: [Shopify](#shopify) or [WooCommerce](#woocommerce).
2. [Build, serve and ask](#build-serve-and-ask).
3. Put the shelf on the page: [Shopify](SHELF-SHOPIFY.md) or [WooCommerce](SHELF-WOOCOMMERCE.md). Or [send the lists by e-mail](#lists-in-your-e-mails), without a change to the shop's pages.
4. **Each week** export both files again and run `bash week.sh`, or let cron run it ([how](#each-week)). A WooCommerce shop whose plugin sends the purchases needs a new export in [one week of four](#three-weeks-of-four-without-an-export) alone.

**How many orders does it take?** About 1,000 in all, which a shop with 60 a week has after four months. The split counts and says so if they are too few: until then show your best sellers. A shop with 5,000 a week does the same steps, and its round takes [some minutes](RUNNING.md#large-catalogs).

**A shelf can tell a little of what others bought,** without a name ([what](RUNNING.md#what-a-list-tells-of-another-customer)). If you sell what people keep to themselves, [leave those products out](#products-that-people-keep-to-themselves). With 0.6.0 and before it tells much more: if your shelf runs with one of these, [do a round with the new version today](RUNNING.md#from-061-to-070).

## Shopify

**First see if your theme knows a customer's orders.** This takes two minutes and no machine. In the admin open Online Store, Themes, and click `...` at your theme and `Duplicate`. At the copy click `Customize`, add a section `Custom Liquid`, write `{{ customer.orders.size }}` into it and save. Open the copy's preview and log in as a customer who has ordered. With a number above 0 the shelf can show each customer products that are new to them, and with 0 the best sellers alone. If you see nothing although you are logged in, wait with the rest: the shop does not tell the theme who is there, [a fault of Shopify's](https://community.shopify.dev/t/customer-is-null-on-storefront-after-login-via-shopify-com-account/17327) that shops still reported in May 2026. Delete the copy.

**The orders:** in the admin open Orders, click Export, choose `Orders by date` with the last two or three years and `Plain CSV file`, and click `Export orders`. More than 50 orders come [by e-mail](https://help.shopify.com/en/manual/orders/export-orders). Save the file as `orders_export.csv`.

**The products:** open Products, click Export, choose `All products` and `Plain CSV file`. Save the file as `products_export.csv`.

If Shopify cannot export all products at once, export them [in parts, each by a filter](https://help.shopify.com/en/manual/products/import-export/export-products), and join them: `awk 'FNR > 1 || NR == 1' part1.csv part2.csv > products_export.csv` keeps the line with the names of the columns once. Exports of orders join the same way.

Do not save the files in a spreadsheet: it rounds long SKUs, and such a file is refused. Then run:

```bash
chmod 755 . && chmod 600 orders_export.csv products_export.csv    # others may read what follows, and not the addresses
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 shopify orders_export.csv products_export.csv day1
```

It says what it left out, and shows the ten products that most customers bought. For a made-up shop:

```
orders_export.csv: 813 rows of 301 orders
left out: 32 rows of orders refunded, voided, expired or cancelled
left out: 21 rows of orders without an e-mail address, as at a till
left out: 3 rows of test orders
day1/orders.csv: 757 rows of 41 customers
day1/for-sale.csv: 32 of 32 products
note: 32 rows are of 12 orders refunded in part; the export does not say which line went back, so all count

The products that most customers bought, by handle:
      41 parcel-protection  Parcel Protection
      20 thing-03  Thing 03
      20 thing-18  Thing 18
      20 thing-15  Thing 15
      20 thing-22  Thing 22
      19 thing-25  Thing 25
      18 thing-16  Thing 16
      17 thing-12  Thing 12
      17 thing-20  Thing 20
      17 thing-05  Thing 05
Is one a fee, an insurance or a tip? Delete day1/orders.csv and day1/for-sale.csv and run this again with --without HANDLE, this time and each week.
not for sale: 5 rows of 1 names that no product of products_export.csv has, or several have, as 'Gift Set' (5); if you still sell these, export all products
```

**Look at the ten.** Here Parcel Protection is an insurance, and it would be recommended to everybody. Take it out by its handle, the word before the name. Then split:

```bash
rm day1/orders.csv day1/for-sale.csv
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 shopify orders_export.csv products_export.csv day1 --without parcel-protection
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 split day1/orders.csv day1 --for-sale day1/for-sale.csv
```

- **What counts as a purchase:** an order whose money is paid or held, also if only in part. Orders that were refunded in full, voided, expired or cancelled do not count, nor do test orders, orders without an e-mail address and lines with a quantity of 0. The export does not say which line of a partly refunded order went back, so all its lines count.
- **Orders with the status `Payment pending`** are left out until they are paid, since who need not pay could order just to see what others bought. With cash on delivery or a bank transfer, open the order once you have the money and click [`Collect payment` and then `Mark as paid`](https://help.shopify.com/en/manual/fulfillment/managing-orders/payments/deferred-payments#accept-payment-for-an-order-pending-payment): the next export has it then, and without that step these sales are missing from your lists. With `Mark as paid` Shopify e-mails the customer an order confirmation. If your shop took such orders before, its first round without them says that rows are gone, and if they are over a tenth it wants [`--last ''`](#each-week) once.
- **Test orders** made with Shopify's Test payment gateway are left out. Those made in the test mode of Shopify Payments look like real ones in the file: [delete them](https://help.shopify.com/en/manual/checkout-settings/test-orders/processing-test-order) before the export.
- **The item is the product,** all its variants in one. A line belongs to the product that has its SKU today, or else to the only one with its name. The last line of the output counts the lines for which there is none, and names the most frequent. If a fifth or more of what sold in the last 30 days has none, products are missing from the file, and the command stops. If you deleted them from the shop, add `--whole-list` to it, to the split after it and to both lines of [each week](#each-week).
- **The item's ID is the handle,** the last part of the address of the product's page. A new title leaves the handle [as it is](https://shopify.dev/docs/api/liquid/basics#creating-and-modifying-handles). If you change a handle, do [the week's round](#each-week) the same day: until then the shelf leaves the product out. In a language for which you have translated the handle it does so too.

## WooCommerce

**The orders:** install the free plugin [Advanced Order Export For WooCommerce](https://wordpress.org/plugins/woo-order-export-lite/), and open WooCommerce, Export Orders. These settings are those of its version 4.1.5:

1. `Date range`: the last two or three years.
2. `Format`: `CSV`. For `Time` choose `custom` and write `H:i:s`, so that the file has the seconds. With the date alone, two orders of one customer for the same product on one day count as one.
3. `Filter by order`, `Order statuses`: take out `Pending payment` and `On hold`, which [nobody has paid yet](https://woocommerce.com/document/managing-orders/order-statuses/). Who need not pay could order just to see what others bought. Once paid they are `Processing`, and the next export has them. `Processing` and `Completed` stay: the orders of a status that you take out are in no list, and a round without an export does not bring them. If your shop took `On hold` before, its first round without them says that rows are gone, and if they are over a tenth it wants [`--last ''`](#each-week) once.
4. `Filter by product`: tick `Skip fully refunded items`.
5. `Misc settings`: tick `Custom PHP code to modify output` and paste these two lines. The first puts [an ID](#the-customers-id) in the place of each address. The second leaves out an order with cash on delivery until you have marked it as `Completed`, since it is `Processing` before anybody has paid. Mark it once you have the money, or the sale is missing from your lists:
   ```php
   add_filter('woe_get_order_value_billing_email', function ($a) { return $a ? hash('sha256', strtolower(trim($a))) : ''; });
   add_filter('woe_order_export_started', function ($id) { $o = wc_get_order($id); return $o instanceof WC_Order && $o->get_payment_method() === 'cod' && !$o->has_status('completed') ? false : $id; });
   ```
6. `Set up fields to export`: leave `Add products as` at `rows`, for `all rows`. Click `Remove all fields`. Drag in `Email (Billing)` from `Billing Address`, `Product Id` from `Products` and `Order Date` from `Common`, and rename them to `customer_id`, `item_id` and `created_at`.
7. Click `Save settings`, for the next week, and `Export`. Save the file as `orders.csv`.

The first line of the file has the three names, and each other line an ID of 64 characters, a number and a time.

**The time zone** stands in the admin under Settings, General, `Timezone`. If it is a city, give the split that city. If it is an offset, as `UTC+2`, give it `--timezone Etc/GMT-2`: the sign is the other way round, and a city that changes its clocks would be an hour off for half of the year. There is no such name for an offset with a part of an hour. Give a city that has it all year, as `--timezone Asia/Kolkata` for `UTC+5:30` or `--timezone Australia/Darwin` for `UTC+9:30`.

**A shop in another language** shows the words of WordPress and WooCommerce on this page in its own, as `Bezahlung ausstehend` for `Pending payment` and `Produktkatalog` for `Product Catalog`. The plugin for the orders is in English, or in a few languages, as French, Spanish and Dutch, in its own translation. The file of the products then has names of its own for the columns, and the split knows them by their places if you choose these four alone.

**The products:** open Products, All Products, click Export, choose the columns `ID`, `Name`, `Published` and `Categories` and all product types but `Product variations`, and click `Generate CSV`. Save the file as `wc-product-export.csv`. The products that are published are for sale. Then run this, with [your shop's time zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones):

```bash
chmod 755 .
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 split orders.csv day1 --for-sale wc-product-export.csv --timezone Europe/Berlin
```

- **The item is the product,** all its variations in one, by the number that your page has as `$product->get_id()`.
- **The customer's ID,** which [the plugin](SHELF-WOOCOMMERCE.md) works out for you, is `hash('sha256', strtolower(trim($order->get_billing_email())))`. For somebody who is logged in, `$order` is `wc_get_orders(['customer_id' => get_current_user_id(), 'status' => 'completed', 'limit' => 1])[0] ?? null`, their last order that you have marked as completed. For everybody else, and if there is no such order, send `visitor` as the ID: the answer is the best sellers.
- **The address in the account does not say who somebody is.** Customers can change it themselves to any other, and WooCommerce does not check it. With an ID made of it they would see what is recommended to somebody else.
- **Whoever orders with another person's address** is shown that person's list as soon as the order is `Completed`, in every shop whose checkout takes any address, as WooCommerce's does. You mark an order so, and one of downloads alone becomes so by itself when it is paid, or at once if it is free. The plugin's shelf then shows products chosen by that person's purchases, and a page of yours that sends `own` shows the purchases too.
- **An insurance or a fee** that you sell as a product: delete the line with its number from `wc-product-export.csv`.
- **Your own test orders** look like real ones in the file: delete them before the export.
- **If you may not enter PHP code,** which takes the right `edit_themes`, leave step 5 out. The file then has addresses, and [the plugin](SHELF-WOOCOMMERCE.md) does not know a customer by one: whoever bought before it came would see best sellers, and a round without an export would stop. So make the IDs yourself. Run this before the split, and each week in `week.sh` above the line with `weekly.sh`, and write `ids.csv` for `orders.csv` in both. It takes Python 3.9 or later:
  ```sh
  python3 -c '
  import csv, hashlib, sys
  rows = csv.DictReader(open("orders.csv", newline="", encoding="utf-8-sig"))
  out = csv.DictWriter(sys.stdout, rows.fieldnames)
  out.writeheader()
  for row in rows:
      address = row["customer_id"].strip().encode().lower()
      out.writerow(row | {"customer_id": hashlib.sha256(address).hexdigest() if address else ""})
  ' > ids.csv && touch -r orders.csv ids.csv
  ```
  `orders.csv` still has the addresses, so keep it to yourself with `chmod 600 orders.csv`. If your last round had addresses for IDs, as this page said before, add `--last ''` to its line for this once. If your shop takes cash on delivery, choose `Completed` alone in step 3, and go on with an export each week.

## Products that people keep to themselves

Leave them out of the list for sale, the first time and each week. Then the shelf shows them to nobody, whoever orders them. Your other products can still tell [what a list tells](RUNNING.md#what-a-list-tells-of-another-customer).

**The shelf of a category tells which of its products have sold.** Everybody can see it. It holds only products that somebody bought, those of the most customers first, as `Sort by popularity` in WooCommerce and `Best selling` in Shopify put them. Where few products of a category ever sold, that can be what one customer bought. In small shops cut from the orders of a cosmetics shop 0.47 of the first ten products of a category in which one has a single buyer were there because of this buyer ([record](../bench-results/visits/fills.md)), and at worst all ten ([record](../bench-results/recommend-people/reader/README.md#the-best-sellers-of-a-category)). The page of a product ends with the same list. If nobody should see it, leave these products out of the list for sale, or put no shelf on that category's page and its products' pages.

- **On Shopify** write their handles behind `--without`, as `--without parcel-protection massage-oil`, in the command above and in [`week.sh`](#each-week).
- **On WooCommerce** run this line before the split, above and in `week.sh`, and put your products' numbers in place of 108 and 112:

  ```sh
  awk -F, -v private='108 112' 'BEGIN { split(private, p, /[^0-9]+/); for (i in p) if (p[i]) gone[p[i]] = 0 } $1 in gone { gone[$1] = 1; print "left out: " $1 > "/dev/stderr"; next } { sale[++n] = $0 } END { for (i in gone) if (!gone[i]) { print "not in the export: " i > "/dev/stderr"; exit 1 } for (i = 1; i <= n; i++) print sale[i] }' wc-product-export.csv > for-sale.csv
  ```

  Then write `--for-sale for-sale.csv` in place of `--for-sale wc-product-export.csv`, in the split above and in `week.sh`.
  Compare the numbers that it says it left out with those in your shop. If one is not in the export, the line says so and writes no list, and the split stops. Take the number of a product that you have deleted out of the line. With several languages each translation has a number of its own, so write all of them in.
- **Add each new product of this kind** yourself, on Shopify too. If you forget one, nothing says so.
- **If your shop runs already,** change `week.sh`, export both files again and run it today. A [round without an export](#three-weeks-of-four-without-an-export) goes by the last list, so it takes nothing off. Until a round ends with the new bundle the old lists stay, and so do pages in a cache. A bundle from before brings the old lists back.
- **Give `weekly.sh` the list for sale with each export,** as `week.sh` does. A round with an export and without `--for-sale` stops. With `--last ''` besides it goes on, takes everything in the orders for on sale and shows these products again. Its last lines then say `there is no list of the items for sale`.
- **On Shopify nothing stops a round that lacks `--without`.** It goes through, the products are back in the lists, and a note in its output is all that says so. With `--last ''`, or if the files of the last round are gone, there is not even the note. So read the command over before you run one by hand, above all with `--last ''`.
- **If the split stops** because the list lacks a fifth of what sells, add `--whole-list` to it, and in `week.sh` [as told there](#each-week).
- **If they are most of what you sell,** show everybody the best sellers: send `visitor` as the customer's ID. The plugin for WooCommerce sends the ID by itself, so leave it out then. In the shelf for Shopify [delete the lines](SHELF-SHOPIFY.md#what-others-can-learn-of-a-customer) that send what a customer bought.
- **The shelf of a category** tells less if you leave out all that fewer than five customers have bought. Nobody is shown those then.

## Build, serve and ask

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
```

The last line that it prints is the bundle's `<version>`.

**If it says `the ranker does worse than none on these customers`,** look at the line before, which says how many customers it counted. With fewer than 200 serve the bundle all the same: so few often cannot settle it, and in most small shops that we drew from larger ones the ranker found more than none. With 200 or more, [compare the bundle with its ranker and without it](../tools/bundle/README.md#which-bundle-to-serve) before you leave the ranker out.

Save this as `compose.yaml` in the same directory:

```yaml
services:
  gateway:
    image: ghcr.io/shyanorn/recserve-gateway:${TAG}
    command: ["-admin-addr=:8081", "-bundle=${BUNDLE}", "-history-retention=8760h", "-preload=${PRELOAD}"]
    volumes: [".:/data:ro"]
    ports: ["127.0.0.1:8080:8080", "127.0.0.1:8081:8081"]
    restart: always
```

Write into `.env` what it serves, and start it:

```bash
echo "TAG=0.7.0" > .env
echo "BUNDLE=day1/bundle/<version>" >> .env
echo "PRELOAD=day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz" >> .env
docker compose up -d
```

These take the place of the `docker run -d` that the split prints. The gateway answers once `docker compose logs gateway` says `serving`. Ask for a customer by the address they order with:

```bash
printf %s 'jane2001@example.com' | tr -d ' ' | tr A-Z a-z | sha256sum | cut -c1-64 > id
curl -s localhost:8080/v1/recommend -d '{"user_id":"'"$(cat id)"'","k":10,"own":"auto"}'
```

The answer holds ten IDs of products, the best first, and `"coverage":{"shards":2,"answered":2}`. Those with `"own":true` the customer bought before; without `own` in the request there are none from the last year. If the split names a number for `own`, send that on your pages in place of `"auto"` ([why](RUNNING.md#items-to-buy-again)). If it has `"coverage":null`, the list is of best sellers. Either the gateway does not know the customer, since the ID is another one or they bought nothing in the last year. Or [too few others](RUNNING.md#what-a-list-tells-of-another-customer) bought what they did, and then `own` still shows their purchases.

The shelf for Shopify and WooCommerce shows products that are new to the customer, and nothing of what they buy again. So it sends no `own` and needs no change.

What the split and the build do, and how to send purchases as they happen, is in [README.md](../README.md#your-own-data). Send a purchase once it is paid, with the order's own time, to the second, in WooCommerce `$order->get_date_created()->getTimestamp() * 1000`: with 11:08:00 for 11:08:36 the next export counts it twice.

### The customer's ID

It is the SHA-256 of the e-mail address, in small letters and without blanks around it. The files and the gateway's logs then hold no address, with one exception: `mail` also asks by the address itself until it finds the first customer, and a gateway with `-exposure-log` writes these addresses into its log. The ID is not anonymous: whoever knows an address can work out its ID. Keep the files and logs as you keep personal data. Send the ID from your server and not from the customer's browser, since the gateway answers whoever asks. On Shopify [nothing sends it](SHELF-SHOPIFY.md).

## On the page

A row of recommended products in the shop's pages: on [Shopify](SHELF-SHOPIFY.md) by a file in the theme, on [WooCommerce](SHELF-WOOCOMMERCE.md) by a plugin.

**If you have many products and few people buy each of them,** the row of most customers is best sellers alone, since a list reads only products that seven customers bought. In small shops of 2,000 orders that was so for 94% of the customers at an electronics shop, 25% at a cosmetics shop and 1% at a wholesaler ([record](../bench-results/recommend-people/measured.md)). In such a shop put the shelf on the pages of the products first. There these customers see what at least five customers bought with the product, and then the best sellers of its category. The split says how many of your customers it is.

## The page of a category

Name the category in the request, and every product in the answer is in it:

```bash
curl -s localhost:8080/v1/recommend -d '{"user_id":"'"$(cat id)"'","k":10,"own":"auto","category":"Toys"}'
```

- **On WooCommerce** [the plugin](SHELF-WOOCOMMERCE.md) does it. `Clothing` holds what is in `Clothing > Hoodies` too.
- **On Shopify** a category is a product's `Type` or one of its `Tags`, since the export does not say [which collections a product is in](https://help.shopify.com/en/manual/products/import-export/export-products). Give the products of a collection its handle as a tag, `hoodies` for `/collections/hoodies`. [The shelf](SHELF-SHOPIFY.md) then asks for it on the collection's page.
- **A category with fewer products** than you ask for gives those it has, and none of another.
- **The status 404** says that the bundle does not know the name: it is written another way, capital letters count, or the category is new since the last round. Leave the shelf out then.
- **A product that changes its category** changes it here with the next round.

## Each week

Take [`weekly.sh`](../README.md#the-next-export) once, into the same directory:

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/weekly.sh
```

For Shopify, write this once as `week.sh` beside it, here in `/srv/shop`:

```sh
set -e
cd /srv/shop
in=in-$(date +%Y%m%d-%H%M%S)
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 shopify orders_export.csv products_export.csv "$in" --without parcel-protection
bash weekly.sh "$in/orders.csv" --for-sale "$in/for-sale.csv"
```

For WooCommerce, this line takes the place of the last three:

```sh
bash weekly.sh orders.csv --for-sale wc-product-export.csv --timezone Europe/Berlin
```

Each week export both files again, put them in the place of the old ones, and run `bash week.sh`, or let cron do it after something has put the new exports there: `17 4 * * 1 bash /srv/shop/week.sh 2>&1 | tee /srv/shop/week.log`. Cron then mails you all of it, too.

- **Give the same `--without` as on the first day.** If it is missing, the insurance is back and is recommended to everybody. Look at the ten in `week.log` each week.
- **The round starts the gateway again on the new bundle,** which it has written into `.env`. So `docker compose up -d`, `docker restart` and a restart of the machine serve the new bundle too. The gateway does not answer while it loads its files, for [4 to 5 seconds](../bench-results/outages/weekly.txt) with 700,000 order lines and longer with more, and the shelf is empty then. With the `compose.yaml` of this page, purchases that you sent it after the export was made are gone until the next export brings them, so export shortly before the round. A [list of items out of stock](RUNNING.md#items-out-of-stock) that you sent is gone too: send it again after each round. The plugin leaves out what is sold out by itself.
- **Look at the date of the file of products.** The last lines say if the list for sale is that of the last export, letter for letter, and if it has items without a row in the last export that have older rows now. The first is right if nothing was added or taken off, the second if you sell them again, or if the last export lacked their orders. Otherwise export the products again and repeat the round.
- **Miss no week if your shop sends no purchases,** as with the shelf for Shopify. After one missed round the shelf can find less than a plain list of your best sellers ([how much](RUNNING.md#if-your-shop-sends-no-purchases)).
- **Read the last lines.** They give the date of the newest order, how well the lists did and three customers' lists before and now, on WooCommerce by the products' names and on Shopify by their handles, as `thing-11` ([what to look for](RUNNING.md#the-last-lines-of-a-round)). The mail then says what a customer is shown: treat it as personal data.
- **To go back to the bundle of the week before** if the export was wrong: `mv .env.before .env && docker compose up -d`. In the first week after a [move from 0.5.0](RUNNING.md#from-050) do not: that file can still name 0.5.0. With the `compose.yaml` of this page the gateway then forgets the orders of this export too. With Kafka and Valkey they stay in the histories ([what to do](RUNNING.md#when-the-last-export-was-wrong)). If that bundle still holds [products that people keep to themselves](#products-that-people-keep-to-themselves), the shelf shows them again.
- **To go back if the export was right** and only the lists are worse, keep its orders, or customers are shown again what they bought last week: `old=$(grep ^BUNDLE= .env.before) && sed -i "s|^BUNDLE=.*|$old|" .env && docker compose up -d`.
- **If a file is missing, spoiled or only a part,** the round stops and says why, and the gateway goes on with the bundle it has. That is so too if orders of the last export are missing, or if a fifth or more of what sold in the last 30 days is not in the list for sale.
- **If orders are gone on purpose,** or many customers sent theirs back after a sale, add `--last ''` at the end of the line with `weekly.sh` for one run. If they are more than a tenth, that run ends with the old bundle and gives the commands that take the new one.
- **If the list is right all the same,** as in a shop whose items sell out in days or that has deleted products, add `--whole-list` at the end of that line, and for Shopify to the line before it too.
- **Install the updates of the machine's system** just before a round, and restart it: the gateway starts again by itself, but with the `compose.yaml` of this page it forgets the purchases that you sent since the last export. For a new version of recserve take [its commands](RUNNING.md#from-061-to-070), which do the round too.
- **Each round leaves a directory `week-<time>`,** and for Shopify `in-<time>`. Delete the old ones, but not those that `.env`, `.env.before` and, after a [move from 0.5.0](RUNNING.md#from-050), `.env.0.5.0` name.

## Lists in your e-mails

**One command writes a file for your e-mail tool:** a row for each of your subscribers, with four products chosen for them, by name, link and picture. **If you have many products and few people buy each of them, mail your best sellers instead,** unless your customers buy the same again. In small shops cut from an electronics shop 95% of the e-mails held the four best sellers, and the file found no more. The split says how many customers this is, and so does this command.

**You do not need it if your shop is connected to Mailchimp or Klaviyo.** Both recommend by each customer's own purchases ([Mailchimp](https://mailchimp.com/help/about-product-recommendations/), [Klaviyo](https://help.klaviyo.com/hc/en-us/articles/115005082787)), Mailchimp from 500 orders in the last year, 50 customers and 10 products on. Below that you choose its best sellers yourself. The file is for that case, for a tool without such lists, as MailPoet, and for a shop that keeps its orders from the tool.

**On the day you send it, export the orders and the products, do a [round](#each-week) with `bash week.sh`, make the file and send it.** With [Kafka and Valkey](#three-weeks-of-four-without-an-export), purchases that your shop sends and a round each week, the day needs neither export nor round. Of 100 products in the file, customers of a wholesaler who ordered in the week after bought 10.6 that were new to them, of a cosmetics shop 4.0 and of an electronics shop 0.8. Of the four best sellers it was 5.4, 2.6 and 0.5. Cut to 2,000 orders it was 6.4, 2.8 and 0.4 for 4.6, 2.3 and 0.4 ([record](../bench-results/mail-age/old-files.md)). From an export a week old the file lost 18%, 7% and 16%, and from one of two weeks it was not surely better at the electronics shop. Nobody had been sent it, so this does not say that it sells.

**If your customers buy the same again,** write `--own auto` behind `mail.csv` below, or `--own 4` if the split says to send as many own as there are places. The four are then what each is likeliest to buy, had before or not. The split prints `bought again: 38% of the newest file's rows` at the wholesaler, 11% at the electronics shop and 6% at the cosmetics shop ([record](../bench-results/mail-age/again.txt)). Of 100 products shown the wholesaler's customers then bought 32.3, for 13.0 of its best sellers and 11.3 without the option, which leaves out what they bought in the last year. At the cosmetics shop it was 11.7, 3.3 and 4.0 ([record](../bench-results/mail-age/own-places.md)). Only 0.5 and 1.1 were new to them, and the rest they may buy without an e-mail. `--own 2` keeps two places for new products. At two of the three small shops [a simple list](RUNNING.md#items-to-buy-again) of what each bought most often did better ([record](../bench-results/mail-age/often.txt)). The command does not make that one, and there `auto` still found three times what the best sellers did, or more.

1. Go once by this page as far as [Build, serve and ask](#build-serve-and-ask). For WooCommerce choose a fifth column for the products, `Images`.
2. Export from the e-mail tool the subscribers who may get e-mails, and nobody else, as `contacts.csv`.
3. Run this with your shop's address, and for WooCommerce with `wc-product-export.csv` in place of `products_export.csv`. The gateway must run.
4. Import `mail.csv` as [below](#into-the-e-mail-tool), and send.

```bash
chmod 600 contacts.csv
docker run --rm --network "container:$(docker compose ps -q gateway)" -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 mail contacts.csv products_export.csv https://example.com mail.csv
```

If an [A/B experiment](RUNNING.md#encoder-ranker-swaps-ab-arms-and-tracing) runs on the gateway, end it before you make the file, or `--own` works for a part of the subscribers alone and the experiment counts these requests.

`docker compose stop` ends a gateway that nothing else needs. Started again it has the old orders, so do the round first. The command gives the date of the newest order, and makes no file if the last round had none of the last 14 days.

The file of a made-up shop begins so, with three more products in each row:

```
Email Address,REC_LIST,REC1_ID,REC1_NAME,REC1_LINK,REC1_IMG
Jane2001@Example.com,own,thing-19,Thing 19,https://example.com/products/thing-19,https://cdn.example.net/thing-19.jpg
newsletter2000@example.com,bestsellers,thing-06,Thing 06,https://example.com/products/thing-06,https://cdn.example.net/thing-06.jpg
```

- **`REC_LIST`** is `own` for a list made from what this customer bought. It is `bestsellers` for the four that everybody gets who has not ordered in the last year, or bought what [too few others](RUNNING.md#what-a-list-tells-of-another-customer) did: give these a headline of their own. A row full of `none` is of somebody for whom an e-mail can show under four of the first 100 products in their list, as a customer who has nearly all of yours: leave them out. A product's name is cut after 80 characters.
- **The command says** how many subscribers are customers, and how many products without a picture it passed over. It stops if the file of products lacks a fifth of what the gateway offers, and names three if it lacks fewer. Old names it does not see. If your shop does not sell the four best sellers in the last line, you gave it another shop's file. It took 36 minutes for 92,652 subscribers ([record](../bench-results/mail-age/speed.md)).
- **Do not open it in a spreadsheet:** that can run a name beginning with `=` as a formula, and rounds long numbers.

### Into the e-mail tool

This is from the tools' own pages. **We have not tried it in any,** so send it to a few people first. The import changes the subscribers that the tool has and brings no new ones.

- **Mailchimp:** Audience, `Add contacts`, `Import contacts`, `Upload a file`, and tick [`Update any existing contacts`](https://mailchimp.com/help/import-contacts-mailchimp/). Then make a field for each column, those with `IMG` as [image fields](https://mailchimp.com/help/use-merge-tags-to-send-personalized-files/). In the e-mail a field's merge tag stands for the picture, the name or the address of a link. A test e-mail does not fill them, but the preview does with `Enable live merge tag info`.
- **Klaviyo:** Audience, `Lists & segments`, your list, `Manage list`, `Import contacts`. Make each column a property by [`Create New Field`](https://help.klaviyo.com/hc/en-us/articles/1260806293150), and choose `Only import the consent in my file`: `Apply bulk consent` can subscribe people who had left. A picture is an image block with [`Dynamic image`](https://help.klaviyo.com/hc/en-us/articles/4408810769307).
- **MailPoet:** Subscribers, `Import`, [`Create new field`](https://kb.mailpoet.com/article/126-importing-subscribers-with-csv-files) for each column, and `Don't update` for the status of who is there. In the e-mail `[subscriber:cf_7]` stands for field 7, by the plugin's source (5.48.0) in the address of a link or a picture too. Give the command the host of WordPress's `Site Address`, `www.` and all, or every click ends on your home page.

Mailchimp can send [two versions](https://mailchimp.com/help/about-ab-tests/), these lists and your best sellers, and compare the clicks.

### What the file tells

- **It holds each address beside what its owner is likely to buy,** and with `--own` what they bought. On the machine only you can read it. An agency that gets it learns this of every subscriber, and `bestsellers` says that somebody has not ordered, or bought what few others did.
- **The lists leave your machine** with the import, and the e-mail tool keeps them.
- **An e-mail cannot be taken back.** It goes on showing what you have taken off the list for sale, or what the customer has bought since. So leave out [what people keep to themselves](#products-that-people-keep-to-themselves) before the round. It shows products sold out or hidden in your catalogue too, unless the gateway has [your list of them](RUNNING.md#items-out-of-stock).
- **Somebody with two addresses** can be offered at one what they bought by the other.
- **With `--own` a reader sees what was ordered with their address.** How many places `auto` gives it depends a little on what others bought.
- **Afterwards delete** `contacts.csv`, every file whose name begins with `mail.csv`, since a stopped run leaves one, and the fields in the e-mail tool.

## Three weeks of four without an export

If your shop sends its purchases, as [the plugin](#on-the-page) does, and most of your orders go through it, `bash weekly.sh` with nothing after it is enough. If you take many by telephone or in a store and keep them elsewhere, go on with an export each week.

It needs a `compose.yaml` with Kafka and Valkey, which keep the purchases. This one takes the place of yours, and `.env` stays and gets one more line. Do it right after a round, since the gateway forgets here what the shop has sent since the last export, until the next one brings it:

```bash
docker compose down
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.7.0/deploy/compose.yaml
echo "COMPOSE_PROFILES=app" >> .env
docker compose up -d
```

The gateway answers again once `docker compose logs gateway` says `serving` ([more on this file](RUNNING.md#kafka-and-valkey-in-docker)). Then:

1. After a week run `bash week.sh` with new exports.
2. In the three weeks after it run `bash weekly.sh`, and in the fourth `bash week.sh` with new exports again. The report of each round gives the date.

**A new product** is recommended to nobody until a round gets a list that has it, however often it is bought. So a product that you [keep out](#products-that-people-keep-to-themselves) stays out. The list alone is enough, without the orders. So in a week in which you have added products or taken some off, export the products, which takes seconds, put the file in the place of the old one, and run this in place of `bash weekly.sh`. It is your `week.sh` without the orders, so your line with `awk` runs too:

`bash <(sed 's/weekly.sh orders.csv/weekly.sh/' week.sh)`

- **Look each week for a line with `warning:`** among the last ones of the mail or of `week.log`. `your shop usually has 274 a week` in it says that the shop may not have sent all of its orders. The new bundle is served all the same, and what is missing comes with a new export alone ([more](RUNNING.md#a-round-without-an-export)).
- **Orders that somebody made up:** cancel them, export at once and run `bash week.sh`. They stay out from then on, also in the weeks without an export. Add `--last ''` to the line with `weekly.sh` for this once if no other order has come since the last export, or if the round stops because they were half of a day's customers or more.
- **Copy the export with its own time** if you take it to another machine or directory, as `scp -p` and `cp -p` do. What reached the gateway before that time and is not in the export counts as cancelled ([more](RUNNING.md#a-round-without-an-export)).
- **An order that you change after it was paid** stays among the events as it was: with the products, the address and the date of that moment. A product added later is missing, and an order with another address or date is another one to recserve. The next export puts it right.
- **If the shop's settings have an offset and you give a city,** or the other way round, the round stops, but only once 10 order lines are in the export since the clocks changed. With fewer the orders of an hour can be missing or count twice until the next export.
