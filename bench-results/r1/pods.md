## Machines

| Machine | CPU | Commit | Grid runs | bol.com check runs |
|---|---|---|---|---|
| pod-1 | AMD EPYC 9654 96-Core Processor, 8 CPUs | 4b0681152f932cbcc7917cd8189fc99d0bc06a3d | 96 | 50 |
| pod-2 | AMD EPYC 9654 96-Core Processor, 8 CPUs | 4b0681152f932cbcc7917cd8189fc99d0bc06a3d | 96 | 50 |
| pod-3 | AMD EPYC 7713 64-Core Processor, 8 CPUs | 4b0681152f932cbcc7917cd8189fc99d0bc06a3d | 78 | 50 |

## Reading 1 on each machine: the bol.com check, 1,000 requests/s

| Group | pod-1 | pod-2 | pod-3 |
|---|---|---|---|
| s1m | pass | pass | pass |
| s26k | pass | pass | pass |
| s26k-aa | pass | pass | pass |
| vg | pass | pass | pass |
| s1m-exact | fail | fail | fail |

## Reading 2 on each machine: headline

| Group | pod-1 | pod-2 | pod-3 |
|---|---|---|---|
| s1m | 2750 requests/s | 2400 requests/s | 1350 requests/s |
| s26k | 2650 requests/s | 2100 requests/s | 1200 requests/s |

## Reading 7 on each machine: paired ratios at 1,000 requests/s

pod-1:

| Pair | Figure | Rounds | Median ratio | 95% interval | Signed-rank p |
|---|---|---|---|---|---|
| s1m over s26k | Gateway CPU | 10 | 0.944 | 0.939 to 0.948 | 0.0020 |
| s1m over s26k | Replicas CPU | 10 | 1.017 | 1.013 to 1.019 | 0.0020 |
| s1m over s26k | p90 | 10 | 1.009 | 1.006 to 1.012 | 0.0039 |
| s1m over s26k | p99 | 10 | 0.556 | 0.533 to 0.572 | 0.0020 |

s1m over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.

| Pair | Figure | Rounds | Median ratio | 95% interval | Signed-rank p |
|---|---|---|---|---|---|
| s26k-aa over s26k | Gateway CPU | 10 | 0.998 | 0.991 to 1.002 | 0.1602 |
| s26k-aa over s26k | Replicas CPU | 10 | 0.995 | 0.993 to 0.997 | 0.0020 |
| s26k-aa over s26k | p90 | 10 | 1.000 | 0.992 to 1.004 | 0.6250 |
| s26k-aa over s26k | p99 | 10 | 0.996 | 0.980 to 1.026 | 0.8457 |

s26k-aa over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.

pod-2:

| Pair | Figure | Rounds | Median ratio | 95% interval | Signed-rank p |
|---|---|---|---|---|---|
| s1m over s26k | Gateway CPU | 10 | 0.935 | 0.933 to 0.938 | 0.0020 |
| s1m over s26k | Replicas CPU | 10 | 0.920 | 0.916 to 0.937 | 0.0020 |
| s1m over s26k | p90 | 10 | 0.891 | 0.881 to 0.898 | 0.0020 |
| s1m over s26k | p99 | 10 | 0.562 | 0.546 to 0.578 | 0.0020 |

s1m over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.

| Pair | Figure | Rounds | Median ratio | 95% interval | Signed-rank p |
|---|---|---|---|---|---|
| s26k-aa over s26k | Gateway CPU | 10 | 1.000 | 0.992 to 1.003 | 1.0000 |
| s26k-aa over s26k | Replicas CPU | 10 | 1.003 | 0.988 to 1.017 | 0.5566 |
| s26k-aa over s26k | p90 | 10 | 0.999 | 0.980 to 1.015 | 0.8457 |
| s26k-aa over s26k | p99 | 10 | 0.974 | 0.955 to 1.020 | 0.4316 |

s26k-aa over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.

pod-3:

| Pair | Figure | Rounds | Median ratio | 95% interval | Signed-rank p |
|---|---|---|---|---|---|
| s1m over s26k | Gateway CPU | 10 | 0.976 | 0.958 to 0.983 | 0.0020 |
| s1m over s26k | Replicas CPU | 10 | 1.005 | 0.987 to 1.042 | 0.5566 |
| s1m over s26k | p90 | 10 | 0.774 | 0.733 to 0.821 | 0.0039 |
| s1m over s26k | p99 | 10 | 0.678 | 0.624 to 0.789 | 0.0039 |

s1m over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.

| Pair | Figure | Rounds | Median ratio | 95% interval | Signed-rank p |
|---|---|---|---|---|---|
| s26k-aa over s26k | Gateway CPU | 10 | 1.000 | 0.990 to 1.009 | 0.8457 |
| s26k-aa over s26k | Replicas CPU | 10 | 0.987 | 0.966 to 1.048 | 0.8457 |
| s26k-aa over s26k | p90 | 10 | 1.009 | 0.948 to 1.076 | 0.6953 |
| s26k-aa over s26k | p99 | 10 | 1.014 | 0.968 to 1.073 | 0.5566 |

s26k-aa over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.

## Across machines: s1m against s26k at 1,000 requests/s

- Gateway CPU: s1m is lower than s26k on all 3 machines: median ratios 0.944, 0.935, 0.976
- Replicas CPU: no conclusion: on pod-3 the interval 0.987 to 1.042 is not on one side of 1 and of its A/A interval, 0.966 to 1.048
- p90: no conclusion: s1m is higher on 1 machines and lower on 2
- p99: s1m is lower than s26k on all 3 machines: median ratios 0.556, 0.562, 0.678
- Note: on pod-1 the A/A interval of Replicas CPU, 0.993 to 0.997, does not hold 1
