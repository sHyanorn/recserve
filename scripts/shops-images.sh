#!/usr/bin/env bash
# Runs docs/SHOPS.md as it stands, for Shopify and for WooCommerce, with the
# images recserve/<name>:TAG under the names the page gives, on the exports of a
# made-up shop (tools/bundle/sample_shops.py). Customer 2001 must be known by the
# ID that the page's command makes of their address, and get ten products: by
# handle and without the insurance, or by number and without the draft.
# Nothing else may use ports 8080 and 8081.
# usage: scripts/shops-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/shops-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
for image in $(grep -oE 'ghcr\.io/shyanorn/recserve-[a-z]+:[0-9.]+' "$root/docs/SHOPS.md" | sort -u); do
  name=${image#*/recserve-}
  docker tag "recserve/${name%:*}:$tag" "$image"
done
dir=$(mktemp -d)
trap 'rm -r "$dir"' EXIT
python3 "$root/tools/bundle/sample_shops.py" "$dir"
known='200 .coverage != null and .degraded == [] and (.items | length) == 10 and all(.items[].id;'
for shop in 'Shopify|shopify|startswith("thing-"))' 'WooCommerce|woocommerce|tonumber | . >= 100 and . <= 130 and . != 105)'; do
  IFS='|' read -r section name ids <<< "$shop"
  (cd "$dir/$name" && "$root/scripts/readme-check.sh" "$root/docs/SHOPS.md" "$section" &&
    "$root/scripts/readme-check.sh" "$root/docs/SHOPS.md" 'Build, serve and ask' "$known $ids")
done
