#!/usr/bin/env bash
# The scale stage, docs/BENCHMARK_PROTOCOL.md, Scale (G19 R1, D073): the gateway
# and 2 shards x 2 annshard replicas as processes on this machine.
#   scripts/bench-scale.sh STEP
# STEP is fit, ref, gate, gatebreak, recall, grid, bol or swap, in that
# order after fit; dry runs one short run of s26k at 100 requests/s into
# DRY_OUT, on two CPUs at nice 19, and is not a result. make bench-scale
# builds the binaries and the test binary first.
#
# DATA holds synth/s26k and synth/s1m (make synth) and Video_Games' splits
# and its bundle (make data, make bundle RANKER=1 BASELINE=1); the versions
# of s26k, s1m, s1m-v2 and vg are read from bench-results/r1/versions.txt,
# lines "<name> <version>", written before the first timed step. Every
# bundle has a ranker: RECSERVE_ORT_LIB names libonnxruntime.so.1.31.1.
#
# A boot is /proc/sys/kernel/random/boot_id. Each boot takes its noise
# reference, power record and environment record (ref); runs of an earlier
# boot that a step cannot keep move to OUT/set-aside/<boot>/. A step that
# measures needs a tree without changes to the code. Results in
# bench-results/r1.
set -Eeuo pipefail
trap 'echo "$(date -u +%H:%M:%S) failed at line $LINENO: $BASH_COMMAND" >&2' ERR
cd "$(dirname "$0")/.."
STEP=${1:?STEP}
R1=bench-results/r1
BOOT=$(cat /proc/sys/kernel/random/boot_id)
B8=${BOOT:0:8}
LOADGEN_CPU=0 NOISE_CPU=1 SERVICE_CPUS=1-7 NICE=() WARMUP=10 DURATION=60
case $STEP in
fit | ref | gate | recall | grid | bol | swap) OUT=$R1/$STEP ;;
gatebreak) OUT=$R1/gate ;;
dry)
	OUT=${DRY_OUT:?DRY_OUT, a directory outside the repository}
	SERVICE_CPUS=1 NICE=(nice -n 19) DURATION=50
	export GOMAXPROCS=2
	;;
*) echo "unknown step $STEP" >&2; exit 2 ;;
esac
: "${RECSERVE_ORT_LIB:?RECSERVE_ORT_LIB}"
[[ $DATA == /* ]] || { echo "DATA must be an absolute path" >&2; exit 2; }
unset STREAM_SCAN GOGC GODEBUG RECSERVE_GATE_WORKERS
# Outside a clone, as in a `git archive` copy, COMMIT names the archive's
# commit (git get-tar-commit-id reads it from the archive).
if ! git rev-parse --git-dir >/dev/null 2>&1; then
	: "${COMMIT:?outside a git clone, COMMIT must name the commit this copy was archived from}"
elif COMMIT=$(git rev-parse HEAD) && [[ -n $(git status --porcelain -- cmd internal scripts go.mod go.sum tools/bundle) ]]; then
	[[ $STEP == dry || $STEP == fit ]] || { echo "the code differs from $COMMIT: commit it first" >&2; exit 1; }
	COMMIT=$COMMIT-dirty
fi
mkdir -p "$OUT/raw"
log() { echo "$(date -u +%H:%M:%S) $*" >&2; }
now_ms() { date +%s%3N; }
at() {
	local d=$(($1 - $(now_ms)))
	((d > 0)) && sleep "$((d / 1000)).$(printf %03d $((d % 1000)))"
	return 0
}

# The bundles, recorded before the first timed step; dry reads s26k's from
# its directory if the record does not exist yet.
declare -A V
if [[ -s $R1/versions.txt ]]; then
	while read -r name v; do V[$name]=$v; done <"$R1/versions.txt"
elif [[ $STEP == dry ]]; then
	# Before the record exists, the bundle of s26k.
	V[s26k]=$(ls "$DATA/synth/s26k/bundle" 2>/dev/null | head -1 || true)
else
	echo "$R1/versions.txt is missing" >&2
	exit 1
fi

# group_dir G: the directory of group G's splits; group_bundles G: the
# directory of its bundles; group_split G: the splits' name; group_version
# G; group_mode G.
group_dir() { case $1 in s1m | s1m-exact) echo "$DATA/synth/s1m" ;; s26k) echo "$DATA/synth/s26k" ;; vg) echo "$DATA" ;; esac; }
group_bundles() { echo "$(group_dir "$1")/bundle"; }
group_split() { case $1 in vg) echo Video_Games ;; *) echo Synth ;; esac; }
group_version() { case $1 in s1m | s1m-exact) echo "${V[s1m]}" ;; *) echo "${V[$1]}" ;; esac; }
group_mode() { case $1 in s1m-exact) echo exact ;; *) echo hnsw ;; esac; }
group_port() { case $1 in s1m) echo 19100 ;; s26k) echo 19110 ;; vg) echo 19120 ;; s1m-exact) echo 19130 ;; esac; }

for g in s26k s1m s1m-v2 vg; do
	[[ $STEP == dry && $g != s26k ]] && continue
	[[ $STEP == fit && $g != s1m ]] && continue
	v=${V[$g]:-}
	b=$(group_bundles "${g%-v2}")
	[[ -n $v ]] && grep -q "\"model_version\": \"$v\"" "$b/$v/manifest.json" ||
		{ echo "bundle $g ($v) is not in $b" >&2; exit 1; }
done

# PROCS: "name pid" of the processes read; REPLICAS[G]: group G's replicas.
declare -A REPLICAS
PROCS=()
GW_PID=

# replicas G: starts group G's four replicas once per invocation, shard i's
# on ports base + 2i and base + 2i + 1, each logging to OUT/raw; stops if
# one started earlier has exited.
replicas() {
	local g=$1 base k pid e
	if [[ -n ${REPLICAS[$g]:-} ]]; then
		IFS=';' read -ra e <<<"${REPLICAS[$g]}"
		for e in "${e[@]}"; do
			kill -0 "${e#* }" 2>/dev/null || { log "replica ${e% *} of $g has exited; see $OUT/raw/$g-${e% *}.$B8.log"; exit 1; }
		done
		return
	fi
	base=$(group_port "$g")
	REPLICAS[$g]=
	for k in 0 1 2 3; do
		"${NICE[@]}" taskset -c "$SERVICE_CPUS" bin/annshard -addr "127.0.0.1:$((base + k))" -bundles "$(group_bundles "$g")" \
			>>"$OUT/raw/$g-annshard-$k.$B8.log" 2>&1 &
		pid=$!
		REPLICAS[$g]+="annshard-$k $pid;"
	done
	log "replicas of $g started"
}

# shard_addrs G: -shard-addrs of group G.
shard_addrs() {
	local b
	b=$(group_port "$1")
	echo "127.0.0.1:$b,127.0.0.1:$((b + 1));127.0.0.1:$((b + 2)),127.0.0.1:$((b + 3))"
}

# gateway G [FLAGS...]: a new gateway of group G, ready; its time to ready
# in GW_READY_S, its pid in GW_PID, its log in GW_LOG; PROCS lists it and
# the group's replicas.
gateway() {
	local g=$1 d t0
	shift
	d=$(group_dir "$g")
	replicas "$g"
	GW_LOG=$OUT/raw/gateway.log
	GW_STARTED=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)
	t0=$(now_ms)
	"${NICE[@]}" taskset -c "$SERVICE_CPUS" bin/gateway -addr 127.0.0.1:18080 -admin-addr 127.0.0.1:18081 \
		-bundle "$(group_bundles "$g")/$(group_version "$g")" -test-split "$d/$(group_split "$g").test.csv.gz" \
		-preload "$d/$(group_split "$g").train.csv.gz,$d/$(group_split "$g").valid.csv.gz" \
		-shard-addrs "$(shard_addrs "$g")" -shard-mode "$(group_mode "$g")" -cache-size 0 -prepare-timeout 15m \
		-ort-lib "$RECSERVE_ORT_LIB" "$@" >"$GW_LOG" 2>&1 &
	GW_PID=$!
	until curl -sf http://127.0.0.1:18080/readyz >/dev/null; do
		kill -0 "$GW_PID" 2>/dev/null || { log "the gateway of $g exited"; tail -5 "$GW_LOG" >&2; return 1; }
		sleep 0.2
	done
	GW_READY_S=$(echo "scale=3; ($(now_ms) - $t0) / 1000" | bc)
	PROCS=("gateway $GW_PID")
	local e
	IFS=';' read -ra e <<<"${REPLICAS[$g]}"
	PROCS+=("${e[@]}")
}

stop_gateway() {
	[[ -n $GW_PID ]] || return 0
	kill "$GW_PID" 2>/dev/null || true
	wait "$GW_PID" 2>/dev/null || true
	GW_PID=
}

stop_all() {
	[[ -n ${LOADGEN:-} ]] && { kill "$LOADGEN" 2>/dev/null || true; }
	stop_gateway
	local g e
	for g in "${!REPLICAS[@]}"; do
		IFS=';' read -ra e <<<"${REPLICAS[$g]}"
		for e in "${e[@]}"; do kill "${e#* }" 2>/dev/null || true; done
	done
	wait 2>/dev/null || true
}
trap stop_all EXIT

# snapshot FILE: the /proc readings of PROCS (benchsum's parseProc).
snapshot() {
	local e name pid
	{
		echo "clk_tck $(getconf CLK_TCK)"
		for e in "${PROCS[@]}"; do
			name=${e%% *} pid=${e#* }
			[[ -r /proc/$pid/stat ]] || continue
			echo "$name $pid stat $(cat "/proc/$pid/stat")"
			grep -E '^Vm(RSS|HWM):' "/proc/$pid/status" | sed "s/^/$name $pid /"
		done
	} >"$1"
}

# power: the power plan, the power mode on mains power and mains power,
# through WSL's interop (G14 B's power record); stops if one cannot be read.
power() {
	local plan mode mains
	plan=$(powercfg.exe /getactivescheme | tr -d '\r' | grep -o '[0-9a-f-]\{36\}') || { echo "no power plan" >&2; return 1; }
	mode=$(reg.exe query 'HKLM\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes' /v ActiveOverlayAcPowerScheme 2>/dev/null |
		tr -d '\r' | awk '/ActiveOverlayAcPowerScheme/ {print $3}') || true
	mains=$(powershell.exe -NoProfile -Command '(Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus).PowerOnline -join ","' | tr -d '\r') ||
		{ echo "no mains power reading" >&2; return 1; }
	[[ -n $mains ]] || { echo "no mains power reading" >&2; return 1; }
	printf 'plan: %s\nmode: %s\nmains: %s\n' "$plan" "${mode:-absent}" "$mains"
}

# power_ok FILE: whether FILE equals the boot's record and mains power is on.
power_ok() { cmp -s "$1" "$R1/power-$B8.txt" && ! grep -q False "$1"; }

REF_FILE=$R1/noise-reference-$B8.json
[[ $STEP == dry ]] && REF_FILE=$OUT/noise-reference.json
ref() {
	[[ -s $REF_FILE ]] && return
	stop_all
	taskset -c "$NOISE_CPU" bin/noisebase -n 10 -cpu "$NOISE_CPU" -out "$REF_FILE"
}
noise() { taskset -c "$NOISE_CPU" bin/noisebase -n 1 -cpu "$NOISE_CPU" -ref "$REF" -out "$1.noise-$2.json" -q >/dev/null; }
noisy() { grep -q '"noisy": true' "$1.noise-before.json" "$1.noise-after.json"; }

# boot_record: this boot's power record and its environment, once.
boot_record() {
	[[ -s $R1/power-$B8.txt ]] || power >"$R1/power-$B8.txt"
	grep -q "boot: $BOOT" "$R1/env.txt" 2>/dev/null && return
	{
		echo "boot: $BOOT"
		echo "date: $(date -u +%FT%TZ)"
		echo "commit: $COMMIT"
		echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs), $(nproc) CPUs"
		echo "memory: $(grep MemTotal /proc/meminfo | xargs), $(grep SwapTotal /proc/meminfo | xargs)"
		echo "kernel: $(uname -r)"
		echo "go: $(go version | cut -d' ' -f3)"
		echo "onnxruntime: $(basename "$RECSERVE_ORT_LIB") sha256 $(sha256sum "$RECSERVE_ORT_LIB" | cut -d' ' -f1)"
		echo "bundles: $(for k in s26k s1m s1m-v2 vg; do printf '%s %s, ' "$k" "${V[$k]:-}"; done)"
		echo "cpus: loadgen $LOADGEN_CPU, noise baseline $NOISE_CPU, gateway and replicas $SERVICE_CPUS"
		echo "noise reference ns: $(sed -n 's/^ *"median_ns": \([0-9.]*\),*$/\1/p' "$REF_FILE")"
		echo "noisebase sha256: $(sha256sum bin/noisebase | cut -d' ' -f1)"
		echo "power: $(tr '\n' ' ' <"$R1/power-$B8.txt")"
		echo
	} >>"$R1/env.txt"
}

# loadgen_run P RATE G DURATION: loadgen on its CPU against the gateway, in
# the background, replaying group G's test split; pid in LOADGEN.
loadgen_run() {
	local p=$1 rate=$2 g=$3 duration=$4
	taskset -c "$LOADGEN_CPU" bin/loadgen -addr 127.0.0.1:18080 -split "$(group_dir "$g")/$(group_split "$g").test.csv.gz" \
		-rate "$rate" -warmup "${WARMUP}s" -duration "${duration}s" -samples "$OUT/raw/$(basename "$p").csv.gz" \
		-out "$p.json" >"$p.loadgen.txt" 2>&1 &
	LOADGEN=$!
}

started() {
	local t0
	until t0=$(sed -n 's/^start \([0-9]*\)$/\1/p' "$1.loadgen.txt" 2>/dev/null) && [[ -n $t0 ]]; do
		kill -0 "$LOADGEN" 2>/dev/null || { log "loadgen exited"; cat "$1.loadgen.txt" >&2; return 1; }
		sleep 0.1
	done
	echo "$t0"
}

# set_aside WHY P...: the runs' files to OUT/set-aside/<their boot>/<now>/,
# with WHY in its file why.
set_aside() {
	local why=$1 p b d f now
	shift
	now=$(date -u +%Y%m%dT%H%M%SZ)
	for p in "$@"; do
		b=$(cat "$p.boot" 2>/dev/null || echo "$B8")
		d=$OUT/set-aside/${b:0:8}/$now
		mkdir -p "$d/raw"
		echo "$why" >"$d/why"
		for f in "$p".*; do [[ -e $f ]] && mv "$f" "$d/"; done
		for f in "$OUT/raw/$(basename "$p")".*; do [[ -e $f ]] && mv "$f" "$d/raw/"; done
	done
	return 0
}

# one_run P RATE G: a run of group G at RATE on a new gateway, bracketed by
# noise baselines and power readings, run again at once while flagged, at
# most three attempts; a run whose power readings differ from the boot's
# is set aside, is no attempt, and stops the step. Then its summary.
one_run() {
	local p=$1 rate=$2 g=$3 attempt t0
	for attempt in 1 2 3; do
		log "$(basename "$p") attempt $attempt"
		rm -f "$p".* "$OUT/raw/$(basename "$p")".*
		echo "$BOOT" >"$p.boot"
		echo "$COMMIT" >"$p.commit"
		power >"$p.power0"
		gateway "$g"
		echo "$GW_READY_S" >"$p.ready_s"
		noise "$p" before
		snapshot "$p.ready.proc"
		loadgen_run "$p" "$rate" "$g" "$DURATION"
		t0=$(started "$p")
		at $((t0 + WARMUP * 1000))
		snapshot "$p.at0.proc"
		wait "$LOADGEN" || true
		snapshot "$p.at1.proc"
		noise "$p" after
		power >"$p.power1"
		stop_gateway
		echo "$attempt" >"$p.attempt"
		if ! power_ok "$p.power0" || ! power_ok "$p.power1"; then
			set_aside "power readings differ from the boot's" "$p"
			log "$(basename "$p"): the power readings differ from the boot's; restore them and run the step again"
			exit 1
		fi
		noisy "$p" || break
	done
	bin/benchsum scale -prefix "$p" -samples "$OUT/raw/$(basename "$p").csv.gz" -group "$g" -version "$(group_version "$g")"
}

# boot_runs: if any of the step's runs is of another boot or commit, every
# run of the step moves aside: a restart within the grid or the bol.com
# check, or a new commit, starts it again in full.
boot_runs() {
	local f p old=()
	for f in "$OUT"/*.boot; do
		[[ -e $f ]] || continue
		p=${f%.boot}
		[[ $(cat "$f") == "$BOOT" && $(cat "$p.commit" 2>/dev/null) == "$COMMIT" ]] || old+=("$p")
	done
	((${#old[@]} == 0)) && return
	log "runs of another boot or commit: ${#old[@]}, set aside; the step starts again"
	local all=()
	for f in "$OUT"/*.boot; do all+=("${f%.boot}"); done
	set_aside "runs of another boot or commit; the step started again" "${all[@]}"
}

done_run() { [[ -s $1.summary.json ]]; }

# gate_passed FILE: whether FILE holds a pass of the gate or the recall
# test on this commit.
gate_passed() { grep -q '^--- PASS: TestScale' "$1" 2>/dev/null && grep -qxF "commit: $COMMIT" "$1"; }

# timed: stops unless this boot has its reference and power record and
# the gate passed on this commit for s1m and s26k.
timed() {
	REF=$(sed -n 's/^ *"median_ns": \([0-9.]*\),*$/\1/p' "$REF_FILE" 2>/dev/null)
	[[ -n $REF && -s $R1/power-$B8.txt ]] || { echo "run the step ref on this boot first" >&2; exit 1; }
	gate_passed "$R1/gate/s1m.txt" && gate_passed "$R1/gate/s26k.txt" || { echo "the gate has not passed on $COMMIT" >&2; exit 1; }
}

case $STEP in
dry)
	ref
	REF=$(sed -n 's/^ *"median_ns": \([0-9.]*\),*$/\1/p' "$REF_FILE")
	power() { printf 'plan: dry\nmode: dry\nmains: True\n'; }
	R1=$OUT
	power >"$R1/power-$B8.txt"
	one_run "$OUT/s26k-100-1" 100 s26k
	;;
fit)
	# Untimed: the s1m gateway and replicas from start to ready, their
	# memory and the replicas' builds.
	# Then the s1m-exact gateway beside the s1m replicas, as the bol.com
	# check holds both sets.
	gateway s1m
	snapshot "$OUT/ready.proc"
	echo "$GW_READY_S" >"$OUT/ready_s"
	hnsw=("${PROCS[@]:1}")
	stop_gateway
	gateway s1m-exact
	PROCS+=("${hnsw[@]/annshard/hnsw-annshard}")
	snapshot "$OUT/exact.proc"
	grep -h '"index prepared"' "$OUT"/raw/s1m*-annshard-*."$B8".log >"$OUT/builds.txt" || true
	{
		echo "s1m gateway ready after $(cat "$OUT/ready_s") s, s1m-exact gateway after $GW_READY_S s"
		for f in ready exact; do
			echo "$f:"
			awk '$3 ~ /^Vm/ {printf "%s %s %.0f MB\n", $1, $3, $4 / 1024}' "$OUT/$f.proc"
			awk '$3 == "VmHWM:" {s += $4} END {printf "sum of VmHWM %.0f MB\n", s / 1024}' "$OUT/$f.proc"
		done
		cat "$OUT/builds.txt"
	} | tee "$OUT/fit.txt"
	;;
ref)
	ref
	boot_record
	cat "$R1/power-$B8.txt"
	;;
gate | recall)
	[[ -x bin/recommend.test ]] || { echo "bin/recommend.test is missing: make bench-scale builds it" >&2; exit 1; }
	for g in s1m s26k; do
		gate_passed "$OUT/$g.txt" && continue
		d=$(group_dir $g)
		env=(RECSERVE_DATA="$d" RECSERVE_CATEGORY=Synth RECSERVE_BUNDLE="$(group_bundles $g)/$(group_version $g)" RECSERVE_ORT_LIB="$RECSERVE_ORT_LIB")
		if [[ $STEP == gate ]]; then
			gateway "$g" -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0
			env -u RECSERVE_GATE_WORKERS RECSERVE_GATEWAY=127.0.0.1:18080 "${env[@]}" bin/recommend.test -test.run '^TestScaleGate$' -test.v -test.timeout 2h >"$OUT/$g.txt.new" 2>&1
			stop_gateway
		else
			[[ $g == s1m ]] || continue
			env RECSERVE_RECALL_OUT="$OUT/$g.json" "${env[@]}" bin/recommend.test -test.run '^TestScaleRecall$' -test.v -test.timeout 3h >"$OUT/$g.txt.new" 2>&1
		fi
		echo "commit: $COMMIT" >>"$OUT/$g.txt.new"
		mv "$OUT/$g.txt.new" "$OUT/$g.txt"
		tail -3 "$OUT/$g.txt"
	done
	;;
gatebreak)
	# The gate's broken variant: the shards in process built with 4
	# workers must fail it on each group.
	for g in s1m s26k; do
		grep -qxF "commit: $COMMIT" "$OUT/$g-break.txt" 2>/dev/null && continue
		d=$(group_dir $g)
		gateway "$g" -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0
		if env RECSERVE_GATE_WORKERS=4 RECSERVE_GATEWAY=127.0.0.1:18080 RECSERVE_DATA="$d" RECSERVE_CATEGORY=Synth \
			RECSERVE_BUNDLE="$(group_bundles $g)/$(group_version $g)" RECSERVE_ORT_LIB="$RECSERVE_ORT_LIB" \
			bin/recommend.test -test.run '^TestScaleGate$' -test.v -test.timeout 2h >"$OUT/$g-break.txt.new" 2>&1; then
			log "the gate's broken variant passed on $g: the gate does not tell the graphs apart"
			exit 1
		fi
		stop_gateway
		grep -q '^--- FAIL: TestScaleGate' "$OUT/$g-break.txt.new" || { log "the broken variant did not fail the comparison on $g"; exit 1; }
		echo "commit: $COMMIT" >>"$OUT/$g-break.txt.new"
		mv "$OUT/$g-break.txt.new" "$OUT/$g-break.txt"
		grep -m1 -A2 'request [0-9]*' "$OUT/$g-break.txt" || true
	done
	;;
grid)
	timed
	boot_runs
	# Steps: each group not done takes its next rate; vg takes the grid's
	# first four rates only. Three blocks, each group once a block, in a
	# rotating order.
	while :; do
		declare -A rate=()
		for g in s1m s26k; do
			n=$(bin/benchsum scalenext -dir "$OUT" -group $g -boot "$BOOT")
			[[ $n == done* ]] || rate[$g]=$n
		done
		for r in 100 200 400 800; do
			k=0
			for f in "$OUT"/vg-$r-*.summary.json; do [[ -e $f ]] && k=$((k + 1)); done
			((k < 3)) && { rate[vg]=$r; break; }
		done
		((${#rate[@]} == 0)) && break
		for block in 1 2 3; do
			case $block in 1) order=(s1m s26k vg) ;; 2) order=(s26k vg s1m) ;; 3) order=(vg s1m s26k) ;; esac
			for g in "${order[@]}"; do
				[[ -n ${rate[$g]:-} ]] || continue
				p=$OUT/$g-${rate[$g]}-$block
				done_run "$p" || one_run "$p" "${rate[$g]}" "$g"
			done
		done
		unset rate
	done
	bin/benchsum scaletable -dir "$OUT,$R1/bol" | tee "$R1/tables.md"
	;;
bol)
	timed
	boot_runs
	# Readings 1 to 4 take the grid's runs and these from one boot.
	for f in "$R1"/grid/*.boot; do
		[[ ! -e $f || $(cat "$f") == "$BOOT" ]] || { echo "the grid ran on another boot: run it again first" >&2; exit 1; }
	done
	groups=(s1m s26k vg s1m-exact)
	for block in 1 2 3; do
		order=("${groups[@]:block-1}" "${groups[@]:0:block-1}")
		for g in "${order[@]}"; do
			p=$OUT/$g-1000-$block
			done_run "$p" || one_run "$p" 1000 "$g"
		done
	done
	bin/benchsum scaletable -dir "$R1/grid,$OUT" | tee "$R1/tables.md"
	;;
swap)
	# One s1m run at 200/s: at 15 s after the first measured request the
	# admin API swaps to s1m-v2, and 15 s after its answer back to s1m.
	timed
	p=$OUT/s1m-200-swap
	if [[ ! -s $p.swap.json ]]; then
		rm -f "$p".*
		echo "$BOOT" >"$p.boot"
		echo "$COMMIT" >"$p.commit"
		power >"$p.power0"
		replicas s1m # before GODEBUG: only the gateway traces its GC
		export GODEBUG=gctrace=1
		gateway s1m
		unset GODEBUG
		echo "$GW_STARTED" >"$p.started"
		noise "$p" before
		loadgen_run "$p" 200 s1m 420
		t0=$(started "$p")
		next=$((t0 + (WARMUP + 15) * 1000))
		k=0
		for v in "${V[s1m-v2]}" "${V[s1m]}"; do
			k=$((k + 1))
			at "$next"
			snapshot "$p.swap$k.proc0"
			s=$(now_ms)
			a=$(curl -sf -X POST http://127.0.0.1:18081/v1/admin/swap -H 'Content-Type: application/json' -d "{\"bundle\":\"$(group_bundles s1m)/$v\"}")
			e=$(now_ms)
			snapshot "$p.swap$k.proc1"
			echo "$s $e $a" >>"$p.swaps"
			bin/benchsum cpu -file "$p.swap$k.proc0" >"$p.swap$k.cpu0"
			bin/benchsum cpu -file "$p.swap$k.proc1" >"$p.swap$k.cpu1"
			next=$((e + 15000))
		done
		wait "$LOADGEN" || true
		snapshot "$p.end.proc"
		noise "$p" after
		power >"$p.power1"
		stop_gateway
		grep '^gc ' "$GW_LOG" >"$p.gctrace" || true
		power_ok "$p.power0" && power_ok "$p.power1" || { set_aside "power readings differ from the boot's" "$p"; log "the power readings differ from the boot's"; exit 1; }
		((e <= t0 + (WARMUP + 420) * 1000)) || { set_aside "the swap back ended after the window" "$p"; log "the swap back ended after the measured window"; exit 1; }
		bin/benchsum swap -prefix "$p" -samples "$OUT/raw/$(basename "$p").csv.gz" >/dev/null
	fi
	{
		bin/benchsum swaps -dir "$OUT"
		echo
		echo "Peak resident memory at the end of the run, MB:"
		awk '$3 == "VmHWM:" {printf "- %s %.0f\n", $1, $4 / 1024}' "$p.end.proc"
	} | tee "$OUT/swaps.md"
	grep -h '"index prepared"' "$OUT"/raw/s1m-annshard-*.log >"$OUT/builds.txt" || true
	;;
esac
