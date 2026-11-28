# Freshness: amendments to the registration

Amendments to docs/registration/m8-freshness.md, in date order. Each is committed before the run it governs.

## 2026-11-15: Video_Games read 2 stopped before any metric

Read 2 of Video_Games logged this line in bench-results/m8/test-reads.log:

    2026-11-14T22:51:31Z 654f0f812c31828f6831f542bffdd0729ea6f4f1 Video_Games 04b5dcba8e82381ba1648be798869c22b11caa916b49a138db994a5475890530

The kernel then stopped the test process for lack of memory, with 13.3 GiB of anonymous memory resident, after 50.8 s of go test: TestRealDataFreshness held the read's 90 bundles at once and built a pipeline over each before the first request. The process wrote and printed no metric and no per-event rank. Under section 9 the run does not count, and read 2 may run once more.

Two things in the code change before that run. First, when TestRealDataFreshness loads rebuilt bundles (3552ec6), one at a time: before the read is logged, it checks each and closes it; after, it checks the golden stream inputs of each bundle rebuilt with B1s8's ranker and closes it, and loads a rebuilt bundle for the requests of its period and closes it after them. Each condition builds its pipelines when it runs. The conditions, the bundles, the checks and the tables stay as they are, with one check added: a rebuilt bundle opened for a period must have the rebuild time it had when it was checked. The rerun's conditions hash is the one in the line above. Second, openTestRead (3552ec6 and the commit of this amendment): it does not count the line above as a read, it checks this file's SHA-256 as it checks the registration's, and it refuses a later Video_Games read whose conditions hash differs from that line's.

So read 2 is allowed once more, and only on a commit that holds this amendment. If that run also stops after it logs its line and before any metric, another amendment is needed.

Between read 1 and the stopped read 2, besides the bundle builds that sections 2 and 4 describe, the runs below read the Video_Games test file, and none of them computed a metric. TestRealDataStreamGolden ran once on B1s6 and once on B1s8. Through loadRealData it read the test file only for its earliest event time. It built the stream state from the train and valid splits. A script read the test file's event times to find its latest event, at 1693678468630, which sets the number of rebuild times. A temporary test, not in the repository, checked the golden stream inputs of B1s6, B1s8 and the 14 bundles rebuilt every 30 days with B1s8's ranker, as read 2 checks them. It built the stream state from every event of the three splits, the test split's 43,249 included. It printed only, for each bundle, its version, its rebuild time where it has one, the number of test events before that time, and whether the check passed. Each of its checks depends only on the events before the bundle's golden cases' times. For B1s6 and B1s8, those are train and valid events. Of the 14 bundles, the 13 rebuilt after the test split's start also depend on test events, at most 43,197; the one rebuilt at its start depends on none. From the stopped read to this amendment, no run read the test file.

## 2026-11-15: Video_Games read 3

With Musical_Instruments' read, the reads of section 9 are done and the registration's results are complete; nothing here changes them.

M7 set a comparison of seqrec-lab's bundle with b7ff0634dd7b on the Video_Games test split on 2026-11-12, before any seqrec-lab bundle existed (docs/BENCHMARKS.md, seqrec-lab's bundle against the baseline), to run after seqrec-lab has committed its Video_Games test results (D056 point 3). It runs as TestRealDataQuality with a second bundle (`make bench-bundles`), which takes the next Video_Games read and, before this amendment, was refused once two were logged.

Video_Games may have a read 3, for that comparison only: TestRealDataQuality on b7ff0634dd7b with, as the second bundle, the one D056 point 2 picks, once seqrec-lab has committed its Video_Games test results. It is checked and logged as the other reads are, with the two bundles' versions as its conditions. The commit that adds this amendment also changes the code. First, openTestRead allows Video_Games three reads; the amendment "2026-11-15: Video_Games read 2 stopped before any metric" has it refuse a later Video_Games read whose conditions hash differs from the stopped read's, and this amendment limits that check to read 2. Second, TestRealDataQuality refuses a read 3 without a second bundle. Third, TestRealDataFreshness refuses any read 3. Every Video_Games result is exploratory (section 11), so the comparison's primary result, which docs/BENCHMARKS.md calls the only one, is reported as exploratory. `make bench-quality` alone is not run again: Video_Games' read 1 gave M7's healthy and reference recall@10 on b7ff0634dd7b again, 0.0181 and 0.0043.

## 2026-11-28: Video_Games read 3 on the baseline as built on 2026-11-28

The amendment "2026-11-15: Video_Games read 3" sets read 3 on b7ff0634dd7b, which TASKS (M7) rebuilds from commit 8a2e1bc with `make bundle ENCODER=onnx RANKER=1`. On 2026-11-28 that command, on a `git archive` of 8a2e1bc and the files of `make data`, each matching scripts/data.sha256, gave 680d27400738 on an AMD Ryzen 9 9955HX3D under WSL2 with Ubuntu 24.04, under Python 3.12.3 and again under 3.13.14.

The SHA-256 of b7ff0634dd7b's files, as recorded on 2026-11-14 from a copy of it (they give its version), against 680d27400738's:

| File | b7ff0634dd7b | 680d27400738 |
|---|---|---|
| items.ids | d1cd862e2ba0763cfdab6946d774b94907bfd846966410f95709b6fb3bcfc5c6 | same |
| cooc_ids.npy | 57174772f5c503af164333c524b2513ac6ff5f1dfbf3f8d55508cd98053c065f | same |
| cooc_counts.npy | 1758904a446980639df993addd3be2138f24cac92569aa2bcfac21336f0342af | same |
| popular.npy | e388eef92ec8574d6e4124a1c563a84064ea8c406f3900d0f2e8813fa4432051 | same |
| items.npy | 170dcc8869ba4389cdf3f8b6443bb210c0597fa0acd04170d8a7300d086f7923 | 91191aea0619c1186f8b1113c71025bc2dfb1d928d001ae4a5e79237ee4dab10 |
| user_encoder.onnx | 22858d52cf7861104f8970e09a9a85d2f3a87c4062df2dc810de36770676e16e | edb5045dffe67efff8d355413ad94d7500444cf69ecf08eda131a5d61d997c24 |
| ranker.onnx | 49f9420d7f50561c4db4b7a06f9bd2cea9cf2d9874df9d7d2b90e9461bd4e513 | a5b08da04ee3164d308a2b75827d3121a3930eb6e22e9079843f849a354a34c7 |
| golden.jsonl | a6caa7f5ce089b4819860fe3afab615ebb56c61a69be5eadf23ac41f0a219547 | 9966a5da887b9abcc8f2b33521a569a99eda06bbaea11ce4a101e96f09532c85 |

Of the eight files the manifest hashes, four are the same and four differ. items.npy holds the ALS item vectors; 8a2e1bc's mean encoder carries a copy of them, and the ranker and the golden cases are computed from them. The ranker's training figures in 680d27400738's manifest are D027's to the digits D027 gives: 3,402 valid users with a valid item among their candidates, 680 of them held out, and on those recall@10 0.091 by the ranker against 0.026 by retrieval score, and mean per-user AUC 0.726 against 0.388.

The item vectors depend on the CPU kernels of OpenBLAS, the BLAS library that numpy and scipy load, which picks them by CPU. With OPENBLAS_CORETYPE=HASWELL the same build gives 45d018198028: items.npy differs again, while items.ids, the co-occurrence files and popular.npy stay the same. With OPENBLAS_CORETYPE=COOPERLAKE it gives 680d27400738 again. Where b7ff0634dd7b was built is not on record; every file under bench-results that records cpu_flags, 553 from M2 to M8, lists amx_tile, amx_bf16 and amx_int8, which this CPU lacks. b7ff0634dd7b was not reproduced here.

Read 3 therefore runs on 680d27400738 in place of b7ff0634dd7b, on its files as built on 2026-11-28 and kept with their SHA-256: a rebuild on another CPU need not give them. Loading a bundle checks every file against the manifest's SHA-256 and the version against those (D046), so a bundle that loads as 680d27400738 holds these eight files; the version does not cover manifest.json's own fields (D046). Everything else stays as the amendment "2026-11-15: Video_Games read 3" sets it: TestRealDataQuality with, as the second bundle, the one D056 point 2 picks (`make bench-bundles VERSION=680d27400738 BUNDLE_B=...`), checked and logged as the other reads are, with the two bundles' versions as its conditions, and reported as exploratory. Its figures for the baseline are 680d27400738's and are not compared with M7's on b7ff0634dd7b.

Read 3 has not run. bench-results/m8/test-reads.log holds, for Video_Games, read 1, the stopped read 2 and read 2, and one line for Musical_Instruments' read. Between the amendment "2026-11-15: Video_Games read 3" and this one, besides `make data`'s checksums and the builds of a8d9c526fb03, 74ad6c83bf3c and d6d2691322ca on 2026-11-15, the runs below opened the Video_Games test file, and none computed a quality metric on its events. On 2026-11-15 the measurement of the stream state's serving cost (docs/BENCHMARKS.md, M8, stream state in serving) sent test events as recommendation requests and wrote them through /v1/events: in the correctness gate, which also ran on its code before that code was committed, and in the load runs, which in the stream scenario asked for each test event's recommendations, then wrote the event, and measured latency, throughput, CPU and memory; the gateway read the file for its earliest event time, and the in-process benchmarks, which ran on train and valid events, opened it through the real-data loader. On 2026-11-28, five builds of the baseline from 8a2e1bc read it, as every build of it does, for its item list and the users of its golden cases. They compute the ranker's figures on the valid split and no figure on the test split. The export of seqrec-lab's run (D064) reads the 0-core Video_Games file, whose events after seqrec-lab's T include recserve's test period; they enter only the construction of seqrec-lab's split, and the export computes and prints nothing from them.
