#!/usr/bin/env python3
"""What a power cut and a full disk cost deploy/compose.yaml's stack, on the images recserve/<name>:TAG (docs/RUNNING.md, After a power cut).

usage: sudo scripts/outage.py cut|full TAG [ROUNDS] [--compose FILE] [--load SECONDS]

Kafka and Valkey keep their data on an ext4 file system of their own, in a file mounted by a loop device. While 40 events a second go to the gateway and
an item goes out of stock every 0.3 s, cut stops that file system at once with what it has not written (EXT4_IOC_SHUTDOWN), kills the containers, mounts it
again and starts the stack. full fills it for 25 s, in which Kafka restarts, and then makes room. After either nobody helps: the gateway must be ready and
take events again within a minute, and of what it had answered with 202, or taken as out of stock, at most the last LOST seconds may be missing.
A line for each round, and status 1 if one fails. It needs root, Docker, loop devices and ports 8080 and 8081.
"""
import argparse, fcntl, http.client, json, os, pathlib, queue, random, shutil, struct, subprocess, sys, tempfile, threading, time

LOST = 2  # the last second or two, as docs/RUNNING.md says
ROOT = pathlib.Path(__file__).resolve().parents[1]
OVERRIDE = """name: outage
services:
  kafka: {{ports: !override [], volumes: !override ["{0}/kafka:/var/lib/kafka/data"]}}
  valkey: {{ports: !override [], volumes: !override ["{0}/valkey:/data"]}}
"""
HISTORIES = """local o = {} for _, u in ipairs(ARGV) do local z = redis.call('ZRANGE', 'h:' .. u, 0, -1, 'WITHSCORES')
for i = 1, #z, 2 do o[#o + 1] = u .. ' ' .. string.sub(z[i], 17) .. ' ' .. z[i + 1] end end return o"""


def sh(*args, check=True, **kw):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, errors="replace", **kw)
    if check and r.returncode:
        sys.exit(f"{' '.join(map(str, args))}: {r.stderr or r.stdout}")
    return r.stdout


def call(port, path, body=None):
    """The status of a request to the gateway and its answer, 0 if there is none."""
    try:
        c = http.client.HTTPConnection("localhost", port, timeout=5)
        c.request("GET" if body is None else "POST", path, body and json.dumps(body))
        r = c.getresponse()
        return r.status, r.read()
    except (OSError, http.client.HTTPException):
        return 0, b""


class Load:
    """Events and changes of the stock, and when each was answered."""

    def __init__(self):
        self.events, self.stock, self.codes, self.on, self.todo = {}, {}, [], True, queue.Queue()
        self.threads = [threading.Thread(target=f, daemon=True) for f in [self.clock, self.sell_out] + [self.send] * 32]
        for t in self.threads:
            t.start()

    def clock(self):
        begin = time.time()
        for n in range(10**9):
            time.sleep(max(0, begin + n / 40 - time.time()))
            if not self.on:
                return
            self.todo.put((str(1000 + random.randrange(3000)), f"sku-{random.randrange(1, 40):02d}", int(time.time() * 1000)))

    def send(self):
        while self.on or not self.todo.empty():
            try:
                e = self.todo.get(timeout=0.2)
            except queue.Empty:
                continue
            code, _ = call(8080, "/v1/events", {"events": [{"user_id": e[0], "item_id": e[1], "ts": e[2], "kind": "purchase"}]})
            self.codes.append((time.time(), code))
            if code == 202:
                self.events[e] = time.time()

    def sell_out(self):
        for n in range(10**9):
            if not self.on:
                return
            if call(8081, "/v1/admin/out-of-stock", {"add": [f"gone-{n}"]})[0] == 200:
                self.stock[f"gone-{n}"] = time.time()
            time.sleep(0.3)

    def stop(self):
        self.on = False
        for t in self.threads:
            t.join()


def missing(answered, held, end):
    """How many of answered before end are not in held, and how long before end the first of them was."""
    lost = [t for x, t in answered.items() if t < end and x not in held]
    return f"{len(lost)} of {sum(t < end for t in answered.values())}" + (f", the first {end - min(lost):.2f} s before" if lost else ""), end - min(lost, default=end)


def main():
    p = argparse.ArgumentParser(usage=__doc__.split("\n")[2].removeprefix("usage: "))
    p.add_argument("what", choices=["cut", "full"])
    p.add_argument("tag")
    p.add_argument("rounds", type=int, nargs="?", default=1)
    p.add_argument("--compose", default=ROOT / "deploy/compose.yaml")
    p.add_argument("--load", type=float, default=20, help="seconds of load before the outage")
    a = p.parse_args()
    d = pathlib.Path(tempfile.mkdtemp(prefix="outage-"))
    disk, image = d / "disk", d / "disk.img"
    env = {**os.environ, "COMPOSE_PROFILES": "app", "DATA": str(d), "IMAGE_PREFIX": "recserve/", "TAG": a.tag}

    def compose(*args, **kw):
        return sh("docker", "compose", "-f", a.compose, "-f", d / "override.yaml", *args, env=env, **kw)

    def container(name):
        return f"outage-{name}-1"

    def mount():
        sh("mount", "-o", "loop", image, disk)

    def unmount():
        for _ in range(20):
            if not os.path.ismount(disk) or subprocess.run(["umount", str(disk)], capture_output=True).returncode == 0:
                return
            time.sleep(0.5)
        sys.exit(f"{disk} cannot be unmounted")

    def ready(limit):
        begin = time.time()
        while call(8080, "/readyz")[0] != 200:
            if time.time() > begin + limit:
                return False
            time.sleep(0.5)
        return True

    ok = True
    try:
        d.chmod(0o755)  # the gateway reads it as another user
        sh(sys.executable, ROOT / "tools/bundle/sample_orders.py", d)
        tools = ["docker", "run", "--rm", "-v", f"{d}:/data", f"recserve/bundle:{a.tag}"]
        sh(*tools, "split", "orders.csv", "day1", "--for-sale", "for-sale.csv")
        version = sh(*tools, "build", "day1", "day1/bundle", "--category", "Shop", "--encoder", "onnx", "--ranker", "--stream", 14, "--recency", "--retention", 365).split()[-1]
        env |= {"BUNDLE": f"day1/bundle/{version}", "PRELOAD": "day1/Shop.train.csv.gz,day1/Shop.valid.csv.gz,day1/Shop.test.csv.gz"}
        (d / "override.yaml").write_text(OVERRIDE.format(disk))
        disk.mkdir()
        sh("truncate", "-s", "4G", image)
        sh("mkfs.ext4", "-q", image)
        mount()
        for name, user in ("kafka", 1000), ("valkey", 0):
            (disk / name).mkdir()
            os.chown(disk / name, user, user)
        compose("up", "-d")
        if not ready(120):
            sys.exit("the gateway did not start: " + compose("logs", "--tail", "20"))
        for n in range(a.rounds):
            load = Load()
            time.sleep(a.load)
            if a.what == "cut":
                fd = os.open(disk, os.O_RDONLY)
                fcntl.ioctl(fd, 0x8004587D, struct.pack("I", 2))  # EXT4_IOC_SHUTDOWN, without a last write of its journal
                os.close(fd)
                end = time.time()
                sh("docker", "kill", *sh("docker", "ps", "-q", "--filter", "name=^outage-").split())
                load.stop()
                compose("down")
                unmount()
                mount()
                subprocess.run(["docker", "compose", "-f", a.compose, "-f", d / "override.yaml", "up", "-d"], env=env, capture_output=True)
                begin, good = time.time(), ready(60)
            else:
                with open(disk / "filler", "wb") as f:
                    while True:
                        try:
                            f.write(bytes(1 << 20))
                            f.flush()
                        except OSError:
                            break
                time.sleep(25)
                (disk / "filler").unlink()
                end = begin = time.time()
                good = ready(60)
                while time.time() < begin + 60 and [c for _, c in load.codes[-20:]] != [202] * 20:
                    time.sleep(0.5)
                good = good and load.codes[-1][1] == 202
                load.stop()
                end = time.time()
            took = time.time() - begin
            time.sleep(5)  # ingest applies what waited
            records = sh("docker", "exec", container("kafka"), "/opt/kafka/bin/kafka-console-consumer.sh", "--bootstrap-server", "localhost:9092", "--topic", "events",
                         "--from-beginning", "--timeout-ms", "5000", check=False)
            kafka = {(e["user_id"], e["item_id"], e["ts"]) for e in map(json.loads, records.splitlines()) if "user_id" in e}
            valkey = ["docker", "exec", container("valkey"), "valkey-cli", "--raw"]
            users, histories = sorted({u for u, _, _ in load.events}), set()
            for i in range(0, len(users), 300):
                histories |= {(u, item, int(ts)) for u, item, ts in map(str.split, sh(*valkey, "eval", HISTORIES, "0", *users[i:i + 300], check=False).splitlines() if good else [])}
            try:
                stock = set(json.loads(sh(*valkey, "hget", "out-of-stock", "items", check=False)))
            except ValueError:
                stock = set()
            found = [missing(load.events, kafka, end), missing(load.events, histories, end), missing(load.stock, stock, end)]
            restarts = sh("docker", "inspect", "-f", "{{.RestartCount}}", container("valkey"), container("kafka")).split()
            good = good and max(s for _, s in found) <= LOST
            ok = ok and good
            print(f"{a.what} {n + 1}: {'ok' if good else 'FAILED'}, back after {took:.0f} s, restarts of Valkey {restarts[0]} and of Kafka {restarts[1]}. Missing in Kafka "
                  f"{found[0][0]}; in the histories {found[1][0]}; of the items out of stock {found[2][0]}", flush=True)
            if not good:
                print(compose("logs", "--no-color", "--tail", "5", "kafka", "valkey"), flush=True)
                break
    finally:
        if (d / "override.yaml").exists():
            compose("down", check=False)
        unmount()
        shutil.rmtree(d)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
