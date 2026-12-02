# Bundles for Stream state at production cost (G14 B, D069)

Built 2026-12-02 from 03:09:31Z to 03:21:12Z (date -u) on the owner's computer (Intel Core Ultra 7 256V, WSL2 Ubuntu-24.04), in a `git archive` of 4cb7378, under `nice -n 19` with 2 threads (OMP, MKL, OpenBLAS, GOMAXPROCS), Python 3.12.3, uv 0.11.32, `uv run --locked`. Data: Video_Games' train, valid and test split files, each matching scripts/data.sha256.

| Group | Command | Version | M8's version | Wall time | Peak RSS, largest process | Peak RSS, whole build |
|---|---|---|---|---:|---:|---:|
| off | `make bundle CATEGORY=Video_Games ENCODER=onnx RANKER=1` | 9c399652a6d5 | a8d9c526fb03 | 4:37 | 879 MiB | 922 MiB |
| scan, live | the same with `STREAM=14 RECENCY=1` | 9b370dcf0658 | 74ad6c83bf3c | 7:04 | 1,406 MiB | 1,449 MiB |

Neither version equals M8's, as the section allows. The two share, by their manifests' SHA-256:

- items.ids d1cd862e2ba0763cfdab6946d774b94907bfd846966410f95709b6fb3bcfc5c6 (the value the registration amendment of 2026-11-28 gives for b7ff0634dd7b)
- items.npy 8c1f6da69f1dd609c886a92b9273500ca7f91763b7496cfe352f0b9102b0bced
- user_encoder.onnx 2b186d5e1f9397f97b99bfc4aeec00164212fdad785735bdd918e2982d0ca453

9b370dcf0658 names `stream` {"popular_window_ms": 1209600000}, 14 days, and the eight ranker features; 9c399652a6d5 the six.

Peak RSS of the largest process is `/usr/bin/time -v`'s maximum resident set size; of the whole build, the sum over the build's session sampled every 0.5 s by the memory watchdog (limits 1,024 MiB and 1,536 MiB).
