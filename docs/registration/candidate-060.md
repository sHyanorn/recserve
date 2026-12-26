# The candidate for 0.6.0 on unread orders: registration

**A draft. Nothing in it is registered, and nothing that it names has been opened beyond [shape.md](../../bench-results/small-shops/shape.md) and [one-shop.md](../../bench-results/small-shops/one-shop.md).** It becomes the registration when section 3 is filled, a reader who took no part has checked it, and the PM has given the word. After that it does not change. Amendments are appended, dated, to `candidate-060-amendments.md` beside it, each pushed before the run that it governs. Behind it stand D245, D250, D259 to D266 and D271 to D282.

## 1. Question

Do customers buy more of ten items picked by the candidate for 0.6.0 than of ten picked by 0.5.0, with `"own":"auto"`, and does nobody get worse lists? Every line below is the candidate over 0.5.0.

## 2. What changes

1. **The repurchase share** (D245). A bundle says of each item how many of its customers bought it a second time, and the weights of a customer's own items read it.
2. **The general weights below 50** (D259). Where fewer than 50 customers of the newest orders bought an item again, the weights of the own items are drawn to the mean of what five shops taught. They hold a weight for the share, so they cannot go in without it.

**Shown on read shops, before the registration:**

| | Test | Table |
|---|---|---|
| The general weights change no byte of a shop with 50 or more | `test_fifty_who_buy_again_keep_the_bundle` | [product.md](../../bench-results/small-shops/product.md), four full shops, one of X5 |
| A second form is built for an outcome of section 8: with `FEW_ARE_DRAWN` False in `build.py` a shop with fewer than 50 gets 0.5.0's bundle, byte for byte, and one with 50 the share | `test_a_small_shop_without_the_drawn_weights_is_0_5_0_s` | [few.md](../../bench-results/small-shops/few.md), twelve small shops, one with 49 and one with 50 |
| With `ENOUGH` `math.inf` besides, every shop gets 0.5.0's bundle, byte for byte | the same | few.md, the same shops and one of X5 |

## 3. Place for the change of rs-a13

> To be filled: better candidates among items that are new to the customer.
>
> - What changes, in one sentence, and its decision
> - Its lines, added to `LINES`, and what their failure takes out, added to `outcome` and to section 8
> - Which lines it takes away: it gives other answers without `own` and with a number, so line 16 goes, and lines 1 to 6 then judge both changes together
> - Its sizes against the luck of a build. A ranker that is taught anew moves a shop's right items by 0.19% to 0.72% from one draw to the next (D221), and a mean over three seeds by 0.6 times that. The changes of section 2 leave the ranker as it is, so nothing below allows for it
> - `candidate.py draws` once more with its lines

## 4. Orders

| Set | What it is | Terms | What is opened |
|---|---|---|---|
| **X5** | A supermarket chain's loyalty cards, 45,786,568 lines ([file and terms](../DECISIONS.md#d194-own-auto-on-a-supermarket-and-on-a-grocery-registered-before-its-run)) | None found, so figures alone are kept and the lines are deleted | Ten shops of about 20,000 customers: those whose ID has a SHA-256 that leaves 5 to 14 when divided by 20. The remainders 15 to 19 stay unread, and the table of customers is not read |
| **Iowa** | [Iowa Liquor Sales, 2024](https://catalog.data.gov/dataset/iowa-liquor-sales-2024): what liquor stores order from the state, 2,590,975 lines by its description | CC BY 4.0 | All of it. A customer is a store, an order what it orders on one day; a line of 0 bottles or fewer does not count |
| **`marketplace`** | [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) by [REES46](https://rees46.com), October 2019 to April 2020, purchases alone | "You can use this dataset for free. Just mention the source of it" | 744 small shops |
| **`megamarket`** | [MegaMarket](https://www.kaggle.com/datasets/alexxl/megamarket), orders of a Russian marketplace from 2023-01-15 on, about four months | CC BY 4.0 | 730 small shops |

| | Judged, 28 days each from | Small shops in each period, by their customers |
|---|---|---|
| X5, Iowa | the last 28 days of the file | |
| `marketplace` | 2020-02-01, 2020-02-29, 2020-03-28 | 84 of 400, 150 of 800, 14 of 3,200 |
| `megamarket` | 2023-03-20, 2023-04-17, the end of the file | 120 of 200, 225 of 800, 20 of 3,200 |

- Everything is built of the three years before a period. What a rival has to choose it chooses on the 28 days before.
- **The two marketplaces failed one of the four points of the shape's rule,** a count of shops at sizes chosen beforehand (D262). The PM allowed them with other sizes when nothing but their shape had been seen (D264).
- **Small shops.** A set's customers are parted at random among its periods, and in a period each stands in one shop at most, with all of their orders (`cut`, seed 60). A shop that `split.py` refuses is left out and counted, since it gets no bundle.
- **What a customer of the two marketplaces buys on one UTC day is one order,** and an item counts once in it, since their files give the lines of one order seconds of their own (D262). The product does not do this: a shop's own export has to give all lines of an order one time (D263).
- **`marketplace` is no shop that was read,** though it is of the vendor of `cosmetics` and `electronics`, which helped to make the general weights. It shares no customer with them, and its seconds meet those of `electronics` as often as by chance, also if the clocks differ by up to 14 hours ([table](../../bench-results/small-shops/one-shop.md), D266, D277).
- The items get new IDs, and the lines of one moment an order, both drawn with seed 1. Only sums are published. The downloads and all that is made of them are deleted once the table is on origin.

## 5. Sides and measure

- **0.5.0**: builder and gateway of 12c7fd84644e. 5a81f93fe612, which will be released as 0.5.0, makes the same bundle and gives the same answers ([table](../../bench-results/small-shops/few.md)). **The candidate**: those of the registered commit.
- README.md's Your own data builds each bundle: `--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365`, `-history-retention 8760h`. X5 and Iowa have three seeds of ALS, 1, 2 and 3, and a customer's right items are the mean of the three. A small shop has one, its number among the shops of its size, from 1.
- **Asked for** is each customer who buys in the period and had bought before, once, at its first moment, `k` 10. A small shop is asked for its own customers and for up to 1,000 others, who buy in the same period and stand in no shop.
- **Right** is each of the ten items that they buy in the period, and new those of them that they never bought before.
- X5 and Iowa are asked through each side's own gateway, and X5's ten shops are counted together. In small shops the replay of D247 makes both sides' lists. They are counted, and for the shop's own customers held to those that each side's own gateway gives.
- **The change** is the candidate's right items over 0.5.0's, less 1. Its interval is the 2.5th and 97.5th percentiles over 10,000 draws, each over its own right items: of the customers at X5 and Iowa, of each set's shops in a group of small ones.
- **The groups of small shops** go by how many of the customers who teach bought an own item again in the newest file: 1 to 9, 10 to 49, 50 or more. A group's change is the mean of the two sets' changes, so either has the same say. A set counts with three shops or more. If only one does, it decides alone.

## 6. The rule

The whole interval has to lie above what a line names. So a loss of that size is refused 39 times in 40, and one that cannot be told from it is refused as well. A line without its customers or shops does not hold.

| | On whom | Right items | The interval lies above |
|---|---|---|---|
| 1 | X5, all customers | all | **+0.5%** |
| 2 | X5, customers with one order before the period | all | -1% |
| 3 | X5, several orders before it | all | -0.5% |
| 4 | X5 | new | -5% |
| 5 | Iowa | all | -2% |
| 6 | Iowa | new | -15% |
| 7, 8 | Small shops with 1 to 9: others; its own customers | all | **0** |
| 9, 10 | 10 to 49: others; its own | all | -2% |
| 11, 12 | 50 or more: others; its own | all | -2% |
| 13, 14, 15 | 1 to 9; 10 to 49; 50 or more: others and own customers, weighing alike | new | -5%. Or, where more are lost, -15%, if a second interval lies above 0: that of the right items more in all beyond two for each new one lost, in each set divided by 0.5.0's right new items there, and then the mean of the two sets |

| | Beside these | | If not |
|---|---|---|---|
| 16 | X5 and Iowa, without `own` and with 5 | every answer is 0.5.0's, item by item, scores included | nothing is decided |
| 17 | X5's ten shops and Iowa, each seed | 50 or more customers who bought an item again teach the candidate's bundle, or its lines would not judge the share alone | lines 1 to 4 do not hold, or 5 and 6: a fact of the orders, which no program mends |
| 18 | Small shops, their own customers | of each side's gateway's lists all but one in a thousand hold the items that are counted | nothing is decided |

| Size | Why |
|---|---|
| 0.5% at X5 | The luck of one build moves a shop's right items by 0.19% to 0.72% (D221), and less would not pay for a bundle that an older gateway refuses |
| 1% and 2% at X5's customers with one order and at Iowa | What so few requests can tell |
| 2% in small shops | What so many shops can tell. On read orders the candidate found 3% to 5% more where 10 to 49 bought again, and 0.5% where 50 or more did |
| 5% of the new items, two for one | D240's and D247's. New items are what `"auto"` has over a simple list, and the general weights give their places to own items by design: on read orders 11% of the right new ones where 1 to 9 bought again, for 4.4 more in all for each (D248). -15% is the floor under this exchange |
| **15% of Iowa's new items** | **This line was left out at first, and it is wide because of what read orders showed.** On `uci`, whose customers are mostly traders too, the candidate itself stood at -2.53%, and new items are 2% of the right ones. A line at -5% would refuse it, and in 46 of 100 draws a change that does nothing. This one stops a collapse alone |

Shops where nobody who taught bought an item again are in no line. `split.py` refuses nearly all of them, since it wants 20 customers who came back.

## 7. How often the rule is right

1,000 registrations of as many customers and shops, drawn from read orders by `candidate.py draws` ([table](../../bench-results/small-shops/draws-by-set.md)), a small shop's own customers anew too. The change is scaled to be worth nothing, or to lose a size, and keeps its scatter.

| A change that | does what | how often | if its worth on the new items moves by 2% from set to set |
|---|---|---:|---:|
| harms nobody | passes all 12 lines that ask for no gain | **98.5%** | lines 13 to 15, each: 99.4% or more |
| is the candidate as it was on read orders | passes all 15 lines | **99.6%** | line 14: 96.1%; 13 and 15: 99.8% or more |
| loses the size of a line | is caught by that line | **96.2% or more** | lines 13, 14 and 15 let 5% through in 21%, 34% and 39% |
| loses half of it | passes that line | 55% to 100% | |
| has no effect | gets through a line that asks for a gain: 1; 7 and 8 | never; 3% | |

The third column has no such movement in it. Read shops showed it (section 12), and more shops do not take it away.

| Small shops of each set with | 1 to 9 | 10 to 49 | 50 or more |
|---|---:|---:|---:|
| asked for, so that a harmless change passes each line in 99 of 100 draws, and the candidate as it was lines 7, 8 and 13 to 15 | 80 | 200 | 20 |
| to be expected of `marketplace`, by shape.md | 150 | 450 | 38 |
| of `megamarket` | 180 | 450 | 40 |

- **200 shops with 10 to 49 would do. 450 are cut to leave room,** since the sets may give fewer than expected. The number is from before D279, when the draws asked for 440 (D276). More shops refuse a harmless change less often, and catch a loss as often.
- If there are fewer shops, the rule stays. It then refuses a harmless change more often.
- X5's remainders 0 to 4 stand in for 5 to 14, shops of `electronics` and `cosmetics` for those of the marketplaces, and 1,500 requests of `uci` for Iowa, whose number of stores nobody here has read. With fewer stores its lines refuse a harmless change more often.

## 8. What each outcome means

Read from the top; the first that fits counts. Nothing is left to be decided after the table.

| | Outcome | 0.6.0 | README.md, CHANGELOG.md, docs/RUNNING.md |
|---|---|---|---|
| 1 | An answer was degraded or a program ended with an error, a file could not be had, or line 16 or 18 does not hold | **Nothing is decided.** `table` ends before it writes, and names the line and no figure | Nothing. An amendment says what was found before anything runs again. It may mend an error of a program, and leaves `LINES`, the sets, the number of shops and the seeds as they are |
| 2 | Every line holds | **The share and the general weights go in** | The gain at X5 and the change at Iowa with their intervals, in place of D241's figures, which flatter. For small shops the change in the three groups, with list a's figure beside it. **No text says that the gain comes from the general weights:** nothing in the run tells the two changes apart |
| 3 | Lines 1 to 6, 11, 12 and 15 hold, and one on shops with fewer than 50 does not | **The share for shops with 50 or more.** Every other shop gets 0.5.0's weights: `FEW_ARE_DRAWN` is False | The gain at X5, Iowa and small shops with 50 or more. The line on the general weights goes, and D259 says that they were refused |
| 4 | Otherwise, also by line 17 | **Neither.** Every shop gets 0.5.0's bundle: `FEW_ARE_DRAWN` is False and `ENOUGH` `math.inf` | Both lines go. The table is published with its figures, and D245 and D259 say that they were refused, and why |

- **The advice to a small shop does not depend on the outcome.** On read orders the general weights found 11% to 13% less than list a where 1 to 9 bought again, and 2% to 3% less where 10 to 49 did (D248). README.md keeps sending such shops to a simple list first, with the new figure. The advice goes for a group whose own customers find more by the candidate than by list a, by an interval above 0.
- A line that fails because its interval is too wide has the same outcome as one that fails by a loss. The table says which it was.
- There is one run, one candidate and no second rule after it.

## 9. Beside it, in no line of the rule

For X5, Iowa and the small shops' own customers, on the same requests: **lists a, b and c** of a customer's own items, then best sellers (D164); **BM25** between items, bought items allowed, by the best of 36 settings on the 28 days before, which X5-5 chooses for all ten shops of X5; and **best sellers** of the best number of days there. If one has more right items than the candidate and the interval leaves out 0, README.md says so beside the candidate's figure.

## 10. Programs and their commit

All in `tools/bundle`: `candidate.py`, with the rule in `LINES` and section 8 in `outcome`, and what it imports, `build.py`, `split.py`, `uv.lock`; `cmd` and `internal` for the gateway. **The commit** is the one that fills section 3 and takes the first line of this file away. It is on origin before anything is downloaded. `orders` refuses a commit that is not on origin, one whose programs are not those that stand here, and one at which this file still says that it is a draft.

```bash
git worktree add OLD 12c7fd84644ec4a5b14b4d08f46d5dabe72fdbe8 && (cd OLD && go build -o bin/ ./cmd/gateway)
cd tools/bundle
uv run --locked --with pyarrow==22.0.0 python -I candidate.py orders WORK --registered COMMIT
uv run --locked python -I candidate.py ask WORK --old OLD --jobs 3
uv run --locked python -I candidate.py table WORK ../../bench-results/candidate-060/confirm.md
```

**A run that is broken off without an error,** since the machine went or a download did, goes on with the same command where it was, and the table says how often each step was started. After an error no step starts again (`stopped.txt` in WORK). A WORK that another commit has made is refused.

**Rehearsed** from end to end on read orders, X5-0, `uci` and 28 small shops ([table](../../bench-results/candidate-060/rehearsal.md)): lines 16 to 18 held, and all 4,435 lists of either gateway in the small shops were the ones that are counted. It decides nothing, and has a small part of the shops that lines 7 to 15 need.

**What it takes** by that, on 4 vCPUs and three jobs at a time: 9 to 13 minutes for a shop of X5 and a seed, 10 to 25 s for a small shop, 25 minutes for X5-5 to choose among BM25's settings, and about five hours in all. It reads 16.5 GB of `marketplace` as a stream and keeps none of it, and needs 25 GB of disk.

## 11. What could go wrong without a message

| Error | How it would show |
|---|---|
| A judged day in what a bundle, a weight or a rival's setting is made of | The program ends if a side would learn from one: `test_no_side_learns_from_a_judged_day`; `test_what_is_bought_in_the_period_changes_only_what_is_right`, `test_the_rivals_choose_on_the_days_before` |
| A customer in two small shops, or among the others and in a shop | `test_no_customer_stands_in_two_small_shops` |
| X5's customers who were read, or are to stay unread | `test_a_run_that_is_not_registered_downloads_nothing` holds `FULL` apart from them |
| The lines of one order as several purchases | `test_a_marketplace_s_day_is_one_order`. X5 gives a receipt one time, and Iowa's times are days |
| The wrong side, half of the customers, one set or one seed counted | `test_a_small_shop_s_change_is_the_candidate_s_over_0_5_0`, `test_the_line_on_new_items_is_d247_s_with_an_interval`, `test_a_set_whose_customers_buy_more_does_not_speak_for_the_other`, `test_a_full_shop_s_answers_are_counted_over_every_seed` |
| A list that is counted and not served | Line 18, for either side; `test_a_small_shop_is_counted_on_the_lists_that_are_held_to_the_gateways` |
| A figure where nothing is decided, or a run that goes on after an error | `test_the_table_says_what_goes_in_or_nothing`, `test_an_error_ends_the_run_and_a_break_does_not` |
| A column of Iowa's file with another meaning than its name | The names are known from the header alone (D214). `candidate.py` ends if one is missing |
| A side built of another commit, or a rehearsal's files | `ask` ends if OLD is not at its commit or holds a change, and `table` says at its head whose files it read |

## 12. Limits

- **X5 is one supermarket in the last 28 days of one file.** Its ten shops share the items and the weeks.
- **`marketplace`'s last two periods, from 2020-02-29 to 2020-04-24, lie in the first weeks of the pandemic.** The table gives each set apart, and by period nothing is decided.
- **A small shop here is a small part of a large one.** An item of it has 0.3 to 2.1 orders, where a real shop of its size sells fewer items more often.
- Iowa's customers are stores that restock, and say little of people who buy for themselves.
- Offline: a customer may have bought an item without being shown it.

**What favours the candidate:**

- The marketplaces have very many items, so a new one is hard to hit, and giving its place to an own item costs less than in a shop with a small range.
- **The change of the new items moves with the period.** On read shops with 1 to 9 it was -8.7% and -2.3% in the two periods of `cosmetics`. If it moves by 2% from set to set, lines 13 to 15 let a loss of 5% through in 21% to 39% of the draws, where they let 2% to 4% through without that (section 7).

**Known before the registration:** where 50 to 99 bought again, X5's small shops found 0.7% less by the share for others (-1.1% to -0.4%) and 0.6% more for their own customers. The three other sources show no loss there beyond chance ([table](../../bench-results/small-shops/fifty.md), D274).
