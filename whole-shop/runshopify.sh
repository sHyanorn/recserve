#!/usr/bin/env bash
# A Shopify shop of N customers by docs/SHOPS.md and docs/SHELF-SHOPIFY.md, word for word, which keeps products out behind --without: its start and
# two rounds, each with the shelves that a browser gets for purchases signed as the theme signs them. It needs sudo. usage: runshopify.sh N TAG
set -euo pipefail
sim=$(cd "$(dirname "$0")" && pwd); root=${ROOT:-/home/user/recserve} n=$1 tag=$2; page=$root/docs/SHOPS.md shelf=$root/docs/SHELF-SHOPIFY.md
version=$(sed -n 's/^echo "TAG=\(.*\)" > .env$/\1/p' "$page")
for name in gateway bundle; do docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$version"; done
export VERSIONS=$sim/versions; rm -rf "$VERSIONS"; mkdir "$VERSIONS"; ln -s "$root" "$VERSIONS/v$version"
d=$sim/s$n; [ ! -f "$d/compose.yaml" ] || (cd "$d" && docker compose down -v); rm -rf "$d"; mkdir "$d"; cd "$d"
step() { python3 "$sim/stepshopify.py" "$n" "$d" "$@"; }
blocks() { awk -v kind="$1" '$0 == "```" { on = 0 } on { print } $0 == "```" kind { on = 1 }' "$2"; }
step init
step export 10
sed "s/--without parcel-protection/--without $(cat private)/; s/jane2001@example.com/jane7@example.com/" "$page" > page.md
"$root/scripts/readme-check.sh" page.md Shopify
blocks yaml page.md > compose.yaml
"$root/scripts/readme-check.sh" page.md 'Build, serve and ask' '200 (.items | length) == 10'
"$root/scripts/readme-check.sh" page.md 'Each week'
blocks sh page.md | sed "s#/srv/shop#$PWD#" | sed -n 1,5p > week.sh
"$root/scripts/readme-check.sh" "$shelf" 'Open the gateway to browsers'
blocks yaml "$shelf" | sed 's/shelf\.example\.com/localhost/' > compose.yaml
docker compose up -d
sleep 4
step check start 10
for days in 3 '0 new'; do
  step export $days
  bash week.sh > "week-${days%% *}.log" 2>&1 || { tail -5 "week-${days%% *}.log"; exit 1; }
  sleep 2
  step check 'a round' $days
done
docker compose down -v
