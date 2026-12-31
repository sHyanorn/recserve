# Trials of recserve 0.7.0

Programs that try the whole of recserve on made-up shops, outside its repository's own tests. Nothing here is part of a release. Take them with `git archive origin/pm-rs-trials | tar -x -C DIR` into a directory outside the checkout.

| folder | what it does | how |
|---|---|---|
| `whole-shop` | a shop of 200, 5,000 or 50,000 customers follows the pages: rounds with and without an export, upgrades, the way back | GUIDE.md |
| `shopify` | a made-up Shopify shop with the shelf, behind the gateway and Caddy | setup.sh, HOWTO.md |
| `shelf` | a walk through that shop in three themes, each customer's list checked | GUIDE.md |
| `long` | hours of requests, orders, rounds and kills, with a book kept beside | USAGE.md |
- `weekly`: two mistakes of the weekly round at a32d0b96, each repeated by one script in under a minute, with the project's own sample shop: `IMAGE_PREFIX=recserve/ TAG=dev ./new-list.sh CHECKOUT` (a new list for sale that leaves the bundle as it is) and `./sent-back.sh CHECKOUT` (orders whose money went back before the export). A line `WRONG` and status 1 mean the mistake is there. With `COPIED=1` the export's file is copied after it was made, and the control order may be missing if the round says so. They take the compose project `recserve` down when they end, and stop if one is there before
