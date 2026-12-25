# A big shop's split, build and comparison

[`experiments/big-build`](../../experiments/big-build/README.md) makes these. The shops are made up: 3,000,000 lines of 97,206 items and 10,000,000 of 290,230. The machine has 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.80GHz and 16 GB, with Python 3.13.18 and nothing else running. **Before** are the tools of 422547f, **after** those of 56adc34. Each cell goes from the least to the most of its runs: three in turn at 3,000,000 lines, one at 10,000,000.

- **Before, the build of 10,000,000 lines did not end:** Linux ended it for memory, in the ranker's step.
- **No comparison of two bundles at 10,000,000 lines:** the two gateways need 7 GiB each, and Linux ended one of them, so there is no figure before or after.
- **The bundle is the same** before and after, in all six builds of 3,000,000 lines: c6f027e10893.
- **`draws.md`** compares the same two bundles by all 89,452 customers of the file and by ten draws of 20,000.
- **`merged-1.json` and `round-*-merged.txt`** are of 7acf39f, the candidate of 0.5.0 with the faster ranker and shards (D210, D211), one run each on another VM, 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz and 16 GB. At 3,000,000 lines the split took 60 s, the build 178 s and the round 315 s, at 10,000,000 lines 202, 627 and 1117 s, with 1.3 and 2.6 GiB and 4.1 and 5.2 GiB for the split and the build. The bundles of all four builds are those of the rounds before.
- **`all-cores`** has a build of each shop with ALS on every core, of 6cae4f4, from before the rounds in turn.
- **`round-*.txt`** is what `round.sh` printed: a weekly round on images beside the gateway that serves, with 3,000,000 lines, with 10,000,000, and with 3,000,000 and 2 GB for the round's containers. The images were made of this machine's own files, since Docker Hub was out of reach.
- **Beside a build** the gateway served 3,000,000 lines and answered 50 requests a second, each followed by an event. The builds are **old**, of 422547f; **one**, ALS on one core, as it is now; **all**, ALS on every core; and **low**, the same with `--cpu-shares 2`. **none** is no build. The third round of **low** beside the ranker is left out, since tests ran on the machine meanwhile.

## 3,000,000 lines

| step | before, s | after, s | before, GiB | after, GiB |
|---|---:|---:|---:|---:|
| split | 58 to 84 | 63 to 75 | 1.3 | 1.3 |
| build | 441 to 500 | 248 to 266 | 5.2 | 2.6 |
| compare | 824 to 958 | 183 to 230 | 2.2 | 1.0 |
| all three | 1324 to 1542 | 506 to 558 | 5.2 | 2.6 |

| part of the build | before, s | after, s |
|---|---:|---:|
| start | 1 | 1 |
| reading | 6 to 11 | 8 to 13 |
| vectors | 79 to 82 | 88 to 120 |
| pairs | 66 to 77 | 9 to 10 |
| ranker | 221 to 251 | 114 to 126 |
| cases and writing | 53 to 78 | 10 to 12 |

Each gateway of the comparison: 3.0 to 3.2 GiB at most

## 10,000,000 lines

| step | before, s | after, s | before, GiB | after, GiB |
|---|---:|---:|---:|---:|
| split | 259 | 227 | 4.1 | 4.1 |
| build | 552, then killed | 863 | 13.3, then killed | 5.2 |
| compare |  |  |  |  |
| all three |  |  |  |  |

| part of the build | before, s | after, s |
|---|---:|---:|
| start | 1 | 1 |
| reading | 24 | 46 |
| vectors | 167 | 374 |
| pairs | 155 | 42 |
| ranker | 206 | 358 |
| cases and writing |  | 40 |

## The gateway beside a build

| step | side | p50, ms | p99, ms | p99 of the rounds together, ms | degraded |
|---|---|---:|---:|---:|---:|
| als | all | 9.5 to 11.6 | 16.5 to 17.8 | 17.4 | 0 of 1500 |
| als | low | 7.4 to 10.4 | 11.2 to 16.2 | 15.5 | 0 of 1500 |
| als | none | 8.2 to 8.7 | 11.5 to 12.3 | 11.9 | 0 of 1500 |
| als | old | 8.6 to 9.3 | 12.5 to 15.4 | 14.4 | 0 of 1500 |
| als | one | 8.4 to 9.1 | 12.1 to 13.3 | 12.8 | 0 of 1500 |
| ranker | all | 8.7 to 9.4 | 13.0 to 14.3 | 13.6 | 0 of 4500 |
| ranker | low | 9.2 to 9.7 | 13.3 to 14.6 | 13.9 | 0 of 3000 |
| ranker | none | 8.4 to 8.6 | 11.5 to 12.3 | 12.0 | 0 of 4500 |
| ranker | old | 9.3 to 9.7 | 13.9 to 14.4 | 14.2 | 1 of 4500 |
| ranker | one | 8.3 to 9.9 | 12.5 to 15.2 | 14.2 | 0 of 4500 |
