"""Whether two gateways on one bundle answer requests without a category alike, to the byte (docs/DECISIONS.md D311).

usage: same.py A B DATA REQUESTS [CATEGORY]

A and B are their addresses, host:port, and DATA holds the split files that both preloaded. The requests are drawn at random: customers
of the newest file and strangers, every option of the API, item pages, and now and then a purchase, which goes to both.
"""

import csv
import gzip
import http.client
import json
import random
import sys


def main(a, b, data, requests, category="Shop"):
    with gzip.open(f"{data}/{category}.valid.csv.gz", "rt", newline="") as f:
        rows = list(csv.DictReader(f))
    r = random.Random(311)
    gateways = [http.client.HTTPConnection(x) for x in (a, b)]
    users, items, end = [x["user_id"] for x in rows], sorted({x["parent_asin"] for x in rows}), max(int(x["timestamp"]) for x in rows) + 1
    asked, bodies, lengths = {}, 0, 0

    def ask(kind, body):
        nonlocal bodies, lengths
        got = []
        for g in gateways:
            g.request("POST", f"/v1/{kind}", json.dumps(body))
            answer = g.getresponse()
            got.append((answer.status, answer.read()))
        if got[0] != got[1]:
            sys.exit(f"{kind} {json.dumps(body)}:\n{got[0]}\n{got[1]}")
        asked[f"{kind}, {got[0][0]}"] = asked.get(f"{kind}, {got[0][0]}", 0) + 1
        bodies, lengths = bodies + 1, lengths + len(got[0][1])

    for n in range(int(requests)):
        k, some = r.randint(1, 100), [r.choice(items) for _ in range(r.randint(0, 20))]
        user, ts = r.choice(users) if r.random() < .9 else f"stranger-{n}", end + n
        if n % 10 == 9:
            ask("events", {"events": [{"user_id": user, "item_id": r.choice(items), "ts": ts, "kind": "purchase"}]})
        elif n % 10 == 8:
            ask("similar", {"item_id": r.choice(items), "k": k, "ts": ts, "exclude": some})
        else:
            body = {"user_id": user, "k": k, "own": r.choice([0, r.randint(0, k), "auto"]), "ts": ts - r.choice([0, 0, r.randint(0, 10**10)])}
            ask("recommend", body | r.choice([{}, {"exclude": some}, {"recent": some}]))
    print(f"{bodies} answers, {lengths} bytes, the same from both: {', '.join(f'{n} {what}' for what, n in sorted(asked.items()))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
