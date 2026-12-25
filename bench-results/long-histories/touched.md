# What the length of a history changes

`long_histories.py touched` at d056dba, on the half that chooses (D229) and in no rule. A request for each customer who buys in the 28 days from a period's start and had bought before. Right items among ten, a mean over 3 seeds of ALS, and the change over today's 500 lines with its 95% interval over 10,000 draws of the customers.

## Why a longer history finds little

The requests with more than 500 lines. Items bought again: among the lines read, and dropped from them. A perfect order would put the ones that are read into the ten places; shown is what `own` "auto" does.

| | requests | lines read | bought again, read | bought again, dropped | the most that ten places hold | shown, bought before |
|---|---:|---|---:|---:|---:|---:|
| `uci` | 155 | 500 | 42.42 | 9.94 | 9.63 | 4.71 |
| `uci` | 155 | 1,000 | 48.35 | 4.01 | 9.74 | 4.75 |
| `uci` | 155 | 2,000 | 50.95 | 1.41 | 9.76 | 4.83 |
| `uci` | 155 | 5,000 | 51.29 | 1.07 | 9.76 | 4.85 |
| `uci` | 155 | none | 51.29 | 1.07 | 9.76 | 4.85 |
| `X5-2` | 31 | 500 | 53.71 | 4.74 | 10.00 | 8.49 |
| `X5-2` | 31 | 1,000 | 58.39 | 0.06 | 10.00 | 8.56 |
| `X5-2` | 31 | 2,000 | 58.45 | 0.00 | 10.00 | 8.56 |
| `X5-2` | 31 | 5,000 | 58.45 | 0.00 | 10.00 | 8.56 |
| `X5-2` | 31 | none | 58.45 | 0.00 | 10.00 | 8.56 |

## Items that a list without `own` leaves out

An item that was bought in the 365 days before, but not in the lines read, is a candidate again. Of the ten items for each request with more than 500 lines:

| | lines read | bought in the year and shown again | of these right | all right ones |
|---|---|---:|---:|---:|
| `uci` | 500 | 1.0731 | 0.2194 | 1.3398 |
| `uci` | 1,000 | 0.2495 | 0.0409 | 1.2280 |
| `uci` | 2,000 | 0.0495 | 0.0065 | 1.2258 |
| `uci` | 5,000 | 0.0000 | 0.0000 | 1.2215 |
| `uci` | none | 0.0000 | 0.0000 | 1.2237 |
| `X5-2` | 500 | 0.8495 | 0.1720 | 1.4731 |
| `X5-2` | 1,000 | 0.0000 | 0.0000 | 1.3763 |
| `X5-2` | 2,000 | 0.0000 | 0.0000 | 1.3763 |
| `X5-2` | 5,000 | 0.0000 | 0.0000 | 1.3763 |
| `X5-2` | none | 0.0000 | 0.0000 | 1.3763 |

## A bundle made for one limit in a gateway with another

The change over today's bundle in today's gateway. The third column is `own` "auto" for the requests with more than 500 lines alone.

| | the bundle's limit | the gateway's | `own` "auto" | over 500 lines | without `own` |
|---|---|---|---|---|---|
| `uci` | 500 | 1,000 | +0.1% (-0.1% to +0.3%) | +0.9% (-1.6% to +3.6%) | -0.4% (-0.9% to -0.1%) |
| `uci` | 1,000 | 500 | -0.2% (-0.4% to +0.0%) | -0.1% (-0.9% to +0.8%) | -1.3% (-2.2% to -0.4%) |
| `uci` | 500 | 2,000 | +0.2% (-0.1% to +0.5%) | +2.5% (-1.3% to +6.2%) | -0.5% (-1.2% to -0.1%) |
| `uci` | 2,000 | 500 | -0.2% (-0.4% to +0.1%) | -0.7% (-1.7% to +0.4%) | -0.5% (-1.4% to +0.3%) |
| `uci` | 500 | 5,000 | +0.2% (-0.1% to +0.6%) | +2.9% (-1.0% to +6.9%) | -0.6% (-1.2% to -0.1%) |
| `uci` | 5,000 | 500 | -0.1% (-0.4% to +0.1%) | -0.8% (-1.8% to +0.3%) | -1.3% (-2.2% to -0.5%) |
| `uci` | 500 | none | +0.2% (-0.1% to +0.6%) | +2.9% (-1.0% to +6.9%) | -0.6% (-1.2% to -0.1%) |
| `uci` | none | 500 | -0.1% (-0.4% to +0.2%) | -0.8% (-1.8% to +0.3%) | -1.5% (-2.4% to -0.6%) |
| `X5-2` | 500 | 1,000 | +0.0% (-0.0% to +0.0%) | +0.8% (-1.8% to +3.2%) | -0.0% (-0.0% to -0.0%) |
| `X5-2` | 1,000 | 500 | +0.0% (-0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.3% (+0.1% to +0.5%) |
| `X5-2` | 500 | 2,000 | +0.0% (-0.0% to +0.0%) | +0.8% (-1.8% to +3.2%) | -0.0% (-0.0% to -0.0%) |
| `X5-2` | 2,000 | 500 | +0.0% (-0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.3% (+0.1% to +0.5%) |
| `X5-2` | 500 | 5,000 | +0.0% (-0.0% to +0.0%) | +0.8% (-1.8% to +3.2%) | -0.0% (-0.0% to -0.0%) |
| `X5-2` | 5,000 | 500 | +0.0% (-0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.3% (+0.1% to +0.5%) |
| `X5-2` | 500 | none | +0.0% (-0.0% to +0.0%) | +0.8% (-1.8% to +3.2%) | -0.0% (-0.0% to -0.0%) |
| `X5-2` | none | 500 | +0.0% (-0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) | +0.3% (+0.1% to +0.5%) |

## 500 lines a year at a supermarket, an estimate

X5's file holds no whole year, so 500 lines cut next to nobody there. At the rate of its days 500 a year are 84 lines before the first period and 122 before the second. Read with these, `X5-2` against today's 500, which stand for the whole year:

- all 34,698 requests, `own` "auto": -1.1% (-1.2% to -0.9%)
- the 7,498 requests with more lines than that: -3.4% (-3.8% to -3.1%)
- without `own`: +7.4% (+6.9% to +7.9%)

## What teaches

Means over the bundles of the half's periods and the seeds. A lesson is a customer of the newest orders with a history; the ranker learns from those who bought a candidate; `own.npy` from the own items of all lessons.

| | lines read | lessons | with more than 500 lines | that teach the ranker | own items | of these bought | weight of the times bought | of the length of the history |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `uci` | 500 | 1,029.9 | 44.8 | 920.2 | 87,945.1 | 12,315.2 | 0.442 | 0.015 |
| `uci` | 1,000 | 1,029.9 | 44.8 | 919.9 | 91,889.0 | 12,703.2 | 0.426 | 0.011 |
| `uci` | 2,000 | 1,029.9 | 44.8 | 919.5 | 94,069.6 | 12,909.6 | 0.417 | 0.008 |
| `uci` | 5,000 | 1,029.9 | 44.8 | 919.5 | 95,365.2 | 13,016.4 | 0.417 | 0.002 |
| `uci` | none | 1,029.9 | 44.8 | 919.5 | 95,385.6 | 13,017.9 | 0.417 | 0.002 |
| `uci` | 500, bought over all | 1,029.9 | 44.8 | 920.2 | 95,385.6 | 13,017.9 | 0.435 | -0.011 |
| `X5-2` | 500 | 6,637.8 | 5.8 | 5,000.0 | 356,267.5 | 24,248.7 | 0.494 | -0.018 |
| `X5-2` | 1,000 | 6,637.8 | 5.8 | 5,000.0 | 356,522.0 | 24,257.7 | 0.494 | -0.018 |
| `X5-2` | 2,000 | 6,637.8 | 5.8 | 5,000.0 | 356,522.0 | 24,257.7 | 0.494 | -0.018 |
| `X5-2` | 5,000 | 6,637.8 | 5.8 | 5,000.0 | 356,522.0 | 24,257.7 | 0.494 | -0.018 |
| `X5-2` | none | 6,637.8 | 5.8 | 5,000.0 | 356,522.0 | 24,257.7 | 0.494 | -0.018 |
| `X5-2` | 500, bought over all | 6,637.8 | 5.8 | 5,000.0 | 356,522.0 | 24,257.7 | 0.494 | -0.018 |
