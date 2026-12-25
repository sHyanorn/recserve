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
