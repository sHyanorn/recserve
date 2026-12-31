# Lists with products that the customer has bought, for a shop's e-mails

Written by `tools/bundle/mail_age.py own-table`. The rule was fixed before (docs/DECISIONS.md, D461). Files of the day, beside the best sellers of the day. Of 100 products shown the customers bought in the week after, new to them or not:

| | e-mails | best sellers | `own` "auto" | less the best sellers | of these new, `own` "auto" | `own` 2 | less the best sellers | of these new, `own` 2 | of these new, best sellers |
|---|---:|---:|---:|---|---:|---:|---|---:|---:|
| uci | 1,853 | 12.965 | 32.285 | +19.320 (+17.883 to +20.792) | 0.540 | 20.966 | +8.001 (+6.754 to +9.293) | 6.422 | 5.383 |
| cosmetics | 9,815 | 3.278 | 11.653 | +8.375 (+7.959 to +8.797) | 1.065 | 8.314 | +5.036 (+4.723 to +5.345) | 2.539 | 2.583 |
| electronics | 12,729 | 0.595 | 2.345 | +1.750 (+1.589 to +1.909) | 0.489 | 2.188 | +1.593 (+1.448 to +1.737) | 0.597 | 0.542 |
| uci, cut to 2,000 orders | 2,281 | 10.533 | 28.617 | +18.084 (+16.374 to +19.791) | 0.318 | 18.983 | +8.450 (+7.057 to +9.841) | 3.639 | 4.592 |
| cosmetics, cut to 2,000 orders | 2,995 | 2.988 | 9.357 | +6.369 (+5.636 to +7.119) | 0.275 | 7.454 | +4.466 (+3.910 to +5.037) | 1.770 | 2.262 |
| electronics, cut to 2,000 orders | 970 | 0.361 | 1.856 | +1.495 (+0.996 to +2.032) | 0.129 | 1.778 | +1.418 (+0.939 to +1.917) | 0.155 | 0.309 |

By the rule of D461:

- `own` "auto": passes; over the best sellers by 249.6% on the mean of the six
- `own` 2: passes; over the best sellers by 184.3% on the mean of the six
