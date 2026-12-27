# How the ten items of a category's page are best found

[`main.go`](main.go) in this directory, on one machine with 4 vCPUs (Intel Xeon at 2.10 GHz) and nothing else to do, on 2026-12-26 (D307, D310).

- **Data:** Video_Games and Musical_Instruments of Amazon Reviews 2023 with their metadata (`make data META=1`), both read before. An item is in the last category of its path and in all above it.
- **Bundles:** `build.py --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365 --cutoff` at the first event of the test file, 1658003248622 and 1658003232256. Every request is asked at that moment. The purchases of the 28 days after it are used in the third table alone.
- **The ways:** 100 items asked for and those of other categories thrown away is all that a page could do before. `category` is the product. The other two choose the candidates in `main.go` and rank them with the bundle's ranker.
- **What it says:**
  1. The way before leaves a small category all but empty. With `category` one of up to 200 items is ranked as a whole.
  2. From 800 items on `category` gives another ten than a ranking of every item, and no worse one. In Video_Games it holds more of what customers bought, 17.2% against 11.2%. In Musical_Instruments both hold 19.0%. That fits with how the ranker learned: on what the sources name, at most 512 of the shop's items for a request.
  3. More of the nearest, up to 512 candidates, finds nothing more for certain.
  4. In a catalogue of a million items a category of 100,000 takes no longer than the whole shop. The first form of the code, which read the whole list of what sold and scanned on one core, took 11.78 and 22.90 ms there with vectors of 64, and 29.42 and 41.44 with vectors of 256.

## Video_Games: 25612 items, 482 categories, vectors of 64, bundle e1471b553b37

Of the ten that come first when every item of the category is ranked, how many a way gives, then a request's p50 and p99 in ms, one after another:

| items of the category | categories | requests | 100 asked for, others thrown away | with `category` | the same, filled to 512 | every item ranked |
|---|---:|---:|---|---|---|---|
| 8 to 12 | 20 | 1000 | **0.17**, 0.95 and 1.56 | **10.00**, 0.15 and 0.29 | **10.00**, 0.09 and 0.19 | **10.00**, 0.09 and 0.18 |
| 80 to 125 | 20 | 1000 | **0.43**, 1.00 and 1.66 | **10.00**, 0.35 and 0.55 | **10.00**, 0.24 and 0.44 | **10.00**, 0.22 and 0.40 |
| 800 to 1250 | 10 | 500 | **1.01**, 1.05 and 1.69 | **2.03**, 0.69 and 1.08 | **3.22**, 0.97 and 1.64 | **10.00**, 1.39 and 2.61 |
| 3000 or more | 5 | 250 | **3.45**, 1.17 and 1.81 | **4.09**, 1.17 and 2.42 | **4.13**, 1.55 and 2.96 | **10.00**, 8.70 and 36.20 |

A customer without a history gets the best sellers of the category in plain order with `category`. With 100 asked for and the others thrown away:

| items of the category | categories | of the ten | categories with an empty page |
|---|---:|---:|---:|
| 8 to 12 | 49 | 0.13 | 44 |
| 80 to 125 | 27 | 0.33 | 19 |
| 800 to 1250 | 10 | 2.30 | 2 |
| 3000 or more | 5 | 7.60 | 0 |

Of the items new to them that customers with a history bought in the 28 days after, on the page of the item's category, how many are in the ten, in percent, 1000 drawn for a size. In brackets how many a way has that `category` lacks, and the other way round:

| items of the category | bought | 100 asked for, others thrown away | with `category` | the same, filled to 512 | every item ranked | best sellers of the category |
|---|---:|---:|---:|---:|---:|---:|
| 8 to 12 | 61 | **34.4** (0, 39) | **98.4** | **98.4** (0, 0) | **98.4** (0, 0) | **96.7** (1, 2) |
| 80 to 125 | 183 | **8.2** (2, 44) | **31.1** | **31.1** (0, 0) | **31.1** (0, 0) | **33.9** (31, 26) |
| 800 to 1250 | 466 | **10.3** (5, 37) | **17.2** | **16.5** (6, 9) | **11.2** (18, 46) | **12.2** (16, 39) |
| 3000 or more | 2783 | **4.5** (2, 3) | **4.6** | **4.6** (0, 0) | **4.5** (5, 6) | **2.7** (13, 32) |

## Musical_Instruments: 24587 items, 633 categories, vectors of 64, bundle bd0f2217db3f

Of the ten that come first when every item of the category is ranked, how many a way gives, then a request's p50 and p99 in ms, one after another:

| items of the category | categories | requests | 100 asked for, others thrown away | with `category` | the same, filled to 512 | every item ranked |
|---|---:|---:|---|---|---|---|
| 8 to 12 | 20 | 1000 | **0.04**, 1.14 and 2.09 | **10.00**, 0.19 and 0.38 | **10.00**, 0.11 and 0.25 | **10.00**, 0.11 and 0.26 |
| 80 to 125 | 20 | 1000 | **0.51**, 1.13 and 2.03 | **10.00**, 0.40 and 0.66 | **10.00**, 0.29 and 0.54 | **10.00**, 0.25 and 0.48 |
| 800 to 1250 | 6 | 300 | **5.32**, 1.14 and 1.96 | **9.35**, 0.79 and 1.31 | **9.75**, 1.06 and 1.84 | **10.00**, 1.75 and 3.12 |
| 3000 or more | 3 | 150 | **9.19**, 1.40 and 2.50 | **9.61**, 1.71 and 2.77 | **9.70**, 2.26 and 3.96 | **10.00**, 17.50 and 54.45 |

A customer without a history gets the best sellers of the category in plain order with `category`. With 100 asked for and the others thrown away:

| items of the category | categories | of the ten | categories with an empty page |
|---|---:|---:|---:|
| 8 to 12 | 51 | 0.00 | 51 |
| 80 to 125 | 45 | 0.31 | 37 |
| 800 to 1250 | 6 | 4.17 | 2 |
| 3000 or more | 3 | 10.00 | 0 |

Of the items new to them that customers with a history bought in the 28 days after, on the page of the item's category, how many are in the ten, in percent, 1000 drawn for a size. In brackets how many a way has that `category` lacks, and the other way round:

| items of the category | bought | 100 asked for, others thrown away | with `category` | the same, filled to 512 | every item ranked | best sellers of the category |
|---|---:|---:|---:|---:|---:|---:|
| 8 to 12 | 21 | **0.0** (0, 21) | **100.0** | **100.0** (0, 0) | **100.0** (0, 0) | **90.5** (0, 2) |
| 80 to 125 | 380 | **6.6** (0, 104) | **33.9** | **33.9** (0, 0) | **33.9** (0, 0) | **32.4** (42, 48) |
| 800 to 1250 | 704 | **15.6** (0, 24) | **19.0** | **19.3** (2, 0) | **19.0** (2, 2) | **15.9** (27, 49) |
| 3000 or more | 4585 | **3.6** (0, 0) | **3.6** | **3.7** (1, 0) | **3.7** (1, 0) | **2.1** (4, 19) |

## A large catalogue

Whole requests in a made-up catalogue of 1000000 items, without a ranker, 200 of each, one after another, p50 and p99 in ms:

| items of the category | vectors of 64 | vectors of 256 |
|---:|---:|---:|
| the whole shop | 3.42, 11.83 | 23.08, 30.11 |
| 1000 | 2.21, 3.11 | 2.46, 5.30 |
| 10000 | 0.78, 1.15 | 1.12, 2.60 |
| 100000 | 2.98, 5.91 | 7.54, 10.16 |

## To repeat it

From the repository, with Go, [uv](https://docs.astral.sh/uv/), a C compiler and an empty directory W, for Video_Games and then for Musical_Instruments with C and T changed. The counts come out as above, and the times are those of the machine.

```bash
W=/tmp/category C=Video_Games T=1658003248622    # Musical_Instruments: T=1658003232256
D=$W/$C
make data DATA=$W CATEGORY=$C META=1
mkdir $D && for s in train valid test; do ln -s ../$C.$s.csv.gz $D/Shop.$s.csv.gz; done
(cd tools/bundle && uv run --locked python build.py $D $D/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365 --cutoff $T)
ORT=$(ls tools/bundle/.venv/lib/python3.*/site-packages/onnxruntime/capi/libonnxruntime.so.1.31.1)
go run ./bench-results/category $D/bundle/* $D $W/meta_$C.jsonl.gz $ORT
```

The large catalogue needs no data and 5 GB of memory: `go run ./bench-results/category`.

[`same.txt`](same.txt), after the lines above:

```bash
mkdir $W/before && git archive 082d13d | tar x -C $W/before && (cd $W/before && go build -o $W/gateway-before ./cmd/gateway)
go build -o $W/gateway-now ./cmd/gateway
for g in before:18080 now:18081; do
  $W/gateway-${g%:*} -addr 127.0.0.1:${g#*:} -admin-addr "" -bundle $D/bundle/* -ort-lib $ORT -history-retention 8760h \
    -preload $D/Shop.train.csv.gz,$D/Shop.valid.csv.gz 2> $W/${g%:*}.log &
done
for port in 18080 18081; do curl -fsS --retry 60 --retry-delay 1 --retry-all-errors 127.0.0.1:$port/readyz; done
python3 bench-results/category/same.py 127.0.0.1:18080 127.0.0.1:18081 $D 12000
kill $(jobs -p)
```
