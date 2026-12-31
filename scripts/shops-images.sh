#!/usr/bin/env bash
# Runs docs/SHOPS.md as it stands, for Shopify and for WooCommerce, with the
# images recserve/<name>:TAG under the names the page gives, on two exports of a
# made-up shop, a week apart (tools/bundle/sample_shops.py). Customer 2001 must be
# known by the ID that the page's command makes of their address, and get ten
# products: by handle and without the insurance, or by number and without the
# draft. After the page's week.sh and a docker restart the gateway must serve the
# bundle that .env names, and know customer 1043, who is new in the second export.
# The file for the e-mails must then hold for each contact what the gateway answers,
# and nobody but its owner may read it.
# For Shopify that is with the compose.yaml of docs/SHELF-SHOPIFY.md, whose Caddy, here for
# localhost at port 8443, since 443 is taken on some of GitHub's machines, and with a
# certificate of its own, must give a browser the shelf before the round and after it,
# for purchases signed with that page's key and no others, and nothing else of the
# gateway.
# Then the shop deletes 8 of its 31 products: week.sh stops, and goes through with
# --whole-list on its two lines, and takes the compose.yaml with Kafka and Valkey,
# with which it must serve the bundle that it had. Last, both shops start on the
# public images of 0.5.0 and of 0.6.0 by the page of each, move to these, as 0.7.0,
# by docs/RUNNING.md, with the week.sh that they had for the round, and go back.
# Nothing else may use compose's ports or 8443.
# usage: scripts/shops-images.sh TAG
set -euo pipefail
tag=${1:?usage: scripts/shops-images.sh TAG}
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed -n 's/^echo "TAG=\(.*\)" > .env$/\1/p' "$root/docs/SHOPS.md")
for name in gateway ingest bundle; do
  for here in "$version" 0.7.0; do docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$here"; done
done
dir=$(mktemp -d)
cleanup() {
  status=$?
  for compose in "$dir"/*/*/compose.yaml; do
    [ $status = 0 ] || docker compose -f "$compose" logs --no-color --tail 50
    docker compose -f "$compose" down -v
  done
  rm -r "$dir"
}
trap cleanup EXIT
fail() { echo "docs/SHOPS.md, $section${old:+ from $old}: $*" >&2; exit 1; }
blocks() { awk -v kind="$1" '$0 == "```" { on = 0 } on { print } $0 == "```" kind { on = 1 }' "$page"; }
export VERSIONS=$dir/versions
mkdir "$dir/new" "$VERSIONS"
for here in "$version" 0.7.0; do ln -sfn "$root" "$VERSIONS/v$here"; done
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
  [ "$(docker compose ps --format '{{.Image}}' gateway)" = "ghcr.io/shyanorn/recserve-gateway:$1" ] || fail "after $2 the shop runs $(docker compose ps --format '{{.Image}}' gateway)"
  [[ $(curl -fs localhost:8080/metrics) = *"model_version=\"${bundle##*/}\""* ]] || fail "after $2 the gateway does not serve $bundle"
}
knows_1043() { curl -fs localhost:8080/v1/recommend -d "{\"user_id\":\"$(printf jane1043@example.com | sha256sum | cut -c1-64)\",\"k\":10}" | jq -e '.coverage != null' || fail "customer 1043 is not known"; }
shelf() { # WHEN: a browser gets twenty handles, chosen by what was bought if that is signed, and none of the gateway's other routes
  bought=" thing-07:$(date +%s)"
  signature=$(printf %s "$bought" | openssl dgst -sha256 -hmac "$(sudo cat shelf.key)" -r | cut -c1-64)
  ask() { curl -fsk --retry 60 --retry-delay 1 --retry-all-errors https://localhost:8443/v1/shelf -d "$1"; }
  nobodys=$(ask '{}')
  signed=$(ask "{\"bought\":\"$bought\",\"signature\":\"$signature\"}")
  jq -e '(.items | length) == 20 and all(.items[]; startswith("thing-") and . != "thing-07") and (keys == ["items"])' <<< "$signed" || fail "no shelf $1: $signed"
  [ "$signed" != "$nobodys" ] || fail "the shelf does not take what the shop signed $1"
  [ "$(ask "{\"bought\":\"$bought\",\"signature\":\"${signature//[0-7]/8}\"}")" = "$nobodys" ] || fail "the shelf takes another signature $1"
  curl -s localhost:8080/metrics | grep '^recserve_shelf.*verified.* 1$' || fail "the signature is not counted $1"
  for route in v1/recommend v1/events v1/admin/swap metrics; do
    [ "$(curl -sk -o /dev/null -w '%{http_code}' "https://localhost:8443/$route" -d '{"user_id":"u","k":1}')" = 404 ] || fail "$route faces the internet $1"
  done
}
mails() { # the page's command, and its file beside the gateway's answers, without the one thing that has no picture
  sed "s/products_export.csv/$1/" "$page" > "$dir/mails.md"
  "$root/scripts/readme-check.sh" "$dir/mails.md" 'Lists in your e-mails'
  [ "$(stat -c '%a %u' mail.csv)" = "600 $(id -u)" ] || fail "mail.csv is $(stat -c '%A of %U' mail.csv)"
  python3 - "$2" << 'CHECK' || fail "mail.csv is not what the gateway answers"
import csv, hashlib, json, sys, urllib.request
rows = list(csv.reader(open("mail.csv", newline="")))[1:]
for address, kind, *cells in rows:
    ask = {"user_id": hashlib.sha256(address.lower().encode()).hexdigest(), "k": 4, "exclude": [sys.argv[1]]}
    page = json.load(urllib.request.urlopen("http://localhost:8080/v1/recommend", json.dumps(ask).encode()))
    assert cells[::4] == [i["id"] for i in page["items"]] and kind == ("own" if page["coverage"] else "bestsellers") and all(cells), (address, kind, cells, page)
assert len(rows) == 80 and {kind for _, kind, *_ in rows} == {"own", "bestsellers"}, rows
CHECK
}
shops=('Shopify|shopify|startswith("thing-"))' 'WooCommerce|woocommerce|tonumber | . >= 100 and . <= 130 and . != 105)')
old=
for shop in "${shops[@]}"; do
  IFS='|' read -r section name ids <<< "$shop"
  start "$dir/new" "$root/docs/SHOPS.md"
  # The category Toys has the things with an even number in both shops.
  "$root/scripts/readme-check.sh" "$page" 'The page of a category' '200 .coverage != null and .degraded == [] and (.items | length) > 5 and all(.items[].id; ltrimstr("thing-") | tonumber % 2 == 0)'
  if [ "$name" = shopify ]; then
    "$root/scripts/readme-check.sh" "$root/docs/SHELF-SHOPIFY.md" 'Open the gateway to browsers'
    page=$root/docs/SHELF-SHOPIFY.md blocks yaml | sed 's/shelf\.example\.com/localhost/; s/"80:80", "443:443"/"8443:443"/' > compose.yaml
    sudo ss -ltnp 'sport = :443'
    docker compose up -d
    shelf "before a round"
  fi
  bash week.sh
  docker restart "$(docker compose ps -q gateway)"
  serves "$version" "a round and a restart"
  [[ $bundle = week-* ]] || fail "week.sh leaves $bundle in .env"
  knows_1043
  if [ "$name" = shopify ]; then mails products_export.csv thing-09; else mails wc-product-export.csv 109; fi
  if [ "$name" = shopify ]; then shelf "after a round"; fi
  sed -i '/,thing-0[0-7],/d; /^10[0-7],/d' products_export.csv wc-product-export.csv 2> /dev/null || true
  if bash week.sh; then fail "a list without 8 of the 31 products went through"; fi
  sed -i 's/ --without\| --for-sale/ --whole-list&/' week.sh
  bash week.sh
  gone=$(sed -n 's/^BUNDLE=//p' .env)
  [ "$gone" != "$bundle" ] && ! grep -qxE '(thing-|1)0[0-7]' "$gone/items.ids" || fail "$gone is served, and want a new bundle without the products deleted"
  # The way to Kafka and Valkey, which needs none of the shop's files but .env.
  "$root/scripts/readme-check.sh" "$page" 'Three weeks of four without an export'
  [[ $(curl -fs localhost:8080/metrics) = *"model_version=\"${gone##*/}\""* && $(docker compose ps --services | sort | xargs) = "gateway ingest kafka valkey" ]] ||
    fail "with Kafka the shop does not serve $gone, or runs $(docker compose ps --services | xargs)"
  docker compose down -v
done

moves=$dir/RUNNING.md
sed 's/^bash weekly\.sh new-orders\.csv .*/bash week.sh/' "$root/docs/RUNNING.md" > "$moves"
for old in 0.5.0 0.6.0; do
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
    if [ $old = 0.5.0 ]; then "$root/scripts/readme-check.sh" "$moves" 'From 0.5.0 to 0.7.0'; fi
    if [ "$name" = shopify ]; then eval "$(grep -oE "sed -i '[^']*recserve-bundle[^']*:0\.7\.0/' week\.sh" "$moves")"; fi
    if "$root/scripts/readme-check.sh" "$moves" "By the week's round"; then
      [ $old = 0.6.0 ] || fail "the old gateway takes the new bundle, and docs/RUNNING.md says that it does not"
    else
      [ $old = 0.5.0 ] || fail "the round that moves the shop failed"
      "$root/scripts/readme-check.sh" "$moves" 'From 0.5.0'
    fi
    serves 0.7.0 "the move"
    [ "$bundle" != "$first" ] && ! grep -F ":$old" week.sh || fail "week.sh is still that of $old, or leaves $bundle in .env"
    knows_1043
    "$root/scripts/readme-check.sh" "$root/docs/RUNNING.md" "Back to $old"
    serves $old "the way back"
    [ $old != 0.5.0 ] || [ "$bundle" = "$first" ] || fail "the way back serves $bundle, and want $first"
    knows_1043
    docker compose down
  done
done
