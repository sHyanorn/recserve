#!/usr/bin/env bash
# Six customers pay for a product that one real customer bought, and for one more each. Their money goes back before the export is made, and no order comes
# after theirs. The export lacks them. The rounds without an export after it must lack them too, or the rule of seven opens for that product.
# The control: a real order that comes once the export is made, and before its round runs, must not be lost.
. "$(dirname "$0")/common.sh"
now=$(date +%s)
echo 'rare-1,4.95' >> new-for-sale.csv
for sku in rare-1 sku-01 sku-02 sku-03 sku-04; do line 1042 $sku $((now - 86400 * 9)); done >> new-orders.csv
begin new-orders.csv new-for-sale.csv
buy 2003 sku-09 $((now - 1200)); { cat new-orders.csv; line 2003 sku-09 $((now - 1200)); } > orders2.csv        # the last order that stands
for n in 1 2 3 4 5 6; do at=$(($(date +%s) - 1)); buy back-$n rare-1 $at; buy back-$n sku-1$n $at; done
[ -z "${COPIED:-}" ] || { sleep 2; buy 2004 sku-08 "$(date +%s)"; }  # COPIED=1: the owner copies the file to the machine later, so its time says more than it holds
sleep 3; touch orders2.csv; echo "the export is made at $(date -u '+%T'), after the money went back"; sleep 3    # its time of making is that of the file
[ -n "${COPIED:-}" ] || buy 2004 sku-08 "$(date +%s)"; sleep 1                                                                           # the control
round orders2.csv --for-sale new-for-sale.csv --timezone UTC
gone() { zcat "$(files)"/Shop.*.csv.gz | grep -o '^back-[0-9]*' | sort -u | wc -l; }
read_() { buy "ask-$1" rare-1 "$(date +%s)"; sleep 2; curl -s localhost:8080/v1/recommend -d "{\"user_id\":\"ask-$1\",\"k\":10}" | jq '.coverage != null'; }
check "customers whose money went back, in the export's round" "$(gone)" 0
check "a list reads rare-1, after the export's round" "$(read_ 1)" false
buy 2005 sku-07 "$(date +%s)"; sleep 1
round
check "customers whose money went back, in the round without an export" "$(gone)" 0
check "a list reads rare-1, after the round without an export" "$(read_ 2)" false
check "the control: rows of 2004's order in the files" "$(zcat "$(files)"/Shop.*.csv.gz | awk -F, -v from="${now}000" '$1 == 2004 && $2 == "sku-08" && $4 >= from' | wc -l)" 1
exit $bad
