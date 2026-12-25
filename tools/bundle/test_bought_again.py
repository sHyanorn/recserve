"""bought_again.py: whom it asks and what it counts as right, whose orders it reads, and the rule of D214."""

import csv
import gzip
import hashlib
import json
import zipfile

import build  # first: it limits BLAS to one thread before numpy loads
import again
import bought_again as ba_
import fresh

import numpy as np
import pytest

DAY = fresh.DAY
FIRST = 19_700 * DAY  # 2023-12-09


def test_no_customer_is_read_twice():
    """The remainders that decide are 5 to 19; D194 read 0, D164 reads 1, and the study read 2 to 4."""
    rests = [int(n.split("-")[1]) for n in (*ba_.READ, *ba_.DECIDES)]
    assert sorted({0, 1, *rests}) == list(range(again.PART)) and len(rests) == len(set(rests)) == 18 and min(int(n.split("-")[1]) for n in ba_.DECIDES) == 5


def test_a_remainder_s_customers(tmp_path):
    """Each customer is in the shop of the remainder that the hash of the ID leaves, and in no other."""
    with zipfile.ZipFile(tmp_path / "x.zip", "w") as z:
        z.writestr("data/purchases.csv", "client_id,transaction_datetime,product_id,product_quantity\n" + "".join(f"c{n},2018-11-21 00:00:01,p1,1.0\n" for n in range(300)))
    of = {}
    for name in ("X5-5", "X5-19"):
        ba_.cards((tmp_path / "x.zip", tmp_path, name))
        of[name] = {u for u, *_ in again.kept_lines(tmp_path / name / "lines.csv.gz")}
        assert of[name] == {f"c{n}" for n in range(300) if int(hashlib.sha256(f"c{n}".encode()).hexdigest(), 16) % 20 == int(name[3:])} != set()
    assert not of["X5-5"] & of["X5-19"]


def iowa(path, parts):
    with zipfile.ZipFile(path, "w") as z:
        for n, (head, rows) in enumerate(parts):
            z.writestr(f"rows_part_{n}.csv", "\n".join([head, *rows]) + "\n")
        z.writestr("read me.txt", "no part of the orders")


def test_iowa_s_lines(tmp_path):
    """A line for each shop, product and day, from every part by the names of its columns, none of 0 bottles or fewer; all of the file's are counted."""
    iowa(tmp_path / "i.zip", [("invoice_id,ordered_on,store_no,item_no,sales_bottles", ["a,2024-01-02,7,x,3", "b,2024-01-02,7,x,1", "c,2024-01-02,7,y,0", "d,2024-01-02,8,x,-2"]),
                              ("sales_bottles,item_no,store_no,ordered_on,invoice_id", ["6,y,7,2024-12-31,e"])])
    rows, n = ba_.liquor(tmp_path / "i.zip")
    assert list(rows) == [("7", "x", build_ms("2024-01-02")), ("7", "y", build_ms("2024-12-31"))] and n == 5
    iowa(tmp_path / "j.zip", [("ordered_on,store,item_no,sales_bottles", ["2024-01-02,7,x,3"])])
    with pytest.raises(ValueError, match="store_no"):  # before it has read a line
        ba_.liquor(tmp_path / "j.zip")


def build_ms(day):
    return int(np.datetime64(day, "ms").astype(int))


def rows_of(days):
    return [(u, i, FIRST + d * DAY + 5) for u, i, d in days]


@pytest.fixture
def shop(tmp_path):
    rng = np.random.default_rng(2)
    days = [(f"u{u}", f"i{i}", int(d)) for u, i, d in zip(rng.integers(30, size=600), rng.integers(40, size=600), rng.integers(100, size=600))]
    days += [("new", "i1", 99), ("gone", "i1", 3), ("last", "i1", 99), ("last", "i1", 71), ("last", "i2", 72)]
    again.keep_lines(ba_.lines_of(tmp_path, ba_.IOWA), sorted(set(rows_of(days)), key=lambda r: r[2]))
    ba_.prepared((ba_.IOWA, 0, tmp_path))
    return tmp_path, set(rows_of(days))


def test_who_is_asked_for_and_what_is_right(shop):
    """The customers who buy in the last 28 days of the file and had bought before them; the builder gets no line from the period on."""
    work, rows = shop
    at = work / "asked" / ba_.IOWA / "0"
    asked, T = json.loads((at / "requests.json").read_text()), FIRST + 72 * DAY
    files = [r for s in ("train", "valid", "test") for r in build.read_split(str(at / "split"), s, "Shop")]
    assert asked["T"] == T and len(files) == sum(t < T for *_, t in rows) and max(t for *_, t in files) < T
    before = {u: {(i, t) for v, i, t in rows if v == u and t < T} for u, *_ in rows}
    later = {u: {i for v, i, t in rows if v == u and t >= T} for u, *_ in rows}
    assert asked["users"] == sorted(u for u in before if before[u] and later[u]) and "last" in asked["users"] and not {"new", "gone"} & set(asked["users"])
    for u, orders, old, new in zip(asked["users"], asked["orders"], asked["again"], asked["new"], strict=True):
        had = {i for i, _ in before[u]}
        assert orders == len({t for _, t in before[u]})
        assert (len(old), len(new)) == (len(later[u] & had), len(later[u] - had))  # the files have drawn names for the items


def test_what_is_counted(shop):
    """Of each customer the right items had before, the new ones and the own items shown, a mean over the seeds; an answer without own that differs in one score is another."""
    work, _ = shop
    at = work / "asked" / ba_.IOWA / "0"
    asked = json.loads((at / "requests.json").read_text())
    n = len(asked["users"])
    for seed in ba_.SEEDS:
        for tag in ba_.SIDES:
            better = tag == "after"
            lists = [[*([(i, 2., True) for i in old[: 1 + better]]), ("none", 1., True), *((i, .5, False) for i in new[:1])] for old, new in zip(asked["again"], asked["new"])]
            without = [[("x", 1., False)]] * (n - 1) + [[("x", 1. + (better and seed == 2) * 1e-9, False)]]
            (at / f"{tag}-{seed}.json").write_text(json.dumps({"als": build.BASELINE_ALS, "model": "m", "teach": 3, "own.npy": [1.] * (13 + better), ba_.WITHOUT: without, ba_.AUTO: lists}))
    users, orders, sums, same, made, T = ba_.of_shop((work, ba_.IOWA))
    assert orders.tolist() == asked["orders"] and same == [3 * n, 3 * n - 1] and T == asked["T"] and users[0] == f"{ba_.IOWA} {asked['users'][0]}"
    for tag, some in (("before", 1), ("after", 2)):
        assert np.allclose(sums[tag], [[min(len(old), some), min(len(new), 1), min(len(old), some) + 1] for old, new in zip(asked["again"], asked["new"])])
    assert [m["after"][3] for m in made] == [14] * 3 and [m["before"][3] for m in made] == [13] * 3


HOLDS = {(n, g): (.03, .02, .04) for n in ba_.SETS for g in ba_.GROUPS}


@pytest.mark.parametrize("change, same, fails", [
    ({}, {}, []), ({("X5", "all customers"): (.0199, .019, .021)}, {}, [1]), ({("X5", "all customers"): (.02, .001, .04)}, {}, []), ({("X5", "all customers"): (.02, -.001, .04)}, {}, [0]),
    ({("X5", "one order"): (-.1, -.2, -.01)}, {}, [2]), ({("X5", "several orders"): (-.1, -.2, .01)}, {}, []), ({("X5", "several orders"): (-.1, -.2, -.01)}, {}, [3]),
    ({("Iowa", "all customers"): (-.1, -.2, -.01)}, {}, [4]), ({("Iowa", "all customers"): (-.1, -.2, .01)}, {}, []), ({("Ta-Feng", "one order"): (-.1, -.2, -.01)}, {}, [8]), ({}, {"Ta-Feng": (9, 8)}, [12])])
def test_the_rule(change, same, fails):
    lines = ba_.rule(HOLDS | change, {n: (9, 9) for n in ba_.SETS} | same)
    assert len(lines) == 13 and [n for n, (_, ok) in enumerate(lines) if not ok] == fails
    alone = {k: v for k, v in HOLDS.items() if k != ("Iowa", "one order")}  # a set may have no such customer
    assert len(ba_.rule(alone, {})) == 9 and all(ok for _, ok in ba_.rule(alone, {}))


def test_the_change_of_a_list():
    before, users = np.array([1., 2., 0., 3.]), np.array(list("abcd"))
    share, low, high = ba_.change(before, before * 1.5, users)
    assert np.isclose(share, .5) and 0 < low <= .5 <= high
    assert ba_.change(before * 0, before, users) == (0, 0, 0)  # with nothing right before, nothing is lost
    assert ba_.change(before, before, users) == (0, 0, 0)


def test_the_made_up_file_is_read_as_the_real_one(tmp_path):
    ba_.made_up_liquor(tmp_path / ba_.IOWA_FILE)
    rows, n = ba_.liquor(tmp_path / ba_.IOWA_FILE)
    assert n > len(rows) > 20_000 and len({u for u, *_ in rows}) == 400
    assert max(t for *_, t in rows) < build_ms("2025-01-01")


def test_a_file_that_is_not_the_registered_one(tmp_path, monkeypatch):
    """X5's and Ta-Feng's files are known by their SHA-256; Iowa's is packed anew each time."""
    asked = []

    def download(url, path):
        asked.append(url)
        path.write_bytes(b"another")
    monkeypatch.setattr(ba_.urllib.request, "urlretrieve", download)
    monkeypatch.setattr(ba_, "FILES", {ba_.IOWA: ba_.FILES[ba_.IOWA], ba_.GROCERY: ba_.FILES[ba_.GROCERY]})
    with pytest.raises(SystemExit, match="ta-feng.zip has SHA-256 .* and D214 names aacd37a0"):
        ba_.fetched(tmp_path / "data", False)
    assert asked == [ba_.IOWA_URL, ba_.together.GROCERY_URL]
    with pytest.raises(SystemExit, match="made-up writes it"):
        ba_.fetched(tmp_path / "none", True)
    assert len(asked) == 2
