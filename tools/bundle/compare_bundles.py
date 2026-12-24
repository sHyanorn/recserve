"""Which of two bundles shows customers more of what they buy next, on the shop's newest file.

usage: compare_bundles.py DATA A B [--category C]

A and B are the host:port of two gateways, one on each bundle, A on the one
that serves today. It waits until both have loaded their files. Both hold the
events of DATA's three files, by -preload, and a request reads only those
before its time. Neither bundle may have learned from C.test.csv.gz: each
must be in DATA/bundle, where the build writes it, and its manifest says up to
when it has learned. Each customer of that file is asked for once at
both, ten items at the time of their first order in it. An item is right if the customer buys it in the
file and never bought it before. The output gives the right items a
customer, the difference with its 95% interval over the customers, and what
it says of the two bundles, or no verdict and exit status 1 if a request
failed, an answer was degraded, the two hold other events of a customer, or a
bundle has learned from the file or is not in DATA/bundle.
"""

import argparse
import bisect
import http.client
import json
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import build
import fresh
from hits import contrast, hits

K = 10
WAIT = 300  # seconds in which both gateways must have loaded their files
NOTE = ("A right item is one that the customer buys in this file and never bought before; buying again does not count. They bought these items "
        "without having been shown them, so only an A/B test tells what a bundle sells. Judge a bundle that you chose by this file on the next one. "
        "If you built the one you keep with --cutoff, build it again without and serve that.")


def ready(address, until):
    """Whether the gateway at address has loaded its files before the time
    until: only then does it listen, and answer /readyz."""
    while True:
        c = http.client.HTTPConnection(address, timeout=5)
        try:
            c.request("GET", "/readyz")
            if c.getresponse().status == 200:
                return True
        except (OSError, http.client.HTTPException):
            pass
        finally:
            c.close()
        if time.monotonic() > until:
            return False
        time.sleep(1)


def ask(address, asked, quiet=(), **more):
    """The answers of the gateway at address for asked, {customer: time}, a
    customer without one if the request failed, why each failed, and the
    bundle. At a time in quiet the shop had sold nothing for a day, so an
    empty stream window is no fault: the answer is what customers saw.
    more goes into every request."""
    c, answers, failed, version = http.client.HTTPConnection(address, timeout=30), {}, Counter(), None
    for user, ts in asked.items():
        try:
            c.request("POST", "/v1/recommend", json.dumps({"user_id": user, "k": K, "ts": ts, **more}))
            r = c.getresponse()
            body = r.read()
            if r.status != 200:
                failed[f"status {r.status}"] += 1
                continue
            a = json.loads(body)
        except (OSError, http.client.HTTPException) as e:
            c.close()
            failed[f"{type(e).__name__}: {e}"] += 1
            if not answers:
                break  # there is no gateway
            continue
        version = version or a["model_version"]
        if faults := [d for d in a["degraded"] if d != "stream_window_empty" or ts not in quiet]:
            failed["degraded: " + ", ".join(faults)] += 1
        elif a["model_version"] != version:
            failed["another bundle, after a swap"] += 1
        else:
            answers[user] = a
    return answers, failed, version


def unseen(data, category, name, version, first):
    """Ends without a verdict unless the bundle has learned from no event from first on, the first time of the newest file: it
    would know what it is asked."""
    path = f"{data}/bundle/{version}/manifest.json"
    try:
        with open(path) as f:
            cutoff = json.load(f)["train_cutoff_ts"]
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"no verdict: {path} does not say up to when {name}'s bundle has learned ({type(e).__name__}). Build both bundles into {data}/bundle")
    if cutoff >= first:
        sys.exit(f"no verdict: {name}'s bundle {version} has learned from orders of {category}.test.csv.gz, the file it is asked about, so it knows the "
                 f"answers. Build both bundles again with --cutoff {first}, or CUTOFF={first} for make bundle, and start each gateway with "
                 f"-test-split {data}/{category}.test.csv.gz, which refuses such a bundle")


def verdict(low, high):
    """What the interval of B - A says."""
    if low > 0:
        return "B shows customers more of what they buy next. Serve B."
    if high < 0:
        return "A shows customers more of what they buy next. Keep A."
    return "This file cannot tell the two apart. Keep A, the bundle you serve now."


def main(data, a, b, category):
    print(f"waiting up to {WAIT // 60} minutes until both gateways have loaded their files", file=sys.stderr, flush=True)
    until = time.monotonic() + WAIT
    for name, address in (("A", a), ("B", b)):
        if not ready(address, until):
            sys.exit(f"no verdict: {name}, {address}, is not ready after {WAIT // 60} minutes. docker logs says why")
    before, orders, times = defaultdict(set), defaultdict(set), []
    for split in ("train", "valid"):
        for user, item, ts in build.read_split(data, split, category):
            before[user].add(item)
            orders[user].add(ts)
            times.append(ts)
    asked, bought = {}, defaultdict(set)
    for user, item, ts in build.read_split(data, "test", category):
        asked[user] = min(ts, asked.get(user, ts))
        bought[user].add(item)
        times.append(ts)
    times.sort()
    quiet = {ts for ts in asked.values() if bisect.bisect_left(times, ts) == bisect.bisect_left(times, ts - fresh.DAY)}
    known = [u for u in asked if u in before]
    # Asked once for its bundle's version, before all the others, which take minutes.
    probe = dict([min(asked.items(), key=lambda a: a[1])])
    for name, address in (("A", a), ("B", b)):
        if version := ask(address, probe)[2]:  # without one the requests below fail and say why
            unseen(data, category, name, version, min(asked.values()))
    # What a customer has bought most and how often, up to the end of the files, which no bundle has a say in.
    probes = dict.fromkeys(known[:: len(known) // 100 + 1], times[-1] + 1)
    with ThreadPoolExecutor() as ex:
        results = list(ex.map(lambda address: ask(address, asked, quiet), (a, b)))
        probed = list(ex.map(lambda address: ask(address, probes, k=100, own=100), (a, b)))
    for name, address, (answers, failed, version) in zip("AB", (a, b), results):
        short = sum(len(x["items"]) < K for x in answers.values())
        print(f"{name}: {address}, bundle {version}: {len(answers)} of {len(asked)} customers answered, {short} with fewer than {K} items"
              + "".join(f"; {n} failed, {why}" for why, n in failed.items()))
    if any(failed for _, failed, _ in results + probed):
        sys.exit("no verdict: every customer needs both answers. Start both gateways with -preload of the three files and every -budget- flag "
                 "at 0, and ask again")
    for name, (answers, _, _) in zip("AB", results):
        if known and not any(answers[u]["coverage"] for u in known):
            sys.exit(f"no verdict: {name} knows none of the customers. Start it with -preload of the three files")
    for u in probes:
        x, y = ([(i["id"], i["score"]) for i in answers[u]["items"] if i.get("own")] for answers, _, _ in probed)
        if x != y:
            sys.exit(f"no verdict: the gateways hold different events of customer {u}. Start both with -preload of the three files")

    print(f"\n| customers of {category}.test.csv.gz | number | right of {K}: A | B | B - A, 95% interval | B / A, 95% interval |\n|---|---:|---:|---:|---:|---:|")
    out = None
    for name, users in (("all", list(asked)), ("with orders at two times or more before", [u for u in asked if len(orders.get(u, ())) > 1])):
        if not users:
            continue
        ha, hb = (hits([[i["id"] for i in answers[u]["items"]] for u in users], [bought[u] - before.get(u, set()) for u in users])
                  for answers, _, _ in results)
        c = contrast(hb, ha)
        out = out or c["difference_95"]
        ratio = "{:.2f} ({:.2f} to {:.2f})".format(c["ratio"], *c["ratio_95"]) if ha.any() else "none right in A"
        print(f"| {name} | {len(users)} | {ha.mean():.4f} | {hb.mean():.4f} | "
              + "{:+.4f} ({:+.4f} to {:+.4f})".format(c["difference"], *c["difference_95"]) + f" | {ratio} |")
    print(f"\n{verdict(*out)}\n{NOTE}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Which of two bundles shows customers more of what they buy next, on the newest of the three files.")
    p.add_argument("data", help="the directory of the three files, as the build takes it")
    p.add_argument("a", help="host:port of the gateway with the bundle that serves today")
    p.add_argument("b", help="host:port of the gateway with the other")
    p.add_argument("--category", default="Video_Games", help="the name the three files start with")
    main(**vars(p.parse_args()))
