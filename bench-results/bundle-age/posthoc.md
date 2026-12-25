# What was asked of D146's run after its result

`bundle_age_posthoc.py` at 63b6470 against a0093b9, on the answers of `confirm.md`. Post hoc: these questions came from the result and from its review, and confirm nothing. 95% intervals over 10,000 draws of the customers, seed 42.

## By category and by when the item was first sold, a bundle kept from the first day on, a mean over three seeds

| | requests | customers | before | after | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| Baby_Products, items in the oldest file | 38,047 | 13,971 | 0.0306 | 0.0328 | +7.1% | +4.2% to +10.0% |
| Baby_Products, items since the oldest file | 9,056 | 5,219 | 0.0119 | 0.0142 | +19.4% | +7.4% to +31.9% |
| Industrial_and_Scientific, items in the oldest file | 21,828 | 10,053 | 0.0418 | 0.0461 | +10.4% | +7.4% to +13.4% |
| Industrial_and_Scientific, items since the oldest file | 6,012 | 3,907 | 0.0614 | 0.0491 | -20.0% | -24.8% to -15.2% |

## By category and by when the item was first sold, a bundle built anew every 28 days, a mean over three seeds

| | requests | customers | before | after | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| Baby_Products, items in the oldest file | 42,351 | 14,633 | 0.0251 | 0.0276 | +10.1% | +5.8% to +14.2% |
| Baby_Products, items since the oldest file | 27,669 | 6,277 | 0.0199 | 0.0361 | +81.4% | +72.1% to +91.1% |
| Industrial_and_Scientific, items in the oldest file | 26,009 | 11,088 | 0.0280 | 0.0353 | +26.1% | +20.8% to +31.5% |
| Industrial_and_Scientific, items since the oldest file | 21,391 | 5,780 | 0.0552 | 0.0680 | +23.2% | +18.8% to +27.7% |

## The halves, for the items first sold since the oldest file, with a kept bundle

The replay of `bundle_age.py`, right items per 100 requests, a mean over three seeds. Requests of customers whose items the bundle does not hold are left out: every system gives them the same best sellers.

| | requests | before D140 | length 1 alone | no rerank alone | both, D140 | D140, vectors of 100% | gateways, before | after |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baby_Products | 8,579 | 0.76 | 0.80 | 0.39 | 0.40 | 1.00 | 0.76 | 1.00 |
| Industrial_and_Scientific | 5,499 | 5.33 | 5.46 | 3.85 | 4.10 | 3.99 | 5.33 | 3.99 |

## The items that the requests want, with the kept bundle of seed 1

Medians over the requests.

| | length of the vector | buyers up to the build | after it |
|---|---:|---:|---:|
| Baby_Products, items in the oldest file | 0.057 | 53 | 15 |
| Baby_Products, items since the oldest file | 0.013 | 5 | 11 |
| Industrial_and_Scientific, items in the oldest file | 0.045 | 13 | 6 |
| Industrial_and_Scientific, items since the oldest file | 0.023 | 4 | 11 |

## What its vector is worth to a wanted item first sold since the oldest file

In the ranker's score, with a kept bundle, by D145's vectors against none, a mean over the requests that have the item among their candidates both ways. It rises in the list where its score rises by more than the tenth.

| | seed | its score | the tenth score | weight of vector_score | of item_norm | of last_item_cosine |
|---|---:|---:|---:|---:|---:|---:|
| Baby_Products | 1 | +0.26 | +0.13 | +0.37 | +0.49 | +0.30 |
| Baby_Products | 2 | +0.20 | +0.13 | +0.39 | +0.44 | +0.22 |
| Baby_Products | 3 | +0.30 | +0.20 | +0.46 | +0.46 | +0.34 |
| Industrial_and_Scientific | 1 | +0.07 | +0.07 | +1.00 | +0.47 | +0.04 |
| Industrial_and_Scientific | 2 | -0.03 | +0.05 | +1.15 | +0.54 | -0.19 |
| Industrial_and_Scientific | 3 | -0.02 | +0.06 | +1.20 | +0.48 | -0.15 |

## A new bundle in the gateway of a0093b9, seed 1

Before is that gateway with its own builder's bundles, after the same gateway with this tree's.

| | requests | customers | before | after | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| kept, new bundle in the old gateway | 146,012 | 30,384 | 0.0177 | 0.0170 | -4.0% | -6.3% to -1.8% |
| kept, both new | 146,012 | 30,384 | 0.0177 | 0.0183 | +3.4% | +1.1% to +5.7% |
| built anew, new bundle in the old gateway | 146,012 | 30,384 | 0.0242 | 0.0243 | +0.6% | -2.0% to +3.2% |
| built anew, both new | 146,012 | 30,384 | 0.0242 | 0.0310 | +28.2% | +25.2% to +31.2% |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
