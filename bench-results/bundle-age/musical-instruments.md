# The change of D146 on Musical_Instruments

A rehearsal of the program on data that had a part in the choice of the change, so it confirms nothing.

`bundle_age.py confirm` at 61ef521 against a0093b9. A request for each event from the first of the test file on whose customer had one in the 365 days before, k = 10, at its time; then the gateway gets the event. Right if its item is among the ten. A mean over ALS's seeds 1, 2, 3, 95% intervals over 10,000 draws of the customers, seed 42.

## A bundle built anew every 28 days

| requests | number | customers | before | after | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| both categories | 34,940 | 9,823 | 0.0269 | 0.0300 | +11.7% | +8.0% to +15.4% |
| Musical_Instruments | 34,940 | 9,823 | 0.0269 | 0.0300 | +11.7% | +8.0% to +15.4% |
| items first sold before the middle file | 24,073 | 8,846 | 0.0259 | 0.0271 | +4.5% | +0.4% to +8.6% |
| items first sold since the oldest file | 7,135 | 2,532 | 0.0440 | 0.0555 | +26.1% | +19.1% to +33.6% |
| items that the bundle does not hold | 3,732 | 1,388 | 0.0000 | 0.0000 | | |
| 1 line in the history | 6,780 | 6,617 | 0.0219 | 0.0238 | +8.8% | +0.9% to +16.6% |
| 2 to 5 lines | 16,939 | 6,943 | 0.0246 | 0.0272 | +10.7% | +5.7% to +15.7% |
| 6 to 20 lines | 8,967 | 2,141 | 0.0312 | 0.0340 | +8.9% | +2.4% to +15.9% |
| 21 lines or more | 2,254 | 152 | 0.0416 | 0.0537 | +29.2% | +14.1% to +45.9% |
| day 0 to 28 | 2,995 | 1,719 | 0.0282 | 0.0335 | +19.0% | +8.8% to +29.7% |
| day 28 to 84 | 6,381 | 3,016 | 0.0209 | 0.0231 | +10.8% | +1.7% to +20.1% |
| day 84 to 168 | 11,259 | 4,347 | 0.0257 | 0.0287 | +11.6% | +6.2% to +17.2% |
| day 168 to 336 | 13,904 | 5,173 | 0.0296 | 0.0332 | +12.1% | +6.0% to +18.3% |
| day 336 to 500 | 401 | 134 | 0.0490 | 0.0399 | -18.6% | -41.1% to +1.7% |

## A bundle kept from the first day on

| requests | number | customers | before | after | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| both categories | 34,940 | 9,823 | 0.0210 | 0.0228 | +8.5% | +5.1% to +11.9% |
| Musical_Instruments | 34,940 | 9,823 | 0.0210 | 0.0228 | +8.5% | +5.1% to +11.9% |
| both, the first 168 days | 20,635 | 7,143 | 0.0205 | 0.0227 | +10.7% | +6.2% to +15.2% |
| both, after them | 14,305 | 5,252 | 0.0217 | 0.0229 | +5.5% | +0.8% to +10.3% |
| items first sold before the middle file | 22,768 | 8,599 | 0.0287 | 0.0304 | +6.1% | +2.7% to +9.6% |
| items first sold since the oldest file | 2,933 | 2,049 | 0.0275 | 0.0351 | +27.7% | +15.2% to +41.3% |
| items that the bundle does not hold | 9,239 | 2,356 | 0.0000 | 0.0000 | | |
| 1 line in the history | 6,780 | 6,617 | 0.0218 | 0.0229 | +4.7% | -2.3% to +11.9% |
| 2 to 5 lines | 16,939 | 6,943 | 0.0228 | 0.0238 | +4.7% | +0.6% to +8.9% |
| 6 to 20 lines | 8,967 | 2,141 | 0.0191 | 0.0223 | +16.9% | +9.4% to +24.9% |
| 21 lines or more | 2,254 | 152 | 0.0124 | 0.0161 | +29.8% | +3.8% to +58.7% |
| day 0 to 28 | 2,995 | 1,719 | 0.0282 | 0.0335 | +19.0% | +8.8% to +29.7% |
| day 28 to 84 | 6,381 | 3,016 | 0.0191 | 0.0219 | +14.5% | +5.5% to +23.6% |
| day 84 to 168 | 11,259 | 4,347 | 0.0192 | 0.0202 | +5.4% | -0.5% to +11.5% |
| day 168 to 336 | 13,904 | 5,173 | 0.0211 | 0.0223 | +5.4% | +0.6% to +10.4% |
| day 336 to 500 | 401 | 134 | 0.0424 | 0.0449 | +5.9% | -16.9% to +29.1% |

## The rule

- holds: built anew, both categories: the interval lies above -4%
- holds: built anew, Musical_Instruments: the interval does not lie wholly below 0
- holds: built anew, items first sold since the oldest file: the interval does not lie wholly below 0
- holds: kept, the first 168 days: the interval lies above -5%
- holds: kept, after them: the interval lies above -8%

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
