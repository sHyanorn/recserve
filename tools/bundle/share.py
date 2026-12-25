"""The repurchase share of `own` "auto" through the builder and the gateway,
beside those of before it (docs/DECISIONS.md, D245).

usage: share.py ask WORK --old TREE [--jobs N]
       share.py together WORK --old TREE --valkey HOST:PORT
       share.py table WORK OUT --old TREE

TREE is a worktree at OLD with bin/gateway built in it, and WORK that of
own_auto.py, whose lines and read have run for BUNDLES. ask builds each bundle
with either builder and asks for every customer of the period, without `own`,
with 5 places and with "auto": the bundle of before of either gateway, and that
of now of the gateway of now. together starts the gateways of both versions
side by side on one Valkey, which it empties before and after, and sends either
bundle to the gateway that does not know it. table holds the answers against
each other and against own_auto.py's replay, and ends if one that must be the
same is not.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import argparse
import http.client
import json
import os
import socket
import subprocess
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import own
import own_auto as oa
import short_histories as sh

import numpy as np

OLD = "12c7fd8"  # the last commit without the share, what 0.5.0 is made of
BUNDLES = [(name, at, seed) for seed in (1, 2) for name, at in (("X5-1", 1), (oa.GROCERY, 1), ("cosmetics", 1), ("uci", 14))]
SIDES = {"before": ("old", "old"), "the bundle of before, the gateway of now": ("old", "new"), "now": ("new", "new")}  # whose builder and whose gateway
PAIR = ("uci", 14, 1)  # what together asks
SHARE = "the repurchase share"


def trees(old):
    if sh.head(old) != OLD:
        sys.exit(f"{old} is at {sh.head(old)}, want {OLD}")
    return {"old": old, "new": sh.ROOT}


def asked(a):
    """Keeps the answers for a bundle's customers, {side: {how: [[item, score, own]...]}}, and the two bundles."""
    (name, at, seed), tree, work = a
    to = work / "share" / name / f"{seed}-{at}"
    if (to / "answers.json").exists():
        return
    began, c = time.time(), oa.case(name, work)
    T, got = c.starts[at], {}
    users = oa.customers_of(c.rows, T)
    ba.split_of(to, c.rows, T)
    files = [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")]
    made = {}
    for whose in ("old", "new"):
        there = sorted((to / whose / "bundle").glob("*/manifest.json"))
        made[whose] = there[0].parent.name if there else sh.bundle(tree[whose], to / "split", to / whose / "bundle", "Shop", seed, **sh.SHOP)
    for side, (builder, server) in SIDES.items():
        with own.gateway(to / builder, made[builder], files, (sh.free_port(), sh.free_port()), (), tree[server] / "bin/gateway") as g:
            got[side] = {how: [[[i["id"], i["score"], i.get("own", False)] for i in own.ask(g, made[builder], "/v1/recommend", user_id=u, k=sh.K, ts=T, **({} if places is None else {"own": places}))] for u in users]
                         for how, places in again.ASKED.items()}
    (to / "answers.new").write_text(json.dumps({"users": users, "bundles": made, "sides": got}))
    (to / "answers.new").rename(to / "answers.json")
    print(name, at, seed, f"{len(users)} requests, {time.time() - began:.0f} s", flush=True)


def replayed(name, at, seed, work):
    """own_auto.py's lists with the share, {customer: [[item, score, own]...]}, the own items first."""
    path, c = work / "read" / name / f"{seed}-{at}.npz", oa.case(name, work)
    r, T = oa.Requests(path), c.starts[at]
    items = [None, *sorted({i for _, i, t in c.rows if T - ba.EXPORT <= t < T})]
    score, _ = oa.scores_of(oa.WAYS[SHARE], oa.Numbers(r, r.file["items"]), *oa.newest_lessons(path))
    place, places = r.place(score), r.places(score)
    lists = [[None] * n for n in np.minimum(places, r.d["n_own"])]
    for k in np.flatnonzero(place < places[r.of]):
        lists[r.of[k]][place[k]] = [items[r.d["own"][k]], float(score[k]), True]
    for k, i, s in zip(r.new_of, r.d["new"], r.d["new_score"]):
        if len(lists[k]) < sh.K:
            lists[k].append([items[i], float(s), False])
    return dict(zip(r.d["user"].tolist(), lists))


def compared(a):
    """Of a bundle how many answers of each side are the same as another's to the bit, and how many of now's "auto" hold the replay's items, in its order and with scores within 0.001."""
    (name, at, seed), work = a
    d = json.loads((work / "share" / name / f"{seed}-{at}" / "answers.json").read_text())
    side, users = d["sides"], d["users"]
    same = {(what, how): sum(x == y for x, y in zip(side["before"][how], side[what][how])) for what in list(SIDES)[1:] for how in again.ASKED}
    theirs, items, order, own_first = replayed(name, at, seed, work), 0, 0, 0
    for u, got in zip(users, side["now"]["own auto"]):
        want = theirs[u]
        items += sorted((i, o) for i, _, o in got) == sorted((i, o) for i, _, o in want)
        order += [(i, o) for i, _, o in got] == [(i, o) for i, _, o in want] and all(abs(x[1] - y[1]) < 1e-3 for x, y in zip(got, want))
        own_first += sum(o for *_, o in got)
    return len(users), same, items, order, own_first / len(users)


# One Valkey


def post(port, path, body):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=300)
    c.request("POST", path, json.dumps(body))
    r = c.getresponse()
    return r.status, json.loads(r.read())


def refused(binary, bundle, files):
    """What the gateway says that ends at its start on a bundle."""
    lib = next((pathlib.Path(sys.prefix) / "lib").glob("python*/site-packages/onnxruntime/capi/libonnxruntime.so.*"))
    done = subprocess.run([binary, "-addr", "127.0.0.1:0", "-admin-addr", "", "-bundle", bundle, "-history-retention", "8760h", "-ort-lib", lib, "-preload", ",".join(map(str, files))], capture_output=True, text=True, timeout=300)
    if not done.returncode:
        sys.exit(f"{binary} served {bundle}")
    return done.stderr.strip().split("\n")[-1]


def together(a):
    tree, (name, at, seed) = trees(a.old), PAIR
    to = a.work / "share" / name / f"{seed}-{at}"
    d, c = json.loads((to / "answers.json").read_text()), oa.case(name, a.work)
    T, users, made = c.starts[at], d["users"], d["bundles"]
    files, dirs = [to / f"split/Shop.{s}.csv.gz" for s in ("train", "valid", "test")], {w: to / w / "bundle" / made[w] for w in made}
    out = {"start": refused(tree["old"] / "bin/gateway", dirs["new"], files)}

    def valkey(*words):
        host, port = a.valkey.rsplit(":", 1)
        with socket.create_connection((host, int(port))) as s:
            s.sendall(b"*%d\r\n" % len(words) + b"".join(b"$%d\r\n%s\r\n" % (len(w), w) for w in (w.encode() for w in words)))
            return s.recv(1 << 16)
    valkey("FLUSHALL")
    ports, flags = {w: (sh.free_port(), sh.free_port()) for w in made}, ("-valkey-addr", a.valkey)

    def lists(w, how, version, ts=T, some=users):
        c = http.client.HTTPConnection("127.0.0.1", ports[w][0])
        return [[[i["id"], i["score"], i.get("own", False)] for i in own.ask(c, version, "/v1/recommend", user_id=u, k=sh.K, ts=ts, **({} if how is None else {"own": how}))] for u in some]
    with own.gateway(to / "old", made["old"], files, ports["old"], flags, tree["old"] / "bin/gateway"), own.gateway(to / "new", made["new"], files, ports["new"], flags, tree["new"] / "bin/gateway"):
        for w, side in (("old", "before"), ("new", "now")):  # by turns, as the histories are read by both
            for how, places in again.ASKED.items():
                if lists(w, places, made[w]) != d["sides"][side][how]:
                    sys.exit(f"{side}, {how}: other answers on the Valkey that both have")
        out["alike"] = len(users) * len(again.ASKED) * len(made)
        # What one gateway takes the other knows.
        items = (dirs["new"] / "items.ids").read_text().split("\n")
        had = {(u, i) for u, i, t in c.rows if t < T}
        bought = {u: next(i for i in items[k % 100 :] if (u, i) not in had) for k, u in enumerate(users)}
        for k, u in enumerate(users):
            status, answer = post(ports[("old", "new")[k % 2]][0], "/v1/events", {"events": [{"user_id": u, "item_id": bought[u], "ts": T}]})
            if status // 100 != 2:
                sys.exit(f"{u}: {status} {answer}")
        seen = full = 0
        for w in made:
            c_ = http.client.HTTPConnection("127.0.0.1", ports[w][0])
            for u in users:
                items_ = own.ask(c_, made[w], "/v1/recommend", user_id=u, k=100, own=100, ts=T + 1)
                there = any(i["id"] == bought[u] and i.get("own") for i in items_)
                seen, full = seen + there, full + (not there and all(i.get("own") and i["score"] > 1 for i in items_))  # a hundred items bought more often stand before it
        if seen + full != 2 * len(users):
            sys.exit(f"{2 * len(users) - seen - full} answers do not know an event that the other gateway took, or their own")
        out |= {"events": len(users), "seen": seen, "full": full}
        status, answer = post(ports["old"][1], "/v1/admin/swap", {"bundle": str(dirs["new"])})
        if status < 400 or lists("old", 5, made["old"], some=users[:50]) != lists("old", 5, made["old"], some=users[:50]):
            sys.exit(f"the swap of the gateway of before to the bundle of now: {status} {answer}")
        out["swap"] = [status, answer]
        # And the gateway of now goes to the bundle of before and back.
        for w in ("old", "new"):
            status, answer = post(ports["new"][1], "/v1/admin/swap", {"bundle": str(dirs[w])})
            if status != 200 or answer.get("warning"):
                sys.exit(f"the swap of the gateway of now to {w}: {status} {answer}")
            lists("new", "auto", made[w], T + 1, users[:200])
        out["back"] = "the gateway of now took the bundle of before and its own again"
    valkey("FLUSHALL")
    (to / "together.json").write_text(json.dumps(out))
    print(json.dumps(out, indent=1))


def table(a):
    trees(a.old)
    with ProcessPoolExecutor(a.jobs) as ex:
        found = list(ex.map(compared, [(b, a.work) for b in BUNDLES]))
    rows = []
    for (name, at, seed), (n, same, items, order, shown) in zip(BUNDLES, found):
        if bad := {k: v for k, v in same.items() if v != n and not (k[0] == "now" and k[1] == "own auto")}:
            sys.exit(f"{name} {at} {seed}: of {n} answers the same are {bad}")
        rows.append(f"| {name} | {at + 1} | {seed} | {n:,} | " + " | ".join(f"{same[k]:,}" for k in same) + f" | {items:,} | {order:,} | {shown:.2f} |")
    t = json.loads((a.work / "share" / PAIR[0] / f"{PAIR[2]}-{PAIR[1]}" / "together.json").read_text().replace(str(a.work), "WORK"))
    sides = list(SIDES)
    sh.write(a.out, ["# The repurchase share through the builder and the gateway", "", f"`share.py table` at {sh.head()}, beside the builder and the gateway of {OLD}, which 0.5.0 is made of. Ten places, for each customer who buys in 28 days and had bought before, asked for at their start. The same means the same items in the same places with the same scores and marks.", "",
                     "| shop | period | seed of ALS | requests | " + " | ".join(f"{what}: {how}" for what in sides[1:] for how in ("without `own`, the same as before", "`own` 5, the same", "`own` \"auto\", the same")) + " | now, `own` \"auto\": the replay's items | the replay's items in its places, scores within 0.001 | own items shown |",
                     "|---|---:|---:|" + "---:|" * 10, *rows, "", "## Two versions at once", "", f"The gateways of {OLD} and of here side by side on one Valkey, each with its own builder's bundle of the row {PAIR[0]}, {PAIR[1] + 1}, {PAIR[2]}:", "",
                     f"- Their {t['alike']:,} answers are those that each gives alone", f"- Of {t['events']:,} events, sent to either in turn, one for each customer, {t['seen']:,} of the {2 * t['events']:,} answers of both to `own` 100 show the item as bought, and the {t['full']:,} others hold 100 items that the customer bought more often", f"- {t['back'].capitalize()}, without a warning", "",
                     f"The gateway of {OLD}, given the bundle of here, at a swap answers {t['swap'][0]} and goes on with its own:", "", "```", json.dumps(t["swap"][1], ensure_ascii=False), "```", "", "and at its start ends with:", "", "```", t["start"], "```"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="The repurchase share through the builder and the gateway (D245).")
    sub = p.add_subparsers(dest="step", required=True)
    for step in ("ask", "together", "table"):
        s = sub.add_parser(step)
        s.add_argument("work", type=pathlib.Path)
        if step == "table":
            s.add_argument("out", type=pathlib.Path)
        s.add_argument("--old", type=pathlib.Path, required=True, metavar="TREE")
        s.add_argument("--jobs", type=int, default=os.cpu_count())
        if step == "together":
            s.add_argument("--valkey", required=True, metavar="HOST:PORT")
    a = p.parse_args()
    a.work, a.old = a.work.resolve(), a.old.resolve()
    if a.step == "ask":
        with ProcessPoolExecutor(a.jobs, max_tasks_per_child=1) as ex:
            list(ex.map(asked, [(b, trees(a.old), a.work) for b in BUNDLES]))
    elif a.step == "together":
        together(a)
    elif a.out.exists():
        sys.exit(f"{a.out} exists")
    else:
        table(a)
