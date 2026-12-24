"""deploy/weekly.sh with a docker and a curl that write down how they are called. scripts/readme-images.sh runs it on the images."""

import json
import os
import pathlib
import signal
import subprocess
import time

import pytest

import compare_bundles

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
case "$*" in *" $SLOW "*) while [ -e "running/$name" ]; do sleep 0.05; done; exit 137 ;; esac
case "$*" in *" $FAIL "*) rm "running/$name"; echo "$FAIL failed" >&2; exit 1 ;; esac
case "$*" in
*" split "*)
  week=${all#* split * }; week=${week%% *}; mkdir -p "$week"; echo "kept: 9 rows"; echo "$NOTE"; echo "Build the bundle, serve it"
  printf 'user_id,parent_asin,rating,timestamp\nu,"i,j",1,%s\nu,i,1,%s\n' $BEGINS $ENDS | gzip > "$week/Shop.test.csv.gz" ;;
*" build "*) echo "build: a note" >&2; echo new ;;
*" compare-bundles "*) echo "$FOUND" ;;
"compose ps "*) echo 0123 ;;
"compose up "*) echo "$THEN" > served ;;
"inspect "*) [ "${*: -1}" = "$STOPS" ] && echo false || echo true ;;
"logs "*) echo "why it stopped" >&2 ;;
esac
rm -f running/weekly-tool
"""
CURL = r"""#!/bin/bash
echo "curl $*" >> "$LOG"
case "$*" in
*/metrics) echo "recserve_bundle_info{model_version=\"$(cat served)\"} 1" ;;
*/readyz) case $STOPS$* in weekly-a*8090* | weekly-b*8091*) exit 7 ;; esac ;;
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
echo "sync $* with $(grep ^BUNDLE= .env)" >> "$LOG"
"""
ENV = "COMPOSE_PROFILES=app\nBUNDLE=day1/bundle/old\nPRELOAD=day1/a,day1/b\nTAG=9.9.9\n"
LOADED = "New orders that it has loaded are right to stay. "
AGAIN = "See to what stopped the round, as said above, before you run it again"
WARNING = '{"model_version":"new","warning":"its export lacks some"}'


def placed(d, **settings):
    """Where a process of weekly.sh runs, and its environment: d, where .env names the bundle day1/bundle/old, whose data ends at T and which has learned from
    orders up to 40 days before."""
    (d / "day1/bundle/old").mkdir(parents=True)
    (d / "day1/bundle/old/manifest.json").write_text(
        json.dumps({"train_cutoff_ts": T - 40 * DAY, "newest_event_ts": T, "build": {"vectors": {"train_cutoff_ts": 5}}}, indent=2))
    (d / ".env").write_text(ENV)
    (d / "served").write_text(settings.pop("SERVED", "old"))
    for name, text in (("docker", DOCKER), ("curl", CURL), ("sync", SYNC)):
        (d / "bin" / name).parent.mkdir(exist_ok=True)
        (d / "bin" / name).write_text(text)
        (d / "bin" / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{d / 'bin'}:{os.environ['PATH']}", "LOG": str(d / "log"), "FAIL": "-", "SLOW": "-", "STOPS": "-", "THEN": "new",
           "NOTE": "", "SWAPPING": "", "BEGINS": str(T - 39 * DAY), "ENDS": str(T + 7 * DAY), "FOUND": compare_bundles.verdict(-1, 1),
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
    names = (" split ", " build ", "--name weekly-a", "--name weekly-b", " compare-bundles ", "/preload", "/swap")
    return [n.split()[-1] for c in calls for n in names if n in c and not c.startswith("docker rm")]


ALL = ["split", "build", "weekly-a", "weekly-b", "compare-bundles", "/preload", "/swap"]


@pytest.mark.parametrize("found", [compare_bundles.verdict(1, 2), compare_bundles.verdict(-1, 1)])
def test_a_round(tmp_path, found):
    """Also where the file cannot tell: what the comparison says and what the script does are one."""
    r, calls = weekly(tmp_path, "orders.csv", "--for-sale", "for-sale.csv", FOUND=found)
    assert r.returncode == 0, r.stderr
    assert steps(calls) == ALL and found in r.stdout and "kept: 9 rows" in r.stdout and "a note" in r.stderr
    split, build, preload, a, b, _, swap = (next(c for c in calls if n in c) for n in (
        " split ", " build ", "/preload", "--name weekly-a", "--name weekly-b", " compare-bundles ", "/swap"))
    week = next(p for p in split.split() if p.startswith("week-"))
    assert split.endswith(f"ghcr.io/shyanorn/recserve-bundle:9.9.9 split orders.csv {week} --for-sale for-sale.csv")
    files = [f"{week}/Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
    assert build.endswith("--retention 365")
    assert preload.endswith('{"files":["%s"]}' % '","'.join(files))
    assert "-bundle day1/bundle/old " in a and f"-bundle {week}/bundle/new " in b and all("-preload " + ",".join(files) in c for c in (a, b))
    assert swap.endswith('{"bundle":"%s/bundle/new"}' % week)
    assert (tmp_path / ".env").read_text() == f"COMPOSE_PROFILES=app\nTAG=9.9.9\nBUNDLE={week}/bundle/new\nPRELOAD={','.join(files)}\n"
    assert (tmp_path / ".env.before").read_text() == ENV
    assert """To go back: mv .env.before .env && curl -s localhost:8081/v1/admin/swap -d '{"bundle":"day1/bundle/old"}'""" in r.stdout


def test_a_power_cut_costs_no_bundle_that_env_names(tmp_path):
    """Everything is on the disk before .env names the new bundle, and then .env is."""
    r, calls = weekly(tmp_path, "orders.csv")
    assert r.returncode == 0, r.stderr
    named = next(line for line in (tmp_path / ".env").read_text().splitlines() if line.startswith("BUNDLE="))
    synced = [c for c in calls if c.startswith("sync")]
    assert synced == ["sync  with BUNDLE=day1/bundle/old", f"sync .env with {named}"] and "/bundle/new" in named
    assert calls.index(synced[0]) > max(i for i, c in enumerate(calls) if "/swap" in c)


def test_only_a_bundle_that_does_worse_is_kept_out(tmp_path):
    says = {v: compare_bundles.verdict(*v) for v in ((1, 2), (-1, 1), (-2, -1))}
    assert ["Keep A." in s for s in says.values()] == [False, False, True] and "unless B has newer orders" in says[-1, 1]


@pytest.mark.parametrize("last, settings, says", [
    (None, {"SERVED": "another"}, "does not serve day1/bundle/old, which .env names"),
    ("split", {"FAIL": "split"}, "split failed"),
    ("split", {"ENDS": str(T - DAY)}, "this export is older than the bundle served: it ends at 2026-09-20 14:13:20 UTC, and the data of day1/bundle/old "
                                      "at 2026-09-21 14:13:20 UTC"),
    ("split", {"BEGINS": str(T - 40 * DAY)}, "An export that reaches further back than the one before does this"),
    ("build", {"FAIL": "build"}, "build failed"),
    ("/preload", {"FAIL": "preload"}, ""),
    ("weekly-b", {"FAIL": "weekly-b"}, "weekly-b failed"),
    ("weekly-b", {"STOPS": "weekly-a"}, "why it stopped\nweekly.sh: a gateway for the comparison does not start on day1/bundle/old, which is served"),
    ("weekly-b", {"STOPS": "weekly-b"}, "why it stopped\nweekly.sh: a gateway for the comparison does not start on week-"),
    ("compare-bundles", {"FAIL": "compare-bundles"}, "could not be compared"),
    ("compare-bundles", {"FOUND": compare_bundles.verdict(-2, -1)}, "does worse than A, day1/bundle/old"),
    ("/swap", {"FAIL": "swap"}, 'the swap to week-'),
])
def test_a_step_that_fails_leaves_the_bundle(tmp_path, last, settings, says):
    r, calls = weekly(tmp_path, "orders.csv", **settings)
    assert r.returncode != 0 and steps(calls) == (ALL[: ALL.index(last) + 1] if last else []) and says in r.stderr
    assert (tmp_path / ".env").read_text() == ENV and not (tmp_path / ".env.before").exists()
    if last:
        # Until the comparison has let the new bundle pass nothing reaches the gateway that serves.
        assert r.stderr.splitlines()[-1] == "weekly.sh: the gateway serves day1/bundle/old, as before. " + (
            LOADED if last in ("/preload", "/swap") else "") + AGAIN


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


def test_a_swap_back_that_fails(tmp_path):
    r, _ = weekly(tmp_path, "orders.csv", ANSWER=WARNING, FAIL="back")
    assert "no such bundle" in r.stdout
    assert r.returncode == 1 and "the swap back failed" in r.stderr and (tmp_path / ".env").read_text() == ENV
    assert "/bundle/new, the new bundle, and .env names day1/bundle/old. To go back to day1/bundle/old: curl -s localhost:8081" in r.stderr
    assert "so it was taken back" not in r.stderr


@pytest.mark.parametrize("sent, whole_group", [(signal.SIGTERM, False), (signal.SIGINT, True), (signal.SIGHUP, False)])
@pytest.mark.parametrize("step", ["split", "build", "compare-bundles"])
def test_a_signal_during_a_step(tmp_path, step, sent, whole_group):
    """From kill, or from Ctrl-C, which every process of the terminal gets: it ends at once, says what is served and leaves no container."""
    p = start(tmp_path, "orders.csv", SLOW=step)
    once(p, lambda: (tmp_path / "running/weekly-tool").exists() and f" {step} " in (tmp_path / "log").read_text())
    (os.killpg if whole_group else os.kill)(p.pid, sent)
    r, calls = end(tmp_path, p)
    assert r.returncode == 128 + sent and steps(calls)[-1] == step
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


def test_what_it_needs(tmp_path):
    r, calls = weekly(tmp_path)
    assert r.returncode == 1 and "usage: weekly.sh CSV" in r.stderr and calls == []
    (tmp_path / "day1/bundle/old/manifest.json").unlink()
    (tmp_path / "day1/bundle/old").rmdir()
    r = subprocess.run([SCRIPT, "orders.csv"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1 and ".env gives BUNDLE=day1/bundle/old, which is no directory here" in r.stderr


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


@pytest.mark.parametrize("settings, says", [
    ({"FAIL": "split"}, ["the split of orders.csv failed", AGAIN]),
    ({"ENDS": str(T - DAY)}, ["this export is older than the bundle served", AGAIN]),
    ({"STOPS": "weekly-a"}, ["why it stopped", "does not start on day1/bundle/old", AGAIN]),
    ({"FAIL": "compare-bundles"}, ["compare-bundles failed", "could not be compared", AGAIN]),
    ({"FOUND": compare_bundles.verdict(-2, -1)}, ["does worse than A", AGAIN]),
    ({"ANSWER": WARNING}, ["its export lacks some", "so it was taken back", "mv .env.new .env", AGAIN]),
    ({"NOTE": "note: 36 items that first sold in the last 7 days"}, ["The gateway serves week-", "To go back", "note: 36 items"]),
])
def test_the_last_lines_hold_the_outcome_and_the_reason(tmp_path, settings, says):
    """README.md's line for cron mails the last lines alone."""
    lines = int(README.split("tail -n ")[1].split()[0])
    p = subprocess.run([SCRIPT, "orders.csv"], **placed(tmp_path, **settings), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    mailed = "\n".join(p.stdout.splitlines()[-lines:])
    assert all(s in mailed for s in says), mailed
