#!/usr/bin/env bash
# The scale stage, docs/BENCHMARK_PROTOCOL.md, Scale (G19 R1, D073) with its
# amendment of 2026-12-12 (D074): the gateway and 2 shards x 2 annshard
# replicas as processes on this machine.
#   [MACHINE=name] scripts/bench-scale.sh STEP
# STEP is fit, vg, ref, gate, gatebreak, recall, grid, bol or swap, in that
# order after fit; all runs vg, ref, gate, gatebreak, grid, bol and swap, one
# after the other; dry runs one short run of s26k at 100 requests/s into
# DRY_OUT, on two CPUs at nice 19, and is not a result. make bench-scale
# builds the binaries and the test binary first.
#
# MACHINE names the machine, as pod-1: its results go to
# bench-results/r1/MACHINE. vg, ref, the timed steps (grid, bol, swap) and
# all need it, and all of them but vg need 8 CPUs, and a CPU quota of 8 if
# the cgroup has one. Without it fit, gate, gatebreak and recall write to
# bench-results/r1; a machine's timed steps need the gate and its broken
# variant in the machine's own directory, so they run there with MACHINE.
# WHERE says what the machine is, in a line, for the environment record.
#
# DATA holds synth/s26k and synth/s1m (make synth) and Video_Games' splits
# and its bundle (make data, make bundle RANKER=1 BASELINE=1
# CUTOFF=1658003248622, the test file's first event, D145). The versions
# of s26k, s1m and s1m-v2 are read from bench-results/r1/versions.txt, lines
# "<name> <version>", written before the first timed step. Video_Games'
# bundle is built on each machine and need not have the same version on
# another: the step vg records it in bench-results/r1/MACHINE/versions.txt.
# A step checks the bundles it uses. Every bundle has a ranker:
# RECSERVE_ORT_LIB names libonnxruntime.so.1.31.1.
#
# A boot is /proc/sys/kernel/random/boot_id, the kernel's: a container
# started again on the same host is the same boot, and each run's CPUs and
# quota are checked against the boot's record. Each boot takes its noise
# reference, cloud record and environment record (ref); runs of an earlier
# boot that a step cannot keep move to OUT/set-aside/<boot>/<time>/, and a
# grid and a bol.com check both complete on one earlier boot stand. A step
# that measures needs a tree without changes to the code. A machine whose
# processes held more than 12 GiB after a run has memory-stop.txt in its
# directory and runs no timed step again; gatebreak does not run again where
# it has stopped (<group>-break.stopped.txt) until a person has moved the
# record to gate/set-aside/.
set -Eeuo pipefail
trap 'echo "$(date -u +%H:%M:%S) failed at line $LINENO: $BASH_COMMAND" >&2' ERR
cd "$(dirname "$0")/.."
SELF=$PWD/scripts/bench-scale.sh
STEP=${1:?STEP}
R1=bench-results/r1
BOOT=$(cat /proc/sys/kernel/random/boot_id)
B8=${BOOT:0:8}
# M: the machine's directory.
MACHINE=${MACHINE:-}
M=$R1
if [[ -n $MACHINE ]]; then
	[[ $MACHINE =~ ^[a-z]+-[0-9]+$ ]] || { echo "MACHINE $MACHINE: want a name as pod-1" >&2; exit 2; }
	M=$R1/$MACHINE
fi
# The CPUs this process may run on, in order: loadgen on the first, the
# noise baseline on the second, the gateway and the replicas on the second
# to the eighth.
mapfile -t CPUS < <(taskset -cp $$ | sed 's/.*: //' | tr ',' '\n' | while IFS=- read -r a b; do seq "$a" "${b:-$a}"; done)
((${#CPUS[@]} > 0)) || { echo "taskset -cp names no CPU this process may run on" >&2; exit 2; }
LOADGEN_CPU=${CPUS[0]} NOISE_CPU=${CPUS[1]:-${CPUS[0]}} NICE=() WARMUP=10 DURATION=60
ROUNDS=10 # the bol.com check's, benchsum's bolRounds
SERVICE_CPUS=$(IFS=,; echo "${CPUS[*]:1:7}")
SERVICE_CPUS=${SERVICE_CPUS:-$LOADGEN_CPU}
# RSS_STOP_KB: a timed step stops once the gateway and the replicas hold
# more resident memory than this together, 12 GiB.
RSS_STOP_KB=$((12 * 1024 * 1024))
case $STEP in
vg | ref | grid | bol | swap | all)
	[[ -n $MACHINE ]] || { echo "the step $STEP needs MACHINE, the machine's name, as pod-1" >&2; exit 2; }
	[[ $STEP == vg ]] || ((${#CPUS[@]} >= 8)) || { echo "the step $STEP needs 8 CPUs, and this process may run on ${#CPUS[@]}" >&2; exit 2; }
	OUT=$M/$STEP
	;;
fit | gate | recall) OUT=$M/$STEP ;;
gatebreak) OUT=$M/gate ;;
dry)
	OUT=${DRY_OUT:?DRY_OUT, a directory outside the repository}
	M=$OUT
	SERVICE_CPUS=$NOISE_CPU NICE=(nice -n 19) DURATION=50
	export GOMAXPROCS=2
	;;
*) echo "unknown step $STEP" >&2; exit 2 ;;
esac
if [[ $STEP == all ]]; then
	for s in vg ref gate gatebreak grid bol swap; do
		echo "$(date -u +%H:%M:%S) step $s" >&2
		"$SELF" "$s"
	done
	exit 0
fi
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
if [[ $STEP == vg ]]; then mkdir -p "$M"; else mkdir -p "$OUT/raw"; fi
log() { echo "$(date -u +%H:%M:%S) $*" >&2; }
now_ms() { date +%s%3N; }
at() {
	local d=$(($1 - $(now_ms)))
	((d > 0)) && sleep "$((d / 1000)).$(printf %03d $((d % 1000)))"
	return 0
}

# group_dir G: the directory of group G's splits; group_bundles G: the
# directory of its bundles; group_split G: the splits' name; group_version
# G; group_mode G. s26k-aa is s26k a second time, with replicas of its own.
group_dir() { case $1 in s1m | s1m-exact | s1m-v2) echo "$DATA/synth/s1m" ;; s26k | s26k-aa) echo "$DATA/synth/s26k" ;; vg) echo "$DATA" ;; esac; }
group_bundles() { echo "$(group_dir "$1")/bundle"; }
group_split() { case $1 in vg) echo Video_Games ;; *) echo Synth ;; esac; }
group_version() { case $1 in s1m | s1m-exact) echo "${V[s1m]}" ;; s26k-aa) echo "${V[s26k]}" ;; *) echo "${V[$1]}" ;; esac; }
group_mode() { case $1 in s1m-exact) echo exact ;; *) echo hnsw ;; esac; }
group_port() { case $1 in s1m) echo 19100 ;; s26k) echo 19110 ;; vg) echo 19120 ;; s1m-exact) echo 19130 ;; s26k-aa) echo 19140 ;; esac; }

# vg: records the version of this machine's Video_Games bundle, the one
# bundle in DATA/bundle; stops if the record names another.
if [[ $STEP == vg ]]; then
	mapfile -t found < <(ls "$DATA/bundle" 2>/dev/null || true)
	((${#found[@]} == 1)) || { echo "$DATA/bundle holds ${#found[@]} bundles, want Video_Games' one (make data, make bundle RANKER=1 BASELINE=1 CUTOFF=1658003248622)" >&2; exit 1; }
	grep -q "\"model_version\": \"${found[0]}\"" "$DATA/bundle/${found[0]}/manifest.json" || { echo "$DATA/bundle/${found[0]} is not a bundle of that version" >&2; exit 1; }
	if [[ -s $M/versions.txt ]]; then
		[[ $(cat "$M/versions.txt") == "vg ${found[0]}" ]] || { echo "$M/versions.txt names another bundle than ${found[0]}: $(cat "$M/versions.txt")" >&2; exit 1; }
	else
		echo "vg ${found[0]}" >"$M/versions.txt"
	fi
	cat "$M/versions.txt"
	exit 0
fi

# The bundles: s26k, s1m and s1m-v2 from the record all machines share,
# written before the first timed step, and vg from the machine's own (the
# step vg). dry reads s26k's from its directory if the record does not
# exist yet.
declare -A V
if [[ -s $R1/versions.txt ]]; then
	while read -r name v; do
		[[ $name == s26k || $name == s1m || $name == s1m-v2 ]] || { echo "$R1/versions.txt: $name is not s26k, s1m or s1m-v2 (vg's version is the machine's, in its own versions.txt)" >&2; exit 1; }
		V[$name]=$v
	done <"$R1/versions.txt"
elif [[ $STEP == dry ]]; then
	# Before the record exists, the bundle of s26k.
	V[s26k]=$(ls "$DATA/synth/s26k/bundle" 2>/dev/null | head -1 || true)
else
	echo "$R1/versions.txt is missing" >&2
	exit 1
fi
if [[ $M != "$R1" && $STEP != dry && -s $M/versions.txt ]]; then
	while read -r name v; do
		[[ $name == vg ]] || { echo "$M/versions.txt: $name is not vg" >&2; exit 1; }
		V[vg]=$v
	done <"$M/versions.txt"
fi

# A step checks the bundles of the groups it uses.
case $STEP in
fit | recall) uses=(s1m) ;;
gate | gatebreak) uses=(s1m s26k) ;;
ref) uses=(s26k s1m s1m-v2 vg) ;;
grid | bol) uses=(s1m s26k vg) ;;
swap) uses=(s1m s1m-v2) ;;
dry) uses=(s26k) ;;
esac
for g in "${uses[@]}"; do
	v=${V[$g]:-}
	b=$(group_bundles "$g")
	[[ $g != vg || -n $v ]] || { echo "$M/versions.txt is missing: run the step vg on this machine first" >&2; exit 1; }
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

# cg_dir: "v2 DIR" or "v1 DIR", the directory of this process's CPU cgroup:
# the first that holds the quota's file, under the path /proc/self/cgroup
# names or, in a cgroup namespace, at the mount's root. Nothing if none
# does. The quota and nr_throttled are read from this one directory.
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

# cloud: the cloud record. The CPUs this process may run on; its cgroup's
# CPU quota and period (cgroup v2's cpu.max, or v1's cpu.cfs_quota_us and
# cpu.cfs_period_us); and nr_throttled of the same cgroup's cpu.stat, the
# number of periods in which the cgroup reached its own quota. A value that
# cannot be read is "missing".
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

# quota_check: stops if the cgroup has a CPU quota of fewer than eight CPUs:
# the services alone are given seven, and loadgen one.
quota_check() {
	local q per
	read -r q per < <(cloud | sed -n 's/^quota: //p') || true
	[[ ${q:-} =~ ^[0-9]+$ && ${per:-} =~ ^[0-9]+$ ]] || return 0 # no quota: max, -1 or missing
	((q >= 8 * per)) || { echo "the cgroup's CPU quota is $q of $per, fewer than 8 CPUs" >&2; exit 1; }
}

# cloud_ok FILE: whether FILE's CPUs and quota are the boot's record's.
cloud_ok() { cmp -s <(head -2 "$1") "$M/cloud-$B8.txt"; }

# throttled P: whether nr_throttled rose between run P's cloud records.
throttled() {
	local a b
	a=$(sed -n 's/^nr_throttled: \([0-9]*\)$/\1/p' "$1.cloud0")
	b=$(sed -n 's/^nr_throttled: \([0-9]*\)$/\1/p' "$1.cloud1")
	[[ -n $a && -n $b ]] && ((b > a))
}

# raw_hashes: the SHA-256 of the step's files in OUT/raw, which stay with
# the machine, into OUT/raw.sha256.
raw_hashes() { (cd "$OUT/raw" && find . -type f | LC_ALL=C sort | xargs -r sha256sum) >"$OUT/raw.sha256"; }

# rss_check RUN: RSS_OVER is the resident memory, in MB, that the gateway
# and every replica alive hold together after RUN if it is more than
# RSS_STOP_KB, and empty otherwise. If it is more, the machine's
# memory-stop.txt records it at once, whatever becomes of the run, and no
# timed step runs on the machine after it (timed).
RSS_OVER=
rss_check() {
	local g e pid sum=0 kb
	local pids=("$GW_PID")
	for g in "${!REPLICAS[@]}"; do
		IFS=';' read -ra e <<<"${REPLICAS[$g]}"
		for e in "${e[@]}"; do pids+=("${e#* }"); done
	done
	for pid in "${pids[@]}"; do
		kb=$(awk '$1 == "VmRSS:" {print $2}' "/proc/$pid/status" 2>/dev/null) || true
		sum=$((sum + ${kb:-0}))
	done
	RSS_OVER=
	((sum > RSS_STOP_KB)) || return 0
	RSS_OVER=$((sum / 1024))
	{
		echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
		echo "step: $STEP"
		echo "run: $1"
		echo "resident: $RSS_OVER MB, the gateway and every replica alive, after the run"
		echo "stop: more than $((RSS_STOP_KB / 1024)) MB"
	} >"$M/memory-stop.txt"
}

# tables: the hashes of the step's raw files and the machine's tables, of
# the grid and the bol.com check as they stand.
tables() {
	raw_hashes
	bin/benchsum scaletable -dir "$M/grid,$M/bol" | tee "$M/tables.md"
}

# rss_stop RUN: if rss_check found too much memory after RUN, whose summary
# is written, the step stops, with the machine's tables as they stand.
rss_stop() {
	[[ -n $RSS_OVER ]] || return 0
	log "$1: the gateway and the replicas hold $RSS_OVER MB of resident memory, more than $((RSS_STOP_KB / 1024)): the step stops, $M/memory-stop.txt"
	case $STEP in
	grid | bol) tables >/dev/null ;;
	esac
	exit 1
}

REF_FILE=$M/noise-reference-$B8.json
[[ $STEP == dry ]] && REF_FILE=$OUT/noise-reference.json
ref() {
	[[ -s $REF_FILE ]] && return
	stop_all
	taskset -c "$NOISE_CPU" bin/noisebase -n 10 -cpu "$NOISE_CPU" -out "$REF_FILE"
}
noise() { taskset -c "$NOISE_CPU" bin/noisebase -n 1 -cpu "$NOISE_CPU" -ref "$REF" -out "$1.noise-$2.json" -q >/dev/null; }
noisy() { grep -q '"noisy": true' "$1.noise-before.json" "$1.noise-after.json"; }

# boot_record: this boot's cloud record, its CPUs and quota, and its
# environment, once. WHERE says what the machine is, in its owner's words.
# A quota below eight CPUs stops it.
boot_record() {
	quota_check
	[[ -s $M/cloud-$B8.txt ]] || cloud | head -2 >"$M/cloud-$B8.txt"
	grep -q "boot: $BOOT" "$M/env.txt" 2>/dev/null && return
	{
		echo "boot: $BOOT"
		echo "machine: ${MACHINE:-none}, ${WHERE:-not described}"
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
		echo "cloud: $(tr '\n' ' ' <"$M/cloud-$B8.txt")"
		echo
	} >>"$M/env.txt"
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

# one_run P RATE G [ROUND]: a run of group G at RATE on a new gateway,
# bracketed by noise baselines and cloud records; ROUND is its round of the
# bol.com check. A run during which nr_throttled rose is set aside and runs
# again, at most three times, and is no attempt under the noise rule; a
# fourth counts, and its summary says it was throttled. A flagged run runs
# again at once, at most three attempts. A run whose CPUs or quota differ
# from the boot's record is set aside, is no attempt, and stops the step.
# Then its summary; a run after which the processes hold too much memory
# does not run again, and stops the step once its summary is written.
one_run() {
	local p=$1 rate=$2 g=$3 round=${4:-0} attempt=1 again=0 t0
	while :; do
		log "$(basename "$p") attempt $attempt, run again for throttling $again times"
		rm -f "$p".* "$OUT/raw/$(basename "$p")".*
		echo "$BOOT" >"$p.boot"
		echo "$COMMIT" >"$p.commit"
		gateway "$g"
		echo "$GW_READY_S" >"$p.ready_s"
		cloud >"$p.cloud0" # once ready: the replicas' builds are not the run
		noise "$p" before
		snapshot "$p.ready.proc"
		loadgen_run "$p" "$rate" "$g" "$DURATION"
		t0=$(started "$p")
		at $((t0 + WARMUP * 1000))
		snapshot "$p.at0.proc"
		wait "$LOADGEN" || true
		snapshot "$p.at1.proc"
		noise "$p" after
		cloud >"$p.cloud1"
		rss_check "$(basename "$p")"
		stop_gateway
		echo "$attempt" >"$p.attempt"
		echo "$again" >"$p.throttled_reruns"
		if ! cloud_ok "$p.cloud0" || ! cloud_ok "$p.cloud1"; then
			set_aside "the CPUs or the quota differ from the boot's record" "$p"
			log "$(basename "$p"): the CPUs or the quota differ from the boot's record, $M/cloud-$B8.txt"
			exit 1
		fi
		[[ -z $RSS_OVER ]] || break
		if throttled "$p" && ((again < 3)); then
			again=$((again + 1))
			set_aside "nr_throttled rose during the run" "$p"
			sleep 1 # a set-aside directory is named by the second
			continue
		fi
		noisy "$p" && ((attempt < 3)) || break
		attempt=$((attempt + 1))
	done
	bin/benchsum scale -prefix "$p" -samples "$OUT/raw/$(basename "$p").csv.gz" -group "$g" -version "$(group_version "$g")" -round "$round"
	rss_stop "$(basename "$p")"
}

# boot_runs: if any of the step's runs is of another boot or commit, every
# run of the step moves aside: a restart within the grid or the bol.com
# check, or a new commit, starts it again in full. A grid and a bol.com
# check that are both complete, on one earlier boot and on this commit,
# stand: the step ends there and measures nothing again. A complete step
# has the file complete, its boot and commit.
boot_runs() {
	local f p old=() c
	c=$(cat "$M/grid/complete" 2>/dev/null) || true
	if [[ -n $c && $c == "$(cat "$M/bol/complete" 2>/dev/null)" && ${c#* } == "$COMMIT" && ${c% *} != "$BOOT" ]]; then
		log "the grid and the bol.com check are complete on the boot ${c% *} and this commit: they stand"
		exit 0
	fi
	for f in "$OUT"/*.boot; do
		[[ -e $f ]] || continue
		p=${f%.boot}
		[[ $(cat "$f") == "$BOOT" && $(cat "$p.commit" 2>/dev/null) == "$COMMIT" ]] || old+=("$p")
	done
	((${#old[@]} == 0)) && return
	log "runs of another boot or commit: ${#old[@]}, set aside; the step starts again"
	local all=()
	for f in "$OUT"/*.boot; do all+=("${f%.boot}"); done
	rm -f "$OUT/complete"
	set_aside "runs of another boot or commit; the step started again" "${all[@]}"
}

done_run() { [[ -s $1.summary.json ]]; }

# gate_passed FILE: whether FILE holds a pass of the gate or the recall
# test on this commit.
gate_passed() { grep -q '^--- PASS: TestScale' "$1" 2>/dev/null && grep -qxF "commit: $COMMIT" "$1"; }

# break_failed FILE: whether FILE records the gate's broken variant failing
# the comparison on this commit.
break_failed() { grep -qxF "commit: $COMMIT" "$1" 2>/dev/null; }

# timed: stops unless this boot has its reference and cloud record, and on
# this machine on this commit the gate passed and its broken variant failed
# for s1m and s26k; and if the machine has stopped on memory (rss_stop).
timed() {
	local g
	[[ ! -e $M/memory-stop.txt ]] || { echo "this machine stopped on memory, $M/memory-stop.txt: its timed steps do not run again" >&2; exit 1; }
	REF=$(sed -n 's/^ *"median_ns": \([0-9.]*\),*$/\1/p' "$REF_FILE" 2>/dev/null) || true
	[[ -n $REF && -s $M/cloud-$B8.txt ]] || { echo "run the step ref on this boot first" >&2; exit 1; }
	for g in s1m s26k; do
		gate_passed "$M/gate/$g.txt" || { echo "the gate has not passed for $g on $COMMIT on this machine" >&2; exit 1; }
		break_failed "$M/gate/$g-break.txt" || { echo "the gate's broken variant has not failed for $g on $COMMIT on this machine" >&2; exit 1; }
	done
}

case $STEP in
dry)
	ref
	REF=$(sed -n 's/^ *"median_ns": \([0-9.]*\),*$/\1/p' "$REF_FILE")
	cloud | head -2 >"$M/cloud-$B8.txt"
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
		echo "machine: ${MACHINE:-none}, $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs), service CPUs $SERVICE_CPUS, $(grep MemTotal /proc/meminfo | xargs)"
		echo "s1m gateway ready after $(cat "$OUT/ready_s") s, s1m-exact gateway after $GW_READY_S s"
		for f in ready exact; do
			echo "$f:"
			awk '$3 ~ /^Vm/ {printf "%s %s %.0f MB\n", $1, $3, $4 / 1024}' "$OUT/$f.proc"
			awk '$3 == "VmHWM:" {s += $4} END {printf "sum of VmHWM %.0f MB\n", s / 1024}' "$OUT/$f.proc"
			awk '$3 == "VmRSS:" {s += $4} END {printf "sum of VmRSS %.0f MB\n", s / 1024}' "$OUT/$f.proc"
		done
		cat "$OUT/builds.txt"
	} | tee "$OUT/fit.txt"
	;;
ref)
	ref
	boot_record
	cat "$M/cloud-$B8.txt"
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
	# workers must fail the comparison on each group. Four workers add the
	# items in an order that differs from build to build, and a build can
	# happen to give the gateway's answers to all 1,000 requests: the
	# variant is then built again, at most three builds, each recorded. A
	# build fails the comparison if the test fails and names a request whose
	# items differ; one that fails any other way stops the step, and is no
	# build of the three. The three are of one invocation: a stop is
	# reported, and the step does not run again while a group's record of it
	# is in place. The script never moves the record: after the report a
	# person moves it to OUT/set-aside/, deleting nothing, and
	# docs/DECISIONS.md says why.
	for g in s1m s26k; do
		[[ ! -e $OUT/$g-break.stopped.txt ]] ||
			{ echo "the gate's broken variant stopped for $g, $OUT/$g-break.stopped.txt ($(tail -n 1 "$OUT/$g-break.stopped.txt")): a stop is reported, and the variant is not built again while the record is in place; to go on after the report, a person moves the record to $OUT/set-aside/, deleting nothing, and docs/DECISIONS.md records why" >&2; exit 1; }
	done
	for g in s1m s26k; do
		break_failed "$OUT/$g-break.txt" && continue
		gate_passed "$OUT/$g.txt" || { echo "the gate has not passed for $g on $COMMIT: run the step gate first" >&2; exit 1; }
		d=$(group_dir $g)
		gateway "$g" -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0
		: >"$OUT/$g-break.txt.new"
		failed=
		for build in 1 2 3; do
			rc=0
			env RECSERVE_GATE_WORKERS=4 RECSERVE_GATEWAY=127.0.0.1:18080 RECSERVE_DATA="$d" RECSERVE_CATEGORY=Synth \
				RECSERVE_BUNDLE="$(group_bundles $g)/$(group_version $g)" RECSERVE_ORT_LIB="$RECSERVE_ORT_LIB" \
				bin/recommend.test -test.run '^TestScaleGate$' -test.v -test.timeout 2h >"$OUT/$g-break.build" 2>&1 || rc=$?
			{ echo "build $build"; cat "$OUT/$g-break.build"; } >>"$OUT/$g-break.txt.new"
			if ((rc == 0)) && grep -q '^--- PASS: TestScaleGate' "$OUT/$g-break.build"; then
				log "build $build of the broken variant gave the gateway's answers on $g"
			elif ((rc != 0)) && grep -q '^--- FAIL: TestScaleGate' "$OUT/$g-break.build" && grep -Eq 'request [0-9]+ \(user .*\):$' "$OUT/$g-break.build"; then
				failed=$build
				break
			else
				{ echo "stopped: build $build neither passed nor failed the comparison, exit $rc"; echo "commit: $COMMIT"; } >>"$OUT/$g-break.txt.new"
				mv "$OUT/$g-break.txt.new" "$OUT/$g-break.stopped.txt"
				rm -f "$OUT/$g-break.build"
				log "build $build of the broken variant on $g neither passed nor failed the comparison (exit $rc); see $OUT/$g-break.stopped.txt"
				exit 1
			fi
		done
		rm -f "$OUT/$g-break.build"
		stop_gateway
		if [[ -z $failed ]]; then
			{ echo "stopped: three builds gave the gateway's answers"; echo "commit: $COMMIT"; } >>"$OUT/$g-break.txt.new"
			mv "$OUT/$g-break.txt.new" "$OUT/$g-break.stopped.txt"
			log "the gate's broken variant passed three times on $g: the gate does not tell the graphs apart; see $OUT/$g-break.stopped.txt"
			exit 1
		fi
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
	echo "$BOOT $COMMIT" >"$OUT/complete"
	tables
	;;
bol)
	timed
	boot_runs
	# Readings 1 to 4 and 7 take the grid's runs and these from one boot.
	for f in "$M"/grid/*.boot; do
		[[ -e $f ]] || continue
		[[ $(cat "$f") == "$BOOT" && $(cat "${f%.boot}.commit" 2>/dev/null) == "$COMMIT" ]] || { echo "the grid ran on another boot or commit: run it again first" >&2; exit 1; }
	done
	# Rounds: every group once a round, in the order drawn for the machine
	# and the round.
	: >"$OUT/orders.txt.new"
	for round in $(seq 1 "$ROUNDS"); do
		read -ra order < <(bin/benchsum scaleorder -machine "$MACHINE" -round "$round")
		echo "$round: ${order[*]}" >>"$OUT/orders.txt.new"
		for g in "${order[@]}"; do
			p=$OUT/$g-1000-$round
			done_run "$p" || one_run "$p" 1000 "$g" "$round"
		done
	done
	mv "$OUT/orders.txt.new" "$OUT/orders.txt"
	echo "$BOOT $COMMIT" >"$OUT/complete"
	tables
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
		replicas s1m # before GODEBUG: only the gateway traces its GC
		export GODEBUG=gctrace=1
		gateway s1m
		unset GODEBUG
		cloud >"$p.cloud0"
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
		cloud >"$p.cloud1"
		rss_check "$(basename "$p")"
		stop_gateway
		grep '^gc ' "$GW_LOG" >"$p.gctrace" || true
		cloud_ok "$p.cloud0" && cloud_ok "$p.cloud1" || { set_aside "the CPUs or the quota differ from the boot's record" "$p"; log "the CPUs or the quota differ from the boot's record"; exit 1; }
		((e <= t0 + (WARMUP + 420) * 1000)) || { set_aside "the swap back ended after the window" "$p"; log "the swap back ended after the measured window"; exit 1; }
		bin/benchsum swap -prefix "$p" -samples "$OUT/raw/$(basename "$p").csv.gz" >/dev/null
	fi
	{
		bin/benchsum swaps -dir "$OUT"
		echo
		echo "Peak resident memory at the end of the run, MB:"
		awk '$3 == "VmHWM:" {printf "- %s %.0f\n", $1, $4 / 1024}' "$p.end.proc"
		echo
		# The swap run runs once, throttled or not: the counts are reported.
		echo "nr_throttled before and after the run: $(sed -n 's/^nr_throttled: //p' "$p.cloud0") and $(sed -n 's/^nr_throttled: //p' "$p.cloud1")"
	} | tee "$OUT/swaps.md"
	grep -h '"index prepared"' "$OUT"/raw/s1m-annshard-*.log >"$OUT/builds.txt" || true
	raw_hashes
	rss_stop "$(basename "$p")"
	;;
esac
