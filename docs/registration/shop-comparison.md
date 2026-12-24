# recserve beside Gorse, implicit and a sequence model on shops' orders: registration

This file is committed and pushed before any system is scored on a test period, and does not change after that. Amendments are appended, dated, to `docs/registration/shop-comparison-amendments.md`, each pushed before the run it governs. The decisions behind it are D130 to D132. The program is `tools/bundle/shops.py` with `shops_systems.py`, `shops_bundle.py` and `shops_gorse.py`; `test_shops.py` tests it.

## 1. Question

A shop owner exports the orders, trains, compares and serves the best. Of the ten items shown to a customer, how many does the customer buy in the next four weeks? Should recserve tell the owner to train a sequence model with [seqrec-lab](https://github.com/sHyanorn/seqrec-lab) and serve it in place of its ALS vectors?

## 2. Data

Three sets of real orders, each downloaded without an account. The program checks each file's SHA-256.

| Set | What it is | Terms, read on 2026-12-23 |
|---|---|---|
| `uci`, [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (Chen, 2012, doi 10.24432/C5CG6D) | A British online shop for gifts, 2009-12-01 to 2011-12-09. Few customers, who come back often with large orders | "This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license." |
| `cosmetics`, purchases only, from [eCommerce Events History in Cosmetics Shop](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop) by [REES46](https://rees46.com) | A medium online shop for cosmetics, 2019-10-01 to 2020-02-29. Orders of several items, some repeat buyers. The file also holds views and carts, which are left out: a view is no order | No named licence. "You can use this dataset for free. Just mention the source of it" |
| `electronics`, [eCommerce purchase history from electronics store](https://www.kaggle.com/datasets/mkechinov/ecommerce-purchase-history-from-electronics-store) by [REES46](https://rees46.com) | A large online shop for appliances and electronics, 2020-01-05 to 2020-11-21. Mostly one item an order, and most customers order once | No named licence. "You can use this dataset for free. Just mention the source of it" |

Only sums are published. No row of the data enters the repository, nor any list from which a customer or an item could be told.

**Cleaning.** `uci`: both sheets as D093 cleans them, without cancellations, rows without a customer and stock codes of no product. A line in both sheets counts once. A purchase that was cancelled or sent back later stays, as an input and as an outcome, so an item that a customer returned counts as bought. The REES46 sets: rows without a customer are left out, which are 2,069,352 of the 2,633,521 of `electronics`, and there also 1,307 with a customer and a time in 1970. In all three a line that repeats another's customer, item and moment counts once, and quantities are not used. Times are taken as they are, as UTC.

**The order of lines.** Lines of one order have one time. The files list them in an order of their own, which may tell what went into a basket first, and in an earlier trial that order moved a method from below another to above it. A shop's export need not have it. So the lines of one moment are put in an order drawn with seed 1, and each item gets a new ID drawn with it, since stock codes put a range's items next to each other and several systems break ties by ID. Every system reads the same file. Section 7 gives the check of what this changes.

## 3. Split

One cut in time for all customers of a set. A period is the 28 days from its cut. The validation period ends where the test period begins.

| Set | Validation cut | Test cut | Lines, customers and items before the test cut | Buyers in the test period with several orders before it, one, none |
|---|---|---|---|---|
| `uci` | 2011-09-30 | 2011-10-28 | 681,844; 5,612; 4,589 | 1,221; 188; 184 |
| `cosmetics` | 2020-01-04 | 2020-02-01 | 1,044,221; 92,652; 38,403 | 4,345; 3,371; 17,347 |
| `electronics` | 2020-09-26 | 2020-10-24 | 472,810; 193,493; 19,551 | 4,568; 5,313; 39,941 |

- Cuts are at 00:00. A line at the cut's moment belongs to the period.
- A system is given one file, the lines before the cut. It holds all that is known: the customers, the items, the best sellers. No later line enters it, and settings are chosen on the validation period, whose inputs end 28 days earlier. The program checks this before each run and ends if a line is late or an answer names an item that nobody had bought before the cut. `test_shops.py` plants three faults in the split, and each must be caught.
- An order is a customer's lines of one moment. "Several orders" are two moments or more before the cut.

**Seen before.** The last 14 days of `uci`, from 2011-11-25, are in no period, because D093 and an earlier trial scored systems on them. D107 counted the hits of best sellers among customers without an earlier order on every week of `uci` from 2010-04-09 to 2011-12-02, this test period included, and published one sum over all 86 weeks. Nothing else has been scored on this test period. For this file the rows, customers, items and buyers of the three sets were counted, those of the table above in the test periods too, and on the validation periods the share of purchases that repeat an earlier one: 42% on `uci`, 12% on `cosmetics` and 7% on `electronics`, among customers with several orders. No system had been scored on any period.

## 4. Systems

Each gives ten items to every customer who buys in the period, asked for at the cut.

1. **recserve** 0.3.0 (commit ff56853): `split.py`, `build.py` and the gateway with the commands of README.md's Your own data, the stages' time budgets off, so that no answer depends on the machine. Its candidates come from ALS vectors, the counts of what is bought together and the best sellers, put in order by its ranker. An answer with anything in `degraded` ends the run.
2. **recserve with the sequence model.** The same bundle with the item vectors and the user encoder of an exported seqrec-lab model in place of ALS's; the counts, the best sellers and the ranker stay, and the ranker is trained again on these vectors (`shops_bundle.py`). The export does not exist yet. The model may use the oldest of the three files of `split.py` alone, for early stopping too, since the ranker learns its labels from the middle one: an export whose `train_cutoff_ts` is not before that file is refused.
3. **Gorse** 0.5.11, the latest release on 2026-12-23, with its own `config.toml`. Section 6 names each change.
4. **implicit** 0.7.3, twice: `BM25Recommender` and `AlternatingLeastSquares`, each fitted on the number of a customer's orders with an item. It is a library and leaves places empty; those, and a customer without orders, get the best sellers.
5. **The best sellers** of the 14 days before the cut, by the number of customers. Nothing to choose.

**Items bought before.** Each system is asked for ten items and told in its own way to leave out what the customer has: recserve leaves out the latest 500 events within 365 days, Gorse and implicit every purchase. None is asked for more and filtered afterwards, which gives other lists than the owner would see. A bought item that comes through takes its place and counts as wrong.

**Seeds.** ALS in recserve, the sequence model and implicit's ALS are trained with seeds 1, 2 and 3 on the test period. A customer's right items are averaged over the seeds. BM25 and the best sellers have no seed. Gorse takes none and runs once, since a run takes a large part of an hour or more; its figures hold the luck of one training. If a sequence model cannot be trained three times on a set, an amendment says so before the test period is opened.

## 5. Measure

- **Primary measure.** The number of right items among the ten: bought by the customer in the period and never before the cut. The mean is over customers, each counted once.
- **Primary contrast.** On customers with several orders, recserve with the sequence model against recserve with ALS, each with the setting chosen for it on validation: R, the ratio of their right items.
- **Interval.** The 2.5th and 97.5th percentiles over 10,000 draws of as many customers with replacement, seed 42, both systems on the same draw. It holds the luck of which customers came. It does not hold that of the training, for which R is also given for each seed, nor that of the four weeks, for which there are three sets.
- **By customer.** Several orders: what a history is worth, the group that decides. One order: what is left of it when the history is short. No order: nothing about the model, since both recserve rows answer with the same best sellers; it compares what each system shows a stranger.
- **Bought again.** A second table allows bought items and counts them when they are bought in the period: recserve with half of the places for the customer's own items (`own` 5), Gorse with `enable_replacement`, implicit without its filter, and the best sellers with all items. It uses the settings chosen above, describes, and decides nothing.

## 6. Settings

Each system has six settings, fixed here before any of them was scored. On the validation period each is run once, with seed 1, and the one with the most right items among customers with several orders is taken for the test period, set by set; of equals the lower number. The first is always the system's own default. `bench-results/shops/chosen.json` holds the choice.

| | recserve: factors, regularization, alpha | implicit BM25: K, K1, B | implicit ALS: factors, regularization, alpha |
|---|---|---|---|
| 1 | 64, 0.05, 1 (README.md's) | 20, 1.2, 0.75 (the library's) | 64, 0.05, 2, on BM25 weights with K1 100 and B 0.8 (the library's tutorial) |
| 2 | 64, 0.01, 10 | 50, 1.2, 0.75 | 100, 0.01, 1 (the class's) |
| 3 | 64, 0.01, 40 | 200, 1.2, 0.75 | 64, 0.01, 10 |
| 4 | 128, 0.01, 10 | 50, 100, 0.8 | 128, 0.01, 10 |
| 5 | 128, 0.01, 40 (Musical_Instruments, D058) | 200, 100, 0.8 | 64, 0.01, 40 |
| 6 | 256, 0.01, 100 (Video_Games, D058) | 200, 1.2, 0.2 | 128, 0.05, 2, weighted as 1 |

recserve with setting 1 is also a row of its own on the test period, whichever is chosen. The writer of this file chose settings 2 to 6 of every system. The six of the sequence model come with the export, the first being the export's default. An amendment names them before any of them is scored.

**Gorse.** The base is `config/config.toml` of the release, whose values its authors chose. The writer of this file made these changes, which orders without texts and without views make necessary:

- One kind of event, `purchase`, is both `positive_feedback_types` and `read_feedback_types`.
- The leaderboard `most_starred_weekly`, by stars of a week's new items, is `most_bought`, by customers who bought in the last 14 days. An item is new at its first purchase.
- `item-to-item` compares items by their customers (`users`) in place of embeddings of texts.
- `external`, a list of GitHub's trending repositories, is left out.
- `n_jobs` is 4, and `fit_period` a minute, so that one run of the pipeline follows the other. Neither changes a model.
- Postgres 16 holds the data and the lists, since Gorse's Redis store needs a module.

| | ranker | lists from | purchases used |
|---|---|---|---|
| 1 | `fm`, the template's | all five of the template | all |
| 2 | `none` | `collaborative` | all |
| 3 | `none` | `item-to-item` | all |
| 4 | `none` | `user-to-user` | all |
| 5 | `none` | `item-to-item` | those of the last 90 days (`positive_feedback_ttl`) |
| 6 | `none` | `user-to-user` | those of the last 90 days |

Without a ranker Gorse takes one list. Settings 2 to 6 fall back on `most_bought`, setting 1 on what the template names. Known from Gorse's documentation and source: its ranker learns from views that led to no purchase, and orders have none, so setting 1 trains it on purchases alone. A shop that also sends its views may get more from Gorse than this shows. Gorse also searches its matrix factorization's settings by itself, ten trials, which the template turns on. That stays on, beside the six, and helps settings 1 and 2.

Every time is moved so that the cut is the moment of loading, since Gorse reads its windows from the clock. All data go in over one connection. Gorse is asked only after its pipeline has run twice, the second time with what its search found and with new lists for everyone. Settings that need one kind of list wait for that list.

## 7. Checks on the validation period

They change no choice.

- The two sides of the primary contrast, each with its chosen setting, are run again with the order of lines and the item IDs drawn with seed 2. Their right items and R are reported beside those of seed 1.
- Every system with its chosen setting is run once with the file's own order and the shop's own IDs, which shows what section 2's change took from it or gave it.

## 8. Rules

A ratio of 1.10 is the line. A sequence model costs the owner a second system to install, a training that takes from an hour to a day or a rented graphics card, and an export for each new bundle; a gain below a tenth more right items does not pay for that. The figure is a judgement, made before any result, and stays.

- **Recommended** if on at least two sets the interval of R lies above 1 and R is at least 1.10, and on no set the interval lies below 1, neither among customers with several orders nor among those with one.
- **Not recommended** if on at least two sets the interval of R lies below 1.10.
- **Undecided** otherwise.

What README.md will say:

- Recommended: to train the sequence model and serve it with the counts, with R and its interval on each set, what the training cost and where there was no gain.
- Not recommended: that ALS stays the default, with the same figures, and that a sequence model was no better by enough on these shops.
- Undecided: that ALS stays the default, with the same figures, and which set pointed which way.
- In every case one table with a row for each system on each set: recserve as README.md sets it up, recserve with the chosen settings, the sequence model, Gorse, implicit's two and the best sellers. If Gorse, implicit or the best sellers have more right items than recserve and the interval of the difference excludes 0, the sentence beside the table says so and by how much.
- If on two sets recserve's chosen setting has more right items on the test period than setting 1, with an interval above 0, that is a reason to change README.md's own default, whatever the sequence model does. The change is then a decision of its own.

## 9. The test period

It is read once. `shops.py test` opens it, runs every system with its chosen setting on the three sets and writes all tables at the end. It refuses unless the commit it is given holds this file, its amendments, the chosen settings, the program and the gateway's source as they stand in the working copy, and is on a branch of the repository's origin. It adds a line to `bench-results/shops/test-reads.log` for each set it opens and one before it scores, and refuses once the log holds the latter. A run that stops before it scores goes on where it was, and the log shows it.

## 10. Time

Measured on this machine, 4 vCPUs of a cloud VM: a run of recserve on `uci` took 34 s, of implicit and the best sellers under 5 s. What each run took is in its file and is given with the results.

Estimated for the sequence model, from seqrec-lab's README (ba1c0ed): 4,800 customers take about 40 minutes a run on one CPU thread, and on an RTX 4090 a run takes 1.9 to 2.7 minutes for 6,040 users, 3.2 to 5.8 for 94,762 users and 25,612 items, and 14.3 to 16.5 for 281,210 users. A set needs 11 runs: six settings, two checks and three seeds. `uci`, with 5,612 customers, comes to 8 to 10 hours of one thread, 2 to 3 hours on 4 CPUs. The other two have 17 and 34 times the customers of `uci` and four to eight times its items, which is days on 4 CPUs. On that graphics card the three sets come to about 4 hours.

## 11. Limits

- A customer number of `uci` is often a wholesaler who buys for a shop of their own, so its figures speak of traders who order many lines, and little of people who buy for themselves.
- Offline: a customer may have bought these items without being shown them. Only an A/B test shows what a list changes.
- Four weeks of each shop, `cosmetics` in February and `electronics` in autumn. `cosmetics` has only four months of orders before its test period and `electronics` ten, so neither shows a year's season to any system.
- The items for sale are not known. All systems may show an item that was sold out.
- Orders alone. Gorse can use views, texts and images, and implicit nothing but the counts.

## 12. Commands

From `tools/bundle`, with WORK a directory outside the repository:

```bash
uv run --locked --with openpyxl==3.1.5 python shops.py prepare WORK uci valid    # downloads the set
uv run --locked python shops.py run WORK uci valid recserve --setting 1          # after make build; one command for a system and a set
uv run --locked python shops.py table WORK uci valid OUT.md
uv run --locked python shops.py test WORK OUT.md --protocol COMMIT --slots DIR    # the test period, once
```

Gorse needs the release's source, the binary built in it and a Postgres server:

```bash
curl -LO https://proxy.golang.org/github.com/gorse-io/gorse/@v/v0.5.11.zip    # SHA-256 ac25b4572e9a8df20d0c75d04e700b17de6bd25ed4322ec069e3f3de757387d1
unzip -q v0.5.11.zip && cd github.com/gorse-io/gorse@v0.5.11 && go build ./cmd/gorse-in-one
export GORSE=$PWD GORSE_POSTGRES=postgres://postgres@127.0.0.1:5433
```
