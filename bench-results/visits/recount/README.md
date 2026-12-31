# The lists for visitors without an order, counted again

Somebody who had no part in [the study](../last.md) counted it again on 2026-12-31 with programs of their own, by [rules](rules.md) written down before each count. What follows from it stands in docs/DECISIONS.md, D372 to D374 and D441.

| table | what it holds | rule | made by |
|---|---|---|---|
| [before.tsv](before.tsv) | every setting on the 28 days before the period | 7 | `table2.py`, `merge2.py` |
| [period.tsv](period.tsv) | each shop's own mix, the rows from views, and both joined | 7 | `once2.py`, `table_once.py` |
| [rule8.tsv](rule8.tsv), [rule9.tsv](rule9.tsv) | the product's row before its category, and one setting for every shop | 8, 9 | `once8.py`, `once9.py` |
| [rule10.tsv](rule10.tsv), [small10.tsv](small10.tsv) | a product's page with a file of views, at five shops and at small ones | 10-3 | `once10.py`, `small11.py` |
| [rule11.tsv](rule11.tsv), [small11.tsv](small11.tsv) | a product's page as D441 fills it | 11 | `once11.py`, `small11.py` |
| [rule12.tsv](rule12.tsv), [small12.tsv](small12.tsv) | the file with 14, 28, 56 and all days | 12 | `once12.py`, `small12.py` |

`of_100` is right products of 100 places. Changes and their 95% intervals are in percent. In `period.tsv` the intervals without the next product, over the registered mix and over the category come from the ratio's own variance. All others are of 10,000 draws.

**The data:** `cosmetics`, `events` and one visitor in eight of `marketplace` of REES46 ("You can use this dataset for free. Just mention the source of it") and `retailrocket` (CC BY-NC-SA 4.0), linked in D370, and YOOCHOOSE (CC BY-NC-ND 4.0, D375). Only figures are kept.

**What was wrong at first.** Two faults of these programs were mended before the tables here were made:

1. In the rows from orders the times that two products were bought together stood for the number of customers. Pairs that customers often bought again fell out, and the mix came out weaker: 0.726 right of 100 for 0.733 at `events`, 2.204 for 2.205 at `cosmetics`
2. Best sellers without a sale in the window were ordered by a number with room for 131,072 products. `retailrocket` has 235,061 and `marketplace` 386,299, so their order was mixed up

Since then the views joined with the mix gain 29.2% at `retailrocket` and no longer 31.5%. The other four sets show the same figures.

The times of `retailrocket` are now cut to whole seconds, those of one second in the order of the file, as the study reads them. It has 1,858 visitors and 3,950 pages, where it had 1,862 and 3,956. This was a way of reading and no fault.

**What shows that it is right now.** Of 200 values that the study prints for four sets, `gate1.py` gives 199 to the last digit. The other is 0.599 for 0.600, which the study took from a gateway that was given the time of the day's first order. At YOOCHOOSE the category's list, 0.649, and the rows from views, 1.362, are those of [yoochoose.md](../yoochoose.md). `gate2.py` and `gate3.py` read 3,800 and 3,600 pages one by one in plain Python from the raw events, `window12.py` the rows of 2,400 products, and none differs. The tables give equal scores to the lower number, so 12 values at `cosmetics` and 8 at `marketplace` are one off the study's in the last digit.

**Not checked:** `otto`, the large categories of last.md, the ways of the study that no rule names (by share, by cosine, looked at and then bought, VMIS-kNN, and two that need a gateway), the lists of the small shops, which the same functions make, and in rule 12 the rows of products with 20,000 views or more.

**Seen before.** The figures of the last 28 days had been seen, the study's and those of the first count, so rules 7 to 9 are a second count of them. Rules 10-3, 11 and 12 were counted once, after the mending.

**A page that names its own product alone** shows again in its first four places what the visitor has just looked at. The tables leave that out. It is so at 14%, 7%, 23%, 23% and 18% of the pages of `events`, `retailrocket`, `cosmetics`, `marketplace` and YOOCHOOSE with a file of views (G), and at 11%, 6%, 17%, 20% and 12% without one (NEW), by `seen10.py`.

**To run it** (Python 3.13, numpy 2.5.5, numba 0.68.1, polars 2.2.0, scipy, pyarrow, py7zr), each program's first lines name what it takes. `core.py`, `shop.py`, `round2.py`, `round2f.py` and `round4.py` are parts of the others:

1. Read: `load_kaggle.py`; `market_month.py`, `market_join.py`, `market_cat.py`; `unpack.py`, `load_yoo.py`, `prep_yoo.py`
2. Make small, the period and the 28 days before it: `prep2.py`, `prep4.py`
3. Choose: `choose3.py`, or the slower and plainer `choose2.py`, into `out/chosen_SET.json` beside this folder, then `table2.py`. `merge2.py` only joined its tables with YOOCHOOSE's columns of the first count
4. Count: `once2.py`, `table_once.py`, `once8.py`, `once9.py`, `once11.py`, `once10.py`, `small11.py`, `window12.py`, `once12.py`, `small12.py`
5. Check: `gate1.py`, `gate2.py`, `gate3.py`, `seen10.py`
