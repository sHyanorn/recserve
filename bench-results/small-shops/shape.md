# The shape of unread orders, before the first judged day

`shape.py look` at 72edae0b with changes, by docs/DECISIONS.md, D261, which was pushed before the first download. No line at or after the first judged day is in it, no list was made, and nothing was judged.

- `marketplace` does not fit: 8 shops with 1 to 9
- `megamarket` does not fit: 11 shops with 1 to 9
- `jewelry` does not fit: 7 shops with 1 to 9
- `events` does not fit: 2.3% of the last customers had bought before; 0 shops with 1 to 9; 0 with 0 or 10 to 49
- `olist` does not fit: 1.8% of the last customers had bought before; 0 shops with 1 to 9; 0 with 0 or 10 to 49; 39 orders with an own item
- `pakistan` does not fit: 41% of the last lines are on items that had sold before

## The whole sets

A line is a customer, an item and a moment, once, and all that a customer buys on one UTC day has the moment of the first of it (D262), but for the column of the lines that repeat an item, which is counted before that. Lines without a customer or an item are left out. The last four columns: which of its customers and items have an ID that `electronics` and `cosmetics` have too.

| set | from | first judged day | lines | without a customer | orders | customers | items | lines of an item | orders of a customer | customers with several orders | of a customer's items bought again | later orders with an own item | of the lines that repeat an item, on the same day | the largest customer's lines | customers in `electronics` | items | customers in `cosmetics` | items |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| marketplace | 2019-10-01 | 2020-02-01 | 3,185,897 | 0 | 2,539,806 | 1,260,642 | 103,751 | 30.7 | 2.01 | 36.9% | 10.8% | 35.8% | 48% | 0.03% | 0% | 0% | 0% | 0% |
| megamarket | 2023-01-15 | 2023-03-20 | 13,282,340 | 0 | 4,097,109 | 1,880,296 | 897,156 | 14.8 | 2.18 | 43.0% | 6.3% | 23.1% | 63% | 0.01% | 0% | 0% | 0% | 0% |
| jewelry | 2018-12-01 | 2021-06-17 | 56,877 | 0 | 38,753 | 20,550 | 8,089 | 7.0 | 1.89 | 20.6% | 6.3% | 19.3% | 36% | 1.35% | 0% | 0% | 0% | 0% |
| events | 2020-09-24 | 2021-01-04 | 15,181 | 0 | 13,779 | 12,732 | 4,922 | 3.1 | 1.08 | 6.9% | 5.5% | 82.4% | 88% | 0.12% | 0% | 0% | 0% | 0% |
| olist | 2016-09-04 | 2018-03-20 | 65,622 | 0 | 62,516 | 61,294 | 22,279 | 2.9 | 1.02 | 1.8% | 0.3% | 15.0% | 18% | 0.02% | 0% | 0% | 0% | 0% |
| pakistan | 2016-07-01 | 2018-03-14 | 365,394 | 20 | 193,316 | 94,505 | 66,373 | 5.5 | 2.05 | 31.5% | 8.4% | 26.7% | 0% | 0.32% | 0% | 0% | 0% | 0% |

## Small shops

12 of each size at the first judged day, customers drawn with all of their orders. The columns from the eighth on: who teaches the own items' weights, at the median; the shops by how many of these bought an own item again; the customers of a shop who came back in the last 28 days, on the mean, and the orders in them that hold an item of theirs.

| set | customers | shops | orders | orders of an item | the split takes | of these with nobody who bought again | who teach | 0 | 1 to 9 | 10 to 49 | 50 or more | came back | with an own item |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| marketplace | 200 | 12 | 396 | 1.3 | 0 | 0 | 16 | 0 | 12 | 0 | 0 | 22 | 17.7 |
| marketplace | 400 | 12 | 814 | 1.4 | 9 | 0 | 28 | 0 | 10 | 2 | 0 | 43 | 35.5 |
| marketplace | 800 | 12 | 1,630 | 1.6 | 12 | 0 | 58 | 0 | 0 | 12 | 0 | 88 | 80.7 |
| marketplace | 1,600 | 12 | 3,311 | 1.8 | 12 | 0 | 114 | 0 | 0 | 12 | 0 | 178 | 160.2 |
| marketplace | 3,200 | 12 | 6,387 | 2.1 | 12 | 0 | 221 | 0 | 0 | 1 | 11 | 354 | 321.6 |
| marketplace | 6,400 | 12 | 12,925 | 2.5 | 12 | 0 | 463 | 0 | 0 | 0 | 12 | 719 | 622.2 |
| megamarket | 200 | 12 | 434 | 0.3 | 9 | 0 | 24 | 0 | 12 | 0 | 0 | 53 | 34.2 |
| megamarket | 400 | 12 | 890 | 0.3 | 12 | 0 | 49 | 0 | 2 | 10 | 0 | 104 | 70.6 |
| megamarket | 800 | 12 | 1,778 | 0.4 | 12 | 0 | 105 | 0 | 0 | 12 | 0 | 211 | 145.4 |
| megamarket | 1,600 | 12 | 3,554 | 0.4 | 12 | 0 | 192 | 0 | 0 | 6 | 6 | 423 | 280.8 |
| megamarket | 3,200 | 12 | 6,996 | 0.4 | 12 | 0 | 383 | 0 | 0 | 0 | 12 | 833 | 531.8 |
| megamarket | 6,400 | 12 | 13,936 | 0.5 | 12 | 0 | 770 | 0 | 0 | 0 | 12 | 1644 | 1116.1 |
| jewelry | 200 | 12 | 366 | 0.8 | 0 | 0 | 4 | 4 | 8 | 0 | 0 | 3 | 1.6 |
| jewelry | 400 | 12 | 716 | 0.9 | 0 | 0 | 8 | 3 | 9 | 0 | 0 | 7 | 3.5 |
| jewelry | 800 | 12 | 1,496 | 1.1 | 0 | 0 | 18 | 0 | 12 | 0 | 0 | 14 | 11.8 |
| jewelry | 1,600 | 12 | 2,990 | 1.3 | 12 | 0 | 36 | 0 | 7 | 5 | 0 | 30 | 16.6 |
| jewelry | 3,200 | 12 | 6,090 | 1.7 | 12 | 0 | 70 | 0 | 0 | 12 | 0 | 62 | 40.6 |
| jewelry | 6,400 | 12 | 11,894 | 2.4 | 12 | 0 | 144 | 0 | 0 | 12 | 0 | 117 | 69.8 |
| events | 200 | 12 | 215 | 1.1 | 0 | 0 | 1 | 7 | 5 | 0 | 0 | 1 | 3.5 |
| events | 400 | 12 | 433 | 1.2 | 0 | 0 | 2 | 2 | 10 | 0 | 0 | 3 | 8.8 |
| events | 800 | 12 | 862 | 1.3 | 0 | 0 | 2 | 2 | 10 | 0 | 0 | 5 | 15.9 |
| events | 1,600 | 12 | 1,732 | 1.5 | 0 | 0 | 8 | 0 | 12 | 0 | 0 | 11 | 35.6 |
| events | 3,200 | 12 | 3,472 | 1.8 | 0 | 0 | 13 | 0 | 6 | 6 | 0 | 22 | 68.7 |
| olist | 200 | 12 | 202 | 1.0 | 0 | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 0.0 |
| olist | 400 | 12 | 408 | 1.0 | 0 | 0 | 1 | 12 | 0 | 0 | 0 | 1 | 0.0 |
| olist | 800 | 12 | 816 | 1.1 | 0 | 0 | 1 | 10 | 2 | 0 | 0 | 1 | 0.2 |
| olist | 1,600 | 12 | 1,632 | 1.1 | 0 | 0 | 3 | 9 | 3 | 0 | 0 | 3 | 0.4 |
| olist | 3,200 | 12 | 3,258 | 1.3 | 0 | 0 | 6 | 7 | 5 | 0 | 0 | 6 | 0.9 |
| olist | 6,400 | 12 | 6,528 | 1.4 | 0 | 0 | 12 | 4 | 8 | 0 | 0 | 12 | 1.7 |
| pakistan | 200 | 12 | 384 | 0.6 | 0 | 0 | 7 | 4 | 8 | 0 | 0 | 6 | 3.8 |
| pakistan | 400 | 12 | 820 | 0.7 | 1 | 0 | 14 | 2 | 10 | 0 | 0 | 13 | 9.2 |
| pakistan | 800 | 12 | 1,592 | 0.7 | 7 | 1 | 28 | 1 | 11 | 0 | 0 | 21 | 14.7 |
| pakistan | 1,600 | 12 | 3,314 | 0.8 | 12 | 0 | 61 | 0 | 11 | 1 | 0 | 43 | 32.2 |
| pakistan | 3,200 | 12 | 6,612 | 0.9 | 12 | 0 | 130 | 0 | 3 | 9 | 0 | 89 | 56.8 |
| pakistan | 6,400 | 12 | 13,248 | 1.1 | 12 | 0 | 242 | 0 | 0 | 12 | 0 | 174 | 116.8 |

## Whether the IDs last

Of each 28 days the share of customers who had bought before, and of lines on items that had sold before.

| set | from | lines | customers | had bought before | lines on items sold before |
|---|---|---:|---:|---:|---:|
| marketplace | 2019-10-12 | 602,157 | 331,976 | 13.5% | 90% |
| marketplace | 2019-11-09 | 773,982 | 423,041 | 23.5% | 93% |
| marketplace | 2019-12-07 | 894,162 | 455,126 | 33.0% | 95% |
| marketplace | 2020-01-04 | 701,751 | 349,590 | 40.4% | 96% |
| megamarket | 2023-01-23 | 5,570,687 | 1,046,362 | 17.3% | 86% |
| megamarket | 2023-02-20 | 6,296,584 | 1,119,816 | 43.3% | 92% |
| jewelry | 2018-12-06 | 87 | 50 | 12.0% | 13% |
| jewelry | 2019-01-03 | 492 | 197 | 9.6% | 3% |
| jewelry | 2019-01-31 | 780 | 281 | 23.5% | 20% |
| jewelry | 2019-02-28 | 618 | 285 | 26.7% | 35% |
| jewelry | 2019-03-28 | 542 | 223 | 38.6% | 46% |
| jewelry | 2019-04-25 | 518 | 216 | 36.6% | 50% |
| jewelry | 2019-05-23 | 571 | 216 | 41.7% | 57% |
| jewelry | 2019-06-20 | 742 | 290 | 36.2% | 63% |
| jewelry | 2019-07-18 | 875 | 307 | 35.5% | 60% |
| jewelry | 2019-08-15 | 769 | 280 | 39.6% | 64% |
| jewelry | 2019-09-12 | 591 | 246 | 47.2% | 65% |
| jewelry | 2019-10-10 | 1,431 | 509 | 43.0% | 68% |
| jewelry | 2019-11-07 | 1,859 | 658 | 42.4% | 73% |
| jewelry | 2019-12-05 | 1,455 | 659 | 39.3% | 76% |
| jewelry | 2020-01-02 | 1,513 | 619 | 46.7% | 81% |
| jewelry | 2020-01-30 | 1,647 | 595 | 49.1% | 81% |
| jewelry | 2020-02-27 | 1,670 | 638 | 39.8% | 83% |
| jewelry | 2020-03-26 | 512 | 325 | 30.2% | 81% |
| jewelry | 2020-04-23 | 441 | 282 | 25.5% | 73% |
| jewelry | 2020-05-21 | 960 | 420 | 31.2% | 76% |
| jewelry | 2020-06-18 | 1,185 | 426 | 44.8% | 73% |
| jewelry | 2020-07-16 | 2,365 | 642 | 43.9% | 89% |
| jewelry | 2020-08-13 | 2,168 | 739 | 41.5% | 88% |
| jewelry | 2020-09-10 | 1,911 | 800 | 38.1% | 89% |
| jewelry | 2020-10-08 | 1,975 | 820 | 41.3% | 89% |
| jewelry | 2020-11-05 | 2,240 | 1,127 | 30.4% | 90% |
| jewelry | 2020-12-03 | 6,435 | 4,151 | 14.9% | 89% |
| jewelry | 2020-12-31 | 3,115 | 2,015 | 18.3% | 94% |
| jewelry | 2021-01-28 | 3,091 | 1,982 | 15.2% | 92% |
| jewelry | 2021-02-25 | 4,010 | 2,546 | 15.4% | 95% |
| jewelry | 2021-03-25 | 3,175 | 1,686 | 20.5% | 95% |
| jewelry | 2021-04-22 | 3,427 | 1,818 | 21.9% | 94% |
| jewelry | 2021-05-20 | 3,678 | 1,805 | 21.1% | 92% |
| events | 2020-10-12 | 4,375 | 3,754 | 1.5% | 50% |
| events | 2020-11-09 | 4,502 | 3,839 | 2.3% | 67% |
| events | 2020-12-07 | 4,183 | 3,556 | 2.3% | 74% |
| olist | 2016-09-06 | 10 | 10 | 0.0% | 0% |
| olist | 2016-10-04 | 318 | 296 | 0.0% | 2% |
| olist | 2016-11-01 | 0 | 0 | 0.0% | 0% |
| olist | 2016-11-29 | 1 | 1 | 0.0% | 0% |
| olist | 2016-12-27 | 372 | 335 | 0.3% | 10% |
| olist | 2017-01-24 | 1,826 | 1,726 | 0.1% | 14% |
| olist | 2017-02-21 | 2,164 | 2,066 | 0.4% | 34% |
| olist | 2017-03-21 | 2,239 | 2,138 | 0.6% | 41% |
| olist | 2017-04-18 | 2,977 | 2,844 | 0.7% | 48% |
| olist | 2017-05-16 | 3,481 | 3,282 | 1.4% | 54% |
| olist | 2017-06-13 | 3,061 | 2,912 | 1.2% | 64% |
| olist | 2017-07-11 | 3,967 | 3,741 | 1.4% | 59% |
| olist | 2017-08-08 | 3,989 | 3,766 | 1.6% | 59% |
| olist | 2017-09-05 | 4,108 | 3,915 | 2.0% | 60% |
| olist | 2017-10-03 | 4,335 | 4,080 | 2.0% | 60% |
| olist | 2017-10-31 | 6,948 | 6,552 | 1.7% | 57% |
| olist | 2017-11-28 | 5,999 | 5,726 | 2.2% | 66% |
| olist | 2017-12-26 | 6,206 | 5,910 | 2.0% | 68% |
| olist | 2018-01-23 | 6,528 | 6,200 | 1.9% | 67% |
| olist | 2018-02-20 | 7,090 | 6,782 | 1.8% | 72% |
| pakistan | 2016-07-06 | 6,217 | 2,203 | 6.8% | 39% |
| pakistan | 2016-08-03 | 8,465 | 3,263 | 14.4% | 57% |
| pakistan | 2016-08-31 | 6,540 | 3,138 | 21.7% | 64% |
| pakistan | 2016-09-28 | 13,744 | 5,514 | 18.0% | 54% |
| pakistan | 2016-10-26 | 20,349 | 7,175 | 25.1% | 50% |
| pakistan | 2016-11-23 | 40,407 | 15,026 | 23.0% | 62% |
| pakistan | 2016-12-21 | 9,651 | 3,953 | 49.0% | 78% |
| pakistan | 2017-01-18 | 9,128 | 4,133 | 38.3% | 64% |
| pakistan | 2017-02-15 | 11,795 | 5,213 | 32.8% | 55% |
| pakistan | 2017-03-15 | 13,218 | 5,388 | 37.7% | 65% |
| pakistan | 2017-04-12 | 17,176 | 5,247 | 41.6% | 50% |
| pakistan | 2017-05-10 | 26,927 | 9,271 | 31.6% | 56% |
| pakistan | 2017-06-07 | 14,009 | 5,010 | 41.2% | 66% |
| pakistan | 2017-07-05 | 16,268 | 5,736 | 44.4% | 77% |
| pakistan | 2017-08-02 | 19,360 | 6,615 | 40.7% | 74% |
| pakistan | 2017-08-30 | 7,018 | 2,781 | 48.3% | 24% |
| pakistan | 2017-09-27 | 12,087 | 5,093 | 36.0% | 30% |
| pakistan | 2017-10-25 | 34,994 | 13,400 | 28.0% | 24% |
| pakistan | 2017-11-22 | 36,196 | 14,023 | 34.6% | 74% |
| pakistan | 2017-12-20 | 8,737 | 3,577 | 50.9% | 62% |
| pakistan | 2018-01-17 | 9,261 | 3,638 | 42.3% | 49% |
| pakistan | 2018-02-14 | 22,752 | 9,516 | 27.2% | 41% |

## The downloads

- `marketplace`: 2019-Dec.csv da6710fe2ee8a5034ae3d442c6da1b1c5c0b355505eb3a9af14b60774b376dc2, 2019-Nov.csv 7d9932fdf2667f3d800655f55a623d7f71b22ff8d606da55bf93cfc307ebf213, 2019-Oct.csv 8ebca1ad741295297368f2cf0315e3f36853a1a11768fb16babf8c9b83838147, 2020-Jan.csv 5fa680c3c1951ab323b521392fa8413ac5440a21e629cc6df54d1889dd54d951
- `megamarket`: sha256 f6bbc5909c5999ee1009dcb06c0486562520eb71306af40339f0fcbd372f5782
- `jewelry`: sha256 43c1a4e0b2afed6873f5efe31c8327e3cdfed91dd357b9508ae2ae312c6f5079
- `events`: sha256 f85ec03b665a10211fc99c85a0b1ab1f7d437fde3352c581ae395630647b7ea6
- `olist`: sha256 967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784
- `pakistan`: sha256 6db2476c34887025ec98a1a068d1a8753f4e5d276d63e0170bef1de9dc59bbcd
