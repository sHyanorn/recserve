# The shelf on a Shopify page

One file in your theme shows a row of recommended products. It needs [a gateway that answers](SHOPS.md). **We have not tried it in a real shop,** only in a made-up one with Shopify's own Liquid and the cards of its themes Dawn and Horizon.

**A row tells what goes with a customer's purchases, and so what others bought.** It says no name, and reads only products that at least seven customers bought ([more](#what-others-can-learn-of-a-customer)). If you sell what people keep to themselves, [leave those products out](SHOPS.md#products-that-people-keep-to-themselves) of the list for sale before you show a shelf, and each week.

**If a page of your own shows `/v1/similar` of 0.2.0 to 0.5.0,** everybody can see there what else the few buyers of a product bought. [Upgrade, or take it off](RUNNING.md#item-pages).

## Open the gateway to browsers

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

Caddy gets the certificate by itself. `curl -s https://shelf.example.com/v1/shelf -d '{}'` then gives the handles of the best sellers.

For a newer Caddy run `docker compose pull caddy && docker compose up -d` now and then. It keeps its certificate, and the gateway goes on.

## Put the shelf into the theme

1. In the admin open Online Store, Themes, and click `...` at your theme and `Duplicate`. At the copy click `...` and `Edit code`, select the folder `sections`, click `New file` and name it `recserve-shelf.liquid`, by that name and no other.
2. Put the whole of [this file](../deploy/recserve-shelf.liquid) into it, in the place of what is there. Near its top write your address for `https://shelf.example.com` and the key between the quotes of `assign key = ''`, and save.
3. At the copy click `Customize` and add the section `recserve shelf` to the home page, and to the pages for products and collections if you like. Put it last on each page, below what a visitor sees first: the shelf comes about a second after the page and pushes down what is below it. Near the top of a page the layout shift (CLS) was 0.31 on a wide screen and 0.60 on a phone, where up to 0.1 is good, and below the first screen it was 0. Save, and load the editor again to see the shelf.
4. Open the copy's preview and log in as a customer. On the machine `curl -s localhost:8080/metrics | grep ^recserve_shelf` then has a number above 0 at `verified`. If it is at `wrong`, the theme has another key than `shelf.key`, and everybody gets the best sellers.
5. Publish the copy.

**When it works,** there is a row of four products with the theme's own cards, prices and language. In a private window these are the best sellers of 14 days. A customer who is logged in gets products that are not in their latest orders. Of these a theme sees 20 to 50, and 50 lines of each. An order counts for its customer once it is paid, and in what everybody sees after the next round. One whose payment is only authorized counts in the round already, and for its customer once you have the money. The page of a product leaves that product out. There a visitor sees first what at least five customers bought with the product, then what sells best under its type or the one of its tags that the fewest products share, and then in the whole shop. So does a customer who bought only what [few others](#what-others-can-learn-of-a-customer) did, without what they have. The page of a collection shows products that have [its handle as a tag](SHOPS.md#the-page-of-a-category).

**Run the [round](SHOPS.md#each-week) every week.** The shelf sends the gateway no orders. The theme names those of the customer who is logged in, and what others buy comes with your next export alone. After one missed round the export gets two weeks old. By then the shops that we counted found 14% to 42% less of what customers bought next than with every order known ([which shops, and by the day](RUNNING.md#if-your-shop-sends-no-purchases)). They lacked the customer's own last orders too, which your theme names, so you may lose a little less.

**If you have put a cache of your own before the shop,** let it pass by customers who are logged in, or they get a visitor's shelf.

## When there is no shelf

The place stays empty, and the rest of the page is as it was. Nobody tells you, so look at the page in a private window after each week's round. In the editor a line there says why:

- `Could not find asset snippets/card-product.liquid`: your theme draws its products another way. The file says beside that line what Horizon needs. For another theme, put the line that draws a product on its collection page between `<li>` and `</li>`, with `item` as the product.
- `does not answer`: the gateway or Caddy is stopped, or has another address. `docker compose logs caddy` says if there is no certificate.
- `The shop has no section recserve-shelf`: the file has another name.
- `2 products to show, and a row has 4`: hidden and sold out products are left out, and so is what the customer who is logged in has in their latest orders. In a small collection too few can be left for them, while a visitor has a row.
- `the bundle does not know the category`: no product had the collection's handle as a tag at the last round.
- `overloaded: retry later`: more than 100 requests came in a second, and if that happens without a flood, write a larger number for `-max-rate=100` in `compose.yaml`.

## What others can learn of a customer

- **Your apps can read more than before.** With Shopify's new customer accounts, the scripts that they put into the shop's pages can now read which products the customer who is logged in bought, and when. If you do not want that, delete the lines from `For best sellers alone, delete from here` to `to here` in the file. Everybody then gets the best sellers.
- **Strangers** get the best sellers, and on the page of a product [what goes with it](RUNNING.md#what-an-item-page-still-tells). If they flood the address, the shelf stays empty and the shop goes on.
- **A customer** sees what others bought with the same products, and no name. The row reads of their purchases only the products that at least seven customers bought. Of the first four products that somebody sees who bought one thing, at most 1.7 in a hundred are there because of one certain customer who had bought it before, if one to five had. With six to ten it is up to 11.7 ([the table, and what can still be learned](RUNNING.md#what-a-list-tells-of-another-customer)).
- **Made-up customers** can open a product to that rule, if six of them order it and something else, and pay. An order that nobody has paid counts for nothing. What you can see of it is several new customers who bought the same two products.
- **Whoever has the key** can ask what goes with any product without buying it. They are everybody who may edit or export the theme's code, and every app that may read themes. To end that, make a new key, write it into the theme and run `docker compose restart gateway`.
- **Whoever gets hold of a signed list** of purchases can read it and ask with it until you change the key. They learn nothing more from that but what goes with these products.
- **Whoever has your address next** is sent what your customers bought. So take the section out of the theme before you give the address up.
