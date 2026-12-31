# Sourced by the two scripts. usage: IMAGE_PREFIX=recserve/ TAG=dev SCRIPT CHECKOUT
# Needs docker compose, python3, curl, jq and the ports of deploy/compose.yaml. It takes the project recserve down, volumes too, when it ends.
set -euo pipefail
root=$(cd "${1:?usage: IMAGE_PREFIX=recserve/ TAG=dev $0 CHECKOUT}" && pwd)
export IMAGE_PREFIX=${IMAGE_PREFIX:-recserve/} TAG=${TAG:-dev}
[ -z "$(docker ps -aq --filter label=com.docker.compose.project=recserve)" ] || { echo "a project recserve is there already: not touched"; exit 2; }
dir=$(mktemp -d); chmod 755 "$dir"; cd "$dir"
trap 'docker compose down -v > /dev/null 2>&1; rm -rf "$dir"' EXIT
python3 "$root/tools/bundle/sample_orders.py" .
cp "$root/deploy/compose.yaml" "$root/deploy/weekly.sh" .
line() { echo "9,$2,,1,$(date -u -d "@$3" '+%F %T'),$1"; }                      # CUSTOMER ITEM SECONDS: a line of the export
buy() { curl -fsS localhost:8080/v1/events -o /dev/null -d "{\"events\":[{\"user_id\":\"$1\",\"item_id\":\"$2\",\"ts\":${3}000,\"kind\":\"purchase\"}]}"; }
ready() { curl -fsS --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz 2> /dev/null; }
files() { sed -n 's/^PRELOAD=\([^/]*\)\/.*/\1/p' .env; }
round() { echo "\$ bash weekly.sh $*"; local status=0; bash weekly.sh "$@" > log 2>&1 || status=$?; grep -E 'nothing to swap|Started again|purchases:|weekly.sh:' log | sort -u | cut -c1-230 | sed 's/^/    /'; [ $status = 0 ] || { tail -n 5 log; exit 2; }; }
begin() { # EXPORT LIST: day one with both, compose, and the events of the export's last 8 days, which a round without an export asks for
  docker run --rm -v "$PWD:/data" "${IMAGE_PREFIX}bundle:$TAG" split "$1" day1 --for-sale "$2" --timezone UTC > log
  v=$(docker run --rm -v "$PWD:/data" "${IMAGE_PREFIX}bundle:$TAG" build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365 2>> log | tail -n 1)
  printf '%s\n' "IMAGE_PREFIX=$IMAGE_PREFIX" "TAG=$TAG" COMPOSE_PROFILES=app "BUNDLE=day1/bundle/$v" PRELOAD=day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz > .env
  docker compose up -d > log 2>&1; ready
  zcat day1/Shop.*.csv.gz | awk -F, -v from="$(($(date +%s) - 8 * 86400))000" '$4 ~ /^[0-9]+$/ && $4 > from { printf "%s{\"user_id\":\"%s\",\"item_id\":\"%s\",\"ts\":%s,\"kind\":\"purchase\"}", n++ ? "," : "{\"events\":[", $1, $2, $4 } END { print "]}" }' |
    curl -fsS --retry 30 --retry-delay 1 --retry-all-errors localhost:8080/v1/events -o /dev/null -d @-
}
bad=0; check() { if [ "$2" = "$3" ]; then echo "ok:    $1"; else echo "WRONG: $1 (is $2, want $3)"; bad=1; fi; } # WHAT IS WANT
