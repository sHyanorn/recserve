# Before B's code, ten counts

docs/BENCHMARK_PROTOCOL.md, "Stream state at production cost (G14 B, D069)", Before B's code, with its amendments of 2026-12-02. Commit a6ae4a8 (`env.txt`), boot `boot_id`, 2026-12-02 from 07:35:54Z to 07:45:29Z (date -u), in the PM's quiet slot: no other job ran on the computer. The profile runs that decided whether B went on are in `profile-estimate/`; the figures here come later and do not change that decision.

**Method.** One core: `taskset -c 1`, `-test.cpu 1`. Each count is one `go test` invocation with `-test.count 1`. `BenchmarkRealStreamScenario`'s F0 and S3, `-test.benchtime 3451x`, ten counts each, F0 first in odd counts and S3 first in even ones; then one more invocation of each, F0 then S3, with `-test.cpuprofile`, which is not among the ten counts (`profile-runs.txt`). Then the three benchmarks of Stream state in serving with M8's settings (scripts/bench-stream.sh, step micro): `BenchmarkRealStreamTake` 34510x, `BenchmarkRealStreamReads` 1s and `BenchmarkRealStreamPipeline` 3451x, ten counts each. Bundles 9c399652a6d5 (B1, F0) and 9b370dcf0658 (B1s8, S3), `../bundles.md`; `RECSERVE_REQUIRE_ORT=1`. A memory watchdog on the other CPUs stopped an invocation above 3,072 MiB; none came near it (`peaks.txt`, highest 1,171 MiB). `GOMEMLIMIT` was not set, and nothing ran under `nice`. The power readings before and after each of the 52 invocations all equal the boot's (`power.txt`), with mains power on.

**Results** (`micro.md`, from `micro.txt`; medians with the lowest and highest of ten counts):

| Benchmark | Median | Range |
|---|---:|---|
| Stream scenario, F0, ms per iteration (a request, then its event) | 1.810 | 1.744 to 1.950 |
| Stream scenario, S3, ms per iteration | 3.032 | 2.951 to 3.171 |
| Taking an event, ns | 1,959 | 1,611 to 2,515 |
| Taking an event, heap B per event | 230.5 | 230.5 |
| Popular list read that misses the kept list, ms | 0.240 | 0.231 to 0.256 |
| Co-occurrence rows of a request's seeds (5.533 on average), ms | 0.812 | 0.797 to 0.864 |
| Window count, ns | 86.0 | 83.7 to 96.3 |
| Request through the pipeline, F0, ms | 1.667 | 1.635 to 1.723 |
| Request through the pipeline, S3, ms | 2.927 | 2.825 to 2.994 |

**Ceiling and the part B can remove.** The ceiling of B's gain is S3's median minus F0's: 3.031811 − 1.8097495 = 1.222 ms per iteration; half of it is 0.611 ms. By the rule of the amendment written after the profile runs, the part B can remove is the cumulative samples of `fresh.(*State).Popular` and `fresh.(*State).Row` in the S3 profile divided by the iterations it ran (`s3-cum.txt`: 13.56 s of samples, 3,451 iterations): Row 2.68 s, 0.777 ms per iteration; Popular 0.87 s, 0.252 ms; both 3.55 s, 1.029 ms, 84% of the ceiling. As in the profile runs, the pipeline runs its sources in goroutines of their own, so `Popular` and `Row` are not under `recommend.(*Pipeline).Recommend` (1.87 s) in the profile. These figures are reported apart and are not compared with the readings in process (`../micro/`).
