| Run | Valid | Pass | Healthy p99 | Fault p99 | Fault max | Recovery p99 | Fault degraded | Excess | Window recovery s | annshard-1 back s | annshard-1 [210, 270 s) | Recovery s | Outlier detection | Errors | Failures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F3-run1-a2 | true | false | 7.57 | 2.51 | 10.83 | 8.29 | 99.9% | history_unavailable +99.9 | 15 |  |  | 15.000 | yes, ejections in [30, 90 s): 0 | 0 | not recovered within 5 s |
| F3-run2-a3 | false |  | 8.54 | 2.57 | 11.65 | 8.16 | 99.9% | history_unavailable +99.9 | 1 |  |  | 1.000 | yes, ejections in [30, 90 s): 0 | 0 |  |
| F3-run3-a2 | true | true | 8.33 | 2.69 | 7.62 | 7.44 | 99.9% | history_unavailable +99.9 | 1 |  |  | 1.000 | yes, ejections in [30, 90 s): 0 | 0 |  |

| Attempt | Valid | Invalid because | Breaker openings |
|---|---|---|---|
| F3-run1-a1 | false | noise baseline flagged | 1 |
| F3-run1-a2 | true |  | 1 |
| F3-run2-a1 | false | noise baseline flagged | 1 |
| F3-run2-a2 | false | noise baseline flagged | 1 |
| F3-run2-a3 | false | noise baseline flagged | 1 |
| F3-run3-a1 | false | noise baseline flagged | 1 |
| F3-run3-a2 | true |  | 1 |

| Fault | Runs | Valid runs | Attempts | Invalid attempts | Verdict |
|---|---|---|---|---|---|
| F3 | 3 | 2 | 7 | 5 | fail: F3-run1 |

Reported, not judged (R3, D075):

| Run | Valid | history_unavailable in [150, 155 s) | Healthy 10 s windows failing the recovery condition |
|---|---|---|---|
| F3-run1-a2 | true | 182 | 0 of 51 |
| F3-run2-a3 | false | 188 | 0 of 51 |
| F3-run3-a2 | true | 175 | 0 of 51 |
