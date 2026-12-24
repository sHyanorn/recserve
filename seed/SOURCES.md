# Seed for the converter of shop exports (temporary branch, not for main)

## Scripts

- `make.py PARQUET OUT` (Python 3.13, duckdb 2.0.1, tzdata; `python -I`) makes two weeks of exports for Shopify (orders and products), WooCommerce's plugin Advanced Order Export (default, all states, several items in one cell) and Shopware, with `truth1.csv` and `truth2.csv`. The seed is fixed. Week 2 has three more refunds (orders 26602, 26610, 26613) and SKU B00M0FK8UU renamed to B00M0FK8UU-N.
- PARQUET: https://huggingface.co/datasets/mpa326/open_ecommerce/resolve/7b85a3f506c0f860c61a9f2e8093decd3faf05d0/ordered_open_ecommerce.parquet, 157,824,903 bytes, SHA-256 1b67eef63692998c612b5df6cb14d1038f9ae4414ed53a17e1c63d3d744bf87e. The mirror says MIT; the original is Open e-commerce 1.0 (https://doi.org/10.7910/DVN/YGLYDY), whose terms were not checked. It holds purchases of real people under pseudonyms: nothing of it, and nothing made from it, goes into the repository. Tests use invented orders of invented products.
- Real in the files: who, which day (shifted by 1,484 days), which product, how many, the title at the time. Made: time of day, addresses, refunds 4%, partly refunded 3%, cancelled 2%, 12 test orders, till orders without an address 5%, guests 30%, SKUs missing 8%, shipping protection in 8% of the orders, addresses with a capital 2%. Titles change far more often than in a usual shop (1,787 of 2,805 variants had more than one).
- `shopify2.py ORDERS.csv PRODUCTS.csv [--without HANDLE ...]` is the trial's converter, 54 lines. Its faults: it goes by the part of a name before " - " and so gives 201 rows to a wrong product and loses 603 purchases of products that are for sale; an unknown Financial Status counts as a purchase without a word; a missing column is a KeyError; it overwrites its output.
- `compare.py` and `compare_products.py` count what a split kept against the truth. Usage: `compare_products.py truth1.csv for-sale.recserve.csv SPLITDIR` where the item is the product's handle.
- The trial's converter with `--without routeins`, week 1: 26,580 rows kept, of them 26,285 true purchases, 94 of a line that was refunded in part, 201 of a wrong product; 27,162 true (customer, order, product), 26,290 of them there, 603 missing though for sale.

SHA-256 of the Shopify files: orders_1 3fab4f3a036618da627d67a3ef6f08b98f719b0d6bd75a75584ff698e0bbf415, orders_2 ec3bbf87e80d39768ef7148b566fde05dddd487366a532abc623a06d51ab8164, products_1 1a1c6791029fe86b568e9c64353233bf92cfc840df61d2bdf67b38b0c892d089, products_2 c4916066d2dde08e42e352fde70b333d72d9ac07c2a98236954f5d1181e16663.

## Facts with a source

Shopify, https://help.shopify.com/en/manual/orders/export-orders:
- "In your order CSV file, orders with multiple line items display their additional line items on separate lines. Many of the fields are left blank to indicate that multiple items were purchased on the same order."
- "Cancelled at | The date and time the order was canceled at."; "Refunded Amount | The amount of any refund applied to the order." There is no column for the refund of a line.
- "A CSV file with UTF-8 encoding is the only file format that can be used to import to or export from Shopify."
- The first step of an export: "Sort and filter your orders."
- "The order export CSV displays historical data from when each order was created, not current product information." It stands beside the compare-at price; that old orders keep an old SKU and an old title is inferred from it.

Shopify's products export has two headers, an older one (Handle, Variant SKU, Option1 Value, Status) and a newer one (URL handle, SKU, Option1 value, Status), each seen in three published samples.

In 20 published samples of the wide orders export, seen as search excerpts and partly written by hand, the later lines of an order carry Email and Created at in 17, one of the two in 2, neither in 1. Financial Status is empty there in 18. So both forms must be read: take the address, the time and the status from the order's first line, by Name. Those files may hold real customers: do not open or copy them.

WooCommerce, plugin Advanced Order Export 4.1.5, https://downloads.wordpress.org/plugin/woo-order-export-lite.zip, SHA-256 8f7d68dfd4cf69c0790a88084ebe4fd22103d72f50d080522e322522de7966c3:
- classes/admin/class-wc-order-export-manage.php:228 the default states are pending, processing, on-hold and completed; :274 comma; :279 UTF-8; :358 `Y-m-d`; :359 `H:i`; :382 each row repeats the order's columns.
- classes/core/class-wc-order-export-order-product-fields.php:199 "Quantity (- Refund)" is the quantity less what was returned, so 0 for a line returned in full; :245 the SKU is the product's present one.
- classes/core/class-wc-order-export-order-fields.php:366 an order without an account has 0 as Customer User ID.
- classes/formats/abstract-class-woe-formatter-plain-format.php:116 the setting that puts several items into one cell.
- WooCommerce's own report (Analytics, https://woocommerce.com/document/woocommerce-analytics/orders-report/): "Refunded orders have two rows in the report". Not tried.

## From memory or inferred, without a source

- Shopify: Payment Method of a test order is `bogus`; an order at the till can lack the address; a cancelled order can still be `paid`, so Cancelled at counts; options are joined with " / ", and a line's name is "Title - Options".
- Shopify: how a shipping insurance app's item appears (name, SKU, in the products export or not, `Lineitem requires shipping`).
- Shopware: the contents of a cell of lineItems, the time's form, where refunds stand. No real file was seen.
