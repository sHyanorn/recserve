#!/usr/bin/env bash
# Runs the commands of a section of README.md as it gives them, in order, on
# the files already in data: every line of the section's bash blocks but
# make data, which would download those files. The gateway runs in the background until the end, and what follows
# it waits until it is ready. DIR/bundle/<version> in a command is the one
# bundle in DIR/bundle. Each curl must get the status and pass the jq check of
# the CHECK in its place, and there must be as many checks as curls.
# usage: scripts/readme-check.sh SECTION CHECK...   CHECK: "200 .items | length > 0"
set -euo pipefail
section=${1:?usage: scripts/readme-check.sh SECTION CHECK...}
shift
cd "$(dirname "$0")/.."
trap 'kill $(jobs -p) 2>/dev/null; wait' EXIT
ask() { curl -w '\n%{http_code}' "$@"; } # the body, then the status on a line of its own
fail() { echo "README.md, $section: $*" >&2; exit 1; }

# The block's commands, a line ending in \ joined with the next.
mapfile -t commands < <(awk -v h="## $section" '
  /^## / { on = $0 == h }
  on && /^```/ { code = $0 == "```bash"; next }
  on && code { sub(/^ +/, " "); if (sub(/\\$/, "")) { line = line $0; next } print line $0; line = "" }' README.md)
[ ${#commands[@]} -gt 0 ] || fail "no bash block"

curls=0
for cmd in "${commands[@]}"; do
  while [[ $cmd =~ ([^\ \"]*/bundle)/\<version\> ]]; do
    cmd=${cmd/"${BASH_REMATCH[0]}"/${BASH_REMATCH[1]}/$(ls "${BASH_REMATCH[1]}")}
  done
  echo "+ $cmd"
  case $cmd in
  "make data "*) ;;
  bin/gateway\ *)
    eval "$cmd &"
    curl -fs --retry 60 --retry-delay 1 --retry-all-errors localhost:8080/readyz 2>/dev/null || fail "the gateway is not ready"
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
