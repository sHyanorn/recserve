# The general weights if a customer's day is one order

`general_row.py days` at 4cd44e5d. The weights that `electronics` and `cosmetics` teach, a mean over their bundles, each of three seeds of ALS, learned once more with all that a customer buys on one day at the moment of the first of it (D263). As it is they are check.md's, or the program ends. X5, Ta-Feng and `uci` stay as they are.

| shop | vector_score | cooc_count | popular_score | item_norm | last_item_cosine | log_history_len | window_count | item_age | pair_share | nearest_cosine | recent_count | ln(1 + times bought) | ln(repurchase share) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electronics, as it is | 0.126 | 0.142 | -0.332 | -0.437 | 0.891 | -0.415 | 0.258 | -0.317 | 0.011 | 0.631 | 0.339 | 2.178 | 0.248 |
| electronics, a day is one order | 0.017 | 0.171 | -0.192 | -0.366 | 0.864 | -0.454 | 0.292 | -0.327 | -0.007 | 0.254 | 0.331 | 2.781 | 0.216 |
| electronics, the difference | -0.108 | 0.029 | 0.141 | 0.071 | -0.027 | -0.039 | 0.035 | -0.010 | -0.018 | -0.377 | -0.008 | 0.603 | -0.033 |
| cosmetics, as it is | 0.090 | 0.026 | -0.059 | -0.248 | 0.217 | -0.438 | -0.159 | 0.161 | 0.030 | 0.271 | 0.559 | 2.475 | 0.271 |
| cosmetics, a day is one order | 0.090 | 0.048 | -0.076 | -0.266 | 0.260 | -0.446 | -0.152 | 0.137 | 0.020 | 0.168 | 0.551 | 3.196 | 0.236 |
| cosmetics, the difference | -0.000 | 0.022 | -0.017 | -0.017 | 0.042 | -0.008 | 0.007 | -0.024 | -0.010 | -0.103 | -0.008 | 0.721 | -0.035 |
| **the mean of the five**, as it is | 0.366 | 0.010 | -0.083 | -0.596 | 0.261 | -0.217 | 0.155 | -0.193 | 0.097 | 0.381 | 0.336 | 1.984 | 0.466 |
| **the mean of the five**, a day is one order | 0.345 | 0.020 | -0.058 | -0.585 | 0.264 | -0.226 | 0.163 | -0.200 | 0.091 | 0.285 | 0.332 | 2.249 | 0.452 |
| **the mean of the five**, the difference | -0.021 | 0.010 | 0.025 | 0.011 | 0.003 | -0.009 | 0.008 | -0.007 | -0.006 | -0.096 | -0.004 | 0.265 | -0.014 |

What the difference of the mean does to the small shops that were read and have fewer than 50 customers who bought an own item again, asked for their own customers, whose lines stay as they are:

| drawn from | shops | requests | right of ten with the product's general weights | with the others | change | items of ten that differ |
|---|---:|---:|---:|---:|---:|---:|
| cosmetics | 263 | 26,699 | 0.5736 | 0.5740 | +0.06% | 0.04 |
| electronics | 144 | 11,171 | 0.0998 | 0.0998 | +0.00% | 0.00 |
| uci | 10 | 409 | 2.9413 | 2.9389 | -0.08% | 0.01 |
