#!/usr/bin/env bash
# A shop's weekly round: a bundle from a new export takes the place of the one
# that is served. Run it in the directory that the gateway has at /data, where
# .env names the bundle served, as deploy/compose.yaml reads it:
#
#   BUNDLE=day1/bundle/<version>
#
#   weekly.sh CSV [OPTION...]    the options are split's, as --for-sale for-sale.csv
#
# It splits CSV into a new directory, builds, loads the files into the gateway at
# localhost, compares the new bundle with the one served, on two gateways of
# their own at ports 8090 and 8091, swaps, and writes what a restart must name
# into .env. The .env of before is in .env.before. If docker compose runs the
# gateway here, it is then started again on .env, and does not answer while it
# loads its files, so that a later restart is known to serve the new bundle.
#
# If a step fails, or the new bundle shows customers less of what they buy, it
# stops before the swap. The new orders may then be in the histories already,
# which is right: they happened, and an order loaded twice counts once. Run it
# again as it is; each run has a directory of its own. If the swap has a warning,
# the new bundle is served and .env stays as it was. Every such end has status 1
# and says what to do (D157).
set -euo pipefail

setting() { sed -n "s/^$1=//p" .env | tail -n 1; }
say() { echo "weekly.sh: $*" >&2; }
fail() { say "$*"; exit 1; }
serves() { [[ $(curl -fsS localhost:8080/metrics) = *"model_version=\"${1##*/}\""* ]]; }
admin() { curl -sS --fail-with-body "localhost:8081/v1/admin/$1" -d "$2"; }

[ $# -gt 0 ] && [ -f .env ] || fail 'usage: weekly.sh CSV [OPTION of split...], beside a .env with BUNDLE=<the directory of the bundle served>'
old=$(setting BUNDLE)
[ -d "$old" ] || fail ".env gives BUNDLE=$old, which is no directory here; want that of the bundle served, as day1/bundle/<version>"
serves "$old" || fail "the gateway at localhost:8080 does not serve $old, which .env names"
prefix=$(setting IMAGE_PREFIX) tag=$(setting TAG) retention=$(setting RETENTION)
prefix=${prefix:-ghcr.io/shyanorn/recserve-} tag=${tag:-0.3.0} retention=${retention:-8760h}
week=week-$(date +%Y%m%d-%H%M%S)
files=$week/Shop.train.csv.gz,$week/Shop.valid.csv.gz,$week/Shop.test.csv.gz

swapped=
finish() {
  status=$?
  docker rm -f weekly-a weekly-b > /dev/null 2>&1 || true
  [ $status = 0 ] || [ "$swapped" ] || say "stopped before the swap: the gateway serves $old as before. New orders that it has loaded are right to stay, and the script can be run again"
}
trap finish EXIT
tools() { docker run --rm -v "$PWD:/data" "${prefix}bundle:$tag" "$@"; }
gateway() { # NAME PORT BUNDLE
  docker run -d --name "$1" -v "$PWD:/data:ro" -p "127.0.0.1:$2:8080" "${prefix}gateway:$tag" -bundle "$3" \
    -history-retention "$retention" -test-split "$week/Shop.test.csv.gz" -preload "$files" \
    -budget-history 0 -budget-encoder 0 -budget-retrieval 0 -budget-shard 0 -budget-ranker 0 > /dev/null
}

csv=$1
shift
tools split "$csv" "$week" "$@" | sed '/^Build the bundle/,$d' # what follows are the commands of the steps below
new=$week/bundle/$(tools build "$week" "$week/bundle" --category Shop --encoder onnx --ranker --stream 14 --recency --retention $((${retention%h} / 24)) | tail -n 1)
admin preload "{\"files\":[\"${files//,/\",\"}\"]}"

docker rm -f weekly-a weekly-b > /dev/null 2>&1 || true
gateway weekly-a 8090 "$old"
gateway weekly-b 8091 "$new"
found=$(docker run --rm --network host -v "$PWD:/data" "${prefix}bundle:$tag" compare-bundles "$week" localhost:8090 localhost:8091 --category Shop) || {
  echo "$found"
  for name in weekly-a weekly-b; do docker logs --tail 3 "$name" >&2; done
  fail "A, $old, and B, $new, could not be compared"
}
echo "$found"
[[ $found != *"Keep A."* ]] || fail "$new does worse than $old, which .env names"
echo "B, $new, does no worse than A on this file and knows the newest items and sales, so it takes A's place:"

answer=$(admin swap "{\"bundle\":\"$new\"}") || fail "the swap to $new failed: $answer"
swapped=1
echo "$answer"
back="curl -s localhost:8081/v1/admin/swap -d '{\"bundle\":\"$old\"}'"
env=$(grep -Ev '^(BUNDLE|PRELOAD)=' .env || true)
if [[ $answer = *'"warning":'* ]]; then
  say "the gateway serves $new, and the swap has the warning above. To go back: $back"
  fail "to keep it, write BUNDLE=$new and PRELOAD=$files into .env, which still names $old"
fi
cp -p .env .env.before
printf '%s\n' ${env:+"$env"} "BUNDLE=$new" "PRELOAD=$files" > .env
if [ -f compose.yaml ] && [ "$(docker compose ps -q gateway)" ]; then
  back="mv .env.before .env && docker compose up -d --no-deps gateway"
  docker compose up -d --no-deps gateway && curl -fsS --retry 300 --retry-delay 1 --retry-all-errors localhost:8080/readyz 2> /dev/null && serves "$new" ||
    fail "started again on .env, the gateway does not serve $new: docker compose logs gateway says why. To go back: $back"
  echo "Started again, the gateway serves $new, which .env names."
else
  back="mv .env.before .env && $back"
  echo "The gateway serves $new, and .env names it. A restart must name it too: until then it goes back to $old."
fi
echo "To go back: $back"
