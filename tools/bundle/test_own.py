import csv
import datetime
import json
import subprocess

import own
import own_posthoc

T = datetime.datetime(2010, 6, 1)


def test_clean():
    """Cancellations, rows without a customer and stock codes that are no
    product's are left out, each counted under the first that applies."""
    def row(invoice, code, customer):
        return invoice, code, "a thing", 1, T, 1.0, customer, "France"
    kept, out = own.clean([row(1, 85048, 13085), row(1, "79323P", 13085), row("C2", 85048, 13085), row("C2", "POST", None),
                           row(3, 85048, None), row(4, "POST", 13085), row(4, "M", 13085), row(4, "gift_0001_20", 13085)])
    assert kept == [("13085", "85048", T), ("13085", "79323P", T)]
    assert out == {"cancellations": 2, "no customer": 1, "no product": 3}


def at(day, hour=0):
    return T + datetime.timedelta(days=day, hours=hour)


# Customer a buys x before the week and x, y and z in it; b, before the week,
# buys y in its first and x in its last hour; c is a stranger; d does not buy
# in the week. The week starts on day 10.
EVENTS = [("a", "x", at(1)), ("b", "z", at(9, 23)), ("d", "y", at(3)), ("a", "x", at(12)), ("a", "y", at(12)), ("a", "z", at(13)),
          ("b", "y", at(10)), ("b", "x", at(16, 23)), ("b", "w", at(17)), ("c", "x", at(11))]


def test_build_reads_only_what_came_before(tmp_path, monkeypatch):
    """The build gets the events before the week's first moment: not the one
    at that moment, nor any later."""
    monkeypatch.setattr(subprocess, "run", lambda args, **_: subprocess.CompletedProcess(args, 0, stdout="a line\nversion\n"))
    assert own.build(tmp_path / "w", EVENTS, at(10)) == "version"
    with open(tmp_path / "w" / "orders.csv") as f:
        assert list(csv.reader(f)) == [["customer_id", "stock_code", "invoice_date"], *([u, i, t.isoformat()] for u, i, t in EVENTS[:3])]


def test_week(tmp_path, monkeypatch):
    """Asked for at the week's start are the customers who buy in the week and
    had an event before it. A hit is an item bought in the week, its last hour
    included and the moment after it not, and an own one only if the customer
    had bought it before the week: what they buy again in it is no history."""
    asked = []

    def answers(work, version, ts, users):
        asked.append((version, ts, users))
        items = [{"id": "x", "score": 1, "own": True}, {"id": "y", "score": 1}, {"id": "w", "score": 1}]
        return {(u, m): items for u in users for m in own.MIXTURES}

    monkeypatch.setattr(own, "answers", answers)
    rows, strangers = own.week(tmp_path, "version", EVENTS, at(10))
    assert asked == [("version", int(at(10).replace(tzinfo=datetime.UTC).timestamp() * 1000), ["a", "b"])]
    assert strangers == 1
    assert rows == [("a", 3, [(1, 1, 1)] * 5), ("b", 2, [(0, 2, 1)] * 5)]


def test_posthoc_week(tmp_path):
    """The best sellers are those of the 14 days before the week, a repeated
    row counted once, and none that the customer has bought; an order is a
    time at which the customer bought."""
    events = [("a", "x", at(1)), ("a", "v", at(1)), ("a", "x", at(9)),
              ("p", "old", at(-5)), ("q", "old", at(-5)), ("r", "old", at(-5)),
              ("p", "best", at(8)), ("q", "best", at(8)), ("r", "x", at(8)), ("s", "x", at(8)), ("p", "x", at(8)),
              ("p", "twice", at(8)), ("p", "twice", at(8)), ("p", "a tie", at(9)),
              ("a", "best", at(11)), ("a", "x", at(11)), ("a", "v", at(11)), ("a", "week", at(11)), ("p", "week", at(10)), ("q", "week", at(10)), ("r", "week", at(10))]
    assert own_posthoc.best_sellers(events, at(10)) == ["x", "best", "a tie", "twice", "v"]
    answer = [{"id": "x", "score": 2, "own": True}, {"id": "nothing", "score": 1}]
    (tmp_path / "answers.json").write_text(json.dumps([[u, places, answer[1:] if places == 0 else answer] for u in "apqr" for places in own.MIXTURES]))
    rows, known = own_posthoc.week(tmp_path, events, at(10))
    assert rows[0] == ("a", 2, [0, 1, 2])
    assert [r[0] for r in rows] == ["a", "p", "q", "r"] and known == 5


def test_table():
    """Two customers, one in two weeks: means over the three rows, hits on
    own and on new items apart, the customers short of own items, and the
    criterion's two ratios. A resample of one customer alone bounds the
    intervals."""
    rows = [("a", 4, [(0, 2, 0), (1, 2, 3), (3, 1, 5), (3, 0, 7), (4, 0, 10)]),
            ("a", 2, [(0, 1, 0), (0, 1, 2), (1, 1, 2), (1, 1, 2), (1, 1, 2)]),
            ("b", 1, [(0, 1, 0), (0, 1, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)])]
    lines = own.table(rows).splitlines()
    assert lines[2] == "| 0 | 0.1333 | 0.1000 to 0.1500 | 0.0000 | 0.1333 | 0.6667 | 0.5000 to 1.0000 | 0 |"
    assert lines[4] == "| 5 | 0.2000 | 0.0000 to 0.3000 | 0.1333 | 0.0667 | 0.6667 | 0.0000 to 1.0000 | 2 |"
    assert lines[-2:] == ["- p@10 at 5 of 10 over that at 0: 1.50, 95% interval 0.00 to 2.00",
                          "- hits on new items at 5 of 10 over those at 0: 0.50"]
