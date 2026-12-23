"""The systems of the comparison of docs/registration/shop-comparison.md but
Gorse, which is in shops_gorse.py: the settings each may be given and its ten
items for every customer asked for.

A system is a function of the input, a setting's number, a training seed, the
exported sequence model and whether bought items may come again, to the
answers by setting, each {customer: items}, best first, with the stranger's
under STRANGER.
"""

import importlib.util
import json
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
from collections import Counter

import numpy as np
import scipy.sparse as sp

from shops import DAY, K, STRANGER, WINDOW
from shops_gorse import gorse

HERE = pathlib.Path(__file__).resolve().parent


def had(x):
    """Each customer's items before the cut."""
    out = {u: set() for u, _, _ in x.orders}
    for u, i, _ in x.orders:
        out[u].add(i)
    return out


def best_sellers(x):
    """The items by the number of customers who bought them in the WINDOW
    days before the cut, most first, ties to the lower ID."""
    count = Counter(i for _, i in {(u, i) for u, i, t in x.orders if t >= x.cut - WINDOW * DAY})
    return sorted(count, key=lambda i: (-count[i], i))


def filled(items, sellers, without):
    """The items, and in the places left the best sellers without those."""
    items = list(items)[:K]
    return items + [i for i in sellers if i not in without and i not in items][: K - len(items)]


def best(x, setting, seed, slots, again):
    sellers, bought = best_sellers(x), {} if again else had(x)
    return {setting: {u: filled([], sellers, bought.get(u, ())) for u in [*x.asked, STRANGER]}}


# implicit's settings. The first is the library's default for BM25 and, for ALS, the one of its tutorial.
BM25 = {1: (20, 1.2, 0.75), 2: (50, 1.2, 0.75), 3: (200, 1.2, 0.75), 4: (50, 100, 0.8), 5: (200, 100, 0.8), 6: (200, 1.2, 0.2)}  # K, K1, B
# factors, regularization, alpha, and whether the counts are weighted by BM25 with K1 100 and B 0.8, as in the tutorial
ALS = {1: (64, 0.05, 2.0, True), 2: (100, 0.01, 1.0, False), 3: (64, 0.01, 10.0, False), 4: (128, 0.01, 10.0, False),
       5: (64, 0.01, 40.0, False), 6: (128, 0.05, 2.0, True)}


def implicit_with(x, again, fit):
    """The answers of a model of implicit, fitted by fit on the matrix of
    customers and items with the number of orders in it, its empty places and
    the stranger's filled with the best sellers."""
    users = {u: n for n, u in enumerate(sorted({u for u, _, _ in x.orders}))}
    items = sorted({i for _, i, _ in x.orders})
    col = {i: n for n, i in enumerate(items)}
    m = sp.csr_matrix((np.ones(len(x.orders), np.float32), ([users[u] for u, _, _ in x.orders], [col[i] for _, i, _ in x.orders])),
                      shape=(len(users), len(items)))
    m.sum_duplicates()
    model, seen = fit(m)
    at = np.array([users[u] for u in x.asked])
    ids, scores = model.recommend(at, seen[at], N=K, filter_already_liked_items=not again)
    sellers, bought = best_sellers(x), {} if again else had(x)
    answers = {u: filled([items[i] for i, s in zip(row, score) if i >= 0 and np.isfinite(s) and s > 0 and items[i] not in bought.get(u, ())],
                         sellers, bought.get(u, ())) for u, row, score in zip(x.asked, ids, scores)}
    return answers | {STRANGER: sellers[:K]}


def bm25(x, setting, seed, slots, again):
    from implicit.nearest_neighbours import BM25Recommender

    k, k1, b = BM25[setting]

    def fit(m):
        model = BM25Recommender(K=k, K1=k1, B=b)
        model.fit(m, show_progress=False)
        return model, m
    return {setting: implicit_with(x, again, fit)}


def als(x, setting, seed, slots, again):
    import implicit
    from implicit.nearest_neighbours import bm25_weight

    factors, regularization, alpha, weighted = ALS[setting]

    def fit(m):
        if weighted:
            m = bm25_weight(m.T, K1=100, B=0.8).T.tocsr().astype(np.float32)  # the tutorial weights items by customers
        model = implicit.cpu.als.AlternatingLeastSquares(factors=factors, regularization=regularization, alpha=alpha, random_state=seed)
        model.fit(m, show_progress=False)
        return model, m
    return {setting: implicit_with(x, again, fit)}


# recserve's settings: the ALS of its bundle. The first is what README.md's commands use for a shop, the last two what
# its two Amazon categories took (D058); the rest of the command is README.md's in all.
RECSERVE = {n: {"factors": f, "regularization": r, "alpha": a, "iterations": 15}
            for n, (f, r, a) in enumerate([(64, 0.05, 1.0), (64, 0.01, 10.0), (64, 0.01, 40.0),
                                           (128, 0.01, 10.0), (128, 0.01, 40.0), (256, 0.01, 100.0)], 1)}


def free():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def served(x, als, seed, slot, again, here=HERE):
    """What the gateway answers on the bundle that README.md's Your own data
    makes of the orders, at the cut. With again half of the places go to
    items the customer had. here is tools/bundle of the checkout whose
    programs and gateway do it."""
    spec = importlib.util.spec_from_file_location("own_of_a_checkout", here / "own.py")
    own = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(own)

    with tempfile.TemporaryDirectory(dir=x.at, prefix="bundle-") as d:
        work, out = pathlib.Path(d), ""
        for args in (["split.py", x.at / "orders.csv", work, "--category", "Shop"],
                     ["shops_bundle.py", work, work / "bundle", "--als", json.dumps(als), "--seed", seed, *(["--slot", slot] if slot else [])]):
            done = subprocess.run([sys.executable, *map(str, args)], cwd=here, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if done.returncode:
                sys.exit(f"{args}: {done.stderr}")
            out = done.stdout
        version = out.split()[-1]
        with own.gateway(work, version, own.preloads(work), (free(), free())) as c:
            places = K // 2 if again else 0
            return {u: [i["id"] for i in own.ask(c, version, "/v1/recommend", user_id=u or "nobody has this ID", k=K, own=places, ts=x.cut)]
                    for u in [*x.asked, STRANGER]}


def recserve(x, setting, seed, slots, again):
    return {setting: served(x, RECSERVE[setting], seed, None, again)}


def sequence(x, setting, seed, slots, again):
    """recserve with the sequence model exported to SLOTS/SETTING.SEED."""
    if not slots:
        sys.exit("sequence needs --slots")
    return {setting: served(x, {"export": f"{setting}.{seed}", "regularization": 0.0}, seed, slots / f"{setting}.{seed}", again)}


NEXT = "a0093b9526e58a206baa19c9f986a43379a1d9f0"  # recserve 0.4.0, whose release has the same files under another commit


def recserve_next(x, setting, seed, slots, again):
    """recserve 0.4.0 as its README.md sets it up, built and served in a
    checkout of its own beside the inputs."""
    there = x.at.parent.parent / "recserve-0.4.0"
    if not there.exists():
        subprocess.run(["git", "worktree", "prune"], cwd=HERE, check=True)
        subprocess.run(["git", "worktree", "add", "--detach", there, NEXT], cwd=HERE, check=True)
    subprocess.run(["git", "diff", "--quiet", NEXT], cwd=there, check=True)
    subprocess.run(["go", "build", "-o", "bin/", "./cmd/gateway"], cwd=there, check=True)
    shutil.copy(HERE / "shops_bundle.py", there / "tools/bundle")  # it sets the seed and calls that checkout's build.py
    return {setting: served(x, RECSERVE[1], seed, None, again, there / "tools/bundle")}


def gorse_at(x, setting, seed, slots, again):
    return gorse(x, setting, seed, K, again)


SETTINGS = {"best": 1, "bm25": len(BM25), "als": len(ALS), "recserve": len(RECSERVE), "sequence": 6, "gorse": 6}
SYSTEMS = {"best": best, "bm25": bm25, "als": als, "recserve": recserve, "recserve-0.4.0": recserve_next, "sequence": sequence, "gorse": gorse_at}
