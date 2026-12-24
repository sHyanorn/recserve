# The exports of the sequence model

The 33 models of [the shop comparison](../../docs/registration/shop-comparison.md), trained on an RTX 4090 on 2026-12-23 by `shops_train.py machine` at recserve's 5a69959 with seqrec-lab at 02999530247b9be83b301520d573a097d9071be3. The files take 0.9 GB and are not kept here. `exports.sha256` lists each of them and the six tars that the machine gave out, so in the directory that `shops_train.py follow` fills, `sha256sum -c exports.sha256` says whether one has changed. The machine's command trains them again on the same train files, whose SHA-256 is in each `training.json`. The table has its first 16 digits, and those of `manifest.json`'s, which lists the other files. A graphics card does not give the same bytes twice.

The nine marked **test** are the ones that the test period uses: the chosen setting of each set with seeds 1, 2 and 3.

| Directory | Loss | Tuned on | Core | Seed | Epochs | Minutes | Train file | `manifest.json` | |
|---|---|---|---:|---:|---:|---:|---|---|---|
| `uci/valid-1/1.1` | full cross-entropy | Video_Games | 5 | 1 | 89 | 2.6 | `d6cce580f75cbbd6` | `982700f14d69db0a` |  |
| `uci/valid-1/2.1` | full cross-entropy | Video_Games | 2 | 1 | 68 | 2.6 | `d6cce580f75cbbd6` | `60f6bdb98ffc6867` |  |
| `uci/valid-1/3.1` | sampled softmax | Video_Games | 5 | 1 | 49 | 3.0 | `d6cce580f75cbbd6` | `2e7aa137d3a0bcc0` |  |
| `uci/valid-1/4.1` | sampled softmax | Video_Games | 2 | 1 | 21 | 2.8 | `d6cce580f75cbbd6` | `7d13c689a43a6883` |  |
| `uci/valid-1/5.1` | full cross-entropy | MovieLens-1M | 2 | 1 | 61 | 5.3 | `d6cce580f75cbbd6` | `d62186f27591a38f` |  |
| `uci/valid-1/6.1` | full cross-entropy | Steam | 2 | 1 | 23 | 2.8 | `d6cce580f75cbbd6` | `abb7266f9208ddeb` |  |
| `uci/valid-0/3.1` | sampled softmax | Video_Games | 5 | 1 | 23 | 2.8 | `18dfb9e982d68020` | `62bd250b918b3dc6` |  |
| `uci/valid-2/3.1` | sampled softmax | Video_Games | 5 | 1 | 38 | 3.3 | `f63e4c7c11da5ac2` | `1d7e0d28c4a7bcf2` |  |
| `uci/test/3.1` | sampled softmax | Video_Games | 5 | 1 | 25 | 2.8 | `8919bb68ba816ad1` | `6f0fc1ecabc3fc46` | **test** |
| `uci/test/3.2` | sampled softmax | Video_Games | 5 | 2 | 65 | 3.7 | `8919bb68ba816ad1` | `554b6be88db3fb38` | **test** |
| `uci/test/3.3` | sampled softmax | Video_Games | 5 | 3 | 33 | 3.1 | `8919bb68ba816ad1` | `c757ecfc52114c27` | **test** |
| `cosmetics/valid-1/1.1` | full cross-entropy | Video_Games | 5 | 1 | 34 | 7.1 | `a1b085f6a20b8fd3` | `7e14a0bdddbdb262` |  |
| `cosmetics/valid-1/2.1` | full cross-entropy | Video_Games | 2 | 1 | 7 | 9.0 | `a1b085f6a20b8fd3` | `d4fb7df01a63daf5` |  |
| `cosmetics/valid-1/3.1` | sampled softmax | Video_Games | 5 | 1 | 11 | 9.1 | `a1b085f6a20b8fd3` | `6c951a1445b49272` |  |
| `cosmetics/valid-1/4.1` | sampled softmax | Video_Games | 2 | 1 | 7 | 11.2 | `a1b085f6a20b8fd3` | `065b14cc3de589eb` |  |
| `cosmetics/valid-1/5.1` | full cross-entropy | MovieLens-1M | 2 | 1 | 4 | 12.4 | `a1b085f6a20b8fd3` | `80539a2ba57e35fe` |  |
| `cosmetics/valid-1/6.1` | full cross-entropy | Steam | 2 | 1 | 5 | 10.0 | `a1b085f6a20b8fd3` | `05caaa75c9d3c98d` |  |
| `cosmetics/valid-0/1.1` | full cross-entropy | Video_Games | 5 | 1 | 12 | 6.0 | `179e4d18fe158721` | `2322a22f9a062d24` |  |
| `cosmetics/valid-2/1.1` | full cross-entropy | Video_Games | 5 | 1 | 40 | 6.8 | `e14b800c97958bb8` | `8c0a69d295c2a029` |  |
| `cosmetics/test/1.1` | full cross-entropy | Video_Games | 5 | 1 | 59 | 9.8 | `2e5535e6533a3a44` | `e123de97762fda7d` | **test** |
| `cosmetics/test/1.2` | full cross-entropy | Video_Games | 5 | 2 | 46 | 10.1 | `2e5535e6533a3a44` | `4bd57246a4365a3f` | **test** |
| `cosmetics/test/1.3` | full cross-entropy | Video_Games | 5 | 3 | 47 | 8.1 | `2e5535e6533a3a44` | `2f44df572ebc4ce0` | **test** |
| `electronics/valid-1/1.1` | full cross-entropy | Video_Games | 5 | 1 | 35 | 2.6 | `2f52bf11fa7131ad` | `d1c8a7eeda8016c0` |  |
| `electronics/valid-1/2.1` | full cross-entropy | Video_Games | 2 | 1 | 24 | 5.8 | `2f52bf11fa7131ad` | `6c4af5a80137a62a` |  |
| `electronics/valid-1/3.1` | sampled softmax | Video_Games | 5 | 1 | 18 | 3.0 | `2f52bf11fa7131ad` | `89739528aa674c77` |  |
| `electronics/valid-1/4.1` | sampled softmax | Video_Games | 2 | 1 | 12 | 7.3 | `2f52bf11fa7131ad` | `8a75c0dff1399609` |  |
| `electronics/valid-1/5.1` | full cross-entropy | MovieLens-1M | 2 | 1 | 8 | 6.4 | `2f52bf11fa7131ad` | `6520c489cd35eae8` |  |
| `electronics/valid-1/6.1` | full cross-entropy | Steam | 2 | 1 | 8 | 7.2 | `2f52bf11fa7131ad` | `6a75a03c1475e4e9` |  |
| `electronics/valid-0/3.1` | sampled softmax | Video_Games | 5 | 1 | 16 | 2.7 | `cf7c9efc8cf4a14a` | `9d70a9885f8e942f` |  |
| `electronics/valid-2/3.1` | sampled softmax | Video_Games | 5 | 1 | 18 | 3.1 | `920f9b8423ebe15b` | `0028a85cdf6acceb` |  |
| `electronics/test/3.1` | sampled softmax | Video_Games | 5 | 1 | 17 | 3.6 | `b4251a20e87d24ea` | `754d62da330103ae` | **test** |
| `electronics/test/3.2` | sampled softmax | Video_Games | 5 | 2 | 16 | 3.0 | `b4251a20e87d24ea` | `dd6578862bd20184` | **test** |
| `electronics/test/3.3` | sampled softmax | Video_Games | 5 | 3 | 13 | 3.3 | `b4251a20e87d24ea` | `49e0a39a2b31375a` | **test** |
