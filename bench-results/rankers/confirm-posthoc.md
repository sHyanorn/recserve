# Asked after D164's result

`rankers_posthoc.py` at 88f509d, from the answers of the run that `confirm.md` tells of. Nothing here was registered, is in a rule or confirms anything. `confirm-posthoc.tsv` has a line for each bundle.

## The bundles of e0b7800 and of here

`model_version` hangs on every file of a bundle but the manifest. 12 of 12 are the same.

| data | bundle | seed | e0b7800 | 88f509d |
|---|---|---:|---|---|
| X5 | last 28 days | 1 | 3a92fc63652b | 3a92fc63652b |
| X5 | last 28 days | 2 | 3281eb3ff5ee | 3281eb3ff5ee |
| X5 | last 28 days | 3 | a6b1b6425f7a | a6b1b6425f7a |
| Ta-Feng | last 28 days | 1 | 3106f0ed7935 | 3106f0ed7935 |
| Ta-Feng | last 28 days | 2 | e116a2a20ac2 | e116a2a20ac2 |
| Ta-Feng | last 28 days | 3 | 8817f7ee2ce6 | 8817f7ee2ce6 |
| Cell_Phones_and_Accessories | 0 | 1 | 3357d11340bc | 3357d11340bc |
| Cell_Phones_and_Accessories | 7 | 2 | 780bfdbd9a6d | 780bfdbd9a6d |
| Cell_Phones_and_Accessories | 14 | 3 | 12686b3057cf | 12686b3057cf |
| Patio_Lawn_and_Garden | 0 | 1 | b86db874fcd9 | b86db874fcd9 |
| Patio_Lawn_and_Garden | 7 | 2 | c32df4673825 | c32df4673825 |
| Patio_Lawn_and_Garden | 14 | 3 | f605780c286c | f605780c286c |

## The settings of ALS that a build tried, bundle by bundle

The right items of 1baf05a's bundle against e0b7800's of the same seed, all customers, with the 95% interval over 10,000 draws of the customers. A bundle that kept 64, 0.05, 1 is e0b7800's.

| shop | seed | kept | without own | `own` "auto" |
|---|---:|---|---:|---:|
| X5 | 1 | 64, 0.05, 1 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| X5 | 2 | 64, 0.01, 40 | -4.7% (-5.6% to -3.9%) | +0.7% (+0.4% to +1.0%) |
| X5 | 3 | 64, 0.05, 1 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| Ta-Feng | 1 | 64, 0.01, 40 | +2.6% (+0.7% to +4.4%) | -1.3% (-2.1% to -0.5%) |
| Ta-Feng | 2 | 64, 0.01, 40 | +4.2% (+2.2% to +6.1%) | -0.3% (-1.0% to +0.4%) |
| Ta-Feng | 3 | 64, 0.01, 40 | +3.8% (+1.8% to +5.8%) | -0.6% (-1.3% to +0.2%) |

## Beside two simple lists

Right items of ten, bought before or not, for the requests of `confirm.md`: `own` "auto" by the builder and the gateway of 44d18aa and of e0b7800, a mean over 3 seeds of ALS; implicit's BM25 without its filter as D194 asked it, with the setting of six that did best in the 28 days before; and the ten items that each customer had bought most often, of equals the latest. Both fill their empty places with the best sellers of 14 days. Stronger simple lists of a customer's own items are in [own-lists.md](own-lists.md): at X5 they do as well as "auto" or better. BM25 with more settings than six is there too.

| shop | list | customers with | requests | the list | "auto", 44d18aa | "auto", e0b7800 | e0b7800 over the list |
|---|---|---|---:|---:|---:|---:|---:|
| X5 | BM25, setting 6 | one order or more | 18,969 | 2.6217 | 3.0331 | 3.0732 | +17.2% (+16.6% to +17.9%) |
| X5 | BM25, setting 6 | several orders | 18,212 | 2.6909 | 3.1072 | 3.1462 | +16.9% (+16.3% to +17.6%) |
| X5 | BM25, setting 6 | one order | 757 | 0.9577 | 1.2483 | 1.3153 | +37.3% (+30.7% to +43.9%) |
| X5 | what each bought most | one order or more | 18,969 | 2.9543 | 3.0331 | 3.0732 | +4.0% (+3.6% to +4.4%) |
| X5 | what each bought most | several orders | 18,212 | 3.0272 | 3.1072 | 3.1462 | +3.9% (+3.5% to +4.4%) |
| X5 | what each bought most | one order | 757 | 1.2008 | 1.2483 | 1.3153 | +9.5% (+5.4% to +13.7%) |
| Ta-Feng | BM25, setting 6 | one order or more | 13,255 | 0.8121 | 0.7962 | 0.9441 | +16.3% (+14.9% to +17.6%) |
| Ta-Feng | BM25, setting 6 | several orders | 10,204 | 0.9188 | 0.9023 | 1.0704 | +16.5% (+15.1% to +18.0%) |
| Ta-Feng | BM25, setting 6 | one order | 3,051 | 0.4556 | 0.4415 | 0.5220 | +14.6% (+10.6% to +18.5%) |
| Ta-Feng | what each bought most | one order or more | 13,255 | 0.8223 | 0.7962 | 0.9441 | +14.8% (+13.4% to +16.2%) |
| Ta-Feng | what each bought most | several orders | 10,204 | 0.9338 | 0.9023 | 1.0704 | +14.6% (+13.1% to +16.1%) |
| Ta-Feng | what each bought most | one order | 3,051 | 0.4494 | 0.4415 | 0.5220 | +16.2% (+12.1% to +20.2%) |

Added 2026-12-26: the intervals of this table are over the right items of the whole sample. With those of each draw ([D267](../../docs/DECISIONS.md#d267-the-interval-of-a-change-is-over-each-draws-own-base)), counted from answers made again, the changes above 10% have: X5, BM25: one order or more +17.2% (+16.5% to +17.9%), several orders +16.9% (+16.2% to +17.6%), one order +37.3% (+29.4% to +46.1%); Ta-Feng, BM25: one order or more +16.3% (+14.8% to +17.8%), several orders +16.5% (+14.9% to +18.1%), one order +14.6% (+10.3% to +19.0%); Ta-Feng, what each bought most: one order or more +14.8% (+13.3% to +16.3%), several orders +14.6% (+13.0% to +16.2%), one order +16.2% (+12.0% to +20.6%). An end of the others at the two shops moves by 0.3 points at most.
