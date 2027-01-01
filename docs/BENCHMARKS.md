# Benchmarks

recserve is a recommendation serving system in Go: retrieval and ranking behind one HTTP API, with sharded vector search, caching and degradation. This file holds its measured results, newest first. The headline is 1,100 requests/s on a 4-vCPU cloud VM with a bundle as a shop builds it: the highest rate with p99 ≤ 50 ms and at most 1% of the responses degraded, replaying the test split with the cache off, with p99 14.9 to 17.7 ms. With a stream window and an event after each request it is 550 ([record](#the-faster-ranker-and-shards-in-serving-2026-12-25)). Every service shares that VM's CPUs, so a figure is that machine's and that topology's, and figures from different VMs are not compared (Limits).

How each figure is measured is in [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md), written before the runs; amendments made after some results, such as D054's, are dated in place with their reasons. Code comments and decisions that cite `docs/BENCHMARKS.md` with a protocol section such as Load tests or Noise baseline mean that file. Defects found after the runs are in [BENCHMARK_ERRATA.md](BENCHMARK_ERRATA.md). D-numbers are entries of [DECISIONS.md](DECISIONS.md); F1 to F6 are the faults of the fault runs; M0 to M8 are the milestones.

## Current state

| What | Result | Section |
|---|---|---|
| Right items among ten of 0.6.1, whose lists read only what seven customers bought, against 0.6.0; registered, on the orders on which 0.6.0 was judged | New items, without `own`: X5 +0.1%, Health_and_Household -4.5%, Grocery_and_Gourmet_Food -3.5%, Pet_Supplies -3.4%, Sports_and_Outdoors -12.0%, small shops -7.8% to +136% by marketplace and size. With `own` "auto", bought before or not: X5 +0.1%, small shops of `marketplace` -0.6% to +1.8%, of `megamarket` -21.1% to -7.3%, and there `own` 10 -0.5% to +5.9% of 0.6.0's "auto" | [what the rule of seven costs](#what-the-rule-of-seven-costs-2026-12-31) |
| Right items among ten of 0.6.0 against 0.5.0; registered, on orders nobody here had read: ten shops of the supermarket X5, 190,127 requests, four Amazon categories, 1,025,394, and 1,399 small shops of two marketplaces | New items, without `own`: X5 +6.02%, 95% interval +5.57% to +6.48%, Amazon's mean +10.04%, +8.65% to +11.43%, small shops -0.99% to +2.01% by size. With `own` "auto", bought before or not: X5 +1.95%, +1.87% to +2.02%, small shops -0.17% to +7.67%, and of these new items X5 -1.32%, small shops -6.43% to +3.31%. BM25 finds 0.4% more new items at X5 at the start of the 28 days. At Amazon 0.6.0 finds 11% to 21% more than the best of three simple methods | [the lists of 0.6.0](#the-lists-of-060-on-orders-nobody-had-read-2026-12-28) |
| Right new items among ten, without `own`, with the weights that small shops taught, where fewer than 10 requests teach the ranker, against the best sellers, by how many customers bought an item again; 4,094 small shops cut from two marketplaces, weeks judged before, customers of no judged shop, most of whom had been asked there as customers of others. Counted before a list read only what seven customers bought (D420). What is left since stands in [seven.md](../bench-results/small-shops/seven.md), D439 | `marketplace`: 1 to 9, in 352 of 632 shops, +24.9%, 95% interval +20.1% to +30.1%; 10 to 49, in 84 of 464, +23.6%, +15.6% to +32.8%. `megamarket`: 1 to 9, in all 2,116, +45.4%, +38.0% to +53.2%; 10 to 49, in 469 of 878, +55.8%, +44.1% to +68.9%. In 4 shops nobody had | [check-2.md](../bench-results/small-shops/check-2.md), D348, D349 |
| Right items among ten with the ranker of trees against the linear one before it, new items alone; registered: Cell_Phones_and_Accessories and Patio_Lawn_and_Garden, 618,967 requests, 28 days of the supermarket X5, 18,969, and of the grocery Ta-Feng, read before, 13,255 | Amazon, built anew every 28 days +20.1%, 95% interval +18.6% to +21.6%, X5 +13.0%, +12.2% to +13.8%, Ta-Feng +16.5%, +14.1% to +18.8%. With `own` "auto", bought before or not, 3.0732 at X5 and 0.9441 at Ta-Feng | [the ranker of trees on new data](#the-ranker-of-trees-on-new-data-2026-12-25) |
| Right items among ten, bought before or not, with `own` "auto" against five places for own items (`own` 5) and implicit's BM25 with bought items allowed; registered: 28 days of the supermarket X5, 18,968 requests, and of the grocery Ta-Feng, 13,255 | X5 3.0175 against 2.3263 and 2.5786, Ta-Feng 0.7962 against 0.6623 and 0.8121. Over BM25 +17.0%, 95% interval +16.4% to +17.7%, and -2.0%, -3.3% to -0.7%. Right new items fall to 0.1323 from 0.4140 and to 0.0649 from 0.1307. With the linear ranker of before; with the one of now, [here](#the-ranker-of-trees-on-new-data-2026-12-25) | [Items to buy again](#items-to-buy-again-2026-12-24) |
| Right items among ten with a ranker that reads how often items are bought together, against their place in a list; registered: Office_Products and Arts_Crafts_and_Sewing, 358,696 requests, and the grocery Ta-Feng, 343,893 | Amazon, built anew every 28 days +18.4%, 95% interval +16.5% to +20.3%; one bundle kept for 14 months +18.6%, +16.8% to +20.5%. Ta-Feng +0.6%, -0.1% to +1.3%, no gain shown, and kept +1.3%, +0.5% to +2.0% | [How often](#how-often-items-are-bought-together-2026-12-24) |
| Right items among ten with a user vector of length 1, no rerank and a bundle of every order, against before; Baby_Products and Industrial_and_Scientific, registered, 146,012 requests | built anew every 28 days +28.9%, 95% interval +26.1% to +31.7%; one bundle kept for 14 months +4.9%, +2.9% to +6.8%, and -11.0% on items first sold since its oldest file | [A bundle of every order](#a-bundle-of-every-order-2026-12-23) |
| Right items among ten in the 28 days after a cut, recserve 0.3.0 with a seqrec-lab sequence model over the same with ALS, customers with several orders on three shops | 0.955 times (0.912 to 0.998) on the gifts, 0.895 (0.856 to 0.935) on the cosmetics, 1.031 (0.931 to 1.151) on the electronics: not recommended by the registered rule. Gorse had more right items than recserve with README.md's settings on the cosmetics and fewer on the other two | [three shops](#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24) |
| p@10 of an item page (`/v1/similar`) that five customers stand behind, against 0.5.0's page and the best sellers of 14 days; post hoc | UCI Online Retail II, the rest of the day's order, 15 weeks of 2010, 2,514 customers: 0.1601 against 0.1375 and 0.0977. Musical_Instruments, the next item, 3,595 customers: 0.0041 against 0.0038 and 0.0031. Of ten items on the page of an item with one buyer 0.00 to 0.12 come from this buyer's own orders, and it was 3.08 to 7.66 | [item pages](#item-pages-that-five-customers-stand-behind-2026-12-31) |
| p@10 of the answer to a customer without a history, the best sellers of 14 days in plain order against the ranker's and MMR's order of the same | the shop's 816 strangers: 0.0888 against 0.0576, 95% interval of the difference 0.0239 to 0.0387; Musical_Instruments' 1,223: 0.0089 against 0.0081, -0.0003 to 0.0020. The plain order is now the answer | [first visit](#an-item-page-and-a-first-visit-2026-12-23) |
| p@10 with 5 of 10 places for own items (`own`) against none, UCI Online Retail II, four registered weeks of 2010, 1,285 customer weeks | 0.1714 against 0.0626, 2.74 times, 95% interval over customers 2.51 to 3.00; the hits on new items 0.57 of those without | [`own`](#own-places-on-a-wholesale-shop-2026-12-22) |
| Headline on the recommendations with the stream state kept ranked (live), with the state that counts and sorts at each read (scan) and without a state (off), test events requested then written in time order, cache off, one 4-vCPU VM | live 50, scan 150, off 250 recommend requests/s; live missed the condition at 100 only by a run flagged noisy after three attempts; both correctness gates pass with every stage budget off | [R3](#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |
| Freshness under load, from the gateway's hand-off of an event to the producer until the stream state and the user's history in Valkey hold it | pass: every valid, unflagged run up to its group's headline has p99 ≤ 1 s on each path; highest p99 on the stream path 11.369 ms in scan and 2.980 ms in live, on the ingest path 9.095 ms in off and scan and 4.657 ms in live; every predicted bound held; the prediction that live's headline is above scan's did not | [R3](#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |
| Valkey unavailable (F3) at 275 requests/s, cache off, before and after D037's R3 revision, interleaved on one VM | fail at 78c9064, one run recovering in 15 s with 5 allowed and one with no valid attempt in three; pass at bdce0d3, recovery 0, 0 and 1 s, the breaker opening in no attempt | [R3](#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18) |
| A 1,000,000-item synthetic catalog (s1m) against a 25,612-item one (s26k), three rented 8-vCPU machines, each figure the machine's | bol.com's bar (1,000 requests/s, p90 ≤ 50 ms) met by s1m on each machine, p90 2.48 to 2.51, 2.74 to 2.85 and 4.68 to 6.45 ms; exact search over s1m fails the check on each machine by its degraded share, with at most 1% allowed, 99.60%, 99.43% and 99.98% of responses past the vector budget; headline of s1m 2,750, 2,400 and 1,350 requests/s; at 1,000 requests/s s1m's gateway CPU per recommendation and p99 lower than s26k's on all three machines, the replicas' CPU and p90 not concluded | [R1](#r1-a-1000000-item-catalog-on-three-rented-machines-2026-12-12-and-13-utc) |
| What one 4-vCPU VM answers with the ranker's trees in Go and the shards' coarse scan, against 53c0df5 before them, on one boot, cache off, p99 ≤ 50 ms and at most 1% degraded in each of three runs, on a bundle as a shop builds it, 25,612 items with vectors of 64 numbers | 1,100 requests/s without a stream window, 600 before; 550 with one and an event after each request, 50 before, or 100 if runs flagged noisy count. The answers are the same to the bit. 0.4.0 holds 1,100 without a window too, p99 15.7 ms against 9.7 | [the faster ranker and shards](#the-faster-ranker-and-shards-in-serving-2026-12-25) |
| Headline, replay, cache off, with the earlier 3 ms history budget | 550 requests/s, p99 4.61, 4.59 and 5.07 ms; one gateway on 2 CPUs about 1,800 requests/s, an estimate | [M6](#m6-2026-11-11) |
| Faults at 275 requests/s, cache off, outlier detection, three runs each, second set (a second VM) | pass: replica killed, 50 ms on a shard, replica paused, searches hanging, fault-phase p99 6.8 to 20.5 ms; fail: Valkey down, one run recovering in 7 s with 5 allowed; not judged: consumer paused. The first set, another VM, failed 50 ms on a shard and searches hanging on one run each. No breaker opening in five no-fault runs, cache on | [M7, second set](#m7-second-set-2026-11-12) |
| Rollouts and a swap in kind, 100 requests/s, SPEC §5's budgets | no failed response; at most 0.133% of a phase's responses degraded | [M6](#m6-2026-11-11) |
| recall@10 on 43,249 Video_Games test events, each degradation forced | 0.0181 healthy, 0.0098 without co-occurrence, 0.0050 without the ranker; without the encoder, with a shard missing or with HNSW at ef 400, within 0.0004 of healthy | [M7](#m7-2026-11-12) |
| recall@10 with state kept from the event stream against the bundle frozen, Musical_Instruments, its one registered test read | 0.0317 against 0.0200, +0.0117, 95% interval over users +0.0096 to +0.0137, confirming the registered hypothesis; Video_Games, exploratory, 0.0375 against 0.0197. Against a bundle rebuilt every 7 days 0.0317 against 0.0242, +0.0056 to +0.0094, and on Video_Games no difference shown, 0.0375 against 0.0381 | [M8](#m8-2026-11-14-and-15) |
| Headline on the recommendations, test events requested then written in time order, cache off | 150 recommend requests/s with the stream state, 300 without; gateway CPU per recommendation 1.79 to 1.91 times as high with it; not compared with M6's or M7's | [M8, stream state](#m8-stream-state-in-serving-2026-11-15) |
| The stream state kept ranked as events arrive (G14 B, D070) against the state that counts and sorts at each read, in process on one laptop core | a request then its event 1.779 ms against 2.780 ms, and 1.800 ms on B1, which keeps no state (no difference shown from live); the built state's heap 211.85 MB against 127.85 MB; the gateway under load in R3 | [G14 B](#g14-b-the-stream-state-at-production-cost-2026-12-02) |
| `vec.Dot` in AVX2, `vec.Dot32` in AVX | replicas' CPU per request 36% lower and p99 15 to 26% lower at 200/s; `Dot32` 2.7 to 3.2 times faster, p99 in the service lower only at 400/s, by 0.01 ms, not attributed | [M6](#m6-2026-11-11) |
| Exact search over the catalog served, 24,070 items, one core | median 0.196 ms with vectors of 64 numbers and 0.481 with 256, where the full scan before D211 takes 0.795 and 1.576 | [Exact search](#exact-search-over-the-catalog-served) |
| HNSW on glove-100, one thread | p99 1.0 to 1.3 times faiss's at the same ef; recall@100 reaches 0.95 only at p99 7.66 ms, above M2's 5 ms | [M6](#m6-2026-11-11) |
| seqrec-lab's bundle minus the baseline, 680d27400738, in reference recall@10 on 43,249 Video_Games test events, exploratory | +0.0188, 95% interval over events +0.0173 to +0.0202; recall@20 +0.0263 and NDCG@10 +0.0103, their intervals also above 0 | [M7, seqrec-lab's bundle](#m7-seqrec-labs-bundle-against-the-baseline-2026-11-28) |

## Results

### What the rule of seven costs (2026-12-31)

**At the supermarket X5 0.6.1 finds as much as 0.6.0, at four Amazon categories 3.4% to 12.0% fewer new items. In small shops it goes both ways.** Since 0.6.1 a list reads of a customer's purchases only what at least seven customers bought, so that it does not show what one of them bought ([D420](DECISIONS.md#d420-a-list-reads-of-a-customers-history-only-what-seven-customers-bought-registered-before-its-runs)). The runs were registered there before any of them and stand in [judged.md](../bench-results/recommend-people/judged.md). What follows from them is [D423](DECISIONS.md#d423-the-rule-of-seven-closes-the-leak-and-costs-the-supermarket-nothing-amazons-categories-3-to-12-of-their-new-items-and-some-small-shops-with-auto-up-to-a-fifth-of-all-right-ones).

The orders are those on which [0.6.0 was judged](#the-lists-of-060-on-orders-nobody-had-read-2026-12-28), asked in the same way. 0.6.0 is counted again here, with one seed of ALS, which moves its figures a little. A change in bold is a loss for certain, by the 95% interval over the customers.

New items alone, without `own`, of ten. The best sellers are 0.6.1's own:

| | Requests | 0.6.0 | 0.6.1 | 0.6.1 over 0.6.0 | over the best sellers |
|---|---:|---:|---:|---|---|
| X5 | 190,127 | 0.8307 | 0.8315 | +0.1% (+0.0% to +0.2%) | +6.2% (+5.9% to +6.6%) |
| Health_and_Household | 408,201 | 0.0246 | 0.0235 | **-4.5%** (-5.2% to -3.8%) |  |
| Sports_and_Outdoors | 148,801 | 0.0254 | 0.0224 | **-12.0%** (-13.7% to -10.4%) |  |
| Pet_Supplies | 264,525 | 0.0318 | 0.0307 | **-3.4%** (-4.1% to -2.6%) |  |
| Grocery_and_Gourmet_Food | 203,867 | 0.0344 | 0.0332 | **-3.5%** (-4.3% to -2.7%) |  |
| `marketplace`, 216 shops of 400 customers | 9,835 | 0.1446 | 0.1599 | +10.6% (+7.3% to +14.1%) | **-2.2%** (-4.4% to -0.1%) |
| `marketplace`, 450 shops of 800 customers | 41,468 | 0.1746 | 0.1788 | +2.4% (+1.3% to +3.5%) | +0.8% (-0.2% to +1.9%) |
| `marketplace`, 42 shops of 3,200 customers | 15,498 | 0.1898 | 0.1886 | -0.6% (-1.9% to +0.6%) | +1.7% (-0.2% to +3.6%) |
| `megamarket`, 201 shops of 200 customers | 12,737 | 0.0092 | 0.0217 | +135.9% (+95.1% to +190.7%) | -0.4% (-1.2% to +0.0%) |
| `megamarket`, 450 shops of 800 customers | 113,985 | 0.0286 | 0.0302 | +5.8% (+2.0% to +9.6%) | **-2.4%** (-4.5% to -0.4%) |
| `megamarket`, 40 shops of 3,200 customers | 40,416 | 0.0485 | 0.0447 | **-7.8%** (-11.0% to -4.5%) | +48.3% (+41.2% to +56.0%) |

At Amazon the best of three simple methods is the BM25 with recent purchases and sales weighed more, asked again at the same events after the result was known. 0.6.1 finds more at three categories, Health_and_Household +15.5% (+13.4% to +17.7%), Grocery_and_Gourmet_Food +13.7% (+11.4% to +16.1%), Pet_Supplies +7.7% (+5.7% to +9.7%), and is level with it at Sports_and_Outdoors -0.5% (-3.6% to +2.7%). 0.6.0 found 21%, 18%, 11% and 12% more there.

Bought before or not, with `own` "auto" and with a number. `own` 10 was counted after the result was known:

| | 0.6.0, "auto" | 0.6.1, "auto" | 0.6.1 over 0.6.0 | of these new, 0.6.1 over 0.6.0 | 0.6.1, `own` 5 | 0.6.1, `own` 10 | `own` 10 over 0.6.0's "auto" |
|---|---:|---:|---|---|---:|---:|---|
| X5 | 3.1418 | 3.1436 | +0.1% (+0.0% to +0.1%) | +1.5% (+1.4% to +1.7%) | 2.4325 |  |  |
| `marketplace`, 216 shops of 400 customers | 0.3288 | 0.3346 | +1.8% (+0.1% to +3.4%) | +13.9% (+9.7% to +18.6%) | 0.3359 | 0.3418 | +4.0% (+2.3% to +5.6%) |
| `marketplace`, 450 shops of 800 customers | 0.3731 | 0.3734 | +0.1% (-0.5% to +0.8%) | +4.7% (+3.2% to +6.3%) | 0.3692 | 0.3765 | +0.9% (+0.3% to +1.6%) |
| `marketplace`, 42 shops of 3,200 customers | 0.3836 | 0.3811 | -0.6% (-1.4% to +0.1%) | -0.4% (-2.1% to +1.3%) | 0.3717 | 0.3776 | **-1.6%** (-2.5% to -0.6%) |
| `megamarket`, 201 shops of 200 customers | 0.3255 | 0.2569 | **-21.1%** (-22.8% to -19.3%) | +613.6% (+391.7% to +1083.3%) | 0.2564 | 0.3448 | +5.9% (+4.3% to +7.5%) |
| `megamarket`, 450 shops of 800 customers | 0.3298 | 0.2809 | **-14.8%** (-15.4% to -14.3%) | +97.4% (+82.3% to +114.2%) | 0.2598 | 0.3379 | +2.4% (+1.9% to +3.0%) |
| `megamarket`, 40 shops of 3,200 customers | 0.3388 | 0.3143 | **-7.3%** (-8.1% to -6.4%) | -6.9% (-15.5% to +2.8%) | 0.2664 | 0.3372 | -0.5% (-1.3% to +0.3%) |

- **Why `megamarket` loses with "auto":** nearly all that its customers buy of the ten they had bought before, and few of its products have seven customers. Where nothing of a customer's purchases is read, "auto" gives their own products at most half of the places
- **With `own` 10** 0.6.1 finds 5.9% and 2.4% more at `megamarket` than 0.6.0 with "auto", at 200 and 800 customers, and is level with it at 3,200. At `marketplace` it finds 2.2% and 0.8% more than its own "auto" at 400 and 800 customers and 0.9% fewer at 3,200. Fewer of these items are new, at `marketplace` by 8.5% to 10.5%
- **Which of the two a shop sends goes by the share of its order lines that are of products which seven customers bought.** In the middle shop it is 1% at `megamarket` and 27% at `marketplace`. Under a tenth `own` 10 finds 7.1% to 24.8% more than 0.6.1's "auto". From a tenth on it is 2.3% more to 0.2% fewer at `marketplace`, 9.0% more at the four such shops of `megamarket`, and 0.1% to 6.1% fewer at the shops of [a second count](../bench-results/recommend-people/reader/README.md#own-10-or-auto). The line was set after both were known, and the classes stand in judged.md

X5's ten parts, each a shop by itself, 0.6.1 over 0.6.0:

| X5's part | Requests | New items, without `own` | All items, "auto" | New items, "auto" |
|---:|---:|---|---|---|
| 5 | 19,028 | -0.2% (-0.4% to +0.1%) | +0.0% (-0.1% to +0.1%) | +0.9% (+0.4% to +1.4%) |
| 6 | 19,057 | +0.2% (-0.0% to +0.4%) | +0.1% (-0.0% to +0.1%) | +1.6% (+1.1% to +2.2%) |
| 7 | 18,955 | +0.2% (-0.1% to +0.4%) | +0.1% (-0.0% to +0.1%) | +1.5% (+1.0% to +2.0%) |
| 8 | 19,310 | +0.5% (+0.2% to +0.7%) | +0.1% (-0.0% to +0.2%) | +1.1% (+0.7% to +1.6%) |
| 9 | 18,700 | +0.1% (-0.1% to +0.4%) | +0.1% (+0.0% to +0.2%) | +1.5% (+1.0% to +2.0%) |
| 10 | 19,131 | +0.0% (-0.2% to +0.2%) | +0.0% (-0.1% to +0.1%) | +1.4% (+0.9% to +1.9%) |
| 11 | 19,135 | +0.0% (-0.2% to +0.2%) | +0.1% (+0.0% to +0.2%) | +1.1% (+0.7% to +1.6%) |
| 12 | 18,848 | -0.1% (-0.3% to +0.1%) | +0.1% (+0.0% to +0.2%) | +1.7% (+1.2% to +2.2%) |
| 13 | 18,818 | +0.3% (+0.0% to +0.5%) | +0.0% (-0.0% to +0.1%) | +1.9% (+1.3% to +2.6%) |
| 14 | 19,145 | +0.1% (-0.1% to +0.3%) | +0.0% (-0.0% to +0.1%) | +2.6% (+2.0% to +3.2%) |

Against the simple lists, small shops by how many customers bought an item again, are the last tables of [judged.md](../bench-results/recommend-people/judged.md). With "auto" 0.6.1 finds 10.2%, 7.3% and 3.3% fewer right items than list a where 1 to 9, 10 to 49 and 50 or more did, the mean of the two marketplaces. At `marketplace` it finds 4.5%, 2.6% and 1.5% more, at `megamarket` 24.9%, 17.2% and 8.1% fewer. Without `own` it finds 29.7% and 9.4% more new items than the weighed BM25 in the first two groups, where 0.6.0 found 12.8% fewer and 5.2% more, and is level with it in the third.

- **Its own best sellers find more** new items for certain at 400 customers of `marketplace`, by 2.2%, and at 800 of `megamarket`, by 2.4%
- Offline. A customer may have bought these items without being shown them, which only an A/B test tells

### The lists of 0.6.0 on orders nobody had read (2026-12-28)

**0.6.0 shows 6.0% more new items that a supermarket's customers then buy than 0.5.0 does, and 10.0% more in the mean of four Amazon categories.** With `own` "auto" the supermarket's customers buy 1.95% more of the ten items, and small shops' own customers up to 7.67% more, but at the supermarket and in small shops where fewer than 50 bought again fewer of them are new. By a rule registered before anybody had opened these orders ([candidate-060-2.md](registration/candidate-060-2.md)): `candidate.py` at 49d624ad, 0.5.0 by the builder and the gateway of 12c7fd8, which make the bundles and answers of the release ([D340](DECISIONS.md#d340-the-candidate-for-060-on-unread-orders-every-line-holds-and-all-three-changes-go-in-the-column-with-ten-partners), `bench-results/candidate-060/confirm.md`).

A request at X5 is a customer who buys in the file's last 28 days and had bought before, asked for at their start, a mean over three seeds of ALS. Asked are ten parts of X5 with about 20,000 customers each, half of the chain's customers, whose orders nobody had read. At Amazon it is an event whose customer had one in the 365 days before, in every other 28 days, with a bundle for each. A review is taken as an order there, and only the next one is right.

New items alone, without `own`, of ten. After each simple method's figure stands 0.6.0 over it, with the 95% interval over the customers. Each method has the setting that found most in the 28 days before:

| | Requests | 0.5.0 | 0.6.0 | 0.6.0 over 0.5.0 | BM25 | BM25 with recent purchases and sales weighed more | Best sellers |
|---|---:|---:|---:|---|---|---|---|
| X5, at the start | 190,127 | 0.7851 | 0.8324 | +6.02% (+5.80% to +6.25%) | 0.8356, -0.38% (-0.64% to -0.12%) | 0.7995, +4.12% (+3.79% to +4.45%) | 0.7935, +4.90% (+4.56% to +5.24%) |
| X5, at the customers' first moment in the 28 days | 190,127 | 0.7967 | 0.8382 | +5.22% (+4.99% to +5.44%) | 0.8377, +0.07% (-0.19% to +0.33%) | 0.8033, +4.35% (+4.02% to +4.69%) | 0.7849, +6.80% (+6.47% to +7.15%) |
| Health_and_Household | 408,201 | 0.0229 | 0.0246 | +7.21% (+6.03% to +8.43%) | 0.0193, +27.28% (+24.64% to +30.01%) | 0.0203, +20.94% (+18.74% to +23.21%) | 0.0111, +121.58% (+114.47% to +128.99%) |
| Sports_and_Outdoors | 148,801 | 0.0226 | 0.0252 | +11.75% (+9.45% to +14.09%) | 0.0168, +50.10% (+44.79% to +55.61%) | 0.0225, +12.35% (+9.08% to +15.64%) | 0.0128, +96.91% (+86.88% to +107.60%) |
| Pet_Supplies | 264,525 | 0.0289 | 0.0318 | +9.98% (+8.51% to +11.48%) | 0.0266, +19.21% (+16.65% to +21.85%) | 0.0285, +11.36% (+9.35% to +13.52%) | 0.0129, +146.73% (+137.34% to +156.81%) |
| Grocery_and_Gourmet_Food | 203,867 | 0.0309 | 0.0344 | +11.22% (+9.47% to +13.04%) | 0.0291, +18.45% (+15.44% to +21.56%) | 0.0292, +18.01% (+15.47% to +20.63%) | 0.0132, +159.79% (+146.51% to +173.74%) |

The intervals over 0.5.0 are of the customers alone here. The rule's own count adds the luck of a ranker taught anew, as in D340 and CHANGELOG.md, which makes them wider.

Bought before or not, with `own` "auto", X5 at the start. The lists hold the customer's own items, and then best sellers. List a goes by the times bought, ties by current sales, and list b by the times bought × the share of the item's buyers who bought it again. List c is b with older purchases counting less and current sales more:

| | 0.5.0 | 0.6.0 | List a | List b | List c | BM25 | Best sellers |
|---|---:|---:|---:|---:|---:|---:|---:|
| right of ten, the new ones with them | 3.0808 | 3.1407 | 3.0459 | 3.1223 | 3.1432 | 2.6472 | 1.9029 |
| of them new | 0.1730 | 0.1707 | 0.0312 | 0.0312 | 0.0312 | 0.1679 | 0.5899 |
| 0.6.0 over it | +1.95% (+1.87% to +2.02%) | | +3.11% (+2.99% to +3.24%) | +0.59% (+0.48% to +0.70%) | -0.08% (-0.19% to +0.03%) | +18.65% (+18.44% to +18.86%) | +65.04% (+64.57% to +65.51%) |

Small shops, 1,399 of them cut from the orders of two marketplaces, their own customers with `own` "auto", by how many of the customers who teach bought an own item again:

| Customers who bought again | Shops | 0.6.0 over 0.5.0 | New items | Over list a | Over list b | Over list c | Over BM25 |
|---|---:|---|---|---|---|---|---|
| 1 to 9 | 380 | +7.67% (+6.29% to +9.13%) | -6.43% (-8.39% to -4.53%) | -1.60% (-3.02% to -0.13%) | -0.82% (-2.29% to +0.72%) | -0.79% (-2.29% to +0.74%) | +3.24% (+1.47% to +5.13%) |
| 10 to 49 | 940 | +1.78% (+1.46% to +2.12%) | -2.93% (-3.74% to -2.08%) | -0.04% (-0.52% to +0.45%) | +1.48% (+0.98% to +1.97%) | +0.79% (+0.30% to +1.28%) | +2.71% (+2.13% to +3.29%) |
| 50 or more | 79 | -0.17% (-0.48% to +0.13%) | +3.31% (+1.46% to +5.28%) | +0.60% (-0.38% to +1.56%) | +2.66% (+1.64% to +3.66%) | +1.25% (+0.22% to +2.26%) | +2.21% (+1.20% to +3.21%) |

The new items are those of the shop's own customers and of customers who come after the build, both weighing alike. These are means of the two marketplaces, by which the rule judged. [each-set.md](../bench-results/candidate-060/each-set.md) has each by itself. At `marketplace` 0.6.0 finds fewer new items without `own` for certain, 1.25% where 1 to 9 bought again (0.22% to 2.42%) and 0.68% where 10 to 49 did (0.31% to 1.04%).

- **A simple method is ahead for certain at six places:** BM25 with X5's new items at the start, for all customers and for those with several orders; list c with X5's customers with several orders and "auto", where 0.6.0 finds 0.22% fewer (0.11% to 0.33%); and where 1 to 9 customers bought again in a small shop list a with "auto", and for new items without `own` the BM25 with recent purchases and sales weighed more, 0.6.0 finding 12.81% fewer (6.72% to 18.46%), and the best sellers, 18.14% fewer (11.13% to 24.25%). These are the places by the mean of the two marketplaces. At `megamarket` by itself list a with "auto" is ahead in all three groups: 0.6.0 finds 5.2%, 2.6% and 1.1% fewer right items (the rows by set in [confirm.md](../bench-results/candidate-060/confirm.md)).
- **So in a small shop start with list a.** In no group does 0.6.0 find more than it for certain.
- X5's new items grow by 1.99% for customers with one order and by 6.24% for those with several. With 0.5.0 BM25 found 6.4% more than recserve there.
- An independent reader counted the run again from the parts' files with programs of their own, with the same outcome and figures (D340).
- **Not judged:** a shop whose customers are traders themselves (D339), and which of the repurchase share and the general weights a gain with "auto" comes from.
- Offline. A customer may have bought these items without being shown them, which only an A/B test tells.

### The faster ranker and shards in serving (2026-12-25)

One 4-vCPU VM answers 1,100 requests/s without a stream window, and 550 with one and an event after each request, on a bundle as a shop builds it. On the same boot the services before the change answered 600 and 50. 0.4.0, whose ranker is a weighted sum, holds 1,100 without a window as well, with a p99 of 15.7 ms where it is 9.7 now.

By [The faster ranker and shards in serving](BENCHMARK_PROTOCOL.md#the-faster-ranker-and-shards-in-serving-d212), written before the runs. Before is 53c0df5, after e16b911, which runs the ranker's trees in Go (D210) and searches the shards in a byte a number first (D211) and gives the same answers to the bit. Both serve the same bundles, Video_Games with 25,612 items, built as a shop's own with vectors of 64 numbers: 7dcf267c378b without a window and 7542f2dd1cf5 with one of 14 days (`bench-results/fast/serving/64/{replay,stream}-{before,after}/`, the tables in `sweep.md`). One boot of one cloud VM (Intel Xeon @ 2.10GHz, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.5, Docker 29.10.2, cgroup v1), with the load generator on one of the four CPUs and all services on the other three, and the cache off.

p50 and p99 are those of the run in the middle, degraded the lowest and the highest of the three runs, CPU in ms a recommendation, the four replicas together. Each cell has before / after.

| Requests/s | p50, ms | p99, ms | Degraded | CPU, gateway | CPU, shards |
|---|---:|---:|---:|---:|---:|
| **No stream window** | | | | | |
| 100 | 4.95 / 3.42 | 7.77 / 5.38 | 0.00 to 0.02% / 0% | 3.46 / 2.51 | 2.33 / 1.50 |
| 200 | 4.60 / 3.01 | 8.37 / 5.00 | 0% / 0.00 to 0.01% | 2.97 / 2.09 | 2.03 / 1.28 |
| 400 | 4.25 / 2.84 | 11.20 / 5.75 | 0.03 to 0.05% / 0.01 to 0.03% | 2.35 / 1.84 | 1.46 / 1.12 |
| 600 | 3.89 / | 14.65 / | 0.10 to 0.22% / | 1.96 / | 1.12 / |
| 650 | 4.47 / | 23.10 / | 0.63 to 1.25% / | 1.96 / | 1.20 / |
| 700 | 4.37 / | 23.68 / | 0.70 to 1.49% / | 1.90 / | 1.12 / |
| 800 | 5.55 / 2.69 | 31.18 / 9.44 | 2.14 to 2.74% / 0.06 to 0.07% | 1.86 / 1.32 | 1.10 / 0.84 |
| 1,000 | / 2.70 | / 12.51 | / 0.14 to 0.20% | / 1.17 | / 0.78 |
| 1,100 | / 3.08 | / 16.17 | / 0.37 to 0.42% | / 1.11 | / 0.76 |
| 1,150 | / 3.22 | / 18.96 | / 0.42 to 1.02% | / 1.09 | / 0.76 |
| 1,200 | 14.30 / 3.46 | 59.71 / 18.33 | 17.75 to 18.36% / 0.50 to 0.64% | 1.49 / 1.07 | 0.82 / 0.76 |
| **A window of 14 days, an event after each** | | | | | |
| 50 | 5.90 / | 9.34 / | 0% / | 5.60 / | 2.78 / |
| 100 | 5.83 / 3.66 | 10.36 / 6.29 | 0.00 to 0.03% / 0.00 to 0.02% | 5.26 / 3.64 | 2.78 / 1.48 |
| 200 | 5.79 / 3.25 | 18.10 / 6.39 | 0.09 to 1.12% / 0.00 to 0.01% | 4.39 / 3.06 | 2.52 / 1.20 |
| 400 | 15.07 / 2.70 | 74.36 / 7.16 | 19.94 to 21.85% / 0.01 to 0.08% | 3.26 / 2.29 | 1.74 / 0.91 |
| 500 | / 2.89 | / 12.20 | / 0.10 to 0.36% | / 2.10 | / 0.88 |
| 550 | / 3.29 | / 15.51 | / 0.23 to 0.30% | / 2.02 | / 0.88 |
| 600 | / 3.69 | / 22.54 | / 0.42 to 1.03% | / 1.98 | / 0.88 |
| 800 | 52.94 / 7.17 | 1381.80 / 39.05 | 84.24 to 93.81% / 3.02 to 4.20% | 1.88 / 1.73 | 0.87 / 0.79 |
| 1,200 | / 684.01 | / 1245.34 | / 96.91 to 100.00% | / 1.31 | / 0.55 |

- **Flagged noisy after three attempts, which by the rule leaves the rate out:** after, without a window, one to three runs at 100, 200, 400, 1,150 and 1,200; before, with a window, one to three at 100, 200 and 400. All runs at 100 are within both limits, so before answers 100 with a window if they count. So are those at 1,200 without a window after, but at 1,150 one run has 1.02% degraded.
- **The next rate up fails on the degraded share, never on p99:** 1.25% at 650 before without a window, 1.03% at 600 after with one.
- **Against 0.4.0**, in turns at 1,100 requests/s without a window, on M6's bundle b7ff0634dd7b, which has 64 numbers too (`bench-results/fast/since-0.4.0/versions-1100.md`):

  | | p50, ms | p99, ms | Degraded | CPU, gateway | CPU, shards |
  |---|---:|---:|---:|---:|---:|
  | 0.4.0 | 3.19 | 15.74 | 0.17 to 0.67% | 0.87 | 1.12 |
  | after | 2.33 | 9.68 | 0.03 to 0.18% | 1.03 | 0.69 |

- **A third of the requests at 1,100 never reach the ranker,** 33.3 to 33.4%: their customer has no history, or, for at most 0.4% of all, it was not read in time. At 550 with a window, where each request is followed by an event of its customer, they are 4.6 to 4.7% (`recserve_arm_requests_total` in the `.metrics` of the runs).
- **What it costs:** the vectors of a shard take 31% more memory with 64 numbers and 27% with 256, and a swap to another bundle of 1,000,000 made-up items takes 4.9 s where it took 3.6, the middle of five (`experiments/big-swap/million.sh`, `bench-results/fast/swap-1m.txt`, D211).
- **The hour matters on a shared VM:** after had 16.2 ms at 1,100 in the sweep and 9.7 some hours later beside 0.4.0. So compare what ran in turns, or one sweep after the other.
- Before and after ran one after the other. In turns at 400 requests/s, where a noisy neighbour hits both, p99 fell from 14.4 to 5.4 ms (D210, D211, `bench-results/fast/changes/`).

**With vectors of 256 numbers** the same VM answers 1,050 without a window and 400 with one, where it answered 400 and 150. `build.py` gives Video_Games 256 for better lists, by its table of ALS settings, and 64 to every catalog that the table does not name, such as a shop's own. The shards hold four times as many numbers, and the events, the items and the builder are the same. [The record of 2026-12-24](#the-ranker-of-trees-in-serving-2026-12-24) is of 256 numbers, so these figures go on from it: 7b2683044be4 without a window and 952e6f3e1e62 with one, `bench-results/fast/serving/256/`. No run is flagged noisy.

| Requests/s | p50, ms | p99, ms | Degraded | CPU, gateway | CPU, shards |
|---|---:|---:|---:|---:|---:|
| **No stream window** | | | | | |
| 100 | 6.10 / 3.85 | 9.15 / 6.10 | 0% / 0% | 3.37 / 2.45 | 4.44 / 2.39 |
| 200 | 5.30 / 3.40 | 10.24 / 5.71 | 0.01 to 0.05% / 0.00 to 0.01% | 2.83 / 1.99 | 3.25 / 2.01 |
| 400 | 5.79 / 2.68 | 24.46 / 5.29 | 0.16 to 0.78% / 0% | 2.52 / 1.49 | 2.54 / 1.28 |
| 450 | 6.35 / | 27.73 / | 0.67 to 1.64% / | 2.35 / | 2.35 / |
| 500 | 9.27 / | 44.57 / | 4.51 to 6.89% / | 2.38 / | 2.58 / |
| 600 | 9.20 / | 46.93 / | 7.66 to 8.49% / | 2.18 / | 2.07 / |
| 800 | 16.34 / 3.29 | 65.47 / 14.90 | 20.60 to 25.57% / 0.15 to 0.24% | 1.88 / 1.25 | 1.57 / 1.24 |
| 1,000 | / 3.19 | / 15.80 | / 0.24 to 0.45% | / 1.07 | / 1.04 |
| 1,050 | / 3.95 | / 18.98 | / 0.42 to 0.67% | / 1.05 | / 1.06 |
| 1,100 | / 4.52 | / 22.29 | / 0.41 to 1.13% | / 1.06 | / 1.09 |
| 1,200 | 25.20 / 4.53 | 100.30 / 22.57 | 54.24 to 61.78% / 0.80 to 1.44% | 1.29 / 0.98 | 0.89 / 0.99 |
| **A window of 14 days, an event after each** | | | | | |
| 100 | 6.70 / 4.09 | 11.04 / 6.49 | 0.00 to 0.03% / 0% | 4.66 / 3.47 | 5.06 / 2.42 |
| 150 | 6.32 / | 14.99 / | 0.02 to 0.30% / | 4.29 / | 4.46 / |
| 200 | 9.25 / 3.84 | 31.61 / 8.10 | 0.21 to 1.68% / 0.00 to 0.03% | 4.20 / 3.02 | 5.29 / 2.14 |
| 400 | 24.28 / 3.53 | 106.21 / 17.08 | 21.13 to 38.06% / 0.11 to 0.37% | 2.99 / 2.35 | 2.77 / 1.42 |
| 450 | / 6.15 | / 29.29 | / 0.71 to 2.71% | / 2.38 | / 1.70 |
| 500 | / 6.42 | / 31.31 | / 2.06 to 3.76% | / 2.23 | / 1.57 |
| 600 | / 8.12 | / 40.38 | / 2.92 to 5.86% | / 2.00 | / 1.38 |
| 800 | / 20.44 | / 166.18 | / 31.81 to 39.44% | / 1.67 | / 1.11 |

### The ranker of trees on new data (2026-12-25)

**Lists of new items hold 20.1% more of what the customers go on to buy at two Amazon categories that this project had not read, and 13.0% more at the supermarket X5, for customers of whom nothing had been read.** At the grocery Ta-Feng it is 16.5% more, but its orders had been read before, so it could only refuse. The ranker is 300 small trees that read three more features, where it was a weighted sum (D160 to D162). By a rule registered before the run (D164): `rankers.py confirm`, before by the builder and the gateway of 44d18aa and after by those of e0b7800. The builder of now gives the same bundles, 12 of 12 that were tried. At Amazon a request is an event of the test file whose customer had one in the 365 days before, with bundles built every 28 days; at a shop it is a customer who buys in the file's last 28 days, asked for at their start, a mean over three seeds.

| Right items among ten, all customers | Requests | Before | After | Change | 95%, over the customers |
|---|---:|---:|---:|---:|---|
| new items, Amazon, both | 618,967 | 0.0195 | 0.0234 | +20.1% | +18.6% to +21.6% |
| new items, X5 | 18,969 | 0.6891 | 0.7784 | +13.0% | +12.2% to +13.8% |
| new items, Ta-Feng | 13,255 | 0.2225 | 0.2591 | +16.5% | +14.1% to +18.8% |
| `own` 5, X5 | 18,969 | 2.3401 | 2.4212 | +3.5% | +3.2% to +3.7% |
| `own` 5, Ta-Feng | 13,255 | 0.6623 | 0.7335 | +10.7% | +9.9% to +11.6% |
| `own` "auto", X5 | 18,969 | 3.0331 | 3.0732 | +1.3% | +1.0% to +1.6% |
| `own` "auto", Ta-Feng | 13,255 | 0.7962 | 0.9441 | +18.6% | +17.6% to +19.6% |

- **The rule for the ranker holds in every part.** Customers with one order and with several gain in each of the four sets (`bench-results/rankers/confirm.md`). `own` 5 was counted in the same run and is in no line of the rule.
- **A good simple list of a customer's own items does as well at Ta-Feng and slightly better at X5.** Added after the result and in no rule (`own-lists.md`, `confirm-posthoc.md`). The list goes by the times bought × the item's repurchase share: (customers who bought it at two or more times + 10 × the shop's share) / (customers who bought it + 10), the shop's share being the first of these counts summed over all items / the second summed over all items. Of equals the one that more customers bought in the last 14 days comes first. Against it "auto" has 1.1% fewer right items at X5 (0.7% to 1.5% fewer), and at Ta-Feng 0.9% more, which may be chance (-0.3% to +2.1%). Against the times bought alone, of equals the latest, it has 4.0% more at X5 (3.6% to 4.4%) and 14.8% more at Ta-Feng (13.3% to 16.3%). Against implicit's BM25 with bought items allowed it has 16.1% (15.4% to 16.8%) and 16.3% more (14.8% to 17.8%). The best sellers of 14 days, the same ten for everybody and with bought items allowed, have 1.8871 at X5 and 0.3411 at Ta-Feng. The right items themselves, and those of them new to the customer:

  | All customers | `own` "auto" | Times bought × repurchase share | Times bought | BM25 |
  |---|---:|---:|---:|---:|
  | X5 | 3.0732, 0.1515 new | 3.1070, 0.0308 new | 2.9543, 0.0308 new | 2.6470 |
  | Ta-Feng | 0.9441, 0.1004 new | 0.9359, 0.0284 new | 0.8223, 0.0284 new | 0.8121 |

- **The strongest list that was tried** lets older purchases count less, with settings chosen on the 28 days before: 3.1533 at X5, where "auto" has 2.5% fewer (2.1% to 2.9% fewer), and 0.9418 at Ta-Feng, level with it. At the three shops that chose the ranker, which flatters "auto", it is above this list by 2.5% (`uci`), 5.3% (`cosmetics`) and 5.5% (`electronics`).

- **Of new items alone recserve is level with the best simple list at Amazon, and behind BM25 at X5 and Ta-Feng.** Counted afterwards and in no rule (`own-lists.md`), without `own`: the same requests, each answered with the best sellers, with implicit's BM25 between items, or with a BM25 that weighs a customer's recent purchases and the items' recent sales more (D268), all without what the customer had. Amazon's are reviews taken as orders, and only the next one counts. Its two categories had no part in the choice of the method. All customers ([how to count each figure again](../bench-results/rankers/first-table.md)):

  | New items | recserve | Best sellers | BM25 | BM25, recent weighed more | recserve over the best sellers | over BM25 | over BM25, recent weighed more |
  |---|---:|---:|---:|---:|---|---|---|
  | Amazon, both | 0.0234 | 0.0145 | 0.0191 | 0.0233 | +61.2% (+57.3% to +65.4%) | +22.6% (+20.4% to +25.0%) | +0.4% (-1.2% to +2.1%) |
  | Cell_Phones_and_Accessories | 0.0305 | 0.0189 | 0.0219 | 0.0290 | +61.5% (+56.2% to +67.0%) | +39.0% (+35.3% to +42.9%) | +5.0% (+2.7% to +7.3%) |
  | Patio_Lawn_and_Garden | 0.0192 | 0.0119 | 0.0174 | 0.0199 | +61.0% (+55.4% to +66.8%) | +10.2% (+7.4% to +13.3%) | -3.6% (-5.8% to -1.3%) |
  | X5 | 0.7784 | 0.7654 | 0.8143 | 0.7799 | +1.7% (+0.8% to +2.6%) | -4.4% (-5.2% to -3.6%) | -0.2% (-1.1% to +0.7%) |
  | Ta-Feng | 0.2591 | 0.2240 | 0.3188 | 0.2996 | +15.7% (+13.0% to +18.4%) | -18.7% (-21.1% to -16.3%) | -13.5% (-15.5% to -11.5%) |

  The lead over the best sellers at Amazon holds for customers with one order and with several. Patio_Lawn_and_Garden's customers with one order get more from either BM25: recserve has 9.7% fewer right items than the first (3.6% to 15.2% fewer) and 6.8% fewer than the second (1.0% to 12.2% fewer). The ranker before, with 0.6891 at X5, was below the best sellers there.
- **The days of the best sellers are chosen on the 28 days before each period,** from 3 to 28 and beyond if an end is taken. With 14 days, as a stranger gets from the gateway, they had 0.0135 at Amazon, and recserve 73.2% more (69.1% to 77.5%). At Ta-Feng 14 is chosen. At X5 2 days are, and find less on the judged days than 14, 0.7496, so the table has 14 there.
- **BM25 stands here with 36 settings at the two shops and 18 at Amazon,** where it had six before, and the 28 days before each period choose among them. The six ended too early: the one taken was nearly always the last, which has the least B. Its empty places get the best sellers of the days chosen; with those of 14 days BM25 had 0.0187 at Amazon, and recserve 25.4% more (23.1% to 27.9%). With the six settings alone it had 0.0155 there, 0.7662 and 0.2362 at the shops, and 2.6217 with bought items allowed at X5.
- New items are those that the customer never had, but for customers with more than 500 lines: the gateway reads their newest 500, so an older item can count as new.
- Offline, on reviews taken as purchases at Amazon. Only an A/B test shows what it is for your users.
- A build that tries two settings of ALS was the second step of the rule. It was not confirmed and is not in recserve ([D164](DECISIONS.md#d164-the-ranker-of-trees-and-the-settings-of-als-that-a-build-tries-on-two-more-categories-x5s-other-customers-and-ta-feng-registered-before-the-run)).

### The ranker of trees in serving (2026-12-24)

With the ranker of trees (D160) one 4-vCPU VM answers 200 requests/s without a stream window, and 100 with one and an event after each request, as it does with the linear ranker before. The same rates cost more CPU and time, and above them the new ranker falls behind sooner.

By [The ranker of trees in serving](BENCHMARK_PROTOCOL.md#the-ranker-of-trees-in-serving-d160), written before the runs that count. Before is 44d18aa, after the merged branch, each with Video_Games bundles of its own builder (`bench-results/rankers/serving/{replay,stream}-{before,after}/`, the tables in `sweep.md`). All four sweeps ran on one boot of one cloud VM (Intel Xeon @ 2.10GHz, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.5, Docker 29.10.2, cgroup v1). The programs were built on the VM and put in the base images of the repository's Dockerfile, since the containers of a build had no network there.

p99 is that of the run in the middle, degraded the lowest and the highest of the three runs, CPU the gateway's for one recommendation.

| Requests/s | p50, ms | p99, ms | Degraded | CPU, ms |
|---|---:|---:|---:|---:|
| **No stream window** | before / after | before / after | before / after | before / after |
| 100 | 6.6 / 6.8 | 12.7 / 10.8 | 0.05 to 0.45% / 0% | 2.87 / 3.75 |
| 200 | 5.4 / 6.4 | 12.9 / 15.6 | 0.04 to 0.13% / 0.07 to 0.08% | 1.93 / 2.99 |
| 250 | / 7.7 | / 25.6 | / 0.82 to 1.03% | / 2.95 |
| 400 | 5.2 / 7.2 | 19.1 / 28.2 | 0.27 to 1.004% / 0.99 to 2.62% | 1.33 / 2.51 |
| 800 | 6.6 / 19.0 | 26.8 / 72.6 | 4.2 to 6.4% / 27 to 33% | 0.95 / 1.81 |
| **A window of 14 days, an event after each** | | | | |
| 50 | 6.1 / 8.7 | 10.3 / 14.3 | 0 to 0.03% / 0 to 0.03% | 4.11 / 6.67 |
| 100 | 6.0 / 8.6 | 11.7 / 19.6 | 0.03 to 0.07% / 0.10 to 0.18% | 3.46 / 5.60 |
| 200 | 6.1 / 14.0 | 20.4 / 61.3 | 0.65 to 1.77% / 6.0 to 16.0% | 2.61 / 4.36 |
| 400 | 8.5 / 30.8 | 35.7 / 188.3 | 5.7 to 32.9% / 58 to 68% | 1.77 / 2.86 |

- **Headlines by the rule, which leaves out a rate with a run flagged noisy after three attempts:** without a window 50 before and 200 after, with one none on either side. Before, two runs at 100 and one at 200 are flagged; with a window one at 50 and two at 100 before, and the same numbers after. Each of these runs is valid and within both limits, and a noisy neighbour makes a run slower, not faster, so the lead reads the rates without the flags.
- **550 requests/s, M6's headline, does not come back on this VM with either ranker.** At 400 the four replicas take 3.5 ms of CPU a recommendation before and 2.9 after, where they took 1.1 in M6. What of that is the VM and what the code and the bundle since November was not looked into.

### Items to buy again (2026-12-24)

These figures are of the linear ranker, before the trees; those with the trees are in [the ranker of trees on new data](#the-ranker-of-trees-on-new-data-2026-12-25).

What `own` "auto" does (D190, D191), checked once on two shops that had no part in the choice, by a rule registered before their data were read (D194): `again.py confirm` at 79c943b, `bench-results/again/confirm.md`. One request for each customer who buys in the file's last 28 days and had bought before them, at their start. Right is every item bought in them. The mean over three seeds, 95% intervals over the customers. X5 is one customer in 20 of a supermarket chain's loyalty card, Ta-Feng a grocery.

| | Requests | `own` 5 | "auto" | BM25 | "auto" less `own` 5 | "auto" over BM25 | Right new items, `own` 5 and "auto" |
|---|---:|---:|---:|---:|---|---|---|
| X5 | 18,968 | 2.3263 | 3.0175 | 2.5786 | +0.6912 (+0.6740 to +0.7085) | +17.0% (+16.4% to +17.7%) | 0.4140, 0.1323 |
| Ta-Feng | 13,255 | 0.6623 | 0.7962 | 0.8121 | +0.1339 (+0.1228 to +0.1454) | -2.0% (-3.3% to -0.7%) | 0.1307, 0.0649 |

- **The rule holds in every part.** It asked for no more than 3% below BM25 on X5 and for nothing on Ta-Feng, where "auto" is below it.
- **BM25 can do better at X5.** Added 2026-12-25: its six settings ended too early, and with 30 more (`bench-results/rankers/own-lists.md`) it has 2.6208, with "auto" 15.1% above it. The rule would hold with that too. On Ta-Feng the same setting is taken again.
- **Most places go to items bought before:** 8 or more of the ten in 86.0% of the answers on X5 and in 45.5% on Ta-Feng.
- On the three shops whose earlier periods chose the change it had 1.01 to 1.51 times the right items of `own` 5 (`gateway.md`, D193), and with a bundle 28 days old nothing over it on `electronics` (`late.md`).
- Offline. A customer may have bought these items without being shown them, which only an A/B test tells.

### How often items are bought together (2026-12-24)

What D150 does: the ranker reads how often a candidate was bought close to each of the customer's last ten items, where it read the best place that the candidate has in their lists, and the lines of one order count as bought together. Checked once on two Amazon categories and a grocery, Ta-Feng, that this project had not read, by a rule registered before they were downloaded (D153), with the builder and the gateway of e1d94c5 for before, which have the changes of [A bundle of every order](#a-bundle-of-every-order-2026-12-23) and are the candidate of 0.5.0 in [the comparison on three shops](#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24). `together.py confirm` asks as `bundle_age.py confirm` does for that section: 14 months of Amazon and two of Ta-Feng, a mean over three seeds, 95% intervals over the customers, with ALS's vectors (`bench-results/together/confirm.md` and `confirm-ta-feng.md`):

| Bundle | Requests | Before | After | Change | 95% |
|---|---|---:|---:|---:|---|
| built anew every 28 days | Amazon, both | 0.0197 | 0.0233 | +18.4% | +16.5% to +20.3% |
| | Office_Products | 0.0179 | 0.0203 | +13.3% | +10.6% to +16.0% |
| | Arts_Crafts_and_Sewing | 0.0214 | 0.0263 | +22.7% | +20.1% to +25.3% |
| | both, customers with one line in the past year | 0.0142 | 0.0153 | +7.6% | +3.8% to +11.4% |
| | both, with more than 20 lines | 0.0246 | 0.0311 | +26.6% | +20.0% to +33.0% |
| | Ta-Feng | 0.0298 | 0.0300 | +0.6% | -0.1% to +1.3% |
| | Ta-Feng, with more than 20 lines | 0.0253 | 0.0252 | -0.2% | -1.2% to +0.7% |
| kept from the first day on | Amazon, both | 0.0134 | 0.0159 | +18.6% | +16.8% to +20.5% |
| | both, customers with one line in the past year | 0.0123 | 0.0129 | +5.0% | +1.4% to +8.5% |
| | both, items first sold since the oldest file | 0.0220 | 0.0298 | +35.7% | +30.7% to +40.8% |
| | Ta-Feng | 0.0269 | 0.0273 | +1.3% | +0.5% to +2.0% |

- **The rule holds in every part.** At Ta-Feng it asked for no loss alone, and with bundles built anew a gain is not shown there: in the first 28 days +3.0% (+1.7% to +4.3%), after them -0.7% (-1.6% to +0.1%).
- **Customers with one line gain least at Amazon,** those with the longest histories most. At Ta-Feng, where two thirds of the requests are of customers with more than 20 lines, those gain nothing.
- **An item that the bundle does not hold is in no list,** before or after. At Amazon that was 45% of the requests with the kept bundle and 17% with those built every 28 days, at Ta-Feng 6% and 4%. The same requests found their item in 2.3% and 1.6% of the answers at Amazon, built anew and kept, and in 3.0% and 2.7% at Ta-Feng.
- On the seven data sets that chose the change, bundles built anew gave 13.5% to 26.5% more on four Amazon categories, 6.4% on `cosmetics`, and nothing certain on `electronics` and UCI Online Retail II (`bench-results/together/table.md`). Through the gateways themselves the figures of four of them are close to these (`musical-instruments.md`, `shops.md`). D150 has what else was tried.
- Offline, on reviews taken as purchases at Amazon. Only an A/B test shows what it is for your users.

### A sequence model, Gorse, implicit and the best sellers on three shops' orders (2026-12-24)

By [the registration](registration/shop-comparison.md) and [its amendments](registration/shop-comparison-amendments.md), read once at 61afdf7 (`bench-results/shops/result.md`; the choice of settings in `validation.md`, the read in `test-reads.log`). Every system gets a shop's orders before a cut and names ten items for each customer who buys in the 28 days from it. Right is an item that the customer bought then and never before. Each system had six settings, the best sellers one, and the one with the most right items among customers with several orders in the 28 days before was taken, shop by shop. recserve, the sequence model, Gorse and implicit's ALS ran three times, and a customer's right items are the mean of the three. Intervals are 95% over customers, 10,000 draws.

| Shop | Terms, read on 2026-12-23 | Cut | Customers with several orders, with one, with none |
|---|---|---|---|
| Gifts, [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (Chen, 2012, doi 10.24432/C5CG6D) | "This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license." | 2011-10-28 | 1,221; 188; 184 |
| [Cosmetics](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop), [REES46](https://rees46.com) | "You can use this dataset for free. Just mention the source of it" | 2020-02-01 | 4,345; 3,371; 17,347 |
| [Electronics](https://www.kaggle.com/datasets/mkechinov/ecommerce-purchase-history-from-electronics-store), [REES46](https://rees46.com) | "You can use this dataset for free. Just mention the source of it" | 2020-10-24 | 4,568; 5,313; 39,941 |

**The sequence model is not recommended and ALS stays the default.** seqrec-lab's SASRec, at 0299953, took the place of recserve 0.3.0's ALS vectors. The counts, the best sellers and the ranker stayed. Its right items over those with ALS, each with its chosen setting:

| Customers with | Gifts | Cosmetics | Electronics |
|---|---:|---:|---:|
| several orders | 0.955 (0.912 to 0.998) | 0.895 (0.856 to 0.935) | 1.031 (0.931 to 1.151) |
| one order | 0.948 (0.865 to 1.032) | 1.025 (0.973 to 1.080) | 0.971 (0.861 to 1.095) |

- The rule: recommended if on two shops the ratio is at least 1.10 with its interval above 1, and on none the interval lies below 1; not recommended if on two shops the interval ends below 1.10; both by customers with several orders. The gifts and the cosmetics meet the second.
- On the cosmetics and the electronics alone the rule says undecided. It is given because sequence models and BM25 had been scored on a part of the gifts' test period before, by somebody who did not know this comparison. No version of recserve had been.
- Against recserve with README.md's settings the model had 1.087 times the right items on the cosmetics among customers with one order (1.022 to 1.155), and 1.007 times among those with several (0.957 to 1.060).

**Right items for each customer,** with several orders, then with one. README.md gives the last row and the best sellers for customers with several orders and 100 items, which is ten times these:

| | Gifts | Cosmetics | Electronics |
|---|---:|---:|---:|
| recserve 0.3.0, README.md's settings | 0.6033, 0.7128 | 0.2572, 0.2522 | 0.0541, 0.0418 |
| recserve 0.3.0, the best of six ALS settings | 0.6033, 0.7128 | 0.2895, 0.2674 | 0.0541, 0.0418 |
| that with a sequence model in place of ALS | 0.5763, 0.6755 | 0.2589, 0.2740 | 0.0558, 0.0406 |
| Gorse 0.5.11 | 0.4685, 0.7961 | 0.2866, 0.2883 | 0.0452, 0.0325 |
| implicit 0.7.3, BM25 | 0.4259, 0.7340 | 0.2157, 0.2338 | 0.0431, 0.0318 |
| implicit 0.7.3, ALS | 0.4917, 0.7926 | 0.2329, 0.2393 | 0.0459, 0.0354 |
| best sellers of 14 days | 0.5815, 0.7447 | 0.2308, 0.2278 | 0.0458, 0.0418 |
| recserve 0.4.0, README.md's settings | 0.5992, 0.7057 | 0.2582, 0.2518 | 0.0544, 0.0415 |
| a candidate of recserve 0.5.0, README.md's settings | 0.7578, 0.8493 | 0.2644, 0.2737 | 0.0552, 0.0437 |

**Where another system had more than recserve 0.3.0,** with an interval that excludes 0:

- Gorse on the cosmetics, against the chosen setting: 0.0210 more with one order (0.0026 to 0.0387). Against README.md's setting: 0.0294 more with several (0.0149 to 0.0443) and 0.0362 with one (0.0160 to 0.0559).
- The best sellers never. But no difference from recserve with README.md's settings is shown on the gifts with several orders, 1.038 times (0.962 to 1.123), and on the electronics with one, 1.000 (0.918 to 1.092). On the cosmetics it is 1.114 with several (1.071 to 1.162) and 1.107 with one (1.064 to 1.151), and on the electronics with several 1.183 (1.083 to 1.301).
- With bought items allowed and counted, where recserve gives them 5 of the 10 places (`own` 5): implicit's BM25 on the gifts, 0.3041 more with several orders (0.2072 to 0.4019) and 0.4043 with one (0.1844 to 0.6383), and on the cosmetics, 0.0374 (0.0104 to 0.0648) and 0.0491 (0.0240 to 0.0746). implicit's ALS on the gifts, 0.1540 (0.0541 to 0.2563) and 0.4770 (0.2695 to 0.6897).

**With bought items allowed and counted,** with several orders, then with one. recserve ran with `own` 5, as registered, which keeps five of the ten places for them. A shop can choose another number, and no other was measured. Gorse ran once:

| | Gifts | Cosmetics | Electronics |
|---|---:|---:|---:|
| recserve 0.3.0, the best of six ALS settings | 1.9154, 1.1489 | 0.7435, 0.4970 | 0.1451, 0.0706 |
| that with a sequence model in place of ALS | 1.8695, 1.1684 | 0.7272, 0.5119 | 0.1465, 0.0715 |
| Gorse 0.5.11 | 1.5839, 1.0904 | 0.4357, 0.3563 | 0.0455, 0.0324 |
| implicit 0.7.3, BM25 | 2.2195, 1.5532 | 0.7809, 0.5461 | 0.1432, 0.0631 |
| implicit 0.7.3, ALS | 2.0693, 1.6259 | 0.5584, 0.3894 | 0.1033, 0.0568 |
| best sellers of 14 days | 1.1106, 0.8883 | 0.3335, 0.2569 | 0.0528, 0.0446 |

**implicit may be stronger than it stands here.** Added 2026-12-25. Each setting that was taken for it lies at an edge of the six that were tried, for customers with several orders, who chose it, and for those with one, who are shown the same:

- BM25: the fewest neighbours at the gifts, 20 (setting 1), and the least B at the cosmetics and the electronics, 0.2 (setting 6).
- ALS: the least alpha at the gifts, 1 (setting 2), and the fewest factors at the cosmetics and the electronics, 64 (setting 3), where 128 found no more.

With more settings BM25 found 6% to 35% more new items at X5, Ta-Feng and two Amazon categories, and more than recserve at the first two ([figures](#the-ranker-of-trees-on-new-data-2026-12-25)). So the lead over it here, at the gifts with several orders, the cosmetics and the electronics, may be smaller than the tables say, or none. The comparison was registered and does not run again.

**Later versions against 0.3.0,** all with README.md's settings, the difference in right items and the ratio. They enter no rule.

| Version | Customers with | Gifts | Cosmetics | Electronics |
|---|---|---|---|---|
| 0.4.0 | several orders | -0.0041 (-0.0123 to 0.0041); 0.993 (0.980 to 1.007) | +0.0009 (-0.0012 to 0.0030); 1.004 (0.996 to 1.012) | +0.0002 (-0.0004 to 0.0009); 1.004 (0.992 to 1.017) |
| 0.4.0 | one order | -0.0071 (-0.0284 to 0.0142); 0.990 (0.959 to 1.020) | -0.0004 (-0.0027 to 0.0018); 0.998 (0.989 to 1.007) | -0.0003 (-0.0008 to 0.0003); 0.994 (0.981 to 1.006) |
| the candidate of 0.5.0 | several orders | +0.1545 (0.1133 to 0.1966); 1.256 (1.184 to 1.337) | +0.0072 (-0.0007 to 0.0152); 1.028 (0.997 to 1.060) | +0.0011 (-0.0025 to 0.0046); 1.020 (0.956 to 1.089) |
| the candidate of 0.5.0 | one order | +0.1365 (0.0089 to 0.2713); 1.192 (1.012 to 1.412) | +0.0216 (0.0114 to 0.0317); 1.085 (1.044 to 1.128) | +0.0019 (-0.0010 to 0.0049); 1.047 (0.977 to 1.123) |

- 0.4.0 shows no difference on any shop. It was measured at a0093b9, before its release. The code at c191bc8 names the same ten items in the same order for every customer of the period on which the settings were chosen, on all three shops.
- The candidate, the files of tree 760ea30 (e1d94c5), was chosen with earlier days of these three shops, all before the 28 days on which the settings were chosen. That flatters it. Its ranker is the weighted sum from before the trees (D160). Gorse had more than it on the cosmetics with several orders, by 0.0222 (0.0086 to 0.0364).

**Seconds from the orders to the last answer,** the longest of the main table's runs, on 4 CPUs.

| | Gifts | Cosmetics | Electronics |
|---|---:|---:|---:|
| recserve 0.3.0, README.md's settings | 34 | 126 | 82 |
| recserve 0.3.0, the best of six ALS settings | 34 | 297 | 82 |
| that with a sequence model in place of ALS | 49 | 259 | 165 |
| its training before, on an RTX 4090 | 222 | 606 | 216 |
| Gorse 0.5.11 | 307 | 1,061 | 5,210 |
| implicit 0.7.3, BM25 | 1 | 22 | 10 |
| implicit 0.7.3, ALS | 3 | 31 | 22 |
| best sellers of 14 days | under 1 | 6 | 3 |

Gorse's seconds hold more than one round of its work. On the electronics its setting needs the pipeline twice: Gorse searches the settings of its matrix factorization at the end of a run and uses what it found in the next. Of the 5,210 seconds 1,762 went into the first lists, 226 into the search, 2,589 into the second lists and 594 into asking for the answers. This one run answers for settings 1 to 4. On the other two shops the pipeline ran once, for settings 5 and 6, and asking took most of the time: 721 seconds on the cosmetics and 275 on the gifts.

**Beside the figures:**

- Gorse and implicit had orders alone, as recserve had. Gorse's ranker learns from views without a purchase, which orders do not hold, so a shop that sends its views may get more from it.
- A customer without an order gets the best sellers from every system, and the same right items. On the electronics Gorse's chosen setting falls back on what its template names and has 0.0040 where the others have 0.0598.
- recserve leaves out a customer's latest 500 events within 365 days. On the gifts bought items took 3.3% of its places with ALS and 1.0% with the sequence model, and count as wrong. On the other two shops there were none.
- On the cosmetics recserve's chosen setting, 256 factors with a regularization of 0.01 and an alpha of 100, had 1.125 times the right items of README.md's (1.081 to 1.171). On the other two README.md's was the chosen one. The registration asks for two shops before the default is changed.
- The program was started once and stopped at no fault. Gorse was started four times a shop and no start was repeated. A second script that shares no code with the program counted the right items again and came to the same.
- **Commits.** The numbers here, in the registration, in its amendments and in `bench-results/shops` are those of branches that are kept: `pm-rs-c1` for the comparison, `pm-rs-a2` for a0093b9 and e1d94c5, and seqrec-lab's `pm-sq-r10` for 0299953. On main the same changes have others.
- **Limits.** Offline, four weeks of each shop: the customers may have bought these items without being shown them. The gifts' customers are often traders who order many lines.

To repeat the period on which the settings were chosen, check out the branch `pm-rs-c1`, since `recserve` is the version of the checkout and that branch holds 0.3.0. Then from `tools/bundle`, with WORK a directory outside the repository and after `make build`; `cosmetics` and `electronics` go in the place of `uci`, and Gorse's own commands are in [the registration](registration/shop-comparison.md#12-commands):

```bash
uv run --locked --with openpyxl==3.1.5 python shops.py prepare WORK uci valid    # downloads the orders
uv run --locked python shops.py run WORK uci valid recserve --setting 1          # one system with one setting; seed 1
uv run --locked python shops.py table WORK uci valid OUT.md
```

The test period has been read, and `shops.py test` refuses to read it again. The sequence model's trainings are those of `shops_train.py`, and `bench-results/shops/exports.sha256` names what came of them.

### A power cut and a full disk (2026-12-24)

What an outage of the whole host costs the stack of `deploy/compose.yaml`, with Kafka and Valkey on an ext4 file system of their own on one 4-vCPU cloud VM (`bench-results/outages/rounds.txt`). `scripts/outage.py cut` stops that file system at once with all that it has not written, under 40 events a second and a change of the items out of stock every 0.3 s, and starts the stack on what is left. `scripts/outage.py full` fills it for 25 s, in which Kafka restarts, and makes room. Nobody helps after either. Before is the file of e94559e, in some rounds with an earlier script of the same steps and 30 s of load, and after the one with D180 to D182.

| | Before | After |
|---|---|---|
| Power cut: the stack came back by itself | 0 of 9 | 8 of 8, ready after 1 s |
| Events that Kafka had confirmed and lacked | all of the 20 or 30 s of load, 9 of 9 | those of the last 0.03 to 1.44 s |
| Events that the histories lacked | those of the last 0.68 to 0.90 s, after a mend by hand | those of the last 0.48 to 0.96 s |
| Changes of the items out of stock that were lost | those of the last 0.59 to 0.63 s | those of the last 0.33 to 0.39 s |
| Full disk: the events topic was still there | 0 of 5 | 3 of 3, no event answered 202 missing |

What Kafka's writes to the disk each second cost `/v1/events` (`flush.txt`), three runs each in turns, one event a request:

| Requests a second | p99 without | p99 with |
|---|---|---|
| 500 | 2.1, 3.3, 3.7 ms | 2.6, 2.5, 3.2 ms |
| 6,000 | 6.9, 8.3, 9.3 ms | 10.0, 9.7, 10.1 ms |
| the most the VM took | 12,715, 9,348, 9,596 a second | 11,753, 11,855, 8,849 a second |

Valkey alone, beside a program that calls `fsync` (`valkey.txt`), did not start after 7 of 9 cuts before and started after 9 of 9 with D180. On a disk held to 1 MB a second, cut during a rewrite of the file, it started after 6 of 6, and lacked the last 8 s, by which that disk was behind. It is one VM and its virtual disk: a disk that takes longer for an `fsync` pays more for the writes each second.

### A bundle of every order (2026-12-23)

What D140 and D145 do together: a user vector of length 1, no rerank for diversity, and a bundle made of the whole export once its ranker has learned. Checked once on two Amazon categories that this project had not read, by a rule registered before they were downloaded (D146), with the builder and the gateway of a0093b9 for before. `bundle_age.py confirm` gives the gateway every event of 14 months in time order and asks it for ten items just before each event of a customer with one in the 365 days before. An answer is right if it holds the event's item. 146,012 requests of 30,384 customers, a mean over three seeds, 95% intervals over the customers, with ALS's vectors (`bench-results/bundle-age/confirm.md`):

| Bundle | Requests | Before | After | Change | 95% |
|---|---|---:|---:|---:|---|
| built anew every 28 days | all | 0.0241 | 0.0311 | +28.9% | +26.1% to +31.7% |
| | Baby_Products | 0.0189 | 0.0254 | +34.4% | +30.0% to +38.9% |
| | Industrial_and_Scientific | 0.0316 | 0.0392 | +24.3% | +20.8% to +27.8% |
| | items first sold since the oldest file | 0.0353 | 0.0500 | +41.7% | +37.4% to +46.1% |
| kept from the first day on | all | 0.0175 | 0.0183 | +4.9% | +2.9% to +6.8% |
| | the first 168 days | 0.0183 | 0.0193 | +6.0% | +3.4% to +8.6% |
| | after them | 0.0164 | 0.0170 | +3.2% | +0.4% to +6.0% |
| | items first sold since the oldest file | 0.0317 | 0.0282 | -11.0% | -15.9% to -6.3% |

- **The rule holds in every part.** The last row is in no part of it, and holds two opposite results. Looked at afterwards, a kept bundle finds the items that were new when it was built 20.0% less often than before at Industrial_and_Scientific (-24.8% to -15.2%) and 19.4% more often at Baby_Products (+7.4% to +31.9%). Built anew, both find them more often, by 23.2% and 81.4% (`bench-results/bundle-age/posthoc.md`). D147 has the cause.
- **The gain is uneven.** With bundles built anew, customers with one line in the past year got 4.5% more (-0.6% to +9.7%), with two to five 11.4%, and with more than twenty 92.8%. The last are 1,077 customers with 21,210 of the requests.
- **Building anew matters more than the change.** The same requests found their item in 3.1% of the answers of bundles built every 28 days and in 1.8% of those of the kept one. By then 71,069 of them were for an item that the kept bundle does not hold.
- On the five data sets that chose the change it gave 2.7% to 21.7% more with bundles built anew and 3.6% to 20.6% with bundles kept (`bench-results/bundle-age/table.md`). There and in D145 stand the halves by themselves, the ages of a bundle, and what else was tried.
- The item page of `/v1/similar` gets more from it as well, on the periods that chose its list: p@10 0.1382 for 0.1268 at UCI Online Retail II and 0.0041 for 0.0035 on Musical_Instruments (`bench-results/pages/choice-d145.md`).
- Offline, on reviews taken as purchases, with customers and items of five reviews or more. Only an A/B test shows what it is for your users.

### Customers with one order (2026-12-23)

What a user vector of length 1 and the end of the rerank for diversity (D140) do to the lists, on earlier periods of 28 days of three shops: every customer who buys in a period is asked for at its start, `k` 10, and an item is right if the customer buys it in the period and never had it before. The change was tried on the periods T, and F was read once after it. Right items a customer, T and F of UCI Online Retail II together, nine periods, with 95% intervals over 10,000 draws of the customers (`bench-results/short-histories/periods.md`):

| Customers with | Requests | Before | Length 1 alone | Both | Difference, both less before | Best sellers | implicit's ALS |
|---|---:|---:|---:|---:|---|---:|---:|
| one order | 998 | 0.644 | 0.730 | 0.873 | 0.229 (0.178 to 0.279) | 0.601 | 0.851 |
| several orders | 6,038 | 0.649 | 0.660 | 0.706 | 0.057 (0.041 to 0.073) | 0.492 | 0.533 |

- On the shops for electronics and for cosmetics the difference is 0.002 (-0.000 to 0.005) and 0.003 (-0.004 to 0.010) for customers with one order, and 0.004 (0.002 to 0.007) and 0.003 (-0.006 to 0.012) for the others, over their three and two periods, those that found the cause included. There the best sellers are as good as any list.
- The items of a list are more alike, and all lists together hold more different items. Whether customers miss the variety, offline counts do not say.
- D140 has the cause, what would have refuted it, each part's figures by group of periods and how many things were tried. Not in 0.4.0.
- **The check on two Amazon categories failed** (D141, `bench-results/short-histories/amazon.md`), with one bundle served for 14 months: Video_Games +3.4% (0.7% to 6.0%) and Musical_Instruments -7.2% (-11.0% to -3.6%) right items, both together -2.0% (-4.3% to 0.3%), where the rule allowed no interval below -3% and no category below 0. Asked afterwards, the loss is all on items that were first sold after the vectors were made. With the vectors of every order the next check passed: [A bundle of every order](#a-bundle-of-every-order-2026-12-23).

### Places for items without a sale, explored (2026-12-23)

An exploration and no confirmed result: it was not registered, covers two months of one shop, and ran without a gateway. `make bench-new-items` (`bench-results/new-items/explore.md`) asks at the start of each week for every customer of UCI Online Retail II with a purchase in the week and one in the year before. An item-to-item list by the cosine of the items' buyers, with the best sellers of 14 days behind it, stands for the gateway's ten items. Then the last one or two places go to items without a sale so far: those whose descriptions are nearest to the customer's own items'. The new items offered are those that will sell for the first time in the rest of the month, which no shop can know, so the figures flatter them. Right is what the customer buys in the week and did not have.

| | April 2010, 738 requests | June 2010, 889 requests |
|---|---:|---:|
| New items among the purchases new to their customer | 1.2% | 0.6% |
| Right at the tenth place | 4.3% | 5.2% |
| Right with a new item there, by description | 2.6% | 0.6% |
| by the known items nearest to it by description | 0.4% | 0.2% |
| any new item, on average | 0.7% | 0.2% |
| Hits of the ten places lost, 1 place given by description | 2.6% | 6.9% |
| 2 places given | 7.9% | 13.2% |

New items are about 1% of the first purchases, and each place given to one costs hits. That a new item sells because it is shown, the reason to show it, does not appear in such a count: it takes an A/B test. None was built (D114).

### Best sellers by events and by customers (2026-12-23)

By D107, registered at 91043ea before its one run, `make bench-sellers` at cdd9266 (`bench-results/sellers/result.md`; a first run had stopped on a fault of the script before any figure). Each customer whose first event of all lies in a week is asked for at that event's time, and what they have events on in the seven days from it on is right. One list holds the ten items with the most events of the 14 days before, the other the ten that the most customers have events on.

| Data | New customers | Right items by events | by customers | p@10 by events | by customers | difference, 95% interval |
|---|---:|---:|---:|---:|---:|---|
| RetailRocket's clicks, 14 weeks | 993,046 | 12,127 | 12,832 | 0.00122 | 0.00129 | 0.00007 (0.00006 to 0.00008) |
| Online Retail II, 86 weeks | 3,624 | 3,257 | 3,272 | 0.0899 | 0.0903 | 0.0004 (-0.0005 to 0.0014) |

- The rule asked for no loss on either, so a customer without a history gets the count by customers. On the clicks it names 5.8% more right items; on the shop no difference is shown.
- One visitor's part: at the start of the weeks, 24 of the site's 140 places went to an item that would not be there without its most active visitor, and 2 do now. Of the shop's 860 it was 148 and is 78, where one customer less moves an item behind the next.
- Returning customers, on bundles without a stream window, whose ranker is trained on `popular.npy`: over 4,009 customer weeks of the shop p@10 is 0.0582 with the list by customers and 0.0578 with that by events, 0.0004 more (-0.0002 to 0.0009). With a stream window their candidates and the ranker's features count events as before.
- A new visitor of the site mostly looks at one item, so the p@10 of any list is low there.
- The gateway answers with these lists: `make bench-pages STEP=check`, whose reference now counts customers and goes on beyond the first 100 (D105), sent it D099's 2,039 new customers and 116,364 item pages, and each answer was the same.

### Item pages that five customers stand behind (2026-12-31)

By D415, registered at 0f98a00 before its runs, whose records are in `bench-results/pages/`. An item page shows what at least five customers bought with the asked item, while at least five bought the asked one without it, and best sellers after that. The page of before read the co-occurrence table and the item vectors.

**What a page tells about one customer** (`people-attack.md`). Somebody knows of one purchase and looks at that item's page. Of its ten items these were there because of the known customer's own orders: how many of them the customer had bought, less how many without the orders of a twentieth of the customers, this one among them:

| Buyers of the item | Online Retail II, a year, before | now | Cosmetics, 10,000 orders, before | now | Made up, 1,000 customers, long tail, before | now |
|---|---:|---:|---:|---:|---:|---:|
| 1 | +6.81 | +0.12 | +7.28 | +0.00 | +3.62 | +0.05 |
| 2 | +3.98 | +0.10 | +4.63 | -0.00 | +2.31 | +0.01 |
| 3 to 5 | +2.35 | +0.07 | +2.66 | -0.00 | +1.62 | +0.07 |
| 6 to 20 | +0.89 | +1.35 | +1.17 | +0.08 | +0.67 | +0.15 |
| 21 or more | +0.11 | +0.26 | +0.35 | +0.25 | +0.23 | +0.22 |

- At all 12 shops an item with one buyer gave away 3.08 to 7.66 of ten, and 0.00 to 0.12 now.
- **At the wholesaler an item with 6 buyers or more tells more than before,** since hundreds of pairs hold the rule there and one customer more moves an item into the first ten. To count a pair's customers in whole fives hides most of that and was tried (`people-order.md`). It kept 97% of p@10 at the whole shop and 94% at the one of 2,000 orders, and the line written before was 95% at both. So the exact number stays.
- On the pages of items with 10 to 20 buyers a known buyer had bought 43.6% of the items that are no best sellers, the mean of the public shops, and 45.2% at the made-up ones. If at most half of the item's buyers were let behind a pair, it would be 39.7% and 39.1%. That is under the 10 points at which this cap would have been taken.

**What a page finds** (`people-confirm.md`), as in the section below and on its confirming periods, so post hoc. p@10, with 95% intervals:

| | Online Retail II, 2,514 customers | Musical_Instruments, 3,595 | Online Retail II cut to 2,000 orders, 503 |
|---|---:|---:|---:|
| the best sellers | 0.0977 | 0.0031 | 0.0908 |
| the page of 0.5.0 | 0.1375 | 0.0038 | 0.1275 |
| **the page now** | 0.1601 | 0.0041 | 0.1332 |
| less 0.5.0's | 0.0226 (0.0204 to 0.0248) | 0.0003 (-0.0003 to 0.0010) | 0.0057 (-0.0014 to 0.0126) |
| less the best sellers' | 0.0624 (0.0587 to 0.0660) | 0.0010 (0.0005 to 0.0015) | 0.0424 (0.0353 to 0.0496) |

- The page got better at the shop since a pair now counts the customers who bought both at any time. Within the table's five places the choice periods had 1.340 times the best sellers' p@10 over the two data sets, and at any time 1.504 (`people-choice.md`).
- For the next purchase the page is level with the best sellers, asked after the rest was known (`people-next.md`). One item of a customer's order is asked, and what they buy at their next purchase of another item within 28 days is right: over 979 customers p@10 is 0.0747 against 0.0760, a difference of -0.0013 (-0.0077 to 0.0053). The page of 0.5.0 has 0.0530.
- **Few items of a small shop have a row** (`people-rows.md`). With 2,000 orders 63% of the pages had one at Online Retail II, by purchases, 7% at the cosmetics shop and none at the electronics shop. With 10,000 it was 32% and 3% at the last two. The other pages are best sellers alone.
- The gateway's answers are those measured, on 23,266 item pages of three weeks and one span.

#### A second reader's figures

Somebody who had no part in the work counted again on 2026-12-31, with a program of their own that is not in this repository. In 567,000 places of `similar.npy` and on 152,000 pages of a gateway, 85,000 of them while bundles were swapped, they found no pair that the rule forbids. The figures of this part are theirs. They say, as the first table above, how many of a page's ten items are there because of one known buyer's orders:

| Shop | Pages | on average | on the worst page |
|---|---|---:|---:|
| Online Retail II, a year | items with 6 to 20 buyers | 1.3 | 7 |
| Online Retail II, cut to 2,000 orders, three draws | items with 6 to 20 buyers | 1.2 to 1.3 | 8 to 10 |
| Cosmetics, cut to 10,000 orders | items with 6 to 20 buyers | 0.08 | 5 |
| Cosmetics, every order | items with 6 to 20 buyers | 0.15 | 6 |
| Cosmetics, every order | items with 21 to 40 buyers | 0.37 | 7 |

- **An average hides single customers.** With 2,000 orders of the wholesaler about three in ten customers had bought an item whose page showed five or more items because of them.
- **The best sellers of a small shop are one customer's now and then.** At a wholesaler with 700 orders they looked at the pages of the rare items of those who had ordered in the last 14 days. Of ten items 2.74 were this customer's, and 1.74 without their orders. The worst page had 7 more. All of these were best sellers.
- **They tell which products were bought together.** At three shops of about 1,000 orders, each cut from the wholesaler, 22 of 166 orders of several products brought two or more of their products together onto the page of an item that had nothing to do with them. Of the 99 items that came in 97 were of that order.
- **Nine addresses are enough to test 60 products at once.** Four ordered the asked item with all 60 and five the asked item alone. The item's list then held all 30 that its one buyer had bought, and none of the other 30. That was tried for one item, among 2,000 orders of the wholesaler, with a bundle and a gateway. Another try here, with the table of the build alone, came out the same (D415).

### An item page and a first visit (2026-12-23)

By D099, registered at cc174bc before any run: `make bench-pages`, STEP=choice at 5ec5775 and STEP=confirm once at 3e63352 (`bench-results/pages/choice.md` and `confirm.md`). The item page's gain is for what is bought together on one day: for what the shop's customers bought next the best sellers did better (post hoc, below). An earlier run of STEP=choice, at b783a89, asked the shop the wrong question by a defect of the script; its table is `choice-first-run.md`, and the choice came out the same. Each period has a bundle built on every event before it, and each request reads the events before its own time. An interval is over customers, each counted once.

**The item page,** as it was before 0.6.0 ([now](#item-pages-that-five-customers-stand-behind-2026-12-31)). At the shop, a British wholesaler whose orders hold many items, each item of a customer's first day in the week on which they buy two or more different items is asked, and the day's other items are right. At Musical_Instruments, whose customers review one item at a time, the next item is right. p@10 on the confirming periods, with 95% intervals:

| Ranked by | Shop, 2,514 customers | less the best sellers' | Musical_Instruments, 3,595 customers | less the best sellers' |
|---|---:|---|---:|---|
| the state's pairs | 0.1104 | 0.0130 (0.0092 to 0.0166) | 0.0029 | -0.0002 (-0.0009 to 0.0005) |
| **the bundle's table** | 0.1250 | 0.0276 (0.0237 to 0.0315) | 0.0033 | 0.0002 (-0.0005 to 0.0008) |
| the state's pairs, corrected for sales | 0.0964 | -0.0010 (-0.0054 to 0.0032) | 0.0027 | -0.0004 (-0.0011 to 0.0003) |
| the table, corrected for sales | 0.1111 | 0.0137 (0.0095 to 0.0178) | 0.0026 | -0.0005 (-0.0012 to 0.0001) |
| the item vectors | 0.1172 | 0.0198 (0.0152 to 0.0242) | 0.0018 | -0.0013 (-0.0019 to -0.0007) |
| a blend of the last three | 0.1278 | 0.0303 (0.0257 to 0.0349) | 0.0032 | 0.0001 (-0.0007 to 0.0009) |
| the best sellers of 14 days | 0.0975 | | 0.0031 | |

- The choice periods, all earlier, took the table, and it alone was judged. It holds the criterion by the shop, so `/v1/similar` answers with it (D100). On Musical_Instruments it shows no gain.
- On the shop's items new to the customer, with those they had excluded from every list, the table has 0.0822 and the best sellers 0.0616.
- The blend is 0.0028 above the table on the shop. It was not chosen, and it would need the state and a vector search for every request.
- The table pairs the items of one order, and the stream state does not (D059, point 2), which is the likely cause of the state's lower figure on a shop whose orders hold many items.
- The gateway's answers are those measured: `make bench-pages STEP=check` sent it the 116,364 asked items of the confirming periods that the bundles know, every other one with the customer's earlier items excluded, and the 2,039 strangers, and each list was the same.
- At 200 requests/s for 15 s after 5 s of warm-up, twice, on a 4-vCPU VM that also held the load generator, one gateway with its cache off and the last Musical_Instruments bundle, 21,488 items, answered `/v1/similar` with p99 2.6 and 2.5 ms and `/v1/recommend` with 3.5 and 3.7 ms. 6% of the item pages needed a vector search.

Post hoc, asked once the result was known (`make bench-pages-posthoc`, `bench-results/pages/posthoc.md`), on the shop's confirming weeks, with 95% intervals over the weeks and the customers in them:

- For the next purchase the best sellers win. One item of a customer's order is asked, and what they buy at their next purchase of another item within 28 days is right: over 979 customers the table has p@10 0.0503 against 0.0765, a difference of -0.0261 (-0.0330 to -0.0167), behind in each of the 15 weeks. The first run of STEP=choice, which asked this, had 0.0496 against 0.0634.
- The gain shrinks as the list grows. For the day's other items it is 0.0613 at `k` 5 (0.0526 to 0.0660), 0.0276 at 10 (0.0210 to 0.0316) and 0.0063 at 20 (0.0011 to 0.0096). At 20 the table led in 10 of the 15 weeks, and with each customer week counted alike the interval holds 0: 0.0031 (-0.0010 to 0.0075).

**The first visit.** Each customer whose first event lies in a period is asked for at that event's time, and what they buy in the seven days from it is right:

| Answer | Shop, 14 days, 816 customers | less the earlier answer's | Shop, 7 days | less | Musical_Instruments, 14 days, 1,223 customers | less |
|---|---:|---|---:|---|---:|---|
| the best sellers in the ranker's order, then MMR's, as before | 0.0576 | | 0.0550 | | 0.0081 | |
| the best sellers through MMR | 0.0850 | 0.0275 (0.0216 to 0.0333) | 0.0842 | 0.0292 (0.0233 to 0.0353) | 0.0068 | -0.0013 (-0.0025 to -0.0002) |
| **the best sellers in plain order** | 0.0888 | 0.0312 (0.0239 to 0.0387) | 0.0864 | 0.0314 (0.0240 to 0.0390) | 0.0089 | 0.0008 (-0.0003 to 0.0020) |

- The plain order holds the registered rule and is the answer since D101. With 14 days it led in 14 of the shop's 15 weeks and tied in one.
- The ranker's order cost more than MMR's: without the ranker alone, 0.0275 of the 0.0312 come back on the shop.

### Own places on a wholesale shop (2026-12-22)

By D093, registered at df17f36 before its one run, `make bench-own` at 33e4b4e (`bench-results/own/result.md`; the trial on the following year, known before, in `trial.md`). For each of four weeks of 2010 a bundle is built on what a British wholesale shop sold before it, and a gateway answers each customer who buys in the week and has bought before, at the week's start, with 0, 3, 5, 7 and 10 of 10 places for own items (D092).

**The criterion holds.** At 5 of 10, p@10 is 2.74 times that at 0, where 2 were asked, the lower end of its interval 2.51, where above 1.5 was asked, and the hits on new items are 0.57 of those at 0, where 0.5 were asked. Pooled over 1,285 customer weeks of 986 customers, with 95% intervals over customers:

| own of 10 | p@10 | of it own items | of it new items | recall@10 |
|---:|---|---:|---:|---|
| 0 | 0.0626 (0.0569 to 0.0684) | 0.0010 | 0.0616 | 0.0295 (0.0261 to 0.0331) |
| 3 | 0.1356 (0.1287 to 0.1427) | 0.0889 | 0.0466 | 0.1093 (0.0988 to 0.1207) |
| 5 | 0.1714 (0.1627 to 0.1802) | 0.1364 | 0.0349 | 0.1367 (0.1245 to 0.1498) |
| 7 | 0.2003 (0.1901 to 0.2111) | 0.1764 | 0.0239 | 0.1594 (0.1458 to 0.1741) |
| 10 | 0.2330 (0.2204 to 0.2459) | 0.2325 | 0.0005 | 0.1807 (0.1661 to 0.1962) |

| The week from | Customers | p@10 at 0 | at 5 | The ratio, 95% interval | Hits on new items, at 5 over at 0 |
|---|---:|---:|---:|---|---:|
| 2010-06-25 | 275 | 0.0604 | 0.1785 | 2.96 (2.50 to 3.54) | 0.61 |
| 2010-08-13 | 210 | 0.0476 | 0.1829 | 3.84 (3.17 to 4.79) | 0.64 |
| 2010-10-01 | 318 | 0.0799 | 0.1667 | 2.09 (1.79 to 2.47) | 0.57 |
| 2010-11-19 | 482 | 0.0589 | 0.1654 | 2.81 (2.48 to 3.20) | 0.52 |

- Each further place for an own item adds to p@10 and takes from the hits on new items: 3 of 10 keep 0.76 of those, 7 keep 0.39. No mixture is best on both, and a shop chooses by what its page is for.
- Own items were short for 32 customer weeks of 1,285 at 5 of 10 and for 71 at 10; their places went to the pipeline's items.
- At 0 of 10 a hit on an own item, 0.0010, is one the customer bought before the latest 500 events that a request reads.

Post hoc, asked once the result was known (`make bench-own-posthoc`, `bench-results/own/posthoc.md`), with 95% intervals over customers:

- The gain comes from the own items. 5 own places filled up with the best sellers of the last 14 days that the customer has not bought give a p@10 of 0.1685 against 0.1714 with the pipeline's items, a difference of 0.0029 (-0.0006 to 0.0063): on this shop the pipeline's half is not shown to beat a best-seller list.
- It is smaller for customers with little history: 1.83 times (1.54 to 2.21) with one earlier order, 2.10 (1.87 to 2.38) with one to three, an order being a time at which the customer bought.
- Over all 13,766 customer weeks with a history, a purchase in the week or not, p@10 is 0.0160 against 0.0058.
- The hits on new items fall because the list keeps ten places. With `k` 15 and `own` 5 the ten items of the answer without `own` all stay, by property 2 (SPEC §7).

### R3, freshness under load, Valkey recovery and G14 B in compose (2026-12-18)

Every step ran on one boot of one 4-vCPU cloud VM. Both correctness gates pass; the headlines are off 250, scan 150 and live 50 recommend requests/s, live held at 50 by one run flagged noisy at 100; freshness passes, its highest p99 11.369 ms against the rule's 1 s; and F3 fails at 78c9064 and passes at bdce0d3.

By [Freshness under load and Valkey recovery](BENCHMARK_PROTOCOL.md#freshness-under-load-and-valkey-recovery-r3-d075), committed before any of its runs, and [Stream state at production cost](BENCHMARK_PROTOCOL.md#stream-state-at-production-cost-g14-b-d069) with its two amendments of 2026-12-18 (D075): the first, on the machine and the bundles, made before any run in compose, and the second, on the correctness gate, as the gate paragraph below states. Every step ran on one boot, bcf70d61, of one cloud VM of the type the second M7 set used (Intel Xeon @ 2.10GHz, 4 vCPU, MemTotal 16473144 kB, kernel 6.18.44, Go 1.27.4, Docker 29.9.3, cgroup v1; `bench-results/g14b/serving/env.txt`). The script's cgroup had no CPU quota (quota -1, period 100000, `cloud-bcf70d61.txt`), and no run of the grid or the profiles was throttled or run again for throttling. Three groups ran from one commit: off, B1, which keeps no state; scan, B1s8 with the state that counts and sorts at each read (`-stream-scan=true`); and live, B1s8 with the state kept ranked as events arrive (D070). The bundles built on the VM have M8's versions, B1 a8d9c526fb03 and B1s8 74ad6c83bf3c, with the same `items.ids`, `items.npy` and `user_encoder.onnx` by SHA-256 (`versions.txt`). The gates, the grid and the profiles ran at bdce0d3. The grid and the profiles used a noise reference of 616,216 ns per pass taken on that boot (`noise-reference-bcf70d61.json`); the gates take no noise baseline; F3 took its own reference on the same boot, 627,195 ns. Files: `bench-results/g14b/serving/` and `bench-results/r3/f3/`. Rates are recommend requests/s.

**Correctness gates: pass, both** (`gate/gate-live-bcf70d61.txt`, `gate/gate-scan-bcf70d61.txt`), at bdce0d3 with every stage budget off, as the amendment of 2026-12-18 to the gate has it; each file records the gateway's arguments, `-budget-history=0` to `-budget-ranker=0` among them. On the preload, after 2,000 writes and after a swap away and back, the gateway answered with the items, in order, that the pipeline in process gives, with a largest score difference of 0 in each phase. The first records, at 297290f with `-budget-history=5ms`, stay in `gate/297290f/`: live passed there, and scan failed at request 592 of the written phase, degraded with `history_unavailable`. The gate's amendment, which turns every stage budget off, was written after that failure and before the gates ran again at bdce0d3.

**Headlines (reading 1): off 250, scan 150, live 50**; live minus scan -100, live minus off -200 (`grid/table.md`, `grid/done`). Off and scan bisected; live met the condition at no grid rate, so 50 ran.

- off: the grid stopped at 1,200, where two of the three runs had p99 above 100 ms (273.49 and 108.69 ms). Its highest grid rate that meets the condition is 200. At 300 every run had more than 1% degraded (1.27, 2.13 and 1.04%); 250 meets it, with p99 16.35, 14.43 and 14.46 ms and 0.25, 0.16 and 0.16% degraded.
- scan: the grid stopped at 800, where every run had p99 above 100 ms (197.87, 188.73 and 147.22 ms). Its highest grid rate that meets the condition is 100; at 200 two runs had more than 1% degraded (1.32 and 2.73%). 150 meets it, with p99 17.13, 23.53 and 21.65 ms and 0.16, 0.58 and 0.48% degraded.
- live: the grid stopped at 1,200, where 1200-live-1 is invalid. At 100 every run was valid with p99 ≤ 50 ms and at most 1% degraded, and 100-live-3 was flagged noisy after three attempts; at 200, 200-live-2 had 1.06% degraded; at 400 and 800 every run had more than 1%. 50 meets the condition, with p99 10.25, 10.14 and 9.48 ms and 0.00% degraded in each run.

**Freshness: the pass rule passes.** Every run of the grid has valid freshness: each path caught up within the 120 s, no read is missing and no clock step exceeded 1 ms (`Freshness valid` in the second table of `grid/table.md`). Over each group's valid, unflagged runs up to its headline, the highest of the runs' values:

| Group | Headline | Runs read | Path | p50, ms | p99, ms | max, ms | Predicted | Prediction |
|---|---:|---:|---|---:|---:|---:|---|---|
| off | 250 | 9 | ingest | 1.221 | 9.095 | 105.879 | p50 ≤ 10 ms, p99 ≤ 50 ms | held |
| scan | 150 | 6 | stream | 1.221 | 11.369 | 67.763 | p50 ≤ 5 ms, p99 ≤ 25 ms | held |
| scan | 150 | 6 | ingest | 1.526 | 9.095 | 67.763 | p50 ≤ 10 ms, p99 ≤ 50 ms | held |
| live | 50 | 3 | stream | 0.977 | 2.980 | 34.694 | p50 ≤ 5 ms, p99 ≤ 25 ms | held |
| live | 50 | 3 | ingest | 1.221 | 4.657 | 34.694 | p50 ≤ 10 ms, p99 ≤ 50 ms | held |

- The prediction that live's headline is above scan's: not held.
- Pass rule, every such run's p99 ≤ 1,000 ms on each of its paths: pass. Every headline is decided and each group has one.
- Above the headlines, where neither the predictions nor the rule apply, the stream path's p99 was 132.349, 165.436 and 132.349 ms in scan's runs at 800, and 84.703 and 67.763 ms in live's two valid runs at 1,200.

**Readings 2 to 4** at the grid's first four rates, as `benchsum g14b` printed them: medians over each group's three runs, with the lowest and highest in brackets.

| Rate | Gateway CPU per recommendation, ms: off | scan | live | p99, ms: off | scan | live |
|---:|---|---|---|---|---|---|
| 100 | 3.257 (3.211 to 3.423) | 5.475 (5.362 to 5.489) | 3.687 (3.470 to 4.131) | 10.29 (9.85 to 12.60) | 15.11 (13.57 to 15.36) | 10.52 (9.54 to 13.58) |
| 200 | 2.351 (2.275 to 2.627) | 4.077 (4.005 to 4.210) | 2.895 (2.798 to 3.053) | 13.52 (12.06 to 18.50) | 30.69 (25.90 to 40.37) | 18.09 (17.30 to 21.97) |
| 400 | 1.511 (1.491 to 1.541) | 2.760 (2.723 to 2.800) | 1.778 (1.740 to 1.800) | 31.54 (26.53 to 31.83) | 79.43 (68.87 to 91.06) | 34.64 (30.72 to 37.48) |
| 800 | 1.029 (0.988 to 1.068) | 1.887 (1.887 to 1.926) | 1.233 (1.225 to 1.236) | 45.42 (45.36 to 52.75) | 188.73 (147.22 to 197.87) | 59.09 (55.57 to 61.92) |

| Rate | Resident memory before load, live minus scan | Heap in use before load, live minus scan | Highest peak resident memory, off, scan and live | Kafka CPU per recommendation, medians, off, scan and live |
|---:|---:|---:|---|---|
| 100 | +91 MB | +131 MB | 387, 585 and 743 MB | 1.298, 1.491 and 1.359 ms |
| 200 | +103 MB | +135 MB | 392, 602 and 743 MB | 0.882, 1.104 and 1.116 ms |
| 400 | +55 MB | +76 MB | 402, 596 and 767 MB | 0.642, 0.643 and 0.694 ms |
| 800 | +83 MB | +92 MB | 407, 628 and 810 MB | 0.327, 0.311 and 0.330 ms |

- Reading 2, live against scan: not judged at any of the four rates, since "a run of scan or live is invalid, flagged or more than 1% degraded". At 100 that run is 100-live-3, flagged; at 200, 400 and 800 runs of both groups had more than 1% degraded.
- Reading 4, the replicas' check: at 100 no anomaly for any pair of groups; at 200, 400 and 800 not judged for any pair (a run more than 1% degraded).
- In every scan and live run no event taken was a duplicate or poison, and no record was left to read at the window's end.

**Invalid and flagged runs.** One run is invalid: 1200-live-1, "achieved 1183/s, below 99% of the target" (`problems` in `grid/1200-live-1.summary.json`), at the rate that stopped live's grid, above its headline. Two counted runs are flagged noisy, each at its third attempt: 100-live-3, the only run that kept live from meeting the condition at 100, and 400-live-3. The Attempt column of the second table gives each counted run's attempt under the noise rule.

**Profiles at 400** (`profile/`), outside the readings, both runs valid and unflagged: the scan run had 22.54% of its recommendations degraded and p99 71.12 ms, the live run 9.37% and 32.01 ms; gateway CPU per recommendation 2.712 ms scan and 1.750 ms live. In scan's profile `fresh.top` has 35.94% of the samples cumulative, `fresh.(*State).Row` 29.64% and `fresh.(*State).Popular` 15.51%; in live's, `fresh.(*State).First` has 8.90% and `fresh.(*ranking).top` 0.52%.

**F3 again: fail at 78c9064, pass at bdce0d3** (`bench-results/r3/f3/`: `faults.md` and `breaker.md` of each side). Valkey unavailable at 275 requests/s with the cache off, by the criteria of Faults amended for M7 and the second M7 set's readings of them, at 78c9064, the commit before D037's R3 revision (`main/`), and at bdce0d3, which holds it (`fix/`), their runs interleaved on boot bcf70d61. Each side's images were built from its commit (`images.txt`); the bundle is b7ff0634dd7b, M7's version (`env.txt` of each side).

| | 78c9064 | bdce0d3 |
|---|---|---|
| Verdict | fail: F3-run1 | pass |
| Runs, valid runs, attempts, invalid attempts | 3, 2, 7, 5 | 3, 3, 5, 2 |
| Recovery, s, with 5 allowed | 15 (run 1), 1 (run 3) | 0, 0, 1 |
| Healthy phase p99, ms | 7.57, 8.33 | 8.23, 9.00, 9.19 |
| Fault phase p99, ms | 2.51, 2.69 | 2.42, 2.68, 3.09 |
| Fault phase degraded | 99.9%, `history_unavailable` +99.9 points in each run | 99.9%, `history_unavailable` +99.9, +99.8 and +99.9 points |
| Breaker openings | 1 in each attempt | 0 in each attempt |
| Answers due in [150, 155 s) naming `history_unavailable`, reported | 182, 175; 188 in run 2's last attempt, invalid | 26, 27, 39 |
| Healthy 10 s windows that fail the recovery condition, of 51, reported | 0, 0; 0 in run 2's last attempt | 0, 4, 2 |

- At 78c9064, F3-run1 is valid and was not recovered within 5 s: it recovered in 15 s. F3-run3 passed, recovering in 1 s. F3-run2 has no valid attempt: each of its three attempts had a flagged noise baseline, as did the first attempts of runs 1 and 3. The verdict is "fail: F3-run1".
- The breaker opened once in each of the seven attempts at 78c9064, in the fault phase: at 90.514 s in F3-run1 and 90.507 s in F3-run3, both attributed to errors. At bdce0d3 it opened in none of the five attempts, and `fix/breaker.md` has no row.
- At bdce0d3 runs 1 and 2 counted at their first attempt and run 3 at its third, after two flagged noise baselines.
- The protocol predicted about 180 answers naming `history_unavailable` in [150, 155 s) in each run at 78c9064 and at most 30 at the fix; at the fix F3-run3 had 39, above that 30.
- No counted run on either side had an error, and outlier detection took no replica out in a healthy phase (ejections in [30, 90 s): 0).

### R1, a 1,000,000-item catalog on three rented machines (2026-12-12 and 13, UTC)

The gateway with two shards of two `annshard` replicas, HNSW (M 16, efConstruction 200, ef 400), the histories in its process and the cache off, served a synthetic catalog of 1,000,000 items (s1m) and one of 25,612 items (s26k) with the same users, home clusters and event times (D072), and Video_Games (vg) beside them as the real control, replaying each group's test split. Measured by [the protocol](BENCHMARK_PROTOCOL.md#scale-g19-r1-d073) and its amendment of 2026-12-12 (D074), both committed before any timed run, on three Runpod Secure Cloud pods of type cpu3c, 8 vCPUs and 16 GB, each in its own data centre: pod-1 in EU-NL-1 and pod-2 in EU-CZ-1 on AMD EPYC 9654, pod-3 in US-CA-2 on AMD EPYC 7713. Each machine cloned commit 4b06811, built its own data, checked the versions of s26k, s1m and s1m-v2 against `bench-results/r1/versions.txt` (all equal) and ran `make bench-scale STEP=all`, whose correctness gate passed and whose broken variant failed before its timed steps. Its summaries, records and the SHA-256 of its raw files are in `bench-results/r1/pod-<n>/`. The tables there and the comparison across machines, `bench-results/r1/pods.md`, were computed from the committed summaries by `benchsum` at 26a6281, whose only change from 4b06811 is the order in which it adds the replicas' CPU. Each machine also wrote its tables with the earlier tool, whose sum of the replicas' CPU depended on map order; that copy differs from these in that column: pod-1's in two cells, pod-2's in two and pod-3's in one.

A machine shares its host with tenants it cannot see, so each figure belongs to its machine and none is pooled. The protocol concludes only on ratios of two groups run on one machine in the same round, read against an A/A control (s26k-aa, s26k's bundle run a second time). The cgroup each machine's script ran in had no CPU quota (`cpu.max` max), so no run was throttled by it; a quota set above that cgroup would not be seen, and only the noise baseline can show other tenants' load. Of the 420 counted runs, two on pod-2, s1m's first run at 100 requests/s in the grid and its run in the first round of the bol.com check, counted at their second attempt after a flagged noise baseline.

Memory is given in MiB (2^20 bytes); the tables under `bench-results/r1` label it MB.

| Reading | pod-1 | pod-2 | pod-3 |
|---|---|---|---|
| bol.com check, 1,000 requests/s, ten rounds: s1m (p90 of the runs) | pass (2.48 to 2.51 ms) | pass (2.74 to 2.85 ms) | pass (4.68 to 6.45 ms) |
| The same, s26k | pass (2.46 to 2.49 ms) | pass (2.95 to 3.23 ms) | pass (6.05 to 7.30 ms) |
| The same, s1m-exact, exact search over s1m | fail: every run 100.00% degraded, p90 21.93 to 23.56 ms | fail: every run 100.00% degraded, p90 22.45 to 22.70 ms | fail: every run 100.00% degraded, p90 17.87 to 36.89 ms |
| Headline (p99 ≤ 50 ms, at most 1% degraded): s1m, s26k | 2,750 and 2,650 requests/s | 2,400 and 2,100 requests/s | 1,350 and 1,200 requests/s |
| Medians at 1,000 requests/s, s1m: gateway and replicas' CPU per recommendation; p90 and p99 | 1.204 and 1.536 ms; 2.50 and 3.53 ms | 1.254 and 1.729 ms; 2.79 and 4.67 ms | 1.774 and 2.565 ms; 4.95 and 10.81 ms |
| The same, s26k | 1.273 and 1.511 ms; 2.48 and 6.52 ms | 1.342 and 1.873 ms; 3.15 and 8.46 ms | 1.821 and 2.538 ms; 6.46 and 15.66 ms |
| s1m's resident memory before load, medians: gateway; each replica | 1,908 MiB; 468 to 470 MiB | 1,908 MiB; 469 MiB | 1,908 MiB; 415 to 453 MiB |
| s1m's largest peak (VmHWM): gateway; each replica | 3,701 MiB; 1,095 to 1,098 MiB | 3,704 MiB; 1,095 to 1,097 MiB | 3,702 MiB; 1,092 to 1,096 MiB |
| The gateway's largest peak in the swap run, which holds two versions (`swap/swaps.md`) | 4,738 MiB | 4,741 MiB | 4,343 MiB |
| A replica's HNSW build of a 500,000-item shard, one worker, in the swap run: s1m before load; s1m-v2 under 200 requests/s | 103 to 127 s; 116 to 123 s | 118 to 129 s; 134 to 142 s | 133 to 175 s; 160 to 213 s |
| Swap to s1m-v2 and back at 200 requests/s: prepare | 124.7 s and 1.8 s | 142.5 s and 2.0 s | 191.0 s and 2.8 s |
| The same: p99 and max over the windows that overlap a swap; over the others | 3.94 and 47.11 ms; 4.18 and 12.00 ms | 4.25 and 65.17 ms; 4.32 and 12.79 ms | 9.33 and 79.68 ms; 5.79 and 33.45 ms |

s1m-exact's responses degraded because exact search over 500,000 items a shard ran past the vector stage's budget: on the three machines, a mean of 99.60%, 99.43% and 99.98% of each run's responses report `vector_timeout`. It stands in for ETUDE's CPU deployment, which scores every item, as an analogy and not a reproduction. Every invalid grid run is at a rate above its group's headline: two of s1m's three runs at 3,600 requests/s on pod-1, all six of s1m's and s26k's at 3,600 on pod-2, and three of s1m's and one of s26k's at 2,400 on pod-3.

**Paired ratios at 1,000 requests/s, s1m over s26k** (reading 7): the median over the ten rounds, with its bootstrap interval, nominally 95%. Every machine compared all ten rounds in both pairs.

| Figure | pod-1 | pod-2 | pod-3 | Across the three |
|---|---|---|---|---|
| Gateway CPU per recommendation | 0.944 (0.939 to 0.948) | 0.935 (0.933 to 0.938) | 0.976 (0.958 to 0.983) | s1m lower |
| Replicas' CPU per recommendation | 1.017 (1.013 to 1.019) | 0.920 (0.916 to 0.937) | 1.005 (0.987 to 1.042) | no conclusion: on pod-3 the interval holds 1 and overlaps the A/A interval, 0.966 to 1.048 |
| p90 | 1.009 (1.006 to 1.012) | 0.891 (0.881 to 0.898) | 0.774 (0.733 to 0.821) | no conclusion: higher on one machine, lower on two |
| p99 | 0.556 (0.533 to 0.572) | 0.562 (0.546 to 0.578) | 0.678 (0.624 to 0.789) | s1m lower |

On pod-1 the A/A interval of the replicas' CPU, 0.993 to 0.997, does not hold 1. Why s1m's p99 is lower than s26k's at this rate is not established.

**Recall loss, in process and untimed** (on 147221b, in the container of the fit check, `bench-results/r1/recall/s1m.txt`; its code is unchanged at 4b06811): over the first 10,000 test events of s1m, HNSW over two shards at ef 400 against exact search has recall@10 0.99985 (95% interval 0.99975 to 0.99993), recall@100 0.99950 and recall@200 0.99923; at ef 100 and 200, recall@10 0.99910. The share of the pipeline's final top 10 that HNSW at ef 400 and exact search have in common is 0.99838 (0.99800 to 0.99873).

### G14 B, the stream state at production cost (2026-12-02)

Option B keeps the gateway's stream state ranked as events arrive (D070), where before each co-occurrence row read counted and sorted the item's pairs, and each popular list read counted and sorted the window's events unless it covered the same events as the last read with no event added since. Its reads equal the old state's item by item: on the real data, the reads at the times of Video_Games' 34,510 valid events, taken one at a time, were all equal, 190,935 rows (`bench-results/g14b/equality/`). The gateway keeps the old state with `-stream-scan` (scan) and B's by default (live). Measured by [the protocol](BENCHMARK_PROTOCOL.md#stream-state-at-production-cost-g14-b-d069), written before its runs, in process on one core of the owner's laptop (Intel Core Ultra 7 256V, WSL2), so not comparable with M8's cloud VM.

**The decision to go on** (profile runs on a6ae4a8 while the machine was not quiet, as the protocol's first amendment allows; estimates, `bench-results/g14b/before/profile-estimate/decision.md`). The state added about 1.482 ms to each iteration of the stream scenario (a request, then its event); half of that is 0.741 ms. `fresh.(*State).Popular` and `fresh.(*State).Row` took an estimated 1.194 ms of it, so B went on. The protocol's rule took their share of the samples under `recommend.(*Pipeline).Recommend`, which cannot be computed: the pipeline runs its sources in goroutines of their own, so the two functions are not under `Recommend` in a profile, and their samples exceeded `Recommend`'s (8.24 s against 4.46 s). An amendment written after the runs, which the PM accepted, divides their samples by the iterations instead. Taken as their share of all the S3 profiles' samples, 27.5%, times S3's mean, the part is 0.956 ms, also above 0.741 ms.

**Before B's code, ten counts** (a6ae4a8, in a quiet slot, `bench-results/g14b/before/`): an iteration of the stream scenario took 3.032 ms (2.951 to 3.171) with the state and 1.810 ms (1.744 to 1.950) without, a ceiling of 1.222 ms for B's gain; in the profile of one more invocation with the state, `Popular` and `Row` took 1.029 ms per iteration, 84% of it. These figures are reported apart and are not compared with the readings in process below.

**In process** (a9a27ea, one boot, ten counts of each state, `bench-results/g14b/micro/`). Medians, with the lowest and highest of the ten counts; a difference is stated only where the two ranges do not overlap.

| Benchmark | scan | live | Difference |
|---|---|---|---|
| Taking an event, ns | 1,680.5 (1,584 to 2,435) | 4,724.5 (4,544 to 5,384) | live higher |
| Popular list read that misses the kept list, µs | 248.7 (237.9 to 444.3) | 0.965 (0.916 to 1.016) | live lower |
| Co-occurrence rows of a request's seeds, µs | 789.6 (769.1 to 1,090.7) | 31.5 (30.1 to 34.2) | live lower |
| Window count, ns | 85.8 (83.3 to 105.5) | 96.1 (86.9 to 113.5) | none shown |
| Request through the pipeline, every tenth valid event, ms | 2.781 (2.750 to 2.826) | 1.826 (1.795 to 1.877) | live lower |
| Stream scenario, a request then its event, ms per iteration | 2.780 (2.756 to 2.875) | 1.779 (1.751 to 1.810) | live lower |
| Building B1s8's state from the train and valid splits, s | 1.344 (1.266 to 2.288) | 3.029 (2.853 to 5.334) | live higher |
| Heap the built state adds, MB | 127.85 | 211.85 (211.79 to 211.88) | live higher |

On B1, which keeps no state, a request through the pipeline takes 1.783 ms (1.745 to 1.941) and an iteration of the stream scenario 1.800 ms (1.787 to 1.841). Live's ranges overlap these, so no difference from B1 is shown; scan's lie above them. In the stream scenario every row live read came from its ranking, and 1 popular window in 3,451 was rebuilt rather than moved; in the pipeline, whose state also holds the events after each request's time, 0.195 of a request's 5.526 rows were counted as the old state counts them. Taking an event adds 373.45 B of heap per event live and 230.5 B scan; that figure includes the spare capacity of the slices grown while the events were taken, so it is not a steady cost per event, and the built state's heap is the one to compare for memory.

**In compose, in R3:** the correctness gates for live and for scan, each group's headline (off, scan, live), the gateway's CPU per recommendation, latency and memory at the grid's first four rates, and the profiles ran in [R3](#r3-freshness-under-load-valkey-recovery-and-g14-b-in-compose-2026-12-18), above, on a 4-vCPU cloud VM in place of this computer (the protocol's amendment of 2026-12-18, D075). The figures in process here are not compared with them.

### M7, seqrec-lab's bundle against the baseline (2026-11-28)

By [seqrec-lab's bundle against the baseline](BENCHMARK_PROTOCOL.md#seqrec-labs-bundle-against-the-baseline-m7-d056), as Video_Games' read 3 of [the registration](registration/m8-freshness.md) under its amendments "2026-11-15: Video_Games read 3" and "2026-11-28: Video_Games read 3 on the baseline as built on 2026-11-28". One run of `make bench-bundles VERSION=680d27400738 BUNDLE_B=data/bundle/acfe7625e64d` on 594612f (`m7/bundles-acfe7625e64d.md`), logged in `m8/test-reads.log` at 2026-11-28T11:52:20Z. The file records no environment; the run was on an Intel Core Ultra 7 256V under WSL2 (Ubuntu 24.04.5, kernel 6.18.58.1) with Go 1.27.4, ONNX Runtime 1.31.1 and GOMAXPROCS 4, and the test took 168.9 s. Bundle B, acfe7625e64d, is seqrec-lab's run sasrec-ce-video-games-gts-s2, the one D056 point 2 picks (validation NDCG@10 0.0282), exported as D064 records: 21,930 items of 256 dimensions and an ONNX user encoder, with no co-occurrence, popularity or ranker. The run also ran the baseline's conditions of Recommendation quality, each valid; as TASKS sets, their figures were not written, and go test printed none. Every Video_Games result is exploratory (the registration, section 11), this one too.

**Primary result: a difference on each metric.** On all 43,249 test events, bundle B's reference minus the baseline's, with paired bootstrap 95% intervals over events (1,000 resamples, seed 1). Each interval excludes 0; there is no pass or fail.

| | Recall@10 | Recall@20 | NDCG@10 |
|---|---:|---:|---:|
| B − baseline | +0.0188 [+0.0173, +0.0202] | +0.0263 [+0.0245, +0.0280] | +0.0103 [+0.0094, +0.0111] |

Each reference scores every item of its bundle on its encoder's vector for the request's history, with the history excluded. A target outside a bundle's items is a miss, and a request without a user vector gets an empty list: 8,378 requests under the baseline, 7,980 under B.

**Secondary readings**, not used to qualify the primary result: B − baseline in recall@10 on the events of each reading. Recall@20, NDCG@10 and each bundle's figures are in the file; every interval of the three readings excludes 0.

| Test events | Events | B − baseline, Recall@10 |
|---|---:|---:|
| target in B's items | 18,092 | +0.0450 [+0.0417, +0.0485] |
| target with a non-zero vector in the baseline | 17,091 | +0.0477 [+0.0440, +0.0514] |
| both | 15,425 | +0.0528 [+0.0488, +0.0570] |

**B's healthy pipeline**, described only: recall@10 0.0226, recall@20 0.0326, NDCG@10 0.0126, with no response degraded. Without co-occurrence, popularity or a ranker, its pipeline row is not compared with the baseline's.

**Training periods**, as the protocol states them: the baseline's item vectors come from recserve's train split, to 2021-08-11, its ranker from the valid split; seqrec-lab's weights from events at or before T_val = 1618224866975 (2021-04-12), with early stopping on validation targets in (T_val, T], and its vocabulary from the 5-core of events at or before T = 1649219168790 (2022-04-06), all of the 0-core file deduplicated by (user, item). **Histories** (`m7/histories.txt`, 2026-11-12, before any seqrec-lab bundle existed): a test event's history in recserve has a median of 5 events; the same user's events before it in seqrec-lab's data, deduplicated and in its vocabulary, a median of 3. They differ in 25,950 events (60.00%), each with fewer in seqrec-lab's data, and recserve's histories hold no repeated item.

**The baseline and the runs before the read.** The baseline is 680d27400738, built on an AMD Ryzen 9 9955HX3D from 8a2e1bc with the command TASKS gave to rebuild b7ff0634dd7b; its ALS item vectors and the files computed from them differ from b7ff0634dd7b's, and the read used its files as built and kept on 2026-11-28 (the amendment of that date). Its figures are 680d27400738's and are not compared with M7's on b7ff0634dd7b. From the amendment of 2026-11-15 that allowed read 3 to the read, these runs opened the Video_Games test file: `make data`'s checksums, the last on 2026-11-28 from 11:39:14Z to 11:39:29Z, when it downloaded the files for the read; three bundle builds on 2026-11-15 (a8d9c526fb03, 74ad6c83bf3c and d6d2691322ca) and the builds of the baseline on 2026-11-28; and M8's measurement of serving cost on 2026-11-15 (M8, stream state in serving), whose correctness gate (which also ran on its code before that code was committed) and load runs sent test events as recommendation requests and wrote them as events, whose gateway read the file for its earliest event time, and whose in-process benchmarks opened it through the real-data loader. None of these runs computed a quality metric on the test split, and none is a read of section 9 of the registration; the amendment of 2026-11-28 describes those of them before it. The export of seqrec-lab's run and a dry run of the export with random weights read the 0-core Video_Games file, its events after T included; they enter only the construction of seqrec-lab's split, whose T is the 0.9 quantile of all of the file's deduplicated times, and, besides checking the file's SHA-256, neither run computed anything else from them.

### M8, stream state in serving (2026-11-15)

By [Stream state in serving](BENCHMARK_PROTOCOL.md#stream-state-in-serving-m8-d062), every step on one boot, f730b1e7, of one VM (Intel Xeon @ 2.10GHz, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.4, Docker 29.9.2, cgroup v1; noise reference 711,611 ns per pass). Files: `bench-results/m8/serving/`. Rates are recommend requests/s. Commit 7e7639a, made after the protocol, changes only `BenchmarkRealStreamTake`, to keep the loaded data live between its two heap readings.

**Headline: 150 with the state, 300 without** (phase 2, all 12 runs valid, none noisy).

- Without the state the grid stopped at 1,200 (median p99 101.47 ms). 200 is its highest grid rate that meets the condition; 300 meets it, with p99 16.02 to 16.35 ms and 0.35 to 0.41% degraded, and 350 does not, with 1.19 to 1.59%.
- With the state the grid stopped at 800 (median p99 319.11 ms). 100 is its highest grid rate that meets the condition; 150 meets it, with p99 19.48 to 23.68 ms and 0.17 to 0.96% degraded.

**Phase 1**, three runs per group and rate, all 24 valid and none noisy (`phase1/table.md`), medians for the ratios:

| Rate | p99 off, ms | p99 on, ms | Degraded off | Degraded on | Gateway CPU per recommendation, on over off | Resident memory before load, on minus off |
|---:|---|---|---|---|---|---:|
| 100 | 9.66 to 10.68 | 15.50 to 17.82 | 0.00 to 0.03% | 0.03 to 0.23% | 1.865 | +243 MB |
| 200 | 11.80 to 13.18 | 31.59 to 37.41 | 0.07 to 0.22% | 1.12 to 1.57% | 1.790 | +215 MB |
| 400 | 23.38 to 28.22 | 65.12 to 99.14 | 2.24 to 6.00% | 10.63 to 25.51% | 1.827 | +246 MB |
| 800 | 44.79 to 47.94 | 287.57 to 627.01 | 32.26 to 39.82% | 76.75 to 78.25% | 1.906 | +232 MB |

- Kafka's CPU per recommendation, on over off, is 1.445, 1.254, 1.023 and 0.922; heap in use before load is 222 to 274 MB higher.
- The gateway keeps the state at 100 on this setup: each on run is valid and unflagged, with p99 ≤ 50 ms and at most 1% degraded. 200 does not show it (1.12 to 1.57% degraded), and at 400 and 800 each on run misses both conditions.
- At 100 the replicas' CPU per call is higher with the state in every run, in ranges that do not overlap on either shard (shard 0: 2.9488 to 3.0249 ms off, 3.0398 to 3.1123 ms on; shard 1: 3.0167 to 3.0869 ms off, 3.0981 to 3.1864 ms on), although the second replicas asked per recommendation are 0.1740 to 0.1742 in every run. By the protocol this marks 100 as a measurement anomaly on both shards; its cause is not known. At 200, 400 and 800 a run has more than 1% degraded, so the reading is not judged.
- In every on run no event taken was a duplicate or poison and no record was left to read at the window's end. The gateway served 2.80 to 3.56 s after its container started in the off runs and 5.00 to 5.69 s in the on runs; its peak resident memory was 346 to 405 MB and 573 to 662 MB.

**Correctness gate: pass.** On the preload, after 2,000 writes and after a swap away and back, the gateway answered the requests of test events 0 to 999, 2,000 to 2,999 and 3,000 to 3,999 with the items, in order, that the pipeline in process gives, none degraded, with a largest score difference of 0 (`gate/gate-f730b1e7.txt`).

**Micro-benchmarks** (ten counts each on one core, `micro/micro.md`): taking a valid event into the state takes 2,990.5 ns (2,795 to 3,820) and adds 230.5 B of heap; over every tenth valid event a request through the pipeline in process takes 2.383 ms (2.191 to 2.501) on B1 without the state and 4.639 ms (4.243 to 4.765) on B1s8 with it. Measured separately, a popular list read that misses the kept list takes a median of 0.413 ms and the co-occurrence rows of a request's seeds 1.384 ms (5.533 seeds on average).

**Swaps** (one run of the on group at 200, valid, not noisy, peak resident memory 890 MB, `swap/swap.md`): to B1s6, B1 and B1s8, prepare took 760, 690 and 4,055 ms and drain 1, 27 and 3 ms. Over the 7 windows of 1 s that overlap a swap the recommendations' p99 is 88.00 ms and their max 114.88 ms; over the other 143, 48.76 ms and 202.30 ms.

**Profiles at 400** (`profile/`), both runs in overload (6.49% off and 29.08% on degraded, p99 29.03 and 109.50 ms): gateway CPU per recommendation 1.643 ms off and 3.161 ms on; with the state `fresh.top` has 42.19% of the samples cumulative.

### M8 (2026-11-14 and 15)

By [the registration](registration/m8-freshness.md) and its amendment "2026-11-15: Video_Games read 2 stopped before any metric". Each read sends one request per test event through the pipeline in process, every stage budget off, MMR included; the references are computed without a request. The reads record no environment, and per-event ranks are not committed (D011); the end of each read's file gives the SHA-256 of each row's rank file.

**H1 confirmed.** On Musical_Instruments' 42,595 test events, S3's recall@10 is 0.0317 and F0's 0.0200. S3 − F0 is +0.0117, with a 95% interval over users of [+0.0096, +0.0137] and over events of [+0.0102, +0.0131]; the interval over users is above 0 (section 8). The SHA-256 of the rank files: F0 49588aab22c8ad3f094ae69325a8209bac3c198d6bb31034e40eb093ee72910d, S3 7cf93b94779ad5a76b93e0a389d0d2d4f6b1ca8871ad218557d6f05457d47c04.

**The conditions of section 7**, Musical_Instruments (MI) with a window of 30 days, Video_Games (VG) with 14; VG's rows are exploratory (section 11). Recall@10 of all test events (NDCG@10 and Recall@20 are in the reads' files):

| Row | MI Recall@10 | VG Recall@10 |
|---|---:|---:|
| F0, bundle frozen | 0.0200 | 0.0197 |
| S1, popularity from the stream | 0.0186 | 0.0247 |
| S2, S1 with co-occurrence from the stream | 0.0197 | 0.0298 |
| S3a, B1s6 (no recency features) with S2's sources | 0.0237 | 0.0431 |
| S3, B1s8 (recency features) with S2's sources | 0.0317 | 0.0375 |
| R7, bundle rebuilt every 7 days | 0.0242 | 0.0381 |
| R30, rebuilt every 30 days | 0.0231 | 0.0355 |
| popularity reference | 0.0155 | 0.0320 |

| Δ Recall@10 | MI mean, 95% CI over users | VG mean, 95% CI over users |
|---|---|---|
| S3 − F0 | +0.0117 [+0.0096, +0.0137] | +0.0178 [+0.0152, +0.0202] |
| S1 − F0 | -0.0014 [-0.0020, -0.0008] | +0.0050 [+0.0037, +0.0062] |
| S3 − S3a | +0.0081 [+0.0062, +0.0099] | -0.0057 [-0.0075, -0.0039] |
| S3 − R7 | +0.0075 [+0.0056, +0.0094] | -0.0006 [-0.0035, +0.0019] |
| S3 − R30 | +0.0086 [+0.0067, +0.0105] | +0.0019 [-0.0009, +0.0044] |

- In both categories S3 is above F0 with intervals above 0. The parts differ: the stream's popularity alone (S1 − F0) is -0.0014 on MI and +0.0050 on VG, and the two recency features (S3 − S3a) +0.0081 and -0.0057, each interval excluding 0.
- Against rebuilding, S3 beats R7 and R30 on MI, with intervals above 0, and does not on VG, where the intervals include 0. Rebuilt every 7 days is above the frozen bundle on both (R7 − F0 +0.0042 and +0.0184).
- Recall@10 by whether the event's item has a train event (MI 28,609 with and 13,986 without, VG 17,091 and 26,158; `read-*.md`): F0 is 0.0299 and 0.0000 on MI and 0.0499 and 0.0000 on VG; S3 is 0.0284 and 0.0386 on MI and 0.0105 and 0.0551 on VG, so on VG S3 is far below F0 where the item has a train event, and above it elsewhere. R7 is 0.0317 and 0.0089 on MI, 0.0557 and 0.0266 on VG.
- Read 1 (`read-1.md`): B1's healthy recall@10 is above B0's in both, 0.0200 against 0.0187 on MI and 0.0197 against 0.0181 on VG; on VG, B0 is b7ff0634dd7b and gives M7's healthy and reference recall@10 again, 0.0181 and 0.0043.

**Choices on valid (section 6).** The ALS settings and windows are in `bench-results/m8/<category>/` (`als-grid.txt`, `windows.txt`) and the bundles' versions at the top of each read's file: the window is 14 days for Video_Games (14 and 30 days tie at recall@10 0.0581, and 14 has the higher NDCG@10) and 30 for Musical_Instruments.

**Reads** (`bench-results/m8/test-reads.log`): Video_Games' read 1 at 868f9be (2026-11-14T22:01:40Z); its read 2, stopped by the kernel for memory before any metric, run again under the amendment at b1df253 (2026-11-15T00:37:15Z); Musical_Instruments' one read at 6bfdbab (02:36:09Z). Two tests before it and `TestRealDataStreamGolden` after it opened Musical_Instruments' test file through `loadRealData` for its earliest event time only; none sent a test event as a request. Between Video_Games' read 1 and the stopped read 2 a script read its test file's event times, and a temporary test outside the repository built the stream state from all three splits, the 43,249 test events included, to check golden stream inputs, printing no metric (the amendment).

**Validity (section 10).** A read that fails a condition stops before it writes its file, and each of the three counted reads wrote its file. The checks, at a5ff644 in `internal/recommend` (the two on-valid ones earlier, at d0eb293 for Video_Games and 6bfdbab for Musical_Instruments): no response of a condition is degraded and the forced conditions report their reasons exactly when forced; every test event is at or after 1658002729837; each request's window count equals a binary search of its item's sorted event times; Video_Games' read 2 repeats read 1's F0 and vector-reference ranks; on valid, the popularity reference equals fresh.py's for every window and B1's vector reference equals the grid script's.

### Exact search over the catalog served

`make bench-exact` (`bench-results/m8/exact-search.txt`): exact search over the 22,976 of the catalog's 25.6k items that have a vector (Amazon Reviews 2023 Video_Games, 5-core), at 256 dimensions, takes a median of 1.784 ms on one core of an Intel Xeon at 2.30 GHz, over ten runs of 2,000 searches that range from 1.663 to 1.890 ms. At this size neither HNSW nor sharding is needed; the shards in the load and fault runs exercise the mechanism.

On 2026-12-25, by the same benchmark on one core of an Intel Xeon at 2.10 GHz (`bench-results/fast/exact-search.txt`), the median over ten runs, with the 24,070 items that have a vector in the bundles since:

| Vectors | 53c0df5, the full scan | e16b911, a byte a number first (D211) |
|---|---:|---:|
| 64 numbers, as a shop's (7dcf267c378b) | 0.795 ms | 0.196 ms |
| 256 numbers (7b2683044be4) | 1.576 ms | 0.481 ms |

### M7, second set (2026-11-12)

By [Second M7 set](BENCHMARK_PROTOCOL.md#second-m7-set-breaker-on-a-failure-rate-cover-benchsum-as-written), on one VM other than the first set's (Intel Xeon @ 2.10GHz, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.4, Docker 29.9.2, cgroup v1; `bench-results/m7/rerun/*/env.txt`), with images built from e0f2d69. Session reference 619,668 ns (a baseline above 681,635 ns is flagged); bundle b7ff0634dd7b. These results are judged against the criteria only.

The runs' baselines record a different noisebase sha256 (6d64fe17…) from the reference's (e11ef169…) and uncommitted changes: `make bench-fault` rebuilt the binaries while the new results were untracked in the tree; built again at e0f2d69, `cmd/noisebase` gives e11ef169… from a clean tree and 6d64fe17… with an untracked file.

**Breaker openings with no fault: 0 in 5 runs, as expected** (`rerun/breaker/`). Five runs took five attempts, all valid; the healthy phases had a p99 of 7.01 to 8.62 ms and no error.

**Fault runs: F1, F2, F5 and F6 pass; F3 fails on one run's recovery; F4 is not judged.** `rerun/faults/`, with the cache off, hedge delay 2.5 ms, history budget 5 ms and outlier detection, by the criteria of Faults amended for M7, and for F2, F5 and F6 also those of outlier detection. 18 runs took 23 attempts; 6 were invalid, all on flagged baselines. The valid runs' healthy phases had a p99 of 7.05 to 10.12 ms and at most 0.22% degraded; no run had an error.

| Fault | Result | Fault phase p99, ms | Degraded in the fault phase | Recovery, s |
|---|---|---|---|---|
| F1 replica killed | pass | 7.22, 7.76, 7.69 | 0.0% | 4.0, 1.0, 4.0 |
| F2 50 ms on shard 1 | pass | 20.48, 19.87, 19.60 | 62.4%, `shards_partial` | 0, 0, 0 |
| F3 Valkey unavailable | fail, run 2 | 3.96, 2.41, 2.73 | 99.9%, `history_unavailable` | 1, 7, 1 |
| F4 consumer paused | not judged: run 1 has no valid attempt in three, all flagged | 8.97, 7.50 (runs 2 and 3) | 0.1, 0.0% | 0, 2 |
| F5 replica paused | pass | 7.18, 6.95, 7.42 | 0.1% | 3.0, 2.0, 3.0 |
| F6 searches hang | pass | 6.94, 7.07, 6.84 | 0.1, 0.1, 0.0% | 1.0, 1.0, 1.0 |

- The replica killed, paused or hanging is back: annshard-1's share of shard 0's calls in [210, 270 s) is 49.9 to 50.1% in every F1, F5 and F6 run. F5's `shards_partial` share in [0, 13 s) after the pause is 0.14 to 0.17%, F6's over the fault phase 0.03 to 0.04 points above the healthy phase's, and `recserve_shard_ejections_total` is 0 at 30 and at 90 s in every valid run, so the criteria of outlier detection are met. The breaker did not open outside F3's fault phase in any of the 23 attempts.
- F3 opened the breaker once per run, at 90.51 to 90.52 s, attributed to errors. **F3's failure:** run 2's healthy p99 of 8.52 ms puts its limit at 10.23 ms, and the windows starting 0 to 6 s after removal had a p99 of 10.36 to 10.80 ms, with 6.80% degraded at 0 s against a limit of 1.07%; the window at 7 s had 9.27 ms. The windows that failed hold 156 s, a second with a p99 of 15.86 ms (11.22 ms at 158 s, 25.18 ms at 159 s) in which no history read ran past its budget; in run 2 one history read ran past it in 159 s and two in 160 s, and run 1, with 24.04 ms at 159 s, recovered after 1 s against its limit of 11.57 ms. The breaker stayed closed and no Valkey error occurred (`F3-valkey-per-second.tsv`). What raised run 2's p99 was not established.
- F4's attempts were flagged 4 of 6 times, against 2 of 17 for the other faults; three of its five flagged baselines were taken after the load, more than 270 s after Kafka's recreation, and two before it. What raises them was not established.
- Neither of shard 1's replicas was taken out while both had the 50 ms latency: annshard-3's count is 0 at 150 s and 1 at 151 s in every F2 run (`ejections-per-second.tsv`). In the invalid attempt F2-run1-a1 both of shard 1's replicas had been taken out once by 30 s, which D041's rule, asserted by `TestOneReplicaOutAtATime`, does not allow while the first is out; the files do not give the order or duration, since that attempt's per-second reads were not committed.

### M7 (2026-11-12)

Every run in this section was on one VM: Intel Xeon @ 2.10GHz, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.4, Docker 29.9.2, cgroup v1 (`bench-results/m7/*/env.txt`; `quality.md` has none). Session reference 473,053 ns; bundle b7ff0634dd7b. The breaker's and the fault runs used images built from c3679be, before outlier detection; `faults/env.txt` records its code as uncommitted changes in the working tree, which no image or binary of those runs contains. An invalid attempt's files are removed before its rerun, so its verdict, flag and count of breaker openings come from the script's log and are not committed.

#### Valkey circuit breaker openings: the two attributed openings are calls that ran out of their budget; five of the six openings fell in invalid attempts

`make bench-fault FAULT=none RATE=275` (`breaker/`). Five valid runs took 9 attempts. Each of the 4 invalid attempts had 1.70% of its healthy phase degraded and the breaker open in it (1, 1, 2 and 1 openings); of the valid runs only none-run3 had an opening.

- Attributed by the rule: none-run3's attempt 2 at 18.992 s, in the warmup, with 6 `timeout` and 0 `error` calls failed; none-run5's attempt 1 (invalid) at 86.599 s, in the healthy phase, with 6 `timeout` (5 history, 1 cache read) and 0 `error`. Both are calls that ran out of their budget, which D037 point 3 counts as failures; no Valkey error is among them. The other four openings are not attributed. Why five history reads in a row passed 5 ms is not established.
- The openings of none-run2's attempts 1 and 2 and none-run3's attempt 1 are not attributed, since the rerun replaced their files; none-run5's attempt 1 was attributed from a copy of its gateway log and reads made outside the repository, so its row cannot be checked from the committed files. The fault runs at c3679be show the same: outside F3's fault, whose openings are attributed to errors, all six openings in their files are attributed to timeouts (F1-run2 at 11.8 and 243.8 s, F2-run1 at 105.3 s, F3-run1 at 203.5 s, the invalid F4-run2 at 113.4 and 237.0 s).

#### Fault runs with the cache off: F1, F3, F5 and F6 pass; F2 fails on one breaker opening; F4 is not judged

`make bench-fault FAULT=F1 ... F6 RATE=275` (`faults/`), with the cache off, hedge delay 2.5 ms, history budget 5 ms, by the criteria of Faults amended for M7. 18 runs took 27 attempts; 10 were invalid, 7 on flagged baselines and 3 with 1.72 to 1.74% of the healthy phase degraded. The valid runs' healthy phases had a p99 of 4.70 to 6.83 ms; no run had an error.

Fault-phase p99 in ms, three runs each: F1 pass, 4.79, 5.16, 4.38 (recovery 2.0, 4.0, 5.0 s); F3 pass, 1.75, 1.75, 1.91, with 99.9% `history_unavailable`; F5 pass, 17.45 to 17.70, 5.4 to 5.5% `shards_partial`; F6 pass, 18.17 to 18.39, 24.9 to 25.0% `shards_partial`, reported; F2 fail on run 1, 18.60 to 18.73, 61.4 to 62.4% `shards_partial`. F4 is not judged: run 2 has no valid attempt in three, all flagged.

- annshard-1's share of shard 0's calls in [210, 270 s) is 50.0% in every F1, F5 and F6 run.
- F2 fails on run 1 alone, whose fault phase had the breaker open for a second (`history_unavailable` 1.71 points above the healthy phase, from the opening at 105.3 s); runs 2 and 3 pass.
- F5's `shards_partial` share in [0, 13 s) after the pause is 25.1%, F6's over the fault phase 24.9 to 25.0%, both above the 1% by which M6 adopted outlier detection; the 40% the protocol expected for F5 without it is not a criterion.
- F4 had 4 of its 6 attempts flagged, the other faults 3 of 21. The only flagged F4 attempt whose files remain, run 2's third, measured 535,526 ns in its baseline after Kafka's recreation against the reference's 473,053; what raised it was not measured.

#### Recommendation quality on b7ff0634dd7b

`make bench-quality` (`quality.md`), by the protocol as amended for M7: 43,249 test events, one request each, 8,378 of whose histories give no user vector. Every condition is valid. Differences from the healthy pipeline, with paired bootstrap 95% intervals:

| Condition | Recall@10 | Δ Recall@10 |
|---|---:|---|
| healthy | 0.0181 | |
| reference (exact scoring of all items on the encoder's vector) | 0.0043 | -0.0139 [-0.0151, -0.0126] |
| encoder fails | 0.0182 | +0.0001 [-0.0002, +0.0004] |
| co-occurrence fails | 0.0098 | -0.0083 [-0.0093, -0.0074] |
| ranker fails | 0.0050 | -0.0131 [-0.0143, -0.0119] |
| shard 1 of 2 fails | 0.0182 | +0.0001 [+0.0000, +0.0003] |
| HNSW, ef 400 | 0.0181 | +0.0000 [+0.0000, +0.0000] |

Without co-occurrence or without the ranker every metric (Recall@10 above; Recall@20 and NDCG@10 in `quality.md`) is lower than healthy, with intervals below 0, and the two conditions' intervals do not overlap. Without the encoder, with shard 1 missing, and with HNSW, every difference is within 0.0004 of 0; some intervals exclude 0 by up to 0.0001.

#### Outlier detection: F5 passes; F6 fails on one run's recovery and F2 on one breaker opening; no replica was taken out in a healthy phase

`OUT=bench-results/m7/faults-outlier make bench-fault FAULT=F2, F5, F6 RATE=275` (`faults-outlier/`), on the same VM and setup, with images built from 03bb156, which adds outlier detection (D041). 9 runs took 11 attempts; 3 were invalid, all on flagged baselines, the three of F2's run 2, which so has no valid attempt.

Fault-phase p99 in ms: F5 passes, 5.10, 5.47, 5.48, with 0.0 to 0.1% degraded and recovery 4.0, 3.0, 2.0 s; F6 fails on run 3, 6.37, 5.71, 5.95, with 0.1, 0.1 and 1.8% degraded and recovery 1.0, 1.0 and 13.0 s; F2 fails on run 3 (19.10 and 18.79 ms in runs 1 and 3, 62.4 and 61.2% `shards_partial`, recovery 0).

- The criteria of outlier detection: F5's `shards_partial` share in [0, 13 s) after the pause is 0.14 to 0.17%, F6's over the fault phase 0.02 to 0.04 points above the healthy phase's, and `recserve_shard_ejections_total` is 0 at 30 and at 90 s in every run; F2 fails its criteria, so the third condition is not met. Against the runs before it at c3679be, F5's fault phase p99 is 5.10 to 5.48 ms against 17.45 to 17.70 and F6's 5.71 to 6.37 ms against 18.17 to 18.39, with no overlap.
- F2's run 3 had the breaker open at 90.7 s, in the fault phase, attributed to timeouts; F5's run 1, which passes, had it open at 238.668 s, in the recovery phase, also attributed to timeouts. F6's run 3 recovered after 13 s: its windows' p99 stayed above 1.2 times the healthy phase's 5.08 ms, with seconds of 7 to 12.7 ms in the first 10 s after removal, while annshard-1 was back after 1.0 s; its fault phase also had the breaker open at 144.1 s, attributed to timeouts. What raised F6's p99 after the removal was not established; neither failure involves a replica taken out in its healthy phase.
- In F2 annshard-3's count is 0 at 90 s and 1 just after the removal in the committed reads; the per-second reads, in `raw/` and not committed, show 0 at 150.0 s and 1 at 151.0 s in all three runs, so none was taken out while both replicas of shard 1 were slow. The script deletes the toxics of annshard-2 and then annshard-3, one request after the other; the order was not measured. F1, F3 and F4 were not run with outlier detection.

### M6 (2026-11-11)

Charts are in [bench-results/m6/report.md](../bench-results/m6/report.md). Every M6 figure was measured with Go 1.27.3; the toolchain moved to 1.27.4 after the last of them for a security fix in `net/http` (D001), and nothing was rerun. Four VMs of one kind ran it (Intel Xeon, 4 vCPU, 15.7 GiB, kernel 6.18.44, Docker 29.9.2, cgroup v1), the services in compose on bundle b7ff0634dd7b. Figures from different VMs are not compared.

VM 1 ran the profiles and `vec.Dot`'s comparison (2.10GHz, session reference 698,757 ns), VM 2 the load sweeps (2.30GHz, 657,992 ns), VM 3 the faults, hedge delay, swaps and kind, with the history budget at 5 ms (2.10GHz, 887,645 ns), and VM 4 the ANN runs and `vec.Dot32`'s comparison (2.10GHz, 779,905 ns).

On VM 2 a baseline above 0.724 ms, 10% over its reference's median of 0.658 ms, flags a run; 52 of the 88 attempts of the headline sweep were flagged; 10 of them were the last of their three attempts and stand as noisy. The `cmd/noisebase` binaries of a session's reference and baselines differ in the commit stamped into them and in their SHA-256 (`env.txt`), since every `make bench-*` rebuilds `bin/`; the noise baseline's code did not change in M6 (fa06dde).

#### Load sweep, replay with the cache off: headline 550 requests/s

`make bench-sweep SCENARIO=replay CACHE=off` (`sweep-replay-cache-off/`, the table in `sweep.md`), on VM 2.

- **Headline, 550 requests/s** (D005 as amended by D054): p99 4.61, 4.59 and 5.07 ms, 0.04, 0.02 and 0.07% degraded. 500 meets the condition; 600 does not, with one run 1.69% degraded and two flagged.
- The grid ran in full to 4,000 and once at 4,400, 98.79% degraded, where it was stopped. Under D005 as written the grid also meets the condition at 800, 1,600, 2,000, 2,400 and 3,200, rates with up to most of the responses degraded, and 600, 1,200, 2,800, 3,600 and 4,000 miss it on flagged baselines alone (D054). From 1,200 on p99 stays between 11 and 17 ms while the degraded share grows: 12 to 19% at 1,200, 55 to 69% at 1,600, 84 to 90% at 2,000, 94 to 96% at 2,400, 98 to 99% from 3,600.
- Nearly every degraded response is `history_unavailable`: the history read failed, ran past its 3 ms budget, or was not tried while the circuit breaker was open. A request without a history has no user vector and skips vector retrieval, so the replicas' CPU per request falls from 1.01 ms at 550 to 0.02 ms or less from 3,200 on. At 1,200 the degraded responses come in whole seconds (run 1: 45 of 60 seconds under 10%, 7 at 70% or more, from raw samples that are not committed), which matches the breaker leaving Valkey alone for a second (D037); the gateway exported no metric of its state to confirm it.
- **Capacity** (D050), an estimate from one quantity measured while the gateway shared its CPUs with the rest of the service: the gateway's CPU per request at 550 in the median-p99 run is c = 1.098 ms (1.098 to 1.199 in the three runs), the four replicas' 1.01 ms and Valkey's 0.11 ms, so one gateway on 2 CPUs is estimated at 2/c = 1,821 requests/s, and `-max-rate` becomes 1,450 and `-max-inflight` 152 (`deploy/kind/gateway.yaml`).
- **Cross-check** (`bench-vegeta RATE=275`, `vegeta/`, at 05d909c with uncommitted changes): at half the headline loadgen's p99 is 3.89, 3.92 and 4.14 ms (the last two noisy after three attempts) and vegeta's 3.35, 3.26 and 3.38 ms, every one of its 16,500 requests per run answered 200. vegeta times a request from its send and loadgen from its due time, so loadgen's figure also holds any wait before the send.

#### The other five scenarios, 100 to 800 requests/s

`make bench-sweep SCENARIO=... CACHE=... RATES="100 200 400 800"`. p99 is between 3.7 and 5.3 ms at every rate to 400 and between 4.4 and 7.9 ms at 800; where a rate misses, a run has more than 1% degraded or flagged baselines.

| Scenario | Cache hits, 100 / 200 / 400 / 800 per s | Most degraded run, 400 and 800/s | `/v1/events` p99, ms |
|---|---|---|---|
| replay, cache on | 47 / 55 / 65 / 78% | 1.67%, 3.79% | |
| writes, cache on | 42 / 49 / 58 / 69% | 1.69%, 3.41% | 2.2 to 2.9 |
| writes, cache off | | 0.03%, 5.09% | 2.1 to 3.7 |
| repeats, cache on | 58 / 63 / 71 / 80% | 1.70%, 5.03% | |
| repeats, cache off | | 0.05%, 1.77% | |

- Replay hits the cache here, where M3's runs had no hit: compose preloads only the train and valid splits, so a user's later test events have the first one's history and the same key (D030). Repeated requests add 2 to 11 points of hit rate, fewer at higher rates.
- **History budget (D039).** In replay with the cache on the share past the 3 ms budget is at most 0.03% at 100 and 200, but one run of 400 has 1.74%, so the rule runs the headline rate with 5 ms and 8 ms: 0.02, 0.00 and 0.00% with 5 ms in three unflagged runs, 0.00% with 8 ms in all three (two flagged). SPEC §5's budget becomes 5 ms; the headline itself was measured with 3 ms.

#### Fault runs: F1, F2, F3 and F6 pass by the criteria as written; F4 and F5 fail; two criteria cannot show what they state

`make bench-fault FAULT=F1 ... F6 RATE=275` (`faults/`), on VM 3, the cache on, the history budget 5 ms and the hedge delay then the default, 5 ms (2.5 ms came after). Every fault has three valid runs; 9 of the 27 attempts were invalid, 3 on flagged baselines and 6 with 1.73 to 3.47% of the healthy phase degraded (their files were replaced by the reruns). No valid run has an error in any phase, and every fault phase has p99 ≤ 50 ms.

| Fault | Result | Fault phase p99, ms | Degraded in the fault phase |
|---|---|---|---|
| F1 replica killed | pass as written; criteria defects 1 and 2 | 8.66, 9.02, 10.14 | 0.0% |
| F2 50 ms on shard 1 | pass as written; defect 2 | 21.08, 21.20, 21.19 | 35.0, 34.9, 34.5%, all `shards_partial` |
| F3 Valkey unavailable | pass | 2.99, 2.58, 3.06 | 99.9%, `history_unavailable` |
| F4 consumer paused | fail | 9.12, 10.60, 10.59 | 0.0, 0.1, 1.7% |
| F5 replica paused | fail; defects 1 and 2 | 18.89, 18.79, 19.12 | 2.6, 2.6, 4.4% |
| F6 searches hang | pass as written; defect 2 | 20.49, 20.10, 19.58 | 11.44, 11.18, 11.51% `shards_partial` |

- **F4 and F5 fail on one second each, with the gateway's Valkey circuit breaker open.** In every valid run each second outside F3's fault with more than 20% `history_unavailable` starts with the breaker changing from closed to open in the gateway's log, and it closes 1.0 s later: 15 openings in the 18 runs, 11 of them in the first 30 s, 2 in fault phases (F4 run 3 at 112.7 s, F5 run 3 at 145.5 s) and 2 in recovery phases. `history_unavailable` is 1.67 points above the healthy phase in F4's run 3 and 2.22 points in F5's run 3. The breaker then opened after five failed Valkey calls in a row (D037); what made them fail was not established here. M7 attributed two openings in runs with no fault to calls that ran out of their budget, and why those ran past it is not established.
- F2: mean coverage 0.72, shard 1's hedges 4,088 to 4,139 denied and 464 to 470 lost per run, none won. F6: mean coverage 0.91, shard 0's hedges 1,521 to 1,559 denied and 385 to 390 won. F4's lag was back at 0 in 1.15 to 2.11 s and property 9 holds in all three runs. F5's `shards_partial` is 11.75, 12.06 and 12.11% in [0, 13 s) after the pause 0.36, 0 and 0% in [13, 15 s) and 0% from 15 s on.
- **What the criteria's defects leave unshown.** (1) That annshard-1 serves searches again after F1 and F5: the check is met by CPU alone, and in the last 60 s annshard-1 used 7, 5 and 28 ms in F1 against 4 to 27 ms for the replicas never killed, and 236 to 248 ms in F5 against 231 to 258 ms; a replica's CPU without searches was not measured. (2) How fast searches recover after F1, F2, F5 and F6: the cache answers 86 to 99% of the lookups in the recovery phases (59 to 67% in the healthy phases), so shard 0 gets 2 to 25 calls per second there against 73 to 79 while healthy, and the criterion was met without power at this load. (3) Nothing changes: no run had an error in the warmup, and F4's warmup p99 per second is at most 20.1 ms.
- **Outlier detection (D041).** F5's `shards_partial` share in [0, 13 s) and F6's over its fault phase (about 39% of the responses that searched) are above 1%, so D041 records outlier detection as adopted; it was not built in M6. The healthy phases' p99 is 8.2 to 13.1 ms, with toxiproxy on every call to the replicas and Valkey and the cache on.

#### Hedge delay: 2.5 ms

`make bench-hedge RATE=275` (`hedge/`), on VM 3, the cache off. With hedging off the p95 of a call is 1.91 to 2.12 ms on shard 0 and 1.99 to 2.20 ms on shard 1, so the default becomes 2.5 ms, the median of the larger shard's, 2.05 ms, rounded up (D041). With 2.5 ms, 1.0 to 1.3% of each shard's searches sent a hedge, fewer than the 5% the rule aims at, since the rounding puts the delay past most of the slowest 5% of calls. p99 is 5.84 to 6.56 ms with hedging off and 5.70 to 6.32 ms with 2.5 ms, so a difference is not resolved. No run is invalid or flagged.

#### Bundle swaps: a higher p99 in the swap windows, with GC on or off; a lower maximum with GC off

`make bench-swap RATE=275` (`swap/`), on VM 3 with the 2.5 ms hedge delay, the cache off: nine swaps per run between b7ff0634dd7b and 5de55036a382, three runs with GC as configured and three with `GOGC=off`; none invalid or flagged. A swap's prepare took 65 to 864 ms, its drain at most 3.0 ms.

With GC on, p99 over the swap windows is 6.73 to 7.50 ms against 5.18 to 5.99 ms in the other windows, and their max 11.88 to 25.58 ms against 17.25 to 25.79 ms; with `GOGC=off`, 6.50 to 11.33 ms against 5.48 to 6.34 ms, and max 20.19 to 23.49 ms against 29.25 to 52.22 ms.

p99 over the swap windows is above the other windows' in every run, so turning GC off does not remove it. The rule's ratio of the maxima with `GOGC=off`, 23.39 over 31.16 ms, 0.75, reads as GC, and that reading does not hold: with GC on the swap windows' maximum is above the other windows' in one run and below in two, with overlapping ranges, and with `GOGC=off` it is below in every run while the other windows reach 52.22 ms with no GC at all. This record attributes nothing to GC and names no cause.

#### Rollouts and a swap in kind with SPEC §5's budgets

`make bench-kind VERSION=b7ff0634dd7b` (`kind/`), on VM 3 with the images of the 2.5 ms hedge delay: three new clusters, the gateways' stage budgets at SPEC §5's values, `kind-check`'s load of 100 requests/s through the gateways' rollout, the replicas' and a swap. Not judged (D022). No error in any phase; at most 0.133% of a phase's responses are degraded (single `vector_timeout` and `shards_partial` responses). p99 by phase is 3.80 to 9.91 ms, highest in the gateways' rollout (7.68 to 9.91), and the largest single response took 26.77 ms. `kind/` has no `env.txt`; its VM and its images, of 89fac9f, are stated here only.

#### Profiles, `vec.Dot` in AVX2 and `vec.Dot32` in AVX

**Profile at 400** (`make bench-profile` at d49b06e, `profile/`, VM 1): replay, cache off, p99 6.41 ms. CPU per request: the four replicas 1.82 ms together, the gateway 1.31 ms, Valkey 0.13 ms, Kafka 0.07 ms. In a replica `vec.Dot` has 54.2% of the samples; in the gateway `vec.Dot` has 8.6% and `vec.Dot32` 3.1%. The replicas use the most CPU per request and `vec.Dot` leads their profile, so it is the target (D053), not `vec.Dot32`, which exact search does not call.

**`vec.Dot` in AVX2** (`make bench-compare BEFORE=a3f48ae`, `optimization/`, VM 1): before a3f48ae, after ed28e3b; BenchmarkDot on CPU 1 and the service, replay, cache off, before and after alternating, three runs each, all first attempts, valid, none flagged.

BenchmarkDot at 64 dims takes 47.5 to 50.6 ns before and 10.5 to 11.4 after. p99 is 5.14 to 5.32 ms before and 3.93 to 4.39 after at 200/s, and 6.90 to 7.79 and 4.27 to 4.64 at 400/s; the replicas' CPU per request 1.94 to 1.98 and 1.23 to 1.29 ms at 200/s, 1.80 to 1.87 and 1.10 to 1.16 at 400/s; all lower after. The gateway's CPU per request at 400/s, 1.29 to 1.33 and 1.26 to 1.32 ms, is not resolved on this machine.

The inner product takes 4.2 to 5.4 times less time, the replicas use about 37% less CPU per request, and p99 falls by 15 to 26% at 200/s and 33 to 45% at 400/s. The gateway's CPU per request is lower after at 200/s. The after runs of BenchmarkDot ran from ed28e3b's working tree with the benchmark moved to its own file (the next commit); `vec.Dot` itself was ed28e3b's. The tests, both bundles' golden cases and the sixteen-lane definition hold (D053).

**annbench's profile on glove** (`make bench-ann STEP=profile`, VM 4): a graph with M = 16 and efConstruction 200, queried at ef 400, k 100: recall@100 0.8423, p99 4.33 ms, `vec.Dot32` 75.7% of the samples, so it gets the SIMD that TASKS made conditional on this (D055). **`vec.Dot32` in AVX** (`make bench-compare BEFORE=9a75fd5 MICRO=Dot32 ANN_GRAPH=...`, `optimization-dot32/`, VM 4): before 9a75fd5, after 20a8363; BenchmarkDot32, annbench on that graph built by the code before, and the service, three runs each before and after, all first attempts, valid, none flagged.

BenchmarkDot32 at 64 dims takes 20.2 to 20.5 ns before and 7.10 to 7.43 after; annbench's p99 on glove is 1.59 to 1.68 ms before and 0.84 to 0.97 after at ef 120, and 7.53 to 7.96 and 4.21 to 4.51 at ef 800. In the service p99 at 200/s, 5.47 to 5.94 ms before and 5.21 to 6.14 after, is not resolved on this machine, and at 400/s it is lower after, 5.99 to 6.50 and 5.40 to 5.98.

The inner product takes 2.7 to 3.2 times less time and annbench's p99 after is 0.50 to 0.61 times the p99 before at every ef; recall@100 is the same to its last digit (0.7121, 0.7738, 0.8423 and 0.8979 at ef 120, 200, 400 and 800). In the service `Dot32` runs only in MMR; the replicas' and the gateway's CPU per request are not resolved at either rate, and p99 at 400/s is lower after by 0.01 ms only, the after runs' largest against the before runs' smallest, which this record does not attribute to `Dot32`. The tests and the 32-lane definition hold (D055).

#### ANN: synth passes M2's criterion and glove fails it on latency, as in M2; p99 1.0 to 1.3 times faiss's on glove

`make bench-ann STEP=table` (`ann/`), on VM 4 with `vec.Dot32` in AVX: annbench as in M2, single thread, graphs built with 4 goroutines (2 per shard), faiss 1.15.1 with one thread on the same sets; every query point is a first attempt with no baseline flagged, and no build or faiss run is flagged.

| Set | Index | M / efC | recall@100 at ef = 120 / 800 | p99 ms at ef = 120 / 800 |
|---|---|---|---|---|
| synth | recserve/hnsw | 16 / 200 | 0.9956 / 1.0000 | 0.43 / 1.20 |
| synth | faiss | 16 / 200 | 0.9963 / 1.0000 | 0.41 / 1.50 |
| glove | recserve/hnsw | 16 / 200 | 0.7119 / 0.8978 | 0.83 / 4.83 |
| glove | faiss | 16 / 200 | 0.7185 / 0.8961 | 0.74 / 3.71 |
| glove | recserve/hnsw | 32 / 400 | 0.7946 / 0.9575 | 1.50 / 7.66 |
| glove | faiss | 32 / 400 | 0.8008 / 0.9610 | 1.12 / 6.21 |
| glove | recserve/hnsw, 2 shards | 32 / 400 | 0.8506 / 0.9805 | 1.78 / 8.63 |

- At the same ef, recserve's p99 is 0.80 to 1.05 times faiss's on synth and 1.01 to 1.33 times on glove; recall agrees within 0.007 at every point. The graphs are new builds with the new `Dot32`, and recall on glove agrees with M2's to the digits M2 shows.
- By M2's criterion synth meets it at ef 120 (0.9956, 0.43 ms). On glove recall@100 reaches 0.95 only with M = 32 at ef 800 (0.9575), at p99 7.66 ms, above 5 ms, so glove fails on latency alone; faiss reaches 0.9610 there at 6.21 ms. Two shards reach 0.94997 at ef 400, just under 0.95, so their lowest qualifying ef is 800, at 8.63 ms.

### M3 (2026-11-10)

Another cloud VM: Intel Xeon @ 2.10GHz, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.3, Valkey 9.1 and Kafka 4.4.0 in Docker over loopback (`bench-results/m3/env.txt`). Session reference 800,115 ns; the twelve baselines of the six runs lie between 780,814 and 834,455 ns, none flagged. Code at 47bad71, baseline bundle 5de55036a382, 814,586 events in the histories.

**Stage check of the Valkey path: fail, in the round that computes** (`stage-run*.log`, three runs). The stage "history read, then cache lookup" on Valkey with the cache on has a p99 of 2,902, 4,343 and 5,796 µs in the first round, where every request misses and computes, median 4,343 µs, above SPEC §5's 3 ms (run 1's 2,902 µs is below it); in the second round, where every request hits, 812, 2,353 and 1,679 µs, median 1,679 µs, within it. The tail is in the rounds that compute, where four workers without think time keep the four CPUs busy with about 2.4 ms of computation a request; the Valkey server and the client's goroutines waiting for a CPU fits that, but no CPU reading tests it, and these runs carried Kafka's health-check load (D039). The per-user history version is not built (D039): the control, 2,000 reads of a 16-byte value, has a p99 of 306, 745 and 450 µs, but it ran while nothing computed, and under the failing round's load the cache lookup, a `GET` that finds nothing, has the p99 of the history read (2,145 / 3,176 / 3,878 against 2,336 / 2,973 / 3,971 µs).

**Load at 200 requests/s on Valkey and Kafka: pass (M3 interim)** (`load-200-run*.json`). Cache on, no writes; the three runs are valid first attempts with 12,000 of 12,000 requests answered 200, p99 10.94, 10.97 and 11.99 ms. Degraded responses are at most 0.35% of a run (49 of 14,000), `history_unavailable` 0.22 to 0.31% from history reads past the 3 ms budget, with the circuit breaker never open; cache errors, 0.75 to 1.04%, are lookups and writes past it. No request hit the cache: 14,000 events of the split do not repeat a user with an unchanged history.

### M2 (2026-11-09)

A different cloud VM from M0: Intel Xeon @ 2.30GHz with AVX-512 and AMX, 4 vCPU, 15.7 GiB, kernel 6.18.44, Go 1.27.3 (`bench-results/m2/env.txt`). M0's noise binary ran about 28% faster here, so M0's latencies are not comparable with these; faiss and exact search were rerun here with the unchanged M0 code. Session reference 652,267 ns (threshold 717,494 ns).

**Hand-written HNSW: fail, on glove latency only** (`ann/*.json`). On synth, M = 16 and efConstruction = 200 pass: recall@100 reaches 0.95 first at ef = 120 (0.9956), with p99 0.57 ms. On glove, M = 16 never reaches 0.95 (0.898 at ef = 800, p99 7.63 ms) and M = 32 does only at ef = 800 (0.9575), with p99 15.48 ms, above 5 ms, in a point that was not flagged; faiss has 0.896 at 3.75 ms and 0.961 at 6.45 ms there. Only the latency part fails, so the criterion fails as written and no threshold changes; the index stays in use with its measured p99 given wherever retrieval latency is reported. No qualifying point has a p99 between 3.6 and 5 ms, so the verdict does not depend on this CPU being faster than M0's. Two shards, each with half of the vectors, reach 0.94997 at ef = 400, so the lowest ef reaching 0.95 is 800, with p99 15.71 ms: on 4 vCPUs two shards do not lower p99. Recall agrees with faiss within 0.007; p99 is 1.3 to 2.4 times faiss's on glove and 0.8 to 1.2 times on synth.

Of the 40 query points, 15 needed a third attempt and 8 (20%) were still flagged, among them recserve's synth and glove M = 16 points at ef = 800; the synth faiss run (the 0.8 to 1.2 ratio uses it), the glove exact run and both glove builds are flagged too. The session reference is the median of ten runs in two groups, 587,389 to 595,671 ns and 708,863 to 821,079 ns, so the threshold lies about 20% above the lower group and inside the upper one: a flag mostly records which group the machine was in, not a slowdown of a few percent.

### M0 (2026-11-08 and 09)

One cloud VM: Intel Xeon @ 2.10GHz, 4 vCPU, 15 GiB, kernel 6.18.44, Go 1.27.3. Session noise reference 820,984 ns per pass (`bench-results/m0/noise-reference.json`, upper median; threshold 903,082 ns); for the coder/hnsw rerun 816,650 ns (`noise-reference-2.json`, true median).

**R1: pass, with intra-op threads = 1.** Parity (max abs diff, Go against Python) is 0 for the encoders at L=50 and L=200 and the ranker, and 1.8e-7 for the pure-Go MLP. At concurrency 4, p99 is 1.02 ms for the encoder at L=50 (limit 5), 4.55 ms at L=200 and 2.91 ms for the ranker at C=500 (limit 10). The image builds and passes parity inside `distroless/cc-debian13`, 91.9 MB, built with two extra lines trusting the cloud session's CA (`onnx/image-build.txt`); the committed Dockerfile is unchanged. With ONNX Runtime's default thread pool p99 is 2.7 to 8.3 times higher, so services set intra-op threads to 1 (D015).

**R2: fail; the fallback is adopted** (`ann/*.json`). coder/hnsw v0.6.1, the pinned version, does not reach recall@100 ≥ 0.95 at any ef, on either set, with either setting (0.035 and 0.064 on synth, 0.023 and 0.033 on glove, at every ef; the rerun with `Ml = 1/M`, D017): its layer search keeps only k results, and its heap's `Max` and `PopLast` take the last array slot of a min-heap (`graph.go` `layerNode.search`, `heap/heap.go`), so ef only bounds the candidate queue. Its GC criterion holds, with the longest pause at most 0.26 ms. Upstream fixed both defects on 2026-06-22 (commit 36cab60, untagged); measured outside the criterion, on synth its recall@100 levels off at 0.824 while p99 grows to 21.3 ms and its build took 49 min, so it would fail too. faiss with the same settings reaches 1.000 on synth, so the data, ground truth and recall code agree; on glove it reaches 0.95 only at M = 32, ef = 800 (0.961), with p99 6.59 ms in a run flagged by a baseline 11% over the first reference (911,710 ns), so the outside reference does not meet the p99 ≤ 5 ms part of the criterion there either. The criterion is unchanged and applies to the hand-written index in M2. Six coder/hnsw points of synth M = 16 stayed flagged after three attempts, none affecting the verdict, which rests on recall.

## Limits

- **Machine.** Every service shares three CPUs of a 4-vCPU cloud VM, with loadgen on the fourth (the M0 and M2 ANN runs and the M3 stage check were not pinned). VMs share physical CPUs with other tenants and differ in speed (session references from 473,053 to 887,645 ns per pass), so a figure is that machine's and that topology's; figures from different VMs, boots and sets are not compared, and none predicts the capacity of a multi-machine deployment. A run whose baseline is over 10% above its session's reference is flagged and rerun at most twice; the last attempt is marked noisy if still flagged.
- **Capacity and headline.** The 1,821 requests/s is 2/c from one quantity, c = 1.098 ms of CPU per request at the headline (1.098 to 1.199 ms in the three runs), measured while the gateway shared its CPUs with the rest of the service. The headline ran with the 3 ms history budget; SPEC §5's is now 5 ms.
- **Faults.** M6's criteria could not show that a restarted replica serves again or how fast searches recover; M7's runs, with the cache off, can, and answer how the retrieval path behaves with every response searching; the cache-on behaviour is M6's result. The attributed breaker openings outside F3's fault (F3's are attributed to errors) are calls past their budget; why they ran past it is not established, and F2's two failures in the first set each rest on such an opening. F4's baselines were flagged most often (4 of 6 attempts in each M7 set) for a cause not established, and F4 is not judged in either. The second set's F3 run 2 (7 s to recover with 5 allowed) and the first set's F6 run 3 (13 s) have no established cause, and the order in which F2's two toxics were removed was not measured.
- **Records not committed.** The per-second reads (`raw/`) of M6 and M7; the figures of M6's and the first M7 set's invalid fault attempts; the gateway log from which none-run5's attempt 1 was attributed; `kind/`'s `env.txt`; M8's per-run scrapes and attempt records in serving, so which counted runs followed a flagged attempt is not shown; the per-event ranks of M8's reads (D011); the readings of Kafka's health check in compose, 639 to 686 ms of CPU per second when it started a JVM every 2 s and 24 ms after the fix (D039), whose only trace is the message of commit c802a68 ("about two thirds of a CPU"), so the M3 and M5 runs in compose carry that load; the measurement of F4's baseline after Kafka's recreation that the protocol's second M7 set cites. `quality.md`, `bundles-acfe7625e64d.md` and M8's reads record no environment.
- **Tool defects.** The defects of `cmd/benchsum` found after the runs and their fixes are in [BENCHMARK_ERRATA.md](BENCHMARK_ERRATA.md); none changes a verdict. The committed tables and `*.fault.json` are the earlier tool's, not regenerated; an invalid attempt's Pass reads `false` in them.
- **Not resolved.** A higher p99 in the swap windows is not attributed to GC; the hedge delay's and `Dot32`'s effects on p99 are not resolved.
- **Retrieval and quality.** glove fails M2's p99 criterion in recserve's index and in faiss, and two shards on 4 vCPUs do not lower p99. M7's figures come from bundles trained once and not updated over the test period; seqrec-lab's bundle was compared with the baseline in one exploratory read, on 680d27400738, whose item vectors and the files computed from them differ from b7ff0634dd7b's. M8's confirmatory result is one test read of one category; Video_Games' rows are exploratory.
- **Stream state in serving.** One boot, not compared with M6 or M7; the replicas' CPU per call at 100 recommend requests/s was higher with the state on both shards, for a cause not known.
- **Stream state at production cost (G14 B).** In process, on one laptop core; those figures are not compared with the runs in compose, which are R3's.
- **R3.** One boot of one 4-vCPU cloud VM. Live's headline, 50 recommend requests/s, rests on one run flagged noisy at 100, and live against scan was not judged at any of the four rates. Each freshness figure starts when the gateway hands the events to the producer, which precedes the 202 by the produce acknowledgement, so it bounds from above the time from the 202; its quantiles are bucket upper bounds. F3 at 78c9064 has two valid runs of the three the protocol asks for.
- **Scale stage (R1).** Three rented pods, each sharing its host with tenants it cannot see; a figure is its machine's, and only paired ratios within a machine are concluded on. The catalogs s1m and s26k are synthetic (D072), with Video_Games' interaction volume, and the histories are in the gateway's process, with no Valkey or Kafka. The raw samples and logs were not kept once each machine was deleted; `raw.sha256` records what each summary was made from, which cannot be checked again. The recall loss ran once, in process, on 147221b.
- **Own places.** One shop, wholesale for the most part, offline: a customer who bought an own item may have bought it without being shown it, so p@10 says nothing of sales, which an A/B test measures. The 285 strangers of the four weeks, who get the same answer in every mixture, are left out.
- **Item page and first visit.** One shop, wholesale for the most part, and one category, offline: a customer may have bought an item without being shown it, which only an A/B test tells apart. The strangers of one week saw nearly the same list, so the intervals over customers do not hold how weeks differ; `confirm.md` gives each week. Reviews of Musical_Instruments stand for purchases, and several written on one day may be of purchases weeks apart. A customer with one or two events is not measured, and still gets the ranker's order (D101). M7's and M8's figures are from before D101 and count test events of users without a history in the ranker's order.
- **Item pages that five customers stand behind.** Without a customer's orders means without those of a twentieth of all customers, so each difference is a little too large. An attack is one purchase, two, or one week against the next. Who watches a page for months, or puts orders of their own in, was not measured. The made-up shops have no orders of several items.
- **Not measured.** The sharded tier through annshard on glove; the cost of tracing (compose samples every request, a production deployment would sample about 1%, D051); `Dot32`'s Go code on CPUs without AVX2.

## Reproduce

Most targets take DATA, the data directory, and VERSION, the baseline bundle; the compose scripts write an `env.txt` into each result directory. A session starts with `make bench-ref`; the sections named below are in [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md).

- `bench-sweep`: `bench-results/m6/sweep-*`, `budget-history-*`; Load tests, Additions for M6.
- `bench-fault`: `m6/faults`, `m7/breaker`, `m7/faults`, `m7/faults-outlier`, `m7/rerun/*`; Faults, setup and pass criteria (M6) as amended for M7.
- `bench-hedge`, `bench-swap`, `bench-kind`, `bench-vegeta`: `m6/hedge`, `m6/swap`, `m6/kind`, `m6/vegeta`; Hedge delay, Bundle swaps under load, Rollouts with SPEC §5's budgets (with Kubernetes rollout check), and the cross-check of Load tests (`bench-vegeta` needs vegeta v12.12.0).
- `bench-profile`, `bench-compare`: `m6/profile`, `m6/optimization`, `m6/optimization-dot32`; Profiles and an optimization.
- `bench-ann` (PY with faiss-cpu 1.15.1, h5py and numpy): `m6/ann`; ANN in M6.
- `bench-quality`: `m7/quality.md`; Recommendation quality. `bench-bundles`: `m7/bundles-acfe7625e64d.md`; seqrec-lab's bundle against the baseline, by the steps of TASKS, M7.
- `bench-als-grid`, `valid-reference`, `bench-windows`, `rebuilds`, `bench-read`: `m8/<category>/`; [the registration](registration/m8-freshness.md). `bench-stream`: `m8/serving/`; Stream state in serving.
- `synth`, `bench-scale` (needs uv and `RECSERVE_ORT_LIB`): `r1/`; Scale (G19 R1, D073) and its amendment of 2026-12-12. A machine runs `MACHINE=<name> WHERE=<what it is> make bench-scale STEP=all`; its tables, `benchsum scaletable -dir <machine>/grid,<machine>/bol`, and the three machines', `benchsum scalepods -dir pod-1,pod-2,pod-3` (`r1/pods.md`).
- `bench-own` (needs uv): `own/result.md`; D093.
- `bench-pages` (needs uv, and `make data CATEGORY=Musical_Instruments`): `pages/choice.md` and `pages/confirm.md`; D099. The answers called today's are those of a gateway before D101, as at 3e63352: at a later commit the three columns for strangers are equal, since the gateway answers them with the best sellers in plain order in every arm. `bench-pages-posthoc`: `pages/posthoc.md`, from the bundles that STEP=confirm left. `bench-pages-people`: `pages/people-<step>.md`, and `tools/bundle/shelf_people.py`: `pages/shelf.md`; D415 and D417.
- `bench-new-items` (needs uv): `new-items/explore.md`; D114.
- `report` (needs uv): the charts in `m6/figures`.
- `bench-quality`, `bench-bundles` and `bench-read` compute quality on a test split: once a category's registered reads are logged in `m8/test-reads.log`, another is refused.
