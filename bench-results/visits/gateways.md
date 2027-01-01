# Item pages before and after the category fills them

`gateways.py` at 7e46058b, by the line of docs/DECISIONS.md, D441: a gateway without the change and one with it, on the same bundle of the orders before the period. The period of the wholesaler, Online Retail II's first year, is its last 28 days, and that of the others the 28 days before the last 28. The wholesaler names no categories. `marketplace` is one visitor in eight.

p@10: of up to 5,000 customers the first day in the period on which they buy several products, each asked, the others right. The interval is over the customers.

| shop | customers | pages | the same answer, byte for byte | before | after | change |
|---|---:|---:|---:|---:|---:|---|
| wholesaler | 1,424 | 35,302 | 100.0% | 0.1470 | 0.1470 | +0.0% (+0.0% to +0.0%) |
| cosmetics | 5,000 | 42,708 | 61.8% | 0.0573 | 0.0590 | +2.9% (+1.7% to +4.2%) |
| marketplace | 5,000 | 10,828 | 56.8% | 0.0263 | 0.0280 | +6.4% (+4.3% to +8.5%) |

Milliseconds of 20,000 answers, asked one after another over one connection on Intel(R) Xeon(R) Processor @ 2.10GHz, 4 CPUs, by a client on the same machine.

| shop | products | categories | gateway | median | 99th percentile |
|---|---:|---:|---|---:|---:|
| wholesaler | 3,958 | 0 | before | 0.15 | 0.50 |
| wholesaler | 3,958 | 0 | after | 0.15 | 0.52 |
| cosmetics | 36,507 | 421 | before | 0.17 | 0.60 |
| cosmetics | 36,507 | 421 | after | 0.22 | 0.67 |
| marketplace | 49,333 | 1,041 | before | 0.17 | 0.61 |
| marketplace | 49,333 | 1,041 | after | 0.22 | 0.67 |
