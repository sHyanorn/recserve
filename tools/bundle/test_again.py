"""again.py: what it reads of a request is what the builder and the gateway read, and its lists are those that a plain loop makes."""

import hashlib
import json
import runpy
import zipfile

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bundle_age as ba
import fresh
import shops
import short_histories as sh
import together
from test_bundle_age import shop

import numpy as np
import pytest

DAY = fresh.DAY


@pytest.fixture(scope="module")
def world():
    rows = shop(np.random.default_rng(5))
    rows = sorted(set(rows + [(u, i, ts + 40 * DAY) for u, i, ts in rows[::5]]), key=lambda r: (r[2], r[0], r[1]))  # bought again
    return rows, {i: n for n, i in enumerate(sorted({i for _, i, _ in rows}), 1)}


@pytest.fixture(scope="module")
def kept(world, tmp_path_factory):
    rows, ix = world
    T = rows[len(rows) * 3 // 4][2]
    known = [r for r in rows if r[2] < T]
    vecs = build.als_vectors(known, ix, build.BASELINE_ALS | {"factors": 8})
    shown, history, requests = again.Shown(vecs, .05, fresh.State(rows, ix, 365 * DAY)), together.timed(rows, ix), again.Kept()
    m, plain, bought, asked = build.fold_in_matrix(vecs, .05), fresh.State(known, ix, 365 * DAY), {}, []
    for u, i, t in rows:
        if t >= T:
            bought.setdefault(u, set()).add(ix[i])
    for u in sorted(bought):
        h, t, *_ = history(u, T)
        if len(h):
            ids, x, own, own_x = shown.ask(h.tolist(), T)
            requests.add(u, 2, T, bought[u], ids, x[:, 0].astype(float), own, own_x, h, t, again.bought_again(known, ix))
            asked.append((h.tolist(), t.tolist(), bought[u], ids, x, own, own_x))
            uv = build.unit(build.fold_in(m, vecs, h.tolist()))
            src, uv = build.streamed(plain, T, sh.W, True), uv if uv.any() else None  # from events before T alone
            want, _, y = build.ranker_input(vecs, src, h.tolist(), uv)
            assert ids.tolist() == want.tolist() and np.allclose(x, y, atol=1e-6)
            want, y = build.own_input(vecs, src, h.tolist(), uv)
            assert own.tolist() == want.tolist() and np.allclose(own_x, y, atol=1e-6)
    assert len(asked) > 20
    path = tmp_path_factory.mktemp("again") / "1-0.npz"
    together.save(path, **requests.arrays("l_"), **requests.arrays(""))
    return path, asked


def test_the_lists_are_those_of_a_plain_loop(kept):
    path, asked = kept
    r = again.Requests(path)
    order = r.today()
    own = np.random.default_rng(1).normal(size=len(r.of))
    results = {"5": r.first(order, 5)[0], "one": r.shown(own, r.d["score"])[0]}
    at = np.concatenate([[0], np.cumsum(r.d["n_own"])])
    for k, (h, _, want, ids, x, mine, _) in enumerate(asked):
        new = sorted(zip(-x[:, 0].astype(float), ids.tolist()))
        top = sorted(set(h), key=lambda i: (-h.count(i), -max(j for j, v in enumerate(h) if v == i)))[:5]
        rest = [i for _, i in new[: 10 - len(top)]]
        assert results["5"][k].tolist() == [len(want & set(top)), len(want & set(rest)), len(top)]
        both = sorted([*((-s, 0, i) for s, i in zip(own[at[k] : at[k + 1]].tolist(), mine.tolist())), *((s, 1, i) for s, i in new)])[:10]
        assert results["one"][k].tolist() == [sum(i in want and kind == j for _, kind, i in both) for j in (0, 1)] + [sum(kind == 0 for _, kind, _ in both)]


def test_what_a_history_says_of_an_item(kept):
    path, asked = kept
    r = again.Requests(path, True)
    at, back = 0, again.back(r)
    for h, t, _, _, _, mine, _ in asked:
        for i in mine.tolist():
            when = [j for j, v in enumerate(h) if v == i]
            assert (r.n[at], back[at]) == (len(when), len(h) - 1 - when[-1])
            assert np.isclose(r.days[at], (r.d["ts"][r.of[at]] - t[when[-1]]) / DAY)
            at += 1
    assert at == len(r.of)


def test_tifu_knn_s_groups_by_hand():
    """Eight orders in seven groups: Hu et al.'s groups hold ⌈8 / 7⌉ = 2 orders from the latest back."""
    class R:
        d = {"ts": np.array([9 * DAY]), "n_hist": np.array([8]), "times": np.arange(1, 9) * DAY}
        of, event, size = np.array([0, 0]), np.array([0, 0, 1, 1, 1, 1, 1, 0]), 1
        n, days, last = np.array([3, 5]), np.array([1., 2.]), np.array([7, 6])
        today = again.Requests.today
    got = again.published(R(), np.ones((2, 5)), (1., 100.))["TIFU-KNN's vector of the customer, without neighbours"]
    assert np.isclose(got[0], 1 + .7 ** 3 + .7 ** 3 * .9) and np.isclose(got[1], .9 + .7 + .7 * .9 + .7 ** 2 + .7 ** 2 * .9)


def test_bought_again():
    rows = [("u", "a", 0), ("u", "a", 10 * DAY), ("u", "a", 10 * DAY), ("v", "a", 0), ("v", "b", 5)]
    got = again.bought_again(rows, {"a": 1, "b": 2})
    gap = np.log1p(10)
    assert np.allclose(got, [[0] * 5, [2, 1, 1, gap, gap * gap], [1, 0, 0, 0, 0]])
    assert ba.DAY == DAY


def test_the_validation_period_ends_before_the_test_period(tmp_path, monkeypatch):
    """No line at or after the test cut is written, nor one before the validation cut taken for bought in it."""
    class Shops:
        class shop:
            valid, test, file = 28 * DAY, 56 * DAY, "download"
            lines = staticmethod(lambda _: [("u", f"i{d}", d * DAY) for d in (1, 27, 28, 55, 56, 90)])
        SHOPS = {"uci": shop}
        ms = staticmethod(lambda t: t)
        inputs = staticmethod(lambda rows, cut, order: sorted((r for r in rows if r[2] < cut), key=lambda r: r[2]))
    monkeypatch.setattr(sh, "load", lambda _: (Shops, None))
    for _ in range(2):  # the second from the file
        c = again.case("uci-valid", None, tmp_path)
        assert [t // DAY for *_, t in c.rows] == [1, 27, 28, 55] and c.starts == [28 * DAY] and ba.SPAN == 28 * DAY
    with again.gzip.open(tmp_path / "uci-valid/lines.csv.gz", "rt") as f:
        assert "i56" not in f.read()


def cards(path, rows):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("data/clients.csv", b"\xff\xfe not read")
        z.writestr("data/purchases.csv", "transaction_datetime,client_id,store_id,product_id,product_quantity\n" + "".join(",".join(r) + "\n" for r in rows))


def test_x5_s_lines(tmp_path):
    """One customer in PART by the hash of the ID, a line for each customer, product and moment, none of a quantity of 0 or less, and no other table read."""
    kept = [u for u in (f"c{n}" for n in range(400)) if int(hashlib.sha256(u.encode()).hexdigest(), 16) % again.PART == 0]
    assert 8 < len(kept) < 35 and "c0" not in kept
    u, day = kept[0], 1_542_758_400_000  # 2018-11-21T00:00:00Z
    cards(tmp_path / "x.zip", [("2018-11-21 00:00:01", u, "s", "p1", "1.0"), ("2018-11-21 00:00:01", u, "s", "p1", "2.0"), ("2018-11-21 00:00:01", u, "s", "p2", "0.5"),
                               ("2018-11-22 00:00:00", u, "s", "p1", "1"), ("2018-11-22 00:00:00", u, "s", "p3", "-1.0"), ("2018-11-22 00:00:00", u, "s", "p4", "0"),
                               ("2018-11-21 00:00:01", "c0", "s", "p1", "1.0")])
    assert list(again.cards(tmp_path / "x.zip")) == [(u, "p1", day + 1000), (u, "p2", day + 1000), (u, "p1", day + DAY)]
    others = {u for u in (f"c{n}" for n in range(400)) if int(hashlib.sha256(u.encode()).hexdigest(), 16) % again.PART == 1}
    cards(tmp_path / "y.zip", [("2018-11-21 00:00:01", f"c{n}", "s", "p1", "1.0") for n in range(400)])
    assert {u for u, *_ in again.cards(tmp_path / "y.zip", 1)} == others and not others & set(kept)


def test_the_two_periods_are_the_last_of_the_file(tmp_path, monkeypatch):
    rows = [("u", "a", 3 * DAY), ("u", "b", 100 * DAY + 5)]  # the last line in the course of day 100
    again.keep_lines(tmp_path / "X5/lines.csv.gz", rows)
    seen = []

    class Shops:
        inputs = staticmethod(lambda rows, end, order: seen.append(end) or rows)
    monkeypatch.setattr(sh, "load", lambda _: (Shops, None))
    c = again.case("X5", None, tmp_path)
    assert c.rows == rows and c.starts == [45 * DAY, 73 * DAY] and seen == [101 * DAY]


@pytest.mark.parametrize("change, fails", [
    ({}, []), ({("X5", "all"): (0., .2)}, [0]), ({("X5", "all"): (-.2, -.1)}, [0]), ({("X5", "one order"): (-.2, -.1)}, [4]), ({("X5", "one order"): (-.2, .0)}, []),
    ({("Ta-Feng", "all"): (-.2, -.1)}, [2]), ({("Ta-Feng", "all"): (-.2, .1)}, []), ({("Ta-Feng", "several orders"): (-.2, -.1)}, [5]), ({"BM25": (-.031, .1)}, [1]), ({"BM25": (-.029, .1)}, [])])
def test_the_rule(change, fails):
    five = {n: {g: change.get((n, g), (.01, .1)) for g in ("all", *again.GROUPS)} for n in again.CONFIRM}
    beside = {"X5": {"all": change.get("BM25", (.01, .1))}, "Ta-Feng": {"all": (-.5, -.4)}}  # Ta-Feng's stands in no rule
    assert [n for n, (_, ok) in enumerate(again.rule(five, beside)) if not ok] == fails


def test_bm25_s_setting_comes_from_the_period_before(tmp_path, monkeypatch):
    """The setting with the most right items there, both kinds counted, of equals the lowest, whatever the last period says."""
    monkeypatch.setattr(again, "written", lambda *a: (tmp_path, 9 * DAY, ["u", "v"], {"u": {"a"}, "v": {"b"}}, {"u": {"a", "n"}, "v": {"c"}}, None))
    monkeypatch.setattr(again, "case", lambda *a: ba.Case([("u", "a", 1), ("u", "a", 2), ("v", "b", 1)], [], True, {}))
    before = np.zeros((6, 1, 3), int)
    before[2, 0], before[4, 0] = (3, 1, 9), (1, 3, 9)  # 4 right in both
    last = np.stack([np.full((2, 3), n) for n in range(6)])
    for at, right in enumerate((before, last)):
        together.save(tmp_path / f"bm25/X5/{at}.npz", user=np.array(["u", "v"]), right=right)
    for seed in again.SEEDS:
        own = [["a", 1., True], ["x", .5, False]]
        (tmp_path / f"{seed}.json").write_text(json.dumps({"users": ["u", "v"], "new, own 5": [own, own], "new, own auto": [[["n", 1., False]], [["b", 2., True], ["c", 1., False]]]}))
    setting, ways, users, group, places, _ = again.of_set((tmp_path, None, "X5"))
    assert setting == 3 and (ways["BM25"] == 2).all() and group.tolist() == [2, 1]
    assert np.allclose(ways["own 5"], [[1, 0, 1], [0, 0, 1]]) and np.allclose(ways["own auto"], [[0, 1, 0], [0, 1, 1]])
    assert np.allclose(places[:3], [1, 1, 0])


def test_a_run_goes_on_with_its_own_files_alone(tmp_path):
    """Files of a rehearsal, of another commit or of nobody knows what are not taken for this run's."""
    real = {"program": "abc", "files": {"X5": "1", "Ta-Feng": "2"}}
    again.held_to(tmp_path / "new", real)
    (tmp_path / "new/X5").mkdir()
    again.held_to(tmp_path / "new", real)  # after a stop
    for other in (real | {"program": "abd"}, real | {"files": {"X5": "3", "Ta-Feng": "2"}}, real | {"program": "abc, on made-up files"}):
        with pytest.raises(SystemExit, match="give it another directory"):
            again.held_to(tmp_path / "new", other)
    (tmp_path / "old/X5").mkdir(parents=True)
    with pytest.raises(SystemExit, match="do not say what they were made of"):
        again.held_to(tmp_path / "old", real)


@pytest.mark.parametrize("step", ["read WORK --shops .", "read WORK --shops . --late", "loss WORK OUT", "order WORK OUT", "late WORK OUT", "gateway WORK OUT --old OLD --shops .", "time WORK OUT --old OLD --shops ."])
def test_every_step_looks_at_what_its_directory_was_made_of(tmp_path, monkeypatch, step):
    """No step goes on in a directory made by another commit or by nobody knows what, and none writes a table from it."""
    work, commit = tmp_path / "work", "abc"
    monkeypatch.setattr(sh, "head", lambda tree=None: commit)
    monkeypatch.setattr("sys.argv", ["again.py", *(str({"WORK": work, "OUT": tmp_path / "out.md", "OLD": tmp_path}.get(w, w)) for w in step.split())])
    (work / "read").mkdir(parents=True)
    with pytest.raises(SystemExit, match="do not say what they were made of"):
        runpy.run_path(again.__file__, run_name="__main__")
    (work / "read").rmdir()
    again.held_to(work, {"program": "abd", "files": {}})
    with pytest.raises(SystemExit, match="give it another directory"):
        runpy.run_path(again.__file__, run_name="__main__")
    assert not (tmp_path / "out.md").exists()


@pytest.mark.parametrize("step", ["gateway", "time"])
def test_the_answers_of_another_old_gateway_are_not_gone_on_with(tmp_path, monkeypatch, step):
    old = "abc"
    monkeypatch.setattr(sh, "head", lambda tree=None: "new" if tree is None else old)
    work = tmp_path / "work"
    again.held_to(work, {"program": "new", "files": {name: shop.sha256 for name, shop in shops.SHOPS.items()}})
    again.held_to(work / "gateway", {"old": "abd"})
    monkeypatch.setattr("sys.argv", ["again.py", step, str(work), str(tmp_path / "out.md"), "--old", str(tmp_path), "--shops", "."])
    with pytest.raises(SystemExit, match="was made of {'old': 'abd'}"):
        runpy.run_path(again.__file__, run_name="__main__")
