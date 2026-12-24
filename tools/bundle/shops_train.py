"""Trains the sequence models of the comparison of
docs/registration/shop-comparison.md on a machine that nobody has to log in
to, and brings the models here.

usage: shops_train.py machine DIR [--hours 10] [--port 8000] [--shops SHOP...] [--max-epochs N]
                      [--choices REPOSITORY BRANCH]
       shops_train.py follow WORK SLOTS URL [--shops SHOP...]

machine runs on the machine with the graphics card, from a clone of this
repository at the commit wanted, with nothing but Python, git and HTTPS. It
downloads the shops' data and cuts the train files itself, as shops.py does
anywhere, installs seqrec-lab at COMMIT, and compares and exports the six
settings of each shop. Then it looks every half minute for the choice in
bench-results/shops/chosen.json on BRANCH and trains what follows from it: the
checks with other orders of lines and the test period's three seeds. Of the
test period it reads the lines before the cut alone. It keeps everything in
DIR, and the same command goes on after a stop.

It serves on the port, to read only, its log, and for each shop and part a
tar of the exports with its SHA-256. It takes no upload and holds no key.
Once all is trained it serves for half an hour more and ends. HOURS after its
first start it ends whatever it does.

follow runs here. It prints the machine's log, fetches each tar in pieces,
since a proxy may cut a connection short, checks it against its SHA-256 and
the exports against the train files made here, and unpacks them into
SLOTS/SHOP/PERIOD-ORDER/SETTING.SEED, or SLOTS/SHOP/test for the test period.
It serves and scores a shop's six settings on the validation period, and
commits and pushes the choice, for the machine to find. The same command goes
on after a stop.
"""

import argparse
import concurrent.futures
import contextlib
import csv
import gzip
import hashlib
import http.client
import http.server
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request

SEQREC = "https://github.com/sHyanorn/seqrec-lab"
COMMIT = "02999530247b9be83b301520d573a097d9071be3"
RECSERVE = "https://github.com/sHyanorn/recserve"
CHOSEN = "bench-results/shops/chosen.json"
SHOPS = ("uci", "electronics", "cosmetics")  # the fastest first, since it tells how long the others take
# The registered settings by number: the loss, the dataset that seqrec-lab tuned the settings on, and the least number of
# different items of a customer, and of such customers of an item, that the model learns from. The first is what
# seqrec-lab's README advises.
SETTINGS = {1: ("sasrec-ce", "video-games", 5), 2: ("sasrec-ce", "video-games", 2), 3: ("sasrec-ss", "video-games", 5),
            4: ("sasrec-ss", "video-games", 2), 5: ("sasrec-ce", "ml-1m", 2), 6: ("sasrec-ce", "steam", 2)}
POLL = 30  # seconds between two looks at the choice, or at the machine
LINGER = 1800  # seconds that the machine serves once all is trained
PIECE = 8 << 20  # bytes of a tar fetched at once
HERE = pathlib.Path(__file__).resolve().parent


def trainings(part, setting):
    """(period, order, setting, seed) of each training of a shop's part."""
    if part == "valid":
        return [("valid", 1, n, 1) for n in SETTINGS]
    return [("valid", 2, setting, 1), ("valid", 0, setting, 1), *(("test", 1, setting, seed) for seed in (1, 2, 3))]


def place(shop, period, order, setting, seed):
    """Where shops.py looks for the export, under SLOTS."""
    return f"{shop}/{'test' if period == 'test' else f'{period}-{order}'}/{setting}.{seed}"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while piece := f.read(1 << 20):
            h.update(piece)
    return h.hexdigest()


def train_file(work, shop, period, order):
    """The customer, the item and the time of split.py's train file, for the
    period and order of lines. It needs the packages of uv.lock."""
    import shops

    at = shops.prepare(work, shop, period, order)
    made = at / "train.csv"
    if not made.exists():
        with gzip.open(shops.split_files(at) / "Shop.train.csv.gz", "rt", newline="") as f, open(made.with_suffix(".new"), "w", newline="") as g:
            w = csv.writer(g)
            w.writerow(["user_id", "item_id", "timestamp"])
            w.writerows((r["user_id"], r["parent_asin"], r["timestamp"]) for r in csv.DictReader(f))
        made.with_suffix(".new").rename(made)
    return made


# The machine


def handler(public):
    """Serves the files of public, by name and to read only, whole or the one
    range asked for."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            name = self.path.lstrip("/")
            path = public / name
            if not re.fullmatch(r"log\.txt|[a-z]+-(valid|rest)\.tar(\.sha256)?", name) or not path.is_file():
                return self.send_error(404)
            size, start, status = path.stat().st_size, 0, 200
            end = size
            if m := re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", "")):
                start, status = int(m[1]), 206
                end = min(size, int(m[2]) + 1) if m[2] else size
                if start >= end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8" if name == "log.txt" else "application/octet-stream")
            self.send_header("Content-Length", str(end - start))
            self.send_header("Cache-Control", "no-store")
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end - 1}/{size}")
            self.end_headers()
            if self.command == "HEAD":
                return
            with open(path, "rb") as f:
                f.seek(start)
                while start < end and (piece := f.read(min(1 << 20, end - start))):
                    self.wfile.write(piece)
                    start += len(piece)

        do_HEAD = do_GET

        def log_message(self, *args):
            pass
    return Handler


class Machine:
    def __init__(self, at, hours, shops, max_epochs, choices):
        self.at, self.shops, self.max_epochs, self.choices, self.ending = at, shops, max_epochs, choices, False
        self.public = at / "public"
        self.public.mkdir(parents=True, exist_ok=True)
        self.ends = self.since("started") + hours * 3600

    def since(self, what):
        """The moment something first happened, whatever was stopped since."""
        path = self.at / what
        if not path.exists():
            path.write_text(str(time.time()))
        return float(path.read_text())

    def say(self, line):
        line = f"{time.strftime('%H:%M:%SZ', time.gmtime())} {line}"
        print(line, flush=True)
        with open(self.public / "log.txt", "a") as f:
            f.write(line + "\n")

    def call(self, name, *command, cwd=None):
        """Runs a command with its output in logs/NAME; the log says how it
        ended if it failed."""
        path = self.at / "logs" / name
        path.parent.mkdir(exist_ok=True)
        with open(path, "a") as log:
            # PASSIVE: threads that spin while they wait slow the export's check threefold, which goes customer by customer.
            done = subprocess.run([str(a) for a in command], cwd=cwd, stdout=log, stderr=log,
                                  env=os.environ | {"PYTHONUNBUFFERED": "1", "OMP_WAIT_POLICY": "PASSIVE"})
        if self.ending:
            time.sleep(60)  # end, in another thread, has stopped the command and stops this process next
        if done.returncode:
            self.say(f"{name} failed with {done.returncode}:")
            for line in path.read_text(errors="replace").splitlines()[-12:]:
                self.say(f"  {line[:300]}")
            raise subprocess.CalledProcessError(done.returncode, name)

    def ready(self):
        """uv, the packages of this directory and seqrec-lab at COMMIT, for
        the graphics card, or for the CPU without one."""
        self.uv = shutil.which("uv") or self.at / "uv/bin/uv"
        if not os.path.exists(self.uv):
            self.call("uv", sys.executable, "-m", "pip", "install", "-q", "--target", self.at / "uv", "uv")
        code = self.at / "seqrec-lab"
        self.call("seqrec-lab", "git", "init", "-q", code)
        self.call("seqrec-lab", "git", "-C", code, "fetch", "-q", "--depth", "1", SEQREC, COMMIT)
        self.call("seqrec-lab", "git", "-C", code, "checkout", "-q", COMMIT)
        card = shutil.which("nvidia-smi") and not subprocess.run(["nvidia-smi"], stdout=subprocess.DEVNULL).returncode
        self.call("seqrec-lab", self.uv, "sync", "-q", "--locked", "--extra", "cu132" if card else "cpu", cwd=code)
        if card:  # seqrec would train on the CPU, without a word, if its PyTorch cannot use the card
            self.call("card", code / ".venv/bin/python", "-c", "import torch; torch.ones(1, device='cuda'); print(torch.cuda.get_device_name())")
        self.say(f"ready, {'with' if card else 'without'} a graphics card")
        self.seqrec = code / ".venv/bin/seqrec"

    def data(self, shop, period, order):
        """The train file, made here from the shop's public data."""
        path = self.at / "work" / shop / f"{period}-{order}" / "train.csv"
        if not path.exists():
            self.call(f"data-{shop}-{period}-{order}", self.uv, "run", "-q", "--frozen", "--with", "openpyxl==3.1.5", "python", HERE / "shops_train.py",
                      "data", self.at / "work", shop, period, order, cwd=HERE)
        return path

    def train(self, shop, period, order, setting, seed):
        """One comparison, for the number of epochs, and one export, unless
        the export is there."""
        name = place(shop, period, order, setting, seed)
        done = self.at / "exports" / name
        if done.exists():
            return
        data, log, started = self.data(shop, period, order), name.replace("/", "-"), time.time()
        (arm, tuned, core), own = SETTINGS[setting], self.at / "runs" / log
        epochs = ["--max-epochs", self.max_epochs] if self.max_epochs else []
        self.call(log, self.seqrec, "compare", data, "--arms", arm, "mostpop", "--settings", tuned, "--core", core, "--seeds", seed,
                  "--validation-only", "--dir", own, *epochs, cwd=self.at / "seqrec-lab")
        compared = time.time()
        for made in (own / "export").glob("*/manifest.json"):  # moved away below, but for a stop just before
            shutil.rmtree(made.parent)
        self.call(log, self.seqrec, "export-model", data, "--arm", arm, "--seed", seed, "--dir", own, cwd=self.at / "seqrec-lab")
        [made] = (own / "export").glob("*/manifest.json")
        (made.parent / "training.json").write_text(json.dumps({
            "arm": arm, "settings": tuned, "core": core, "seed": seed, "max_epochs": self.max_epochs, "seqrec_lab": COMMIT, "data": sha256(data),
            "compare_seconds": round(compared - started), "export_seconds": round(time.time() - compared)}))
        done.parent.mkdir(parents=True, exist_ok=True)
        made.parent.rename(done)
        self.say(f"{name}: compared in {compared - started:.0f} s, exported in {time.time() - compared:.0f} s")

    def part(self, shop, part, setting=None):
        """A shop's part, trained and put out as a tar. A training that fails
        is tried once more."""
        out = self.public / f"{shop}-{part}.tar"
        if out.with_suffix(".tar.sha256").exists():
            return
        jobs = trainings(part, setting)
        for job in jobs:
            for last in (False, True):
                try:
                    self.train(shop, *job)
                    break
                except subprocess.CalledProcessError:
                    if last:
                        raise
        with tarfile.open(out, "w") as tar:
            for job in jobs:
                name = place(shop, *job)
                tar.add(self.at / "exports" / name, name)
        out.with_suffix(".tar.sha256").write_text(sha256(out) + "\n")
        self.say(f"{out.name} is there, {out.stat().st_size / 1e6:.0f} MB")

    def choice(self):
        """The sequence model's setting by shop, from the head of the
        branch; what is there in another form is said and not used."""
        repository, branch = self.choices
        git = ["git", "-C", self.at / "choices"]
        head = subprocess.run(["git", "ls-remote", repository, f"refs/heads/{branch}"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.split()
        if not head or head[0] == getattr(self, "head", None):
            return getattr(self, "chosen", {})
        try:
            subprocess.run(["git", "init", "-q", "--bare", self.at / "choices"], check=True)
            subprocess.run([*git, "fetch", "-q", "--depth", "1", repository, branch], check=True, stderr=subprocess.DEVNULL)
            there = subprocess.run([*git, "show", f"FETCH_HEAD:{CHOSEN}"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except subprocess.CalledProcessError:
            return getattr(self, "chosen", {})  # the next look may do
        self.head, self.chosen = head[0], {}
        if there.returncode:
            return {}
        try:
            for shop, settings in json.loads(there.stdout).items():
                if shop in SHOPS and "sequence" in settings:
                    if type(settings["sequence"]) is not int or settings["sequence"] not in SETTINGS:
                        raise ValueError(settings["sequence"])
                    self.chosen[shop] = settings["sequence"]
        except (ValueError, AttributeError, TypeError) as err:
            self.say(f"{CHOSEN} at {head[0]} is no choice: {err!r}")
            self.chosen = {}
        return self.chosen

    def settled(self, shop):
        """The choice for a shop once it is there, and the same one ever
        after, whatever the branch says later."""
        path = self.at / f"chosen-{shop}"
        if not path.exists() and shop in (chosen := self.choice()):
            path.write_text(str(chosen[shop]))
            self.say(f"{shop} goes on with setting {chosen[shop]}, from {self.head}")
        return int(path.read_text()) if path.exists() else None

    def everything(self):
        self.ready()
        for shop in self.shops:
            self.part(shop, "valid")
        left, said = list(self.shops), False
        while left:
            if shop := next((s for s in left if self.settled(s)), None):
                self.part(shop, "rest", self.settled(shop))
                left.remove(shop)
                said = False
                continue
            if not said:
                self.say(f"waiting for the choice for {', '.join(left)}")
                said = True
            time.sleep(POLL)

    def end(self, why, status):
        """Ends this process and all it started, from any thread."""
        self.ending = True
        self.say(why)
        os.killpg(0, signal.SIGTERM)
        time.sleep(2)
        os._exit(status)


def machine(at, hours, port, shops, max_epochs, choices):
    at.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(PermissionError):
        os.setpgrp()
    m = Machine(at, hours, shops, max_epochs, choices)
    trained, failures = at / "trained", at / "failures"
    if failures.exists() and len(failures.read_text()) >= 2:
        sys.exit(f"over: stopped twice by a failure; delete {failures} to try again")
    if time.time() >= m.ends or trained.exists() and time.time() >= m.since("trained") + LINGER:
        sys.exit("over: the time is up")
    # A handler, not SIG_IGN, which the commands started here would inherit.
    signal.signal(signal.SIGTERM, lambda *_: m.ending or m.end("stopped from outside", 143))
    timer = threading.Timer(m.ends - time.time(), m.end, ("over: the time is up", 3))
    timer.daemon = True
    timer.start()
    server = http.server.ThreadingHTTPServer(("0.0.0.0", port), handler(m.public))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    m.say(f"started at {COMMIT[:12]}, ends by {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(m.ends))}")
    try:
        if not trained.exists():
            m.everything()
            m.say("all is trained")
        time.sleep(max(0, m.since("trained") + LINGER - time.time()))
        m.end("over: all is trained", 0)
    except subprocess.CalledProcessError as err:
        # The log stays readable for a while, and the same command tries again, once.
        m.say(f"stopped: {err}")
        with open(failures, "a") as f:
            f.write("x")
        time.sleep(LINGER)
        m.end("over: a training failed", 1)


# Here


def fetch(url, start=None, end=None):
    """The bytes at url, all or those of [start, end)."""
    request = urllib.request.Request(url, headers={"User-Agent": "shops"} | ({} if start is None else {"Range": f"bytes={start}-{end - 1 if end else ''}"}))
    with urllib.request.urlopen(request, timeout=60) as r:
        if start is not None and r.status != 206:
            raise OSError(f"{url} was not given in part")
        return r.read()


def download(url, out, tries=20):
    """The file at url into out, piece by piece, going on where it was; its
    SHA-256 is at url.sha256."""
    want = fetch(url + ".sha256").decode().strip()
    if out.exists() and sha256(out) == want:
        return
    part = out.with_suffix(".part")
    while True:
        have = part.stat().st_size if part.exists() else 0
        try:
            piece = fetch(url, have, have + PIECE)
        except urllib.error.HTTPError as err:
            if err.code != 416:
                raise
            break  # all of it is here
        except (OSError, http.client.HTTPException):
            tries -= 1
            if not tries:
                raise
            time.sleep(2)
            continue
        with open(part, "ab") as f:
            f.write(piece)
    if (got := sha256(part)) != want:
        part.unlink()
        sys.exit(f"{url} has SHA-256 {got}, want {want}: the same command fetches it again")
    part.rename(out)


def unpacked(work, slots, tar_path, shop):
    """Unpacks a tar of exports, once each is known to be trained on the
    train file that is made here."""
    import shops_bundle
    from shops import split_files

    with tarfile.open(tar_path) as tar:
        tar.extractall(slots, filter="data")
        places = sorted({pathlib.PurePosixPath(n).parent for n in tar.getnames() if n.endswith("/manifest.json")})
    for name in places:
        at = work / shop / ("test-1" if name.parent.name == "test" else name.parent.name)
        order = int(at.name.split("-")[1])
        made = train_file(work, shop, at.name.split("-")[0], order)
        if json.loads((slots / name / "training.json").read_text())["data"] != sha256(made):
            sys.exit(f"{name} was trained on another train file than {made}")
        shops_bundle.suits(slots / name, split_files(at))
    return places


def scored(work, slots, shop, at_once):
    """Serves the six settings of a shop on the validation period, and
    commits and pushes the choice among them beside the other shops'."""
    import shops

    at = shops.prepare(work, shop, "valid")
    shops.reveal(work, at)
    with concurrent.futures.ThreadPoolExecutor(at_once) as ex:
        list(ex.map(lambda n: shops.run(at, "sequence", n, 1, slots / shop / "valid-1"), SETTINGS))
    others = [s for s in shops.systems() if s != "sequence"]
    chosen = json.loads(shops.CHOSEN.read_text()) if shops.CHOSEN.exists() else {}
    chosen[shop] = chosen.get(shop, {}) | shops.choose(work, others, [shop])[shop]
    shops.CHOSEN.parent.mkdir(parents=True, exist_ok=True)
    shops.CHOSEN.write_text(json.dumps(chosen, indent=1) + "\n")
    shops.publish(shops.CHOSEN, f"Choose the sequence model's setting for {shop}")
    print(f"{shop}: setting {chosen[shop]['sequence']}, pushed", flush=True)


def follow(work, slots, url, shops_named):
    """Fetches what the machine puts out, as soon as it is there, until all
    is here."""
    left, seen = [f"{shop}-{part}" for part in ("valid", "rest") for shop in shops_named], 0
    slots.mkdir(parents=True, exist_ok=True)
    while left:
        try:
            log = fetch(f"{url}/log.txt", seen)
        except urllib.error.HTTPError as err:
            log = b"" if err.code == 416 else None
        except (OSError, http.client.HTTPException):
            log = None
        if log:
            sys.stdout.write(log.decode(errors="replace"))
            sys.stdout.flush()
            seen += len(log)
        for name in list(left):
            shop, part = name.split("-")
            try:
                download(f"{url}/{name}.tar", slots / f"{name}.tar")
            except urllib.error.HTTPError:
                continue  # not there yet
            except (OSError, http.client.HTTPException) as err:
                print(f"{name}.tar: {err}", flush=True)
                continue
            places = unpacked(work, slots, slots / f"{name}.tar", shop)
            print(f"{name}.tar: {len(places)} exports are here", flush=True)
            if part == "valid":
                scored(work, slots, shop, os.cpu_count() or 1)
            left.remove(name)
        if left:
            time.sleep(POLL)
    print("all exports are here", flush=True)


def main():
    p = argparse.ArgumentParser(description="Trains the sequence models of the comparison on shops' orders.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("machine")
    c.add_argument("dir", type=pathlib.Path)
    c.add_argument("--hours", type=float, default=10, help="from the first start to the end, whatever is left to train")
    c.add_argument("--port", type=int, default=8000)
    c.add_argument("--shops", nargs="+", choices=SHOPS, default=SHOPS)
    c.add_argument("--max-epochs", type=int, help="for a dry run")
    c.add_argument("--choices", nargs=2, metavar=("REPOSITORY", "BRANCH"), default=[RECSERVE, "pm-rs-c1"])
    c = sub.add_parser("follow")
    c.add_argument("work", type=pathlib.Path)
    c.add_argument("slots", type=pathlib.Path)
    c.add_argument("url")
    c.add_argument("--shops", nargs="+", choices=SHOPS, default=SHOPS)
    c = sub.add_parser("data")  # which machine calls in the packages of uv.lock
    c.add_argument("work", type=pathlib.Path)
    c.add_argument("shop", choices=SHOPS)
    c.add_argument("period", choices=["valid", "test"])
    c.add_argument("order", type=int)
    a = p.parse_args()
    if a.command == "machine":
        machine(a.dir.resolve(), a.hours, a.port, a.shops, a.max_epochs, a.choices)
    elif a.command == "follow":
        follow(a.work.resolve(), a.slots.resolve(), a.url.rstrip("/"), a.shops)
    else:
        train_file(a.work.resolve(), a.shop, a.period, a.order)


if __name__ == "__main__":
    main()
