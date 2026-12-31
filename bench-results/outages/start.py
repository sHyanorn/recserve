"""Kills the gateway of the deploy/compose.yaml that runs here, and says where the time goes until it answers again.

usage: sudo python3 start.py KILLS    in the directory of compose.yaml, with nothing else running

A line for each kill, in seconds: docker, until the container is started again. files, until the stream state has the -preload files. topic, until it has
the events of Kafka. bundle, until the gateway says that it serves. all, from the kill to the first answer, asked for every 10 ms. Docker waits longer for a
container that ran for less than 10 seconds, so the kills are 11 seconds apart.
"""

import datetime
import http.client
import json
import os
import signal
import statistics
import subprocess
import sys
import time


def said(*command):
    r = subprocess.run(command, capture_output=True, text=True)
    return r.stdout + r.stderr


def answers():
    try:
        c = http.client.HTTPConnection("127.0.0.1", 8080, timeout=1)
        c.request("POST", "/v1/recommend", '{"user_id":"nobody","k":10}')
        return c.getresponse().status == 200
    except OSError:
        return False


def at(text):
    return datetime.datetime.fromisoformat(text[:26].rstrip("Z") + "+00:00").timestamp()


gateway, found = said("docker", "compose", "ps", "-q", "gateway").strip(), []
for _ in range(int(sys.argv[1])):
    killed = time.time()
    os.kill(int(said("docker", "inspect", "-f", "{{.State.Pid}}", gateway)), signal.SIGKILL)
    while answers():
        pass
    while not answers():
        time.sleep(0.01)
    answered = time.time()
    last = {}  # the time of the last line that begins so
    for line in said("docker", "logs", "--since", str(killed), gateway).splitlines():
        for start in ("history preloaded", "stream events read from the topic", "serving"):
            if line.startswith("{") and (entry := json.loads(line))["msg"] == start:
                last[start] = at(entry["time"])
    ends = [killed, at(said("docker", "inspect", "-f", "{{.State.StartedAt}}", gateway).strip()), *last.values()]
    found.append(dict(zip(("docker", "files", "topic", "bundle"), (b - a for a, b in zip(ends, ends[1:])))) | {"all": answered - killed})
    print({k: round(v, 2) for k, v in found[-1].items()}, flush=True)
    time.sleep(11)
print("median", {k: round(statistics.median(f[k] for f in found), 2) for k in found[0]})
