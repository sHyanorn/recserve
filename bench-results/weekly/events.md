# Weekly rounds from events against rounds from exports

Counted on 2026-12-27 for D320 and D323 by [events.py](events.py), whose head says how to run it. The shops are UCI Online Retail II, a wholesaler, and five parts of X5, a supermarket: the customers whose ID's SHA-256 leaves 0 to 4 when divided by 20, with 2.1 million order lines each. All of these orders have been read before, for other questions.

The last export ends five weeks before the shop's last order. Each of the next four weeks ends with a round from an export and with one from events, each after the round of its kind the week before. The events are the order lines since the last export, two seconds after their time. They come as `ingest -purchases` writes them and not through Kafka. That way is held by `scripts/readme-images.sh`.

## The same orders in both

The three files are the same to the byte in each of the 24 rounds. The bundles were built for each round of UCI and for the fourth of X5's, and each pair is the same too.

| shop | round | files the same | bundle from the export | bundle from events |
|---|---:|---|---|---|
| uci | 1 | yes | 68d1b87fefad | 68d1b87fefad |
| uci | 2 | yes | 77ed866777ed | 77ed866777ed |
| uci | 3 | yes | 1367444c90aa | 1367444c90aa |
| uci | 4 | yes | afcc8c3f75c2 | afcc8c3f75c2 |
| X5-0 | 1 | yes | – | – |
| X5-0 | 2 | yes | – | – |
| X5-0 | 3 | yes | – | – |
| X5-0 | 4 | yes | 630dda70d6b0 | 630dda70d6b0 |
| X5-1 | 1 | yes | – | – |
| X5-1 | 2 | yes | – | – |
| X5-1 | 3 | yes | – | – |
| X5-1 | 4 | yes | b1ab9d2c86c4 | b1ab9d2c86c4 |
| X5-2 | 1 | yes | – | – |
| X5-2 | 2 | yes | – | – |
| X5-2 | 3 | yes | – | – |
| X5-2 | 4 | yes | b86b2a8889ba | b86b2a8889ba |
| X5-3 | 1 | yes | – | – |
| X5-3 | 2 | yes | – | – |
| X5-3 | 3 | yes | – | – |
| X5-3 | 4 | yes | c7001115a768 | c7001115a768 |
| X5-4 | 1 | yes | – | – |
| X5-4 | 2 | yes | – | – |
| X5-4 | 3 | yes | – | – |
| X5-4 | 4 | yes | 54c6a94b6a1c | 54c6a94b6a1c |

## 2% of the orders sent back

One order in fifty, drawn at random, is missing in every export after it, as an order that was refunded in full. The events have it, as nothing takes it back. The customers are those who had bought before the round and bought again in the week after it, 1,000 at most. Each is asked for ten items at the time of the round, without `own`. An item is right if the customer bought it in that week.

| shop | round | customers | same items of ten: events against the export | the export against that of a week before | right items of ten: export | events | a week before |
|---|---:|---:|---:|---:|---:|---:|---:|
| uci | 1 | 509 | 8.33 | 6.16 | 0.890 | 0.919 | 0.919 |
| uci | 2 | 501 | 8.69 | 6.95 | 0.806 | 0.802 | 0.842 |
| uci | 3 | 457 | 8.69 | 6.83 | 0.724 | 0.742 | 0.691 |
| uci | 4 | 483 | 8.25 | 6.22 | 0.650 | 0.627 | 0.547 |
| X5-0 | 4 | 1,000 | 8.17 | 4.76 | 0.318 | 0.309 | 0.299 |
| X5-1 | 4 | 1,000 | 8.18 | 5.49 | 0.296 | 0.300 | 0.284 |
| X5-2 | 4 | 1,000 | 8.09 | 4.21 | 0.306 | 0.319 | 0.301 |
| X5-3 | 4 | 1,000 | 8.27 | 5.52 | 0.266 | 0.268 | 0.289 |
| X5-4 | 4 | 1,000 | 8.19 | 5.95 | 0.279 | 0.280 | 0.290 |

- Lists from events and from an export share more items than two exports a week apart. Some of the difference is no loss: any change of the orders moves the item vectors a little.
- The right items go both ways. Over the four rounds of UCI they are 0.770 a customer from exports and 0.775 from events, and over the five parts of X5 0.293 and 0.295.
- After the fourth round an export without the orders sent back was split with `--last` on the round from events. It was taken with 2% and with 10% of all orders sent back, at each shop.

## Longer without an export

UCI, with 2% of the orders sent back: one round from events, and one from an export at the same time, a week before the shop's last order. The last column counts the lines of the week before the round.

| weeks since the last export | same items of ten | right items of ten: export | events | purchases of the last week whose item is new since |
|---:|---:|---:|---:|---:|
| 4 | 8.25 | 0.650 | 0.627 | 2.1% |
| 13 | 8.14 | 0.650 | 0.613 | 10.9% |
| 26 | 8.18 | 0.650 | 0.584 | 21.1% |

A new item has no name and no category until an export brings them.

## Orders that never came as events

UCI again: one round four weeks after the last export, as in the first line above, where a share of the orders since then, drawn at random, never came, as those by telephone.

| orders that never came | same items of ten | right items of ten: export | events |
|---:|---:|---:|---:|
| 10% | 7.94 | 0.650 | 0.621 |
| 25% | 6.98 | 0.650 | 0.629 |
| 50% | 5.90 | 0.650 | 0.636 |
| 75% | 5.12 | 0.650 | 0.689 |

- With half of the orders missing 5.9 of the ten items are those of the export. The bundle of an export a week before has 6.2 of them (round 4 above), so such a round is no nearer to the export than the bundle that it takes the place of.
- The right items do not show it. A customer is still offered what they bought in an order that never came, and that counts as right if they buy it again.

## Four and five in ten missing

The same round with 40% and with half of the orders missing, two draws each, beside the bundle of the export a week before (`events.py half`).

| shop | orders that never came | draw | same items of ten as the export | right items of ten |
|---|---:|---:|---:|---:|
| uci | none, the export |  | 10.00 | 0.650 |
| uci | none, the export of a week before |  | 6.22 | 0.547 |
| uci | 40% | 2 | 6.38 | 0.646 |
| uci | 40% | 3 | 6.19 | 0.617 |
| uci | 50% | 2 | 5.90 | 0.636 |
| uci | 50% | 3 | 6.14 | 0.638 |
| X5-0 | none, the export |  | 10.00 | 0.318 |
| X5-0 | none, the export of a week before |  | 4.76 | 0.299 |
| X5-0 | 40% | 2 | 7.20 | 0.326 |
| X5-0 | 40% | 3 | 7.42 | 0.338 |
| X5-0 | 50% | 2 | 7.04 | 0.345 |
| X5-0 | 50% | 3 | 7.25 | 0.356 |
| X5-1 | none, the export |  | 10.00 | 0.296 |
| X5-1 | none, the export of a week before |  | 5.49 | 0.284 |
| X5-1 | 40% | 2 | 7.29 | 0.318 |
| X5-1 | 40% | 3 | 7.14 | 0.331 |
| X5-1 | 50% | 2 | 7.11 | 0.346 |
| X5-1 | 50% | 3 | 7.10 | 0.352 |

With half of the orders missing such a round is as near to the export as the bundle of the week before at UCI, and nearer at X5.

## Time and memory

On a 4-vCPU cloud VM with 16 GB, made-up purchases of 1,000,000 customers with IDs of 64 digits. Kafka is read as `weekly.sh` does it, by `docker compose run` into a file, and the memory is that of `ingest -purchases` run by itself on the same topic. The split of 10,000,000 purchases was run alone, on last files with 10,000,000 lines.

| step | purchases | time | memory |
|---|---:|---:|---:|
| reading Kafka | 1,000,000 | 2.9 s | 75 MB |
| reading Kafka | 10,000,000 | 33 s | 278 MB |
| split, on 3,000,000 lines | 1,000,000 | 94 s | 2.4 GiB |
| split, on 10,000,000 lines | 10,000,000 | 459 s | 8.5 GiB |

The build and the gateway were not run on these 20,000,000 lines.
