# What an item page tells about one customer

`pages_people.py attack`, by D415. Asked is for each item of each customer, as by somebody who knows of this purchase, and counted is how many of the 10 items shown the customer bought too: with everybody's orders, without those of a 20th of the customers, this one among them, and the difference. `whole, others` and `whole, half` are the rule with its two caps. A shop is the sum of 3 seeds, but for the year.

## Made up, 230 customers, 300 items, long tail

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 4.46 | 1.38 | +3.08 | 1.44 | 1.38 | +0.06 | 1.44 | 1.38 | +0.06 |
| 2 | 56 | 4.32 | 1.93 | +2.39 | 1.29 | 1.07 | +0.21 | 1.29 | 1.07 | +0.21 |
| 3 to 5 | 162 | 3.92 | 2.10 | +1.81 | 1.19 | 1.10 | +0.09 | 1.19 | 1.10 | +0.09 |
| 6 to 20 | 945 | 2.86 | 2.21 | +0.64 | 1.58 | 1.39 | +0.19 | 1.34 | 1.19 | +0.14 |
| 21 or more | 1,820 | 2.11 | 1.82 | +0.29 | 1.98 | 1.71 | +0.27 | 1.75 | 1.52 | +0.23 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.83 | 1.40 | 1.42 |
| of the first 4 shown, with | 1.63 | 1.09 | 0.86 |
| of the first 4 shown, without | 1.33 | 0.94 | 0.73 |
| places that are no best sellers, of 10 | 10.00 | 4.38 | 3.90 |
| pages with such a place | 1.00 | 0.76 | 0.72 |
| such places bought by the customer, 10 to 20 buyers, with | 0.27 | 0.48 | 0.39 |
| such places bought by the customer, 10 to 20 buyers, without | 0.21 | 0.46 | 0.32 |
| items in the rows of two purchases, with | 18.80 | 1.20 | 0.96 |
| items in the rows of two purchases, without | 17.35 | 0.96 | 0.77 |
| these bought by the customer, with | 0.12 | 0.29 | 0.21 |
| these bought by the customer, without | 0.08 | 0.24 | 0.16 |
| items new in the row of a purchase of the last week, with | 0.60 | 0.32 | 0.32 |
| items new in the row of a purchase of the last week, without | 0.35 | 0.20 | 0.20 |
| these bought by the customer, with | 0.40 | 0.44 | 0.44 |
| these bought by the customer, without | 0.03 | 0.05 | 0.05 |

## Made up, 230 customers, 300 items, short tail

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 99 | 6.76 | 0.58 | +6.18 | 0.69 | 0.58 | +0.11 | 0.69 | 0.58 | +0.11 |
| 2 | 132 | 5.48 | 1.65 | +3.83 | 0.45 | 0.36 | +0.09 | 0.45 | 0.36 | +0.09 |
| 3 to 5 | 609 | 3.97 | 1.85 | +2.12 | 0.42 | 0.39 | +0.02 | 0.42 | 0.39 | +0.02 |
| 6 to 20 | 3,922 | 3.24 | 2.44 | +0.80 | 1.37 | 0.88 | +0.49 | 1.19 | 0.80 | +0.39 |
| 21 or more | 44 | 3.41 | 3.32 | +0.09 | 3.36 | 2.82 | +0.55 | 3.09 | 2.75 | +0.34 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.35 | 0.57 | 0.57 |
| of the first 4 shown, with | 1.81 | 0.84 | 0.73 |
| of the first 4 shown, without | 1.22 | 0.51 | 0.47 |
| places that are no best sellers, of 10 | 10.00 | 2.14 | 1.79 |
| pages with such a place | 1.00 | 0.48 | 0.48 |
| such places bought by the customer, 10 to 20 buyers, with | 0.32 | 0.44 | 0.41 |
| such places bought by the customer, 10 to 20 buyers, without | 0.26 | 0.35 | 0.34 |
| items in the rows of two purchases, with | 12.53 | 0.51 | 0.32 |
| items in the rows of two purchases, without | 9.65 | 0.28 | 0.17 |
| these bought by the customer, with | 0.33 | 0.47 | 0.41 |
| these bought by the customer, without | 0.17 | 0.40 | 0.38 |
| items new in the row of a purchase of the last week, with | 2.22 | 0.31 | 0.40 |
| items new in the row of a purchase of the last week, without | 0.70 | 0.05 | 0.06 |
| these bought by the customer, with | 0.70 | 0.64 | 0.56 |
| these bought by the customer, without | 0.05 | 0.60 | 0.43 |

## Made up, 1,000 customers, 600 items, long tail

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 263 | 4.36 | 0.74 | +3.62 | 0.79 | 0.74 | +0.05 | 0.79 | 0.74 | +0.05 |
| 2 | 144 | 3.95 | 1.64 | +2.31 | 0.90 | 0.88 | +0.01 | 0.90 | 0.88 | +0.01 |
| 3 to 5 | 299 | 3.61 | 1.99 | +1.62 | 0.93 | 0.85 | +0.07 | 0.93 | 0.85 | +0.07 |
| 6 to 20 | 1,292 | 2.62 | 1.96 | +0.67 | 1.25 | 1.10 | +0.15 | 0.97 | 0.88 | +0.08 |
| 21 or more | 11,050 | 1.73 | 1.50 | +0.23 | 1.68 | 1.46 | +0.22 | 1.47 | 1.25 | +0.22 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.46 | 0.81 | 0.82 |
| of the first 4 shown, with | 1.33 | 1.09 | 0.89 |
| of the first 4 shown, without | 1.15 | 1.00 | 0.79 |
| places that are no best sellers, of 10 | 10.00 | 7.02 | 6.65 |
| pages with such a place | 1.00 | 0.90 | 0.89 |
| such places bought by the customer, 10 to 20 buyers, with | 0.25 | 0.50 | 0.41 |
| such places bought by the customer, 10 to 20 buyers, without | 0.20 | 0.49 | 0.41 |
| items in the rows of two purchases, with | 25.88 | 3.93 | 3.68 |
| items in the rows of two purchases, without | 25.07 | 3.34 | 3.13 |
| these bought by the customer, with | 0.07 | 0.15 | 0.12 |
| these bought by the customer, without | 0.05 | 0.12 | 0.09 |
| items new in the row of a purchase of the last week, with | 0.92 | 0.70 | 0.70 |
| items new in the row of a purchase of the last week, without | 0.70 | 0.56 | 0.57 |
| these bought by the customer, with | 0.29 | 0.20 | 0.20 |
| these bought by the customer, without | 0.03 | 0.05 | 0.06 |

## Made up, 1,000 customers, 600 items, short tail

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 132 | 6.60 | 0.20 | +6.40 | 0.24 | 0.20 | +0.05 | 0.24 | 0.20 | +0.05 |
| 2 | 180 | 5.47 | 1.48 | +3.99 | 0.31 | 0.28 | +0.03 | 0.31 | 0.28 | +0.03 |
| 3 to 5 | 923 | 3.97 | 1.95 | +2.02 | 0.26 | 0.23 | +0.03 | 0.26 | 0.23 | +0.03 |
| 6 to 20 | 8,520 | 3.19 | 2.57 | +0.61 | 1.84 | 1.25 | +0.60 | 1.56 | 1.08 | +0.48 |
| 21 or more | 11,195 | 3.01 | 2.80 | +0.22 | 2.93 | 2.60 | +0.34 | 2.65 | 2.39 | +0.26 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.18 | 0.26 | 0.26 |
| of the first 4 shown, with | 1.64 | 1.37 | 1.25 |
| of the first 4 shown, without | 1.33 | 1.10 | 1.03 |
| places that are no best sellers, of 10 | 10.00 | 6.55 | 6.09 |
| pages with such a place | 1.00 | 0.85 | 0.84 |
| such places bought by the customer, 10 to 20 buyers, with | 0.31 | 0.40 | 0.37 |
| such places bought by the customer, 10 to 20 buyers, without | 0.27 | 0.33 | 0.32 |
| items in the rows of two purchases, with | 13.85 | 2.54 | 2.17 |
| items in the rows of two purchases, without | 12.19 | 2.13 | 1.78 |
| these bought by the customer, with | 0.26 | 0.37 | 0.34 |
| these bought by the customer, without | 0.15 | 0.32 | 0.30 |
| items new in the row of a purchase of the last week, with | 1.91 | 0.47 | 0.47 |
| items new in the row of a purchase of the last week, without | 0.79 | 0.22 | 0.22 |
| these bought by the customer, with | 0.60 | 0.61 | 0.59 |
| these bought by the customer, without | 0.01 | 0.32 | 0.32 |

## Made up, 6,000 customers, 3,000 items, long tail

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,444 | 4.08 | 0.20 | +3.88 | 0.20 | 0.20 | +0.00 | 0.20 | 0.20 | +0.00 |
| 2 | 862 | 3.97 | 1.62 | +2.35 | 0.17 | 0.18 | -0.00 | 0.17 | 0.18 | -0.00 |
| 3 to 5 | 1,655 | 3.54 | 1.81 | +1.74 | 0.15 | 0.15 | +0.00 | 0.15 | 0.15 | +0.00 |
| 6 to 20 | 5,773 | 2.54 | 1.87 | +0.66 | 0.75 | 0.62 | +0.13 | 0.43 | 0.37 | +0.05 |
| 21 or more | 68,824 | 1.33 | 1.16 | +0.17 | 1.18 | 1.11 | +0.07 | 1.00 | 0.91 | +0.09 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.10 | 0.18 | 0.18 |
| of the first 4 shown, with | 1.21 | 0.95 | 0.78 |
| of the first 4 shown, without | 1.07 | 0.91 | 0.73 |
| places that are no best sellers, of 10 | 10.00 | 4.26 | 3.98 |
| pages with such a place | 1.00 | 0.91 | 0.87 |
| such places bought by the customer, 10 to 20 buyers, with | 0.24 | 0.50 | 0.40 |
| such places bought by the customer, 10 to 20 buyers, without | 0.19 | 0.51 | 0.41 |
| items in the rows of two purchases, with | 11.60 | 0.72 | 0.60 |
| items in the rows of two purchases, without | 11.16 | 0.66 | 0.55 |
| these bought by the customer, with | 0.09 | 0.37 | 0.30 |
| these bought by the customer, without | 0.04 | 0.36 | 0.29 |
| items new in the row of a purchase of the last week, with | 1.77 | 0.15 | 0.17 |
| items new in the row of a purchase of the last week, without | 1.40 | 0.12 | 0.13 |
| these bought by the customer, with | 0.22 | 0.16 | 0.20 |
| these bought by the customer, without | 0.01 | 0.05 | 0.10 |

## Made up, 6,000 customers, 3,000 items, short tail

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 583 | 6.16 | 0.05 | +6.11 | 0.06 | 0.05 | +0.00 | 0.06 | 0.05 | +0.00 |
| 2 | 832 | 5.28 | 1.48 | +3.80 | 0.07 | 0.06 | +0.01 | 0.07 | 0.06 | +0.01 |
| 3 to 5 | 3,870 | 3.88 | 1.84 | +2.04 | 0.06 | 0.05 | +0.01 | 0.06 | 0.05 | +0.01 |
| 6 to 20 | 39,895 | 3.14 | 2.52 | +0.62 | 1.68 | 1.07 | +0.61 | 1.39 | 0.89 | +0.50 |
| 21 or more | 81,617 | 2.96 | 2.77 | +0.19 | 2.91 | 2.62 | +0.29 | 2.66 | 2.41 | +0.25 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.04 | 0.05 | 0.05 |
| of the first 4 shown, with | 1.59 | 1.38 | 1.26 |
| of the first 4 shown, without | 1.33 | 1.13 | 1.05 |
| places that are no best sellers, of 10 | 10.00 | 7.30 | 6.93 |
| pages with such a place | 1.00 | 0.88 | 0.88 |
| such places bought by the customer, 10 to 20 buyers, with | 0.31 | 0.39 | 0.37 |
| such places bought by the customer, 10 to 20 buyers, without | 0.26 | 0.32 | 0.31 |
| items in the rows of two purchases, with | 11.25 | 3.02 | 2.65 |
| items in the rows of two purchases, without | 9.85 | 2.60 | 2.25 |
| these bought by the customer, with | 0.28 | 0.35 | 0.32 |
| these bought by the customer, without | 0.18 | 0.31 | 0.29 |
| items new in the row of a purchase of the last week, with | 2.08 | 0.46 | 0.51 |
| items new in the row of a purchase of the last week, without | 1.01 | 0.21 | 0.23 |
| these bought by the customer, with | 0.53 | 0.62 | 0.58 |
| these bought by the customer, without | 0.02 | 0.27 | 0.28 |

## Uci, 2,000 orders

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,014 | 9.84 | 2.27 | +7.57 | 2.33 | 2.27 | +0.06 | 2.33 | 2.27 | +0.06 |
| 2 | 2,646 | 5.85 | 1.64 | +4.21 | 2.33 | 2.25 | +0.09 | 2.33 | 2.25 | +0.09 |
| 3 to 5 | 9,826 | 4.30 | 1.92 | +2.38 | 2.39 | 2.30 | +0.08 | 2.39 | 2.30 | +0.08 |
| 6 to 20 | 40,572 | 3.67 | 2.68 | +0.99 | 4.02 | 2.78 | +1.25 | 3.71 | 2.57 | +1.14 |
| 21 or more | 22,105 | 3.37 | 2.98 | +0.40 | 4.49 | 3.55 | +0.93 | 4.06 | 3.13 | +0.93 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 1.13 | 2.29 | 2.29 |
| of the first 4 shown, with | 1.86 | 1.73 | 1.55 |
| of the first 4 shown, without | 1.32 | 1.28 | 1.13 |
| places that are no best sellers, of 10 | 10.00 | 6.18 | 6.16 |
| pages with such a place | 1.00 | 0.63 | 0.63 |
| such places bought by the customer, 10 to 20 buyers, with | 0.36 | 0.50 | 0.45 |
| such places bought by the customer, 10 to 20 buyers, without | 0.28 | 0.32 | 0.28 |
| items in the rows of two purchases, with | 4.36 | 5.96 | 5.30 |
| items in the rows of two purchases, without | 3.47 | 5.02 | 4.42 |
| these bought by the customer, with | 0.36 | 0.26 | 0.22 |
| these bought by the customer, without | 0.15 | 0.16 | 0.14 |
| items new in the row of a purchase of the last week, with | 4.85 | 3.62 | 3.94 |
| items new in the row of a purchase of the last week, without | 1.96 | 1.70 | 1.87 |
| these bought by the customer, with | 0.70 | 0.61 | 0.58 |
| these bought by the customer, without | 0.19 | 0.26 | 0.26 |

## Electronics, 2,000 orders

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3,949 | 3.17 | 0.02 | +3.15 | 0.05 | 0.02 | +0.03 | 0.05 | 0.02 | +0.03 |
| 2 | 1,624 | 2.55 | 0.10 | +2.45 | 0.05 | 0.03 | +0.02 | 0.05 | 0.03 | +0.02 |
| 3 to 5 | 1,373 | 1.95 | 0.07 | +1.88 | 0.05 | 0.03 | +0.02 | 0.05 | 0.03 | +0.02 |
| 6 to 20 | 597 | 1.06 | 0.07 | +0.99 | 0.06 | 0.03 | +0.03 | 0.06 | 0.03 | +0.03 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.03 | 0.07 | 0.07 |
| of the first 4 shown, with | 1.68 | 0.02 | 0.02 |
| of the first 4 shown, without | 0.03 | 0.01 | 0.01 |
| places that are no best sellers, of 10 | 10.00 | 0.00 | 0.00 |
| pages with such a place | 1.00 | 0.00 | 0.00 |
| such places bought by the customer, 10 to 20 buyers, with | 0.08 |  |  |
| such places bought by the customer, 10 to 20 buyers, without | 0.01 |  |  |
| items in the rows of two purchases, with | 1.27 | 0.00 | 0.00 |
| items in the rows of two purchases, without | 0.06 | 0.00 | 0.00 |
| these bought by the customer, with | 0.95 |  |  |
| these bought by the customer, without | 0.03 |  |  |
| items new in the row of a purchase of the last week, with | 2.23 | 0.00 | 0.00 |
| items new in the row of a purchase of the last week, without | 0.23 | 0.00 | 0.00 |
| these bought by the customer, with | 0.90 |  |  |
| these bought by the customer, without | 0.07 |  |  |

## Cosmetics, 2,000 orders

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 15,820 | 8.10 | 0.43 | +7.66 | 0.46 | 0.43 | +0.03 | 0.46 | 0.43 | +0.03 |
| 2 | 8,586 | 5.02 | 0.34 | +4.69 | 0.49 | 0.46 | +0.03 | 0.49 | 0.46 | +0.03 |
| 3 to 5 | 11,007 | 3.11 | 0.38 | +2.72 | 0.51 | 0.46 | +0.04 | 0.51 | 0.46 | +0.04 |
| 6 to 20 | 8,484 | 1.74 | 0.48 | +1.25 | 0.62 | 0.54 | +0.08 | 0.62 | 0.54 | +0.08 |
| 21 or more | 2,183 | 1.20 | 0.79 | +0.42 | 1.11 | 0.87 | +0.24 | 1.10 | 0.86 | +0.25 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.08 | 0.52 | 0.52 |
| of the first 4 shown, with | 2.22 | 0.32 | 0.31 |
| of the first 4 shown, without | 0.24 | 0.29 | 0.29 |
| places that are no best sellers, of 10 | 10.00 | 0.28 | 0.27 |
| pages with such a place | 1.00 | 0.07 | 0.07 |
| such places bought by the customer, 10 to 20 buyers, with | 0.15 | 0.38 | 0.36 |
| such places bought by the customer, 10 to 20 buyers, without | 0.06 | 0.25 | 0.24 |
| items in the rows of two purchases, with | 3.11 | 0.01 | 0.01 |
| items in the rows of two purchases, without | 0.62 | 0.01 | 0.01 |
| these bought by the customer, with | 0.81 | 0.24 | 0.19 |
| these bought by the customer, without | 0.06 | 0.15 | 0.11 |
| items new in the row of a purchase of the last week, with | 7.31 | 0.08 | 0.08 |
| items new in the row of a purchase of the last week, without | 0.82 | 0.05 | 0.05 |
| these bought by the customer, with | 0.89 | 0.37 | 0.36 |
| these bought by the customer, without | 0.04 | 0.10 | 0.11 |

## Electronics, 10,000 orders

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8,324 | 3.54 | 0.05 | +3.49 | 0.05 | 0.05 | +0.00 | 0.05 | 0.05 | +0.00 |
| 2 | 5,504 | 2.92 | 0.06 | +2.86 | 0.06 | 0.06 | +0.00 | 0.06 | 0.06 | +0.00 |
| 3 to 5 | 9,385 | 2.19 | 0.08 | +2.11 | 0.06 | 0.06 | +0.00 | 0.06 | 0.06 | +0.00 |
| 6 to 20 | 11,070 | 1.16 | 0.11 | +1.05 | 0.08 | 0.08 | +0.00 | 0.08 | 0.08 | +0.00 |
| 21 or more | 3,361 | 0.47 | 0.15 | +0.31 | 0.14 | 0.12 | +0.02 | 0.14 | 0.12 | +0.02 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.02 | 0.09 | 0.09 |
| of the first 4 shown, with | 1.18 | 0.05 | 0.05 |
| of the first 4 shown, without | 0.05 | 0.04 | 0.04 |
| places that are no best sellers, of 10 | 10.00 | 0.04 | 0.03 |
| pages with such a place | 1.00 | 0.03 | 0.03 |
| such places bought by the customer, 10 to 20 buyers, with | 0.09 | 0.45 | 0.37 |
| such places bought by the customer, 10 to 20 buyers, without | 0.01 | 0.38 | 0.31 |
| items in the rows of two purchases, with | 1.62 | 0.00 | 0.00 |
| items in the rows of two purchases, without | 0.38 | 0.00 | 0.00 |
| these bought by the customer, with | 0.76 | 1.00 | 1.00 |
| these bought by the customer, without | 0.03 |  |  |
| items new in the row of a purchase of the last week, with | 2.92 | 0.01 | 0.01 |
| items new in the row of a purchase of the last week, without | 0.93 | 0.01 | 0.01 |
| these bought by the customer, with | 0.68 | 0.50 | 0.50 |
| these bought by the customer, without | 0.01 | 0.15 | 0.19 |

## Cosmetics, 10,000 orders

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 25,840 | 7.84 | 0.56 | +7.28 | 0.56 | 0.56 | +0.00 | 0.56 | 0.56 | +0.00 |
| 2 | 23,012 | 5.01 | 0.38 | +4.63 | 0.58 | 0.58 | -0.00 | 0.58 | 0.58 | -0.00 |
| 3 to 5 | 45,298 | 3.09 | 0.43 | +2.66 | 0.63 | 0.63 | -0.00 | 0.63 | 0.63 | -0.00 |
| 6 to 20 | 78,061 | 1.78 | 0.61 | +1.17 | 0.82 | 0.75 | +0.08 | 0.80 | 0.73 | +0.07 |
| 21 or more | 58,793 | 1.27 | 0.92 | +0.35 | 1.35 | 1.10 | +0.25 | 1.31 | 1.07 | +0.24 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 0.08 | 0.69 | 0.69 |
| of the first 4 shown, with | 1.39 | 0.49 | 0.48 |
| of the first 4 shown, without | 0.36 | 0.43 | 0.42 |
| places that are no best sellers, of 10 | 10.00 | 1.91 | 1.88 |
| pages with such a place | 1.00 | 0.32 | 0.31 |
| such places bought by the customer, 10 to 20 buyers, with | 0.16 | 0.38 | 0.36 |
| such places bought by the customer, 10 to 20 buyers, without | 0.07 | 0.25 | 0.23 |
| items in the rows of two purchases, with | 3.68 | 0.52 | 0.51 |
| items in the rows of two purchases, without | 2.04 | 0.47 | 0.46 |
| these bought by the customer, with | 0.47 | 0.10 | 0.10 |
| these bought by the customer, without | 0.06 | 0.07 | 0.07 |
| items new in the row of a purchase of the last week, with | 6.78 | 0.56 | 0.56 |
| items new in the row of a purchase of the last week, without | 1.99 | 0.40 | 0.40 |
| these bought by the customer, with | 0.73 | 0.30 | 0.30 |
| these bought by the customer, without | 0.04 | 0.08 | 0.08 |

## Online Retail II, a year

| buyers of the item | purchases | 0.5.0, with | without | difference | whole, others, with | without | difference | whole, half, with | without | difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 171 | 9.75 | 2.94 | +6.81 | 3.06 | 2.94 | +0.12 | 3.06 | 2.94 | +0.12 |
| 2 | 266 | 5.94 | 1.95 | +3.98 | 2.84 | 2.74 | +0.10 | 2.84 | 2.74 | +0.10 |
| 3 to 5 | 1,386 | 4.04 | 1.69 | +2.35 | 2.95 | 2.88 | +0.07 | 2.95 | 2.88 | +0.07 |
| 6 to 20 | 11,850 | 3.07 | 2.18 | +0.89 | 4.26 | 2.91 | +1.35 | 3.99 | 2.72 | +1.27 |
| 21 or more | 260,171 | 3.24 | 3.13 | +0.11 | 4.17 | 3.91 | +0.26 | 4.13 | 3.86 | +0.27 |

| | 0.5.0 | whole, others | whole, half |
|---|---:|---:|---:|
| shown for an item that nobody named, of 10, bought by the customer | 1.12 | 2.36 | 2.34 |
| of the first 4 shown, with | 1.60 | 1.95 | 1.92 |
| of the first 4 shown, without | 1.54 | 1.84 | 1.80 |
| places that are no best sellers, of 10 | 10.00 | 9.83 | 9.82 |
| pages with such a place | 1.00 | 0.98 | 0.98 |
| such places bought by the customer, 10 to 20 buyers, with | 0.30 | 0.48 | 0.44 |
| such places bought by the customer, 10 to 20 buyers, without | 0.23 | 0.29 | 0.26 |
| items in the rows of two purchases, with | 6.61 | 21.35 | 21.21 |
| items in the rows of two purchases, without | 6.49 | 20.98 | 20.83 |
| these bought by the customer, with | 0.18 | 0.18 | 0.18 |
| these bought by the customer, without | 0.16 | 0.16 | 0.16 |
| items new in the row of a purchase of the last week, with | 2.61 | 3.38 | 3.45 |
| items new in the row of a purchase of the last week, without | 2.26 | 3.05 | 3.09 |
| these bought by the customer, with | 0.35 | 0.44 | 0.44 |
| these bought by the customer, without | 0.21 | 0.29 | 0.29 |

## The cap

The share of the places that are no best sellers which a buyer of the asked item had bought, for items with 10 to 20 buyers, as the mean of the shops where both caps leave 100 such places:

- made up, 6 shops: whole, others 0.452, whole, half 0.391
- public orders, 5 shops: whole, others 0.436, whole, half 0.397
