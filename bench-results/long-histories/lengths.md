# Who has more lines than a request reads

`long_histories.py lengths` at 6bd1ecc. A line is a customer's purchase of an item at a moment, one event of their history. Counted are the lines of the 365 days before a period of 28 days: of every customer with one, before the set's last period, and of the requests of all its periods, one for each customer who buys in a period and had bought before it. No list was made for this.

| | days of orders before the last period | customers | the longest | over 500 | over 1,000 | over 2,000 | over 5,000 | requests | over 500 | over 1,000 | over 2,000 | over 5,000 | of so many customers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `uci` | 640 | 4,319 | 5,363 | 69 (1.60%) | 16 (0.37%) | 5 (0.12%) | 1 (0.02%) | 12,958 | 720 (5.56%) | 210 (1.62%) | 71 (0.55%) | 6 (0.05%) | 107 |
| `electronics` | 237 | 132,441 | 213 | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 40,472 | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 |
| `cosmetics` | 67 | 56,519 | 438 | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 10,837 | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 |
| `X5-2` | 89 | 18,752 | 1,051 | 29 (0.15%) | 2 (0.01%) | 0 (0.00%) | 0 (0.00%) | 34,698 | 31 (0.09%) | 2 (0.01%) | 0 (0.00%) | 0 (0.00%) | 29 |
| `X5-3` | 89 | 19,013 | 1,850 | 34 (0.18%) | 1 (0.01%) | 0 (0.00%) | 0 (0.00%) | 35,154 | 39 (0.11%) | 2 (0.01%) | 0 (0.00%) | 0 (0.00%) | 34 |
| `X5-4` | 89 | 18,985 | 858 | 39 (0.21%) | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 35,085 | 42 (0.12%) | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 39 |

X5's file holds 89 days before its last period and so no whole year. Customers with more than 500 lines a year at the rate of those days, before the last period: `X5-2` 20.81%, `X5-3` 20.33%, `X5-4` 21.06%.

## `uci`'s requests with more than 500 lines, by the halves of D229

| half | requests | over 500 lines | of so many customers | over 1,000 | of so many | over 2,000 | of so many |
|---|---:|---:|---:|---:|---:|---:|---:|
| chooses | 3,106 | 155 | 47 | 47 | 9 | 10 | 3 |
| judges | 3,372 | 200 | 51 | 58 | 14 | 25 | 4 |
| neither | 6,480 | 365 | 101 | 105 | 20 | 36 | 7 |
