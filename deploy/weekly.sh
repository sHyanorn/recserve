#!/usr/bin/env bash
# A shop's weekly round: a bundle from a new export takes the place of the one
# that is served. Run it in the directory that the gateway has at /data, where
# .env names the bundle served, as deploy/compose.yaml reads it:
#
#   BUNDLE=day1/bundle/<version>
#
#   weekly.sh CSV [OPTION...]    the options are split's, as --for-sale for-sale.csv
#
# It splits CSV into a new directory, builds, compares the new bundle with the
# one served, on two gateways of their own at ports 8090 and 8091, loads the
# files into the gateway at localhost, swaps, and writes what a restart must name
# into .env. The .env of before is in .env.before. If docker compose runs the
# gateway here, it is then started again on .env, and does not answer while it
# loads its files, so that a later restart is known to serve the new bundle.
#
# Status 0 means that the new bundle is served. If a step fails, the new bundle
# shows customers less of what they buy, or a signal comes, it stops before
# anything reaches the gateway that serves. If the swap has a warning, it swaps
# back; the new orders stay loaded, which is right: they happened, and an order
# loaded twice counts once. Every such end says which bundle is served. Each run
# has a directory of its own (D157).
set -euo pipefail

setting() { sed -n "s/^$1=//p" .env | tail -n 1; }
say() { echo "weekly.sh: $*" >&2; }
fail() { say "$*"; exit 1; }
served() { curl -fsS localhost:8080/metrics | sed -n 's/^recserve_bundle_info{model_version="\([^"]*\)".*/\1/p'; }
serves() { [ "$(served)" = "${1##*/}" ]; }
number() { sed -n "s/^  \"$1\": \([0-9]*\),*$/\1/p" "$old/manifest.json"; }
day() { date -u -d "@$(($1 / 1000))" '+%F %T UTC'; }
swap_to() { echo "curl -s localhost:8081/v1/admin/swap -d '{\"bundle\":\"$1\"}'"; }

[ $# -gt 0 ] && [ -f .env ] || fail 'usage: weekly.sh CSV [OPTION of split...], beside a .env with BUNDLE=<the directory of the bundle served>'
old=$(setting BUNDLE)
[ -d "$old" ] || fail ".env gives BUNDLE=$old, which is no directory here; want that of the bundle served, as day1/bundle/<version>"
serves "$old" || fail "the gateway at localhost:8080 does not serve $old, which .env names"
prefix=$(setting IMAGE_PREFIX) tag=$(setting TAG) retention=$(setting RETENTION)
prefix=${prefix:-ghcr.io/shyanorn/recserve-} tag=${tag:-0.4.0} retention=${retention:-8760h}
week=week-$(date +%Y%m%d-%H%M%S)
files=$week/Shop.train.csv.gz,$week/Shop.valid.csv.gz,$week/Shop.test.csv.gz
new= loaded= child= out=$(mktemp)

# A signal ends a step of long at once, and waits for one of whole, which must
# not stop half way. long runs its step in a process of its own.
long() { "$@" & child=$!; local status=0; wait "$child" || status=$?; child=; return $status; }
whole() ( trap '' INT TERM HUP; "$@" )
remove() { docker rm -f weekly-tool weekly-a weekly-b > /dev/null 2>&1 || true; }
finish() {
  status=$?
  trap '' INT TERM HUP
  [ $status -le 128 ] || say "stopped by a signal"
  if [ "$child" ]; then
    kill "$child" 2> /dev/null || true
    while kill -0 "$child" 2> /dev/null; do remove; sleep 0.2; done
  fi
  remove
  rm -f "$out"
  [ $status = 0 ] && return
  case $(served 2> /dev/null) in
  "${old##*/}") say "the gateway serves $old, as before. ${loaded}See to what stopped the round, as said above, before you run it again" ;;
  "${new##*/}") say "the gateway serves $new, the new bundle, and .env names $(setting BUNDLE). To go back to $old: $(swap_to "$old")" ;;
  *) say "the gateway does not say which bundle it serves; .env names $(setting BUNDLE)" ;;
  esac
}
trap finish EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

run=(docker run --oom-score-adj 1000) # if memory runs out, Linux ends these containers before the gateway that serves
admin() { curl -sS --fail-with-body "localhost:8081/v1/admin/$1" -d "$2"; }
tools() { exec "${run[@]}" --rm --name weekly-tool -v "$PWD:/data" "${network[@]}" "${prefix}bundle:$tag" "$@"; }
gateway() { # NAME PORT BUNDLE
  "${run[@]}" -d --name "$1" -v "$PWD:/data:ro" -p "127.0.0.1:$2:8080" "${prefix}gateway:$tag" -bundle "$3" \
    -history-retention "$retention" -test-split "$week/Shop.test.csv.gz" -preload "$files" \
    -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0 > /dev/null
}
ready() { # NAME PORT: five minutes at most, and no longer than the container runs
  for ((n = 0; n < 300; n++)); do
    ! curl -fs "localhost:$2/readyz" || return 0
    [ "$(docker inspect -f '{{.State.Running}}' "$1")" = true ] || break
    sleep 1
  done
  docker logs --tail 3 "$1" >&2
  return 1
}

csv=$1
shift
network=()
remove
long tools split "$csv" "$week" "$@" > "$out" || { cat "$out"; fail "the split of $csv failed"; }
sed '/^Build the bundle/,$d' "$out" # what follows are the commands of the steps below
list=$(grep 'first sold in the last 7 days' "$out" || true)

begins=$(zcat "$week/Shop.test.csv.gz" | sed -n '2s/.*,//p') ends=$(zcat "$week/Shop.test.csv.gz" | sed -n '$s/.*,//p')
learned=$(number train_cutoff_ts) newest=$(number newest_event_ts)
[ "$ends" -ge "${newest:-0}" ] || fail "this export is older than the bundle served: it ends at $(day "$ends"), and the data of $old at $(day "$newest")"
[ "$begins" -gt "${learned:-0}" ] || fail "$old has learned from orders up to $(day "$learned"), and the newest tenth of this export begins at $(day "$begins")," \
  "so it cannot judge the two. An export that reaches further back than the one before does this: swap by hand, as docs/RUNNING.md says"

long tools build "$week" "$week/bundle" --category Shop --encoder onnx --ranker --stream 14 --recency --retention $((${retention%h} / 24)) > "$out" ||
  fail "the build failed"
new=$week/bundle/$(tail -n 1 "$out")

whole gateway weekly-a 8090 "$old"
whole gateway weekly-b 8091 "$new"
ready weekly-a 8090 || fail "a gateway for the comparison does not start on $old, which is served: its log is above"
ready weekly-b 8091 || fail "a gateway for the comparison does not start on $new, the new bundle: its log is above"
network=(--network host)
long tools compare-bundles "$week" localhost:8090 localhost:8091 --category Shop > "$out" || { cat "$out"; fail "A, $old, and B, $new, could not be compared"; }
cat "$out"
! grep -q 'Keep A\.' "$out" || fail "B, $new, does worse than A, $old"
echo "B, $new, has newer orders and does no worse than A on this file, so it takes A's place:"

grep -Ev '^(BUNDLE|PRELOAD)=' .env > "$out" || true
printf '%s\n' "BUNDLE=$new" "PRELOAD=$files" >> "$out"
loaded="New orders that it has loaded are right to stay. "
whole admin preload "{\"files\":[\"${files//,/\",\"}\"]}"
answer=$(whole admin swap "{\"bundle\":\"$new\"}") || fail "the swap to $new failed: $answer"
echo "$answer"
again=
if [ -f compose.yaml ] && [ "$(docker compose ps -q gateway)" ]; then again="docker compose up -d --no-deps gateway"; fi
if [[ $answer = *'"warning":'* ]]; then
  cp -p .env .env.new && cat "$out" > .env.new
  taken=$(whole admin swap "{\"bundle\":\"$old\"}") || { echo "$taken"; fail "the swap has the warning above, and the swap back failed"; }
  fail "the swap has the warning above, so it was taken back. If you want the new bundle all the same:
  $(swap_to "$new")
  cp -p .env .env.before && mv .env.new .env${again:+ && $again}"
fi
sync # .env names no bundle that a power cut could still take (D186)
cp -p .env .env.before
cat "$out" > .env
sync .env
if [ "$again" ]; then
  back="mv .env.before .env && $again"
  whole $again || fail "docker compose could not start the gateway again. To go back: $back"
  long curl -fsS --retry 300 --retry-delay 1 --retry-all-errors localhost:8080/readyz 2> /dev/null && serves "$new" ||
    fail "started again on .env, the gateway does not serve $new: docker compose logs gateway says why. To go back: $back"
  echo "Started again, the gateway serves $new, which .env names."
else
  back="mv .env.before .env && $(swap_to "$old")"
  echo "The gateway serves $new, and .env names it. A restart must name it too: until then it goes back to $old."
fi
echo "To go back: $back"
[ -z "$list" ] || echo "$list"
