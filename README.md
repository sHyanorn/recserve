# Trials of recserve 0.7.0

Programs that try the whole of recserve on made-up shops, outside its repository's own tests. Nothing here is part of a release. Take them with `git archive origin/pm-rs-trials | tar -x -C DIR` into a directory outside the checkout.

| folder | what it does | how |
|---|---|---|
| `whole-shop` | a shop of 200, 5,000 or 50,000 customers follows the pages: rounds with and without an export, upgrades, the way back | GUIDE.md |
| `shopify` | a made-up Shopify shop with the shelf, behind the gateway and Caddy | setup.sh, HOWTO.md |
| `shelf` | a walk through that shop in three themes, each customer's list checked | GUIDE.md |
| `long` | hours of requests, orders, rounds and kills, with a book kept beside | USAGE.md |
