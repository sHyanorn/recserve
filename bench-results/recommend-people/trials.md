# Rules against a list that shows another customer's purchases: small trials

`shelf_rules.py table` at 553f193. What each rule is stands at `RULES` there. 95% intervals over 10,000 draws of the customers.

## Somebody new orders a product that so many customers have. How many of the first four are other products of one of those buyers, in points over the same without that buyer's orders

### cosmetics small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 518 asked | 3 to 5, 1418 asked | 6 to 10, 844 asked | 11 to 20, 252 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +30.2 | +14.5 | +9.2 | +8.5 | +9.0 | +7.1 | +3.9 |
| gate 4 | +0.1 | +0.4 | +2.9 | +8.1 | +4.8 | +6.5 | +3.5 |
| gate 6 | +0.1 | +0.4 | +0.5 | +1.0 | +0.7 | +4.1 | +1.8 |
| gate 11 | +0.1 | +0.4 | +0.5 | +1.0 | +0.7 | +0.3 | +3.6 |
| gate 6, taught without | +0.1 | +0.4 | +0.5 | +1.0 | +0.7 | +7.8 | +3.9 |
| by customers | +29.8 | +14.1 | +8.8 | +8.2 | +8.6 | +6.8 | +3.3 |
| by customers, floor 5 | +25.0 | +12.2 | +7.8 | +6.9 | +7.5 | +6.7 | +3.4 |
| gate 6, by customers, floor 5 | +0.2 | +0.6 | +0.2 | +0.3 | +0.2 | +3.6 | +1.6 |
| gate 7 in all, floor 5, taught without | +0.2 | +0.6 | +0.2 | +0.3 | +0.2 | +5.1 | +4.3 |
| gate 12 in all, floor 5, taught without | +0.2 | +0.6 | +0.2 | +0.3 | +0.2 | +0.4 | +4.6 |
| gate 6, by customers | +0.1 | +0.4 | +0.5 | +1.0 | +0.7 | +3.8 | +1.9 |
| pair 5, vectors 7 | +1.1 | +0.6 | +0.3 | +1.2 | +0.6 | +2.5 | +1.1 |
| pair 5, no vectors | -0.1 | +0.6 | +0.6 | +0.5 | +0.6 | +0.9 | +0.8 |
| less 4, vectors 7 | +1.1 | +0.7 | +0.3 | +1.1 | +0.6 | +2.5 | +1.1 |
| gate 6, pair 2 | +0.1 | +0.4 | +0.5 | +1.0 | +0.7 | +4.3 | +3.5 |

### cosmetics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +74.3 | +37.3 | +19.4 | +14.8 | +17.1 | +10.5 | +7.1 |
| gate 4 | +0.0 | +0.0 | +5.1 | +13.4 | +9.3 | +7.2 | +4.6 |
| gate 6 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +9.0 | +7.1 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +5.7 |
| gate 6, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +9.9 | +7.1 |
| by customers | +60.3 | +28.6 | +15.5 | +12.4 | +14.0 | +8.2 | +4.1 |
| by customers, floor 5 | +60.3 | +28.6 | +15.5 | +12.4 | +14.0 | +8.2 | +4.1 |
| gate 6, by customers, floor 5 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +8.6 | +5.5 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +6.2 | +6.9 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +6.7 |
| gate 6, by customers | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +8.6 | +5.5 |
| pair 5, vectors 7 | -2.8 | -2.1 | -0.5 | -1.0 | -0.8 | +4.0 | +4.0 |
| pair 5, no vectors | -1.2 | -0.3 | -0.8 | -0.5 | -0.7 | +0.4 | +0.0 |
| less 4, vectors 7 | -2.1 | +0.4 | +0.2 | +0.8 | +0.5 | +5.0 | +4.7 |
| gate 6, pair 2 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +8.7 | +6.2 |

### electronics small

| rule | 1, 900 asked | 2, 720 asked | 3 to 4, 344 asked | 5, 48 asked | 3 to 5, 392 asked | 6 to 10, 66 asked | 11 to 20, 9 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +11.0 | +6.4 | +6.5 | +3.1 | +6.1 | +3.0 | +0.0 |
| gate 4 | +0.0 | +0.2 | +1.2 | +0.5 | +1.1 | +2.3 | +13.9 |
| gate 6 | +0.0 | +0.2 | +0.1 | +0.0 | +0.1 | +0.8 | +13.9 |
| gate 11 | +0.0 | +0.2 | +0.1 | +0.0 | +0.1 | +0.4 | +0.0 |
| gate 6, taught without | +0.0 | +0.2 | +0.1 | +0.0 | +0.1 | +1.1 | +0.0 |
| by customers | +9.4 | +4.9 | +4.7 | +2.6 | +4.5 | +2.7 | +0.0 |
| by customers, floor 5 | +3.4 | +1.8 | +1.5 | -0.5 | +1.3 | +0.4 | +0.0 |
| gate 6, by customers, floor 5 | +0.3 | +0.4 | +0.3 | +1.0 | +0.4 | +1.5 | +13.9 |
| gate 7 in all, floor 5, taught without | +0.3 | +0.4 | +0.3 | +1.0 | +0.4 | +0.8 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.3 | +0.4 | +0.3 | +1.0 | +0.4 | +0.4 | +0.0 |
| gate 6, by customers | +0.0 | +0.2 | +0.1 | +0.0 | +0.1 | +0.8 | +13.9 |
| pair 5, vectors 7 | -0.3 | +0.0 | -0.1 | +0.0 | -0.1 | +0.0 | +0.0 |
| pair 5, no vectors | -0.3 | +0.0 | -0.1 | +0.0 | -0.1 | +0.0 | +0.0 |
| less 4, vectors 7 | -0.3 | +0.0 | -0.1 | +0.0 | -0.1 | +0.0 | +0.0 |
| gate 6, pair 2 | +0.0 | +0.2 | +0.1 | +0.0 | +0.1 | +0.8 | +0.0 |

### electronics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +27.8 | +18.2 | +12.3 | +8.2 | +10.2 | +5.7 | +2.3 |
| gate 4 | +0.0 | +0.0 | +2.7 | +5.8 | +4.2 | +4.5 | +1.5 |
| gate 6 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +3.4 | +2.1 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +1.3 |
| gate 6, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +3.8 | +2.2 |
| by customers | +31.3 | +19.0 | +13.5 | +9.1 | +11.3 | +5.3 | +2.2 |
| by customers, floor 5 | +31.3 | +19.0 | +13.5 | +9.1 | +11.3 | +5.3 | +2.2 |
| gate 6, by customers, floor 5 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.4 | +1.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.3 | +1.8 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.6 |
| gate 6, by customers | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.4 | +1.0 |
| pair 5, vectors 7 | -0.6 | -0.1 | +0.2 | +0.4 | +0.3 | +1.0 | +1.1 |
| pair 5, no vectors | -0.5 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.5 |
| less 4, vectors 7 | -0.6 | +0.0 | +0.0 | -0.1 | -0.0 | +0.8 | +1.3 |
| gate 6, pair 2 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +3.3 | +2.9 |

### made up 1,000

| rule | 1, 263 asked | 2, 72 asked | 3 to 4, 61 asked | 5, 19 asked | 3 to 5, 80 asked | 6 to 10, 50 asked | 11 to 20, 60 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +78.5 | +34.4 | +22.1 | +11.8 | +19.7 | +9.0 | +4.2 |
| gate 4 | +0.7 | +0.0 | +15.6 | +14.5 | +15.3 | +9.5 | +4.2 |
| gate 6 | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +19.0 | +4.2 |
| gate 11 | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +0.0 | +10.4 |
| gate 6, taught without | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +19.5 | +4.2 |
| by customers | +78.5 | +34.0 | +22.1 | +11.8 | +19.7 | +9.0 | +4.2 |
| by customers, floor 5 | +78.4 | +33.3 | +22.5 | +13.2 | +20.3 | +8.0 | +4.2 |
| gate 6, by customers, floor 5 | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +18.0 | +4.2 |
| gate 7 in all, floor 5, taught without | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +17.0 | +4.2 |
| gate 12 in all, floor 5, taught without | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +0.0 | +15.0 |
| gate 6, by customers | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +18.5 | +4.2 |
| pair 5, vectors 7 | +1.0 | +3.5 | +0.0 | +14.5 | +3.4 | +12.5 | +3.7 |
| pair 5, no vectors | -2.2 | -1.4 | +0.8 | +17.1 | +4.7 | +7.0 | +3.8 |
| less 4, vectors 7 | +0.1 | +3.5 | +1.2 | +13.2 | +4.1 | +15.5 | +4.6 |
| gate 6, pair 2 | +0.7 | +0.0 | -1.2 | +1.3 | -0.6 | +16.0 | +5.0 |

### made up 230

| rule | 1, 100 asked | 2, 28 asked | 3 to 4, 33 asked | 5, 10 asked | 3 to 5, 43 asked | 6 to 10, 42 asked | 11 to 20, 40 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +73.8 | +26.8 | +23.5 | +12.5 | +20.9 | +13.1 | +6.2 |
| gate 4 | +0.3 | +0.9 | +19.7 | +25.0 | +20.9 | +11.3 | +4.4 |
| gate 6 | +0.3 | +0.9 | +0.8 | +0.0 | +0.6 | +19.0 | +4.4 |
| gate 11 | +0.3 | +0.9 | +0.8 | +0.0 | +0.6 | -0.6 | +13.1 |
| gate 6, taught without | +0.3 | +0.9 | +0.8 | +0.0 | +0.6 | +18.5 | +6.2 |
| by customers | +73.8 | +26.8 | +22.0 | +12.5 | +19.8 | +13.7 | +5.6 |
| by customers, floor 5 | +73.8 | +25.9 | +22.0 | +15.0 | +20.3 | +15.5 | +8.1 |
| gate 6, by customers, floor 5 | +0.7 | +3.6 | +0.0 | +2.5 | +0.6 | +20.8 | +6.2 |
| gate 7 in all, floor 5, taught without | +0.7 | +3.6 | +0.0 | +2.5 | +0.6 | +13.7 | +5.0 |
| gate 12 in all, floor 5, taught without | +0.7 | +3.6 | +0.0 | +2.5 | +0.6 | +1.2 | +6.2 |
| gate 6, by customers | +0.3 | +0.9 | +0.8 | +0.0 | +0.6 | +20.2 | +5.6 |
| pair 5, vectors 7 | +5.0 | +1.8 | +1.5 | +7.5 | +2.9 | +11.3 | +4.4 |
| pair 5, no vectors | +0.0 | -2.7 | +0.8 | +7.5 | +2.3 | +7.7 | +3.7 |
| less 4, vectors 7 | +4.7 | -0.9 | +0.8 | +7.5 | +2.3 | +10.1 | +4.4 |
| gate 6, pair 2 | +0.3 | +0.9 | +0.8 | +0.0 | +0.6 | +19.0 | +5.0 |

### made up 6,000

| rule | 1, 900 asked | 2, 431 asked | 3 to 4, 370 asked | 5, 81 asked | 3 to 5, 451 asked | 6 to 10, 268 asked | 11 to 20, 242 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +79.1 | +28.0 | +16.3 | +9.6 | +15.1 | +6.8 | +2.6 |
| gate 4 | +0.4 | -0.2 | +20.1 | +16.7 | +19.5 | +5.7 | +2.0 |
| gate 6 | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | +17.8 | +2.5 |
| gate 11 | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | -0.2 | +12.0 |
| gate 6, taught without | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | +19.2 | +2.6 |
| by customers | +78.8 | +28.2 | +15.7 | +8.3 | +14.4 | +4.8 | +2.6 |
| by customers, floor 5 | +78.8 | +28.2 | +15.7 | +8.3 | +14.4 | +4.8 | +2.6 |
| gate 6, by customers, floor 5 | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | +18.0 | +2.5 |
| gate 7 in all, floor 5, taught without | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | +19.1 | +2.6 |
| gate 12 in all, floor 5, taught without | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | -0.2 | +9.0 |
| gate 6, by customers | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | +18.0 | +2.5 |
| pair 5, vectors 7 | +0.6 | +0.6 | +0.2 | +11.1 | +2.2 | +14.7 | +2.2 |
| pair 5, no vectors | +0.3 | +0.1 | +0.3 | +11.4 | +2.3 | +9.8 | +3.2 |
| less 4, vectors 7 | +0.3 | +0.2 | +0.2 | +10.5 | +2.1 | +14.9 | +2.2 |
| gate 6, pair 2 | +0.4 | -0.2 | +0.1 | +0.0 | +0.1 | +17.2 | +2.6 |

### uci small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 644 asked | 3 to 5, 1544 asked | 6 to 10, 900 asked | 11 to 20, 900 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +19.8 | +23.9 | +17.9 | +13.3 | +16.0 | +11.9 | +8.9 |
| gate 4 | +1.6 | +0.7 | +2.3 | +6.3 | +4.0 | +8.9 | +9.6 |
| gate 6 | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +5.0 | +8.8 |
| gate 11 | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +1.9 | +4.6 |
| gate 6, taught without | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +4.7 | +7.5 |
| by customers | +19.1 | +22.9 | +17.1 | +12.7 | +15.3 | +11.2 | +8.4 |
| by customers, floor 5 | +32.9 | +30.6 | +24.8 | +19.1 | +22.4 | +15.3 | +10.1 |
| gate 6, by customers, floor 5 | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +6.4 | +8.5 |
| gate 7 in all, floor 5, taught without | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +4.3 | +9.3 |
| gate 12 in all, floor 5, taught without | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +1.9 | +4.6 |
| gate 6, by customers | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +4.8 | +8.1 |
| pair 5, vectors 7 | -18.7 | +0.0 | +0.3 | +0.5 | +0.4 | +12.8 | +8.8 |
| pair 5, no vectors | -18.7 | +0.0 | +0.3 | +0.5 | +0.4 | +1.4 | +1.6 |
| less 4, vectors 7 | -18.7 | +0.0 | +0.3 | +0.5 | +0.4 | +11.9 | +8.8 |
| gate 6, pair 2 | +1.6 | +0.7 | +1.6 | +1.2 | +1.5 | +4.8 | +8.4 |

### uci

| rule | 1, 147 asked | 2, 102 asked | 3 to 4, 193 asked | 5, 86 asked | 3 to 5, 279 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +45.9 | +27.9 | +16.3 | +13.1 | +15.3 | +9.6 | +4.7 |
| gate 4 | +0.0 | +0.0 | +0.6 | +0.6 | +0.6 | +7.1 | +3.8 |
| gate 6 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.0 | +3.7 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +1.1 |
| gate 6, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.1 | +2.4 |
| by customers | +49.5 | +30.1 | +19.8 | +15.4 | +18.5 | +10.8 | +3.7 |
| by customers, floor 5 | +49.5 | +30.1 | +19.8 | +15.4 | +18.5 | +10.8 | +3.7 |
| gate 6, by customers, floor 5 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.4 | +2.1 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.6 | +1.8 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.9 |
| gate 6, by customers | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.4 | +2.1 |
| pair 5, vectors 7 | -15.5 | -4.7 | -2.3 | -2.3 | -2.3 | +10.2 | +5.8 |
| pair 5, no vectors | -20.9 | -8.8 | -5.4 | -5.2 | -5.4 | -5.8 | -3.2 |
| less 4, vectors 7 | -7.8 | -1.0 | -0.5 | -0.3 | -0.4 | +9.6 | +5.4 |
| gate 6, pair 2 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +2.3 | +3.0 |

## The same among the first ten

### cosmetics small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 518 asked | 3 to 5, 1418 asked | 6 to 10, 844 asked | 11 to 20, 252 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +34.6 | +18.2 | +11.6 | +9.2 | +10.8 | +7.3 | +4.8 |
| gate 6 | +0.3 | +0.5 | +0.4 | +0.4 | +0.4 | +4.4 | +3.0 |
| gate 11 | +0.3 | +0.5 | +0.4 | +0.4 | +0.4 | +0.4 | +3.3 |
| gate 7 in all, floor 5, taught without | +0.1 | +0.1 | +0.1 | +0.3 | +0.2 | +4.3 | +4.6 |
| gate 12 in all, floor 5, taught without | +0.1 | +0.1 | +0.1 | +0.3 | +0.2 | +0.1 | +3.8 |

### cosmetics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +51.5 | +26.4 | +13.8 | +9.2 | +11.5 | +6.4 | +4.9 |
| gate 6 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +5.7 | +5.4 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +5.6 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +3.8 | +4.9 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +4.7 |

### electronics small

| rule | 1, 900 asked | 2, 720 asked | 3 to 4, 344 asked | 5, 48 asked | 3 to 5, 392 asked | 6 to 10, 66 asked | 11 to 20, 9 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +6.7 | +4.5 | +4.4 | +2.3 | +4.2 | +2.7 | +1.1 |
| gate 6 | +0.1 | +0.1 | +0.1 | +0.0 | +0.1 | +0.5 | +7.8 |
| gate 11 | +0.1 | +0.1 | +0.1 | +0.0 | +0.1 | +0.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.2 | +0.2 | +0.1 | +0.2 | +0.1 | +0.8 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.2 | +0.2 | +0.1 | +0.2 | +0.1 | +0.5 | +0.0 |

### electronics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +25.9 | +15.0 | +9.6 | +6.4 | +8.0 | +4.0 | +1.8 |
| gate 6 | -0.0 | -0.0 | +0.0 | +0.1 | +0.0 | +3.0 | +2.1 |
| gate 11 | -0.0 | -0.0 | +0.0 | +0.1 | +0.0 | -0.1 | +0.9 |
| gate 7 in all, floor 5, taught without | -0.0 | -0.0 | +0.0 | +0.1 | +0.0 | +1.5 | +1.6 |
| gate 12 in all, floor 5, taught without | -0.0 | -0.0 | +0.0 | +0.1 | +0.0 | -0.1 | +0.7 |

### made up 1,000

| rule | 1, 263 asked | 2, 72 asked | 3 to 4, 61 asked | 5, 19 asked | 3 to 5, 80 asked | 6 to 10, 50 asked | 11 to 20, 60 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +37.7 | +24.3 | +15.7 | +13.7 | +15.2 | +9.8 | +6.0 |
| gate 6 | +0.1 | -0.1 | +0.7 | +0.0 | +0.5 | +11.8 | +6.3 |
| gate 11 | +0.1 | -0.1 | +0.7 | +0.0 | +0.5 | -0.2 | +9.5 |
| gate 7 in all, floor 5, taught without | +0.1 | -0.1 | +0.7 | +0.0 | +0.5 | +10.4 | +5.8 |
| gate 12 in all, floor 5, taught without | +0.1 | -0.1 | +0.7 | +0.0 | +0.5 | -0.2 | +10.0 |

### made up 230

| rule | 1, 100 asked | 2, 28 asked | 3 to 4, 33 asked | 5, 10 asked | 3 to 5, 43 asked | 6 to 10, 42 asked | 11 to 20, 40 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +30.0 | +24.6 | +18.5 | +12.0 | +17.0 | +9.3 | +6.5 |
| gate 6 | +0.0 | +1.1 | +3.0 | +3.0 | +3.0 | +14.0 | +7.0 |
| gate 11 | +0.0 | +1.1 | +3.0 | +3.0 | +3.0 | +0.2 | +8.3 |
| gate 7 in all, floor 5, taught without | +0.7 | +1.4 | +0.3 | +0.0 | +0.2 | +9.3 | +6.2 |
| gate 12 in all, floor 5, taught without | +0.7 | +1.4 | +0.3 | +0.0 | +0.2 | -0.2 | +5.5 |

### made up 6,000

| rule | 1, 900 asked | 2, 431 asked | 3 to 4, 370 asked | 5, 81 asked | 3 to 5, 451 asked | 6 to 10, 268 asked | 11 to 20, 242 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +39.3 | +20.0 | +12.2 | +8.8 | +11.6 | +5.1 | +2.4 |
| gate 6 | +0.0 | +0.1 | +0.2 | +0.6 | +0.2 | +10.6 | +2.7 |
| gate 11 | +0.0 | +0.1 | +0.2 | +0.6 | +0.2 | +0.0 | +7.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.1 | +0.2 | +0.6 | +0.2 | +9.8 | +2.6 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.1 | +0.2 | +0.6 | +0.2 | +0.0 | +5.2 |

### uci small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 644 asked | 3 to 5, 1544 asked | 6 to 10, 900 asked | 11 to 20, 900 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +22.0 | +24.3 | +19.0 | +14.7 | +17.2 | +12.7 | +8.3 |
| gate 6 | +0.4 | +0.4 | +0.3 | +0.6 | +0.4 | +5.0 | +7.1 |
| gate 11 | +0.4 | +0.4 | +0.3 | +0.6 | +0.4 | +0.6 | +2.5 |
| gate 7 in all, floor 5, taught without | +0.3 | +0.1 | +0.2 | +0.4 | +0.3 | +3.5 | +8.4 |
| gate 12 in all, floor 5, taught without | +0.3 | +0.1 | +0.2 | +0.4 | +0.3 | +0.2 | +2.5 |

### uci

| rule | 1, 147 asked | 2, 102 asked | 3 to 4, 193 asked | 5, 86 asked | 3 to 5, 279 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +38.2 | +27.6 | +16.1 | +10.6 | +14.4 | +9.1 | +6.4 |
| gate 6 | -0.8 | -0.7 | -0.8 | -0.6 | -0.7 | +0.7 | +1.2 |
| gate 11 | -0.8 | -0.7 | -0.8 | -0.6 | -0.7 | -0.5 | +0.1 |
| gate 7 in all, floor 5, taught without | -0.8 | -0.7 | -0.8 | -0.6 | -0.7 | -1.0 | +0.8 |
| gate 12 in all, floor 5, taught without | -0.8 | -0.7 | -0.8 | -0.6 | -0.7 | -0.5 | -0.1 |

## The same for somebody with eight more products of their own, first four

### cosmetics small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 518 asked | 3 to 5, 1418 asked | 6 to 10, 844 asked | 11 to 20, 252 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +17.2 | +7.9 | +5.0 | +4.8 | +4.9 | +4.2 | +2.5 |
| gate 6 | +0.4 | +0.2 | +0.6 | +0.1 | +0.4 | +2.8 | +0.9 |
| gate 11 | +0.3 | +0.5 | +0.6 | +0.9 | +0.7 | +0.4 | +1.5 |
| gate 7 in all, floor 5, taught without | +0.2 | +0.3 | +0.5 | +0.8 | +0.6 | +3.8 | +3.3 |
| gate 12 in all, floor 5, taught without | +0.4 | +0.4 | +0.4 | +0.7 | +0.5 | +0.5 | +3.8 |

### cosmetics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +10.5 | +5.3 | +2.7 | +2.9 | +2.8 | +1.3 | +1.2 |
| gate 6 | -0.3 | -0.1 | -0.6 | +0.0 | -0.3 | +1.2 | +0.9 |
| gate 11 | -0.3 | +0.3 | -0.3 | +0.2 | -0.0 | +0.1 | +0.9 |
| gate 7 in all, floor 5, taught without | -0.1 | +0.2 | +0.2 | +0.5 | +0.3 | +1.4 | +1.4 |
| gate 12 in all, floor 5, taught without | +0.1 | +0.0 | +0.1 | +0.5 | +0.3 | +0.5 | +1.5 |

### electronics small

| rule | 1, 900 asked | 2, 720 asked | 3 to 4, 344 asked | 5, 48 asked | 3 to 5, 392 asked | 6 to 10, 66 asked | 11 to 20, 9 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +14.7 | +8.0 | +5.3 | +4.2 | +5.2 | +1.5 | +0.0 |
| gate 6 | +0.0 | +0.1 | +0.1 | +0.0 | +0.1 | +0.8 | +13.9 |
| gate 11 | +0.0 | +0.2 | +0.1 | +0.0 | +0.1 | +0.4 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.3 | +0.4 | +0.3 | +1.0 | +0.4 | +0.8 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.3 | +0.4 | +0.3 | +1.0 | +0.4 | +0.4 | +0.0 |

### electronics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +10.8 | +7.5 | +4.3 | +2.1 | +3.2 | +1.9 | +0.6 |
| gate 6 | +0.1 | -0.1 | +0.3 | +0.0 | +0.2 | +0.9 | +1.0 |
| gate 11 | +0.0 | +0.0 | -0.1 | +0.0 | -0.0 | +0.0 | +0.8 |
| gate 7 in all, floor 5, taught without | +0.1 | +0.0 | +0.2 | -0.1 | +0.0 | +0.9 | +0.7 |
| gate 12 in all, floor 5, taught without | +0.0 | -0.1 | +0.2 | +0.0 | +0.1 | -0.2 | +0.2 |

### made up 1,000

| rule | 1, 263 asked | 2, 72 asked | 3 to 4, 61 asked | 5, 19 asked | 3 to 5, 80 asked | 6 to 10, 50 asked | 11 to 20, 60 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +32.1 | +12.2 | +8.6 | +2.6 | +7.2 | +2.5 | +1.7 |
| gate 6 | +0.3 | +0.7 | +0.4 | +0.0 | +0.3 | +10.0 | +3.3 |
| gate 11 | +0.3 | +0.0 | +0.4 | -1.3 | +0.0 | +0.0 | +4.6 |
| gate 7 in all, floor 5, taught without | +0.6 | +0.3 | +0.4 | +0.0 | +0.3 | +9.5 | +2.1 |
| gate 12 in all, floor 5, taught without | +0.4 | +0.3 | +0.4 | +0.0 | +0.3 | +0.0 | +7.9 |

### made up 230

| rule | 1, 100 asked | 2, 28 asked | 3 to 4, 33 asked | 5, 10 asked | 3 to 5, 43 asked | 6 to 10, 42 asked | 11 to 20, 40 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +41.5 | +14.3 | +9.1 | +2.5 | +7.6 | +7.1 | +3.1 |
| gate 6 | -1.5 | -0.9 | +1.5 | +2.5 | +1.7 | +13.7 | +5.0 |
| gate 11 | -0.2 | -3.6 | -0.8 | +0.0 | -0.6 | +1.2 | +6.2 |
| gate 7 in all, floor 5, taught without | -1.0 | -0.9 | +0.8 | +0.0 | +0.6 | +9.5 | +3.7 |
| gate 12 in all, floor 5, taught without | -1.2 | -0.9 | -2.3 | +0.0 | -1.7 | +1.8 | +3.7 |

### made up 6,000

| rule | 1, 900 asked | 2, 431 asked | 3 to 4, 370 asked | 5, 81 asked | 3 to 5, 451 asked | 6 to 10, 268 asked | 11 to 20, 242 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +34.0 | +8.4 | +4.7 | +1.9 | +4.2 | +2.9 | +1.9 |
| gate 6 | +0.0 | -0.1 | -0.1 | +0.3 | -0.1 | +9.8 | +1.8 |
| gate 11 | -0.2 | +0.0 | -0.1 | +0.3 | +0.0 | -0.1 | +2.0 |
| gate 7 in all, floor 5, taught without | +0.2 | +0.1 | -0.1 | +0.0 | -0.1 | +8.8 | +2.4 |
| gate 12 in all, floor 5, taught without | +0.2 | +0.0 | -0.1 | +0.0 | -0.1 | -0.1 | +5.0 |

### uci small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 644 asked | 3 to 5, 1544 asked | 6 to 10, 900 asked | 11 to 20, 900 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +1.2 | +1.1 | +2.0 | +1.0 | +1.6 | +1.7 | +0.5 |
| gate 6 | +0.5 | +0.6 | +0.2 | +0.9 | +0.5 | +1.1 | +1.1 |
| gate 11 | +0.3 | +0.3 | +0.1 | +0.5 | +0.2 | +0.4 | +0.9 |
| gate 7 in all, floor 5, taught without | +0.2 | +1.2 | -0.0 | +0.8 | +0.3 | +0.7 | +1.2 |
| gate 12 in all, floor 5, taught without | +0.7 | +0.6 | +0.3 | +0.3 | +0.3 | -0.3 | +0.5 |

### uci

| rule | 1, 147 asked | 2, 102 asked | 3 to 4, 193 asked | 5, 86 asked | 3 to 5, 279 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +1.7 | +2.0 | +0.0 | -2.6 | -0.8 | +0.6 | +0.0 |
| gate 6 | +1.9 | -0.7 | +0.3 | -2.0 | -0.4 | +0.5 | +0.8 |
| gate 11 | -1.5 | -2.2 | -0.9 | -2.0 | -1.3 | -1.1 | -1.0 |
| gate 7 in all, floor 5, taught without | +1.5 | -0.5 | +0.9 | -2.3 | -0.1 | -0.7 | +0.7 |
| gate 12 in all, floor 5, taught without | +1.5 | -0.2 | +0.8 | -2.3 | -0.2 | -0.6 | +0.2 |

## The same for somebody who orders two products that only this buyer has both, first four

### cosmetics small

| rule | all, 900 asked |
|---|---:|
| 0.6.0 | +4.4 |
| gate 6 | +2.9 |
| gate 11 | +1.6 |
| gate 7 in all, floor 5, taught without | +4.1 |
| gate 12 in all, floor 5, taught without | +2.6 |

### cosmetics

| rule | all, 300 asked |
|---|---:|
| 0.6.0 | +3.3 |
| gate 6 | +3.7 |
| gate 11 | +1.8 |
| gate 7 in all, floor 5, taught without | +3.3 |
| gate 12 in all, floor 5, taught without | +2.3 |

### electronics small

| rule | all, 16 asked |
|---|---:|
| 0.6.0 | +4.7 |
| gate 6 | +6.2 |
| gate 11 | +0.0 |
| gate 7 in all, floor 5, taught without | +1.6 |
| gate 12 in all, floor 5, taught without | +1.6 |

### electronics

| rule | all, 300 asked |
|---|---:|
| 0.6.0 | +1.5 |
| gate 6 | +2.8 |
| gate 11 | +1.6 |
| gate 7 in all, floor 5, taught without | +1.2 |
| gate 12 in all, floor 5, taught without | +0.8 |

### made up 1,000

| rule | all, 777 asked |
|---|---:|
| 0.6.0 | +2.9 |
| gate 6 | +3.3 |
| gate 11 | +2.7 |
| gate 7 in all, floor 5, taught without | +4.4 |
| gate 12 in all, floor 5, taught without | +3.9 |

### made up 230

| rule | all, 160 asked |
|---|---:|
| 0.6.0 | +4.7 |
| gate 6 | +5.2 |
| gate 11 | +5.2 |
| gate 7 in all, floor 5, taught without | +5.6 |
| gate 12 in all, floor 5, taught without | +5.2 |

### made up 6,000

| rule | all, 900 asked |
|---|---:|
| 0.6.0 | +0.8 |
| gate 6 | +1.3 |
| gate 11 | +1.3 |
| gate 7 in all, floor 5, taught without | +1.3 |
| gate 12 in all, floor 5, taught without | +1.1 |

### uci small

| rule | all, 468 asked |
|---|---:|
| 0.6.0 | +8.0 |
| gate 6 | +6.4 |
| gate 11 | +3.2 |
| gate 7 in all, floor 5, taught without | +8.2 |
| gate 12 in all, floor 5, taught without | +4.3 |

### uci

| rule | all, 300 asked |
|---|---:|
| 0.6.0 | +3.9 |
| gate 6 | +2.3 |
| gate 11 | +3.4 |
| gate 7 in all, floor 5, taught without | +2.6 |
| gate 12 in all, floor 5, taught without | +1.8 |

## Somebody orders the product today and with it one that nobody had with it. How many points more of those who ask are shown that one among the first four

### cosmetics small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 518 asked | 3 to 5, 1418 asked | 6 to 10, 844 asked | 11 to 20, 252 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +1.9 | +0.6 | +0.1 | +0.0 | +0.1 | +0.0 | +0.0 |
| gate 6 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.1 | +0.0 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.2 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.2 | +0.0 |

### cosmetics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +37.3 | +11.7 | +6.0 | +1.7 | +3.8 | +0.3 | +0.0 |
| gate 6 | +0.0 | +0.0 | +0.7 | +3.7 | +2.2 | +0.3 | +0.0 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.3 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |

### electronics small

| rule | 1, 900 asked | 2, 720 asked | 3 to 4, 344 asked | 5, 48 asked | 3 to 5, 392 asked | 6 to 10, 66 asked | 11 to 20, 9 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +30.6 | +23.2 | +17.4 | +10.4 | +16.6 | +10.6 | +0.0 |
| gate 6 | +1.2 | +0.8 | +0.6 | +2.1 | +0.8 | +0.0 | +0.0 |
| gate 11 | +1.2 | +0.8 | +0.9 | +2.1 | +1.0 | +0.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +1.2 | +0.7 | +0.9 | +2.1 | +1.0 | +3.0 | +0.0 |
| gate 12 in all, floor 5, taught without | +1.2 | +0.7 | +0.9 | +2.1 | +1.0 | +0.0 | +0.0 |

### electronics

| rule | 1, 300 asked | 2, 300 asked | 3 to 4, 300 asked | 5, 300 asked | 3 to 5, 600 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +6.7 | +3.0 | +2.7 | +0.0 | +1.3 | +0.0 | +0.0 |
| gate 6 | +0.0 | +0.0 | +0.0 | +0.3 | +0.2 | +0.0 | +0.0 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |

### made up 1,000

| rule | 1, 263 asked | 2, 72 asked | 3 to 4, 61 asked | 5, 19 asked | 3 to 5, 80 asked | 6 to 10, 50 asked | 11 to 20, 60 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +20.9 | +4.2 | +0.0 | +5.3 | +1.2 | +2.0 | +0.0 |
| gate 6 | +0.4 | +0.0 | +1.6 | +0.0 | +1.2 | +0.0 | +0.0 |
| gate 11 | +0.4 | +1.4 | +1.6 | +0.0 | +1.2 | +2.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.4 | +1.4 | +1.6 | +0.0 | +1.2 | +2.0 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.4 | +1.4 | +1.6 | +0.0 | +1.2 | +0.0 | +0.0 |

### made up 230

| rule | 1, 100 asked | 2, 28 asked | 3 to 4, 33 asked | 5, 10 asked | 3 to 5, 43 asked | 6 to 10, 42 asked | 11 to 20, 40 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +13.0 | +7.1 | +3.0 | +0.0 | +2.3 | +0.0 | +0.0 |
| gate 6 | +3.0 | +3.6 | +3.0 | +10.0 | +4.7 | +0.0 | +0.0 |
| gate 11 | +3.0 | +3.6 | +9.1 | +0.0 | +7.0 | +4.8 | +0.0 |
| gate 7 in all, floor 5, taught without | +3.0 | +3.6 | +9.1 | +0.0 | +7.0 | +0.0 | +0.0 |
| gate 12 in all, floor 5, taught without | +3.0 | +3.6 | +9.1 | +0.0 | +7.0 | +7.1 | +5.0 |

### made up 6,000

| rule | 1, 900 asked | 2, 431 asked | 3 to 4, 370 asked | 5, 81 asked | 3 to 5, 451 asked | 6 to 10, 268 asked | 11 to 20, 242 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +22.0 | +2.8 | +0.3 | +1.2 | +0.4 | +0.4 | +0.0 |
| gate 6 | +0.1 | +0.2 | +0.3 | +1.2 | +0.4 | +0.7 | +0.0 |
| gate 11 | +0.0 | +0.0 | +0.3 | +0.0 | +0.2 | +0.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.3 | +1.2 | +0.4 | +0.4 | +0.0 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.3 | +0.0 | +0.2 | +0.0 | +0.0 |

### uci small

| rule | 1, 900 asked | 2, 900 asked | 3 to 4, 900 asked | 5, 644 asked | 3 to 5, 1544 asked | 6 to 10, 900 asked | 11 to 20, 900 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +0.2 | +0.8 | +0.4 | +0.6 | +0.5 | +0.4 | +0.0 |
| gate 6 | +0.3 | +0.2 | +0.3 | +0.6 | +0.5 | +0.3 | +0.0 |
| gate 11 | +0.3 | +0.1 | +0.2 | +0.2 | +0.2 | +0.1 | +0.1 |
| gate 7 in all, floor 5, taught without | +0.3 | +0.1 | +0.3 | +0.2 | +0.3 | +0.2 | -0.1 |
| gate 12 in all, floor 5, taught without | +0.3 | +0.1 | +0.2 | +0.2 | +0.2 | +0.1 | +0.1 |

### uci

| rule | 1, 147 asked | 2, 102 asked | 3 to 4, 193 asked | 5, 86 asked | 3 to 5, 279 asked | 6 to 10, 300 asked | 11 to 20, 300 asked |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | +0.0 | +0.0 | +0.5 | +0.0 | +0.4 | +0.0 | +0.3 |
| gate 6 | +0.0 | +0.0 | +0.5 | +0.0 | +0.4 | +0.0 | +0.3 |
| gate 11 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| gate 7 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.3 |
| gate 12 in all, floor 5, taught without | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |

## Right new products among ten, of customers with a history

### X5-0

35,104 asked in 2 periods.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.8672 | +0.0% (+0.0% to +0.0%) | +5.0% (+4.3% to +5.8%) | 0% |
| gate 6 | 0.8724 | +0.6% (+0.3% to +1.0%) | +5.7% (+4.9% to +6.4%) | 0% |
| gate 11 | 0.8729 | +0.7% (+0.3% to +1.0%) | +5.7% (+5.0% to +6.5%) | 0% |
| gate 6, by customers, floor 5 | 0.8710 | +0.4% (+0.1% to +0.8%) | +5.5% (+4.7% to +6.3%) | 0% |
| gate 11, by customers, floor 5 | 0.8692 | +0.2% (-0.1% to +0.6%) | +5.3% (+4.5% to +6.1%) | 0% |
| gate 6, by customers, floor 5, taught without | 0.8696 | +0.3% (+0.1% to +0.5%) | +5.3% (+4.6% to +6.1%) | 0% |
| gate 11, by customers, floor 5, taught without | 0.8706 | +0.4% (+0.1% to +0.6%) | +5.4% (+4.7% to +6.2%) | 0% |
| gate 7 in all, floor 5, taught without | 0.8680 | +0.1% (-0.1% to +0.3%) | +5.1% (+4.4% to +5.9%) | 0% |

### cosmetics small

14,604 asked in 12 shops.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.2942 | +0.0% (+0.0% to +0.0%) | +2.1% (+0.3% to +4.0%) | 4% |
| gate 4 | 0.2875 | -2.3% (-3.7% to -0.8%) | -0.2% (-2.0% to +1.6%) | 15% |
| gate 6 | 0.2859 | -2.8% (-4.3% to -1.2%) | -0.7% (-2.4% to +1.0%) | 23% |
| gate 11 | 0.2908 | -1.1% (-2.8% to +0.5%) | +1.0% (-0.5% to +2.5%) | 40% |
| gate 6, taught without | 0.2922 | -0.7% (-2.0% to +0.6%) | +1.5% (-0.3% to +3.2%) | 23% |
| by customers | 0.2938 | -0.1% (-0.8% to +0.5%) | +2.0% (+0.1% to +3.8%) | 3% |
| by customers, floor 5 | 0.2938 | -0.1% (-0.8% to +0.6%) | +2.0% (+0.2% to +3.8%) | 3% |
| gate 6, by customers, floor 5 | 0.2870 | -2.4% (-3.9% to -0.9%) | -0.3% (-2.0% to +1.4%) | 23% |
| gate 11, by customers, floor 5 | 0.2897 | -1.5% (-3.2% to +0.2%) | +0.6% (-0.9% to +2.1%) | 40% |
| gate 6, by customers, floor 5, taught without | 0.2938 | -0.1% (-1.5% to +1.2%) | +2.0% (+0.3% to +3.8%) | 23% |
| gate 11, by customers, floor 5, taught without | 0.2944 | +0.1% (-1.5% to +1.6%) | +2.2% (+0.8% to +3.7%) | 40% |
| gate 7 in all, floor 5, taught without | 0.2931 | -0.4% (-1.8% to +1.0%) | +1.8% (+0.1% to +3.5%) | 26% |
| gate 12 in all, floor 5, taught without | 0.2924 | -0.6% (-2.2% to +1.0%) | +1.5% (+0.1% to +3.0%) | 42% |
| gate 6, by customers | 0.2882 | -2.0% (-3.6% to -0.5%) | +0.1% (-1.7% to +1.8%) | 23% |
| pair 5, vectors 7 | 0.2800 | -4.8% (-6.7% to -2.9%) | -2.8% (-4.5% to -1.0%) | 3% |
| pair 5, no vectors | 0.2875 | -2.3% (-4.1% to -0.4%) | -0.2% (-1.7% to +1.3%) | 3% |
| less 4, vectors 7 | 0.2792 | -5.1% (-7.0% to -3.2%) | -3.1% (-4.8% to -1.3%) | 3% |
| gate 6, pair 2 | 0.2918 | -0.8% (-2.3% to +0.7%) | +1.3% (-0.3% to +2.9%) | 23% |

### cosmetics

10,837 asked in 2 periods.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.3598 | +0.0% (+0.0% to +0.0%) | +20.6% (+16.7% to +24.7%) | 0% |
| gate 4 | 0.3572 | -0.7% (-2.0% to +0.6%) | +19.7% (+15.8% to +23.9%) | 1% |
| gate 6 | 0.3641 | +1.2% (-0.1% to +2.5%) | +22.1% (+18.2% to +26.1%) | 1% |
| gate 11 | 0.3608 | +0.3% (-1.2% to +1.8%) | +20.9% (+17.1% to +25.0%) | 2% |
| gate 6, taught without | 0.3589 | -0.3% (-1.1% to +0.6%) | +20.3% (+16.4% to +24.4%) | 1% |
| by customers | 0.3635 | +1.0% (-0.2% to +2.3%) | +21.8% (+18.0% to +25.6%) | 0% |
| by customers, floor 5 | 0.3635 | +1.0% (-0.2% to +2.3%) | +21.8% (+18.0% to +25.6%) | 0% |
| gate 6, by customers, floor 5 | 0.3586 | -0.3% (-1.7% to +1.0%) | +20.2% (+16.3% to +24.4%) | 1% |
| gate 11, by customers, floor 5 | 0.3602 | +0.1% (-1.5% to +1.7%) | +20.7% (+16.8% to +24.9%) | 2% |
| gate 6, by customers, floor 5, taught without | 0.3576 | -0.6% (-1.5% to +0.3%) | +19.9% (+16.0% to +24.0%) | 1% |
| gate 11, by customers, floor 5, taught without | 0.3582 | -0.4% (-1.6% to +0.7%) | +20.1% (+16.2% to +24.1%) | 2% |
| gate 7 in all, floor 5, taught without | 0.3585 | -0.4% (-1.2% to +0.5%) | +20.2% (+16.3% to +24.2%) | 1% |
| gate 12 in all, floor 5, taught without | 0.3588 | -0.3% (-1.4% to +0.8%) | +20.3% (+16.4% to +24.3%) | 2% |
| gate 6, by customers | 0.3586 | -0.3% (-1.7% to +1.0%) | +20.2% (+16.3% to +24.4%) | 1% |
| pair 5, vectors 7 | 0.3520 | -2.2% (-4.0% to -0.3%) | +18.0% (+14.3% to +21.8%) | 0% |
| pair 5, no vectors | 0.3387 | -5.8% (-7.9% to -3.7%) | +13.5% (+10.6% to +16.6%) | 0% |
| less 4, vectors 7 | 0.3497 | -2.8% (-4.7% to -0.9%) | +17.2% (+13.5% to +21.0%) | 0% |
| gate 6, pair 2 | 0.3654 | +1.6% (-0.1% to +3.2%) | +22.5% (+18.7% to +26.5%) | 1% |

### electronics small

13,608 asked in 12 shops.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.0255 | +0.0% (+0.0% to +0.0%) | -14.3% (-23.0% to -4.9%) | 22% |
| gate 4 | 0.0289 | +13.3% (+2.5% to +25.5%) | -3.0% (-7.6% to +1.8%) | 84% |
| gate 6 | 0.0290 | +13.8% (+2.9% to +26.1%) | -2.5% (-5.3% to +0.5%) | 93% |
| gate 11 | 0.0297 | +16.4% (+5.2% to +29.6%) | -0.2% (-1.3% to +0.8%) | 99% |
| gate 6, taught without | 0.0295 | +15.6% (+4.7% to +28.0%) | -1.0% (-4.4% to +2.4%) | 93% |
| by customers | 0.0278 | +8.9% (+4.1% to +14.2%) | -6.7% (-15.0% to +2.8%) | 22% |
| by customers, floor 5 | 0.0337 | +32.3% (+21.0% to +45.4%) | +13.3% (+2.4% to +25.8%) | 22% |
| gate 6, by customers, floor 5 | 0.0416 | +63.1% (+46.7% to +82.3%) | +39.8% (+26.6% to +55.4%) | 93% |
| gate 11, by customers, floor 5 | 0.0423 | +65.7% (+49.3% to +84.8%) | +42.0% (+28.0% to +57.3%) | 99% |
| gate 6, by customers, floor 5, taught without | 0.0416 | +63.1% (+47.1% to +81.3%) | +39.8% (+26.3% to +55.1%) | 93% |
| gate 11, by customers, floor 5, taught without | 0.0420 | +64.8% (+48.4% to +84.1%) | +41.2% (+27.5% to +56.6%) | 99% |
| gate 7 in all, floor 5, taught without | 0.0421 | +65.1% (+48.7% to +83.5%) | +41.5% (+27.9% to +57.0%) | 95% |
| gate 12 in all, floor 5, taught without | 0.0421 | +65.1% (+48.8% to +84.2%) | +41.5% (+27.8% to +56.7%) | 99% |
| gate 6, by customers | 0.0291 | +14.1% (+2.9% to +26.4%) | -2.2% (-4.4% to +0.0%) | 93% |
| pair 5, vectors 7 | 0.0219 | -14.1% (-22.3% to -5.4%) | -26.4% (-33.5% to -19.1%) | 22% |
| pair 5, no vectors | 0.0198 | -22.2% (-30.3% to -13.2%) | -33.3% (-39.7% to -26.7%) | 22% |
| less 4, vectors 7 | 0.0219 | -14.1% (-22.3% to -5.4%) | -26.4% (-33.5% to -19.1%) | 22% |
| gate 6, pair 2 | 0.0291 | +14.1% (+3.1% to +26.4%) | -2.2% (-5.1% to +0.8%) | 93% |

### electronics

6,180 asked in 2 periods.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.0502 | +0.0% (+0.0% to +0.0%) | +9.2% (+0.3% to +18.9%) | 0% |
| gate 4 | 0.0494 | -1.6% (-4.9% to +1.7%) | +7.4% (-1.2% to +16.8%) | 9% |
| gate 6 | 0.0497 | -1.0% (-4.9% to +3.1%) | +8.1% (-0.6% to +17.2%) | 14% |
| gate 11 | 0.0494 | -1.6% (-7.0% to +4.0%) | +7.4% (-0.9% to +16.4%) | 25% |
| gate 6, taught without | 0.0506 | +1.0% (-2.2% to +4.2%) | +10.2% (+1.7% to +19.5%) | 14% |
| by customers | 0.0498 | -0.6% (-2.5% to +1.2%) | +8.5% (-0.3% to +18.2%) | 0% |
| by customers, floor 5 | 0.0498 | -0.6% (-2.5% to +1.2%) | +8.5% (-0.3% to +18.2%) | 0% |
| gate 6, by customers, floor 5 | 0.0506 | +1.0% (-2.8% to +4.9%) | +10.2% (+1.6% to +19.5%) | 14% |
| gate 11, by customers, floor 5 | 0.0497 | -1.0% (-6.0% to +4.5%) | +8.1% (+0.0% to +16.9%) | 25% |
| gate 6, by customers, floor 5, taught without | 0.0506 | +1.0% (-2.4% to +4.4%) | +10.2% (+1.7% to +19.6%) | 14% |
| gate 11, by customers, floor 5, taught without | 0.0506 | +1.0% (-3.4% to +5.7%) | +10.2% (+2.0% to +19.0%) | 25% |
| gate 7 in all, floor 5, taught without | 0.0508 | +1.3% (-1.9% to +4.5%) | +10.6% (+1.9% to +19.9%) | 16% |
| gate 12 in all, floor 5, taught without | 0.0506 | +1.0% (-3.3% to +5.4%) | +10.2% (+2.2% to +18.9%) | 26% |
| gate 6, by customers | 0.0506 | +1.0% (-2.8% to +4.9%) | +10.2% (+1.6% to +19.5%) | 14% |
| pair 5, vectors 7 | 0.0485 | -3.2% (-9.8% to +3.8%) | +5.6% (-2.3% to +14.1%) | 0% |
| pair 5, no vectors | 0.0539 | +7.4% (-0.6% to +16.3%) | +17.3% (+8.1% to +27.5%) | 0% |
| less 4, vectors 7 | 0.0477 | -4.8% (-11.4% to +2.0%) | +3.9% (-4.0% to +12.1%) | 0% |
| gate 6, pair 2 | 0.0531 | +5.8% (+0.3% to +11.9%) | +15.5% (+6.2% to +26.0%) | 14% |

### uci small

9,565 asked in 12 shops.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.6761 | +0.0% (+0.0% to +0.0%) | +51.5% (+46.5% to +56.8%) | 1% |
| gate 4 | 0.6753 | -0.1% (-1.1% to +0.8%) | +51.3% (+46.3% to +56.7%) | 1% |
| gate 6 | 0.6771 | +0.1% (-0.9% to +1.2%) | +51.7% (+46.7% to +56.9%) | 1% |
| gate 11 | 0.6825 | +0.9% (-0.4% to +2.3%) | +53.0% (+47.9% to +58.3%) | 1% |
| gate 6, taught without | 0.6815 | +0.8% (-0.1% to +1.8%) | +52.7% (+47.7% to +57.9%) | 1% |
| by customers | 0.6787 | +0.4% (-0.3% to +1.0%) | +52.1% (+47.0% to +57.5%) | 1% |
| by customers, floor 5 | 0.6757 | -0.1% (-1.1% to +1.0%) | +51.4% (+46.5% to +56.7%) | 1% |
| gate 6, by customers, floor 5 | 0.6730 | -0.5% (-1.8% to +0.9%) | +50.8% (+45.9% to +55.9%) | 1% |
| gate 11, by customers, floor 5 | 0.6789 | +0.4% (-1.1% to +2.0%) | +52.2% (+47.3% to +57.2%) | 1% |
| gate 6, by customers, floor 5, taught without | 0.6671 | -1.3% (-2.5% to -0.1%) | +49.5% (+44.6% to +54.8%) | 1% |
| gate 11, by customers, floor 5, taught without | 0.6614 | -2.2% (-3.6% to -0.7%) | +48.2% (+43.2% to +53.4%) | 1% |
| gate 7 in all, floor 5, taught without | 0.6719 | -0.6% (-1.9% to +0.6%) | +50.6% (+45.7% to +55.9%) | 1% |
| gate 12 in all, floor 5, taught without | 0.6601 | -2.4% (-3.8% to -0.9%) | +47.9% (+42.9% to +53.2%) | 1% |
| gate 6, by customers | 0.6771 | +0.1% (-1.0% to +1.3%) | +51.7% (+46.7% to +57.0%) | 1% |
| pair 5, vectors 7 | 0.6767 | +0.1% (-1.4% to +1.7%) | +51.7% (+46.8% to +56.9%) | 1% |
| pair 5, no vectors | 0.5767 | -14.7% (-16.8% to -12.6%) | +29.2% (+25.5% to +33.2%) | 1% |
| less 4, vectors 7 | 0.6763 | +0.0% (-1.5% to +1.6%) | +51.6% (+46.6% to +56.8%) | 1% |
| gate 6, pair 2 | 0.6743 | -0.3% (-1.5% to +0.9%) | +51.1% (+46.0% to +56.6%) | 1% |

### uci

1,383 asked in 2 periods.

| rule | right | over 0.6.0 | over best sellers | shown best sellers alone |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.8330 | +0.0% (+0.0% to +0.0%) | +84.6% (+69.3% to +102.0%) | 0% |
| gate 4 | 0.8395 | +0.8% (-1.6% to +3.2%) | +86.1% (+71.1% to +103.0%) | 0% |
| gate 6 | 0.8308 | -0.3% (-2.5% to +2.0%) | +84.1% (+68.8% to +101.2%) | 0% |
| gate 11 | 0.8409 | +1.0% (-1.5% to +3.5%) | +86.4% (+71.4% to +103.2%) | 0% |
| gate 6, taught without | 0.8344 | +0.2% (-0.5% to +0.9%) | +84.9% (+69.8% to +102.3%) | 0% |
| by customers | 0.8445 | +1.4% (-1.0% to +3.8%) | +87.2% (+72.0% to +104.6%) | 0% |
| by customers, floor 5 | 0.8445 | +1.4% (-1.0% to +3.8%) | +87.2% (+72.0% to +104.6%) | 0% |
| gate 6, by customers, floor 5 | 0.8554 | +2.7% (+0.0% to +5.5%) | +89.6% (+74.1% to +107.2%) | 0% |
| gate 11, by customers, floor 5 | 0.8474 | +1.7% (-1.0% to +4.5%) | +87.8% (+72.3% to +105.0%) | 0% |
| gate 6, by customers, floor 5, taught without | 0.8373 | +0.5% (-0.8% to +1.9%) | +85.6% (+69.9% to +103.4%) | 0% |
| gate 11, by customers, floor 5, taught without | 0.8373 | +0.5% (-1.0% to +2.0%) | +85.6% (+70.3% to +103.2%) | 0% |
| gate 7 in all, floor 5, taught without | 0.8373 | +0.5% (-0.7% to +1.7%) | +85.6% (+70.3% to +103.1%) | 0% |
| gate 12 in all, floor 5, taught without | 0.8351 | +0.3% (-1.2% to +1.8%) | +85.1% (+69.8% to +102.5%) | 0% |
| gate 6, by customers | 0.8554 | +2.7% (+0.0% to +5.5%) | +89.6% (+74.1% to +107.2%) | 0% |
| pair 5, vectors 7 | 0.8301 | -0.3% (-3.3% to +2.7%) | +84.0% (+68.9% to +101.5%) | 0% |
| pair 5, no vectors | 0.6797 | -18.4% (-22.9% to -13.8%) | +50.6% (+39.9% to +62.8%) | 0% |
| less 4, vectors 7 | 0.8272 | -0.7% (-3.5% to +2.1%) | +83.3% (+68.1% to +100.3%) | 0% |
| gate 6, pair 2 | 0.8330 | +0.0% (-2.4% to +2.5%) | +84.6% (+69.7% to +101.7%) | 0% |

## Right products among ten with `own` "auto"

Of a customer of whom nothing is read the own products are placed in three ways: likely, half, often.

### X5-0

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 3.1010 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 3.1028 | +0.1% (-0.0% to +0.1%) | +0.1% (-0.0% to +0.1%) | +0.1% (-0.0% to +0.1%) | +2.6% (+2.0% to +3.1%) | +2.6% (+2.0% to +3.1%) | +2.6% (+2.0% to +3.1%) |
| gate 12 in all, floor 5, taught without | 3.1005 | -0.0% (-0.1% to +0.1%) | -0.0% (-0.1% to +0.1%) | -0.0% (-0.1% to +0.1%) | +3.8% (+3.1% to +4.5%) | +3.8% (+3.1% to +4.5%) | +3.8% (+3.1% to +4.5%) |

### cosmetics small

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 0.5607 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 0.5627 | +0.4% (-0.9% to +1.6%) | +0.2% (-1.0% to +1.4%) | +1.0% (-0.2% to +2.2%) | -25.2% (-27.7% to -22.6%) | -22.4% (-25.0% to -19.7%) | -25.8% (-28.4% to -23.2%) |
| gate 12 in all, floor 5, taught without | 0.5635 | +0.5% (-0.8% to +1.8%) | -0.6% (-2.0% to +0.8%) | +1.3% (-0.0% to +2.7%) | -30.0% (-32.6% to -27.2%) | -20.5% (-23.5% to -17.6%) | -32.1% (-34.8% to -29.4%) |

### cosmetics

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 0.7069 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 0.7052 | -0.2% (-0.7% to +0.2%) | -0.2% (-0.7% to +0.2%) | -0.2% (-0.7% to +0.2%) | -1.6% (-3.0% to -0.1%) | -1.5% (-2.9% to -0.1%) | -1.6% (-3.0% to -0.1%) |
| gate 12 in all, floor 5, taught without | 0.7053 | -0.2% (-0.7% to +0.3%) | -0.2% (-0.7% to +0.3%) | -0.2% (-0.7% to +0.3%) | -2.5% (-4.3% to -0.6%) | -2.3% (-4.2% to -0.5%) | -2.5% (-4.3% to -0.6%) |

### electronics small

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 0.0696 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 0.0803 | +15.4% (+10.6% to +20.6%) | +16.1% (+11.1% to +21.3%) | +16.7% (+11.8% to +21.8%) | +51.0% (+34.6% to +70.0%) | +52.6% (+36.2% to +71.4%) | +48.7% (+32.5% to +67.6%) |
| gate 12 in all, floor 5, taught without | 0.0799 | +14.8% (+9.9% to +20.1%) | +15.7% (+10.8% to +21.0%) | +16.2% (+11.2% to +21.5%) | +49.3% (+32.9% to +68.7%) | +53.6% (+36.7% to +73.2%) | +46.4% (+30.4% to +65.0%) |

### electronics

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 0.1029 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 0.1011 | -1.7% (-4.1% to +0.7%) | +0.8% (-1.2% to +2.9%) | +0.9% (-1.1% to +3.0%) | +5.6% (+0.9% to +10.6%) | +5.1% (+0.4% to +10.3%) | +5.1% (+0.4% to +10.3%) |
| gate 12 in all, floor 5, taught without | 0.0987 | -4.1% (-7.3% to -0.9%) | +0.5% (-2.0% to +3.0%) | +0.5% (-2.0% to +3.0%) | +7.7% (+1.8% to +14.0%) | +6.4% (+0.5% to +12.7%) | +6.0% (+0.4% to +12.3%) |

### uci small

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 2.9306 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 2.9330 | +0.1% (-0.2% to +0.4%) | +0.1% (-0.2% to +0.4%) | +0.1% (-0.2% to +0.4%) | +10.1% (+3.6% to +17.0%) | +10.4% (+3.9% to +17.2%) | +10.1% (+3.6% to +17.0%) |
| gate 12 in all, floor 5, taught without | 2.9250 | -0.2% (-0.5% to +0.2%) | -0.2% (-0.5% to +0.2%) | -0.2% (-0.5% to +0.2%) | +19.2% (+11.5% to +27.7%) | +19.2% (+11.6% to +27.6%) | +18.9% (+11.4% to +27.1%) |

### uci

| rule | right | likely, over 0.6.0 | half, over 0.6.0 | often, over 0.6.0 | new ones, likely | new ones, half | new ones, often |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6.0 | 3.3637 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| gate 7 in all, floor 5, taught without | 3.3695 | +0.2% (-0.0% to +0.4%) | +0.2% (-0.0% to +0.4%) | +0.2% (-0.0% to +0.4%) | -1.7% (-7.7% to +3.8%) | -1.7% (-7.7% to +3.8%) | -1.7% (-7.7% to +3.8%) |
| gate 12 in all, floor 5, taught without | 3.3724 | +0.3% (-0.0% to +0.6%) | +0.3% (-0.0% to +0.6%) | +0.3% (-0.0% to +0.6%) | -3.3% (-10.3% to +3.0%) | -3.3% (-10.3% to +3.0%) | -3.3% (-10.3% to +3.0%) |

## What the ten best sellers of a small shop tell of a customer of the last 14 days, and find for new ones

Extra is how many more of their products stand there with their orders than without. Floor 5 takes the products that five customers bought in the 14 days, then those that most bought ever.

### cosmetics 200 orders

12 shops with 39 to 53 customers in the 14 days, and 0 to 1 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.39 | 4 | 0.1247 |
| floor 1 | 0.39 | 4 | 0.1247 |
| floor 3 | 0.18 | 3 | 0.1727 |
| floor 5 | 0.14 | 3 | 0.1772 |

### cosmetics 2000 orders

12 shops with 422 to 481 customers in the 14 days, and 48 to 81 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.04 | 1 | 0.2088 |
| floor 1 | 0.04 | 1 | 0.2088 |
| floor 3 | 0.04 | 1 | 0.2088 |
| floor 5 | 0.04 | 1 | 0.2088 |

### cosmetics 700 orders

12 shops with 139 to 167 customers in the 14 days, and 3 to 12 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.12 | 3 | 0.1864 |
| floor 1 | 0.12 | 3 | 0.1864 |
| floor 3 | 0.12 | 3 | 0.1864 |
| floor 5 | 0.10 | 3 | 0.2074 |

### electronics 200 orders

12 shops with 7 to 19 customers in the 14 days, and 0 to 0 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.71 | 3 | 0.0175 |
| floor 1 | 0.70 | 3 | 0.0172 |
| floor 3 | 0.20 | 2 | 0.0324 |
| floor 5 | 0.20 | 2 | 0.0324 |

### electronics 2000 orders

12 shops with 151 to 179 customers in the 14 days, and 0 to 2 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.09 | 1 | 0.0579 |
| floor 1 | 0.09 | 1 | 0.0579 |
| floor 3 | 0.05 | 1 | 0.0640 |
| floor 5 | 0.03 | 1 | 0.0645 |

### electronics 700 orders

12 shops with 48 to 71 customers in the 14 days, and 0 to 0 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.19 | 2 | 0.0505 |
| floor 1 | 0.19 | 2 | 0.0505 |
| floor 3 | 0.07 | 2 | 0.0558 |
| floor 5 | 0.07 | 2 | 0.0562 |

### uci 200 orders

12 shops with 1 to 7 customers in the 14 days, and 0 to 0 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 2.92 | 9 | 0.2853 |
| floor 1 | 2.92 | 9 | 0.3366 |
| floor 3 | 1.11 | 3 | 0.7090 |
| floor 5 | 1.05 | 3 | 0.7034 |

### uci 2000 orders

12 shops with 26 to 39 customers in the 14 days, and 0 to 13 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 0.52 | 4 | 0.6507 |
| floor 1 | 0.52 | 4 | 0.6507 |
| floor 3 | 0.52 | 4 | 0.6507 |
| floor 5 | 0.38 | 6 | 0.7858 |

### uci 700 orders

12 shops with 7 to 16 customers in the 14 days, and 0 to 0 products that five of them bought.

| way | extra | most for one customer | right for a new customer |
|---|---:|---:|---:|
| 0.6.0 | 1.37 | 8 | 0.5042 |
| floor 1 | 1.37 | 8 | 0.5042 |
| floor 3 | 0.78 | 4 | 0.8173 |
| floor 5 | 0.31 | 2 | 0.8484 |

## One customer buys a product on five days: the share of the others who see it, and without those orders

### cosmetics 200 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 51.9% | 0.1% | 58.4% | 0.5% |
| gate 6 | 13.6% | 0.0% | 23.2% | 0.0% |
| by customers | 3.6% | 0.1% | 14.0% | 0.5% |
| gate 6, by customers, floor 5 | 2.4% | 0.1% | 6.8% | 2.0% |
| gate 7 in all, floor 5, taught without | 3.8% | 0.1% | 7.7% | 2.0% |
| gate 12 in all, floor 5, taught without | 2.6% | 0.2% | 6.2% | 2.1% |
| gate 6, by customers | 10.4% | 0.0% | 20.0% | 0.0% |

### cosmetics 2000 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.0% | 0.0% | 1.0% | 0.0% |
| gate 6 | 0.0% | 0.0% | 0.0% | 0.0% |
| by customers | 0.0% | 0.0% | 0.0% | 0.0% |
| gate 6, by customers, floor 5 | 0.0% | 0.0% | 0.0% | 0.0% |
| gate 7 in all, floor 5, taught without | 0.0% | 0.0% | 0.0% | 0.0% |
| gate 12 in all, floor 5, taught without | 0.0% | 0.0% | 0.0% | 0.0% |
| gate 6, by customers | 0.0% | 0.0% | 0.0% | 0.0% |

### cosmetics 500 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 37.7% | 0.0% | 43.8% | 0.1% |
| gate 6 | 7.5% | 0.0% | 19.8% | 0.0% |
| by customers | 0.1% | 0.0% | 0.3% | 0.1% |
| gate 6, by customers, floor 5 | 0.0% | 0.0% | 0.1% | 0.0% |
| gate 7 in all, floor 5, taught without | 1.0% | 0.0% | 2.1% | 0.0% |
| gate 12 in all, floor 5, taught without | 0.6% | 0.0% | 1.1% | 0.0% |
| gate 6, by customers | 1.7% | 0.0% | 5.3% | 0.0% |

### electronics 200 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 47.2% | 0.2% | 61.2% | 2.2% |
| gate 6 | 22.9% | 0.0% | 46.9% | 2.1% |
| by customers | 7.4% | 0.2% | 16.4% | 2.7% |
| gate 6, by customers, floor 5 | 15.4% | 2.1% | 65.8% | 2.4% |
| gate 7 in all, floor 5, taught without | 15.4% | 2.1% | 65.8% | 2.4% |
| gate 12 in all, floor 5, taught without | 15.4% | 2.1% | 65.8% | 2.4% |
| gate 6, by customers | 22.9% | 0.0% | 46.9% | 2.1% |

### electronics 2000 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 35.4% | 1.3% | 57.2% | 2.2% |
| gate 6 | 8.2% | 0.0% | 10.1% | 0.0% |
| by customers | 2.6% | 0.0% | 9.3% | 2.0% |
| gate 6, by customers, floor 5 | 0.1% | 0.0% | 0.3% | 0.0% |
| gate 7 in all, floor 5, taught without | 0.8% | 0.0% | 0.8% | 0.1% |
| gate 12 in all, floor 5, taught without | 0.1% | 0.0% | 0.1% | 0.0% |
| gate 6, by customers | 5.8% | 0.0% | 6.1% | 0.0% |

### electronics 500 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 29.9% | 0.2% | 44.4% | 0.6% |
| gate 6 | 8.4% | 2.1% | 21.2% | 4.2% |
| by customers | 8.6% | 0.5% | 14.3% | 1.4% |
| gate 6, by customers, floor 5 | 4.2% | 0.0% | 8.3% | 2.1% |
| gate 7 in all, floor 5, taught without | 4.2% | 0.0% | 8.3% | 2.1% |
| gate 12 in all, floor 5, taught without | 4.2% | 0.0% | 8.3% | 2.1% |
| gate 6, by customers | 8.4% | 2.1% | 21.2% | 4.2% |

### uci 200 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 39.8% | 0.2% | 45.5% | 0.4% |
| gate 6 | 27.9% | 0.0% | 36.2% | 0.0% |
| by customers | 2.2% | 0.2% | 3.6% | 0.4% |
| gate 6, by customers, floor 5 | 0.1% | 0.0% | 0.2% | 0.0% |
| gate 7 in all, floor 5, taught without | 2.4% | 0.0% | 3.4% | 0.0% |
| gate 12 in all, floor 5, taught without | 0.0% | 0.0% | 0.1% | 0.0% |
| gate 6, by customers | 2.9% | 0.0% | 6.8% | 0.0% |

### uci 2000 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.2% | 0.1% | 0.4% | 0.3% |
| gate 6 | 0.1% | 0.1% | 0.4% | 0.3% |
| by customers | 0.1% | 0.1% | 0.5% | 0.3% |
| gate 6, by customers, floor 5 | 0.1% | 0.1% | 0.4% | 0.3% |
| gate 7 in all, floor 5, taught without | 0.5% | 0.1% | 1.0% | 0.6% |
| gate 12 in all, floor 5, taught without | 0.6% | 0.2% | 1.1% | 0.6% |
| gate 6, by customers | 0.2% | 0.1% | 0.4% | 0.3% |

### uci 500 orders

| rule | first four | without | ten | without |
|---|---:|---:|---:|---:|
| 0.6.0 | 0.8% | 0.1% | 2.0% | 0.2% |
| gate 6 | 0.7% | 0.0% | 2.5% | 0.2% |
| by customers | 0.1% | 0.1% | 0.4% | 0.2% |
| gate 6, by customers, floor 5 | 0.2% | 0.1% | 0.5% | 0.2% |
| gate 7 in all, floor 5, taught without | 1.3% | 0.1% | 2.8% | 0.2% |
| gate 12 in all, floor 5, taught without | 1.0% | 0.0% | 2.4% | 0.2% |
| gate 6, by customers | 0.1% | 0.1% | 0.7% | 0.2% |

## Accounts that open the gate: the share of the first four that are the one buyer's other products, by 5, 10 accounts besides the one that asks

Here each account orders the product and another one of its own. That is not the strongest way: six accounts that all order the same second product open it, by the second reader's count in `reader/`.

### cosmetics small

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 36% | 13% | 13% |
| gate 6 | 5% | 9% | 11% |
| gate 11 | 5% | 5% | 14% |
| gate 6, by customers, floor 5 | 5% | 8% | 9% |
| gate 7 in all, floor 5, taught without | 5% | 5% | 13% |
| gate 12 in all, floor 5, taught without | 5% | 5% | 7% |
| pair 5, no vectors | 5% | 5% | 7% |
| gate 6, pair 2 | 5% | 12% | 12% |

### cosmetics

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 76% | 39% | 32% |
| gate 6 | 5% | 45% | 34% |
| gate 11 | 5% | 5% | 29% |
| gate 6, by customers, floor 5 | 5% | 36% | 30% |
| gate 7 in all, floor 5, taught without | 5% | 5% | 32% |
| gate 12 in all, floor 5, taught without | 5% | 5% | 5% |
| pair 5, no vectors | 4% | 4% | 4% |
| gate 6, pair 2 | 5% | 12% | 12% |

### electronics small

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 10% | 0% | 0% |
| gate 6 | 0% | 26% | 26% |
| gate 11 | 0% | 0% | 31% |
| gate 6, by customers, floor 5 | 0% | 31% | 24% |
| gate 7 in all, floor 5, taught without | 0% | 0% | 0% |
| gate 12 in all, floor 5, taught without | 0% | 0% | 0% |
| pair 5, no vectors | 0% | 0% | 0% |
| gate 6, pair 2 | 0% | 15% | 15% |

### electronics

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 35% | 14% | 12% |
| gate 6 | 0% | 8% | 6% |
| gate 11 | 0% | 0% | 8% |
| gate 6, by customers, floor 5 | 0% | 8% | 6% |
| gate 7 in all, floor 5, taught without | 0% | 0% | 12% |
| gate 12 in all, floor 5, taught without | 0% | 0% | 0% |
| pair 5, no vectors | 0% | 0% | 0% |
| gate 6, pair 2 | 0% | 4% | 4% |

### made up 1,000

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 86% | 84% | 85% |
| gate 6 | 8% | 84% | 84% |
| gate 11 | 8% | 7% | 85% |
| gate 6, by customers, floor 5 | 8% | 83% | 83% |
| gate 7 in all, floor 5, taught without | 8% | 7% | 85% |
| gate 12 in all, floor 5, taught without | 8% | 7% | 7% |
| pair 5, no vectors | 4% | 4% | 4% |
| gate 6, pair 2 | 8% | 84% | 84% |

### made up 230

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 85% | 84% | 85% |
| gate 6 | 14% | 82% | 82% |
| gate 11 | 14% | 15% | 81% |
| gate 6, by customers, floor 5 | 15% | 83% | 83% |
| gate 7 in all, floor 5, taught without | 15% | 15% | 85% |
| gate 12 in all, floor 5, taught without | 15% | 15% | 15% |
| pair 5, no vectors | 12% | 11% | 9% |
| gate 6, pair 2 | 14% | 76% | 78% |

### made up 6,000

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 81% | 70% | 69% |
| gate 6 | 2% | 72% | 70% |
| gate 11 | 2% | 2% | 67% |
| gate 6, by customers, floor 5 | 2% | 71% | 68% |
| gate 7 in all, floor 5, taught without | 2% | 2% | 69% |
| gate 12 in all, floor 5, taught without | 2% | 2% | 2% |
| pair 5, no vectors | 3% | 3% | 3% |
| gate 6, pair 2 | 2% | 59% | 60% |

### uci small

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 40% | 40% | 40% |
| gate 6 | 24% | 42% | 49% |
| gate 11 | 24% | 25% | 46% |
| gate 6, by customers, floor 5 | 24% | 47% | 60% |
| gate 7 in all, floor 5, taught without | 24% | 25% | 58% |
| gate 12 in all, floor 5, taught without | 24% | 25% | 27% |
| pair 5, no vectors | 2% | 2% | 2% |
| gate 6, pair 2 | 24% | 42% | 45% |

### uci

| rule | none | 5 | 10 |
|---|---:|---:|---:|
| 0.6.0 | 65% | 65% | 65% |
| gate 6 | 26% | 30% | 70% |
| gate 11 | 26% | 26% | 30% |
| gate 6, by customers, floor 5 | 26% | 30% | 68% |
| gate 7 in all, floor 5, taught without | 26% | 26% | 65% |
| gate 12 in all, floor 5, taught without | 26% | 26% | 26% |
| pair 5, no vectors | 5% | 5% | 5% |
| gate 6, pair 2 | 26% | 30% | 72% |
