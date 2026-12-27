# The candidate for 0.6.0 on unread orders: registration

**A draft. Nothing in it is registered, and nothing that it names has been opened beyond [shape.md](../../bench-results/small-shops/shape.md) and [one-shop.md](../../bench-results/small-shops/one-shop.md).** It becomes the registration when a reader who took no part has checked it and the PM has given the word, and does not change after that. Amendments go, dated, to `candidate-060-amendments.md`, each pushed before the run that it governs. Behind it stand D245, D250 to D257, D259 to D266, D271 to D282 and D289 to D296.

## 1. Question

The candidate for 0.6.0 has three changes over 0.5.0. Do customers find more new items by the first, and buy more of the ten items by the other two, and does nobody get worse lists?

## 2. What changes

1. **The column of partners** (D252 to D257). A bundle says of each item with which 5 or 10 others it goes together most, over the whole history of every customer. A request adds this up over its history, a line counting half after 120 days, and the ranker of new items reads the sum. The weights of a customer's own items do not (D290).
2. **The repurchase share** (D245). A bundle says of each item how many of its customers bought it a second time, and the weights of a customer's own items read it.
3. **The general weights below 50** (D259). Where fewer than 50 customers of the newest orders bought an item again, the weights of the own items are drawn to the mean of what five shops taught, the share's among them. So they cannot go in without it.

**Each can be taken out byte for byte, and with all three out the bundle is 0.5.0's:** `PARTNERS` 0 leaves out the column (`test_without_partners_the_bundle_is_that_of_before`, [table](../../bench-results/partners/product.md)), `FEW_ARE_DRAWN` False the general weights and with them the share below 50, and `ENOUGH` `math.inf` besides the share everywhere (`test_a_small_shop_without_the_drawn_weights_is_0_5_0_s`, [table](../../bench-results/small-shops/few.md)). The general weights change no byte of a shop with 50 or more (`test_fifty_who_buy_again_keep_the_bundle`, [table](../../bench-results/small-shops/product.md)).

A customer without an order gets the same ten as from 0.5.0 (D289).

## 3. The steps

| Step | Lists | Compared | Decides |
|---|---|---|---|
| **W** | without `own` | at X5 alone, the column from 10 partners over the one from 5 | with which width all that follows is built |
| **A** | without `own`; with `"auto"` for harm alone | the candidate over 0.5.0; with `"auto"` the column alone over 0.5.0 | the column |
| **C** | `"own":"auto"` | the share and the general weights over the same bundle without them: beside the ranker with the column if A has taken it, and else beside 0.5.0's. **For harm alone the whole candidate over 0.5.0,** without the column if A has refused it | the share and the general weights |

- **Why W.** Over eleven read sets 5 partners find 4.7% more new items and 10 find 4.5%, but at X5 10 find more for certain (D257). **A most likely refuses 5** (section 7).
- **The width that W leaves out is judged nowhere,** also if the other fails A. W chooses on the orders on which A1 to A3 judge, so A1 lets a gain that is not there pass one time in 20 at the most.
- **All sets but X5 are asked with either width,** so that no part of the run waits for W (section 10). `table` counts the lines of A and C with W's width alone. The other's figures enter no line and change no rule, size or text.
- **What is to be expected.** The study chose way and width on the orders that it counts, so its gain flatters. X5 stood at +6.5% and +5.7% in two periods with 10 partners and at +1.4% and +4.1% with 5. With 10 six categories had +1.7% to +12.1%, and small shops -1.0% where 1 to 9 bought again to +1.6% from 50 on ([table](../../bench-results/small-shops/narrower.md)).

## 4. Orders

| Set | What it is | Terms | What is opened |
|---|---|---|---|
| **X5** | A supermarket chain's loyalty cards, 45,786,568 lines ([file and terms](../DECISIONS.md#d194-own-auto-on-a-supermarket-and-on-a-grocery-registered-before-its-run)) | None found, so figures alone are kept | Ten shops of about 20,000 customers: those whose ID has a SHA-256 that leaves 5 to 14 when divided by 20. The remainders 15 to 19 stay unread, and the table of customers is not read |
| **Iowa** | [Iowa Liquor Sales, 2024](https://catalog.data.gov/dataset/iowa-liquor-sales-2024): what liquor stores order from the state, 2,590,975 lines by its description | CC BY 4.0 | All of it. A customer is a store, an order what it orders on one day; a line of 0 bottles or fewer does not count |
| **`marketplace`** | [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), October 2019 to April 2020, purchases alone | "You can use this dataset for free. Just mention the source of it" | 744 small shops |
| **`megamarket`** | [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket), orders of a Russian marketplace from 2023-01-15 on, about four months | CC BY 4.0 | 730 small shops |
| **Four categories** | [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/data_processing/5core.html), 5-core, split by time: Grocery_and_Gourmet_Food, Sports_and_Outdoors, Pet_Supplies, Health_and_Household | None named (D011), so figures alone are kept | All three files of each |

| | Judged, 28 days each from | Small shops in each period, by their customers |
|---|---|---|
| X5, Iowa | the last 28 days of the file | |
| The categories | every other 28 days from the first event of the newest file on | |
| `marketplace` | 2020-02-01, 2020-02-29, 2020-03-28 | 84 of 400, 150 of 800, 14 of 3,200 |
| `megamarket` | 2023-03-20, 2023-04-17, the end of the file | 120 of 200, 225 of 800, 20 of 3,200 |

- **The categories were chosen by D146's rule once more,** without those read before (D291).
- Everything is built of the three years before a period.
- **The two marketplaces failed one of the four points of the shape's rule,** a count of shops (D262). The PM allowed them with other sizes when only their shape had been seen (D264).
- **Small shops.** A set's customers are parted at random among its periods, and in a period each stands in one shop at most, with all of their orders (`cut`, seed 60). A shop that `split.py` refuses is left out and counted.
- **What a customer of the two marketplaces buys on one UTC day is one order,** and an item counts once in it, since its lines have seconds of their own (D262).
- **`marketplace` is of the vendor of `cosmetics` and `electronics`,** which helped to make the general weights. They share no customer ([table](../../bench-results/small-shops/one-shop.md), D266, D277).
- Items get new IDs, and the lines of one moment an order, both drawn with seed 1. The downloads and what is made of them are deleted once the table is on origin.

## 5. Sides and measure

| Side | Builder and gateway | Asked |
|---|---|---|
| **0.5.0** | 12c7fd84644e. 5a81f93fe612, to be released as it, makes the same bundle and answers ([table](../../bench-results/small-shops/few.md)) | without `own`, `own` 5, `"auto"` |
| **The candidate** | the registered commit, whose product is 082d13da's, with `PARTNERS` 5 and 10 | without `own`; `"auto"`, at X5 with W's width alone |
| **The column alone** | the same with `FEW_ARE_DRAWN` False and `ENOUGH` `math.inf` | `"auto"` |
| **Without the column** | the same with `PARTNERS` 0 | without `own`, `own` 5, `"auto"` |

- README.md's Your own data builds each bundle: `--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365`, `-history-retention 8760h`. X5 and Iowa have three seeds of ALS, 1, 2 and 3, and a customer's right items are the mean of the three. A small shop has one, its number among the shops of its size, from 1, and the bundles of a category take the three in turn.
- **Asked for** is each customer who buys in the period and had bought before, once, at its start, `k` 10. X5's and Iowa's are asked for once more, without `own`, at their own first moment in it, when the gateway has every order before that. A small shop is asked for its own customers and for up to 1,000 others, who buy in the same period and stand in no shop. A category is asked before each event whose customer had one in the 365 days before.
- **Right** is each of the ten items that they buy in the period, or for a category the event's item, and new those of them that they never bought before.
- Each side's gateway is asked. In small shops `small_column.py`'s replay is counted, and its lists for the shop's own customers are held to the gateways'.
- **The change** is one side's right items over another's, less 1. Its interval is the 2.5th and 97.5th percentiles over 10,000 draws of the customers, or of each set's shops in a group of small ones. X5's ten shops are counted together. W, A and lines 19 to 23 compare two rankers, so at X5, Iowa and the categories their intervals have the luck of a ranker taught anew, as counted on read orders, by the root of the sum of squares. Lines 1 to 6 compare lists of one ranker, and each small shop has rankers of its own, so nothing is added there.
- **The groups of small shops** go by how many of the customers who teach bought an own item again in the newest file: 1 to 9, 10 to 49, 50 or more. A group's change is the mean of the two sets' changes. A set counts with three shops or more. If only one does, it decides alone.

## 6. The rule

The whole interval has to lie above what a line names. So a loss of that size is refused 39 times in 40, and one that cannot be told from it as well. A line without its customers or shops does not hold. Each line on a loss catches one as large as its size in 95 of 100 draws, and at the categories one of 3.6%.

**Step W.** X5, new items without `own`, at the start, 10 partners over 5: above **0**, and the column is made from 10. Else it is made from 5.

**Step A,** new items without `own`, in A13 to A18 all right items with `"auto"`, and in A19 to A23 new items with it:

| | On whom | The interval lies above |
|---|---|---|
| A1 | X5, at the start | **+1%** |
| A2 | X5, customers with one order before the period | -2% |
| A3 | X5, at the customers' own moment | **0** |
| A4 | Iowa | -5% |
| A5 | the mean of the four categories | **0** |
| A6 to A9 | each of them | -4% |
| A10; A11, A12 | small shops with 1 to 9; 10 to 49, 50 or more: others and own customers, weighing alike | -5%; -3% |
| A13, A14 | the column alone with `"auto"`: X5; Iowa | -0.5%; -2% |
| A15 to A17 | the same in small shops with 1 to 9; 10 to 49; 50 or more | -2% |
| A18 | the same at X5, customers with one order before the period | -2% |
| A19 | the same at X5, new items | -5% |
| A20 | the same at Iowa, new items | shown, and judges nothing |
| A21 to A23 | the same, new items: small shops with 1 to 9; 10 to 49; 50 or more | -5% |

**Step C,** `"auto"`:

| | On whom | Right items | The interval lies above |
|---|---|---|---|
| 1 | X5, all customers | all | **+0.5%** |
| 2, 3 | X5, one order before the period; several | all | -1%; -0.5% |
| 4 | X5 | new | -5% |
| 5, 6 | Iowa | all; new | -2%; -15% |
| 7, 8 | Small shops with 1 to 9: others; its own customers | all | **0** |
| 9 to 12 | 10 to 49: others; its own. 50 or more: others; its own | all | -2% |
| 13, 14, 15 | 1 to 9; 10 to 49; 50 or more: others and own customers, weighing alike | new | -5%. Or, where more are lost, -15%, if a second interval lies above 0: that of the right items more in all beyond two for each new one lost, in each set divided by the right new items without the change there, and then the mean of the two sets |

**Lines 19 to 30** ask what 2 to 6 and 9 to 15 do, in their order and with their sizes, of the whole candidate over 0.5.0. Of them 23, Iowa's new items, is shown and judges nothing.

**They and A18 to A23 were added on 2026-12-27, before any order here was opened, after a reader had made four candidates that every other line took and that lost with `"auto"` over 0.5.0:** 43% of the new items in small shops, 3.0% of all right ones in shops with 10 or more, 18% at X5's customers with one order, 31% of X5's new items. `"auto"` is what a shop asks for, and no line asked it of the whole candidate. The sizes are C's. [narrower.md](../../bench-results/small-shops/narrower.md) had been read by then: where 10 to 49 bought again, with 10 partners, others find 3.0% fewer new items by the column alone (-7.2% to -0.1%) and 6.5% fewer by the whole candidate (-9.9% to -3.8%).

**A20 and 23 were to ask for -15% and judge nothing since the draws were seen.** A change that does nothing passes either in two of three draws, so they cannot tell good from bad: a ranker taught anew moves these items by 5%, a standard deviation. With `"auto"` they are 2% of `uci`'s right ones, so that 15% of them are 0.3% of all, which A14 and 22 guard. X5 stands for the new items of large shops. This moves how often A holds from 39% to 73% and C from 47% to 98%.

| | Beside these | | If not |
|---|---|---|---|
| 16 | X5 and Iowa, without the column, first seed | every answer without `own`, with 5 and to a customer without an order is 0.5.0's, scores included | nothing is decided |
| 17 | X5's ten shops and Iowa, each seed | 50 or more customers who bought an item again teach the candidate's bundle | lines 1 to 4 and 19 to 21 do not hold, or 5, 6 and 22 |
| 18 | Small shops, their own customers | of each side's gateway's lists all but one in a thousand hold the items that are counted | nothing is decided |

| Size | Why |
|---|---|
| +1% and 0 at X5 in A | The column costs a table and some time. Neither is moved to let a width pass |
| +0.5% at X5 in C | Less does not pay for a bundle that an older gateway refuses |
| 1% and 2% at X5's customers with one order, 2% at Iowa and in small shops | What so many requests can tell |
| 5% at Iowa and 4% at a category in A | They stood at 2% and 3% before the luck of the rankers was counted, 1.0% and 1.1% (D293) |
| **5% at shops with 1 to 9 in A** | **Widened from 2% to 3% and then to 5% after a look at read orders** (D292). There 10 partners stand at -1.0%, or at -1.8% with each shop's own customers alike. A line at -4% would refuse that in 10% to 28% of the draws, this one in 2% to 7%. It lets a loss of 4% pass in 27% and one of 3% in 65%. A15 guards the same shops with `"auto"` |
| 3% at shops with 10 or more in A | It stood at 2%, by which the draws lost A too often if the change differs from set to set (D293). Lines 14 and 15 allow 5% |
| 5% of the new items, two for one | D240's and D247's. The general weights give places of new items to own ones: on read orders 11% of the right new ones where 1 to 9 bought again, for 4.4 more in all for each (D248) |
| **15% of Iowa's new items** | **Wide because of what read orders showed.** On `uci`, mostly traders too, new items are 2% of the right ones, and a line at -5% would refuse a change that does nothing in 46 of 100 draws. |

Shops where nobody who taught bought an item again are in no line; `split.py` refuses nearly all.

## 7. How often the rule is right

Of 1,000 registrations drawn from read orders, with as many customers and shops as here, every line of a step holds in ([table](../../bench-results/candidate-060/draws.md), D293):

| Change | A, 5 partners | A, 10 partners | C | A and C | the same, small shops differ by 2% |
|---|---|---|---|---|---|
| as on read orders, X5 as in the last 28 days; the 28 before | 4%; 74% | **39%; 39%** | **47%; 47%** | **32%; 32%** | 24%; 24% |
| half of it | 0%; 67% | 49%; 49% | 35%; 36% | 28%; 29% | 19%; 20% |

- **W takes 10 in every draw** as the orders were. With halved changes it takes the worse width in 36 of 1,000 from the earlier days.
- **Without A18 to A23 and 19 to 30** A held in 88%, C in 99% and both in 87%, and in 85%, 95% and 81% with halved changes. **Four of the 18 lines make the difference:** A20 and 23, on Iowa's new items, hold in 53% and 48%, A21 in 78%, and 28 in 62% with halved changes. The rest hold in 99% or more.
- **At Iowa a change that does nothing passes A20 and 23 in two of three draws.** New items are 2% of `uci`'s right ones with `"auto"`, and a ranker taught anew moves them by 5%, a standard deviation.
- A change that does nothing passes A's lines on a loss in 36% and C's in 60%. Those on a gain stop it.
- **The 2% are a standard deviation of the change of small shops' new items from set to set.** Read sources differ by 0.0% beyond chance, by 1.3% where 10 to 49 bought again.

## 8. What each outcome means

If an answer was degraded, a program ended with an error, a file could not be had, a part that begins anew finds something else than before, or line 16 or 18 does not hold, **nothing is decided at all,** and `table` names the line and no figure. An amendment says what was found before anything runs again. It may mend a program, and changes no rule, set, number of shops or seed. Else the first outcome that fits a step counts:

| Step | Outcome | 0.6.0 | `build.py` |
|---|---|---|---|
| A | Every line holds | **the column goes in,** with W's width | `PARTNERS` 5 or 10 |
| A | One does not | **it stays out** | `PARTNERS` 0 |
| C | Every line holds | **the share and the general weights go in** | |
| C | Lines 1 to 6, 11, 12, 15, 19 to 22, 26, 27 and 30 hold, and one on shops with fewer than 50 does not | **the share for shops with 50 or more.** Every other shop gets 0.5.0's weights | `FEW_ARE_DRAWN` False |
| C | Otherwise, also by line 17 | **neither** | `FEW_ARE_DRAWN` False, `ENOUGH` `math.inf` |

- **If A10 holds and its whole interval lies below 0 the column goes in all the same,** and CHANGELOG.md and README.md say how many new items fewer such shops find by it. Neither calls it harmless.
- **README.md, CHANGELOG.md and docs/RUNNING.md** give the change of what goes in with its interval for each set. None says which of the share and the general weights a gain comes from. For what stays out the line goes, and D245, D252 and D259 say why.
- **README.md keeps sending a small shop to a simple list first** until a group's own customers find more by what goes in than by list a, by an interval above 0. On read orders they found less where fewer than 50 bought again (D248).
- A wide interval fails a line as a loss does. There is one run, and no second rule.

## 9. Beside it, in no line of the rule

- **On the lists of A**, new items alone: **BM25** between items, by the best of 36 settings, 20 at the categories; **the simple way** of D252; and the **best sellers**. Each has the setting that the 28 days before take, asked in the same way (`partners.py`). At the customers' own moment BM25 and the simple way count anew each day. X5-5 chooses for all ten shops of X5.
- **On the lists of C**, bought items allowed: **lists a, b and c** of a customer's own items, then best sellers (D164), BM25 and the best sellers.
- 0.6.0 is to lie below the strongest of these at no shop. **The table names every place where one is ahead by an interval that leaves out 0, and README.md says it too.** On read orders BM25 was ahead at X5 of 5 partners by 2.5% to 3.8% in three of four places, and of 10 by 1.8% in one (D257).

## 10. Programs and their commit

All in `tools/bundle`: `candidate.py`, and what it imports, `build.py`, `split.py`, `uv.lock`; `cmd` and `internal` for the gateway. **The commit** is the one that takes the first line of this file away. `orders` refuses one that is not on origin or has other programs than stand here, and one at which this file is a draft.

**Four machines run four parts at once** (D296), each with 4 vCPUs and 16 GB:

| PART | Sets | Downloads | Hours | Memory; disk |
|---|---|---:|---:|---:|
| `x5` | X5's ten shops | 0.6 GB | 12-15 | 5; 10 GB |
| `small` | Iowa, both marketplaces | 16.5 GB and two files | 7-12 | 5; 10 GB |
| `health` | Health_and_Household, Sports_and_Outdoors | 0.2 GB | 12-13 | 14; 5 GB |
| `pet` | Pet_Supplies, Grocery_and_Gourmet_Food | 0.2 GB | 6-7 | 14; 5 GB |

```bash
git fetch --depth 1 origin 12c7fd84644ec4a5b14b4d08f46d5dabe72fdbe8
git worktree add OLD 12c7fd84644ec4a5b14b4d08f46d5dabe72fdbe8 && (cd OLD && go build -o bin/ ./cmd/gateway)
cd tools/bundle
uv run --locked --with pyarrow==22.0.0 python -I candidate.py orders WORK --part PART --registered COMMIT
uv run --locked python -I candidate.py ask WORK --old OLD --jobs 3
uv run --locked python -I candidate.py figures WORK ../../bench-results/candidate-060/PART.json.gz

# once, with the four files
uv run --locked python -I candidate.py table ../../bench-results/candidate-060/confirm.md ../../bench-results/candidate-060/{x5,small,health,pet}.json.gz
```

- **A part's file** holds its commit, the SHA-256 of its downloads, the times of its steps and figures, but no customer, item or order. `table` writes nothing unless each part is there once, whole, of one commit and with its own sets and files.
- **What is broken off without an error** goes on with the same command. After an error no step starts again (`stopped.txt` in WORK).
- **If a machine is lost with its WORK** its part begins anew, and the table says so. `figures` before the end writes the SHA-256 of each result so far, and with `--first` and the last such file the new machine must find the same.

**Rehearsed** on X5-0, `uci`, two read categories and 24 small shops, the downloads aside, [in one go](../../bench-results/candidate-060/rehearsal.md) and [in four parts](../../bench-results/candidate-060/rehearsal-in-parts.md), with the same figures (D295, D296). Lines 16 to 18 held.

## 11. What could go wrong without a message

| Error | How it would show |
|---|---|
| A judged day in a bundle, a weight or a rival's setting | The program ends: `test_no_side_learns_from_a_judged_day`, `test_nothing_of_the_judged_days_reaches_a_list`, `test_the_rivals_choose_on_the_days_before` |
| An order of a customer's own moment or a later one | `test_a_gateway_at_a_customer_s_moment_has_the_orders_until_then_alone` |
| A customer in two small shops, or among the others and in a shop | `test_no_customer_stands_in_two_small_shops` |
| X5's customers who were read, or are to stay unread | `test_orders_takes_the_files_of_its_part_and_no_other` |
| The lines of one order as several | `test_a_marketplace_s_day_is_one_order`. X5's receipt has one time, Iowa's a day |
| The wrong side, customers, set or seed counted | `test_the_column_is_judged_on_new_items_over_0_5_0`, `test_a_small_shop_s_change_is_the_candidate_s_over_0_5_0`, `test_the_line_on_new_items_is_d247_s_with_an_interval`, `test_a_full_shop_s_answers_are_counted_over_every_seed` |
| Another width than W takes, another ranker in C than A has left, or a release that is no side of the run | `test_step_w_counts_the_new_items_of_either_width_and_keeps_its_choice`, `test_the_width_that_step_w_leaves_out_is_gone_before_a_line_is_counted`, `test_every_form_is_the_one_that_its_side_judged` |
| A list that is counted and not served | Line 18; `test_a_small_shop_is_counted_on_the_lists_that_are_held_to_the_gateways` |
| A figure where nothing is decided, or a run that goes on after an error | `test_the_table_says_what_goes_in_or_nothing`, `test_an_error_ends_the_run_and_a_break_does_not` |
| A column of Iowa's file with another meaning than its name | It would not: the names are known from the header alone (D214) |

## 12. Limits

- **X5 is one supermarket in one file's last 28 days.** Its ten shops share the items and the weeks.
- **`marketplace`'s last two periods lie in the first weeks of the pandemic.**
- **A small shop here is a part of a large one.** An item of it has 0.3 to 2.1 orders, where a real shop of its size sells fewer items more often.
- Offline: a customer may have bought an item unshown.

**What favours the candidate:**

- The marketplaces have very many items, so a new one is hard to hit, and its place costs less than with a small range.
- **The change of the new items moves with the period.** By the share it was -8.7% and -2.3% in two periods of `cosmetics` where 1 to 9 bought again. If it moves by 2% from set to set, a loss of 5% passes A10 in 15% of the draws and lines 13 to 15 in 19% to 38%.

**Known before:** where 50 to 99 bought again, X5's small shops found 0.7% less by the share for others and 0.6% more for their own customers. Three other sources show none ([table](../../bench-results/small-shops/fifty.md), D274).
