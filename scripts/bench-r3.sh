#!/usr/bin/env bash
# Freshness under load and Valkey recovery, docs/BENCHMARK_PROTOCOL.md (R3,
# D075): the runs in compose of Stream state at production cost (G14 B,
# D069), as amended on 2026-12-18, each also reading freshness; and F3 again.
#   scripts/bench-r3.sh STEP
# STEP is bundles, gate, grid or f3, in that order, run by make bench-r3,
# which builds the images and the binaries first. DATA holds the split
# files and the bundles. bundles takes OFF and ON, the versions of B1 and
# B1s8 built on this machine, checks them and records them in
# bench-results/g14b/serving/versions.txt, against which the later steps
# check their bundles. gate needs RECSERVE_ORT_LIB. grid runs the grid,
# the bisections and the profiles on one boot: unless all are complete,
# runs of another boot move to set-aside/<the boot ID's first 8
# characters>/ and they start again. f3 takes MAIN, the commit before R3's
# fix, and VERSION, the fault runs' bundle, and runs F3 through
# scripts/bench-fault.sh at MAIN and at this commit, interleaved, on one
# boot. A step that measures needs a tree without changes to the code;
# each boot takes its own noise reference, and grid its cloud record.
set -Eeuo pipefail
trap 'echo "$(date -u +%H:%M:%S) failed at line $LINENO: $BASH_COMMAND" >&2' ERR
cd "$(dirname "$0")/.."
STEP=${1:?STEP}
G=bench-results/g14b/serving
R=bench-results/r3/f3
BOOT=$(cat /proc/sys/kernel/random/boot_id)
B8=${BOOT:0:8}
case $STEP in
bundles | gate | grid) OUT=$G/$STEP ;;
f3) OUT=$R ;;
*) echo "unknown step $STEP" >&2; exit 2 ;;
esac
# The gateway's flags and the reference come from this script alone.
unset SHARD_ADDRS VALKEY_ADDR HEDGE_DELAY BUDGET_HISTORY STREAM_SCAN GOGC GODEBUG ANNSHARD1_IMAGE REF
COMMIT=$(git rev-parse HEAD)
if [[ -n $(git status --porcelain -- cmd internal deploy scripts Dockerfile go.mod go.sum) ]]; then
	[[ $STEP == bundles || $STEP == gate ]] || { echo "the code differs from $COMMIT: commit it first" >&2; exit 1; }
	COMMIT=$COMMIT-dirty
fi
mkdir -p "$G" "$R"

# manifest VERSION FILTER: jq's FILTER of bundle VERSION's manifest.
manifest() { jq -r "$2" "$DATA/bundle/$1/manifest.json"; }

# Items, vectors and encoder must be the same in both bundles.
SHARED=(items.ids items.npy user_encoder.onnx)

if [[ $STEP == bundles ]]; then
	: "${OFF:?OFF, B1's version}" "${ON:?ON, B1s8's version}"
	for v in "$OFF" "$ON"; do
		[[ $(manifest "$v" .model_version) == "$v" ]] || { echo "bundle $v is not in $DATA/bundle" >&2; exit 1; }
	done
	[[ $(manifest "$OFF" .stream) == null ]] || { echo "B1, $OFF, names a window" >&2; exit 1; }
	[[ $(manifest "$ON" .stream.popular_window_ms) == 1209600000 ]] || { echo "B1s8, $ON, does not name a window of 14 days" >&2; exit 1; }
	for f in "${SHARED[@]}"; do
		a=$(manifest "$OFF" ".sha256[\"$f\"]") b=$(manifest "$ON" ".sha256[\"$f\"]")
		[[ $a != null && $a == "$b" ]] || { echo "B1 and B1s8 differ in $f: $a, $b" >&2; exit 1; }
	done
	rec="off $OFF
scan $ON
live $ON"
	if [[ -s $G/versions.txt ]]; then
		[[ $(head -3 "$G/versions.txt") == "$rec" ]] || { echo "$G/versions.txt records other versions" >&2; exit 1; }
		exit 0
	fi
	{
		echo "$rec"
		for f in "${SHARED[@]}"; do echo "sha256 $f $(manifest "$OFF" ".sha256[\"$f\"]")"; done
		echo "M8's versions: off a8d9c526fb03, on 74ad6c83bf3c"
		echo "recorded: $(date -u +%FT%TZ), boot $BOOT, commit $COMMIT"
	} >"$G/versions.txt"
	cat "$G/versions.txt"
	exit 0
fi

# Each group's bundle, from the record.
[[ -s $G/versions.txt ]] || { echo "no $G/versions.txt: run STEP=bundles first" >&2; exit 1; }
version_of() { awk -v g="$1" '$1 == g {print $2}' "$G/versions.txt"; }
OFF=$(version_of off) ON=$(version_of live)
[[ $(version_of scan) == "$ON" ]] || { echo "$G/versions.txt: scan and live serve different bundles" >&2; exit 1; }
for v in "$OFF" "$ON"; do
	[[ $(manifest "$v" .model_version) == "$v" ]] || { echo "bundle $v is not in $DATA/bundle" >&2; exit 1; }
	for f in "${SHARED[@]}"; do
		grep -qxF "sha256 $f $(manifest "$v" ".sha256[\"$f\"]")" "$G/versions.txt" || { echo "bundle $v: $f differs from $G/versions.txt" >&2; exit 1; }
	done
done

# scan_of GROUP: the value of -stream-scan the group's gateway is given.
scan_of() { if [[ $1 == scan ]]; then echo true; else echo false; fi; }

# A reference and its baselines come from one build of noisebase (Noise
# baseline), taken once per boot on the idle machine.
REF_FILE=$G/noise-reference-$B8.json
if [[ $STEP == f3 ]]; then REF_FILE=$R/noise-reference-$B8.json; fi
if [[ -s $REF_FILE ]] && ! grep -q "\"executable_sha256\": \"$(sha256sum bin/noisebase | cut -d' ' -f1)\"" "$REF_FILE"; then
	echo "bin/noisebase is not the build that took $REF_FILE" >&2
	exit 1
fi
if [[ ! -s $REF_FILE ]]; then
	docker compose -f deploy/compose.yaml -f deploy/bench.compose.yaml --profile app --profile faults down -v >/dev/null 2>&1 || true
	taskset -c 1 bin/noisebase -n 10 -cpu 1 -out "$REF_FILE"
fi
export REF_FILE CACHE_SIZE=0

if [[ $STEP == f3 ]]; then
	# F3 again: M7's runs as written, at MAIN and at this commit.
	: "${MAIN:?MAIN, the commit before R3's fix}" "${VERSION:?VERSION, the fault runs' bundle}"
	main=$(git rev-parse --verify "$MAIN^{commit}")
	[[ $(manifest "$VERSION" .model_version) == "$VERSION" ]] || { echo "bundle $VERSION is not in $DATA/bundle" >&2; exit 1; }
	log() { echo "$(date -u +%H:%M:%S) $*" >&2; }
	# One boot: the runs of another move aside and F3 starts again.
	if [[ -s $R/boot && $(cat "$R/boot") != "$BOOT" ]]; then
		d=$R/set-aside/$(head -c 8 "$R/boot")
		log "runs of another boot set aside in $d; F3 starts again"
		mkdir -p "$d"
		for f in "$R/main" "$R/fix" "$R/images.txt" "$R/boot"; do [[ -e $f ]] && mv "$f" "$d/"; done
	fi
	echo "$BOOT" >"$R/boot"
	# image COMMIT TAG: the images of COMMIT as recserve/<name>:TAG, built
	# from a checkout of it and labelled with it, unless they are.
	image() {
		local c=$1 tag=$2 i w built=1
		for i in gateway annshard ingest; do
			[[ $(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' "recserve/$i:$tag" 2>/dev/null) == "$c" ]] || built=0
		done
		((built)) && return 0
		w=$(mktemp -d)
		git worktree add --detach "$w" "$c" >/dev/null
		make -C "$w" images TAG="$tag" DOCKER_BUILD_FLAGS="--label org.opencontainers.image.revision=$c"
		git worktree remove --force "$w"
	}
	image "$main" r3-main
	image "$COMMIT" r3-fix
	for side in main fix; do
		echo "r3-$side $(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' "recserve/gateway:r3-$side")$(for i in gateway annshard ingest; do echo -n " $i $(docker image inspect -f '{{.Id}}' "recserve/$i:r3-$side")"; done)"
	done >"$R/images.txt"
	for n in 1 2 3; do
		for side in main fix; do
			log "F3 run $n at $side"
			TAG=r3-$side OUT=$R/$side scripts/bench-fault.sh F3 275 "$n"
		done
	done
	# The raw files stay with the results.
	find "$R/main/raw" "$R/fix/raw" -type f \( -name '*.reads' -o -name '*.log' \) -exec gzip -9f {} +
	exit 0
fi

source scripts/bench-lib.sh

# boot_record adds this boot, commit and set of images to the environment
# record, once.
boot_record() {
	local images i
	images=$(for i in gateway annshard ingest; do docker image inspect -f '{{.Id}}' "recserve/$i:${TAG:-dev}" || echo none; done | xargs)
	local key="key: $BOOT $COMMIT $images"
	grep -qxF "$key" "$G/env.txt" 2>/dev/null && return
	{
		echo "$key"
		echo "boot: $BOOT"
		echo "date: $(date -u +%FT%TZ)"
		echo "commit: $COMMIT"
		echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs), $(nproc) vCPU"
		echo "memory: $(grep MemTotal /proc/meminfo | xargs)"
		echo "kernel: $(uname -r)"
		echo "go: $(go version | cut -d' ' -f3)"
		echo "docker: $(docker version -f '{{.Server.Version}}'), cgroup $(docker info -f '{{.CgroupVersion}}')"
		echo "bundles: off $OFF, scan and live $ON"
		echo "cpus: loadgen 0, noise baseline 1, containers 1-3"
		echo "noise reference ns: $REF"
		echo "noisebase sha256: $(sha256sum bin/noisebase | cut -d' ' -f1)"
		for i in gateway annshard ingest; do echo "image recserve/$i:${TAG:-dev}: $(docker image inspect -f '{{.Id}}' "recserve/$i:${TAG:-dev}")"; done
		echo
	} >>"$G/env.txt"
}
boot_record

# runs_of DIR GLOB: the run prefixes of DIR whose names match GLOB.
runs_of() {
	local f
	for f in "$1"/$2.boot; do [[ -e $f ]] && echo "${f%.boot}"; done
	return 0
}

# set_aside WHY P...: each run's files, samples and profile to
# <its directory>/set-aside/<its boot's first 8 characters>/<now>/, with
# WHY in its file why.
set_aside() {
	local why=$1 p b d f now
	shift
	now=$(date -u +%Y%m%dT%H%M%SZ)
	for p in "$@"; do
		b=$(cat "$p.boot" 2>/dev/null || echo "$B8")
		d=$(dirname "$p")/set-aside/${b:0:8}/$now
		mkdir -p "$d/raw"
		echo "$why" >"$d/why"
		for f in "$p".*; do [[ -e $f ]] && mv "$f" "$d/"; done
		for f in "$(dirname "$p")/raw/$(basename "$p")".*; do [[ -e $f ]] && mv "$f" "$d/raw/"; done
	done
	return 0
}

# other_boot PREFIX...: whether a run ran on another boot.
other_boot() {
	local p
	for p in "$@"; do [[ $(cat "$p.boot") != "$BOOT" ]] && return 0; done
	return 1
}

# one_commit PREFIX...: stops unless every run was built from this commit.
one_commit() {
	local p
	for p in "$@"; do
		[[ ! -e $p.commit || $(cat "$p.commit") == "$COMMIT" ]] || { echo "$p was built from $(cat "$p.commit"), not $COMMIT" >&2; exit 1; }
	done
}

# restarts: each container's restart count, -1 if it is not found.
restarts() {
	local c n
	for c in "${CONTAINERS[@]}"; do
		n=$(docker inspect -f '{{.RestartCount}}' "recserve-$c-1" 2>/dev/null) || n=-1
		echo "$c $n"
	done
}

hwm() {
	local pid
	pid=$(docker inspect -f '{{.State.Pid}}' recserve-gateway-1) && grep VmHWM "/proc/$pid/status"
}

# scrape FILE and ingest_scrape FILE: the gateway's and ingest's metrics;
# an empty file if it does not answer.
scrape() { curl -sf "http://$(ip_of gateway):8080/metrics" >"$1" || : >"$1"; }
ingest_scrape() { curl -sf "http://$(ip_of ingest):8082/metrics" >"$1" || : >"$1"; }

# take PREFIX TAG: the gateway's metrics and the containers' CPU time.
take() {
	scrape "$1.$2.metrics"
	cpu_times >"$1.$2.cpu"
}

# drain waits until ingest has applied every event the running gateway
# accepted (its 202 answers to /v1/events, one event each), so that the
# next run empties Valkey of them all.
drain() {
	local gw ing want got deadline=$((SECONDS + 120))
	gw=$(ip_of gateway 2>/dev/null) && ing=$(ip_of ingest 2>/dev/null) && [[ -n $gw && -n $ing ]] || return 0
	curl -sf "http://$gw:8080/metrics" >"$OUT/drain.gw.metrics" || { log "no gateway to drain"; return 0; }
	want=$(bin/benchsum value -after "$OUT/drain.gw.metrics" -name recserve_http_requests_total -label route=events,code=202 2>/dev/null) || want=0
	while :; do
		curl -sf "http://$ing:8082/metrics" >"$OUT/drain.ingest.metrics" || : >"$OUT/drain.ingest.metrics"
		got=$(bin/benchsum value -after "$OUT/drain.ingest.metrics" -name recserve_ingest_records_total 2>/dev/null) || got=-1
		awk -v g="$got" -v w="$want" 'BEGIN { exit !(g + 0 >= w + 0) }' && break
		((SECONDS < deadline)) || { log "ingest applied $got of $want events after 120 s"; return 1; }
		sleep 0.5
	done
	rm -f "$OUT"/drain.*.metrics
}

# caught_up PREFIX GROUP: once ingest, and in a group with the state the
# gateway too, has observed as many events as the gateway accepted, their
# metrics in PREFIX.fresh.metrics and .ingest-fresh.metrics; after 120 s,
# the scrapes as they are.
caught_up() {
	local p=$1 g=$2 want got s deadline=$((SECONDS + 120))
	while :; do
		scrape "$p.fresh.metrics"
		ingest_scrape "$p.ingest-fresh.metrics"
		want=$(bin/benchsum value -after "$p.fresh.metrics" -name recserve_http_requests_total -label route=events,code=202 2>/dev/null) || want=
		got=$(bin/benchsum value -after "$p.ingest-fresh.metrics" -name recserve_ingest_freshness_seconds 2>/dev/null) || got=
		if [[ $g != off ]]; then
			s=$(bin/benchsum value -after "$p.fresh.metrics" -name recserve_stream_freshness_seconds 2>/dev/null) || s=
			[[ -n $s ]] && got=$(awk -v a="${got:-0}" -v b="$s" 'BEGIN { print (a + 0 < b + 0 ? a : b) }') || got=
		fi
		[[ -n $want && -n $got ]] && awk -v g="$got" -v w="$want" 'BEGIN { exit !(g + 0 >= w + 0) }' && return 0
		((SECONDS < deadline)) || { log "$(basename "$p"): the paths observed $got of the $want events accepted after 120 s"; return 0; }
		sleep 0.5
	done
}

# The cloud record (Stream state at production cost, amendment of
# 2026-12-18; D074): cg_dir and cloud as in scripts/bench-scale.sh.
cg_dir() {
	local p2 p1 d
	p2=$(sed -n 's/^0::\(.*\)$/\1/p' /proc/self/cgroup)
	p1=$(awk -F: '$2 ~ /(^|,)cpu(,|$)/ {print $3}' /proc/self/cgroup)
	for d in "/sys/fs/cgroup$p2" /sys/fs/cgroup; do
		[[ -r $d/cpu.max ]] && { echo "v2 $d"; return; }
	done
	for d in "/sys/fs/cgroup/cpu$p1" /sys/fs/cgroup/cpu "/sys/fs/cgroup/cpu,cpuacct$p1" /sys/fs/cgroup/cpu,cpuacct; do
		[[ -r $d/cpu.cfs_quota_us ]] && { echo "v1 $d"; return; }
	done
	return 0
}

cloud() {
	local v d quota thr
	read -r v d < <(cg_dir) || true
	case ${v:-} in
	v2) quota=$(cat "$d/cpu.max") ;;
	v1) quota="$(cat "$d/cpu.cfs_quota_us") $(cat "$d/cpu.cfs_period_us" 2>/dev/null || echo missing)" ;;
	esac
	[[ -n ${d:-} && -r $d/cpu.stat ]] && thr=$(awk '$1 == "nr_throttled" {print $2}' "$d/cpu.stat")
	printf 'cpus: %s\nquota: %s\nnr_throttled: %s\n' "$(taskset -cp $$ | sed 's/.*: //')" "${quota:-missing}" "${thr:-missing}"
}

# cloud_ok FILE: whether FILE's CPUs and quota are the boot's record's.
cloud_ok() { cmp -s <(head -2 "$1") "$G/cloud-$B8.txt"; }

# throttled P: whether nr_throttled rose between run P's cloud records.
throttled() {
	local a b
	a=$(sed -n 's/^nr_throttled: \([0-9]*\)$/\1/p' "$1.cloud0")
	b=$(sed -n 's/^nr_throttled: \([0-9]*\)$/\1/p' "$1.cloud1")
	[[ -n $a && -n $b ]] && ((b > a))
}

# start PREFIX GROUP: a run's first files, fresh services with GROUP's
# gateway, the ready files; stops unless the gateway's arguments give
# -stream-scan as GROUP needs.
start() {
	local p=$1 want
	rm -f "$p".* "$OUT/raw/$(basename "$p")".*
	echo "$BOOT" >"$p.boot"
	echo "$COMMIT" >"$p.commit"
	drain
	STREAM_SCAN=$(scan_of "$2") VERSION=$(version_of "$2") fresh
	restarts >"$p.restarts0"
	docker inspect -f '{{.Image}}' recserve-gateway-1 >"$p.image"
	docker inspect -f '{{json .Args}}' recserve-gateway-1 >"$p.args"
	docker inspect -f '{{.State.StartedAt}}' recserve-gateway-1 >"$p.started"
	docker logs recserve-gateway-1 2>&1 | grep -m1 '"msg":"serving"' >"$p.serving" || true
	want=-stream-scan=$(scan_of "$2")
	grep -qF "\"$want\"" "$p.args" || { echo "$p: the gateway's arguments $(cat "$p.args") lack $want" >&2; exit 1; }
}

# run PREFIX GROUP RATE: a run of the stream scenario at RATE on fresh
# services serving GROUP, 10 s warmup and 60 s measured, bracketed by
# noise baselines and cloud records. Freshness is read from the window's
# start to the catch-up, with the clock at both ends. A run whose CPUs or
# quota differ from the boot's record is set aside and stops the step; one
# during which nr_throttled rose is set aside and runs again, at most three
# times, and is no attempt; a flagged run runs again, at most three
# attempts. With PROFILE set, a CPU profile of the gateway is taken from
# 20 s, into OUT/raw. Then its summary.
run() {
	local p=$1 g=$2 rate=$3 attempt=1 again=0 t0 prof
	while :; do
		log "$(basename "$p") attempt $attempt, run again for throttling $again times"
		start "$p" "$g"
		cloud >"$p.cloud0"
		noise "$p" before
		scrape "$p.ready.metrics"
		loadgen "$p" "$rate" 10s 60s -stream
		t0=$(($(started "$p") + 10000))
		prof=
		if [[ -n ${PROFILE:-} ]]; then
			(at $((t0 + 20000)) && curl -sf "http://$(ip_of gateway):8081/debug/pprof/profile?seconds=30" -o "$OUT/raw/$(basename "$p").pprof") &
			prof=$!
		fi
		at "$t0"
		bin/benchsum clock >"$p.clock0"
		take "$p" at0
		ingest_scrape "$p.ingest-at0.metrics"
		at $((t0 + 60000))
		scrape "$p.end.metrics"
		wait "$LOADGEN" || true
		take "$p" at1
		hwm >"$p.hwm" || true
		caught_up "$p" "$g"
		bin/benchsum clock >"$p.clock1"
		restarts >"$p.restarts1"
		[[ -z $prof ]] || wait "$prof" || log "no profile"
		noise "$p" after
		cloud >"$p.cloud1"
		echo "$attempt" >"$p.attempt"
		echo "$again" >"$p.throttled_reruns"
		if ! cloud_ok "$p.cloud0" || ! cloud_ok "$p.cloud1"; then
			set_aside "the CPUs or the quota differ from the boot's record" "$p"
			log "$(basename "$p"): the CPUs or the quota differ from the boot's record, $G/cloud-$B8.txt"
			exit 1
		fi
		if throttled "$p" && ((again < 3)); then
			again=$((again + 1))
			set_aside "nr_throttled rose during the run" "$p"
			sleep 1 # a set-aside directory is named by the second
			continue
		fi
		noisy "$p" && ((attempt < 3)) || break
		attempt=$((attempt + 1))
	done
	bin/benchsum stream -prefix "$p" -samples "$(samples "$p")" -group "$g" -version "$(version_of "$g")"
}

# set_aside_tables DIR: the tables of DIR's runs set aside, each apart.
set_aside_tables() {
	local d
	for d in "$1"/set-aside/*/*/; do
		[[ -e $d ]] || continue
		compgen -G "${d}*.summary.json" >/dev/null && bin/benchsum streamtable -readings=false -dir "${d%/}" >"${d}table.md"
	done
	return 0
}

case $STEP in
gate)
	# Both gates, each on a new topic: the gateway as in the live group,
	# then as in the scan group, with every stage budget off, as the
	# pipeline in process it is compared with (Correctness gate, amendment
	# of 2026-12-18). A passed gate stands across boots.
	status=0
	base=("${COMPOSE[@]}")
	ov=$(mktemp --suffix .json)
	off=(-budget-history=0 -budget-encoder=0 -budget-retrieval=0 -budget-shard=0 -budget-ranker=0)
	for g in live scan; do
		f=$OUT/gate-$g-$B8.txt
		mkdir -p "$OUT"
		COMPOSE=("${base[@]}")
		down
		# The group's gateway command with its budget flags replaced by off's.
		STREAM_SCAN=$(scan_of "$g") VERSION=$ON "${COMPOSE[@]}" --profile app config --format json |
			jq --argjson off "$(printf '%s\n' "${off[@]}" | jq -R . | jq -s .)" \
				'{services: {gateway: {command: ([.services.gateway.command[] | select(startswith("-budget-") | not)] + $off)}}}' >"$ov"
		COMPOSE=("${base[@]}" -f "$ov")
		STREAM_SCAN=$(scan_of "$g") VERSION=$ON fresh
		args=$(docker inspect -f '{{json .Args}}' recserve-gateway-1)
		[[ $args == *"\"-stream-scan=$(scan_of "$g")\""* ]] || { echo "the gateway's arguments $args lack -stream-scan=$(scan_of "$g")" >&2; exit 1; }
		[[ $(jq -c '[.[] | select(startswith("-budget-"))]' <<<"$args") == "$(printf '%s\n' "${off[@]}" | jq -R . | jq -sc .)" ]] ||
			{ echo "the gateway's arguments $args do not turn every stage budget off" >&2; exit 1; }
		RECSERVE_DATA=$DATA RECSERVE_BUNDLE=$DATA/bundle/$ON RECSERVE_REQUIRE_ORT=1 \
			RECSERVE_GATEWAY=$(ip_of gateway):8080 RECSERVE_GATEWAY_ADMIN=$(ip_of gateway):8081 RECSERVE_INGEST=$(ip_of ingest):8082 \
			RECSERVE_VIA=/data/bundle/$OFF go test -count=1 -timeout 30m -run '^TestRealDataStreamGateway$' -v ./internal/recommend/ | tee "$f" || status=1
		{ echo "group: $g"; echo "gateway arguments: $args"; echo "commit: $COMMIT"; echo "boot: $BOOT"; } >>"$f"
	done
	down
	rm -f "$ov"
	exit "$status"
	;;
grid)
	# The grid and the bisections in steps, then the profiles, on one boot.
	GRID=$G/grid PROF=$G/profile
	mkdir -p "$GRID/raw" "$PROF/raw"
	if [[ ! -s $G/cloud-$B8.txt ]]; then
		cloud | head -2 >"$G/cloud-$B8.txt"
		read -r q per < <(sed -n 's/^quota: //p' "$G/cloud-$B8.txt") || true
		if [[ ${q:-} =~ ^[0-9]+$ && ${per:-} =~ ^[0-9]+$ ]] && ((q < 4 * per)); then
			echo "the cgroup's CPU quota is $q of $per, fewer than 4 CPUs" >&2
			exit 1
		fi
	fi
	mapfile -t runs < <(runs_of "$GRID" "*"; runs_of "$PROF" "*")
	if ! [[ -s $GRID/done && -s $PROF/400-scan-1.summary.json && -s $PROF/400-live-1.summary.json ]] && ((${#runs[@]} > 0)) && other_boot "${runs[@]}"; then
		log "runs of another boot set aside; the grid, the bisections and the profiles start again"
		set_aside "a restart within the grid, the bisections or the profiles" "${runs[@]}"
		rm -f "$GRID/done"
	fi
	mapfile -t runs < <(runs_of "$GRID" "*"; runs_of "$PROF" "*")
	one_commit "${runs[@]}"
	OUT=$GRID
	if [[ ! -s $GRID/done ]]; then
		down
		declare -A next
		while :; do
			left=0
			for g in off scan live; do
				next[$g]=$(bin/benchsum streamnext -dir "$GRID" -group "$g" -boot "$BOOT")
				[[ ${next[$g]} == done* ]] || left=1
			done
			log "next: off ${next[off]}, scan ${next[scan]}, live ${next[live]}"
			((left)) || break
			b=0
			for order in "off scan live" "scan live off" "live off scan"; do
				b=$((b + 1))
				for g in $order; do
					[[ ${next[$g]} == done* ]] && continue
					p=$GRID/${next[$g]}-$g-$b
					[[ -s $p.summary.json ]] || run "$p" "$g" "${next[$g]}"
				done
			done
		done
		{ for g in off scan live; do echo "$g: ${next[$g]}"; done; echo "boot: $BOOT"; } >"$GRID/done"
	fi
	OUT=$PROF
	for g in scan live; do
		p=$PROF/400-$g-1
		[[ -s $p.summary.json ]] || PROFILE=1 run "$p" "$g" 400
		go tool pprof -top -nodecount 30 "$PROF/raw/400-$g-1.pprof" >"$p.top.txt"
		go tool pprof -top -cum -nodecount 30 "$PROF/raw/400-$g-1.pprof" >"$p.cum.txt"
	done
	down
	set_aside_tables "$GRID"
	set_aside_tables "$PROF"
	bin/benchsum streamtable -readings=false -dir "$PROF" >"$PROF/table.md"
	bin/benchsum g14b -dir "$GRID" | tee "$GRID/table.md"
	;;
esac
