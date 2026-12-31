#!/usr/bin/env bash
# A new list for sale that leaves the bundle as it is must hold for the rounds after it. sku-30 is on the list and never sold; the owner decides
# to keep it out, minutes after a round, and nobody has bought in between. sku-99 is new on the same list.
. "$(dirname "$0")/common.sh"
begin new-orders.csv new-for-sale.csv
now=$(date +%s); buy 2001 sku-05 $((now - 5)); sleep 1
round --for-sale new-for-sale.csv
grep -v '^sku-30,' new-for-sale.csv > list.csv; echo 'sku-99,4.95' >> list.csv
round --for-sale list.csv
for c in 2002 2003 2004 2005 2006 2007 2008; do buy $c sku-30 "$(date +%s)"; buy $c sku-99 "$(date +%s)"; done; sleep 1
round
has() { grep -qx "$1" "$(sed -n 's/^BUNDLE=//p' .env)/items.ids" && echo yes || echo no; }
page() { curl -s -o /dev/null -w '%{http_code}' localhost:8080/v1/similar -d "{\"item_id\":\"$1\",\"k\":4}"; }
check "the bundle holds sku-30, which the owner keeps out" "$(has sku-30)" no
check "sku-30 has an item page" "$(page sku-30)" 404
check "a stranger's best sellers hold sku-30" "$(curl -s localhost:8080/v1/recommend -d '{"user_id":"nobody","k":20}' | jq 'any(.items[]; .id == "sku-30")')" false
check "the bundle holds sku-99, which is new on the list" "$(has sku-99)" yes
exit $bad
