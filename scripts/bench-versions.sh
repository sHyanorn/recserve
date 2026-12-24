#!/usr/bin/env bash
# Versions of the services against each other (docs/BENCHMARK_PROTOCOL.md,
# Versions in turns):
#   scripts/bench-versions.sh RATE SIDE...
# A SIDE is TAG:VERSION, the images recserve/*:TAG on the bundle
# DATA/bundle/VERSION. Each side runs once in each of three rounds, on fresh
# services, the cache off, by the scenario SCENARIO, replay (the default) or
# stream, as in bench-sweep.sh. Results in OUT/TAG-VERSION, and the table of
# all of them in OUT/versions-RATE.md. A run already written is kept.
cd "$(dirname "$0")/.."
RATE=$1
shift
ALL=${OUT:?set OUT}
source scripts/bench-lib.sh
export CACHE_SIZE=0 TAG VERSION
ARGS=()
[[ ${SCENARIO:-replay} == stream ]] && ARGS=(-stream) SETTLE=5
FULL=("${COMPOSE[@]}")
for n in 1 2 3; do
	for side in "$@"; do
		TAG=${side%:*} VERSION=${side#*:}
		OUT=$ALL/$TAG-$VERSION
		mkdir -p "$OUT/raw"
		env_record
		p=$OUT/$RATE-run$n
		[[ -s $p.summary.json ]] && continue
		COMPOSE=("${FULL[@]}")
		# The gateway of M6 has no -stream-scan.
		if ! docker run --rm "recserve/gateway:$TAG" -h 2>&1 | grep -q stream-scan; then
			"${FULL[@]}" --profile '*' config --format json | jq '.services.gateway.command -= ["-stream-scan=false"]' >"$OUT/raw/compose.json"
			COMPOSE=(docker compose -f "$OUT/raw/compose.json")
		fi
		one_run "$p" "$RATE" "${ARGS[@]}"
	done
done
down
{
	echo "| Images | Bundle | p50 | p99 | p99 of each run | Degraded, each run | Gateway ms CPU per recommendation | Shards | Valkey | Noisy |"
	echo "|---|---|---:|---:|---|---|---:|---:|---:|---|"
	for side in "$@"; do
		jq -rs --arg side "$side" 'def r(d): . * pow(10; d) | round / pow(10; d);
			def mid(f): map(f) | sort[1];
			def list(f): map(f | tostring) | join(" / ");
			def shards: .cpu_ms_per_request | with_entries(select(.key | startswith("annshard"))) | add;
			"| \($side | sub(":"; " | ")) | \(mid(.p50_ms) | r(2)) | \(mid(.p99_ms) | r(2)) | \(list(.p99_ms | r(2))) | \(list(.degraded_share * 100 | r(2)))% | \(mid(.cpu_ms_per_request.gateway) | r(2)) | \(mid(shards) | r(2)) | \(mid(.cpu_ms_per_request.valkey) | r(2)) | \(list(.noisy)) |"' \
			"$ALL/${side%:*}-${side#*:}/$RATE"-run[123].summary.json
	done
} | tee "$ALL/versions-$RATE.md"
