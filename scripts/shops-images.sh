#!/usr/bin/env bash
# Runs docs/SHOPS.md as it stands, for Shopify and for WooCommerce, with the
# images recserve/<name>:TAG under the names the page gives, on two exports of a
# made-up shop, a week apart (tools/bundle/sample_shops.py). Customer 2001 must be
# known by the ID that the page's command makes of their address, and get ten
# products: by handle and without the insurance, or by number and without the
# draft. After the page's week.sh and a docker restart the gateway must serve the
# bundle that .env names, and know customer 1043, who is new in the second export.
# Then the shop deletes 8 of its 31 products: week.sh stops, and goes through with
# --whole-list on its two lines. Last, both shops start on the public images of
# 0.5.0 and of 0.6.0 by the page of each, move to these by docs/RUNNING.md, with
# the week.sh that they had for the round, and go back.
# Nothing else may use ports 8080 and 8081.
# usage: scripts/shops-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/shops-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed -n 's/^echo "TAG=\(.*\)" > .env$/\1/p' "$root/docs/SHOPS.md")
next=$(sed -n 's/^## From 0\.6\.0 to //p' "$root/docs/RUNNING.md") # the version that these images will have
for name in gateway bundle; do
  for here in "$version" "$next"; do docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$here"; done
done
dir=$(mktemp -d)
cleanup() {
  status=$?
  for compose in "$dir"/*/*/compose.yaml; do
    [ $status = 0 ] || docker compose -f "$compose" logs --no-color --tail 50
    docker compose -f "$compose" down
  done
  rm -r "$dir"
}
trap cleanup EXIT
fail() { echo "docs/SHOPS.md, $section${old:+ from $old}: $*" >&2; exit 1; }
blocks() { awk -v kind="$1" '$0 == "```" { on = 0 } on { print } $0 == "```" kind { on = 1 }' "$page"; }
export VERSIONS=$dir/versions
mkdir "$dir/new" "$VERSIONS"
for here in "$version" "$next"; do ln -sfn "$root" "$VERSIONS/v$here"; done
python3 "$root/tools/bundle/sample_shops.py" "$dir/new"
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
  [ "$(docker compose ps --format '{{.Image}}')" = "ghcr.io/shyanorn/recserve-gateway:$1" ] || fail "after $2 the shop runs $(docker compose ps --format '{{.Image}}')"
  [[ $(curl -fs localhost:8080/metrics) = *"model_version=\"${bundle##*/}\""* ]] || fail "after $2 the gateway does not serve $bundle"
}
knows_1043() { curl -fs localhost:8080/v1/recommend -d "{\"user_id\":\"$(printf jane1043@example.com | sha256sum | cut -c1-64)\",\"k\":10}" | jq -e '.coverage != null' || fail "customer 1043 is not known"; }
shops=('Shopify|shopify|startswith("thing-"))' 'WooCommerce|woocommerce|tonumber | . >= 100 and . <= 130 and . != 105)')
old=
for shop in "${shops[@]}"; do
  IFS='|' read -r section name ids <<< "$shop"
  start "$dir/new" "$root/docs/SHOPS.md"
  # The category Toys has the things with an even number in both shops.
  "$root/scripts/readme-check.sh" "$page" 'The page of a category' '200 .coverage != null and .degraded == [] and (.items | length) > 5 and all(.items[].id; ltrimstr("thing-") | tonumber % 2 == 0)'
  bash week.sh
  docker restart "$(docker compose ps -q gateway)"
  serves "$version" "a round and a restart"
  [[ $bundle = week-* ]] || fail "week.sh leaves $bundle in .env"
  knows_1043
  sed -i '/,thing-0[0-7],/d; /^10[0-7],/d' products_export.csv wc-product-export.csv 2> /dev/null || true
  if bash week.sh; then fail "a list without 8 of the 31 products went through"; fi
  sed -i 's/ --without\| --for-sale/ --whole-list&/' week.sh
  bash week.sh
  gone=$(sed -n 's/^BUNDLE=//p' .env)
  [ "$gone" != "$bundle" ] && ! grep -qxE '(thing-|1)0[0-7]' "$gone/items.ids" || fail "$gone is served, and want a new bundle without the products deleted"
  docker compose down
done

moves=$dir/RUNNING.md
for old in 0.5.0 0.6.0; do
  sed "s/0\.6\.0/$old/g; s/^bash weekly\.sh new-orders\.csv .*/bash week.sh/" "$root/docs/RUNNING.md" > "$moves" # as the page says for 0.5.0 and for a week.sh
  for name in gateway bundle; do docker pull -q "ghcr.io/shyanorn/recserve-$name:$old"; done # the page's version was these images until here
  rm -f "$VERSIONS/v$old"
  for file in docs/SHOPS.md deploy/weekly.sh tools/bundle/sample_shops.py tools/bundle/sample_orders.py; do
    curl -fsSL --retry 5 --create-dirs -o "$VERSIONS/v$old/$file" "https://raw.githubusercontent.com/sHyanorn/recserve/v$old/$file"
  done
  mkdir "$dir/$old"
  python3 "$VERSIONS/v$old/tools/bundle/sample_shops.py" "$dir/$old"
  for shop in "${shops[@]}"; do
    IFS='|' read -r section name ids <<< "$shop"
    start "$dir/$old" "$VERSIONS/v$old/docs/SHOPS.md"
    serves $old "the start"
    first=$bundle
    if [ "$name" = shopify ]; then eval "$(grep -oE "sed -i '[^']*recserve-bundle:$next/' week\.sh" "$moves")"; fi
    if "$root/scripts/readme-check.sh" "$moves" 'By one round'; then
      [ $old = 0.6.0 ] || fail "the old gateway takes the new bundle, and docs/RUNNING.md says that it does not"
    else
      [ $old = 0.5.0 ] || fail "the round that moves the shop failed"
      "$root/scripts/readme-check.sh" "$moves" 'From 0.5.0'
    fi
    serves "$next" "the move"
    [ "$bundle" != "$first" ] && ! grep -F ":$old" week.sh || fail "week.sh is still that of $old, or leaves $bundle in .env"
    knows_1043
    "$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" "Back to $old"
    serves $old "the way back"
    [ $old != 0.5.0 ] || [ "$bundle" = "$first" ] || fail "the way back serves $bundle, and want $first"
    knows_1043
    docker compose down
  done
done
