"""table.py DIR: the logs of long.py as tables, and at the end whether the run was right. DIR/alone has a table of its own. Status 1 if something is wrong."""
import collections, csv, datetime, json, pathlib, re, sys

D = pathlib.Path(sys.argv[1])
bad = []


def log(name):
    """(seconds since the Unix epoch, text) of each line."""
    path = D / f"{name}.log"
    for line in open(path) if path.exists() else ():
        t = datetime.datetime.fromisoformat(line[:19] + "+00:00").timestamp()
        yield t, line[20:].strip()


def wrong(what):
    bad.append(what)


def row(*cells):
    print("| " + " | ".join(f"{c:,}" if isinstance(c, int) else str(c) for c in cells) + " |")


def head(title, *cells):
    print(f"\n{title}\n")
    row(*cells)
    print("|" + "---|" * len(cells))


book = [(how, (u, i, t), int(sent)) for how, u, i, t, sent in csv.reader(open(D / "ledger.csv", newline="")) if how != "export"]
kafka = collections.Counter((u, i, t) for _, u, i, t in list(csv.reader(open(D / "kafka.csv", newline="")))[1:])
rounds = [(t, *re.match(r"(\d+) (\w+) status (\d+) (\d+) s ?(.*)", x).groups()) for t, x in log("rounds")]
kills = list(log("kills"))
meter = [(t, json.loads(x)) for t, x in log("meter")]

# Purchases
taken = [k for how, k, _ in book if how in ("taken", "again")]
gone = [k for k in taken if k not in kafka]
came_not = [k for how, k, _ in book if how in ("unsure", "refused") and k not in kafka]
head("Purchases", "", "order lines")
row("sent", len(book))
row("taken by the gateway", len(taken))
row("taken and not in Kafka", len(gone))
row("in Kafka more than once, and counted once", sum(kafka[k] > 1 for k in set(taken)))
row("never came, for the next export to bring", len(came_not))
if gone:
    wrong(f"{len(gone)} order lines that the gateway took are not in Kafka, as {gone[:3]}")
checks = [x for _, x in log("check")]
for x in checks:
    if not re.search(r"lost 0 .* twice 0 .* strange 0 .* wrong for 0 of .* no answer for 0$", x):
        wrong(x)

# Requests, by what was near: the half minute that a line of meter.log counts, a kill and the 45 seconds after it, a round
asked, near = collections.Counter(), collections.Counter()
for t, x in meter:
    killed = [s for k, s in kills if k - 5 <= t <= k + 75]
    why = "a kill of " + killed[-1] if killed else "a round" if any(e - int(s) - 2 <= t <= e + 40 for e, _, _, _, s, _ in rounds) else "nothing"
    for what, n in x["asked"].items():
        asked[what] += n
        near[what, why] += n
head(f"Requests: {asked.total():,}", "", "number", "near")
for what, n in asked.most_common():
    row(what, n, "" if what in ("whole", "stranger") else ", ".join(f"{why} {k:,}" for (w, why), k in near.most_common() if w == what))
for what in asked:
    if what == "short" or what.startswith("status"):
        wrong(f"{asked[what]} answers were {what}")
if near["no answer", "nothing"]:
    wrong(f"{near['no answer', 'nothing']} requests had no answer though no round and no kill was near")
p99 = sorted(x["p99"] for _, x in meter if x["p99"])
print(f"\n99% of the answers took less than {p99[len(p99) // 2]:.0f} ms in the median half minute, and {p99[len(p99) * 9 // 10]:.0f} ms in nine of ten")

# Rounds
if rounds:
    done = [r for r in rounds if r[3] == "0"]
    print(f"\nRounds: {len(rounds)}, {len(done)} of them well, {min(int(r[4]) for r in done)} to {max(int(r[4]) for r in done)} seconds. "
          f"Kills: {len(kills)}, " + ", ".join(f"{s} {n}" for s, n in collections.Counter(s for _, s in kills).items()) + f". Checks of the book: {len(checks)}")
    if len(checks) != len(done):
        wrong(f"{len(done)} rounds went well and {len(checks)} were checked")
    for end, n, kind, status, seconds, said in rounds:
        if status == "0":
            continue
        by = [s for k, s in kills if end - int(seconds) - 2 <= k <= end + 2]
        then = next((r[0] for r in rounds if r[0] > end and r[3] == "0"), None)
        print(f"\nRound {n} stopped with status {status}, " + (f"as {' and '.join(by)} was killed" if by else "and nothing was killed") + f": {said[-160:]}")
        if not by:
            wrong(f"round {n} stopped with status {status} by itself")
        if then:
            c = collections.Counter()
            for t, x in meter:
                if end <= t <= then:
                    c.update(x["asked"])
            lines = [(how, k) for how, k, _ in book if end * 1000 - 5000 <= int(k[2]) <= then * 1000]
            print(f"  until the next good round, {(then - end) / 60:.0f} minutes later: {dict(c)}, and {sum(how in ('taken', 'again') for how, _ in lines)} of {len(lines)} order lines taken")

# What grows
head("What grows", "", "at the start", "at the end", "most", "open files, most", "threads, most")
for s in ("gateway", "ingest", "kafka", "valkey"):
    v = [x[s] for _, x in meter if x[s]]
    row(s + ", memory in MB", v[0][0], v[-1][0], *(max(y[k] for y in v) for k in range(3)))
for s in meter[0][1]["disk"]:
    v = [x["disk"][s] for _, x in meter]
    row(s + ", disk in MB", v[0], v[-1], max(v), "", "")
head("Every ten minutes", "until", "gateway, MB", "its heap, least", "ingest", "Kafka", "Valkey", "order lines sent so far")
for k in range(0, len(meter), 20):
    w = meter[k:k + 20]
    last = lambda s: next((x[s][0] for _, x in reversed(w) if x[s]), "")
    row(datetime.datetime.fromtimestamp(w[-1][0], datetime.UTC).strftime("%H:%M"), last("gateway"), min((x["heap"] for _, x in w if x.get("heap")), default=""), last("ingest"), last("kafka"), last("valkey"),
        sum(sent <= w[-1][0] * 1000 for *_, sent in book))

print("\n" + ("WRONG:\n" + "\n".join(bad) if bad else "Right: nothing lost, nothing counted twice, and each request without an answer and each round that stopped had a round or a kill beside it."))
sys.exit(bool(bad))
