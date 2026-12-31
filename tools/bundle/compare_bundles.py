"""What a bundle shows customers of what they buy next, on the shop's newest file: against the best sellers, a simple list, and another bundle.

usage: compare_bundles.py DATA A [B] [--category C]

A and B are the host:port of two gateways, one on each bundle, A on the one
that serves today; a shop with one bundle leaves B out. It waits until they have
loaded their files. Each holds the events of DATA's three files, by -preload,
and a request reads only those before its time. No bundle may have learned from
C.test.csv.gz: each must be in DATA/bundle, where the build writes it, and its
manifest says up to when it has learned. Each customer of that file, or of more than
ASKED so many drawn at random, the same each time (D197), is asked for
once at each, ten items at the time of their first order in it, and so is a
stranger, without the items that the customer had: the best sellers of that
time. An item is right if the customer buys it in the file and never bought it
before. Last each is asked with "own":"auto", beside the simple list that a shop
can write itself, and there an item bought before counts too (D392). The output gives the right items a customer, each difference with its
95% interval over the customers, and what it says of the bundles, which takes six
customers with more or fewer right items from one than from the other. It gives
no verdict and exit status 1 if a request failed, an answer was degraded, the two
hold other events of a customer, or a bundle has learned from the file or is not
in DATA/bundle.
"""

import argparse
import bisect
import http.client
import json
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import build
import fresh
from hits import contrast, hits

K = 10
PROBE = 100  # the most items that an answer holds
OFTEN = "with orders at two times or more before"
FEWEST = 6  # customers with more or fewer right items from one than from the other, for a verdict (D187, D390)
ASKED = 20_000  # customers, the most that are asked for (D197)
STREAM = 14  # the days of sales in the simple list, those of the best sellers with README.md's options
WAIT = 300  # seconds in which the gateways must have loaded their files
TODAY = ("What you can do today: {} show the best sellers, which the gateway gives for a user ID without events, with what the customer has "
         "bought in exclude. An item's page is another matter: /v1/similar shows what goes with the item, if ten customers or more bought it. If customers buy again, look at the last table. "
         "Compare again when you have more orders.")
NOTE = ("A right item is one that the customer buys in this file, and but for the last table one that they never bought before. The simple list there is one that a shop "
        f"can write itself: what the customer bought most often, of equals what sold more in the {STREAM} days before, and then the best sellers. They bought these items "
        "without having been shown them, so only an A/B test tells what a bundle sells. This file speaks for its own weeks: before you decide, compare again on the orders from before it, as tools/bundle/README.md says. Judge a bundle that you chose by this file on the next one. "
        f"It takes {FEWEST} customers with another number of right items to say that one is better. "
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


def ask(address, asked, quiet=(), stranger=None, had=None, **more):
    """The answers of the gateway at address for asked, {customer: time}, a
    customer without one if the request failed, why each failed, and the
    bundle. At a time in quiet the shop had sold nothing for a day, so an
    empty stream window is no fault: the answer is what customers saw.
    With stranger, a user ID without events, it asks for that one in place of
    each customer, without the items the customer had, had[customer]. more
    goes into every request."""
    c, answers, failed, version = http.client.HTTPConnection(address, timeout=30), {}, Counter(), None
    for user, ts in asked.items():
        q = {"user_id": user, "k": K, "ts": ts, **more}
        if stranger:
            q |= {"user_id": stranger, "exclude": sorted(had.get(user, ()))}
        try:
            c.request("POST", "/v1/recommend", json.dumps(q))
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


def lacks(address, items):
    """Those of items that the bundle of the gateway at address does not hold: an item page is answered 404 for them."""
    c, out = http.client.HTTPConnection(address, timeout=30), set()
    try:
        for item in items:
            c.request("POST", "/v1/similar", json.dumps({"item_id": item, "k": 1}))
            r = c.getresponse()
            r.read()
            if r.status == 404:
                out.add(item)
    except (OSError, http.client.HTTPException):
        pass  # the requests of the customers say why the gateway fails
    finally:
        c.close()
    return out


def same_events(x, y, unknown):
    """Whether x and y, a customer's items at two gateways with how often each was bought, most first, come from the same events.
    An answer leaves out the items that its bundle does not know, so those unknown to either count in neither. One with PROBE
    items may go on, and is then compared as far as it goes; a shorter one is whole."""
    ours, theirs = ([pair for pair in own if pair[0] not in unknown] for own in (x, y))
    n = min(len(ours), len(theirs))
    whole = [len(kept) for own, kept in ((x, ours), (y, theirs)) if len(own) < PROBE]
    return ours[:n] == theirs[:n] and all(n_kept == max(len(ours), len(theirs)) for n_kept in whole)


def verdict(low, high):
    """What the interval of B - A says."""
    if low > 0:
        return "B shows customers more of what they buy next. Serve B."
    if high < 0:
        return "A shows customers more of what they buy next. Keep A."
    return "This file cannot tell the two apart. Keep A, unless B has newer orders or items."


def against(what, name, low, high):
    """What the interval of a bundle - what, the best sellers or the simple list, says."""
    if low > 0:
        return f"{name[0].upper()}{name[1:]} beats {what}."
    if high < 0:
        return f"{name[0].upper()}{name[1:]} does worse than {what}."
    return f"This file cannot tell {name} from {what}."


def simple_list(times, ts, sold, best):
    """What a shop can show without a bundle: the items that a customer has bought most often, by times, {item: how often}, of equals what sold more in the
    STREAM days before ts, by sold, {item: its times in order}, and then the best sellers."""
    def order(item):
        return -times[item], bisect.bisect_left(sold[item], ts - STREAM * fresh.DAY) - bisect.bisect_left(sold[item], ts), item
    return [*sorted(times, key=order), *best][:K]


def figures(theirs, ours):
    """What decides on ours - theirs, two arrays of hits, and its cells: the interval, or 0 if fewer than FEWEST customers differ, the
    difference with its interval, and the ratio."""
    mean, *interval = contrast(ours, theirs)
    decides = interval if np.count_nonzero(ours != theirs) >= FEWEST else [0, 0]
    return decides, "{:+.4f} ({:+.4f} to {:+.4f})".format(mean, *interval), f"{ours.sum() / theirs.sum():.2f}" if theirs.any() else "none right in A"


def main(data, a, b, category):
    addresses = [a, b] if b else [a]
    print(f"waiting up to {WAIT // 60} minutes until {'both gateways have loaded their' if b else 'the gateway has loaded its'} files",
          file=sys.stderr, flush=True)
    until = time.monotonic() + WAIT
    for name, address in zip("AB", addresses):
        if not ready(address, until):
            sys.exit(f"no verdict: {name}, {address}, is not ready after {WAIT // 60} minutes. docker logs says why")
    before, orders, times, sold = defaultdict(Counter), defaultdict(set), [], defaultdict(list)
    for split in ("train", "valid"):
        for user, item, ts in build.read_split(data, split, category):
            before[user][item] += 1
            orders[user].add(ts)
            times.append(ts)
            sold[item].append(ts)
    asked, bought = {}, defaultdict(set)
    for user, item, ts in build.read_split(data, "test", category):
        asked[user] = min(ts, asked.get(user, ts))
        bought[user].add(item)
        times.append(ts)
        sold[item].append(ts)
    for its in (times, *sold.values()):
        its.sort()
    first, buyers = min(asked.values()), len(asked)
    drawn = set(np.random.default_rng(1).permutation(buyers)[:ASKED].tolist())
    asked = {user: ts for n, (user, ts) in enumerate(asked.items()) if n in drawn}
    quiet = {ts for ts in asked.values() if bisect.bisect_left(times, ts) == bisect.bisect_left(times, ts - fresh.DAY)}
    known = [u for u in asked if u in before]
    # Asked once for its bundle's version, before all the others, which take minutes.
    probe = dict([min(asked.items(), key=lambda a: a[1])])
    for name, address in zip("AB", addresses):
        if version := ask(address, probe)[2]:  # without one the requests below fail and say why
            unseen(data, category, name, version, first)
    # What a customer has bought most and how often, up to the end of the files, which no bundle has a say in.
    probes = dict.fromkeys(known[:: len(known) // 100 + 1], times[-1] + 1) if b else {}
    items = sorted(set().union(*before.values()))
    some = items[:: len(items) // 20 + 1]
    for name, address in zip("AB", addresses):
        if 2 * len(gone := lacks(address, some)) > len(some):
            sys.exit(f"no verdict: the bundle of {name}, {address}, does not hold {len(gone)} of {len(some)} items taken from the files. They write "
                     f"the item IDs another way than the export that it was built from, as {min(gone)!r}")
    nobody = "nobody"
    while nobody in before or nobody in asked:
        nobody += "-"
    with ThreadPoolExecutor() as ex:
        results = list(ex.map(lambda address: ask(address, asked, quiet), addresses))
        probed = list(ex.map(lambda address: ask(address, probes, k=PROBE, own=PROBE), addresses))
        best = list(ex.map(lambda address: ask(address, asked, quiet, nobody, before), addresses))
        auto = list(ex.map(lambda address: ask(address, asked, quiet, own="auto"), addresses))
    if buyers > len(asked):
        print(f"asked for {len(asked)} of the {buyers} customers of {category}.test.csv.gz, drawn at random")
    for name, address, (answers, failed, version) in zip("AB", addresses, results):
        short = sum(len(x["items"]) < K for x in answers.values())
        print(f"{name}: {address}, bundle {version}: {len(answers)} of {len(asked)} customers answered, {short} with fewer than {K} items"
              + "".join(f"; {n} failed, {why}" for why, n in failed.items()))
    for name, (lists, _, _) in zip("AB", best):
        if short := sum(len(x["items"]) < K for x in lists.values()):
            print(f"{name}: {short} of the {len(lists)} lists of best sellers hold fewer than {K} items")
    if faults := sum((failed for _, failed, _ in results + probed + best + auto), Counter()):
        sys.exit(f"no verdict: every customer needs {'both answers' if b else 'an answer'}, and {'; '.join(faults)}. Start {'both gateways' if b else 'the gateway'} with -preload of the three files and every -budget- flag "
                 "at 0, and ask again")
    for name, (answers, _, _) in zip("AB", results):
        if known and not any(answers[u]["coverage"] for u in known):
            sys.exit(f"no verdict: {name} knows none of the customers. Start it with -preload of the three files")
    own = [{u: [(i["id"], i["score"]) for i in answers[u]["items"] if i.get("own")] for u in probes} for answers, _, _ in probed]
    # An item in the answers of one gateway alone is one that the bundle of the other may not know, as after a week with new items.
    seen = [{i for items in o.values() for i, _ in items} for o in own]
    unknown = lacks(a, seen[1] - seen[0]) | lacks(b, seen[0] - seen[1]) if b else set()
    for u in probes:
        if not same_events(own[0][u], own[1][u], unknown):
            sys.exit(f"no verdict: the gateways hold different events of customer {u}. Start both with -preload of the three files")

    groups = [(name, users) for name, users in (("all", list(asked)), (OFTEN, [u for u in asked if len(orders.get(u, ())) > 1])) if users]

    def right(answers, users):
        return hits([[i["id"] for i in answers[u]["items"]] for u in users], [bought[u] - before.get(u, {}).keys() for u in users])
    said = []
    if b:
        print(f"\n| customers of {category}.test.csv.gz | number | right of {K}: A | B | B - A, 95% interval | B / A |\n|---|---:|---:|---:|---:|---:|")
        for group, users in groups:
            ha, hb = (right(answers, users) for answers, _, _ in results)
            interval, difference, ratio = figures(ha, hb)
            said = said or [verdict(*interval)]
            print(f"| {group} | {len(users)} | {ha.mean():.4f} | {hb.mean():.4f} | {difference} | {ratio} |")
    print(f"\n| against the best sellers, {category}.test.csv.gz | number | right of {K}: the bundle | the best sellers | difference, 95% interval |\n|---|---:|---:|---:|---:|")
    lows, highs = [], []
    for name, (ours, _, _), (theirs, _, _) in zip(("A", "B") if b else ("the bundle",), results, best):
        for group, users in groups:
            hb, ho = right(theirs, users), right(ours, users)
            interval, difference, _ = figures(hb, ho)
            if group == "all":
                said.append(against("the best sellers", name, *interval))
                lows.append(interval[0])
                highs.append(interval[1])
            print(f"| {name}, {group} | {len(users)} | {ho.mean():.4f} | {hb.mean():.4f} | {difference} |")
    print(f"\n| with \"own\":\"auto\", {category}.test.csv.gz, items bought before counted too | number | right of {K}: the bundle | the simple list | difference, 95% interval |\n"
          "|---|---:|---:|---:|---:|")
    for name, (ours, _, _), (theirs, _, _) in zip(("A", "B") if b else ("the bundle",), auto, best):
        lists = {u: simple_list(before.get(u, {}), asked[u], sold, [i["id"] for i in theirs[u]["items"]]) for u in asked}
        for group, users in groups:
            hs, ho = hits([lists[u] for u in users], [bought[u] for u in users]), hits([[i["id"] for i in ours[u]["items"]] for u in users], [bought[u] for u in users])
            interval, difference, _ = figures(hs, ho)
            if group == "all":
                said.append(against("the simple list", f"{name} with \"own\":\"auto\"", *interval))
            print(f"| {name}, {group} | {len(users)} | {ho.mean():.4f} | {hs.mean():.4f} | {difference} |")
    # Where the file cannot tell, the best sellers are as good on a home page and no better.
    today = TODAY.format("the home page should" if max(highs) < 0 else "the home page can as well")
    print("", *said, NOTE, *([] if max(lows) > 0 else [today]), sep="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Whether a bundle shows customers more of what they buy next than the best sellers do, "
                                "and which of two bundles does, on the newest of the three files.")
    p.add_argument("data", help="the directory of the three files, as the build takes it")
    p.add_argument("a", help="host:port of the gateway with the bundle that serves today")
    p.add_argument("b", nargs="?", help="host:port of the gateway with the other, if there is one")
    p.add_argument("--category", default="Video_Games", help="the name the three files start with")
    main(**vars(p.parse_args()))
