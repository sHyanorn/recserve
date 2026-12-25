# How many lines of a history a request reads: the choice

`long_histories.py choose` at d056dba, on the half that chooses (docs/DECISIONS.md, D229): `uci`'s even periods, customers with an even SHA-256, and X5's remainder 2. A request for each customer who buys in the 28 days from a period's start and had bought before. Right items among ten, a mean over 3 seeds of ALS, and the change over today's 500 lines with its 95% interval over 10,000 draws of the customers.

By the registered way this one is judged: **500**.

## With `own` "auto"

| lines read | `uci`, 3,106 requests | `X5-2`, 34,698 requests |
|---|---|---|
| 500 | 3.0337 (2.9779 bought before + 0.0558 new, 9.18 own shown) | 3.0841 (2.9420 bought before + 0.1421 new, 8.77 own shown) |
| 1,000 | 3.0311 (2.9713 bought before + 0.0598 new, 9.16 own shown), -0.1% (-0.4% to +0.2%) | 3.0842 (2.9416 bought before + 0.1426 new, 8.78 own shown), +0.0% (-0.0% to +0.0%) |
| 2,000 | 3.0358 (2.9785 bought before + 0.0573 new, 9.17 own shown), +0.1% (-0.3% to +0.5%) | 3.0842 (2.9416 bought before + 0.1426 new, 8.78 own shown), +0.0% (-0.0% to +0.0%) |
| 5,000 | 3.0387 (2.9868 bought before + 0.0519 new, 9.21 own shown), +0.2% (-0.2% to +0.6%) | 3.0842 (2.9416 bought before + 0.1426 new, 8.78 own shown), +0.0% (-0.0% to +0.0%) |
| none | 3.0394 (2.9870 bought before + 0.0524 new, 9.21 own shown), +0.2% (-0.2% to +0.6%) | 3.0842 (2.9416 bought before + 0.1426 new, 8.78 own shown), +0.0% (-0.0% to +0.0%) |
| 500, bought over all | 3.0457 (2.9955 bought before + 0.0502 new, 9.24 own shown), +0.4% (+0.0% to +0.8%) | 3.0842 (2.9423 bought before + 0.1419 new, 8.78 own shown), +0.0% (-0.0% to +0.0%) |

## Without `own`

| lines read | `uci`, 3,106 requests | `X5-2`, 34,698 requests |
|---|---|---|
| 500 | 0.8887 | 0.8112 |
| 1,000 | 0.8731, -1.8% (-2.7% to -0.8%) | 0.8135, +0.3% (+0.1% to +0.5%) |
| 2,000 | 0.8800, -1.0% (-2.1% to +0.0%) | 0.8135, +0.3% (+0.1% to +0.5%) |
| 5,000 | 0.8721, -1.9% (-3.0% to -0.8%) | 0.8135, +0.3% (+0.1% to +0.5%) |
| none | 0.8710, -2.0% (-3.1% to -1.0%) | 0.8135, +0.3% (+0.1% to +0.5%) |
| 500, bought over all | 0.8887, +0.0% (+0.0% to +0.0%) | 0.8112, +0.0% (+0.0% to +0.0%) |

## With `own` 5, in no rule

| lines read | `uci`, 3,106 requests | `X5-2`, 34,698 requests |
|---|---|---|
| 500 | 2.0054 | 2.4235 |
| 1,000 | 2.0049, -0.0% (-0.5% to +0.4%) | 2.4255, +0.1% (+0.0% to +0.1%) |
| 2,000 | 2.0062, +0.0% (-0.6% to +0.7%) | 2.4255, +0.1% (+0.0% to +0.1%) |
| 5,000 | 2.0076, +0.1% (-0.5% to +0.7%) | 2.4255, +0.1% (+0.0% to +0.1%) |
| none | 2.0101, +0.2% (-0.4% to +0.9%) | 2.4255, +0.1% (+0.0% to +0.1%) |
| 500, bought over all | 2.0089, +0.2% (-0.3% to +0.7%) | 2.4233, -0.0% (-0.0% to -0.0%) |

## `uci` by the lines of the year before, `own` "auto", in no rule

| lines read | up to 500 lines, 2,951 requests of 1,355 customers | over 500 lines, 155 requests of 47 customers | over 1,000 lines, 47 requests of 9 customers |
|---|---|---|---|
| 500 | 2.9458 | 4.7075 | 4.9078 |
| 1,000 | 2.9410, -0.2% (-0.4% to +0.0%) | 4.7462, +0.8% (-1.5% to +3.4%) | 4.9149, +0.1% (-5.6% to +7.3%) |
| 2,000 | 2.9416, -0.1% (-0.4% to +0.1%) | 4.8301, +2.6% (-1.2% to +6.3%) | 5.1702, +5.3% (-6.0% to +15.3%) |
| 5,000 | 2.9437, -0.1% (-0.3% to +0.2%) | 4.8473, +3.0% (-1.0% to +6.8%) | 5.1986, +5.9% (-5.6% to +15.9%) |
| none | 2.9444, -0.0% (-0.3% to +0.2%) | 4.8473, +3.0% (-1.0% to +6.8%) | 5.1986, +5.9% (-5.6% to +15.9%) |
| 500, bought over all | 2.9506, +0.2% (-0.1% to +0.4%) | 4.8559, +3.2% (-0.6% to +6.8%) | 5.2411, +6.8% (-3.6% to +16.0%) |

## `X5-2` by the lines of the year before, `own` "auto", in no rule

| lines read | up to 500 lines, 34,667 requests of 18,743 customers | over 500 lines, 31 requests of 29 customers | over 1,000 lines, 2 requests of 2 customers |
|---|---|---|---|
| 500 | 3.0792 | 8.4946 | 9.3333 |
| 1,000 | 3.0793, +0.0% (-0.0% to +0.0%) | 8.5591, +0.8% (-1.8% to +3.2%) | 9.6667, +3.6% (+3.6% to +3.6%) |
| 2,000 | 3.0793, +0.0% (-0.0% to +0.0%) | 8.5591, +0.8% (-1.8% to +3.2%) | 9.6667, +3.6% (+3.6% to +3.6%) |
| 5,000 | 3.0793, +0.0% (-0.0% to +0.0%) | 8.5591, +0.8% (-1.8% to +3.2%) | 9.6667, +3.6% (+3.6% to +3.6%) |
| none | 3.0793, +0.0% (-0.0% to +0.0%) | 8.5591, +0.8% (-1.8% to +3.2%) | 9.6667, +3.6% (+3.6% to +3.6%) |
| 500, bought over all | 3.0793, +0.0% (-0.0% to +0.0%) | 8.5591, +0.8% (-1.8% to +3.2%) | 9.6667, +3.6% (+3.6% to +3.6%) |
| 500 a year at the rate of the file's days | 3.0466, -1.1% (-1.2% to -0.9%) | 7.7742, -8.5% (-14.3% to -3.0%) | 7.5000, -19.6% (-42.9% to +3.6%) |

