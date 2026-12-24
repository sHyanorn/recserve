"""deploy/weekly.sh with a docker and a curl that write down how they are called. scripts/readme-images.sh runs it on the images."""

import os
import pathlib
import subprocess

import pytest

import compare_bundles

SCRIPT = pathlib.Path(__file__).parents[2] / "deploy/weekly.sh"
DOCKER = r"""#!/bin/bash
echo "docker $*" >> "$LOG"
case "$*" in *" $FAIL "*) echo "$FAIL failed" >&2; exit 1 ;; esac
case "$*" in
*" split "*) echo "kept: 9 rows"; echo "Build the bundle, serve it" ;;
*" build "*) echo "build: a note" >&2; echo new ;;
*" compare-bundles "*) echo "$FOUND" ;;
"compose ps "*) echo 0123 ;;
"compose up "*) touch restarted ;;
esac
"""
CURL = r"""#!/bin/bash
echo "curl $*" >> "$LOG"
case "$*" in
*/metrics) [ ! -f restarted ] || SERVED=$THEN; echo "recserve_bundle_info{model_version=\"$SERVED\"} 1" ;;
*/preload*) [ "$FAIL" != preload ] || exit 22; echo '{"events":9}' ;;
*/swap*) [ "$FAIL" != swap ] || { echo '{"error":"a file is missing"}'; exit 22; }; echo "$ANSWER" ;;
esac
"""
ENV = "COMPOSE_PROFILES=app\nBUNDLE=day1/bundle/old\nPRELOAD=day1/a,day1/b\nTAG=9.9.9\n"


def weekly(d, *args, **settings):
    """weekly.sh in d, where .env names the bundle day1/bundle/old: how it ended, and the commands it ran."""
    (d / "day1/bundle/old").mkdir(parents=True)
    (d / ".env").write_text(ENV)
    for name, text in (("docker", DOCKER), ("curl", CURL)):
        (d / "bin" / name).parent.mkdir(exist_ok=True)
        (d / "bin" / name).write_text(text)
        (d / "bin" / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{d / 'bin'}:{os.environ['PATH']}", "LOG": str(d / "log"), "FAIL": "-", "SERVED": "old", "THEN": "new",
           "FOUND": compare_bundles.verdict(-1, 1), "ANSWER": '{"model_version":"new"}', **settings}
    r = subprocess.run([SCRIPT, *args], cwd=d, env=env, capture_output=True, text=True)
    return r, (d / "log").read_text().splitlines() if (d / "log").exists() else []


def steps(calls):
    """The calls by the step of the round each belongs to."""
    names = ("/metrics", " split ", " build ", "/preload", "--name weekly-a", "--name weekly-b", " compare-bundles ", "/swap")
    return [n.split()[-1] for c in calls for n in names if n in c and not c.startswith("docker rm")]


ALL = ["/metrics", "split", "build", "/preload", "weekly-a", "weekly-b", "compare-bundles", "/swap"]


@pytest.mark.parametrize("found", [compare_bundles.verdict(1, 2), compare_bundles.verdict(-1, 1)])
def test_a_round(tmp_path, found):
    r, calls = weekly(tmp_path, "orders.csv", "--for-sale", "for-sale.csv", FOUND=found)
    assert r.returncode == 0, r.stderr
    assert steps(calls) == ALL and found in r.stdout and "kept: 9 rows" in r.stdout and "a note" in r.stderr
    week = next(p for p in calls[1].split() if p.startswith("week-"))
    assert calls[1].endswith(f"ghcr.io/shyanorn/recserve-bundle:9.9.9 split orders.csv {week} --for-sale for-sale.csv")
    files = [f"{week}/Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
    assert calls[2].endswith("--retention 365")
    assert calls[3].endswith('{"files":["%s"]}' % '","'.join(files))
    a, b = (next(c for c in calls if f"--name weekly-{x}" in c) for x in "ab")
    assert "-bundle day1/bundle/old " in a and f"-bundle {week}/bundle/new " in b and all("-preload " + ",".join(files) in c for c in (a, b))
    assert calls[-2].endswith('{"bundle":"%s/bundle/new"}' % week) and calls[-1] == "docker rm -f weekly-a weekly-b"
    assert (tmp_path / ".env").read_text() == f"COMPOSE_PROFILES=app\nTAG=9.9.9\nBUNDLE={week}/bundle/new\nPRELOAD={','.join(files)}\n"
    assert (tmp_path / ".env.before").read_text() == ENV
    assert """To go back: mv .env.before .env && curl -s localhost:8081/v1/admin/swap -d '{"bundle":"day1/bundle/old"}'""" in r.stdout


@pytest.mark.parametrize("last, settings, says", [
    ("/metrics", {"SERVED": "another"}, "does not serve day1/bundle/old, which .env names"),
    ("split", {"FAIL": "split"}, "split failed"),
    ("build", {"FAIL": "build"}, "build failed"),
    ("/preload", {"FAIL": "preload"}, ""),
    ("weekly-b", {"FAIL": "weekly-b"}, "weekly-b failed"),
    ("compare-bundles", {"FAIL": "compare-bundles"}, "could not be compared"),
    ("compare-bundles", {"FOUND": compare_bundles.verdict(-2, -1)}, "does worse than day1/bundle/old"),
    ("/swap", {"FAIL": "swap"}, 'the swap to week-'),
])
def test_a_step_that_fails_leaves_the_bundle(tmp_path, last, settings, says):
    r, calls = weekly(tmp_path, "orders.csv", **settings)
    assert r.returncode != 0 and steps(calls) == ALL[: ALL.index(last) + 1] and says in r.stderr
    assert (tmp_path / ".env").read_text() == ENV and not (tmp_path / ".env.before").exists()
    if last != "/metrics":
        assert "stopped before the swap: the gateway serves day1/bundle/old as before" in r.stderr
        assert calls[-1] == "docker rm -f weekly-a weekly-b"


def test_a_warning_of_the_swap(tmp_path):
    """The new bundle is served, .env still names the old one, and the output says how to go back and how to stay."""
    r, calls = weekly(tmp_path, "orders.csv", ANSWER='{"model_version":"new","warning":"its export lacks some"}')
    assert r.returncode == 1 and steps(calls) == ALL and "its export lacks some" in r.stdout
    assert """To go back: curl -s localhost:8081/v1/admin/swap -d '{"bundle":"day1/bundle/old"}'""" in r.stderr
    assert "to keep it, write BUNDLE=week-" in r.stderr and "stopped before the swap" not in r.stderr
    assert (tmp_path / ".env").read_text() == ENV


def test_what_it_needs(tmp_path):
    r, calls = weekly(tmp_path)
    assert r.returncode == 1 and "usage: weekly.sh CSV" in r.stderr and calls == []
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
