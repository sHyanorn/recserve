# A big shop's split, build and comparison

How long they take and how much memory, before and after D195 to D197, and what customers feel of a build beside the gateway. The records are in [`bench-results/big-build`](../../bench-results/big-build). From the repository's root, after `uv sync` in tools/bundle and `make build`, with `$OLD` and `$NEW` checkouts of the two versions of the tools and `$SHOP` a directory outside the repository:

```bash
export PYTHONPATH=tools/bundle
py=tools/bundle/.venv/bin/python here=experiments/big-build out=bench-results/big-build
run() { $py $here/run.py $1 $SHOP/$2 $out/$2 "${@:3}"; }
$py experiments/big-swap/gen.py $SHOP/s3 --rows 3000000 --items 100000 --end 1798070400
$py experiments/big-swap/gen.py $SHOP/s10 --rows 10000000 --items 300000 --end 1798070400

for n in 1 2 3; do run $OLD s3 before-$n; run $NEW s3 after-$n; done
run $NEW s3 draws-1 split bundles draws      # every customer once, and ten draws
run $OLD s10 before-1; run $NEW s10 after-1

$py $here/beside.py $SHOP/s3 $out/beside <gateway image> none= old='<image of the old tools>' one='<image of the new tools>'
for s in s3 s10; do $here/round.sh $SHOP/$s "after-1/day1/bundle/<version>" <image prefix> <tag> > $out/round-$s.txt 2>&1; done
$here/round.sh $SHOP/s3 "after-1/day1/bundle/<version>" <image prefix> <tag> 2g > $out/round-s3-2g.txt 2>&1     # memory runs out
$py $here/table.py $out
```

`run.py` writes each step to its record when the step has ended and does not run it again, so a round that was stopped goes on where it was. Nothing else may run on the machine meanwhile.
