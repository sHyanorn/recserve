#!/usr/bin/env bash
# The images of the trials: recserve/<name>:dev of the checkout, :before of 913a33e, whose round without an export
# lets products kept out in again, and pub/<name>:0.5.0 and :0.6.0 as they were released. usage: prepare.sh
set -euo pipefail
sim=$(cd "$(dirname "$0")" && pwd); root=${ROOT:-/home/user/recserve}; mkdir -p "$sim/ca"
cp "${CA:-/root/.ccr/ca-bundle.crt}" "$sim/ca/ca.crt" # what this machine's proxy signs with, for the stages that download
build() { # DIR TAG
  awk '{ print } /AS (build|bundle-packages)$/ { print "COPY --from=cabundle /ca.crt /etc/ssl/certs/ca-certificates.crt\nENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt" }' "$1/Dockerfile" > "$sim/Dockerfile.$2"
  for t in gateway ingest bundle; do docker build -q -f "$sim/Dockerfile.$2" --build-context cabundle="$sim/ca" --build-arg "IMAGES=recserve/*:$2" --target $t -t "recserve/$t:$2" "$1"; done
}
build "$root" dev
rm -rf "$sim/before"; mkdir "$sim/before"; git -C "$root" archive 913a33e | tar -x -C "$sim/before"
build "$sim/before" before
for v in 0.5.0 0.6.0; do for t in gateway ingest bundle; do
  digest=$(docker buildx imagetools inspect "ghcr.io/shyanorn/recserve-$t:$v" --format '{{.Manifest.Digest}}')
  docker pull -q "ghcr.io/shyanorn/recserve-$t@$digest"; docker tag "ghcr.io/shyanorn/recserve-$t@$digest" "pub/$t:$v"
done; done
