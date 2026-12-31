# The rules of the recount

Each rule was stored before anything was counted by it, at the UTC time beside its title, all on 2026-12-31. They were written in Chinese, the five steps of rule 11 in English. Lines that begin with "Added" were written later.

The study is [the one beside this folder](../last.md): `tools/bundle/visits.py`, `bought.py` and `yoochoose.py`. "The page's own product" is the product whose page is open. "The next product" is the other one that the visitor comes to next in the visit, which they find without any shelf. Figures without it leave it out of the right ones.

## Rule 7: each shop chooses its own settings (10:19:13)

Written before any count in the earlier period.

- **Sets:** `cosmetics`, `events`, `retailrocket`, `marketplace` (one visitor in eight), and YOOCHOOSE with a session as the visitor. `otto` is not done.
- **Earlier period:** the 28 days before the judged period, with tables built only from the data before these 28 days. **Period:** the last 28 days, each kind counted once at each shop. The lots, the pages and what is right follow the study: seed 42, at most 20,000 persons, at most five pages of each, ten places, not looked at before it is bought, within seven days, the mean by person.
- **Rows from orders** follow the rule of 0.6.0 everywhere: five customers bought both products, and another five bought the first alone. At YOOCHOOSE these are sessions.
- **What chooses:** the right products of 100 places in the earlier period. The highest wins. Of equals it is the first in the order below. Intervals are not looked at.

1. **The mix.** Every combination is counted once. The last 1, 3, 10 or 20 products looked at. The weight of the category's list, by place, 0, 1/4, 1/2, 1 or 2. The weight of the whole shop's list 0, 1/10, 1/4 or 1/2. Best sellers of 1, 2, 3, 7, 14 or 28 days. The window also holds for the empty places, which go to the category first and then to the whole shop. If the winner's window is 1 day, half a day is tried too, and if it is 28 days, 56 days, with the other settings as they are. It is taken only if it is higher. A list takes 10 products, after those that this visit has seen are taken out.
2. **The rows from views.** Their setting stays: the last three products, by place, five visitors and five. There are three sources: views alone, views and baskets, and views, baskets and purchases. The empty places are reported in two ways, with the best sellers of 14 days and with those of the chosen window.
3. **Joined.** The mix is fixed at 1. For each source the rows are chosen once, one of six: the rows first and the empty places to the mix, or the scores of the rows times 1/2, 1, 2, 4 or 8 added to the scores of the mix.
4. **Best sellers alone.** For the whole shop's list, and for the category's and then the whole shop's, one window is chosen each, of the six and one more at the edge as in 1. Two ways to renew them are kept apart: built each night, which counts up to midnight of the day alone, against 30 days, and live, against 14 days.

**Compared in the period:** the rows, with both kinds of empty places, against the mix, and the joined ones against the mix. Intervals come from 10,000 draws of the persons.

**Seen before:** in the period of the four shops the mix of 14 days, the mix of 1 day and the rows of all three sources. In `choice.md`, nine settings of the mix of 14 days in the earlier period of the four. At YOOCHOOSE 1 day to 28 days in both periods. Nothing else. All of it is counted after the fact, and the registered "passed" of D375 stays as it is.

## Rule 8: the row of the page's own product before the category (11:12:53)

Set before the figures of the period were looked at. Each is counted once there.

- **Ways:** A, the row from orders first, and the empty places to the category's best sellers and then the whole shop's (last 1, category weight 0). B, the same row and the category's best sellers added up (last 1, category 1/4). C, last 3, category 1/4. D, last 10, category 1/4. All with live best sellers of 14 days, a weight of 0 for the whole shop, and the five customers of 0.6.0.
- **Rival:** the category's best sellers of 14 days, with empty places to the whole shop's, which 0.7.0 showed at the time.
- **Measured:** the first four places and the first ten, each with its 95% interval, reported with and without the next product. The same five sets.
- **A or B is worth building** if this holds both in the first four places and in ten: at none of the five sets does the whole interval lie below 0, and the geometric mean is at least 10% more.
- If both are, and the geometric mean of B in the first four places is less than 2 percentage points above that of A, it is A, which takes less code.
- C and D are reported and have no part in this decision, since they have to remember what the visitor looked at.
- **Seen before:** A in the first ten places of the period, which is in `period.tsv` as "row of the page's product, then category", and the figures of all five sets in the earlier period. B, C and D were not counted in the period, and no way in the first four places.

Added: the last words are wrong, which has no part in the outcome. The first four places of A against the mix had been seen in a log of rule 7.

Added: the small shops of rules 10 to 14 were first dealt here. The customers of a set are dealt by lot, seed 8, into shops of about 2,000 orders before the period, a customer's day being an order, and nobody is in two. `cosmetics` gives 63 and `marketplace` 243, of which the first 242 are counted. The visitors asked are a shop's own, and intervals come from draws of the shops.

## Rule 9: one setting for every shop (11:17:52)

E is the joined way with fixed weights: the last ten products, category 1/4, whole shop 0, live best sellers of 14 days, and the rows from views alone times w. w is one of 1/2, 1, 2, 4 and 8, the one with the highest geometric mean of the five sets in the earlier period, of equals the smaller, and the same for all shops. It is counted once in the period, against two rivals that are reported apart:

- the mix that each shop chose for itself, the rival of rule 7. This is the main figure.
- the same fixed setting without the rows from views, which a shop has that hands over no file.

Ten places and the first four are reported, with and without the next product.

Added: w is 1.

## Rule 10-3: what a file of views adds to a product's page (12:43:35)

Two earlier wordings, of 11:44:48 and 12:32:21, were replaced before anything was counted by them. The first had way A of rule 8 as the rival. It went because the order in which 0.7.0 fills a page was about to change: the best sellers of a small category show what a single buyer bought, so a product needs five customers in the 14 days. The second gave E and F the rows from orders of rule 9. It went because the product has one table of rows from orders, that of rule 11, step 1. By 12:43:35 rule 11 had been counted in the period. No figure of G, and none of E or F against NEW, had been counted in either period.

1. **Three ways against NEW of rule 11,** in the first four places and the first ten, with and without the next product, with 95% intervals. NEW itself is reported as right products of 100 places.
   - **G** looks at the page's own product alone. The row of step 1 of rule 11 and the row from views of this product times w, their scores added. Empty places follow steps 2 to 5 of rule 11. It does not remember what the visitor looked at, so page and gateway have the least to do.
   - **E** remembers the last ten products. The row of step 1 of each of them, added with the weights by place that rule 9 has, category 1/4, whole shop 0, and the rows from views times 1. The scores of the category's best sellers are those of the first ten that steps 2 and 3 give together. Empty places follow steps 2 to 5.
   - **F** is E without the rows from views.
2. **w of G** is one of 1/2, 1, 2, 4 and 8, the one with the highest geometric mean of the five sets in the earlier period, in the first ten places, of equals the smaller, and the same for all shops.
3. **Small shops, the point of it:** the two lots of rule 8, 63 of `cosmetics` and 242 of `marketplace`, each with about 2,000 orders. Both kinds of rows are built from the shop's own customers and visitors alone, the rows from orders as in step 1. w is the one of the five large sets and is not chosen again. Reported are the changes of G, E and F against NEW with intervals from draws of the shops, how many shops get better, stay the same and get worse, and the share of pages with a row from orders and with one from views.
4. **What the owner hands over:** how many lines of views each visitor has at each shop, and how large the file is, in lines and MB.
5. **There is no line to pass.** It is reported as it comes.

Settled before the count:

- A score is 1 / the place in the row, and the rows from orders weigh 1.
- A row from views is counted from views alone, of all days of the build, of products that somebody had bought, with the first 50 partners. Five visitors looked at both products, and another five at the first alone. A product that nobody had bought has none.
- The best sellers are live, of 14 days. What this visit has looked at is never shown, by NEW or by G. The page takes it out in its request.
- The small shops are dealt as in rule 8, with the same seed. E has w = 1 there, as in rule 9, and G the w that is chosen here.
- The file has a line `visitor,product,time` for each view, visitors numbered from 1, the time to the second (20 characters), not compressed. `marketplace` is one visitor in eight, and eight times that is reported for the whole shop.
- Reported beside it and judged by nothing: E with the rows from orders of rule 9, against NEW. There a customer's purchases are laid out by day and number, two within five places count as bought together, and a row goes by how often.
- **Seen before:** NEW, RIVAL, SHOP and D373 of rule 11 in the period, and there E and F without a least number of customers in the 14 days.

Added: w is 1.

## Rule 11: the steps of a product's page (12:32:21)

The steps are those of docs/DECISIONS.md, D440 and D441, as their author gave them at 12:01, with step 3 as changed at 12:10. The wording before that change was neither stored nor counted.

The page of product P, for a visitor without an order, at time t. Customers are counted once per product.

1. ROW: products that at least 5 customers bought before the build together with P in their whole history, while at least 5 customers bought P and not the product. Most such customers first.
2. CATEGORY, FORTNIGHT: products of P's category that at least 5 customers bought in the 14 days before t. Most customers first.
3. CATEGORY, EVER: all products of P's category bought before the build, most customers first, with no least number.
4. SHOP, FORTNIGHT: as 2, of all products.
5. SHOP, EVER: all products bought before the build, most customers first, with no least number.

Ties go to the lower ID. A product in several categories takes the one with the fewest products in the bundle, ties by name. A product without a category skips 2 and 3. Only products bought before the build can be shown. If P was not bought before the build, step 1 is empty. P itself, what was seen in this visit and what the list holds already are skipped.

NEW = steps 1 to 5. RIVAL = steps 2 to 5. SHOP = steps 4 and 5, what 0.6.0 gives a visitor without an order.

**Counted once in the period** at the five sets: NEW against RIVAL, in the first four places and the first ten, with and without the next product, with 95% intervals. The line is that of rule 8: at none of the five sets does the whole interval lie below 0, and the geometric mean is at least 10% more, both in the first four places and in ten. Reported and judged by nothing: NEW and RIVAL each against SHOP, NEW against D373 without a least number, and the same three at the two lots of small shops of about 2,000 orders.

Settled before the count:

- The build is made when the judged period begins. A customer is a session at YOOCHOOSE. The numbers of customers in steps 3 and 5 are those before the build.
- The category is the study's: each product has one, the last before the build. No product of these data is in several at once, so the one with the fewest products is not used.
- D373: the category's best sellers of 14 days with no least number, then all of the category before the build, the whole shop's of 14 days, and all of the shop before the build. This is the rival of rule 8.
- Pages, lots, what is right and intervals are those of rule 8. The small shops are dealt as in rule 8, with intervals from draws of the shops. The products on a page and the least number of five are a shop's own.
- Before the period the 28 days before it are counted once, only to compare with [fills.md](../fills.md) of the study. Nothing is chosen by it.
- **Seen before:** D373 and way A of rule 8 in the period. NEW, RIVAL and SHOP were not.

## Rule 12: how many days of views are enough (13:04:45)

1. **G and E** with rows from the views of the last 14, 28 and 56 days before the build, beside those from all views. The rows from orders, the weights (w = 1 for G, and E as in rule 10-3), the five visitors and five, and the empty places stay as they are. Nothing is chosen anew.
2. **At the five large sets and the two lots of small shops,** in the period, against NEW, in the first four places and the first ten, with the next product, with 95% intervals. For each number of days: the change against NEW, the share of pages with a row from views, and the size of the file.
3. **There is no line,** and no number of days is chosen by it. The report says in one sentence how many days give nine tenths or more of the gain from all views.
4. **If all of it is likely to take more than two hours,** only 28 and 56 days are counted.

Settled before the count:

- d days are the views from d x 24 hours before the judged period on. Of a visit that crosses this border only the part inside counts. Both numbers of five count the visitors inside alone.
- Only the rows from views change. Whether somebody bought a product goes by all orders before the build, step 1 by the orders of the whole history, and the best sellers stay.
- The gain is the change against NEW, the point estimate, and the part of it is the change with d days divided by the change with all. The five sets go together by the geometric mean, the two lots of small shops each by themselves. The sentence names the least number of days at which G and E, in four places and in ten, at the mean of the five sets and at both lots, all reach nine tenths, and each shop that does not reach it by itself.
- Reported beside it and judged by nothing: d days against all, with paired intervals.
- The file is that of rule 10-3: a line `visitor,product,time` for each view of these days, visitors numbered from 1, not compressed. `marketplace` is one visitor in eight, and eight times that is reported for the whole shop. For the small shops it is the median.
- The small shops have the lots, the seed and the intervals of rule 8, and the views of their own visitors.
- **Checked first:** the same program builds the rows from all days, and they must equal those of rule 10-3 entry by entry before anything is counted. The rows of each number of days are also read product by product from the raw events.
- **Seen before:** G and E with all views. In `bought.md`, rows of all events of the last 28 days against the mix at four sets, which `gate1.py` counted again. YOOCHOOSE with views that end a week earlier. No figure of G or E with 14, 28 or 56 days.

## Rule 13: what the visit has looked at stays in the lists, as on a real page (13:42:32)

1. **A page names its own product alone,** so only this product is taken out of its lists. The others that this visit has looked at keep their places. What is right stays as it was: a product looked at before is not.
2. **Three ways:** NEW, RIVAL, and G with w = 1 and all views, at the five large sets and the two lots of small shops, in the period, in the first four places and the first ten, with and without the next product, with 95% intervals.
3. **Reported:** G against NEW, NEW against RIVAL, and each of the three against itself with the products looked at taken out.
4. **There is no line.** If NEW against RIVAL does not hold any more by the line of rule 11 (at none of the five sets the whole interval below 0, and a geometric mean of at least 10% more, both in the first four places and in ten), it is told at once. The registered outcome of rule 11 is not changed by it.

Settled before the count:

- But for the products taken out, the three ways are those of rules 10-3 and 11 to the word: step 1, the rows from views, w, the least number of five, the live best sellers of 14 days and the order of the steps. The scores of G and NEW look at the page's own product alone already.
- The lists with and without the products looked at are compared on the same pages and persons, in pairs. The figures with them taken out must equal those of `rule10.tsv`, `rule11.tsv`, `small10.tsv` and `small11.tsv`, or the count does not stand.
- The geometric mean is that of the five large sets. Intervals come from 10,000 draws of the persons there and of the shops at the small ones, seed 42. The small shops are dealt as in rule 8.
- **Checked first:** some hundred pages are read plainly from the raw events with only their own product taken out, and the lists of the program must be the same, place by place, before anything is counted.
- **Seen before:** all figures of NEW, RIVAL and G with the products looked at taken out, and how often such a product stands in the first four places (`seen10.py`). How many are right when they stay had not been counted for any of the three.

## Rule 14: how old a file of views may be (13:42:32)

1. **The rows from views of G** are built from all views up to 1, 7 and 28 days before the build, beside those from all views up to the build. The orders and the best sellers stay as they are.
2. **At the five large sets and the two lots of small shops,** in the period, against NEW, in the first four places and the first ten, with the next product, with 95% intervals. What the visit has looked at stays in the lists, as in rule 13.
3. **There is no line.** For each shop it is reported how much of the gain is left with views 7 and 28 days old.
4. **The period itself is 28 days long,** so with views up to the build they are already some days old when a page is opened. How many is counted from the pages.
5. **If both rules are likely to take more than two hours,** rule 13 is handed over first, and here only 7 and 28 days are counted.

Settled before the count:

- The build is made when the judged period begins. Views d days old are all those from more than d x 24 hours before it, from the first day of the data on. Of a visit that crosses this border only the part inside counts, and both numbers of five count the visitors inside alone.
- Whether somebody bought a product goes by all orders before the build. NEW uses no views, so its lists are the same for all four.
- What is left is the change with views d days old divided by the change with views 0 days old, both point estimates. Where the second is small the part is unsteady. It is reported all the same, and said so.
- Reported beside it and judged by nothing: d days old against 0 days old, with paired intervals, and the share of pages with a row from views.
- The rows with views 0 days old must equal those of rule 10-3 entry by entry. The rows of each age are also read product by product from the raw events.
- Intervals and small shops are those of rule 13. The views are of a small shop's own visitors.
- **Seen before:** at YOOCHOOSE, the rows of the registered check against the mix with views 1, 7 and 28 days old, +16.9%, -9.3% and -25.5%, from a first look before these rules. All of rule 12. No figure of G with older views.

Added: the rows from views stay the same for the 28 days of the period. So 0 days old is a file given once a month, and 28 days old is its second month.
