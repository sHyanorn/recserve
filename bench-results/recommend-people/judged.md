# The registered count: what the rule of seven costs where 0.6.0 was judged

`shelf_rules.py table` at 2815c771, by the two versions' own builders and gateways, 0.6.0 at 090592d and this version at e79d1fe ([D420, D423](../../docs/DECISIONS.md)). 95% intervals over 10,000 draws of the customers. The parts of the table that [measured.md](measured.md) has are left out here.

Added after the registered lines were known: `own` 10, which this version alone was asked, at the small shops; the weighed BM25 at the four categories; and all that stands behind the heading "What the small shops are like". The last tables hold this version against the simple lists that [0.6.0's record](../candidate-060/confirm.md) has for each small shop. List a goes by the times bought, of equals what sells more, then best sellers. The simple way is the weighed BM25.

A shop sends `own` 10 where under a tenth of its order lines are on items that seven customers bought. The tenth was set after two lots of results were known, `own` 10 here by the size of the shops and at [the second reader's shops](reader/README.md#own-10-or-auto), and before the small shops here were classed by the share.

The times of an answer are of a machine that counted several shops at once.

Right products among ten, a customer, or an event of a category.

### Grocery_and_Gourmet_Food

8 periods, 203,867 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, new ones | 0.0332 | 0.0344 | -3.5% (-4.3% to -2.7%) |
| without own, over the weighed BM25 | 0.0332 | 0.0292 | +13.7% (+11.4% to +16.1%) |

### Health_and_Household

8 periods, 408,201 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, new ones | 0.0235 | 0.0246 | -4.5% (-5.2% to -3.8%) |
| without own, over the weighed BM25 | 0.0235 | 0.0203 | +15.5% (+13.4% to +17.7%) |

### Pet_Supplies

8 periods, 264,525 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, new ones | 0.0307 | 0.0318 | -3.4% (-4.1% to -2.6%) |
| without own, over the weighed BM25 | 0.0307 | 0.0285 | +7.7% (+5.7% to +9.7%) |

### Sports_and_Outdoors

8 periods, 148,801 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, new ones | 0.0224 | 0.0254 | -12.0% (-13.7% to -10.4%) |
| without own, over the weighed BM25 | 0.0224 | 0.0225 | -0.5% (-3.6% to +2.7%) |

### X5

10 shops, 190,127 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8321 | 0.8312 | +0.1% (+0.0% to +0.2%) |
| own 5, all right products | 2.4325 | 2.4323 | +0.0% (-0.0% to +0.0%) |
| own auto, all right products | 3.1436 | 3.1418 | +0.1% (+0.0% to +0.1%) |
| without own, new ones | 0.8315 | 0.8307 | +0.1% (+0.0% to +0.2%) |
| own 5, new ones | 0.5123 | 0.5121 | +0.0% (-0.1% to +0.1%) |
| own auto, new ones | 0.1737 | 0.1711 | +1.5% (+1.4% to +1.7%) |
| without own, over the best sellers | 0.8315 | 0.7828 | +6.2% (+5.9% to +6.6%) |
| the best sellers, this version's over 0.6.0's | 0.7828 | 0.7828 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.6 ms in the middle and 8.4 at the 99th percentile, and 0.6.0's 2.5 and 10.5.

### X5, the customers of remainder 10

1 shops, 19,131 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8347 | 0.8346 | +0.0% (-0.2% to +0.2%) |
| own 5, all right products | 2.4331 | 2.4323 | +0.0% (-0.0% to +0.1%) |
| own auto, all right products | 3.1378 | 3.1376 | +0.0% (-0.1% to +0.1%) |
| without own, new ones | 0.8339 | 0.8339 | +0.0% (-0.2% to +0.2%) |
| own 5, new ones | 0.5166 | 0.5158 | +0.2% (-0.1% to +0.5%) |
| own auto, new ones | 0.1662 | 0.1640 | +1.4% (+0.9% to +1.9%) |
| without own, over the best sellers | 0.8339 | 0.7735 | +7.8% (+6.7% to +8.9%) |
| the best sellers, this version's over 0.6.0's | 0.7735 | 0.7735 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.7 ms in the middle and 10.3 at the 99th percentile, and 0.6.0's 2.6 and 10.0.

### X5, the customers of remainder 11

1 shops, 19,135 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8178 | 0.8176 | +0.0% (-0.2% to +0.2%) |
| own 5, all right products | 2.4159 | 2.4158 | +0.0% (-0.0% to +0.1%) |
| own auto, all right products | 3.1287 | 3.1262 | +0.1% (+0.0% to +0.2%) |
| without own, new ones | 0.8175 | 0.8172 | +0.0% (-0.2% to +0.2%) |
| own 5, new ones | 0.4998 | 0.4997 | +0.0% (-0.2% to +0.3%) |
| own auto, new ones | 0.1684 | 0.1666 | +1.1% (+0.7% to +1.6%) |
| without own, over the best sellers | 0.8175 | 0.7852 | +4.1% (+3.0% to +5.2%) |
| the best sellers, this version's over 0.6.0's | 0.7852 | 0.7852 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.6 ms in the middle and 10.0 at the 99th percentile, and 0.6.0's 2.5 and 9.5.

### X5, the customers of remainder 12

1 shops, 18,848 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8370 | 0.8376 | -0.1% (-0.3% to +0.1%) |
| own 5, all right products | 2.4611 | 2.4622 | -0.0% (-0.1% to +0.0%) |
| own auto, all right products | 3.1630 | 3.1598 | +0.1% (+0.0% to +0.2%) |
| without own, new ones | 0.8363 | 0.8369 | -0.1% (-0.3% to +0.1%) |
| own 5, new ones | 0.5199 | 0.5211 | -0.2% (-0.5% to +0.1%) |
| own auto, new ones | 0.1647 | 0.1620 | +1.7% (+1.2% to +2.2%) |
| without own, over the best sellers | 0.8363 | 0.7960 | +5.1% (+4.0% to +6.2%) |
| the best sellers, this version's over 0.6.0's | 0.7960 | 0.7960 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.5 ms in the middle and 9.5 at the 99th percentile, and 0.6.0's 2.4 and 8.9.

### X5, the customers of remainder 13

1 shops, 18,818 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8216 | 0.8195 | +0.3% (+0.0% to +0.5%) |
| own 5, all right products | 2.4294 | 2.4301 | -0.0% (-0.1% to +0.0%) |
| own auto, all right products | 3.1401 | 3.1388 | +0.0% (-0.0% to +0.1%) |
| without own, new ones | 0.8209 | 0.8188 | +0.3% (+0.0% to +0.5%) |
| own 5, new ones | 0.5074 | 0.5081 | -0.1% (-0.5% to +0.2%) |
| own auto, new ones | 0.1636 | 0.1605 | +1.9% (+1.3% to +2.6%) |
| without own, over the best sellers | 0.8209 | 0.7747 | +6.0% (+4.9% to +7.1%) |
| the best sellers, this version's over 0.6.0's | 0.7747 | 0.7747 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.6 ms in the middle and 10.2 at the 99th percentile, and 0.6.0's 2.4 and 9.5.

### X5, the customers of remainder 14

1 shops, 19,145 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8408 | 0.8402 | +0.1% (-0.1% to +0.3%) |
| own 5, all right products | 2.4317 | 2.4323 | -0.0% (-0.1% to +0.0%) |
| own auto, all right products | 3.1476 | 3.1462 | +0.0% (-0.0% to +0.1%) |
| without own, new ones | 0.8404 | 0.8397 | +0.1% (-0.1% to +0.3%) |
| own 5, new ones | 0.5146 | 0.5153 | -0.1% (-0.4% to +0.2%) |
| own auto, new ones | 0.1853 | 0.1806 | +2.6% (+2.0% to +3.2%) |
| without own, over the best sellers | 0.8404 | 0.7765 | +8.2% (+7.2% to +9.3%) |
| the best sellers, this version's over 0.6.0's | 0.7765 | 0.7765 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.4 ms in the middle and 4.2 at the 99th percentile, and 0.6.0's 2.3 and 4.1.

### X5, the customers of remainder 5

1 shops, 19,028 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8297 | 0.8311 | -0.2% (-0.4% to +0.0%) |
| own 5, all right products | 2.4336 | 2.4330 | +0.0% (-0.0% to +0.1%) |
| own auto, all right products | 3.1539 | 3.1534 | +0.0% (-0.1% to +0.1%) |
| without own, new ones | 0.8296 | 0.8310 | -0.2% (-0.4% to +0.1%) |
| own 5, new ones | 0.5134 | 0.5128 | +0.1% (-0.2% to +0.4%) |
| own auto, new ones | 0.1705 | 0.1690 | +0.9% (+0.4% to +1.4%) |
| without own, over the best sellers | 0.8296 | 0.7868 | +5.4% (+4.4% to +6.5%) |
| the best sellers, this version's over 0.6.0's | 0.7868 | 0.7868 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.4 ms in the middle and 5.2 at the 99th percentile, and 0.6.0's 4.2 and 13.7.

### X5, the customers of remainder 6

1 shops, 19,057 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8443 | 0.8428 | +0.2% (-0.0% to +0.4%) |
| own 5, all right products | 2.4387 | 2.4376 | +0.0% (-0.0% to +0.1%) |
| own auto, all right products | 3.1367 | 3.1351 | +0.1% (-0.0% to +0.1%) |
| without own, new ones | 0.8433 | 0.8418 | +0.2% (-0.0% to +0.4%) |
| own 5, new ones | 0.5249 | 0.5238 | +0.2% (-0.1% to +0.5%) |
| own auto, new ones | 0.1818 | 0.1789 | +1.6% (+1.1% to +2.2%) |
| without own, over the best sellers | 0.8433 | 0.7895 | +6.8% (+5.8% to +7.9%) |
| the best sellers, this version's over 0.6.0's | 0.7895 | 0.7895 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.5 ms in the middle and 4.1 at the 99th percentile, and 0.6.0's 2.3 and 4.0.

### X5, the customers of remainder 7

1 shops, 18,955 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8242 | 0.8230 | +0.1% (-0.1% to +0.4%) |
| own 5, all right products | 2.4267 | 2.4267 | -0.0% (-0.1% to +0.1%) |
| own auto, all right products | 3.1486 | 3.1467 | +0.1% (-0.0% to +0.1%) |
| without own, new ones | 0.8235 | 0.8223 | +0.2% (-0.1% to +0.4%) |
| own 5, new ones | 0.5084 | 0.5084 | -0.0% (-0.3% to +0.3%) |
| own auto, new ones | 0.1747 | 0.1721 | +1.5% (+1.0% to +2.0%) |
| without own, over the best sellers | 0.8235 | 0.7749 | +6.3% (+5.1% to +7.5%) |
| the best sellers, this version's over 0.6.0's | 0.7749 | 0.7749 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 2.3 ms in the middle and 5.0 at the 99th percentile, and 0.6.0's 3.7 and 12.2.

### X5, the customers of remainder 8

1 shops, 19,310 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8316 | 0.8278 | +0.5% (+0.2% to +0.7%) |
| own 5, all right products | 2.4187 | 2.4172 | +0.1% (-0.0% to +0.1%) |
| own auto, all right products | 3.1316 | 3.1292 | +0.1% (-0.0% to +0.2%) |
| without own, new ones | 0.8311 | 0.8273 | +0.5% (+0.2% to +0.7%) |
| own 5, new ones | 0.5077 | 0.5062 | +0.3% (-0.1% to +0.7%) |
| own auto, new ones | 0.1883 | 0.1863 | +1.1% (+0.7% to +1.6%) |
| without own, over the best sellers | 0.8311 | 0.7837 | +6.0% (+4.9% to +7.3%) |
| the best sellers, this version's over 0.6.0's | 0.7837 | 0.7837 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 3.1 ms in the middle and 5.6 at the 99th percentile, and 0.6.0's 2.5 and 9.1.

### X5, the customers of remainder 9

1 shops, 18,700 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.8392 | 0.8381 | +0.1% (-0.1% to +0.4%) |
| own 5, all right products | 2.4370 | 2.4366 | +0.0% (-0.0% to +0.1%) |
| own auto, all right products | 3.1484 | 3.1455 | +0.1% (+0.0% to +0.2%) |
| without own, new ones | 0.8388 | 0.8376 | +0.1% (-0.1% to +0.4%) |
| own 5, new ones | 0.5104 | 0.5100 | +0.1% (-0.2% to +0.4%) |
| own auto, new ones | 0.1728 | 0.1703 | +1.5% (+1.0% to +2.0%) |
| without own, over the best sellers | 0.8388 | 0.7874 | +6.5% (+5.4% to +7.7%) |
| the best sellers, this version's over 0.6.0's | 0.7874 | 0.7874 | +0.0% (+0.0% to +0.0%) |

An answer without `own` took 3.0 ms in the middle and 5.1 at the 99th percentile, and 0.6.0's 2.4 and 7.1.

### marketplace, shops of 3200 customers

42 shops, 15,498 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.1886 | 0.1898 | -0.6% (-1.9% to +0.6%) |
| own 5, all right products | 0.3717 | 0.3733 | -0.4% (-1.1% to +0.2%) |
| own auto, all right products | 0.3811 | 0.3836 | -0.6% (-1.4% to +0.1%) |
| without own, new ones | 0.1886 | 0.1898 | -0.6% (-1.9% to +0.6%) |
| own 5, new ones | 0.1516 | 0.1532 | -1.1% (-2.6% to +0.5%) |
| own auto, new ones | 0.1459 | 0.1465 | -0.4% (-2.1% to +1.3%) |
| without own, over the best sellers | 0.1886 | 0.1855 | +1.7% (-0.2% to +3.6%) |
| the best sellers, this version's over 0.6.0's | 0.1855 | 0.1854 | +0.1% (-0.2% to +0.4%) |
| own 10, over 0.6.0's own auto, all right products | 0.3776 | 0.3836 | -1.6% (-2.5% to -0.6%) |
| own 10, over 0.6.0's own auto, new ones | 0.1305 | 0.1465 | -10.9% (-12.9% to -9.0%) |
| own 10, over this version's own auto, all right products | 0.3776 | 0.3811 | -0.9% (-1.7% to -0.1%) |
| own 10, over this version's own auto, new ones | 0.1305 | 0.1459 | -10.5% (-12.0% to -9.2%) |

An answer without `own` took 1.0 ms in the middle and 4.3 at the 99th percentile, and 0.6.0's 1.1 and 5.1.

### marketplace, shops of 400 customers

216 shops, 9,835 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.1599 | 0.1446 | +10.6% (+7.3% to +14.1%) |
| own 5, all right products | 0.3359 | 0.3252 | +3.3% (+1.9% to +4.8%) |
| own auto, all right products | 0.3346 | 0.3288 | +1.8% (+0.1% to +3.4%) |
| without own, new ones | 0.1599 | 0.1446 | +10.6% (+7.3% to +14.1%) |
| own 5, new ones | 0.1292 | 0.1185 | +9.1% (+5.2% to +13.1%) |
| own auto, new ones | 0.1229 | 0.1079 | +13.9% (+9.7% to +18.6%) |
| without own, over the best sellers | 0.1599 | 0.1636 | -2.2% (-4.4% to -0.1%) |
| the best sellers, this version's over 0.6.0's | 0.1636 | 0.1160 | +41.0% (+34.8% to +47.6%) |
| own 10, over 0.6.0's own auto, all right products | 0.3418 | 0.3288 | +4.0% (+2.3% to +5.6%) |
| own 10, over 0.6.0's own auto, new ones | 0.1124 | 0.1079 | +4.1% (-0.1% to +8.6%) |
| own 10, over this version's own auto, all right products | 0.3418 | 0.3346 | +2.2% (+1.0% to +3.3%) |
| own 10, over this version's own auto, new ones | 0.1124 | 0.1229 | -8.6% (-10.3% to -7.0%) |

An answer without `own` took 0.6 ms in the middle and 4.6 at the 99th percentile, and 0.6.0's 1.1 and 6.2.

### marketplace, shops of 800 customers

450 shops, 41,468 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.1788 | 0.1746 | +2.4% (+1.3% to +3.5%) |
| own 5, all right products | 0.3692 | 0.3665 | +0.8% (+0.2% to +1.3%) |
| own auto, all right products | 0.3734 | 0.3731 | +0.1% (-0.5% to +0.8%) |
| without own, new ones | 0.1788 | 0.1746 | +2.4% (+1.3% to +3.5%) |
| own 5, new ones | 0.1448 | 0.1421 | +1.9% (+0.6% to +3.3%) |
| own auto, new ones | 0.1382 | 0.1319 | +4.7% (+3.2% to +6.3%) |
| without own, over the best sellers | 0.1788 | 0.1773 | +0.8% (-0.2% to +1.9%) |
| the best sellers, this version's over 0.6.0's | 0.1773 | 0.1563 | +13.4% (+11.5% to +15.4%) |
| own 10, over 0.6.0's own auto, all right products | 0.3765 | 0.3731 | +0.9% (+0.3% to +1.6%) |
| own 10, over 0.6.0's own auto, new ones | 0.1264 | 0.1319 | -4.2% (-5.7% to -2.7%) |
| own 10, over this version's own auto, all right products | 0.3765 | 0.3734 | +0.8% (+0.3% to +1.3%) |
| own 10, over this version's own auto, new ones | 0.1264 | 0.1382 | -8.5% (-9.3% to -7.7%) |

An answer without `own` took 0.5 ms in the middle and 4.6 at the 99th percentile, and 0.6.0's 1.0 and 6.0.

### megamarket, shops of 200 customers

201 shops, 12,737 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.0217 | 0.0093 | +131.9% (+91.8% to +184.3%) |
| own 5, all right products | 0.2564 | 0.2503 | +2.4% (+1.6% to +3.3%) |
| own auto, all right products | 0.2569 | 0.3255 | -21.1% (-22.8% to -19.3%) |
| without own, new ones | 0.0217 | 0.0092 | +135.9% (+95.1% to +190.7%) |
| own 5, new ones | 0.0123 | 0.0061 | +101.3% (+59.3% to +160.3%) |
| own auto, new ones | 0.0123 | 0.0017 | +613.6% (+391.7% to +1083.3%) |
| without own, over the best sellers | 0.0217 | 0.0217 | -0.4% (-1.2% to +0.0%) |
| the best sellers, this version's over 0.6.0's | 0.0217 | 0.0137 | +58.3% (+35.1% to +87.0%) |
| own 10, over 0.6.0's own auto, all right products | 0.3448 | 0.3255 | +5.9% (+4.3% to +7.5%) |
| own 10, over 0.6.0's own auto, new ones | 0.0042 | 0.0017 | +140.9% (+59.3% to +300.0%) |
| own 10, over this version's own auto, all right products | 0.3448 | 0.2569 | +34.2% (+31.7% to +36.9%) |
| own 10, over this version's own auto, new ones | 0.0042 | 0.0123 | -66.2% (-73.9% to -58.4%) |

An answer without `own` took 0.4 ms in the middle and 4.8 at the 99th percentile, and 0.6.0's 1.2 and 7.5.

### megamarket, shops of 3200 customers

40 shops, 40,416 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.0447 | 0.0485 | -7.8% (-11.0% to -4.5%) |
| own 5, all right products | 0.2664 | 0.2698 | -1.3% (-1.8% to -0.8%) |
| own auto, all right products | 0.3143 | 0.3388 | -7.3% (-8.1% to -6.4%) |
| without own, new ones | 0.0447 | 0.0485 | -7.8% (-11.0% to -4.5%) |
| own 5, new ones | 0.0260 | 0.0295 | -11.8% (-15.9% to -7.3%) |
| own auto, new ones | 0.0100 | 0.0107 | -6.9% (-15.5% to +2.8%) |
| without own, over the best sellers | 0.0447 | 0.0302 | +48.3% (+41.2% to +56.0%) |
| the best sellers, this version's over 0.6.0's | 0.0302 | 0.0302 | -0.1% (-0.3% to +0.0%) |
| own 10, over 0.6.0's own auto, all right products | 0.3372 | 0.3388 | -0.5% (-1.3% to +0.3%) |
| own 10, over 0.6.0's own auto, new ones | 0.0075 | 0.0107 | -30.3% (-37.3% to -22.7%) |
| own 10, over this version's own auto, all right products | 0.3372 | 0.3143 | +7.3% (+6.3% to +8.4%) |
| own 10, over this version's own auto, new ones | 0.0075 | 0.0100 | -25.1% (-29.6% to -20.7%) |

An answer without `own` took 0.5 ms in the middle and 6.9 at the 99th percentile, and 0.6.0's 1.6 and 7.8.

### megamarket, shops of 800 customers

450 shops, 113,985 asked.

| list | this version | 0.6.0, or what is named | change |
|---|---:|---:|---:|
| without own, all right products | 0.0302 | 0.0286 | +5.8% (+2.1% to +9.7%) |
| own 5, all right products | 0.2598 | 0.2606 | -0.3% (-0.6% to +0.0%) |
| own auto, all right products | 0.2809 | 0.3298 | -14.8% (-15.4% to -14.3%) |
| without own, new ones | 0.0302 | 0.0286 | +5.8% (+2.0% to +9.6%) |
| own 5, new ones | 0.0173 | 0.0181 | -4.3% (-8.7% to +0.3%) |
| own auto, new ones | 0.0121 | 0.0061 | +97.4% (+82.3% to +114.2%) |
| without own, over the best sellers | 0.0302 | 0.0310 | -2.4% (-4.5% to -0.4%) |
| the best sellers, this version's over 0.6.0's | 0.0310 | 0.0244 | +27.1% (+22.3% to +32.0%) |
| own 10, over 0.6.0's own auto, all right products | 0.3379 | 0.3298 | +2.4% (+1.9% to +3.0%) |
| own 10, over 0.6.0's own auto, new ones | 0.0059 | 0.0061 | -4.6% (-12.3% to +4.0%) |
| own 10, over this version's own auto, all right products | 0.3379 | 0.2809 | +20.3% (+19.5% to +21.1%) |
| own 10, over this version's own auto, new ones | 0.0059 | 0.0121 | -51.7% (-54.4% to -48.8%) |

An answer without `own` took 0.5 ms in the middle and 5.4 at the 99th percentile, and 0.6.0's 1.5 and 7.5.

### What the small shops are like

| set | order lines per item | of these on items that seven customers bought, the middle shop |
|---|---:|---:|
| marketplace | 1.6 to 2.9 | 27% |
| megamarket | 1.1 to 1.6 | 1% |

### The small shops by the share of the order lines on items that seven customers bought, all right products

| set, share | shops | asked | own 10 over 0.6.0's own auto | own 10 over this version's own auto | this version's own auto over 0.6.0's |
|---|---:|---:|---:|---:|---:|
| marketplace, 10% to 20% | 132 | 6,026 | +4.9% (+2.5% to +7.6%) | +2.3% (+0.7% to +3.9%) | +2.6% (+0.0% to +5.4%) |
| marketplace, 20% to 30% | 461 | 38,311 | +1.0% (+0.3% to +1.7%) | +0.8% (+0.3% to +1.4%) | +0.1% (-0.6% to +0.8%) |
| marketplace, 30% to 50% | 115 | 22,464 | -0.6% (-1.5% to +0.4%) | -0.2% (-1.0% to +0.6%) | -0.4% (-1.1% to +0.5%) |
| megamarket, 0% to 1% | 361 | 54,153 | +3.1% (+2.3% to +4.0%) | +24.8% (+23.5% to +26.1%) | -17.4% (-18.3% to -16.4%) |
| megamarket, 1% to 5% | 290 | 72,569 | +2.5% (+1.8% to +3.3%) | +19.4% (+18.4% to +20.4%) | -14.1% (-14.9% to -13.3%) |
| megamarket, 5% to 10% | 36 | 36,596 | -0.8% (-1.7% to +0.0%) | +7.1% (+6.1% to +8.2%) | -7.5% (-8.3% to -6.7%) |
| megamarket, 10% to 20% | 4 | 3,820 | +3.4% (+1.5% to +5.0%) | +9.0% (+6.1% to +11.8%) | -5.2% (-5.9% to -4.5%) |

### The second reader's shops, all right products

Cut from public orders, by real builds and gateways of their own programs, 95% intervals over draws of whole shops ([record](reader/README.md#own-10-or-auto)).

| shops | number | asked | order lines per item | of these on items that seven customers bought | own 10 over this version's own auto | this version's own auto over 0.6.0's |
|---|---:|---:|---:|---:|---:|---:|
| Electronics, 2,000 orders | 24 | 713 | 1.7 | 7% | +3.2% (+0.7% to +6.6%) | +0.8% (-8.6% to +11.6%) |
| Cosmetics, 2,000 orders | 32 | 3,661 | 2.0 | 20% | -4.5% (-7.5% to -1.2%) | -2.8% (-5.1% to -0.3%) |
| Cosmetics, 10,000 orders | 4 | 2,406 | 4.2 | 56% | -9.3% (-11.6% to -7.6%) | +0.1% (-0.9% to +1.0%) |
| Online Retail II, 1,000 orders | 24 | 978 | 7.0 | 60% | -3.6% (-7.8% to +1.8%) | -1.7% (-3.8% to +0.1%) |

### Small shops where 1 to 9 customers bought an item again, their own customers

| this version, over | both, the mean | marketplace | megamarket |
|---|---:|---:|---:|
| own auto, over list a, all right products | -10.2% (-11.7% to -8.7%) | +4.5% (+2.2% to +6.9%) | -24.9% (-26.6% to -23.1%) |
| own 10, over list a, all right products | +3.5% (+2.4% to +4.7%) | +6.4% (+4.5% to +8.3%) | +0.6% (-0.6% to +1.9%) |
| without own, over the simple way, new ones | +29.7% (+19.1% to +42.6%) | +26.7% (+20.4% to +33.4%) | +32.8% (+12.0% to +57.2%) |
| without own, over BM25, new ones | +44.0% (+31.1% to +60.5%) | +32.0% (+25.5% to +39.1%) | +55.9% (+30.7% to +88.4%) |
| without own, over the best sellers, new ones | +26.0% (+15.7% to +38.8%) | +11.1% (+6.4% to +15.9%) | +41.0% (+20.9% to +66.3%) |

### Small shops where 10 to 49 customers bought an item again, their own customers

| this version, over | both, the mean | marketplace | megamarket |
|---|---:|---:|---:|
| own auto, over list a, all right products | -7.3% (-7.9% to -6.7%) | +2.6% (+1.7% to +3.6%) | -17.2% (-17.8% to -16.6%) |
| own 10, over list a, all right products | +1.6% (+1.1% to +2.1%) | +3.5% (+2.7% to +4.4%) | -0.3% (-0.6% to +0.1%) |
| without own, over the simple way, new ones | +9.4% (+6.8% to +12.1%) | +14.1% (+12.0% to +16.2%) | +4.7% (-0.1% to +9.7%) |
| without own, over BM25, new ones | +21.0% (+17.8% to +24.3%) | +15.8% (+13.5% to +18.1%) | +26.2% (+20.2% to +32.6%) |
| without own, over the best sellers, new ones | +15.7% (+12.5% to +19.2%) | +4.9% (+3.0% to +7.0%) | +26.6% (+20.3% to +33.2%) |

### Small shops where 50 or more customers bought an item again, their own customers

| this version, over | both, the mean | marketplace | megamarket |
|---|---:|---:|---:|
| own auto, over list a, all right products | -3.3% (-4.1% to -2.5%) | +1.5% (+0.1% to +2.9%) | -8.1% (-9.0% to -7.2%) |
| own 10, over list a, all right products | -0.4% (-1.0% to +0.2%) | +0.6% (-0.4% to +1.6%) | -1.4% (-2.1% to -0.6%) |
| without own, over the simple way, new ones | -0.8% (-3.4% to +1.9%) | +2.9% (+0.6% to +5.5%) | -4.6% (-9.1% to +0.1%) |
| without own, over BM25, new ones | +4.5% (+0.7% to +8.5%) | +4.0% (+1.9% to +6.0%) | +5.1% (-2.4% to +12.8%) |
| without own, over the best sellers, new ones | +23.7% (+17.8% to +31.3%) | +2.3% (-0.3% to +4.7%) | +45.1% (+33.6% to +59.9%) |
