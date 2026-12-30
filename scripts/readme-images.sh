#!/usr/bin/env bash
# Runs README.md's Your own data as it stands, with the images
# recserve/<name>:TAG under the names README.md gives, on two exports of a
# made-up shop (tools/bundle/sample_orders.py). Customer 2000, who has bought
# often, must get items bought before and new ones with "own":"auto", a stranger
# must not be known, and the items out of stock must stay out. The
# next export holds a week more, with an item that the new list of items for
# sale has alone and that every customer bought, which the bundle served does
# not know: deploy/weekly.sh, whose split finds the last export in the new
# one, takes the new bundle into .env, and customer 1043, who is new in it,
# must be known. The same by hand, from docs/RUNNING.md, on a gateway that
# serves the first export: loading the 645 events and the swap give no
# warning. Then its Kafka and Valkey in Docker, from deploy/compose.yaml
# alone: what customer 1042 buys reaches their history through Kafka, and is
# there after a restart. There weekly.sh starts the gateway again, and a
# restart serves its bundle. A round without an export takes the week's orders
# from Kafka and must give the bundle that an export of them gives. Built again
# without a network, the first bundle must come out the same. Then tools/bundle/README.md's Which bundle to
# serve, on two bundles of the shop of tools/bundle/fixtures: ALS's, and that
# of the model trained on its orders. Last, a shop on the public images of
# 0.4.0 moves to these, as 0.5.0, as 0.6.0 and as 0.7.0, and back, by
# docs/RUNNING.md. Nothing else may use compose's ports, 8090 or 8091.
# usage: scripts/readme-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/readme-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(grep -oE 'ghcr\.io/shyanorn/recserve-gateway:[0-9.]+' "$root/README.md" | head -1)
for name in gateway ingest bundle; do
  # Pulled first, and kept under a name of its own: README.md's version can be 0.4.0 too.
  docker pull -q "ghcr.io/shyanorn/recserve-$name:0.4.0"
  docker tag "ghcr.io/shyanorn/recserve-$name:0.4.0" "move/recserve-$name:0.4.0"
  docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:${version##*:}"
done
dir=$(mktemp -d)
cleanup() {
  status=$?
  if [ -f compose.yaml ]; then
    [ $status = 0 ] || docker compose logs --no-color --tail 50
    docker compose down -v
  fi
  [ $status = 0 ] || docker rm -f bundle-a bundle-b ${by_hand:+"$by_hand"}
  rm -r "$dir"
}
trap cleanup EXIT
serves() { # WHAT: the gateway serves the bundle that .env names, after WHAT
  local version
  version=$(sed -n 's/^BUNDLE=.*\///p' .env)
  [[ $(curl -fs localhost:8080/metrics) = *"model_version=\"$version\""* ]] || { echo "after $1 the gateway does not serve $version, which .env names" >&2; exit 1; }
}
chmod 755 "$dir" # mktemp makes it 0700, and the gateway reads it as another user
python3 "$root/tools/bundle/sample_orders.py" "$dir"
cd "$dir"
"$root/scripts/readme-check.sh" "$root/README.md" 'Your own data' \
  '200 .coverage != null and .degraded == [] and (.items | length) == 10 and any(.items[]; .own) and ([.items[] | .own // false] | . == (sort | reverse)) and all(.items[].id; startswith("old-") | not)' \
  '200 .coverage == null and .degraded == [] and (.items | length > 0)' \
  '202 .accepted == 1 and .unknown_items == 0' \
  '200 .items == 2 and .unknown_items == 0' \
  '200 .coverage != null and .degraded == [] and (.items | length > 0) and all(.items[].id; . != "sku-21" and . != "sku-31" and . != "sku-03" and . != "sku-24")'
bundle=$(sed -n 's/^BUNDLE=//p' .env)
[[ $bundle = week-* ]] && grep -qx sku-31 "$bundle/items.ids" || { echo "weekly.sh leaves $bundle in .env" >&2; exit 1; }
by_hand=$(docker run -d -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 "recserve/gateway:$tag" -admin-addr :8081 \
  -bundle "day1/bundle/$(ls day1/bundle)" -history-retention 8760h -preload day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz)
curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz
"$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'The next export by hand' \
  '200 .events == 645' \
  '200 .warning == null and .missing_items == 0'
docker rm -f "$by_hand"
"$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'Kafka and Valkey in Docker' \
  '200 .coverage != null and .degraded == [] and (.items | length > 0) and all(.items[].id; . != "sku-07" and . != "sku-12")' \
  '202 .accepted == 1' \
  '200 .degraded == [] and .items[0].id == "sku-25" and .items[0].own'
# Six customers buy, and the shop sends it as it happens. An export that gives these purchases two hours later has them twice,
# which weekly.sh says, and one with their own times does not. It checks itself what the gateway serves after the restart.
at=$(($(date +%s) - 5 * 3600))
for n in 0 1 2 3 4 5; do
  curl -fs localhost:8080/v1/events -d "{\"events\":[{\"user_id\":\"200$n\",\"item_id\":\"sku-0$n\",\"ts\":$((at + n))000,\"kind\":\"purchase\"}]}"
  for late in 0 7200; do echo "4,sku-0$n,,1,$(date -u -d "@$((at + n + late))" '+%F %T'),200$n"; done > bought
  sed -n 1p bought >> right
  sed -n 2p bought >> wrong
done
for times in wrong right; do
  cp .env .env.first
  cat new-orders.csv "$times" > week.csv
  bash weekly.sh week.csv --for-sale new-for-sale.csv --timezone UTC | tee week.log
  if grep -q '^warning: purchases count twice. Your shop sent 6 ' week.log; then said=wrong; else said=right; fi
  [ $said = $times ] || { echo "weekly.sh takes the $times times for the $said ones" >&2; exit 1; }
  if [ $times = wrong ]; then mv .env.first .env && docker compose up -d; fi # for the next round, as if this one had not been
  curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz
done
# The shop sends the orders of its last week too, and one more. A round without an export then gives the bundle that the export with this order gives.
{ cat new-orders.csv right && echo "4,sku-07,,1,$(date -u '+%F %T'),2007"; } > later.csv
python3 -c '
import csv, datetime, json, time
rows = [(r["Customer ID"], r["StockCode"], int(datetime.datetime.fromisoformat(r["InvoiceDate"] + "Z").timestamp() * 1000)) for r in csv.DictReader(open("later.csv"))]
print(json.dumps({"events": [{"user_id": u, "item_id": i, "ts": ts, "kind": "purchase"} for u, i, ts in rows if u and ts > (time.time() - 8 * 86400) * 1000]}))
' | curl -fs localhost:8080/v1/events -d @-
bash weekly.sh
serves "a round without an export"
# The export has what customer 1042 bought above, at the time of the event.
bought=$(zcat "$(sed -n 's/^BUNDLE=\(.*\)\/bundle\/.*/\1/p' .env)/Shop.test.csv.gz" | sed -n 's/^1042,sku-25,1,\(.*\)...$/\1/p')
echo "4,sku-25,,1,$(date -u -d "@$bought" '+%F %T'),1042" >> later.csv
docker run --rm -v "$PWD:/data" "recserve/bundle:$tag" split later.csv later --for-sale new-for-sale.csv --timezone UTC
want=$(docker run --rm -v "$PWD:/data" "recserve/bundle:$tag" build later later/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365)
got=$(sed -n 's/^BUNDLE=.*\///p' .env)
[ "$want" = "$got" ] || { echo "from events weekly.sh builds $got, and from an export of the same orders it is $want" >&2; exit 1; }
docker compose restart gateway
curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz
serves "weekly.sh and a restart"
again=$(docker run --rm --network none -v "$PWD:/data" "recserve/bundle:$tag" build day1 again --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365)
[ "$again" = "$(ls day1/bundle)" ] || { echo "without a network the build gives $again" >&2; exit 1; }
mkdir -p model/day1
python3 "$root/tools/bundle/shop_fixture.py" model/day1
cp -r "$root/tools/bundle/fixtures/export" model/
newest=$(zcat model/day1/Shop.test.csv.gz | tail -n +2 | cut -d, -f4 | sort -n | sed -n 1p)
for vectors in "--encoder onnx" "--vectors-from export"; do
  # shellcheck disable=SC2086 # an option and its value
  docker run --rm --network none -v "$PWD/model:/data" "recserve/bundle:$tag" build day1 day1/bundle --category Shop $vectors --ranker --stream 14 --recency --retention 365 --cutoff "$newest"
done
(cd model && "$root/scripts/readme-check.sh" "$root/tools/bundle/README.md" 'Which bundle to serve')

# The public images of 0.4.0 serve a shop by its own page, with the .env that the page makes and nothing more. This tree's
# page moves it to these images, whose compose.yaml has each version in turn for its default as after the release, and back.
docker compose down -v
mkdir -p move versions/v0.4.0/deploy versions/v0.5.0 versions/v0.6.0 versions/v0.7.0
cp orders.csv for-sale.csv new-orders.csv new-for-sale.csv move/
for file in docs/RUNNING.md deploy/compose.yaml deploy/weekly.sh; do
  curl -fsSL --retry 5 --create-dirs -o "versions/v0.4.0/$file" "https://raw.githubusercontent.com/sHyanorn/recserve/v0.4.0/$file"
done
ln -s v0.4.0 versions/main # from which the page of 0.4.0 takes its compose.yaml
for version in 0.5.0 0.6.0 0.7.0; do
  cp -r "$root/deploy" "versions/v$version/"
  sed -i -E "s/:-0\.[0-9]+\.[0-9]+\}/:-$version}/" "versions/v$version/deploy/compose.yaml" "versions/v$version/deploy/weekly.sh"
done
for name in gateway ingest bundle; do
  docker tag "move/recserve-$name:0.4.0" "ghcr.io/shyanorn/recserve-$name:0.4.0"
  for version in 0.5.0 0.6.0 0.7.0; do docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$version"; done
done
export VERSIONS=$PWD/versions
cd move
old() { docker run --rm -v "$PWD:/data" ghcr.io/shyanorn/recserve-bundle:0.4.0 "$@"; }
runs() { # VERSION: of the gateway's image
  local image
  image=$(docker inspect -f '{{.Config.Image}}' "$(docker compose ps -q gateway)")
  [ "$image" = "ghcr.io/shyanorn/recserve-gateway:$1" ] || { echo "$image runs, and want $1" >&2; exit 1; }
}
old split orders.csv day1 --for-sale for-sale.csv
old build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365
"$root/scripts/readme-check.sh" "$VERSIONS/v0.4.0/docs/RUNNING.md" 'Kafka and Valkey in Docker' \
  '200 .coverage != null and .degraded == [] and (.items | length > 0)' \
  '202 .accepted == 1' \
  '200 .degraded == [] and .items[0].id == "sku-25" and .items[0].own'
serves "the start of 0.4.0"
runs 0.4.0
"$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'The new bundle and its gateway'
serves "the move to 0.5.0"
runs 0.5.0
"$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'With deploy/compose.yaml'
serves "the move to 0.6.0"
runs 0.6.0
"$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'A shop with deploy/compose.yaml'
serves "the move to 0.7.0"
runs 0.7.0
# A round of weekly.sh, which writes .env.before anew, and then the way back.
{ cat new-orders.csv && echo "4,sku-02,,1,$(date -u '+%F %T'),2001"; } > later.csv
bash weekly.sh later.csv --for-sale new-for-sale.csv
serves "a round after the move"
grep -qx TAG=0.7.0 .env.before
"$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'Back to 0.4.0'
serves "the way back to 0.4.0"
runs 0.4.0
status=$(curl -s -o /dev/null -w '%{http_code}' localhost:8080/v1/recommend -d '{"user_id":"1042","k":10,"own":"auto"}')
[ "$status" = 400 ] || { echo "0.4.0 answers \"own\":\"auto\" with $status, and docs/RUNNING.md says 400" >&2; exit 1; }
