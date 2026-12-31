#!/usr/bin/env bash
# A WooCommerce shop of N customers by docs/SHOPS.md, word for word, which keeps products out by the page's line: a round with an export, the way to
# Kafka, two rounds without an export and one with one; or with list, after the first, one with the list of the products alone and one with nothing.
# usage: run.sh N TAG [list]    TAG is that of the images recserve/<name>, dev or before
set -euo pipefail
sim=$(cd "$(dirname "$0")" && pwd); root=${ROOT:-/home/user/recserve} n=$1 tag=$2; page=$root/docs/SHOPS.md
version=$(sed -n 's/^echo "TAG=\(.*\)" > .env$/\1/p' "$page")
for name in gateway ingest bundle; do docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:$version"; done
export VERSIONS=$sim/versions; rm -rf "$VERSIONS"; mkdir "$VERSIONS"; ln -s "$root" "$VERSIONS/v$version"
d=$sim/w$n; [ ! -f "$d/compose.yaml" ] || (cd "$d" && docker compose down -v); rm -rf "$d"; mkdir "$d"; cd "$d"
step() { python3 "$sim/step.py" "$n" "$d" "$@"; }
section() { "$root/scripts/readme-check.sh" page.md "$@"; }
blocks() { awk -v kind="$1" '$0 == "```" { on = 0 } on { print } $0 == "```" kind { on = 1 }' page.md; }
round() { "${@:2}" > "$1.log" 2>&1 || { tail -5 "$1.log"; exit 1; }; }
step init
step export 21
line=$(sed -n "s/^  \(awk -F, -v private='108 112' .*\)$/\1/p" "$page" | sed "s/108 112/$(cat private)/")
eval "$line"
sed 's/--for-sale wc-product-export.csv --timezone Europe\/Berlin/--for-sale for-sale.csv --timezone UTC/; s/jane2001@example.com/jane7@example.com/' "$page" > page.md
section WooCommerce
blocks yaml > compose.yaml
section 'Build, serve and ask' '200 (.items | length) == 10'
step check start 21
section 'Each week'
{ blocks sh | sed "s#/srv/shop#$PWD#; 3,5d" | grep -v 'bash weekly.sh'; echo "$line"; echo 'bash weekly.sh orders.csv --for-sale for-sale.csv --timezone UTC'; } > week.sh
section 'Three weeks of four without an export'
step send 28 10
step export 10
round week1 bash week.sh
step check 'a round with an export' 10
if [ "${3-}" = list ]; then
  step send 10 0
  step list
  command=$(sed -n 's/^`\(bash <(sed .*week.sh)\)`$/\1/p' "$page")
  round list eval "$command"
  step check 'the list alone' 10 0 new
  round after bash weekly.sh
  step check 'nothing after it' 10 0 new
else
  step send 10 4
  round week2 bash weekly.sh
  step check 'without an export' 10 4
  step send 4 0
  round week3 bash weekly.sh
  step check 'and again' 10 0
  step export 0 new
  round week4 bash week.sh
  step check 'an export with a new list' 0 new
fi
docker compose down -v
