# Validation period of the shop comparison

The settings of [the registration](../../docs/registration/shop-comparison.md), each run once with seed 1 on the 28 days from the validation cut. A figure is the number of right items among the ten shown, a mean over the customers of the group, with its 95% interval over customers. Right is an item that the customer bought in the period and never before. The setting with the highest mean among customers with several orders is taken for the test period and stands in `chosen.json`. The test period is closed. In the tables `recserve` is 0.3.0 with ALS and `sequence` the same with seqrec-lab's model (0299953) in the place of ALS's vectors.

These figures chose the settings, so those of the chosen ones are too high on average. The comparison is the one on the test period.

With setting 1, which is its template, Gorse shows a customer without an order the newest items. In every other row that customer sees best sellers.

Sources, with their terms as read on 2026-12-23:

- `uci`: [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), Chen, 2012, doi 10.24432/C5CG6D. "This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license."
- `cosmetics`: [eCommerce Events History in Cosmetics Shop](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop) by [REES46](https://rees46.com). "You can use this dataset for free. Just mention the source of it"
- `electronics`: [eCommerce purchase history from electronics store](https://www.kaggle.com/datasets/mkechinov/ecommerce-purchase-history-from-electronics-store) by [REES46](https://rees46.com). "You can use this dataset for free. Just mention the source of it"

## Chosen

| | best sellers | implicit BM25 | implicit ALS | recserve 0.3.0 with ALS | recserve 0.3.0 with the sequence model | Gorse 0.5.11 |
|---|---:|---:|---:|---:|---:|---:|
| `uci` | 1 | 1 | 2 | 1 | 3 | 6 |
| `cosmetics` | 1 | 6 | 3 | 6 | 1 | 5 |
| `electronics` | 1 | 6 | 3 | 1 | 3 | 1 |

## `uci`

| system | setting | several orders, 937 customers | one order, 121 customers | none, 208 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 1 | 0.3255 (0.2807 to 0.3735) | 0.6694 (0.4711 to 0.8926) | 0.7067 (0.5673 to 0.8558) | 1: 0.3255 |
| als | 2 | 0.4482 (0.3970 to 0.5016) | 0.8347 (0.6116 to 1.0661) | 0.7067 (0.5673 to 0.8558) | 1: 0.4482 |
| als | 3 | 0.3682 (0.3191 to 0.4184) | 0.8264 (0.6033 to 1.0661) | 0.7067 (0.5673 to 0.8558) | 1: 0.3682 |
| als | 4 | 0.3778 (0.3319 to 0.4248) | 0.8843 (0.6612 to 1.1240) | 0.7067 (0.5673 to 0.8558) | 1: 0.3778 |
| als | 5 | 0.2604 (0.2209 to 0.3020) | 0.8017 (0.6116 to 0.9919) | 0.7067 (0.5673 to 0.8558) | 1: 0.2604 |
| als | 6 | 0.3469 (0.3010 to 0.3949) | 0.7190 (0.5041 to 0.9506) | 0.7067 (0.5673 to 0.8558) | 1: 0.3469 |
| best | 1 | 0.4717 (0.4205 to 0.5251) | 0.4876 (0.3554 to 0.6281) | 0.7067 (0.5673 to 0.8558) | 1: 0.4717 |
| bm25 | 1 | 0.4803 (0.4216 to 0.5422) | 0.8182 (0.6198 to 1.0331) | 0.7067 (0.5673 to 0.8558) | 1: 0.4803 |
| bm25 | 2 | 0.4546 (0.4002 to 0.5144) | 0.8760 (0.6446 to 1.1074) | 0.7067 (0.5673 to 0.8558) | 1: 0.4546 |
| bm25 | 3 | 0.4194 (0.3671 to 0.4760) | 0.7603 (0.5620 to 0.9669) | 0.7067 (0.5673 to 0.8558) | 1: 0.4194 |
| bm25 | 4 | 0.0939 (0.0694 to 0.1217) | 0.4215 (0.2810 to 0.5702) | 0.7067 (0.5673 to 0.8558) | 1: 0.0939 |
| bm25 | 5 | 0.1334 (0.1035 to 0.1654) | 0.4380 (0.2810 to 0.6198) | 0.7067 (0.5673 to 0.8558) | 1: 0.1334 |
| bm25 | 6 | 0.3287 (0.2828 to 0.3778) | 0.6529 (0.4711 to 0.8347) | 0.7067 (0.5673 to 0.8558) | 1: 0.3287 |
| gorse | 1 | 0.2561 (0.2177 to 0.2967) | 0.5207 (0.3802 to 0.6694) | 0.1490 (0.0865 to 0.2212) | 1: 0.2561 |
| gorse | 2 | 0.3340 (0.2914 to 0.3778) | 0.8430 (0.6198 to 1.0744) | 0.7933 (0.6490 to 0.9471) | 1: 0.3340 |
| gorse | 3 | 0.2689 (0.2284 to 0.3127) | 0.4380 (0.3058 to 0.5785) | 0.7933 (0.6490 to 0.9471) | 1: 0.2689 |
| gorse | 4 | 0.3746 (0.3244 to 0.4280) | 0.6612 (0.4711 to 0.8512) | 0.7933 (0.6490 to 0.9471) | 1: 0.3746 |
| gorse | 5 | 0.4184 (0.3650 to 0.4749) | 0.4959 (0.3471 to 0.6612) | 0.7067 (0.5673 to 0.8558) | 1: 0.4184 |
| gorse | 6 | 0.4504 (0.3949 to 0.5091) | 0.6446 (0.4876 to 0.8017) | 0.7067 (0.5673 to 0.8558) | 1: 0.4504 |
| recserve | 1 | 0.6265 (0.5678 to 0.6841) | 0.4298 (0.3140 to 0.5537) | 0.7067 (0.5673 to 0.8558) | 1: 0.6265 |
| recserve | 2 | 0.6073 (0.5486 to 0.6670) | 0.3884 (0.2810 to 0.5041) | 0.7067 (0.5673 to 0.8558) | 1: 0.6073 |
| recserve | 3 | 0.5934 (0.5347 to 0.6532) | 0.3636 (0.2562 to 0.4793) | 0.7067 (0.5673 to 0.8558) | 1: 0.5934 |
| recserve | 4 | 0.6211 (0.5624 to 0.6798) | 0.4050 (0.2893 to 0.5289) | 0.7067 (0.5673 to 0.8558) | 1: 0.6211 |
| recserve | 5 | 0.6030 (0.5443 to 0.6628) | 0.3967 (0.2810 to 0.5124) | 0.7067 (0.5673 to 0.8558) | 1: 0.6030 |
| recserve | 6 | 0.6019 (0.5432 to 0.6606) | 0.3802 (0.2727 to 0.4959) | 0.7067 (0.5673 to 0.8558) | 1: 0.6019 |
| sequence | 1 | 0.5838 (0.5251 to 0.6435) | 0.3967 (0.2810 to 0.5207) | 0.7067 (0.5673 to 0.8558) | 1: 0.5838 |
| sequence | 2 | 0.5763 (0.5176 to 0.6350) | 0.3884 (0.2810 to 0.5041) | 0.7067 (0.5673 to 0.8558) | 1: 0.5763 |
| sequence | 3 | 0.5859 (0.5272 to 0.6457) | 0.3884 (0.2810 to 0.5041) | 0.7067 (0.5673 to 0.8558) | 1: 0.5859 |
| sequence | 4 | 0.5827 (0.5240 to 0.6414) | 0.4050 (0.2893 to 0.5207) | 0.7067 (0.5673 to 0.8558) | 1: 0.5827 |
| sequence | 5 | 0.5742 (0.5165 to 0.6329) | 0.3802 (0.2727 to 0.4876) | 0.7067 (0.5673 to 0.8558) | 1: 0.5742 |
| sequence | 6 | 0.5816 (0.5229 to 0.6414) | 0.3884 (0.2810 to 0.5041) | 0.7067 (0.5673 to 0.8558) | 1: 0.5816 |

## `cosmetics`

| system | setting | several orders, 3955 customers | one order, 3564 customers | none, 19328 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 1 | 0.0640 (0.0539 to 0.0746) | 0.0654 (0.0542 to 0.0769) | 0.2579 (0.2495 to 0.2665) | 1: 0.0640 |
| als | 2 | 0.1727 (0.1583 to 0.1879) | 0.1608 (0.1456 to 0.1759) | 0.2579 (0.2495 to 0.2665) | 1: 0.1727 |
| als | 3 | 0.2448 (0.2273 to 0.2627) | 0.2427 (0.2250 to 0.2607) | 0.2579 (0.2495 to 0.2665) | 1: 0.2448 |
| als | 4 | 0.2410 (0.2233 to 0.2589) | 0.2242 (0.2062 to 0.2419) | 0.2579 (0.2495 to 0.2665) | 1: 0.2410 |
| als | 5 | 0.2308 (0.2142 to 0.2478) | 0.2385 (0.2205 to 0.2567) | 0.2579 (0.2495 to 0.2665) | 1: 0.2308 |
| als | 6 | 0.0766 (0.0655 to 0.0882) | 0.0932 (0.0797 to 0.1072) | 0.2579 (0.2495 to 0.2665) | 1: 0.0766 |
| best | 1 | 0.2963 (0.2776 to 0.3158) | 0.2974 (0.2778 to 0.3176) | 0.2579 (0.2495 to 0.2665) | 1: 0.2963 |
| bm25 | 1 | 0.1530 (0.1378 to 0.1681) | 0.1487 (0.1324 to 0.1655) | 0.2579 (0.2495 to 0.2665) | 1: 0.1530 |
| bm25 | 2 | 0.1494 (0.1348 to 0.1641) | 0.1515 (0.1352 to 0.1681) | 0.2579 (0.2495 to 0.2665) | 1: 0.1494 |
| bm25 | 3 | 0.1469 (0.1325 to 0.1618) | 0.1501 (0.1338 to 0.1669) | 0.2579 (0.2495 to 0.2665) | 1: 0.1469 |
| bm25 | 4 | 0.0582 (0.0491 to 0.0678) | 0.0544 (0.0446 to 0.0648) | 0.2579 (0.2495 to 0.2665) | 1: 0.0582 |
| bm25 | 5 | 0.0670 (0.0571 to 0.0771) | 0.0589 (0.0491 to 0.0696) | 0.2579 (0.2495 to 0.2665) | 1: 0.0670 |
| bm25 | 6 | 0.2212 (0.2033 to 0.2389) | 0.2214 (0.2020 to 0.2413) | 0.2579 (0.2495 to 0.2665) | 1: 0.2212 |
| gorse | 1 | 0.2900 (0.2718 to 0.3090) | 0.2907 (0.2710 to 0.3103) | 0.0005 (0.0002 to 0.0009) | 1: 0.2900 |
| gorse | 2 | 0.2071 (0.1914 to 0.2233) | 0.2242 (0.2065 to 0.2416) | 0.2579 (0.2495 to 0.2665) | 1: 0.2071 |
| gorse | 3 | 0.2951 (0.2769 to 0.3138) | 0.2999 (0.2797 to 0.3204) | 0.2579 (0.2495 to 0.2665) | 1: 0.2951 |
| gorse | 4 | 0.2930 (0.2736 to 0.3118) | 0.2949 (0.2747 to 0.3148) | 0.2579 (0.2495 to 0.2665) | 1: 0.2930 |
| gorse | 5 | 0.2958 (0.2774 to 0.3145) | 0.3061 (0.2856 to 0.3269) | 0.2579 (0.2495 to 0.2665) | 1: 0.2958 |
| gorse | 6 | 0.2920 (0.2731 to 0.3115) | 0.3042 (0.2840 to 0.3241) | 0.2579 (0.2495 to 0.2665) | 1: 0.2920 |
| recserve | 1 | 0.2971 (0.2794 to 0.3153) | 0.3013 (0.2820 to 0.3213) | 0.2579 (0.2495 to 0.2665) | 1: 0.2971 |
| recserve | 2 | 0.3001 (0.2824 to 0.3183) | 0.2803 (0.2623 to 0.2980) | 0.2579 (0.2495 to 0.2665) | 1: 0.3001 |
| recserve | 3 | 0.3019 (0.2845 to 0.3198) | 0.2823 (0.2643 to 0.2999) | 0.2579 (0.2495 to 0.2665) | 1: 0.3019 |
| recserve | 4 | 0.2996 (0.2829 to 0.3173) | 0.2896 (0.2713 to 0.3075) | 0.2579 (0.2495 to 0.2665) | 1: 0.2996 |
| recserve | 5 | 0.3145 (0.2968 to 0.3325) | 0.2983 (0.2792 to 0.3171) | 0.2579 (0.2495 to 0.2665) | 1: 0.3145 |
| recserve | 6 | 0.3269 (0.3082 to 0.3459) | 0.3126 (0.2929 to 0.3322) | 0.2579 (0.2495 to 0.2665) | 1: 0.3269 |
| sequence | 1 | 0.2938 (0.2769 to 0.3110) | 0.3050 (0.2862 to 0.3238) | 0.2579 (0.2495 to 0.2665) | 1: 0.2938 |
| sequence | 2 | 0.2903 (0.2733 to 0.3080) | 0.2907 (0.2722 to 0.3092) | 0.2579 (0.2495 to 0.2665) | 1: 0.2903 |
| sequence | 3 | 0.2925 (0.2756 to 0.3097) | 0.3103 (0.2912 to 0.3300) | 0.2579 (0.2495 to 0.2665) | 1: 0.2925 |
| sequence | 4 | 0.2877 (0.2710 to 0.3047) | 0.3030 (0.2840 to 0.3218) | 0.2579 (0.2495 to 0.2665) | 1: 0.2877 |
| sequence | 5 | 0.2885 (0.2721 to 0.3057) | 0.3058 (0.2865 to 0.3249) | 0.2579 (0.2495 to 0.2665) | 1: 0.2885 |
| sequence | 6 | 0.2809 (0.2642 to 0.2984) | 0.2957 (0.2767 to 0.3145) | 0.2579 (0.2495 to 0.2665) | 1: 0.2809 |

## `electronics`

| system | setting | several orders, 4882 customers | one order, 3207 customers | none, 39323 customers | several orders, by seed |
|---|---:|---:|---:|---:|---|
| als | 1 | 0.0123 (0.0088 to 0.0162) | 0.0081 (0.0041 to 0.0125) | 0.0613 (0.0588 to 0.0637) | 1: 0.0123 |
| als | 2 | 0.0268 (0.0221 to 0.0317) | 0.0265 (0.0209 to 0.0321) | 0.0613 (0.0588 to 0.0637) | 1: 0.0268 |
| als | 3 | 0.0533 (0.0463 to 0.0604) | 0.0536 (0.0449 to 0.0627) | 0.0613 (0.0588 to 0.0637) | 1: 0.0533 |
| als | 4 | 0.0524 (0.0457 to 0.0594) | 0.0502 (0.0421 to 0.0586) | 0.0613 (0.0588 to 0.0637) | 1: 0.0524 |
| als | 5 | 0.0528 (0.0459 to 0.0602) | 0.0524 (0.0437 to 0.0614) | 0.0613 (0.0588 to 0.0637) | 1: 0.0528 |
| als | 6 | 0.0119 (0.0086 to 0.0156) | 0.0115 (0.0072 to 0.0165) | 0.0613 (0.0588 to 0.0637) | 1: 0.0119 |
| best | 1 | 0.0588 (0.0516 to 0.0664) | 0.0614 (0.0530 to 0.0702) | 0.0613 (0.0588 to 0.0637) | 1: 0.0588 |
| bm25 | 1 | 0.0246 (0.0201 to 0.0295) | 0.0246 (0.0187 to 0.0309) | 0.0613 (0.0588 to 0.0637) | 1: 0.0246 |
| bm25 | 2 | 0.0248 (0.0203 to 0.0297) | 0.0243 (0.0184 to 0.0306) | 0.0613 (0.0588 to 0.0637) | 1: 0.0248 |
| bm25 | 3 | 0.0256 (0.0211 to 0.0305) | 0.0243 (0.0184 to 0.0306) | 0.0613 (0.0588 to 0.0637) | 1: 0.0256 |
| bm25 | 4 | 0.0098 (0.0070 to 0.0131) | 0.0115 (0.0072 to 0.0165) | 0.0613 (0.0588 to 0.0637) | 1: 0.0098 |
| bm25 | 5 | 0.0102 (0.0074 to 0.0135) | 0.0115 (0.0072 to 0.0165) | 0.0613 (0.0588 to 0.0637) | 1: 0.0102 |
| bm25 | 6 | 0.0473 (0.0412 to 0.0537) | 0.0380 (0.0309 to 0.0458) | 0.0613 (0.0588 to 0.0637) | 1: 0.0473 |
| gorse | 1 | 0.0582 (0.0510 to 0.0655) | 0.0380 (0.0312 to 0.0452) | 0.0002 (0.0001 to 0.0004) | 1: 0.0582 |
| gorse | 2 | 0.0156 (0.0123 to 0.0193) | 0.0546 (0.0468 to 0.0630) | 0.0613 (0.0588 to 0.0637) | 1: 0.0156 |
| gorse | 3 | 0.0512 (0.0444 to 0.0582) | 0.0387 (0.0315 to 0.0468) | 0.0613 (0.0588 to 0.0637) | 1: 0.0512 |
| gorse | 4 | 0.0420 (0.0358 to 0.0483) | 0.0349 (0.0281 to 0.0421) | 0.0613 (0.0588 to 0.0637) | 1: 0.0420 |
| gorse | 5 | 0.0434 (0.0371 to 0.0500) | 0.0399 (0.0327 to 0.0477) | 0.0613 (0.0588 to 0.0637) | 1: 0.0434 |
| gorse | 6 | 0.0348 (0.0295 to 0.0406) | 0.0418 (0.0346 to 0.0493) | 0.0613 (0.0588 to 0.0637) | 1: 0.0348 |
| recserve | 1 | 0.0643 (0.0569 to 0.0719) | 0.0670 (0.0577 to 0.0767) | 0.0613 (0.0588 to 0.0637) | 1: 0.0643 |
| recserve | 2 | 0.0617 (0.0545 to 0.0692) | 0.0624 (0.0536 to 0.0711) | 0.0613 (0.0588 to 0.0637) | 1: 0.0617 |
| recserve | 3 | 0.0635 (0.0561 to 0.0711) | 0.0630 (0.0543 to 0.0720) | 0.0613 (0.0588 to 0.0637) | 1: 0.0635 |
| recserve | 4 | 0.0623 (0.0551 to 0.0696) | 0.0649 (0.0561 to 0.0739) | 0.0613 (0.0588 to 0.0637) | 1: 0.0623 |
| recserve | 5 | 0.0631 (0.0559 to 0.0707) | 0.0627 (0.0539 to 0.0717) | 0.0613 (0.0588 to 0.0637) | 1: 0.0631 |
| recserve | 6 | 0.0625 (0.0553 to 0.0698) | 0.0627 (0.0539 to 0.0717) | 0.0613 (0.0588 to 0.0637) | 1: 0.0625 |
| sequence | 1 | 0.0639 (0.0567 to 0.0717) | 0.0636 (0.0549 to 0.0727) | 0.0613 (0.0588 to 0.0637) | 1: 0.0639 |
| sequence | 2 | 0.0627 (0.0553 to 0.0703) | 0.0661 (0.0568 to 0.0755) | 0.0613 (0.0588 to 0.0637) | 1: 0.0627 |
| sequence | 3 | 0.0664 (0.0588 to 0.0741) | 0.0677 (0.0583 to 0.0770) | 0.0613 (0.0588 to 0.0637) | 1: 0.0664 |
| sequence | 4 | 0.0653 (0.0580 to 0.0731) | 0.0661 (0.0568 to 0.0755) | 0.0613 (0.0588 to 0.0637) | 1: 0.0653 |
| sequence | 5 | 0.0629 (0.0555 to 0.0707) | 0.0645 (0.0555 to 0.0739) | 0.0613 (0.0588 to 0.0637) | 1: 0.0629 |
| sequence | 6 | 0.0658 (0.0584 to 0.0737) | 0.0661 (0.0571 to 0.0755) | 0.0613 (0.0588 to 0.0637) | 1: 0.0658 |

## The sequence model's six settings beside each other

Right items per customer with the 95% interval, seed 1. Settings 1 and 2 are full cross-entropy with Video_Games' settings, on the 5-core and on the 2-core. 3 and 4 are the same with sampled softmax. 5 and 6 are full cross-entropy on the 2-core with MovieLens-1M's and with Steam's settings ([the amendments](../../docs/registration/shop-comparison-amendments.md)). A customer without an order gets the same ten in all six.

| | customers with | customers | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `uci` | one order or several | 1,058 | 0.5624 (0.5095 to 0.6163) | 0.5548 (0.5028 to 0.6087) | 0.5633 (0.5104 to 0.6172) | 0.5624 (0.5095 to 0.6163) | 0.5520 (0.5000 to 0.6059) | 0.5595 (0.5066 to 0.6134) |
| `uci` | several orders | 937 | 0.5838 (0.5251 to 0.6435) | 0.5763 (0.5176 to 0.6350) | 0.5859 (0.5272 to 0.6457) | 0.5827 (0.5240 to 0.6414) | 0.5742 (0.5165 to 0.6329) | 0.5816 (0.5229 to 0.6414) |
| `cosmetics` | one order or several | 7,519 | 0.2991 (0.2869 to 0.3117) | 0.2905 (0.2780 to 0.3032) | 0.3010 (0.2881 to 0.3139) | 0.2950 (0.2828 to 0.3078) | 0.2967 (0.2842 to 0.3096) | 0.2879 (0.2754 to 0.3007) |
| `cosmetics` | several orders | 3,955 | 0.2938 (0.2769 to 0.3110) | 0.2903 (0.2733 to 0.3080) | 0.2925 (0.2756 to 0.3097) | 0.2877 (0.2710 to 0.3047) | 0.2885 (0.2721 to 0.3057) | 0.2809 (0.2642 to 0.2984) |
| `electronics` | one order or several | 8,089 | 0.0638 (0.0582 to 0.0697) | 0.0640 (0.0584 to 0.0700) | 0.0669 (0.0611 to 0.0728) | 0.0656 (0.0600 to 0.0717) | 0.0635 (0.0579 to 0.0696) | 0.0659 (0.0602 to 0.0721) |
| `electronics` | several orders | 4,882 | 0.0639 (0.0567 to 0.0717) | 0.0627 (0.0553 to 0.0703) | 0.0664 (0.0588 to 0.0741) | 0.0653 (0.0580 to 0.0731) | 0.0629 (0.0555 to 0.0707) | 0.0658 (0.0584 to 0.0737) |

The ratio of right items over the same customers, with its 95% interval:

| | customers with | setting 2 over 1 | best of 2, 5 and 6 | setting 2 over it |
|---|---|---|---:|---|
| `uci` | one order or several | 0.987 (0.970 to 1.003) | 6 | 0.992 (0.973 to 1.010) |
| `uci` | several orders | 0.987 (0.970 to 1.004) | 6 | 0.991 (0.972 to 1.011) |
| `cosmetics` | one order or several | 0.971 (0.944 to 0.999) | 5 | 0.979 (0.954 to 1.004) |
| `cosmetics` | several orders | 0.988 (0.948 to 1.028) | 2 | it is the best |
| `electronics` | one order or several | 1.004 (0.942 to 1.071) | 6 | 0.972 (0.919 to 1.027) |
| `electronics` | several orders | 0.981 (0.902 to 1.066) | 6 | 0.953 (0.885 to 1.026) |

The setting of each set was chosen by the tables above, among customers with several orders.

Minutes of each training on an RTX 4090, `seqrec compare` and `seqrec export-model` together:

| | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| `uci` | 2.6 | 2.6 | 3.0 | 2.8 | 5.3 | 2.8 |
| `cosmetics` | 7.1 | 9.0 | 9.1 | 11.2 | 12.4 | 10.0 |
| `electronics` | 2.6 | 5.8 | 3.0 | 7.3 | 6.4 | 7.2 |

## Seconds of a run

From the input's rows to the last answer, on 4 CPUs beside other work, so they give the order of size. Gorse makes settings 1 to 4 in one run and 5 and 6 in another. On `uci` about 2,935 of the first run's seconds were pauses, and on `cosmetics` it ran for its first part with old statistics in Postgres, twenty times as slowly.

| | best sellers | implicit BM25 | implicit ALS | recserve 0.3.0 with ALS | Gorse, 1 to 4 | Gorse, 5 and 6 |
|---|---:|---:|---:|---:|---:|---:|
| `uci` | under 1 | 1 to 5 | 5 to 11 | 44 to 54 | 5,033 | 236 |
| `cosmetics` | 12 | 27 to 51 | 39 to 81 | 121 to 287 | 6,253 | 1,047 |
| `electronics` | 7 | 14 to 27 | 33 to 71 | 67 to 176 | 3,855 | 637 |

## Checks: the order of an order's lines, and the item IDs

Section 7 of the registration. Each chosen setting ran once more with the file's own order of lines and the shop's own IDs, and the two sides of the primary contrast also with a second draw of both. The sequence model was trained anew for each. They change no choice. The differences are to the first draw, over the same customers.

| | system | setting | lines and IDs | several orders | less the first draw, 95% | one order | less the first draw, 95% |
|---|---|---:|---|---:|---|---:|---|
| `uci` | best sellers | 1 | first draw | 0.4717 |  | 0.4876 |  |
| `uci` | best sellers | 1 | the file's | 0.4685 | -0.0032 (-0.0085 to 0.0011) | 0.4876 | +0.0000 (0.0000 to 0.0000) |
| `uci` | implicit BM25 | 1 | first draw | 0.4803 |  | 0.8182 |  |
| `uci` | implicit BM25 | 1 | the file's | 0.4803 | +0.0000 (0.0000 to 0.0000) | 0.8182 | +0.0000 (0.0000 to 0.0000) |
| `uci` | implicit ALS | 2 | first draw | 0.4482 |  | 0.8347 |  |
| `uci` | implicit ALS | 2 | the file's | 0.4333 | -0.0149 (-0.0427 to 0.0128) | 0.9174 | +0.0826 (0.0000 to 0.1736) |
| `uci` | recserve 0.3.0 with ALS | 1 | first draw | 0.6265 |  | 0.4298 |  |
| `uci` | recserve 0.3.0 with ALS | 1 | the file's | 0.6211 | -0.0053 (-0.0235 to 0.0117) | 0.4380 | +0.0083 (-0.0248 to 0.0413) |
| `uci` | recserve 0.3.0 with ALS | 1 | second draw | 0.6275 | +0.0011 (-0.0181 to 0.0203) | 0.4298 | +0.0000 (-0.0579 to 0.0579) |
| `uci` | recserve 0.3.0 with the sequence model | 3 | first draw | 0.5859 |  | 0.3884 |  |
| `uci` | recserve 0.3.0 with the sequence model | 3 | the file's | 0.5806 | -0.0053 (-0.0213 to 0.0107) | 0.4132 | +0.0248 (-0.0248 to 0.0826) |
| `uci` | recserve 0.3.0 with the sequence model | 3 | second draw | 0.5848 | -0.0011 (-0.0192 to 0.0171) | 0.4050 | +0.0165 (-0.0413 to 0.0744) |
| `uci` | Gorse 0.5.11 | 6 | first draw | 0.4504 |  | 0.6446 |  |
| `uci` | Gorse 0.5.11 | 6 | the file's | 0.4226 | -0.0277 (-0.0566 to 0.0000) | 0.5207 | -0.1240 (-0.2149 to -0.0413) |
| `cosmetics` | best sellers | 1 | first draw | 0.2963 |  | 0.2974 |  |
| `cosmetics` | best sellers | 1 | the file's | 0.2963 | +0.0000 (0.0000 to 0.0000) | 0.2974 | +0.0000 (0.0000 to 0.0000) |
| `cosmetics` | implicit BM25 | 6 | first draw | 0.2212 |  | 0.2214 |  |
| `cosmetics` | implicit BM25 | 6 | the file's | 0.2212 | +0.0000 (0.0000 to 0.0000) | 0.2214 | +0.0000 (0.0000 to 0.0000) |
| `cosmetics` | implicit ALS | 3 | first draw | 0.2448 |  | 0.2427 |  |
| `cosmetics` | implicit ALS | 3 | the file's | 0.2445 | -0.0003 (-0.0121 to 0.0111) | 0.2346 | -0.0081 (-0.0182 to 0.0020) |
| `cosmetics` | recserve 0.3.0 with ALS | 6 | first draw | 0.3269 |  | 0.3126 |  |
| `cosmetics` | recserve 0.3.0 with ALS | 6 | the file's | 0.3300 | +0.0030 (-0.0078 to 0.0142) | 0.3100 | -0.0025 (-0.0126 to 0.0076) |
| `cosmetics` | recserve 0.3.0 with ALS | 6 | second draw | 0.3290 | +0.0020 (-0.0088 to 0.0126) | 0.3159 | +0.0034 (-0.0065 to 0.0132) |
| `cosmetics` | recserve 0.3.0 with the sequence model | 1 | first draw | 0.2938 |  | 0.3050 |  |
| `cosmetics` | recserve 0.3.0 with the sequence model | 1 | the file's | 0.2918 | -0.0020 (-0.0149 to 0.0106) | 0.2991 | -0.0059 (-0.0188 to 0.0067) |
| `cosmetics` | recserve 0.3.0 with the sequence model | 1 | second draw | 0.2915 | -0.0023 (-0.0147 to 0.0101) | 0.3070 | +0.0020 (-0.0115 to 0.0154) |
| `cosmetics` | Gorse 0.5.11 | 5 | first draw | 0.2958 |  | 0.3061 |  |
| `cosmetics` | Gorse 0.5.11 | 5 | the file's | 0.2971 | +0.0013 (-0.0028 to 0.0053) | 0.3078 | +0.0017 (-0.0028 to 0.0062) |
| `electronics` | best sellers | 1 | first draw | 0.0588 |  | 0.0614 |  |
| `electronics` | best sellers | 1 | the file's | 0.0588 | +0.0000 (0.0000 to 0.0000) | 0.0614 | +0.0000 (0.0000 to 0.0000) |
| `electronics` | implicit BM25 | 6 | first draw | 0.0473 |  | 0.0380 |  |
| `electronics` | implicit BM25 | 6 | the file's | 0.0473 | +0.0000 (0.0000 to 0.0000) | 0.0380 | +0.0000 (0.0000 to 0.0000) |
| `electronics` | implicit ALS | 3 | first draw | 0.0533 |  | 0.0536 |  |
| `electronics` | implicit ALS | 3 | the file's | 0.0496 | -0.0037 (-0.0090 to 0.0014) | 0.0511 | -0.0025 (-0.0081 to 0.0031) |
| `electronics` | recserve 0.3.0 with ALS | 1 | first draw | 0.0643 |  | 0.0670 |  |
| `electronics` | recserve 0.3.0 with ALS | 1 | the file's | 0.0647 | +0.0004 (-0.0025 to 0.0033) | 0.0661 | -0.0009 (-0.0041 to 0.0022) |
| `electronics` | recserve 0.3.0 with ALS | 1 | second draw | 0.0655 | +0.0012 (-0.0012 to 0.0037) | 0.0652 | -0.0019 (-0.0047 to 0.0012) |
| `electronics` | recserve 0.3.0 with the sequence model | 3 | first draw | 0.0664 |  | 0.0677 |  |
| `electronics` | recserve 0.3.0 with the sequence model | 3 | the file's | 0.0662 | -0.0002 (-0.0043 to 0.0039) | 0.0661 | -0.0016 (-0.0065 to 0.0034) |
| `electronics` | recserve 0.3.0 with the sequence model | 3 | second draw | 0.0637 | -0.0027 (-0.0063 to 0.0010) | 0.0642 | -0.0034 (-0.0078 to 0.0009) |
| `electronics` | Gorse 0.5.11 | 1 | first draw | 0.0582 |  | 0.0380 |  |
| `electronics` | Gorse 0.5.11 | 1 | the file's | 0.0567 | -0.0014 (-0.0031 to 0.0002) | 0.0374 | -0.0006 (-0.0019 to 0.0006) |

R, the right items with the sequence model over those with ALS, each with its chosen setting, by the draw:

| | lines and IDs | sequence model's setting | ALS's setting | several orders, 95% | one order, 95% |
|---|---|---:|---:|---|---|
| `uci` | first draw | 3 | 1 | 0.935 (0.895 to 0.978) | 0.904 (0.739 to 1.070) |
| `uci` | second draw | 3 | 1 | 0.932 (0.892 to 0.974) | 0.942 (0.769 to 1.128) |
| `uci` | the file's | 3 | 1 | 0.935 (0.892 to 0.978) | 0.943 (0.762 to 1.143) |
| `cosmetics` | first draw | 1 | 6 | 0.899 (0.857 to 0.942) | 0.976 (0.930 to 1.025) |
| `cosmetics` | second draw | 1 | 6 | 0.886 (0.846 to 0.929) | 0.972 (0.926 to 1.020) |
| `cosmetics` | the file's | 1 | 6 | 0.884 (0.846 to 0.924) | 0.965 (0.920 to 1.012) |
| `electronics` | first draw | 3 | 1 | 1.032 (0.950 to 1.122) | 1.009 (0.916 to 1.115) |
| `electronics` | second draw | 3 | 1 | 0.972 (0.895 to 1.058) | 0.986 (0.892 to 1.092) |
| `electronics` | the file's | 3 | 1 | 1.022 (0.946 to 1.110) | 1.000 (0.909 to 1.106) |

The one difference with an interval that leaves out 0 is Gorse's on `uci`, among customers with one order. It cannot be laid to the order, since Gorse also differs from itself there. Its settings 5 and 6 ran again on `uci` with the same input as the first draw, after the settings were chosen:

| setting | run | several orders | less the first run, 95% | one order | less the first run, 95% | customers with other items |
|---:|---|---:|---|---:|---|---:|
| 5 | first | 0.4184 | | 0.4959 | | |
| 5 | second | 0.4184 | +0.0000 (-0.0043 to 0.0043) | 0.5041 | +0.0083 (-0.0248 to 0.0413) | 82 of 1,058 |
| 6 | first | 0.4504 | | 0.6446 | | |
| 6 | second | 0.4194 | -0.0309 (-0.0555 to -0.0053) | 0.5620 | -0.0826 (-0.1653 to 0.0000) | 714 of 1,058 |

Gorse 0.5.11 looks for neighbours in a graph that it draws at random at each start (`common/ann/hnsw.go`), without a seed to set, so two runs find other neighbours. The choice by the first run stands, as registered. The 95% intervals of the tables above hold the luck of which customers came and not this one.
