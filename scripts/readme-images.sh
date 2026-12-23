#!/usr/bin/env bash
# Runs README.md's Your own data as it stands, with the images recserve/<name>:TAG
# under the names README.md gives, on two exports of a made-up shop
# (tools/bundle/sample_orders.py). Customer 1042, whose one order is the first
# export's newest, must be known and not get the items they had, a stranger
# must not be known, and the excluded items must stay out. The next export
# holds a week more: loading its 604 events and the swap give no warning, and
# customer 1043, who is new in it, must be known. Built again without a
# network, the first bundle must come out the same.
# usage: scripts/readme-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/readme-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
for image in $(grep -oE 'ghcr\.io/shyanorn/recserve-[a-z]+:[0-9.]+' "$root/README.md" | sort -u); do
  name=${image#*recserve-}
  docker tag "recserve/${name%:*}:$tag" "$image"
done
dir=$(mktemp -d)
trap 'rm -r "$dir"' EXIT
chmod 755 "$dir" # mktemp makes it 0700, and the gateway reads it as another user
python3 "$root/tools/bundle/sample_orders.py" "$dir"
cd "$dir"
"$root/scripts/readme-check.sh" "$root/README.md" 'Your own data' \
  '200 .coverage != null and .degraded == [] and (.items | length > 0) and all(.items[].id; . != "sku-07" and . != "sku-12" and (startswith("old-") | not))' \
  '200 .coverage == null and .degraded == [] and (.items | length > 0)' \
  '202 .accepted == 1' \
  '200 .coverage != null and (.items | length > 0) and all(.items[].id; . != "sku-12" and . != "sku-31")' \
  '200 .events == 604' \
  '200 .warning == null and .missing_items == 0' \
  '200 .coverage != null and .degraded == [] and (.items | length > 0) and all(.items[].id; . != "sku-21")'
again=$(docker run --rm --network none -v "$PWD:/data" "recserve/bundle:$tag" build day1 again --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365)
[ "$again" = "$(ls day1/bundle)" ] || { echo "without a network the build gives $again" >&2; exit 1; }
