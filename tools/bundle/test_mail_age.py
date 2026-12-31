"""mail_age.py: what it counts of two customers, worked by hand, and the size of the small shops it cuts."""

import mail_age as ma


def test_a_file_is_held_against_what_its_customers_buy_after_the_mailing(monkeypatch):
    """Two mailings and files of 0 and 1 week. ann has a and buys b and a in the first week, and c in the second. bob comes with the second week: no
    file from before it can know him, and he is asked for once he has an order."""
    monkeypatch.setattr(ma, "AGES", 2)
    monkeypatch.setattr(ma, "MAILINGS", 2)
    first, week = 10 * ma.WEEK, ma.WEEK
    rows = [("ann", "a", first - 1), ("ann", "b", first), ("ann", "a", first + 1), ("bob", "d", first + 5), ("ann", "c", first + week), ("bob", "e", first + 2 * week - 1), ("bob", "f", first + 2 * week)]
    assert ma.asked(rows, first) == [{"ann": ({"a"}, {"a", "b"})}, {"ann": ({"a", "b"}, {"c"}), "bob": ({"d"}, {"e"})}]
    best = ["a", "x", "y", "z"]
    lists = [  # of the exports a week before the first mailing, of its day, and of the second one's
        {"ann": ["b", "a", "y", "z"], "nobody": best},
        {"ann": ["b", "c", "x", "y"], "bob": ["e", "x", "y", "z"], "nobody": best},
        {"ann": ["c", "x", "y", "z"], "bob": ["x", "y", "z", "v"], "nobody": ["e", "x", "y", "z"]},
    ]
    out = ma.counts(rows, first, lists)
    # Shown; then for a file of the day, and for one a week old: right, had before, bought new or not, of the best sellers right, and bought new or not, and
    # of those of the mailing's day right.
    assert out["ann"].tolist() == [8, 2, 0, 2, 0, 1, 0, 2, 2, 3, 0, 1, 0]
    assert out["bob"].tolist() == [4, 0, 0, 0, 1, 1, 1, 1, 0, 1, 0, 0, 1]
    # With `own` ann is shown her a, which she buys again, and the best sellers hold it too.
    more = [{"`own` \"auto\"": {"ann": ["a", "b", "x", "y"]}, "`own` 2": {"ann": ["a", "x", "y", "z"]}, "without `own`": lists[1]},
            {"`own` \"auto\"": {"ann": ["b", "x", "y", "z"], "bob": ["d", "e", "x", "y"]}, "`own` 2": {"ann": ["c", "x", "y", "z"], "bob": ["d", "x", "y", "z"]}, "without `own`": lists[2]}]
    out = ma.kinds(rows, first, more)
    assert out["ann"].tolist() == [8, 2, 1, 2, 1, 1, 0] and out["bob"].tolist() == [4, 1, 1, 0, 0, 1, 1]


def test_a_small_shop_has_its_orders_before_the_first_mailing(monkeypatch):
    monkeypatch.setattr(ma, "SMALL", 50)
    rows = [(f"c{n}", "i", t) for n in range(100) for t in range(2)] + [(f"later{n}", "i", 9) for n in range(40)]
    ours = ma.small(rows, 5, 1)
    assert sum(t < 5 for *_, t in ours) == 50 and sum(t == 9 for *_, t in ours) == 10
    assert ours != ma.small(rows, 5, 2)
