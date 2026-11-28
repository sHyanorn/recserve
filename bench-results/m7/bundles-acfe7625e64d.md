- baseline bundle: 680d27400738
- bundle B: acfe7625e64d
- test events: 43249, one request each
- requests whose history gives no user vector: baseline 8378, bundle B 7980

## Primary result

Reference rows on all test events; Δ is bundle B minus the baseline. A difference whose interval excludes 0 is a difference, otherwise none is shown.

Events: 43249

| Row | Recall@10 | Recall@20 | NDCG@10 |
|---|---:|---:|---:|
| baseline reference | 0.0043 | 0.0065 | 0.0025 |
| bundle B reference | 0.0231 | 0.0328 | 0.0128 |
| Δ [95% CI] | +0.0188 [+0.0173, +0.0202] | +0.0263 [+0.0245, +0.0280] | +0.0103 [+0.0094, +0.0111] |

Recall@10: difference; Recall@20: difference; NDCG@10: difference.

## Secondary readings

Not used to qualify the primary result.

### target in bundle B's items

Events: 18092

| Row | Recall@10 | Recall@20 | NDCG@10 |
|---|---:|---:|---:|
| baseline reference | 0.0102 | 0.0155 | 0.0061 |
| bundle B reference | 0.0553 | 0.0783 | 0.0307 |
| Δ [95% CI] | +0.0450 [+0.0417, +0.0485] | +0.0628 [+0.0590, +0.0669] | +0.0246 [+0.0226, +0.0268] |

### target with a non-zero vector in the baseline

Events: 17091

| Row | Recall@10 | Recall@20 | NDCG@10 |
|---|---:|---:|---:|
| baseline reference | 0.0108 | 0.0164 | 0.0064 |
| bundle B reference | 0.0585 | 0.0829 | 0.0325 |
| Δ [95% CI] | +0.0477 [+0.0440, +0.0514] | +0.0665 [+0.0621, +0.0709] | +0.0261 [+0.0237, +0.0283] |

### both

Events: 15425

| Row | Recall@10 | Recall@20 | NDCG@10 |
|---|---:|---:|---:|
| baseline reference | 0.0120 | 0.0182 | 0.0071 |
| bundle B reference | 0.0648 | 0.0919 | 0.0360 |
| Δ [95% CI] | +0.0528 [+0.0488, +0.0570] | +0.0737 [+0.0689, +0.0783] | +0.0289 [+0.0265, +0.0315] |

## Bundle B's healthy pipeline row

Described only, not compared.

| Recall@10 | Recall@20 | NDCG@10 |
|---:|---:|---:|
| 0.0226 | 0.0326 | 0.0126 |
