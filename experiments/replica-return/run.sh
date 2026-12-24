#!/bin/bash
# run.sh OUT [RUNS] [DOWN]: stops the replica annshard-1 of compose.yaml for DOWN
# seconds (240), starts it again and prints, RUNS times (3), how long after it
# listens each gateway gets its first answer from it. Both gateways are asked for
# a new customer's list ten times a second. DATA and VERSION as in compose.yaml.
set -euo pipefail
out=$(realpath "$1") runs=${2:-3} down=${3:-240}
cd "$(dirname "$0")"
declare -A port=([before]=8090 [after]=8080)
answered() { curl -fs "localhost:${port[$1]}/metrics" | awk '/^recserve_shard_calls_total\{.*annshard-1:9090.*"answered"/ {n = $2} END {print n + 0}'; }
users=$(zcat "$DATA/Shop.train.csv.gz" | awk -F, 'NR > 1 && !seen[$1]++ && n++ < 2000 {print $1}')
ask() { curl -fs -o /dev/null "localhost:${port[$1]}/v1/recommend" -d "{\"user_id\":\"$2\",\"k\":10}" || true; }
docker compose up -d --quiet-pull
for side in before after; do until curl -fs "localhost:${port[$side]}/readyz" > /dev/null; do sleep 0.5; done; done
for n in $(seq "$runs"); do
  docker compose stop -t 2 annshard-1
  sleep "$down"
  declare -A had=() took=()
  for side in before after; do had[$side]=$(answered "$side"); done
  docker compose start annshard-1
  since=$(docker inspect -f '{{.State.StartedAt}}' "$(docker compose ps -q annshard-1)")
  until docker compose logs --since "$since" annshard-1 | grep -q '"serving"'; do sleep 0.05; done
  start=$(date +%s.%N)
  for user in $users; do
    for side in before after; do
      [ -n "${took[$side]:-}" ] && continue
      ask "$side" "$user"
      [ "$(answered "$side")" -gt "${had[$side]}" ] && took[$side]=$(echo "$(date +%s.%N) - $start" | bc)
    done
    [ ${#took[@]} = 2 ] && break
    sleep 0.1
  done
  printf 'run %d, down %d s: before %.1f s, after %.1f s\n' "$n" "$down" "${took[before]:-nan}" "${took[after]:-nan}" | tee -a "$out"
done
