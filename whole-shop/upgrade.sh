#!/usr/bin/env bash
# A WooCommerce shop of 200 customers with Kafka on the public images of OLD moves to 0.7.0 by docs/RUNNING.md, does its rounds, takes one back by
# .env.before and goes back to OLD, and after each step the products kept out are counted. usage: upgrade.sh OLD TAG    OLD is 0.5.0 or 0.6.0
set -euo pipefail
sim=$(cd "$(dirname "$0")" && pwd); root=${ROOT:-/home/user/recserve} old=$1 tag=$2 n=200; page=$root/docs/RUNNING.md
for name in gateway ingest bundle; do docker tag "recserve/$name:$tag" "ghcr.io/shyanorn/recserve-$name:0.7.0"; docker tag "pub/$name:$old" "ghcr.io/shyanorn/recserve-$name:$old"; done
export VERSIONS=$sim/versions; rm -rf "$VERSIONS"; mkdir -p "$VERSIONS/v0.7.0"
cp -r "$root/deploy" "$VERSIONS/v0.7.0/"; sed -i -E "s/:-0\.[0-9]+\.[0-9]+\}/:-0.7.0}/" "$VERSIONS"/v0.7.0/deploy/{compose.yaml,weekly.sh}
for v in 0.5.0 0.6.0; do mkdir "$VERSIONS/v$v"; git -C "$root" archive "v$v" docs deploy | tar -x -C "$VERSIONS/v$v"; done
d=$sim/u$old; [ ! -f "$d/compose.yaml" ] || (cd "$d" && docker compose down -v); rm -rf "$d"; mkdir "$d"; cd "$d"
step() { python3 "$sim/step.py" "$n" "$d" "$@"; }
section() { "$root/scripts/readme-check.sh" "$@" > section.log 2>&1 || { tail -5 section.log; exit 1; }; }
ready() { curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz > /dev/null 2>&1; sleep 1; }
export_() { step export "$@"; grep -vE "^($(tr ' ' '|' < private))," wc-product-export.csv > for-sale.csv
  [ $old != 0.5.0 ] || { { echo item_id; sed -nE 's/^([0-9]+),("([^"]|"")*"|[^",]*),1,.*/\1/p' for-sale.csv; } > ids; mv ids for-sale.csv; }; }
outside() { ready; python3 "$sim/outside.py" "$d" "$1"; }
round() { # STATUS WHAT ARGUMENT...
  local want=$1 what=$2 got=0; shift 2; bash weekly.sh "$@" > "${what// /-}.log" 2>&1 || got=$?
  [ $got = "$want" ] || { echo "WRONG: $what ends with $got, and want $want"; tail -5 "${what// /-}.log"; exit 1; }; outside "$what, status $got"; }
step init; export_ 21
docker run --rm -v "$PWD:/data" "pub/bundle:$old" split orders.csv day1 --for-sale for-sale.csv --timezone UTC > /dev/null
docker run --rm -v "$PWD:/data" "pub/bundle:$old" build day1 day1/bundle --category Shop --encoder onnx --ranker --stream 14 --recency --retention 365 > /dev/null 2>&1
sed '/"user_id":"1042"/d; /restart gateway/d' "$VERSIONS/v$old/docs/RUNNING.md" > old.md
section old.md 'Kafka and Valkey in Docker'
outside "the start on $old"
step send 28 10 > /dev/null; export_ 10; cp "$VERSIONS/v$old/deploy/weekly.sh" .
round 0 "a round of $old" orders.csv --for-sale for-sale.csv --timezone UTC
[ $old != 0.5.0 ] || section "$page" 'From 0.5.0 to 0.7.0'
section "$page" 'A shop with deploy/compose.yaml'
outside "moved to 0.7.0"
round 1 "without an export at once"
step send 10 4 > /dev/null; export_ 4
round 0 "with an export" orders.csv --for-sale for-sale.csv --timezone UTC
step send 4 0 > /dev/null
round 0 "without an export"; third=$(sed -n 's/^BUNDLE=.*\///p' .env)
eval "$(sed -n 's/^To go back: //p' without-an-export.log)" > /dev/null 2>&1; outside "back by .env.before"
round 0 "without an export again"; [ "$(sed -n 's/^BUNDLE=.*\///p' .env)" = "$third" ] || echo "WRONG: another bundle than before it was taken back"
round 1 "a line that forgot the list" orders.csv --timezone UTC # it stops (D431)
grep -q 'Name the new list with --for-sale FILE' a-line-that-forgot-the-list.log || echo "WRONG: it stopped for another reason"
if [ $old = 0.6.0 ]; then # its way back one command at a time
  while read -r command; do
    if [[ $command = curl* ]]; then cp "$VERSIONS/v0.6.0/deploy/weekly.sh" .; else eval "$command" > /dev/null 2>&1; fi
    outside "back: ${command:0:40}"
  done < <(awk '/^### Back to 0.6.0/ { on = 1 } /^## Going/ { on = 0 } on && /^```$/ { code = 0 } on && code { print } on && /^```bash/ { code = 1 }' "$page")
else section "$page" 'Back to 0.5.0'; outside "back to 0.5.0"; fi
export_ 0
round 0 "a round of $old again" orders.csv --for-sale for-sale.csv --timezone UTC
[ $old = 0.5.0 ] || round 0 "the same line on 0.6.0" orders.csv --timezone UTC # this one lets them out (D431)
docker compose down -v 2> /dev/null
