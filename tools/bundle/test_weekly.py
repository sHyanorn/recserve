"""deploy/weekly.sh with a docker and a curl that write down how they are called. scripts/readme-images.sh runs it on the images."""

import gzip
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import time

import pytest

SCRIPT = pathlib.Path(__file__).parents[2] / "deploy/weekly.sh"
README = (SCRIPT.parents[1] / "README.md").read_text()
DAY = 86_400_000
T = 1_790_000_000_000
# The containers that run are files in running/.
DOCKER = r"""#!/bin/bash
echo "docker $*" >> "$LOG"
mkdir -p running
all="$*"
case "$*" in
"rm -f "*) shift 2; for name in "$@"; do rm -f "running/$name"; done; exit ;;
*"--name weekly-"*) name=${all#*--name }; name=${name%% *}; touch "running/$name" ;;
esac
case "$*" in *" split -h") echo "$HELP"; rm "running/$name"; exit ;; esac
case "$*" in *" $SLOW "*) while [ -e "running/$name" ]; do sleep 0.05; done; exit 137 ;; esac
case "$*" in *" $FAIL "*) rm "running/$name"; echo "$FAIL failed" >&2; seq 20; exit ${STATUS:-1} ;; esac
case "$*" in
*" split "*)
  week=${all#* split * }; week=${week%% *}; mkdir -p "$week"; echo "kept: 9 rows"; echo "$NOTE"; echo "Build the bundle, serve it"
  printf 'user_id,parent_asin,rating,timestamp\nu,"i,j",1,5\n%su,i,1,%s\n' "$ROWS" $ENDS | gzip > "$week/Shop.test.csv.gz"
  [ -z "$MADE" ] || echo "$ENDS UTC $MADE" > "$week/Shop.exported" ;;
*" build "*) echo "build: a note" >&2; echo $BUILT ;;
"compose --progress quiet run "*) echo "came,user_id,item_id,ts" ;;
"compose ps "*) echo 0123 ;;
"compose up "*)
  touch starting; [ -z "$STARTING" ] || python3 -c "$STARTING" || exit 130
  echo "$THEN" > served; [ -z "$KEPT" ] || echo "$KEPT" > stock ;;
esac
rm -f running/weekly-tool
"""
CURL = r"""#!/bin/bash
echo "curl $*" >> "$LOG"
case "$*" in
*/metrics) [ "$FAIL" != metrics ] || exit 7; echo "recserve_bundle_info{model_version=\"$(cat served)\"} 1"; [ ! -e stock ] || echo "recserve_out_of_stock_items $(cat stock)" ;;
*/readyz) [ -z "$LOADING" ] || { touch loading; exec sleep 20; } ;;
*/v1/recommend*) [ -z "$TOOK" ] || python3 -c "$TOOK" "$*" ;;
*/preload*) [ "$FAIL" != preload ] || exit 22; echo '{"events":9}' ;;
*/swap*)
  [ "$FAIL" != swap ] || { echo '{"error":"a file is missing"}'; exit 22; }
  case "$*" in *'/new"}') to=new ;; *) to=old; [ "$FAIL" != back ] || { echo '{"error":"no such bundle"}'; exit 22; } ;; esac
  [ -z "$SWAPPING" ] || { touch swapping; sleep 0.5; }
  echo $to > served
  [ $to = new ] && echo "$ANSWER" || echo '{"model_version":"old"}' ;;
esac
"""
SYNC = r"""#!/bin/bash
echo "sync $* with" $(cat .env .env.new 2> /dev/null | grep ^BUNDLE=) >> "$LOG"
"""
ENV = "COMPOSE_PROFILES=app\nBUNDLE=day1/bundle/old\nPRELOAD=day1/a,day1/b\nTAG=9.9.9\n"
LOADED = "New orders that it has loaded are right to stay. "
AGAIN = "See to what stopped the round, as said above, before you run it again"
WARNING = '{"model_version":"new","warning":"its export lacks some"}'


def placed(d, **settings):
    """Where a process of weekly.sh runs, and its environment: d, where .env names the bundle day1/bundle/old, whose data ends at T."""
    (d / "day1/bundle/old").mkdir(parents=True, exist_ok=True)
    (d / "day1/bundle/old/manifest.json").write_text(
        json.dumps({"train_cutoff_ts": T, "newest_event_ts": T, "build": {"vectors": {"newest_event_ts": 5}}}, indent=2))
    (d / ".env").write_text(ENV)
    (d / "served").write_text(settings.pop("SERVED", "old"))
    for name, text in (("docker", DOCKER), ("curl", CURL), ("sync", SYNC)):
        (d / "bin" / name).parent.mkdir(exist_ok=True)
        (d / "bin" / name).write_text(text)
        (d / "bin" / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{d / 'bin'}:{os.environ['PATH']}", "LOG": str(d / "log"), "FAIL": "-", "SLOW": "-", "THEN": "new", "KEPT": "", "NOTE": "", "HELP": "[--last DIR]", "BUILT": "new", "SWAPPING": "", "LOADING": "", "ENDS": str(T + 7 * DAY), "MADE": "", "STARTING": "", "ROWS": "", "TOOK": "",
           "ANSWER": '{"model_version":"new"}', "TMPDIR": str(d), **settings}
    return {"cwd": d, "env": env}


def start(d, *args, **settings):
    """weekly.sh begun in d."""
    return subprocess.Popen([SCRIPT, *args], **placed(d, **settings), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)


def end(d, p):
    """How it ended, and the commands it ran. It leaves no container and no file of its own, and its containers go first if memory runs out."""
    stdout, stderr = p.communicate(timeout=30)
    assert not list(d.glob("running/*")) and not list(d.glob("tmp.*"))
    calls = (d / "log").read_text().splitlines() if (d / "log").exists() else []
    assert all(c.startswith("docker run --oom-score-adj 1000 ") for c in calls if c.startswith("docker run"))
    return subprocess.CompletedProcess(p.args, p.returncode, stdout, stderr), calls


def once(p, reached):
    """Waits until reached() while the script p runs."""
    until = time.monotonic() + 10
    while not reached():
        if time.monotonic() > until or p.poll() is not None:
            os.killpg(p.pid, signal.SIGKILL)
            pytest.fail("the script did not come so far")
        time.sleep(0.02)


def weekly(d, *args, **settings):
    return end(d, start(d, *args, **settings))


def steps(calls):
    """The calls by the step of the round each belongs to."""
    names = (" split ", " build ", "/preload", "/swap")
    return [n.split()[-1] for c in calls for n in names if n in c and not c.startswith("docker rm") and not c.endswith(" split -h")]


ALL = ["split", "build", "/preload", "/swap"]


def test_a_round(tmp_path):
    r, calls = weekly(tmp_path, "orders.csv", "--for-sale", "for-sale.csv")
    assert r.returncode == 0, r.stderr
    assert steps(calls) == ALL and "kept: 9 rows" in r.stdout and "a note" in r.stderr
    split, build, preload, swap = (next(c for c in calls if n in c) for n in (" split ", " build ", "/preload", "/swap"))
    week = next(p for p in split.split() if p.startswith("week-"))
    assert split.endswith(f"ghcr.io/shyanorn/recserve-bundle:9.9.9 split orders.csv {week} --last day1 --for-sale for-sale.csv")
    files = [f"{week}/Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
    assert build.endswith("--retention 365")
    assert preload.endswith('{"files":["%s"]}' % '","'.join(files))
    assert swap.endswith('{"bundle":"%s/bundle/new"}' % week)
    assert (tmp_path / ".env").read_text() == f"COMPOSE_PROFILES=app\nTAG=9.9.9\nBUNDLE={week}/bundle/new\nPRELOAD={','.join(files)}\n"
    assert (tmp_path / ".env.before").read_text() == ENV
    assert """To go back: mv .env.before .env && curl -s localhost:8081/v1/admin/swap -d '{"bundle":"day1/bundle/old"}'\nIf the export was wrong, a gateway with Valkey keeps its orders after that too: docs/RUNNING.md, When the last export was wrong\n""" in r.stdout


@pytest.mark.parametrize("env, last", [("PRELOAD=weeks/3/a,day1/b\n", "weeks/3"), ("", "day1")])
def test_the_files_of_the_last_export(tmp_path, env, last):
    """Those that .env has a restart load, or with BUNDLE alone, as README.md writes it, those beside the bundle. An option given to one run comes after."""
    placed_ = placed(tmp_path)
    (tmp_path / ".env").write_text("BUNDLE=day1/bundle/old\n" + env)
    r = subprocess.run([SCRIPT, "orders.csv", "--last", ""], **placed_, capture_output=True, text=True)
    split = next(c for c in (tmp_path / "log").read_text().splitlines() if " split " in c)
    assert r.returncode == 0 and split.endswith(f" --last {last} --last ") and "last" not in (tmp_path / ".env").read_text()


def test_a_power_cut_costs_no_bundle_that_env_names(tmp_path):
    """Everything, the new .env too, is on the disk before it takes the place of the old one, which is never emptied (D479). Its mode stays."""
    at = placed(tmp_path)
    (tmp_path / ".env").chmod(0o640)
    os.link(tmp_path / ".env", tmp_path / "the old one")
    r = subprocess.run([SCRIPT, "orders.csv"], **at, capture_output=True, text=True)
    calls = (tmp_path / "log").read_text().splitlines()
    assert r.returncode == 0 and (tmp_path / "the old one").read_text() == ENV and (tmp_path / ".env").stat().st_mode & 0o777 == 0o640, r.stderr
    named = next(line for line in (tmp_path / ".env").read_text().splitlines() if line.startswith("BUNDLE="))
    synced = [c for c in calls if c.startswith("sync")]
    assert synced == [f"sync  with BUNDLE=day1/bundle/old {named}", f"sync . with {named}"] and "/bundle/new" in named
    assert calls.index(synced[0]) > max(i for i, c in enumerate(calls) if "/swap" in c)


def test_an_env_with_quotes(tmp_path):
    """docker compose takes a value in quotes, and a file that Windows wrote."""
    at = placed(tmp_path)
    (tmp_path / ".env").write_text("BUNDLE=\"day1/bundle/old\"\r\nTAG=9.9.9\r\nPRELOAD='weeks/3/a,day1/b'\n")
    r = subprocess.run([SCRIPT, "orders.csv"], **at, capture_output=True, text=True)
    split = next(c for c in (tmp_path / "log").read_text().splitlines() if " split " in c)
    assert r.returncode == 0 and "recserve-bundle:9.9.9 split" in split and split.endswith(" --last weeks/3"), r.stderr


def test_an_export_without_seconds_that_ends_as_the_bundle_does(tmp_path):
    """After rounds from events the bundle's newest order has its seconds, and this export's the minute."""
    r, calls = weekly(tmp_path, "orders.csv", ENDS=str(T - 59_000))
    assert r.returncode == 0 and steps(calls) == ALL, r.stderr


@pytest.mark.parametrize("last, settings, says", [
    (None, {"SERVED": "another"}, "does not serve day1/bundle/old, which .env names"),
    ("split", {"FAIL": "split"}, "split failed"),
    ("split", {"FAIL": "split", "STATUS": "137"}, "the split of orders.csv was killed, as Linux does when memory runs out"),
    ("split", {"ENDS": str(T - DAY)}, "this export is older than the bundle served: it ends at 2026-09-20 14:13:20 UTC, and the data of day1/bundle/old "
                                      "at 2026-09-21 14:13:20 UTC"),
    ("build", {"FAIL": "build"}, "build failed"),
    ("build", {"FAIL": "build", "STATUS": "137"}, "the build was killed, as Linux does when memory runs out"),
    ("/preload", {"FAIL": "preload"}, ""),
    ("/swap", {"FAIL": "swap"}, 'the swap to week-'),
])
def test_a_step_that_fails_leaves_the_bundle(tmp_path, last, settings, says):
    r, calls = weekly(tmp_path, "orders.csv", **settings)
    assert r.returncode != 0 and steps(calls) == (ALL[: ALL.index(last) + 1] if last else []) and says in r.stderr
    assert (tmp_path / ".env").read_text() == ENV and not (tmp_path / ".env.before").exists()
    if last:
        # Until the new bundle is built nothing reaches the gateway that serves.
        assert r.stderr.splitlines()[-1] == "weekly.sh: the gateway serves day1/bundle/old, as before. " + (
            LOADED if last in ("/preload", "/swap") else "") + AGAIN


def test_a_gateway_started_again_on_its_first_bundle(tmp_path):
    """docker restart brings back the bundle and the files of docker run, so .env names another bundle. The commands that the
    message gives load the files that .env names and swap to its bundle, and then the round goes through."""
    r, calls = weekly(tmp_path, "orders.csv", SERVED="first")
    assert r.returncode == 1 and steps(calls) == [] and "does not serve day1/bundle/old, which .env names" in r.stderr
    commands = [line.strip() for line in r.stderr.splitlines() if line.startswith("  ")]
    env = {**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "LOG": str(tmp_path / "log"), "FAIL": "-", "SWAPPING": "", "ANSWER": ""}
    subprocess.run(["bash", "-euc", "\n".join(commands)], cwd=tmp_path, env=env, check=True)
    assert (tmp_path / "log").read_text().splitlines()[-2:] == [
        'curl -s localhost:8081/v1/admin/preload -d {"files":["day1/a","day1/b"]}', 'curl -s localhost:8081/v1/admin/swap -d {"bundle":"day1/bundle/old"}']
    r = subprocess.run([SCRIPT, "orders.csv"], cwd=tmp_path, env={**env, "SLOW": "-", "NOTE": "", "BUILT": "new", "ENDS": str(T + 7 * DAY), "TMPDIR": str(tmp_path)},
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_the_same_export_again(tmp_path):
    """The build gives the bundle that is served, by its version, and the gateway would refuse to swap to it."""
    r, calls = weekly(tmp_path, "orders.csv", BUILT="old", NOTE="note: 3 items that first sold in the last 7 days of orders.csv")
    assert r.returncode == 0 and steps(calls) == ["split", "build"], r.stderr
    said, note = r.stdout.splitlines()[-2:]
    assert "orders.csv gives the bundle that is served, day1/bundle/old, so there is nothing to swap" in said and note.startswith("note: 3 items")
    assert "If .env has a new TAG that does not run yet, docker compose up -d starts it." in said
    assert not (tmp_path / ".env.before").exists()


def test_a_new_list_that_gives_the_same_bundle(tmp_path):
    """An owner takes an item off the list for sale that nobody has bought yet, so the bundle stays as it is. The next round without an export goes by this list
    all the same, or the item would be in with its first purchase. BUNDLE stays, since the gateway runs on it, and the files are on the disk first (D186)."""
    shop_that_sends(tmp_path)
    placed_, log = placed(tmp_path, BUILT="old"), tmp_path / "log"
    r = subprocess.run([SCRIPT, "--for-sale", "for-sale.csv"], **placed_, capture_output=True, text=True)
    calls = log.read_text().splitlines()
    assert r.returncode == 0 and steps(calls) == ["split", "build"], r.stderr
    week = next(p for p in next(c for c in calls if " split " in c).split() if p.startswith("week-") and not p.endswith(".csv"))
    env = (tmp_path / ".env").read_text()
    assert env == f"COMPOSE_PROFILES=app\nBUNDLE=day1/bundle/old\nTAG=9.9.9\nPRELOAD={week}/Shop.train.csv.gz,{week}/Shop.valid.csv.gz,{week}/Shop.test.csv.gz\n"
    assert [c for c in calls if c.startswith("sync")] == ["sync  with BUNDLE=day1/bundle/old BUNDLE=day1/bundle/old", "sync . with BUNDLE=day1/bundle/old"]
    (tmp_path / week / "Shop.exported").write_text(f"{T} Australia/Melbourne\n")  # as the split hands it on
    log.unlink()
    r = subprocess.run([SCRIPT], **placed_, capture_output=True, text=True)
    assert f" --last {week} --since {T} " in log.read_text(), r.stderr


@pytest.mark.parametrize("tag, older", [("0.5.0", True), ("0.100.0", False), (None, False), ("", False), ("dev", False), ("0.5.0-dev", False)])
@pytest.mark.parametrize("fail", ["-", "build"])
def test_a_shop_that_stays_on_an_older_release(tmp_path, tag, older, fail):
    """An .env from before the move, put back a week later, brings the old version back, and each round goes through on it. The last lines name both versions and the
    page to go by, also if the round fails. None stands for the release of the script itself."""
    release = re.search(r"^release=([0-9.]+)", SCRIPT.read_text(), re.MULTILINE)[1]
    p = placed(tmp_path, FAIL=fail, NOTE="note: 36 items that first sold in the last 7 days")
    (tmp_path / ".env").write_text(ENV.replace("9.9.9", release if tag is None else tag))
    r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
    assert r.returncode == (fail != "-"), r.stderr
    said = [line for line in r.stdout.splitlines()[-1:] if "this weekly.sh is of" in line]
    assert said == [f"note: your shop runs {tag}, as TAG in .env says, and this weekly.sh is of {release}. To move to {release} go by docs/RUNNING.md, From {tag}"] * older


@pytest.mark.parametrize("knows", [False, True])
def test_images_older_than_the_script(tmp_path, knows):
    """The split of 0.4.0 refuses --last before it reads a row. TAG and weekly.sh belong together, and the message says so."""
    r, calls = weekly(tmp_path, "orders.csv", FAIL="--last", HELP="[--last DIR]" if knows else "[--for-sale FILE]")
    assert r.returncode == 1 and steps(calls)[0] == "split" and "build" not in steps(calls) and (tmp_path / ".env").read_text() == ENV
    assert ("the bundle tools of 9.9.9 are older than this weekly.sh" in r.stderr) != knows and ("the split of orders.csv failed" in r.stderr) == knows


def test_a_warning_of_the_swap_is_answered_by_a_swap_back(tmp_path):
    """Nobody watches cron: a bundle whose orders lack some would go on serving. The output gives the commands that take it all the same."""
    r, calls = weekly(tmp_path, "orders.csv", ANSWER=WARNING)
    assert r.returncode == 1 and steps(calls) == [*ALL, "/swap"] and "its export lacks some" in r.stdout
    assert "model_version\":\"old" not in r.stdout + r.stderr  # it warns too, of the bundle just taken back
    assert r.stderr.splitlines()[-1] == f"weekly.sh: the gateway serves day1/bundle/old, as before. {LOADED}{AGAIN}"
    assert (tmp_path / "served").read_text() == "old\n" and (tmp_path / ".env").read_text() == ENV
    assert "the swap has the warning above, so it was taken back" in r.stderr and "the gateway serves day1/bundle/old, as before" in r.stderr
    commands = r.stderr.split("all the same:\n")[1].split("\nweekly.sh:")[0]
    env = {**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "LOG": str(tmp_path / "log"), "FAIL": "-", "SWAPPING": "", "ANSWER": WARNING}
    subprocess.run(["bash", "-euc", commands], cwd=tmp_path, env=env, check=True)
    assert (tmp_path / "served").read_text() == "new\n" and "BUNDLE=week-" in (tmp_path / ".env").read_text()
    assert (tmp_path / ".env.before").read_text() == ENV


ENDED = """the bundle's data ends at 2026-09-20T14:13:20Z, before that of the bundle it replaces, which ends at 2026-09-21T14:13:20Z: swap back"""


@pytest.mark.parametrize("made, warning, takes", [(1, ENDED, True), (-1, ENDED, False), (1, ENDED + "; its export lacks some", False), (1, "its export lacks some", False)],
                         ids=["at once", "an old file", "and less than before", "another warning"])
def test_an_export_without_the_newest_orders(tmp_path, made, warning, takes):
    """The owner has cancelled the bundle's newest orders and exports: the file is newer than they are, so the round takes it, though its data ends earlier. A file
    from before them is an old export. A warning of anything else is answered by a swap back, as ever."""
    r, _ = weekly(tmp_path, "orders.csv", ENDS=str(T - DAY), MADE=str(T + made * 60_000), ANSWER=json.dumps({"model_version": "new", "warning": warning}))
    assert (r.returncode == 0) == takes == ("BUNDLE=week-" in (tmp_path / ".env").read_text()), r.stderr
    assert not takes or "so they count as cancelled, or the list for sale no longer has their items" in r.stdout.splitlines()[-1]
    assert ("older than the bundle served" in r.stderr) == (made < 0) and (tmp_path / "served").read_text().strip() == ("new" if takes else "old")


def test_a_swap_back_that_fails(tmp_path):
    r, _ = weekly(tmp_path, "orders.csv", ANSWER=WARNING, FAIL="back")
    assert "no such bundle" in r.stdout
    assert r.returncode == 1 and "the swap back failed" in r.stderr and (tmp_path / ".env").read_text() == ENV
    assert "/bundle/new, the new bundle, and .env names day1/bundle/old. To go back to day1/bundle/old: curl -s localhost:8081" in r.stderr
    assert "so it was taken back" not in r.stderr


def shop_that_sends(d):
    """d with compose.yaml, and an export in day1 that ended at T."""
    (d / "compose.yaml").write_text("")
    (d / "day1").mkdir()
    (d / "day1/Shop.exported").write_text(f"{T} Australia/Melbourne\n")


def test_a_round_without_an_export(tmp_path):
    """The purchases come from Kafka, from a week before the last export's end on, and the round goes on as with one."""
    shop_that_sends(tmp_path)
    note = "purchases: 43 came since the last export, which ended on 2026-09-21\nwarning: in the 7 days up to 2026-09-28 43 purchases came, and your shop usually has 276 a week"
    r, calls = weekly(tmp_path, NOTE=note)
    assert r.returncode == 0 and steps(calls) == ALL, r.stderr
    read, split = (next(c for c in calls if n in c) for n in (" -purchases=", " split "))
    assert read == f"docker compose --progress quiet run --rm --no-deps -T --name weekly-tool ingest -kafka-brokers=kafka:9092 -purchases={T - 7 * DAY}"
    week = next(p for p in split.split() if p.startswith("week-") and not p.endswith(".csv"))
    assert calls.index(read) < calls.index(split) and split.endswith(f" split {week}.csv {week} --last day1 --since {T} --timezone Australia/Melbourne")
    assert r.stdout.splitlines()[-2:] == note.splitlines() and not (tmp_path / f"{week}.csv").exists()


def test_a_round_with_a_new_list_and_no_export(tmp_path):
    """The split gets the list and the other options of the line in cron, and the end and the zone of the last export, whatever zone the line has."""
    shop_that_sends(tmp_path)
    r, calls = weekly(tmp_path, "--for-sale", "for-sale.csv", "--whole-list", "--timezone", "UTC")
    assert r.returncode == 0 and steps(calls) == ALL, r.stderr
    split = next(c for c in calls if " split " in c)
    assert split.endswith(f" --last day1 --for-sale for-sale.csv --whole-list --timezone UTC --since {T} --timezone Australia/Melbourne") and " -purchases=" in " ".join(calls)


def test_a_new_list_without_the_items_of_the_newest_orders(tmp_path):
    """The owner takes the items of the bundle's newest orders off the list for sale at once. The new data ends earlier, and no export is there that could be an old one:
    the items go, and the last lines name the list, not cancelled orders."""
    shop_that_sends(tmp_path)
    r, _ = weekly(tmp_path, "--for-sale", "for-sale.csv", ENDS=str(T - DAY), ANSWER=json.dumps({"model_version": "new", "warning": ENDED}))
    assert r.returncode == 0 and (tmp_path / "served").read_text() == "new\n" and "BUNDLE=week-" in (tmp_path / ".env").read_text(), r.stderr
    assert r.stdout.splitlines()[-1] == "note: the newest orders of the bundle before this one, up to 2026-09-21 14:13:20 UTC, are of items that the list for sale no longer has"


def test_purchases_that_cannot_be_read(tmp_path):
    shop_that_sends(tmp_path)
    r, calls = weekly(tmp_path, FAIL="ingest")
    assert r.returncode == 1 and steps(calls) == [] and (tmp_path / ".env").read_text() == ENV and not list(tmp_path.glob("week-*"))
    assert "the purchases cannot be read from Kafka, as said above. If it has deleted some, run one round with a new export" in r.stderr


@pytest.mark.parametrize("sent, whole_group", [(signal.SIGTERM, False), (signal.SIGINT, True), (signal.SIGHUP, False)])
@pytest.mark.parametrize("step", ["ingest", "split", "build"])
def test_a_signal_during_a_step(tmp_path, step, sent, whole_group):
    """From kill, or from Ctrl-C, which every process of the terminal gets: it ends at once, says what is served and leaves no container and no purchases."""
    shop_that_sends(tmp_path)
    p = start(tmp_path, SLOW=step)
    once(p, lambda: (tmp_path / "running/weekly-tool").exists() and f" {step} " in (tmp_path / "log").read_text())
    (os.killpg if whole_group else os.kill)(p.pid, sent)
    r, calls = end(tmp_path, p)
    assert r.returncode == 128 + sent and f" {step} " in [c for c in calls if " run " in c][-1]
    assert (tmp_path / ".env").read_text() == ENV and not list(tmp_path.glob("week-*.csv"))
    assert "stopped by a signal" in r.stderr and "the gateway serves day1/bundle/old, as before" in r.stderr


def test_a_signal_during_the_swap(tmp_path):
    """The gateway makes the swap whatever becomes of the request, so the script waits for it and says what is served then."""
    p = start(tmp_path, "orders.csv", SWAPPING="1")
    once(p, (tmp_path / "swapping").exists)
    os.killpg(p.pid, signal.SIGTERM)
    r, _ = end(tmp_path, p)
    assert r.returncode == 128 + signal.SIGTERM and "/bundle/new, the new bundle, and .env names day1/bundle/old. To go back" in r.stderr


def test_a_stale_list_is_named_again_at_the_end(tmp_path):
    note = "note: 187 items that first sold in the last 7 days of orders.csv are not in for-sale.csv"
    r, _ = weekly(tmp_path, "orders.csv", NOTE=note)
    assert r.returncode == 0 and r.stdout.count(note) == 2 and r.stdout.splitlines()[-1] == note


def test_items_that_the_list_brought_back_are_named_again_at_the_end(tmp_path):
    note = "note: 14 items of for-sale.csv had no rows in the last export's files"
    r, _ = weekly(tmp_path, "orders.csv", NOTE=note)
    assert r.returncode == 0 and r.stdout.count(note) == 2 and r.stdout.splitlines()[-1] == note


@pytest.mark.parametrize("note", ["note: for-sale.csv is the file of the last export, letter for letter",
                                  "no row is new: is this the last export again?",
                                  "left out: 12 purchases came after the last order of the last export and before its file was made, so they count as cancelled",
                                  "left out: 6 purchases without a customer or an item, or with a time over 30 days before the last export's end",
                                  "note: 90 of the 100 customers of the last 365 days bought no product that 7 customers bought, so their lists without own are the best sellers. That is most of them",
                                  "note: 3 users are here under two IDs or more that differ in capital letters alone", "note: 12 rows were taken as purchases, though 'Status' has 'refunded' (12)",
                                  "warning: orders.csv has no order with a customer on 2026-12-20, where the shop usually has 70",
                                  "606 rows of the last export are gone: 6 of 2026-06-17, 6 of 2026-08-22, 5 of 2025-10-09, 589 of other days",
                                  "note: there is no list of the items for sale, so every item in the file can be recommended",
                                  "note: not compared with the last export, since day1 has no row from 2026-09-20 on"])
def test_other_notes_of_the_split_are_named_again_at_the_end(tmp_path, note):
    r, _ = weekly(tmp_path, "orders.csv", NOTE=note)
    assert r.returncode == 0 and r.stdout.count(note) == 2 and r.stdout.splitlines()[-1] == note


@pytest.mark.parametrize("options, status, says", [
    ((), 1, "nobody knows whether the last export came with a list of the items for sale"), (("--for-sale", "for-sale.csv"), 0, "note: not compared with the last export, since there is no day1/Shop.train.csv.gz"),
    (("--last", ""), 0, "note: there is no list of the items for sale, so every item in the file can be recommended")], ids=["nothing", "the list", "no last export"])
def test_a_line_without_the_list_after_the_last_files_are_gone(tmp_path, options, status, says):
    """An owner deletes the files of the last round to make room, but not its bundle, and forgets --for-sale: with split.py itself in the image the old bundle stays, and the last lines say what
    is missing (D431). With the list the round goes on, and with --last '' it says that there is none."""
    (tmp_path / "orders.csv").write_text("customer_id,item_id,timestamp\n" + "".join(f"c{n % 40},i{n * 7 % 30},{T + DAY - (900 - n) * 3_600_000}\n" for n in range(900)))
    (tmp_path / "for-sale.csv").write_text("item_id\n" + "".join(f"i{k}\n" for k in range(29)))
    at, tools = placed(tmp_path), SCRIPT.parents[1] / "tools/bundle"
    (tmp_path / "bin/docker").write_text(f"""#!/bin/bash
case "$*" in *" split "*-h) ;; *" split "*) while [ "$1" != split ]; do shift; done; exec {sys.executable} {tools}/split.py "${{@:2}}" ;; esac
""" + DOCKER.removeprefix("#!/bin/bash\n"))
    r = subprocess.run([SCRIPT, "orders.csv", *options], **at, capture_output=True, text=True)
    assert r.returncode == status and ("BUNDLE=day1/bundle/old" in (tmp_path / ".env").read_text()) == bool(status), r.stderr
    last = (r.stdout + r.stderr).splitlines()[-25:]
    assert any(says in line for line in last) and (not status or "--for-sale FILE" in "".join(last) and (tmp_path / "served").read_text() == "old")


def test_a_count_that_asks_for_nothing_stays_out_of_the_last_lines(tmp_path):
    """The split counts the customers with best sellers alone each week. The mail has the line only if they are most of them."""
    note = "9 of the 100 customers of the last 365 days bought no product that 7 customers bought, so their lists without own are the best sellers"
    r, _ = weekly(tmp_path, "orders.csv", NOTE=note)
    assert r.returncode == 0 and r.stdout.count(note) == 1, r.stderr


@pytest.mark.parametrize("retention, built", [("4380h", None), ("26280m", None), ("4368h", "--recency --retention 182"), ("0", "--recency")])
def test_a_retention_that_no_bundle_is_built_for(tmp_path, retention, built):
    """A bundle is built for whole days, so with another span a gateway would refuse each: the round stops before its first step."""
    p = placed(tmp_path)
    (tmp_path / ".env").write_text(f"{ENV}RETENTION={retention}\n")
    r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
    build = [c for c in (tmp_path / "log").read_text().splitlines() if " build " in c]
    if built:
        assert r.returncode == 0 and build[0].endswith(built), r.stderr
    else:
        assert r.returncode == 1 and not build and f"RETENTION={retention} in .env is no whole number of days" in r.stderr


def test_a_zone_put_right_on_the_same_export(tmp_path):
    """East of UTC the last order is then earlier than the bundle's: the message says what passes."""
    r, _ = weekly(tmp_path, "orders.csv", ENDS=str(T - 3_600_000))
    assert r.returncode == 1 and "at 2026-09-21 14:13:20 UTC. If you have just changed --timezone, the next export that ends after that passes" in r.stderr


def test_the_line_for_cron_on_a_full_disk(tmp_path):
    """README.md's line mails the reason though the log cannot be written, and the script says it if its own files cannot be."""
    line = re.search(r"cd /srv/shop && (bash weekly.sh .*?)`", README)[1].replace("weekly.sh", str(SCRIPT), 1)
    p = placed(tmp_path, FAIL="split")
    (tmp_path / "weekly.log").symlink_to("/dev/full")
    r = subprocess.run(["bash", "-c", line], **p, capture_output=True, text=True)
    assert "weekly.sh: the split of new-orders.csv failed" in r.stdout and AGAIN in r.stdout
    (tmp_path / "bin/mktemp").write_text('#!/bin/bash\nln -s /dev/full "$TMPDIR/tmp.$$" && echo "$TMPDIR/tmp.$$"\n')
    (tmp_path / "bin/mktemp").chmod(0o755)
    r = subprocess.run(["bash", "-c", line], **p, capture_output=True, text=True)
    assert f"there is no room to write in {tmp_path}. Make some" in r.stdout and pathlib.Path("/dev/full").exists()


@pytest.mark.parametrize("note", ["warning: for-sale.csv lacks 40 of the 200 items, and 0 of them first sold in the last 7 days",
                                  "warning: the customer was read from 'country', which has 9 values in 900 orders. Are these your customers?"])
def test_a_list_that_lacks_items_is_named_when_the_round_fails(tmp_path, note):
    """The split's last line, which stands after its commands, is shown at a swap back too."""
    r, _ = weekly(tmp_path, "orders.csv", ANSWER=WARNING, NOTE=f"Build the bundle, serve it\n{note}")
    assert r.returncode == 1 and r.stdout.splitlines()[-1] == note and r.stdout.count(note) == 1


# A gateway that took a purchase of i by each of c0 to c9 at T + DAY + k hours, and SHIFT but for SAME, and by each at T - DAY from the last export.
TOOK = """
import json, re, sys
ask = json.loads(sys.argv[1].split(" -d ")[1])
k = int(ask["user_id"][1:])
held = [%d, *([%d + k * 3600000 + %d * (k not in %s)] if k < %d else [])]
n = sum(ts < ask.get("ts", 1 << 60) for ts in held)
print(json.dumps({"items": [{"id": "x", "score": 9, "own": True}, {"id": "i&j", "score": n, "own": True}, {"id": "y", "score": 0.5}]}, separators=(",", ":")))
"""


@pytest.mark.parametrize("shift, same, sent, off", [
    (0, (), 10, 0), (2 * 3_600_000, (), 10, 10), (-512, (), 10, 10), (2 * 3_600_000, (), 4, 0), (0, (), 0, 0),
    (20_000, (0, 5), 10, 8),  # an export without seconds, with two orders of a whole minute
    (20_000, (0,), 3, 0),  # the same at a shop with three orders
    (3_600_000, (6, 7), 8, 0)])  # the hour that the clocks repeat, and orders after it
def test_purchases_that_the_export_gives_at_another_time(tmp_path, shift, same, sent, off):
    """As when --timezone is missing, or the shop sends seconds that its export lacks: each counts twice. It takes five, and over three times those at their own time (D336)."""
    p = placed(tmp_path, TOOK=TOOK % (T - DAY, T + DAY, shift, same, sent), ROWS="".join(f"c{k},i&j,1,{T + DAY + k * 3_600_000}\n" for k in range(10)))
    with gzip.open(tmp_path / "day1/Shop.test.csv.gz", "wt") as f:
        f.write(f"user_id,parent_asin,rating,timestamp\nc0,i&j,1,{T - DAY}\nc1,x,1,{T}\n")
    r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    said = f"warning: purchases count twice. Your shop sent {off} of the newest ones in orders.csv to the gateway, and each at another time than the export gives, as customer c{min({*range(10)} - {*same})}, item i&j"
    assert (r.stdout.splitlines()[-1].startswith(said)) == ("count twice" in r.stdout) == (off > 0)
    calls = (tmp_path / "log").read_text().splitlines()
    asked = [i for i, c in enumerate(calls) if "/v1/recommend" in c]
    assert asked and max(asked) < next(i for i, c in enumerate(calls) if "/preload" in c)  # which adds the export's own


def test_a_gateway_that_does_not_answer_about_purchases_is_asked_once(tmp_path):
    """200 rows at two seconds each would hold the round up for minutes."""
    p = placed(tmp_path, TOOK="raise SystemExit(28)", ROWS="".join(f"c{k},i,1,{T + DAY + k}\n" for k in range(10)))
    with gzip.open(tmp_path / "day1/Shop.test.csv.gz", "wt") as f:
        f.write(f"user_id,parent_asin,rating,timestamp\nc0,i,1,{T}\n")
    r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
    calls = (tmp_path / "log").read_text().splitlines()
    assert r.returncode == 0 and "count twice" not in r.stdout and sum("/v1/recommend" in c for c in calls) == 1, r.stderr


# Put before TOOK: the first %d answers to a question about every %d. customer come without the history, whose read took too long.
LATE = """
import json, os, sys
k = int(json.loads(sys.argv[1].split(" -d ")[1])["user_id"][1:])
if open(os.environ["LOG"]).read().splitlines().count("curl " + sys.argv[1]) <= %d and k %% %d == 0:
    print('{"items":[{"id":"i&j","score":0.5}],"degraded":["history_unavailable"]}')
    raise SystemExit
"""


@pytest.mark.parametrize("late, every, warns", [(1, 2, True), (99, 1, False)])
def test_an_answer_without_the_history_is_asked_again(tmp_path, late, every, warns):
    """It does not say that the gateway holds no purchase. Ten in a row are no answer, and end the questions at the first."""
    p = placed(tmp_path, TOOK=LATE % (late, every) + TOOK % (T - DAY, T + DAY, 2 * 3_600_000, (), 10), ROWS="".join(f"c{k},i&j,1,{T + DAY + k * 3_600_000}\n" for k in range(10)))
    (tmp_path / "bin/sleep").write_text('#!/bin/bash\necho "sleep $*" >> "$LOG"\n')
    (tmp_path / "bin/sleep").chmod(0o755)
    with gzip.open(tmp_path / "day1/Shop.test.csv.gz", "wt") as f:
        f.write(f"user_id,parent_asin,rating,timestamp\nc0,i&j,1,{T - DAY}\nc1,x,1,{T}\n")
    r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
    calls = (tmp_path / "log").read_text().splitlines()
    assert r.returncode == 0 and steps(calls) == ALL, r.stderr
    if warns:
        assert r.stdout.splitlines()[-1].startswith("warning: purchases count twice. Your shop sent 10 of the newest ones in orders.csv")
    else:
        assert "count twice" not in r.stdout and sum("/v1/recommend" in c for c in calls) == 10 and calls.count("sleep 0.1") == 9


def test_what_it_needs(tmp_path):
    r, calls = weekly(tmp_path, "--whole-list", "--for-sale", "for-sale.csv")
    assert r.returncode == 1 and "usage: weekly.sh [CSV" in r.stderr and calls == []
    for there, says in (("day1/Shop.exported", "the Kafka of deploy/compose.yaml, and it does not run here"), ("compose.yaml", "day1/Shop.exported is missing")):
        (tmp_path / there).write_text("1\n")
        r, calls = weekly(tmp_path)
        assert r.returncode == 1 and says in r.stderr and steps(calls) == [] and not any(" run " in c for c in calls)
        (tmp_path / there).unlink()
    (tmp_path / "day1/bundle/old/manifest.json").unlink()
    (tmp_path / "day1/bundle/old").rmdir()
    r = subprocess.run([SCRIPT, "orders.csv"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1 and ".env gives BUNDLE=day1/bundle/old, which is no directory here" in r.stderr
    assert "mv .env.before .env && docker compose up -d" in r.stderr and "docs/RUNNING.md, The next export by hand" in r.stderr


@pytest.mark.parametrize("then, status, says", [
    ("new", 0, "Started again, the gateway serves week-"),
    ("old", 1, "started again on .env, the gateway does not serve week-"),
])
def test_compose_starts_the_gateway_again_on_the_new_bundle(tmp_path, then, status, says):
    """With deploy/compose.yaml's gateway the round ends with a restart that must serve what .env names."""
    (tmp_path / "compose.yaml").write_text("")
    r, calls = weekly(tmp_path, "orders.csv", THEN=then)
    assert r.returncode == status and says in r.stdout + r.stderr
    assert calls.index("docker compose up -d --no-deps gateway") > next(k for k, c in enumerate(calls) if "/swap" in c)
    assert "BUNDLE=week-" in (tmp_path / ".env").read_text()
    assert "To go back: mv .env.before .env && docker compose up -d --no-deps gateway" in r.stdout + r.stderr


def test_a_signal_while_compose_starts_the_gateway(tmp_path):
    """Ctrl-C goes to every process of the terminal, and docker compose, which takes signals whatever the script does, would leave the gateway stopped."""
    (tmp_path / "compose.yaml").write_text("")
    p = start(tmp_path, "orders.csv", KEPT="0", STARTING="import signal, sys, time; signal.signal(signal.SIGINT, lambda *_: sys.exit(1)); time.sleep(1)")
    once(p, (tmp_path / "starting").exists)
    time.sleep(0.4)
    os.killpg(p.pid, signal.SIGINT)
    r, _ = end(tmp_path, p)
    assert r.returncode == 130 and (tmp_path / "stock").exists() and "stopped by a signal" in r.stderr, r.stderr  # which the gateway writes once it has started


def test_a_signal_while_the_new_gateway_loads(tmp_path):
    (tmp_path / "compose.yaml").write_text("")
    p = start(tmp_path, "orders.csv", LOADING="1")
    once(p, (tmp_path / "loading").exists)
    os.kill(p.pid, signal.SIGTERM)
    r, _ = end(tmp_path, p)
    assert r.returncode == 128 + signal.SIGTERM and "stopped by a signal" in r.stderr and "/bundle/new, the new bundle, and .env names week-" in r.stderr


@pytest.mark.parametrize("killed", [False, True])
def test_two_rounds_at_once(tmp_path, killed):
    """The second would remove the container of the first one's step. After a round that was killed in a step another one goes through."""
    p = start(tmp_path, "orders.csv", SLOW="split")
    once(p, (tmp_path / "running/weekly-tool").exists)
    if killed:
        p.kill()
        p.communicate()
    r = subprocess.run([SCRIPT, "orders.csv"], **placed(tmp_path), capture_output=True, text=True)
    assert (r.returncode == 0) == killed == ("another round runs in this directory" not in r.stderr), r.stderr
    if not killed:
        assert len(r.stderr.splitlines()) == 1 and p.poll() is None and (tmp_path / "running/weekly-tool").exists()
        p.terminate()
        end(tmp_path, p)


def test_no_gateway_answers(tmp_path):
    """The commands that bring back the bundle of .env would fail too, so the message says to start the gateway."""
    r, calls = weekly(tmp_path, "orders.csv", FAIL="metrics")
    assert r.returncode == 1 and steps(calls) == [] and "no gateway answers at localhost:8080. Start it with docker compose up -d" in r.stderr
    assert "admin/swap" not in r.stderr


@pytest.mark.parametrize("held, kept, says", [("3", "0", True), ("3", "3", False), ("0", "0", False)])
def test_a_restart_that_forgets_the_items_out_of_stock(tmp_path, held, kept, says):
    """As without Valkey, where they are in the gateway's memory alone: the last line says that the list must be sent again."""
    (tmp_path / "compose.yaml").write_text("")
    (tmp_path / "stock").write_text(held)
    r, _ = weekly(tmp_path, "orders.csv", KEPT=kept)
    assert r.returncode == 0 and ("out of stock" in r.stdout) == says, r.stderr
    assert not says or r.stdout.splitlines()[-1].startswith("warning: with its restart the gateway has forgotten the list of the items out of stock, which had 3. Send it again")


@pytest.mark.parametrize("settings, says", [
    ({"FAIL": "split"}, ["split failed", "the split of orders.csv failed", AGAIN]),
    ({"ENDS": str(T - DAY)}, ["this export is older than the bundle served", AGAIN]),
    ({"FAIL": "build"}, ["build failed", AGAIN]),
    ({"ANSWER": WARNING}, ["its export lacks some", "so it was taken back", "mv .env.new .env", AGAIN]),
    ({"NOTE": "note: 36 items that first sold in the last 7 days"}, ["The gateway serves week-", "To go back", "note: 36 items"]),
    ({"ANSWER": WARNING, "NOTE": "note: 36 items that first sold in the last 7 days"}, ["its export lacks some", "so it was taken back", "mv .env.new .env", "note: 36 items", AGAIN]),
    ({"ANSWER": WARNING, "NOTE": "note: 36 items that first sold in the last 7 days\nnote: 14 items of for-sale.csv had no rows in the last export's files\nnote: 5 rows were taken as purchases\nwarning: 9 of them first sold in the last 7 days"},
     ["its export lacks some", "so it was taken back", "mv .env.new .env", "note: 36 items", "14 items", "note: 5 rows", "warning: 9", AGAIN]),
    ({"FAIL": "build", "NOTE": "note: 36 items that first sold in the last 7 days"}, ["build failed", "note: 36 items", AGAIN]),
    ({"FAIL": "preload", "NOTE": "note: 36 items that first sold in the last 7 days"}, ["note: 36 items", AGAIN]),
    ({"FAIL": "swap", "NOTE": "note: 36 items that first sold in the last 7 days"}, ["the swap to week-", "note: 36 items", AGAIN]),
])
def test_the_last_lines_hold_the_outcome_and_the_reason(tmp_path, settings, says):
    """README.md's line for cron mails the last lines alone."""
    lines = int(re.search(r"tail -n ([0-9]+)`", README)[1])
    p = subprocess.run([SCRIPT, "orders.csv"], **placed(tmp_path, **settings), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    mailed = "\n".join(p.stdout.splitlines()[-lines:])
    assert all(s in mailed for s in says), mailed


# A gateway whose list for a customer is five items, those of the bundle that it serves.
LISTS = """
import json, sys
ask = json.loads(sys.argv[1].split(" -d ")[1])
if ask["user_id"] == "c9": raise SystemExit(28)
print(json.dumps({"items": [{"id": f"{open('served').read().strip()}-{k}", "score": k} for k in range(ask["k"])]}, separators=(",", ":")))
"""


def test_the_report_at_the_end(tmp_path):
    """After the outcome and before the notes, all in what README.md's line for cron mails: the newest order, what the first ten places hold by each round's own count, and the lists before and now of customers who bought in the week and
    had bought before: c1 to c9 have, new has not, and old did not buy in the week."""
    rows = [("old", T - 5)] + [(f"c{k}", T - 4) for k in range(1, 10)] + [(f"c{k}", T + 5) for k in range(1, 10)] + [("new", T + 6)]
    p = placed(tmp_path, TOOK=LISTS, ROWS="".join(f"{u},i,1,{ts}\n" for u, ts in rows))
    for bundle, held, customers in (("old", 0.047, 1327), ("new", 0.0432, 1360)):
        (tmp_path / bundle).write_text(json.dumps({"build": {"ranker": {"held_out": {"requests": customers, "ranker": held, "retrieval": 0.9}, "ranker": 7}}}, indent=2))
    manifest = tmp_path / "day1/bundle/old/manifest.json"
    manifest.write_text(json.dumps(json.loads(manifest.read_text()) | json.loads((tmp_path / "old").read_text()), indent=2))
    build = """*" build "*) mkdir -p "$(ls -d week-*)/bundle/new"; cp new "$(ls -d week-*)/bundle/new/manifest.json"; printf 'new-1\\tThing\\n' > "$(ls -d week-*)/Shop.names.tsv";"""
    (tmp_path / "bin/docker").write_text(DOCKER.replace('*" build "*)', build))
    notes = ["note: 36 items that first sold in the last 7 days", "note: 14 items of for-sale.csv had no rows in the last export's files", "note: 5 rows were taken as purchases",
             "warning: orders.csv has no order with a customer on 2026-12-20", "warning: 9 of them first sold in the last 7 days"]
    p["env"]["NOTE"] = "\n".join(notes)
    seen = set()
    for _ in range(4):
        (tmp_path / ".env").write_text(ENV)
        (tmp_path / "served").write_text("old")
        for week in tmp_path.glob("week-*"):
            shutil.rmtree(week)
        r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        said, *lists = r.stdout.splitlines()[-15:-5]
        mailed = r.stdout.splitlines()[-int(re.search(r"tail -n ([0-9]+)`", README)[1]):]
        assert mailed[-5:] == notes and any(line.startswith("The gateway serves week-") for line in mailed)
        assert said == ("The newest order in orders.csv is of 2026-09-28 14:13:20 UTC. Of what customers bought next, the first ten places hold 4.3%, counted on "
                        "1360 customers; last week's round said 4.7%, counted on 1327 customers.")
        who = [re.fullmatch("Customer (c[1-9]), who bought this week:", line)[1] for line in lists[::3]]
        assert len(set(who)) == 3
        for customer, before, now in zip(who, lists[1::3], lists[2::3]):
            assert (before, now) == (("  before: no answer", "  now:    no answer") if customer == "c9" else
                                     ("  before: old-0; old-1; old-2; old-3; old-4", "  now:    new-0; Thing; new-2; new-3; new-4"))
        seen |= set(who)
    assert len(seen) > 3


@pytest.mark.parametrize("last, now, says", [(9, 10, True), (10, 9, True), (0, 9, False), (10, 400, False), (None, 9, False)])
def test_a_week_in_which_the_ranker_changes_its_teachers(tmp_path, last, now, says):
    """From 10 customers who can teach it the ranker learns from the shop (D349), and the report says so in the week that crosses the border, either way. A
    bundle without a ranker tells nothing."""
    assert re.search(r"^OF_SMALL, FEW = \[[^]]*\], 10$", (SCRIPT.parents[1] / "tools/bundle/build.py").read_text(), re.MULTILINE)
    p = placed(tmp_path)
    for path, n in ((tmp_path / "day1/bundle/old/manifest.json", last), (tmp_path / "new", now)):
        ranker = {"ranker": {"weights": [1.4], "requests": n, "held_out": {"requests": 7, "ranker": 0.1, "retrieval": 0.1}}}
        path.write_text(json.dumps({"newest_event_ts": T, "build": {} if n is None else ranker}, indent=2))
    (tmp_path / "bin/docker").write_text(DOCKER.replace('*" build "*)', """*" build "*) mkdir -p "$(ls -d week-*)/bundle/new"; cp new "$(ls -d week-*)/bundle/new/manifest.json";"""))
    r = subprocess.run([SCRIPT, "orders.csv"], **p, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    said = [line for line in r.stdout.splitlines() if "could teach the ranker" in line]
    assert [line.split(".")[0] for line in said] == [f"note: {now} of your customers could teach the ranker, and last week {last}"] * says
