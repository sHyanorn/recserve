# Where BM25's right new items are lost

`partners.py loss` at 2782a69, from what its steps `rival`, `ladder` and `lists --ways loss` computed. The requests, the bundles and what is right are in the program's head. X5-1 and Ta-Feng: the last 28 days of the file, whose figures `own-lists.md` has. `uci`: its 16 periods of 28 days before the validation cut. Right items of ten new to the customer, a mean over 3 seeds of ALS. 95% intervals over 10,000 draws of the customers. BM25 has the setting that the rule of `own_lists.py wider` takes for each period from the 28 days before.

## What the sources hold

Of the new items that the customers go on to buy, the share that each source names:

| | Ta-Feng, 13,255 requests | X5-1, 18,969 requests | uci, 12,958 requests |
|---|---:|---:|---:|
| today's candidates | 25.9% | 28.3% | 44.4% |
| of these the 512 that the ranker sees | 25.5% | 28.3% | 44.4% |
| the 200 nearest vectors | 13.3% | 15.6% | 28.1% |
| the pairs | 17.7% | 18.4% | 26.6% |
| the best sellers | 8.5% | 12.1% | 17.4% |
| the first 10 of BM25 | 3.2% | 4.7% | 3.9% |
| the first 50 of BM25 | 8.4% | 7.9% | 12.2% |
| the first 100 of BM25 | 12.9% | 8.0% | 18.6% |
| the first 200 of BM25 | 19.5% | 8.0% | 26.8% |

## BM25 as candidates, as a feature and as the order

Each way with a ranker taught on its own candidates and columns, but where it says otherwise. The changes are over today's and over BM25.

| | Ta-Feng, 13,255 requests | X5-1, 18,969 requests | uci, 12,958 requests |
|---|---|---|---|
| today | 0.2591, -18.7% (-21.1% to -16.3%) | 0.7784, -4.4% (-5.2% to -3.6%) | 0.8811, +60.3% (+54.9% to +66.1%) |
| no vectors | 0.2473, -4.6% (-6.3% to -2.8%), -22.4% (-24.8% to -20.0%) | 0.7678, -1.4% (-2.1% to -0.6%), -5.7% (-6.5% to -4.9%) | 0.7006, -20.5% (-22.0% to -18.9%), +27.5% (+22.4% to +32.8%) |
| no pairs | 0.2519, -2.8% (-4.0% to -1.5%), -21.0% (-23.4% to -18.6%) | 0.7671, -1.4% (-1.9% to -1.0%), -5.8% (-6.6% to -5.0%) | 0.8772, -0.4% (-1.0% to +0.1%), +59.6% (+54.3% to +65.4%) |
| BM25's 200 as candidates | 0.2544, -1.8% (-2.6% to -1.1%), -20.2% (-22.6% to -17.8%) | 0.7794, +0.1% (-0.1% to +0.4%), -4.3% (-5.1% to -3.4%) | 0.8789, -0.2% (-0.7% to +0.2%), +59.9% (+54.6% to +65.7%) |
| BM25's score as a feature | 0.2632, +1.6% (+0.9% to +2.3%), -17.4% (-19.8% to -15.0%) | 0.8275, +6.3% (+5.6% to +7.0%), +1.6% (+0.8% to +2.5%) | 0.9091, +3.2% (+2.4% to +4.0%), +65.4% (+60.1% to +71.2%) |
| both | 0.2606, +0.6% (-0.3% to +1.5%), -18.3% (-20.6% to -15.8%) | 0.8272, +6.3% (+5.5% to +7.0%), +1.6% (+0.8% to +2.4%) | 0.9088, +3.1% (+2.3% to +4.0%), +65.3% (+60.0% to +71.1%) |
| both, the share too | 0.2691, +3.9% (+2.6% to +5.2%), -15.6% (-17.9% to -13.2%) | 0.8288, +6.5% (+5.7% to +7.2%), +1.8% (+0.9% to +2.6%) | 0.9131, +3.6% (+2.8% to +4.5%), +66.1% (+60.8% to +71.9%) |
| both, the share alone | 0.2668, +3.0% (+1.7% to +4.2%), -16.3% (-18.6% to -13.9%) | 0.8276, +6.3% (+5.6% to +7.1%), +1.6% (+0.8% to +2.5%) | 0.9096, +3.2% (+2.4% to +4.1%), +65.5% (+60.1% to +71.3%) |
| both, no pairs of today's | 0.2592, +0.0% (-1.2% to +1.2%), -18.7% (-21.1% to -16.2%) | 0.8308, +6.7% (+5.9% to +7.5%), +2.0% (+1.2% to +2.8%) | 0.9084, +3.1% (+2.2% to +4.0%), +65.3% (+60.0% to +71.0%) |
| BM25's 200 as candidates, today's ranker as it was taught | 0.2556, -1.4% (-1.9% to -0.9%), -19.8% (-22.2% to -17.4%) | 0.7784, +0.0% (+0.0% to +0.0%), -4.4% (-5.2% to -3.5%) | 0.8817, +0.1% (+0.0% to +0.1%), +60.4% (+55.0% to +66.2%) |
| today's candidates in the order of BM25's score | 0.3162, +22.0% (+18.5% to +25.7%), -0.8% (-1.3% to -0.3%) | 0.8182, +5.1% (+4.2% to +6.0%), +0.5% (+0.2% to +0.8%) | 0.6053, -31.3% (-33.4% to -29.2%), +10.1% (+7.8% to +12.9%) |
| BM25's 200 in its order | 0.3184, +22.9% (+19.3% to +26.6%), -0.1% (-0.3% to +0.0%) | 0.8136, +4.5% (+3.6% to +5.5%), -0.1% (-0.2% to +0.0%) | 0.6037, -31.5% (-33.6% to -29.3%), +9.8% (+7.4% to +12.8%) |
| both, no vectors | 0.2529, -2.4% (-4.1% to -0.7%), -20.7% (-23.1% to -18.2%) | 0.8138, +4.5% (+3.8% to +5.4%), -0.1% (-0.6% to +0.5%) | 0.8075, -8.4% (-9.9% to -6.9%), +46.9% (+41.7% to +52.5%) |
| BM25 | 0.3188, +23.0% (+19.5% to +26.7%) | 0.8143, +4.6% (+3.7% to +5.5%) | 0.5496, -37.6% (-39.8% to -35.5%) |
| best sellers | 0.2240, -13.6% (-15.5% to -11.5%), -29.7% (-32.1% to -27.3%) | 0.7654, -1.7% (-2.5% to -0.8%), -6.0% (-6.8% to -5.2%) | 0.5438, -38.3% (-40.2% to -36.4%), -1.1% (-5.3% to +3.4%) |

## Tables alone

A table that says how often two items go together, and how much of the history a request reads. Each cell: right items of ten, with the best sellers in the places left empty, and the share of the wanted items among the table's first 200. Unweighed tables count each pair once for an order or a customer.

### Ta-Feng

| the pairs | partners | the ten latest lines, the latest most | the ten latest lines | the latest order | the latest three orders | all |
|---|---:|---:|---:|---:|---:|---:|
| five places | all | 0.3140, 18% | 0.3145, 18% | 0.2907, 16% | 0.3200, 18% | 0.3169, 19% |
| five places | 200 | 0.3138, 17% | 0.3146, 17% | 0.2915, 16% | 0.3206, 18% | 0.3178, 18% |
| five places | 50 | 0.3108, 16% | 0.3151, 16% | 0.2908, 13% | 0.3175, 17% | 0.3155, 18% |
| five places | 9 | 0.3051, 7% | 0.3064, 7% | 0.2806, 6% | 0.3116, 10% | 0.3108, 12% |
| an order | all | 0.3071, 18% | 0.3078, 18% | 0.2788, 16% | 0.3145, 18% | 0.3195, 19% |
| an order | 200 | 0.3077, 17% | 0.3086, 17% | 0.2779, 16% | 0.3125, 18% | 0.3182, 18% |
| an order | 50 | 0.3047, 16% | 0.3073, 16% | 0.2767, 13% | 0.3129, 17% | 0.3193, 18% |
| an order | 9 | 0.2944, 7% | 0.2982, 7% | 0.2699, 6% | 0.3047, 10% | 0.3153, 12% |
| all of a customer's | all | 0.3280, 19% | 0.3284, 19% | 0.3196, 18% | 0.3316, 19% | 0.3317, 19% |
| all of a customer's | 200 | 0.3273, 19% | 0.3276, 19% | 0.3194, 18% | 0.3310, 19% | 0.3311, 19% |
| all of a customer's | 50 | 0.3272, 16% | 0.3273, 16% | 0.3177, 14% | 0.3304, 18% | 0.3287, 19% |
| all of a customer's | 9 | 0.3331, 6% | 0.3328, 6% | 0.3205, 5% | 0.3340, 8% | 0.3326, 10% |
| all of a customer's, weighed, K1 0, B 0 | all | 0.3287, 19% | 0.3292, 19% | 0.3193, 18% | 0.3319, 19% | 0.3318, 19% |
| all of a customer's, weighed, K1 0, B 0 | 200 | 0.3280, 19% | 0.3285, 19% | 0.3192, 18% | 0.3316, 19% | 0.3318, 19% |
| all of a customer's, weighed, K1 0, B 0 | 50 | 0.3273, 16% | 0.3280, 17% | 0.3173, 14% | 0.3301, 18% | 0.3294, 19% |
| all of a customer's, weighed, K1 0, B 0 | 9 | 0.3305, 6% | 0.3299, 6% | 0.3187, 6% | 0.3324, 8% | 0.3297, 11% |
| all of a customer's, weighed, K1 1.2, B 0 | all | 0.3278, 19% | 0.3283, 19% | 0.3198, 18% | 0.3306, 19% | 0.3307, 19% |
| all of a customer's, weighed, K1 1.2, B 0 | 200 | 0.3283, 19% | 0.3276, 19% | 0.3200, 18% | 0.3306, 19% | 0.3301, 19% |
| all of a customer's, weighed, K1 1.2, B 0 | 50 | 0.3276, 17% | 0.3277, 17% | 0.3188, 14% | 0.3301, 18% | 0.3291, 19% |
| all of a customer's, weighed, K1 1.2, B 0 | 9 | 0.3300, 6% | 0.3308, 6% | 0.3194, 5% | 0.3332, 8% | 0.3300, 10% |
| all of a customer's, weighed, K1 100, B 0 | all | 0.3277, 19% | 0.3276, 19% | 0.3158, 18% | 0.3287, 19% | 0.3276, 19% |
| all of a customer's, weighed, K1 100, B 0 | 200 | 0.3273, 18% | 0.3272, 19% | 0.3163, 18% | 0.3277, 19% | 0.3270, 19% |
| all of a customer's, weighed, K1 100, B 0 | 50 | 0.3264, 16% | 0.3262, 16% | 0.3144, 13% | 0.3258, 17% | 0.3251, 18% |
| all of a customer's, weighed, K1 100, B 0 | 9 | 0.3289, 6% | 0.3304, 6% | 0.3148, 5% | 0.3344, 8% | 0.3330, 10% |
| all of a customer's, weighed, K1 1.2, B 0.1 | all | 0.2728, 19% | 0.2783, 19% | 0.2300, 17% | 0.3015, 19% | 0.3185, 19% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 200 | 0.2696, 18% | 0.2790, 18% | 0.2309, 16% | 0.3007, 19% | 0.3138, 19% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 50 | 0.2576, 15% | 0.2645, 16% | 0.2201, 13% | 0.2869, 17% | 0.3053, 18% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 9 | 0.2168, 6% | 0.2231, 6% | 0.1959, 5% | 0.2452, 10% | 0.2705, 13% |
| all of a customer's, weighed, K1 1.2, B 0.2 | all | 0.1959, 17% | 0.2032, 17% | 0.1736, 15% | 0.2282, 18% | 0.2488, 19% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 200 | 0.1887, 15% | 0.1955, 16% | 0.1682, 14% | 0.2167, 17% | 0.2361, 18% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 50 | 0.1771, 12% | 0.1856, 13% | 0.1621, 10% | 0.2024, 15% | 0.2257, 17% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 9 | 0.1639, 5% | 0.1749, 5% | 0.1552, 4% | 0.1866, 9% | 0.2004, 12% |
| all of a customer's, weighed, K1 1.2, B 0.5 | all | 0.1198, 11% | 0.1319, 12% | 0.1129, 10% | 0.1495, 14% | 0.1666, 16% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 200 | 0.1071, 7% | 0.1206, 7% | 0.1049, 7% | 0.1393, 9% | 0.1517, 11% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 50 | 0.1080, 6% | 0.1224, 6% | 0.1061, 5% | 0.1360, 8% | 0.1516, 9% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 9 | 0.1067, 4% | 0.1209, 4% | 0.1088, 3% | 0.1350, 6% | 0.1476, 8% |
| all of a customer's, K1 1.2, B 0.1 | all | 0.2712, 18% | 0.2791, 18% | 0.2320, 17% | 0.2935, 19% | 0.3065, 19% |
| all of a customer's, K1 1.2, B 0.1 | 200 | 0.2705, 18% | 0.2751, 18% | 0.2318, 16% | 0.2911, 18% | 0.3033, 19% |
| all of a customer's, K1 1.2, B 0.1 | 50 | 0.2557, 15% | 0.2627, 16% | 0.2199, 13% | 0.2791, 17% | 0.2891, 18% |
| all of a customer's, K1 1.2, B 0.1 | 9 | 0.2189, 6% | 0.2296, 6% | 0.2003, 5% | 0.2508, 10% | 0.2719, 13% |
| an order, weighed, K1 1.2, B 0.1 | all | 0.1424, 15% | 0.1474, 15% | 0.1289, 13% | 0.1621, 17% | 0.1769, 18% |
| an order, weighed, K1 1.2, B 0.1 | 200 | 0.1421, 13% | 0.1457, 14% | 0.1272, 12% | 0.1575, 15% | 0.1723, 16% |
| an order, weighed, K1 1.2, B 0.1 | 50 | 0.1338, 11% | 0.1412, 11% | 0.1234, 9% | 0.1531, 13% | 0.1649, 15% |
| an order, weighed, K1 1.2, B 0.1 | 9 | 0.1342, 4% | 0.1388, 4% | 0.1243, 4% | 0.1532, 8% | 0.1644, 10% |

### X5-1

| the pairs | partners | the ten latest lines, the latest most | the ten latest lines | the latest order | the latest three orders | all |
|---|---:|---:|---:|---:|---:|---:|
| five places | all | 0.7700, 19% | 0.7695, 19% | 0.7349, 18% | 0.7704, 19% | 0.7763, 19% |
| five places | 200 | 0.7699, 19% | 0.7690, 19% | 0.7349, 18% | 0.7704, 19% | 0.7766, 19% |
| five places | 50 | 0.7699, 18% | 0.7696, 18% | 0.7343, 14% | 0.7696, 19% | 0.7765, 22% |
| five places | 9 | 0.7404, 6% | 0.7438, 6% | 0.7158, 5% | 0.7575, 8% | 0.7720, 14% |
| an order | all | 0.7735, 19% | 0.7731, 19% | 0.7355, 18% | 0.7764, 19% | 0.7805, 19% |
| an order | 200 | 0.7732, 19% | 0.7734, 19% | 0.7351, 18% | 0.7761, 19% | 0.7805, 19% |
| an order | 50 | 0.7724, 18% | 0.7723, 18% | 0.7340, 14% | 0.7753, 19% | 0.7800, 22% |
| an order | 9 | 0.7394, 6% | 0.7415, 6% | 0.7174, 5% | 0.7593, 8% | 0.7729, 14% |
| all of a customer's | all | 0.7850, 20% | 0.7855, 20% | 0.7819, 19% | 0.7838, 20% | 0.7843, 20% |
| all of a customer's | 200 | 0.7851, 20% | 0.7856, 20% | 0.7820, 19% | 0.7840, 20% | 0.7843, 19% |
| all of a customer's | 50 | 0.7854, 17% | 0.7857, 17% | 0.7822, 15% | 0.7839, 20% | 0.7844, 24% |
| all of a customer's | 9 | 0.7947, 5% | 0.7938, 5% | 0.7876, 4% | 0.8009, 5% | 0.8156, 8% |
| all of a customer's, weighed, K1 0, B 0 | all | 0.7853, 20% | 0.7859, 20% | 0.7812, 19% | 0.7835, 20% | 0.7836, 20% |
| all of a customer's, weighed, K1 0, B 0 | 200 | 0.7853, 20% | 0.7857, 20% | 0.7810, 19% | 0.7835, 20% | 0.7836, 19% |
| all of a customer's, weighed, K1 0, B 0 | 50 | 0.7855, 17% | 0.7854, 17% | 0.7816, 15% | 0.7834, 20% | 0.7836, 24% |
| all of a customer's, weighed, K1 0, B 0 | 9 | 0.7948, 5% | 0.7947, 5% | 0.7872, 4% | 0.8019, 5% | 0.8150, 8% |
| all of a customer's, weighed, K1 1.2, B 0 | all | 0.7855, 20% | 0.7857, 20% | 0.7802, 20% | 0.7834, 20% | 0.7840, 20% |
| all of a customer's, weighed, K1 1.2, B 0 | 200 | 0.7857, 20% | 0.7854, 20% | 0.7799, 19% | 0.7834, 20% | 0.7839, 19% |
| all of a customer's, weighed, K1 1.2, B 0 | 50 | 0.7853, 17% | 0.7854, 17% | 0.7803, 15% | 0.7843, 20% | 0.7843, 24% |
| all of a customer's, weighed, K1 1.2, B 0 | 9 | 0.7928, 5% | 0.7916, 5% | 0.7870, 4% | 0.8011, 6% | 0.8132, 8% |
| all of a customer's, weighed, K1 100, B 0 | all | 0.7756, 19% | 0.7763, 19% | 0.7570, 19% | 0.7763, 19% | 0.7793, 19% |
| all of a customer's, weighed, K1 100, B 0 | 200 | 0.7757, 19% | 0.7766, 19% | 0.7570, 18% | 0.7764, 19% | 0.7794, 19% |
| all of a customer's, weighed, K1 100, B 0 | 50 | 0.7752, 17% | 0.7766, 17% | 0.7567, 14% | 0.7766, 18% | 0.7794, 20% |
| all of a customer's, weighed, K1 100, B 0 | 9 | 0.7354, 5% | 0.7359, 5% | 0.7284, 4% | 0.7447, 6% | 0.7705, 9% |
| all of a customer's, weighed, K1 1.2, B 0.1 | all | 0.7650, 21% | 0.7708, 21% | 0.6652, 20% | 0.7846, 21% | 0.8163, 22% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 200 | 0.7678, 21% | 0.7761, 21% | 0.6705, 20% | 0.7850, 21% | 0.8127, 21% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 50 | 0.7494, 21% | 0.7588, 21% | 0.6580, 16% | 0.7733, 22% | 0.8062, 25% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 9 | 0.6591, 10% | 0.6739, 10% | 0.6035, 7% | 0.7097, 13% | 0.7718, 22% |
| all of a customer's, weighed, K1 1.2, B 0.2 | all | 0.6398, 22% | 0.6552, 22% | 0.5371, 20% | 0.6982, 22% | 0.7725, 23% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 200 | 0.6425, 21% | 0.6535, 22% | 0.5441, 19% | 0.6939, 22% | 0.7670, 23% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 50 | 0.6004, 20% | 0.6150, 21% | 0.5079, 16% | 0.6551, 22% | 0.7260, 24% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 9 | 0.5021, 9% | 0.5236, 9% | 0.4773, 6% | 0.5695, 13% | 0.6333, 22% |
| all of a customer's, weighed, K1 1.2, B 0.5 | all | 0.4123, 20% | 0.4254, 21% | 0.3601, 17% | 0.4646, 22% | 0.5250, 24% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 200 | 0.3930, 17% | 0.4088, 18% | 0.3487, 15% | 0.4404, 20% | 0.4838, 22% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 50 | 0.3738, 15% | 0.3930, 15% | 0.3358, 12% | 0.4253, 18% | 0.4618, 21% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 9 | 0.3473, 7% | 0.3672, 7% | 0.3368, 5% | 0.4020, 11% | 0.4421, 19% |
| all of a customer's, K1 1.2, B 0.1 | all | 0.7657, 21% | 0.7719, 21% | 0.6669, 20% | 0.7851, 21% | 0.8161, 21% |
| all of a customer's, K1 1.2, B 0.1 | 200 | 0.7676, 21% | 0.7738, 21% | 0.6695, 20% | 0.7840, 21% | 0.8127, 21% |
| all of a customer's, K1 1.2, B 0.1 | 50 | 0.7449, 21% | 0.7516, 21% | 0.6579, 16% | 0.7692, 22% | 0.8003, 24% |
| all of a customer's, K1 1.2, B 0.1 | 9 | 0.6600, 10% | 0.6765, 10% | 0.6028, 7% | 0.7092, 13% | 0.7716, 22% |
| an order, weighed, K1 1.2, B 0.1 | all | 0.4830, 20% | 0.4982, 20% | 0.4080, 17% | 0.5453, 21% | 0.6279, 22% |
| an order, weighed, K1 1.2, B 0.1 | 200 | 0.4705, 19% | 0.4839, 19% | 0.4005, 16% | 0.5304, 20% | 0.6056, 22% |
| an order, weighed, K1 1.2, B 0.1 | 50 | 0.4473, 16% | 0.4614, 17% | 0.3833, 13% | 0.5011, 18% | 0.5596, 22% |
| an order, weighed, K1 1.2, B 0.1 | 9 | 0.3765, 7% | 0.3852, 7% | 0.3467, 5% | 0.4176, 11% | 0.4885, 18% |

### uci

| the pairs | partners | the ten latest lines, the latest most | the ten latest lines | the latest order | the latest three orders | all |
|---|---:|---:|---:|---:|---:|---:|
| five places | all | 0.4259, 24% | 0.4292, 24% | 0.4539, 24% | 0.4709, 25% | 0.4683, 25% |
| five places | 200 | 0.4248, 23% | 0.4301, 23% | 0.4528, 24% | 0.4714, 25% | 0.4685, 25% |
| five places | 50 | 0.4155, 24% | 0.4239, 24% | 0.4474, 24% | 0.4691, 26% | 0.4671, 25% |
| five places | 9 | 0.4124, 9% | 0.4228, 9% | 0.4643, 16% | 0.4784, 22% | 0.4772, 24% |
| an order | all | 0.4745, 25% | 0.4762, 25% | 0.4807, 26% | 0.4802, 25% | 0.4729, 25% |
| an order | 200 | 0.4693, 26% | 0.4706, 26% | 0.4748, 26% | 0.4731, 26% | 0.4661, 25% |
| an order | 50 | 0.4630, 24% | 0.4622, 24% | 0.4605, 25% | 0.4609, 28% | 0.4516, 28% |
| an order | 9 | 0.5000, 9% | 0.5001, 9% | 0.5291, 14% | 0.5362, 21% | 0.5300, 24% |
| all of a customer's | all | 0.4499, 26% | 0.4508, 26% | 0.4517, 26% | 0.4513, 26% | 0.4438, 25% |
| all of a customer's | 200 | 0.4442, 26% | 0.4459, 26% | 0.4451, 26% | 0.4461, 26% | 0.4404, 26% |
| all of a customer's | 50 | 0.4259, 21% | 0.4249, 21% | 0.4273, 24% | 0.4240, 28% | 0.4205, 28% |
| all of a customer's | 9 | 0.4866, 7% | 0.4903, 7% | 0.5071, 11% | 0.5019, 17% | 0.4946, 21% |
| all of a customer's, weighed, K1 0, B 0 | all | 0.4680, 26% | 0.4674, 26% | 0.4731, 26% | 0.4723, 26% | 0.4637, 26% |
| all of a customer's, weighed, K1 0, B 0 | 200 | 0.4631, 26% | 0.4613, 26% | 0.4660, 26% | 0.4657, 26% | 0.4584, 26% |
| all of a customer's, weighed, K1 0, B 0 | 50 | 0.4457, 22% | 0.4451, 22% | 0.4477, 25% | 0.4416, 29% | 0.4365, 29% |
| all of a customer's, weighed, K1 0, B 0 | 9 | 0.4975, 8% | 0.5067, 8% | 0.5262, 12% | 0.5259, 18% | 0.5219, 22% |
| all of a customer's, weighed, K1 1.2, B 0 | all | 0.4614, 26% | 0.4623, 26% | 0.4616, 26% | 0.4625, 26% | 0.4567, 26% |
| all of a customer's, weighed, K1 1.2, B 0 | 200 | 0.4569, 26% | 0.4580, 26% | 0.4568, 26% | 0.4610, 26% | 0.4542, 26% |
| all of a customer's, weighed, K1 1.2, B 0 | 50 | 0.4417, 21% | 0.4403, 21% | 0.4414, 24% | 0.4410, 28% | 0.4356, 28% |
| all of a customer's, weighed, K1 1.2, B 0 | 9 | 0.4860, 7% | 0.4941, 7% | 0.5138, 11% | 0.5097, 17% | 0.5079, 21% |
| all of a customer's, weighed, K1 100, B 0 | all | 0.4046, 23% | 0.4024, 23% | 0.4102, 23% | 0.4146, 23% | 0.4136, 23% |
| all of a customer's, weighed, K1 100, B 0 | 200 | 0.4052, 23% | 0.4029, 23% | 0.4108, 23% | 0.4153, 23% | 0.4148, 23% |
| all of a customer's, weighed, K1 100, B 0 | 50 | 0.4007, 19% | 0.3972, 19% | 0.4018, 21% | 0.4069, 24% | 0.4054, 24% |
| all of a customer's, weighed, K1 100, B 0 | 9 | 0.4010, 6% | 0.3998, 6% | 0.4129, 9% | 0.4028, 14% | 0.3951, 17% |
| all of a customer's, weighed, K1 1.2, B 0.1 | all | 0.5044, 26% | 0.5052, 26% | 0.5065, 26% | 0.5104, 26% | 0.5046, 26% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 200 | 0.4924, 26% | 0.4910, 26% | 0.4959, 26% | 0.5005, 27% | 0.4931, 26% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 50 | 0.4809, 23% | 0.4784, 23% | 0.4817, 25% | 0.4806, 28% | 0.4751, 29% |
| all of a customer's, weighed, K1 1.2, B 0.1 | 9 | 0.5147, 9% | 0.5216, 9% | 0.5519, 14% | 0.5666, 21% | 0.5605, 24% |
| all of a customer's, weighed, K1 1.2, B 0.2 | all | 0.5344, 27% | 0.5385, 27% | 0.5421, 27% | 0.5486, 27% | 0.5408, 27% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 200 | 0.5164, 27% | 0.5188, 27% | 0.5208, 27% | 0.5225, 27% | 0.5147, 27% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 50 | 0.5108, 25% | 0.5140, 25% | 0.5150, 26% | 0.5200, 29% | 0.5133, 29% |
| all of a customer's, weighed, K1 1.2, B 0.2 | 9 | 0.5144, 9% | 0.5284, 9% | 0.5754, 15% | 0.5995, 23% | 0.5982, 25% |
| all of a customer's, weighed, K1 1.2, B 0.5 | all | 0.5694, 28% | 0.5760, 28% | 0.5973, 28% | 0.6170, 29% | 0.6044, 28% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 200 | 0.5500, 28% | 0.5573, 28% | 0.5683, 28% | 0.5802, 29% | 0.5695, 28% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 50 | 0.5389, 26% | 0.5503, 26% | 0.5760, 27% | 0.5977, 30% | 0.5845, 30% |
| all of a customer's, weighed, K1 1.2, B 0.5 | 9 | 0.5017, 10% | 0.5319, 10% | 0.5804, 17% | 0.6261, 24% | 0.6213, 27% |
| all of a customer's, K1 1.2, B 0.1 | all | 0.4799, 25% | 0.4775, 25% | 0.4762, 25% | 0.4789, 25% | 0.4734, 25% |
| all of a customer's, K1 1.2, B 0.1 | 200 | 0.4716, 25% | 0.4680, 25% | 0.4674, 25% | 0.4730, 25% | 0.4651, 25% |
| all of a customer's, K1 1.2, B 0.1 | 50 | 0.4457, 21% | 0.4429, 21% | 0.4444, 24% | 0.4446, 28% | 0.4404, 28% |
| all of a customer's, K1 1.2, B 0.1 | 9 | 0.4963, 8% | 0.5075, 8% | 0.5322, 12% | 0.5382, 19% | 0.5330, 23% |
| an order, weighed, K1 1.2, B 0.1 | all | 0.5345, 26% | 0.5402, 26% | 0.5510, 27% | 0.5657, 27% | 0.5527, 26% |
| an order, weighed, K1 1.2, B 0.1 | 200 | 0.5296, 26% | 0.5284, 26% | 0.5413, 27% | 0.5463, 27% | 0.5350, 26% |
| an order, weighed, K1 1.2, B 0.1 | 50 | 0.5198, 26% | 0.5326, 26% | 0.5397, 26% | 0.5512, 29% | 0.5388, 28% |
| an order, weighed, K1 1.2, B 0.1 | 9 | 0.5144, 10% | 0.5198, 10% | 0.5729, 16% | 0.6087, 24% | 0.6021, 26% |

## How much a request has to read

The medians over the requests of a shop, of what the gateway reads: the latest 500 lines of 365 days. recserve's pairs read the ten latest lines and its user vector the 50 latest.

| | Ta-Feng, 13,255 requests | X5-1, 18,969 requests | uci, 12,958 requests |
|---|---:|---:|---:|
| lines of the history | 19 | 60 | 86 |
| of these in the latest order | 5 | 5 | 16 |
| in the latest three orders | 13 | 15 | 42 |
| orders | 3 | 11 | 5 |

## The best sellers of so many days

Right items of ten that the customer had not bought, counted before the period's start.

| | 1 | 2 | 3 | 7 | 14 | 28 | 56 | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ta-Feng, the 28 days before the last | 0.1148 | 0.1398 | 0.1550 | 0.1492 | 0.1591 | 0.1318 | 0.1309 | 0.1286 |
| Ta-Feng, the last 28 days | 0.2290 | 0.2410 | 0.2204 | 0.2417 | 0.2240 | 0.2382 | 0.3175 | 0.3043 |
| X5-1, the 28 days before the last | 0.8909 | 0.8931 | 0.8919 | 0.8795 | 0.8759 | 0.8860 | 0.8800 | 0.8845 |
| X5-1, the last 28 days | 0.7429 | 0.7496 | 0.7464 | 0.7454 | 0.7654 | 0.7702 | 0.7760 | 0.7727 |

## Older purchases that count for less, and what sells now

A simple way of an independent reader, who found it on the two Amazon categories of D164 after a look at one of their periods: BM25 with K1 1.2, B 0 and every neighbour, each line of the history counting half after 120 days, times the root of 1 + the sales of the last 7 days. `partners.py simple` counts each part by itself, at the period's start and at the customer's own moment, with the sales until then. The rule's setting is the one of 60 with the most right items in the 28 days before: half-lives of none, 240, 120, 60 and 30 days, sales of 7, 14 and 28 days, to the power of 0, 0.25, 0.5 and 1. Where a value at an end of its list is taken the list goes on by one step, to 15 days, 3 or 56 days or the power 2, and the setting is chosen again.

| | asked for | neither | older purchases count half after 120 days | times the root of 1 + the sales of 7 days | both | the rule's setting | BM25 by its rule |
|---|---|---:|---:|---:|---:|---|---:|
| Ta-Feng, the 28 days before the last | at the start | 0.1521 | 0.1514 | 0.1886 | 0.1881 | 0.1869, half-life none, 3 days, power 1 | 0.1777 |
| Ta-Feng, the 28 days before the last | at their moment | 0.2033 | 0.2023 | 0.3084 | 0.3088 | 0.3549, half-life 60, 3 days, power 2 | 0.3042 |
| Ta-Feng, the last 28 days | at the start | 0.3307 | 0.3304 | 0.2991 | 0.2988 | 0.2991, half-life none, 7 days, power 0.5 | 0.3188 |
| Ta-Feng, the last 28 days | at their moment | 0.3415 | 0.3421 | 0.3949 | 0.3959 | 0.4823, half-life 30, 3 days, power 2 | 0.4701 |
| X5-1, the 28 days before the last | at the start | 0.8970 | 0.8967 | 0.9015 | 0.9018 | 0.9054, half-life 30, 3 days, power 1 | 0.9009 |
| X5-1, the 28 days before the last | at their moment | 0.9327 | 0.9325 | 0.9452 | 0.9454 | 0.9502, half-life 240, 3 days, power 0.5 | 0.9385 |
| X5-1, the last 28 days | at the start | 0.7834 | 0.7832 | 0.7795 | 0.7794 | 0.7804, half-life 120, 3 days, power 0.5 | 0.8143 |
| X5-1, the last 28 days | at their moment | 0.7837 | 0.7838 | 0.7828 | 0.7831 | 0.7828, half-life none, 3 days, power 1 | 0.8155 |
| Cell_Phones_and_Accessories, 15 periods | at the event | 0.0213 | 0.0241 | 0.0266 | 0.0297 | 0.0297 | 0.0212 |
| Patio_Lawn_and_Garden, 16 periods | at the event | 0.0171 | 0.0183 | 0.0186 | 0.0203 | 0.0203 | 0.0171 |

## The moment of the request

A shop's customers are asked for at the start of 28 days, and right is what they buy in these. Those who teach the ranker are asked for at their own first moment in the newest tenth of the events, right before they buy. Here the same customers with the same right items are asked for at their own first moment in the period, and the ranker is taught at the moment, at the start of the newest tenth, or at both. For the moment BM25 has a setting chosen on requests of the same kind, is fitted anew each day, and has the best sellers of a chosen number of days in its empty places; the ranker's bundle is that of the period's start, with the events since in the gateway. Seed 1 of ALS.

| | asked for | taught | today's | with BM25's score as a feature | today's candidates by BM25's score | BM25 |
|---|---|---|---|---|---:|---:|
| Ta-Feng, the 28 days before the last | at the start | at moment | 0.1627, -8.4% (-13.1% to -3.6%) over BM25 | 0.1816, +2.2% (-2.4% to +7.0%) over BM25 | 0.1763 | 0.1777 |
| Ta-Feng, the 28 days before the last | at the start | at start | 0.1915, +7.8% (+3.1% to +12.7%) over BM25 | 0.2015, +13.4% (+9.1% to +17.8%) over BM25 | 0.1763 | 0.1777 |
| Ta-Feng, the 28 days before the last | at the start | at start and moment | 0.1709, -3.8% (-8.6% to +1.1%) over BM25 | 0.1880, +5.8% (+1.1% to +10.5%) over BM25 | 0.1763 | 0.1777 |
| Ta-Feng, the 28 days before the last | at their moment | at moment | 0.3243, +6.6% (+2.9% to +10.3%) over BM25 | 0.3299, +8.5% (+4.8% to +12.2%) over BM25 | 0.1774 | 0.3042 |
| Ta-Feng, the 28 days before the last | at their moment | at start | 0.2660, -12.6% (-16.1% to -8.9%) over BM25 | 0.2411, -20.7% (-24.1% to -17.2%) over BM25 | 0.1774 | 0.3042 |
| Ta-Feng, the 28 days before the last | at their moment | at start and moment | 0.3101, +1.9% (-1.7% to +5.7%) over BM25 | 0.3063, +0.7% (-2.9% to +4.3%) over BM25 | 0.1774 | 0.3042 |
| Ta-Feng, the last 28 days | at the start | at moment | 0.2645, -17.0% (-19.5% to -14.5%) over BM25 | 0.2690, -15.6% (-18.1% to -13.1%) over BM25 | 0.3166 | 0.3188 |
| Ta-Feng, the last 28 days | at the start | at start | 0.2708, -15.1% (-17.6% to -12.5%) over BM25 | 0.2754, -13.6% (-16.1% to -11.0%) over BM25 | 0.3166 | 0.3188 |
| Ta-Feng, the last 28 days | at the start | at start and moment | 0.2653, -16.8% (-19.3% to -14.3%) over BM25 | 0.2666, -16.4% (-18.8% to -13.9%) over BM25 | 0.3166 | 0.3188 |
| Ta-Feng, the last 28 days | at their moment | at moment | 0.4527, -3.7% (-5.9% to -1.4%) over BM25 | 0.4561, -3.0% (-5.2% to -0.7%) over BM25 | 0.3169 | 0.4701 |
| Ta-Feng, the last 28 days | at their moment | at start | 0.4669, -0.7% (-2.8% to +1.6%) over BM25 | 0.4684, -0.4% (-2.6% to +1.9%) over BM25 | 0.3169 | 0.4701 |
| Ta-Feng, the last 28 days | at their moment | at start and moment | 0.4539, -3.5% (-5.6% to -1.2%) over BM25 | 0.4479, -4.7% (-6.8% to -2.4%) over BM25 | 0.3169 | 0.4701 |
| X5-1, the 28 days before the last | at the start | at moment | 0.8537, -5.2% (-6.3% to -4.2%) over BM25 | 0.8705, -3.4% (-4.6% to -2.2%) over BM25 | 0.9006 | 0.9009 |
| X5-1, the 28 days before the last | at their moment | at moment | 0.8874, -5.4% (-6.5% to -4.4%) over BM25 | 0.9025, -3.8% (-5.1% to -2.6%) over BM25 | 0.9006 | 0.9385 |
| X5-1, the last 28 days | at the start | at moment | 0.7865, -3.4% (-4.3% to -2.5%) over BM25 | 0.8290, +1.8% (+1.0% to +2.7%) over BM25 | 0.8181 | 0.8143 |
| X5-1, the last 28 days | at the start | at start | 0.7954, -2.3% (-3.3% to -1.4%) over BM25 | 0.8353, +2.6% (+1.7% to +3.4%) over BM25 | 0.8181 | 0.8143 |
| X5-1, the last 28 days | at the start | at start and moment | 0.7871, -3.3% (-4.3% to -2.4%) over BM25 | 0.8293, +1.8% (+0.9% to +2.7%) over BM25 | 0.8181 | 0.8143 |
| X5-1, the last 28 days | at their moment | at moment | 0.7931, -2.7% (-3.7% to -1.8%) over BM25 | 0.8342, +2.3% (+1.4% to +3.2%) over BM25 | 0.8179 | 0.8155 |
| X5-1, the last 28 days | at their moment | at start and moment | 0.7855, -3.7% (-4.7% to -2.7%) over BM25 | 0.8289, +1.6% (+0.7% to +2.6%) over BM25 | 0.8179 | 0.8155 |

## The strongest simple lists at the customer's own moment

The best sellers of so many days until that moment, of all items sold until then. The rule takes the length with the most right items in the 28 days before, asked for in the same way, and so for the simple way above. recserve is a mean over the seeds of ALS that are named. `partners.py later` holds that no list reads a purchase of its own moment or after it.

| | 1 days | 2 days | 3 days | 7 days | 14 days | 28 days | recserve, seeds | over the best sellers by the rule | over the simple way by the rule | over BM25 of the day |
|---|---:|---:|---:|---:|---:|---:|---|---|---|---|
| Ta-Feng, the 28 days before the last | 0.3351 | 0.3348 | 0.3329 | 0.3019 | 0.2782 | 0.2177 | 0.3246, 3 | 1 days: -3.1% (-5.9% to -0.2%) | half-life 60, 3 days, power 2, 0.3549: -8.5% (-11.0% to -6.0%) | K 2, K1 0, B 0, 49% of the places filled, 0.3042: +6.7% (+3.4% to +10.2%) |
| Ta-Feng, the last 28 days | 0.4968 | 0.4797 | 0.4601 | 0.4198 | 0.3627 | 0.2779 | 0.4504, 3 | 1 days: -9.3% (-11.3% to -7.3%) | half-life 30, 3 days, power 2, 0.4823: -6.6% (-8.3% to -4.9%) | K 2, K1 1.2, B 0, 46% of the places filled, 0.4701: -4.2% (-6.3% to -2.0%) |
| X5-1, the 28 days before the last | 0.9388 | 0.9448 | 0.9434 | 0.9444 | 0.9373 | 0.9376 | 0.8874, 1 | 28 days: -5.4% (-6.5% to -4.3%) | half-life 240, 3 days, power 0.5, 0.9502: -6.6% (-7.7% to -5.6%) | K all, K1 0, B 0, 0% of the places filled, 0.9385: -5.4% (-6.5% to -4.4%) |
| X5-1, the last 28 days | 0.7562 | 0.7579 | 0.7610 | 0.7610 | 0.7684 | 0.7721 | 0.7931, 1 | 2 days: +4.7% (+3.7% to +5.6%) | half-life none, 3 days, power 1, 0.7828: +1.3% (+0.4% to +2.3%) | K 10, K1 0, B 0, 0% of the places filled, 0.8155: -2.7% (-3.7% to -1.8%) |
