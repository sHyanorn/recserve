# Simple lists of a customer's own purchases beside `own` "auto"

`own_lists.py table` as pushed at 2d4944d3a9cadd72d7e47b0222f4281c6c77f774, before anything was counted on the judged days but the first list. Asked after D164's result, in no rule of it. The requests are those of `confirm-posthoc.md`: a customer who buys in 28 days and had bought before, asked for at their start. Right is every item of the ten bought in them. At X5 and Ta-Feng "auto" is by the builder and the gateway of e0b7800, in the file's last 28 days. `uci`, `electronics` and `cosmetics` chose the ranker, which flatters "auto" there; it is by the builder and the gateway of here, in the periods of `../again/order-trees.md`. A mean over 3 seeds of ALS. 95% intervals over 10,000 draws of the customers.

Each list holds the customer's own items by its order, and in the places left the best sellers of 14 days:

- **most:** the times bought, of equals the latest. This is the list of `confirm-posthoc.md`
- **a:** the times bought, of equals the one that more customers bought in the last 14 days
- **b:** the times bought × the item's repurchase share: (customers who bought it at two or more times + 10 × the shop's share) / (customers who bought it + 10). The shop's share is (customers who bought it at two or more times, summed over all items) / (customers who bought it, summed over all items). Of equals the one that more customers bought in the last 14 days
- **c:** b, where a purchase counts half after each half-life, times (1 + the customers of the last 14 days) to a power, of equals as in b. 35 pairs of a half-life and a power were tried on the 28 days before
- **picked:** of these four the one with the most right items on the 28 days before. The rule stands in the program

What is still equal goes by the latest purchase, then the lower ID.

New are right items that the customer had never had. The lists show such an item only to customers with fewer than ten own items, and then the same best sellers, so they have the same number of them.

| shop | customers with | requests | list | right of ten | of them new | "auto" over the list |
|---|---|---:|---|---:|---:|---:|
| X5 | one order or more | 18,969 | most | 2.9543 | 0.0308 | +4.0% (+3.6% to +4.4%) |
| X5 | one order or more | 18,969 | a | 3.0348 | 0.0308 | +1.3% (+0.9% to +1.6%) |
| X5 | one order or more | 18,969 | b | 3.1070 | 0.0308 | -1.1% (-1.5% to -0.7%) |
| X5 | one order or more | 18,969 | c | 3.1533 | 0.0308 | -2.5% (-2.9% to -2.1%) |
| X5 | one order or more | 18,969 | picked | 3.1533 | 0.0308 | -2.5% (-2.9% to -2.1%) |
| X5 | one order or more | 18,969 | `own` "auto" | 3.0732 | 0.1515 |  |
| X5 | several orders | 18,212 | most | 3.0272 | 0.0142 | +3.9% (+3.5% to +4.4%) |
| X5 | several orders | 18,212 | a | 3.1081 | 0.0142 | +1.2% (+0.9% to +1.6%) |
| X5 | several orders | 18,212 | b | 3.1817 | 0.0142 | -1.1% (-1.5% to -0.7%) |
| X5 | several orders | 18,212 | c | 3.2300 | 0.0142 | -2.6% (-3.0% to -2.2%) |
| X5 | several orders | 18,212 | picked | 3.2300 | 0.0142 | -2.6% (-3.0% to -2.2%) |
| X5 | several orders | 18,212 | `own` "auto" | 3.1462 | 0.1342 |  |
| X5 | one order | 757 | most | 1.2008 | 0.4293 | +9.5% (+5.4% to +13.7%) |
| X5 | one order | 757 | a | 1.2734 | 0.4293 | +3.3% (-0.1% to +6.7%) |
| X5 | one order | 757 | b | 1.3078 | 0.4293 | +0.6% (-3.0% to +4.1%) |
| X5 | one order | 757 | c | 1.3078 | 0.4293 | +0.6% (-3.0% to +4.1%) |
| X5 | one order | 757 | picked | 1.3078 | 0.4293 | +0.6% (-3.0% to +4.1%) |
| X5 | one order | 757 | `own` "auto" | 1.3153 | 0.5694 |  |
| Ta-Feng | one order or more | 13,255 | most | 0.8223 | 0.0284 | +14.8% (+13.4% to +16.2%) |
| Ta-Feng | one order or more | 13,255 | a | 0.9172 | 0.0284 | +2.9% (+2.0% to +3.8%) |
| Ta-Feng | one order or more | 13,255 | b | 0.9359 | 0.0284 | +0.9% (-0.3% to +2.1%) |
| Ta-Feng | one order or more | 13,255 | c | 0.9418 | 0.0284 | +0.3% (-0.8% to +1.3%) |
| Ta-Feng | one order or more | 13,255 | picked | 0.9418 | 0.0284 | +0.3% (-0.8% to +1.3%) |
| Ta-Feng | one order or more | 13,255 | `own` "auto" | 0.9441 | 0.1004 |  |
| Ta-Feng | several orders | 10,204 | most | 0.9338 | 0.0119 | +14.6% (+13.1% to +16.1%) |
| Ta-Feng | several orders | 10,204 | a | 1.0454 | 0.0119 | +2.4% (+1.4% to +3.3%) |
| Ta-Feng | several orders | 10,204 | b | 1.0662 | 0.0119 | +0.4% (-0.8% to +1.6%) |
| Ta-Feng | several orders | 10,204 | c | 1.0725 | 0.0119 | -0.2% (-1.3% to +1.0%) |
| Ta-Feng | several orders | 10,204 | picked | 1.0725 | 0.0119 | -0.2% (-1.3% to +1.0%) |
| Ta-Feng | several orders | 10,204 | `own` "auto" | 1.0704 | 0.0835 |  |
| Ta-Feng | one order | 3,051 | most | 0.4494 | 0.0836 | +16.2% (+12.1% to +20.2%) |
| Ta-Feng | one order | 3,051 | a | 0.4884 | 0.0836 | +6.9% (+3.9% to +9.9%) |
| Ta-Feng | one order | 3,051 | b | 0.5005 | 0.0836 | +4.3% (+0.8% to +7.6%) |
| Ta-Feng | one order | 3,051 | c | 0.5044 | 0.0836 | +3.5% (+0.2% to +6.7%) |
| Ta-Feng | one order | 3,051 | picked | 0.5044 | 0.0836 | +3.5% (+0.2% to +6.7%) |
| Ta-Feng | one order | 3,051 | `own` "auto" | 0.5220 | 0.1568 |  |
| uci | one order or more | 12,958 | most | 2.6496 | 0.0066 | +17.1% (+16.1% to +18.1%) |
| uci | one order or more | 12,958 | a | 2.9140 | 0.0066 | +6.5% (+5.6% to +7.3%) |
| uci | one order or more | 12,958 | b | 2.8474 | 0.0066 | +8.9% (+8.1% to +9.9%) |
| uci | one order or more | 12,958 | c | 3.0260 | 0.0066 | +2.5% (+1.9% to +3.2%) |
| uci | one order or more | 12,958 | picked | 3.0260 | 0.0066 | +2.5% (+1.9% to +3.2%) |
| uci | one order or more | 12,958 | `own` "auto" | 3.1023 | 0.0593 |  |
| uci | several orders | 11,189 | most | 2.8376 | 0.0008 | +15.2% (+14.2% to +16.3%) |
| uci | several orders | 11,189 | a | 3.0551 | 0.0008 | +7.0% (+6.1% to +7.9%) |
| uci | several orders | 11,189 | b | 2.9916 | 0.0008 | +9.3% (+8.3% to +10.2%) |
| uci | several orders | 11,189 | c | 3.1862 | 0.0008 | +2.6% (+1.9% to +3.3%) |
| uci | several orders | 11,189 | picked | 3.1862 | 0.0008 | +2.6% (+1.9% to +3.3%) |
| uci | several orders | 11,189 | `own` "auto" | 3.2689 | 0.0338 |  |
| uci | one order | 1,769 | most | 1.4601 | 0.0430 | +40.3% (+36.0% to +44.6%) |
| uci | one order | 1,769 | a | 2.0220 | 0.0430 | +1.3% (-0.6% to +3.2%) |
| uci | one order | 1,769 | b | 1.9356 | 0.0430 | +5.8% (+3.2% to +8.4%) |
| uci | one order | 1,769 | c | 2.0130 | 0.0430 | +1.7% (-0.5% to +3.9%) |
| uci | one order | 1,769 | picked | 2.0130 | 0.0430 | +1.7% (-0.5% to +3.9%) |
| uci | one order | 1,769 | `own` "auto" | 2.0480 | 0.2208 |  |
| electronics | one order or more | 40,472 | most | 0.1317 | 0.0387 | +6.0% (+4.4% to +7.7%) |
| electronics | one order or more | 40,472 | a | 0.1321 | 0.0387 | +5.7% (+4.1% to +7.4%) |
| electronics | one order or more | 40,472 | b | 0.1315 | 0.0387 | +6.2% (+4.6% to +7.9%) |
| electronics | one order or more | 40,472 | c | 0.1323 | 0.0387 | +5.5% (+3.9% to +7.1%) |
| electronics | one order or more | 40,472 | picked | 0.1324 | 0.0387 | +5.5% (+3.9% to +7.1%) |
| electronics | one order or more | 40,472 | `own` "auto" | 0.1396 | 0.0483 |  |
| electronics | several orders | 20,557 | most | 0.1598 | 0.0338 | +5.9% (+3.9% to +7.7%) |
| electronics | several orders | 20,557 | a | 0.1603 | 0.0338 | +5.5% (+3.6% to +7.4%) |
| electronics | several orders | 20,557 | b | 0.1592 | 0.0338 | +6.2% (+4.3% to +8.1%) |
| electronics | several orders | 20,557 | c | 0.1609 | 0.0338 | +5.1% (+3.2% to +7.0%) |
| electronics | several orders | 20,557 | picked | 0.1610 | 0.0338 | +5.1% (+3.2% to +6.9%) |
| electronics | several orders | 20,557 | `own` "auto" | 0.1691 | 0.0461 |  |
| electronics | one order | 19,915 | most | 0.1027 | 0.0437 | +6.3% (+3.4% to +9.2%) |
| electronics | one order | 19,915 | a | 0.1029 | 0.0437 | +6.1% (+3.1% to +9.0%) |
| electronics | one order | 19,915 | b | 0.1028 | 0.0437 | +6.2% (+3.3% to +9.1%) |
| electronics | one order | 19,915 | c | 0.1028 | 0.0437 | +6.2% (+3.3% to +9.1%) |
| electronics | one order | 19,915 | picked | 0.1028 | 0.0437 | +6.2% (+3.3% to +9.1%) |
| electronics | one order | 19,915 | `own` "auto" | 0.1092 | 0.0506 |  |
| cosmetics | one order or more | 10,837 | most | 0.5718 | 0.0526 | +21.3% (+19.4% to +23.2%) |
| cosmetics | one order or more | 10,837 | a | 0.6517 | 0.0526 | +6.4% (+5.0% to +7.7%) |
| cosmetics | one order or more | 10,837 | b | 0.6504 | 0.0526 | +6.6% (+5.0% to +8.2%) |
| cosmetics | one order or more | 10,837 | c | 0.6582 | 0.0526 | +5.3% (+3.9% to +6.8%) |
| cosmetics | one order or more | 10,837 | picked | 0.6549 | 0.0526 | +5.9% (+4.5% to +7.3%) |
| cosmetics | one order or more | 10,837 | `own` "auto" | 0.6934 | 0.1381 |  |
| cosmetics | several orders | 4,254 | most | 0.6544 | 0.0172 | +22.7% (+19.7% to +25.9%) |
| cosmetics | several orders | 4,254 | a | 0.7856 | 0.0172 | +2.3% (+0.3% to +4.2%) |
| cosmetics | several orders | 4,254 | b | 0.7896 | 0.0172 | +1.7% (-0.7% to +4.2%) |
| cosmetics | several orders | 4,254 | c | 0.7988 | 0.0172 | +0.6% (-1.6% to +2.7%) |
| cosmetics | several orders | 4,254 | picked | 0.7945 | 0.0172 | +1.1% (-1.0% to +3.2%) |
| cosmetics | several orders | 4,254 | `own` "auto" | 0.8033 | 0.1133 |  |
| cosmetics | one order | 6,583 | most | 0.5185 | 0.0755 | +20.0% (+17.7% to +22.4%) |
| cosmetics | one order | 6,583 | a | 0.5652 | 0.0755 | +10.1% (+8.3% to +11.9%) |
| cosmetics | one order | 6,583 | b | 0.5604 | 0.0755 | +11.1% (+9.0% to +13.1%) |
| cosmetics | one order | 6,583 | c | 0.5674 | 0.0755 | +9.7% (+7.8% to +11.5%) |
| cosmetics | one order | 6,583 | picked | 0.5646 | 0.0755 | +10.2% (+8.4% to +12.0%) |
| cosmetics | one order | 6,583 | `own` "auto" | 0.6223 | 0.1542 |  |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. With those of each draw ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)), counted from answers made again, the changes above 10% have: Ta-Feng, most: one order or more +14.8% (+13.3% to +16.3%), several orders +14.6% (+13.0% to +16.2%), one order +16.2% (+12.0% to +20.6%). An end of the others at the two shops moves by 0.3 points at most. The answers at `uci`, `electronics` and `cosmetics` are deleted. There the interval of a change c is about √(1 + c) times as wide, of the largest, +40.3%, about +35.2% to +45.4%.

## What the 28 days before chose

Right items of ten there, from the rows before their start alone.

| shop | judged days from | customers in the 28 days before | most | a | b | c | c's half-life in days, and power | picked |
|---|---|---:|---:|---:|---:|---:|---|---|
| X5 | 2019-02-19 | 16,160 | 2.8462 | 2.9897 | 3.0704 | 3.0866 | 56, 0 | c |
| Ta-Feng | 2001-02-01 | 11,204 | 0.6890 | 0.7621 | 0.7606 | 0.7849 | 56, 0.2 | c |
| uci | 2010-07-09 | 712 | 2.5520 | 2.9677 | 2.8469 | 3.1306 | 112, 1 | c |
| uci | 2010-08-06 | 690 | 2.7609 | 3.1406 | 3.0449 | 3.2855 | 112, 0.5 | c |
| uci | 2010-09-03 | 693 | 2.9481 | 3.2857 | 3.2453 | 3.3694 | 112, 0.5 | c |
| uci | 2010-10-01 | 842 | 2.6544 | 3.0558 | 3.0071 | 3.1200 | 112, 0.3 | c |
| uci | 2010-10-29 | 1,048 | 2.3445 | 2.6994 | 2.6002 | 2.7624 | 112, 0.3 | c |
| uci | 2010-11-26 | 1,219 | 2.6948 | 3.0591 | 2.8917 | 3.0935 | 112, 0.5 | c |
| uci | 2010-12-24 | 956 | 2.9038 | 3.1851 | 2.9969 | 3.3222 | 56, 1 | c |
| uci | 2011-01-21 | 446 | 2.5314 | 2.6973 | 2.7130 | 2.7825 | none, 0.5 | c |
| uci | 2011-02-18 | 660 | 2.5803 | 2.8530 | 2.8364 | 2.9424 | none, 0.3 | c |
| uci | 2011-03-18 | 658 | 2.5122 | 2.7827 | 2.7310 | 2.8541 | 112, 0.3 | c |
| uci | 2011-04-15 | 813 | 2.6187 | 2.8721 | 2.7626 | 2.9360 | 112, 0.5 | c |
| uci | 2011-05-13 | 735 | 2.5333 | 2.7741 | 2.7361 | 2.8993 | 112, 0.3 | c |
| uci | 2011-06-10 | 865 | 2.5191 | 2.7040 | 2.7503 | 2.9272 | 112, 0.5 | c |
| uci | 2011-07-08 | 787 | 2.5349 | 2.7255 | 2.6645 | 2.8640 | 112, 0.3 | c |
| uci | 2011-08-05 | 785 | 2.7796 | 2.9401 | 2.8930 | 3.2701 | 56, 1 | c |
| uci | 2011-09-02 | 752 | 2.8351 | 2.9721 | 2.8936 | 3.3258 | 112, 0.5 | c |
| electronics | 2020-04-11 | 2,131 | 0.0854 | 0.0854 | 0.0859 | 0.0863 | none, 0.2 | c |
| electronics | 2020-05-09 | 1,564 | 0.0889 | 0.0889 | 0.0895 | 0.0895 | none, 0.1 | b |
| electronics | 2020-06-06 | 4,616 | 0.1064 | 0.1066 | 0.1068 | 0.1075 | 14, 0.5 | c |
| electronics | 2020-07-04 | 6,928 | 0.0967 | 0.0964 | 0.0961 | 0.0970 | 28, 0.2 | c |
| electronics | 2020-08-01 | 5,877 | 0.0963 | 0.0972 | 0.0970 | 0.0989 | none, 0.5 | c |
| electronics | 2020-08-29 | 10,518 | 0.1701 | 0.1710 | 0.1699 | 0.1714 | 56, 0.5 | c |
| cosmetics | 2019-11-09 | 1,782 | 0.5926 | 0.6330 | 0.5881 | 0.6308 | none, 1 | a |
| cosmetics | 2019-12-07 | 5,369 | 0.5850 | 0.6713 | 0.6621 | 0.6780 | none, 1 | c |

## Ties in the list "most"

A tie: the customer's tenth and eleventh own items by the times bought were bought equally often, so the order among equals decides which is shown. The last two columns are of the requests with a tie.

| shop | requests | with more than ten own items | with a tie | right, of equals the latest (most) | right, of equals what sold more (a) |
|---|---:|---:|---:|---:|---:|
| X5 | 18,969 | 17,428 (92%) | 15,987 (84%) | 2.9719 | 3.0674 |
| Ta-Feng | 13,255 | 9,141 (69%) | 9,012 (68%) | 0.9552 | 1.0947 |
| uci | 12,958 | 12,090 (93%) | 10,888 (84%) | 2.6105 | 2.9252 |
| electronics | 40,472 | 1,784 (4%) | 1,766 (4%) | 0.2458 | 0.2542 |
| cosmetics | 10,837 | 5,604 (52%) | 5,586 (52%) | 0.5632 | 0.7182 |

## Items new to the customer

`own_lists.py new` at 2d47d8ad432642eba4a0c778bce7835fd6671479, counted after the result of D164 and after the tables above, in no rule. The same customers at the same moments, each shown ten items that they had never bought: the best sellers of 14 days, by the customers who bought them; implicit's BM25 with its filter; and what e0b7800 answers without `own`, as in `confirm.md`. BM25 fills its empty places with the best sellers and has the best of its six settings on the 28 days before: 6 at X5 and 6 at Ta-Feng.

recserve reads a customer's newest 500 lines, so a few of its right items had been bought before them. The last column leaves these out.

| shop | customers with | requests | list | right of ten | of them new | recserve over the list | of new items alone |
|---|---|---:|---|---:|---:|---:|---:|
| X5 | one order or more | 18,969 | best sellers | 0.7654 | 0.7654 | +1.7% (+0.8% to +2.6%) | +1.6% (+0.7% to +2.5%) |
| X5 | one order or more | 18,969 | BM25 | 0.7662 | 0.7662 | +1.6% (+0.2% to +3.0%) | +1.5% (+0.1% to +2.9%) |
| X5 | one order or more | 18,969 | recserve without `own` | 0.7784 | 0.7777 | | |
| X5 | several orders | 18,212 | best sellers | 0.7614 | 0.7614 | +1.8% (+0.9% to +2.7%) | +1.7% (+0.8% to +2.6%) |
| X5 | several orders | 18,212 | BM25 | 0.7757 | 0.7757 | -0.1% (-1.5% to +1.3%) | -0.2% (-1.6% to +1.2%) |
| X5 | several orders | 18,212 | recserve without `own` | 0.7751 | 0.7744 | | |
| X5 | one order | 757 | best sellers | 0.8613 | 0.8613 | -0.6% (-4.5% to +3.5%) | -0.6% (-4.5% to +3.5%) |
| X5 | one order | 757 | BM25 | 0.5376 | 0.5376 | +59.3% (+47.6% to +71.0%) | +59.3% (+47.6% to +71.0%) |
| X5 | one order | 757 | recserve without `own` | 0.8565 | 0.8565 | | |
| Ta-Feng | one order or more | 13,255 | best sellers | 0.2240 | 0.2240 | +15.7% (+13.2% to +18.1%) | +15.6% (+13.1% to +18.0%) |
| Ta-Feng | one order or more | 13,255 | BM25 | 0.2362 | 0.2362 | +9.7% (+5.4% to +13.7%) | +9.6% (+5.3% to +13.6%) |
| Ta-Feng | one order or more | 13,255 | recserve without `own` | 0.2591 | 0.2589 | | |
| Ta-Feng | several orders | 10,204 | best sellers | 0.2332 | 0.2332 | +14.9% (+12.2% to +17.6%) | +14.7% (+12.0% to +17.5%) |
| Ta-Feng | several orders | 10,204 | BM25 | 0.2540 | 0.2540 | +5.5% (+1.0% to +9.9%) | +5.3% (+0.9% to +9.7%) |
| Ta-Feng | several orders | 10,204 | recserve without `own` | 0.2679 | 0.2676 | | |
| Ta-Feng | one order | 3,051 | best sellers | 0.1931 | 0.1931 | +19.0% (+13.3% to +24.7%) | +19.0% (+13.3% to +24.7%) |
| Ta-Feng | one order | 3,051 | BM25 | 0.1767 | 0.1767 | +30.1% (+19.6% to +40.7%) | +30.1% (+19.6% to +40.7%) |
| Ta-Feng | one order | 3,051 | recserve without `own` | 0.2298 | 0.2298 | | |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. With those of each draw ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)), counted from answers made again, the changes above 10% have: X5, BM25: one order +59.3% (+44.8% to +76.1%); Ta-Feng, best sellers: one order or more +15.7% (+13.0% to +18.4%), several orders +14.9% (+12.0% to +17.9%), one order +19.0% (+12.9% to +25.6%); Ta-Feng, BM25: one order +30.1% (+18.5% to +43.4%). An end of the others at the two shops moves by 0.3 points at most. The last column moves alike.

## BM25 with more settings

`own_lists.py wider` at 6a02dfa0994c4249c5784422f9f463fff8aca62b, counted after the tables above, in no rule. Of the comparison's six settings the 28 days before had taken the sixth each time, which stands at the edge of the six. So 30 more were written down, after the tables above had been read and after a look at some of them on five periods of the Amazon categories, where they found more. The 28 days before take one of all 36, of equals the first. recserve is e0b7800, with `own` "auto" where bought items are allowed and without `own` where they are not. The best sellers above are those of the 14 days before the request with every item sold until then, since the bundle was built at that moment.

The settings are implicit's. K is the number of neighbours that an item keeps, itself as a rule among them, and all keeps every one; with a small K the best sellers fill many of the places. B 0 takes no account of how much an item sells. K1 0 counts a pair of a customer and an item once, and K1 100 nearly as often as it was bought.

| shop | items | customers with | requests | taken among | BM25, right of ten | recserve | recserve over BM25 |
|---|---|---|---:|---|---:|---:|---:|
| X5 | bought before or not | one order or more | 18,969 | the six: K 200, K1 1.2, B 0.2 | 2.6217 | 3.0732 | +17.2% (+16.6% to +17.9%) |
| X5 | bought before or not | one order or more | 18,969 | all: K 2, K1 100, B 0 | 2.6470 | 3.0732 | +16.1% (+15.5% to +16.7%) |
| X5 | bought before or not | several orders | 18,212 | the six: K 200, K1 1.2, B 0.2 | 2.6909 | 3.1462 | +16.9% (+16.3% to +17.6%) |
| X5 | bought before or not | several orders | 18,212 | all: K 2, K1 100, B 0 | 2.7005 | 3.1462 | +16.5% (+15.9% to +17.2%) |
| X5 | bought before or not | one order | 757 | the six: K 200, K1 1.2, B 0.2 | 0.9577 | 1.3153 | +37.3% (+30.7% to +43.9%) |
| X5 | bought before or not | one order | 757 | all: K 2, K1 100, B 0 | 1.3580 | 1.3153 | -3.1% (-6.2% to -0.1%) |
| X5 | new alone | one order or more | 18,969 | the six: K 200, K1 1.2, B 0.2 | 0.7662 | 0.7784 | +1.6% (+0.2% to +3.0%) |
| X5 | new alone | one order or more | 18,969 | all: K 10, K1 0, B 0 | 0.8143 | 0.7784 | -4.4% (-5.3% to -3.5%) |
| X5 | new alone | several orders | 18,212 | the six: K 200, K1 1.2, B 0.2 | 0.7757 | 0.7751 | -0.1% (-1.5% to +1.3%) |
| X5 | new alone | several orders | 18,212 | all: K 10, K1 0, B 0 | 0.8117 | 0.7751 | -4.5% (-5.4% to -3.6%) |
| X5 | new alone | one order | 757 | the six: K 200, K1 1.2, B 0.2 | 0.5376 | 0.8565 | +59.3% (+47.6% to +71.0%) |
| X5 | new alone | one order | 757 | all: K 10, K1 0, B 0 | 0.8758 | 0.8565 | -2.2% (-5.9% to +1.4%) |
| Ta-Feng | bought before or not | one order or more | 13,255 | the six: K 200, K1 1.2, B 0.2 | 0.8121 | 0.9441 | +16.3% (+14.9% to +17.6%) |
| Ta-Feng | bought before or not | one order or more | 13,255 | all: K 200, K1 1.2, B 0.2 | 0.8121 | 0.9441 | +16.3% (+14.9% to +17.6%) |
| Ta-Feng | bought before or not | several orders | 10,204 | the six: K 200, K1 1.2, B 0.2 | 0.9188 | 1.0704 | +16.5% (+15.1% to +18.0%) |
| Ta-Feng | bought before or not | several orders | 10,204 | all: K 200, K1 1.2, B 0.2 | 0.9188 | 1.0704 | +16.5% (+15.1% to +18.0%) |
| Ta-Feng | bought before or not | one order | 3,051 | the six: K 200, K1 1.2, B 0.2 | 0.4556 | 0.5220 | +14.6% (+10.6% to +18.5%) |
| Ta-Feng | bought before or not | one order | 3,051 | all: K 200, K1 1.2, B 0.2 | 0.4556 | 0.5220 | +14.6% (+10.6% to +18.5%) |
| Ta-Feng | new alone | one order or more | 13,255 | the six: K 200, K1 1.2, B 0.2 | 0.2362 | 0.2591 | +9.7% (+5.4% to +13.7%) |
| Ta-Feng | new alone | one order or more | 13,255 | all: K all, K1 1.2, B 0.1 | 0.3188 | 0.2591 | -18.7% (-21.4% to -16.1%) |
| Ta-Feng | new alone | several orders | 10,204 | the six: K 200, K1 1.2, B 0.2 | 0.2540 | 0.2679 | +5.5% (+1.0% to +9.9%) |
| Ta-Feng | new alone | several orders | 10,204 | all: K all, K1 1.2, B 0.1 | 0.3465 | 0.2679 | -22.7% (-25.6% to -19.9%) |
| Ta-Feng | new alone | one order | 3,051 | the six: K 200, K1 1.2, B 0.2 | 0.1767 | 0.2298 | +30.1% (+19.6% to +40.7%) |
| Ta-Feng | new alone | one order | 3,051 | all: K all, K1 1.2, B 0.1 | 0.2262 | 0.2298 | +1.6% (-6.1% to +9.1%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. With those of each draw ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)), counted from answers made again, the changes above 10% have: X5, bought before or not, the six: one order or more +17.2% (+16.5% to +17.9%), several orders +16.9% (+16.2% to +17.6%), one order +37.3% (+29.4% to +46.1%); X5, bought before or not, all: one order or more +16.1% (+15.4% to +16.8%), several orders +16.5% (+15.8% to +17.2%); X5, new alone, the six: one order +59.3% (+44.8% to +76.1%); Ta-Feng, bought before or not, the six: one order or more +16.3% (+14.8% to +17.8%), several orders +16.5% (+14.9% to +18.1%), one order +14.6% (+10.3% to +19.0%); Ta-Feng, new alone, the six: one order +30.1% (+18.5% to +43.4%); Ta-Feng, new alone, all: one order or more -18.7% (-21.1% to -16.3%), several orders -22.7% (-25.1% to -20.2%). At Ta-Feng "all" takes the sixth too with bought items allowed. An end of the others at the two shops moves by 0.4 points at most.

The same for the requests of D194, whose rule asks that `own` "auto" by the ranker of then lies above BM25 less 3% at X5. Its answers are deleted, so the change is without an interval.

| shop | requests | `own` "auto" of then | BM25 of the six, and the change | of all, and the change |
|---|---:|---:|---:|---:|
| Ta-Feng | 13,255 | 0.7962 | 0.8121, -2.0% | 0.8121, -2.0% |
| X5 | 18,968 | 3.0175 | 2.5786, +17.0% | 2.6208, +15.1% |

Right items of ten on the 28 days before, and which setting was taken of the six and of all:

| setting | X5, bought before or not, 16,160 customers | X5, new alone, 16,160 customers | Ta-Feng, bought before or not, 11,204 customers | Ta-Feng, new alone, 11,204 customers | X5, of D194, bought before or not, 16,136 customers |
|---|---:|---:|---:|---:|---:|
| K 20, K1 1.2, B 0.75 | 1.9972 | 0.4270 | 0.5669 | 0.1069 | 1.9872 |
| K 50, K1 1.2, B 0.75 | 2.0006 | 0.4388 | 0.5413 | 0.1057 | 1.9911 |
| K 200, K1 1.2, B 0.75 | 2.0045 | 0.4520 | 0.5167 | 0.1046 | 1.9955 |
| K 50, K1 100, B 0.8 | 1.3278 | 0.1221 | 0.3627 | 0.0200 | 1.3347 |
| K 200, K1 100, B 0.8 | 1.3517 | 0.1348 | 0.3675 | 0.0203 | 1.3555 |
| K 200, K1 1.2, B 0.2 | 2.5389, of the six | 0.8147, of the six | 0.7330, of the six, of all | 0.1975, of the six | 2.4999, of the six |
| K 20, K1 1.2, B 0 | 2.0095 | 0.8967 | 0.4467 | 0.1513 | 1.9900 |
| K 50, K1 1.2, B 0 | 2.0231 | 0.8973 | 0.4489 | 0.1501 | 2.0002 |
| K 200, K1 1.2, B 0 | 2.0241 | 0.8972 | 0.4726 | 0.1517 | 2.0018 |
| K 1000, K1 1.2, B 0 | 2.0243 | 0.8971 | 0.4815 | 0.1521 | 2.0020 |
| K all, K1 1.2, B 0 | 2.0242 | 0.8970 | 0.4824 | 0.1521 | 2.0020 |
| K 20, K1 0, B 0 | 2.0246 | 0.9009 | 0.4479 | 0.1512 | 2.0000 |
| K 50, K1 0, B 0 | 2.0347 | 0.9013 | 0.4487 | 0.1510 | 2.0117 |
| K 200, K1 0, B 0 | 2.0374 | 0.9009 | 0.4723 | 0.1519 | 2.0143 |
| K 1000, K1 0, B 0 | 2.0377 | 0.9008 | 0.4817 | 0.1525 | 2.0143 |
| K all, K1 0, B 0 | 2.0379 | 0.9007 | 0.4823 | 0.1526 | 2.0142 |
| K 20, K1 100, B 0 | 2.0121 | 0.8877 | 0.4564 | 0.1536 | 1.9960 |
| K 50, K1 100, B 0 | 2.0166 | 0.8897 | 0.4616 | 0.1531 | 2.0022 |
| K 200, K1 100, B 0 | 2.0186 | 0.8899 | 0.4823 | 0.1540 | 2.0037 |
| K 1000, K1 100, B 0 | 2.0198 | 0.8896 | 0.4907 | 0.1543 | 2.0050 |
| K all, K1 100, B 0 | 2.0197 | 0.8895 | 0.4919 | 0.1543 | 2.0051 |
| K 200, K1 1.2, B 0.1 | 2.5591 | 0.9274 | 0.7238 | 0.2101 | 2.5381 |
| K 1000, K1 1.2, B 0.1 | 2.5808 | 0.9278 | 0.7241 | 0.2150 | 2.5623 |
| K all, K1 1.2, B 0.1 | 2.5943 | 0.9264 | 0.7264 | 0.2158, of all | 2.5744 |
| K 2, K1 1.2, B 0 | 2.5350 | 0.8759 | 0.6473 | 0.1583 | 2.5092 |
| K 3, K1 1.2, B 0 | 2.4952 | 0.8830 | 0.6332 | 0.1706 | 2.4678 |
| K 5, K1 1.2, B 0 | 2.3869 | 0.8851 | 0.5790 | 0.1777 | 2.3751 |
| K 10, K1 1.2, B 0 | 1.9856 | 0.9014 | 0.4867 | 0.1623 | 1.9735 |
| K 2, K1 0, B 0 | 2.4994 | 0.8761 | 0.6438 | 0.1606 | 2.4717 |
| K 3, K1 0, B 0 | 2.4642 | 0.8785 | 0.6253 | 0.1691 | 2.4381 |
| K 5, K1 0, B 0 | 2.3705 | 0.8953 | 0.5767 | 0.1758 | 2.3510 |
| K 10, K1 0, B 0 | 1.9969 | 0.9279, of all | 0.4877 | 0.1632 | 1.9832 |
| K 2, K1 100, B 0 | 2.6599, of all | 0.7933 | 0.6607 | 0.1524 | 2.6270, of all |
| K 3, K1 100, B 0 | 2.6062 | 0.7110 | 0.6441 | 0.1674 | 2.5617 |
| K 5, K1 100, B 0 | 2.5077 | 0.7355 | 0.5886 | 0.1791 | 2.4219 |
| K 10, K1 100, B 0 | 1.9964 | 0.8700 | 0.4962 | 0.1556 | 1.9765 |

## Best sellers with the days chosen

`own_lists.py sellers` at 47c863c4def850890b851e4fd5a99fd9fa3fb2c6, counted after the tables above, in no rule. New items alone, asked without `own`. The best sellers had 14 days, which nobody had chosen, and a look at Amazon found more with 7. So the 28 days before choose the days: of 3, 7, 14 and 28 those with the most right items, of equals the nearest to 14, and if the shortest or the longest is taken, the next one beyond is tried too. This is against recserve, since the best sellers can only gain by it on the days that choose. An item stands by the number of customers who bought it in the days before the request, of equals the lower ID.

| shop | customers with | requests | days | best sellers, right of ten | recserve | recserve over them |
|---|---|---:|---|---:|---:|---:|
| X5 | one order or more | 18,969 | 2, taken | 0.7496 | 0.7784 | +3.8% (+3.0% to +4.7%) |
| X5 | one order or more | 18,969 | 14 | 0.7654 | 0.7784 | +1.7% (+0.8% to +2.6%) |
| X5 | several orders | 18,212 | 2, taken | 0.7453 | 0.7751 | +4.0% (+3.1% to +4.9%) |
| X5 | several orders | 18,212 | 14 | 0.7614 | 0.7751 | +1.8% (+0.9% to +2.7%) |
| X5 | one order | 757 | 2, taken | 0.8520 | 0.8565 | +0.5% (-3.6% to +4.8%) |
| X5 | one order | 757 | 14 | 0.8613 | 0.8565 | -0.6% (-4.5% to +3.5%) |
| Ta-Feng | one order or more | 13,255 | 14, taken | 0.2240 | 0.2591 | +15.7% (+13.2% to +18.1%) |
| Ta-Feng | one order or more | 13,255 | 14 | 0.2240 | 0.2591 | +15.7% (+13.2% to +18.1%) |
| Ta-Feng | several orders | 10,204 | 14, taken | 0.2332 | 0.2679 | +14.9% (+12.2% to +17.6%) |
| Ta-Feng | several orders | 10,204 | 14 | 0.2332 | 0.2679 | +14.9% (+12.2% to +17.6%) |
| Ta-Feng | one order | 3,051 | 14, taken | 0.1931 | 0.2298 | +19.0% (+13.3% to +24.7%) |
| Ta-Feng | one order | 3,051 | 14 | 0.1931 | 0.2298 | +19.0% (+13.3% to +24.7%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. With those of each draw ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)), counted from answers made again, the changes above 10% have: Ta-Feng, 14 days, which are also those taken: one order or more +15.7% (+13.0% to +18.4%), several orders +14.9% (+12.0% to +17.9%), one order +19.0% (+12.9% to +25.6%). An end of the others at the two shops moves by 0.2 points at most.

Right items of ten on the 28 days before, by days:

| shop | customers | days | right of ten | |
|---|---:|---:|---:|---|
| X5 | 16,160 | 1 | 0.8909 | |
| X5 | 16,160 | 2 | 0.8931 | taken |
| X5 | 16,160 | 3 | 0.8919 | |
| X5 | 16,160 | 7 | 0.8795 | |
| X5 | 16,160 | 14 | 0.8759 | |
| X5 | 16,160 | 28 | 0.8860 | |
| Ta-Feng | 11,204 | 3 | 0.1550 | |
| Ta-Feng | 11,204 | 7 | 0.1492 | |
| Ta-Feng | 11,204 | 14 | 0.1591 | taken |
| Ta-Feng | 11,204 | 28 | 0.1318 | |

## Best sellers with bought items allowed, and the places that BM25 leaves

`own_lists.py everyone` at ac3bb9a9d3f35cc1b1245bd01b3f11c4ad80ae7f, counted after the tables above, in no rule. The requests are the same, all customers. The best sellers are the same ten for everybody here, bought before or not, and the 28 days before choose their days by the rule above. recserve is `own` "auto"; its answers were deleted before this count, so there is no interval.

| shop | requests | days | best sellers, right of ten | recserve |
|---|---:|---|---:|---:|
| X5 | 18,969 | 14, taken | 1.8871 | 3.0732 |
| Ta-Feng | 13,255 | 14, taken | 0.3411 | 0.9441 |

On the 28 days before:

| shop | days | right of ten |
|---|---|---:|
| X5 | 3 | 1.8906 |
| X5 | 7 | 1.8906 |
| X5 | 14, taken | 1.8906 |
| X5 | 28 | 1.8906 |
| Ta-Feng | 3 | 0.2093 |
| Ta-Feng | 7 | 0.1861 |
| Ta-Feng | 14, taken | 0.2098 |
| Ta-Feng | 28 | 0.1603 |

BM25 fills the places that it leaves empty with best sellers. How many these are with the settings of "BM25 with more settings", and what it finds with the best sellers of 14 days, as there, and of the days taken:

| shop | items | setting | places left empty | right of ten, 14 days | days taken | right of ten with these |
|---|---|---|---:|---:|---:|---:|
| X5 | bought before or not | K 2, K1 100, B 0 | 3.38% | 2.6470 | 14 | 2.6470 |
| X5 | new alone | K 10, K1 0, B 0 | 0.29% | 0.8143 | 2 | 0.8137 |
| Ta-Feng | bought before or not | K 200, K1 1.2, B 0.2 | 0.01% | 0.8121 | 14 | 0.8121 |
| Ta-Feng | new alone | K all, K1 1.2, B 0.1 | 0.02% | 0.3188 | 14 | 0.3188 |

## Items new to the customer at two Amazon categories

`new_lists.py count` at f9ae38c4fc61d4b4639275cb5713b2191cc4cb24, counted after the result of D164, in no rule. The two categories had no part in the choice of recserve's method. 0.0% of the requests are for an item that the customer had bought before, which no list here can show. The requests are those of `confirm.md`: 618,967 events of the test files whose customer had one in the 365 days before, each asked for at its time, right if its item is among the ten. recserve is e0b7800 without `own`, with a bundle built every 28 days. Every list reads the rows before the request alone and leaves out what the customer had. 95% intervals over 10,000 draws of the customers.

- **best sellers:** by the customers who bought an item in the 14 days before the request, among the items of the bundle of the day, as the gateway answers a stranger
- **best sellers, every item:** the same with the items first sold since the bundle was built, which recserve cannot show
- **best sellers, days chosen:** every item, by the days before the request that had the most right items in the 28 days before, of 3, 7, 14 and 28, of equals the nearest to 14; when some period took the shortest or the longest, the next one beyond was tried too. The rule was written after the rows with 14 days had been read and 7 days had been seen to find more, so it is against recserve
- **BM25:** implicit's between items, fitted every 28 days on the rows that the bundle is built of, and asked with what the customer had bought until the request; its empty places get the best sellers of the first kind. Each 28 days take the setting with the most right items in the 28 days before: of the comparison's six, and of these and 12 more. The others were written down after the first had been read: 30 of 31 periods took the sixth, at the edge of the six, and a look at five periods found more beyond it
- **BM25, filled by the days chosen:** the same with all settings, its empty places filled with the best sellers of the days that the period takes, every item, also on the 28 days that choose its setting. Asked for after the row above had been read, and against recserve

The settings: 1: K 20, K1 1.2, B 0.75; 2: K 50, K1 1.2, B 0.75; 3: K 200, K1 1.2, B 0.75; 4: K 50, K1 100, B 0.8; 5: K 200, K1 100, B 0.8; 6: K 200, K1 1.2, B 0.2; 7: K 20, K1 1.2, B 0; 8: K 50, K1 1.2, B 0; 9: K 200, K1 1.2, B 0; 10: K 1000, K1 1.2, B 0; 11: K all, K1 1.2, B 0; 22: K 200, K1 1.2, B 0.1; 23: K 1000, K1 1.2, B 0.1; 24: K all, K1 1.2, B 0.1; 25: K 2, K1 1.2, B 0; 26: K 3, K1 1.2, B 0; 27: K 5, K1 1.2, B 0; 28: K 10, K1 1.2, B 0.

| data | customers with | requests | list | right of ten | recserve | recserve over the list |
|---|---|---:|---|---:|---:|---:|
| Cell_Phones_and_Accessories | one order or more | 232,375 | best sellers | 0.0165 | 0.0305 | +84.5% (+80.0% to +89.0%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | best sellers, every item | 0.0177 | 0.0305 | +72.1% (+67.6% to +76.5%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | best sellers, days chosen | 0.0189 | 0.0305 | +61.5% (+57.1% to +65.8%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, of six settings | 0.0177 | 0.0305 | +71.9% (+67.9% to +75.9%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, of all settings | 0.0212 | 0.0305 | +43.5% (+40.2% to +46.8%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, filled by the days chosen | 0.0219 | 0.0305 | +39.0% (+35.8% to +42.3%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | best sellers | 0.0168 | 0.0312 | +85.5% (+80.3% to +90.9%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | best sellers, every item | 0.0183 | 0.0312 | +71.1% (+66.1% to +76.3%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | best sellers, days chosen | 0.0198 | 0.0312 | +57.5% (+52.6% to +62.5%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, of six settings | 0.0182 | 0.0312 | +71.9% (+67.3% to +76.6%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, of all settings | 0.0212 | 0.0312 | +47.6% (+43.8% to +51.5%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, filled by the days chosen | 0.0218 | 0.0312 | +43.1% (+39.3% to +47.0%) |
| Cell_Phones_and_Accessories | one order | 59,551 | best sellers | 0.0155 | 0.0282 | +81.4% (+73.9% to +89.0%) |
| Cell_Phones_and_Accessories | one order | 59,551 | best sellers, every item | 0.0161 | 0.0282 | +75.3% (+67.8% to +82.9%) |
| Cell_Phones_and_Accessories | one order | 59,551 | best sellers, days chosen | 0.0160 | 0.0282 | +75.7% (+67.9% to +83.4%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, of six settings | 0.0164 | 0.0282 | +71.8% (+64.0% to +79.8%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, of all settings | 0.0214 | 0.0282 | +31.7% (+26.1% to +37.4%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, filled by the days chosen | 0.0221 | 0.0282 | +27.3% (+21.8% to +33.0%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | best sellers | 0.0099 | 0.0192 | +94.3% (+89.5% to +99.1%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | best sellers, every item | 0.0110 | 0.0192 | +74.4% (+69.8% to +78.9%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | best sellers, days chosen | 0.0119 | 0.0192 | +61.0% (+56.7% to +65.5%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, of six settings | 0.0142 | 0.0192 | +35.2% (+31.8% to +38.6%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, of all settings | 0.0171 | 0.0192 | +12.0% (+9.2% to +14.8%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, filled by the days chosen | 0.0174 | 0.0192 | +10.2% (+7.5% to +13.1%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | best sellers | 0.0103 | 0.0205 | +98.6% (+93.2% to +104.1%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | best sellers, every item | 0.0117 | 0.0205 | +74.8% (+69.8% to +80.0%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | best sellers, days chosen | 0.0128 | 0.0205 | +60.0% (+55.1% to +64.9%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, of six settings | 0.0152 | 0.0205 | +34.5% (+30.8% to +38.2%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, of all settings | 0.0176 | 0.0205 | +16.4% (+13.1% to +19.6%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, filled by the days chosen | 0.0179 | 0.0205 | +14.5% (+11.3% to +17.7%) |
| Patio_Lawn_and_Garden | one order | 76,445 | best sellers | 0.0081 | 0.0139 | +72.0% (+62.3% to +81.8%) |
| Patio_Lawn_and_Garden | one order | 76,445 | best sellers, every item | 0.0081 | 0.0139 | +71.5% (+61.4% to +81.5%) |
| Patio_Lawn_and_Garden | one order | 76,445 | best sellers, days chosen | 0.0083 | 0.0139 | +67.4% (+57.5% to +77.5%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, of six settings | 0.0100 | 0.0139 | +39.3% (+30.4% to +48.7%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, of all settings | 0.0152 | 0.0139 | -8.7% (-14.7% to -2.6%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, filled by the days chosen | 0.0154 | 0.0139 | -9.7% (-15.6% to -3.5%) |
| the categories together | one order or more | 618,967 | best sellers | 0.0124 | 0.0234 | +89.4% (+86.1% to +92.7%) |
| the categories together | one order or more | 618,967 | best sellers, every item | 0.0135 | 0.0234 | +73.2% (+70.0% to +76.4%) |
| the categories together | one order or more | 618,967 | best sellers, days chosen | 0.0145 | 0.0234 | +61.2% (+58.1% to +64.4%) |
| the categories together | one order or more | 618,967 | BM25, of six settings | 0.0155 | 0.0234 | +50.9% (+48.3% to +53.5%) |
| the categories together | one order or more | 618,967 | BM25, of all settings | 0.0187 | 0.0234 | +25.4% (+23.3% to +27.6%) |
| the categories together | one order or more | 618,967 | BM25, filled by the days chosen | 0.0191 | 0.0234 | +22.6% (+20.6% to +24.8%) |
| the categories together | several orders | 482,971 | best sellers | 0.0126 | 0.0243 | +92.4% (+88.6% to +96.2%) |
| the categories together | several orders | 482,971 | best sellers, every item | 0.0141 | 0.0243 | +73.1% (+69.5% to +76.7%) |
| the categories together | several orders | 482,971 | best sellers, days chosen | 0.0153 | 0.0243 | +58.8% (+55.4% to +62.3%) |
| the categories together | several orders | 482,971 | BM25, of six settings | 0.0163 | 0.0243 | +49.4% (+46.7% to +52.2%) |
| the categories together | several orders | 482,971 | BM25, of all settings | 0.0189 | 0.0243 | +28.9% (+26.5% to +31.3%) |
| the categories together | several orders | 482,971 | BM25, filled by the days chosen | 0.0193 | 0.0243 | +26.1% (+23.7% to +28.4%) |
| the categories together | one order | 135,996 | best sellers | 0.0113 | 0.0202 | +77.6% (+71.5% to +83.6%) |
| the categories together | one order | 135,996 | best sellers, every item | 0.0116 | 0.0202 | +73.8% (+67.7% to +79.8%) |
| the categories together | one order | 135,996 | best sellers, days chosen | 0.0117 | 0.0202 | +72.4% (+66.1% to +78.5%) |
| the categories together | one order | 135,996 | BM25, of six settings | 0.0128 | 0.0202 | +57.5% (+51.5% to +63.5%) |
| the categories together | one order | 135,996 | BM25, of all settings | 0.0179 | 0.0202 | +12.4% (+8.2% to +16.6%) |
| the categories together | one order | 135,996 | BM25, filled by the days chosen | 0.0183 | 0.0202 | +9.9% (+5.7% to +14.0%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. [The next section](#the-same-with-a-bm25-that-weighs-recent-purchases-and-sales-more) has them over those of each draw ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

The best sellers' days by period. Cell_Phones_and_Accessories: 28, 14, 14, 7, 7, 7, 7, 7, 7, 3, 7, 28, 28, 28, 448; right items of all the periods' 28 days before, by days: 2: 3,930, 3: 4,270, 7: 4,593, 14: 4,348, 28: 3,890, 56: 3,401, 112: 3,031, 224: 2,642, 448: 2,343, 1095: 1,394; Patio_Lawn_and_Garden: 28, 56, 14, 14, 14, 7, 7, 7, 3, 3, 2, 14, 448, 1095, 1095, 112; right items of all the periods' 28 days before, by days: 1: 3,696, 2: 4,442, 3: 4,746, 7: 4,979, 14: 4,661, 28: 4,123, 56: 3,267, 112: 2,561, 224: 2,185, 448: 2,282, 1095: 1,915.

BM25's setting by period. Cell_Phones_and_Accessories, BM25, of six settings: 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 2. Cell_Phones_and_Accessories, BM25, of all settings: 26, 26, 27, 9, 26, 24, 27, 8, 25, 11, 9, 10, 9, 22, 8. Cell_Phones_and_Accessories, BM25, filled by the days chosen: 26, 25, 27, 26, 26, 24, 27, 25, 25, 11, 9, 10, 9, 22, 8. Cell_Phones_and_Accessories, places of the last of these that the best sellers fill: 27.8%. Patio_Lawn_and_Garden, BM25, of six settings: 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6. Patio_Lawn_and_Garden, BM25, of all settings: 28, 7, 11, 10, 8, 26, 26, 26, 9, 10, 28, 8, 8, 10, 10, 6. Patio_Lawn_and_Garden, BM25, filled by the days chosen: 28, 7, 11, 10, 27, 26, 26, 26, 25, 10, 28, 8, 8, 10, 10, 6. Patio_Lawn_and_Garden, places of the last of these that the best sellers fill: 10.8%.

Requests with fewer than ten items: Cell_Phones_and_Accessories best sellers 0.00%, best sellers, every item 0.00%, BM25, of six settings 0.00%, BM25, of all settings 0.00%, BM25, filled by the days chosen 0.00%, best sellers, days chosen 0.00%; Patio_Lawn_and_Garden best sellers 0.00%, best sellers, every item 0.00%, BM25, of six settings 0.00%, BM25, of all settings 0.00%, BM25, filled by the days chosen 0.00%, best sellers, days chosen 0.00%.

## The same with a BM25 that weighs recent purchases and sales more

`new_lists.py count` at ff3d899144bec4fb7a790d0f6c35daca2b26ea3f, counted after the tables above, in no rule. An independent reader had found this list on the same requests, with a program of their own; this one was written from their words. The requests, recserve's answers and the other lists are those of the section above, asked and counted again. The 95% intervals are over 10,000 draws of the customers, each draw's change over its own right items of the list. Above they were over those of the whole sample, which made them too narrow (D267).

- **BM25, recent purchases and sales weighed more:** two items are as near as the sum of w² over the customers who had both in the days before the period, w being ln(items) - ln(1 + the customer's items). That is BM25's weight with B 0 where nobody has an item twice. An item keeps its K nearest, itself one of them, or all. A request at a time t scores an item by (1 + its sales in the days before t) ^ power × the sum of its nearness to each item that the customer had before t, however long ago, times ½ ^ (days since / half-life). What the customer had is left out. The empty places get the best sellers of the days that the period takes, every item. Of equals the item with the higher number, the IDs sorted as text
- **Its settings:** the rows of 1,095 or 365 days, K 20 or all, a half-life of 30 or 120 days or none, and the sales of 7 or 30 days to the power ½ or 1, or none: 60. Each 28 days take the one with the most right items in the 28 days before, by the model of their start and with the period's own best sellers in the empty places, of equals the first in the table of the 60 below

| data | customers with | requests | list | right of ten | recserve | recserve over the list |
|---|---|---:|---|---:|---:|---:|
| Cell_Phones_and_Accessories | one order or more | 232,375 | best sellers | 0.0165 | 0.0305 | +84.5% (+78.8% to +90.5%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | best sellers, every item | 0.0177 | 0.0305 | +72.1% (+66.6% to +77.8%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | best sellers, days chosen | 0.0189 | 0.0305 | +61.5% (+56.2% to +67.0%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, of six settings | 0.0177 | 0.0305 | +71.9% (+66.7% to +77.4%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, of all settings | 0.0212 | 0.0305 | +43.5% (+39.7% to +47.5%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, filled by the days chosen | 0.0219 | 0.0305 | +39.0% (+35.3% to +42.9%) |
| Cell_Phones_and_Accessories | one order or more | 232,375 | BM25, recent purchases and sales weighed more | 0.0290 | 0.0305 | +5.0% (+2.7% to +7.3%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | best sellers | 0.0168 | 0.0312 | +85.5% (+78.7% to +92.9%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | best sellers, every item | 0.0183 | 0.0312 | +71.1% (+64.7% to +77.8%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | best sellers, days chosen | 0.0198 | 0.0312 | +57.5% (+51.6% to +63.9%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, of six settings | 0.0182 | 0.0312 | +71.9% (+65.9% to +78.1%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, of all settings | 0.0212 | 0.0312 | +47.6% (+43.1% to +52.4%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, filled by the days chosen | 0.0218 | 0.0312 | +43.1% (+38.7% to +47.7%) |
| Cell_Phones_and_Accessories | several orders | 172,824 | BM25, recent purchases and sales weighed more | 0.0298 | 0.0312 | +4.8% (+2.2% to +7.4%) |
| Cell_Phones_and_Accessories | one order | 59,551 | best sellers | 0.0155 | 0.0282 | +81.4% (+71.7% to +92.0%) |
| Cell_Phones_and_Accessories | one order | 59,551 | best sellers, every item | 0.0161 | 0.0282 | +75.3% (+65.7% to +85.8%) |
| Cell_Phones_and_Accessories | one order | 59,551 | best sellers, days chosen | 0.0160 | 0.0282 | +75.7% (+65.8% to +86.6%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, of six settings | 0.0164 | 0.0282 | +71.8% (+61.8% to +82.7%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, of all settings | 0.0214 | 0.0282 | +31.7% (+25.4% to +38.5%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, filled by the days chosen | 0.0221 | 0.0282 | +27.3% (+21.3% to +33.9%) |
| Cell_Phones_and_Accessories | one order | 59,551 | BM25, recent purchases and sales weighed more | 0.0266 | 0.0282 | +5.8% (+1.3% to +10.8%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | best sellers | 0.0099 | 0.0192 | +94.3% (+87.7% to +101.0%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | best sellers, every item | 0.0110 | 0.0192 | +74.4% (+68.5% to +80.5%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | best sellers, days chosen | 0.0119 | 0.0192 | +61.0% (+55.4% to +66.8%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, of six settings | 0.0142 | 0.0192 | +35.2% (+31.2% to +39.3%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, of all settings | 0.0171 | 0.0192 | +12.0% (+9.0% to +15.0%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, filled by the days chosen | 0.0174 | 0.0192 | +10.2% (+7.4% to +13.3%) |
| Patio_Lawn_and_Garden | one order or more | 386,592 | BM25, recent purchases and sales weighed more | 0.0199 | 0.0192 | -3.6% (-5.8% to -1.3%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | best sellers | 0.0103 | 0.0205 | +98.6% (+91.5% to +106.3%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | best sellers, every item | 0.0117 | 0.0205 | +74.8% (+68.3% to +81.7%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | best sellers, days chosen | 0.0128 | 0.0205 | +60.0% (+54.0% to +66.3%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, of six settings | 0.0152 | 0.0205 | +34.5% (+30.3% to +39.0%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, of all settings | 0.0176 | 0.0205 | +16.4% (+12.9% to +19.9%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, filled by the days chosen | 0.0179 | 0.0205 | +14.5% (+11.1% to +18.0%) |
| Patio_Lawn_and_Garden | several orders | 310,147 | BM25, recent purchases and sales weighed more | 0.0211 | 0.0205 | -3.0% (-5.4% to -0.5%) |
| Patio_Lawn_and_Garden | one order | 76,445 | best sellers | 0.0081 | 0.0139 | +72.0% (+59.9% to +85.5%) |
| Patio_Lawn_and_Garden | one order | 76,445 | best sellers, every item | 0.0081 | 0.0139 | +71.5% (+59.1% to +85.2%) |
| Patio_Lawn_and_Garden | one order | 76,445 | best sellers, days chosen | 0.0083 | 0.0139 | +67.4% (+55.1% to +81.1%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, of six settings | 0.0100 | 0.0139 | +39.3% (+29.1% to +51.2%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, of all settings | 0.0152 | 0.0139 | -8.7% (-14.3% to -2.6%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, filled by the days chosen | 0.0154 | 0.0139 | -9.7% (-15.2% to -3.6%) |
| Patio_Lawn_and_Garden | one order | 76,445 | BM25, recent purchases and sales weighed more | 0.0149 | 0.0139 | -6.8% (-12.2% to -1.0%) |
| the categories together | one order or more | 618,967 | best sellers | 0.0124 | 0.0234 | +89.4% (+85.0% to +93.9%) |
| the categories together | one order or more | 618,967 | best sellers, every item | 0.0135 | 0.0234 | +73.2% (+69.1% to +77.5%) |
| the categories together | one order or more | 618,967 | best sellers, days chosen | 0.0145 | 0.0234 | +61.2% (+57.3% to +65.4%) |
| the categories together | one order or more | 618,967 | BM25, of six settings | 0.0155 | 0.0234 | +50.9% (+47.7% to +54.1%) |
| the categories together | one order or more | 618,967 | BM25, of all settings | 0.0187 | 0.0234 | +25.4% (+23.1% to +27.9%) |
| the categories together | one order or more | 618,967 | BM25, filled by the days chosen | 0.0191 | 0.0234 | +22.6% (+20.4% to +25.0%) |
| the categories together | one order or more | 618,967 | BM25, recent purchases and sales weighed more | 0.0233 | 0.0234 | +0.4% (-1.2% to +2.1%) |
| the categories together | several orders | 482,971 | best sellers | 0.0126 | 0.0243 | +92.4% (+87.3% to +97.6%) |
| the categories together | several orders | 482,971 | best sellers, every item | 0.0141 | 0.0243 | +73.1% (+68.5% to +77.9%) |
| the categories together | several orders | 482,971 | best sellers, days chosen | 0.0153 | 0.0243 | +58.8% (+54.6% to +63.4%) |
| the categories together | several orders | 482,971 | BM25, of six settings | 0.0163 | 0.0243 | +49.4% (+46.0% to +53.0%) |
| the categories together | several orders | 482,971 | BM25, of all settings | 0.0189 | 0.0243 | +28.9% (+26.1% to +31.7%) |
| the categories together | several orders | 482,971 | BM25, filled by the days chosen | 0.0193 | 0.0243 | +26.1% (+23.4% to +28.8%) |
| the categories together | several orders | 482,971 | BM25, recent purchases and sales weighed more | 0.0242 | 0.0243 | +0.4% (-1.4% to +2.2%) |
| the categories together | one order | 135,996 | best sellers | 0.0113 | 0.0202 | +77.6% (+69.8% to +86.1%) |
| the categories together | one order | 135,996 | best sellers, every item | 0.0116 | 0.0202 | +73.8% (+66.0% to +82.0%) |
| the categories together | one order | 135,996 | best sellers, days chosen | 0.0117 | 0.0202 | +72.4% (+64.4% to +80.8%) |
| the categories together | one order | 135,996 | BM25, of six settings | 0.0128 | 0.0202 | +57.5% (+50.2% to +65.3%) |
| the categories together | one order | 135,996 | BM25, of all settings | 0.0179 | 0.0202 | +12.4% (+8.1% to +17.0%) |
| the categories together | one order | 135,996 | BM25, filled by the days chosen | 0.0183 | 0.0202 | +9.9% (+5.6% to +14.3%) |
| the categories together | one order | 135,996 | BM25, recent purchases and sales weighed more | 0.0201 | 0.0202 | +0.5% (-3.0% to +4.1%) |

What weakens the comparison with the last list, both categories together. The range of its 60 settings was written after the reader had looked at how long a history helps in three periods, the fourth and the ninth of Cell_Phones_and_Accessories and the fourth of Patio_Lawn_and_Garden. Where a half of the customers chooses the settings, all of them have chosen the days of the best sellers in the empty places.

| | requests | right of ten | recserve | recserve over it |
|---|---:|---:|---:|---:|
| without the 3 periods seen before | 525,763 | 0.0231 | 0.0232 | +0.3% (-1.4% to +2.1%) |
| one half of the customers chooses, counted on the other | 312,545 | 0.0237 | 0.0235 | -0.8% (-2.9% to +1.5%) |
| the other half chooses, counted on the first | 306,422 | 0.0230 | 0.0233 | +1.1% (-1.1% to +3.5%) |
| the best of the 60 settings for all periods, known afterwards | 618,967 | 0.0238 | 0.0234 | -1.7% (-3.2% to -0.1%) |

Right items of each setting in all 31 periods. recserve has 14,487. The columns are the days and the power of the sales.

| rows of days | K | half-life | none | 7, ½ | 7, 1 | 30, ½ | 30, 1 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,095 | all | none | 11,190 | 12,898 | 12,507 | 12,458 | 11,724 |
| 1,095 | all | 30 | 12,586 | 14,601 | 13,742 | 14,085 | 12,744 |
| 1,095 | all | 120 | 12,700 | 14,732 | 13,871 | 14,211 | 12,778 |
| 1,095 | 20 | none | 10,981 | 12,258 | 12,067 | 12,354 | 11,984 |
| 1,095 | 20 | 30 | 12,280 | 13,627 | 13,404 | 13,620 | 13,202 |
| 1,095 | 20 | 120 | 12,507 | 13,988 | 13,593 | 13,967 | 13,375 |
| 365 | all | none | 10,713 | 12,960 | 12,484 | 12,665 | 11,831 |
| 365 | all | 30 | 10,952 | 13,232 | 12,864 | 12,944 | 12,215 |
| 365 | all | 120 | 11,113 | 13,402 | 12,980 | 13,153 | 12,356 |
| 365 | 20 | none | 10,372 | 12,007 | 11,646 | 12,019 | 11,562 |
| 365 | 20 | 30 | 10,695 | 12,174 | 12,005 | 12,155 | 11,916 |
| 365 | 20 | 120 | 10,855 | 12,451 | 12,258 | 12,510 | 12,157 |

The settings by period, as days of rows / K / half-life / sales. Cell_Phones_and_Accessories: 1095 / all / 120 / 7, ½; 365 / all / 120 / 7, ½; 1095 / all / 30 / 30, ½; 1095 / all / 120 / 30, ½; 1095 / all / 120 / 7, ½; 1095 / all / 30 / 7, ½; 365 / 20 / 120 / 30, ½; 1095 / all / 30 / 7, 1; 1095 / all / 120 / 7, 1; 1095 / all / 120 / 7, 1; 1095 / all / 30 / 30, ½; 1095 / all / 120 / 7, 1; 1095 / 20 / none / 30, ½; 1095 / all / 30 / 30, 1; 1095 / 20 / none / none. Patio_Lawn_and_Garden: 1095 / all / 120 / 7, ½; 1095 / 20 / 120 / 30, ½; 1095 / 20 / 120 / 7, ½; 1095 / all / 30 / 7, ½; 1095 / 20 / 120 / 30, ½; 1095 / all / 30 / 7, ½; 1095 / all / 30 / 7, ½; 1095 / all / 120 / 7, ½; 1095 / all / 30 / 7, ½; 1095 / all / 120 / 7, ½; 1095 / all / 30 / 7, ½; 1095 / all / 120 / 7, ½; 1095 / 20 / none / 30, ½; 1095 / all / 120 / 7, ½; 1095 / all / none / none; 1095 / all / none / 7, ½.

What each of the three is worth, right of ten, with the settings chosen for each period and with one for all:

| | chosen | one |
|---|---:|---:|
| with all three | 0.0233 | 0.0238 |
| without the sales | 0.0205 | 0.0205 |
| without the halving | 0.0216 | 0.0208 |
| with 20 neighbours in place of all | 0.0224 | 0.0226 |
| without any of the three | 0.0187 | 0.0177 |

The same list at X5 and Ta-Feng, new items alone, all customers asked at the start of the last 28 days. All rows before it count, an item bought x times weighs x × 2.2 / (1.2 + x) × w, each purchase of the customer's own is halved by its own age, and an item's sales are its customers. The best sellers of 56 days were counted afterwards and no rule takes them: at Ta-Feng the 14 days before the judged ones hold the buying before a holiday.

| shop | customers with | requests | list | right of ten | recserve | recserve over the list |
|---|---|---:|---|---:|---:|---:|
| X5 | one order or more | 18,969 | best sellers of 14 days | 0.7654 | 0.7784 | +1.7% (+0.8% to +2.6%) |
| X5 | one order or more | 18,969 | BM25, K 10, K1 0, B 0 | 0.8143 | 0.7784 | -4.4% (-5.2% to -3.6%) |
| X5 | one order or more | 18,969 | BM25, recent purchases and sales weighed more | 0.7799 | 0.7784 | -0.2% (-1.1% to +0.7%) |
| X5 | one order or more | 18,969 | best sellers of 56 days, seen afterwards | 0.7760 | 0.7784 | +0.3% (-0.6% to +1.2%) |
| X5 | several orders | 18,212 | best sellers of 14 days | 0.7614 | 0.7751 | +1.8% (+0.9% to +2.7%) |
| X5 | several orders | 18,212 | BM25, K 10, K1 0, B 0 | 0.8117 | 0.7751 | -4.5% (-5.4% to -3.6%) |
| X5 | several orders | 18,212 | BM25, recent purchases and sales weighed more | 0.7766 | 0.7751 | -0.2% (-1.1% to +0.7%) |
| X5 | several orders | 18,212 | best sellers of 56 days, seen afterwards | 0.7723 | 0.7751 | +0.4% (-0.6% to +1.3%) |
| X5 | one order | 757 | best sellers of 14 days | 0.8613 | 0.8565 | -0.6% (-4.4% to +3.7%) |
| X5 | one order | 757 | BM25, K 10, K1 0, B 0 | 0.8758 | 0.8565 | -2.2% (-5.7% to +1.5%) |
| X5 | one order | 757 | BM25, recent purchases and sales weighed more | 0.8600 | 0.8565 | -0.4% (-4.1% to +3.6%) |
| X5 | one order | 757 | best sellers of 56 days, seen afterwards | 0.8626 | 0.8565 | -0.7% (-4.6% to +3.5%) |
| Ta-Feng | one order or more | 13,255 | best sellers of 14 days | 0.2240 | 0.2591 | +15.7% (+13.0% to +18.4%) |
| Ta-Feng | one order or more | 13,255 | BM25, K all, K1 1.2, B 0.1 | 0.3188 | 0.2591 | -18.7% (-21.1% to -16.3%) |
| Ta-Feng | one order or more | 13,255 | BM25, recent purchases and sales weighed more | 0.2996 | 0.2591 | -13.5% (-15.5% to -11.5%) |
| Ta-Feng | one order or more | 13,255 | best sellers of 56 days, seen afterwards | 0.3175 | 0.2591 | -18.4% (-20.7% to -16.1%) |
| Ta-Feng | several orders | 10,204 | best sellers of 14 days | 0.2332 | 0.2679 | +14.9% (+12.0% to +17.9%) |
| Ta-Feng | several orders | 10,204 | BM25, K all, K1 1.2, B 0.1 | 0.3465 | 0.2679 | -22.7% (-25.1% to -20.2%) |
| Ta-Feng | several orders | 10,204 | BM25, recent purchases and sales weighed more | 0.3122 | 0.2679 | -14.2% (-16.4% to -11.9%) |
| Ta-Feng | several orders | 10,204 | best sellers of 56 days, seen afterwards | 0.3348 | 0.2679 | -20.0% (-22.4% to -17.5%) |
| Ta-Feng | one order | 3,051 | best sellers of 14 days | 0.1931 | 0.2298 | +19.0% (+12.9% to +25.6%) |
| Ta-Feng | one order | 3,051 | BM25, K all, K1 1.2, B 0.1 | 0.2262 | 0.2298 | +1.6% (-5.9% to +9.5%) |
| Ta-Feng | one order | 3,051 | BM25, recent purchases and sales weighed more | 0.2573 | 0.2298 | -10.7% (-15.0% to -6.3%) |
| Ta-Feng | one order | 3,051 | best sellers of 56 days, seen afterwards | 0.2599 | 0.2298 | -11.6% (-17.0% to -6.1%) |

Its right items of ten on the 28 days before, by K / half-life / sales. X5, 16,160 customers, the best sellers of 2 days in the empty places: all / none / none: 0.8971; all / none / 7, ½: 0.9004; all / none / 7, 1: 0.9020; all / none / 30, ½: 0.8963; all / none / 30, 1: 0.8936; all / 30 / none: 0.8972; all / 30 / 7, ½: 0.9002; all / 30 / 7, 1: 0.9017; all / 30 / 30, ½: 0.8966; all / 30 / 30, 1: 0.8941; all / 120 / none: 0.8967; all / 120 / 7, ½: 0.9004; all / 120 / 7, 1: 0.9020; all / 120 / 30, ½: 0.8963; all / 120 / 30, 1: 0.8940; 20 / none / none: 0.8967; 20 / none / 7, ½: 0.9009; 20 / none / 7, 1: 0.9021; 20 / none / 30, ½: 0.8968; 20 / none / 30, 1: 0.8947; 20 / 30 / none: 0.8970; 20 / 30 / 7, ½: 0.9011; 20 / 30 / 7, 1: 0.9030, taken; 20 / 30 / 30, ½: 0.8975; 20 / 30 / 30, 1: 0.8949; 20 / 120 / none: 0.8972; 20 / 120 / 7, ½: 0.9007; 20 / 120 / 7, 1: 0.9022; 20 / 120 / 30, ½: 0.8970; 20 / 120 / 30, 1: 0.8949. Ta-Feng, 11,204 customers, the best sellers of 14 days in the empty places: all / none / none: 0.1521; all / none / 7, ½: 0.1888, taken; all / none / 7, 1: 0.1870; all / none / 30, ½: 0.1476; all / none / 30, 1: 0.1423; all / 30 / none: 0.1518; all / 30 / 7, ½: 0.1880; all / 30 / 7, 1: 0.1875; all / 30 / 30, ½: 0.1474; all / 30 / 30, 1: 0.1428; all / 120 / none: 0.1514; all / 120 / 7, ½: 0.1881; all / 120 / 7, 1: 0.1871; all / 120 / 30, ½: 0.1472; all / 120 / 30, 1: 0.1424; 20 / none / none: 0.1513; 20 / none / 7, ½: 0.1766; 20 / none / 7, 1: 0.1848; 20 / none / 30, ½: 0.1456; 20 / none / 30, 1: 0.1467; 20 / 30 / none: 0.1527; 20 / 30 / 7, ½: 0.1765; 20 / 30 / 7, 1: 0.1836; 20 / 30 / 30, ½: 0.1460; 20 / 30 / 30, 1: 0.1456; 20 / 120 / none: 0.1524; 20 / 120 / 7, ½: 0.1756; 20 / 120 / 7, 1: 0.1848; 20 / 120 / 30, ½: 0.1453; 20 / 120 / 30, 1: 0.1469.
