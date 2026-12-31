# From a shop's exports to recommendations

Two exports from the admin of Shopify or WooCommerce are enough. You need a machine with linux/amd64 and Docker with Compose, which `docker compose version` shows. Put the files into a directory of their own there and run every command in it. Somebody in the shop must be able to work in a terminal. What the service answers is shown by [a plugin](#on-the-page) on WooCommerce and by [a file in the theme](#on-a-shopify-page) on Shopify.

1. Export and prepare the files: [Shopify](#shopify) or [WooCommerce](#woocommerce).
2. [Build, serve and ask](#build-serve-and-ask).
3. Put the shelf on the page: [Shopify](#on-a-shopify-page) or [WooCommerce](#on-the-page).
4. Do it again [each week](#each-week).

## Shopify

**First see if your theme knows a customer's orders.** This takes two minutes and no machine. In the admin open Online Store, Themes, and click `...` at your theme and `Duplicate`. At the copy click `Customize`, add a section `Custom Liquid`, write `{{ customer.orders.size }}` into it and save. Open the copy's preview and log in as a customer who has ordered. With a number above 0 the shelf can show each customer products that are new to them, and with 0 the best sellers alone. If you see nothing although you are logged in, wait with the rest: the shop does not tell the theme who is there, [a fault of Shopify's](https://community.shopify.dev/t/customer-is-null-on-storefront-after-login-via-shopify-com-account/17327) that shops still reported in May 2026. Delete the copy.

**The orders:** in the admin open Orders, click Export, choose `Orders by date` with the last two or three years and `Plain CSV file`, and click `Export orders`. More than 50 orders come [by e-mail](https://help.shopify.com/en/manual/orders/export-orders). Save the file as `orders_export.csv`.

**The products:** open Products, click Export, choose `All products` and `Plain CSV file`. Save the file as `products_export.csv`.

If Shopify cannot export all products at once, export them [in parts, each by a filter](https://help.shopify.com/en/manual/products/import-export/export-products), and join them: `awk 'FNR > 1 || NR == 1' part1.csv part2.csv > products_export.csv` keeps the line with the names of the columns once. Exports of orders join the same way.

Do not save the files in a spreadsheet: it rounds long SKUs, and such a file is refused. Then run:

```bash
chmod 755 . && chmod 600 orders_export.csv products_export.csv    # others may read what follows, and not the addresses
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 shopify orders_export.csv products_export.csv day1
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
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 shopify orders_export.csv products_export.csv day1 --without parcel-protection
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 split day1/orders.csv day1 --for-sale day1/for-sale.csv
```

- **What counts as a purchase:** an order that its customer still wants, paid or not yet, as with cash on delivery. Orders that were refunded in full, voided, expired or cancelled do not count, nor do test orders, orders without an e-mail address and lines with a quantity of 0. The export does not say which line of a partly refunded order went back, so all its lines count.
- **Test orders** made with Shopify's Test payment gateway are left out. Those made in the test mode of Shopify Payments look like real ones in the file: [delete them](https://help.shopify.com/en/manual/checkout-settings/test-orders/processing-test-order) before the export.
- **The item is the product,** all its variants in one. A line belongs to the product that has its SKU today, or else to the only one with its name. The last line of the output counts the lines for which there is none, and names the most frequent. If a fifth or more of what sold in the last 30 days has none, products are missing from the file, and the command stops. If you deleted them from the shop, add `--whole-list` to it, to the split after it and to both lines of [each week](#each-week).
- **The item's ID is the handle,** the last part of the address of the product's page. A new title leaves the handle [as it is](https://shopify.dev/docs/api/liquid/basics#creating-and-modifying-handles). If you change a handle, do [the week's round](#each-week) the same day: until then the shelf leaves the product out. In a language for which you have translated the handle it does so too.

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

**A shop in another language** shows the words of WordPress and WooCommerce on this page in its own, as `Bezahlung ausstehend` for `Pending payment` and `Produktkatalog` for `Product Catalog`. The plugin for the orders stays English. The file of the products then has names of its own for the columns, and the split knows them by their places if you choose these four alone.

**The products:** open Products, All Products, click Export, choose the columns `ID`, `Name`, `Published` and `Categories` and all product types but `Product variations`, and click `Generate CSV`. Save the file as `wc-product-export.csv`. The products that are published are for sale. Then run this, with [your shop's time zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones):

```bash
chmod 755 .
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 split orders.csv day1 --for-sale wc-product-export.csv --timezone Europe/Berlin
```

- **The item is the product,** all its variations in one, by the number that your page has as `$product->get_id()`.
- **The customer's ID,** which [the plugin](#on-the-page) works out for you, is `hash('sha256', strtolower(trim($order->get_billing_email())))`. For somebody who is logged in, `$order` is `wc_get_orders(['customer_id' => get_current_user_id(), 'status' => 'completed', 'limit' => 1])[0] ?? null`, their last order that you have marked as completed. For everybody else, and if there is no such order, send `visitor` as the ID: the answer is the best sellers.
- **The address in the account does not say who somebody is.** Customers can change it themselves to any other, and WooCommerce does not check it. With an ID made of it they would see what is recommended to somebody else.
- **Whoever orders with another person's address** is shown that person's list as soon as the order is `Completed`, in every shop whose checkout takes any address, as WooCommerce's does. You mark an order so, and one of downloads alone becomes so by itself when it is paid, or at once if it is free. The plugin's shelf then shows products chosen by that person's purchases, and a page of yours that sends `own` shows the purchases too.
- **An insurance or a fee** that you sell as a product: delete the line with its number from `wc-product-export.csv`.
- **Your own test orders** look like real ones in the file: delete them before the export.
- **If you may not enter PHP code,** which takes the right `edit_themes`, leave step 5 out and run `tr A-Z a-z < orders.csv > small.csv` before the split, and split `small.csv`. That turns the whole file into small letters, since `Jane@example.com` and `jane@example.com` would count as two people. The customer's ID is then the address in small letters, and it stands in every file.

## Build, serve and ask

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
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
echo "TAG=0.6.0" > .env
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

What the split and the build do, and how to send purchases as they happen, is in [README.md](../README.md#your-own-data). Give each the order's own time, to the second, in WooCommerce `$order->get_date_created()->getTimestamp() * 1000`: with 11:08:00 for 11:08:36 the next export counts it twice.

### The customer's ID

It is the SHA-256 of the e-mail address, in small letters and without blanks around it. The files and the gateway's logs then hold no address. The ID is not anonymous: whoever knows an address can work out its ID. Keep the files and logs as you keep personal data. Send the ID from your server and not from the customer's browser, since the gateway answers whoever asks. On Shopify [nothing sends it](#on-a-shopify-page).

## On the page

This is for WooCommerce. One file shows a row of products and sends each purchase to the gateway. It was tried with WordPress 7.2 and WooCommerce 11.4.1 and 11.4.2, on the themes Ipsum, Twenty Twenty-Five and Storefront.

1. Put [`recserve-shelf.php`](../deploy/recserve-shelf.php) into `wp-content/plugins/` on the shop's server, by FTP or in a terminal. In that directory: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/deploy/recserve-shelf.php && chmod 644 recserve-shelf.php`. There you can switch it off in the admin, which `mu-plugins/` does not allow.
2. If the gateway runs on another machine, say at `10.0.0.5` in your private network, change two lines and run `docker compose up -d` there. At the top of the plugin's file it is `define('RECSERVE_GATEWAY', 'http://10.0.0.5:8080');`, and in `compose.yaml` `ports: ["127.0.0.1:8080:8080", "10.0.0.5:8080:8080", "127.0.0.1:8081:8081"]`. Keep the first address there, since `weekly.sh` asks at it. Let only the shop reach that port. If the gateway asks for [a token](RUNNING.md#a-token-on-the-api), write `define('RECSERVE_TOKEN', '<the token>');` into the shop's `wp-config.php`, above the line that says to stop editing. An order that is paid between the gateway's start with a new token and that line is refused, and the next export brings it.
3. In the admin open Plugins and activate `recserve shelf`. If it is not in the list, look at three things: the file is in that directory of the server, since the admin's `Upload Plugin` takes a `.zip` alone. It comes from the address above, and is no saved page of GitHub. The user of the web server may read it.
4. Open the page that is to have the shelf, as the home page, add the block `Shortcode` and write `[recserve_shelf]` into it, and nothing else. A page can have several, each in a block of its own.
5. For the pages of the categories open Appearance, Editor, Templates, `Product Catalog`, and add the same block under the products. This template also makes the page of the shop. For the pages of the products do the same in `Single Product`. A classic theme, as Storefront, has no such editor. There write this line for all of these into `recserve-shelf.php`, above its last line, `endif;`:
   ```php
   add_action('woocommerce_after_main_content', function () { echo do_shortcode('[recserve_shelf]'); }, 5);
   ```
   It stays when you change the theme. On a block theme take it out and use the blocks. A new version of the file lacks it.

**On the page of a category** the shelf is of that category, and on every other page of the whole shop. On the page of a product it leaves that product out. `[recserve_shelf category="Clothing > Hoodies"]` shows that category on any page: write it with those above it, as in the export of the products, but a comma without `\`. If the name holds a `"`, use single quotes, as `category='Pipes > 1/2"'`: in double ones the shelf is of the whole shop, without a word. If you rename a category, write its new name here after the next round: a shelf with the old one is then empty, and only a manager of the shop sees why. `[recserve_shelf category=""]` shows the whole shop on the page of a category too.

**When it works,** the page has a row of products under "You may also like…", in the shop's language and with its own prices, buttons and links. The row is as long as those of your shop page. `Add to cart` leaves the visitor on the page and shows `View cart` at the button, if the shop's setting for AJAX buttons is on. Open the page in a private window for what a visitor gets: the best sellers of 14 days. A customer who is logged in and has an order that you have marked as `Completed` gets products that they have not bought in the last year.

**When it does not,** the place stays empty, and the rest of the page is as it was. If you are logged in as a manager of the shop, a line there says why:

- `Failed to connect`: the gateway is stopped, still loads its files, or has another address.
- `unauthorized`: the gateway asks for a token, and `wp-config.php` has none or another.
- `What answers at … is no recserve gateway`: the address at the top of the file is another service's, as that of the shop itself, or has the port 8081 or a path as `/v1` behind it.
- `Operation timed out`: it took longer than a second. The page does not wait for it. For the next 30 seconds no shelf asks, so that a gateway that hangs does not slow the shop. So a shelf can come back 30 seconds after the gateway. Orders are sent all the same.
- `2 products to show, and a row has 4`: hidden and sold out products are left out, and a row that is not full is not shown. A small category may have no more.
- `the bundle does not know the category`: it is written another way, or it is new since the last round.

If there is no line either, the browser runs no JavaScript or the plugin is not active.

If the shelf stays after you have switched the plugin off, or a new address changes nothing, look at the tab `Must-Use` under Plugins. The file is in `mu-plugins/` too, and then only the address in that one counts.

- **Caches:** you need to set nothing. The page holds an empty place, the same for everybody, and each browser then fetches its own shelf in a request that page caches do not keep. With WP Super Cache 3.1.7, set to keep the pages of customers too, each still got their own. After a customer had logged out, the button Back of the browser brought the page with a visitor's shelf.
- **In a shop with several languages** the shelf shows each product in the language of the page, tried with Polylang 3.9.3. A product without a translation is shown as it is. recserve takes the translations of a product for products of their own, since the export gives each a number of its own. So it learns from each language by itself, and a customer who buys in two can be shown what they have bought in the other.
- **Purchases** go to the gateway when an order becomes `Processing` or `Completed`, with [the order's own time](#build-serve-and-ask). If the gateway does not answer, the order goes through, a second later at most, and the next export brings the purchase.
- **An order with cash on delivery counts at once,** though nobody has paid. In a shop with few orders somebody can push a product to the front of the best sellers with a dozen or two that they make up, each with another address. Cancel these. The next export leaves them out, and the gateway counts them for 14 days at most.
- **Before you delete the plugin** or switch it off, take the blocks out of the pages. Without it they show the word `[recserve_shelf]`.

## On a Shopify page

One file in your theme shows a row of products. **We have not tried it in a real shop,** only in a made-up one with Shopify's own Liquid and the cards of its themes Dawn and Horizon.

Your visitors' browsers ask the gateway, so it needs an address, as `shelf.example.com`: a DNS record of your domain that points to the machine, and the ports 80 and 443 open to everybody. It also needs a key, with which your theme signs what a customer bought. This makes and prints one:

```bash
sudo sh -c 'umask 077 && openssl rand -hex 32 > shelf.key && chown 65532 shelf.key && cat shelf.key'
```

Save this in the place of `compose.yaml`, with your address in it, and run `docker compose up -d`:

```yaml
services:
  gateway:
    image: ghcr.io/shyanorn/recserve-gateway:${TAG}
    command: ["-admin-addr=:8081", "-bundle=${BUNDLE}", "-history-retention=8760h", "-preload=${PRELOAD}", "-shelf-addr=:8082", "-shelf-key-file=shelf.key", "-max-rate=100"]
    volumes: [".:/data:ro"]
    ports: ["127.0.0.1:8080:8080", "127.0.0.1:8081:8081"]
    restart: always
  caddy:
    image: caddy:2.11
    command: caddy reverse-proxy --from shelf.example.com --to gateway:8082
    ports: ["80:80", "443:443"]
    volumes: ["certificates:/data"]
    restart: always
volumes:
  certificates:
```

Caddy gets the certificate by itself. `curl -s https://shelf.example.com/v1/shelf -d '{}'` then gives the handles of the best sellers. Now the theme:

1. Duplicate your theme again. At the copy click `...` and `Edit code`, select the folder `sections`, click `New file` and name it `recserve-shelf.liquid`, by that name and no other.
2. Put the whole of [this file](../deploy/recserve-shelf.liquid) into it, in the place of what is there. Near its top write your address for `https://shelf.example.com` and the key between the quotes of `assign key = ''`, and save.
3. At the copy click `Customize` and add the section `recserve shelf` to the home page, and to the pages for products and collections if you like. Save, and load the editor again to see the shelf.
4. Open the copy's preview and log in as a customer. On the machine `curl -s localhost:8080/metrics | grep ^recserve_shelf` then has a number above 0 at `verified`. If it is at `wrong`, the theme has another key than `shelf.key`, and everybody gets the best sellers.
5. Publish the copy.

**When it works,** there is a row of four products with the theme's own cards, prices and language: in a private window the best sellers of 14 days, and for a customer who is logged in products that are not in their latest orders. Of these a theme sees 20 to 50, and 50 lines of each. An order counts for its customer once it is paid, and for the best sellers after the week's round. The page of a product leaves that product out. The page of a collection shows products that have [its handle as a tag](#the-page-of-a-category).

**When it does not,** the place stays empty. In the editor a line there says why:

- `Could not find asset snippets/card-product.liquid`: your theme draws its products another way. The file says beside that line what Horizon needs. For another theme, copy the line that draws a product on its collection page, with `item` as the product.
- `does not answer`: the gateway or Caddy is stopped, or has another address. `docker compose logs caddy` says if there is no certificate.
- `The shop has no section recserve-shelf`: the file has another name.
- `2 products to show, and a row has 4`: hidden and sold out products are left out.
- `the bundle does not know the category`: no product had the collection's handle as a tag at the last round.

**Your apps can read more than before.** With Shopify's new customer accounts, the scripts that they put into the shop's pages can now read which products the customer who is logged in bought, and when. If you do not want that, delete the lines from `For best sellers alone, delete from here` to `to here` in the file. Everybody then gets the best sellers.

**What others can learn of a customer.** What goes with a product that one customer alone bought is what that customer bought.

- **Strangers** get the best sellers. If they flood the address, the shelf stays empty and the shop goes on.
- **Whoever has the key** can ask what goes with any product: everybody who may edit or export the theme's code, and every app that may read themes. To end that, make a new key, write it into the theme and run `docker compose restart gateway`.
- **Whoever bought and paid for** such a product is shown some of what its other customer bought, also if they send it back later.
- **Whoever has your address next** is sent what your customers bought. So take the section out of the theme before you give the address up.

## The page of a category

Name the category in the request, and every product in the answer is in it:

```bash
curl -s localhost:8080/v1/recommend -d '{"user_id":"'"$(cat id)"'","k":10,"own":"auto","category":"Toys"}'
```

- **On WooCommerce** [the plugin](#on-the-page) does it. `Clothing` holds what is in `Clothing > Hoodies` too.
- **On Shopify** a category is a product's `Type` or one of its `Tags`, since the export does not say [which collections a product is in](https://help.shopify.com/en/manual/products/import-export/export-products). Give the products of a collection its handle as a tag, `hoodies` for `/collections/hoodies`. [The shelf](#on-a-shopify-page) then asks for it on the collection's page.
- **A category with fewer products** than you ask for gives those it has, and none of another.
- **The status 404** says that the bundle does not know the name: it is written another way, capital letters count, or the category is new since the last round. Leave the shelf out then.
- **A product that changes its category** changes it here with the next round.

## Each week

Take [`weekly.sh`](../README.md#the-next-export) once, into the same directory:

```bash
curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/deploy/weekly.sh
```

For Shopify, write this once as `week.sh` beside it, here in `/srv/shop`:

```sh
set -e
cd /srv/shop
in=in-$(date +%Y%m%d-%H%M%S)
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.6.0 shopify orders_export.csv products_export.csv "$in" --without parcel-protection
bash weekly.sh "$in/orders.csv" --for-sale "$in/for-sale.csv"
```

For WooCommerce, this line takes the place of the last three:

```sh
bash weekly.sh orders.csv --for-sale wc-product-export.csv --timezone Europe/Berlin
```

Each week export both files again, put them in the place of the old ones, and run `bash week.sh`, or let cron do it after something has put the new exports there: `17 4 * * 1 bash /srv/shop/week.sh 2>&1 | tee /srv/shop/week.log`. Cron then mails you all of it, too.

- **Give the same `--without` as on the first day.** If it is missing, the insurance is back and is recommended to everybody. Look at the ten in `week.log` each week.
- **The round starts the gateway again on the new bundle,** which it has written into `.env`. So `docker compose up -d`, `docker restart` and a restart of the machine serve the new bundle too. The gateway does not answer while it loads its files, for [4 to 5 seconds](../bench-results/outages/weekly.txt) with 700,000 order lines and longer with more, and the shelf is empty then. Purchases that you sent it after the export was made are gone until the next export brings them, so export shortly before the round. A [list of items out of stock](RUNNING.md#items-out-of-stock) that you sent is gone too: send it again after each round. The plugin leaves out what is sold out by itself.
- **Look at the date of the file of products.** The last lines say if the list for sale is that of the last export, letter for letter, and if it has items without a row in the last export that have older rows now. The first is right if nothing was added or taken off, the second if you sell them again, or if the last export lacked their orders. Otherwise export the products again and repeat the round.
- **Read the last lines.** They give the date of the newest order, how well the lists did and three customers' lists before and now, by the products' names ([what to look for](RUNNING.md#the-last-lines-of-a-round)). The mail then says what a customer is shown: treat it as personal data.
- **To go back to the bundle of the week before** if the export was wrong: `mv .env.before .env && docker compose up -d`. The gateway then forgets the orders of this export too.
- **To go back if the export was right** and only the lists are worse, keep its orders, or customers are shown again what they bought last week: `sed -i /^BUNDLE=/d .env && grep ^BUNDLE= .env.before >> .env && docker compose up -d`.
- **If a file is missing, spoiled or only a part,** the round stops and says why, and the gateway goes on with the bundle it has. That is so too if orders of the last export are missing, or if a fifth or more of what sold in the last 30 days is not in the list for sale.
- **If orders are gone on purpose,** or many customers sent theirs back after a sale, add `--last ''` at the end of the line with `weekly.sh` for one run. If they are more than a tenth, that run ends with the old bundle and gives the commands that take the new one.
- **If the list is right all the same,** as in a shop whose items sell out in days or that has deleted products, add `--whole-list` at the end of that line, and for Shopify to the line before it too.
- **Each round leaves a directory `week-<time>`,** and for Shopify `in-<time>`. Delete the old ones, but not those that `.env`, `.env.before` and, after a [move from 0.5.0](RUNNING.md#from-050-to-060), `.env.0.5.0` name.
