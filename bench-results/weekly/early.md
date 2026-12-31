# How often a rule says that an export ends too early

Counted on 2026-12-31 for D391 by [early.py](early.py), whose head says how to run it. An export is made at 04:17 of each day from the 15th on, for seven shops whose rounds fall on the seven weekdays. The real shops are UCI Online Retail II, a wholesaler, and the electronics and the cosmetics shop of [shops.py](../../tools/bundle/shops.py), whole and with customers drawn until so many orders a week are left. The reviews are the last three years of Video_Games in Amazon Reviews 2023, taken as orders. The made-up shops have so many orders a day for two years, and those that grow come to 9. All of the real orders have been read before, for other questions.

The first four rules and the line were committed before the first count (c653c11), and the fifth after it and before its own (cbb0c4d), since a second reader had found what it mends. The reviews were added after the first count, since only UCI had exports that go back a year. A break is the days between an export's newest order and the time of its file.

1. The shop usually has 10 orders or more in the break
2. It is longer than any the shop had before, in the export
3. It is of 3 days or more
4. The export goes back a year or more
5. As the fourth, but the break is longer than any that ended in the last 400 days

## Nothing is missing

Each warning is a false one. Of the whole of UCI the third rule has 9, the days of its first Christmas, and with a year of orders it knows that one.

| shop | orders | exports | usual orders alone | and the longest break | and 3 days or more | and a year of orders | the longest break of the last 400 days |
|---|---:|---:|---:|---:|---:|---:|---:|
| uci | whole | 725 | 5.38% | 1.38% | 1.24% | 0.00% | 0.00% |
| uci | 100 | 7,250 | 5.24% | 1.39% | 1.26% | 0.00% | 0.00% |
| uci | all sizes | 7,975 | 5.25% | 1.39% | 1.25% | 0.00% | 0.00% |
| electronics | whole | 308 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| electronics | 1000 | 924 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| electronics | 100 | 3,078 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| electronics | all sizes | 4,310 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| cosmetics | whole | 138 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| cosmetics | 1000 | 414 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| cosmetics | 100 | 1,380 | 0.07% | 0.07% | 0.00% | 0.00% | 0.00% |
| cosmetics | all sizes | 1,932 | 0.05% | 0.05% | 0.00% | 0.00% | 0.00% |
| reviews | whole | 1,082 | 0.28% | 0.09% | 0.00% | 0.00% | 0.00% |
| reviews | 1000 | 3,246 | 0.28% | 0.09% | 0.00% | 0.00% | 0.00% |
| reviews | 100 | 10,729 | 0.62% | 0.47% | 0.37% | 0.37% | 0.37% |
| reviews | all sizes | 15,057 | 0.52% | 0.36% | 0.27% | 0.27% | 0.27% |
| open each day | 5 | 3,570 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| open each day | 20 | 3,570 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| open each day | 100 | 3,570 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| open each day | all sizes | 10,710 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed at weekends | 5 | 3,559 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed at weekends | 20 | 3,560 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed at weekends | 100 | 3,560 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed at weekends | all sizes | 10,679 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed on Sundays and holidays | 5 | 3,565 | 0.03% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed on Sundays and holidays | 20 | 3,565 | 0.70% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed on Sundays and holidays | 100 | 3,565 | 0.28% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed on Sundays and holidays | all sizes | 10,695 | 0.34% | 0.00% | 0.00% | 0.00% | 0.00% |
| closed for weeks | 5 | 3,570 | 4.71% | 1.62% | 1.62% | 0.00% | 0.00% |
| closed for weeks | 20 | 3,570 | 5.32% | 1.82% | 1.54% | 0.00% | 0.00% |
| closed for weeks | 100 | 3,570 | 5.32% | 1.82% | 1.54% | 0.00% | 0.00% |
| closed for weeks | all sizes | 10,710 | 5.12% | 1.76% | 1.57% | 0.00% | 0.00% |
| grows from 1 order a day to 9 | 9 | 35,679 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| grows from 0.5 to 9 | 9 | 35,628 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |

The electronics and the cosmetics shop have 46 and 22 weeks of orders, so the fourth and the fifth rule never judge them, and their 0% says nothing of these. UCI has 374 days on which an export goes back a year, and the reviews 731 of 1,082. The false warnings of the reviews are all of small draws from May to July 2023, the last months of the set, in which the reviews become few.

## The last four days are missing

| shop | orders | exports | usual orders alone | and the longest break | and 3 days or more | and a year of orders | the longest break of the last 400 days |
|---|---:|---:|---:|---:|---:|---:|---:|
| uci | whole | 725 | 100.00% | 4.00% | 4.00% | 0.55% | 0.55% |
| uci | 100 | 7,250 | 100.00% | 3.99% | 3.99% | 0.54% | 0.54% |
| uci | all sizes | 7,975 | 100.00% | 3.99% | 3.99% | 0.54% | 0.54% |
| electronics | whole | 308 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| electronics | 1000 | 924 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| electronics | 100 | 3,078 | 98.99% | 98.99% | 98.99% | 0.00% | 0.00% |
| electronics | all sizes | 4,310 | 99.28% | 99.28% | 99.28% | 0.00% | 0.00% |
| cosmetics | whole | 138 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| cosmetics | 1000 | 414 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| cosmetics | 100 | 1,380 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| cosmetics | all sizes | 1,932 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| reviews | whole | 1,082 | 100.00% | 100.00% | 100.00% | 67.56% | 67.56% |
| reviews | 1000 | 3,246 | 100.00% | 100.00% | 100.00% | 67.56% | 67.56% |
| reviews | 100 | 10,729 | 94.43% | 94.08% | 94.08% | 61.37% | 61.37% |
| reviews | all sizes | 15,057 | 96.03% | 95.78% | 95.78% | 63.15% | 63.15% |
| open each day | 5 | 3,570 | 100.00% | 100.00% | 100.00% | 50.84% | 50.84% |
| open each day | 20 | 3,570 | 100.00% | 100.00% | 100.00% | 50.84% | 50.84% |
| open each day | 100 | 3,570 | 100.00% | 100.00% | 100.00% | 50.84% | 50.84% |
| open each day | all sizes | 10,710 | 100.00% | 100.00% | 100.00% | 50.84% | 50.84% |
| closed at weekends | 5 | 3,559 | 77.38% | 77.38% | 77.38% | 38.58% | 38.58% |
| closed at weekends | 20 | 3,560 | 100.00% | 100.00% | 100.00% | 50.70% | 50.70% |
| closed at weekends | 100 | 3,560 | 100.00% | 100.00% | 100.00% | 50.70% | 50.70% |
| closed at weekends | all sizes | 10,679 | 92.46% | 92.46% | 92.46% | 46.66% | 46.66% |
| closed on Sundays and holidays | 5 | 3,565 | 99.86% | 99.86% | 99.86% | 50.66% | 50.66% |
| closed on Sundays and holidays | 20 | 3,565 | 100.00% | 100.00% | 100.00% | 50.77% | 50.77% |
| closed on Sundays and holidays | 100 | 3,565 | 100.00% | 100.00% | 100.00% | 50.77% | 50.77% |
| closed on Sundays and holidays | all sizes | 10,695 | 99.95% | 99.95% | 99.95% | 50.73% | 50.73% |
| closed for weeks | 5 | 3,570 | 100.00% | 30.67% | 30.67% | 0.56% | 0.56% |
| closed for weeks | 20 | 3,570 | 100.00% | 30.67% | 30.67% | 0.56% | 0.56% |
| closed for weeks | 100 | 3,570 | 100.00% | 30.67% | 30.67% | 0.56% | 0.56% |
| closed for weeks | all sizes | 10,710 | 100.00% | 30.67% | 30.67% | 0.56% | 0.56% |
| grows from 1 order a day to 9 | 9 | 35,679 | 76.66% | 67.54% | 67.54% | 44.72% | 49.89% |
| grows from 0.5 to 9 | 9 | 35,628 | 72.89% | 23.27% | 23.27% | 16.25% | 43.52% |

In half of the days of a made-up shop no year has passed, so the fourth and the fifth rule can find half at most. The fifth finds nearly every one of the others at the shops that are open each day, have holidays or grow from 1 order a day, and 9 in 10 at those closed at weekends or that grow from 0.5. The longest break of the whole file hides most of the last from the fourth. At UCI and at a shop that closes for two weeks both find 1 in 100: four days are fewer than their longest break.

## The last two days, and the last seven

| days missing | shop | exports | usual orders alone | and the longest break | and 3 days or more | and a year of orders | the longest break of the last 400 days |
|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | uci | 7,975 | 95.92% | 3.44% | 2.07% | 0.26% | 0.26% |
| 2 | electronics | 4,310 | 76.47% | 55.75% | 0.97% | 0.00% | 0.00% |
| 2 | cosmetics | 1,932 | 100.00% | 100.00% | 0.05% | 0.00% | 0.00% |
| 2 | reviews | 15,057 | 94.61% | 93.94% | 1.18% | 1.18% | 1.18% |
| 2 | open each day | 10,710 | 83.04% | 83.04% | 0.23% | 0.13% | 0.13% |
| 2 | closed at weekends | 10,679 | 66.49% | 21.65% | 21.65% | 10.85% | 10.85% |
| 2 | closed on Sundays and holidays | 10,695 | 77.53% | 26.82% | 13.75% | 7.04% | 7.04% |
| 2 | closed for weeks | 10,710 | 83.04% | 25.78% | 2.34% | 0.28% | 0.28% |
| 2 | grows from 1 order a day to 9 | 35,679 | 46.11% | 0.10% | 0.10% | 0.02% | 0.05% |
| 2 | grows from 0.5 to 9 | 35,628 | 43.02% | 0.02% | 0.02% | 0.00% | 0.04% |
| 7 | uci | 7,975 | 100.00% | 4.82% | 4.82% | 0.95% | 0.95% |
| 7 | electronics | 4,310 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| 7 | cosmetics | 1,932 | 100.00% | 100.00% | 100.00% | 0.00% | 0.00% |
| 7 | reviews | 15,057 | 96.93% | 96.90% | 96.90% | 64.26% | 64.26% |
| 7 | open each day | 10,710 | 99.99% | 99.99% | 99.99% | 50.84% | 50.84% |
| 7 | closed at weekends | 10,679 | 99.87% | 99.87% | 99.87% | 50.70% | 50.70% |
| 7 | closed on Sundays and holidays | 10,695 | 99.84% | 99.84% | 99.84% | 50.77% | 50.77% |
| 7 | closed for weeks | 10,710 | 100.00% | 31.51% | 31.51% | 0.98% | 0.98% |
| 7 | grows from 1 order a day to 9 | 35,679 | 91.75% | 91.75% | 91.75% | 50.81% | 50.81% |
| 7 | grows from 0.5 to 9 | 35,628 | 85.25% | 71.80% | 71.80% | 42.63% | 49.48% |
