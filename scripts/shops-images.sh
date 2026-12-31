#!/usr/bin/env bash
# Runs docs/SHOPS.md as it stands, for Shopify and for WooCommerce, with the
# images recserve/<name>:TAG under the names the page gives, on two exports of a
# made-up shop, a week apart (tools/bundle/sample_shops.py). Customer 2001 must be
# known by the ID that the page's command makes of their address, and get ten
# products: by handle and without the insurance, or by number and without the
# draft. After the page's week.sh and a docker restart the gateway must serve the
# bundle that .env names, and know customer 1043, who is new in the second export.
# For Shopify that is with the compose.yaml of docs/SHELF-SHOPIFY.md, whose Caddy, here for
# localhost and with a certificate of its own, must give a browser the shelf before
# the round and after it, for purchases signed with that page's key and no others,
# and nothing else of the gateway.
# Then the shop deletes 8 of its 31 products: week.sh stops, and goes through with
# --whole-list on its two lines. Last, both shops start on the public images of
# 0.5.0 by the page of 0.5.0, move to these by docs/RUNNING.md, do a round with the
# week.sh that they had, and go back.
# Nothing else may use ports 80, 443, 8080 and 8081.
# usage: scripts/shops-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/shops-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed -n 's/^echo "TAG=\(.*\)" > .env$/\1/p' "$root/docs/SHOPS.md")
for name in gateway bundle; do
  docker pull -q "ghcr.io/shyanorn/recserve-$name:0.5.0"
  docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$version"
done
dir=$(mktemp -d)
cleanup() {
  status=$?
  for compose in "$dir"/{new,old}/*/compose.yaml; do
    [ $status = 0 ] || docker compose -f "$compose" logs --no-color --tail 50
    docker compose -f "$compose" down -v
  done
  rm -r "$dir"
}
trap cleanup EXIT
fail() { echo "docs/SHOPS.md, $section${old:+ from 0.5.0}: $*" >&2; exit 1; }
blocks() { awk -v kind="$1" '$0 == "```" { on = 0 } on { print } $0 == "```" kind { on = 1 }' "$page"; }
export VERSIONS=$dir/versions
mkdir "$dir/new" "$dir/old" "$VERSIONS"
ln -s "$root" "$VERSIONS/v$version"
for file in docs/SHOPS.md deploy/weekly.sh tools/bundle/sample_shops.py tools/bundle/sample_orders.py; do
  curl -fsSL --retry 5 --create-dirs -o "$VERSIONS/v0.5.0/$file" "https://raw.githubusercontent.com/sHyanorn/recserve/v0.5.0/$file"
done
python3 "$root/tools/bundle/sample_shops.py" "$dir/new"
python3 "$VERSIONS/v0.5.0/tools/bundle/sample_shops.py" "$dir/old"
known='200 .coverage != null and .degraded == [] and (.items | length) == 10 and all(.items[].id;'
start() { # DIR PAGE: the shop does all of PAGE, and its new exports are there for the first round
  cd "$1/$name"
  page=$2
  "$root/scripts/readme-check.sh" "$page" "$section"
  blocks yaml > compose.yaml
  "$root/scripts/readme-check.sh" "$page" 'Build, serve and ask' "$known $ids"
  "$root/scripts/readme-check.sh" "$page" 'Each week'
  # What WooCommerce has takes the place of the last three of Shopify's five lines.
  blocks sh | sed "s#/srv/shop#$PWD#" | if [ "$name" = shopify ]; then sed -n 1,5p; else sed '3,5d'; fi > week.sh
  mv next/* .
}
serves() { # VERSION WHAT: the gateway of VERSION, and nothing else, serves the bundle that .env names, after WHAT
  curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz
  bundle=$(sed -n 's/^BUNDLE=//p' .env)
  [ "$(docker compose ps --format '{{.Image}}' gateway)" = "ghcr.io/shyanorn/recserve-gateway:$1" ] || fail "after $2 the shop runs $(docker compose ps --format '{{.Image}}' gateway)"
  [[ $(curl -fs localhost:8080/metrics) = *"model_version=\"${bundle##*/}\""* ]] || fail "after $2 the gateway does not serve $bundle"
}
knows_1043() { curl -fs localhost:8080/v1/recommend -d "{\"user_id\":\"$(printf jane1043@example.com | sha256sum | cut -c1-64)\",\"k\":10}" | jq -e '.coverage != null' || fail "customer 1043 is not known"; }
shelf() { # WHEN: a browser gets twenty handles, chosen by what was bought if that is signed, and none of the gateway's other routes
  bought=" thing-07:$(date +%s)"
  signature=$(printf %s "$bought" | openssl dgst -sha256 -hmac "$(sudo cat shelf.key)" -r | cut -c1-64)
  ask() { curl -fsk --retry 60 --retry-delay 1 --retry-all-errors https://localhost/v1/shelf -d "$1"; }
  nobodys=$(ask '{}')
  signed=$(ask "{\"bought\":\"$bought\",\"signature\":\"$signature\"}")
  jq -e '(.items | length) == 20 and all(.items[]; startswith("thing-") and . != "thing-07") and (keys == ["items"])' <<< "$signed" || fail "no shelf $1: $signed"
  [ "$signed" != "$nobodys" ] || fail "the shelf does not take what the shop signed $1"
  [ "$(ask "{\"bought\":\"$bought\",\"signature\":\"${signature//[0-7]/8}\"}")" = "$nobodys" ] || fail "the shelf takes another signature $1"
  curl -s localhost:8080/metrics | grep '^recserve_shelf.*verified.* 1$' || fail "the signature is not counted $1"
  for route in v1/recommend v1/events v1/admin/swap metrics; do
    [ "$(curl -sk -o /dev/null -w '%{http_code}' "https://localhost/$route" -d '{"user_id":"u","k":1}')" = 404 ] || fail "$route faces the internet $1"
  done
}
for shop in 'Shopify|shopify|startswith("thing-"))' 'WooCommerce|woocommerce|tonumber | . >= 100 and . <= 130 and . != 105)'; do
  IFS='|' read -r section name ids <<< "$shop"
  old=
  start "$dir/new" "$root/docs/SHOPS.md"
  # The category Toys has the things with an even number in both shops.
  "$root/scripts/readme-check.sh" "$page" 'The page of a category' '200 .coverage != null and .degraded == [] and (.items | length) > 5 and all(.items[].id; ltrimstr("thing-") | tonumber % 2 == 0)'
  if [ "$name" = shopify ]; then
    "$root/scripts/readme-check.sh" "$root/docs/SHELF-SHOPIFY.md" 'Open the gateway to browsers'
    page=$root/docs/SHELF-SHOPIFY.md blocks yaml | sed 's/shelf\.example\.com/localhost/' > compose.yaml
    docker compose up -d
    shelf "before a round"
  fi
  bash week.sh
  docker restart "$(docker compose ps -q gateway)"
  serves "$version" "a round and a restart"
  [[ $bundle = week-* ]] || fail "week.sh leaves $bundle in .env"
  knows_1043
  if [ "$name" = shopify ]; then shelf "after a round"; fi
  sed -i '/,thing-0[0-7],/d; /^10[0-7],/d' products_export.csv wc-product-export.csv 2> /dev/null || true
  if bash week.sh; then fail "a list without 8 of the 31 products went through"; fi
  sed -i 's/ --without\| --for-sale/ --whole-list&/' week.sh
  bash week.sh
  gone=$(sed -n 's/^BUNDLE=//p' .env)
  [ "$gone" != "$bundle" ] && ! grep -qxE '(thing-|1)0[0-7]' "$gone/items.ids" || fail "$gone is served, and want a new bundle without the products deleted"
  docker compose down

  old=yes
  start "$dir/old" "$VERSIONS/v0.5.0/docs/SHOPS.md"
  serves 0.5.0 "the start"
  first=$bundle
  "$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'With the compose.yaml of SHOPS.md'
  serves 0.6.0 "the move"
  bash week.sh
  serves 0.6.0 "a round"
  [ "$bundle" != "$first" ] && ! grep -F :0.5.0 week.sh || fail "week.sh is still that of 0.5.0, or leaves $bundle in .env"
  knows_1043
  "$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" 'Back to 0.5.0'
  serves 0.5.0 "the way back"
  [ "$bundle" = "$first" ] || fail "the way back serves $bundle, and want $first"
  knows_1043
  docker compose down
done
