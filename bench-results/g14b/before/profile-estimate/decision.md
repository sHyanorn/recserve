# Before B's code: the decision from profile runs (estimates)

Commit a6ae4a8 (`git archive`), 2026-12-02 from 03:25:31Z to 03:26:23Z (date -u), boot in `boot_id`, on one core (`taskset -c 1`, `-test.cpu 1`), `nice -n 19`, while the machine was not quiet (another session working on the Windows side), as the amendment of 2026-12-02 allows. Power readings in `power.txt`, the same before and after every invocation. Bundles 9c399652a6d5 (F0) and 9b370dcf0658 (S3), `bench-results/g14b/bundles.md`. `BenchmarkRealStreamScenario`, `-test.benchtime 3451x`, `-test.count 1`, invocations in the order F0, S3, S3, F0 (`runs.txt`). Times are estimates for this decision only.

| | Run 1 | Run 2 | Mean |
|---|---:|---:|---:|
| F0, ms per iteration | 2.101 | 1.882 | 1.992 |
| S3, ms per iteration | 3.222 | 3.725 | 3.473 |

Ceiling of B's gain: 3.473 − 1.992 = 1.482 ms per iteration, from the unrounded means (3.47333 − 1.99174); half of it 0.741 ms.

Cumulative samples over the two S3 profiles together (`s3-cum.txt`; 29.94 s of samples, 6,902 iterations):

| Function | Samples | ms per iteration |
|---|---:|---:|
| fresh.(*State).Row | 6.50 s | 0.942 |
| fresh.(*State).Popular | 1.74 s | 0.252 |
| Both | 8.24 s | 1.194 |
| fresh.(*State).First | 1.06 s | 0.154 |
| fresh.(*State).Count | 0.22 s | 0.032 |
| fresh.(*Feed).Add | 0.33 s | 0.048 |
| recommend.(*Pipeline).Recommend | 4.46 s | |

The share the section defines, over the samples of `recommend.(*Pipeline).Recommend`, cannot be computed: the pipeline runs its sources in goroutines of their own, so Popular and Row are not under Recommend in the profile, and their 8.24 s exceed Recommend's 4.46 s. The part B can remove is taken, by the amendment written after these runs, as the two functions' samples divided by the iterations: 1.194 ms, 81% of the ceiling, above its half. Taken instead as their share of all the S3 profiles' samples, 8.24 / 29.94 = 27.5%, times S3's mean, it is 0.956 ms, also above 0.741 ms; that share is low because the profiles also hold the setup (loading, the state's build from the train split, `fresh.(*Feed).State`, 2.83 s). Under either rule B goes on.

Of the rest of the ceiling, First and Count, read for each candidate's features, take about 0.19 ms per iteration; B does not change them.
