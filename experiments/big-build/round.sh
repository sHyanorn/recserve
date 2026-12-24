#!/usr/bin/env bash
# One round of deploy/weekly.sh on images, beside the gateway that serves, which is asked for a customer's list each second
# (docs/DECISIONS.md D195, D198).
#
# usage: round.sh SHOP BUNDLE PREFIX TAG [LIMIT]     from the repository's root
#
# SHOP holds the new-orders.csv and new-for-sale.csv of experiments/big-swap/gen.py, and BUNDLE in it, as day1/bundle/<version>, is
# that of orders.csv, beside its files. The images are PREFIXgateway:TAG and PREFIXbundle:TAG. LIMIT, as 2g, is the most memory that
# the containers of the round get.
set -euo pipefail
round=$PWD/deploy/weekly.sh limit=${5:-} bin=$(mktemp -d)
real=$(command -v docker)
printf '#!/bin/sh\n[ "$1" = run ] && shift && set -- run %s "$@"\nexec %s "$@"\n' "${limit:+--memory $limit --memory-swap $limit}" "$real" > "$bin/docker"
chmod +x "$bin/docker"
cd "$1"
bundle=$2 day=${2%/bundle/*}
files=$day/Shop.train.csv.gz,$day/Shop.valid.csv.gz,$day/Shop.test.csv.gz
printf '%s\n' "BUNDLE=$bundle" "PRELOAD=$files" "IMAGE_PREFIX=$3" "TAG=$4" > .env
rm -f .env.before
before=$(sha256sum .env)
docker run -d --name round-gateway -v "$PWD:/data:ro" -p 127.0.0.1:8080:8080 -p 127.0.0.1:8081:8081 "$3gateway:$4" \
  -admin-addr :8081 -bundle "$bundle" -preload "$files" -history-retention 8760h > /dev/null
trap 'kill $asking 2> /dev/null || true; docker rm -f round-gateway > /dev/null; rm -r "$bin"' EXIT
until curl -fs localhost:8080/readyz > /dev/null; do sleep 1; done
most() { awk '/VmHWM/ {printf "the gateway'"'"'s most memory %s: %.1f GiB\n", when, $2 / 2^20}' when="$1" "/proc/$(docker inspect -f '{{.State.Pid}}' round-gateway)/status"; }
most 'after its start'
user=$(zcat "$day/Shop.test.csv.gz" | sed -n '2s/,.*//p')
while sleep 1; do curl -s -m 5 -o /dev/null -w '%{http_code}\n' localhost:8080/v1/recommend -d "{\"user_id\":\"$user\",\"k\":10}" || true; done > "$bin/answers" &
asking=$!
status=0 start=$SECONDS
PATH=$bin:$PATH bash "$round" new-orders.csv --for-sale new-for-sale.csv || status=$?
echo "weekly.sh ended with status $status after $((SECONDS - start)) s"
most 'after the round'
echo "answers of the gateway meanwhile, by status: $(sort "$bin/answers" | uniq -c | xargs)"
echo "it serves $(curl -fsS localhost:8080/metrics | sed -n 's/^recserve_bundle_info{model_version="\([^"]*\)".*/\1/p'), and had ${bundle##*/}"
[ "$before" = "$(sha256sum .env)" ] && echo '.env is as it was' || echo '.env has changed'
