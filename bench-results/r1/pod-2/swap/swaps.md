| Run | Valid | Noisy | Swap windows p99 | max | GCs | GC pauses ms | Other windows p99 | max | GCs | GC pauses ms | Prepare ms | Drain ms | Gateway CPU ms | Replicas CPU ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s1m-200-swap | true | false | 4.25 | 65.17 | 6 | 1.41 | 4.32 | 12.79 | 12 | 5.48 | 2.01e+03 to 1.42e+05 | 0.167 to 0.198 | 2.92e+03 to 4.99e+04 | 850 to 6.04e+05 |

Peak resident memory at the end of the run, MB:
- gateway 4741
- annshard-0 1303
- annshard-1 1360
- annshard-2 1346
- annshard-3 1347

nr_throttled before and after the run: 0 and 0
