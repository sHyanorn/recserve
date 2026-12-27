# Weekly rounds from events against rounds from exports

Counted on 2026-12-27 for D320 and D323 by [events.py](events.py), whose head says how to run it. The shop is UCI Online Retail II, a wholesaler. Its orders have been read before, for other questions.

The last export ends five weeks before the shop's last order. Each of the next four weeks ends with a round from an export and with one from events, each after the round of its kind the week before. The events are the order lines since the last export, two seconds after their time. They come as `ingest -purchases` writes them and not through Kafka. That way is held by `scripts/readme-images.sh`.

## The same orders in both

The three files are the same to the byte in every round, and so is the bundle.

| shop | round | files the same | bundle from the export | bundle from events |
|---|---:|---|---|---|
| uci | 1 | yes | 68d1b87fefad | 68d1b87fefad |
| uci | 2 | yes | 77ed866777ed | 77ed866777ed |
| uci | 3 | yes | 1367444c90aa | 1367444c90aa |
| uci | 4 | yes | afcc8c3f75c2 | afcc8c3f75c2 |

## 2% of the orders sent back

One order in fifty, drawn at random, is missing in every export after it, as an order that was refunded in full. The events have it, as nothing takes it back. The customers are those who had bought before the round and bought again in the week after it, 1,000 at most. Each is asked for ten items at the time of the round, without `own`. An item is right if the customer bought it in that week.

| shop | round | customers | same items of ten: events against the export | the export against that of a week before | right items of ten: export | events | a week before |
|---|---:|---:|---:|---:|---:|---:|---:|
| uci | 1 | 509 | 8.33 | 6.16 | 0.890 | 0.919 | 0.919 |
| uci | 2 | 501 | 8.69 | 6.95 | 0.806 | 0.802 | 0.842 |
| uci | 3 | 457 | 8.69 | 6.83 | 0.724 | 0.742 | 0.691 |
| uci | 4 | 483 | 8.25 | 6.22 | 0.650 | 0.627 | 0.547 |

- Lists from events and from an export share more items than two exports a week apart. Some of the difference is no loss: any change of the orders moves the item vectors a little.
- After the fourth round an export without the orders sent back was split with `--last` on the round from events. It was taken with 2% and with 10% of all orders sent back.

## Longer without an export

The same shop, with 2% of the orders sent back: one round from events, and one from an export at the same time, a week before the shop's last order. The last column counts the lines of the week before the round.

| weeks since the last export | same items of ten | right items of ten: export | events | purchases of the last week whose item is new since |
|---:|---:|---:|---:|---:|
| 4 | 8.25 | 0.650 | 0.627 | 2.1% |
| 13 | 8.14 | 0.650 | 0.613 | 10.9% |
| 26 | 8.18 | 0.650 | 0.584 | 21.1% |

A new item has no name and no category until an export brings them.

## Orders that never came as events

One round four weeks after the last export, as in the first line above, where a share of the orders since then, drawn at random, never came, as those by telephone.

| orders that never came | same items of ten | right items of ten: export | events |
|---:|---:|---:|---:|
| 10% | 7.94 | 0.650 | 0.621 |
| 25% | 6.98 | 0.650 | 0.629 |
| 50% | 5.90 | 0.650 | 0.636 |
| 75% | 5.12 | 0.650 | 0.689 |

- With half of the orders missing 5.9 of the ten items are those of the export. The bundle of an export a week before has 6.2 of them (round 4 above), so such a round is no nearer to the export than the bundle that it takes the place of.
- The right items do not show it. A customer is still offered what they bought in an order that never came, and that counts as right if they buy it again.
