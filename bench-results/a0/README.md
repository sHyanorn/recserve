# Gate A0: stopped at the new-item check, E not read

Gate A0 (docs/DECISIONS.md, D065 to D067) stopped before E. In both categories the new-item check of D066 (amendment of 2026-11-29, commit 3d89b9d) fails on the full P, so `a0.py read` refuses to read E. No A0 ranker was trained, no B1s8 was built on the full data, and parity and isolation were not run. `e-reads.log` does not exist because no read was attempted. Apart from their count and the split time (Limits) and the first version of the diagnostic (section "E's events in the first diagnostic"), no figure in D065 point 8's sense was computed from E's events. The PM ended option A at A0 and moved the work to option B (D068).

## The check

The check takes the P events whose target has no train event. On those events it sets the chosen setting's vector recall@10, where a user without history counts as a miss, beside the stream popular source's recall@10 at the category's window.

| Category | Events | Vector recall@10 | Stream popular recall@10 | Passes |
|---|---|---|---|---|
| Musical_Instruments | 1,483 | 0.0 (0 hits) | 0.012811867835468645 (19 hits) | no |
| Video_Games | 3,653 | 0.016151108677799068 (59 hits) | 0.20777443197372022 (759 hits) | no |

The rule, D066's amendment of 2026-11-29 (3d89b9d): "If in a category the first is not above the second, unrounded, `a0.py read` refuses to read E, and the PM decides how the work goes on; parity and isolation, which give no figure on E, may still run, and D065's rule is not changed by this check".

D065 point 7's table (d93dc07) decides from Δ_L and Δ_F, which are differences in recall@10 on E. With E not read, none of its five rows applies, so the rules select none of its outcomes: not registering S3+L or S3+F for stage 2, and not moving to option B. The PM decided (D068).

## Grid on the full P (D066 point 4)

The grid uses vector retrieval alone, with no ranker, over 56 settings (kind × ridge × s). `grid-<category>.json` holds every setting.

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

In Musical_Instruments every setting ties, and the grid's order keeps the first, which is the encoder kind. In Video_Games the exact kind at s = 0 is best. Its recall@10 falls as s rises: 0.033266, 0.033208, 0.033150, 0.033034 and 0.031643 at s = 0 to 1 with ridge 0.1, then the no-layer figure at 10 and 100. So the content prior did not help on P in either category.

## Why the layer's items stay out of the top 10 (`a0_diag.py`, train and P events only)

The diagnostic loads each category without E's events, as D065 point 12's isolation check does, and works at s = 0 for each kind. It reports the norms of the vectors involved, and the full rank of each target without train events among the active rows, with no top-K cut. The table gives medians; the 10th and 90th percentiles are in `diag-<category>.json`.

| | Musical_Instruments | Video_Games |
|---|---|---|
| Trained item vectors, norm | 0.062 | 0.087 |
| G's rows U (exact user step, α), norm | 11.1 | 23.0 |
| u_j at each user's first event on a layer item before V, count with history; exact kind / encoder kind | 1,387; 12.0 / 0.81 | 3,463; 22.8 / 1.30 |
| Layer items with an entry before V (last entry zero) | 431 (5) | 584 (11) |
| Layer vectors (last entry before V, non-zero), exact kind / encoder kind | 0.021 / 0.0012 | 0.048 / 0.0018 |
| Targets ranked (unranked: no user vector; target without a non-zero entry before ts) | 957 (96; 430) | 2,890 (190; 573) |
| Exact kind: rank median; in top 10 / 100 / 1,000 | 5,819; 0 / 12 / 258 | 4,704; 59 / 293 / 869 |
| Encoder kind: rank median; in top 10 / 100 / 1,000 | 11,141; 0 / 0 / 7 | 10,818; 0 / 2 / 101 |

- **Video_Games:** the exact kind's 59 targets in the top 10 equal the grid's 59 hits.
- **Musical_Instruments:** the grid's figure belongs to the encoder kind. The exact kind's 0 comes from this diagnostic.
- **Encoder kind at s = 0:**
  - Its u_j are the fold-in user vectors (D058, the user step with α = 1). Their norm is about 1/14 (Musical_Instruments) and 1/18 (Video_Games) of the norm of G's rows, which use α (D066 point 3, amended).
  - Its layer vectors are about 1/50 of a trained item's norm.
  - No encoder setting changed recall@10, recall@20 or NDCG@10 in either category.
- **At s = 10 and 100:** the exact kind ties with the no-layer figures too. Presumably the prior, not u_j, dominates the layer's vectors there, since λ_c = s·tr(G)/D grows with s; this was not measured.

## E's events in the first diagnostic

The first version of `a0_diag.py`, committed in b68bf0c, built the layer from every valid event, E's included. So four kinds of values in that commit's `diag-<category>.json` came from E's events as well as P's:
- `layer_items`;
- `layer_items_last_entry_zero`;
- the norms of the layer's last entries;
- the norms of u_j at the first 5,000 first events of users on layer items, grouped by item, of which 3,851 (Musical_Instruments) and 4,636 (Video_Games) had history.

No hit, recall or other metric was computed on E, and none of these values was used for any choice: the gate had already stopped. e0a2e9d loads the category without E's events and asserts that none was loaded. The files above come from its rerun. It gave the same rank summaries for the targets: percentiles, counts in the top 10, 100 and 1,000, and unranked counts. The rerun also renamed `no_history` to `no_user_vector`, which counts an event without a user vector: no history, or a history of zero-vector items only. b68bf0c keeps the first values in the history. D065 records the breach of its point 8 in an update dated 2026-12-02.

## Runs

- The grids ran at commit ede37b1. `pytest` in `tools/bundle`: 121 passed. The diagnostic ran at e0a2e9d's code, where pytest (121 passed), `go vet` and gofmt also passed.
- B1 was built as `make bundle ENCODER=onnx`: Musical_Instruments dea24055b2b9, Video_Games aa66d9a83008. The text codes come from `content.py`, over those bundles' `items.ids`: 24,587 and 25,612 items, every one with text.
- Everything ran in WSL at nice 19, with BLAS and OpenMP threads set to 2. The grid and the diagnostic each ran in `systemd-run --user --scope -p MemoryMax=3G -p CPUQuota=200%`. B1 and the codes (2026-11-29 and 30) ran under a watchdog that kills at 1 GiB. Peak RSS is from `/usr/bin/time`:

| Step | Musical_Instruments | Video_Games |
|---|---|---|
| `a0.py grid` | 0.89 GiB, 2,116 s | 1.39 GiB, 3,939 s |
| `a0_diag.py` (e0a2e9d) | 0.69 GiB, 13 s | 1.11 GiB, 72 s |
| `build.py` (B1) | 0.50 GiB, 32 s | 0.73 GiB, 132 s |
| `content.py` (codes) | 0.85 GiB, 6,406 s | 0.90 GiB, 4,800 s |

The grids ran from 2026-12-01T12:23Z to 14:04Z. The diagnostic ran on 2026-12-02 between 00:38Z and 00:40Z, after a restart of the machine at 2026-12-01T19:48Z. B1, codes and grids ran beside other jobs, so the times are not costs.

## Limits

- The check compares vector retrieval alone with the stream popular source alone. It does not measure S3+L against S3: that needs the P-trained rankers and E, as D065 points 4 to 7 define them.
- Musical_Instruments' 0.0 is the encoder kind's figure, kept because the 56 settings tie. The exact kind at s = 0 also puts no target in the top 10 (diagnostic).
- At s = 0 the encoder kind's layer vectors are too short to change a figure (diagnostic). At s = 10 and 100 neither kind changes one (grid). There the prior presumably dominates the layer's vectors, since λ_c = s·tr(G)/D, but the diagnostic did not run at s > 0. In effect, the grid's encoder half measured nothing. This follows from D066 point 3's definitions as written; neither of the two independent reviews of the whole diff (2026-12-02) found a code path that departs from them.
- `grid-<category>.json` holds `v`, the split time, which is the time of E's first event, and `e`, the number of E events, n − |P|. D065 point 2 recorded both kinds of value for Video_Games before any metric existed. Apart from the first diagnostic (above), no other figure was computed from E's events.
- The grid's stream state and layer hold E's events, as D065 point 3 provides, and are read only before each P request's time. The isolation check of D065 point 12, which would confirm on the full data that no P figure depends on them, did not run. It passed on 10% user slices of both categories, before e0a2e9d made it answer with the retrained rankers. Those rankers' bytes equalled the full data's, so the result stands.
- B1's vectors are three CG steps of the item step, not its solution. The gaps above are reported only (D066 Limits).
- The grid's figures are point values on P, without intervals. The layer's effect on vector retrieval differs between the categories: none in Musical_Instruments, +0.0032 recall@10 in Video_Games.
- The read path has three gaps, left unfixed because `a0.py read` will not be run (D068):
  - the parity directory is not tied to the category or the data, the grid file is not tied to the data, and `--commit` is not tied to HEAD;
  - D065 point 8's rule that a row which did not answer every E event fails is not implemented;
  - point 11's share of E events with an earlier event of their item is not reported.
