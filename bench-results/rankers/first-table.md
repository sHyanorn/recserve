# How README.md's first table is counted

The table of 0.6.0 comes from [candidate-060/confirm.md](../candidate-060/confirm.md), on orders that nobody here had read, but for the two rows of the grocery, whose orders had been used before. A cell is ten times a figure "right items of ten", so that it reads "of 100 items shown". The second registration's sections 4, 5 and 9 say who is asked, what is right and what stands beside recserve ([candidate-060-2.md](../../docs/registration/candidate-060-2.md)).

| Row | recserve | best simple method | recserve over it | best sellers |
|---|---|---|---|---|
| Supermarket, four weeks | X5, `own` "auto", the candidate: 2.9700 + 0.1707 | list c: 3.1120 + 0.0312 | the row "beside it: list c" | 1.3130 + 0.5899 |
| its new items | X5, at the start: 0.8324 | BM25: 0.8356 | its cell under BM25 | 0.7935 |
| Amazon | the four categories, at each event | the simple way | its cell there | the best sellers |
| Grocery | [below](#the-grocery-with-060) | list c and BM25, of the table of 0.5.0 | below | the table of 0.5.0 |

"The best simple method" is the one with the most right items: of BM25, the simple way and the best sellers for new items, and of the lists a, b and c, BM25 and the best sellers where bought items may come again.

## The grocery with 0.6.0

Ta-Feng's last 28 days, as the table of 0.5.0 below has them: the same 13,255 requests, three seeds of ALS, asked by `again.through`, which made the figures of 0.5.0, with the builder and the gateway of 6865cf2a. These orders had been read before, and helped to choose the column of partners (D252). So this confirms nothing. 95% intervals over 10,000 draws of the customers.

| | right of ten | of them new | 0.6.0 over it |
|---|---:|---:|---|
| **without `own`, 0.6.0** | 0.2651 | 0.2648 | |
| 0.5.0 | 0.2591 | | +2.3% |
| BM25, new alone, all settings | 0.3188 | 0.3188 | -16.9% (-19.2% to -14.5%) |
| best sellers of 14 days | 0.2240 | 0.2240 | +18.3% (+15.5% to +21.2%) |
| **`own` "auto", 0.6.0** | 0.9770 | 0.1066 | |
| 0.5.0 | 0.9441 | 0.1004 | +3.5% |
| list a | 0.9172 | 0.0284 | +6.5% (+5.5% to +7.6%) |
| list b | 0.9359 | 0.0284 | +4.4% (+3.4% to +5.4%) |
| list c | 0.9418 | 0.0284 | +3.7% (+2.8% to +4.7%) |
| BM25, bought before or not, all settings | 0.8121 | 0.0290 | +20.3% (+18.7% to +21.9%) |
| best sellers of 14 days, bought before or not | 0.3411 | 0.2158 | +186.4% (+178.5% to +194.7%) |

The figures of the lists are those of [own-lists.md](own-lists.md) again, to the last digit. The answers of 0.5.0 are deleted, so its rows have no interval. The BM25 with recent purchases and sales weighed more had 0.2996 new items on the same requests, more than 0.6.0 too.

```python
# uv run --project tools/bundle --locked --with openpyxl==3.1.5 python -I THIS DATA WORK, with ta-feng.zip in DATA and bin/gateway built, about 15 minutes on 4 CPUs
import json, pathlib, sys
sys.path.insert(0, "tools/bundle")  # of the repository's root
import again, build, bundle_age as ba, own_lists as ol, short_histories as sh, together
import numpy as np

name, (data, work) = "Ta-Feng", (pathlib.Path(x).resolve() for x in sys.argv[1:])
together.grocery(data)
again.keep_lines(work / name / "lines.csv.gz", [r for s in ("train", "test") for r in build.read_split(data, s, name)])
for seed in again.SEEDS:
    again.through((name, 1, seed, {"new": sh.ROOT}, ol.HERE, work))
rows, (_, T) = (c := again.case(name, ol.HERE, work)).rows, c.starts
asked, own = ol.Asked(rows, T), ol.Own(rows, T)
answers = [json.loads((work / "gateway" / name / "1" / f"{seed}.json").read_text()) for seed in again.SEEDS]
for how, again_ in (("without own", False), ("own auto", True)):
    ours = np.mean([asked.right([[i for i, *_ in x] for x in d[f"new, {how}"]]) for d in answers], 0)
    setting = ol.TAKEN[name, again_][0]
    theirs = {"best sellers": asked.right(ol.bestsellers(rows, T, asked, 14, again_)), "BM25": ol.tried((work, name, 1, again_, [setting]))[setting]}
    theirs |= {n: asked.right(own.lists(x, asked.users)) for n, x in (("a", "a"), ("b", "b"), ("c", ol.chosen(rows, T)[1])) if again_}
    print(how, ours.mean(0).round(4), {n: (x.mean(0).round(4), ba.change_of(x.sum(1), ours.sum(1), np.array(asked.users))) for n, x in theirs.items()})
```

## The table of 0.5.0

README.md of 0.5.0 had another first table. This is enough to count every cell of it again with a program of your own. The cells are ten times the figures "right of ten" of [own-lists.md](own-lists.md) and [confirm.md](confirm.md). All of it was counted after the result of D164, in no rule of it.

| Row | recserve | best sellers | BM25 | own list |
|---|---|---|---|---|
| Supermarket, four weeks | X5, `own` "auto": 3.0732 | X5, bought items allowed, 14 days, also those chosen: 1.8871 | X5, bought before or not, all settings: 2.6470 | X5, list b: 3.1070 |
| its new items | X5, without `own`: 0.7784 | X5, 14 days: 0.7654 | X5, new alone, all settings: 0.8143 | – |
| Grocery, four weeks | Ta-Feng, `own` "auto": 0.9441 | Ta-Feng, bought items allowed, 14 days, also those chosen: 0.3411 | Ta-Feng, bought before or not, all settings: 0.8121 | Ta-Feng, list b: 0.9359 |
| its new items | Ta-Feng, without `own`: 0.2591 | Ta-Feng, 14 days, which are also those chosen: 0.2240 | Ta-Feng, new alone, all settings: 0.3188 | – |
| Amazon, new items, next review | both categories, without `own`: 0.0234 | days chosen: 0.0145 | filled by the days chosen: 0.0191 | – |

“–”: such a list holds a customer's own items, which are never new to them. Each figure is of the row "one order or more". In [own-lists.md](own-lists.md) the sections are, by column: the first table (list b, "auto"), "BM25 with more settings", "Best sellers with the days chosen", "Best sellers with bought items allowed, and the places that BM25 leaves" and "Items new to the customer at two Amazon categories".

### The files

The SHA-256 of each stands at the end of [confirm.md](confirm.md).

- **X5:** `data/purchases.csv` of [retailhero-uplift.zip](https://storage.yandexcloud.net/datasouls-ods/materials/9c6913e5/retailhero-uplift.zip), the columns `client_id`, `product_id`, `transaction_datetime` and `product_quantity`. Kept are the customers for whom the SHA-256 of `client_id`, read as a number, leaves 1 when divided by 20, and the lines with a quantity above 0. A customer, a product and a time make one line. Times are taken as UTC. That leaves 2,141,818 lines of 20,019 customers.
- **Ta-Feng:** the CSV of [this copy](https://www.kaggle.com/datasets/chiranjivdas09/ta-feng-grocery-dataset), the columns `CUSTOMER_ID`, `PRODUCT_ID`, `TRANSACTION_DT` and `AMOUNT`. Kept are the lines with an amount above 0, one for a customer, a product and a day. The time is the start of the day in UTC. That leaves 817,741 lines of 32,266 customers.
- **Amazon:** Cell_Phones_and_Accessories and Patio_Lawn_and_Garden of Amazon Reviews 2023, 5-core, the train, valid and test files of the timestamp split, which `scripts/data.sh DIR CATEGORY` fetches. The three files of a category are put together: 2,752,785 and 3,441,178 lines. They are **reviews, taken as purchases**. No customer has an item twice.

At X5 and Ta-Feng the items get new IDs, which decide between equals: `i` and six digits, the n-th of the old IDs, sorted as text, getting the n-th number of `numpy.random.default_rng([1, 1]).permutation(number of items)`. Amazon keeps its own IDs. With other IDs a cell can differ in its last place.

### Who is asked, when, and what is right

- **X5 and Ta-Feng:** T is the start of the file's last 28 days in UTC, 2019-02-19 and 2001-02-01. One request at T for each customer who has a line before T and one in the 28 days from T: 18,969 and 13,255. A list has ten items and is made of the lines before T alone. Right is each of the ten that the customer buys in those 28 days, once however often it is bought. "New" rows ask for items without a line of the customer before T; the others ask for any. The figure is the mean over the customers.
- **Amazon:** one request for each line of the test file whose customer has a line in the 365 days before its time, at that time: 232,375 and 386,592. Lines of the same time do not count as before. A list has ten items that the customer never had, made of the lines before that time. Right is the item of the line itself, so a list has one right item at most, and the figure is the share of the requests that have it. The two categories are put together request by request.
- **Periods:** Amazon's time is cut into 28 days from the first line of the test file, 1658002853980 and 1658002734825 ms, into 15 and 16 periods. At X5 and Ta-Feng the 28 days from T are the only one.
- **What is chosen on the 28 days before:** the days of the best sellers and the setting of BM25, for each period by itself. The requests of the 28 days before its start are counted in the same way, with the lines before each of them alone, and what has the most right items there is taken.
- **Intervals:** 10,000 draws of as many customers with replacement, each with all of their requests, seed 42, and the 2.5th and 97.5th percentiles of the change, in each draw over its own right items of the other list. Until 2026-12-26 these were those of the whole sample ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)).

### The lists

- **recserve:** the builder and the gateway of commit e0b7800. A bundle is built of the lines of the 1,095 days before each period: `split.py orders.csv OUT --category Shop`, then `build` with `--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365`, with README.md's options for the gateway. X5 and Ta-Feng: a mean over three bundles, with 1, 2 and 3 as the seed (`build.SEED`), asked with `k` 10 and `ts` T, with `"own":"auto"` or without `own`. Amazon: one bundle a period, with the seeds 1, 2 and 3 in turn, and each line goes to `/v1/events` after its request. The gateway reads a customer's newest 500 lines, so an item bought before them can come as new: at X5 0.0007 of the 0.7784 are such.
- **Best sellers:** the items by the number of different customers who bought them in the last days before the request, of equals the lower ID, without those that the customer had. In the rows "four weeks" they may have had them, so everybody gets the same ten. The days are chosen, of 3, 7, 14 and 28, of equals the nearest to 14, and the next of 2, 1 or 56, 112, 224, 448 and 1,095 is tried too when a period takes the shortest or the longest. At X5 that takes 2 days, with 0.7496, and the table keeps the 14 days with 0.7654, the stronger of the two. own-lists.md has the days of each period. At Amazon the window moves with each request and holds items first sold since the bundle.
- **BM25:** implicit 0.7.3's `BM25Recommender` on the matrix of customers and items with the number of lines in it: X5 and Ta-Feng on all lines before T, Amazon on those of the 1,095 days before each period, for the 28 days before a period too, whose model is fitted at their start. It is asked with the customer's lines before the request, at Amazon from the first of those 1,095 days on. Older lines have no weight, and their items are left out like the others that the customer had, before the ten are taken. An item without a line in the model's days counts for nothing. The weight of a customer u for an item i with x lines is x (K1 + 1) / (K1 (1 - B + B n(i) / mean n) + x) × (ln(number of items) - ln(1 + items of u)), n(i) being the lines of i. Two items are as near as the sum over the customers of the products of their weights, an item keeps its K nearest, itself being one if it is near enough, and a customer's score for an item is the sum over their items of x × the nearness. Items with a score of 0 are not shown, and the places left get the best sellers that are not in the list yet: at X5 and Ta-Feng those of 14 days, at Amazon those of the days that the period takes, every item, also on the 28 days that choose BM25's setting. The settings and the ones taken stand in own-lists.md; of equals the first in its list is taken. For rows "bought before or not" the customer's own items may come.
- **Equals in BM25** are many at Amazon, and they decide some of its right items. This is implicit's own order, which a program that calls it gets with customers and items numbered by their IDs sorted as text, and sorted rows in the matrices. For a program without it: a score is a sum in double precision. For the K nearest of an item go through its customers in the order of the numbers, and for each through all of their items; for the ten of a request go through the customer's items, and for each through its K nearest, again by number. Then look at the items in the reverse of the order in which each was first met. A list that is not full takes the item. A full one takes it only if its score is higher than the lowest there, and gives up the item with the lowest score, of equals the one with the lowest number. A program written from these words alone, without implicit, gave the same answer for each of 7,500 requests in three periods, with K 3, 10 and all. Neighbours in another order lead to slightly other settings: an independent reader's gave about 0.0185, where implicit gives 0.0187 with the places filled by the best sellers of 14 days.
- **BM25 with recent purchases and sales weighed more:** the list that README.md's first paragraph sets level with recserve at Amazon, 0.0233 there. It is in no cell. own-lists.md has [how it is made](own-lists.md#the-same-with-a-bm25-that-weighs-recent-purchases-and-sales-more), its 60 settings, their right items and the setting of each period. A program that joins a multiplication and an addition into one rounding (FMA) splits some equals, which moves a total by up to 3 of about 12,000.
- **Own list:** each customer's own items by the times bought × (customers who bought the item at two or more times + 10 s) / (customers who bought it + 10), all before T. s is the first of these counts summed over all items / the second summed over all items. Of equals the item that more customers bought in the 14 days before T, then the one the customer bought last, then the lower ID. With fewer than ten own items the best sellers of 14 days fill the list.

### The programs

In `tools/bundle`, with a worktree of e0b7800 at TREE. `own_lists.py -h` and `new_lists.py -h` say more.

```bash
uv run --frozen --with openpyxl==3.1.5 python own_lists.py ask DATA WORK --middle TREE --case X5 Ta-Feng   # recserve's answers at the two shops, about 25 minutes on 4 CPUs
uv run --frozen python new_lists.py ask DATA2 WORK2 --middle TREE                                          # and at Amazon, one to two hours
```

The answers are the only part that needs recserve. They lie in `WORK/gateway/X5/1/SEED.json`, with the customers under `users` and their lists under `middle, own auto` and `middle, without own` in the same order, and in `WORK2/CATEGORY/middle-PERIOD.json` under `lists`, in the order of the requests by time, customer and item. No answer had anything in `degraded`. The other columns come from `own_lists.py table`, `new`, `wider`, `sellers` and `everyone` and from `new_lists.py count DATA2 WORK2 OUT --shops WORK`.
