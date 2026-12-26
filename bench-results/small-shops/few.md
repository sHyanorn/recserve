# A small shop without the general weights, and the two commits of 0.5.0

`general_row.py few` at 6d76a35f, beside the builder and the gateway of 12c7fd8, which 0.5.0 is made of. Beside them the builder and the gateway of this commit with `FEW_ARE_DRAWN` False, by which a shop has the share from 50 customers on who bought an item again, and with `ENOUGH` `math.inf` too, by which none has it. They are counted on the ten small shops of [product.md](product.md) and on one with 49 customers who bought an own item again and one with 50, and neither on a shop of X5. 5a81f93 is what will be released as 0.5.0. The answers are those for the shop's own customers who bought in the 28 days from the build, without `own`, with 5 and with "auto", item by item with the scores.

| shop | orders | who bought an own item again | built as | files of the bundle that differ from 12c7fd8's | answers | the same |
|---|---:|---:|---|---|---:|---:|
| cosmetics | 1,057 | 9 | the share from 50 on | none | 264 | 264 |
| cosmetics | 950 | 10 | the share from 50 on | none | 375 | 375 |
| electronics | 296 | 0 | the share from 50 on | none | 96 | 96 |
| electronics | 1,222 | 1 | the share from 50 on | none | 165 | 165 |
| electronics | 2,581 | 11 | the share from 50 on | none | 465 | 465 |
| uci | 786 | 43 | the share from 50 on | none | 141 | 141 |
| uci | 1,256 | 69 | the share from 50 on | again.npy, golden.jsonl, manifest.json in model_version, ranker_features, sha256, own.npy | 234 | 156 |
| cosmetics | 1,889 | 7 | the share from 50 on | none | 771 | 771 |
| cosmetics | 1,983 | 21 | the share from 50 on | none | 831 | 831 |
| electronics | 587 | 0 | the share from 50 on | none | 165 | 165 |
| uci | 935 | 49 | the share from 50 on | none | 183 | 183 |
| uci | 847 | 50 | the share from 50 on | again.npy, golden.jsonl, manifest.json in model_version, ranker_features, sha256, own.npy | 132 | 88 |
| cosmetics | 1,057 | 9 | neither | none | 264 | 264 |
| cosmetics | 950 | 10 | neither | none | 375 | 375 |
| electronics | 296 | 0 | neither | none | 96 | 96 |
| electronics | 1,222 | 1 | neither | none | 165 | 165 |
| electronics | 2,581 | 11 | neither | none | 465 | 465 |
| uci | 786 | 43 | neither | none | 141 | 141 |
| uci | 1,256 | 69 | neither | none | 234 | 234 |
| cosmetics | 1,889 | 7 | neither | none | 771 | 771 |
| cosmetics | 1,983 | 21 | neither | none | 831 | 831 |
| electronics | 587 | 0 | neither | none | 165 | 165 |
| uci | 935 | 49 | neither | none | 183 | 183 |
| uci | 847 | 50 | neither | none | 132 | 132 |
| X5-0 | 282,908 | 50 or more | neither | none | 56,904 | 56,904 |
| X5-0 | 282,908 | 50 or more | 5a81f93 | none | 56,904 | 56,904 |
