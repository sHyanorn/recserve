"""What a request's own does on a shop (D093): p@10 and recall@10 of the
gateway's answers with 0, 3, 5, 7 and 10 of 10 places for own items, on weeks
of UCI Online Retail II.

usage: own.py WORK OUT --sheet NAME --weeks DATE...    (make bench-own)

It downloads the data into WORK and cleans the sheet. For each week, which
starts at 00:00 UTC on its DATE, it runs split.py and build.py on every event
before the week, as README.md's Your own data does, starts bin/gateway on the
three files with the stages' budgets off, and sends each customer with a
purchase in the week and an event before it one request per mixture, with ts
at the week's start. An answer with a degradation ends the run. It writes the
tables to OUT, which must not exist, and the answers to WORK.
"""

import argparse
import contextlib
import csv
import ctypes
import datetime
import hashlib
import http.client
import json
import os
import pathlib
import re
import signal
import subprocess
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
SHA256 = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
PRODUCT = re.compile(r"[0-9]{5}[A-Za-z]*")  # a product's stock code; POST, M, D, BANK CHARGES and the like are none
MIXTURES, K = (0, 3, 5, 7, 10), 10
RESAMPLES, SEED = 10_000, 42
DAY = datetime.timedelta(days=1)
HERE = pathlib.Path(__file__).resolve().parent
PORTS = 18080, 18081


def clean(rows):
    """The (customer, item, time) of the rows of a sheet that are a
    customer's purchase of a product, and how many were left out as
    cancellations, without a customer and for their stock code."""
    kept, out = [], {"cancellations": 0, "no customer": 0, "no product": 0}
    for invoice, code, _, _, when, _, customer, _ in rows:
        if str(invoice).startswith("C"):
            out["cancellations"] += 1
        elif customer is None:
            out["no customer"] += 1
        elif not PRODUCT.fullmatch(str(code)):
            out["no product"] += 1
        else:
            kept.append((str(customer), str(code), when))
    return kept, out


def sheet(work, name):
    """The rows of the sheet, without its header."""
    import openpyxl  # not in uv.lock: only make bench-own needs it

    path = work / "online_retail_ii.zip"
    if not path.exists():
        urllib.request.urlretrieve(URL, path)
    if (got := hashlib.sha256(path.read_bytes()).hexdigest()) != SHA256:
        sys.exit(f"{path} has SHA-256 {got}, want {SHA256}")
    with zipfile.ZipFile(path) as z, z.open("online_retail_II.xlsx") as f:
        rows = openpyxl.load_workbook(f, read_only=True)[name].iter_rows(values_only=True)
        next(rows)
        return list(rows)


def build(work, events, start, days=14):
    """The version of the bundle built in work from the events before start,
    as README.md says, with a stream window of days."""
    work.mkdir()
    with open(work / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "stock_code", "invoice_date"])
        w.writerows((u, i, t.isoformat()) for u, i, t in events if t < start)
    out = ""
    for args in (["split.py", work / "orders.csv", work, "--category", "Shop"],
                 ["build.py", work, work / "bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", days,
                  "--recency", "--retention", "365"]):
        out = subprocess.run([sys.executable, *map(str, args)], cwd=HERE, check=True, stdout=subprocess.PIPE, text=True).stdout
    return out.split()[-1]


class Killed(Exception):
    """A process of ours was ended by SIGKILL, as the kernel does where the memory is out. That is a run broken off, and no error of a program."""


TIED = """
import ctypes, os, signal, sys
ctypes.CDLL(None).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG
if os.getppid() != int(sys.argv[1]):
    sys.exit("whoever started this has ended")
os.execv(sys.argv[2], sys.argv[2:])
"""


def tie(parent):
    """Has the kernel kill this process when the thread that started it ends, however it ends. parent is the process of that thread, which may be gone by now."""
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG
    if os.getppid() != parent:
        os._exit(1)


def tied(args):
    """The command args as tie has a process of our own: a run that is killed leaves no gateway and no builder behind, which would go on in the same directory."""
    return [sys.executable, "-I", "-S", "-c", TIED, str(os.getpid()), *map(str, args)]


@contextlib.contextmanager
def gateway(work, version, files, ports=PORTS, flags=(), binary=HERE / "../../bin/gateway"):
    """A connection to a gateway on the bundle, ready, with the files
    preloaded and the stages' budgets off."""
    os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")  # before onnxruntime loads (D096)
    import onnxruntime

    lib = pathlib.Path(onnxruntime.__file__).parent / "capi" / f"libonnxruntime.so.{onnxruntime.__version__}"
    budgets = [a for b in ("history", "encoder", "retrieval", "shard", "ranker") for a in (f"-budget-{b}", "0")]
    with open(work / "gateway.log", "w") as log:
        process = subprocess.Popen(tied([binary, "-addr", f"127.0.0.1:{ports[0]}", "-admin-addr", f"127.0.0.1:{ports[1]}",
                                         "-bundle", work / "bundle" / version, "-history-retention", "8760h", "-ort-lib", lib,
                                         "-preload", ",".join(map(str, files)), *budgets, *flags]), stdout=log, stderr=log)
    try:
        c = http.client.HTTPConnection("127.0.0.1", ports[0])
        while True:
            try:
                c.request("GET", "/readyz")
                r = c.getresponse()
                r.read()
                if r.status == 200:
                    break
            except ConnectionRefusedError:
                c.close()
            if process.poll() is not None:
                sys.exit(f"the gateway stopped: {work / 'gateway.log'}")
            time.sleep(0.2)
        yield c
    except (OSError, http.client.HTTPException, SystemExit) as end:
        with contextlib.suppress(subprocess.TimeoutExpired):  # its connections end a moment before it has
            process.wait(0 if isinstance(end, SystemExit) else 5)
        if process.returncode == -signal.SIGKILL:
            raise Killed(f"the gateway: {work / 'gateway.log'}") from end
        raise
    finally:
        process.terminate()
        process.wait()


def answer(c, version, path, **body):
    """What the gateway answers, which must be in full and from the
    bundle."""
    c.request("POST", path, json.dumps(body))
    r = c.getresponse()
    a = json.loads(r.read())
    if r.status != 200 or a["degraded"] or a["model_version"] != version:
        sys.exit(f"{path} {body}: {r.status} {a}")
    return a


def ask(c, version, path, **body):
    """The items of answer."""
    return answer(c, version, path, **body)["items"]


def preloads(work):
    """The three files of the bundle built in work."""
    return [work / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")]


def answers(work, version, ts, users):
    """The answers of a gateway on the bundle, by user and mixture."""
    with gateway(work, version, preloads(work)) as c:
        return {(user, own): ask(c, version, "/v1/recommend", user_id=user, k=K, own=own, ts=ts) for user in users for own in MIXTURES}


def week(work, version, events, start):
    """What the week's customers were answered and bought: a row per customer
    with an event before the week, of the customer, the number of items
    bought and, for each mixture, the hits on items the customer had an event
    on before the week, those on others, and the places filled with own
    items; and the number of customers without an event before it."""
    before, bought = defaultdict(set), defaultdict(set)
    for u, i, t in events:
        if t < start:
            before[u].add(i)
        elif t < start + 7 * DAY:
            bought[u].add(i)
    users = sorted(u for u in bought if u in before)
    ts = int(start.replace(tzinfo=datetime.UTC).timestamp() * 1000)
    got = answers(work, version, ts, users)
    with open(work / "answers.json", "w") as f:
        json.dump([[u, own, items] for (u, own), items in got.items()], f)
    rows = []
    for u in users:
        r = []
        for own in MIXTURES:
            items = got[u, own]
            hits = {it["id"] for it in items} & bought[u]
            r.append((len(hits & before[u]), len(hits - before[u]), sum(it.get("own", False) for it in items)))
        rows.append((u, len(bought[u]), r))
    return rows, len(bought) - len(users)


def table(rows):
    """The Markdown table of a week's or the pooled rows, and the two figures
    of D093's criterion: p@10 at 5 of 10 over that at 0 with its 95%
    interval, and the hits on new items at 5 over those at 0. The intervals
    are the 2.5th and 97.5th percentiles over resamples of the customers,
    each with all of its rows."""
    users = {u: n for n, u in enumerate(sorted({r[0] for r in rows}))}
    at = np.array([users[r[0]] for r in rows])
    hits = np.array([r[2] for r in rows], dtype=float)  # row, mixture, (own, new, filled)
    per_row = np.stack([np.ones(len(rows)), *hits[:, :, :2].sum(2).T, *(hits[:, :, :2].sum(2) / [[r[1]] for r in rows]).T], 1)
    per_user = np.zeros((len(users), per_row.shape[1]))
    np.add.at(per_user, at, per_row)
    rng = np.random.default_rng(SEED)
    drawn = np.array([per_user[rng.integers(0, len(users), len(users))].sum(0) for _ in range(RESAMPLES)])
    m, total = len(MIXTURES), per_row.sum(0)

    def interval(values):
        return "{:.4f} to {:.4f}".format(*np.percentile(values, [2.5, 97.5]))

    lines = ["| own of 10 | p@10 | 95% | of it own items | of it new items | recall@10 | 95% | customers with fewer own items than places |",
             "|---|---|---|---|---|---|---|---|"]
    for j, own in enumerate(MIXTURES):
        p, rec = 1 + j, 1 + m + j
        lines.append(f"| {own} | {total[p] / total[0] / K:.4f} | {interval(drawn[:, p] / drawn[:, 0] / K)} | {hits[:, j, 0].mean() / K:.4f} | "
                     f"{hits[:, j, 1].mean() / K:.4f} | {total[rec] / total[0]:.4f} | {interval(drawn[:, rec] / drawn[:, 0])} | "
                     f"{int((hits[:, j, 2] < own).sum())} |")
    zero, five = MIXTURES.index(0), MIXTURES.index(5)
    lines += ["", f"- p@10 at 5 of 10 over that at 0: {total[1 + five] / total[1 + zero]:.2f}, 95% interval "
              + "{:.2f} to {:.2f}".format(*np.percentile(drawn[:, 1 + five] / drawn[:, 1 + zero], [2.5, 97.5])),
              f"- hits on new items at 5 of 10 over those at 0: {hits[:, five, 1].sum() / hits[:, zero, 1].sum():.2f}"]
    return "\n".join(lines)


def main(work, out, name, starts):
    if out.exists():
        sys.exit(f"{out} exists")
    work.mkdir(parents=True, exist_ok=True)
    events, left = clean(sheet(work, name))
    lines = [f"# own on {name} of Online Retail II", "",
             f"{len(events)} purchases of {len({u for u, _, _ in events})} customers; left out: "
             + ", ".join(f"{n} rows, {why}" for why, n in left.items()) + f". {RESAMPLES} resamples of the customers, seed {SEED}."]
    with ThreadPoolExecutor(os.cpu_count()) as ex:  # build.py runs on one thread
        versions = list(ex.map(lambda s: build(work / f"{s:%Y-%m-%d}", events, s), starts))
    pooled = []
    for start, version in zip(starts, versions):
        rows, strangers = week(work / f"{start:%Y-%m-%d}", version, events, start)
        pooled += rows
        lines += ["", f"## The week from {start:%Y-%m-%d}", "", f"Bundle {version}, {len(rows)} customers; {strangers} strangers left out.",
                  "", table(rows)]
    if len(starts) > 1:
        lines += ["", "## The weeks pooled", "", f"{len(pooled)} customer weeks of {len({r[0] for r in pooled})} customers.", "", table(pooled)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text(), end="")


def arguments(description):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("work", type=pathlib.Path)
    p.add_argument("out", type=pathlib.Path)
    p.add_argument("--sheet", required=True)
    p.add_argument("--weeks", required=True, nargs="+", type=datetime.datetime.fromisoformat)
    return p.parse_args()


if __name__ == "__main__":
    a = arguments("p@10 and recall@10 of the gateway's answers by the number of own places.")
    main(a.work.resolve(), a.out.resolve(), a.sheet, a.weeks)
