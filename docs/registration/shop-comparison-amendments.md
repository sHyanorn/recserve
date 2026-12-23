# Amendments to the registration of the comparison on shops' orders

To [shop-comparison.md](shop-comparison.md), each pushed before the run it governs. The registration was pushed at b3c78cc.

## 2026-12-23: the export's command, the order within one order, and the time it needs

Written before any figure of any system had been read, on either period. No rule, measure, set or setting changes.

- **The export** of section 4, point 2, comes from `seqrec export-model`, which is being written. It reads the train file of `split.py` alone, and `--seed N` gives the seed.
- **Items of one order.** They have one time, and each program puts them in an order of its own. The gateway sorts a customer's events of one time by event ID, a hash of the customer, the item and the time, and `seqrec export-model` does the same, so the model is trained on the order it will be served. `split.py` and `build.py` sort them by item ID, so the ranker is trained with histories in that order, for ALS and for the sequence model alike. `seqrec compare` takes the order of the file, which here is that of the item IDs. Since the IDs are drawn (section 2), none of the three orders says anything about the basket. A sequence model reads the order and ALS's user vector does not, so what the difference between the ranker's training and the service costs falls on the sequence model alone.
- **Time**, in place of section 10's estimate. New figures come from seqrec-lab's own timing of a step on made-up data of 100,000 customers and 40,000 items, 256 dimensions, with the number of epochs of its study; on other data they may be several times off. On 4 CPUs one export takes 2 to 5 hours, and one training of `seqrec compare` 8 hours with full cross-entropy, 15 with sampled softmax and 8 with binary cross-entropy. On an RTX 4090 one training with full cross-entropy takes 3.2 to 3.7 minutes. A set needs 11 exports: six settings, two checks and three seeds.

| Set | On 4 CPUs | On an RTX 4090 |
|---|---|---|
| `uci`, 5,612 customers | 2 to 3 hours | under half an hour |
| `cosmetics`, 92,652 customers, 38,403 items | 22 to 55 hours | about 40 minutes |
| `electronics`, 193,493 customers, 19,551 items | 22 to 55 hours or more, with twice the customers | about 80 minutes, taking twice the time for twice the customers |

The figures for the graphics card leave out setting up the machine and copying the data and the exports, which have not been timed. `uci` can be trained on CPUs. The other two need the graphics card, about two hours of training on it.

## 2026-12-23: what is taken from the export, now that its first version is there

Written before any figure of any system had been read. The contract is docs/EXPORT.md of seqrec-lab at 8b550fc. No rule, measure, set or setting changes.

- **History.** For the sequence model `shops_bundle.py` trains the ranker on histories with the events of one time by event ID, in place of `build.py`'s order by item ID, so that the ranker learns from the user vectors that the gateway will compute. This takes back what the amendment above says of a difference that falls on the sequence model. ALS's user vector is a sum over the last 50 events, so there the order decides only which lines of one order are among the 50, and its bundles stay as 0.3.0 builds them.
- **Items the model does not know**, those outside its 5-core, have no vector and are found by the counts and the best sellers alone. They are taken out of a history before the encoder reads it, which its contract does as well.
- **A dry run** of the whole path: a model trained for one epoch on the train file of `uci`'s validation period, exported, built into a bundle and served answered all 1,058 customers and the stranger in full, the stranger with the same ten items as recserve with ALS. Its answers are kept apart and were not scored.
