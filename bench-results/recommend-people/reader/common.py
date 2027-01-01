"""What the programs of this count share: made-up shops, builds, gateways and questions (README.md). Nothing here imports the repository's code.

WORK, an environment variable, is a directory outside the repository. "new" is this repository, or the version in WORK that NEW names, and "old" is 0.6.0."""

import csv
import gzip
import http.client
import importlib.util
import json
import os
import pathlib
import random
import signal
import socket
import subprocess
import sys
import time
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parents[3]
WORK = pathlib.Path(os.environ["WORK"]).resolve()
ORT = pathlib.Path(importlib.util.find_spec("onnxruntime").origin).parent / "capi/libonnxruntime.so.1.31.1"
DAY = 86_400_000
YEAR = 365 * DAY


def version(name):
    return os.environ.get("NEW", "new") if name == "new" else name


def tools(name):
    """The directory of a version's builder."""
    name = version(name)
    return (REPO if name == "new" else WORK / name) / "tools/bundle"


def shop(seed, customers, items, cats, mean, days=400):
    """Rows (customer, item, ms), and the items of each category. A customer has one or two tastes (categories) and buys baskets there four times in five."""
    r = random.Random(seed)
    end = int(time.time() * 1000) - 3_600_000
    cat = {f"p{n:04d}": f"c{r.randrange(cats):02d}" for n in range(items)}
    by = defaultdict(list)
    for i, c in cat.items():
        by[c].append(i)
    weight = {i: 1 / (1 + r.randrange(items)) ** 0.9 for i in cat}
    weights = {c: [weight[i] for i in v] for c, v in by.items()}
    every = list(cat)
    of_every = [weight[i] for i in every]
    rows = []
    names = sorted(by)
    for u in range(customers):
        tastes = r.sample(names, 2 if r.random() < 0.25 else 1)
        n = max(1, int(r.lognormvariate(0, 0.9) * mean))
        t0 = end - r.randrange(days * DAY)
        while n > 0:
            size = min(n, 1 + int(r.expovariate(0.5)))
            t = t0 + int((end - t0) * r.random())
            for _ in range(size):
                if r.random() < 0.8:
                    c = r.choice(tastes)
                    i = r.choices(by[c], weights[c])[0]
                else:
                    i = r.choices(every, of_every)[0]
                rows.append((f"u{u:05d}", i, t))
            n -= size
    return sorted(set(rows), key=lambda x: (x[2], x[0], x[1])), {c: sorted(v) for c, v in by.items()}


def orders(name):
    """The order lines of a public shop, as fetch.py left them."""
    with gzip.open(WORK / f"shops/{name}/lines.csv.gz", "rt", newline="") as f:
        return [(u, i, int(t)) for u, i, t in csv.reader(f)]


def histories(rows):
    """The items of each customer with the time of the first purchase, and the customers of each item."""
    had, buyers = defaultdict(dict), defaultdict(set)
    for u, i, t in rows:
        had[u][i] = min(t, had[u].get(i, t))
        buyers[i].add(u)
    return had, buyers


def write(d, rows, categories=None):
    """The three files that README.md of the repository asks for: the oldest 80%, the next 10% and the newest 10% by time."""
    os.makedirs(d, exist_ok=True)
    rows = sorted(rows, key=lambda x: (x[2], x[0], x[1]))
    n = len(rows)
    a, b = rows[int(n * .8)][2], rows[int(n * .9)][2]
    for name, part in (("train", [r for r in rows if r[2] < a]), ("valid", [r for r in rows if a <= r[2] < b]), ("test", [r for r in rows if r[2] >= b])):
        with gzip.open(f"{d}/Shop.{name}.csv.gz", "wt", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["user_id", "parent_asin", "rating", "timestamp"])
            out.writerows((u, i, "5.0", t) for u, i, t in part)
    if categories:
        sold = {i for _, i, _ in rows}
        with open(f"{d}/Shop.categories.json", "w") as f:
            json.dump({c: [i for i in v if i in sold] for c, v in categories.items() if any(i in sold for i in v)}, f)
    return d


def files(d):
    return [f"{d}/Shop.{n}.csv.gz" for n in ("train", "valid", "test")]


def build(d, which="new", extra=()):
    """The bundle's directory, by that version's builder, with the options of docs/SHOPS.md."""
    out = f"{d}/bundle-{which}"
    got = subprocess.run([sys.executable, str(tools(which) / "build.py"), d, out, "--category", "Shop", "--encoder", "onnx", "--ranker",
                          "--stream", "14", "--recency", "--retention", "365", *extra], capture_output=True, text=True)
    if got.returncode:
        raise SystemExit(got.stderr[-2000:])
    return f"{out}/{got.stdout.split()[-1]}"


def free():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Gateway:
    def __init__(self, bundle, files, which="new"):
        self.port, self.admin = free(), free()
        self.log = WORK / f"log/gateway-{self.port}.log"
        self.log.parent.mkdir(exist_ok=True)
        # Without time budgets: on a busy machine a list that ran out of time would look like a difference.
        with open(self.log, "w") as log:
            self.p = subprocess.Popen([str(WORK / f"bin/gateway-{version(which)}"), f"-addr=127.0.0.1:{self.port}", f"-admin-addr=127.0.0.1:{self.admin}",
                                       f"-bundle={bundle}", f"-ort-lib={ORT}", "-history-retention=8760h", "-preload=" + ",".join(files),
                                       "-budget-history=0", "-budget-encoder=0", "-budget-retrieval=0", "-budget-shard=0", "-budget-ranker=0"],
                                      stdout=subprocess.DEVNULL, stderr=log)
        self.c = None
        self.ready()

    def ready(self):
        end = time.time() + 180
        while time.time() < end:
            if self.p.poll() is not None:
                raise SystemExit("the gateway ended: " + self.log.read_text()[-1500:])
            try:
                c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
                c.request("GET", "/readyz")
                if c.getresponse().status == 200:
                    return
            except OSError:
                pass
            time.sleep(.1)
        raise SystemExit("the gateway is not ready")

    def post(self, path, body, admin=False):
        if admin:
            c = http.client.HTTPConnection("127.0.0.1", self.admin, timeout=120)
        else:
            c = self.c = self.c or http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        c.request("POST", path, json.dumps(body))
        r = c.getresponse()
        return r.status, json.loads(r.read())

    def ask(self, user, **more):
        code, got = self.post("/v1/recommend", {"user_id": user, "k": 10, **more})
        assert code == 200, (code, got)
        return got

    def events(self, rows):
        for a in range(0, len(rows), 1000):
            code, got = self.post("/v1/events", {"events": [{"user_id": u, "item_id": i, "ts": t, "kind": "purchase"} for u, i, t in rows[a:a + 1000]]})
            assert code == 202, (code, got)

    def swap(self, bundle):
        code, got = self.post("/v1/admin/swap", {"bundle": bundle}, admin=True)
        assert code == 200, got

    def stop(self):
        self.p.send_signal(signal.SIGTERM)
        try:
            self.p.wait(20)
        except subprocess.TimeoutExpired:
            self.p.kill()


def standing(rows):
    """Of each item how many customers have it and something else in these rows (D420)."""
    had = defaultdict(set)
    for u, i, _ in rows:
        had[u].add(i)
    n = Counter()
    for v in had.values():
        if len(v) > 1:
            n.update(v)
    return n


def standing_live(rows, since):
    """Of each item how many customers have it and something else, of which the later purchase is not older than since."""
    had = defaultdict(dict)
    for u, i, t in rows:
        had[u][i] = max(t, had[u].get(i, 0))
    n = Counter()
    for v in had.values():
        if len(v) < 2:
            continue
        for i, t in v.items():
            if max(t, max(x for j, x in v.items() if j != i)) >= since:
                n[i] += 1
    return n
