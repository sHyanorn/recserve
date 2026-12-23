import contextlib
import gzip
import hashlib
import json
import pathlib
import subprocess
import sys
import tarfile
import threading
import zipfile

import build
import fresh
import numpy as np
import onnx
import pytest
from onnx import TensorProto, helper, numpy_helper

import shops
import shops_bundle
import shops_gorse
import shops_systems
import shops_train
import test_build

HERE = pathlib.Path(__file__).parent
CUT = shops.ms("2020-01-04")
END = CUT + shops.DAYS * shops.DAY
HOUR = 3_600_000


def test_rees46(tmp_path):
    """The purchases with a customer and a time, month by month."""
    head = "event_time,event_type,product_id,user_id\n"
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.writestr("2020-Jan.csv", head + "2020-01-01 00:00:01 UTC,purchase,p1,u1\n2020-01-01 00:00:01 UTC,view,p2,u1\n")
        z.writestr("2019-Dec.csv", head + "2019-12-31 23:00:00 UTC,purchase,p3,u2\n2019-12-31 23:00:00 UTC,purchase,p3,\n")
    with zipfile.ZipFile(tmp_path / "b.zip", "w") as z:
        z.writestr("kz.csv", "event_time,product_id,user_id\n1970-01-01 00:33:40 UTC,p1,u1\n2020-04-24 11:50:39 UTC,p2,u1\n")
    assert list(shops.rees46(tmp_path / "a.zip")) == [("u2", "p3", 1577833200000), ("u1", "p1", 1577836801000)]
    assert list(shops.rees46(tmp_path / "b.zip")) == [("u1", "p2", 1587729039000)]


ROWS = [("a", "shirt", CUT - 9 * shops.DAY), ("a", "tie", CUT - 9 * shops.DAY), ("a", "belt", CUT - 9 * shops.DAY), ("a", "shirt", CUT - HOUR),
        ("b", "shirt", CUT - 20 * shops.DAY), ("b", "hat", CUT - 1),
        ("a", "shirt", CUT), ("a", "hat", CUT + HOUR), ("b", "tie", END - 1), ("c", "hat", CUT + 1), ("c", "scarf", CUT + 1), ("b", "belt", END)]


def test_inputs_and_outcomes():
    """The cut's own moment belongs to the outcomes and the end's to neither.
    A seed gives the lines of one moment another order and the items other
    IDs, the same in both parts; order 0 changes nothing."""
    assert shops.inputs(ROWS, CUT, 0) == sorted(ROWS[:6], key=lambda r: r[2])
    assert shops.outcomes(ROWS, CUT, END, 0) == sorted([*ROWS[6:10], ("c", "new-scarf", CUT + 1)])
    drawn = [shops.inputs(ROWS, CUT, n) for n in range(1, 9)]
    assert drawn[0] == shops.inputs(ROWS, CUT, 1)
    basket = {tuple(back[i] for u, i, t in rows if t == CUT - 9 * shops.DAY)
              for n, rows in enumerate(drawn, 1) for back in [{v: k for k, v in shops.codes(ROWS[:6], n).items()}]}
    assert len(basket) > 1 and all(sorted(b) == ["belt", "shirt", "tie"] for b in basket)
    code = shops.codes(ROWS[:6], 1)
    assert sorted(code) == ["belt", "hat", "shirt", "tie"] and sorted(code.values()) == [f"i{n:06d}" for n in range(4)]
    assert ("a", code["hat"], CUT + HOUR) in shops.outcomes(ROWS, CUT, END, 1) and ("c", "new-scarf", CUT + 1) in shops.outcomes(ROWS, CUT, END, 1)


@pytest.fixture
def work(tmp_path, monkeypatch):
    """A directory with one shop of ROWS, whose download is there."""
    shop = shops.Shop("", "toy.zip", hashlib.sha256(b"toy").hexdigest(), lambda path: iter(ROWS), "2020-01-04", "2020-02-01")
    monkeypatch.setattr(shops, "SHOPS", {"toy": shop})
    monkeypatch.setattr(shops, "LOG", tmp_path / "test-reads.log")
    (tmp_path / "toy").mkdir()
    (tmp_path / "toy/toy.zip").write_bytes(b"toy")
    return tmp_path


def prepared(work):
    at = shops.prepare(work, "toy", "valid", 0)
    shops.reveal(work, at)
    return at


def test_prepare(work):
    """The systems are given the lines before the cut and the customers who
    buy after it, of whom only those known are asked for by name."""
    at = prepared(work)
    x = shops.given(at)
    assert x.cut == CUT and x.orders == sorted(ROWS[:6], key=lambda r: r[2]) and x.asked == ["a", "b"]
    assert (at / "asked.txt").read_text() == "a\nb\nc\n"


@pytest.mark.parametrize("fault", [
    lambda rows, cut, order: [r for r in rows if r[2] <= cut],  # the cut's moment is let in
    lambda rows, cut, order: rows,  # nothing is cut off
    lambda rows, cut, order: [r for r in rows if r[2] < cut] + [("a", "hat", cut + HOUR)],  # one order from after it
])
def test_a_fault_in_the_split_is_caught(work, monkeypatch, fault):
    """A split that lets a line of the cut or later through ends the run
    before a system is given anything. The reader stops at the cut too, so it
    is opened here."""
    lines = shops.lines
    monkeypatch.setattr(shops, "lines", lambda work, name, until: lines(work, name, END + 1))
    monkeypatch.setattr(shops, "inputs", fault)
    with pytest.raises(SystemExit, match="not before the cut"):
        shops.prepare(work, "toy", "valid", 0)
    assert not list(work.glob("toy/valid-0/*"))


def test_a_line_put_in_later_is_caught(work):
    """A line after the cut in orders.csv is caught by the file's hash, and
    without the hash by its time; an outcome from before the cut by its."""
    at = prepared(work)
    with open(at / "orders.csv", "a") as f:
        f.write(f"a,hat,{CUT}\n")
    with pytest.raises(SystemExit, match="is not what prepare wrote"):
        shops.given(at)
    period = json.loads((at / "period.json").read_text())
    (at / "period.json").write_text(json.dumps(period | {"orders": shops.sha256(at / "orders.csv")}))
    with pytest.raises(SystemExit, match="1 of the order lines given to the systems are not before the cut"):
        shops.given(at)
    with pytest.raises(SystemExit, match="1 of the lines counted as bought"):
        shops.check([], [("a", "hat", CUT - 1)], CUT, END)


def test_an_item_from_after_the_cut_is_caught(work):
    """No answer may name an item that nobody had bought before the cut."""
    x = shops.given(prepared(work))
    good = {"a": ["hat"], "b": ["tie", "belt"], shops.STRANGER: []}
    shops.valid_answers(x, good)
    for bad in (["scarf"], ["hat", "hat"], [f"{n}" for n in range(11)]):
        with pytest.raises(SystemExit):
            shops.valid_answers(x, good | {"a": bad})


def test_the_test_period_stays_closed(work):
    """Its inputs may be prepared, the training of a model needs them; who
    bought in it and what is written by the command test alone."""
    at = shops.prepare(work, "toy", "test", 0)
    assert {p.name for p in at.iterdir()} == {"answers", "orders.csv", "period.json"}
    assert max(t for _, _, t in shops.read(at / "orders.csv")) < shops.ms("2020-02-01")
    with pytest.raises(SystemExit, match="stays closed"):
        shops.reveal(work, at)
    shops.LOG.write_text("2020-01-01T00:00:00Z abc opened toy\n")
    shops.reveal(work, at)
    assert (at / "asked.txt").read_text() == "b\n"


def test_gate(tmp_path, monkeypatch):
    """The commit given must hold the registered files as they are, be on a
    branch of origin, and no test read may have been scored."""
    def git(*args):
        return subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout.strip()
    root = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "--bare", tmp_path / "origin"], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", root], check=True)
    protocol, chosen, program = (root / p for p in ("docs/registration/shop-comparison.md", "bench-results/shops/chosen.json", "tools/bundle/shops.py"))
    for p in (protocol, chosen, program):
        p.parent.mkdir(parents=True)
        p.write_text("as registered\n")
    monkeypatch.setattr(shops, "ROOT", root)
    monkeypatch.setattr(shops, "LOG", tmp_path / "test-reads.log")
    git("add", ".")
    git("commit", "-qm", "a")
    git("remote", "add", "origin", str(tmp_path / "origin"))
    commit = git("rev-parse", "HEAD")
    with pytest.raises(SystemExit, match="has not been pushed"):
        shops.gate(commit)
    git("push", "-q", "origin", "main")
    assert shops.gate(commit[:12]) == commit
    for path in (protocol, chosen, program):
        path.write_text("changed\n")
        with pytest.raises(SystemExit, match="not as in"):
            shops.gate(commit)
        git("commit", "-qam", "b")
        with pytest.raises(SystemExit, match="not as in"):
            shops.gate(commit)
        git("reset", "-q", "--hard", commit)
    (root / "tools/bundle/other.py").write_text("")
    with pytest.raises(SystemExit, match="not committed"):
        shops.gate(commit)
    (root / "tools/bundle/other.py").unlink()
    shops.LOG.write_text(f"2020-01-01T00:00:00Z {commit} opened toy\n")
    assert shops.gate(commit) == commit
    shops.LOG.write_text(f"2020-01-01T00:00:00Z {commit} scored\n")
    with pytest.raises(SystemExit, match="has been read"):
        shops.gate(commit)

    # Another copy of the repository read the period and pushed its log, on any branch; this one knows nothing of it.
    shops.LOG.unlink()
    assert shops.gate(commit) == commit
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", tmp_path / "origin", other], check=True)
    monkeypatch.setattr(shops, "ROOT", other)
    monkeypatch.setattr(shops, "LOG", other / shops.READS)
    for key, value in (("user.name", "t"), ("user.email", "t@example.com")):
        shops.git("config", key, value)
    shops.git("switch", "-q", "-c", "elsewhere")
    (other / "unrelated").write_text("")
    shops.git("add", "unrelated")
    shops.log("opened toy", commit)
    shops.log("scored", commit)
    shops.publish()
    shops.publish()  # nothing new to say
    assert shops.git("show", "--name-only", "--format=", "origin/elsewhere") == shops.READS
    monkeypatch.setattr(shops, "ROOT", root)
    monkeypatch.setattr(shops, "LOG", root / shops.READS)
    with pytest.raises(SystemExit, match="has been read: bench-results/shops/test-reads.log on refs/remotes/origin/elsewhere"):
        shops.gate(commit)


def test_hits(work):
    """Right is an item bought in the period and never before; bought again
    counts only where that is asked for. A customer has several orders by
    their moments, not their lines."""
    o = shops.outcome(prepared(work))
    assert o.users == ["a", "b", "c"] and o.group.tolist() == [2, 2, 0]
    answers = {"a": ["shirt", "hat", "tie"], "b": ["tie", "shirt"], shops.STRANGER: ["hat", "belt"]}
    assert shops.hits(o, answers).tolist() == [1, 1, 1]
    assert shops.hits(o, answers, again=True).tolist() == [2, 1, 1]


def test_scored_and_contrast(work):
    """The hits are averaged over the seeds before the customers are drawn."""
    at = prepared(work)
    for seed, a in ((1, ["hat"]), (2, ["shirt"])):
        shops.answer_file(at, "x", 4, seed, False).write_text(json.dumps(
            {"system": "x", "setting": 4, "seed": seed, "again": False, "answers": {"a": a, "b": ["tie"], shops.STRANGER: []}}))
    mean, seeds = shops.scored(at, shops.outcome(at))["x", 4]
    assert mean.tolist() == [0.5, 1, 0] and seeds[2].tolist() == [0, 1, 0]
    assert "| x | 4 | 0.7500 (0.5000 to 1.0000) |" in shops.table(at) and "| 1: 1.0000, 2: 0.5000 |" in shops.table(at)
    a, b = np.array([2.0, 0, 1, 1] * 50), np.array([1.0, 0, 1, 0] * 50)
    c = shops.contrast(a, b)
    assert c["difference"] == 0.5 and c["ratio"] == 2 and 1.7 < c["ratio_95"][0] < 2 < c["ratio_95"][1] < 2.5
    assert 0.4 < c["difference_95"][0] < 0.5 < c["difference_95"][1] < 0.6


def test_best_setting():
    """The first of equals, by the group's customers and seed 1 alone."""
    def row(*hits, other=9.0):
        return np.zeros(3), {1: np.array([*hits, other]), 2: np.array([5.0, 5.0, 5.0])}
    rows = {("a", 1): row(1, 0), ("a", 2): row(1, 1), ("a", 3): row(2, 0), ("b", 1): row(0, 0, other=0.0), ("b", 2): row(0, 0)}
    assert shops.best_setting(rows, np.array([True, True, False])) == {"a": 2, "b": 1}


@pytest.fixture
def one_read(work, monkeypatch):
    """The command test on the toy shop with systems that answer at once.
    Gorse's leaves the answers of a setting that was not chosen."""
    monkeypatch.setattr(shops, "RESAMPLES", 100)
    monkeypatch.setattr(shops, "gate", lambda commit: commit)
    monkeypatch.setattr(shops, "split_files", lambda at: at)
    monkeypatch.setattr(shops.subprocess, "run", lambda args, **_: subprocess.CompletedProcess(args, 0, stdout=""))
    monkeypatch.setattr(shops, "CHOSEN", work / "chosen.json")
    monkeypatch.setattr(shops_bundle, "suits", lambda slot, data: None)
    shops.CHOSEN.write_text(json.dumps({"toy": {"sequence": 5, "recserve": 3, "gorse": 2}}))
    ran, pushed = [], []
    monkeypatch.setattr(shops, "publish", lambda: pushed.append(shops.LOG.read_text().count("scored")))

    def system(name):
        def answers(x, setting, seed, slots, again):
            ran.append((name, setting, seed, again))
            items = shops_systems.best_sellers(x)
            return {n: {u: items[: 3 if name == "sequence" else 2] for u in [*x.asked, shops.STRANGER]}
                    for n in ((1, 2, 3, 4) if name == "gorse" else (setting,))}
        return answers
    names = ("sequence", "recserve", "gorse")
    monkeypatch.setattr(shops_systems, "SYSTEMS", {n: system(n) for n in names})
    monkeypatch.setattr(shops_systems, "SETTINGS", dict.fromkeys(names, 6))
    monkeypatch.setattr(shops, "made_by", lambda at, system, export: "x")
    return lambda: shops.test(work, work / "out.md", "abc", work / "slots"), ran, pushed


def test_test(work, one_read):
    """It opens every shop, runs each system on its chosen setting, the
    drawn ones with every seed, and recserve as README.md has it, and scores
    these rows alone."""
    read, ran, pushed = one_read
    read()
    assert sorted(ran) == sorted([("gorse", 2, 1, a) for a in (False, True)] + [("recserve", 1, s, False) for s in shops.SEEDS]
                                 + [(n, k, s, a) for n, k in (("sequence", 5), ("recserve", 3)) for s in shops.SEEDS for a in (False, True)])
    assert [line.split(maxsplit=1)[1] for line in shops.LOG.read_text().splitlines()] == ["abc opened toy", "abc scored"]
    assert pushed == [0, 1]
    text = (work / "out.md").read_text()
    assert "| sequence 5 | recserve 3 | several orders |" in text and "The registered rule says: undecided." in text
    assert "| gorse | 2 |" in text and "| recserve | 1 |" in text
    assert not any(f"gorse {n} |" in text or f"| gorse | {n} |" in text for n in (1, 3, 4))


def test_a_stop_before_the_tables_are_there_leaves_the_period_unread(work, one_read, monkeypatch):
    """The same command then goes on, without running a system again."""
    read, ran, pushed = one_read
    table = shops.table
    monkeypatch.setattr(shops, "table", lambda *a, **k: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        read()
    assert "scored" not in shops.LOG.read_text() and not (work / "out.md").exists()
    monkeypatch.setattr(shops, "table", table)
    runs = len(ran)
    read()
    assert len(ran) == runs and (work / "out.md").exists() and pushed == [0, 1]


def test_no_figure_is_shown_before_the_log_is_on_origin(work, one_read, monkeypatch):
    """If the push fails there is no table; the same command pushes and
    shows it, and reads nothing again."""
    read, ran, pushed = one_read
    publish = shops.publish

    def refuse():
        if "scored" in shops.LOG.read_text():
            raise subprocess.CalledProcessError(1, "git push")
    monkeypatch.setattr(shops, "publish", refuse)
    with pytest.raises(subprocess.CalledProcessError):
        read()
    assert not (work / "out.md").exists()
    monkeypatch.setattr(shops, "publish", publish)
    monkeypatch.setattr(shops, "gate", lambda commit: 1 / 0)
    monkeypatch.setattr(shops, "report", lambda *a: 1 / 0)
    read()
    assert "The registered rule says" in (work / "out.md").read_text() and pushed == [1]


def test_the_period_stays_closed_without_every_export(work, one_read, monkeypatch):
    """Missing or wrong exports, and a system without a chosen setting, end
    the command before the log says opened."""
    read, ran, _ = one_read
    monkeypatch.setattr(shops_bundle, "suits", lambda slot, data: sys.exit(f"no export in {slot}") if slot.name == "5.3" else None)
    with pytest.raises(SystemExit, match="no export in .*slots/toy/test/5.3"):
        read()
    monkeypatch.setattr(shops_bundle, "suits", lambda slot, data: None)
    shops.CHOSEN.write_text(json.dumps({"toy": {"recserve": 3, "gorse": 2}}))
    with pytest.raises(SystemExit, match="no setting of sequence for toy"):
        read()
    assert not ran and not shops.LOG.exists()


def test_choose_wants_every_setting(work, monkeypatch):
    monkeypatch.setattr(shops_systems, "SETTINGS", {"a": 2, "b": 1})
    at = shops.prepare(work, "toy", "valid", 1)
    shops.reveal(work, at)

    def answered(system, setting, seed=1):
        shops.answer_file(at, system, setting, seed, False).write_text(json.dumps(
            {"system": system, "setting": setting, "seed": seed, "again": False, "answers": {"a": [], "b": [], shops.STRANGER: []}}))
    answered("a", 1)
    answered("a", 2, seed=2)
    with pytest.raises(SystemExit, match="toy: no answers with seed 1 of a 2, b 1"):
        shops.choose(work)
    answered("a", 2)
    with pytest.raises(SystemExit, match="seed 1 of b 1"):
        shops.choose(work)
    assert shops.choose(work, ["b"]) == {"toy": {"a": 1}}


def test_run_stops_at_answers_of_another_program(work, monkeypatch):
    """Answers stay while the orders and the program that made them do."""
    at = prepared(work)
    monkeypatch.setattr(shops, "git", lambda *a: "abc")
    shops.run(at, "best")
    there = shops.answer_file(at, "best", 1, 1, False)
    before = there.read_text()
    shops.run(at, "best")
    assert there.read_text() == before
    program = work / "program"
    program.mkdir()
    (program / "shops_systems.py").write_text((HERE / "shops_systems.py").read_text() + "# changed\n")
    monkeypatch.setattr(shops, "HERE", program)
    with pytest.raises(SystemExit, match="another version of the program"):
        shops.run(at, "best")


def test_verdict():
    def c(low, ratio, high):
        return {"ratio": ratio, "ratio_95": [low, high]}
    even, better, worse, unclear = c(0.95, 1.0, 1.05), c(1.05, 1.2, 1.4), c(0.7, 0.8, 0.9), c(0.9, 1.1, 1.3)

    def of(several, one=(even, even, even)):
        return shops.verdict({n: {2: s, 1: o} for n, (s, o) in enumerate(zip(several, one))})
    assert of((better, better, unclear)) == "recommend"
    assert of((better, better, worse)) == "undecided"
    assert of((better, better, better), (even, worse, even)) == "undecided"
    assert of((better, c(1.01, 1.09, 1.2), unclear)) == "undecided"  # above, and not by enough
    assert of((even, worse, better)) == "keep"
    assert of((better, even, unclear)) == "undecided"


def shop_orders(customers=40, items=30, days=100):
    """Order lines of customers who each buy two items a visit from a range
    of their own, a visit every few days before the cut."""
    rng = np.random.default_rng(1)
    rows = []
    for u in range(customers):
        for t in np.sort(rng.integers(1, days * 24, 12)):
            rows += [(f"u{u}", f"s{(u % 3) * 10 + n:02d}", CUT - int(t) * HOUR) for n in rng.choice(10, 2, replace=False)]
    return sorted(set(rows), key=lambda r: r[2])


@pytest.fixture
def x(tmp_path):
    orders = shop_orders()
    shops.write(tmp_path / "orders.csv", orders)
    return shops.Input(tmp_path, CUT, orders, [f"u{n}" for n in range(12)])


def test_best_sellers(x):
    """By customers in the 14 days before the cut, not by lines."""
    orders = [("a", "x", CUT - 1), ("a", "x", CUT - 2), ("a", "x", CUT - 3), ("a", "z", CUT - 14 * shops.DAY), ("b", "z", CUT - 5),
              ("b", "y", CUT - 14 * shops.DAY - 1), ("c", "y", CUT - 1)]
    x = x._replace(orders=orders, asked=["a", "c"])
    assert shops_systems.best_sellers(x) == ["z", "x", "y"]
    assert shops_systems.best(x, 1, 1, None, False)[1] == {"a": ["y"], "c": ["z", "x"], shops.STRANGER: ["z", "x", "y"]}
    assert shops_systems.best(x, 1, 1, None, True)[1]["a"] == ["z", "x", "y"]


@pytest.mark.parametrize("system", ["bm25", "als"])
def test_implicit(x, system):
    """Every setting gives ten items, none that the customer had, those of
    their own range first where it has any left; with again, bought ones."""
    had = shops_systems.had(x)
    for setting in getattr(shops_systems, system.upper()):
        answers = shops_systems.SYSTEMS[system](x, setting, 1, None, False)[setting]
        shops.valid_answers(x, answers)
        assert all(len(answers[u]) == shops.K and not had[u] & set(answers[u]) for u in x.asked)
        again = shops_systems.SYSTEMS[system](x, setting, 1, None, True)[setting]
        assert all(len(had[u] & set(again[u])) >= 5 for u in x.asked)


def test_als_weights_as_the_tutorial(x, monkeypatch):
    """implicit's tutorial weights a matrix of items by customers and turns
    it round for the fit; BM25 of the turned matrix is another one."""
    import implicit
    from implicit.nearest_neighbours import bm25_weight

    fitted = []
    monkeypatch.setattr(implicit.cpu.als.AlternatingLeastSquares, "fit", lambda self, m, **_: fitted.append(m) or 1 / 0)
    for setting in (2, 1, 6):
        with pytest.raises(ZeroDivisionError):
            shops_systems.als(x, setting, 1, None, False)
    counts = fitted[0]
    want = bm25_weight(counts.T, K1=100, B=0.8).T.toarray()
    assert not np.allclose(want, bm25_weight(counts, K1=100, B=0.8).toarray())
    assert all(np.allclose(m.toarray(), want) for m in fitted[1:])


def position_encoder(vecs, length):
    """An encoder whose output depends on where in its padded input each item
    stands, as a sequence model's does: the sum of the items' vectors, each
    times its place from the left."""
    nodes = [helper.make_node("Gather", ["items", "item_seq"], ["emb"], axis=0),
             helper.make_node("Mul", ["emb", "place"], ["weighted"]),
             helper.make_node("ReduceSum", ["weighted", "axis"], ["user_emb"], keepdims=0)]
    init = [numpy_helper.from_array(vecs, "items"), numpy_helper.from_array(np.arange(1, length + 1, dtype=np.float32)[None, :, None], "place"),
            numpy_helper.from_array(np.array([1]), "axis")]
    return build.model(helper.make_graph(nodes, "g", [helper.make_tensor_value_info("item_seq", TensorProto.INT64, [1, length])],
                                         [helper.make_tensor_value_info("user_emb", TensorProto.FLOAT, [1, vecs.shape[1]])], init))


def test_translated():
    """Items that the export does not know leave no gap in what its encoder
    reads, wherever they stand."""
    vecs = np.random.default_rng(1).normal(size=(5, 3)).astype(np.float32)
    vecs[0] = 0
    enc = position_encoder(vecs, 6)
    table = np.array([0, 3, 0, 1, 4, 0, 2])
    length, graph = shops_bundle.translated(enc, table)
    onnx.checker.check_model(graph, full_check=True)
    sess, own = build.session(graph.SerializeToString()), build.session(enc.SerializeToString())
    for history in ([1, 2, 3], [2, 5], [6, 5, 4, 2, 1, 3], [3], [4, 4, 5, 1]):
        known = [int(table[i]) for i in history if table[i]]
        assert np.array_equal(build.encode(sess, history, length), build.encode(own, known, length))


def test_retained():
    """A history holds the events of one time by event ID, as the gateway
    reads them, and is build.retained's otherwise."""
    rows = [("u", i, CUT) for i in "abcdef"] + [("u", "a", CUT - 5), ("u", "b", CUT - 9), ("v", "c", CUT)]
    ix = {i: n for n, i in enumerate("abcdef", 1)}
    history, by_item = shops_bundle.retained(rows, ix, 8), build.retained(rows, ix, 8)
    want = [ix[i] for i in sorted("abcdef", key=lambda i: fresh.event_id("u", i, CUT))]
    assert history("u", CUT + 1) == [1, *want] != by_item("u", CUT + 1)
    assert history("u", CUT) == by_item("u", CUT) == [1] and history("u", CUT + 9) == [] == history("w", CUT)


def exported(slot, data, items=None, vecs=None):
    """An export of the train file in data, as seqrec export-model writes
    it, with ones for vectors, or vecs, and an encoder that gives every
    customer a vector of positive numbers."""
    rows = build.read_split(data, "train", "Shop")
    items = items or sorted({i for _, i, _ in rows})
    slot.mkdir()
    (slot / "items.ids").write_text("".join(i + "\n" for i in items))
    np.save(slot / "items.npy", np.ones((len(items) + 1, 2), np.float32) if vecs is None else vecs)
    onnx.save(position_encoder(np.ones((len(items) + 1, 2), np.float32), 50), slot / "user_encoder.onnx")
    (slot / "manifest.json").write_text(json.dumps({"train_cutoff_ts": max(t for _, _, t in rows), "max_seq_len": 50}))
    histories = {}
    for u, i, t in sorted(rows, key=lambda r: (r[2], fresh.event_id(*r))):
        histories.setdefault(u, []).append(i)
    (slot / "golden.jsonl").write_text("".join(json.dumps({"history_raw": [i for i in h if i in items]}) + "\n" for h in list(histories.values())[:20]))
    return slot


def test_an_export_of_other_data_is_refused(tmp_path):
    """One of the validation period put where the test period's belongs has
    an earlier cut-off; one of the same period with the items' IDs drawn anew
    has the same, and histories that no customer has; one that has seen the
    ranker's labels has a later one."""
    period, other, redrawn = (tmp_path / n for n in ("test", "valid", "redrawn"))
    for d in (period, other, redrawn):
        d.mkdir()
        test_build.write_own(d, 25, 30)
    for d, change in ((other, lambda u, i, t: (u, i, t - 28 * shops.DAY)), (redrawn, lambda u, i, t: (u, f"sku-{(int(i[4:]) + 7) % 30:02d}", t))):
        rows = [change(*r) for r in build.read_split(d, "train", "Shop")]
        with gzip.open(d / "Shop.train.csv.gz", "wt") as f:
            f.write("user_id,parent_asin,rating,timestamp\n" + "".join(f"{u},{i},1,{t}\n" for u, i, t in rows))
    shops_bundle.suits(exported(tmp_path / "a", period), period)
    items = sorted({i for _, i, _ in build.read_split(period, "train", "Shop")})
    shops_bundle.suits(exported(tmp_path / "b", period, items[:20]), period)  # the model leaves rare items out
    with pytest.raises(SystemExit, match="the oldest file ends at"):
        shops_bundle.suits(exported(tmp_path / "c", other), period)
    with pytest.raises(SystemExit, match="golden histories are no customer's"):
        shops_bundle.suits(exported(tmp_path / "d", redrawn), period)
    late = exported(tmp_path / "e", period)
    (late / "manifest.json").write_text(json.dumps({"train_cutoff_ts": build.read_split(period, "valid", "Shop")[0][2]}))
    with pytest.raises(SystemExit, match="the oldest file ends at"):
        shops_bundle.suits(late, period)
    with pytest.raises(SystemExit, match="no export in .*none: items.ids"):
        shops_bundle.suits(tmp_path / "none", period)


def test_bundle(tmp_path):
    """With README.md's settings the bundle is build.py's own to the byte,
    and an export that holds ALS's vectors and its encoder gives a bundle
    with the same vectors, counts and ranker; an export that has seen the
    ranker's labels is refused."""
    test_build.write_own(tmp_path, 25, 30)

    def built(out, *args):
        done = subprocess.run([sys.executable, HERE / "shops_bundle.py", tmp_path, tmp_path / out, *map(str, args)], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True)
        assert not done.returncode, done.stderr
        return tmp_path / out / done.stdout.split()[-1]
    readme = subprocess.run([sys.executable, HERE / "build.py", tmp_path, tmp_path / "readme", "--category", "Shop", "--encoder", "onnx", "--ranker",
                             "--stream", "14", "--recency", "--retention", "365"], check=True, stdout=subprocess.PIPE, text=True).stdout.split()[-1]
    als = json.dumps(shops_systems.RECSERVE[1])
    own = built("a", "--als", als)
    assert own.name == readme
    assert built("b", "--als", als, "--seed", 2).name != readme

    items = (own / "items.ids").read_text().split("\n")[:-1]
    vecs = np.load(own / "items.npy")
    known = [n for n in range(1, len(vecs)) if vecs[n].any()]
    slot = exported(tmp_path / "slot", tmp_path, [items[n - 1] for n in known[::-1]])  # in an order of its own
    table = np.concatenate([vecs[:1], vecs[known[::-1]]])
    np.save(slot / "items.npy", table)
    graph = build.fold_in_encoder(table, build.fold_in_matrix(vecs, 0.05))
    graph.graph.input[0].type.tensor_type.shape.dim[1].dim_value = 50
    onnx.save(graph, slot / "user_encoder.onnx")
    got = built("c", "--als", '{"export": "slot", "regularization": 0}', "--slot", slot)
    for name in ("items.npy", "items.ids", "cooc_ids.npy", "popular.npy", "first_ts.npy"):
        assert (got / name).read_bytes() == (own / name).read_bytes(), name
    a, b = ([json.loads(line)["user_emb"] for line in (d / "golden.jsonl").read_text().splitlines()] for d in (own, got))
    assert a == b
    # The weight of vector_score is left out: on these few events the score is rounding alone.
    a, b = (json.loads((d / "manifest.json").read_text())["build"]["ranker"]["weights"][1:] for d in (own, got))
    assert np.allclose(a, b, rtol=0.01)

    (slot / "manifest.json").write_text(json.dumps({"train_cutoff_ts": min(ts for _, _, ts in build.read_split(tmp_path, "valid", "Shop"))}))
    with pytest.raises(AssertionError, match="the oldest file ends at"):
        built("d", "--als", "{}", "--slot", slot)


def few_liked(data, slot):
    """An export that knows 20 of the 30 items and gives four of them a
    score above 0."""
    items = sorted({i for _, i, _ in build.read_split(data, "train", "Shop")})[:20]
    vecs = np.full((21, 2), -1, np.float32)
    vecs[[3, 8, 11, 17]] = 1
    return exported(slot, data, items, vecs)


def test_a_customer_with_few_items_above_0(tmp_path):
    """The service checks a golden top 10 over every item, one without a
    vector scoring 0, above those with a score below it. verify.py does the
    same and must take the bundle."""
    test_build.write_own(tmp_path, 25, 30)
    slot = few_liked(tmp_path, tmp_path / "slot")
    done = subprocess.run([sys.executable, HERE / "shops_bundle.py", tmp_path, tmp_path / "out", "--als", '{"regularization": 0}', "--slot", slot],
                          stdout=subprocess.PIPE, check=True, text=True)
    bundle = tmp_path / "out" / done.stdout.split()[-1]
    zero = set(np.flatnonzero(~np.load(bundle / "items.npy").any(axis=1)).tolist()) - {0}
    golden = [json.loads(line)["top10"] for line in (bundle / "golden.jsonl").read_text().splitlines()]
    assert len(zero) == 10 and all(3 <= len(zero & set(top)) for top in golden)
    checked = subprocess.run([sys.executable, HERE / "verify.py", bundle], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert not checked.returncode, checked.stderr


@pytest.mark.parametrize("setting", [1, 5])
def test_gorse_starts_its_lists_anew_once_all_data_are_in(tmp_path, monkeypatch, setting):
    """Gorse runs its pipeline while the data go in, and a list of
    neighbours that is there is not made again for days, so every pipeline
    deletes the lists between loading and the start that is asked."""
    happened = []

    @contextlib.contextmanager
    def served(state):
        (state / "gorse.log").write_text("")
        happened.append("start")
        yield None, state / "gorse.log"
        happened.append("stop")
    monkeypatch.setenv("GORSE", str(tmp_path))
    monkeypatch.setenv("GORSE_POSTGRES", "postgres://nowhere")
    (tmp_path / "config").mkdir()
    (tmp_path / "config/config.toml").write_text("")
    monkeypatch.setattr(shops_gorse, "TEMPLATE", hashlib.sha256(b"").hexdigest())
    monkeypatch.setattr(shops_gorse, "configuration", lambda *a: "")
    monkeypatch.setattr(shops_gorse, "served", served)
    monkeypatch.setattr(shops_gorse, "load", lambda *a: happened.append("load"))
    monkeypatch.setattr(shops_gorse, "call", lambda *a: None)
    monkeypatch.setattr(shops_gorse, "wait", lambda *a: 0)
    monkeypatch.setattr(shops_gorse, "psql", lambda url, statement: happened.append("delete") if statement.startswith("TRUNCATE documents") else None)
    monkeypatch.setattr(shops_gorse, "asked", lambda *a: happened.append("ask"))
    shops_gorse.gorse(shops.Input(tmp_path, CUT, [], []), setting, 1, 10)
    assert happened == ["start", "load", "stop", "delete", "start", *(["delete"] if setting == 1 else []), "ask", "stop"]


def test_gorse_configuration():
    template = '[a]\n\n# x\nkey = "old"  # why\nn = 1\n\n[[b.c]]\n\nkey = "old"\n\n[[b.d]]\n\nscript = """\nif [x]\n"""\n\n[e]\nkey = 2\n'
    assert shops_gorse.edited(template, [("b.c", "key", ["new"]), ("a", "n", 4), ("e", "key", False)]) == (
        '[a]\n\n# x\nkey = "old"  # why\nn = 4\n\n[[b.c]]\n\nkey = ["new"]\n\n[[b.d]]\n\nscript = """\nif [x]\n"""\n\n[e]\nkey = false\n')
    assert shops_gorse.without(template, "[[b.d]]") == '[a]\n\n# x\nkey = "old"  # why\nn = 1\n\n[[b.c]]\n\nkey = "old"\n\n[e]\nkey = 2\n'
    with pytest.raises(SystemExit, match="has no"):
        shops_gorse.edited(template, [("a", "other", 1)])
    settings = [n for s in shops_gorse.PIPELINES.values() for n in s]
    assert sorted(settings) == [1, 2, 3, 4, 5, 6] == sorted(shops_systems.RECSERVE) == sorted(shops_systems.BM25) == sorted(shops_systems.ALS)


def test_trainings():
    """Six settings for the choice, each once, and what follows it: two
    other orders of lines and three seeds of the test period."""
    assert tuple(shops.SHOPS) == shops_train.SHOPS
    assert sorted(shops_train.SETTINGS) == [1, 2, 3, 4, 5, 6] and len(set(shops_train.SETTINGS.values())) == 6
    assert len(shops_train.SETTINGS) == shops_systems.SETTINGS["sequence"]
    assert shops_train.trainings("uci", "valid", None) == [("valid", 1, n, 1) for n in range(1, 7)]
    assert shops_train.trainings("uci", "rest", {"uci": {"sequence": 4}}) == [
        ("valid", 2, 4, 1), ("valid", 0, 4, 1), ("test", 1, 4, 1), ("test", 1, 4, 2), ("test", 1, 4, 3)]


def test_run_goes_on_after_a_stop(tmp_path, monkeypatch, capsys):
    """A training that failed is tried again by the same command, one whose
    export is there is not, and the tar holds them all where the slots are
    looked for."""
    seqrec = tmp_path / "seqrec.py"
    seqrec.write_text("""
import pathlib, sys
calls, own = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[sys.argv.index("--dir") + 1])
with open(calls, "a") as f:
    f.write(f"{sys.argv[2]} {own.name}\\n")
if sys.argv[2] == "export-model":
    if own.name == "toy-test-3.2" and calls.read_text().count("export-model toy-test-3.2") == 1:
        sys.exit("out of memory")
    (own / "export/abc").mkdir(parents=True)
    (own / "export/abc/manifest.json").write_text("{}")
""")
    jobs = [{"data": "data/toy.csv", "arm": "sasrec-ce", "settings": "steam", "core": 2, "seed": seed, "max_epochs": None, "export": f"toy/test/3.{seed}"}
            for seed in (1, 2)]
    (tmp_path / "jobs.json").write_text(json.dumps(jobs))
    with tarfile.open(tmp_path / "p.tar", "w:gz") as tar:
        tar.add(tmp_path / "jobs.json", "jobs.json")

    def ready(at):
        (at / "seqrec-lab").mkdir(exist_ok=True)
        return [sys.executable, str(seqrec), str(tmp_path / "calls")]
    monkeypatch.setattr(shops_train, "ready", ready)
    with pytest.raises(SystemExit, match="1 of 2 trainings failed"):
        shops_train.run(tmp_path / "p.tar", 1)
    assert not (tmp_path / "p.exports.tar").exists()
    shops_train.run(tmp_path / "p.tar", 1)
    assert capsys.readouterr().out.splitlines()[-1] == "all 2 trainings done"
    assert (tmp_path / "calls").read_text().splitlines() == [
        f"{c} toy-test-3.{seed}" for seed in (1, 2, 2) for c in ("compare", "export-model")]
    shops_train.unpack(tmp_path / "p.exports.tar", tmp_path / "slots")
    assert sorted(p.relative_to(tmp_path / "slots").as_posix() for p in tmp_path.glob("slots/*/*/*/*")) == [
        f"toy/test/3.{seed}/{name}" for seed in (1, 2) for name in ("manifest.json", "training.json")]


def test_the_machine_trains_while_the_last_shop_is_scored(tmp_path, monkeypatch):
    """A shop's second pack comes after its choice, and the machine goes on
    with the next shop's first meanwhile."""
    happened, trained = [], threading.Event()
    monkeypatch.setattr(shops_train, "pack", lambda work, out, what, names, max_epochs: happened.append(f"pack {out.name}"))

    def scored(work, slots, shop, at_once):
        if shop == "electronics":
            assert trained.wait(10)  # by the training of cosmetics, so the two go on at once
        happened.append(f"chosen {shop}")

    def train(pack):
        happened.append(f"trained {pack.name}")
        if pack.name == "cosmetics-valid.tar":
            trained.set()
    monkeypatch.setattr(shops_train, "scored", scored)
    shops_train.everything(tmp_path, tmp_path, train, None, 1)
    assert [h for h in happened if h.startswith("trained")] == [
        f"trained {shop}-{what}.tar" for what in ("valid", "rest") for shop in ("electronics", "cosmetics", "uci")]
    for shop in shops_train.SHOPS:
        assert happened.index(f"trained {shop}-valid.tar") < happened.index(f"chosen {shop}") < happened.index(f"pack {shop}-rest.tar")


def test_a_shop_s_choice_leaves_the_others(work, monkeypatch):
    monkeypatch.setattr(shops, "CHOSEN", work / "chosen/chosen.json")
    monkeypatch.setattr(shops, "SHOPS", {"toy": None, "other": None})
    ran = []
    monkeypatch.setattr(shops, "run", lambda at, system, n, seed, slots: ran.append((at.name, system, n, seed, slots.name)))
    monkeypatch.setattr(shops, "choose", lambda work, names: {n: {"sequence": len(ran)} for n in names})
    shops_train.scored(work, work, "toy", 2)
    shops_train.scored(work, work, "other", 2)
    assert json.loads(shops.CHOSEN.read_text()) == {"toy": {"sequence": 6}, "other": {"sequence": 12}}
    assert sorted(ran[:6]) == [("valid-1", "sequence", n, 1, "valid-1") for n in range(1, 7)]
