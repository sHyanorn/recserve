# The shelf on a WooCommerce page

One file shows a row of recommended products and sends each purchase to the gateway. It needs [a gateway that answers](SHOPS.md). It was tried with WordPress 7.2 and WooCommerce 11.4.1 and 11.4.2, on the themes Ipsum, Twenty Twenty-Five and Storefront.

**A row tells what goes with a customer's purchases, and so what others bought.** It says no name, and reads only products that at least seven customers bought ([more](RUNNING.md#what-a-list-tells-of-another-customer)). If you sell what people keep to themselves, [leave those products out](SHOPS.md#products-that-people-keep-to-themselves) of the list for sale before you show a shelf, and each week.

**If a page of your own shows `/v1/similar` of 0.2.0 to 0.5.0,** everybody can see there what else the few buyers of a product bought. [Upgrade, or take it off](RUNNING.md#item-pages).

1. Put [`recserve-shelf.php`](../deploy/recserve-shelf.php) into `wp-content/plugins/` on the shop's server, by FTP or in a terminal. In that directory: `curl -fsSLO https://raw.githubusercontent.com/sHyanorn/recserve/v0.6.0/deploy/recserve-shelf.php && chmod 644 recserve-shelf.php`.
2. If the gateway runs on another machine, say at `10.0.0.5` in your private network, change two lines and run `docker compose up -d` there. At the top of the plugin's file it is `define('RECSERVE_GATEWAY', 'http://10.0.0.5:8080');`, and in `compose.yaml` `ports: ["127.0.0.1:8080:8080", "10.0.0.5:8080:8080", "127.0.0.1:8081:8081"]`. Keep the first address there, since `weekly.sh` asks at it. Let only the shop reach that port. If the gateway asks for [a token](RUNNING.md#a-token-on-the-api), write `define('RECSERVE_TOKEN', '<the token>');` into the shop's `wp-config.php`, above the line that says to stop editing.
3. In the admin open Plugins and activate `recserve shelf`. If it is not in the list, look at three things: the file is in that directory of the server, since the admin's `Upload Plugin` takes a `.zip` alone. It comes from the address above, and is no saved page of GitHub. The user of the web server may read it.
4. Open the page that is to have the shelf, as the home page, add the block `Shortcode` and write `[recserve_shelf]` into it, and nothing else. A page can have several, each in a block of its own.
5. For the pages of the categories open Appearance, Editor, Templates, `Product Catalog`, and add the same block under the products. This template also makes the page of the shop. For the pages of the products do the same in `Single Product`. A classic theme, as Storefront, has no such editor. There write this line for all of these into `recserve-shelf.php`, above its last line, `endif;`, and again into each new version of the file:
   ```php
   add_action('woocommerce_after_main_content', function () { echo do_shortcode('[recserve_shelf]'); }, 5);
   ```

**When it works,** the page has a row of products under "You may also like…", in the shop's language and with its own prices, buttons and links. In a private window you see what a visitor gets: the best sellers of 14 days. A customer who is logged in and has an order that you have marked as `Completed` gets products that they have not bought in the last year. Everybody else gets a visitor's shelf, also somebody who has only bought as a guest.

**On the page of a category** the shelf is of that category, and on the page of a product it leaves that product out. There a visitor without an order sees first what at least five customers bought with the product, then what sells best in its category, and then in the whole shop. In a small shop few products have been bought by so many, and the row begins with the category. A customer who bought only what [few others](RUNNING.md#what-a-list-tells-of-another-customer) did sees the same, without what they have. `[recserve_shelf category="Clothing > Hoodies"]` shows that category on any page: write it with those above it, as in the export of the products, but a comma without `\`. If the name holds a `"`, use single quotes, as `category='Pipes > 1/2"'`. If you rename a category, write its new name here after the next round. `[recserve_shelf category=""]` shows the whole shop on the page of a category or a product too. If your shop has a few large categories, try that on the page of a product and look at both: at two of four shops the whole shop's best sellers found more than those of a large category (D373).

## When there is no shelf

The place stays empty, and the rest of the page is as it was. If you are logged in as a manager of the shop, a line there says why:

- `Failed to connect`: the gateway is stopped, still loads its files, or has another address.
- `unauthorized`: the gateway asks for a token, and `wp-config.php` has none or another.
- `What answers at … is no recserve gateway`: the address at the top of the file is another service's, as that of the shop itself, or has the port 8081 or a path as `/v1` behind it.
- `the bundle does not know the item`: nobody had bought this product by the last round, and the gateway was too slow to be asked for another list.
- `Operation timed out`: it took longer than a second. For the next 30 seconds no shelf asks, so that a gateway that hangs does not slow the shop.
- `2 products to show, and a row has 4`: hidden and sold out products are left out, and so is what the customer who is logged in has bought in the last year. In a small category too few can be left for them, while a visitor has a row. A row that is not full is not shown.
- `the bundle does not know the category`: it is written another way, or it is new since the last round.

If there is no line either, the browser runs no JavaScript or the plugin is not active. If the shelf stays after you have switched the plugin off, or a new address changes nothing, the file is in `mu-plugins/` too, as the tab `Must-Use` under Plugins shows. Delete that one.

## Good to know

- **Caches:** you need to set nothing. Each browser fetches its own shelf in a request that page caches do not keep.
- **In a shop with several languages** the shelf shows each product in the language of the page, tried with Polylang 3.9.3, and one without a translation as it is. recserve takes the translations of a product for products of their own. So a customer who buys in two languages can be shown what they have bought in the other.
- **Purchases** go to the gateway when an order becomes `Processing` or `Completed`. If the gateway does not answer, the order goes through, a second later at most, and the next export brings the purchase.
- **An order with cash on delivery counts at once,** though nobody has paid. In a shop with few orders somebody can push a product to the front of the best sellers with a dozen or two that they make up, each with another address. Six made-up customers are also enough to [open a product](RUNNING.md#what-a-list-tells-of-another-customer) that one real customer bought, so that a list tells what else this one bought. Cancel such orders. The next export leaves them out, and the gateway counts them for 14 days at most. A [round without an export](SHOPS.md#three-weeks-of-four-without-an-export) still has them, for four weeks at most if you go by that page. To be rid of them at once, run `bash week.sh` with new exports.
- **Before you delete the plugin** or switch it off, take the blocks out of the pages. Without it they show the word `[recserve_shelf]`.
