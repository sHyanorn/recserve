# Lines of one order with times of their own, at the shops that were read

Counted on branch pm-rs-a14 (3426bda), whose program lands with 0.6.0: `shape.py orders` at 2baf1a10, on what a bundle at the start of each shop's last period is made of. X5-0 is one customer in twenty of X5.

The builder and the gateway take a customer, an item and a time as one purchase. Where a file gives the lines of one order different seconds, an item that comes twice in the order counts as bought again.

| shop | lines | that repeat an item of their customer | of all | of these within a minute of the last time | within an hour | on the same day |
|---|---:|---:|---:|---:|---:|---:|
| uci | 602,214 | 214,626 | 35.6% | 0.22% | 1.90% | 2.44% |
| electronics | 314,090 | 37,212 | 11.8% | 0.24% | 40.55% | 60.22% |
| cosmetics | 615,571 | 20,049 | 3.3% | 0.04% | 23.31% | 35.42% |
| X5-0 | 1,523,580 | 457,618 | 30.0% | 0.21% | 0.96% | 1.94% |

| shop | lines | customers who teach the own items' weights | who bought one again | the shop's repurchase share | the split's "bought again" |
|---|---|---:|---:|---:|---:|
| uci | as it is | 1,347 | 1,246 | 24.55% | 48.5% |
| uci | a day is one order | 1,347 | 1,245 | 24.21% | 48.3% |
| electronics | as it is | 6,405 | 767 | 8.50% | 16.9% |
| electronics | a day is one order | 6,578 | 783 | 4.35% | 7.8% |
| cosmetics | as it is | 1,961 | 734 | 3.08% | 4.3% |
| cosmetics | a day is one order | 1,958 | 733 | 2.00% | 3.3% |
| X5-0 | as it is | 12,050 | 10,319 | 19.58% | 40.2% |
| X5-0 | a day is one order | 12,062 | 10,325 | 19.34% | 39.8% |
