# Where D140 lost on two Amazon categories, asked after D141's result

From the answers of D141's run, a mean over its three seeds. Post hoc: these questions came from the result and confirm nothing. The bundle's vectors end about 340 days before the test split begins, and no bundle is built in its 14 months.

## Video_Games

By seed, before and after: 0.0377 and 0.0388, 0.0374 and 0.0389, 0.0377 and 0.0390.

| requests | number | item without a train event | before | D140 | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| item with a train event | 16,463 | 0% | 0.0105 | 0.0230 | +119.7% | +101.8% to +138.2% |
| item without one, so without a vector | 25,002 | 100% | 0.0555 | 0.0493 | -11.1% | -13.0% to -9.3% |
| 1 to 1 lines in the history | 2,514 | 65% | 0.0304 | 0.0330 | +8.7% | -4.8% to +21.8% |
| 2 to 5 lines in the history | 19,502 | 57% | 0.0321 | 0.0353 | +10.0% | +5.4% to +14.6% |
| 6 to 20 lines in the history | 16,077 | 62% | 0.0430 | 0.0425 | -1.0% | -4.6% to +2.6% |
| 21 to 500 lines in the history | 3,372 | 65% | 0.0495 | 0.0466 | -6.0% | -11.2% to -1.0% |
| day 0 to 28 of the test split | 3,248 | 42% | 0.0314 | 0.0372 | +18.3% | +3.2% to +33.7% |
| day 28 to 91 of the test split | 7,797 | 52% | 0.0404 | 0.0430 | +6.5% | +0.1% to +12.8% |
| day 91 to 182 of the test split | 16,119 | 66% | 0.0390 | 0.0405 | +3.8% | +0.3% to +7.4% |
| day 182 to 500 of the test split | 14,301 | 63% | 0.0360 | 0.0353 | -2.1% | -6.5% to +2.3% |

## Musical_Instruments

By seed, before and after: 0.0385 and 0.0350, 0.0395 and 0.0363, 0.0373 and 0.0356.

| requests | number | item without a train event | before | D140 | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| item with a train event | 27,796 | 0% | 0.0281 | 0.0335 | +19.4% | +15.4% to +23.4% |
| item without one, so without a vector | 13,416 | 100% | 0.0598 | 0.0400 | -33.1% | -38.4% to -28.3% |
| 1 to 1 lines in the history | 1,941 | 39% | 0.0333 | 0.0342 | +2.6% | -12.4% to +17.5% |
| 2 to 5 lines in the history | 16,002 | 29% | 0.0336 | 0.0340 | +1.2% | -3.6% to +6.0% |
| 6 to 20 lines in the history | 17,697 | 31% | 0.0366 | 0.0353 | -3.5% | -7.9% to +0.9% |
| 21 to 500 lines in the history | 5,572 | 45% | 0.0597 | 0.0418 | -30.1% | -39.1% to -21.0% |
| day 0 to 28 of the test split | 3,697 | 21% | 0.0303 | 0.0308 | +1.8% | -8.4% to +12.4% |
| day 28 to 91 of the test split | 8,804 | 27% | 0.0298 | 0.0301 | +0.8% | -6.8% to +8.4% |
| day 91 to 182 of the test split | 14,401 | 38% | 0.0393 | 0.0348 | -11.5% | -17.1% to -6.1% |
| day 182 to 500 of the test split | 14,310 | 34% | 0.0449 | 0.0412 | -8.3% | -13.4% to -3.4% |

Added 2026-12-26: the intervals of changes in this file are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).
