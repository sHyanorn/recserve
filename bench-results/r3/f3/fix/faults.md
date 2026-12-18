| Run | Valid | Pass | Healthy p99 | Fault p99 | Fault max | Recovery p99 | Fault degraded | Excess | Window recovery s | annshard-1 back s | annshard-1 [210, 270 s) | Recovery s | Outlier detection | Errors | Failures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F3-run1-a1 | true | true | 8.23 | 2.42 | 8.02 | 8.64 | 99.9% | history_unavailable +99.9 | 0 |  |  | 0.000 | yes, ejections in [30, 90 s): 0 | 0 |  |
| F3-run2-a1 | true | true | 9.00 | 2.68 | 14.02 | 8.59 | 99.9% | history_unavailable +99.8 | 0 |  |  | 0.000 | yes, ejections in [30, 90 s): 0 | 0 |  |
| F3-run3-a3 | true | true | 9.19 | 3.09 | 8.62 | 8.46 | 99.9% | history_unavailable +99.9 | 1 |  |  | 1.000 | yes, ejections in [30, 90 s): 0 | 0 |  |

| Attempt | Valid | Invalid because | Breaker openings |
|---|---|---|---|
| F3-run1-a1 | true |  | 0 |
| F3-run2-a1 | true |  | 0 |
| F3-run3-a1 | false | noise baseline flagged | 0 |
| F3-run3-a2 | false | noise baseline flagged | 0 |
| F3-run3-a3 | true |  | 0 |

| Fault | Runs | Valid runs | Attempts | Invalid attempts | Verdict |
|---|---|---|---|---|---|
| F3 | 3 | 3 | 5 | 2 | pass |

Reported, not judged (R3, D075):

| Run | Valid | history_unavailable in [150, 155 s) | Healthy 10 s windows failing the recovery condition |
|---|---|---|---|
| F3-run1-a1 | true | 26 | 0 of 51 |
| F3-run2-a1 | true | 27 | 4 of 51 |
| F3-run3-a3 | true | 39 | 2 of 51 |
