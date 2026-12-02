# Gate A0: stopped at the new-item check, E not read

Gate A0 (docs/DECISIONS.md, D065 to D067) stopped before E. In both categories the new-item check of D066 (amendment of 2026-11-29, commit 3d89b9d) fails on the full P, so `a0.py read` refuses to read E. No A0 ranker was trained, no B1s8 was built on the full data, parity and isolation were not run, and no figure in D065 point 8's sense was computed from E's events beyond their count (Limits). `e-reads.log` does not exist: no read was attempted.

## The check

On the P events whose target has no train event: the chosen setting's vector recall@10 (a user without history counts as a miss) beside the stream popular source's at the category's window, on the same events.

| Category | Events | Vector recall@10 | Stream popular recall@10 | Passes |
|---|---|---|---|---|
| Musical_Instruments | 1,483 | 0.0 (0 hits) | 0.012811867835468645 (19 hits) | no |
| Video_Games | 3,653 | 0.016151108677799068 (59 hits) | 0.20777443197372022 (759 hits) | no |

The rule, D066's amendment of 2026-11-29 (3d89b9d): "If in a category the first is not above the second, unrounded, `a0.py read` refuses to read E, and the PM decides how the work goes on; parity and isolation, which give no figure on E, may still run, and D065's rule is not changed by this check".

D065 point 7's table (d93dc07) decides from Δ_L and Δ_F, differences in recall@10 on E. With E not read none of its five rows applies, so the rules select none of its outcomes: neither registering S3+L or S3+F for stage 2 nor moving to option B. The PM decides.

## Grid on the full P (D066 point 4)

Vector retrieval alone, no ranker, 56 settings (kind × ridge × s). `grid-<category>.json` holds every setting.

| | Musical_Instruments | Video_Games |
|---|---|---|
| P events | 20,642 | 17,255 |
| Chosen | encoder, ridge 0.1, s 0 | exact, ridge 0.1, s 0 |
| Recall@10, chosen / without the layer | 0.023447 / 0.023447 | 0.033266 / 0.030078 |
| Recall@20, chosen / without | 0.036915 / 0.036915 | 0.050420 / 0.045088 |
| NDCG@10, chosen / without | 0.012049 / 0.012049 | 0.016915 / 0.015330 |
| Chosen with U's rows for train users, recall@10 | 0.023447 | 0.032802 |
| Settings equal to "without" in all three metrics | 56 of 56 | 36 of 56: every encoder setting, and exact with s 10 or 100 |
| G's eigenvalues, smallest / largest | 597 / 248,940 | 410 / 1,710,066 |
| Item step against `items.npy`, relative gap, median / max | 0.20 / 0.83 | 0.16 / 0.89 |
| Window rule on P (D065 point 3), selected | 30 days (M8: 30) | 30 days (M8: 14) |

In Musical_Instruments every setting ties, and the grid's order keeps the first, the encoder kind. In Video_Games the exact kind at s = 0 is best, and recall@10 falls as s rises (0.033266, 0.033208, 0.033150, 0.033034, 0.031643 at s = 0 to 1 with ridge 0.1, then the no-layer figure at 10 and 100), so the content prior did not help on P in either category.

## Why the layer's items stay out of the top 10 (`a0_diag.py`, P only)

At s = 0 for each kind: norms of the vectors involved, and the full rank, with no top-K cut, of each target without train events among the active rows. Medians, with the 10th and 90th percentiles in `diag-<category>.json`.

| | Musical_Instruments | Video_Games |
|---|---|---|
| Trained item vectors, norm | 0.062 | 0.087 |
| G's rows U (exact user step, α), norm | 11.1 | 23.0 |
| u_j of the layer, exact kind / encoder kind | 10.9 / 0.66 | 22.9 / 1.32 |
| Layer vectors (last entry, non-zero), exact / encoder | 0.030 / 0.0015 | 0.065 / 0.0022 |
| Targets ranked (no rank: user without history; item without a non-zero entry before ts) | 957 (96; 430) | 2,890 (190; 573) |
| Exact kind: rank median; in top 10 / 100 / 1,000 | 5,819; 0 / 12 / 258 | 4,704; 59 / 293 / 869 |
| Encoder kind: rank median; in top 10 / 100 / 1,000 | 11,141; 0 / 0 / 7 | 10,818; 0 / 2 / 101 |

The exact kind's top-10 counts equal the grid's hit counts: 0 in Musical_Instruments, where every setting ties, and 59 in Video_Games. The encoder kind's u_j are the fold-in user vectors (D058, the user step with α = 1), about 1/17 of the norm of G's rows, which use α (D066 point 3, amended). Its layer vectors are about 1/40 of a trained item's norm, and no encoder setting changes recall@10, recall@20 or NDCG@10 in either category.

## Runs

- Commit ede37b1. `pytest` in `tools/bundle`: 121 passed. `a0_diag.py` was added after the grids and run on the same code.
- B1, built as `make bundle ENCODER=onnx`: Musical_Instruments dea24055b2b9, Video_Games aa66d9a83008. Text codes by `content.py` from those bundles' `items.ids`: every item has text, 24,587 and 25,612 items.
- In WSL at nice 19, with BLAS and OpenMP threads set to 2: the grid and the diagnostic each in `systemd-run --user --scope -p MemoryMax=3G -p CPUQuota=200%`, B1 and the codes (2026-11-29 and 30) under a watchdog that kills at 1 GiB. Peak RSS by `/usr/bin/time`:

| Step | Musical_Instruments | Video_Games |
|---|---|---|
| `a0.py grid` | 0.89 GiB, 2,116 s | 1.39 GiB, 3,939 s |
| `a0_diag.py` | 0.71 GiB, 17 s | 1.11 GiB, 83 s |
| `build.py` (B1) | 0.50 GiB, 32 s | 0.73 GiB, 132 s |
| `content.py` (codes) | 0.85 GiB, 6,406 s | 0.90 GiB, 4,800 s |

The grids ran from 2026-12-01T12:23Z to 14:04Z, and the diagnostic at 2026-12-02T00:25Z, after a restart of the machine at 2026-12-01T19:48Z. B1, codes and grids ran beside other jobs, so the times are not costs.

## Limits

- The check compares vector retrieval alone with the stream popular source alone. It does not measure S3+L against S3: that needs the P-trained rankers and E, as D065 points 4 to 7 define them.
- Musical_Instruments' 0.0 is the encoder kind's figure, kept because the 56 settings tie. The exact kind at s = 0 also puts no target in the top 10 (diagnostic).
- No encoder setting can change a figure, because of the scale of its u_j (diagnostic); in effect, the grid's encoder half measured nothing. This follows from D066 point 3's definitions as written; no code path was found that departs from them.
- `grid-<category>.json` holds `e`, the number of E events: n − |P| of the time split, as D065 point 2 recorded for Video_Games before any metric existed. No other figure was computed from E's events.
- The grid's stream state and layer hold E's events, as D065 point 3 provides, and are read only before each P request's time. The isolation check that would confirm on the full data that no P figure depends on them (D065 point 12) did not run; it passed on 10% user slices of both categories.
- B1's vectors are three CG steps of the item step, not its solution: the gaps above, reported only (D066 Limits).
- The grid's figures are point values on P, without intervals; the layer's effect on vector retrieval differs between the categories (none in Musical_Instruments, +0.0032 recall@10 in Video_Games).
