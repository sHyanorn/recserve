# The whole way of 0.7.0, on made-up shops

Run on 2026-12-30 and 2026-12-31 for D357 to D359, with images built from the branch of 0.7.0, on one machine with 4 vCPUs and 16 GB. No real order is in it. The programs that made the shops and walked them are not in the repository.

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
