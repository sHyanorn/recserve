# A second count of what a list tells of another customer

A second count, with programs of its own: they were written apart from the project's and import nothing of it but the download of the public orders and, for an export with vectors, the builder. They build real bundles, start the real gateways of 0.6.0 (090592d) and of the version after it, and ask `/v1/recommend`. The rule that is counted here is [D420](../../../docs/DECISIONS.md), and the page is [What a list tells of another customer](../../../docs/RUNNING.md#what-a-list-tells-of-another-customer).

[`measured.md`](../measured.md) has the registered count. It leaves out the newest orders of the three public shops, those from the validation cut on, and replays the rule in Python. Here every order is in, as a gateway has them.

## Somebody new orders one product

Of the first four products that they are shown, so many in a hundred more are other products of one certain buyer than with another customer in that buyer's place. Up to 300 products of each group, `newcomer.py SHOP new|old 1 300 4`, then `newcomer_tables.py versions`:

| Shop | Customers who had bought the product before | 0.6.0 | 0.6.1 |
|---|---|---:|---:|
| Online Retail II | 6 to 10 | 11.7 | 0.9 |
| | 11 to 20 | 8.1 | 1.3 |
| Cosmetics | 6 to 10 | 14.4 | 11.7 |
| | 11 to 20 | 13.6 | 13.6 |
| Electronics | 3 to 5 | 25.6 | 0.0 |
| | 6 to 10 | 10.8 | 3.8 |
| | 11 to 20 | 5.0 | 4.3 |

With 1 to 5 buyers it is 0.0 with 0.6.1 at each of the three shops. Of the products with 6 buyers or more that 0.6.1 reads in both worlds, the two versions tell as much at the cosmetics and the electronics shop.

The product that tells the most is at the cosmetics shop (`newcomer_tables.py read 'newcomer/cosmetics.new.*'`). It had eight buyers, and all of the first four and nine of the first ten were other products of one of them. With another customer in that place it was none and one.

## Six or seven addresses open a product

So many made-up customers each order a product that has one real buyer, and one same popular product. After the next build somebody new orders the product. Of the first four that they are shown are the real buyer's:

| Shop | Made-up customers | The buyer's | With another customer in the buyer's place | Program |
|---|---:|---:|---:|---|
| Cosmetics | 6 | 65% | 4% | `addresses.py cosmetics new 1 150 3` |
| Electronics | 6 | 54% | 1% | `addresses.py electronics new 1 150 3` |
| Made up, two shops | 6 | 76% | | `shopify_orders.py 1` and `2` |
| Online Retail II, where most of these purchases are over a year old | 7 | 61% | 29% | `addresses.py uci new 1 150 4 older` |

The table of `addresses.py` comes from `newcomer_tables.py shares 'addresses*/*'`, in the lines `1+6` and `1+7`.

`shopify_orders.py` goes the whole way of a Shopify shop, from `orders_export.csv` on. It is 76% too if the product is sent back and the popular one kept. If everything is sent back, or cancelled before it was paid, the product is closed after the next round. Orders that nobody had paid gave 76% as well until `shopify.py` left them out (D452).

## The best sellers of a small shop

Shops of 700 orders, twelve cut from each public one by whole customers. Of the products on the shelves of the categories that have four to show, so many were ever bought by one customer alone (`small_shops.py SHOP 700 12`):

| Shop | One customer ever |
|---|---:|
| Cosmetics | 43% |
| Electronics | 74% |

## What the first version of the rule let through

Two figures of [D422](../../../docs/DECISIONS.md) are of the rule as it was at 1a6583e, before both ways were closed. With `NEW=first` the programs count that version. Without it none of the products is read any more.

| What | Figure | Program |
|---|---|---|
| `--vectors-from`: a product that one customer had in the export and six new ones bought since. Three made-up shops, 180 products | 91% to 99% of the first four were that customer's, and 7% to 8% another's | `exported_vectors.py 1`, `2`, `3` |
| A bundle of 0.6.0 under the new gateway: a product that one customer had at the build and seven have since. Three made-up shops | 98% to 99% of the first four were that customer's | `old_bundle.py 1`, `2`, `3` |
| Customers of a week who bought such a product, three weeks of each public shop | 4% to 16%, and 40% in the worst week of the cosmetics shop | `old_bundle_week.py SHOP` |

## The best sellers of a category

Of the first ten products of a category that a visitor is shown, so many are there because of one buyer ([D440](../../../docs/DECISIONS.md)). A small shop is whole customers, drawn until they have about 2,000 orders, ten shops of each kind. Each purchase is asked once: the first ten of the product's category without the product itself, as on its page. Counted are the products there that this customer bought and that are gone without the customer's orders. A cell has the mean and the most.

The orders of the cosmetics shop up to 56 days before the last one, which is the period of [`fills.md`](../../visits/fills.md), and a twentieth of the customers taken out at a time, as there. `category.py cosmetics:56 SEED`, seeds 1 to 10, then `category.py table cosmetics:56`, the lines `the shop fills | fold`:

| The list | The product has one buyer | Every purchase | Bought in the last 14 days |
|---|---:|---:|---:|
| 0.6.0: one customer in 14 days is enough, then the best sellers of 30 days | 0.40, 10 | 0.24 | 0.90, 10 |
| the same without the 30 days | 0.40 | 0.24 | 0.90 |
| five customers in the 14 days, then the 30 days | 0.47 | 0.30 | 0.40 |
| 0.6.1: five customers in the 14 days, without the 30 days | 0.46, 10 | 0.30 | 0.25, 10 |

The second and the third list were in no version. They show that the five customers raise the first two columns, and that leaving out the 30 days lowers the last one.

Two other kinds of shop, with this one customer taken out alone (`category.py cosmetics SEED` and `category.py tastes SEED`, the lines `the shop fills | one`):

| Shop | | 0.6.0 | 0.6.1 |
|---|---|---:|---:|
| Cosmetics, up to the last day | bought in the last 14 days | 1.24, 10 | 0.35, 8 |
| | the product has one buyer | 0.49, 10 | 0.50, 10 |
| Made up, customers with tastes | bought in the last 14 days | 1.10, 6 | 0.51, 4 |
| | the product has one buyer | 0.57, 5 | 0.57, 4 |

The lists are counted from the orders alone. With `check` behind the seed they are held against builds and gateways, in the whole shop and without each of four customers: 10,908 lists of each version, and none was different.

## Run it

`WORK` is a directory outside the repository, for the downloads (550 MB, which can go once they are cleaned), the builds and the answers. From the repository's root:

```bash
export WORK=$HOME/second-count && mkdir -p "$WORK/bin"
git worktree add --detach "$WORK/old" 090592d      # 0.6.0
git worktree add --detach "$WORK/first" 1a6583e    # the first version of the rule
go build -o "$WORK/bin/gateway-new" ./cmd/gateway
(cd "$WORK/old" && go build -o "$WORK/bin/gateway-old" ./cmd/gateway)
(cd "$WORK/first" && go build -o "$WORK/bin/gateway-first" ./cmd/gateway)
count() { uv run --project tools/bundle --frozen --with openpyxl==3.1.5 python "bench-results/recommend-people/reader/$1" "${@:2}"; }

count fetch.py uci && count fetch.py cosmetics categories && count fetch.py electronics categories
count newcomer.py uci new 1 300 4 && count newcomer.py uci old 1 300 4 && count newcomer_tables.py versions
NEW=first count old_bundle.py 1
```

The last number of `newcomer.py` and `addresses.py` is how many builds and gateways run at a time. The gateways run without time budgets, so that a busy machine changes no list. `common.py` holds what the programs share, and `export.py` makes the export for `exported_vectors.py`.

With public orders the figures come out the same each time. The orders of a made-up shop run back from the hour of the run, which moves its figures by a few points.

## Not counted

- An export of a real sequence model. The vectors of `export.py` are ALS's
- The best sellers of a category at the electronics shop, and at the other three sets of `fills.md`
- Lists under load, with the time budgets on
