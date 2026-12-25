# A small shop without the general weights, and the two commits of 0.5.0

`general_row.py few` at 1e0d8669, beside the builder and the gateway of 12c7fd8, which 0.5.0 is made of. Here is the builder with `FEW_ARE_DRAWN` False and the gateway of this commit, on the ten small shops of [product.md](product.md) and on one with 49 customers who bought an own item again and one with 50, from whom on a shop has the share. 5a81f93 is what will be released as 0.5.0. The answers are those for the shop's own customers who bought in the 28 days from the build, without `own`, with 5 and with "auto", item by item with the scores.

| shop | orders | who bought an own item again | builder and gateway | files of the bundle that differ from 12c7fd8's | answers | the same |
|---|---:|---:|---|---|---:|---:|
| cosmetics | 1,057 | 9 | here | none | 264 | 264 |
| cosmetics | 950 | 10 | here | none | 375 | 375 |
| electronics | 296 | 0 | here | none | 96 | 96 |
| electronics | 1,222 | 1 | here | none | 165 | 165 |
| electronics | 2,581 | 11 | here | none | 465 | 465 |
| uci | 786 | 43 | here | none | 141 | 141 |
| uci | 1,256 | 69 | here | again.npy, golden.jsonl, manifest.json in model_version, ranker_features, sha256, own.npy | 234 | 156 |
| cosmetics | 1,889 | 7 | here | none | 771 | 771 |
| cosmetics | 1,983 | 21 | here | none | 831 | 831 |
| electronics | 587 | 0 | here | none | 165 | 165 |
| uci | 935 | 49 | here | none | 183 | 183 |
| uci | 847 | 50 | here | again.npy, golden.jsonl, manifest.json in model_version, ranker_features, sha256, own.npy | 132 | 88 |
| X5-0 | 282,908 | 50 or more | 5a81f93 | none | 56,904 | 56,904 |
