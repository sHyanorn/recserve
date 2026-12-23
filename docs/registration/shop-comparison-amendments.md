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

## 2026-12-23: the six settings of the sequence model, and its time again

Written before any figure of any system had been read, and before any of these models was trained.

**The settings.** seqrec-lab's README names two losses to try, full cross-entropy first, and holds tuned settings from three datasets, of which it advises those of the dataset nearest in different items per customer. The six are the two losses with each of the three:

| | Loss (`--arms`) | Tuned on (`--settings`) |
|---|---|---|
| 1 | `sasrec-ce` | the dataset nearest to the set, as `seqrec compare` picks it, which is what the README advises |
| 2, 3 | `sasrec-ce` | the other two, in the order `ml-1m`, `steam`, `video-games` |
| 4 | `sasrec-ss` | the nearest |
| 5, 6 | `sasrec-ss` | the other two, in the same order |

For each, `seqrec compare --validation-only` with that loss, those settings and the seed finds the number of epochs on the train file of `split.py`, and `seqrec export-model` trains on all of that file and writes the export. What `compare` holds out for this are the last items of the train file's own customers. On the test period the chosen setting is compared and exported anew on that period's train file, with seeds 1, 2 and 3.

**What the model learns from.** seqrec-lab keeps customers with at least five different items and items with at least five such customers. Of the train files of the validation period that leaves:

| Set | Customers | Items | Different items per customer |
|---|---|---|---|
| `uci` | 4,582 of 4,870 | 3,718 of 4,217 | 74 |
| `cosmetics` | 33,975 of 58,298 | 17,812 of 34,259 | 15 |
| `electronics` | 8,265 of 129,757 | 3,740 of 16,265 | 8 |

The rest of the items have no vector, and a customer who bought only such items has none either: the counts and the best sellers answer. ALS learns from every customer and item. On `electronics` most of what the sequence model could add is therefore out of its reach, and a small difference there is to be expected. This belongs to the method as an owner would get it, and stays.

**Time**, in place of the table of the first amendment, which took all customers. A set needs 22 trainings: two for each of six settings and two checks, and six on the test period. At the times of seqrec-lab's README, taken for its nearest dataset of at least the set's size, that is at most 1 hour of an RTX 4090 for `uci`, 2.1 for `cosmetics` and 1 for `electronics`. On 4 CPUs, at its 40 minutes a training on one thread for 4,800 customers, it is about 3.5 hours for `uci` and 6.5 for `electronics`, and more than a day for `cosmetics`, whose catalog is larger too. Setting up a rented machine and copying have not been timed.

## 2026-12-23: what a second reader found in the program and the text

Written after a second reader had gone through the protocol and the program at 0bf4b26, and before any figure of any system had been read, on either period. No set, split, measure, setting or rule changes. Every answer made until then is deleted and made again.

**In the program**, each with a test that fails without it:

1. An export is refused unless it was trained on the train file it is used with: its `train_cutoff_ts` must be that file's last event, and each of its golden histories must be the history of a customer in the file. Until now an export of the validation period passed in the test period's place, where the item IDs are drawn anew and look the same. The command `test` checks all exports, and that every system has a chosen setting, before it opens the period.
2. Gorse's lists are deleted between loading and the start that is asked, for every setting. Gorse runs its pipeline every minute while the data go in, and lists of neighbours made from a part of them would have stood for settings 5 and 6, since Gorse makes a list anew only after 72 hours (`master/tasks.go` of 0.5.11). On `uci` loading takes 18 seconds, too short for it. The larger sets may take longer.
3. implicit's ALS with settings 1 and 6 weights a matrix of items by customers, as the library's tutorial does and section 6 says. The program had weighted customers by items.
4. The tables of the test period hold the chosen settings and recserve's setting 1 alone. One run of Gorse writes the lists of up to four settings, and the others would have been scored on the test period.
5. The one read. The log says `scored` once every figure is computed and before any is shown. A stop before that leaves the period unread, and the same command goes on. The program commits and pushes the log when it opens a set and before it shows a table, and refuses if the log on any branch of origin says `scored`. `choose` ends if an answer file is missing for one of a system's settings.

An answer file also names the program, the orders and the export it came from, as a hash, and the run ends if one that is there came from others.

**In the text:**

- Section 6, Gorse's settings 5 and 6: the 90 days decide who and what are neighbours. The lists then add up all purchases of a customer's neighbours (`user-to-user`), or the neighbours of the customer's latest 100 purchases of any age (`item-to-item`).
- Section 4, recserve: after its ranker, recserve picks the ten one by one, by 0.7 times the ranker's score, scaled to between 0 and 1 over the candidates, less 0.3 times the highest cosine to an item already picked (`mmr` in `internal/recommend/recommend.go`). The cosine is of the item vectors, the ones that the sequence model replaces, and an item without a vector is like none. So the model changes the answer in three places: which items its vectors find, the ranker's features from them, and this step.
- The amendment above on what is taken from the export said that for ALS the order of one time's events decides only which are among the last 50. It also decides the ranker's `last_item_cosine`, which reads the latest item, and `cooc_score`, which weighs the latest ten by their place. There the ranker of an ALS bundle learns with the items of an order by ID, as 0.3.0 builds it, and is served with them by event ID. Both orders are drawn at random, so this adds noise to ALS's side and says nothing of the basket.
- Section 8, "Not recommended" and "Undecided": if the interval of R lies above 1 with R at least 1.10 on one set, README.md names that set and what kind of shop it is beside the sentence, whichever of the two it is.
- Section 8, the table: README.md says beside it that Gorse had orders alone, and that its ranker learns from views without a purchase, which orders do not hold.
