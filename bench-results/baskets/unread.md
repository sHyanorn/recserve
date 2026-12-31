# What is left unread for a last look at recserve beside TIFU-KNN and UP-CF

**The two marketplaces have nothing left for it.** docs/DECISIONS.md, D382, kept their customers who stood in no small shop and were asked for in none. Counted on 2026-12-31, such customers hardly ever come back, because the studies before had asked for nearly all who do:

| orders of | judged days from | customers who had bought before | of them come back | in no study | of these come back |
|---|---|---:|---:|---:|---:|
| marketplace | 2020-02-01 | 420,126 | 54,888 | 18,783 | 0 |
| marketplace | 2020-02-29 | 492,816 | 62,532 | 82,396 | 0 |
| marketplace | 2020-03-28 | 573,457 | 49,832 | 159,910 | 0 |
| megamarket | 2023-03-20 | 939,783 | 313,635 | 87,858 | 138 |
| megamarket | 2023-04-17 | 1,148,076 | 342,811 | 242,869 | 4,291 |

A customer is in a study if they stood in one of its shops or were asked for as another shop's. The studies are 0.6.0's run (`candidate.py`, `cut`) and the check of D348 (`small_lists.py`, `lay`), whose draws were made again from their seeds. Of the customers in no study it was read whether they bought anything in the 28 days, and nothing of what they bought.

A shop of 20,000 of them would have nobody to ask for at `marketplace`, and at `megamarket` about 1 in 75 would come back, where a third of all customers do. That is no shop.

**What nobody has read** is X5's customers whose ID leaves 15 to 19, five shops of 20,000. They were set aside, and whether they are used for this is not decided.
