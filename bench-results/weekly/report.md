# What the last lines of a weekly round say, and how often without cause

Counted on 2026-12-26 for D300 and D301. The shops are UCI Online Retail II, a wholesaler, and the electronics and the cosmetics shop of [shops.py](../../tools/bundle/shops.py), whose downloads have the checksums that stand there. A smaller shop is one of these with customers drawn, each with all of their orders, until it has so many orders a week on the mean.

[count.py](count.py) counts the three tables. Its head says how to run it. It downloads the orders and checks them against the SHA-256 in the `SHOPS` of shops.py.

## Days without an order

The rule of D300 as `split.py` has it, on an export at the end of each week that has 8 weeks and the last export before it. "Without cause" are the weeks in which it names a gap though the whole shop had orders on each of its days. "Closed" are the weeks in which it names days on which the whole shop had none. For the last three columns one, two and three days that follow one another were taken out of the week, at each place between its first day and its last where both ends had orders.

| shop | orders a week | draws | weeks | without cause | closed | one day found | two days | three days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| electronics | 100 | 20 | 740 | 1 (0.1%) | 0 | 59% | 73% | 85% |
| cosmetics | 100 | 20 | 260 | 1 (0.4%) | 0 | 98% | 100% | 100% |
| UCI | 100 | 20 | 1,940 | 0 | 180 | 92% | 100% | 100% |
| UCI, whole | 349 | 1 | 97 | 0 | 9 | 100% | 100% | 100% |
| electronics | 1,000 | 3 | 111 | 0 | 0 | 100% | 100% | 100% |
| cosmetics | 1,000 | 5 | 65 | 0 | 0 | 100% | 100% | 100% |
| cosmetics, whole | 7,340 | 1 | 13 | 0 | 0 | 100% | 100% | 100% |
| electronics, whole | 8,689 | 1 | 37 | 0 | 0 | 100% | 100% | 100% |
| made up, 5 orders a day at any minute | 35 | 100 | 4,300 | 0 | – | – | – | – |

- The electronics shop sold less in its first months, so a shop of 100 orders a week drawn from it has weeks with far fewer, where a day usually has under 10 orders and the rule keeps silent.
- UCI's 9 weeks are all holidays of England, on which the whole shop has no order, and it is closed on Saturdays, of which the rule says nothing: Good Friday to Easter Monday 2010 (2, 4 and 5 April) and 2011 (22, 24 and 25 April), the bank holidays of 3 May, 31 May and 30 August 2010 and of 30 May and 29 August 2011, 24 December 2010 to 3 January 2011, and in one week 29 April 2011, a royal wedding, and 2 May, a bank holiday.

## How much the share moves from week to week

An export at the end of each week, split and built as README.md does, without a list for sale, and the share that its build says (`held_out` in the manifest). Nothing is wrong in any of them. A fall is that of one week's share against the share of the week before, as the last lines show the two. Weeks without a new order are left out.

| shop | orders a week | customers counted on | pairs of weeks | share | largest fall | falls of over a fifth | of over a third |
|---|---:|---:|---:|---:|---:|---:|---:|
| UCI, whole | 349 | 886 to 1,404 | 52 | 4.0% to 6.3% | 8% | 0 | 0 |
| cosmetics, whole | 7,340 | 1,476 to 3,777 | 12 | 5.3% to 6.9% | 12% | 0 | 0 |
| electronics, whole | 8,689 | 828 to 2,667 | 24 | 10.8% to 25.4% | 30% | 2 | 0 |
| UCI, first draw | 100 | 282 to 435 | 52 | 3.1% to 5.8% | 14% | 0 | 0 |
| UCI, second draw | 100 | 274 to 439 | 52 | 3.4% to 5.3% | 14% | 0 | 0 |
| cosmetics, first draw | 1,000 | 189 to 467 | 12 | 4.7% to 6.5% | 22% | 1 | 0 |
| cosmetics, second draw | 1,000 | 198 to 476 | 12 | 3.6% to 6.6% | 35% | 2 | 1 |
| electronics, first draw | 1,000 | 70 to 253 | 24 | 7.3% to 25.4% | 60% | 7 | 2 |
| electronics, second draw | 1,000 | 69 to 253 | 24 | 3.5% to 26.6% | 70% | 9 | 2 |
| electronics, first draw | 100 | 4 to 24 | 18 | 0% to 50% | 100% | 11 | 9 |
| electronics, second draw | 100 | 5 to 18 | 18 | 0% to 25% | 100% | 8 | 5 |

A pair whose first week has a share of 0 has no fall and is left out. One export of the last shop was refused, since it had too few orders yet.

The line to look from, a fall of a third with 800 customers or more, was read off this table and not set before it. It was drawn when the cosmetics shop and the shops of 100 orders were still to be counted, and they left it where it was. An export whose newest week had its customers sorted by themselves gave 4.2% on 1,360 customers, where the right one gave 4.8% on 1,331 and the week before 4.9% on 1,327: a fall of 14%, larger than any of UCI's own and far under that line.

## The round after an export with its customers sorted

`count.py sorted`, on 2026-12-26: ten made-up shops of each size, whose customers order once in 12 days on the mean. In the export of one week the customers of its newest 7 days are sorted by themselves, and the export a week later is right. `--last` then compares the right one with the wrong one.

| orders a day | shops | the next round stops at |
|---:|---:|---:|
| 2 | 10 | 0 |
| 3 | 10 | 0 |
| 4 | 10 | 0 |
| 5 | 10 | 0 |
| 7 | 10 | 0 |
| 8 | 10 | 3 |
| 9 | 10 | 7 |
| 10 | 10 | 9 |
| 15 | 10 | 10 |
| 30 | 10 | 10 |

- Where it stops, it does so by the rule that a day has lost half of its customers (D174). About 98% of the rows are here again, so the other rule, 90% of them, does not see it.
- `weekly.sh` on the images, for one shop of 15 orders a day: the round of the right export ends with status 1, and the gateway goes on serving the bundle of the wrong one. The last lines say that half of the customers or more are gone from 7 days, with their dates, and to add `--last ''` if orders were left out or changed on purpose. They do not say that the export before may be the wrong one. With `--last ''` the right export goes through with status 0.
- Under 8 orders a day the right export goes through, and the output says only how many rows of the last export are gone.
