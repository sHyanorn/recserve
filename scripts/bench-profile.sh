#!/usr/bin/env bash
# CPU profiles of docs/BENCHMARK_PROTOCOL.md (Profiles and an optimization): the
# scenario SCENARIO, replay (the default) or stream, cache off, RATE (400)
# requests/s; 30 s profiles of the gateway and of annshard-0
# while each container's CPU per request is measured. The profiles' top
# functions, by their own time and with what they call, go to
# OUT/RATE-*.txt, the profiles to OUT/raw.
cd "$(dirname "$0")/.."
OUT=${OUT:-bench-results/m6/profile}
RATE=${RATE:-400}
source scripts/bench-lib.sh
export CACHE_SIZE=0
env_record
p=$OUT/$RATE
ARGS=()
[[ ${SCENARIO:-replay} == stream ]] && ARGS=(-stream)
fresh
noise "$p" before
loadgen "$p" "$RATE" 10s 40s "${ARGS[@]}"
sleep 10
snapshot "$p" at0
curl -sf "http://$(ip_of gateway):8081/debug/pprof/profile?seconds=30" -o "$OUT/raw/$RATE-gateway.pprof" &
curl -sf "http://$(ip_of annshard-0):6060/debug/pprof/profile?seconds=30" -o "$OUT/raw/$RATE-annshard-0.pprof"
wait %1
wait "$LOADGEN" || true
snapshot "$p" at1
noise "$p" after
bin/benchsum run -prefix "$p" -samples "$(samples "$p")"
for c in gateway annshard-0; do
	go tool pprof -top -nodecount=25 "$OUT/raw/$RATE-$c.pprof" 2>/dev/null >"$p-$c.txt"
	go tool pprof -top -cum -nodecount=120 "$OUT/raw/$RATE-$c.pprof" 2>/dev/null >"$p-$c-cum.txt"
done
down
