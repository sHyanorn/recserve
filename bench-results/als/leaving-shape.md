# Does a shop's own number say which setting of ALS suits it?

`leaving.py shape` at 1ccbc74. Density is different pairs of customer and item over customers times items; bought again is the share of the purchases that are the customer's second or a later one of the item, on the orders that a build reads, the median of a data set's bundles. The right items of the 28 days, without `own`, are those of [D223's bundles and small shops](lead-seen.tsv) and, of D164's four sets, of `leaving.py read`. The reason to look at density was written down before these figures (docs/DECISIONS.md, D233); the others have none.

## Between the data sets

| data | bundles | density | items a customer | customers an item | bought again | the other setting always, against the default |
|---|---:|---:|---:|---:|---:|---:|
| Patio_Lawn_and_Garden | 2 | 0.00004 | 4.4 | 13.8 | 0% | +19.6% |
| Cell_Phones_and_Accessories | 2 | 0.00005 | 3.4 | 14.3 | 0% | +21.8% |
| electronics | 6 | 0.00018 | 2.1 | 11.6 | 4% | +5.1% |
| Baby_Products | 15 | 0.00021 | 4.6 | 15.2 | 0% | +8.1% |
| Industrial_and_Scientific | 15 | 0.00023 | 4.7 | 8.7 | 0% | +5.8% |
| Video_Games | 15 | 0.00025 | 3.6 | 9.5 | 0% | +13.5% |
| Musical_Instruments | 15 | 0.00025 | 4.7 | 8.5 | 0% | +17.5% |
| cosmetics | 2 | 0.00031 | 10.5 | 17.6 | 3% | +3.8% |
| Ta-Feng | 2 | 0.00089 | 20.0 | 25.4 | 7% | +4.1% |
| X5 | 2 | 0.00191 | 56.0 | 36.2 | 30% | +0.7% |
| uci | 16 | 0.01641 | 66.2 | 72.3 | 32% | -3.3% |

Rank correlations over these data sets: density -0.81, items a customer -0.75, customers an item -0.68, bought again -0.89.

## Within the data sets

Small shops cut from the seven sets, each compared with those of its own data set that as many requests teach: the gain of the other setting where the number lies below their median, and where it does not, a mean over the data sets in which the number differs from shop to shop, with the 95% interval of the difference over the shops.

| | shops | below the median | above | difference |
|---|---:|---:|---:|---|
| all small shops, by density | 1775 | -0.1% | -0.5% | +0.4% (-2.2% to +3.0%) |
| all small shops, by items a customer | 1775 | -0.2% | -0.4% | +0.2% (-2.5% to +2.8%) |
| all small shops, by customers an item | 1775 | +0.2% | -0.7% | +0.8% (-1.7% to +3.4%) |
| all small shops, by bought again | 757 | +0.2% | -2.3% | **+2.5% (+0.3% to +4.8%)** |
| 1 to 29 requests teach, by density | 1040 | -11.9% | -10.7% | -1.2% (-5.3% to +2.7%) |
| 1 to 29 requests teach, by items a customer | 1040 | -12.4% | -10.4% | -2.0% (-6.1% to +2.0%) |
| 1 to 29 requests teach, by customers an item | 1040 | -10.6% | -11.8% | +1.3% (-2.6% to +5.3%) |
| 1 to 29 requests teach, by bought again | 447 | -1.3% | -5.3% | +4.0% (-0.1% to +8.2%) |
| 30 to 499 teach, by density | 735 | +7.2% | +5.0% | +2.2% (-0.7% to +5.1%) |
| 30 to 499 teach, by items a customer | 735 | +7.5% | +5.3% | +2.2% (-0.7% to +5.2%) |
| 30 to 499 teach, by customers an item | 735 | +5.3% | +7.1% | -1.7% (-4.7% to +1.1%) |
| 30 to 499 teach, by bought again | 310 | +2.5% | +1.3% | +1.2% (-0.8% to +3.3%) |
