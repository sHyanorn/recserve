# D140 on two Amazon categories

The confirmation of D141, `short_histories.py amazon` at 55b77a1 against a0093b9. A request for each event of the test split whose customer had one before, k = 10, at its time. Right if its item is among the ten. A mean over ALS's seeds 1, 2, 3, 95% intervals over 10,000 draws of the customers, seed 42.

| requests | number | customers | before | D140 | change | 95% |
|---|---:|---:|---:|---:|---:|---|
| both categories | 82,677 | 27,161 | 0.0380 | 0.0373 | -2.0% | -4.3% to +0.3% |
| Video_Games | 41,465 | 13,963 | 0.0376 | 0.0389 | +3.4% | +0.7% to +6.0% |
| Musical_Instruments | 41,212 | 13,198 | 0.0384 | 0.0356 | -7.2% | -11.0% to -3.6% |
| of 1 line in the history | 4,455 | 4,455 | 0.0316 | 0.0335 | +5.9% | -3.8% to +16.1% |
| of 2 to 5 lines in the history | 35,504 | 15,860 | 0.0328 | 0.0347 | +5.9% | +2.5% to +9.3% |
| of 6 to 20 lines in the history | 33,774 | 14,182 | 0.0396 | 0.0388 | -2.2% | -5.0% to +0.6% |
| of more in the history | 8,944 | 1,918 | 0.0559 | 0.0436 | -22.0% | -28.8% to -15.3% |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. Over those of each draw that of a change c is about √(1 + c) times as wide: of -22.0% (more than 20 lines in the history) about -28.0% to -16.1%. No judgement turns ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

The registered rule: the interval of both categories lies above -3% and that of neither category lies below 0. It does not hold.
