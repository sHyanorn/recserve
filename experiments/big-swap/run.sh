#!/bin/bash
# run.sh SHOP OUT BEFORE AFTER [RUNS]: load.go against two gateways, in turn,
# RUNS times each (3), on one machine. SHOP holds day1 and day2, each with the
# three files of split.py and a bundle of build.py (README.md); BEFORE and AFTER
# are the gateways' binaries. A run whose record is in OUT is not made again.
# ORT_LIB is libonnxruntime.so.1.31.1, LOAD other flags for load.go.
set -euo pipefail
shop=$(realpath "$1") out=$(realpath "$2") runs=${5:-3}
declare -A gateway=([before]=$(realpath "$3") [after]=$(realpath "$4"))
load=$(mktemp -d)/load
go build -o "$load" "$(dirname "$0")/load.go"
files() { echo "$1/Shop.train.csv.gz,$1/Shop.valid.csv.gz,$1/Shop.test.csv.gz"; }
cd "$shop"
for n in $(seq "$runs"); do
  for side in before after; do
    record=$out/$side-$n.txt
    [ -e "$record" ] && continue
    started=$(date +%s.%N)
    "${gateway[$side]}" -ort-lib "$ORT_LIB" -addr 127.0.0.1:8080 -admin-addr 127.0.0.1:8081 -history-retention 8760h \
      -bundle "$(echo day1/bundle/*)" -preload "$(files day1)" 2> "$load.log" &
    pid=$!
    trap 'kill $pid 2> /dev/null || true' EXIT
    until curl -fs localhost:8080/readyz > /dev/null; do kill -0 $pid; sleep 0.2; done
    {
      printf 'start took %.1f s\n' "$(echo "$(date +%s.%N) - $started" | bc)"
      "$load" -pid $pid -files "$(files day2)" -bundle "$(echo day2/bundle/*)" ${LOAD:-}
      awk '/VmHWM/ {printf "most memory %d MiB\n", $2 / 1024}' /proc/$pid/status
    } > "$record.part"
    kill $pid
    wait $pid || true
    mv "$record.part" "$record"
  done
done
