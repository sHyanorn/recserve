# What a visitor without an order is shown: the choice

`visits.py choose` at df67f03, by the rule of docs/DECISIONS.md, D371, on the 28 days before the last 28, at `otto` the week before the last. Of 100 products shown, those that the visitor buys within seven days and had not looked at before; the last column is the geometric mean. In bold what is chosen.

| way | cosmetics | events | retailrocket | marketplace | otto | mean |
|---|---:|---:|---:|---:|---:|---:|
| best sellers of 14 days | 1.074 | 0.427 | 0.152 | 0.710 | 0.031 | 0.274 |
| best sellers of the page's category | 1.602 | 0.642 | 0.352 | 0.892 | 0.031 | 0.399 |
| `/v1/similar` of the page's product | 1.846 | 0.349 | 0.138 | 0.905 | 0.243 | 0.455 |
| the visit as the history | 2.291 | 0.376 | 0.115 | 1.067 | 0.290 | 0.498 |
| orders: last 1, by place | 1.862 | 0.572 | 0.282 | 0.947 | 0.244 | 0.587 |
| orders: last 1, by share | 1.862 | 0.572 | 0.282 | 0.947 | 0.244 | 0.587 |
| orders: last 1, by cosine | 1.471 | 0.524 | 0.270 | 0.862 | 0.156 | 0.489 |
| orders: last 3, by place | 2.046 | 0.581 | 0.274 | 0.952 | 0.283 | 0.614 |
| orders: last 3, by share | 1.993 | 0.587 | 0.268 | 0.945 | 0.273 | 0.605 |
| orders: last 3, by cosine | 1.605 | 0.521 | 0.253 | 0.859 | 0.171 | 0.500 |
| **orders: last 10, by place** | 2.118 | 0.584 | 0.275 | 0.956 | 0.295 | 0.626 |
| orders: last 10, by share | 2.045 | 0.589 | 0.267 | 0.948 | 0.279 | 0.611 |
| orders: last 10, by cosine | 1.662 | 0.521 | 0.251 | 0.863 | 0.174 | 0.505 |
| views: last 1, by place, looked at together, 28 days | 2.223 | 0.804 | 0.492 | 1.327 | 0.893 | 1.008 |
| views: last 1, by share, looked at together, 28 days | 2.223 | 0.804 | 0.492 | 1.327 | 0.893 | 1.008 |
| views: last 1, by cosine, looked at together, 28 days | 1.932 | 0.691 | 0.426 | 1.172 | 0.818 | 0.886 |
| views: last 3, by place, looked at together, 28 days | 2.320 | 0.826 | 0.504 | 1.367 | 0.945 | 1.045 |
| views: last 3, by share, looked at together, 28 days | 2.330 | 0.822 | 0.504 | 1.369 | 0.929 | 1.042 |
| views: last 3, by cosine, looked at together, 28 days | 2.072 | 0.706 | 0.439 | 1.248 | 0.863 | 0.929 |
| views: last 10, by place, looked at together, 28 days | 2.338 | 0.830 | 0.516 | 1.377 | 0.951 | 1.056 |
| views: last 10, by share, looked at together, 28 days | 2.353 | 0.824 | 0.514 | 1.378 | 0.929 | 1.050 |
| views: last 10, by cosine, looked at together, 28 days | 2.106 | 0.708 | 0.445 | 1.263 | 0.871 | 0.939 |
| views: last 1, by place, looked at together, all days | 2.391 | 0.875 | 0.592 | 1.265 | 0.893 | 1.070 |
| views: last 1, by share, looked at together, all days | 2.391 | 0.875 | 0.592 | 1.265 | 0.893 | 1.070 |
| views: last 1, by cosine, looked at together, all days | 2.105 | 0.731 | 0.512 | 1.111 | 0.818 | 0.936 |
| **views: last 3, by place, looked at together, all days** | 2.475 | 0.904 | 0.617 | 1.298 | 0.945 | 1.111 |
| views: last 3, by share, looked at together, all days | 2.499 | 0.900 | 0.607 | 1.303 | 0.929 | 1.106 |
| views: last 3, by cosine, looked at together, all days | 2.242 | 0.756 | 0.538 | 1.192 | 0.863 | 0.987 |
| views: last 10, by place, looked at together, all days | 2.495 | 0.906 | 0.625 | 1.309 | 0.951 | 1.119 |
| views: last 10, by share, looked at together, all days | 2.533 | 0.903 | 0.616 | 1.313 | 0.929 | 1.114 |
| views: last 10, by cosine, looked at together, all days | 2.282 | 0.759 | 0.540 | 1.213 | 0.871 | 0.998 |
| views: last 1, by place, looked at, then bought, 28 days | 1.812 | 0.653 | 0.282 | 1.160 | 0.521 | 0.726 |
| views: last 1, by share, looked at, then bought, 28 days | 1.812 | 0.653 | 0.282 | 1.160 | 0.521 | 0.726 |
| views: last 1, by cosine, looked at, then bought, 28 days | 1.286 | 0.546 | 0.270 | 0.989 | 0.396 | 0.595 |
| views: last 3, by place, looked at, then bought, 28 days | 1.972 | 0.668 | 0.275 | 1.196 | 0.587 | 0.760 |
| views: last 3, by share, looked at, then bought, 28 days | 1.917 | 0.673 | 0.275 | 1.196 | 0.567 | 0.752 |
| views: last 3, by cosine, looked at, then bought, 28 days | 1.356 | 0.543 | 0.256 | 1.009 | 0.432 | 0.606 |
| views: last 10, by place, looked at, then bought, 28 days | 2.043 | 0.674 | 0.280 | 1.203 | 0.604 | 0.775 |
| views: last 10, by share, looked at, then bought, 28 days | 1.977 | 0.677 | 0.282 | 1.203 | 0.574 | 0.764 |
| views: last 10, by cosine, looked at, then bought, 28 days | 1.398 | 0.546 | 0.259 | 1.017 | 0.437 | 0.615 |
| views: last 1, by place, looked at, then bought, all days | 2.270 | 0.676 | 0.284 | 1.172 | 0.521 | 0.768 |
| views: last 1, by share, looked at, then bought, all days | 2.270 | 0.676 | 0.284 | 1.172 | 0.521 | 0.768 |
| views: last 1, by cosine, looked at, then bought, all days | 1.893 | 0.556 | 0.270 | 1.020 | 0.396 | 0.648 |
| views: last 3, by place, looked at, then bought, all days | 2.425 | 0.701 | 0.287 | 1.216 | 0.587 | 0.810 |
| views: last 3, by share, looked at, then bought, all days | 2.410 | 0.706 | 0.277 | 1.221 | 0.567 | 0.799 |
| views: last 3, by cosine, looked at, then bought, all days | 2.080 | 0.565 | 0.257 | 1.069 | 0.432 | 0.674 |
| views: last 10, by place, looked at, then bought, all days | 2.477 | 0.706 | 0.298 | 1.231 | 0.604 | 0.827 |
| views: last 10, by share, looked at, then bought, all days | 2.449 | 0.712 | 0.287 | 1.230 | 0.574 | 0.812 |
| views: last 10, by cosine, looked at, then bought, all days | 2.162 | 0.570 | 0.261 | 1.083 | 0.437 | 0.686 |
| visits: newest 500, nearest 100, a bought product counts 1 | 2.339 | 0.861 | 0.585 | 1.357 | 0.937 | 1.084 |
| visits: newest 500, nearest 100, a bought product counts 5 | 2.236 | 0.815 | 0.510 | 1.307 | 0.891 | 1.016 |
| **visits: newest 500, nearest 500, a bought product counts 1** | 2.512 | 0.922 | 0.606 | 1.375 | 0.944 | 1.127 |
| visits: newest 500, nearest 500, a bought product counts 5 | 2.603 | 0.887 | 0.543 | 1.381 | 0.954 | 1.105 |
| visits: newest 2500, nearest 100, a bought product counts 1 | 2.347 | 0.864 | 0.585 | 1.356 | 0.935 | 1.085 |
| visits: newest 2500, nearest 100, a bought product counts 5 | 2.261 | 0.822 | 0.509 | 1.307 | 0.891 | 1.020 |
| visits: newest 2500, nearest 500, a bought product counts 1 | 2.504 | 0.924 | 0.605 | 1.385 | 0.947 | 1.129 |
| visits: newest 2500, nearest 500, a bought product counts 5 | 2.602 | 0.889 | 0.543 | 1.397 | 0.955 | 1.109 |
