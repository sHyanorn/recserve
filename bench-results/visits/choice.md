# What a visitor without an order is shown: the choice

`visits.py choose` at c1844f5, by the rule of docs/DECISIONS.md, D371, on the 28 days before the last 28, at `otto` the week before the last. Of 100 products shown, those that the visitor buys within seven days and had not looked at before; the last column is the geometric mean. In bold what is chosen.

| way | cosmetics | events | retailrocket | marketplace | otto | mean |
|---|---:|---:|---:|---:|---:|---:|
| best sellers of 14 days | 1.074 | 0.427 | 0.152 | 0.710 | 0.031 | 0.274 |
| best sellers of the page's category | 1.601 | 0.640 | 0.337 | 0.886 | 0.031 | 0.394 |
| `/v1/similar` of the page's product | 1.846 | 0.349 | 0.138 | 0.905 | 0.243 | 0.455 |
| the visit as the history | 2.291 | 0.376 | 0.115 | 1.067 | 0.290 | 0.498 |
| orders: last 1, by place | 1.861 | 0.566 | 0.272 | 0.942 | 0.244 | 0.580 |
| orders: last 1, by share | 1.861 | 0.566 | 0.272 | 0.942 | 0.244 | 0.580 |
| orders: last 1, by cosine | 1.469 | 0.519 | 0.259 | 0.857 | 0.156 | 0.484 |
| orders: last 3, by place | 2.045 | 0.575 | 0.257 | 0.949 | 0.283 | 0.605 |
| orders: last 3, by share | 1.992 | 0.581 | 0.252 | 0.942 | 0.273 | 0.596 |
| orders: last 3, by cosine | 1.604 | 0.514 | 0.237 | 0.856 | 0.171 | 0.491 |
| **orders: last 10, by place** | 2.117 | 0.578 | 0.258 | 0.953 | 0.295 | 0.616 |
| orders: last 10, by share | 2.044 | 0.583 | 0.251 | 0.945 | 0.279 | 0.602 |
| orders: last 10, by cosine | 1.661 | 0.515 | 0.235 | 0.860 | 0.174 | 0.496 |
| views: last 1, by place, looked at together, 28 days | 2.222 | 0.805 | 0.474 | 1.326 | 0.893 | 1.001 |
| views: last 1, by share, looked at together, 28 days | 2.222 | 0.805 | 0.474 | 1.326 | 0.893 | 1.001 |
| views: last 1, by cosine, looked at together, 28 days | 1.931 | 0.691 | 0.407 | 1.171 | 0.818 | 0.878 |
| views: last 3, by place, looked at together, 28 days | 2.320 | 0.826 | 0.485 | 1.367 | 0.945 | 1.037 |
| views: last 3, by share, looked at together, 28 days | 2.329 | 0.823 | 0.484 | 1.369 | 0.929 | 1.034 |
| views: last 3, by cosine, looked at together, 28 days | 2.071 | 0.706 | 0.420 | 1.247 | 0.863 | 0.920 |
| views: last 10, by place, looked at together, 28 days | 2.337 | 0.830 | 0.497 | 1.377 | 0.951 | 1.048 |
| views: last 10, by share, looked at together, 28 days | 2.352 | 0.824 | 0.494 | 1.378 | 0.929 | 1.042 |
| views: last 10, by cosine, looked at together, 28 days | 2.106 | 0.709 | 0.426 | 1.262 | 0.871 | 0.931 |
| views: last 1, by place, looked at together, all days | 2.391 | 0.873 | 0.576 | 1.265 | 0.893 | 1.063 |
| views: last 1, by share, looked at together, all days | 2.391 | 0.873 | 0.576 | 1.265 | 0.893 | 1.063 |
| views: last 1, by cosine, looked at together, all days | 2.104 | 0.729 | 0.496 | 1.111 | 0.818 | 0.929 |
| **views: last 3, by place, looked at together, all days** | 2.474 | 0.902 | 0.603 | 1.298 | 0.945 | 1.105 |
| views: last 3, by share, looked at together, all days | 2.499 | 0.898 | 0.592 | 1.303 | 0.929 | 1.100 |
| views: last 3, by cosine, looked at together, all days | 2.242 | 0.754 | 0.523 | 1.192 | 0.863 | 0.981 |
| views: last 10, by place, looked at together, all days | 2.494 | 0.904 | 0.610 | 1.309 | 0.951 | 1.114 |
| views: last 10, by share, looked at together, all days | 2.533 | 0.900 | 0.602 | 1.313 | 0.929 | 1.109 |
| views: last 10, by cosine, looked at together, all days | 2.282 | 0.757 | 0.526 | 1.212 | 0.871 | 0.992 |
| views: last 1, by place, looked at, then bought, 28 days | 1.811 | 0.649 | 0.262 | 1.157 | 0.521 | 0.714 |
| views: last 1, by share, looked at, then bought, 28 days | 1.811 | 0.649 | 0.262 | 1.157 | 0.521 | 0.714 |
| views: last 1, by cosine, looked at, then bought, 28 days | 1.285 | 0.543 | 0.250 | 0.986 | 0.396 | 0.584 |
| views: last 3, by place, looked at, then bought, 28 days | 1.971 | 0.666 | 0.252 | 1.193 | 0.587 | 0.747 |
| views: last 3, by share, looked at, then bought, 28 days | 1.916 | 0.671 | 0.252 | 1.193 | 0.567 | 0.738 |
| views: last 3, by cosine, looked at, then bought, 28 days | 1.355 | 0.541 | 0.233 | 1.006 | 0.432 | 0.594 |
| views: last 10, by place, looked at, then bought, 28 days | 2.042 | 0.672 | 0.258 | 1.200 | 0.604 | 0.761 |
| views: last 10, by share, looked at, then bought, 28 days | 1.976 | 0.675 | 0.259 | 1.201 | 0.574 | 0.751 |
| views: last 10, by cosine, looked at, then bought, 28 days | 1.397 | 0.544 | 0.237 | 1.015 | 0.437 | 0.603 |
| views: last 1, by place, looked at, then bought, all days | 2.269 | 0.669 | 0.262 | 1.170 | 0.521 | 0.753 |
| views: last 1, by share, looked at, then bought, all days | 2.269 | 0.669 | 0.262 | 1.170 | 0.521 | 0.753 |
| views: last 1, by cosine, looked at, then bought, all days | 1.892 | 0.549 | 0.247 | 1.018 | 0.396 | 0.635 |
| views: last 3, by place, looked at, then bought, all days | 2.425 | 0.695 | 0.263 | 1.214 | 0.587 | 0.794 |
| views: last 3, by share, looked at, then bought, all days | 2.409 | 0.699 | 0.253 | 1.220 | 0.567 | 0.783 |
| views: last 3, by cosine, looked at, then bought, all days | 2.079 | 0.559 | 0.233 | 1.068 | 0.432 | 0.660 |
| views: last 10, by place, looked at, then bought, all days | 2.477 | 0.700 | 0.274 | 1.229 | 0.604 | 0.812 |
| views: last 10, by share, looked at, then bought, all days | 2.449 | 0.706 | 0.263 | 1.229 | 0.574 | 0.796 |
| views: last 10, by cosine, looked at, then bought, all days | 2.162 | 0.563 | 0.237 | 1.082 | 0.437 | 0.671 |
| visits: newest 500, nearest 100, a bought product counts 1 | 2.339 | 0.859 | 0.570 | 1.357 | 0.937 | 1.078 |
| visits: newest 500, nearest 100, a bought product counts 5 | 2.236 | 0.812 | 0.496 | 1.307 | 0.891 | 1.010 |
| **visits: newest 500, nearest 500, a bought product counts 1** | 2.511 | 0.920 | 0.591 | 1.375 | 0.944 | 1.121 |
| visits: newest 500, nearest 500, a bought product counts 5 | 2.603 | 0.885 | 0.529 | 1.381 | 0.954 | 1.099 |
| visits: newest 2500, nearest 100, a bought product counts 1 | 2.347 | 0.862 | 0.570 | 1.356 | 0.935 | 1.079 |
| visits: newest 2500, nearest 100, a bought product counts 5 | 2.261 | 0.819 | 0.495 | 1.307 | 0.891 | 1.013 |
| visits: newest 2500, nearest 500, a bought product counts 1 | 2.504 | 0.922 | 0.590 | 1.385 | 0.947 | 1.123 |
| visits: newest 2500, nearest 500, a bought product counts 5 | 2.602 | 0.887 | 0.529 | 1.397 | 0.955 | 1.102 |
