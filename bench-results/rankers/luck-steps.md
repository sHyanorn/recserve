# How the tables of D219 to D222 are made

The programs need the builder that tries two settings of ALS (D200), which was taken out after D164. The last commit with both is 8c27326d85dffc29bf90639ff63ed5f8f734adb8, and these steps run in its `tools/bundle`. They took about eight hours on 4 vCPUs and leave 55 GB in WORK. Each goes on after a stop.

`DATA` has the files of the four categories (`scripts/data.sh`), and `SHOPS` is `tools/bundle` of a worktree at aeedcf5, as the header of `together.py` says. `$P` is the way that went to the other half.

```bash
run() { uv run --frozen --with openpyxl==3.1.5 python "$@"; }
FROM="--data DATA --shops SHOPS" P="3 of 100 trees at 0.15" B="rows by request 0.5 + 3 of 100 trees at 0.15"

# luck.md
run draws.py read WORK $FROM --half 0
run draws.py teach WORK --half 0 --ranker today --draws 10
run draws.py teach WORK --half 0 --ranker today --draws 10 --drawn "the others"
run draws.py teach WORK --half 0 --ranker today --draws 10 --drawn "LightGBM's own"
run draws.py teach WORK --half 0 --ranker "1,000 requests" --draws 10 --drawn "the requests" --case Video_Games Musical_Instruments Baby_Products Industrial_and_Scientific
run draws.py luck WORK luck.md

# luck-choosing.md, and with --once luck-choosing-once.md
run draws.py teach WORK --half 0 --ranker today "200 others" "400 others" "all others" "rows by request 0.5" "features 0.5" "features 0.8" "3 of 100 trees at 0.1" "$P" "3 of 100 trees at 0.2" "5 of 60 trees at 0.15" "5 of 60 trees at 0.25" "5 of 60 trees at 0.35" "10 of 30 trees at 0.3" "10 of 30 trees at 0.5" "10 of 30 trees at 0.7" "$B"
run draws.py choose WORK luck-choosing.md --ranker "$B"

# luck-time.md, with nothing else running; WORK/cost/31k/split and WORK/cost/3m/split are split.py's three files, named Shop, of
# build_time.py's second shop and of experiments/big-swap/gen.py --rows 3000000 --items 100000 --end 1798070400
run draws.py cost WORK --shop 31k --rounds 3 --ranker today "$P"
run draws.py cost WORK --shop 3m --rounds 2 --ranker today "$P"
run draws.py costs WORK luck-time.md --ranker "$P"

# luck-counted.md, and with --once luck-counted-once.md; luck-small.md, luck-intervals.md
run draws.py read WORK $FROM --half 1
run draws.py small WORK $FROM
run draws.py teach WORK --half 1 --ranker today "$P" "500 requests" "500 requests + $P" "1,000 requests" "1,000 requests + $P"
run draws.py teach-small WORK --ranker today "$P" "linear, 100 others"
run draws.py count WORK luck-counted.md --ranker "$P"
run draws.py smalls WORK luck-small.md --ranker "linear, 100 others" "$P"
run draws.py intervals WORK luck-intervals.md

# luck-requests.md
run draws.py read WORK $FROM --half 0 --case "the four categories"
run draws.py teach WORK --half 0 --case "the four categories" --ranker today "500 requests" "1,000 requests" "2,500 requests" "every request"
run draws.py requests WORK luck-requests.md --ranker "500 requests" "1,000 requests" "2,500 requests" "every request"

# ../als/choice-choosing.md and ../als/choice-counted.md
for half in 0 1; do for small in "" --small; do
  run choice.py read WORK $FROM --half $half $small
  run choice.py teach WORK --half $half $small --ranker today
  run choice.py try WORK --half $half $small --ranker today
  run choice.py try WORK --half $half $small --ranker "$P"
done; done
run choice.py choose WORK choice-choosing.md --by "$P"
run choice.py count WORK choice-counted.md --way "from 30 requests" --by "$P"
```
