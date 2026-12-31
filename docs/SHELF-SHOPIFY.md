# The shelf on a Shopify page

One file in your theme shows a row of recommended products. It needs [a gateway that answers](SHOPS.md). **We have not tried it in a real shop,** only in a made-up one with Shopify's own Liquid and the cards of its themes Dawn and Horizon.

**A customer can learn from the shelf what another one bought.** Whoever orders and pays for a product that only one or two others bought is then shown mostly what those others bought ([more](#what-others-can-learn-of-a-customer)). If you sell what people keep to themselves, [leave those products out](SHOPS.md#products-that-people-keep-to-themselves) of the list for sale before you show a shelf, and each week.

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

## Put the shelf into the theme

1. In the admin open Online Store, Themes, and click `...` at your theme and `Duplicate`. At the copy click `...` and `Edit code`, select the folder `sections`, click `New file` and name it `recserve-shelf.liquid`, by that name and no other.
2. Put the whole of [this file](../deploy/recserve-shelf.liquid) into it, in the place of what is there. Near its top write your address for `https://shelf.example.com` and the key between the quotes of `assign key = ''`, and save.
3. At the copy click `Customize` and add the section `recserve shelf` to the home page, and to the pages for products and collections if you like. Put it last on each page, below what a visitor sees first: the shelf comes about a second after the page and pushes down what is below it. Near the top of a page the layout shift (CLS) was 0.31 on a wide screen and 0.60 on a phone, where up to 0.1 is good, and below the first screen it was 0. Save, and load the editor again to see the shelf.
4. Open the copy's preview and log in as a customer. On the machine `curl -s localhost:8080/metrics | grep ^recserve_shelf` then has a number above 0 at `verified`. If it is at `wrong`, the theme has another key than `shelf.key`, and everybody gets the best sellers.
5. Publish the copy.

**When it works,** there is a row of four products with the theme's own cards, prices and language. In a private window these are the best sellers of 14 days. A customer who is logged in gets products that are not in their latest orders. Of these a theme sees 20 to 50, and 50 lines of each. An order counts for its customer once it is paid, and for the best sellers after the week's round. The page of a product leaves that product out. There a visitor sees first what at least five customers bought with the product, then what sells best under its type or the one of its tags that the fewest products have, and then in the whole shop. The page of a collection shows products that have [its handle as a tag](SHOPS.md#the-page-of-a-category).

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
- **Whoever has the key** can ask what goes with any product, and with one that a single customer bought goes what that customer bought. They are everybody who may edit or export the theme's code, and every app that may read themes. To end that, make a new key, write it into the theme and run `docker compose restart gateway`.
- **Whoever bought and paid for** such a product, and nothing else, is shown mostly what its other customer bought: in a made-up shop that was so of 200 of the 240 products in 60 such rows. If they have bought other things too it is less, but not nothing. It is so also if they send the product back later.
- **Whoever gets hold of a signed list** of purchases can read it and ask with it until you change the key. They learn nothing more from that but what goes with these products.
- **Whoever has your address next** is sent what your customers bought. So take the section out of the theme before you give the address up.
