"""Gorse on a shop's orders (docs/registration/shop-comparison.md): a
standalone gorse-in-one of its latest release on a database of its own,
loaded through its HTTP API over one connection, asked once its lists are
made.

GORSE is the directory of the release's source with the binary built in it
(the registration gives the commands), and GORSE_POSTGRES a Postgres
server's URL without a database, as postgres://postgres@127.0.0.1:5433. One
pipeline gives the lists of several settings: what differs between them is
which of the lists that Gorse has made are read, through the same function
in Gorse (logics.Recommender) whichever its ranker.recommenders names.
"""

import contextlib
import hashlib
import http.client
import itertools
import json
import os
import pathlib
import re
import subprocess
import sys
import time

TEMPLATE = "7204cc4dec571e239d5b4b7524e2c63bf61c3b4dc5d0f0d6ab01f6d0f356c5e5"  # SHA-256 of config/config.toml of v0.5.11
BATCH = 2000
HTTP, GRPC = 18088, 18086
DAY = 86_400_000
RECOMMENDERS = ["latest", "collaborative", "non-personalized/most_bought", "item-to-item/neighbors", "user-to-user/neighbors"]


def edited(template, edits):
    """The template with each (section, key, value) put in place of the key's
    line in the section; a key that is not there ends the run."""
    out, section, left = [], "", dict(((s, k), v) for s, k, v in edits)
    for line in template.splitlines():
        if m := re.fullmatch(r"\[+([^\]]+)\]+", line.strip()):
            section = m[1]
        if (m := re.match(r"(\w+) = ", line)) and (section, m[1]) in left:
            line = f"{m[1]} = {json.dumps(left.pop((section, m[1])))}"
        out.append(line)
    if left:
        sys.exit(f"Gorse's template has no {sorted(left)}")
    return "\n".join(out) + "\n"


def without(template, header):
    """The template without the section under the header."""
    at = template.index(header)
    end = re.compile(r"^\[", re.M).search(template, at + len(header)).start()
    return template[:at] + template[end:]


def configuration(template, database, state, ttl, alone, again):
    """Gorse's own config.toml (config/config.toml of the release) with what
    a shop's orders make necessary; alone leaves out the matrix
    factorization and the ranker, for settings that read neither, and again
    lets bought items come again."""
    edits = [
        ("database", "cache_store", database), ("database", "data_store", database), ("blob", "uri", str(state / "blob")),
        ("master", "port", GRPC), ("master", "http_port", HTTP), ("master", "host", "127.0.0.1"), ("master", "http_host", "127.0.0.1"),
        ("master", "n_jobs", os.cpu_count()),
        ("openai", "log_file", str(state / "openai.log")),
        # One kind of event, which is positive and marks the item as had.
        ("recommend.data_source", "positive_feedback_types", ["purchase"]),
        ("recommend.data_source", "read_feedback_types", ["purchase"]),
        ("recommend.data_source", "positive_feedback_ttl", ttl),
        # The template's leaderboard counts stars of a week's new items. Orders have customers and times.
        ("recommend.non-personalized", "name", "most_bought"),
        ("recommend.non-personalized", "score", "count(feedback, (now() - .Timestamp).Hours() < 336)"),
        ("recommend.non-personalized", "filter", ""),
        # The template compares embeddings of texts. Orders have none, so items are compared by their customers.
        ("recommend.item-to-item", "type", "users"), ("recommend.item-to-item", "column", ""),
        ("recommend.ranker", "recommenders", RECOMMENDERS), ("recommend.replacement", "enable_replacement", again),
        # The time between two runs of the pipeline, which changes no model.
        ("recommend.collaborative", "fit_period", "1m"), ("recommend.ranker", "fit_period", "1m"),
    ]
    if alone:  # Gorse takes one recommender without a ranker
        edits = [e for e in edits if e[1] != "recommenders"]
        edits += [("recommend.collaborative", "type", "none"), ("recommend.ranker", "type", "none"),
                  ("recommend.ranker", "recommenders", ["item-to-item/neighbors"])]
    return edited(without(template, "[[recommend.external]]"), edits)


def psql(url, statement):
    return subprocess.run(["psql", url, "-qAtX", "-v", "ON_ERROR_STOP=1", "-c", statement], check=True, stdout=subprocess.PIPE, text=True).stdout


def call(c, method, path, body=None):
    c.request(method, path, None if body is None else json.dumps(body), {"Content-Type": "application/json"})
    r = c.getresponse()
    text = r.read()
    if r.status != 200:
        sys.exit(f"Gorse: {method} {path}: {r.status} {text[:500]}")
    return json.loads(text)


@contextlib.contextmanager
def served(state):
    """A connection to Gorse, ready, and its log's path."""
    path = state / "gorse.log"
    with open(path, "a") as f:
        process = subprocess.Popen([pathlib.Path(os.environ["GORSE"]) / "gorse-in-one", "-c", state / "config.toml", "--cache-path", state / "cache",
                                    "--log-path", state / "own.log"], stdout=f, stderr=f, cwd=state)
    try:
        c = http.client.HTTPConnection("127.0.0.1", HTTP, timeout=600)
        while True:
            with contextlib.suppress(ConnectionError, http.client.HTTPException):
                c.request("GET", "/api/health/ready")
                r = c.getresponse()
                r.read()
                if r.status == 200:
                    break
            c.close()
            if process.poll() is not None:
                sys.exit(f"Gorse stopped: {path}")
            time.sleep(0.5)
        yield c, path
        if process.poll() is not None:
            sys.exit(f"Gorse stopped: {path}")
    finally:
        process.terminate()
        process.wait()


def wait(log, phrase, database, after=0):
    """The place in the log behind the first line that holds the phrase after
    the place given. Meanwhile Postgres counts Gorse's lists every 20
    seconds: they come faster than it does so by itself, and with old counts
    it reads all lists of a kind for one customer's, which took Gorse twenty
    times as long on 73,000 customers. No list depends on it."""
    for n in itertools.count(1):
        if n % 10 == 0:
            psql(database, "ANALYZE documents")
        text = log.read_text(errors="replace")
        at = text.find(phrase, after)
        if at >= 0:
            return text.index("\n", at) + 1 if "\n" in text[at:] else len(text)
        time.sleep(2)


def stamp(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t / 1000))


def load(c, orders, shift):
    """The customers, the items, each new since its first purchase, and the
    purchases, the latest of a customer and item standing."""
    first, last = {}, {}
    for u, i, t in orders:
        first.setdefault(i, t)
        last[u, i] = t
    users = sorted({u for u, _ in last})
    for k in range(0, len(users), BATCH):
        call(c, "POST", "/api/users", [{"UserId": u} for u in users[k:k + BATCH]])
    items = sorted(first)
    for k in range(0, len(items), BATCH):
        call(c, "POST", "/api/items", [{"ItemId": i, "Timestamp": stamp(first[i] + shift)} for i in items[k:k + BATCH]])
    rows = [{"FeedbackType": "purchase", "UserId": u, "ItemId": i, "Value": 1, "Timestamp": stamp(t + shift)}
            for (u, i), t in sorted(last.items(), key=lambda kv: (kv[1], kv[0]))]
    for k in range(0, len(rows) - 1, BATCH):
        call(c, "PUT", "/api/feedback", rows[k:min(k + BATCH, len(rows) - 1)])
    return rows[-1]


def pipeline(x, template, ttl, settings, state, k, again):
    """The answers of the settings, by setting and customer, from one Gorse
    with the time to live of purchases ttl, in days, 0 for none.

    Every time is moved so that the cut is the moment of loading, since Gorse
    reads its windows from the clock. The last purchase is loaded after the
    first run of the pipeline: Gorse searches the settings of its matrix
    factorization at the end of a run and takes the best in the next one that
    finds new purchases. Lists by common customers need one run.
    """
    alone = all(source and source.endswith("/neighbors") for source in settings.values())
    server = os.environ["GORSE_POSTGRES"]
    name = "shops_" + re.sub(r"\W", "_", state.name)
    psql(server + "/postgres", f"DROP DATABASE IF EXISTS {name}")
    psql(server + "/postgres", f"CREATE DATABASE {name}")
    database = f"{server}/{name}?sslmode=disable"
    (state / "cache").mkdir(parents=True)
    (state / "config.toml").write_text(configuration(template, database, state, ttl, alone, again))
    marks = {"start": time.time()}
    with served(state) as (c, log):
        last = load(c, x.orders, int(time.time() * 1000) - x.cut)
        if alone:
            call(c, "PUT", "/api/feedback", [last])
    marks["loaded"] = time.time()
    log.unlink()
    # Gorse runs its pipeline every minute while the data go in, and lists it made of a part would stand for days.
    psql(database, "TRUNCATE documents")
    with served(state) as (c, log):
        # Gorse goes on to every customer's list when those by common customers are there.
        at = wait(log, "n_working_users" if alone else "complete ranking recommendation", database)
        marks["first lists"] = time.time()
        if not alone:
            call(c, "PUT", "/api/feedback", [last])
            at = wait(log, "optimize collaborative filtering model completed", database, at)
            marks["searched"] = time.time()
            # The first run's lists would stand for days: only customers with a new purchase get new ones.
            psql(database, "TRUNCATE documents")
            wait(log, "complete ranking recommendation", database, at)
            marks["lists"] = time.time()
        answers = asked(c, x, settings, k)
        marks["asked"] = time.time()
    (state / "seconds.json").write_text(json.dumps({b: round(marks[b] - marks[a]) for a, b in zip(marks, list(marks)[1:])}))
    psql(server + "/postgres", f"DROP DATABASE {name}")
    return answers


def asked(c, x, settings, k):
    """Each setting's items for every asked customer and for a stranger."""
    answers = {n: {} for n in settings}
    for user in [*x.asked, ""]:
        path = "/api/dashboard/recommend/" + (user or "nobody-has-this-id")
        sellers = None
        for n, source in settings.items():
            if source is None:
                answers[n][user] = call(c, "GET", f"/api/recommend/{user or 'nobody-has-this-id'}?n={k}")
                continue
            items = [i["ItemId"] for i in call(c, "GET", f"{path}/{source}?n={k}")]
            if len(items) < k:  # recommend.fallback
                if sellers is None:
                    sellers = [i["ItemId"] for i in call(c, "GET", f"{path}/non-personalized/most_bought?n=100")]
                items += [i for i in sellers if i not in items][:k - len(items)]
            answers[n][user] = items
    return answers


# What a setting reads: None is the template's ranker over all recommenders with the template's fallback; a name is
# ranker.type none with that recommender, and most_bought as the fallback.
PIPELINES = {0: {1: None, 2: "collaborative", 3: "item-to-item/neighbors", 4: "user-to-user/neighbors"},
             90: {5: "item-to-item/neighbors", 6: "user-to-user/neighbors"}}


def gorse(x, setting, seed, k, again=False):
    """The answers of every setting that shares the pipeline of the one
    asked for, by setting."""
    ttl, settings = next((t, s) for t, s in PIPELINES.items() if setting in s)
    template = (pathlib.Path(os.environ["GORSE"]) / "config/config.toml").read_text()
    if hashlib.sha256(template.encode()).hexdigest() != TEMPLATE:
        sys.exit("GORSE holds another release's config.toml")
    state = x.at / f"gorse{'-again' if again else ''}-{ttl}-{int(time.time())}"
    return pipeline(x, template, ttl, settings, state, k, again)
