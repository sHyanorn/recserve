import datetime
import json
import pickle

import numpy as np

import own
import pages
import pages_posthoc

T = datetime.datetime(2010, 6, 1)


def at(day, hour=0):
    return T + datetime.timedelta(days=day, hours=hour)


def test_together():
    """The first day of the period on which the customer buys two items or
    more, from its first moment, each item with the others of the day; the
    days before the period and one item bought twice are none."""
    evs = [(at(0), "p"), (at(0), "q"), (at(2), "x"), (at(2, 1), "x"), (at(3, 9), "z"), (at(3, 9), "y"), (at(3, 11), "x"), (at(4), "p"), (at(4), "q")]
    assert pages.together(evs, at(1), at(8)) == (at(3, 9), [("x", {"y", "z"}), ("y", {"x", "z"}), ("z", {"x", "y"})])
    assert pages.together(evs, at(1), at(3)) is None


def test_after():
    """The first event of the period that another item follows within 28
    days, with the next item, or those of its moment; the same item again and
    what comes at the event's own moment are no next item."""
    evs = [(at(0), "o"), (at(1), "p"), (at(40), "x"), (at(40), "y"), (at(41), "x"), (at(42), "z"), (at(42), "w"), (at(43), "v")]
    assert pages.after(evs, at(1), at(45)) == (at(40), [("x", {"z", "w"})])
    assert pages.after(evs, at(1), at(40)) is None


def test_each_data_set_keeps_its_question():
    """A period reaches the process that runs it as a copy of its data set."""
    assert pickle.loads(pickle.dumps(pages.SHOP)).asks is pages.together
    assert pickle.loads(pickle.dumps(pages.AMAZON)).asks is pages.after


def test_corrected():
    """Pairs over the square root of the sales; the partners of one pair
    keep their places after the others."""
    sold = np.array([0, 100, 4, 1, 1, 0])
    got = pages.corrected(np.array([1, 2, 5, 3, 4]), np.array([10, 3, 2, 1, 1]), sold)
    assert got.tolist() == [5, 2, 1, 3, 4]


def test_fuse():
    assert pages.fuse([1, 2, 3], [3, 1], [4]) == [1, 3, 4, 2]


# Items a to e are 1 to 5: a goes with b in the table, b and c in the state;
# d has a vector close to a's, c a vector of zeros, and e sells best.
def bundle(tmp_path):
    (tmp_path / "items.ids").write_text("a\nb\nc\nd\ne\n")
    np.save(tmp_path / "items.npy", np.array([[0, 0], [1, 0], [0, 5], [0, 0], [2, 1], [-1, 1]], dtype=np.float32))
    ids, counts = np.zeros((6, 50), dtype=np.int64), np.zeros((6, 50), dtype=np.float32)
    ids[1, :2], counts[1, :2] = [2, 3], [4, 2]
    np.save(tmp_path / "cooc_ids.npy", ids)
    np.save(tmp_path / "cooc_counts.npy", counts)
    day = pages.fresh.DAY
    ts = pages.ms(T)
    rows = [("u", "b", ts), ("u", "a", ts + 1), ("v", "a", ts), ("v", "c", ts + 1), ("w", "c", ts), ("w", "a", ts + 1),
            *((f"s{n}", "e", ts + day) for n in range(4)), ("late", "d", ts + 3 * day)]
    return pages.Lists(tmp_path, rows), ts + 2 * day


def test_lists(tmp_path):
    """Each candidate's partners first, then the vectors' items, then the
    best sellers, each once, without the asked item; nothing of after the
    request's time."""
    lists, ts = bundle(tmp_path)
    got = lists.lists("a", ts)
    assert got[pages.BEST] == ["e", "c", "b"]
    assert got["state"] == ["c", "b", "d", "e"]
    assert got["table"] == ["b", "c", "d", "e"]
    assert got["state, corrected"] == ["c", "b", "d", "e"]
    assert got["table, corrected"] == ["b", "c", "d", "e"]
    assert got["vectors"] == ["d", "b", "e", "c"]
    assert got["blend"] == ["b", "c", "d", "e"]
    got = lists.lists("a", ts, {"c", "b", "unknown"})
    assert got["state"] == ["d", "e"] and got[pages.BEST] == ["e"]
    assert lists.lists("c", ts)["vectors"] == ["e", "a", "b"]  # c has no vector
    assert lists.lists("unknown", ts) == {pages.BEST: ["e", "a", "c", "b"]}


def test_page(tmp_path):
    """The row of similar.npy, then the best sellers, each once, without the asked item and the excluded ones."""
    lists, ts = bundle(tmp_path)
    rows = np.zeros((6, 50), np.int64)
    rows[1, :2] = [4, 3]
    np.save(tmp_path / "similar.npy", rows)
    lists.popular = np.array([2, 5], np.int64)
    assert lists.page("a", ts) == ["d", "c", "e", "b"]
    assert lists.page("a", ts, {"c", "unknown"}, k=2) == ["d", "e"]
    assert lists.page("b", ts) == ["e", "a", "c"]


def test_item_page(tmp_path):
    """A customer's hits are the mean over their asked items, on an item the
    bundle does not know the best sellers' alone; with what they had before
    excluded, a hit is an item new to them."""
    lists, ts = bundle(tmp_path)
    when = T + datetime.timedelta(milliseconds=ts - pages.ms(T))
    customers = {"p": [(at(0), "e"), (when, "a"), (when, "c"), (when, "e"), (when, "new")], "q": [(at(0), "a"), (at(0), "b")]}
    rows = pages.item_page(lists, customers, pages.together, when, when + pages.DAY)
    [(u, asked, unknown, hits, new)] = rows
    assert (u, asked, unknown) == ("p", 4, 1)
    assert hits["state"] == (2 + 2 + 2) / 4 and hits[pages.BEST] == (2 + 2 + 2 + 3) / 4
    assert new["state"] == (1 + 1 + 0) / 4 + 2 / 4


def test_strangers():
    """Those whose first event lies in the period, with what they buy within
    seven days of it."""
    customers = pages.by_customer([("old", "x", at(0)), ("old", "x", at(3)), ("a", "y", at(3)), ("a", "z", at(2)), ("a", "w", at(9)), ("b", "x", at(8))])
    assert pages.strangers(customers, at(1), at(8)) == [("a", at(2), {"y", "z"})]


def test_first_visits(tmp_path, monkeypatch):
    """The gateway is asked at the stranger's first moment, with and without
    the ranker, with the period's events preloaded; the best sellers are those
    before that moment."""
    lists, ts = bundle(tmp_path)
    asked = []

    class Gateway:
        def __init__(self, work, version, files, ports, flags):
            self.flags = flags
            asked.append([f.name for f in files])

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    monkeypatch.setattr(own, "gateway", Gateway)
    monkeypatch.setattr(own, "ask", lambda c, version, path, **body: [{"id": "e"}, {"id": "d"}] if c.flags else asked.append(body) or [{"id": "b"}])
    who = [("n", T + datetime.timedelta(milliseconds=ts - pages.ms(T)), {"e", "c", "d"})]
    assert pages.first_visits(tmp_path, "v", lists, 14, who, (1, 2)) == [("n", {pages.TODAY: 0, pages.UNRANKED: 2, pages.PLAIN: 2})]
    files = ["Shop.train.csv.gz", "Shop.valid.csv.gz", "Shop.test.csv.gz", "period.csv.gz"]
    assert asked == [files, {"user_id": "n", "k": 10, "ts": ts}, files]
    assert json.loads((tmp_path / "strangers.json").read_text())[0][3][pages.PLAIN] == ["e", "a", "c", "b"]


def test_tables():
    """A customer counts once, whatever their periods; the difference from
    the base and its interval."""
    names = (*pages.CANDIDATES, pages.BEST)
    rows = [("a", 2, 0, dict.fromkeys(names, 4.0), dict.fromkeys(names, 1.0)), ("a", 1, 1, {pages.BEST: 2.0}, {}),
            ("b", 3, 0, {**dict.fromkeys(names, 1.0), "blend": 6.0}, dict.fromkeys(names, 0.0))]
    lines, figures = pages.page_table([r if r[4] else (*r[:4], {pages.BEST: 0.0}) for r in rows])
    assert lines[0].startswith("3 customer periods of 2 customers, 6 asked items, 1 of them")
    assert lines[4] == "| state | 0.1500 | 0.1000 to 0.2000 | -0.0500 | -0.1000 to 0.0000 | 0.0250 |"
    assert lines[-1] == "| best sellers | 0.2000 | 0.1000 to 0.3000 | | | 0.0250 |"
    assert [round(v, 4) for v in figures["blend"]] == [0.4, 0.2, -0.1, 0.5]


def test_choose():
    """The highest geometric mean of the ratios, or the first within 2%."""
    def f(best, **at):
        return {pages.BEST: (best,), **{c: (0.01,) for c in pages.CANDIDATES}, **{c: (v,) for c, v in at.items()}}
    assert pages.choose(f(0.1, table=0.4, blend=0.41), f(0.1, table=0.1, blend=0.1))[0] == "table"
    assert pages.choose(f(0.1, table=0.4, blend=0.5), f(0.1, table=0.1, blend=0.1))[0] == "blend"


def test_posthoc_sources(tmp_path):
    """The places by source are those of the answer's list: a has two
    partners, one more item near it, and then e, which sells best but is near
    it too; c has no vector and no partners."""
    lists, ts = bundle(tmp_path)
    assert pages_posthoc.sources(lists, "a", ts) == {"cooc": 2, "vector": 2, "popular": 0}
    assert pages_posthoc.sources(lists, "c", ts) == {"cooc": 0, "vector": 0, "popular": 3}
    assert sum(pages_posthoc.sources(lists, "a", ts).values()) == len(lists.lists("a", ts)[pages.CHOSEN])


def test_posthoc_summary():
    """A customer counts once over their periods; over resamples of the
    periods, too, the two that disagree give an interval from one to the
    other."""
    weeks = [[("a", 0.4, 0.1), ("b", 0.2, 0.1)], [("a", 0.0, 0.1)]]
    n, p, best, gap, customers, both, rows, alike, ahead, of = pages_posthoc.summary(weeks)
    assert (n, ahead, of) == (2, 1, 2)
    assert np.allclose([p, best, gap], [0.2, 0.1, 0.1])
    assert np.allclose(customers, [0.1, 0.1]) and np.allclose(both, [-0.1, 0.2])
    assert np.isclose(rows, 0.1) and np.isclose(alike[0], -0.1)  # (0.3 + 0.1 - 0.1) / 3
