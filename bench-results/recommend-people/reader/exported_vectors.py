"""A bundle with --vectors-from, whose vectors know the oldest of the three files alone. At a made-up shop six new customers buy a product that one customer
had in that file. Then somebody new orders it: how many of the first four and ten are other products of that one customer (D422)?

usage: exported_vectors.py SEED"""

import pathlib
import random
import shutil
import subprocess
import sys
import time

from common import DAY, WORK, Gateway, build, files, histories, shop, write

seed = int(sys.argv[1])
r = random.Random(seed)
rows, _ = shop(seed + 400, 1500, 2500, 12, 9)
now = int(time.time() * 1000)
had, buyers = histories(rows)
common = [i for i, b in buyers.items() if len(b) >= 15]
cut = sorted(t for *_, t in rows)[int(len(rows) * .75)]
buyer = {i: next(iter(b)) for i, b in buyers.items() if len(b) == 1}
last = {i: t for _, i, t in rows}  # the rows are by time
targets = [i for i in sorted(buyer) if len(had[buyer[i]]) >= 8 and last[i] < cut][:60]
new = [(f"k{k}-{x}", i, now - 2 * DAY + 10 + j) for x in targets for k in range(6) for j, i in enumerate((x, r.choice(common)))]
d = write(str(WORK / f"exported-{seed}"), rows + new)
subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("export.py")), d, f"{d}/export"], check=True)
for what, options in (("ALS of all three files", ()), ("--vectors-from, learned from the oldest", ("--vectors-from", f"{d}/export"))):
    g = Gateway(build(d, extra=options), files(d))
    g.events([(f"h-{x}", x, now - DAY) for x in targets])
    four = ten = read = another_four = another_ten = 0
    for n, x in enumerate(targets):
        theirs, others = had[buyer[x]].keys() - {x}, had[buyer[targets[n - 1]]].keys() - {x}
        got = g.ask(f"h-{x}", ts=now + 1000)
        ids = [i["id"] for i in got["items"]]
        read += got["ranking"] == "ranker"
        four += len(theirs & set(ids[:4])) / 4
        ten += len(theirs & set(ids)) / 10
        another_four += len(others & set(ids[:4])) / 4
        another_ten += len(others & set(ids)) / 10
    g.stop()
    m = len(targets)
    print(f"{seed} | {what:39} | read {read}/{m}, of four {four / m:.0%} (another's {another_four / m:.0%}), of ten {ten / m:.0%} ({another_ten / m:.0%})", flush=True)
shutil.rmtree(d)
