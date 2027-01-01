#!/usr/bin/env bash
# A shop's weekly round: a bundle from a new export takes the place of the one
# that is served. Run it in the directory that the gateway has at /data, where
# .env names the bundle served, as deploy/compose.yaml reads it:
#
#   BUNDLE=day1/bundle/<version>
#
#   weekly.sh CSV [OPTION...]    the options are split's, as --for-sale for-sale.csv
#   weekly.sh                    no export: the last round's orders and the purchases that Kafka has since the last export (D320)
#   weekly.sh --for-sale FILE    the same with a new list of the items for sale, or else that of the last export holds on (D430)
#
# It splits CSV into a new directory and checks that the orders of the last
# export are in it again, builds, loads the files into the gateway at localhost,
# swaps, and writes what a restart must name into .env. The .env of before is in
# .env.before. If docker compose runs the gateway here, it is then started again
# on .env, and does not answer while it loads its files, so that a later restart
# is known to serve the new bundle.
#
# Status 0 means that the new bundle is served, or that the export gives the one
# that is served already, as the same export twice does. If a step fails, the
# export lacks orders of the last one or writes them another way, or a signal
# comes, it stops before anything reaches the gateway that serves. To take such
# an export on purpose, add --last '' to that one run. If the swap has a warning,
# it swaps back; the new orders stay loaded, which is right: they happened, and
# an order loaded twice counts once. Every such end says which bundle is served.
# Each run has a directory of its own (D154, D157).
set -euo pipefail

setting() { sed -En "s/^$1=([\"']?)([^\r]*)\\1\r*$/\\2/p" .env | tail -n 1; } # without a pair of quotes around it, as docker compose reads it
say() { echo "weekly.sh: $*" >&2; }
fail() { say "$*"; exit 1; }
broke() { # STATUS WHAT: 137 is a killed container's
  [ "$1" != 137 ] || fail "the $2 was killed, as Linux does when memory runs out. Give this machine more, or run the round on another (docs/RUNNING.md, Large catalogs)"
  fail "the $2 failed"
}
served() { curl -fsS localhost:8080/metrics | sed -n 's/^recserve_bundle_info{model_version="\([^"]*\)".*/\1/p'; }
serves() { [ "$(served)" = "${1##*/}" ]; }
unsold() { curl -fsS localhost:8080/metrics | sed -n 's/^recserve_out_of_stock_items //p'; }
number() { sed -n "s/^  \"$1\": \([0-9]*\),*$/\1/p" "$old/manifest.json"; }
day() { date -u -d "@$(($1 / 1000))" '+%F %T UTC'; }
these() { echo "{\"files\":[\"${1//,/\",\"}\"]}"; }
swap_to() { echo "curl -s localhost:8081/v1/admin/swap -d '{\"bundle\":\"$1\"}'"; }

# One round at a time: a second one would remove the container of the first one's step. The steps do not hold the lock, so it goes with a script that is killed.
exec 9< .
flock -n 9 || [ $? != 1 ] || fail "another round runs in this directory. Wait until it has ended, and run this again if you still need it"
[[ ${1-csv} != -* || $1 = --for-sale ]] && [ -f .env ] || fail 'usage: weekly.sh [CSV] [--for-sale FILE] [OPTION of split...], beside a .env with BUNDLE=<the directory of the bundle served>'
old=$(setting BUNDLE)
[ -d "$old" ] || fail ".env gives BUNDLE=$old, which is no directory here; want that of the bundle served, as day1/bundle/<version>. If it was deleted, the gateway cannot start again. Go back to the bundle before it, mv .env.before .env && docker compose up -d, and run this again. If there is no .env.before, or its bundle is gone too, build one anew (docs/RUNNING.md, The next export by hand, To delete old bundles)"
held=$(setting PRELOAD)
[ "$(served 2> /dev/null)" ] || fail "no gateway answers at localhost:8080. Start it with docker compose up -d, or docker start and the name of your container, wait until its log says serving, and run this again"
serves "$old" || fail "the gateway at localhost:8080 does not serve $old, which .env names. A container started again begins with the bundle and the files that it was made with. Bring back those of .env, and run this again:${held:+
  curl -s localhost:8081/v1/admin/preload -d '$(these "$held")'}
  $(swap_to "$old")"
prefix=$(setting IMAGE_PREFIX) tag=$(setting TAG) retention=$(setting RETENTION)
release=0.7.0 # of this script, and of its images if .env has no TAG
prefix=${prefix:-ghcr.io/shyanorn/recserve-} tag=${tag:-$release} retention=${retention:-8760h}
hours=${retention%h}
[[ $hours =~ ^[0-9]{1,6}$ ]] && [ $((10#$hours % 24)) = 0 ] ||
  fail "RETENTION=$retention in .env is no whole number of days in hours, as 8760h is. A bundle is built for whole days, so a gateway with $retention refuses each. Give the gateway, ingest and a new bundle a multiple of 24 hours at once (docs/RUNNING.md, Another retention)"
span=(--retention $((10#$hours / 24)))
[ "${span[1]}" != 0 ] || span=() # a gateway that keeps every event takes a bundle built for none
week=week-$(date +%Y%m%d-%H%M%S)
last=${held:-${old%/bundle/*}/} # the files of the last export, beside its bundle if .env names none
last=${last%%,*} last=${last%/*}
files=$week/Shop.train.csv.gz,$week/Shop.valid.csv.gz,$week/Shop.test.csv.gz
new= loaded= child= list= out=$(mktemp) err=$(mktemp)
# An .env from before a move that is put back brings the old release back, and the rounds go through on it.
if [[ $tag =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && $tag != "$release" ]] && printf '%s\n' "$tag" "$release" | sort -CV; then
  list="note: your shop runs $tag, as TAG in .env says, and this weekly.sh is of $release. To move to $release go by docs/RUNNING.md, From $tag"
fi
behind=$list

# A signal ends a step of long at once, and waits for one of whole, which must
# not stop half way. long runs its step in a process of its own.
long() { "$@" 9<&- & child=$!; local status=0; wait "$child" || status=$?; child=; return $status; }
whole() ( trap '' INT TERM HUP; exec 9<&-; "$@" )
remove() { docker rm -f weekly-tool > /dev/null 2>&1 || true; }
finish() {
  status=$?
  trap '' INT TERM HUP
  [ $status -le 128 ] || say "stopped by a signal"
  if [ "$child" ]; then
    kill "$child" 2> /dev/null || true
    while kill -0 "$child" 2> /dev/null; do remove; sleep 0.2; done
  fi
  remove
  rm -f "$out" "$err" "$week.csv"
  [ -z "$list" ] || echo "$list"
  [ $status = 0 ] && return
  case $(served 2> /dev/null) in
  "${old##*/}") say "the gateway serves $old, as before. ${loaded}See to what stopped the round, as said above, before you run it again" ;;
  "${new##*/}") say "the gateway serves $new, the new bundle, and .env names $(setting BUNDLE). To go back to $old: $(swap_to "$old")" ;;
  *) say "the gateway does not say which bundle it serves; .env names $(setting BUNDLE)" ;;
  esac
}
trap finish EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

admin() { curl -sS --fail-with-body "localhost:8081/v1/admin/$1" -d "$2"; }
answers() { exec curl -fsS --retry 300 --retry-delay 1 --retry-all-errors localhost:8080/readyz 2> /dev/null; } # here, as around long it would swallow what finish says
# The lines of out become .env at once, with the owner and the mode that it has: a power cut leaves the old one or the new one, and what the new one names is on the disk before (D186, D479).
put() { cp -p .env .env.new && cat "$out" > .env.new && sync && mv .env.new .env && sync .; }
# If memory runs out, Linux ends this container before the gateway that serves.
tools() { exec docker run --oom-score-adj 1000 --rm --name weekly-tool -v "$PWD:/data" "${prefix}bundle:$tag" "$@"; }

# Events the gateway holds of a customer on an item, all or those before TS: the score of an own item (docs/openapi.yaml).
# It fails if the gateway does not answer. An answer without the history, which took longer to read than a request waits, says nothing: it asks again.
has() { # CUSTOMER ITEM [TS]
  local answer tries=0
  while answer=$(curl -fs -m 2 localhost:8080/v1/recommend -d "{\"user_id\":\"$1\",\"k\":100,\"own\":100${3:+,\"ts\":$3}}") || return; [[ $answer = *'"history_unavailable"'* ]]; do
    [ $((tries += 1)) -lt 10 ] || return
    sleep 0.1
  done
  answer=${answer#*"{\"id\":\"$2\",\"score\":"}
  if [[ $answer =~ ^([0-9]+),\"own\":true ]]; then echo "${BASH_REMATCH[1]}"; else echo 0; fi
}
# Says so if purchases that the gateway took as they happened stand in the export at another time, and then count twice.
# It asks for the 200 newest rows since the last export, before they are loaded. TWICE at another time, of the same customer and
# item, are no chance (D224), if they are over three times those at their own: an export without seconds has some orders of a whole
# minute, and the hour that the clocks repeat gives some another time (D336). A gateway that once does not answer ends the questions.
TWICE=5
twice() {
  local since user item _ ts all before with without n=0 same=0 first=
  since=$(zcat "$last/Shop.test.csv.gz" 2> /dev/null | sed -n '$s/.*,//p') || return 0
  while IFS=, read -r user item _ ts; do
    [ "$ts" -gt "$since" ] || continue
    all=$(has "$user" "$item") && before=$(has "$user" "$item" $((since + 1))) || break
    [ "$all" -gt "$before" ] || continue
    with=$(has "$user" "$item" $((ts + 1))) && without=$(has "$user" "$item" "$ts") || break
    [ "$with" = "$without" ] || { same=$((same + 1)); continue; }
    n=$((n + 1)) first=${first:-"customer $user, item $item, which $csv has at $(day "$ts")"}
  done < <(zcat "$week/Shop.test.csv.gz" | sed 1d | grep -v '["\\]' | tail -n 200)
  [ $n -lt $TWICE ] || [ $n -le $((3 * same)) ] || echo "warning: purchases count twice. Your shop sent $n of the newest ones in $csv to the gateway, and each at another time than the" \
    "export gives, as $first. See whether --timezone names your shop's zone and whether both times go to the second (docs/RUNNING.md, When purchases count twice)"
}

# The report at the end of a round (D301, D302). held is how much of what customers bought next the first ten places hold, by a bundle's build.
held() {
  awk -F '[:,]' '/"held_out"/ { on = 1 } on && /"requests"/ { n = $2 + 0 } on && /"ranker"/ { if ($2 !~ /null/) printf "%.1f%%, counted on %d customers", 100 * $2, n; exit }' "$1/manifest.json"
}
# How many customers taught a bundle's ranker. From FEW of build.py on, 10, it learns from them (D349).
taught() { awk -F '[:,]' '/^    "ranker": / { on = 1 } on && /"requests"/ { print $2 + 0; exit }' "$1/manifest.json"; }
# Three customers of the new week who had bought in the weeks before, drawn anew each time.
some() {
  zcat "$week/Shop.test.csv.gz" | sed 1d | grep -v '["\\]' |
    awk -F, -v since="${newest:-0}" '$4 <= since { had[$1]; next } $1 in had { print $1; delete had[$1] }' | shuf -n 3
}
# The first five items of a customer's list, by name if the split found names.
shown() { # CUSTOMER
  curl -fsS -m 5 localhost:8080/v1/recommend -d "{\"user_id\":\"$1\",\"k\":5}" | grep -o '"id":"[^"]*"' | cut -d '"' -f 4 |
    awk -F '\t' -v names="$week/Shop.names.tsv" 'BEGIN { while ((getline < names) > 0) name[$1] = $2 } { printf "%s%s", sep, $1 in name ? name[$1] : $1; sep = "; " }' ||
    echo "no answer"
}

{ echo > "$out"; } 2> /dev/null || fail "there is no room to write in ${TMPDIR:-/tmp}. Make some, as docs/RUNNING.md, When the disk is full, says"
remove
if [ "${1---for-sale}" = --for-sale ]; then
  csv=$week.csv
  [ -f compose.yaml ] && [ "$(docker compose ps -q kafka 2> /dev/null)" ] ||
    fail "without an export the orders come from the Kafka of deploy/compose.yaml, and it does not run here. Name an export, as weekly.sh new-orders.csv with --for-sale and your other options"
  read -r since zone _ 2> /dev/null < "$last/Shop.exported" ||
    fail "$last/Shop.exported is missing, so nobody knows which purchases the last export lacks. An older version has split it, its times have no zone and --timezone did not name it, or it ends after this machine's clock, as with a wrong --timezone. Run one round with a new export and your shop's zone, as weekly.sh new-orders.csv --for-sale new-for-sale.csv --timezone Australia/Melbourne"
  purchases() { exec docker compose --progress quiet run --rm --no-deps -T --name weekly-tool ingest -kafka-brokers=kafka:9092 "-purchases=$((since - 7 * 86400000))"; } # split looks at the week before too
  long purchases > "$csv" ||
    fail "the purchases cannot be read from Kafka, as said above. If it has deleted some, run one round with a new export, as weekly.sh new-orders.csv with --for-sale and your other options"
  set -- "$@" --since "$since" --timezone "$zone"
else
  csv=$1
  shift
fi
splits() { tools split "$csv" "$week" --last "$last" "$@" 2> "$err"; }
long splits "$@" > "$out" || {
  status=$?
  cat "$out"
  cat "$err" >&2 # last, since cron mails the last lines
  known=$(tools split -h 2> /dev/null) && [[ $known != *--last* ]] &&
    fail "the bundle tools of $tag are older than this weekly.sh, which gives the split --last. Take the weekly.sh of $tag, or move to this one's version first (docs/RUNNING.md, From 0.4.0 to 0.6.0)"
  broke $status "split of $csv"
}
cat "$err" >&2
sed '/^Build the bundle/,$d' "$out" # what follows are the commands of the steps below
list=$(grep -E 'first sold in the last 7 days|had no rows in the last export|is the file of the last export|taken as purchases|taken as products for sale|came since the last export|count as cancelled|over 30 days before the last export|That is most of them|in capital letters alone|your shop usually has|has no order|categories of the last export|later than now|of the last export are gone|no row is new|not compared with the last export|no list of the items for sale|Are these your customers' "$out" || true)
list+=${behind:+${list:+$'\n'}$behind}

ends=$(zcat "$week/Shop.test.csv.gz" | sed -n '$s/.*,//p') newest=$(number newest_event_ts) made=0 older=
[ ! -e "$week/Shop.exported" ] || read -r _ _ made < "$week/Shop.exported"
# An export that ends before the bundle served is an old one, unless its file was made after the orders that it lacks: these were cancelled (D437).
# Without an export there is no old one, and the list for sale has dropped the items of these orders.
if [ "$ends" -le $((${newest:-0} - 60000)) ]; then
  [ "${since-}" ] || [ "${made:-0}" -gt "$newest" ] || fail "this export is older than the bundle served: it ends at $(day "$ends"), and the data of $old at $(day "$newest"). If you have just changed --timezone, the next export that ends after that passes. If the orders after that were cancelled, add --last '' to this one run"
  older="note: the bundle before this one has orders after $(day "$ends"), up to $(day "$newest"). $csv was made after them, so they count as cancelled, or the list for sale no longer has their items. If neither is so, export again and repeat this"
  [ ! "${since-}" ] || older="note: the newest orders of the bundle before this one, up to $(day "$newest"), are of items that the list for sale no longer has"
  list+=${list:+$'\n'}$older
fi

long tools build "$week" "$week/bundle" --category Shop --encoder onnx --ranker --stream 14 --recency "${span[@]}" > "$out" ||
  broke $? build
new=$week/bundle/$(tail -n 1 "$out")
if [ "${new##*/}" = "${old##*/}" ]; then
  # The next round goes by these files all the same: their list for sale may lack an item that nobody has bought yet (D430).
  grep -v '^PRELOAD=' .env > "$out" || true
  echo "PRELOAD=$files" >> "$out"
  put
  echo "$csv gives the bundle that is served, $old, so there is nothing to swap, as after the same export twice. The next round goes by the files of $week, which .env names now. If .env has a new TAG that does not run yet, docker compose up -d starts it."
  exit
fi

grep -Ev '^(BUNDLE|PRELOAD)=' .env > "$out" || true
printf '%s\n' "BUNDLE=$new" "PRELOAD=$files" >> "$out"
readarray -t customers < <(some)
before=()
for customer in "${customers[@]}"; do before+=("$(shown "$customer")"); done
note=$(twice)
list+=${note:+${list:+$'\n'}$note}
loaded="New orders that it has loaded are right to stay. "
whole admin preload "$(these "$files")"
answer=$(whole admin swap "{\"bundle\":\"$new\"}") || fail "the swap to $new failed: $answer"
echo "$answer"
again=
if [ -f compose.yaml ] && [ "$(docker compose ps -q gateway)" ]; then again="docker compose up -d --no-deps gateway"; fi
if [[ $answer = *'"warning":'* ]] && ! { [ "$older" ] && [[ $answer = *' data ends at '* && $answer != *'; '* ]]; }; then # the gateway warns of older data too
  cp -p .env .env.new && cat "$out" > .env.new
  taken=$(whole admin swap "{\"bundle\":\"$old\"}") || { echo "$taken"; fail "the swap has the warning above, and the swap back failed"; }
  fail "the swap has the warning above, so it was taken back. If you want the new bundle all the same:
  $(swap_to "$new")
  cp -p .env .env.before && mv .env.new .env${again:+ && $again}"
fi
cp -p .env .env.before
put
if [ "$again" ]; then
  out_of_stock=$(unsold) || true
  back="mv .env.before .env && $again"
  # In a session of its own, since docker compose takes a Ctrl-C whatever trap says, and would leave the gateway stopped.
  whole setsid $again || fail "docker compose could not start the gateway again. To go back: $back"
  long answers && serves "$new" ||
    fail "started again on .env, the gateway does not serve $new: docker compose logs gateway says why. To go back: $back"
  echo "Started again, the gateway serves $new, which .env names."
  [ "${out_of_stock:-0}" = 0 ] || [ "$(unsold)" != 0 ] ||
    list+=${list:+$'\n'}"warning: with its restart the gateway has forgotten the list of the items out of stock, which had $out_of_stock. Send it again (docs/RUNNING.md, Items out of stock)"
else
  back="mv .env.before .env && $(swap_to "$old")"
  echo "The gateway serves $new, and .env names it. A restart must name it and its files too: until then it goes back to those that the command of the gateway names."
fi
echo "To go back: $back"
echo "If the export was wrong, a gateway with Valkey keeps its orders after that too: docs/RUNNING.md, When the last export was wrong"
now=$(held "$new") last=$(held "$old")
[ -z "$now" ] || now=" Of what customers bought next, the first ten places hold $now; last week's round said ${last:-nothing}."
echo "The newest order in $csv is of $(day "$ends").$now"
now=$(taught "$new") last=$(taught "$old")
if [ "$now" ] && [ "$last" ] && [ $((now < 10)) != $((last < 10)) ]; then
  echo "note: $now of your customers could teach the ranker, and last week $last. From 10 on it learns from your shop, and below that from other small shops. So most of a list changes this week, and the two shares do not compare"
fi
for i in "${!customers[@]}"; do
  printf '%s\n' "Customer ${customers[i]}, who bought this week:" "  before: ${before[i]}" "  now:    $(shown "${customers[i]}")"
done
