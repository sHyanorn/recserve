"""build.py end to end on small splits: a bundle with the fold-in encoder and a trained ranker, then one
rebuilt at a time in the test period with that ranker, both accepted by verify.py; the rebuild uses the
events before its time and no other. Rankers trained on the stream state, over six features and eight,
and a rebuild with one: their golden inputs are the stream state's, and with eight the bundle carries each
item's first event time up to its cutoff. A stream ranker built with a retention, and a rebuild with it: their
golden cases read as a gateway with that retention does, and so do the requests the ranker is trained on."""

import gzip
import json
import math
import os
import pathlib
from collections import Counter, defaultdict

import build  # first: it limits BLAS to one thread before numpy loads
import fresh
import rebuilds
import shop_fixture
import testdata
import verify
from test_bundle_age import shop

import lightgbm
import numpy as np
import pytest
from scipy.optimize import brentq
from scipy.special import expit

T0 = 1_700_000_000_000  # 2023-11-14 in milliseconds; the splits' times count from it
CUTOFF = T0 + 13_000


def write_splits(d, unit=1):
    """Splits of 120 users over 40 items: train at times T0 + 1 to T0 + 9,999, valid T0 + 10,000 to T0 + 11,999,
    test from T0 + 12,000; item "early" has test events only before CUTOFF, "late" only after it. With a unit
    each time past T0 is that many ms."""
    rng = np.random.default_rng(7)
    splits = {"train": [], "valid": [], "test": []}
    for u in range(120):
        for name, lo, hi, n in (("train", 1, 10_000, 12), ("valid", 10_000, 12_000, 2), ("test", 12_000, 14_000, 2)):
            for ts in sorted(rng.choice(np.arange(lo, hi), size=n, replace=False)):
                splits[name].append((f"u{u}", f"i{rng.integers(40)}", T0 + int(ts) * unit))
    for u in range(0, 120, 3):
        splits["test"] += [(f"u{u}", "early", T0 + (12_500 + u) * unit), (f"u{u}", "late", T0 + (CUTOFF - T0 + u) * unit)]
    for name, rows in splits.items():
        with gzip.open(d / f"T.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"{u},{i},5.0,{ts}\n" for u, i, ts in rows)


def built(out):
    (d,) = out.iterdir()
    verify.main(str(d))
    return d, json.loads((d / "manifest.json").read_text())


def test_the_ranker_learns_before_the_bundle_is_made_of_every_event(tmp_path, monkeypatch):
    """The ranker's requests read vectors of the files before the newest, whose events are their labels, or of those before the
    newest that has events before --cutoff. The bundle then holds vectors, pairs and best sellers of every event, or of those
    before --cutoff (D145)."""
    seen, queries = [], build.ranker_queries
    monkeypatch.setattr(build, "ranker_queries", lambda vecs, *a: seen.append(vecs) or queries(vecs, *a))
    write_splits(tmp_path)
    rows = {s: build.read_split(str(tmp_path), s, "T") for s in ("train", "valid", "test")}
    build.main(str(tmp_path), str(tmp_path / "all"), "onnx", True, "T")
    build.main(str(tmp_path), str(tmp_path / "held"), "onnx", True, "T", cutoff_at=T0 + 12_000)
    (whole, m), (held, _) = built(tmp_path / "all"), built(tmp_path / "held")
    ids = (whole / "items.ids").read_text().split()
    ix = {raw: n for n, raw in enumerate(ids, 1)}
    new = [ix["early"], ix["late"]]  # first sold in the newest file
    oldest = build.als_vectors(rows["train"], ix, build.BASELINE_ALS)
    older = build.als_vectors(rows["train"] + rows["valid"], ix, build.BASELINE_ALS)
    assert len(seen) == 2 and np.array_equal(seen[0], older) and np.array_equal(seen[1], oldest) and not older[new].any()
    for d, used in ((whole, sum(rows.values(), [])), (held, rows["train"] + rows["valid"])):
        assert np.array_equal(np.load(d / "items.npy"), build.als_vectors(used, ix, build.BASELINE_ALS))
        assert np.array_equal(np.load(d / "cooc_ids.npy"), build.cooc_table(build.sequences(used, ix), len(ids) + 1)[0])
        buyers = Counter(ix[i] for _, i in {(u, i) for u, i, _ in used})  # all of the files' time lies within popular.npy's 30 days
        assert np.load(d / "popular.npy").tolist() == sorted(buyers, key=lambda i: (-buyers[i], i))
    assert np.load(whole / "items.npy")[1:].any(axis=1).all() and not np.load(held / "items.npy")[new].any()
    assert m["train_cutoff_ts"] == m["newest_event_ts"] == max(t for _, _, t in rows["test"])
    first = min(t for _, _, t in rows["valid"])
    with pytest.raises(SystemExit, match=f"learns from the events after .*T.train.csv.gz, and --cutoff {first} leaves none"):
        build.main(str(tmp_path), str(tmp_path / "x"), "onnx", True, "T", cutoff_at=first)


def test_rebuild_with_another_bundle_s_ranker(tmp_path, capsys):
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "b1"), "onnx", True, "T", cutoff_at=T0 + 12_000)
    b1, m1 = built(tmp_path / "b1")
    build.main(str(tmp_path), str(tmp_path / "r"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(b1))
    r, mr = built(tmp_path / "r")
    assert m1["build"]["cutoff"] == T0 + 12_000 and m1["newest_event_ts"] == m1["train_cutoff_ts"] < T0 + 12_000  # no test event
    assert mr["build"]["cutoff"] == CUTOFF and T0 + 12_500 <= mr["train_cutoff_ts"] == mr["newest_event_ts"] < CUTOFF
    assert mr["event_count"] > m1["event_count"]
    assert mr["build"]["ranker"]["from"] == m1["model_version"] and mr["ranker_features"] == m1["ranker_features"]
    assert (r / "ranker.onnx").read_bytes() == (b1 / "ranker.onnx").read_bytes()
    ids = (r / "items.ids").read_text().split()
    assert ids == (b1 / "items.ids").read_text().split()
    v1, vr = np.load(b1 / "items.npy"), np.load(r / "items.npy")
    early, late = ids.index("early") + 1, ids.index("late") + 1
    assert not v1[early].any() and vr[early].any()  # test events before the cutoff are used
    assert not v1[late].any() and not vr[late].any()  # those at or after it are not
    assert capsys.readouterr().out.count("ok:") == 2


def write_own(d, customers, skus, unit=1):
    """Shop.train.csv.gz, Shop.valid.csv.gz and Shop.test.csv.gz in the format README.md gives, with times in
    milliseconds, or in seconds with unit 1000: each customer has two events in each, on the SKUs in turn; train
    in January 2024, valid in February, test in March."""
    hour, day = 3_600_000, 86_400_000
    for name, start, first in (("train", 1_704_067_200_000, 0), ("valid", 1_706_745_600_000, 2), ("test", 1_709_251_200_000, 4)):
        with gzip.open(d / f"Shop.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"customer{c},sku-{(3 * c + first + k) % skus:02d},4.0,{(start + c * day + k * hour) // unit}\n"
                         for c in range(customers) for k in range(2))


def test_onnx_runtime_s_telemetry_is_off():
    """Every tool that loads ONNX Runtime turns its telemetry off before it does (D096)."""
    assert os.environ["ORT_DISABLE_TELEMETRY"]
    files = [p.read_text() for p in pathlib.Path(__file__).parent.glob("*.py") if p.name != pathlib.Path(__file__).name]
    loading = [f for f in files if "import onnxruntime" in f]
    assert loading and all('setdefault("ORT_DISABLE_TELEMETRY", "1")' in f.split("import onnxruntime")[0] for f in loading)


def test_own_data(tmp_path, capsys):
    """50 events in each file, 25 customers on 30 SKUs: a bundle with an encoder and a ranker that verify.py
    accepts, which names the dataset given; each golden top 10 holds items outside its history, as the
    gateway requires."""
    write_own(tmp_path, 25, 30)
    build.main(str(tmp_path), str(tmp_path / "out"), "onnx", True, "Shop", dataset="shop-2024")
    d, m = built(tmp_path / "out")
    assert m["dataset"] == "shop-2024" and m["item_count"] == 30
    assert m["train_cutoff_ts"] == m["newest_event_ts"] == 1_709_251_200_000 + 24 * 86_400_000 + 3_600_000  # the test split's
    assert m["last_week_events"] == 14  # two a day for a customer
    assert m["event_count"] == 150 and m["oldest_event_ts"] == 1_704_067_200_000 and m["unlisted_items"] == 0  # of all three files (D155)
    for line in (d / "golden.jsonl").read_text().splitlines():
        c = json.loads(line)
        assert len(c["top10"]) == 10 and min(c["top10"]) >= 1 and not set(c["top10"]) & set(c["history"])
    assert "ranker yes" in capsys.readouterr().out


def test_rows_that_the_list_for_sale_left_out(tmp_path):
    """The manifest counts the events of the whole export, so that a gateway takes a shorter list for no lost orders. With --cutoff it
    counts those that the bundle used."""
    write_own(tmp_path, 25, 30)
    (tmp_path / "Shop.left-out.json").write_text(json.dumps({"events": 40, "items": 7, "oldest": 1_704_067_100_000}))
    build.main(str(tmp_path), str(tmp_path / "out"), "onnx", True, "Shop")
    _, m = built(tmp_path / "out")
    assert (m["event_count"], m["oldest_event_ts"], m["unlisted_items"]) == (190, 1_704_067_100_000, 7)
    build.main(str(tmp_path), str(tmp_path / "held"), "onnx", True, "Shop", cutoff_at=1_709_251_200_000)
    _, m = built(tmp_path / "held")
    assert (m["event_count"], m["oldest_event_ts"], m["unlisted_items"]) == (100, 1_704_067_200_000, 0)


def test_the_build_says_what_the_ranker_learned_and_is_worth(tmp_path, capsys, monkeypatch):
    """The last lines before the version say what the ranker is and how many requests taught it, with the manifest's two shares, and
    one more if the ranker's is lower. More than MOST requests do not teach."""
    write_own(tmp_path, 25, 30)

    def said(name, held_out=None):
        with monkeypatch.context() as patch:
            if held_out:
                patch.setattr(build, "recalls", lambda *_: dict(zip(("requests", "ranker", "retrieval"), held_out)))
            build.main(str(tmp_path), str(tmp_path / name), "onnx", True, "Shop")
        out, err = capsys.readouterr()
        d, m = built(tmp_path / name)
        capsys.readouterr()
        assert out == d.name + "\n"
        return m["build"]["ranker"], [line for line in err.splitlines() if "ranker" in line and "training" not in line]
    stats, lines = said("as-it-is")
    n, a, b = stats["held_out"].values()
    assert n == stats["requests"] == 25 and lines[:2] == [
        "build: the ranker is a linear score, drawn to general weights since under 500 requests teach it; it learned from 25 requests of the newest orders",
        f"build: of the items that {n} customers bought next, the first ten places hold {a:.1%} with a ranker that learned from other customers and {b:.1%} without it"]
    assert len(lines) == 2 + (a < b)
    assert len(said("better", (9, 0.0972, 0.0416))[1]) == 2
    _, lines = said("worse", (9, 0.0416, 0.0972))
    assert "hold 4.2% with a ranker that learned from other customers and 9.7% without it" in lines[1]
    assert lines[2].startswith("build: the ranker does worse than none on these customers")
    monkeypatch.setattr(build, "MOST", 12)
    stats, lines = said("fewer")
    assert stats["requests"] == stats["held_out"]["requests"] == 12 and "learned from 12 requests" in lines[0]
    monkeypatch.setattr(build, "LEAST", 12)
    assert said("trees")[1][0] == "build: the ranker is 300 trees; it learned from 12 requests of the newest orders"  # too few for any to split
    monkeypatch.setattr(build, "MOST", 9)
    stats, lines = said("too few")
    assert lines[:2] == ["build: the ranker has the weights that other small shops taught, since 9 of your customers in the newest orders could teach it, and it takes 10",
                         "build: of the items that 9 customers bought next, the first ten places hold {:.1%} with the ranker and {:.1%} without it".format(*list(stats["held_out"].values())[1:])]


def test_a_request_is_scored_by_a_ranker_that_did_not_learn_from_it(monkeypatch):
    """Each half of the requests is scored by a ranker of the other half, trees where it is told so, and the shares count the
    wanted items among the ten best, of equals the lower IDs, of those that teach."""
    names = build.RANKER_FEATURES + build.RECENCY_FEATURES + [build.PARTNER_SUM]
    asked = [(x, y, np.arange(1, 61), -np.arange(60.), {*np.flatnonzero(y) + 1, 99}) for x, y in requests(40, len(names))]
    asked[5] = (asked[5][0], np.zeros(60, bool), *asked[5][2:])  # wants no candidate and teaches nothing
    learned, train = [], build.train_ranker
    monkeypatch.setattr(build, "train_ranker", lambda some, *a: learned.append((some, a)) or train(some, *a))
    scores = build.unseen_scores(asked, len(names), True)
    learned.sort(key=lambda a: -len(a[0]))  # the two learn side by side
    assert [[q[0] is asked[k][0] for q, k in zip(some, half)] for (some, _), half in zip(learned, [range(0, 40, 2), [k for k in range(1, 40, 2) if k != 5]])] == [[True] * 20, [True] * 19]
    assert [a for _, a in learned] == [(len(names), True)] * 2
    by = build.session(train(learned[0][0], len(names), True)[0].SerializeToString()).run(["score"], {"features": asked[1][0]})[0]
    assert len(scores) == 40 and np.array_equal(scores[1], by)
    got = build.recalls(asked[:7], [np.where(y, 1., 0.) for _, y, *_ in asked[:7]])
    of = [q for k, q in enumerate(asked[:7]) if k != 5]
    assert got == {"requests": 6, "ranker": round(np.mean([1 - 1 / len(q[4]) for q in of]), 4), "retrieval": round(np.mean([q[1][:10].sum() / len(q[4]) for q in of]), 4)}
    assert build.recalls(asked[5:6], scores[5:6]) == {"requests": 0, "ranker": None, "retrieval": None}
    # Nothing teaches the trees that score this one, so the general weights do.
    assert np.allclose(build.unseen_scores(asked[5:6], len(names), True)[0], asked[5][0] @ np.array(build.GENERAL, np.float32), atol=1e-5)


def of_shop(d, rows, name, **more):
    """The bundle that README.md's build makes of the made-up shop's rows, with other options, and its manifest."""
    shop_fixture.write(d, rows)
    build.main(str(d), str(d / name), "onnx", True, "Shop", stream_days=14, recency=True, **{"retention_days": 365, **more})
    return built(d / name)


def test_own_items_are_weighed_against_the_ranker_that_serves(tmp_path, monkeypatch):
    """A customer who comes back after the retention teaches the ranker, but has no history to learn the weights of own items from. With
    enough requests for trees by the first count and not by the second, trees serve, and the scale of own.npy is that of trees. The file
    has the weights as they were learned."""
    kinds, train, learned, weigh = [], build.train_ranker, [], build.own_weights
    monkeypatch.setattr(build, "FEW_BACK", 0)
    monkeypatch.setattr(build, "own_weights", lambda *a: learned.append((out := weigh(*a)).copy()) or out)
    monkeypatch.setattr(build, "train_ranker", lambda *a: kinds.append((out := train(*a))[1]["model"]) or out)
    _, m = of_shop(tmp_path, shop_fixture.rows(0), "few", retention_days=14)
    asked, with_history = m["build"]["ranker"]["requests"], m["build"]["ranker"]["held_out"]["requests"]
    assert with_history < asked and kinds == ["conditional_logit"] * 3
    monkeypatch.setattr(build, "LEAST", asked)
    b, _ = of_shop(tmp_path, shop_fixture.rows(0), "enough", retention_days=14)
    assert kinds[3:] == ["lightgbm"] * 3 and np.array_equal(np.load(b / "own.npy"), learned[1])


def test_a_customer_who_has_bought_everything(tmp_path):
    """The build has no candidate for them, and goes on."""
    rows, cut = shop_fixture.rows(0), shop_fixture.START + 90 * shop_fixture.DAY
    b, m = of_shop(tmp_path, rows + [("all", i, t) for i in {i for _, i, _ in rows} for t in (cut - 1, cut)], "out")
    assert m["build"]["ranker"]["model"] == "conditional_logit" and (b / "own.npy").exists()


@pytest.mark.parametrize("customers, skus, msg", [
    (19, 30, "19 test users have train events; the 20 golden cases need as many"),
    (25, 11, "0 test users leave 10 of the 11 items or more for a golden case to rank; the 20 golden cases need as many, so 12 items or more"),
])
def test_own_data_too_small(tmp_path, customers, skus, msg):
    write_own(tmp_path, customers, skus)
    with pytest.raises(SystemExit, match=msg):
        build.main(str(tmp_path), str(tmp_path / "out"), "mean", False, "Shop")


def test_a_ranker_with_nothing_to_learn(tmp_path, capsys):
    """A shop whose customers only buy again teaches no ranker, and gets the weights of small shops. One whose customers bought every
    candidate gets past the ranker too, and is told that it has no golden cases."""
    write_own(tmp_path, 25, 30)
    with gzip.open(tmp_path / "Shop.train.csv.gz", "rt") as f:
        head, *train = f.read().splitlines()
    months, first = 62 * 86_400_000, int(train[0].split(",")[3])
    again = [",".join([*r.split(",")[:3], str(int(r.split(",")[3]) + months)]) for r in train]
    everything = [f"customer{c},sku-{i:02d},4.0,{first + months + i}" for c in range(25) for i in range(30)]

    def built_with(rows):
        with gzip.open(tmp_path / "Shop.test.csv.gz", "wt") as f:
            f.writelines(line + "\n" for line in [head, *rows])
        build.main(str(tmp_path), str(tmp_path / "out"), "onnx", True, "Shop", stream_days=14, recency=True)
        return built(tmp_path / "out")[1]["build"]["ranker"]
    capsys.readouterr()
    got = built_with(again)
    assert "taught, since none of your customers in the newest orders could teach it, and it takes 10, so what it is worth here is not known\n" in capsys.readouterr().err
    assert got == {"model": "conditional_logit", "weights": build.OF_SMALL, "requests": 0, "wanted": 0, "held_out": {"requests": 0, "ranker": None, "retrieval": None}}
    with pytest.raises(SystemExit, match="0 test users leave 10 of the 30 items or more for a golden case to rank"):
        built_with(everything)


def test_fewer_than_ten_requests_move_no_weight(tmp_path, monkeypatch):
    """With 9 requests the ranker, and those by which the scale of own items and what it is worth are counted, have the weights that small
    shops taught. From 10 on, and with 19, whose halves are under 10, the bundle is byte for byte the one that the shop's requests taught
    before there were such weights (D349)."""
    write_own(tmp_path, 25, 30)
    taught, train = [], build.train_ranker
    monkeypatch.setattr(build, "train_ranker", lambda *a: taught.append((out := train(*a))[1]["weights"]) or out)

    def of(most, few):
        monkeypatch.setattr(build, "MOST", most)
        monkeypatch.setattr(build, "FEW", few)
        taught.clear()
        build.main(str(tmp_path), str(tmp_path / f"{most}-{few}"), "onnx", True, "Shop", stream_days=14, recency=True)
        return {f.name: f.read_bytes() for f in built(tmp_path / f"{most}-{few}")[0].iterdir()}, taught.copy()
    few, weights = of(9, 10)
    assert weights == [build.OF_SMALL] * 3 and json.loads(few["manifest.json"])["build"]["ranker"]["requests"] == 9
    for most in (10, 19):
        here, weights = of(most, 10)
        assert build.OF_SMALL not in weights and len(weights) == 3 and here == of(most, 0)[0]


def test_the_weights_of_small_shops_are_those_of_the_record():
    """Each stands at its feature's place, to the three digits that bench-results/small-shops/choice.md has."""
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in (pathlib.Path(__file__).parent / "../../bench-results/small-shops/choice.md").read_text().splitlines() if line.startswith("|")]
    names, mean = next(r for r in rows if r[-1] == build.PARTNER_SUM), next(r for r in rows if r[0] == f"new items, below {build.FEW}, **the mean**")
    features = build.RANKER_FEATURES + build.RECENCY_FEATURES + [build.PARTNER_SUM]
    assert dict(zip(features, np.round(build.OF_SMALL, 3).tolist(), strict=True)) == dict(zip(names[1:], map(float, mean[1:]), strict=True))


def test_the_general_weights_are_those_of_the_record():
    """Each weight stands at its feature's place: a candidate with one feature of 1 scores that feature's mean weight in
    bench-results/rankers/small.md, whose columns have names of their own. A linear ranker that nobody teaches has these weights."""
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in (pathlib.Path(__file__).parent / "../../bench-results/rankers/small.md").read_text().splitlines() if line.startswith("|")]
    mean, names = next(r for r in rows if r[0] == "the mean"), next(r for r in rows if "vector_score" in r)
    want = {{"sales_3_days": "recent_count"}.get(name, name): float(w) for name, w in zip(names[1:], mean[1:])}
    features = build.RANKER_FEATURES + build.RECENCY_FEATURES
    graph, _ = build.train_ranker([], len(features), False)
    got = build.session(graph.SerializeToString()).run(["score"], {"features": np.eye(len(features), dtype=np.float32)})[0]
    assert dict(zip(features, got.round(2).tolist())) == pytest.approx(want) and len(want) == 11
    # Sold 4 times in the 14 days and 2 in the last three, 6 days old, like the latest item: 0.54 ln 5 - 0.15 ln 7 + 0.22 + 0.86 + 0.3 ln 3.
    x = {"window_count": np.log(5), "item_age": np.log(7), "last_item_cosine": 1, "nearest_cosine": 1, "recent_count": np.log(3)}
    x = np.array([[x.get(name, 0) for name in features]], np.float32)
    assert build.session(graph.SerializeToString()).run(["score"], {"features": x})[0][0] == pytest.approx(1.9868, abs=1e-4)


def test_the_requests_that_teach_are_drawn_by_the_seed(monkeypatch):
    """Of more customers than may teach so many are drawn, the same ones each time and others with another seed, and not the first
    by name."""
    rng = np.random.default_rng(5)
    vecs, users = np.vstack([np.zeros(4), rng.normal(size=(30, 4))]).astype(np.float32), [f"u{n:03d}" for n in range(200)]
    ix, seqs = {f"i{n}": n for n in range(1, 31)}, {u: [int(rng.integers(1, 31))] for u in users}
    rows = [(u, f"i{seqs[u][0] % 30 + 1}", 1) for u in users]
    src = build.tables(np.zeros((31, 50), np.int64), np.zeros((31, 50), np.float32), np.arange(1, 31))

    def drawn():
        got = build.ranker_queries(vecs, lambda ts: src, seqs, rows, ix, lambda h: vecs[h[-1]], None, 20)
        return list(got)
    once = drawn()
    assert once == drawn() == sorted(once) and len(once) == 20 and once != users[:20]
    monkeypatch.setattr(build, "SEED", 2)
    assert drawn() != once


def requests(n, features):
    """n requests of 60 candidates with one or two wanted ones, which have the higher first and the lower second feature."""
    rng = np.random.default_rng(3)
    for _ in range(n):
        x = rng.normal(size=(60, features)).astype(np.float32)
        y = np.isin(np.arange(60), rng.choice(60, 1 + rng.integers(2), replace=False))
        x[y, 0] += 2
        x[y, 1] -= 1
        yield x, y


def test_trees_from_enough_requests_on():
    """From LEAST requests on the ranker is trees, whose graph scores as LightGBM does, finds what a request wants and never
    lowers a score where a RISING feature rises; the same requests give the same bytes. With one request less it is linear."""
    names = build.RANKER_FEATURES + build.RECENCY_FEATURES + [build.PARTNER_SUM]
    asked = list(requests(build.LEAST, len(names)))
    trained, train = [], lightgbm.train
    with pytest.MonkeyPatch.context() as m:
        m.setattr(lightgbm, "train", lambda *a: trained.append(train(*a)) or trained[-1])
        graph, stats = build.train_ranker(asked, len(names))
        assert build.train_ranker(asked, len(names))[0].SerializeToString() == graph.SerializeToString()
    assert stats["model"] == "lightgbm" and stats["requests"] == build.LEAST and trained[0].num_trees() == build.ROUNDS
    sess = build.session(graph.SerializeToString())
    assert build.check_ranker(sess, len(names)) is None
    assert "changes by 256.0 with half the rows" in build.check_ranker(build.session(testdata.count_ranker().SerializeToString()), 6)

    def score(x):
        return sess.run(["score"], {"features": x})[0]
    new = np.concatenate([x for x, _ in requests(20, len(names))])
    # Values that lie on the thresholds and next to them, where rounding one the wrong way would show.
    at = np.array(sorted({n["threshold"] for t in trained[0].dump_model()["tree_info"] for n in walked(t["tree_structure"])}))
    edges = np.concatenate([np.nextafter(at.astype(np.float32), np.float32(to)) for to in (-np.inf, np.inf)] + [at.astype(np.float32)])
    for x in (new, np.repeat(edges[:, None], len(names), axis=1)):
        assert np.allclose(score(x), trained[0].predict(x.astype(np.float64), raw_score=True), atol=1e-5)
    assert np.mean([y[np.argmax(score(x))] for x, y in requests(100, len(names))]) > .5
    for k, name in enumerate(names):
        rises = score(new + np.float32(.5) * (np.arange(len(names)) == k)) - score(new)
        assert (rises >= -1e-6).all() if name in build.RISING else True, name
    linear, stats = build.train_ranker(asked[1:], len(names))
    assert stats["model"] == "conditional_logit" and stats["weights"][0] > 1 > 0 > stats["weights"][1]
    few = build.train_ranker(asked[:1], len(names), False)[1]["weights"]  # one request moves them little
    assert few != build.GENERAL and np.allclose(few, build.GENERAL, atol=.3) and few[0] > build.GENERAL[0] and few[1] < build.GENERAL[1]
    assert "TreeEnsembleRegressor" not in {n.op_type for n in linear.graph.node}


def walked(node):
    if "threshold" in node:
        yield node
        yield from walked(node["left_child"])
        yield from walked(node["right_child"])


def test_no_feature_looks_ahead():
    """No request that teaches the ranker changes with what another customer buys from its time on. Read an hour late, each
    feature of the shop's events would."""
    hour, window = fresh.DAY // 24, 14 * fresh.DAY
    rows = shop(np.random.default_rng(8))
    old, new = ([r for r in rows if (r[2] >= 360 * fresh.DAY) == late] for late in (False, True))
    ix = {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}
    vecs, seqs, history = build.als_vectors(old, ix, build.BASELINE_ALS | {"factors": 8}), build.sequences(old, ix), build.retained(old, ix)
    m, names = build.fold_in_matrix(vecs, .05), build.RANKER_FEATURES + build.RECENCY_FEATURES

    def asked(user, late, ahead):
        """The user's request that teaches the ranker, its features by candidate, with the state read late ms after its time. With ahead,
        another customer buys the user's last item and one that the user has not had, half an hour after that time."""
        ts = min(t for u, _, t in new if u == user)
        h = history(user, ts)
        theirs = [("another", i, ts + hour // 2) for i in (list(ix)[h[-1] - 1], next(i for i, n in ix.items() if n not in h))] if ahead else []
        state = fresh.State(old + new + theirs, ix)
        got = build.ranker_queries(vecs, lambda t: build.streamed(state, t + late, window, True), seqs, [r for r in new if r[0] == user], ix,
                                   lambda h: build.unit(build.fold_in(m, vecs, h)), history)
        return {i: x for q in got.values() for i, x in zip(q[2].tolist(), q[0])}
    changed, users = {0: set(), hour: set()}, sorted({u for u, _, _ in new} & set(seqs))
    for user in users:
        for late, names_ in changed.items():
            before, after = (asked(user, late, ahead) for ahead in (False, True))
            assert late or before.keys() == after.keys()
            names_ |= {names[k] for i in before.keys() & after.keys() for k in np.flatnonzero(before[i] != after[i])}
    assert len(users) > 30 and changed == {0: set(), hour: {"cooc_count", "popular_score", "window_count", "pair_share", "recent_count"}}


@pytest.mark.parametrize("off, ok", [(5e-5, True), (2e-4, False)])
def test_encoder_off_the_fold_in(tmp_path, monkeypatch, off, ok):
    """The build takes the encoder's vector within 1e-4 of the fold-in's in each place, and no further."""
    write_own(tmp_path, 25, 30)
    monkeypatch.setattr(build, "encode", lambda sess, history, max_len: build.unit(build.fold_in(m[0], m[1], history)) + np.float32(off))
    m, matrix = [], build.fold_in_matrix

    def kept(vecs, reg):
        m[:] = [matrix(vecs, reg), vecs]
        return m[0]

    monkeypatch.setattr(build, "fold_in_matrix", kept)
    if ok:
        build.main(str(tmp_path), str(tmp_path / "out"), "onnx", False, "Shop")
    else:
        with pytest.raises(SystemExit, match="user encoder differs from the fold-in by 0.0002"):
            build.main(str(tmp_path), str(tmp_path / "out"), "onnx", False, "Shop")


def test_encoder_parity_is_the_service_s(tmp_path):
    """A small catalog's fold-in rounds by more than 1e-5 in float32, and ended the build. The service takes 1e-4."""
    rng = np.random.default_rng(765669)
    ts = 1_704_067_200_000
    for name, orders in (("train", 400), ("valid", 50), ("test", 50)):
        with gzip.open(tmp_path / f"Shop.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            for k in range(orders):
                ts += 3_600_000
                f.writelines(f"u{k % 25},i{i:02d},1,{ts}\n" for i in rng.choice(60, 3, replace=False))
    build.main(str(tmp_path), str(tmp_path / "out"), "onnx", False, "Shop")
    built(tmp_path / "out")


def test_refuses_a_time_in_the_future(tmp_path):
    """One wrong date years ahead would make every other event too old for a gateway to keep (D102)."""
    write_own(tmp_path, 25, 30)
    with gzip.open(tmp_path / "Shop.test.csv.gz", "at") as f:
        f.write("customer1,sku-01,4.0,9751881600000\n")
    with pytest.raises(SystemExit, match=r"Shop\.test\.csv\.gz line 52: timestamp 9751881600000 is more than a day after"):
        build.main(str(tmp_path), str(tmp_path / "out"), "mean", False, "Shop")


def test_own_data_in_seconds(tmp_path):
    """Times in seconds, as many datasets keep them, are refused and named as such, where they made a bundle whose
    14-day window spans 14,000 days."""
    write_own(tmp_path, 25, 30, unit=1000)
    with pytest.raises(SystemExit, match=r"Shop\.train\.csv\.gz line 2: timestamp 1704067200 .*seconds.*milliseconds"):
        build.main(str(tmp_path), str(tmp_path / "out"), "mean", True, "Shop", stream_days=14)


def test_popular_list_counts_its_window(tmp_path):
    """popular.npy ranks the items by their train events in the 30 days up to the last one, ties to the lower ID, and
    holds no other item: one that sold best only before them is not in it."""
    write_own(tmp_path, 25, 30)
    with gzip.open(tmp_path / "Shop.train.csv.gz", "rt") as f:
        lines = f.read().splitlines()
    before = 1_704_067_200_000 - 40 * 86_400_000  # train's own events span 25 days
    old = [f"customer{c},{item},4.0,{before + c}" for c in range(25) for item in ("sku-07", "summer-hat")]
    with gzip.open(tmp_path / "Shop.train.csv.gz", "wt") as f:
        f.writelines(line + "\n" for line in lines[:1] + old + lines[1:])
    build.main(str(tmp_path), str(tmp_path / "out"), "mean", False, "Shop")
    d, _ = built(tmp_path / "out")
    ids = (d / "items.ids").read_text().split()
    sold = [line.split(",")[1] for line in lines[1:]]
    want = sorted(set(sold), key=lambda i: (-sold.count(i), ids.index(i)))
    assert [ids[i - 1] for i in np.load(d / "popular.npy")] == want and "summer-hat" not in want and "sku-07" in want


def test_order_of_a_file_s_rows(tmp_path, capsys):
    """A sequence is a user's train events in time order whatever the order of the file's rows, as an export sorted by
    customer or newest first has them: each golden history is one, and the bundle is that of the sorted file."""
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "sorted"), "mean", False, "T")
    with gzip.open(tmp_path / "T.train.csv.gz", "rt") as f:
        head, *rows = f.read().splitlines()
    with gzip.open(tmp_path / "T.train.csv.gz", "wt") as f:
        f.writelines(line + "\n" for line in [head] + rows[::-1])
    build.main(str(tmp_path), str(tmp_path / "reversed"), "mean", False, "T")
    d, m = built(tmp_path / "reversed")
    ids = (d / "items.ids").read_text().split()
    events = {}
    for user, item, _, ts in (row.split(",") for row in rows):
        events.setdefault(user, []).append((int(ts), ids.index(item) + 1))
    sequences = [[i for _, i in sorted(e)] for e in events.values()]
    cases = [json.loads(line) for line in (d / "golden.jsonl").read_text().splitlines()]
    assert cases and all(c["history"] in sequences for c in cases)
    assert m["model_version"] == built(tmp_path / "sorted")[1]["model_version"]


HEADER = "user_id,parent_asin,rating,timestamp"
ROW = "c1,sku-1,5.0,1704067200000"


@pytest.mark.parametrize("lines, msg", [
    (["user_id,parent_asin,timestamp", "c1,sku-1,1704067200000"],
     r"line 1: the columns are 'user_id,parent_asin,timestamp'; want 'user_id,parent_asin,rating,timestamp'"),
    (["user_id,sku,rating,timestamp", ROW], r"line 1: the columns are 'user_id,sku,rating,timestamp'; want 'user_id,parent_asin,"),
    ([], r"line 1: the columns are ''; want 'user_id,parent_asin,rating,timestamp'"),
    ([HEADER, ROW, "c1,sku-1,1704067200000"], r"line 3: 3 fields; want 4: user_id,parent_asin,rating,timestamp"),
    ([HEADER, ROW, "c1,sku-1,5.0,2024-01-01T00:00:00Z"],
     r"line 3: timestamp '2024-01-01T00:00:00Z' is not an integer; timestamp counts milliseconds since the Unix epoch"),
    ([HEADER, ROW, "c1,sku-1,5.0,1704067200000.0"], r"line 3: timestamp '1704067200000\.0' is not an integer"),
    ([HEADER, ROW, "c1,sku-1,5.0,"], r"line 3: timestamp '' is not an integer"),
    ([HEADER, ROW, ",sku-1,5.0,1704067200000"], r"line 3: user_id is empty; want the user of the event"),
    ([HEADER, ROW, "c1,,5.0,1704067200000"], r"line 3: parent_asin is empty; want the item of the event"),
    # A line is one of the file: blank ones count, and a quoted field may span two.
    ([HEADER, ROW, "", "\"c\n1\",sku-1,5.0,1704067200000", ",sku-1,5.0,1704067200000"], r"line 6: user_id is empty"),
])
def test_refuses_a_row_that_is_no_event(tmp_path, lines, msg):
    """A file with other columns, a time that is no integer, or a row without a user or an item is refused with its
    name, the line, what was found and what is expected. Rows without a user became one customer of the bundle."""
    write_own(tmp_path, 25, 30)
    with gzip.open(tmp_path / "Shop.valid.csv.gz", "wt") as f:
        f.writelines(line + "\n" for line in lines)
    with pytest.raises(SystemExit, match=r"Shop\.valid\.csv\.gz " + msg):
        build.main(str(tmp_path), str(tmp_path / "out"), "mean", False, "Shop")
    assert not (tmp_path / "out").exists()


def test_rejects_a_ranker_that_does_not_match_its_manifest(tmp_path):
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "b1"), "onnx", True, "T")
    (b1,) = (tmp_path / "b1").iterdir()
    (b1 / "ranker.onnx").write_bytes((b1 / "ranker.onnx").read_bytes() + b"\0")
    with pytest.raises(SystemExit, match="no ranker"):
        build.main(str(tmp_path), str(tmp_path / "r"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(b1))


def test_a_user_vector_has_length_1(tmp_path, monkeypatch):
    """ALS's vector of a history grows with its lines, and the ranker weighs u · v by one weight, so that a customer's first
    order counted for little (D140). The encoder that is served and the ranker's requests read a vector of length 1, whatever
    the lines, and zeros without any."""
    lengths, queries = [], build.ranker_queries

    def seen(vecs, sources, seqs, valid, item_ix, user_vector, *more):
        lengths.extend(np.linalg.norm(user_vector(more[0](user, T0 + 12_000))) for user in seqs)
        return queries(vecs, sources, seqs, valid, item_ix, user_vector, *more)

    monkeypatch.setattr(build, "ranker_queries", seen)
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "out"), "onnx", True, "T")
    b, _ = built(tmp_path / "out")
    assert len(lengths) == 120 and all(abs(norm - 1) < 1e-6 for norm in lengths)
    sess, item = build.session(str(b / "user_encoder.onnx")), np.flatnonzero(np.load(b / "items.npy").any(axis=1)).tolist()
    for lines in (1, 2, 5, 20, 40):
        assert abs(np.linalg.norm(build.encode(sess, item[:lines])) - 1) < 1e-6, lines
    assert np.allclose(build.encode(sess, item[:20]), build.encode(sess, item[:20] * 2), atol=1e-6)  # each line twice
    assert not build.encode(sess, []).any()


def test_refuses_a_ranker_of_user_vectors_of_another_length(tmp_path):
    """One of a bundle of recserve 0.3.0 weighs u · v for vectors that were longer or shorter."""
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "b1"), "onnx", True, "T")
    b1, m1 = built(tmp_path / "b1")
    del m1["build"]["user_vector_length"]  # as 0.3.0 wrote it
    (b1 / "manifest.json").write_text(json.dumps(m1))
    with pytest.raises(SystemExit, match="learned on user vectors of another length, as those of recserve 0.3.0 and before"):
        build.main(str(tmp_path), str(tmp_path / "r"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(b1))


def test_stream_rankers_and_a_rebuild_with_one(tmp_path, capsys):
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "b1"), "onnx", True, "T")
    build.main(str(tmp_path), str(tmp_path / "s6"), "onnx", True, "T", stream_days=1)
    build.main(str(tmp_path), str(tmp_path / "s8"), "onnx", True, "T", stream_days=1, recency=True)
    b1, m1 = built(tmp_path / "b1")
    s6, m6 = built(tmp_path / "s6")
    s8, m8 = built(tmp_path / "s8")
    assert "stream" not in m1
    assert m6["stream"] == m8["stream"] == {"popular_window_ms": 86_400_000}
    assert m6["ranker_features"] == [*build.RANKER_FEATURES, build.BOUGHT_AGAIN]
    assert m8["ranker_features"] == [*build.RANKER_FEATURES, *build.RECENCY_FEATURES, build.PARTNER_SUM, build.BOUGHT_AGAIN]
    # B1 with another ranker: the same vectors and tables, and the same events used.
    for name in ("items.npy", "cooc_ids.npy", "popular.npy", "user_encoder.onnx"):
        assert (s8 / name).read_bytes() == (s6 / name).read_bytes() == (b1 / name).read_bytes()
    assert m1["train_cutoff_ts"] == m6["train_cutoff_ts"] == m8["train_cutoff_ts"]
    w1, w6, w8 = (m["build"]["ranker"]["weights"] for m in (m1, m6, m8))
    assert len(w1) == len(w6) == 6 and len(w8) == 12 and w1 != w6

    # Every golden case reads the stream state of the splits' events up to the cutoff, just after it.
    rows = [r for split in ("train", "valid", "test") for r in build.read_split(str(tmp_path), split, "T")]
    ids = (s8 / "items.ids").read_text().split()
    ts = m8["train_cutoff_ts"] + 1
    state = fresh.State([r for r in rows if r[2] < ts], {raw: n + 1 for n, raw in enumerate(ids)})
    for line in (s8 / "golden.jsonl").read_text().splitlines():
        c = json.loads(line)
        assert c["ts"] == ts and c["popular"] == state.popular(ts, 86_400_000)
        assert [[*zip(*row)] for row in zip(c["cooc_rows"], c["cooc_counts"])] == [[*state.row(i, ts).items()] for i in c["history"][::-1][: build.COOC_SEEDS]]
        assert c["window_counts"] == [state.count(i, ts - 86_400_000, ts) for i in c["candidates"]]
        assert c["recent_counts"] == [state.count(i, ts - 3 * 86_400_000, ts) for i in c["candidates"]]
        assert c["first_ts"] == [state.first(i, ts) for i in c["candidates"]]
    assert all("window_counts" in json.loads(line) for line in (s6 / "golden.jsonl").read_text().splitlines())
    first = np.load(s8 / "first_ts.npy")
    assert first.dtype == np.int64
    assert first.tolist() == [fresh.NONE] + [state.first(i, ts) or fresh.NONE for i in range(1, len(ids) + 1)]
    assert not (s6 / "first_ts.npy").exists() and not (b1 / "first_ts.npy").exists()

    build.main(str(tmp_path), str(tmp_path / "r"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(s8))
    r, mr = built(tmp_path / "r")
    assert mr["stream"] == m8["stream"] and mr["ranker_features"] == m8["ranker_features"]
    assert (r / "ranker.onnx").read_bytes() == (s8 / "ranker.onnx").read_bytes()
    assert "first_ts.npy" in mr["sha256"]
    assert {json.loads(line)["ts"] for line in (r / "golden.jsonl").read_text().splitlines()} == {mr["train_cutoff_ts"] + 1}
    assert capsys.readouterr().out.count("ok:") == 4


def test_stream_ranker_with_a_retention(tmp_path, capsys):
    # Splits over days: train over 6.9 days, valid 1.4 more; a window of 1 day and a retention of 3.
    write_splits(tmp_path, unit=60_000)
    retention = 3 * fresh.DAY
    build.main(str(tmp_path), str(tmp_path / "s"), "onnx", True, "T", stream_days=1, recency=True)
    build.main(str(tmp_path), str(tmp_path / "sr"), "onnx", True, "T", stream_days=1, recency=True, retention_days=3, cutoff_at=T0 + 12_000 * 60_000)
    s, m = built(tmp_path / "s")
    sr, mr = built(tmp_path / "sr")
    assert m["stream"] == {"popular_window_ms": fresh.DAY}
    assert mr["stream"] == {"popular_window_ms": fresh.DAY, "history_retention_ms": retention}
    # The ranker's requests read only the last 3 days of their users' events, so it learns other weights.
    assert mr["build"]["ranker"]["weights"] != m["build"]["ranker"]["weights"]

    rows = [r for split in ("train", "valid", "test") for r in build.read_split(str(tmp_path), split, "T")]
    ids = (sr / "items.ids").read_text().split()
    ix = {raw: n + 1 for n, raw in enumerate(ids)}
    ts = mr["train_cutoff_ts"] + 1

    def check(bundle_dir, ts):
        # Each golden case is a test user's request at ts to a gateway with the retention: its history holds the
        # user's events from ts - 3 days, and the state pairs and reads within 3 days.
        state = fresh.State([r for r in rows if r[2] < ts], ix, retention)
        history = build.retained([r for r in rows if r[2] < ts], ix, retention)
        test_users = {u for u, _, _ in build.read_split(str(tmp_path), "test", "T")}
        read = [history(u, ts) for u in sorted(test_users)]
        for line in (bundle_dir / "golden.jsonl").read_text().splitlines():
            c = json.loads(line)
            assert c["ts"] == ts and c["history"] in read and 0 < len(c["history"])
            assert [[*zip(*row)] for row in zip(c["cooc_rows"], c["cooc_counts"])] == [[*state.row(i, ts).items()] for i in c["history"][::-1][: build.COOC_SEEDS]]
            assert c["popular"] == state.popular(ts, fresh.DAY)

    check(sr, ts)
    whole = fresh.State([r for r in rows if r[2] < ts], ix)
    assert any(whole.row(i, ts) != fresh.State([r for r in rows if r[2] < ts], ix, retention).row(i, ts) for i in ix.values())

    cutoff = T0 + (CUTOFF - T0) * 60_000
    build.main(str(tmp_path), str(tmp_path / "r"), "onnx", False, "T", cutoff_at=cutoff, ranker_from=str(sr))
    rebuilt, mrr = built(tmp_path / "r")
    assert mrr["stream"] == mr["stream"]
    check(rebuilt, mrr["train_cutoff_ts"] + 1)
    assert capsys.readouterr().out.count("ok:") == 3


def test_stream_ranker_trained_on_what_a_gateway_with_the_retention_reads(tmp_path, monkeypatch):
    """Each of the ranker's training requests, at a user's first event of the newest file, reads that user's earlier events
    from its time less the retention, and the sources of the stream state of every event with the retention, as a gateway
    with that retention serves them."""
    write_splits(tmp_path, unit=60_000)
    retention = 3 * fresh.DAY
    got = {}
    queries = build.ranker_queries

    def capture(vecs, sources, seqs, labels, item_ix, user_vector, history, *more):
        got.update(sources=sources, history=history, item_ix=item_ix)
        return queries(vecs, sources, seqs, labels, item_ix, user_vector, history, *more)

    monkeypatch.setattr(build, "ranker_queries", capture)
    build.main(str(tmp_path), str(tmp_path / "sr"), "onnx", True, "T", stream_days=1, recency=True, retention_days=3)
    train, valid, test = (build.read_split(str(tmp_path), split, "T") for split in ("train", "valid", "test"))
    ix = got["item_ix"]
    history, state = build.retained(train + valid, ix, retention), fresh.State(train + valid + test, ix, retention)
    assert got["history"] is not None, "the ranker's requests read whole histories"
    first = {}
    for u, _, ts in test:
        first[u] = min(ts, first.get(u, ts))
    for u, ts in sorted(first.items()):
        assert got["history"](u, ts) == history(u, ts), f"history of {u} at {ts}"
        src, want = got["sources"](ts), build.streamed(state, ts, fresh.DAY, True)
        assert src.popular == want.popular, f"popular list at {ts}"
        assert all(np.array_equal(src.row(i), want.row(i)) for i in ix.values()), f"co-occurrence rows at {ts}"
        assert src.recency.ts == ts and all(np.array_equal(a, b) for a, b in zip(src.recency[1:], want.recency[1:]))


def test_rebuilds_through_the_test_period_and_resume(tmp_path, monkeypatch, capsys):
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "b1"), "onnx", True, "T")
    (b1,) = (tmp_path / "b1").iterdir()
    monkeypatch.setattr(rebuilds, "START", T0 + 12_000)
    monkeypatch.setattr(rebuilds, "DAY", 500)
    out = tmp_path / "r"
    rebuilds.main(str(tmp_path), str(out), 1, str(b1), "T", 2)
    last = max(ts for _, _, ts in build.read_split(str(tmp_path), "test", "T"))
    cutoffs = sorted(json.loads((d / "manifest.json").read_text())["build"]["cutoff"] for d in out.iterdir())
    assert cutoffs == list(range(T0 + 12_000, last + 1, 500)) and cutoffs[-1] + 500 > last
    rebuilds.main(str(tmp_path), str(out), 1, str(b1), "T", 2)  # nothing left to build
    assert len(list(out.iterdir())) == len(cutoffs)


@pytest.mark.parametrize("slope", [4, .3, 0])
def test_own_items_and_new_ones_score_on_one_scale(slope):
    """A candidate is bought as often as a line through its score says. An own item then scores what a candidate does that is as
    likely, whatever the slope of the line, and the weight is at the feature that decides, window_count. Scores that say nothing,
    or candidates that nobody bought, leave the weights finite."""
    rng, k = np.random.default_rng(3), len(build.RANKER_FEATURES) + build.RECENCY_FEATURES.index("window_count")
    lessons, scores = [], []
    for _ in range(3000):
        s, x = rng.normal(size=10), rng.normal(size=(5, 12)).astype(np.float32)
        lessons.append((None, rng.random(10) < 1 / (1 + np.exp(2 - slope * s)), x, rng.random(5) < 1 / (1 + np.exp(1 - x[:, k]))))
        scores.append(s)
    x = np.linspace(-2, 2, 9)[:, None] * (np.arange(12) == k)
    own = build.own_weights(lessons, scores)
    assert own.dtype == np.float32 and own.shape == (13,)
    got = build.own_scores(own, x)
    line = build.FLATTEST if slope == 0 else slope
    assert np.allclose(got * line - 2, x[:, k] - 1, atol=.25)
    assert np.isfinite(build.own_weights([(a, np.zeros(10, bool), b, c) for a, _, b, c in lessons], scores)).all()
    assert build.own_weights([(a, y, b, np.zeros(5, bool)) for a, y, b, _ in lessons], scores) is None and build.own_weights([], []) is None
    # Customers who have bought all that is sold have no candidate, and say nothing of the scale.
    full = [(None, np.zeros(0, bool), a, b) for _, _, a, b in lessons]
    assert build.own_weights(full, [np.zeros(0)] * len(full)) is None and np.isfinite(build.own_weights(full + lessons, [np.zeros(0)] * len(full) + scores)).all()


def lessons_with(again, customers=300, seed=5):
    """Lessons of so many customers, of whom so many bought an own item again, and the scores of their candidates."""
    rng, lessons, scores = np.random.default_rng(seed), [], []
    for k in range(customers):
        x = rng.normal(size=(4, 13)).astype(np.float32) * np.where(np.arange(13) == 3, .02, 1)  # one hardly varies
        lessons.append((None, rng.random(10) < .1, x, (np.arange(4) == np.argmax(x[:, 11] + rng.normal(size=4))) & (k < again)))
        scores.append(rng.normal(size=10))
    return lessons, scores


def test_fewer_than_fifty_who_buy_again_draw_the_general_weights():
    """50 customers who bought an own item again teach own.npy to the bit as where no general weights are given. Fewer draw the general ones by
    the penalty of the linear ranker, and nobody leaves them as they are. The bias expects half an item more than was bought."""
    general = np.array(build.OWN_GENERAL)
    for again in (0, 1, 49, 50, 51):
        lessons, scores = lessons_with(again)
        own, plain = build.own_weights(lessons, scores, build.OWN_GENERAL), build.own_weights(lessons, scores)
        assert build.own_again(lessons) == again and own.dtype == np.float32 and own.shape == (14,)
        if again >= 50:
            assert own.tobytes() == plain.tobytes()
            continue
        slope, bias = build.line(np.concatenate(scores), np.concatenate([q[1] for q in lessons]))
        x, y = (np.concatenate([q[k] for q in lessons]).astype(float) for k in (2, 3))
        assert np.isclose(expit(build.own_scores(own, x) * slope + bias).sum(), again + .5, rtol=1e-3)
        w = own[:-1] * slope
        if not again:
            assert plain is None and np.allclose(w, general, atol=1e-5)
            continue
        # Where the drawn weights are the likeliest, what the orders pull at each equals what it costs to leave the general one.
        b = brentq(lambda b: expit(x @ w + b).sum() - y.sum(), -99, 99)
        spread = np.maximum(x.std(0), build.LEAST_SPREAD)
        pull, cost = (y - expit(x @ w + b)) @ (x - x.mean(0)) / spread, build.PULL * (w - general) * spread
        assert np.abs(cost).max() > 1 and np.allclose(pull, cost, atol=.02), again
    lessons, scores = lessons_with(0)
    assert build.own_weights([], [], build.OWN_GENERAL) is None and build.own_weights(lessons, [np.zeros(0)] * 300, build.OWN_GENERAL) is None  # no scale to stand on


def general_of_the_record():
    """{a column of what own.npy weighs: its weight} by the mean of the five shops that ends bench-results/small-shops/check.md."""
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in (pathlib.Path(__file__).parent / "../../bench-results/small-shops/check.md").read_text().splitlines() if line.startswith("|")]
    mean, names = next(r for r in rows if r[0] == "**the mean of the five**"), next(r for r in rows if "vector_score" in r)
    return dict(zip(names[1:], map(float, mean[1:])))


@pytest.mark.parametrize("more", [{"stream_days": 14, "recency": True, "retention_days": 365}, {}])
def test_a_shop_where_nobody_bought_again_shows_own_items(tmp_path, capsys, monkeypatch, more):
    """Each general weight of the record stands at its feature's place, by name, in a bundle of eleven features and in one of six, and own items
    come among the ten best. The general weights are read for own items alone: others leave the ranker, the new items' scores and every other file."""
    write_own(tmp_path, 25, 30)

    def of(name):
        build.main(str(tmp_path), str(tmp_path / name), "onnx", True, "Shop", **more)
        err = capsys.readouterr().err
        return *built(tmp_path / name), err.splitlines()[-1]
    d, m, said = of("general")
    assert said == "build: none of 25 customers who came back in the newest orders bought an item again; under 50 say too little of what people buy again here, so `own` \"auto\" leans on what five other shops taught"
    weight, share, names = general_of_the_record() | {build.PARTNER_SUM: 0}, np.load(d / "again.npy"), m["ranker_features"][:-1]
    assert m["ranker_features"][-1] == build.BOUGHT_AGAIN and len(weight) == 14 and len(names) == (12 if more else 6)
    ranker, shown, logits, scores = build.session((d / "ranker.onnx").read_bytes()), 0, [], []
    for c in map(json.loads, (d / "golden.jsonl").read_text().splitlines()):
        n, x = len(c["own_scores"]), np.array(c["features"], np.float32)
        for i, features, score in zip(c["candidates"][-n:], x[-n:].tolist(), c["own_scores"]):
            logits.append(sum(weight[name] * v for name, v in zip(names, features)) + weight["ln(1 + times bought)"] * math.log1p(c["history"].count(i)) + weight["ln(repurchase share)"] * share[i])
            scores.append(score)
        shown += sum(s > np.sort(ranker.run(["score"], {"features": x[:-n]})[0])[-10] for s in c["own_scores"])
    slope, bias = np.polyfit(scores, logits, 1)
    assert slope > .09 and np.ptp(logits) > .1 and np.allclose(np.array(scores) * slope + bias, logits, atol=1e-3)
    assert shown > 0
    monkeypatch.setattr(build, "OWN_GENERAL", build.OWN_GENERAL[::-1])  # as if in another order
    other, theirs, _ = of("reversed")
    assert {f for f in m["sha256"] if m["sha256"][f] != theirs["sha256"][f]} == {"own.npy", "golden.jsonl"} and m["build"] == theirs["build"]
    for a, b in zip(*(map(json.loads, (p / "golden.jsonl").read_text().splitlines()) for p in (d, other))):
        assert a.pop("own_scores") != b.pop("own_scores") and a == b


def test_fifty_who_buy_again_keep_the_bundle(tmp_path, capsys, monkeypatch):
    """With as many customers who bought an own item again as it takes, no general weight changes a byte of the bundle, and with one fewer
    own.npy and the golden scores of own items change, and nothing else."""
    lessons, weigh = [], build.own_weights
    monkeypatch.setattr(build, "own_weights", lambda some, *a: lessons.append(some) or weigh(some, *a))
    monkeypatch.setattr(build, "FEW_BACK", 0)

    def of(name, enough):
        monkeypatch.setattr(build, "ENOUGH", enough)
        d, _ = of_shop(tmp_path, shop_fixture.rows(0), name)
        return d, capsys.readouterr().err.splitlines()[-1]
    plain, _ = of("plain", 0)
    n = build.own_again(lessons[0])
    assert n == sum(any(i in had for i in first) for had, first in came_back(shop_fixture.rows(0))) > 9
    same, said = of("enough", n)
    assert said == f"build: {n} of {len(lessons[0])} customers who came back in the newest orders bought an item again, enough for `own` \"auto\" to learn from your orders alone what people buy again here"
    assert {p.name: p.read_bytes() for p in plain.iterdir()} == {p.name: p.read_bytes() for p in same.iterdir()}
    few, said = of("few", n + 1)
    assert said.startswith(f"build: {n} of {len(lessons[0])} customers") and said.endswith(f"under {n + 1} say too little of what people buy again here, so `own` \"auto\" leans on what five other shops taught")
    assert {p.name for p in plain.iterdir() if p.read_bytes() != (few / p.name).read_bytes()} == {"own.npy", "golden.jsonl", "manifest.json"}


def test_which_shops_have_their_own_items_first():
    """Fewer than 50 customers who bought an own item again, of fewer than 250 who came back, and with one more a share of SOME of them, and a
    ranker that reads the sales of the window. Any other shop's weights are own_weights' (D350)."""
    names = build.RANKER_FEATURES + build.RECENCY_FEATURES + [build.PARTNER_SUM]

    def first(again, back, names=names):
        return build.own_first([(np.arange(4) < 1 if k < again else np.zeros(4, bool),) for k in range(back)], names) is not None
    least = math.ceil(build.SOME * 249) - 1  # who bought again, for 249 who came back
    assert first(49, 249) and not first(50, 249) and not first(49, 250) and first(least, 249) and not first(least - 1, 249)
    assert first(49, 249, names[:-1]) and not first(49, 249, build.RANKER_FEATURES)


def test_a_small_shop_s_own_items_come_first(tmp_path, capsys, monkeypatch):
    """Every own item stands before every new one, by the times bought, then by what sells in the window, and a hundredth of the general weights
    parts equals. Nothing else in the bundle changes, and with one customer fewer who may come back nothing at all."""
    monkeypatch.setattr(build, "ENOUGH", 10**6)
    n = len(came_back(shop_fixture.rows(0)))

    def of(name, back):
        monkeypatch.setattr(build, "FEW_BACK", back)
        d, m = of_shop(tmp_path, shop_fixture.rows(0), name)
        return d, m, capsys.readouterr().err.splitlines()[-1], {f.name: f.read_bytes() for f in d.iterdir()}
    d, m, said, files = of("first", n + 1)
    assert said.startswith("build: 67 of 106 customers who came back in the newest orders bought an item again, too few to learn from: `own` \"auto\" shows what a customer bought most often first,")
    drawn, _, _, theirs = of("drawn", n)
    assert {f for f in files if files[f] != theirs[f]} == {"own.npy", "golden.jsonl", "manifest.json"} and files.keys() == theirs.keys()
    weight, ranker, share, equals = dict(zip(m["ranker_features"], build.OWN_GENERAL)), build.session(files["ranker.onnx"]), np.load(d / "again.npy"), 0
    for c in map(json.loads, files["golden.jsonl"].decode().splitlines()):
        n, x = len(c["own_scores"]), np.array(c["features"], np.float32)
        assert min(c["own_scores"]) > 900 + ranker.run(["score"], {"features": x[:-n]})[0].max()
        rest = [sum(weight[name] * v for name, v in zip(m["ranker_features"][:11], f) if name != "window_count") + build.OWN_GENERAL[-1] * share[i] for i, f in zip(c["candidates"][-n:], x[-n:].tolist())]
        by = sorted(zip(((c["history"].count(i), sold) for i, sold in zip(c["candidates"][-n:], c["window_counts"][-n:])), rest, c["own_scores"]))
        assert [score for *_, score in by] == sorted({*c["own_scores"]})
        equals += sum(a[0] == b[0] for a, b in zip(by, by[1:]))
    assert equals > 9


def came_back(rows):
    """Of each customer of the fixture's newest file with a purchase before it, in a year, the items bought before and those bought in it."""
    cut, had, late = shop_fixture.START + 90 * shop_fixture.DAY, defaultdict(set), defaultdict(set)
    for u, i, t in rows:
        (had if t < cut else late)[u].add(i)
    return [(had[u], late[u]) for u in had.keys() & late.keys()]


def test_the_logistic_regression():
    """Its weights are scikit-learn's with the same penalty, a column that does not vary weighs nothing, and rows of one kind give finite weights."""
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(2)
    x = np.column_stack([rng.normal(3, 5, 500), rng.normal(size=500), np.full(500, 7)])
    y = rng.random(500) < 1 / (1 + np.exp(1 - .3 * x[:, 0]))
    z = (x[:, :2] - x[:, :2].mean(0)) / x[:, :2].std(0)
    theirs, (w, b) = LogisticRegression(C=1, tol=1e-8).fit(z, y), build.fit_logistic(x.astype(np.float32), y)
    assert w[2] == 0 and np.allclose(x @ w + b, theirs.decision_function(z), atol=1e-3)
    assert all(np.isfinite(v).all() for one in (0, 1) for v in build.fit_logistic(x, np.full(500, one, bool)))


def test_the_own_items_features_do_not_see_the_next_hour():
    """What a request reads of the customer's own items at a time is what it reads where nothing after that time is known,
    and an hour later it is something else, so that a feature that looked ahead by an hour would show here."""
    hour = fresh.DAY // 24
    rng = np.random.default_rng(4)
    rows = sorted({(f"u{rng.integers(12)}", f"i{rng.integers(9)}", int(t)) for t in rng.integers(40 * 24, size=3000) * hour + hour // 2}, key=lambda r: r[2])
    ix = {f"i{n}": n + 1 for n in range(9)}
    vecs = np.vstack([np.zeros(4), rng.normal(size=(9, 4))]).astype(np.float32)

    def read(known, at):
        src = build.streamed(fresh.State(known, ix, 30 * fresh.DAY), at, 14 * fresh.DAY, True)
        return [build.own_input(vecs, src, h, None) for u in range(12) if (h := build.retained(known, ix, 30 * fresh.DAY)(f"u{u}", at))]

    ts = 30 * 24 * hour
    now, blind, later = read(rows, ts), read([r for r in rows if r[2] < ts], ts), read(rows, ts + hour)
    assert len(now) == 12
    for (ids, x), (want, y) in zip(now, blind):
        assert ids.tolist() == want.tolist() and (x == y).all()
    names = [*build.RANKER_FEATURES, *build.RECENCY_FEATURES, "times"]
    moved = {names[k] for (_, x), (_, y) in zip(now, later) if x.shape == y.shape for k in np.flatnonzero((x != y).any(0))}
    assert {"cooc_count", "popular_score", "window_count", "item_age", "times"} <= moved


def test_a_lesson_on_own_items_knows_nothing_of_the_purchase(tmp_path, monkeypatch):
    """The rows from which own.npy learns are, to the last bit, those made of the events before a customer's first order in the newest
    file alone. That order buys items again, several at one time, and new ones beside them, so a row that counted a line of it would differ."""
    rng = np.random.default_rng(6)
    orders = [(f"u{u}", t) for u in range(30) for t in [*rng.choice(np.arange(1, 1000), 4, replace=False), 1000 + 9 * u, 1500 + 9 * u, 2000 + 9 * u]]
    rows = [(u, f"i{(int(u[1:]) + k) % 25}", T0 + int(t) * 60_000) for u, t in orders for k in rng.choice(6 if t < 2000 else 8, 3, replace=False)]  # three of a customer's six items, and of eight at last
    files = {"train": (0, 1000), "valid": (1000, 2000), "test": (2000, 3000)}
    for name, (lo, hi) in files.items():
        with gzip.open(tmp_path / f"T.{name}.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n")
            f.writelines(f"{u},{i},5.0,{t}\n" for u, i, t in rows if lo <= (t - T0) // 60_000 < hi)
    got, queries = {}, build.ranker_queries

    def capture(vecs, sources, seqs, labels, item_ix, user_vector, history, most, lessons, again, partners):
        got.update(vecs=vecs, ix=item_ix, user_vector=user_vector, lessons=lessons)
        return queries(vecs, sources, seqs, labels, item_ix, user_vector, history, most, lessons, again, partners)

    monkeypatch.setattr(build, "ranker_queries", capture)
    build.main(str(tmp_path), str(tmp_path / "b"), "onnx", True, "T", stream_days=1, recency=True, retention_days=3)
    assert len(got["lessons"]) == 30
    ix, again, seen = got["ix"], 0, 0
    share, late = (build.bought_again([r for r in rows if r[2] < T0 + end * 60_000], ix) for end in (2000, 3000))
    assert (share[1:] != late[1:]).all()  # the newest file's orders would say more of each item
    pairs, late = (build.partner_table([r for r in rows if r[2] < T0 + end * 60_000], ix) for end in (2000, 3000))
    for user, (candidates, _, _, _, _, x, y) in got["lessons"].items():
        first = min(t for u, _, t in rows if u == user and t >= T0 + 2000 * 60_000)
        before = [r for r in rows if r[2] < first]
        hist, times = build.retained(before, ix, 3 * fresh.DAY)(user, first, True)
        src = build.with_partners(build.streamed(fresh.State(before, ix, 3 * fresh.DAY), first, fresh.DAY, True), pairs, hist, times, first)
        uv = got["user_vector"](hist)
        ids, _, want = build.ranker_input(got["vecs"], src, hist, uv)
        assert candidates.shape[1] == 12 and candidates.tobytes() == want.tobytes(), user
        seen += (build.partner_sums(late, hist, times, first)[ids].astype(np.float32) != want[:, 11]).any()
        ids, want = build.own_input(got["vecs"], src, hist, uv, share)
        assert x.dtype == want.dtype and x.tobytes() == want.tobytes(), user
        bought = {ix[i] for u, i, t in rows if u == user and t >= T0 + 2000 * 60_000}
        assert y.tolist() == [i in bought for i in ids.tolist()]
        again += sum(ix[i] in hist for u, i, t in rows if u == user and t == first)
    assert again > 50  # lines of those orders that buy again
    assert seen > 20  # lessons that a table with those orders in it would change


def test_a_bundle_scores_the_items_of_a_history(tmp_path, capsys):
    """own.npy goes with the ranker, and to a bundle that takes it over, which counts for itself how often an item is bought again, and
    verify.py holds the golden cases' own_scores to both."""
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "a"), "onnx", True, "T", stream_days=1, recency=True)
    a, m = built(tmp_path / "a")
    assert np.load(a / "own.npy").shape == (14,)
    case = json.loads((a / "golden.jsonl").read_text().split("\n")[0])
    mine = sorted(set(case["history"]))
    assert case["candidates"][-len(mine):] == mine and len(case["own_scores"]) == len(mine)
    build.main(str(tmp_path), str(tmp_path / "b"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(a))
    b, _ = built(tmp_path / "b")
    assert (b / "own.npy").read_bytes() == (a / "own.npy").read_bytes()
    events = [r for s in ("train", "valid", "test") for r in build.read_split(str(tmp_path), s, "T")]
    for d, end in ((a, math.inf), (b, CUTOFF)):  # by the bundle's own names of its items
        names = (d / "items.ids").read_text().split()
        assert np.allclose(np.load(d / "again.npy"), counted([r for r in events if r[2] < end], names), atol=1e-6)
    for name, change, msg in (("own.npy", lambda x: x * 2, "own_scores differ"), ("again.npy", lambda x: np.roll(x, 1), "own_scores differ"),  # the second as if of other items
                              ("again.npy", lambda x: x[1:], "again.npy: shape"), ("again.npy", lambda x: -x, "no logarithm of a share"), ("own.npy", lambda x: x[1:], "own.npy: shape .13,., want 14 finite")):
        kept = np.load(a / name)
        np.save(a / name, change(kept))
        m["sha256"][name] = build.sha256(a / name)
        m["model_version"] = build.version_of(m["sha256"])
        (a / "manifest.json").write_text(json.dumps(m))
        with pytest.raises(SystemExit, match=msg):
            verify.main(str(a))
        np.save(a / name, kept)
        m["sha256"][name] = build.sha256(a / name)
    m |= {"model_version": build.version_of(m["sha256"]), "ranker_features": m["ranker_features"][:-1]}
    (a / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(SystemExit, match="own.npy: shape .14,., want 13 finite"):
        verify.main(str(a))


def counted(rows, names):
    """again.npy as a plain loop makes it."""
    of = {i: ({u for u, j, _ in rows if j == i}, set()) for i in names}
    for u, i, t in rows:
        if any(v == u and j == i and s != t for v, j, s in rows):
            of[i][1].add(u)
    mean = max(sum(len(again) for _, again in of.values()), .5) / sum(len(all_) for all_, _ in of.values())
    return [math.log(mean), *(math.log((len(again) + 10 * mean) / (len(all_) + 10)) for all_, again in of.values())]


def test_the_items_of_a_category(tmp_path, capsys):
    """categories.json holds the items that split.py wrote for each category, the ones with the most customers up to the cutoff first, by a plain count,
    and verify.py accepts it. Nothing else of the bundle changes, and without the file of split.py there is none."""
    write_splits(tmp_path)
    events = [r for s in ("train", "valid", "test") for r in build.read_split(str(tmp_path), s, "T") if r[2] < CUTOFF]
    build.main(str(tmp_path), str(tmp_path / "a"), "mean", False, "T", cutoff_at=CUTOFF)
    a, without = built(tmp_path / "a")
    ids = (a / "items.ids").read_text().split()
    shown = {"Toys": ids[::-2], "Toys > Balls, Games": ids[3:5], "none": []}
    (tmp_path / "T.categories.json").write_text(json.dumps(shown))
    build.main(str(tmp_path), str(tmp_path / "b"), "mean", False, "T", cutoff_at=CUTOFF)
    b, m = built(tmp_path / "b")
    got = json.loads((b / "categories.json").read_text())
    customers = {i: len({u for u, j, _ in events if j == i}) for i in ids}
    assert len(set(customers.values())) > 1 and {name: [ids[i - 1] for i in its] for name, its in got.items()} == {
        name: sorted(its, key=lambda i: (-customers[i], ids.index(i))) for name, its in shown.items()}
    assert {k: v for k, v in m["sha256"].items() if k != "categories.json"} == without["sha256"]
    verify.main(str(b))


def test_bought_again_is_a_plain_count():
    """Two lines of one order are one purchase, a line given twice is one, and an item without a customer has the shop's mean."""
    ix = {"a": 1, "b": 2, "c": 3, "never sold": 4}
    rows = [("u", "a", 1), ("u", "a", 1), ("u", "a", 9), ("v", "a", 5), ("v", "b", 5), ("v", "b", 5), ("u", "c", 3)]
    got = build.bought_again(rows, ix)
    assert got.dtype == np.float32 and np.allclose(np.exp(got), [1 / 4, (1 + 10 / 4) / 12, (10 / 4) / 11, (10 / 4) / 11, 1 / 4])
    assert np.allclose(np.exp(build.bought_again(rows[4:], ix))[[0, 4]], .5 / 2)  # nobody bought again: half a customer did
    rng = np.random.default_rng(3)
    many = [(f"u{u}", f"i{i:02d}", int(t)) for u, i, t in zip(rng.integers(40, size=900), rng.zipf(1.5, 900) % 30, rng.integers(6, size=900))]
    names = [f"i{i:02d}" for i in range(31)]
    assert np.allclose(build.bought_again(many, {i: n for n, i in enumerate(names, 1)}), counted(many, names), atol=1e-6)


def test_a_bundle_from_before_the_share_goes_on(tmp_path, monkeypatch, capsys):
    """A bundle whose own.npy has 13 numbers and no again.npy passes verify.py, and one that takes its ranker has neither."""
    write_splits(tmp_path)
    with monkeypatch.context() as patch:
        patch.setattr(build, "bought_again", lambda *_: None)
        patch.setattr(build, "PARTNERS", 0)
        build.main(str(tmp_path), str(tmp_path / "a"), "onnx", True, "T", stream_days=1, recency=True)
    a, _ = built(tmp_path / "a")
    build.main(str(tmp_path), str(tmp_path / "b"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(a))
    b, _ = built(tmp_path / "b")
    for d in (a, b):
        verify.main(str(d))
        assert np.load(d / "own.npy").shape == (13,) and not (d / "again.npy").exists()
        assert json.loads((d / "manifest.json").read_text())["ranker_features"] == build.RANKER_FEATURES + build.RECENCY_FEATURES


def test_level():
    scores, labels = np.array([2., 0., -1., -3.]), np.array([True, False, False, False])
    assert np.isclose((1 / (1 + np.exp(-(scores + build.level(scores, labels))))).sum(), 1.5)
    for one in (np.zeros(4, bool), np.ones(4, bool)):
        assert np.isfinite(build.level(scores, one))
    for far in (-1000, 1000):  # as a few requests that a line parts can give
        assert np.isclose(build.level(scores + far, labels), build.level(scores, labels) - far)


def plainly_partnered(rows, ix, most):
    """partners.npy as plain loops make it, {item: [(partner, weight)...]}."""
    had = {}
    for u, i, _ in rows:
        had.setdefault(u, set()).add(i)
    out = {}
    for i in ix:
        weighs = {j: sum(math.log(len(ix) / (1 + len(some))) ** 2 for some in had.values() if i in some and j in some) for j in ix if j != i}
        out[i] = sorted(((ix[j], w) for j, w in weighs.items() if w > 1e-9), key=lambda x: (-round(x[1], 5), x[0]))[:most]
    return out


@pytest.mark.parametrize("most", [3, 10, 50])
def test_the_partners_are_a_plain_count(monkeypatch, most):
    """Every row holds the partners that plain loops find, with their weights, whatever the order of the rows and however few are counted at a time."""
    monkeypatch.setattr(build, "PARTNERS", most)
    rng = np.random.default_rng(4)
    rows = [(f"u{u}", f"i{i:02d}", int(t)) for u, i, t in zip(rng.integers(40, size=300), rng.zipf(1.4, 300) % 40, rng.integers(90, size=300))]
    ix = {f"i{i:02d}": i + 1 for i in range(45)}  # some that nobody bought
    got = build.partner_table(rows, ix)
    assert got.dtype == build.PARTNER and got.shape == (46, most) and not got[0]["id"].any()
    for i, want in plainly_partnered(rows, ix, most).items():
        row = got[ix[i]]
        n = np.count_nonzero(row["id"])
        assert row["id"][:n].tolist() == [j for j, _ in want] and np.allclose(row["weight"][:n], [w for _, w in want], rtol=1e-5), i
        assert not row["id"][n:].any() and not row["weight"][n:].any() and ix[i] not in row["id"]
    assert got["id"][1:].any(1).sum() > 30
    for other in (build.partner_table(rows[::-1], ix), build.partner_table(rows, ix, at_once=7)):
        assert other.tobytes() == got.tobytes()


def test_partner_sums_are_a_plain_loop(monkeypatch):
    """Each line of the history adds what its row weighs an item, half for each 120 days between it and the request; a line of the request's
    time or after it counts in full, an item twice in the history counts twice, and the empty places of a row count for nobody."""
    rng, day = np.random.default_rng(6), fresh.DAY
    table = np.zeros((30, 5), build.PARTNER)
    table["id"][1:], table["weight"][1:] = rng.integers(0, 30, (29, 5)), rng.random((29, 5))
    table["weight"][table["id"] == 0] = 0
    ts = 1_000 * day
    hist, times = rng.integers(1, 30, 40).tolist(), (ts - rng.integers(-90 * day, 400 * day, 40)).tolist()
    want = np.zeros(30)
    for i, t in zip(hist, times):
        for j, w in table[i].tolist():
            want[j] += w * math.pow(2, -max(ts - t, 0) / day / 120)
    want[0] = 0
    assert any(t > ts for t in times) and np.allclose(build.partner_sums(table, hist, times, ts), np.log1p(want), atol=1e-6)
    later = build.partner_sums(table, [3], [ts], ts + 120 * day)  # of one line the half after 120 days
    assert np.allclose(np.expm1(later) * 2, np.expm1(build.partner_sums(table, [3], [ts], ts))) and later.any()
    assert not build.partner_sums(table, [], [], ts).any()


def test_without_partners_the_bundle_is_that_of_before(tmp_path, capsys, monkeypatch):
    """With PARTNERS 0 nothing is left of the table: the files, the columns, the fields of a golden case and of the manifest are those of before
    it, and what does not learn from the column is the same to the byte. That the whole bundle is, the tool partner_lists.py holds against
    the builder of before."""
    assert build.PARTNERS == 10  # the number that unread orders chose, and with which the column was judged (D341)
    rows, d = shop_fixture.rows(0), {}
    for name, most in (("with", build.PARTNERS), ("without", 0)):
        monkeypatch.setattr(build, "PARTNERS", most)
        d[name] = of_shop(tmp_path, rows, name)
    (a, m), (b, n) = d["with"], d["without"]
    assert m["ranker_features"] == [*n["ranker_features"][:-1], build.PARTNER_SUM, build.BOUGHT_AGAIN]
    assert m["sha256"].keys() - n["sha256"].keys() == {"partners.npy"} and m["build"].keys() - n["build"].keys() == {"partners"}
    assert {f for f in n["sha256"] if m["sha256"][f] != n["sha256"][f]} == {"ranker.onnx", "own.npy", "golden.jsonl"}
    for x, y in zip(*(map(json.loads, (p / "golden.jsonl").read_text().splitlines()) for p in (a, b)), strict=True):
        assert x.pop("history_ts") and x.pop("own_scores") != y.pop("own_scores")
        x["features"] = [f[:11] for f in x["features"]]
        assert x == y


def test_own_items_do_not_read_the_partners(tmp_path, capsys, monkeypatch):
    """The weights of own items are learned as without the table: own.npy is the same to the byte but for the line that takes them to the scale of the
    ranker, whose scores the column changes. So it is where a shop's own orders teach the weights and where the general ones are drawn to them."""
    rows, line = shop_fixture.rows(0), build.line
    monkeypatch.setattr(build, "FEW_BACK", 0)
    for enough in (0, 10**6):
        monkeypatch.setattr(build, "ENOUGH", enough)
        own = {}
        for most in (build.PARTNERS or 5, 0):
            for name, drawn in (("line", line), ("none", lambda scores, labels: (1., 0.))):
                with monkeypatch.context() as patch:
                    patch.setattr(build, "PARTNERS", most)
                    patch.setattr(build, "line", drawn)
                    own[most > 0, name] = (of_shop(tmp_path, rows, f"{enough}-{most}-{name}")[0] / "own.npy").read_bytes()
        assert own[True, "none"] == own[False, "none"] and own[True, "line"] != own[False, "line"]
        assert len({len(x) for x in own.values()}) == 1


def test_a_ranker_that_reads_partners_goes_to_another_bundle(tmp_path, capsys, monkeypatch):
    """--ranker-from takes a ranker that learned on partner_sum, with a table of the bundle's own events, but not where that table would be made
    with another setting."""
    write_splits(tmp_path)
    build.main(str(tmp_path), str(tmp_path / "a"), "onnx", True, "T", stream_days=1, recency=True)
    a, _ = built(tmp_path / "a")
    build.main(str(tmp_path), str(tmp_path / "b"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(a))
    b, m = built(tmp_path / "b")
    names = (b / "items.ids").read_text().split()
    events = [r for s in ("train", "valid", "test") for r in build.read_split(str(tmp_path), s, "T") if r[2] < CUTOFF]
    assert m["ranker_features"][-2:] == [build.PARTNER_SUM, build.BOUGHT_AGAIN]
    assert np.load(b / "partners.npy").tobytes() == build.partner_table(events, {i: n for n, i in enumerate(names, 1)}).tobytes() != np.load(a / "partners.npy").tobytes()
    monkeypatch.setattr(build, "PARTNERS", 7)
    with pytest.raises(SystemExit, match="learned on a table of partners made with .*'partners': .*, and this one is made with .*'partners': 7,"):
        build.main(str(tmp_path), str(tmp_path / "c"), "onnx", False, "T", cutoff_at=CUTOFF, ranker_from=str(a))
