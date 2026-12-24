# A swap in a big shop

What a gateway's customers and checkouts wait for while it swaps to a bundle of a newer export, before and after D175 and D176. The records are in [`bench-results/big-swap`](../../bench-results/big-swap), with the tables that `table.py` makes of them. From the repository's root, with `$SHOP` a directory outside it:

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
