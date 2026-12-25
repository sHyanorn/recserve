# The candidate for 0.6.0 on unread orders: registration

**A draft. Nothing in it is registered, and nothing that it names has been opened beyond [shape.md](../../bench-results/small-shops/shape.md).** It becomes the registration when a reader who took no part has checked it, section 3 is filled, and the PM has given the word. After that it does not change. Amendments are appended, dated, to `candidate-060-amendments.md` beside it, each pushed before the run that it governs. The decisions behind it are D245, D250 and D259 to D266.

## 1. Question

Do customers buy more of ten items picked by the candidate for 0.6.0 than of ten picked by 0.5.0, with `"own":"auto"`, and does nobody get worse lists?

## 2. What changes

1. **The repurchase share** (D245). A bundle says of each item how many of its customers bought it a second time, and the weights of a customer's own items read it.
2. **The general weights below 50** (D259). Where fewer than 50 customers of the newest orders bought an item again, the weights of the own items are drawn to the mean of what five shops taught. They hold a weight for the share, so they cannot go in without it. Every other shop's bundle is the same byte for byte.

## 3. Place for the change of rs-a13

> To be filled: better candidates among items that are new to the customer.
>
> - What changes, in one sentence, and its decision
> - Its lines for the rule in section 6, with whom, which interval and the size from which a loss counts. They need answers without `own`, on X5, Iowa and the small shops
> - Which lines above and below it takes away: the change gives other answers without `own` and with a number, so line 12 goes, and the share's lines on X5 and Iowa then judge both changes together
> - Its sizes against the luck of a build. A ranker that is taught anew moves a shop's right items by 0.19% to 0.72% from one draw to the next (D221), and a mean over three seeds by 0.6 times that. The share and the general weights leave the ranker as it is, so nothing below allows for it
> - A new run of `candidate.py draws` with its lines, since each further line can refuse a change that harms nobody

## 4. Orders

| Set | What it is | Terms | What is opened |
|---|---|---|---|
| **X5** | A supermarket chain's loyalty cards, 45,786,568 lines ([file and terms](../DECISIONS.md#d194-own-auto-on-a-supermarket-and-on-a-grocery-registered-before-its-run)) | None found, so figures alone are kept and the lines are deleted | Ten shops of about 20,000 customers: those whose ID has a SHA-256 that leaves 5 to 14 when divided by 20. The remainders 15 to 19 stay unread, and the table of customers is not read |
| **Iowa** | [Iowa Liquor Sales, 2024](https://catalog.data.gov/dataset/iowa-liquor-sales-2024): what liquor stores order from the state, 2,590,975 lines by its description | CC BY 4.0 | All of it. A customer is a store, an order what it orders on one day; a line of 0 bottles or fewer does not count |
| **`marketplace`** | [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), October 2019 to April 2020, purchases alone | "You can use this dataset for free. Just mention the source of it" | 396 small shops |
| **`megamarket`** | [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket), orders of a Russian marketplace from 2023-01-15 on, about four months | CC BY 4.0 | 384 small shops |

- **The last two failed one of the four points of the shape's rule,** a count of shops at sizes chosen beforehand (D262). The PM allowed them with other sizes after their shape had been seen and nothing else (D264).
- **Small shops.** A set's customers are parted at random among its judged periods, and in a period each stands in one shop at most, with all of their orders. `marketplace`: 84 shops of 400 customers and 48 of 800 in each of three periods. `megamarket`: 120 of 200 and 72 of 800 in each of two. The customers are drawn with the seeds 60 and 60, the period and the shop, as `cut` in `candidate.py` has it. A shop that `split.py` refuses is left out and counted, since it gets no bundle.
- **A customer's day is one order.** All that a customer of the last two sets buys on one UTC day has the moment of the first of it, and an item counts once in it, since their files give the lines of one order seconds of their own (D262). X5's times are those of the receipts. **The product does not do this:** its split, builder and gateway take a customer, an item and a time as one purchase, so a shop's own export has to give all lines of an order one time (D263).
- **`marketplace` is no shop that was read.** It is of the vendor of `cosmetics` and `electronics`, whose orders helped to make the general weights. It has no customer in common with either and 164 of `cosmetics`' 36,434 item numbers. `electronics` has IDs of another kind, so the seconds of the purchases were compared: they meet as often as by chance, 40.5% where the same seconds a week or two off give 40.3% to 41.1% (D266, [table](../../bench-results/small-shops/one-shop.md)).
- **How many shops.** The draws of section 7 ask for 125 of each set in each group. By [the shape](../../bench-results/small-shops/shape.md) of 12 shops of each size, `marketplace` should give about 170 with 1 to 9 and 160 with 10 to 49, and `megamarket` 180 and 140. Fewer than 125 would not change the rule. It would make it refuse a harmless change more often, and the table says how many there were.
- The items get new IDs, and the lines of one moment an order, both drawn with seed 1.
- Only sums are published. The downloads and all that is made of them are deleted once the table is on origin.

**Judged days.** X5 and Iowa: the last 28 days of the file. `marketplace`: 28 days each from 2020-02-01, 2020-02-29 and 2020-03-28. `megamarket`: 28 days each from 2023-03-20 and 2023-04-17, the end of the file. Everything is built of the three years before a period. What a rival has to choose it chooses on the 28 days before.

## 5. Sides and measure

- **0.5.0**: builder and gateway of its tag. Until there is one, 12c7fd84644e, which it is made of (D245).
- **The candidate**: builder and gateway of the registered commit.
- **The candidate without the general weights**: the builder of 4c061005d0b3, for the lines that ask what these weights change.

README.md's Your own data builds each bundle: `--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365`, `-history-retention 8760h`. Full shops have three seeds of ALS, 1, 2 and 3, and a customer's right items are the mean of the three; a small shop has one, its number among the shops of its size, from 1.

Each customer who buys in the period and had bought before is asked for once, at its first moment, `k` 10. **Right** is each of the ten items that they buy in the period. An answer with anything in `degraded` ends the run.

- Full shops are asked through each side's own gateway: with `"own":"auto"`, with `own` 5 and without `own`.
- Small shops are asked for their own customers and for up to 1,000 others, who buy in the same period and stand in no shop. Both are counted by the replay that D247 used, on the shop's own bundle. For the shop's own customers the gateway answers too, and its lists must be those that are counted.
- The change is the right items of one side over the other's, less 1, with the 2.5th and 97.5th percentiles over 10,000 draws: of the customers in a full shop, and of the shops of each set in a group of small ones, whose change is the mean of the two sets'.
- **The general weights stay as the product has them.** They come from the lines of `electronics` and `cosmetics` as they are, though these repeat items within a day (D263). With a customer's day as one order the mean of the five differs by 0.27 in the weight of the times bought, 1.98, by 0.10 in one other and by 0.03 or less in the rest, and the small shops that were read find within 0.1% as much with either ([table](../../bench-results/small-shops/days.md)).
- **The groups of small shops** go by how many of the customers who teach bought an own item again in the newest file: 1 to 9, and 10 to 49. A set counts in a group with three shops or more.

## 6. The rule

**The candidate goes in if every line holds.** A loss counts from the size that its line names: the whole interval has to lie above that loss, so a harm of that size is refused 39 times in 40, and one that cannot be told from it is refused as well. A line without its customers or shops does not hold.

| | What is counted | On whom | The line | A loss counts from |
|---|---|---|---|---|
| 1 | Right items, the candidate over 0.5.0 | X5, all customers | the interval lies above **+0.5%** | a gain of 0.5% is asked for |
| 2 | the same | X5, customers with one order | above -1.0% | **1.0%** |
| 3 | the same | X5, several orders | above -0.5% | **0.5%** |
| 4 | the same | Iowa, all | above -2% | **2%** |
| 5 | Right items new to the customer, over 0.5.0 | X5 | above -5% | **5%** |
| 6 | Right items, with the general weights over without | 1 to 9, others | above **0** | a gain is asked for |
| 7 | the same | 1 to 9, its own customers | above **0** | a gain is asked for |
| 8 | the same | 10 to 49, others | above -2% | **2%** |
| 9 | the same | 10 to 49, its own | above -2% | **2%** |
| 10 | Right items new to the customer, with over without | 1 to 9, and 10 to 49, each a line; others and own customers alike | above -5%; or, where more are lost, two right items more in all for each one, by an interval above 0 | **5%** |
| 11 | Files of the bundle, with over without | each of X5's ten shops and Iowa with the first seed, and each small shop with 50 or more, if there are any | none differs in a byte | one byte |
| 12 | Answers without `own`, and with 5 | X5 and Iowa | every one is 0.5.0's, item by item, scores included | one answer |
| 13 | The gateway's lists in the small shops | their own customers | all but one in a thousand hold the items that are counted | that one |

**Why these sizes.**

- *0.5% at X5.* The luck of one build moves a shop's right items by 0.19% to 0.72% (D221), so no shop could notice less. As a gain, less than that would not pay for a bundle that an older gateway refuses.
- *1% for X5's customers with one order, 2% for Iowa.* They have fewer requests, and this is what these can tell. With 1% Iowa's line would refuse a change that does nothing one time in four ([the first draws](../../bench-results/small-shops/draws-first.md)).
- *5% of the new items.* D240 and D247 had it. They are what `"auto"` has over a simple list. D247's exchange of two right items for one stays, since the general weights give places to own items by design: they lost 11% of the right new ones on read orders where 1 to 9 bought again, and found 4.4 more in all for each (D248). D247 judged the means, and here the intervals have to hold.
- *2% in small shops with 10 to 49.* The change is to help there too, and on read orders it did, by 3% to 5% (D248). A loss of 2% would be half of that in the other direction, and so many shops can tell it.
- *Iowa's new items have no line.* On `uci`, whose customers are mostly traders too, they are 2% of the right items, so 5% of them is one right item in about 330 requests. A line on them refused a change that does nothing in 46 of 100 draws. The table shows them.
- D247 asked that no interval lie wholly below 0 and named no size. Four lay below by 0.008% to 0.064%, which is one right item in 2,600 requests, and refused the change.

**Shops where nobody who taught bought an item again are in no line.** `split.py` refuses them, since it wants 20 customers who came back ([counts](../../bench-results/small-shops/draws.md)).

## 7. How often the rule is right

Counted by `candidate.py draws` on orders that were read before ([table](../../bench-results/small-shops/draws.md)): 1,000 registrations of as many customers and shops as this one has. The right items with the change are scaled so that it is worth nothing, or loses a size, and their scatter from customer to customer and from shop to shop stays.

- **A change that harms nobody passes lines 2 to 5 and 8 to 10 together in 98.0% of the draws.** Lines 11 to 13 ask whether the programs do what they say, and have no luck in them.
- **The change as it was on the read orders passes lines 1 to 10 together in 99.9%.**
- **A change that loses the size of a line is caught by that line in 96.8% or more.** One that loses half of it passes a line in 55% to 100% of the draws: such a loss is smaller than what the rule is to stop.
- A change without any effect gets through a line that asks for a gain above 0 in 2.9% and 3.2%, and through line 1 in none.
- The lines on all right items need 20 to 100 small shops of each set in a group, and those on the new items 125.

What stands in for the unread orders: X5's remainders 0 to 4 for 5 to 14, `uci` with 1,500 requests for Iowa, whose number of stores nobody here has read, and the read small shops of `electronics` and `cosmetics`, with as few of their own customers as the new ones will have. If Iowa has fewer than 1,500 stores that order in the 28 days, its line refuses a harmless change more often.

## 8. What each outcome means

| Outcome | 0.6.0 | README.md, CHANGELOG.md and docs/RUNNING.md |
|---|---|---|
| Every line holds | The share and the general weights go in | The gain at X5 and the change at Iowa with their intervals, in place of the figures of D241, which flatter. For small shops the gain over 0.5.0 in the two groups, and beside it list a's figure |
| Lines 1 to 5 and 12 hold, one of 6 to 10 does not | The share alone: `ENOUGH` is 0, and a shop where nobody bought again has no `own.npy`, as in 0.5.0 | The line on small shops goes. The advice to start with a simple list stays. No line judges the share alone in small shops, where read orders had it at -1.2% (-3.8% to +0.6%) with fewer than ten such customers (D214). The table shows it, and the PM decides on it |
| One of lines 1 to 5 does not hold | Neither: the general weights hold a weight for the share. 0.6.0 weighs own items as 0.5.0 does | Both lines go. The table is published, and D245 and D259 say that they were refused |
| Line 11, 12 or 13 does not hold | Nothing is decided: the program or the product has an error | No figure is published. An amendment says what was found before anything runs again |

- **The advice to a small shop does not depend on the outcome.** On read orders the general weights found 11% to 13% less than list a where 1 to 9 customers bought again, and 2% to 3% less where 10 to 49 did (D248). If it does so here, README.md keeps sending such shops to a simple list first, whatever the rule says, with the new figure. If the candidate is above list a for a shop's own customers in a group, by an interval above 0, the advice can go for that group.
- A line that fails because its interval is too wide, and one that fails by a loss, have the same outcome. The table says which it was.
- There is one run, one candidate and no second rule after it. If section 3's change fails alone, its own lines say what becomes of it.

## 9. Beside it, in no line of the rule

For X5 and Iowa, and for the small shops' own customers, on the same requests:

- **Lists a, b and c** of a customer's own items, then best sellers (D164, `own_lists.py`). c takes its half-life and its power on the 28 days before.
- **BM25** between items with bought items allowed, by the setting of 36 that has the most right items on the 28 days before: the comparison's six and the 30 of `own_lists.py`'s `WIDER`. X5's ten shops are one supermarket, so X5-5 chooses for all ten.
- **Best sellers**, the same for everybody, of the number of days that has the most right items on the 28 days before: 3, 7, 14 or 28, and further out while the shortest or the longest is taken.
- For small shops the candidate over 0.5.0, which has neither change.

If a list has more right items than the candidate and the interval leaves out 0, README.md says so beside the candidate's figure.

## 10. Programs and their commit

All in `tools/bundle`: `candidate.py`, which holds the rule in `LINES`, with `build.py`, `split.py`, `general_row.py`, `small_shops.py`, `own_auto.py`, `own_lists.py`, `shape.py`, `shops.py`, `shops_systems.py`, `again.py`, `bundle_age.py`, `short_histories.py`, `own.py`, `fresh.py` and `uv.lock`; `cmd` and `internal` for the gateway. `test_candidate.py` tests the rule, the cutting and the draws.

**The commit** is the one that fills section 3 and takes the first line of this file away. It is on origin before anything is downloaded, and `--registered` names it. `candidate.py orders` refuses a commit that is not on origin, one whose programs, builder or gateway are not those that stand here, and one at which this file still says that it is a draft (`test_a_draft_is_not_run`, `test_a_run_that_is_not_registered_downloads_nothing`). WORK and the table name it.

```bash
git worktree add OLD 12c7fd84644ec4a5b14b4d08f46d5dabe72fdbe8 && (cd OLD && go build -o bin/ ./cmd/gateway)
git worktree add BEFORE 4c061005d0b3f62db2062c8bca240a922055600d && (cd BEFORE && go build -o bin/ ./cmd/gateway)
cd tools/bundle
uv run --locked --with pyarrow==22.0.0 python -I candidate.py orders WORK --registered COMMIT
uv run --locked python -I candidate.py ask WORK --old OLD --before BEFORE --jobs 3
uv run --locked python -I candidate.py table WORK ../../bench-results/candidate-060/confirm.md
```

A WORK that another commit has made is refused. A run that stops goes on where it was, and that is reported.

**Rehearsed** from end to end on orders that were read, X5-0, `uci` and 20 small shops ([table](../../bench-results/candidate-060/rehearsal.md)): every answer without `own` and with 5 was 0.5.0's, the general weights changed no file of a full shop, and each list of the gateway in the small shops was the one that is counted. It decides nothing.

**What it takes,** by the rehearsal on 4 vCPUs beside other work: 10 to 16 minutes for a shop of X5 and a seed, 7 to 20 s for a small shop, and 29 minutes for X5-5 to choose among BM25's settings. Three at a time the run comes to about four hours. It reads 16.5 GB of `marketplace` as a stream and keeps none of it, and needs 25 GB of disk.

## 11. What could go wrong without a message

| Error | How it would show |
|---|---|
| A judged day in what a bundle, a weight or a rival's setting is made of | Other purchases on the judged days change nothing but what is right: `test_what_is_bought_in_the_period_changes_only_what_is_right` for the weights and list c, `test_the_rivals_choose_on_the_days_before` for BM25 and the best sellers |
| A customer in two small shops, or among the others and in a shop | `test_no_customer_stands_in_two_small_shops` |
| X5's customers who were read, or those who are to stay unread | `FULL` names 5 to 14, `test_a_run_that_is_not_registered_downloads_nothing` holds them apart from 0 to 4. `own_auto.py`, which the studies use, takes no remainder but 0 to 4 |
| The lines of one order as several purchases | A customer's day is one order in the two marketplaces (`test_what_a_customer_buys_on_a_day_is_one_order`). X5 gives a receipt one time, and Iowa's times are days |
| A list that is counted and not served | The gateway answers for each small shop's own customers, and the run does not hold if more than one list in a thousand has other items |
| A column of Iowa's file with another meaning than its name | The names are known from the header alone (D214). `candidate.py` ends if one is missing, and an amendment then says what was changed before a line is counted |
| A side built of another commit | `ask` ends if a tree is not at its commit or holds a change |
| Files of a rehearsal taken for the run's | `made-of.json` names the commit, and `table` says at its head which it was |

## 12. Limits

- **X5 is one supermarket in the last 28 days of one file.** Its ten shops share the items and the weeks. A gain there says little of another year.
- **`marketplace`'s last two periods, from 2020-02-29 to 2020-04-24, lie in the first weeks of the pandemic.** The table gives each set apart, and by period nothing is decided.
- **A small shop here is a small part of a large one**: it has a marketplace's range, and an item of it has 0.3 to 1.6 orders where a real shop of its size sells fewer items more often.
- Iowa's customers are stores that restock, and say little of people who buy for themselves.
- Offline: a customer may have bought an item without being shown it. Only a test with customers shows what a list changes.
