"""How long customers wait while a build runs beside the gateway on one machine, as in weekly.sh (docs/DECISIONS.md D196).

usage: beside.py SHOP OUT GATEWAY_IMAGE SIDE=OPTIONS...     from the repository's root, with bin/loadgen

SHOP is a shop on which run.py has made before-1/day1 and the bundles. The gateway serves SHOP/a in a container. Each SIDE is run
three times, in turn: OPTIONS are those of docker run and the image of the bundle tools, or nothing for no build. bin/loadgen sends 50
recommendations a second, each followed by its event: 10 s of them while ALS fits the vectors, from 6 s after its line, and 30 s of
them in the ranker's step, from 60 s after its line; then the build is ended. OUT/<side>-<round>-<step>.csv.gz is bin/loadgen's sample of each request.
"""
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

shop, out, image, sides = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]), sys.argv[3], [s.split("=", 1) for s in sys.argv[4:]]
files = [f"before-1/day1/Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
out.mkdir(parents=True, exist_ok=True)


def docker(*args, **more):
    return subprocess.run(["docker", *args], check=True, capture_output=True, text=True, **more).stdout


def load(name, warmup, seconds):
    subprocess.run(["bin/loadgen", "-addr", "localhost:8080", "-split", shop / files[2], "-stream", "-rate", "50", "-k", "10", "-warmup", f"{warmup}s",
                    "-duration", f"{seconds}s", "-samples", out / f"{name}.csv.gz"], check=True, stdout=subprocess.DEVNULL)


docker("run", "-d", "--name", "beside-gateway", "-v", f"{shop}:/data:ro", "-p", "127.0.0.1:8080:8080", image, "-bundle", f"bundles/{(shop / 'a').read_text()}",
       "-history-retention", "8760h", "-cache-size", "0", "-preload", ",".join(files[:2]))
try:
    while True:
        try:
            urllib.request.urlopen("http://127.0.0.1:8080/readyz")
            break
        except OSError:
            time.sleep(1)
    load("warm", 1, 20)
    for n in (1, 2, 3):
        for side, options in sides:
            if not options:
                load(f"{side}-{n}-als", 6, 10)
                load(f"{side}-{n}-ranker", 1, 30)
                continue
            p = subprocess.Popen(["docker", "run", "--rm", "--name", "beside-tool", "-v", f"{shop}:/data", *options.split(), "build", "before-1/day1", "beside",
                                  "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", "14", "--recency", "--retention", "365"],
                                 stderr=subprocess.PIPE, text=True)
            for line in p.stderr:
                if "fitting the vectors" in line:
                    load(f"{side}-{n}-als", 6, 10)
                elif "training the ranker" in line:
                    load(f"{side}-{n}-ranker", 60, 30)
                    break
            docker("rm", "-f", "beside-tool")
            p.wait()
finally:
    docker("rm", "-f", "beside-gateway")
