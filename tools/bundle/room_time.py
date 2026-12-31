"""How long the ranking step takes with the ways of D364, in this commit's
gateway, which has them for the clock alone.

usage: room_time.py WORK OUT

WORK is room.py's. For a week of three shops it builds 0.7.0's bundle, and from
it one for each way, with likeness.npy and a ranker that the way taught. The
four gateways answer the same customers in turn, one after another.
"""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # for python -I

import json
import os
import shutil
import time

import build  # first: it limits BLAS to one thread before numpy loads
import arrivals as ar
import own
import partners as p
import room
import short_histories as sh
import shops

import numpy as np

ASKED, WARM, ROUNDS = 3000, 200, 3
WEEKS = {"uci": 26, "cosmetics": 5, ar.PARTS[0]: 0}
WAYS = "0.7.0", *room.OURS


def likely(table):
    """likeness.npy: for each internal ID the items that it is likest to, and how like."""
    out, by = np.zeros((table.shape[0], ar.NEAREST), build.PARTNER), table.tocsc()
    for n in range(table.shape[0]):
        some = slice(*by.indptr[n : n + 2])
        k = np.argsort(-by.data[some], kind="stable")
        out["id"][n, : len(k)], out["weight"][n, : len(k)] = by.indices[some][k], by.data[some][k]
    return out


def way_bundle(old, at, table, ranker):
    """The bundle old with the column of likeness: its version. Without the weights of own items, which nobody here asks for."""
    shutil.rmtree(at, ignore_errors=True)
    at.mkdir(parents=True)
    d = at / "new"
    shutil.copytree(old, d)
    for file in ("own.npy", "again.npy"):
        (d / file).unlink(missing_ok=True)
    np.save(d / "likeness.npy", table)
    (d / "ranker.onnx").write_bytes(ranker)
    cases = [json.loads(line) for line in (d / "golden.jsonl").read_text().splitlines()]
    for c in cases:
        c.pop("own_scores", None)
        weight = {}
        for i, t in zip(c["history"], c["history_ts"]):
            weight[i] = weight.get(i, 0) + .5 ** (max(0, c["ts"] - t) / (build.HALF_LIFE * 864e5))
        for n, row in zip(c["candidates"], c["features"]):
            row.append(float(np.log1p(sum(weight.get(int(i), 0) * float(w) for i, w in table[n]))))
    (d / "golden.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cases))
    m = json.loads((d / "manifest.json").read_text())
    m["sha256"] = {f.name: shops.sha256(f) for f in d.iterdir() if f.name != "manifest.json"}
    m["model_version"], m["ranker_features"] = build.version_of(m["sha256"]), [*(n for n in m["ranker_features"] if n != build.BOUGHT_AGAIN), "likeness_sum"]
    (d / "manifest.json").write_text(json.dumps(m))
    d.rename(at / m["model_version"])
    return m["model_version"]


def bundles(name, k, work):
    """The three files of a week, the customers, the moment, and each way's bundle, (its directory's parent, its version)."""
    at = work / "clock" / name
    p.SPAN = ar.span(name)
    b = ar.bundle(name, work, ar.starts_of(name, work)[k], 1, False)
    users = sorted({u for u, _, t in b.known if t >= b.T - p.YEAR})
    users = [users[n] for n in np.random.default_rng(1).permutation(len(users))[: WARM + ASKED]]
    if not (at / "versions.json").exists():
        shutil.rmtree(at, ignore_errors=True)
        at.mkdir(parents=True)
        shops.write(at / "orders.csv", b.known)
        files = sh.three_files(at)
        versions = {WAYS[0]: sh.bundle(sh.ROOT, files, at / WAYS[0] / "bundle", "Shop", **sh.SHOP)}
        old = at / WAYS[0] / "bundle" / versions[WAYS[0]]
        assert (old / "items.ids").read_text().split() == sorted(b.ix, key=b.ix.get)
        tables, graphs, make = ar.tables(b, ar.words_of(ar.said_of(name, work, b))), [], p.scorer
        p.scorer = lambda graph: graphs.append(graph.SerializeToString()) or make(graph)
        ar.answers(b, ar.vectors(name, work, b), tables, {way: room.WAYS[way] for way in room.OURS}, room.Side)
        p.scorer, table = make, likely(tables["likeness"][2])
        for way, graph in zip(room.OURS, graphs):
            versions[way] = way_bundle(old, at / way / "bundle", table, graph)
        (at / "versions.json").write_text(json.dumps(versions))
    return [sh.three_files(at) / f"Shop.{s}.csv.gz" for s in ("train", "valid", "test")], users, b.T, {way: (at / way, v) for way, v in json.loads((at / "versions.json").read_text()).items()}


def main():
    work, out = map(pathlib.Path, sys.argv[1:])
    text = ["# What room for the column of likeness costs", "", f"`room_time.py` at {sh.head()}: milliseconds, {os.cpu_count()} vCPUs with nothing else to do, {ASKED:,} requests of `k` 10 one after another, each of another customer, {ROUNDS} rounds of the four gateways in turn. All run this commit's program, which has the ways for the clock alone. The ranking step is what lies between the retrieval and the ranked list.", "",
            "| Shop | Way | Candidates ranked, the median and the 99th | Ranking step, p50 | p99 | Whole request, p50 | p99 | p99 of the step over 0.7.0's | p50 of the request over 0.7.0's | too slow |", "|---" * 10 + "|"]
    for name, k in WEEKS.items():
        files, users, T, made = bundles(name, k, work)
        took = {way: ([], [], []) for way in WAYS}
        for _ in range(ROUNDS):
            for n, (way, (at, version)) in enumerate(made.items()):
                os.environ |= {"RECSERVE_WAY": str(n), "RECSERVE_CLOCK": str(at / "clock.txt")}
                with own.gateway(at, version, files, (sh.free_port(), sh.free_port()), ("-cache-size", "0")) as c:
                    for u in users:
                        began = time.perf_counter()
                        own.ask(c, version, "/v1/recommend", user_id=u, k=sh.K, ts=T)
                        took[way][0].append((time.perf_counter() - began) * 1000)
                    del took[way][0][-len(users) : len(took[way][0]) - len(users) + WARM]
                ranked = np.loadtxt(at / "clock.txt")[WARM:]
                assert len(ranked) == len(users) - WARM
                took[way][1].extend(ranked[:, 0] / 1e6)
                took[way][2].extend(ranked[:, 1])
        old = [np.percentile(x, [50, 99]) for x in took[WAYS[0]]]
        for way in WAYS:
            whole, step, rows = (np.percentile(x, [50, 99]) for x in took[way])
            slow = step[1] > old[1][1] + 1 or step[1] > 3 or whole[0] > 1.15 * old[0][0]
            text.append(f"| {name} | {way} | {rows[0]:.0f} and {rows[1]:.0f} | {step[0]:.2f} | {step[1]:.2f} | {whole[0]:.2f} | {whole[1]:.2f} | {step[1] - old[1][1]:+.2f} | {whole[0] / old[0][0] - 1:+.0%} | {'yes' if slow else 'no'} |")
    sh.write(out, text)


if __name__ == "__main__":
    main()
