#!/usr/bin/env bash
# Runs docs/SHOPS.md as it stands, for Shopify and for WooCommerce, with the
# images recserve/<name>:TAG under the names the page gives, on two exports of a
# made-up shop, a week apart (tools/bundle/sample_shops.py). Customer 2001 must be
# known by the ID that the page's command makes of their address, and get ten
# products: by handle and without the insurance, or by number and without the
# draft. After the page's week.sh and a docker restart the gateway must serve the
# bundle that .env names, and know customer 1043, who is new in the second export.
# Then the shop deletes 8 of its 31 products: week.sh stops, and goes through with
# --whole-list on its two lines. Before that round the shop moves from 0.5.0 to
# 0.6.0 and on to 0.7.0 by docs/RUNNING.md, and must run the gateway of each and
# nothing else. All versions are this tree's images. Last it takes the
# compose.yaml with Kafka and Valkey, and must serve the bundle that it had.
# Nothing else may use compose's ports.
# usage: scripts/shops-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/shops-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
page=$root/docs/SHOPS.md
for name in gateway ingest bundle; do
  for version in "$(sed -n 's/^echo "TAG=\(.*\)" > .env$/\1/p' "$page")" 0.5.0 0.6.0 0.7.0; do
    docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$version"
  done
done
dir=$(mktemp -d)
cleanup() {
  status=$?
  for compose in "$dir"/*/compose.yaml; do
    [ $status = 0 ] || docker compose -f "$compose" logs --no-color --tail 50
    docker compose -f "$compose" down -v
  done
  rm -r "$dir"
}
trap cleanup EXIT
fail() { echo "docs/SHOPS.md, $section: $*" >&2; exit 1; }
blocks() { awk -v kind="$1" '$0 == "```" { on = 0 } on { print } $0 == "```" kind { on = 1 }' "$page"; }
python3 "$root/tools/bundle/sample_shops.py" "$dir"
known='200 .coverage != null and .degraded == [] and (.items | length) == 10 and all(.items[].id;'
for shop in 'Shopify|shopify|startswith("thing-"))' 'WooCommerce|woocommerce|tonumber | . >= 100 and . <= 130 and . != 105)'; do
  IFS='|' read -r section name ids <<< "$shop"
  cd "$dir/$name"
  "$root/scripts/readme-check.sh" "$page" "$section"
  blocks yaml > compose.yaml
  "$root/scripts/readme-check.sh" "$page" 'Build, serve and ask' "$known $ids"
  # The category Toys has the things with an even number in both shops.
  "$root/scripts/readme-check.sh" "$page" 'The page of a category' '200 .coverage != null and .degraded == [] and (.items | length) > 5 and all(.items[].id; ltrimstr("thing-") | tonumber % 2 == 0)'
  "$root/scripts/readme-check.sh" "$page" 'Each week'
  # WooCommerce's line takes the place of the last three of Shopify's five.
  blocks sh | sed "s#/srv/shop#$PWD#" | if [ "$name" = shopify ]; then sed -n 1,5p; else sed -n '1,2p;6p'; fi > week.sh
  mv next/* .
  bash week.sh
  docker restart "$(docker compose ps -q gateway)"
  curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz
  bundle=$(sed -n 's/^BUNDLE=//p' .env)
  [[ $bundle = week-* && $(curl -fs localhost:8080/metrics) = *"model_version=\"${bundle##*/}\""* ]] || fail "after a restart the gateway does not serve $bundle"
  curl -fs localhost:8080/v1/recommend -d "{\"user_id\":\"$(printf jane1043@example.com | sha256sum | cut -c1-64)\",\"k\":10}" | jq -e '.coverage != null' || fail "customer 1043 is not known"
  sed -i '/,thing-0[0-7],/d; /^10[0-7],/d' products_export.csv wc-product-export.csv 2> /dev/null || true
  if bash week.sh; then fail "a list without 8 of the 31 products went through"; fi
  sed -i 's/ --without\| --for-sale/ --whole-list&/; s/\(recserve-bundle\):[0-9.]*/\1:0.5.0/' week.sh
  sed -i 's/^TAG=.*/TAG=0.5.0/' .env
  docker compose up -d
  for way in '0.6.0|With the compose.yaml of SHOPS.md' '0.7.0|A shop with the compose.yaml of SHOPS.md'; do
    version=${way%|*}
    "$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" "${way#*|}"
    [ "$(docker compose ps --format '{{.Image}}')" = "ghcr.io/shyanorn/recserve-gateway:$version" ] && ! grep recserve-bundle: week.sh | grep -vF ":$version " ||
      fail "after docs/RUNNING.md's way to $version the shop runs $(docker compose ps --format '{{.Image}}')"
  done
  bash week.sh
  gone=$(sed -n 's/^BUNDLE=//p' .env)
  [ "$gone" != "$bundle" ] && ! grep -qxE '(thing-|1)0[0-7]' "$gone/items.ids" || fail "$gone is served, and want a new bundle without the products deleted"
  # The way to Kafka and Valkey, which needs none of the shop's files but .env.
  "$root/scripts/readme-check.sh" "$page" 'Three weeks of four without an export'
  [[ $(curl -fs localhost:8080/metrics) = *"model_version=\"${gone##*/}\""* && $(docker compose ps --services | sort | xargs) = "gateway ingest kafka valkey" ]] ||
    fail "with Kafka the shop does not serve $gone, or runs $(docker compose ps --services | xargs)"
  docker compose down -v
done
