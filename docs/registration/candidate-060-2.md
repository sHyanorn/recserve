# The candidate for 0.6.0 on unread orders: second registration

**This is [candidate-060.md](candidate-060.md) without Iowa,** whose server refuses a program's download. The run of the first registration judged nothing, and made no answer before it was stopped ([amendments](candidate-060-amendments.md), D339). The PM decided on 2026-12-27 to leave Iowa out, when no part had a result. A reader had proposed that a person download the public file with a browser. That needs somebody at a computer, and nobody could say when, so the run does not wait for it. Every rule, set, number of shops, seed, size and line that is left is the first one's.

Nobody has opened what it names beyond [shape.md](../../bench-results/small-shops/shape.md) and [one-shop.md](../../bench-results/small-shops/one-shop.md). Behind it stand D245, D250 to D257, D259 to D266, D271 to D282, D289 to D296 and D339.

## 1. Question

The candidate for 0.6.0 has three changes over 0.5.0. Do customers find more new items by the first, and buy more of the ten items by the other two, and does nobody get worse lists?

## 2. What changes

1. **The column of partners** (D252 to D257). A bundle says of each item with which 5 or 10 others it goes together most, over the whole history of every customer. A request adds this up over its history, a line counting half after 120 days, and the ranker of new items reads the sum. The weights of a customer's own items do not (D290).
2. **The repurchase share** (D245). A bundle says of each item how many of its customers bought it a second time, and the weights of a customer's own items read it.
3. **The general weights below 50** (D259). Where fewer than 50 customers of the newest orders bought an item again, the weights of the own items are drawn to the mean of what five shops taught, the share's among them. So they cannot go in without it.

**Each can be taken out byte for byte, and with all three out the bundle is 0.5.0's:** by `PARTNERS` 0 the column (`test_without_partners_the_bundle_is_that_of_before`, [table](../../bench-results/partners/product.md)), by `FEW_ARE_DRAWN` False the general weights and the share below 50, and by `ENOUGH` `math.inf` the share everywhere (`test_a_small_shop_without_the_drawn_weights_is_0_5_0_s`, [table](../../bench-results/small-shops/few.md)). The general weights change no byte of a shop with 50 or more (`test_fifty_who_buy_again_keep_the_bundle`, [table](../../bench-results/small-shops/product.md)).

A customer without an order gets the same ten as from 0.5.0 (D289).

## 3. The steps

| Step | Lists | Compared | Decides |
|---|---|---|---|
| **W** | without `own` | at X5 alone, the column from 10 partners over the one from 5 | the width |
| **A** | without `own`; with `"auto"` for harm alone | the candidate over 0.5.0; with `"auto"` the column alone over 0.5.0 | the column |
| **C** | `"own":"auto"` | the share and the general weights over the same bundle without them: beside the ranker with the column if A has taken it, and else beside 0.5.0's. For harm alone the whole candidate over 0.5.0, without the column if A has refused it | the share and the general weights |

- **Why W.** Over eleven read sets 5 partners find 4.7% more new items and 10 find 4.5%, but at X5 10 find more for certain: 6.5% and 5.7% in two periods, where 5 find 1.4% and 4.1% (D257). The study chose way and width on these very orders, which flatters.
- **The width that W leaves out is judged nowhere,** also if the other fails A. W chooses on the orders on which A1 to A3 judge, so A1 lets a gain that is not there pass one time in 20 at the most. The other sets are asked with both, so that no part of the run waits for W. What is left out enters no line and changes no rule, size or text.

## 4. Orders

| Set | What it is | Terms | What is opened |
|---|---|---|---|
| **X5** | A supermarket chain's loyalty cards, 45,786,568 lines ([file and terms](../DECISIONS.md#d194-own-auto-on-a-supermarket-and-on-a-grocery-registered-before-its-run)) | None found, so figures alone are kept | Ten shops of about 20,000 customers: those whose ID has a SHA-256 that leaves 5 to 14 when divided by 20. 15 to 19 and the table of customers stay unread |
| **`marketplace`** | [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), October 2019 to April 2020, purchases alone | "You can use this dataset for free. Just mention the source of it" | 744 small shops |
| **`megamarket`** | [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket), orders of a Russian marketplace from 2023-01-15 on, about four months | CC BY 4.0 | 730 small shops |
| **Four categories** | [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/data_processing/5core.html), 5-core, split by time: Grocery_and_Gourmet_Food, Sports_and_Outdoors, Pet_Supplies, Health_and_Household | None named (D011), so figures alone are kept | All three files of each |

| | Judged, 28 days each from | Small shops in each period, by their customers |
|---|---|---|
| X5 | the last 28 days of the file | |
| The categories | every other 28 days from the first event of the newest file on | |
| `marketplace` | 2020-02-01, 2020-02-29, 2020-03-28 | 84 of 400, 150 of 800, 14 of 3,200 |
| `megamarket` | 2023-03-20, 2023-04-17, the end of the file | 120 of 200, 225 of 800, 20 of 3,200 |

- **The categories were chosen by D146's rule once more,** without those read before (D291).
- Everything is built of the three years before a period.
- **The two marketplaces failed one of the four points of the shape's rule,** a count of shops (D262). The PM allowed them with other sizes when only their shape had been seen (D264).
- **Small shops.** A set's customers are parted at random among its periods, and in a period each stands in one shop at most, with all of their orders (`cut`, seed 60). A shop that `split.py` refuses is left out and counted.
- **What a customer of the two marketplaces buys on one UTC day is one order,** and an item counts once in it, since its lines have seconds of their own (D262).
- **`marketplace` is of the vendor of `cosmetics` and `electronics`,** which helped to make the general weights. They share no customer ([table](../../bench-results/small-shops/one-shop.md), D266, D277).
- Items get new IDs, and the lines of one moment an order, both drawn with seed 1. The downloads and what is made of them go once the table is on origin.

## 5. Sides and measure

| Side | Builder and gateway | Asked |
|---|---|---|
| **0.5.0** | 12c7fd84644e. 03446768f5c0, to be released as 0.5.0, makes the same gateway and the same bundles to the byte (D296) | without `own`, `own` 5, `"auto"` |
| **The candidate** | the registered commit, whose product is 082d13da's, with `PARTNERS` 5 and 10 | without `own`; `"auto"`, at X5 with W's width alone |
| **The column alone** | the same with `FEW_ARE_DRAWN` False and `ENOUGH` `math.inf` | `"auto"` |
| **Without the column** | the same with `PARTNERS` 0 | without `own`, `own` 5, `"auto"` |

- README.md's Your own data builds each bundle: `--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365`, `-history-retention 8760h`. X5 has three seeds of ALS, 1, 2 and 3, and a customer's right items are the mean of the three. A small shop has one, its number among the shops of its size, from 1, and the bundles of a category take the three in turn.
- **Asked for** is each customer who buys in the period and had bought before, once, at its start, `k` 10. X5's are asked for once more, without `own`, at their own first moment in it, when the gateway has every order before that. A small shop is asked for its own customers and for up to 1,000 others, who buy in the same period and stand in no shop. A category is asked before each event whose customer had one in the 365 days before.
- **Right** is each of the ten items that they buy in the period, or for a category the event's item, and new those of them that they never bought before.
- Each side's gateway is asked. In small shops `small_column.py`'s replay is counted, and its lists for the shop's own customers are held to the gateways'.
- **The change** is one side's right items over another's, less 1. Its interval is the 2.5th and 97.5th percentiles over 10,000 draws of the customers, or of each set's shops in a group of small ones. X5's ten shops are counted together. Where the sides have two rankers, in W, A and 19 to 21, the interval at X5 and the categories has the luck of a ranker taught anew too, by the root of the sum of squares, as counted on read orders. Nothing is added to 1 to 4, which have one, nor in small shops, where each has its own.
- **The groups of small shops** go by how many of the customers who teach bought an own item again in the newest file: 1 to 9, 10 to 49, 50 or more. A group's change is the mean of the two sets' changes. A set counts with three shops or more. If only one does, it decides alone.

## 6. The rule

The whole interval has to lie above what a line names. So a loss of that size is refused 39 times in 40, and one that cannot be told from it as well. A line without its customers or shops fails. Each line on a loss catches one as large as its size in 95 of 100 draws, at the categories one of 3.6%, but 4 in 76 to 89, since the seeds move new items in C too.

**The numbers are those of the first registration. A4, A14, A20, 5, 6, 22 and 23 were Iowa's and are empty.**

**Steps W and A,** new items without `own`, in A13 to A18 all right items with `"auto"`, and in A19 to A23 new items with it. If W does not hold the column is made from 5. The luck is a standard deviation:

| | On whom | The interval lies above | Luck |
|---|---|---:|---:|
| W | X5, at the start, 10 partners over 5 | **0** | 0.2% |
| A1, A2, A3 | X5: at the start; one order before the period; at the customers' own moment | **+1%**; -2%; **0** | 0.2% |
| A5 | the mean of the four categories | **0** | 0.55% |
| A6 to A9 | each of the categories | -4% | 1.1% |
| A10, A11, A12 | small shops with 1 to 9; 10 to 49; 50 or more, others and own customers weighing alike | -5%; -3%; -3% | |
| A13 | the column alone with `"auto"`: X5 | -0.5% | 0.01% |
| A15, A16, A17 | the same in small shops with 1 to 9; 10 to 49; 50 or more | -2% | |
| A18, A19 | the same at X5: one order before the period; new items | -2%; -5% | 0.1%; 0.5% |
| A21, A22, A23 | the same, new items in small shops with 1 to 9; 10 to 49; 50 or more | -5% | |

**Step C,** all right items with `"auto"`, or the new ones where it says so:

| | On whom | The interval lies above | Luck |
|---|---|---:|---:|
| 1, 2, 3 | X5: all customers; one order before the period; several | **+0.5%**; -1%; -0.5% | |
| 4 | X5, new items | -5% | |
| 7, 8 | small shops with 1 to 9: others; its own customers | **0** | |
| 9, 10 | 10 to 49: others; its own | -2% | |
| 11, 12 | 50 or more: others; its own | -2% | |
| 13, 14, 15 | new items in small shops with 1 to 9; 10 to 49; 50 or more, others and own customers weighing alike | -5%, or above -15% where two are won for one | |
| 19 to 21 | as 2; 3; 4 | | 0.1%; 0.02%; 0.5% |
| 24 to 30 | as 9; 10; 11; 12; 13; 14; 15 | | |

**Two won for one:** new items may lose more than 5%, and less than 15%, if a second interval lies above 0: that of the right items more in all beyond two for each new one lost, in each set divided by the right new items without the change there, and then the mean of the two sets.

**19 to 30 ask it of the whole candidate over 0.5.0. They and A18 to A23 were added on 2026-12-27, before any order here was opened.** A reader had made four candidates that every other line took and that lost with `"auto"`, which a shop asks for, over 0.5.0: 43% of small shops' new items, 3.0% of all right ones in shops with 10 or more, 18% at X5's customers with one order, 31% of X5's new items (D293). The sizes are C's. [narrower.md](../../bench-results/small-shops/narrower.md) had been read: where 10 to 49 bought again others find, with 10 partners, 3.0% fewer new items by the column alone and 6.5% fewer by the whole candidate.

| | Beside these | | If not |
|---|---|---|---|
| 16 | X5, without the column, first seed | every answer without `own`, with 5 and to a customer without an order is 0.5.0's, scores included | nothing is decided |
| 17 | X5's ten shops, each seed | 50 or more customers who bought an item again teach the candidate's bundle | lines 1 to 4 and 19 to 21 do not hold |
| 18 | Small shops, their own customers | of each side's gateway's lists all but one in a thousand hold the items that are counted | nothing is decided |

| Size | Why |
|---|---|
| +1% and 0 at X5 in A, +0.5% in C | Less does not pay for a table and some time, or for a bundle that an older gateway refuses |
| 1% and 2% at X5's customers with one order, 2% in small shops | What so many requests can tell |
| 4% at a category in A | It stood at 3% before the luck of the rankers was counted (D293) |
| **5% at shops with 1 to 9 in A** | **Widened from 2% to 3% and then to 5% after a look at read orders** (D292), where 10 partners stand at -1.0%. It lets a loss of 4% pass in 27% of the draws and one of 3% in 65%. A15 and A21 guard the same shops with `"auto"` |
| 3% at shops with 10 or more in A | It stood at 2%, which lost A too often where sets differ (D293) |
| 5% of the new items, two for one | D240's and D247's. On read orders the general weights cost 11% of the right new items where 1 to 9 bought again, for 4.4 more in all for each (D248) |

Shops where nobody who taught bought an item again are in no line; `split.py` refuses nearly all.

## 7. How often the rule is right

Of 1,000 registrations drawn from read orders, with as many customers and shops as here, every line of a step holds in ([table](../../bench-results/candidate-060/draws-2.md), D293, D339):

| Change | A, 5 partners | A, 10 partners | C | A and C | the same, small shops differ by 2% |
|---|---|---|---|---|---|
| as on read orders, X5 as in the last 28 days; the 28 before | 5%; 99% | **75%; 75%** | **99%; 99%** | **74%; 74%** | 58%; 58% |
| half of it | 0%; 94% | 83%; 83% | 61%; 62% | 54%; 55% | 39%; 39% |

- **Iowa could only refuse a change, so without it one goes in more easily.** With Iowa's seven lines both held in 72%, and in 52% with halved changes. A reader's own draws give 70% with them and 73% without, and 51% and 55%.
- **W takes 10 in every draw,** but with halved changes in 964 of 1,000 from the earlier days.
- **Without A18 to A23 and 19 to 30** both hold in 90%, and in 84% with halved changes. A21 costs most and holds in 78%. With halved changes it is 28, in 62%.
- A change that does nothing passes A's lines on a loss in 54% and C's in 91%, with Iowa's in 51% and 89%, and fails those on a gain.
- **The 2% are a standard deviation,** for small shops' new items. Read sources differ by 0.0% beyond chance, by 1.3% where 10 to 49 bought again.

## 8. What each outcome means

**Once it is registered this file does not change.** Amendments go, dated, to `candidate-060-2-amendments.md`, each pushed before the run that it governs.

If an answer was degraded, a program ended with an error, a file cannot be had at all, a part that begins anew finds something else than before, or line 16 or 18 does not hold, **nothing is decided at all,** and `table` names the line and no figure. An amendment says what was found before anything runs again. It may mend a program, and changes no rule, set, number of shops or seed. **Once any part has a result, no new registration may take a set away either.** A process that SIGKILL ended, as the kernel does where memory is out, is no error: the run was broken off and goes on. Nor is a download that broke off, which the same command takes again. Else the first outcome that fits a step counts:

| Step | Outcome | 0.6.0 | `build.py` |
|---|---|---|---|
| A | Every line holds | **the column goes in,** with W's width | `PARTNERS` 5 or 10 |
| A | One does not | **it stays out** | `PARTNERS` 0 |
| C | Every line holds | **the share and the general weights go in** | |
| C | Lines 1 to 4, 11, 12, 15, 19 to 21, 26, 27 and 30 hold, and one on shops with fewer than 50 does not | **the share for shops with 50 or more.** Every other shop gets 0.5.0's weights | `FEW_ARE_DRAWN` False |
| C | Otherwise, also by line 17 | **neither** | `FEW_ARE_DRAWN` False, `ENOUGH` `math.inf` |

- **If A10, one of A18 to A23 or one of 19 to 30 holds and its whole interval lies below 0 the change goes in all the same,** and CHANGELOG.md and README.md say how many items fewer are found by it. Neither calls it harmless.
- **README.md, CHANGELOG.md and docs/RUNNING.md** give the change of what goes in with its interval for each set. None says which of the share and the general weights a gain comes from. For what stays out the line goes, and D245, D252 and D259 say why.
- **CHANGELOG.md and README.md say too that no line judged the change in a shop whose customers are traders themselves,** as a wholesaler's are.
- **README.md keeps sending a small shop to a simple list first** until a group's own customers find more by what goes in than by list a, by an interval above 0.
- There is one run, and no second rule.

## 9. Beside it, in no line of the rule

- **On the lists of A**, new items alone: **BM25** between items, by the best of 36 settings, 20 at the categories; **the simple way** of D252; and the **best sellers**. Each has the setting that the 28 days before take, asked in the same way. At the customers' own moment BM25 and the simple way count anew each day. X5-5 chooses for X5.
- **On the lists of C**, bought items allowed: **lists a, b and c** of a customer's own items, then best sellers (D164), BM25 and the best sellers.
- That 0.6.0 lies below the strongest of these at no shop is an aim. Nothing goes in or stays out by it. **The table names every place where one is ahead for certain, and README.md says it too.** On read orders BM25 was ahead at X5 of 5 partners by 2.5% to 3.8% in three of four places, and of 10 by 1.8% in one (D257).

## 10. Programs and their commit

**The commit** is the one that takes the line on the draft away. It holds `candidate.py`, the builder and the gateway, and `orders` refuses one that is not on origin, has other programs, or has this file as a draft.

**Four machines run four parts** (D296), each with 4 vCPUs and 16 GB. **`small` goes first: the other three begin when its `orders` has ended,** and all of its files are there. If a file still cannot be had while the parts run, all of them stop, their results are deleted unseen, and nothing is decided (section 8).

| PART | Sets | Downloads | Hours | Memory; disk |
|---|---|---:|---:|---:|
| `x5` | X5's ten shops | 0.6 GB | 12-15 | 5; 10 GB |
| `small` | both marketplaces | 19.1 GB | 5-8 | 5; 10 GB |
| `health` | Health_and_Household, Sports_and_Outdoors | 0.2 GB | 12-13 | 14; 5 GB |
| `pet` | Pet_Supplies, Grocery_and_Gourmet_Food | 0.2 GB | 6-7 | 14; 5 GB |

```bash
OLD=/home/user/old WORK=/home/user/work COMMIT=... PART=...  # absolute paths outside the repository
git fetch --depth 1 origin 12c7fd84644ec4a5b14b4d08f46d5dabe72fdbe8
git fetch --depth 50 origin pm-rs-a17:refs/remotes/origin/pm-rs-a17 && git checkout $COMMIT
git worktree add $OLD 12c7fd84644ec4a5b14b4d08f46d5dabe72fdbe8 && (cd $OLD && go build -o bin/ ./cmd/gateway)
cd tools/bundle
setsid nohup sh -c "uv run --locked --with pyarrow==22.0.0 python -I candidate.py orders $WORK --part $PART --registered $COMMIT &&
    uv run --locked python -I candidate.py ask $WORK --old $OLD --jobs 3 &&
    uv run --locked python -I candidate.py figures $WORK ../../bench-results/candidate-060/$PART.json.gz" > $WORK.log 2>&1 &

# once, with the four files
uv run --locked python -I candidate.py table ../../bench-results/candidate-060/confirm.md ../../bench-results/candidate-060/{x5,small,health,pet}.json.gz
```

- **Every part begins in a new WORK.** `orders` refuses one of another commit.
- **A part's file** holds its commit, the SHA-256 of its downloads, its steps' times and figures, but no customer, item or order. `table` writes nothing unless each part is there once, whole, of one commit and with its own sets and files.
- **What is broken off, or ended by SIGKILL,** goes on with the same command, and loses what was under way: a period of Health_and_Household is kept once it is whole, after an hour or two. Where memory kills it again and again the PM is told. Where `orders` or `ask` still runs in WORK, a second one ends at once.
- **Every other error of `ask`,** another signal among them, is written to `stopped.txt` in WORK where it happens, and no step starts again.
- **If a machine is lost with its WORK** its part begins anew. `figures` may run beside `ask`, and writes the SHA-256 of each result so far to a new file. With `--first` and the last such file the new machine must find the same, and the table says which part that was.

**Rehearsed** on X5-0, `uci`, two read categories and 24 small shops, the downloads aside, [in one go](../../bench-results/candidate-060/rehearsal.md) and [in four parts](../../bench-results/candidate-060/rehearsal-in-parts.md), with the same figures (D295, D296), and `small` [once more without Iowa's place](../../bench-results/candidate-060/rehearsal-2.md) (D339).

## 11. What could go wrong without a message

| Error | How it would show |
|---|---|
| A judged day in a bundle, a weight or a rival's setting | The program ends: `test_no_side_learns_from_a_judged_day`, `test_nothing_of_the_judged_days_reaches_a_list`, `test_the_rivals_choose_on_the_days_before` |
| An order of a customer's own moment or a later one | `test_a_gateway_at_a_customer_s_moment_has_the_orders_until_then_alone` |
| A customer in two small shops, or among the others and in a shop | `test_no_customer_stands_in_two_small_shops` |
| X5's customers who were read, or are to stay unread | `test_orders_takes_the_files_of_its_part_and_no_other` |
| The lines of one order as several | `test_a_marketplace_s_day_is_one_order`. X5's receipt has one time |
| The wrong side, customers, set or seed counted | `test_the_column_is_judged_on_new_items_over_0_5_0`, `test_a_small_shop_s_change_is_the_candidate_s_over_0_5_0`, `test_the_line_on_new_items_is_d247_s_with_an_interval`, `test_a_full_shop_s_answers_are_counted_over_every_seed` |
| Another width than W takes, another ranker in C than A has left, or a release that is no side of the run | `test_step_w_counts_the_new_items_of_either_width_and_keeps_its_choice`, `test_the_width_that_step_w_leaves_out_is_gone_before_a_line_is_counted`, `test_every_form_is_the_one_that_its_side_judged` |
| A list that is counted and not served | Line 18; `test_a_small_shop_is_counted_on_the_lists_that_are_held_to_the_gateways` |
| A line, a size or a luck that is not registered | `test_the_program_has_the_lines_of_the_registration` |
| A figure where nothing is decided, or a run that goes on after an error | `test_the_table_says_what_goes_in_or_nothing`, `test_an_error_ends_the_run_and_a_break_does_not` |

## 12. Limits

- **X5 is one supermarket in one file's last 28 days.** Its shops share items and weeks.
- **No orders of traders are judged.** Iowa was to be the one unread set of them, what liquor stores order from the state. `uci` alone was read. So neither README.md nor CHANGELOG.md can call the change confirmed for a shop that sells to them. Iowa stays unread. If its file can be had properly one day it is asked the same, and the answer is written down either way.
- `marketplace`'s last two periods lie early in the pandemic.
- **A small shop here is a part of a large one.** Its items have 0.3 to 2.1 orders each, where a real shop of its size sells fewer items more often.
- Offline: a customer may have bought an item unshown.

**What favours the candidate:**

- **Iowa could only refuse a change:** every line of its own was on a loss, and 16 and 17 asked it too. Without it a change goes in more easily (section 7).
- The marketplaces have very many items, so a new one is hard to hit and its place costs little.
- **The change of the new items moves with the period.** By the share it was -8.7% and -2.3% in two periods of `cosmetics` where 1 to 9 bought again. If it moves by 2% from set to set, a loss of 5% passes A10 in 17% of the draws, and A21 to A23, 13 to 15 and 28 to 30 in 12% to 39%.

**Known before:** where 50 to 99 bought again, X5's small shops found 0.7% less by the share for others and 0.6% more for their own customers. Three other sources show none ([table](../../bench-results/small-shops/fifty.md), D274).
