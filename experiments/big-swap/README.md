# A swap in a big shop

What a gateway's customers and checkouts wait for while it loads a newer export and swaps to its bundle, before and after D175, D176 and D179. The records are in [`bench-results/big-swap`](../../bench-results/big-swap), with the tables that `table.py` makes of them. From the repository's root, with `$SHOP` a directory outside it:

```bash
export PYTHONPATH=tools/bundle ORT_LIB=$(find tools/bundle/.venv -name 'libonnxruntime.so.*')     # after uv sync in tools/bundle
py=tools/bundle/.venv/bin/python gen=experiments/big-swap/gen.py run=experiments/big-swap/run.sh out=bench-results/big-swap
split() { $py tools/bundle/split.py $1/$2orders.csv $3 --for-sale $1/$2for-sale.csv; }
build() { $py tools/bundle/build.py $1 $2 --category Shop --encoder onnx "${@:3}"; }

$py $gen $SHOP/small --rows 100000 --items 5000; split $SHOP/small "" $SHOP/small/day
build $SHOP/small/day $SHOP/small/bundle --ranker --stream 14 --recency --retention 365
ranker="--ranker-from $(echo $SHOP/small/bundle/*)"

# A swap: 3,000,000 lines
$py $gen $SHOP/s3 --rows 3000000 --items 100000; split $SHOP/s3 "" $SHOP/s3/day1; split $SHOP/s3 new- $SHOP/s3/day2
for day in day1 day2; do build $SHOP/s3/$day $SHOP/s3/$day/bundle $ranker; done
$run $SHOP/s3 $out 3 before=<gateway> after=<gateway>

# The same swap while a file of 3,000,000 other lines is loaded
$py $gen $SHOP/other --rows 3000000 --items 100000 --seed 2; split $SHOP/other "" $SHOP/other/day
mkdir $SHOP/busy; ln -s $SHOP/s3/day1 $SHOP/s3/day2 $SHOP/busy; ln -s $SHOP/other/day $SHOP/busy/during
$run $SHOP/busy $out/busy 3 before=<gateway> first=<gateway> after=<gateway>

# The preload of 1,000,000 lines, 50,000 of them one customer's, whose times are days
$py $gen $SHOP/large --rows 1000000 --items 50000 --largest 50000; split $SHOP/large "" $SHOP/large/day
build $SHOP/large/day $SHOP/large/bundle $ranker
mkdir -p $SHOP/largest/day1; ln -s $SHOP/small/day/*.gz $SHOP/large/bundle $SHOP/largest/day1; ln -s $SHOP/large/day $SHOP/largest/day2
$run $SHOP/largest $out/largest 3 before=<gateway> first=<gateway> after=<gateway>
```

The big bundles take the ranker of the small shop, since training one on 3,000,000 lines had not ended after 13 minutes and neither the swap nor the state depends on its weights.

## The load of the week's file (D179)

The same shop, and the gateway of 0.4.0 with bundles of its own builder. A run of `$SHOP/load` ends after the preload, since its day2 has no bundle. `load.go` takes the ranker's time from the gateway's traces.

```bash
old=$SHOP/v0.4.0 out=bench-results/big-swap/load
git worktree add $old v0.4.0
builtold() { $py $old/tools/bundle/build.py $1 $2 --category Shop --encoder onnx "${@:3}"; }     # with PYTHONPATH=$old/tools/bundle
builtold $SHOP/small/day $SHOP/small/bundle-old --ranker --stream 14 --recency --retention 365
for day in day1 day2; do builtold $SHOP/s3/$day $SHOP/s3/$day/bundle-old --ranker-from $(echo $SHOP/small/bundle-old/*); done
for kind in load swap; do for v in new old; do for day in day1 day2; do
  mkdir -p $SHOP/$kind/$v/$day; ln -s $SHOP/s3/$day/*.csv.gz $SHOP/$kind/$v/$day
  [ $kind$day = loadday2 ] || ln -s $SHOP/s3/$day/bundle$([ $v = old ] && echo -old) $SHOP/$kind/$v/$day/bundle
done; done; done

for n in 1 2 3; do $run $SHOP/load/old $out $n 0.4.0=<gateway>; $run $SHOP/load/new $out $n 44d18aa=<gateway> 66f64a1=<gateway>; done
$run $SHOP/swap/old $out/swap 1 0.4.0=<gateway>; $run $SHOP/swap/new $out/swap 6 44d18aa=<gateway> 66f64a1=<gateway>
python3 experiments/big-swap/table.py $out 0.4.0 44d18aa 66f64a1
```

In swaps 2 and 5 the two gateways changed places, and in the second run of `stream.sh` below, since the one that starts right behind another run is slower by a second or two.

Rows that all come late, each an hour older than one that the gateway holds:

```bash
mkdir -p $SHOP/load/hour/day2; ln -s $SHOP/load/new/day1 $SHOP/load/hour/day1
older() { zcat $SHOP/s3/day1/Shop.$1.csv.gz | awk -F, -v OFS=, 'NR > 1 {$4 -= 3600000} 1' | gzip > $SHOP/load/hour/day2/Shop.$2.csv.gz; }
older valid train; older test test; zcat $SHOP/s3/day1/Shop.test.csv.gz | head -n 1 | gzip > $SHOP/load/hour/day2/Shop.valid.csv.gz
$run $SHOP/load/hour $out/hour 1 44d18aa=<gateway> 66f64a1=<gateway>
```

What the lock costs, from a gateway of 44d18aa with `lock.patch`, which writes a line for each time the lock is taken and for each request. `RECSERVE_PIECES=1` makes `State.Add` take it for each event, `RECSERVE_ONE_LOCK=1` makes the ranker's features take it once:

```bash
git worktree add $SHOP/probe 44d18aa && git -C $SHOP/probe apply $PWD/experiments/big-swap/lock.patch && (cd $SHOP/probe && go build -o probe ./cmd/gateway)
RECSERVE_PROBE=$SHOP/now.csv $run $SHOP/load/new $out/lock 1 now=$SHOP/probe/probe
python3 experiments/big-swap/lock.py $SHOP/now.csv $out/lock/now-1.txt > $out/lock/now.txt
```

One event after each request, without a load. `new.csv.gz` holds the rows of day2's test file that are newer than day1's last:

```bash
experiments/big-swap/stream.sh $SHOP/load/new $SHOP/new.csv.gz $out/stream 3 44d18aa=<gateway> 66f64a1=<gateway>
```

Whether the answers after the load are the same, byte for byte, from two gateways that hold day1, on the ports 8080 and 8081 and on 8090 and 8091, with every `-budget-` flag 0, so that no answer runs out of time:

```bash
python3 experiments/big-swap/same.py <day2's three files, a comma between them> 2000 8080:8081 8090:8091 > $out/same.txt
```

The seconds of a swap between two made-up catalogs of 1,000,000 items, `make synth SEED=1`'s, in turn (D211):

```bash
experiments/big-swap/million.sh data/synth/s1m/bundle 5 53c0df5=<gateway> 104c6a8=<gateway> 3672d42=<gateway> > bench-results/fast/swap-1m.txt
```
