# From a shop's exports to recommendations

Two exports from the admin of Shopify or WooCommerce are enough. You need a machine with linux/amd64 and Docker with Compose, which `docker compose version` shows. Put the files into a directory of their own there and run every command in it. Somebody in the shop must be able to work in a terminal, and to change the code of the theme, which shows what the service answers.

1. Export and prepare the files: [Shopify](#shopify) or [WooCommerce](#woocommerce).
2. [Build, serve and ask](#build-serve-and-ask).
3. Do it again [each week](#each-week).

**A customer can learn from the shelf what another one bought.** Whoever orders a product that only one or two others bought is then shown mostly what those others bought. With three to five others it is less, but still so. No name is shown, but somebody who knows that a friend has the product learns what else the friend bought. No version mends this yet. If you sell what people keep to themselves, [leave those products out](#products-that-people-keep-to-themselves). If your product pages ask `/v1/similar`, they tell [everybody](RUNNING.md#item-pages).

## Shopify

**The orders:** in the admin open Orders, click Export, choose `Orders by date` with the last two or three years and `Plain CSV file`, and click `Export orders`. More than 50 orders come [by e-mail](https://help.shopify.com/en/manual/orders/export-orders). Save the file as `orders_export.csv`.

**The products:** open Products, click Export, choose `All products` and `Plain CSV file`. Save the file as `products_export.csv`.

If Shopify cannot export all products at once, export them [in parts, each by a filter](https://help.shopify.com/en/manual/products/import-export/export-products), and join them: `awk 'FNR > 1 || NR == 1' part1.csv part2.csv > products_export.csv` keeps the line with the names of the columns once. Exports of orders join the same way.

Do not save the files in a spreadsheet: it rounds long SKUs, and such a file is refused. Then run:

```bash
chmod 755 . && chmod 600 orders_export.csv products_export.csv    # others may read what follows, and not the addresses
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 shopify orders_export.csv products_export.csv day1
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
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 shopify orders_export.csv products_export.csv day1 --without parcel-protection
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 split day1/orders.csv day1 --for-sale day1/for-sale.csv
```

- **What counts as a purchase:** an order that its customer still wants, paid or not yet, as with cash on delivery. Orders that were refunded in full, voided, expired or cancelled do not count, nor do test orders, orders without an e-mail address and lines with a quantity of 0. The export does not say which line of a partly refunded order went back, so all its lines count.
- **Test orders** made with Shopify's Test payment gateway are left out. Those made in the test mode of Shopify Payments look like real ones in the file: [delete them](https://help.shopify.com/en/manual/checkout-settings/test-orders/processing-test-order) before the export.
- **The item is the product,** all its variants in one. A line belongs to the product that has its SKU today, or else to the only one with its name. The last line of the output counts the lines for which there is none, and names the most frequent. If a fifth or more of what sold in the last 30 days has none, products are missing from the file, and the command stops. If you deleted them from the shop, add `--whole-list` to it, to the split after it and to both lines of [each week](#each-week).
- **The item's ID is the handle,** the last part of the address of the product's page. Your page has it as `{{ product.handle }}` and finds each recommended product by it. A new title leaves the handle [as it is](https://shopify.dev/docs/api/liquid/basics#creating-and-modifying-handles). If you change a handle, do [the week's round](#each-week) the same day: until then the answers hold the old one.
- **The customer's ID** in your theme is `{{ customer.email | strip | downcase | sha256 }}` ([the filter](https://shopify.dev/docs/api/liquid/filters/sha256)). A customer who changes their address there [has to verify the new one](https://help.shopify.com/en/manual/customers/customer-accounts). For the older legacy customer accounts we found nothing from Shopify that says so. [More on this ID](#the-customers-id).

## WooCommerce

**The orders:** install the free plugin [Advanced Order Export For WooCommerce](https://wordpress.org/plugins/woo-order-export-lite/), and open WooCommerce, Export Orders. These settings are those of its version 4.1.5:

1. `Date range`: the last two or three years.
2. `Format`: `CSV`. For `Time` choose `custom` and write `H:i:s`, so that the file has the seconds.
3. `Filter by order`, `Order statuses`: take out `Pending payment`, which [nobody has paid](https://woocommerce.com/document/managing-orders/order-statuses/). `Processing`, `On hold` and `Completed` stay.
4. `Filter by product`: tick `Skip fully refunded items`.
5. `Misc settings`: tick `Custom PHP code to modify output` and paste this line, which puts [an ID](#the-customers-id) in the place of each address:
   ```php
   add_filter('woe_get_order_value_billing_email', function ($a) { return $a ? hash('sha256', strtolower(trim($a))) : ''; });
   ```
6. `Set up fields to export`: leave `Add products as` at `rows`, for `all rows`. Click `Remove all fields`. Drag in `Email (Billing)` from `Billing Address`, `Product Id` from `Products` and `Order Date` from `Common`, and rename them to `customer_id`, `item_id` and `created_at`.
7. Click `Save settings`, for the next week, and `Export`. Save the file as `orders.csv`.

The first line of the file has the three names, and each other line an ID of 64 characters, a number and a time.

**The products:** open Products, All Products, click Export, choose the columns `ID` and `Published` and all product types but `Product variations`, and click `Generate CSV`. Save the file as `wc-product-export.csv`. Then run this, with [your shop's time zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones):

```bash
chmod 755 .
awk -F, 'BEGIN { print "item_id" } $2 + 0 == 1 { print $1 }' wc-product-export.csv > for-sale.csv    # the published products
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 split orders.csv day1 --for-sale for-sale.csv --timezone Europe/Berlin
```

- **The item is the product,** all its variations in one, by the number that your page has as `$product->get_id()`.
- **The customer's ID** in your theme is `hash('sha256', strtolower(trim($order->get_billing_email())))`. For somebody who is logged in, `$order` is `wc_get_orders(['customer_id' => get_current_user_id(), 'status' => 'completed', 'limit' => 1])[0] ?? null`, their last order that you have marked as completed. For everybody else, and if there is no such order, send `visitor` as the ID: the answer is the best sellers.
- **The address in the account does not say who somebody is.** Customers can change it themselves to any other, and WooCommerce does not check it. With an ID made of it they would see what is recommended to somebody else.
- **Whoever orders with another person's address** is shown that person's list as soon as the order is `Completed`, in every shop whose checkout takes any address, as WooCommerce's does. You mark an order so, and one of downloads alone becomes so by itself when it is paid, or at once if it is free. A page that sends `own` then shows that person's purchases too. Leave `own` out to keep those off your pages.
- **An insurance or a fee** that you sell as a product: delete the line with its number from `for-sale.csv`.
- **Your own test orders** look like real ones in the file: delete them before the export.
- **If you may not enter PHP code,** which takes the right `edit_themes`, leave step 5 out and run `tr A-Z a-z < orders.csv > small.csv` before the split, and split `small.csv`. That turns the whole file into small letters, since `Jane@example.com` and `jane@example.com` would count as two people. The customer's ID is then the address in small letters, and it stands in every file.

## Products that people keep to themselves

Leave them out of the list for sale, the first time and each week. Then the shelf shows them to nobody, and an order for one changes no shelf.

- **On Shopify** write their handles behind `--without`, as `--without parcel-protection massage-oil`, in the command above and in [`week.sh`](#each-week).
- **On WooCommerce** take this line in place of the one with `awk`, above and in `week.sh`, and put your products' numbers in place of 108 and 112:

  ```sh
  awk -F, -v private='108 112' 'BEGIN { split(private, p, /[^0-9]+/); for (i in p) if (p[i]) gone[p[i]] = 0 } $1 in gone { gone[$1] = 1; print "left out: " $1 > "/dev/stderr"; next } $2 + 0 == 1 { sale[++n] = $1 } END { for (i in gone) if (!gone[i]) { print "not in the export: " i > "/dev/stderr"; exit 1 } print "item_id"; for (i = 1; i <= n; i++) print sale[i] }' wc-product-export.csv > for-sale.csv
  ```

  Compare the numbers that it says it left out with those in your shop. If one is not in the export, the line says so and writes no list, and the split stops. Take the number of a product that you have deleted out of the line.
- **If your shop runs already,** change `week.sh`, export both files again and run it today. Until a round ends with the new bundle the old lists stay, and so do pages in a cache. A bundle from before brings the old lists back.
- **If the split stops** because the list lacks a fifth of what sells, add `--whole-list` to it, and in `week.sh` [as told there](#each-week).
- **If they are most of what you sell,** show everybody the best sellers: send `visitor` as the customer's ID.
- **Your other products** tell less if you leave out all that fewer than five customers have bought. Nobody is shown those then.

## Build, serve and ask

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
```

The last line that it prints is the bundle's `<version>`. Save this as `compose.yaml` in the same directory:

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
echo "TAG=0.5.0" > .env
echo "BUNDLE=day1/bundle/<version>" >> .env
echo "PRELOAD=day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz" >> .env
docker compose up -d
```

These take the place of the `docker run -d` that the split prints. The gateway answers once `docker compose logs gateway` says `serving`. Ask for a customer by the address they order with:

```bash
printf %s 'jane2001@example.com' | tr -d ' ' | tr A-Z a-z | sha256sum | cut -c1-64 > id
curl -s localhost:8080/v1/recommend -d '{"user_id":"'"$(cat id)"'","k":10,"own":"auto"}'
```

The answer holds ten IDs of products, the best first, and `"coverage":{"shards":2,"answered":2}`. Those with `"own":true` the customer bought before; without `own` in the request there are none from the last year. If it has `"coverage":null`, the gateway does not know the customer: the ID is another one, or they bought nothing in the last year.

What the split and the build do, and how to send purchases as they happen, is in [README.md](../README.md#your-own-data). Send a purchase with the order's own time, to the second. The next export then has the same purchase and counts it once; with 11:08:00 for 11:08:36 it counts twice. The hour that comes twice when the clocks go back counts as the first in an export, so a purchase of the second counts twice as well. For WooCommerce that time is `$order->get_date_created()->getTimestamp() * 1000`.

### The customer's ID

It is the SHA-256 of the e-mail address, in small letters and without blanks around it. The files and the gateway's logs then hold no address. The ID is not anonymous: whoever knows an address can work out its ID. Keep the files and logs as you keep personal data. Send the ID from your server and not from the customer's browser, since the gateway answers whoever asks.

- **On WooCommerce** the theme's PHP runs on your server: let it ask the gateway and write the shelf into the page.
- **On Shopify** a theme cannot ask. [An app proxy](https://shopify.dev/docs/apps/build/online-store/app-proxies) passes the page's request for `/apps/<path>` on to a server of yours, signed and with the customer who is logged in as `logged_in_customer_id`. That server [checks the signature](https://shopify.dev/docs/apps/build/online-store/app-proxies/authenticate-app-proxies), looks up the customer's e-mail address, works out the ID and asks the gateway. We have not tried this way in a shop.

## Each week

Take [`weekly.sh`](../README.md#the-next-export) once, into the same directory:

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.5.0/deploy/weekly.sh
```

For Shopify, write this once as `week.sh` beside it, here in `/srv/shop`:

```sh
set -e
cd /srv/shop
in=in-$(date +%Y%m%d-%H%M%S)
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.5.0 shopify orders_export.csv products_export.csv "$in" --without parcel-protection
bash weekly.sh "$in/orders.csv" --for-sale "$in/for-sale.csv"
```

For WooCommerce, these two lines take the place of the last three:

```sh
awk -F, 'BEGIN { print "item_id" } $2 + 0 == 1 { print $1 }' wc-product-export.csv > for-sale.csv
bash weekly.sh orders.csv --for-sale for-sale.csv --timezone Europe/Berlin
```

Each week export both files again, put them in the place of the old ones, and run `bash week.sh`, or let cron do it after something has put the new exports there: `17 4 * * 1 bash /srv/shop/week.sh 2>&1 | tee /srv/shop/week.log`. Cron then mails you all of it, too.

- **Give the same `--without` as on the first day.** If it is missing, the insurance is back and is recommended to everybody. Look at the ten in `week.log` each week.
- **The round starts the gateway again on the new bundle,** which it has written into `.env`. So `docker compose up -d`, `docker restart` and a restart of the machine serve the new bundle too. The gateway does not answer while it loads its files, for [4 to 5 seconds](../bench-results/outages/weekly.txt) with 700,000 order lines and longer with more: let your page leave the shelf out then. Purchases that you sent it after the export was made are gone until the next export brings them, so export shortly before the round.
- **Look at the date of the file of products.** The last lines say if the list for sale is that of the last export, letter for letter, and if it has brought back items that were not for sale then. The first is right if nothing was added or taken off, the second if you sell them again. Otherwise export the products again and repeat the round.
- **To go back to the bundle of the week before** if the export was wrong: `mv .env.before .env && docker compose up -d`. The gateway then forgets the orders of this export too. If that bundle still holds [products that people keep to themselves](#products-that-people-keep-to-themselves), the shelf shows them again.
- **To go back if the export was right** and only the lists are worse, keep its orders, or customers are shown again what they bought last week: `sed -i /^BUNDLE=/d .env && grep ^BUNDLE= .env.before >> .env && docker compose up -d`.
- **If a file is missing, spoiled or only a part,** the round stops and says why, and the gateway goes on with the bundle it has. That is so too if orders of the last export are missing, or if a fifth or more of what sold in the last 30 days is not in the list for sale.
- **If orders are gone on purpose,** or many customers sent theirs back after a sale, add `--last ''` at the end of the line with `weekly.sh` for one run. If they are more than a tenth, that run ends with the old bundle and gives the commands that take the new one.
- **If the list is right all the same,** as in a shop whose items sell out in days or that has deleted products, add `--whole-list` at the end of that line, and for Shopify to the line before it too.
- **Each round leaves a directory `week-<time>`,** and for Shopify `in-<time>`. Delete the old ones, but not the two that `.env` and `.env.before` name.
