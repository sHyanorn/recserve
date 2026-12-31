"""Starts gateways in turn on one bundle and its files, and says how long each takes until it serves and the most memory that it held.

usage: python3 memory.py DIR TURNS ORT_LIB NAME=BINARY...

DIR has day1 with the three files and one bundle, the newest order an hour old. Valkey is at localhost:6379 and Kafka at localhost:9094, as deploy/compose.yaml
publishes them, Valkey with VALKEY_MEMORY=4gb. One more start before the first turn puts the files into Valkey, as before a kill. Nothing else may run.
"""

import json
import pathlib
import signal
import subprocess
import sys
import time

at, turns, lib, *gateways = sys.argv[1:]
day = pathlib.Path(at) / "day1"
bundle, = (day / "bundle").iterdir()
files = ",".join(str(day / f"Shop.{name}.csv.gz") for name in ("train", "valid", "test"))


def most(pid):
    """The most memory that a process has held, in GiB."""
    line = next(line for line in pathlib.Path(f"/proc/{pid}/status").read_text().splitlines() if line.startswith("VmHWM"))
    return int(line.split()[1]) / 2**20


for turn in range(int(turns) + 1):
    for name, binary in (gateway.split("=") for gateway in (gateways if turn else gateways[:1])):
        begun = time.time()
        p = subprocess.Popen([binary, "-addr", "127.0.0.1:8088", "-bundle", bundle, "-preload", files, "-history-retention", "8760h", "-valkey-addr", "localhost:6379",
                              "-kafka-brokers", "localhost:9094", "-ort-lib", lib], stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
        for line in p.stderr:
            said = json.loads(line)
            if said["msg"] == "history preloaded":
                read = time.time() - begun
            if said["msg"] == "serving":
                print(f"turn {turn}: {name}: files read after {read:.1f} s, serves after {time.time() - begun:.1f} s, {most(p.pid):.2f} GiB at most", flush=True)
                break
        p.send_signal(signal.SIGKILL)
        p.wait()
        time.sleep(5)
