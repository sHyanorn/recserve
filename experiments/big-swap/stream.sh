#!/bin/bash
# stream.sh SHOP EVENTS OUT RUNS NAME=GATEWAY...: how long a request takes with one
# event after each and no load beside it: loadgen -stream with 200 requests a
# second for 40 s, on the rows of EVENTS, against gateways that hold SHOP/day1, in
# turn, RUNS times each, as run.sh does. A run whose record is in OUT is not made
# again. ORT_LIB is libonnxruntime.so.1.31.1.
set -euo pipefail
day=$(realpath "$1/day1") events=$(realpath "$2") out=$(realpath "$3") runs=$4
shift 4
loadgen=$(mktemp -d)/loadgen
(cd "$(dirname "$0")/../.." && go build -o "$loadgen" ./cmd/loadgen)
for n in $(seq "$runs"); do
  for side in "$@"; do
    record=$out/${side%%=*}-$n.txt
    [ -e "$record" ] && continue
    "${side#*=}" -ort-lib "$ORT_LIB" -addr 127.0.0.1:8080 -admin-addr 127.0.0.1:8081 -history-retention 8760h -cache-size 0 \
      -bundle "$(echo "$day"/bundle/*)" -preload "$day/Shop.train.csv.gz,$day/Shop.valid.csv.gz,$day/Shop.test.csv.gz" 2> "$loadgen.log" &
    pid=$!
    trap 'kill $pid 2> /dev/null || true' EXIT
    until curl -fs localhost:8080/readyz > /dev/null; do kill -0 $pid; sleep 0.2; done
    "$loadgen" -stream -rate 200 -warmup 5s -duration 40s -k 10 -split "$events" > "$record.part"
    kill $pid
    wait $pid || true
    mv "$record.part" "$record"
  done
done
