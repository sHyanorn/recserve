#!/usr/bin/env bash
# Runs the commands of a section of a document as it gives them, in order, in
# the current directory and on the files there: every line of the bash blocks
# of the section and of those below it, but make data, which would download
# files. A file that curl -O fetches from the repository is taken from this one, or
# from $VERSIONS/<tag>, if VERSIONS names a directory of released versions.
# The gateway, a binary, a container or docker compose's, runs until the end, and
# what follows it waits until it is ready. DIR/bundle/<version> in a command is the
# one bundle in DIR/bundle, or the older of two, and DIR/bundle/<other version>
# the newer. Each curl must get the status and pass the jq check of the CHECK in
# its place, and there must be as many checks as curls.
# usage: scripts/readme-check.sh FILE SECTION CHECK...   CHECK: "200 .items | length > 0"
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
file=${1:?usage: scripts/readme-check.sh FILE SECTION CHECK...}
section=${2:?usage: scripts/readme-check.sh FILE SECTION CHECK...}
shift 2
container=
cleanup() {
  if [ -n "$container" ]; then
    docker logs "$container" || true
    docker rm -f "$container" > /dev/null
  fi
  kill $(jobs -p) 2>/dev/null || true
  wait
}
trap cleanup EXIT
ask() { curl -w '\n%{http_code}' "$@"; } # the body, then the status on a line of its own
ready() { curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz 2>/dev/null || fail "the gateway is not ready"; }
fail() { echo "$file, $section: $*" >&2; exit 1; }

# The blocks' commands, a line ending in \ joined with the next.
mapfile -t commands < <(awk -v h="$section" '
  /^```/ { fence = !fence; code = fence && $0 == "```bash"; next }
  code && on { sub(/^ +/, " "); if (sub(/\\$/, "")) { line = line $0; next } print line $0; line = "" }
  !fence && /^#+ / { n = index($0, " "); if (substr($0, n + 1) == h) { on = 1; level = n } else if (n <= level) on = 0 }' "$file")
[ ${#commands[@]} -gt 0 ] || fail "no bash block"

curls=0
for cmd in "${commands[@]}"; do
  while [[ $cmd =~ ([^\ \"=]*/bundle)/\<(other )?version\> ]]; do
    if [ "${BASH_REMATCH[2]}" ]; then end=head; else end=tail; fi
    cmd=${cmd/"${BASH_REMATCH[0]}"/${BASH_REMATCH[1]}/$(ls -t "${BASH_REMATCH[1]}" | $end -n 1)}
  done
  echo "+ $cmd"
  case $cmd in
  "make data "*) ;;
  bin/gateway\ *)
    eval "$cmd &"
    ready
    ;;
  "docker run -d --name bundle-"*) eval "$cmd" ;; # compare-bundles waits for these
  "docker run -d "*)
    container=$(eval "$cmd")
    ready
    ;;
  "docker compose down") eval "$cmd" ;;
  "docker compose "*)
    eval "$cmd"
    ready
    ;;
  "curl -fsSLO "*)
    path=${cmd#*/recserve/}
    from=${VERSIONS:+$VERSIONS/${path%%/*}}
    cp "${from:-$root}/${path#*/}" .
    ;;
  curl\ *)
    curls=$((curls + 1))
    [ $# -gt 0 ] || fail "more curls than checks"
    read -r code check <<< "$1"
    shift
    out=$(eval "ask${cmd#curl}")
    echo "$out"
    [ "${out##*$'\n'}" = "$code" ] || fail "want $code from $cmd"
    jq -e "$check" <<< "${out%$'\n'*}" > /dev/null || fail "want $check from $cmd"
    ;;
  *) eval "$cmd" ;;
  esac
done
[ $# -eq 0 ] || fail "$curls curls, and more checks than those"
