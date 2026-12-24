"""same.py FILES N PORT:ADMIN PORT:ADMIN: two gateways on localhost that hold the same events load FILES, split files with a
comma between them, while customers ask each of them, and then give the same bytes for N customers and N items (D179)."""
import csv
import gzip
import json
import random
import sys
import threading
import urllib.error
import urllib.request

files, n, gateways = sys.argv[1].split(","), int(sys.argv[2]), [g.split(":") for g in sys.argv[3:]]
rows = []
for path in files:
    with gzip.open(path, "rt") as f:
        rows += [(r[0], r[1], int(r[3])) for r in list(csv.reader(f))[1:]]
end = max(ts for _, _, ts in rows) + 1
rng = random.Random(1)
users, items = (rng.sample(sorted({r[k] for r in rows[-len(rows) // 10:]}), n) for k in (0, 1))
asks = [("recommend", {"user_id": u, "k": 20, "ts": end, **({"own": "auto"} if i % 2 else {})}) for i, u in enumerate(users)]
asks += [("similar", {"item_id": i, "k": 20, "ts": end}) for i in items]


def post(port, path, body):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://localhost:{port}/v1/{path}", json.dumps(body).encode()), timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code != 404:  # an item that the bundle does not hold, since the files are newer
            raise
        return e.read()


answers = []
for port, admin in gateways:
    loaded, during = threading.Event(), 0
    load = threading.Thread(target=lambda: (post(admin, "admin/preload", {"files": files}), loaded.set()))
    load.start()
    while not loaded.is_set():
        path, body = asks[during % len(asks)]
        post(port, path, body | {"k": 19})  # another key in the cache than the same request after the load
        during += 1
    load.join()
    got = [post(port, *ask) for ask in asks]
    incomplete = sum(bool(json.loads(a).get("degraded")) for a in got)
    print(f"{during} requests while the files were loaded, then {len(got)}, {incomplete} of them with something missing")
    answers.append(got)
other = sum(a != b for a, b in zip(*answers))
print(f"{len(asks) - other} of {len(asks)} answers are the same bytes")
sys.exit(other > 0)
