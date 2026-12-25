#!/bin/bash
# million.sh BUNDLES RUNS NAME=GATEWAY...: the seconds that each gateway, a
# binary, takes for a swap between the two bundles in BUNDLES, make synth's
# s1m/bundle, in turn, RUNS times, with nothing else to do. ORT_LIB is
# libonnxruntime.so.1.31.1.
set -euo pipefail
bundles=("$1"/*) runs=$2
shift 2
: "${ORT_LIB:?}"
answer=$(mktemp)
grep -m1 'model name' /proc/cpuinfo
for n in $(seq "$runs"); do
  for side in "$@"; do
    "${side#*=}" -addr localhost:18080 -admin-addr localhost:18081 -ort-lib "$ORT_LIB" -bundle "${bundles[0]}" 2>/dev/null &
    until curl -sf localhost:18080/readyz >/dev/null; do sleep 0.2; done
    printf '%s run %d: %.1f s, %d items, peak %d MiB\n' "${side%%=*}" "$n" \
      $(curl -s -o "$answer" -w '%{time_total}' localhost:18081/v1/admin/swap -d "{\"bundle\":\"${bundles[1]}\"}") \
      "$(jq .items "$answer")" "$(awk '/VmHWM/ {print $2 / 1024}' /proc/$!/status | cut -d. -f1)"
    kill $!
    wait $! || true
  done
done
