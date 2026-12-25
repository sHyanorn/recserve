# Ways to teach the ranker of a small shop

`draws.py smalls` at ab42d17: shops of 50, 100, 200, 400, 800, 1600, 3200, 6400, 12800 customers, those of `bench-results/als/small.md`, judged by others' requests. From 500 requests on trees learn, below a linear ranker, which has every candidate of a request today, drawn to the general weights of the six other data sets. Right items against today's ranker, each shop a mean over three draws, then a mean over the data sets with more than two shops in the class, with its 95% interval over the shops.

`draws.py` was taken out with the builder that tries two settings of ALS. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8. [Its steps](luck-steps.md).

| requests that teach | shops; data sets | linear, 100 others | 3 of 100 trees at 0.15 |
|---|---|---|---|
| none | 122; 6 | +0.0% (+0.0% to +0.0%) | +0.0% (+0.0% to +0.0%) |
| 1 to 9 | 299; 7 | +0.6% (-0.6% to +2.0%) | +0.0% (+0.0% to +0.0%) |
| 10 to 29 | 153; 7 | -0.1% (-1.2% to +1.0%) | +0.0% (+0.0% to +0.0%) |
| 30 to 99 | 175; 7 | -0.0% (-0.8% to +0.9%) | +0.0% (+0.0% to +0.0%) |
| 100 to 299 | 120; 7 | -0.2% (-0.9% to +0.4%) | +0.0% (+0.0% to +0.0%) |
| 300 to 499 | 77; 6 | +0.0% (-0.5% to +0.7%) | +0.0% (+0.0% to +0.0%) |
| 500 or more | 12; 2 | +0.0% (+0.0% to +0.0%) | -1.1% (-3.5% to +3.3%) |
| all | 958; 7 | +0.0% (-0.3% to +0.4%) | -0.0% (-0.1% to +0.1%) |
