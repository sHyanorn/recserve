#!/bin/bash
# run.sh SHOP OUT RUNS NAME=GATEWAY...: load.go against the gateways, binaries
# that the records call by their names, in turn, RUNS times each, on one machine.
# SHOP holds day1, the three files of split.py and a bundle of build.py, and
# day2, the files of the next export with a bundle to swap to, or without one,
# when the run ends after their preload. The files in SHOP/during, if there are
# any, are loaded during the swap. A run whose record is in OUT is not made
# again. ORT_LIB is libonnxruntime.so.1.31.1, LOAD other flags for load.go.
set -euo pipefail
shop=$(realpath "$1") out=$(realpath "$2") runs=$3
shift 3
load=$(mktemp -d)/load
go build -o "$load" "$(dirname "$0")/load.go"
files() { [ -e "$1" ] && echo "$1/Shop.train.csv.gz,$1/Shop.valid.csv.gz,$1/Shop.test.csv.gz" || true; }
bundle() { [ -e "$1/bundle" ] && echo "$1"/bundle/* || true; }
gateways=()
for side in "$@"; do gateways+=("${side%%=*}=$(realpath "${side#*=}")"); done
cd "$shop"
for n in $(seq "$runs"); do
  for side in "${gateways[@]}"; do
    record=$out/${side%%=*}-$n.txt
    [ -e "$record" ] && continue
    started=$(date +%s.%N)
    OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4317 "${side#*=}" -ort-lib "$ORT_LIB" -addr 127.0.0.1:8080 -admin-addr 127.0.0.1:8081 -history-retention 8760h \
      -bundle "$(bundle day1)" -preload "$(files day1)" 2> "$load.log" &
    pid=$!
    trap 'kill $pid 2> /dev/null || true' EXIT
    until curl -fs localhost:8080/readyz > /dev/null; do kill -0 $pid; sleep 0.2; done
    {
      printf 'start took %.1f s\n' "$(echo "$(date +%s.%N) - $started" | bc)"
      "$load" -pid $pid -traces 127.0.0.1:4317 -files "$(files day2)" -bundle "$(bundle day2)" -during "$(files during)" ${LOAD:-}
      awk '/VmHWM/ {printf "most memory %d MiB\n", $2 / 1024}' /proc/$pid/status
    } > "$record.part"
    kill $pid
    wait $pid || true
    mv "$record.part" "$record"
  done
done
