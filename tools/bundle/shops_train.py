"""Trains the sequence models of the comparison of
docs/registration/shop-comparison.md, here or on a rented machine, with
nothing but Python's standard library until uv is there.

usage: shops_train.py pack WORK PACK valid|rest SHOP... [--max-epochs N]
       shops_train.py run PACK [--at-once N]
       shops_train.py remote PACK SLOTS USER@HOST [--port N] [--identity FILE] [--at-once N]
       shops_train.py all WORK SLOTS USER@HOST [--port N] [--identity FILE] [--at-once N] [--max-epochs N]

pack writes the tar PACK: this file, the list of trainings and, for each
input, the train file of split.py with the customer, the item and the time
alone. valid holds the six settings of the validation period, rest what
follows the choice in bench-results/shops/chosen.json: the checks with other
orders of lines, and the test period's three seeds. An input of the test
period holds only orders from before its cut.

run is for the machine that trains. It installs uv and git if they are
missing, fetches seqrec-lab at COMMIT, installs it for the graphics card, or
for the CPU without one, compares and exports each training that has no
export yet, and writes them all to PACK.exports.tar. The same command goes on
after a stop.

remote does it all over ssh: it copies PACK, starts run, which outlives the
connection, follows its log and unpacks the exports into
SLOTS/SHOP/PERIOD-ORDER/SETTING.SEED, or SLOTS/SHOP/test for the test
period. The same command goes on after a stop.

all does the whole comparison's trainings with one machine and lets it wait
as little as it can: while it trains the next shop's six settings, this
computer serves and scores the last one's on the validation period, writes
the choice, and has what follows from it trained next. The answers of the
other systems must be there. The same command goes on after a stop.
"""

import argparse
import concurrent.futures
import csv
import gzip
import hashlib
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

REPOSITORY = "https://github.com/sHyanorn/seqrec-lab"
COMMIT = "8b550fcb84fb08279f32c2a84fa65b51708b0e62"
SHOPS = ("uci", "cosmetics", "electronics")
# The registered settings by number: the loss, the dataset that seqrec-lab tuned the settings on, and the least number of
# different items of a customer, and of such customers of an item, that the model learns from. The first is what
# seqrec-lab's README advises.
SETTINGS = {1: ("sasrec-ce", "video-games", 5), 2: ("sasrec-ce", "video-games", 2), 3: ("sasrec-ss", "video-games", 5),
            4: ("sasrec-ss", "video-games", 2), 5: ("sasrec-ce", "ml-1m", 2), 6: ("sasrec-ce", "steam", 2)}


def trainings(shop, what, chosen):
    """(period, order, setting, seed) of each training."""
    if what == "valid":
        return [("valid", 1, n, 1) for n in SETTINGS]
    n = chosen[shop]["sequence"]
    return [("valid", 2, n, 1), ("valid", 0, n, 1), *(("test", 1, n, seed) for seed in (1, 2, 3))]


def pack(work, out, what, shops_named, max_epochs):
    import shops

    chosen = json.loads(shops.CHOSEN.read_text()) if what == "rest" else None
    jobs, inputs = [], {}
    for shop in shops_named:
        for period, order, n, seed in trainings(shop, what, chosen):
            arm, tuned, core = SETTINGS[n]
            at = shops.prepare(work, shop, period, order)
            data = f"data/{shop}-{period}-{order}.csv"
            inputs[data] = at
            jobs.append({"data": data, "arm": arm, "settings": tuned, "core": core, "seed": seed, "max_epochs": max_epochs,
                         "export": f"{shop}/{'test' if period == 'test' else at.name}/{n}.{seed}"})
    with tarfile.open(out, "w:gz") as tar:
        for data, at in inputs.items():
            made = at / "train.csv"
            if not made.exists():
                with gzip.open(shops.split_files(at) / "Shop.train.csv.gz", "rt", newline="") as f, open(made.with_suffix(".new"), "w", newline="") as g:
                    w = csv.writer(g)
                    w.writerow(["user_id", "item_id", "timestamp"])
                    w.writerows((r["user_id"], r["parent_asin"], r["timestamp"]) for r in csv.DictReader(f))
                made.with_suffix(".new").rename(made)
            tar.add(made, data)
        listed = out.with_suffix(".jobs.json")
        listed.write_text(json.dumps(jobs, indent=1))
        tar.add(listed, "jobs.json")
        tar.add(__file__, "shops_train.py")
        listed.unlink()
    print(f"{out}: {len(jobs)} trainings on {len(inputs)} files, {out.stat().st_size / 1e6:.0f} MB")


def ready(at):
    """seqrec-lab at COMMIT, installed in at/seqrec-lab; returns its command."""
    if not shutil.which("git"):
        subprocess.run("apt-get update -q && apt-get install -y -q git", shell=True, check=True)
    uv = shutil.which("uv") or at / "uv/bin/uv"
    if not os.path.exists(uv):
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", at / "uv", "uv"], check=True)
    code = at / "seqrec-lab"
    subprocess.run(["git", "init", "-q", code], check=True)
    if subprocess.run(["git", "-C", code, "rev-parse", "-q", "--verify", "HEAD"], capture_output=True, text=True).stdout.strip() != COMMIT:
        subprocess.run(["git", "-C", code, "fetch", "-q", "--depth", "1", REPOSITORY, COMMIT], check=True)
        subprocess.run(["git", "-C", code, "checkout", "-q", COMMIT], check=True)
    card = shutil.which("nvidia-smi") and not subprocess.run(["nvidia-smi"], capture_output=True).returncode
    subprocess.run([uv, "sync", "-q", "--locked", "--extra", "cu132" if card else "cpu"], cwd=code, check=True)
    return [str(code / ".venv/bin/seqrec")]


def train(at, seqrec, job):
    """One training, unless its export is there."""
    done = at / "exports" / job["export"]
    if done.exists():
        return
    name = job["export"].replace("/", "-")
    own, started = at / "runs" / name, time.time()
    data, threads = at / job["data"], os.cpu_count() or 1
    compare = [*seqrec, "compare", data, "--arms", job["arm"], "mostpop", "--settings", job["settings"], "--seeds", job["seed"],
               "--validation-only", "--dir", own, "--core", job["core"], *(["--max-epochs", job["max_epochs"]] if job["max_epochs"] else [])]
    export = [*seqrec, "export-model", data, "--arm", job["arm"], "--seed", job["seed"], "--dir", own, "--core", job["core"]]
    (at / "logs").mkdir(exist_ok=True)
    with open(at / "logs" / name, "a") as log:
        shutil.rmtree(own / "export", ignore_errors=True)  # what a stop may have left
        for command in (compare, export):
            subprocess.run([str(a) for a in command], cwd=at / "seqrec-lab", stdout=log, stderr=log, check=True,
                           env=os.environ | {"PYTHONUNBUFFERED": "1"})
    [made] = (own / "export").iterdir()
    (made / "training.json").write_text(json.dumps(job | {"commit": COMMIT, "seconds": round(time.time() - started), "threads": threads}))
    done.parent.mkdir(parents=True, exist_ok=True)
    made.rename(done)
    print(f"{job['export']}: {time.time() - started:.0f} s", flush=True)


def exports_of(pack):
    return pack.with_suffix(".exports.tar")


def run(pack, at_once):
    at = pack.with_suffix("")
    with tarfile.open(pack) as tar:
        tar.extractall(at, filter="data")
    seqrec, jobs = ready(at), json.loads((at / "jobs.json").read_text())
    failed = []
    with concurrent.futures.ThreadPoolExecutor(at_once) as ex:
        for job, result in [(job, ex.submit(train, at, seqrec, job)) for job in jobs]:
            try:
                result.result()
            except (OSError, ValueError, subprocess.CalledProcessError) as err:
                failed.append(job["export"])
                print(f"{job['export']}: failed, {err}: logs/{job['export'].replace('/', '-')}", flush=True)
    if failed:
        sys.exit(f"{len(failed)} of {len(jobs)} trainings failed; the same command tries them again")
    out = exports_of(pack)
    with tarfile.open(out.with_suffix(".new"), "w") as tar:
        tar.add(at / "exports", ".")
    out.with_suffix(".new").rename(out)
    print(f"all {len(jobs)} trainings done", flush=True)


def remote(pack, slots, host, port, identity, at_once):
    options = ["-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=30", *(["-i", identity] if identity else [])]

    def ssh(command, **kwargs):
        return subprocess.run(["ssh", *options, "-p", str(port), host, command], stdout=subprocess.PIPE, text=True, **kwargs).stdout

    def copy(a, b):
        subprocess.run(["scp", "-q", *options, "-P", str(port), a, b], check=True)

    digest = hashlib.sha256(pack.read_bytes()).hexdigest()
    there, log = f"shops/{pack.name}", f"shops/{pack.name}.log"
    ssh("mkdir -p shops", check=True)
    if digest not in ssh(f"sha256sum {shlex.quote(there)} 2>/dev/null; true", check=True):
        copy(pack, f"{host}:{there}")
        copy(__file__, f"{host}:shops/shops_train.py")
    # A process that still trains is followed, any other started again; run skips what is done.
    alive = f"kill -0 $(cat {shlex.quote(there)}.pid 2>/dev/null) 2>/dev/null"
    ssh(f"{alive} || (nohup python3 shops/shops_train.py run {shlex.quote(there)} --at-once {at_once} > {shlex.quote(log)} 2>&1 < /dev/null & "
        f"echo $! > {shlex.quote(there)}.pid)", check=True)
    seen, running = 0, True
    while running:
        time.sleep(10)
        out = ssh(f"tail -c +{seen + 1} {shlex.quote(log)}; {alive} && printf '\\1' || printf '\\2'")
        if out[-1:] not in ("\1", "\2"):
            continue  # the connection broke; the training does not depend on it
        seen, running = seen + len(out[:-1].encode()), out[-1] == "\1"
        print(out[:-1], end="", flush=True)
    if not ssh(f"tail -n 1 {shlex.quote(log)}").startswith("all "):
        sys.exit(f"the machine stopped before the end: {log} there")
    back = exports_of(pack)
    copy(f"{host}:{exports_of(pathlib.PurePosixPath(there))}", back)
    unpack(back, slots)


def scored(work, slots, shop, at_once):
    """The six settings of a shop served on the validation period, and the
    choice among them written beside the other shops'."""
    import shops

    at = work / shop / "valid-1"
    with concurrent.futures.ThreadPoolExecutor(at_once) as ex:
        list(ex.map(lambda n: shops.run(at, "sequence", n, 1, slots / shop / "valid-1"), SETTINGS))
    chosen = json.loads(shops.CHOSEN.read_text()) if shops.CHOSEN.exists() else {}
    shops.CHOSEN.parent.mkdir(parents=True, exist_ok=True)
    shops.CHOSEN.write_text(json.dumps(chosen | shops.choose(work, names=[shop]), indent=1) + "\n")


def everything(work, slots, train_pack, max_epochs, at_once):
    """Every shop's trainings through train_pack(PACK), one pack at a time.
    A shop's second pack waits for its choice, which is made while another
    pack trains. The shop whose settings are served fastest comes last, since
    the machine waits for that one alone."""
    order = ("electronics", "cosmetics", "uci")

    def packed(shop, what):
        out = work / f"{shop}-{what}.tar"
        pack(work, out, what, [shop], max_epochs)
        train_pack(out)

    with concurrent.futures.ThreadPoolExecutor(1) as here:
        choices = []
        for shop in order:
            packed(shop, "valid")
            choices.append((shop, here.submit(scored, work, slots, shop, at_once)))
        for shop, choice in choices:
            choice.result()
            packed(shop, "rest")


def unpack(exports, slots):
    slots.mkdir(parents=True, exist_ok=True)
    with tarfile.open(exports) as tar:
        tar.extractall(slots, filter="data")
    print(f"{slots}: {len(list(slots.glob('*/*/*/manifest.json')))} exports")


def main():
    p = argparse.ArgumentParser(description="Trains the sequence models of the comparison on shops' orders.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("pack")
    c.add_argument("work", type=pathlib.Path)
    c.add_argument("pack", type=pathlib.Path)
    c.add_argument("what", choices=["valid", "rest"])
    c.add_argument("shops", nargs="+", choices=SHOPS)
    c.add_argument("--max-epochs", type=int, help="for a dry run")
    for command in ("run", "remote", "all"):
        c = sub.add_parser(command)
        c.add_argument("work" if command == "all" else "pack", type=pathlib.Path)
        if command == "all":
            c.add_argument("--max-epochs", type=int, help="for a dry run")
        if command != "run":
            c.add_argument("slots", type=pathlib.Path)
            c.add_argument("host")
            c.add_argument("--port", type=int, default=22)
            c.add_argument("--identity")
        c.add_argument("--at-once", type=int, default=1, help="trainings at a time")
    c = sub.add_parser("unpack")
    c.add_argument("pack", type=pathlib.Path)
    c.add_argument("slots", type=pathlib.Path)
    a = p.parse_args()
    if a.command == "pack":
        pack(a.work.resolve(), a.pack.resolve(), a.what, a.shops, a.max_epochs)
    elif a.command == "run":
        run(a.pack.resolve(), a.at_once)
    elif a.command == "remote":
        remote(a.pack.resolve(), a.slots.resolve(), a.host, a.port, a.identity, a.at_once)
    elif a.command == "all":
        slots = a.slots.resolve()
        everything(a.work.resolve(), slots, lambda out: remote(out, slots, a.host, a.port, a.identity, a.at_once), a.max_epochs, os.cpu_count() or 1)
    else:
        unpack(a.pack.resolve(), a.slots.resolve())


if __name__ == "__main__":
    main()
