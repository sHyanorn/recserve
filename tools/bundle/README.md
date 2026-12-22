# Baseline bundle

Builds the baseline bundle of docs/SPEC.md §8 from the files of `make data`, or of your own (below): item vectors from implicit-feedback ALS on the train split, with the settings recorded for the category once chosen on its valid split (D058), and b7ff0634dd7b's for a category with none recorded or with `--baseline`; a co-occurrence table and a popularity list. Dependencies are locked in `uv.lock`; the seed and all parameters are constants at the top of `build.py`. The same inputs, Python version and CPU type give the same version; the version is a hash of every file in the bundle.

```bash
uv run python build.py DATA OUT        # prints the version; writes OUT/<version>/
uv run python build.py DATA OUT --encoder onnx  # with user_encoder.onnx, the ALS fold-in of the history (D026, D058)
uv run python build.py DATA OUT --encoder onnx --ranker  # also a logistic-regression ranker.onnx trained on the valid split (D027)
uv run python build.py DATA OUT --category Musical_Instruments  # another category's split; --baseline for b7ff0634dd7b's ALS settings
uv run python build.py DATA OUT --encoder onnx --cutoff T --ranker-from B  # from every event before T, with the ranker of the bundle B
uv run python build.py DATA OUT --encoder onnx --ranker --stream 14 --recency --retention 365  # for gateways with -history-retention 8760h (D081)
uv run python retention.py DATA --recency  # that ranker trained without and with --retention 365, scored on one seeded share of the users, held out of both
uv run python als_grid.py DATA ITEMS_IDS OUT  # the ALS grid on the valid split (docs/registration/m8-freshness.md, 6.1)
uv run python fresh.py DATA ITEMS_IDS OUT  # the popularity reference on the valid split for each window (6.2)
uv run python verify.py OUT/<version>  # checksums, shapes, the ranker check, golden cases
uv run pytest                          # verify.py on hand-written bundles; build.py, the grid and the stream state on small data; testdata.py against the committed files
uv run python histories.py DATA ZERO_CORE  # test events' histories in recserve's data and in seqrec-lab's; ZERO_CORE is the 0-core Video_Games.csv.gz
uv run python testdata.py ../../internal/onnx/onnxtest/testdata  # the Go tests' ONNX models and SHA256SUMS
```

## Your own data

[README.md](../../README.md#your-own-data) gives the steps from an export to a served bundle; this section describes the files.

`build.py` reads three files in DATA, `C.train.csv.gz`, `C.valid.csv.gz` and `C.test.csv.gz`, where C is the name given to `--category`, any name, Video_Games by default. Each is a gzip-compressed CSV whose first line is `user_id,parent_asin,rating,timestamp`, followed by a line per event: the user, the item, a rating that nothing reads, and the event's time as an integer count of milliseconds since the Unix epoch, the unit of `/v1/events` and of the popularity and stream windows. The gateway's `-preload` and `-test-split` read the same files. The build refuses a file with other columns, a row without a user or an item, a time that is not an integer and a time before 1e11, in 1973, as one in seconds; each error names the file, the line, what was found and what is expected. The gateway refuses the same but for a row without a user or an item, which it takes, so build from a file before you preload it. Items of all three make up the catalog. `--dataset NAME` gives the name the manifest's `dataset` holds, C by default.

The files split the events by time. ALS, the co-occurrence table and the popularity list come from train. `--ranker` takes its labels from valid, whose first event must come after train's last. Test holds the events sent as requests; the 20 golden cases are test users with train events, so at least 20 must have them, and each ranks 10 items on which its user has no train event, so each of those users needs 10 such items in the catalog. The manifest's `train_cutoff_ts` is train's last event time, or valid's with a ranker, and the gateway refuses a bundle whose cutoff is not before the first event of its `-test-split`. `uv run pytest` builds and verifies a bundle from 50 events per file (`test_own_data`).

```bash
uv run python build.py ~/shop out --category Shop --dataset shop-2024 --encoder onnx --ranker --stream 14 --recency --retention 365
uv run python verify.py out/<version>
```

`export_seqrec.py` exports a seqrec-lab run as a bundle (D056, D064). It runs in seqrec-lab's environment, not this one, so from the repository root `make seqrec-bundle RUN=DIR SEQREC=DIR ZERO_CORE=FILE` runs it and then `verify.py`.
