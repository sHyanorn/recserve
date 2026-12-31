# What a visitor without an order is shown: the choice

`visits.py choose` at 81d2c43f, by the rule of docs/DECISIONS.md, D371, on the 28 days before the last 28, at `otto` the week before the last. Of 100 products shown, those that the visitor buys within seven days and had not looked at before; the last column is the geometric mean. In bold what is chosen. The mixed ways were added after the first look at the last period (D372), and one is chosen here by the same rule.

| way | cosmetics | events | retailrocket | marketplace | otto | mean |
|---|---:|---:|---:|---:|---:|---:|
| best sellers of 14 days | 1.074 | 0.427 | 0.152 | 0.710 | 0.031 | 0.274 |
| best sellers of the page's category | 1.598 | 0.638 | 0.335 | 1.001 | 0.031 | 0.403 |
| `/v1/similar` of the page's product | 1.846 | 0.349 | 0.138 | 0.905 | 0.243 | 0.455 |
| the visit as the history | 2.291 | 0.376 | 0.115 | 1.067 | 0.290 | 0.498 |
| mixed: last 1, a category's place counts 0.5 | 2.086 | 0.644 | 0.323 | 1.066 | 0.244 | 0.646 |
| mixed: last 1, a category's place counts 1 | 2.092 | 0.654 | 0.331 | 1.084 | 0.244 | 0.654 |
| mixed: last 1, a category's place counts 2 | 2.009 | 0.661 | 0.338 | 1.065 | 0.244 | 0.651 |
| mixed: last 3, a category's place counts 0.5 | 2.216 | 0.661 | 0.318 | 1.084 | 0.283 | 0.677 |
| mixed: last 3, a category's place counts 1 | 2.190 | 0.673 | 0.328 | 1.097 | 0.283 | 0.684 |
| mixed: last 3, a category's place counts 2 | 2.069 | 0.676 | 0.336 | 1.076 | 0.283 | 0.677 |
| **mixed: last 10, a category's place counts 0.5** | 2.257 | 0.662 | 0.317 | 1.091 | 0.295 | 0.686 |
| mixed: last 10, a category's place counts 1 | 2.206 | 0.674 | 0.326 | 1.103 | 0.295 | 0.691 |
| mixed: last 10, a category's place counts 2 | 2.071 | 0.678 | 0.334 | 1.078 | 0.295 | 0.683 |
| orders: last 1, by place | 1.857 | 0.564 | 0.276 | 0.963 | 0.244 | 0.584 |
| orders: last 1, by share | 1.857 | 0.564 | 0.276 | 0.963 | 0.244 | 0.584 |
| orders: last 1, by cosine | 1.466 | 0.517 | 0.264 | 0.878 | 0.156 | 0.487 |
| orders: last 3, by place | 2.043 | 0.573 | 0.259 | 0.963 | 0.283 | 0.607 |
| orders: last 3, by share | 1.991 | 0.579 | 0.253 | 0.956 | 0.273 | 0.598 |
| orders: last 3, by cosine | 1.602 | 0.512 | 0.238 | 0.871 | 0.171 | 0.493 |
| **orders: last 10, by place** | 2.116 | 0.576 | 0.258 | 0.967 | 0.295 | 0.617 |
| orders: last 10, by share | 2.043 | 0.581 | 0.251 | 0.959 | 0.279 | 0.603 |
| orders: last 10, by cosine | 1.660 | 0.513 | 0.234 | 0.874 | 0.174 | 0.497 |
| views: last 1, by place, looked at together, 28 days | 2.219 | 0.803 | 0.478 | 1.329 | 0.893 | 1.002 |
| views: last 1, by share, looked at together, 28 days | 2.219 | 0.803 | 0.478 | 1.329 | 0.893 | 1.002 |
| views: last 1, by cosine, looked at together, 28 days | 1.928 | 0.689 | 0.411 | 1.174 | 0.818 | 0.879 |
| views: last 3, by place, looked at together, 28 days | 2.318 | 0.824 | 0.486 | 1.369 | 0.945 | 1.037 |
| views: last 3, by share, looked at together, 28 days | 2.328 | 0.821 | 0.486 | 1.371 | 0.929 | 1.034 |
| views: last 3, by cosine, looked at together, 28 days | 2.070 | 0.704 | 0.421 | 1.250 | 0.863 | 0.921 |
| views: last 10, by place, looked at together, 28 days | 2.336 | 0.829 | 0.499 | 1.379 | 0.951 | 1.048 |
| views: last 10, by share, looked at together, 28 days | 2.351 | 0.823 | 0.496 | 1.380 | 0.929 | 1.042 |
| views: last 10, by cosine, looked at together, 28 days | 2.104 | 0.707 | 0.428 | 1.265 | 0.871 | 0.931 |
| views: last 1, by place, looked at together, all days | 2.387 | 0.871 | 0.578 | 1.268 | 0.893 | 1.064 |
| views: last 1, by share, looked at together, all days | 2.387 | 0.871 | 0.578 | 1.268 | 0.893 | 1.064 |
| views: last 1, by cosine, looked at together, all days | 2.101 | 0.727 | 0.498 | 1.114 | 0.818 | 0.929 |
| **views: last 3, by place, looked at together, all days** | 2.473 | 0.901 | 0.603 | 1.300 | 0.945 | 1.105 |
| views: last 3, by share, looked at together, all days | 2.497 | 0.896 | 0.592 | 1.306 | 0.929 | 1.100 |
| views: last 3, by cosine, looked at together, all days | 2.240 | 0.752 | 0.523 | 1.194 | 0.863 | 0.981 |
| views: last 10, by place, looked at together, all days | 2.493 | 0.902 | 0.610 | 1.312 | 0.951 | 1.114 |
| views: last 10, by share, looked at together, all days | 2.532 | 0.899 | 0.602 | 1.315 | 0.929 | 1.108 |
| views: last 10, by cosine, looked at together, all days | 2.280 | 0.755 | 0.526 | 1.215 | 0.871 | 0.991 |
| views: last 1, by place, looked at, then bought, 28 days | 1.807 | 0.647 | 0.263 | 1.171 | 0.521 | 0.716 |
| views: last 1, by share, looked at, then bought, 28 days | 1.807 | 0.647 | 0.263 | 1.171 | 0.521 | 0.716 |
| views: last 1, by cosine, looked at, then bought, 28 days | 1.281 | 0.541 | 0.251 | 1.001 | 0.396 | 0.586 |
| views: last 3, by place, looked at, then bought, 28 days | 1.970 | 0.664 | 0.252 | 1.205 | 0.587 | 0.747 |
| views: last 3, by share, looked at, then bought, 28 days | 1.915 | 0.669 | 0.252 | 1.205 | 0.567 | 0.739 |
| views: last 3, by cosine, looked at, then bought, 28 days | 1.353 | 0.539 | 0.232 | 1.018 | 0.432 | 0.595 |
| views: last 10, by place, looked at, then bought, 28 days | 2.041 | 0.670 | 0.256 | 1.211 | 0.604 | 0.761 |
| views: last 10, by share, looked at, then bought, 28 days | 1.975 | 0.674 | 0.258 | 1.211 | 0.574 | 0.751 |
| views: last 10, by cosine, looked at, then bought, 28 days | 1.396 | 0.542 | 0.235 | 1.025 | 0.437 | 0.603 |
| views: last 1, by place, looked at, then bought, all days | 2.266 | 0.667 | 0.264 | 1.182 | 0.521 | 0.755 |
| views: last 1, by share, looked at, then bought, all days | 2.266 | 0.667 | 0.264 | 1.182 | 0.521 | 0.755 |
| views: last 1, by cosine, looked at, then bought, all days | 1.889 | 0.547 | 0.249 | 1.030 | 0.396 | 0.637 |
| views: last 3, by place, looked at, then bought, all days | 2.423 | 0.693 | 0.265 | 1.222 | 0.587 | 0.796 |
| views: last 3, by share, looked at, then bought, all days | 2.408 | 0.697 | 0.255 | 1.228 | 0.567 | 0.785 |
| views: last 3, by cosine, looked at, then bought, all days | 2.078 | 0.557 | 0.234 | 1.076 | 0.432 | 0.661 |
| views: last 10, by place, looked at, then bought, all days | 2.475 | 0.698 | 0.276 | 1.237 | 0.604 | 0.813 |
| views: last 10, by share, looked at, then bought, all days | 2.447 | 0.704 | 0.264 | 1.236 | 0.574 | 0.798 |
| views: last 10, by cosine, looked at, then bought, all days | 2.161 | 0.562 | 0.238 | 1.090 | 0.437 | 0.673 |
| visits: newest 500, nearest 100, a bought product counts 1 | 2.337 | 0.857 | 0.570 | 1.360 | 0.937 | 1.078 |
| visits: newest 500, nearest 100, a bought product counts 5 | 2.234 | 0.811 | 0.496 | 1.309 | 0.891 | 1.009 |
| **visits: newest 500, nearest 500, a bought product counts 1** | 2.510 | 0.918 | 0.591 | 1.377 | 0.944 | 1.121 |
| visits: newest 500, nearest 500, a bought product counts 5 | 2.602 | 0.883 | 0.529 | 1.384 | 0.954 | 1.099 |
| visits: newest 2500, nearest 100, a bought product counts 1 | 2.346 | 0.861 | 0.570 | 1.358 | 0.935 | 1.079 |
| visits: newest 2500, nearest 100, a bought product counts 5 | 2.260 | 0.818 | 0.495 | 1.310 | 0.891 | 1.013 |
| visits: newest 2500, nearest 500, a bought product counts 1 | 2.502 | 0.920 | 0.590 | 1.388 | 0.947 | 1.123 |
| visits: newest 2500, nearest 500, a bought product counts 5 | 2.601 | 0.885 | 0.529 | 1.400 | 0.955 | 1.102 |
