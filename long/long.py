"""The long run: a made-up shop on deploy/compose.yaml with steady requests and orders, a weekly round every ten minutes, and a kill every 7 to 25.

long.py DIR REPO HOURS         goes on where it stopped, and ends by itself after 110 minutes, to be started again until HOURS are full
long.py DIR REPO HOURS alone   the shop of DIR as it runs, with ten times the load and neither rounds nor kills; its logs are in DIR/alone

DIR/ledger.csv is the shop's own book: each purchase and what became of it. DIR/srv is the shop's directory. USAGE.md says the rest."""
import collections, csv, datetime, gzip, http.client, json, os, pathlib, random, re, subprocess, sys, threading, time

HOME, REPO, HOURS = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve(), float(sys.argv[3])
ALONE = sys.argv[4:] == ["alone"]
D, W, LOAD = HOME / "alone" if ALONE else HOME, HOME / "srv", 10 if ALONE else 1
D.mkdir(parents=True, exist_ok=True)
W.mkdir(exist_ok=True)
os.chdir(W)
PREFIX, TAG = os.environ.get("IMAGE_PREFIX", "recserve/"), os.environ.get("TAG", "dev")
N, M = 12000, 1500  # customers, items
CATS = ["Shirts", "Mugs", "Tea", "Socks", "Books", "Games"]
OPTS = "--category Shop --encoder onnx --ranker --stream 14 --recency --retention 365"
LEDGER = D / "ledger.csv"  # how, customer, item, time, sent at; how: export, taken (202), again (202 after tries), unsure (no answer), refused
STATE = D / "state.json"
state = json.loads(STATE.read_text()) if STATE.exists() else {"spent": 0, "rounds": 0, "kills": 0}
started, STOP, lock, pen = time.time(), threading.Event(), threading.Lock(), threading.Lock()  # pen: the ledger's
asked, slow = collections.Counter(), []


def now():
    return int(time.time() * 1000)


def out(name, *a):
    with lock, open(D / f"{name}.log", "a") as f:
        print(datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M:%S"), *a, file=f)


def sh(c, ok=True):
    r = subprocess.run(["bash", "-c", c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if ok and r.returncode:
        out("main", "FAILED", c[:200], r.stdout[-800:])
        sys.exit(f"{c[:200]} failed: {r.stdout[-800:]}")
    return r.stdout


def post(h, path, body, limit):
    h.timeout = limit
    h.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
    r = h.getresponse()
    return r.status, r.read()


# The shop: a few customers buy most, a few items sell most, and one line in five is of three items that its customer buys again and again.

def customer(r):
    return f"k{int(N * r.random() ** 1.5):05d}"


def item(r, u):
    return f"p{(int(u[1:]) * 7 + int(3 * r.random())) % M:04d}" if r.random() < 0.2 else f"p{int(M * r.random() ** 2.2):04d}"


def ledger(rows):
    with pen, open(LEDGER, "a", newline="") as f:
        csv.writer(f).writerows(rows)


def export():
    """All orders so far, those that did not reach the gateway too, as the shop's export gives them."""
    with pen, open(LEDGER, newline="") as f:
        rows = {(u, i, int(t)) for _, u, i, t, _ in csv.reader(f)}
    with open("orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "item_id", "created_at"])
        w.writerows((u, i, datetime.datetime.fromtimestamp(t / 1000, datetime.UTC).strftime("%Y-%m-%d %H:%M:%S")) for u, i, t in sorted(rows, key=lambda r: r[2]))
    return rows


def first():
    r, t0, rows = random.Random(5), now() // 1000 * 1000, []
    for _ in range(110_000):
        u, ts = customer(r), t0 - 3_600_000 - int(400 * 86_400_000 * r.random()) // 1000 * 1000
        rows += [("export", u, i, ts, 0) for i in {item(r, u) for _ in range(1 + int(r.random() * 3))}]
    ledger(rows)
    export()
    with open("for-sale.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "Name", "categories"])
        w.writerows((f"p{k:04d}", f"Thing {k}", CATS[k % 6]) for k in range(M))
    tools = f'docker run --rm -v "$PWD:/data" {PREFIX}bundle:{TAG}'
    sh(f"{tools} split orders.csv day1 --for-sale for-sale.csv --timezone UTC")
    v = sh(f"{tools} build day1 day1/bundle {OPTS}").strip().splitlines()[-1]
    for name in ("compose.yaml", "weekly.sh"):
        pathlib.Path(name).write_text((REPO / "deploy" / name).read_text())
    pathlib.Path(".env").write_text(f"IMAGE_PREFIX={PREFIX}\nTAG={TAG}\nCOMPOSE_PROFILES=app\nBUNDLE=day1/bundle/{v}\n"
                                    "PRELOAD=day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz\n")
    up()
    time.sleep(8)
    week = [r for r in rows if r[3] > t0 - 7.5 * 86_400_000]  # the shop has sent its purchases for a week
    h = http.client.HTTPConnection("localhost", 8080, timeout=30)
    for k in range(0, len(week), 500):
        s, text = post(h, "/v1/events", {"events": [{"user_id": u, "item_id": i, "ts": ts, "kind": "purchase"} for _, u, i, ts, _ in week[k:k + 500]]}, 30)
        assert s == 202, (s, text)
    state["began"] = now()


def up():
    sh("docker compose up -d && curl -fsS --retry 100 --retry-delay 1 --retry-all-errors localhost:8080/readyz")


# What runs side by side

def shopper():
    """An order every 1.6 seconds. One sender in three tries again until it is taken, the others are the plugin, which tries once for a second."""
    r = random.Random()
    while not STOP.wait(r.expovariate(LOAD / 1.6)):
        threading.Thread(target=order, args=(r.random() < 1 / 3,), daemon=True).start()


def order(again):
    r = random.Random()
    u, ts = customer(r), now() // 1000 * 1000
    items = {item(r, u) for _ in range(1 + int(r.random() * 3))}
    body = {"events": [{"user_id": u, "item_id": i, "ts": ts, "kind": "purchase"} for i in items]}
    how, tries = "refused", 0
    while True:
        tries += 1
        s, h = 0, http.client.HTTPConnection("localhost", 8080, timeout=1)
        try:
            s, _ = post(h, "/v1/events", body, 1)
            how = ("again" if tries > 1 else "taken") if s == 202 else how
        except ConnectionRefusedError:
            pass
        except (OSError, http.client.HTTPException):
            how = "unsure"
        h.close()
        if s == 202 or not again or tries > 600:
            break
        time.sleep(1)
    ledger([(how, u, i, ts, now()) for i in items])


def visitor():
    """Five lists a second."""
    r, h = random.Random(), None
    while not STOP.wait(r.expovariate(5)):
        u, x = customer(r) if r.random() < 0.9 else "visitor", r.random()
        body = {"user_id": u, "k": 10} | ({"own": "auto"} if x < 0.4 else {"own": 5} if x < 0.6 else {"category": r.choice(CATS)} if x < 0.7 else {})
        t = time.time()
        try:
            h = h or http.client.HTTPConnection("localhost", 8080, timeout=2)
            s, text = post(h, "/v1/recommend", body, 2)
            a = json.loads(text)
            what = f"status {s}" if s != 200 else ",".join(a.get("degraded", [])) or ("short" if len(a["items"]) < 10 else "whole")
            if what == "whole" and u != "visitor" and a["coverage"] is None:
                what = "stranger"  # the few customers without an order, and all others if the histories went
        except (OSError, http.client.HTTPException, ValueError):
            what, h = "no answer", None
        took = time.time() - t
        with lock:
            asked[what] += 1
            slow.append(took)


def pid(service):
    p = sh(f"docker inspect -f '{{{{.State.Pid}}}}' $(docker compose ps -aq {service})", False).strip()
    return int(p) if p.isdigit() else 0


def killer():
    r = random.Random()
    while not STOP.wait(r.uniform(420, 1500)):
        s = r.choice(["gateway", "gateway", "valkey", "kafka", "kafka"])
        if p := pid(s):
            os.kill(p, 9)
            state["kills"] += 1
            out("kills", s)


def meter():
    """Every half minute: memory in MB, open files and threads of each process, the disk in MB, and what the requests got."""
    root = sh("docker info -f '{{.DockerRootDir}}'").strip()
    size = lambda p: int(sh(f"du -sm {p} | cut -f1", False).strip() or 0)
    while not STOP.wait(30):
        line = {}
        for s in ("gateway", "ingest", "kafka", "valkey"):
            p = pid(s)
            try:
                if s == "valkey":  # its first process is tini
                    p = int(open(f"/proc/{p}/task/{p}/children").read().split()[0])
                text = open(f"/proc/{p}/status").read()
                line[s] = [int(re.search(r"VmRSS:\s+(\d+)", text)[1]) // 1024, len(os.listdir(f"/proc/{p}/fd")), int(re.search(r"Threads:\s+(\d+)", text)[1])]
            except (OSError, TypeError, IndexError):
                line[s] = None  # it is being started
        line["disk"] = {"kafka": size(f"{root}/volumes/recserve_kafka"), "valkey": size(f"{root}/volumes/recserve_valkey"), "shop": size("."), "logs": size(f"{root}/containers")}
        heap = re.search(r"^go_memstats_heap_inuse_bytes (\S+)", sh("curl -s -m 5 localhost:8080/metrics", False), re.M)
        line["heap"] = heap and int(float(heap[1])) >> 20
        with lock:
            line["asked"], line["p99"] = dict(asked), sorted(slow)[int(len(slow) * 0.99)] * 1000 if slow else None
            asked.clear()
            slow.clear()
        out("meter", json.dumps(line))


def rounds():
    if not state["rounds"]:
        a_round(True)
    while not STOP.wait(max(0, state["next"] - time.time())):
        a_round(state["rounds"] % 8 == 0)


def a_round(new_export):
    state["next"], before = time.time() + 600, now()
    exported = export() if new_export else set()
    t = time.time()
    r = subprocess.run("bash weekly.sh " + "orders.csv --for-sale for-sale.csv --timezone UTC" * new_export, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    state["rounds"] += 1
    (D / f"round-{state['rounds']:03d}.txt").write_text(r.stdout)
    said = [x for x in r.stdout.splitlines() if x.startswith(("warning", "weekly.sh:"))]
    out("rounds", state["rounds"], "export" if new_export else "events", "status", r.returncode, f"{time.time() - t:.0f} s", " | ".join(said))
    if not r.returncode:
        check(before, exported)
        for d in pathlib.Path().glob("week-*"):  # RUNNING.md, To delete old bundles
            if not any(d.name in pathlib.Path(p).read_text() for p in (".env", ".env.before") if os.path.exists(p)):
                sh(f"rm -r {d}")
    STATE.write_text(json.dumps(state))


def check(before, exported):
    """The book against the files that the round serves, line by line, and against the gateway's own count for the newest 300 purchases."""
    env = dict(line.split("=", 1) for line in open(".env").read().splitlines() if "=" in line)
    files = collections.Counter()
    for name in env["PRELOAD"].split(","):
        with gzip.open(name, "rt", newline="") as f:
            next(f)
            files.update((u, i, int(t)) for u, i, _, t in csv.reader(f))
    with pen, open(LEDGER, newline="") as f:
        book = {(u, i, int(t)): (how, int(sent)) for how, u, i, t, sent in csv.reader(f)}
    want = {k for k, (how, sent) in book.items() if how == "export" or how in ("taken", "again") and sent < before - 1000} | exported
    lost, twice, strange = [k for k in want if k not in files], [k for k, n in files.items() if n > 1], [k for k in files if k not in book]
    year = now() - 365 * 86_400_000 + 60_000  # older ones the gateway leaves out
    count = collections.Counter((u, i) for (u, i, t), (how, _) in book.items() if t > year and (how in ("export", "taken", "again") or (u, i, t) in files))
    maybe = collections.Counter((u, i) for (u, i, t), (how, _) in book.items() if how in ("unsure", "refused") and (u, i, t) not in files)
    wrong, unknown = [], 0
    h = http.client.HTTPConnection("localhost", 8080, timeout=5)
    newest = list(dict.fromkeys((u, i) for u, i, t in sorted(want, key=lambda k: -k[2])))[:300]
    for u, i in newest:
        for _ in range(20):
            try:
                s, text = post(h, "/v1/recommend", {"user_id": u, "k": 100, "own": 100}, 5)
                a = json.loads(text)
                if s == 200 and "history_unavailable" not in a["degraded"]:
                    break
            except (OSError, http.client.HTTPException, ValueError):
                h.close()
            time.sleep(0.5)
        else:
            unknown += 1
            continue
        got = next((x["score"] for x in a["items"] if x["id"] == i and x.get("own")), 0)  # the score of an own item is the number of its events
        if not count[u, i] <= got <= count[u, i] + maybe[u, i] + 3:  # 3: bought since
            wrong.append((u, i, got, count[u, i], maybe[u, i]))
    out("check", f"round {state['rounds']}: {len(files)} lines in the files, {len(want)} wanted, lost {len(lost)} {lost[:3]}, twice {len(twice)} {twice[:3]}, strange {len(strange)} {strange[:3]}, "
        f"the gateway's count wrong for {len(wrong)} of {len(newest)} {wrong[:3]}, no answer for {unknown}")


if ALONE:
    LEDGER.touch()
elif "began" not in state:
    first()
    STATE.write_text(json.dumps(state))
else:
    up()  # after a restart of the machine
out("main", "begins", state)
jobs = [shopper, meter] + [visitor] * (4 * LOAD) + ([] if ALONE else [killer])
for f in jobs:
    threading.Thread(target=f, daemon=True).start()
R = threading.Thread(target=(lambda: None) if ALONE else rounds)
R.start()
while time.time() - started < 110 * 60 and state["spent"] + time.time() - started < HOURS * 3600:
    time.sleep(5)
STOP.set()
R.join()
up()  # the last kill may have been a moment ago
time.sleep(15)
since = json.loads((HOME / "state.json").read_text())["began"] if ALONE else state["began"]
sh(f"docker compose --progress quiet run --rm --no-deps -T ingest -kafka-brokers=kafka:9092 -purchases={since - 8 * 86_400_000} > {D}/kafka.csv 2> {D}/kafka.err")
state["spent"] += time.time() - started
STATE.write_text(json.dumps(state))
out("main", "ends", state)
print(f"{state['spent'] / 3600:.2f} of {HOURS:g} hours, {state['rounds']} rounds, {state['kills']} kills")
