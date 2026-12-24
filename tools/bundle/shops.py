"""recserve beside Gorse, implicit and the best sellers on the orders of three
shops: the data, the split, the answers and the tables
(docs/registration/shop-comparison.md).

usage: shops.py prepare WORK SHOP valid|test [--order N]
       shops.py run WORK SHOP valid|test SYSTEM [--setting N] [--seed N] [--order N] [--slots DIR] [--again]
       shops.py table WORK SHOP valid OUT [--order N]
       shops.py choose WORK [--but SYSTEM]
       shops.py test WORK OUT --protocol COMMIT --slots DIR

WORK holds the downloads, the inputs and the answers, and none of it enters
the repository. prepare writes WORK/SHOP/PERIOD-ORDER/orders.csv, every order
line before the period's cut, which is all that a system is given, and, of
the validation period, asked.txt, the customers it is asked for, and
bought.csv, what they bought in the 28 days from the cut. run writes one
system's ten items for each of them under answers/. table reads bought.csv
and writes the figures to OUT. choose writes the settings that the
validation period picks to bench-results/shops/chosen.json. Of the test period only test writes the last
two files. It runs every system with its chosen setting on every shop and
then writes the tables, once: it refuses unless COMMIT holds the protocol,
the program and the chosen settings as they stand here and has been pushed.
It pushes its log to origin, when it opens the period and before it shows a
table. A test that stopped before its tables goes on where it was.
"""

import argparse
import csv
import datetime
import gzip
import hashlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from typing import Callable, NamedTuple

import numpy as np

K = 10  # items shown
DAY = 86_400_000
DAYS = 28  # of a period
WINDOW = 14  # days, of the best sellers
RESAMPLES, SEED = 10_000, 42
SEEDS = (1, 2, 3)  # of the training, on the test period
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/"
RESULTS = ROOT / "bench-results/shops"
READS = "bench-results/shops/test-reads.log"
LOG = ROOT / READS
CHOSEN = RESULTS / "chosen.json"
# What the commit given to test must hold as it stands here.
REGISTERED = ["docs/registration/shop-comparison.md", "docs/registration/shop-comparison-amendments.md",
              "bench-results/shops/chosen.json", "tools/bundle", "go.mod", "go.sum", "cmd", "internal"]


def ms(date):
    return int(datetime.datetime.fromisoformat(date).replace(tzinfo=datetime.UTC).timestamp() * 1000)


def uci(path):
    """Both sheets of Online Retail II, cleaned as D093 says."""
    import own  # openpyxl is not in uv.lock: uv run --with openpyxl==3.1.5

    for name in ("Year 2009-2010", "Year 2010-2011"):
        for customer, item, when in own.clean(own.sheet(path.parent, name))[0]:
            yield customer, item, int(when.replace(tzinfo=datetime.UTC).timestamp() * 1000)


def rees46(path):
    """The purchases with a customer in a REES46 file. The electronics file
    has rows of 1970, whose time was lost."""
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist(), key=lambda n: datetime.datetime.strptime(n, "%Y-%b.csv") if n[:2] == "20" else n):
            with z.open(name) as f:
                for row in csv.DictReader(io.TextIOWrapper(f, "utf-8")):
                    if row.get("event_type", "purchase") == "purchase" and row["user_id"] and not row["event_time"].startswith("1970"):
                        yield row["user_id"], row["product_id"], ms(row["event_time"].removesuffix(" UTC"))


class Shop(NamedTuple):
    url: str
    file: str
    sha256: str
    lines: Callable  # (customer, item, time in ms) of each order line, in the file's order
    valid: str  # the cut of the validation period
    test: str  # and of the test period


SHOPS = {
    "uci": Shop("https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip", "online_retail_ii.zip",
                "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb", uci, "2011-09-30", "2011-10-28"),
    "cosmetics": Shop(KAGGLE + "mkechinov/ecommerce-events-history-in-cosmetics-shop", "cosmetics.zip",
                      "9e6412743b279180e025d0d4491033dc693867ae92a7851264ea2dbbf5568922", rees46, "2020-01-04", "2020-02-01"),
    "electronics": Shop(KAGGLE + "mkechinov/ecommerce-purchase-history-from-electronics-store", "electronics.zip",
                        "88dbf392f4663d1ade135ddfa6d38028a9bca4e4be46245fa8ee91ab988e07e7", rees46, "2020-09-26", "2020-10-24"),
}


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def lines(work, name, until):
    """The shop's order lines before until, (customer, item, time) in the
    file's order, a line that repeats another's three fields left out. The
    cleaned file is kept beside the download."""
    shop, at = SHOPS[name], work / name
    path, kept = at / shop.file, at / "lines.csv.gz"
    if not kept.exists():
        at.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            urllib.request.urlretrieve(shop.url, path)
        if (got := sha256(path)) != shop.sha256:
            sys.exit(f"{path} has SHA-256 {got}, want {shop.sha256}")
        with gzip.open(kept.with_suffix(".new"), "wt", newline="") as f:
            csv.writer(f).writerows(dict.fromkeys(shop.lines(path)))
        kept.with_suffix(".new").rename(kept)
    with gzip.open(kept, "rt", newline="") as f:
        return [(u, i, int(t)) for u, i, t in csv.reader(f) if int(t) < until]


def codes(before, order):
    """The new ID of every item bought before the cut, drawn with the seed
    order, so that no ID says which range or season an item belongs to; with
    order 0 the shop's own."""
    items = sorted({i for _, i, _ in before})
    if not order:
        return {i: i for i in items}
    return {i: f"i{n:06d}" for i, n in zip(items, np.random.default_rng([order, 1]).permutation(len(items)))}


def inputs(rows, cut, order):
    """The order lines before the cut in time order. The lines of one moment
    are in an order drawn with the seed order, since the file's may say what
    went into a basket first, which a shop's export need not; with order 0
    they are in the file's."""
    before = [r for r in rows if r[2] < cut]
    if order:
        before = [before[n] for n in np.random.default_rng([order, 0]).permutation(len(before))]
    code = codes(before, order)
    return sorted(((u, code[i], t) for u, i, t in before), key=lambda r: r[2])


def outcomes(rows, cut, end, order):
    """The order lines in [cut, end), an item first bought there named so."""
    code = codes([r for r in rows if r[2] < cut], order)
    return sorted((u, code.get(i, f"new-{i}"), t) for u, i, t in rows if cut <= t < end)


def check(orders, bought, cut, end):
    """Ends the run if a line given to the systems is not before the cut, or
    one that counts as bought is not in [cut, end)."""
    if late := sum(t >= cut for _, _, t in orders):
        sys.exit(f"{late} of the order lines given to the systems are not before the cut")
    if wrong := sum(not cut <= t < end for _, _, t in bought):
        sys.exit(f"{wrong} of the lines counted as bought are not in the {DAYS} days from the cut")


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "item_id", "timestamp"])
        w.writerows(rows)


def put(path, text):
    """Writes a file whole or not at all, whenever the run is stopped."""
    new = path.with_name(path.name + ".new")
    new.write_text(text)
    new.rename(path)


def read(path):
    with open(path, newline="") as f:
        return [(r["customer_id"], r["item_id"], int(r["timestamp"])) for r in csv.DictReader(f)]


def prepare(work, name, period, order=1):
    """Writes what the systems are given of a period, and returns where."""
    at = work / name / f"{period}-{order}"
    if not (at / "period.json").exists():
        cut = ms(getattr(SHOPS[name], period))
        end = cut + DAYS * DAY
        orders = inputs(lines(work, name, cut), cut, order)
        check(orders, [], cut, end)
        (at / "answers").mkdir(parents=True, exist_ok=True)
        write(at / "orders.csv", orders)
        put(at / "period.json", json.dumps({"shop": name, "period": period, "order": order, "cut": cut, "end": end,
                                            "orders": sha256(at / "orders.csv")}))
    return at


def reveal(work, at):
    """Writes who bought in the period and what."""
    period = json.loads((at / "period.json").read_text())
    if period["period"] == "test" and not (LOG.exists() and f"opened {period['shop']}\n" in LOG.read_text()):
        sys.exit("the test period stays closed: only the command test opens it")
    if not (at / "asked.txt").exists():
        bought = outcomes(lines(work, period["shop"], period["end"]), period["cut"], period["end"], period["order"])
        check([], bought, period["cut"], period["end"])
        write(at / "bought.csv", bought)
        put(at / "asked.txt", "".join(u + "\n" for u in sorted({u for u, _, _ in bought})))


def split_files(at):
    """The directory of the three files that split.py makes of the orders."""
    out = at / "split"
    if not (out / "Shop.test.csv.gz").exists():
        shutil.rmtree(out, ignore_errors=True)
        subprocess.run([sys.executable, HERE / "split.py", at / "orders.csv", out, "--category", "Shop"], check=True, stdout=subprocess.PIPE)
    return out


class Input(NamedTuple):
    """What a system is given."""

    at: pathlib.Path
    cut: int  # the moment of the requests
    orders: list  # (customer, item, time), all before the cut, in time order
    asked: list  # the customers with an order before it who are asked for; every other one gets the stranger's answer


def given(at):
    """The input under at, checked again: a system is run on nothing that is
    not before the cut or was changed since it was prepared."""
    period = json.loads((at / "period.json").read_text())
    if sha256(at / "orders.csv") != period["orders"]:
        sys.exit(f"{at / 'orders.csv'} is not what prepare wrote")
    orders = read(at / "orders.csv")
    check(orders, [], period["cut"], period["end"])
    known = {u for u, _, _ in orders}
    return Input(at, period["cut"], orders, [u for u in (at / "asked.txt").read_text().split("\n") if u in known])


STRANGER = ""  # the key of the answer that every customer without an order before the cut gets


def valid_answers(x, answers):
    """Ends the run unless every asked customer and the stranger have at most
    K different items, all of them bought by someone before the cut."""
    known = {i for _, i, _ in x.orders}
    for user in [*x.asked, STRANGER]:
        items = answers[user]
        if len(items) > K or len(set(items)) < len(items) or not known.issuperset(items):
            sys.exit(f"{x.at}: the answer for {user!r} holds more than {K} items, one twice, or one not bought before the cut: {items}")


def answer_file(at, system, setting, seed, again):
    return at / "answers" / f"{system}{'-again' if again else ''}.{setting}.{seed}.json"


# Later versions of recserve, each a row of the test period with README.md's settings that describes and decides nothing.
NEXT = {"recserve-0.4.0": "a0093b9526e58a206baa19c9f986a43379a1d9f0",  # before its last changes; the release names the same items (docs/BENCHMARKS.md)
        "recserve-0.5.0-candidate": "e1d94c56e49fe0fa0c75b4bb96fd4b9451c43534"}
# The files that decide a system's answers, besides its input.
BUNDLE = ("shops_systems.py", "shops_bundle.py", "build.py", "fresh.py", "split.py", "own.py")
PROGRAM = {"best": BUNDLE[:1], "bm25": BUNDLE[:1], "als": BUNDLE[:1], "recserve": BUNDLE, **dict.fromkeys(NEXT, BUNDLE[:2]),
           "sequence": BUNDLE, "gorse": ("shops_gorse.py",)}


def made_by(at, system, export):
    """What the answers depend on, as one hash: the orders, the system's
    program and, of the sequence model, the export."""
    files = [at / "orders.csv", *(HERE / f for f in PROGRAM[system]), *([export / "manifest.json"] if system == "sequence" else [])]
    return hashlib.sha256("".join([*map(sha256, files), NEXT.get(system, "")]).encode()).hexdigest()


def run(at, system, setting=1, seed=1, slots=None, again=False):
    """One system's answers into answers/. Answers that are there stay, and
    end the run if another program, or other orders, made them."""
    import shops_systems

    by, there = made_by(at, system, slots and slots / f"{setting}.{seed}"), answer_file(at, system, setting, seed, again)
    if there.exists():
        if json.loads(there.read_text()).get("made_by") != by:
            sys.exit(f"{there} is from another version of the program, the orders or the export: delete it to run it again")
        return
    x = given(at)
    started = time.time()
    for n, answers in shops_systems.SYSTEMS[system](x, setting, seed, slots, again).items():
        valid_answers(x, answers)
        out = answer_file(at, system, n, seed, again)
        put(out, json.dumps({"system": system, "setting": n, "seed": seed, "again": again, "seconds": round(time.time() - started, 1),
                             "commit": git("rev-parse", "HEAD"), "made_by": by, "answers": answers}))
        print(out, flush=True)


class Outcome(NamedTuple):
    users: list
    group: np.ndarray  # 2 for several orders before the cut, 1 for one, 0 for none
    new: list  # each user's items bought in the period and never before
    old: list  # and those bought in it again
    had: list  # and all of those before the cut


def outcome(at):
    orders, bought = read(at / "orders.csv"), read(at / "bought.csv")
    period = json.loads((at / "period.json").read_text())
    check(orders, bought, period["cut"], period["end"])
    moments, had, got = defaultdict(set), defaultdict(set), defaultdict(set)
    for u, i, t in orders:
        moments[u].add(t)
        had[u].add(i)
    for u, i, _ in bought:
        got[u].add(i)
    users = sorted(got)
    return Outcome(users, np.array([min(len(moments.get(u, ())), 2) for u in users]), [got[u] - had.get(u, set()) for u in users],
                   [got[u] & had.get(u, set()) for u in users], [had.get(u, set()) for u in users])


def hits(o, answers, again=False):
    """The right items of each user's answer: those they bought in the period
    and never before, and with again those bought in it before too."""
    shown = [set(answers.get(u, answers[STRANGER])) for u in o.users]
    return np.array([len(s & new) + (len(s & old) if again else 0) for s, new, old in zip(shown, o.new, o.old)], dtype=float)


def resampled(*columns):
    """The sums of the columns, one value a customer, over RESAMPLES draws of
    as many customers with replacement."""
    x, rng = np.stack(columns, 1), np.random.default_rng(SEED)
    return np.array([x[rng.integers(0, len(x), len(x))].sum(0) for _ in range(RESAMPLES)])


def contrast(a, b):
    """The figures of the hits a against b of the same customers: the
    difference of their means and the ratio of their sums, each with its 95%
    interval over the customers."""
    drawn = resampled(a, b)
    ratio = drawn[:, 0] / np.maximum(drawn[:, 1], 1e-9)
    return {"difference": a.mean() - b.mean(), "difference_95": np.percentile((drawn[:, 0] - drawn[:, 1]) / len(a), [2.5, 97.5]).tolist(),
            "ratio": a.sum() / max(b.sum(), 1e-9), "ratio_95": np.percentile(ratio, [2.5, 97.5]).tolist()}


def scored(at, o, again=False, only=None):
    """The hits under every answer file, by system and setting, a mean over
    the seeds, and each seed's; with only, of those systems and settings
    alone. A run of Gorse leaves answers of settings that were not chosen."""
    by = defaultdict(dict)
    for path in sorted((at / "answers").glob("*.json")):
        a = json.loads(path.read_text())
        if a["again"] == again and (only is None or (a["system"], a["setting"]) in only):
            by[a["system"], a["setting"]][a["seed"]] = hits(o, a["answers"], again)
    return {key: (np.mean(list(seeds.values()), axis=0), seeds) for key, seeds in sorted(by.items())}


GROUPS = {2: "several orders", 1: "one order", 0: "none"}


def interval(values):
    return "{:.4f} to {:.4f}".format(*values)


def registered(chosen):
    """The rows of the test period: the chosen settings, and README.md's of
    recserve 0.3.0 and of the versions after it."""
    return {*chosen.items(), ("recserve", 1), *((version, 1) for version in NEXT)}


def table(at, again=False, only=None):
    """The Markdown table of a period: right items of the ten, a mean over
    the customers of each group, with its 95% interval."""
    o = outcome(at)
    count = {g: int((o.group == g).sum()) for g in GROUPS}
    out = ["| system | setting | " + " | ".join(f"{name}, {count[g]} customers" for g, name in GROUPS.items()) + " | several orders, by seed |",
           "|---|---:|" + "---:|" * len(GROUPS) + "---|"]
    for (system, setting), (mean, seeds) in scored(at, o, again, only).items():
        cells = []
        for g in GROUPS:
            x = mean[o.group == g]
            if not len(x):
                cells.append("")
                continue
            cells.append(f"{x.mean():.4f} ({interval(np.percentile(resampled(x)[:, 0] / len(x), [2.5, 97.5]))})")
        by_seed = ", ".join(f"{s}: {x[o.group == 2].mean():.4f}" for s, x in sorted(seeds.items()))
        out.append(f"| {system} | {setting} | " + " | ".join(cells) + f" | {by_seed} |")
    return "\n".join(out)


WORTH = 1.10  # times the right items of today's default, from which a second system to train is worth it


def verdict(shops):
    """The registered rule on the contrasts of the sequence model with
    today's default, {shop: {group: contrast}}: "recommend", "keep" or
    "undecided"."""
    several, one = [c[2] for c in shops.values()], [c[1] for c in shops.values()]
    if sum(c["ratio_95"][0] > 1 and c["ratio"] >= WORTH for c in several) >= 2 and all(c["ratio_95"][1] >= 1 for c in several + one):
        return "recommend"
    return "keep" if sum(c["ratio_95"][1] < WORTH for c in several) >= 2 else "undecided"


def contrasts(at, chosen):
    """The lines of the sequence model and of recserve, each with its chosen
    setting, against every other row, those of each version after 0.3.0
    against 0.3.0, both as README.md sets them up, and the registered
    contrasts by group."""
    o = outcome(at)
    rows = scored(at, o, only=registered(chosen))
    model, default = ("sequence", chosen["sequence"]), ("recserve", chosen["recserve"])
    out = ["| | over | customers with | difference | 95% | ratio | 95% |", "|---|---|---|---:|---|---:|---|"]
    primary = {}
    for base in (model, default, *((version, 1) for version in NEXT)):
        for row in rows if base in (model, default) else [("recserve", 1)]:
            if row == base or (base == default and row == model):
                continue
            for g in (2, 1):
                c = contrast(rows[base][0][o.group == g], rows[row][0][o.group == g])
                if (base, row) == (model, default):
                    primary[g] = c
                out.append(f"| {base[0]} {base[1]} | {row[0]} {row[1]} | {GROUPS[g]} | {c['difference']:+.4f} | {interval(c['difference_95'])} "
                           f"| {c['ratio']:.3f} | {interval(c['ratio_95'])} |")
    several = o.group == 2
    seeds = {s: rows[model][1][s][several].sum() / rows[default][1][s][several].sum() for s in SEEDS}
    out += ["", f"{model[0]} {model[1]} over {default[0]} {default[1]} by seed, customers with several orders: "
            + ", ".join(f"{s}: {r:.3f}" for s, r in seeds.items()) + "."]
    return "\n".join(out), primary


def best_setting(rows, group):
    """The setting of each system with the most right items, with seed 1,
    among the customers of the group; of equals the lower number."""
    out = {}
    for system, setting in rows:  # in the order of the numbers
        total = rows[system, setting][1][1][group].sum()
        if system not in out or total > out[system][1]:
            out[system] = setting, total
    return {system: setting for system, (setting, _) in out.items()}


def choose(work, but=(), names=None):
    """The chosen settings by shop, all or those named, of every system but
    those in but. A setting without answers ends the run."""
    from shops_systems import SETTINGS

    chosen = {}
    for name in names or SHOPS:
        at = work / name / "valid-1"
        o = outcome(at)
        rows = {key: row for key, row in scored(at, o).items() if key[0] not in but}
        if missing := [f"{system} {n}" for system, count in SETTINGS.items() if system not in but
                       for n in range(1, count + 1) if 1 not in rows.get((system, n), (0, {}))[1]]:
            sys.exit(f"{name}: no answers with seed 1 of {', '.join(missing)}")
        chosen[name] = best_setting(rows, o.group == 2)
    return chosen


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def gate(commit):
    """Ends the run unless the commit holds the registered files as they
    stand here, untracked ones included, and is on a branch of origin, and no
    test read has been scored."""
    commit = git("rev-parse", "--verify", commit + "^{commit}")
    if changed := git("diff", "--name-only", commit, "--", *REGISTERED):
        sys.exit(f"the test period stays closed: not as in {commit}: {changed.split()}")
    if new := git("status", "--porcelain", "--", *REGISTERED):
        sys.exit(f"the test period stays closed: not committed: {new.splitlines()}")
    for path in REGISTERED[:1] + REGISTERED[2:3]:
        git("cat-file", "-e", f"{commit}:{path}")
    if not git("branch", "-r", "--contains", commit):
        sys.exit(f"the test period stays closed: {commit} has not been pushed")
    if LOG.exists() and "scored" in LOG.read_text():
        sys.exit(f"the test period has been read: {LOG}")
    git("fetch", "-q", "origin")  # another copy may have read it
    for branch in git("for-each-ref", "--format=%(refname)", "refs/remotes/origin").split():
        there = subprocess.run(["git", "-C", ROOT, "show", f"{branch}:{READS}"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        if not there.returncode and "scored" in there.stdout:
            sys.exit(f"the test period has been read: {READS} on {branch}")
    return commit


def log(what, commit):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{datetime.datetime.now(datetime.UTC):%Y-%m-%dT%H:%M:%SZ} {commit} {what}\n")


def publish(path=None, message="Record a read of the shops' test period"):
    """Commits a file alone and pushes it: the log, unless another is named,
    so that no other copy of the repository can take the test period for
    unread."""
    path = path or LOG
    git("add", "--", path)
    if git("status", "--porcelain", "--", path):
        git("commit", "-q", "-m", message, "--", path)
    git("push", "-q", "origin", "HEAD")


def systems():
    from shops_systems import SETTINGS

    return list(SETTINGS)


def test(work, out, commit, slots):
    """The one read of the test period. The log says scored, on origin too,
    before a figure is shown, and only once every figure is there."""
    import shops_bundle
    from shops_systems import SETTINGS

    if out.exists():
        sys.exit(f"{out} exists")
    ready = out.with_suffix(".unread")  # all figures, before the log on origin says so
    if not (ready.exists() and LOG.exists() and "scored" in LOG.read_text()):
        commit, chosen = gate(commit), json.loads(CHOSEN.read_text())
        places = {}
        for name in SHOPS:
            if missing := set(SETTINGS) - set(chosen[name]):
                sys.exit(f"the test period stays closed: {CHOSEN} has no setting of {', '.join(sorted(missing))} for {name}")
            places[name] = at = prepare(work, name, "test")
            for seed in SEEDS:
                shops_bundle.suits(slots / name / "test" / f"{chosen[name]['sequence']}.{seed}", split_files(at))
        subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=ROOT, check=True)
        for name, at in places.items():
            if not (at / "asked.txt").exists():
                log(f"opened {name}", commit)
                publish()
            reveal(work, at)
        for name, at in places.items():
            for system, setting in chosen[name].items():
                for again in (False, True):
                    # Gorse takes no seed and differs from run to run: three runs count as the three seeds do, but where bought items may come again.
                    for seed in SEEDS if system in ("als", "recserve", "sequence") or system == "gorse" and not again else (1,):
                        run(at, system, setting, seed, slots / name / "test", again)
            for seed in SEEDS:  # README.md's commands as they are
                for version in ("recserve", *NEXT):
                    run(at, version, 1, seed)
        put(ready, report(places, chosen, commit))
        log("scored", commit)
    publish()
    ready.rename(out)
    print(out.read_text(), end="")


def report(places, chosen, commit):
    parts, primary = ["# recserve beside Gorse, implicit and the best sellers",
                      f"The test period of docs/registration/shop-comparison.md, at {commit}. The rows named recserve are 0.3.0."], {}
    for name, at in places.items():
        text, primary[name] = contrasts(at, chosen[name])
        parts += [f"## {name}", "Right items among the ten, those the customer had not bought before:",
                  table(at, only=registered(chosen[name])), text,
                  "The same with bought items allowed and counted. Gorse ran once for this table and three times for the one above:", table(at, again=True, only=registered(chosen[name]))]
    parts.append(f"The registered rule says: {verdict(primary)}.")
    if "uci" in primary:
        parts.append("Sequence models and BM25 had been scored on a part of uci's test period before, by others (the amendments). On the other sets alone "
                     f"the rule says: {verdict({name: c for name, c in primary.items() if name != 'uci'})}.")
    return "\n\n".join(parts) + "\n"


def main():
    p = argparse.ArgumentParser(description="recserve beside Gorse, implicit and the best sellers on three shops' orders.")
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("prepare", "run", "table"):
        c = sub.add_parser(command)
        c.add_argument("work", type=pathlib.Path)
        c.add_argument("shop", choices=SHOPS)
        c.add_argument("period", choices=["valid"] if command == "table" else ["valid", "test"])
        c.add_argument("--order", type=int, default=1, help="the seed of the order of lines and of the item IDs; 0 keeps the file's")
        if command == "run":
            c.add_argument("system")
            c.add_argument("--setting", type=int, default=1)
            c.add_argument("--seed", type=int, default=1)
            c.add_argument("--slots", type=pathlib.Path, help="the exports of the sequence model, a directory SETTING.SEED for each")
            c.add_argument("--again", action="store_true", help="let the answer hold items the customer bought before")
        if command == "table":
            c.add_argument("out", type=pathlib.Path)
    c = sub.add_parser("choose")
    c.add_argument("work", type=pathlib.Path)
    c.add_argument("--but", action="append", default=[], metavar="SYSTEM", help="leave the system out; the command test wants them all")
    c = sub.add_parser("test")
    c.add_argument("work", type=pathlib.Path)
    c.add_argument("out", type=pathlib.Path)
    c.add_argument("--protocol", required=True, metavar="COMMIT")
    c.add_argument("--slots", required=True, type=pathlib.Path, help="the exports of the sequence model, SHOP/test/SETTING.SEED")
    a = p.parse_args()
    work = a.work.resolve()
    if a.command == "test":
        return test(work, a.out, a.protocol, a.slots.resolve())
    if a.command == "choose":
        CHOSEN.parent.mkdir(parents=True, exist_ok=True)
        before = json.loads(CHOSEN.read_text()) if CHOSEN.exists() else {}
        chosen = {name: before.get(name, {}) | settings for name, settings in choose(work, a.but).items()}
        CHOSEN.write_text(json.dumps(chosen, indent=1) + "\n")
        return print(CHOSEN.read_text(), end="")
    at = work / a.shop / f"{a.period}-{a.order}"
    if a.command == "prepare":
        prepare(work, a.shop, a.period, a.order)
        if a.period == "valid":
            reveal(work, at)
        print(at)
    elif a.command == "run":
        run(at, a.system, a.setting, a.seed, a.slots and a.slots.resolve(), a.again)
    else:
        if a.out.exists():
            sys.exit(f"{a.out} exists")
        a.out.write_text(table(at) + "\n")
        print(a.out.read_text(), end="")


if __name__ == "__main__":
    os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")  # before onnxruntime loads (D096)
    main()
