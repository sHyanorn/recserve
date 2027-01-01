# Baseline bundle

Builds the baseline bundle of docs/SPEC.md §8 from the files of `make data`, or of your own (below): item vectors from implicit-feedback ALS on the train split, or with a ranker on all three (D145), with the settings recorded for the category once chosen on its valid split (D058), and b7ff0634dd7b's for a category with none recorded or with `--baseline`; a co-occurrence table and a popularity list. Dependencies are locked in `uv.lock`; the seed and all parameters are constants at the top of `build.py`. The same inputs, Python version and CPU type give the same version; the version is a hash of every file in the bundle.

```bash
uv run python shopify.py ORDERS PRODUCTS OUT  # the two CSV files split.py reads from Shopify's exports of orders and products (docs/SHOPS.md, D170)
uv run python split.py CSV DATA        # the three split files from one CSV of your own events (below)
uv run python build.py DATA OUT        # prints the version; writes OUT/<version>/
uv run python build.py DATA OUT --encoder onnx  # with user_encoder.onnx, the ALS fold-in of the history at length 1 (D026, D058, D140)
uv run python build.py DATA OUT --encoder onnx --ranker  # also a ranker.onnx, trees or in a small shop a linear score, that learns from the newest file (D160, D162), and the rest from all three (D145)
uv run python build.py DATA OUT --category Musical_Instruments  # another category's split; --baseline for b7ff0634dd7b's ALS settings
uv run python build.py DATA OUT --encoder onnx --cutoff T --ranker-from B  # from every event before T, with the ranker of the bundle B
uv run python build.py DATA OUT --encoder onnx --ranker --stream 14 --recency --retention 365  # for gateways with -history-retention 8760h (D081)
uv run python build.py DATA OUT --vectors-from DIR --ranker --stream 14 --recency --retention 365  # with the model of seqrec export-model in DIR in place of ALS's vectors (below, D120)
uv run python compare_bundles.py DATA A [B] --category Shop  # what the bundles of the gateways A and B show of what customers buy next, against the best sellers (below, D123, D156)
uv run python mail.py CONTACTS PRODUCTS SHOP OUT  # a row of products for each contact of the shop's e-mail tool, by the lists of the gateway that runs (docs/SHOPS.md, D454)
uv run python retention.py DATA --recency  # that ranker trained without and with --retention 365, scored on one seeded share of the users, held out of both
uv run python als_grid.py DATA ITEMS_IDS OUT  # the ALS grid on the valid split (docs/registration/m8-freshness.md, 6.1)
uv run python fresh.py DATA ITEMS_IDS OUT  # the popularity reference on the valid split for each window (6.2)
uv run --with openpyxl==3.1.5 python own.py WORK OUT --sheet NAME --weeks DATE...  # what a request's own does on weeks of a real shop, by a gateway's answers (D093, make bench-own); own_posthoc.py reads them again
uv run --with openpyxl==3.1.5 python pages.py DATA WORK OUT --step choice  # what an item page and a customer without a history are best shown, on that shop and on Musical_Instruments (D099, make bench-pages); pages_posthoc.py reads its bundles again
uv run --with openpyxl==3.1.5 python pages_people.py -h  # what an item page tells about one customer, and what the rule against it costs (D415, make bench-pages-people)
uv run --with openpyxl==3.1.5 python shelf_people.py WORK OUT  # what a customer's own shelf tells of the one other buyer of a product (D417); needs bin/gateway
uv run --with openpyxl==3.1.5 python shelf_rules.py -h  # what a list tells of another buyer under each rule against it, and what each finds (D420 to D423); needs bin/gateway
uv run --with openpyxl==3.1.5 python sellers.py WORK OUT  # best sellers counted by events and by customers, on that shop and on a site's clicks (D107, make bench-sellers)
uv run --with openpyxl==3.1.5 python short_histories.py -h  # what the length of a user vector and the rerank for diversity cost customers with one order, on three shops, and the check on two Amazon categories (D140 to D142)
uv run --with openpyxl==3.1.5 python bundle_age.py -h  # what a bundle's age costs, and the check of the bundle of every order (D145 to D147); bundle_age_posthoc.py asks its answers again
uv run --with openpyxl==3.1.5 python mail_age.py -h  # what a file of lists for a shop's e-mails still finds 7 to 28 days after its export, beside the best sellers of that day (D453); needs bin/gateway
uv run --with openpyxl==3.1.5 python rankers.py -h  # where the items that customers buy are lost, what other rankers make of the same candidates, and the check of the ranker of trees on new data (D160 to D164); rankers_posthoc.py asks its answers more
uv run --with openpyxl==3.1.5 python again.py -h  # which order of a customer's own items and new ones shows a shop's customers most of what they buy, theirs from before included (D190 to D194)
uv run --with openpyxl==3.1.5 python own_lists.py -h  # what simple lists of a customer's own purchases get beside `own` "auto" (D164)
uv run --with openpyxl==3.1.5 python own_auto.py -h  # where `own` "auto" loses against the best of those lists, and which change gets it back (D239 to D244)
uv run --with openpyxl==3.1.5 python share.py -h  # the repurchase share through the builder and the gateway, beside those of 0.5.0 (D245)
uv run --with openpyxl==3.1.5 python partner_lists.py -h  # the ranker's column from an item's partners through the builder and the gateway, beside the study's replay and 0.5.0 (D283, D284)
uv run python partner_cost.py -h  # what that column costs a request, and what the result cache finds, beside 0.5.0 (D286)
uv run --with openpyxl==3.1.5 python small_shops.py -h  # why `own` "auto" loses against simple lists in small shops, and which change mends it (D246 to D250)
uv run --with openpyxl==3.1.5 python small_column.py -h  # what a column of 5 or of 10 partners and the best sellers of 7 days do in small shops, and the replay of the sides of 0.6.0's registration (D289, D290, D293)
uv run --with openpyxl==3.1.5 --with pyarrow==22.0.0 python small_lists.py -h  # where the small shops of 0.6.0's judged run lose to a simple list and why, and which way mends it (D343 to D348, D353 to D356, D439)
uv run --with openpyxl==3.1.5 python general_row.py -h  # the general weights of a small shop's own items in the product beside the study's, what the fiftieth customer who buys again changes, and what a shop gets by the repurchase share alone (D259, D260, D274)
uv run --with openpyxl==3.1.5 --with pyarrow==22.0.0 python shape.py -h  # the shape of orders that nobody here has read, before the first judged day (D261 to D266, D277)
uv run --with openpyxl==3.1.5 --with pyarrow==22.0.0 python candidate.py -h  # the registered confirmation of 0.6.0's candidate, and how often its rule is right (docs/registration/candidate-060-2.md)
uv run --with openpyxl==3.1.5 python partners.py -h  # where new items are lost that BM25 between items finds, the ways to find them, and the simple lists beside them (D251 to D257)
uv run python new_lists.py -h  # what best sellers and BM25 find among items new to the customer at D164's two Amazon categories
uv run python build_time.py WORK OUT --old TREE  # how long the build takes on made-up shops, beside the builder of another tree, and how long the gateways take to start and to answer (D147, D150)
uv run python together.py -h  # what counts of what is bought together are worth, alone and through the ranker, and their check on new data (D150 to D153)
uv run python verify.py OUT/<version>  # checksums, shapes, the ranker check, golden cases
uv run pytest                          # verify.py on hand-written bundles; split.py, build.py, the grid and the stream state on small data; testdata.py against the committed files
uv run python histories.py DATA ZERO_CORE  # test events' histories in recserve's data and in seqrec-lab's; ZERO_CORE is the 0-core Video_Games.csv.gz
uv run python testdata.py ../../internal/onnx/onnxtest/testdata  # the Go tests' ONNX models and SHA256SUMS
```

## Your own data

[README.md](../../README.md#your-own-data) gives the steps from an export to a served bundle. This section gives the rules of `split.py`, which `make split` runs, and the format of the three files it writes and `build.py` reads. In the image `recserve-bundle`, `split`, `build` and `verify` stand for `uv run python split.py` and so on.

### From one CSV

```bash
uv run python split.py orders.csv DATA --category Shop --for-sale for-sale.csv  # --user-column, --item-column, --time-column and --quantity-column name columns it does not find
uv run python split.py orders.csv DATA --time-format '%m/%d/%Y %H:%M' --timezone Europe/London  # times as a spreadsheet writes them, 12/1/2010 8:26
```

- **Take out first** what is no customer's purchase. Every row left counts as a purchase of its customer, and its item can be recommended.
  - **Unpaid, refunded, cancelled and test orders:** filter them out in the shop's own admin before the export, the unpaid ones because somebody could place them for nothing to see what others bought. Shopify writes an order's status on the first line of the order only, so deleting rows by status in a spreadsheet leaves the other lines of that order in. Rows with a quantity of 0 or below are left out for you. If a column that the split does not read holds `refunded`, `returned`, `cancelled`, `voided`, `expired`, `failed`, `declined`, `chargeback`, `credit note`, `test`, `pending payment`, `on hold` or `unpaid`, the output says which column and how many rows, and that they were taken (D226). So it does for a date in `Cancelled at`, and for `true`, `yes` or `1` in a column such as `is_refunded` or `is_test` (D481). It knows these words in English alone: in another language, filter such orders out in the shop's admin before you export. `pending` alone is not named, since a paid order's delivery can be pending too.
  - **Postage, fees and manual entries:** `--for-sale` takes out the rows of each item that its list does not hold, and no others. A fee that the shop sells as a product, such as shipping insurance, gift wrapping or a gift card, is in its list of items: take it out of the list, and its rows go with it. Without `--for-sale`, delete all these rows yourself. The list may be WooCommerce's export of products with `ID`, `Name`, `Published` and `Categories`, of which the published ones are for sale. If your orders name the products by their SKU, call that column `SKU` in the orders too and add `--item-column SKU`. `Published` is read in every list that has it. It holds WooCommerce's 1, 0, -1 and 2, or `TRUE` and `FALSE` as in Shopify's older export, where an empty cell has what the product's first line says. Anything else stops the split: write 1 for a product on sale and 0 for another. If another column says `draft`, `archived`, `private` or the like, or holds WooCommerce's numbers under a name in another language, some of them -1 if the list does not begin with `ID`, a `warning` names it: these products were taken as for sale (D480).
  - **Guests,** if the shop writes them under one ID, as WooCommerce's 0. The output names a customer with more than 5% of the rows.
- **The CSV** is in UTF-8, which `iconv -f cp1252 -t utf-8` makes from most spreadsheets' CSV, separated by commas, with a header. The columns are found by their usual names, as `customer_id`, `Customer ID` or `user_id`, `StockCode`, `sku` or `product_id`, and `InvoiceDate`, `created_at` or `timestamp`; `NAMES` in `split.py` lists them. If two could be meant, for the quantity too, it asks for one by its option. Of `Quantity` and `Quantity (- Refund)` it takes the second, which has the returns taken off. It knows that one with `Qty`, in the plural and by the plugin's German, French, Spanish and Dutch names too, which `NET` lists (D491).
- **Times** are ISO 8601, epoch seconds or epoch milliseconds, or in the format `--time-format` names in [strptime's codes](https://docs.python.org/3/library/datetime.html#format-codes). One without a zone is taken in `--timezone`, or else as UTC. The output says which form it read. All rows have one form, and lie between 1990 and a day from now. A date as 12/1/2010 without a format is refused, since the first number may be the month or the day: the message shows both dates and the format for each. If no day in the file is above 12, a format named may still have the two exchanged, and the output says so with the dates as read. A date in digits only, as 20251231, is refused too.
- **Left out and counted**, a row under the first that applies: rows without a user, which are empty or hold `NULL`, `NaN`, `None`, `NA` or `\N` in any case; rows with a quantity of 0 or below, as cancellations and returns have, if there is a column `Quantity`, `qty` or the like, with a minus written `-1`, `−1`, `1-` or `(1)` (the purchase that was cancelled stays; a column that holds no number is not used, and the output says so); rows of items that the `--for-sale` file does not list, a CSV with the item column; and rows that repeat another's user, item and time, which the gateway takes as one event.
- **A quantity that is no number**, as `-1 pcs`, `n/a` or an empty one, keeps its row: it counts as a purchase, and the output counts such rows and names the first three with their lines. A purchase left out would be offered to its customer again, and a return that counts adds to a purchase of theirs that is there anyway (D110). Write those that are returns as `-1` and split again.
- **A quantity under another name,** as `Menge` or `Qty Ordered`, is not read, and its returns count as purchases. A `warning` names each column that may be it, with the rows of 0 or less: one of whole numbers alone, some below 0 and more than half above 0. Name the quantity with `--quantity-column`, in each later round too. A column in which a return is 0 and nothing is below 0 brings no warning (D477).
- **IDs** lose the blanks around them, in both files, and the output says in how many rows. A request gives the ID without them. An item that is empty or one of the words above is refused, and so is an ID as 5.90123E+12, a long number that a spreadsheet has rounded: format its column as text and export again. One that ends in `.0`, as pandas writes a column of numbers if a cell is empty, is taken as it stands and gives a warning, since requests must then name it so too (D393). Several items in one cell are refused too, since the file needs a row for each: an ID with a line break in it, and one that is made of the items of other rows with nothing but marks and blanks between them, as `sku-07 / 2x sku-12`. `red/blue` passes, since red and blue are no items, and a set with such an ID passes if the `--for-sale` file has it. A customer whose ID really is `NA` or `NULL` is left out with those who have none: give them another ID.
- **Which orders:** those that are paid and that their customers still want. In WooCommerce these have the status `Processing` or `Completed`, and with cash on delivery `Completed` alone. One that nobody has paid, as with `On hold`, could be placed for nothing to see what others bought (D415).
- **An order later than now** gives a warning with both times, as most likely `--timezone` is missing or wrong.
- **An export that breaks off:** if the newest order is 3 days or more older than the file, a warning says so where the export goes back a year, the shop was not without an order for so long in the year before, and it usually has 10 orders or more on these days together (D391). A smaller shop has to look at the date itself. The file's own time counts. A copy that lacks it, as one by `cp` or `iconv`, makes an old export look like one that broke off, and `touch -r old.csv new.csv` gives it back.
- **The last export:** `--last DIR`, the directory that the last export was split into, stops the split if under 90% of its rows since this export's first are here again, a row of an item no longer for sale among them. It says which of customer, item and time is written another way, or that orders are missing, with a row of each export. It stops too if a day with 20 customers or more in the last export has half of them or fewer again, as when a month is missing; days with fewer are taken together until they have 20. The output says how many rows are gone and of which days, how many are new, and which items of the `--for-sale` file are back, those with rows from the time of the last export that its files do not have. An old list does that, a right one after an old one, an item that is on sale again, and a whole export after one that lacked orders. It also says if the file is that of the last export, letter for letter (D225), and warns if more than half of the last export's categories are gone (D308). It stops too if this export has no `--for-sale` file and the last one had one, or files of the last one are gone, so that nobody knows (D431). `--last ''` compares with none (D154, D174).
- **A list that lacks what sells:** if the `--for-sale` file lacks a fifth or more of the items that sold in the last 30 days, ten at least, the split stops: the list may be one page of a longer one, or write its IDs another way. If it is right, as in a shop whose items sell out in days, add `--whole-list`. From a tenth on the last line of the output is a warning. Neither the split nor a swap takes the rows left out for lost orders (D174).
- **Said besides:** how many customers, and how many items, are in the file under IDs that differ in capital letters alone, as `Jane@example.com` and `jane@example.com`, which count as different ones; how many items of the `--for-sale` file no row names, which the bundle cannot recommend; how many items first sold in the last 7 days of the export and are not in that file, as with a list left from the export before; how many customers of the last year bought no item that seven customers bought, whose lists without `own` are the best sellers; and the share of the newest rows that are an item their customer had bought before, with the `own` to send for these. Where under a tenth of all rows are of items that seven customers bought, it names a number for `own` (D423). Else, from 5% on, it says that `"own":"auto"` in a request is worth trying. Four shops with 5.5% to 45% had 1.2 to 1.5 times the right items of `"own":5` with it, two of them on the data that chose it, and one with 19% had 1.04 times, so the share alone does not tell what yours will gain ([table](../../bench-results/again/repeats.md), D188).
- **Purchases in place of an export:** with `--since MS`, the end of the last export in `Shop.exported`, the CSV is what `ingest -purchases` writes, and the new files are those of `--last DIR` with these purchases, by its list of items for sale or by a new one behind `--for-sale`. `weekly.sh` without a CSV does it ([how](../../docs/RUNNING.md#a-round-without-an-export)).
- **Days without an order:** with `--last` the days since the last export, and without it the last 28, are held against the same weekdays of the 8 weeks before. If the days that follow one another without an order usually have 10 or more together, a warning names them ([how often](../../bench-results/weekly/report.md)). A weekday on which the shop never sells is none of them (D300).
- **A column of customers that holds none:** without `--last` the last line is a warning if the column has under 100 values with 50 orders each or more, or one value with over half of the rows, as a country's has. It gives three values, and the column that looks more like customers, if there is one (D303).
- **The cut** is by time: the oldest 80% to train, the next 10% to valid, the newest 10% to test, each moved to the nearest place where the time changes, so that rows of one time are in one file.
- **Refused**, with the file, the line, what was found and what is expected, and nothing written: a row it cannot read, a file with no row left, with the first item that is not for sale and one of the list if that is why, one with fewer than three different times, one with fewer than 20 users of the newest file who also have events in the oldest within the 365 days before the newest begins, which the build with `RETENTION=365` needs, with about how many orders it takes (some 1,000 are enough to build a bundle, and 400 often too few, D228; whether it is worth it is another question, for which an item should have about 10 rows, D249), and one in which fewer than 20 of those lack 10 items or more for the build to rank, with the number of items that takes. An export of many years fails on the first count, as its middle 10% alone spans a year: export the last two or three. A file that exists is never overwritten. DATA and the category hold letters, digits and `. _ + @ -`, DATA also `/`, since make takes no blank in them and `-preload` no comma.

### The three files

| File | Holds | A row |
|---|---|---|
| `Shop.train.csv.gz` | the oldest events, about 80% | `1042,sku-07,1,1772409600000` |
| `Shop.valid.csv.gz` | the next 10% | `1043,sku-12,1,1794268800000` |
| `Shop.test.csv.gz` | the newest 10% | `1042,sku-31,1,1797292800000` |

Beside them the split writes, if there is a `--for-sale` file, `Shop.left-out.json`: the number of rows that it left out, that of their items and the time of the oldest, which the build counts in the manifest (D174), and the items that it lists, since a round from purchases takes no others (D430). `Shop.for-sale.sha256` is the checksum of that file, for the next export (D225). If that file has a column `categories`, `Shop.categories.json` names the items of each, from which the build makes `categories.json` (D308). `Shop.names.tsv` has the items' names, cut to 80 characters, for the last lines of `weekly.sh`, if the export has a column such as `Description`, `Title` or `Product name`, or the list one of these or `Name` (D302). `Shop.exported` holds the time of the export's last order, if its zone is known, for a round without an export (D321).

`build.py` reads three files in DATA, `C.train.csv.gz`, `C.valid.csv.gz` and `C.test.csv.gz`, where C is the name given to `--category`, any name, Video_Games by default. Each is a gzip-compressed CSV whose first line is `user_id,parent_asin,rating,timestamp`, followed by a line per event: the user, the item, a rating that nothing reads, and the event's time as an integer count of milliseconds since the Unix epoch, the unit of `/v1/events` and of the popularity and stream windows. The gateway's `-preload` and `-test-split` read the same files. The build and the gateway refuse a file with other columns, a row without a user or an item, a time that is not an integer and a time before 1e11, in 1973, as one in seconds; each error names the file, the line, what was found and what is expected. A row may stand in the three files once: `split.py` leaves repeats of the same user, item and time out, and in files that you write yourself the build would count such a row twice where the gateway counts it once. Items of all three make up the catalog. `--dataset NAME` gives the name the manifest's `dataset` holds, C by default.

The files split the events by time. Without a ranker the vectors, the co-occurrence table and the popularity list come from train. `--ranker` learns first, on vectors of train and valid, with labels from test, whose first event must come after valid's last (D160); then the bundle is made of all three files, so that an item first sold in test has a vector too (D145). `--cutoff T` leaves the events from T on out of both, and where that is all of test, the ranker learns from valid, on vectors of train. The 20 golden cases are test users with events that the bundle was made of, who leave at least 10 items of the catalog without one, the 10 a case ranks, so at least 20 such users must be there. The manifest's `train_cutoff_ts` is the last event time that the bundle was made of, and the gateway refuses a bundle whose cutoff is not before the first event of its `-test-split`. `uv run pytest` builds and verifies a bundle from 50 events per file (`test_own_data`).

```bash
uv run python build.py ~/shop out --category Shop --dataset shop-2024 --encoder onnx --ranker --stream 14 --recency --retention 365
uv run python verify.py out/<version>
```

## A model trained on your own orders

[seqrec-lab](https://github.com/sHyanorn/seqrec-lab) trains models that read a customer's purchases in their order, on the oldest of the three files, compares them and writes the one that scored highest as a directory. Begin with the default bundle: on the orders of three shops such a model brought no more of what returning customers bought ([figures](../../docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24)). The build takes it with `--vectors-from` in place of the ALS vectors that it makes itself. The counts, the best sellers and the ranker are made as for every bundle. It takes git and [uv](https://docs.astral.sh/uv/) besides Docker. In the directory of [README.md](../../README.md#your-own-data) with `orders.csv` and `for-sale.csv`, on linux/amd64:

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 split orders.csv day1 --for-sale for-sale.csv
git clone https://github.com/sHyanorn/seqrec-lab
cd seqrec-lab
uv sync --locked --extra cpu                             # --extra cu132 with an NVIDIA graphics card
uv run seqrec compare ../day1/Shop.train.csv.gz          # says first how long it may take
uv run seqrec export-model ../day1/Shop.train.csv.gz     # its last line names own/Shop.train/export/<model>
cd ..
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 build day1 day1/bundle --category Shop --vectors-from seqrec-lab/own/Shop.train/export/<model> --ranker --stream 14 --recency --retention 365
docker run -d --name recserve -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 ghcr.io/shyanorn/recserve-gateway:0.7.0 \
  -admin-addr :8081 -bundle day1/bundle/<version> -history-retention 8760h \
  -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz
curl -s localhost:8080/v1/recommend -d '{"user_id":"1042","k":10}'
```

From source, give `make bundle` `VECTORS_FROM=DIR`, DIR from the repository's root, in place of `ENCODER=onnx`.

- **Train on `Shop.train.csv.gz` alone.** The ranker learns from the newest file, or from the middle one with the `--cutoff` of [a comparison](#which-bundle-to-serve), and a model that has seen it is refused.
- **If a simple method is best** in `compare`, as BM25 or the best sellers, no model that it trained is worth serving on these orders; `export-model` stops if it was the best sellers. Build the default bundle, as README.md does, and ask [whether it beats the best sellers](#which-bundle-to-serve).
- **Before you serve it** in place of another bundle, [compare the two](#which-bundle-to-serve).
- **Each week,** split the new export and build with the same `--vectors-from`, then load the files and swap as in [The next export by hand](../../docs/RUNNING.md#the-next-export-by-hand). The build says how many days the model is behind the new train file and how many items have no vector. Those are found by the counts and the best sellers.
- **Each month,** or when many items have no vector, run `seqrec export-model` on the new `Shop.train.csv.gz`, without `compare`: it takes the loss, the settings and the number of epochs that the comparison chose. To compare again, give both commands another `--dir`.
- **Its item vectors end with the oldest file.** An item first sold in the newest fifth of your export has none and is found by the counts, where a bundle with ALS's vectors has one for it. What that costs a shop was not measured.
- **Refused besides:** a directory with a file missing or changed, and a model of other orders. The build looks for the ten longest histories of the model's `golden.jsonl` in your orders and must find five: in each a run of ten different items, or of a third of the history with three different ones, that one customer bought in the same sequence. New weeks, lost weeks, items gone and 5% of the rows deleted leave enough of them (D125). If more is missing and your own model is refused, train it on the new train file.
- **What it costs:** on a 4-vCPU cloud VM, `compare` expected 0.9 to 1.7 hours for a train file of 479,144 rows and 4,880 customers, and `export-model` takes one of its three trainings. The gateway spends 2 ms on a customer's vector where ALS's takes 0.01 ms, and 12 ms with the largest model that `compare --settings all` can choose, which answered 150 requests a second within 50 ms (D122).
- **Of a customer's purchases only those are read** whose vector comes from at least seven customers (D422). The model is trained on customers with at least five different items, up to its last order. So the older it is, the less is read, and a purchase of an item without a vector is not read at all: at an electronics shop that was 1,565 of the 7,416 items that seven customers had bought. A customer of whom nothing is read gets the best sellers, in full, with `"coverage":null`.

## Which bundle to serve

A bundle with a ranker has learned from all three files, so it knows what customers bought in the newest one. To ask about a bundle, build it once more with `--cutoff T` added to the command, where T is the time that the split printed for this. That leaves the newest file out, and a gateway given it as `-test-split` refuses a bundle that has seen it. Serve the one without `--cutoff`.

**With one bundle,** ask whether it beats the best sellers. Start a gateway on the one built with `--cutoff`, and ask that gateway for every customer of the newest file, or for 20,000 of them drawn at random if it has more (D197), at the time of their first order in it, and for a stranger at the same time, without the items that the customer had. A stranger gets the best sellers:

```bash
docker run -d --name bundle-a -v "$PWD:/data:ro" -p 127.0.0.1:8090:8080 ghcr.io/shyanorn/recserve-gateway:0.7.0 -bundle day1/bundle/<version> \
  -history-retention 8760h -test-split day1/Shop.test.csv.gz -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz \
  -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0
docker run --rm --network host -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 compare-bundles day1 localhost:8090 --category Shop && docker rm -f bundle-a
```

It says that the bundle beats the best sellers, that it does worse, or that the file cannot tell, by the 95% interval of the difference and at least six customers for whom the two differ. If the bundle does not beat them, the last line says what you can show today with what you have. The last table asks whether it is better than a list that you can write yourself: what the customer bought most often, of equals what sold more in the last 14 days, and then the best sellers. There the bundle answers with `"own":"auto"`, and items that the customer bought before count too (D392). The sentences go by the row of all customers, and the row of those with several orders is there to look at. The gateway that serves cannot be asked: its bundle has learned from the file (D156).

**One run is not enough to decide.** About 5% wrong words hold for one sentence, and for other customers of the same weeks ([simulated](../../bench-results/compare-bundles/verdicts.md), D390). A run says two sentences with one bundle and five with two, and lists trade places over the year. So ask once more on the orders from before the `--cutoff`, which share none with this file, and with 1,000 customers or more twice more. The files of `day1` have them:

```bash
zcat day1/Shop.train.csv.gz day1/Shop.valid.csv.gz | awk 'NR == 1 || !/^user_id,parent_asin,/' > earlier.csv
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 split earlier.csv day0
```

Then build, start the gateway and compare as above, with `day0` for `day1` and the `--cutoff` that this split prints. For a third run take the files of `day0` and split into `day00`, since the split overwrites nothing. `earlier.csv` is meant to end where it does, so if the split says `export again` or that the file `broke off`, that is no matter here. The next week's export helps little, since its newest tenth is nearly the same. If the bundle were only as good as the other list over 13 months of a wholesaler, this many runs would all say that it beats it ([record](../../bench-results/compare-bundles/months.md)):

| customers in the newest file | one run | two | three |
|---:|---:|---:|---:|
| 40 | 2% to 3% | 0.1% | 0% |
| 200 | 6% to 7% | up to 0.7% | 0% |
| 1,000 | 20% to 23% | up to 7.5% | up to 1.2% |

It has a price. If the bundle truly finds 1.2 times the new items, with 200 customers one run says so in 59% of the cases, and two both do in 36%. So a bundle that does not get the word twice may be better all the same.

**With two bundles** built from the same three files, both with `--cutoff`, start a gateway on each beside the one that serves: `bundle-a` on the kind of bundle that you serve now, `bundle-b` on the other. The third command waits until both have loaded their files, five minutes at most, and asks both:

```bash
docker run -d --name bundle-a -v "$PWD:/data:ro" -p 127.0.0.1:8090:8080 ghcr.io/shyanorn/recserve-gateway:0.7.0 -bundle day1/bundle/<version> \
  -history-retention 8760h -test-split day1/Shop.test.csv.gz -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz \
  -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0
docker run -d --name bundle-b -v "$PWD:/data:ro" -p 127.0.0.1:8091:8080 ghcr.io/shyanorn/recserve-gateway:0.7.0 -bundle day1/bundle/<other version> \
  -history-retention 8760h -test-split day1/Shop.test.csv.gz -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz \
  -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0
docker run --rm --network host -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 compare-bundles day1 localhost:8090 localhost:8091 --category Shop && docker rm -f bundle-a bundle-b
```

It counts, of the ten items each customer is shown, those that they buy in that file and never bought before, and gives the difference with its 95% interval over the customers. If the interval holds 0, or fewer than six customers got more or fewer right items from one than from the other, the file cannot tell the bundles apart, and you keep A, the kind you serve, unless B has newer orders or items. Each is set against the best sellers and the simple list besides. A small shop often gets that answer. Of files with 20 customers 26% name a bundle that finds twice as much, as a mean over 12 kinds of file: under 1% at a retailer and 31% to 85% at a wholesaler. With 1,734 customers a loss of 8% showed and one of 2% did not (D123). It understates ALS, whose vectors come from the oldest 90% of the orders here and from all of them in the bundle that you then serve, while those of an exported model end at 80% in both. It gives no verdict if a bundle was built without `--cutoff` or is not in `day1/bundle`, a gateway is not ready in time, a request fails, an answer is degraded, or the two hold different events of a customer, as when one was started without a file. An item that one of the bundles does not know, as one first sold since it was built, is no such difference (D156). The gateways then stay for you to look at: `docker logs bundle-a` says what became of it, and `docker rm -f bundle-a bundle-b` removes them before you start again. Build the kind you keep once more, without `--cutoff`, and serve that. From source it is `make compare-bundles DATA=data/shop CATEGORY=Shop A=localhost:8090 B=localhost:8091` (D127), without `B` for one bundle. With one gateway nothing shows that it was started without one of the files.

**With the ranker and without it:** if the build says that its ranker does worse than none and counted 200 customers or more, start both gateways on that bundle, and `bundle-b` with `-experiment no-ranker -arms all=retrieval:100` besides, which leaves the items in the order in which they were found. Leave the ranker out only if B does better, by giving the gateway that serves the same two flags. That the file cannot tell a bundle from the best sellers is no reason to: on UCI Online Retail II the answers without the ranker held 0.54 times as many right items (0.50 to 0.58), and did worse than the best sellers.

It tells what customers buy anyway. What a bundle sells shows only in an A/B test, and the gateway's own compares ways to rank one bundle: for two bundles, run a gateway on each and split your customers between them yourself.

`make seqrec-bundle` and `export_seqrec.py` are for something else: they repeat the export of one run of seqrec-lab's published study on Video_Games (D056, D064), and take no orders of yours.

## Other ALS settings

A shop's bundle is built with 64 factors, a regularization of 0.05 and an alpha of 1. On the orders of a cosmetics shop 256, 0.01 and 100 showed customers with two orders or more 1.125 times the items that they bought next (1.081 to 1.171). With the ranker of trees it gave that shop's customers no more on its earlier orders (+0.1%, -3.0% to +3.3%, [table](../../bench-results/als/choosing.md)). On two other shops the default was the best of six ([record](../../docs/BENCHMARKS.md#a-sequence-model-gorse-implicit-and-the-best-sellers-on-three-shops-orders-2026-12-24)). The build takes the settings from the name that the three files start with, and `Video_Games` has these. So split the same export once more under that name, and build beside the bundle that you have:

```bash
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 split orders.csv day1-wide --for-sale for-sale.csv --category Video_Games
docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.7.0 build day1-wide day1/bundle --category Video_Games --dataset Shop --encoder onnx --ranker --stream 14 --recency --retention 365
```

Then [compare the two](#which-bundle-to-serve), with this one as `bundle-b`. The files of `day1` serve for both, since the split gives the same rows under either name. Serve it if the last lines say `Serve B`, and ask again with the next export, since this file has then made the choice. It takes many returning customers to get that answer: on the cosmetics shop's orders up to 2020-01-03, with 1,541 of them in the newest file, `compare-bundles` could not tell the two apart (1.08 times for these customers, 1.00 to 1.17). `deploy/weekly.sh` builds with the default settings, so make the weekly round [by hand](../../docs/RUNNING.md#the-next-export-by-hand), with `--category Video_Games` in its split, `--category Video_Games --dataset Shop` in its build, and `Video_Games` for `Shop` in the names of the files that it loads.
