# A swap in a big shop

What a gateway's customers and checkouts wait for while it swaps to a bundle of a newer export, before and after D175 and D176. The records are in [`bench-results/big-swap`](../../bench-results/big-swap), with the table that `table.py` makes of them. From the repository's root, with `$SHOP` a directory outside it:

```bash
export PYTHONPATH=tools/bundle ORT_LIB=$(find tools/bundle/.venv -name 'libonnxruntime.so.*')     # after uv sync in tools/bundle
py=tools/bundle/.venv/bin/python; build="$py tools/bundle/build.py"; made="--category Shop --encoder onnx"
$py experiments/big-swap/gen.py $SHOP/small --rows 100000 --items 5000
$py tools/bundle/split.py $SHOP/small/orders.csv $SHOP/small/day --for-sale $SHOP/small/for-sale.csv
$build $SHOP/small/day $SHOP/small/bundle $made --ranker --stream 14 --recency --retention 365
$py experiments/big-swap/gen.py $SHOP --rows 3000000 --items 100000
$py tools/bundle/split.py $SHOP/orders.csv $SHOP/day1 --for-sale $SHOP/for-sale.csv
$py tools/bundle/split.py $SHOP/new-orders.csv $SHOP/day2 --for-sale $SHOP/new-for-sale.csv
for day in day1 day2; do $build $SHOP/$day $SHOP/$day/bundle $made --ranker-from $SHOP/small/bundle/*; done
experiments/big-swap/run.sh $SHOP bench-results/big-swap <gateway before> <gateway after>
$py experiments/big-swap/table.py bench-results/big-swap
```

The big bundles take the ranker of the small shop, since training one on 3,000,000 lines had not ended after 13 minutes and neither the swap nor the state depends on its weights.
