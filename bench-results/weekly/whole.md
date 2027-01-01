# The whole way of 0.7.0, on made-up shops

Run on 2026-12-30 and 2026-12-31 for D357 to D359, with images built from the branch of 0.7.0, on one machine with 4 vCPUs and 16 GB: [seven weeks in three shops](#seven-weeks-in-three-shops), and [ten hours with kills](#ten-hours-of-requests-purchases-rounds-and-kills). The [shop with few buyers of each product](#a-shop-with-few-buyers-of-each-product) came after them, with images of 82375d6. No real order is in it. The programs that made the shops and walked them are not in the repository.

## Seven weeks in three shops

Three made-up WooCommerce shops in the zone `Europe/Berlin` went by docs/SHOPS.md and docs/RUNNING.md, with the commands that stand there. The first bundle is of 2026-10-12. From then on each order went to the gateway in the hour in which it was paid, as the plugin sends it. The rounds of the first and the sixth week had new exports, those of the other weeks none. The gateway, ingest and the bundle tools ran on a clock of the trial's own.

| shop | customers | orders | order lines | items |
|---|---:|---:|---:|---:|
| small | 165 | 480 | 1,019 | 689 |
| middle | 5,029 | 23,062 | 47,850 | 895 |
| large | 166,917 | 385,430 | 811,377 | 8,954 |

The orders span two years. 1.5% of them never got paid, about 5% were paid 3 hours to 4 days late, and 2% were sent back within 12 days.

After each round a second bundle was built from a full export of the same purchases: those of the last export and those sent since, with the same list for sale. A second gateway served it with these orders alone. Both were asked for 201 lists of ten without `own`, one of them a stranger's. In a week without an export a third bundle came from a new export of that day, which lacks what was sent back and has what is on hold, with a new list for sale.

| shop | week | purchases since the export | customers who teach the ranker | bought an item again | bundle of the round | of the same purchases | lists the same | items the same | with a new export, items the same |
|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| small | 1, export | | 8 | 1 | 4f0716d65c49 | the same | 201 | 100.0% | |
| small | 2 | 18 | 9 | 2 | 97eaf5ef9177 | the same | 201 | 100.0% | |
| small | 3 | 53 | 5 | 3 | 2ba4f7d990f5 | the same | 201 | 100.0% | 100.0% |
| small | 4 | 56 | 8 | 3 | d6ab3014211f | the same | 201 | 100.0% | 100.0% |
| small | 5 | 74 | 11 | 4 | 6fa596995df6 | the same | 201 | 100.0% | 100.0% |
| small | 6, export | | 14 | 3 | 9d3f99103f0c | the same | 201 | 100.0% | |
| small | 7 | 23 | 6 | 3 | 35b871975e4b | the same | 200 | 99.6% | 90.2% |
| middle | 1, export | | 876 | 521 | d75050a79b04 | the same | 201 | 100.0% | |
| middle | 2 | 855 | 891 | 535 | ec783bec5de7 | the same | 201 | 100.0% | 86.3% |
| middle | 3 | 1,713 | 880 | 547 | 15f4c0dd765c | the same | 201 | 100.0% | 87.5% |
| middle | 4 | 2,588 | 882 | 534 | a0b093fd08f0 | the same | 200 | 99.6% | 83.9% |
| middle | 5 | 3,468 | 890 | 549 | b857e52762f9 | the same | 200 | 100.0% | 88.6% |
| middle | 6, export | | 925 | 563 | 71b57c9eb543 | the same | 125 | 98.9% | |
| middle | 7 | 805 | 916 | 570 | 980b5a5e6d72 | the same | 155 | 98.7% | 84.8% |
| large | 1, export | | 5,000 | 3,485 | d2dce67ff6a5 | the same | 190 | 99.9% | |
| large | 2 | 13,410 | 5,000 | 3,453 | 9cb458aba0fd | 47659e03638f | 79 | 98.3% | 82.8% |
| large | 3 | 27,714 | 5,000 | 3,385 | 73ceef2ee1f4 | 28bc0fc101f2 | 121 | 99.2% | 86.7% |
| large | 4 | 42,188 | 5,000 | 3,512 | defb89d5dd5a | 6b2cf2807581 | 36 | 96.8% | 88.3% |
| large | 5 | 56,650 | 5,000 | 3,552 | e3fb5903933b | bf80481a7c29 | 37 | 97.3% | 88.6% |
| large | 6, export | | 5,000 | 3,495 | bc00572eb7ce | the same | 162 | 99.4% | |
| large | 7 | 14,633 | 5,000 | 3,483 | 9df9de28ab85 | the same | 176 | 99.1% | 88.0% |

The small shop has no third bundle in the second week. Without the orders sent back it had 19 customers who came back in the newest tenth of its rows, and the split asks for 20 (D228).

Before D357 the small shop's weeks without an export gave other bundles, by `categories.json` alone. In the second week 7 of the 18 purchases were of items that had not sold by the export, and in the fifth 29 of the 74, and the last list had the names and categories of nearly all of them.

### Why some differ

- **Other bundles, in the large shop's weeks 2 to 5:** the hour that came twice on 2026-10-25. The export of these weeks has no zone in its times, so it gives the 21 order lines of the second hour as of the first. The purchases that were sent have the right time. With an offset in the times of these lines the full export gave the bundle of the round in each of the four weeks, 9cb458aba0fd, 73ceef2ee1f4, defb89d5dd5a and e3fb5903933b. The other two shops sold nothing in that hour
- **Other lists by the same bundle:** the gateway keeps the orders that were sent back in the histories, and the second gateway never had them. In the middle shop's seventh week these are 104 order lines. With them in the second gateway as well 198 of the 201 lists were the same, and without them 155. In the three others two neighbours in the list stand in turned order or the last item differs, with scores less than 0.01 apart, and the customer's own items are the same
- **A list or two in a hundred** lacked a part because a stage ran out of time on the busy machine, and says so in `degraded`
- **A new export** differs by the orders sent back and those on hold, as at the shops of [events.md](events.md#2-of-the-orders-sent-back)

### A shop that crosses the border

The small shop passed 10 customers who teach the ranker twice, up in the fifth week and down in the seventh (D349). Of the ten items of each customer's list, asked with the bundle of one week and with that of the next on the same orders, so many stayed:

| weeks | customers who teach | 0.7.0 | 0.6.0 |
|---|---|---:|---:|
| 1 to 2 | 8 to 9 | 8.0 | 1.8 |
| 2 to 3 | 9 to 5 | 7.2 | 1.0 |
| 3 to 4 | 5 to 8 | 8.8 | 3.3 |
| 4 to 5 | 8 to 11 | 2.3 | 2.1 |
| 5 to 6 | 11 to 14 | 0.9 | 0.9 |
| 6 to 7 | 14 to 6 | 0.6 | 0.7 |

At the middle shop 8.3 to 8.6 stayed each week. In the small shop all items sell about equally often, so little holds a list in place there, and a real shop's may move less.

## Ten hours of requests, purchases, rounds and kills

On 2026-12-31, from 00:15 to 10:14 UTC. A fourth made-up shop, with 12,000 customers, 1,500 items and 217,732 order lines at its start, ran by `deploy/compose.yaml` with Kafka and Valkey. The images were built from d2cbc32a, with Go 1.27.5; what came after it, up to 20076301, changes messages and the plugin alone. A client asked for 20 lists a second. Another sent an order about every 1.6 seconds, a third of them again until they were taken, the others once with a second's patience, as the plugin does. Every ten minutes `weekly.sh` ran a round, each eighth with a new export and the others without. Every 7 to 25 minutes one of the three processes was killed with SIGKILL, 31 times: the gateway 15 times, Kafka 10 and Valkey 6.

**No purchase was lost, and none counted twice.**

- 22,722 orders with 44,738 lines were sent. The gateway took 44,496 lines, and all of them are in Kafka. Seven of these are there twice, from a sender that got no answer and tried again; the files and the histories have them once
- After each round that ended well, 57 of 60, the files of the round were compared with the shop's own book, line by line, and the gateway's count for the newest 300 purchases with the count in the book. In one round the book had a purchase that the files lacked: it was made in the second in which the export ended, after the export was written. The next round without an export had it, once
- 226 lines of 112 orders never came as events, 0.5% of the orders, since the gateway was starting or Kafka was gone when they were sent. The next export brought them

### What the requests got

| of 701,147 requests | number | when |
|---|---:|---|
| whole | 698,394 | |
| whole, to a customer without a purchase | 297 | |
| no answer | 2,255 | 1,696 as a round started the gateway again, about 28 a round or 1.4 seconds; the others after a kill of the gateway or of Kafka |
| without the history | 199 | 147 after a kill of Valkey |
| without the ranker | 2 | during a round |

In the median half minute 99% of the answers took less than 7 ms, and in nine of ten less than 11 ms, on the machine that also built the bundles.

### Three rounds that stopped

In rounds 2, 8 and 52 the gateway was killed while `weekly.sh` talked to it. Each round stopped with status 56 and said `the gateway does not say which bundle it serves` and which one `.env` names. Docker started the gateway again on the old bundle, and the next round, ten minutes later, went through. From the kill to the end of that round:

| round | from | until | whole | no answer | without the history | order lines taken |
|---:|---|---|---:|---:|---:|---:|
| 2 | 00:25:40 | 00:35:57 | 12,175 | 29 | 1 | 774 of 774 |
| 8 | 01:26:05 | 01:35:57 | 11,419 | 41 | 0 | 766 of 770 |
| 52 | 08:45:50 | 08:56:19 | 11,928 | 53 | 0 | 762 of 762 |

The four lines that were not taken are of orders sent as the gateway was gone. All that were taken are in Kafka once.

### What grows, and where it ends

| | at the start | most | why it grew, and what ends it |
|---|---:|---:|---|
| gateway, memory | 223 MB | 294 MB | a round starts it again, so see below |
| ingest, memory | 21 MB | 23 MB | it ran for the ten hours without a restart |
| Kafka, memory | 397 MB | 957 MB | its heap may take 1 GB and is filled before it is swept. It came to 955 to 957 MB three times and stayed there, once for an hour; the kills brought it back |
| Valkey, memory | 22 MB | 33 MB | 87 bytes for each event, and the cache |
| open files | 30, 16, 245, 3 | 32, 16, 248, 3 | gateway, ingest, Kafka, Valkey |
| Kafka, disk | 1 MB | 14 MB | the events end with `KAFKA_RETENTION_HOURS`. Two logs of Kafka's own grow by 9 and 12 MB a day; by its settings either starts a new file after 7 days and clears the old ones, which this run was too short to see |
| Valkey, disk | 14 MB | 74 MB | it writes its file anew at 64 MB |
| the shop's directory | 14 MB | 38 MB | old weeks deleted as docs/RUNNING.md says |
| Docker's logs | 1 MB | 7 MB | 0.6 MB for each start of Kafka, and half a kilobyte an hour without one |

**One gateway without a restart** ran from 10:15 to 12:05 UTC on the same data, with 187 requests a second and an order every 0.16 seconds, ten times as many as before. It took 81,608 order lines, and its memory rose from 263 to 315 MB at an even pace. Started again with the same data it had 307 MB after half a minute and 315 after ten minutes. So the memory is that of the purchases, about 600 bytes for each line, and nothing else is left behind. The gateway drops what is older than two spans of `-history-retention` (D081), so its memory ends with the purchases of two years. All lines are in Kafka, and of 1,235,756 requests every one had an answer, 226 of them without a part, which `degraded` names.

## A shop with few buyers of each product

A made-up WooCommerce shop of 1,100 customers and 800 products in 20 categories. Most of what a customer buys comes from three of the categories. In two years it has 2,238 paid orders with 3,969 lines. 642 products were bought: half of these by three customers or fewer, and 133 by seven or more.

It ran by README.md's `docker run`, moved from 0.6.0 to 0.7.0 by docs/RUNNING.md, did one more round and went back. After each step every customer was asked for by the two requests of a small shop, `"own":5` and one without `own`. So many had bought something in the last year, and for so many of them the list without `own` was the best sellers alone, since a list reads only products that seven customers bought (D420):

| gateway | bought in the last year | best sellers alone |
|---|---:|---:|
| 0.6.0, before the move | 781 | 0 |
| 0.7.0, after the next round | 784 | 176 |
| 0.6.0 again, on the bundle of 0.7.0 | 784 | 0 |

With `"own":5` these 176 still got what they had bought. In a shop of 200 customers and 120 products, which went the same way, it was none of 199.

The same shop ran with `deploy/compose.yaml` too, through two rounds with an export and two without. After each round the gateway read the purchases of those customers, and of no others, for whom a count of our own finds a product with seven buyers. 784 to 794 customers were asked, and for 53 or 54 of them the product with the most buyers had six or seven. Up to 10 answers a round lacked a part, since the machine was busy, and are not counted.
