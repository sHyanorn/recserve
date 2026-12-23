"""Which of two bundles shows customers more of what they buy next, on the shop's newest file.

usage: compare_bundles.py DATA A B [--category C]

A and B are the host:port of two gateways, one on each bundle, A on the one
that serves today. Both hold the events of DATA's three files, by -preload,
and a request reads only those before its time. Neither bundle may have
learned from C.test.csv.gz, which the gateway's -test-split checks. Each
customer of that file is asked for once at both, ten items at the time of
their first order in it. An item is right if the customer buys it in the
file and never bought it before. The output gives the right items a customer, the difference with its 95%
interval over the customers, and what it says of the two bundles, or no
verdict and exit status 1 if a request failed or an answer was degraded.
"""

import argparse
import http.client
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import build
from hits import contrast, hits

K = 10
NOTE = ("A right item is one that the customer buys in this file and never bought before; buying again does not count. They bought these items "
        "without having been shown them, so only an A/B test tells what a bundle sells. Judge a bundle that you chose by this file on the next one.")


def ask(address, asked):
    """The answers of the gateway at address for asked, {customer: time}, a
    customer without one if the request failed, why each failed, and the
    bundle."""
    c, answers, failed, version = http.client.HTTPConnection(address, timeout=30), {}, Counter(), None
    for user, ts in asked.items():
        try:
            c.request("POST", "/v1/recommend", json.dumps({"user_id": user, "k": K, "ts": ts}))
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
        if a["degraded"]:
            failed["degraded: " + ", ".join(a["degraded"])] += 1
        elif a["model_version"] != version:
            failed["another bundle, after a swap"] += 1
        else:
            answers[user] = a
    return answers, failed, version


def verdict(low, high):
    """What the interval of B - A says."""
    if low > 0:
        return "B shows customers more of what they buy next. Serve B."
    if high < 0:
        return "A shows customers more of what they buy next. Keep A."
    return "This file cannot tell the two apart. Keep A, the bundle you serve now."


def main(data, a, b, category):
    before, orders = defaultdict(set), defaultdict(set)
    for split in ("train", "valid"):
        for user, item, ts in build.read_split(data, split, category):
            before[user].add(item)
            orders[user].add(ts)
    asked, bought = {}, defaultdict(set)
    for user, item, ts in build.read_split(data, "test", category):
        asked[user] = min(ts, asked.get(user, ts))
        bought[user].add(item)
    with ThreadPoolExecutor() as ex:
        results = list(ex.map(ask, (a, b), (asked, asked)))
    for name, address, (answers, failed, version) in zip("AB", (a, b), results):
        short = sum(len(x["items"]) < K for x in answers.values())
        print(f"{name}: {address}, bundle {version}: {len(answers)} of {len(asked)} customers answered, {short} with fewer than {K} items"
              + "".join(f"; {n} failed, {why}" for why, n in failed.items()))
    if any(failed for _, failed, _ in results):
        sys.exit("no verdict: every customer needs both answers. Start both gateways with -preload of the three files and every -budget- flag "
                 "at 0, and ask again")
    if known := [u for u in asked if u in before]:
        for name, (answers, _, _) in zip("AB", results):
            if not any(answers[u]["coverage"] for u in known):
                sys.exit(f"no verdict: {name} knows none of the customers. Start it with -preload of the three files")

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
