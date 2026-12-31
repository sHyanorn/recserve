"""build.py --vectors-from on the export in fixtures/export, which seqrec-lab made from the shop of shop_fixture.py:
the bundle, what a gateway answers with it, and the exports it refuses."""

import csv
import datetime
import gzip
import hashlib
import json
import os
import pathlib
import random
import shutil
from collections import Counter, defaultdict

import build  # first: it limits BLAS to one thread before numpy loads
import own
import sample_orders
import shop_fixture
import verify

import numpy as np
import pytest

EXPORT = pathlib.Path(__file__).parent / "fixtures/export"
KNOWN = (EXPORT / "items.ids").read_text().split()
MANIFEST = json.loads((EXPORT / "manifest.json").read_text())
END = shop_fixture.END
SPLITS = ("train", "valid", "test")


def make(d, rows=None, days=(80, 90), export=EXPORT, ranker=True):
    """The bundle that the documents' command builds in d from the shop's rows and the export, verified."""
    d.mkdir(exist_ok=True)
    shop_fixture.write(d, rows or shop_fixture.rows(), days)
    build.main(str(d), str(d / "bundle"), "mean", ranker, "Shop", vectors_from=export and str(export),
               **(dict(stream_days=14, recency=True, retention_days=365) if ranker else {}))
    (b,) = (d / "bundle").iterdir()
    verify.main(str(b))
    return b


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return make(tmp_path_factory.mktemp("shop"))


def contract(d, splits=SPLITS):
    """What docs/EXPORT.md of seqrec-lab asks of a server in its points 1 to 5, from the export and the shop's files alone:
    by customer, the raw items of the history, the list with its scores, None without a user vector, and that vector, which the
    bundle gives the length 1 (D140)."""
    place = {item: n for n, item in enumerate(KNOWN, 1)}
    vectors, encoder = np.load(EXPORT / "items.npy").astype(np.float64), build.ort.InferenceSession(EXPORT / "user_encoder.onnx")
    events = defaultdict(set)
    for split in splits:
        with gzip.open(d / f"Shop.{split}.csv.gz", "rt", newline="") as f:
            for r in csv.DictReader(f):
                parts = [x.encode() for x in (r["user_id"], r["parent_asin"], r["timestamp"], "rating")]
                digest = hashlib.sha256(b"".join(len(p).to_bytes(4, "little") + p for p in parts)).digest()
                events[r["user_id"]].add((int(r["timestamp"]), int.from_bytes(digest[:8], "little"), r["parent_asin"]))
    out = {}
    for user, theirs in events.items():
        raw = [item for _, _, item in sorted(theirs)]
        history = [place.get(item, len(KNOWN) + 1) for item in raw]
        window = np.zeros((1, MANIFEST["max_seq_len"]), np.int64)
        latest = history[-MANIFEST["max_seq_len"] :]
        window[0, -len(latest) :] = latest
        uv = encoder.run(["user_emb"], {"item_seq": window})[0][0].astype(np.float64)
        uv /= np.linalg.norm(uv) or 1
        score = vectors @ uv
        rest = sorted(set(place.values()) - set(history), key=lambda n: (-score[n], n))
        out[user] = raw, [(KNOWN[n - 1], score[n]) for n in rest] if uv.any() else None, uv
    return out


def test_few_requests_draw_the_general_weights(tmp_path, capsys, monkeypatch):
    """The weights of small shops were taught on ALS's vectors. On an export's fewer than FEW requests draw the general ones, as they did before there
    were such weights, and the build says that (D349)."""
    monkeypatch.setattr(build, "MOST", 9)
    here = make(tmp_path / "here")
    assert "build: the ranker is a linear score, drawn to general weights since under 500 requests teach it; it learned from 9 requests of the newest orders\n" in capsys.readouterr().err
    monkeypatch.setattr(build, "FEW", 0)
    before = make(tmp_path / "before")
    assert {f.name: f.read_bytes() for f in here.iterdir()} == {f.name: f.read_bytes() for f in before.iterdir()}


def test_bundle(bundle, tmp_path):
    """The counts are those of the ALS bundle of the same files, an item has the export's vector or none, the golden histories
    are in the contract's order, and the manifest names the export."""
    als = make(tmp_path, export=None)
    for name in ("items.ids", "cooc_ids.npy", "cooc_counts.npy", "popular.npy", "first_ts.npy"):
        assert (bundle / name).read_bytes() == (als / name).read_bytes(), name
    ids, vecs = (bundle / "items.ids").read_text().split(), np.load(bundle / "items.npy")
    theirs = dict(zip(KNOWN, np.load(EXPORT / "items.npy")[1:]))
    without = [i for i in ids if i not in theirs]
    assert without and all(np.array_equal(vecs[n], theirs.get(i, np.zeros(MANIFEST["dim"]))) for n, i in enumerate(ids, 1))
    m = json.loads((bundle / "manifest.json").read_text())
    assert m["build"]["vectors"] == {"from": MANIFEST["model_version"], "train_cutoff_ts": MANIFEST["train_cutoff_ts"], "items_without": len(without)}
    assert (m["max_seq_len"], m["dim"], m["user_encoder"]) == (MANIFEST["max_seq_len"], MANIFEST["dim"], "onnx")
    histories = {tuple(raw) for raw, _, _ in contract(bundle.parent.parent).values()}
    for line in (bundle / "golden.jsonl").read_text().splitlines():
        assert tuple(ids[n - 1] for n in json.loads(line)["history"]) in histories


def test_whom_the_vectors_were_learned_from(bundle):
    """behind.npy counts the customers whose orders the export has its vectors from, as many as its manifest says. Another one is not in an item's
    vector, which would be read as if seven had made it (D420, D422)."""
    learned, ids = build.learned_by(MANIFEST, shop_fixture.rows()), (bundle / "items.ids").read_text().split()
    assert (len({u for u, _, _ in learned}), len({r[:2] for r in learned})) == (MANIFEST["build"]["customers"], MANIFEST["build"]["rows"])
    assert np.array_equal(np.load(bundle / "behind.npy"), build.behind(learned, {i: n for n, i in enumerate(ids, 1)}))


@pytest.mark.parametrize("rest, made, count", [
    ({"c5": "xabcd", "c6": "xabcd"}, {}, 7),
    ({"c5": "xabcr", "c6": "xa"}, {}, 5),  # nobody else has r, and without it c5 has four items
    ({"c5": "xabcr", "c6": "xa"}, {"core": 2}, 7),
    ({"c5": "xabcd", "c6": "xabcd"}, {"newest_ts": 6}, 6),  # c6 ordered at 7, which only the export's comparison saw
])
def test_the_core_of_an_export(rest, made, count):
    """Seven customers bought x beside something else. behind.npy counts those that seqrec-lab's core leaves, up to the last order that it learned from."""
    rows = [(u, i, int(u[1]) + 1) for u, items in ({f"c{n}": "xabcd" for n in range(5)} | rest).items() for i in items]
    learned = build.learned_by({"train_cutoff_ts": 7, "build": made}, rows)
    assert build.behind(learned, {i: n for n, i in enumerate("xabcdr", 1)})[1] == count


@pytest.mark.skipif(not (own.HERE / "../../bin/gateway").exists() and not os.environ.get("RECSERVE_REQUIRE_GATEWAY"), reason="needs make build")
def test_served(bundle):
    """The gateway's vector candidates are the contract's list, for every customer with an item that has a vector. An answer in
    retrieval order gives each candidate with its score, the product of the vectors, and 100 places hold them all. The
    others' answers are full too, and nothing is degraded, which own.ask requires."""
    work, version = bundle.parent.parent, bundle.name
    want = contract(work)
    with own.gateway(work, version, own.preloads(work), flags=("-experiment", "e", "-arms", "all=retrieval:100")) as c:
        got = {u: own.ask(c, version, "/v1/recommend", user_id=u, k=100, ts=END) for u in want}
    compared = 0
    for user, (raw, best, _) in want.items():
        items = sorted(((i["id"], i["score"]) for i in got[user] if i["id"] in KNOWN), key=lambda i: (-i[1], i[0]))
        if best is not None:
            assert [i for i, _ in items] == [i for i, _ in best], user
            assert np.allclose([s for _, s in items], [s for _, s in best], rtol=0, atol=1e-5), user
            compared += 1
    assert compared >= 200 and max(len(raw) for raw, _, _ in want.values()) > MANIFEST["max_seq_len"]
    with own.gateway(work, version, own.preloads(work)) as c:
        for user in (u for u, (_, best, _) in want.items() if best is None):
            assert len(own.ask(c, version, "/v1/recommend", user_id=user, k=10, ts=END)) == 10, user


def test_the_ranker_learns_from_what_is_served(tmp_path, monkeypatch):
    """The ranker's requests carry the contract's user vectors: the score of each candidate, its cosine with the customer's last
    item and the length of the history are those of the events of the two older files in the order of docs/EXPORT.md. Of a customer
    with more than 500 events only the latest 500 count, as at a gateway (D126)."""
    got, queries = {}, build.ranker_queries
    monkeypatch.setattr(build, "ranker_queries", lambda *a, **k: got.setdefault("queries", queries(*a, **k)))
    many = [("c000", f"sku-{k % 7 + 20:02d}", shop_fixture.START + 20 * shop_fixture.DAY + k * shop_fixture.HOUR) for k in range(400)]
    rows = [*shop_fixture.rows(), *many]
    # The newest file has them take an item new to them, without which they teach nothing.
    rows.append(("c000", next(i for i in KNOWN if ("c000", i) not in {r[:2] for r in rows}), shop_fixture.START + 92 * shop_fixture.DAY))
    b = make(tmp_path, sorted(set(rows), key=lambda r: r[2]))
    ids, vectors = (b / "items.ids").read_text().split(), np.load(b / "items.npy").astype(np.float64)
    want = contract(tmp_path, ("train", "valid"))
    assert len(want["c000"][0]) > 600 and "c000" in got["queries"] and len(got["queries"]) > 100
    for user, (x, _, candidates, _, _) in got["queries"].items():
        raw, uv = want[user][0][-500:], want[user][2]
        last, v = vectors[ids.index(raw[-1]) + 1], vectors[candidates]
        norms = np.linalg.norm(v, axis=1) * np.linalg.norm(last)
        assert np.allclose(x[:, 0], v @ uv, atol=1e-4), user
        assert np.allclose(x[:, 4], np.divide(v @ last, norms, out=np.zeros(len(v)), where=norms > 0), atol=1e-5), user
        assert np.allclose(x[:, 5], np.log1p(len(raw))) and not {ids[n - 1] for n in candidates} & set(raw), user


def test_an_older_export(tmp_path, capsys):
    """The shop goes on: the train file ends eight days later, the export of the orders has lost its first 25 days, the customer
    with the most orders is gone, and an item is not for sale any more."""
    rows = [r for r in shop_fixture.rows() if r[2] >= shop_fixture.START + 25 * shop_fixture.DAY and r[0] != "c000" and r[1] != "sku-07"]
    b = make(tmp_path, rows, days=(88, 94))
    ids = (b / "items.ids").read_text().split()
    assert "sku-07" not in ids
    without = len(set(ids) - set(KNOWN))
    assert f"8.0 days less than {tmp_path}/Shop.train.csv.gz; {without} of the {len(ids)} items have no vector" in capsys.readouterr().err


@pytest.mark.parametrize("later, ok", [(-1, True), (0, False)])
def test_refuses_an_export_that_has_seen_the_ranker_s_labels(tmp_path, later, ok):
    """An export's last order must come before the first of the newest file, from which the ranker learns."""
    first = min(t for _, _, t in shop_fixture.rows() if t >= shop_fixture.START + 90 * shop_fixture.DAY)
    shutil.copytree(EXPORT, tmp_path / "export")
    (tmp_path / "export/manifest.json").write_text(json.dumps(MANIFEST | {"train_cutoff_ts": first + later}))
    if ok:
        make(tmp_path, export=tmp_path / "export")
        return
    with pytest.raises(SystemExit, match=r"has seen orders up to 2024-03-31T\S+, and the ranker learns from .*: train it on .*Shop.train.csv.gz alone"):
        make(tmp_path, export=tmp_path / "export")
    b = make(tmp_path, export=tmp_path / "export", ranker=False)  # no ranker, no labels
    assert json.loads((b / "manifest.json").read_text())["train_cutoff_ts"] == first


def another_shop(rows):
    return [(u, f"sku-{(int(i[4:]) * 7 + 3) % 60:02d}" if i in KNOWN else i, t) for u, i, t in rows]


def two_shared_ids(rows):
    """A shop with other customers, items and times, but for the IDs of two items."""
    return [("n" + u, i if i in ("sku-05", "sku-17") else "x" + i, t) for u, i, t in shop_fixture.rows(seed=17)]


def an_hour_later(rows):
    """The same shop's export in another time zone: other event IDs put the lines of an order in another order."""
    return [(u, i, t + shop_fixture.HOUR) for u, i, t in rows]


def other_ids(rows):
    return [(u, "x" + i, t) for u, i, t in rows]


@pytest.mark.parametrize("other", [another_shop, two_shared_ids, an_hour_later, other_ids])
def test_refuses_an_export_of_other_orders(tmp_path, other):
    with pytest.raises(SystemExit, match=r"was trained on other orders: of the 10 longest histories in its golden.jsonl, [0-4] are .* train it on"):
        make(tmp_path, other(shop_fixture.rows()))


@pytest.mark.parametrize("left, ok", [(5, True), (4, False)])
def test_five_of_the_ten_histories_must_be_there(tmp_path, left, ok):
    """The other customers of the ten longest histories asked to be deleted."""
    rows = shop_fixture.rows()
    orders = Counter(u for u, _, t in rows if t <= MANIFEST["train_cutoff_ts"])
    ten = sorted(orders, key=lambda u: (-orders[u], u))[:10]
    rows = [r for r in rows if r[0] not in ten[left:]]
    if ok:
        make(tmp_path, rows)
        return
    with pytest.raises(SystemExit, match="of the 10 longest histories in its golden.jsonl, 4 are a customer's"):
        make(tmp_path, rows)


@pytest.mark.parametrize("length, run, found", [
    (24, "abcdefg", 0), (24, "abcdefgh", 1),  # a third of the history
    (9, "abc", 0), (9, "abcd", 1),  # at least four events
    (60, "abcabcabcabcabc", 0), (60, "abcdefghi", 0), (60, "abcdefghij", 1),  # or ten different items
    (24, "abababababab", 0), (24, "aabaacaabaac", 1),  # three different items in the third, as an item in every order is no sign
])
def test_how_much_of_a_history_is_enough(length, run, found):
    """The history has the run in its middle and items besides that the customer never bought."""
    rest = [f"h{n}" for n in range(length - len(run))]
    history = [*rest[::2], *run, *rest[1::2]]
    ix = {i: n for n, i in enumerate(sorted({*history, "other"}), 1)}
    rows = [("c", i, shop_fixture.START + n) for n, i in enumerate(["other", *run, "other"])]
    assert build.find_histories([history], rows, ix, ix) == (found, 1)


def test_a_history_of_two_items():
    """A customer who never bought another item is known by a third on the two."""
    ix, history = {"a": 1, "b": 2}, list("abaabbab")
    rows = [("c", i, shop_fixture.START + n) for n, i in enumerate(history[2:])]
    assert build.find_histories([history], rows, ix, ix) == (1, 1)


def sample_rows(d):
    """The purchases of sample_orders.py's shop: 40 customers, 30 items, 60 days."""
    sample_orders.write_orders(d, shop_fixture.END)
    with open(d / "orders.csv", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["Customer ID"] and int(r["Quantity"]) > 0]
    return [(r["Customer ID"], r["StockCode"], int(datetime.datetime.fromisoformat(r["InvoiceDate"] + "Z").timestamp() * 1000)) for r in rows]


def wholesale_rows(_):
    """20 customers with 50 orders each of 8 of 200 items in 100 days: histories of 320 events in the train file."""
    rng = random.Random(1)
    return [(f"w{c}", f"sku-{i}", shop_fixture.START + t * shop_fixture.HOUR) for c in range(20) for t in rng.sample(range(2400), 50)
            for i in rng.sample(range(200), 8)]


@pytest.mark.parametrize("shop, draws", [(sample_rows, 20), (lambda _: shop_fixture.rows(), 20), (wholesale_rows, 4)], ids=["small", "fixture", "wholesale"])
def test_which_orders_an_export_is_of(tmp_path, shop, draws):
    """An export is taken for that of no other shop, in each draw one with the same customers whose items are numbered
    anew, and one with the other half of the customers, whose items share one, two, five or ten IDs with it, half of them or
    all. And its own shop knows it again without the first four weeks, without a tenth of the items, and without 0.5% or 5%
    of the rows."""
    rows = sorted(shop(tmp_path), key=lambda r: r[2])
    items = sorted({i for _, i, _ in rows})
    ix = {i: n for n, i in enumerate(items, 1)}

    def export(rows):
        train = rows[: len(rows) * 8 // 10]
        orders, history = Counter(u for u, _, _ in train), build.retained(train, ix)
        return [[items[n - 1] for n in history(u, shop_fixture.END)] for u in sorted(orders, key=lambda u: (-orders[u], u))[:10]]

    def found(golden, rows):
        known = {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}
        return build.find_histories(golden, rows, known, ix)[0]
    own = export(rows)
    assert found(own, rows) == 10
    users = sorted({u for u, _, _ in rows})
    for seed in range(draws):
        rng = random.Random(seed)
        other = dict(zip(items, rng.sample(items, len(items))))
        assert found(own, [(u, other[i], t) for u, i, t in rows]) < 5, seed
        half = set(rng.sample(users, len(users) // 2))
        theirs = export([r for r in rows if r[0] in half])
        for shared in (1, 2, 5, 10, len(items) // 2, len(items)):
            same = set(rng.sample(items, shared))
            assert found(theirs, [(u, i if i in same else "x" + i, t) for u, i, t in rows if u not in half]) < 5, (seed, shared)
        gone = set(rng.sample(items, len(items) // 10))
        for name, kept in (("weeks", [r for r in rows if r[2] >= rows[0][2] + 28 * shop_fixture.DAY]), ("items", [r for r in rows if r[1] not in gone]),
                           ("0.5%", [r for r in rows if rng.random() >= 0.005]), ("5%", [r for r in rows if rng.random() >= 0.05])):
            assert found(own, kept) >= 5, (seed, name)


@pytest.mark.parametrize("name", ["manifest.json", *MANIFEST["sha256"]])
def test_refuses_an_export_that_is_not_whole(tmp_path, name):
    export = tmp_path / "export"
    shutil.copytree(EXPORT, export)
    if name != "manifest.json":
        with open(export / name, "ab") as f:
            f.write(b"\n")
        with pytest.raises(SystemExit, match=f"{name} has changed since the export was written: name the directory <version>"):
            make(tmp_path, export=export)
    (export / name).unlink()
    with pytest.raises(SystemExit, match=f"export is no whole export .*{name}.*: name the directory <version>"):
        make(tmp_path, export=export)


def test_refuses_another_encoder(tmp_path, monkeypatch):
    """An encoder that reads the bundle's IDs as the export's gives other user vectors than golden.jsonl."""
    monkeypatch.setattr(build, "translated", lambda encoder, table: encoder)
    with pytest.raises(SystemExit, match="user vector differs from that of golden.jsonl by"):
        make(tmp_path)


def test_refuses_a_ranker_that_learned_on_other_vectors(bundle, tmp_path):
    als, d, out = make(tmp_path, export=None), str(bundle.parent.parent), str(tmp_path / "out")
    with pytest.raises(SystemExit, match="learned on the vectors of ALS, and these are of 230ef81d47fc"):
        build.main(d, out, "onnx", False, "Shop", ranker_from=str(als), vectors_from=str(EXPORT))
    with pytest.raises(SystemExit, match="learned on the vectors of 230ef81d47fc, and these are of ALS"):
        build.main(d, out, "onnx", False, "Shop", ranker_from=str(bundle))
    build.main(d, out, "onnx", False, "Shop", ranker_from=str(bundle), vectors_from=str(EXPORT))
