# What a table of partners costs

**The product has the table of 10 partners** (D341). At 25,000 items it takes 2 MB, at 1,000,000 80 MB, and the build no longer than the one of 5.

`partners.py cost` at ddd84c9, 4 vCPUs of Intel(R) Xeon(R) Processor @ 2.10GHz, one at a time. A build counts the table twice, on the older nine tenths of the rows to teach the ranker and on all to serve; both are in the seconds. The table holds a number of partners for each item, 0 in the places left empty, an int32 and a float32 each, as `cooc_ids.npy` would with int32. Made-up shops are those of `build_time.py`, whose build is README.md's.

| shop | rows | items | a build today | 50 partners: longer by | bytes added | places filled | pairs before the cut | 20 partners: longer by | bytes added | places filled | pairs before the cut | 10 partners: longer by | bytes added | places filled | pairs before the cut | 5 partners: longer by | bytes added | places filled | pairs before the cut |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| X5-1 | 1,527,652 | 29,381 |  | 43.6 s | 11.8 MB | 98% | 339 MB | 43.2 s | 4.7 MB | 100% | 339 MB | 42.9 s | 2.4 MB | 100% | 339 MB | 42.7 s | 1.2 MB | 100% | 339 MB |
| Ta-Feng | 618,702 | 22,542 |  | 16.6 s | 9.0 MB | 94% | 146 MB | 16.6 s | 3.6 MB | 98% | 146 MB | 16.6 s | 1.8 MB | 99% | 146 MB | 16.0 s | 0.9 MB | 100% | 146 MB |
| made up | 382,372 | 4,000 | 27 s | 5.5 s | 1.6 MB | 100% | 42 MB | 5.5 s | 0.6 MB | 100% | 42 MB | 5.6 s | 0.3 MB | 100% | 42 MB | 5.5 s | 0.2 MB | 100% | 42 MB |
| made up | 382,353 | 4,000 | 32 s | 2.6 s | 1.6 MB | 100% | 18 MB | 2.6 s | 0.6 MB | 100% | 18 MB | 2.7 s | 0.3 MB | 100% | 18 MB | 2.6 s | 0.2 MB | 100% | 18 MB |
| made up | 953,835 | 5,000 | 46 s | 13.2 s | 2.0 MB | 100% | 85 MB | 12.9 s | 0.8 MB | 100% | 85 MB | 12.8 s | 0.4 MB | 100% | 85 MB | 13.1 s | 0.2 MB | 100% | 85 MB |
| made up | 382,290 | 4,000 | 17 s | 9.1 s | 1.6 MB | 100% | 67 MB | 8.8 s | 0.6 MB | 100% | 67 MB | 8.6 s | 0.3 MB | 100% | 67 MB | 8.6 s | 0.2 MB | 100% | 67 MB |
| made up | 4,776,167 | 643,846 |  | 92.0 s | 257.5 MB | 75% | 700 MB | 87.0 s | 103.0 MB | 99% | 700 MB | 88.8 s | 51.5 MB | 100% | 700 MB | 90.5 s | 25.8 MB | 100% | 700 MB |

| items | 50 partners | 20 partners | 10 partners | 5 partners | today's `cooc_ids.npy` and `cooc_counts.npy` |
|---:|---:|---:|---:|---:|---:|
| 25,000 | 10 MB | 4 MB | 2 MB | 1 MB | 15 MB |
| 1,000,000 | 400 MB | 160 MB | 80 MB | 40 MB | 600 MB |

What the table costs a request was timed in Go ([output](go-bench.txt)) by `BenchmarkPartners` of `internal/bundle/partners_test.go` at 3571ef4. The file went when the product got its own, `partner_sums_test.go`, whose times are in [product-cost.md](product-cost.md). `git log -- internal/bundle/partners_test.go` still finds it.
