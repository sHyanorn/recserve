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

## 2026-12-23: the sequence model's six settings again, what was seen before, three runs of Gorse and a row for 0.4.0

Written before any sequence model was trained for these three sets but for dry runs of one epoch, which were not scored. The question, the measure, the groups, the line of 1.10, the three rules, the sets, the cuts and the primary contrast stay as registered. The validation figures of the other systems are known since 2026-12-23 17:29 UTC and stand in [bench-results/shops/validation.md](../../bench-results/shops/validation.md) (aeedcf5). The six settings below are in `shops_train.py` since 69bef86, pushed at 12:45 UTC of that day, before those figures and before the report of the trial below, which came at 12:59. No figure of the test period has been read here.

- **The six settings**, in place of the table above, with seqrec-lab at 02999530247b9be83b301520d573a097d9071be3. The threshold is `--core N` of `seqrec compare` and `seqrec export-model`: customers with at least N different items, items with at least N such customers, taken in turn until nothing changes.

| | Loss | Tuned on | N |
|---|---|---|---|
| 1 | full cross-entropy | Video_Games, seqrec-lab's default | 5 |
| 2 | full cross-entropy | Video_Games | 2 |
| 3 | sampled softmax | Video_Games | 5 |
| 4 | sampled softmax | Video_Games | 2 |
| 5 | full cross-entropy | MovieLens-1M | 2 |
| 6 | full cross-entropy | Steam | 2 |

  Reason: with N = 5 the model would learn from 8,265 of the 129,757 customers of `electronics` and have vectors for 3,740 of its 16,265 items, so the comparison would measure the threshold. With N = 2 it learns from 50,503 and has 10,150. The way of training is that of the first amendment, in which each row is predicted from the rows before it (`row` in seqrec-lab's D110).
- **The order of one order's lines.** The first amendment said that none of the three orders says anything about the basket. That holds for the basket and not for the model: with the lines of an order sorted by item ID the next line always has the higher ID, and `seqrec compare` at 8b550fc learned that and scored it. The version used here sorts the lines of one time by event ID, as the gateway does. `seqrec compare` holds out the last two orders of every customer with three or more and asks for an item of the next order, and with that it finds the number of epochs (its D106). `seqrec export-model` then trains on every line of the train file. No figure of this comparison came from it: `shops.py` asks for what a customer buys in the 28 days after the cut, whatever the order of the lines.
- **Corrected: part of `uci`'s test period had been scored before.** The registration says that nothing but D107's best sellers was scored on it. That is wrong. On 2026-12-23, about the time the registration was pushed (12:11 UTC), somebody who did not know this comparison tried `seqrec compare` on `uci` for about four hours. The report came at 12:59 UTC. Two files were scored, both up to the end of the data on 2011-12-09, so a part of what was held out lies in the test period from 2011-10-28 to 2011-11-25, and a part in the validation period. The measure is NDCG@10 and not this comparison's.
  - Half of the customers from 2011-09-01 on, 1,381 of them, the last two lines of each held out, which are mostly lines of one order: sampled softmax 0.1993, full cross-entropy 0.1938, binary cross-entropy 0.1812, transitions 0.1618, best sellers 0.0238, BM25 0.0846. With the lines of an order shuffled: full cross-entropy 0.0763, BM25 0.1025.
  - All customers from 2011-03 on, 1,610 of them, one item new to the customer held out of each of the last two orders, one seed: full cross-entropy 0.0193, binary cross-entropy 0.0123, BM25 0.0259, which is 34% above the first, interval -2% to +79%.
  - Not scored there: any version of recserve, ALS and Gorse, and so neither the primary contrast nor its ALS side.
  - No setting and no rule here was chosen by these figures. The way of training that they led seqrec-lab to try was not taken (below).
  - `uci` is run and reported as registered. A note beside its table says that sequence models and BM25 had been scored on a part of its test period. The conclusion follows the registered rule on the three sets, and a sentence of its own says what the rule gives on `cosmetics` and `electronics` alone.
- **Known before, on orders of `uci` that lie in no period here.**
  - Not registered, one seed, vector search alone without the counts, the ranker and the other candidates: on 905 customers with an order before, the share of right items among the ten was 0.0755 with recserve's ALS and 0.0676 with an exported SASRec with full cross-entropy, a ratio of 0.895. It was made on the sheet "Year 2009-2010", trained on the train file of `make split` and scored on its valid file (D110's correction at 99d6344), and the number of customers agrees. `make split` cuts that year at 2010-10-26 13:15 and 2010-11-17 15:21, the oldest file has the 3,861 customers and 3,936 items that seqrec-lab's D106 names, and exactly 905 of its customers buy an item new to them in the middle file. The outcomes so end on 2010-11-17, ten months before the validation cut of `uci`, and the orders behind them are inputs here.
  - After the trial above seqrec-lab tried three ways of training for the next order in place of the next row, on the orders of `uci` from 2009-12-01 to 2010-10-26, which lie in no period of this comparison ([D110](https://github.com/sHyanorn/seqrec-lab/blob/99d6344edf41c5992e0397836bb775fda88a1bf5/docs/DECISIONS.md), registered before the runs). By NDCG@10 on the customers' next order they came to -36.3%, -34.2% and +0.8% against today's way, the last with a 98.3% interval of -5.4% to +7.1%. None passed its rule, so the way of training stays.
  - On the same orders and with the same measure, reckoned after those results: ALS with recserve's settings 0.0412, BM25 0.0394, SASRec with full cross-entropy 0.0310, the mean of five seeds (D110, D111). ALS is 0.0101 above it, 95% interval 0.0056 to 0.0148. So it was known before a sequence model was trained for this comparison that on `uci` it will probably not beat ALS. The question, the measure, the three rules, the sets and the cuts stay as they were, and the comparison is run to its end and reported in every case.
- **Counted, not scored**, on 2026-12-23. To find which year the 905 customers above came from, the customers with an earlier order were counted for several splits of `uci`, five of them with windows that reach into the test period. Only their number was read. For seqrec-lab's D110 `make split` was run on both years. It printed the numbers of rows, customers and items and the share of items bought again in the newest tenth. No method was scored on them.
- **The tables of the validation period** hold every setting of every system on each set: the mean of right items by group with its interval, and by seed. No list of customers. On the validation period there is one seed.
- **A method that takes seconds** is in the comparison from the start: implicit's `BM25Recommender`, similar items by common customers, six settings. It took 1 to 5 s on `uci`, 27 to 51 s on `cosmetics` and 14 to 27 s on `electronics`, beside other work on the machine. README.md's table gives each system's time beside its figure, since a model that needs hours must beat it to be worth them.
- **recserve stays 0.3.0** (ff56853) on both sides of the primary contrast, as registered. On the validation period of `uci`, 121 customers with one order got 0.430 right items from it and 0.835 from implicit's ALS, a ratio of 0.51 (0.36 to 0.73). A change was found and tried for it on orders before the validation cuts, a user vector of length 1 and no rerank for diversity (D140 on the branch pm-rs-a1). On two Amazon categories, by a rule registered before (D141), it was not confirmed: -2.0% right items over both (-4.3% to +0.3%), and -7.2% (-11.0% to -3.6%) on Musical_Instruments. So what is measured here is the version without it, and nobody has run the change on a validation or a test period of this comparison.
- **A row for recserve 0.4.0** on the test period, with README.md's settings (setting 1) and seeds 1, 2 and 3 on each set. It describes, is no side of the primary contrast and enters none of the three rules, and it is reported however it comes out. The tables give its difference to 0.3.0 with the same settings.
  - It is commit a0093b9526e58a206baa19c9f986a43379a1d9f0, whose tree is 9d5adbcdb89845606254ebe223eb9eb7c8b2d014. On the main branch the same files stand under another commit number. The files count, so the release is what was measured if its tree is this one.
  - Why it needs a row: its lists are others than those of 0.3.0. Counted on the validation inputs with setting 1 and seed 1, without scoring:

    | Set | Customers | With another item among the ten | With the same ten in another order | Places with another item |
    |---|---:|---:|---:|---:|
    | `uci` | 1,058 | 149 | 397 | 158 of 10,580 |
    | `cosmetics` | 7,519 | 2,110 | 3,613 | 2,181 of 75,190 |
    | `electronics` | 8,089 | 293 | 1,087 | 321 of 80,890 |

  - All of it comes from the build, where the ranker learns from histories in the gateway's order (D121) and of the latest 500 events (D126). With both taken back the lists of all three sets are those of 0.3.0. On `uci` and `cosmetics` either version's gateway gave the same lists for the same bundle. This was not tried on `electronics`.
  - A stranger's ten are the same in both.
- **Gorse runs three times on the test period**, on each set, and a customer's right items are the mean of the three, as for the three seeds of recserve and implicit's ALS. Registered was one run. Gorse draws the graph in which it looks for neighbours at random at each start and has no seed to set. The same input run twice on `uci`'s validation period gave setting 6 0.4504 and 0.4194 right items among customers with several orders (validation.md).
  - The three runs have the same input and the setting chosen on the validation period, by its first run as registered. Each of the three is reported, and none is left out or picked.
  - A run that fails gives no answers. It is run again before anything is scored, as section 9 says for a stop, and the results say how often that happened and why.
  - The table with bought items allowed has one run of Gorse, and a line beside it says so.
  - It changes neither the primary contrast nor a rule.
- **Time** on an RTX 4090, one training at a time: 1.5 to 9.6 hours for the three sets, of which `uci` 0.3 to 0.7, `cosmetics` 0.7 to 4.6 and `electronics` 0.5 to 4.3. The seconds of an epoch for each customer are those of seqrec-lab's own runs on that card, and the numbers of epochs their fewest and most. The upper ends suppose that setting 5, which reads 200 items, is chosen on every set. Setting up the machine and copying are not in it.
- **Gorse's time.** Postgres counts Gorse's lists anew every 20 seconds while they are made (4971318). With old counts one list took twenty times as long. No list depends on it.

## 2026-12-23: a row for the candidate of 0.5.0

Written before the test period was opened and before the candidate was built for any of the three sets. All validation figures are known. The primary contrast, the three rules, the main table's other rows and the conclusion stay as registered, with recserve 0.3.0.

- **The row.** recserve at e1d94c56e49fe0fa0c75b4bb96fd4b9451c43534 (tree 760ea30de4945c15ee611ec1dc1feceab5909ef8), its build and its gateway, with README.md's settings (setting 1) and seeds 1, 2 and 3 on each set, as for the row of 0.4.0. It describes, is no side of the primary contrast and enters none of the three rules, and it is reported however it comes out. The tables give its difference to 0.3.0 with the same settings.
- **Why.** When this is published, 0.3.0 will be two versions old. The candidate gives the user vector the length 1, has no rerank for diversity and makes the bundle of every order once the ranker has learned (D140 and D145 on the branch pm-rs-a2). On two new Amazon categories, by a rule registered before (D146), it was confirmed: 28.9% more right items with bundles built every 28 days (26.1% to 31.7%). The amendment above says of D140 alone that it was not confirmed. That holds for D140 without D145.
- **What it had seen of the three sets.** Its choice used outcomes of `uci` up to 2011-09-29, of `electronics` up to 2020-09-25 and of `cosmetics` up to 2020-01-03, each before the validation cut (`bundle_age.py`, `short_histories.py`). There, with bundles built every 28 days, it had 21.7%, 2.7% and 3.3% more right items than 0.4.0 (D145). Those periods chose the change, so the figures flatter it. It was looked for because of a validation figure of `uci` (above).
- **What it is given.** The same three files as 0.3.0, which `split.py` cuts from the order lines before the test cut. Both gateways load all three. 0.3.0 makes its vectors from the oldest file alone and the candidate from all three, so both have seen the same lines, up to the same last one. `--cutoff` leaves out the newest file for a check on it and is not used, since the outcomes here lie after all three.

## 2026-12-23: what Gorse and implicit are given, said more exactly

Written before the test period was opened. It explains and changes nothing: no rule, setting, set or line of the program. A second reader of the program at 480f7b0 asked for both points.

- **Repeat purchases.** implicit is given how many of a customer's orders hold an item. Gorse is given each customer and item once, with the time of the last purchase and the value 1. Gorse keeps one row for a customer, an item and a kind of event, by the primary key of its feedback table (`storage/data/sql.go` of 0.5.11). Sent again, an event replaces the row or, by another call, adds its value to it and keeps the earlier time. The value is compared with a threshold, where a kind of event has one in the configuration, and no model of Gorse's reads it. So the number of orders could not have changed its models, and with the earlier time settings 5 and 6 would have lost purchases that lie within their 90 days.
- **Places that implicit leaves.** Of implicit's ten, for BM25 and ALS alike, only items with a score above 0 are shown. The best sellers of the last 14 days that the customer has not bought take the places left. Section 4 says that implicit leaves places empty and that best sellers get them. This says which places those are.
