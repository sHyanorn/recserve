# In process: the state that counts and sorts at each read (scan) against B's ranked state (live)

docs/BENCHMARK_PROTOCOL.md, "Stream state at production cost (G14 B, D069)", In process. Commit a9a27ea (`env.txt`), which has B's code, boot `boot_id` (the boot of `../before/`), 2026-12-02 from 07:45:30Z to 08:04:36Z (date -u), in the PM's quiet slot: no other job ran on the computer.

**Method.** One core: `taskset -c 1`, `-test.cpu 1`. Each count of a benchmark with a state is one `go test` invocation with `-test.count 1` per state, scan first in odd counts and live first in even ones; F0, without a state, runs once per count, before the two states. The benchmarks run one after the other, each's ten counts in a row: `BenchmarkRealStreamTake` 34510x, `BenchmarkRealStreamReads` 1s, `BenchmarkRealStreamPipeline` 3451x, `BenchmarkRealStreamScenario` 3451x and `BenchmarkRealStreamBuild` 1s (Go's default; the protocol names no benchtime for it). Bundles 9c399652a6d5 (B1, F0) and 9b370dcf0658 (B1s8, S3), `../bundles.md`; `RECSERVE_REQUIRE_ORT=1`. A memory watchdog on the other CPUs stopped an invocation above 3,072 MiB; none came near it (`peaks.txt`, highest 1,477 MiB, Build's live state). `GOMEMLIMIT` was not set, and nothing ran under `nice`. The power readings before and after each of the 120 invocations all equal the boot's (`power.txt`), with mains power on.

**Results** (`micro.md`, from `micro.txt`; medians with the lowest and highest of ten counts). By the protocol a difference is stated only where the two ranges do not overlap.

| Benchmark | scan | live | Difference |
|---|---|---|---|
| Taking an event, ns | 1,680.5 (1,584 to 2,435) | 4,724.5 (4,544 to 5,384) | live higher |
| Popular list read that misses the kept list, µs | 248.7 (237.9 to 444.3) | 0.965 (0.916 to 1.016) | live lower |
| Co-occurrence rows of a request's seeds, µs | 789.6 (769.1 to 1,090.7) | 31.5 (30.1 to 34.2) | live lower |
| Window count, ns | 85.8 (83.3 to 105.5) | 96.1 (86.9 to 113.5) | none shown |
| Request through the pipeline, every tenth valid event, ms | 2.781 (2.750 to 2.826) | 1.826 (1.795 to 1.877) | live lower |
| Stream scenario, a request then its event, ms per iteration | 2.780 (2.756 to 2.875) | 1.779 (1.751 to 1.810) | live lower |
| Building B1s8's state from the train and valid splits, s | 1.344 (1.266 to 2.288) | 3.029 (2.853 to 5.334) | live higher |
| Heap the built state adds, MB | 127.85 (127.85) | 211.85 (211.79 to 211.88) | live higher |

F0, without a state: the pipeline 1.783 ms (1.745 to 1.941), the stream scenario 1.800 ms (1.787 to 1.841). Live's ranges overlap F0's in both, so no difference between them is shown; scan's lie above F0's.

**Paths of the live reads** (per op, the same in every count unless a range is given). The stream scenario: 5.536 rows from a ranking and none counted, 0.9997 windows moved and 0.0002898 rebuilt (1 in 3,451). The pipeline, whose state also holds the events after each request's time: 5.331 rows ranked and 0.195 counted, the windows as in the scenario. Reads: rows 5.321 ranked (5.316 to 5.331) and 0.2133 counted (0.1982 to 0.2193); popular lists 1 window moved and 0.00002955 rebuilt. The scan state takes none of these paths, so its counts are 0.

**Caveats.**
- `heap-B/event` of taking an event (230.5 B scan, 373.45 B live) is the heap after GC over the events taken; it includes the spare capacity of the slices grown while they were taken, so it is not a steady cost per event, and the built state's heap (`state-heap-B`, with `state-heap-B/event-kept` 165.8 B scan and 274.65 B live per event the feed keeps) is the figure to compare for memory.
- In Reads, `seeds/op` averages over all 34,510 queries and `rows-*/op` over the reads a count ran, so ranked plus counted need not equal it.
- One laptop core on one boot; not comparable with M8's cloud VM or with `../before/`.
